"""
lmt_import.py
Applies decoded LMT animation (lmt_format.py) onto a Blender armature as Actions.

This is the Blender analogue of the MaxScript ImportFrames / ExecuteNode code.
It is the part that does NOT translate 1:1 -- Max sets node transforms in parent
coordinate space on bezier/linear controllers, while Blender keys pose-bone
channels (rotation_quaternion / location / scale) in the bone's local rest space.

Mapping used here (per bone, per frame):
    R          = bone rest matrix relative to its parent (derived from the rest
                 armature; the root's "parent" is the MTFCormat frame baked into
                 the rest matrices during model import)
    rotation   pose_bone.rotation_quaternion = R.to_quaternion()^-1 @ anim_quat
    position   pose_bone.location = R_rot^-1 @ (anim_pos - R.translation)
    scale      pose_bone.scale = anim_scale (set directly, as in the original)

EXPERIMENTAL: the parser is validated against real files, but this application
step needs visual confirmation in Blender. The most likely thing to need a tweak
is quaternion handedness / the root-bone convention -- if rotations come in
mirrored or inside-out, that is the first place to look (see _ANIM_QUAT_CONJUGATE).
"""

import bpy
import mathutils

from .lmt_format import LMTHeader

# If rotations come out mirrored, flip this to conjugate the incoming quats.
_ANIM_QUAT_CONJUGATE = False

# MTFCormat frame (must match the one used to build the armature).
MTFCORMAT_4 = mathutils.Matrix((
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, -1.0, 0.0),
    (0.0, 1.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))


def _bone_rest_relative(bone):
    """R = rest matrix of `bone` relative to its parent (or the MTFCormat root)."""
    if bone.parent is not None:
        return bone.parent.matrix_local.inverted() @ bone.matrix_local
    return MTFCORMAT_4.inverted() @ bone.matrix_local


def _resolve_pose_bone(arm_obj, remaptable, rootid, bone_id):
    """Map an LMT bone id to a Blender pose bone via the remap table.

    NOTE on indexing: the MaxScript does `remaptable[id+1]`, but MaxScript arrays
    are 1-BASED, so that is element index `id` in 0-based Python. Using `[id+1]`
    in Python shifts every bone by one -- which made the pelvis drive the wrong
    bone and produced the skinning spike. The correct access is `remaptable[id]`.
    """
    if bone_id is None:
        return None
    if remaptable and 0 <= bone_id < len(remaptable):
        scene_idx = remaptable[bone_id]
        if bone_id != rootid and scene_idx == 255:
            return None  # not enabled in this skeleton
        return arm_obj.pose.bones.get("bone%d" % scene_idx)
    # fall back to a direct name match
    return arm_obj.pose.bones.get("bone%d" % bone_id)


def apply_animation(arm_obj, ablock, action, start_frame=1, conjugate=False,
                    include_location=True):
    """Key one decoded animation block (LMTAniBlockHeader) into `action`.

    conjugate: flip quaternion handedness (x,y,z negated).
    include_location: if False, only rotation (and scale) tracks are keyed --
        a safety valve if a position track misbehaves on some skeleton.
    """
    remaptable = list(arm_obj.get("mtf_remaptable", []))
    rootid = int(arm_obj.get("mtf_lmt_rootid", 255))

    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

    for track in ablock.KeyBuffersRef:
        pbone = _resolve_pose_bone(arm_obj, remaptable, rootid, track.BoneID)
        if pbone is None or not track.FrameArray:
            continue
        R = _bone_rest_relative(pbone.bone)
        R_rot = R.to_quaternion()
        R_rot_inv = R_rot.inverted()
        R_trans = R.translation

        usage = track.Usage
        if usage in (0, 3):
            pbone.rotation_mode = "QUATERNION"
            for key in track.FrameArray:
                q = key.value
                if not isinstance(q, mathutils.Quaternion):
                    continue
                q = q.normalized()
                if conjugate:
                    q = q.conjugated()
                basis = R_rot_inv @ q
                pbone.rotation_quaternion = basis
                pbone.keyframe_insert(
                    "rotation_quaternion",
                    frame=key.time + start_frame,
                    group=pbone.name)
        elif usage in (1, 4) and include_location:
            # usage 1: position is local (relative to parent).
            # usage 4: position is in world / MTFCormat space (root translation);
            #          convert to this bone's parent-local space before keying.
            is_world = (usage == 4)
            parent = pbone.bone.parent
            for key in track.FrameArray:
                v = key.value
                if not isinstance(v, mathutils.Vector):
                    continue
                if is_world:
                    world_v = MTFCORMAT_4 @ v
                    if parent is not None:
                        local = parent.matrix_local.inverted() @ world_v
                    else:
                        local = MTFCORMAT_4.inverted() @ world_v
                    loc = R_rot_inv @ (local - R_trans)
                else:
                    loc = R_rot_inv @ (v - R_trans)
                pbone.location = loc
                pbone.keyframe_insert(
                    "location",
                    frame=key.time + start_frame,
                    group=pbone.name)
        elif usage == 2:
            for key in track.FrameArray:
                v = key.value
                if not isinstance(v, mathutils.Vector):
                    continue
                pbone.scale = v
                pbone.keyframe_insert(
                    "scale",
                    frame=key.time + start_frame,
                    group=pbone.name)


def import_lmt(filepath, arm_obj, context, x64=False,
               single_id=None, name_prefix="anim", conjugate=False,
               include_location=True, set_timeline=True):
    """Parse an LMT and create Blender Actions for its animations.

    single_id: 0-based index into the valid-offset list, or None for all.
    conjugate: flip quaternion handedness (see apply_animation).
    set_timeline: set the scene frame range (and each Action's own range) to the
        animation length, like the 3ds Max MT Framework tool does. The length is
        the block's FrameCount (the intended length, which can run past the last
        keyframe for a held pose), so the timeline matches even when the final
        frames hold a pose.
    Returns the number of animations imported.
    """
    start_frame = 1
    with open(filepath, "rb") as fh:
        data = fh.read()
    from .easystuff.read_stream import BinaryReader
    reader = BinaryReader(data)
    header = LMTHeader(reader, x64=x64)

    indices = ([single_id] if single_id is not None
               else range(len(header.Offsettable)))
    count = 0
    active_end = None  # last frame of the most recently applied (active) action
    # Zero-pad the animation index in the Action name so Blender's alphabetical
    # Action list sorts in numeric order (anim_002 before anim_010 before
    # anim_100), keeping consecutive emote anims (pre/idle/post) grouped.
    pad = max(len(str(max(len(header.Offsettable) - 1, 0))), 1)
    for i in indices:
        if i < 0 or i >= len(header.Offsettable):
            continue
        try:
            ablock = header.get_animation_from_id(i)
        except Exception as exc:  # noqa: BLE001
            print("LMT block %d failed: %s" % (i, exc))
            continue
        action = bpy.data.actions.new("%s_%0*d" % (name_prefix, pad, i))
        action.use_fake_user = True
        try:
            apply_animation(arm_obj, ablock, action, start_frame=start_frame,
                            conjugate=conjugate,
                            include_location=include_location)
            count += 1
            # Frame range for this animation. FrameCount is the frame count, so
            # the last frame index (keys run 0..FrameCount-1) is start+count-1.
            frame_count = int(getattr(ablock, "FrameCount", 0) or 0)
            end_frame = start_frame + max(frame_count - 1, 0)
            # Give the Action its own manual frame range (Blender 3.1+), so it
            # reports the right length even when the tail holds a pose.
            if hasattr(action, "use_frame_range"):
                try:
                    action.use_frame_range = True
                    action.frame_start = float(start_frame)
                    action.frame_end = float(max(end_frame, start_frame))
                except Exception:  # noqa: BLE001
                    pass
            active_end = end_frame
        except Exception as exc:  # noqa: BLE001
            print("Applying LMT block %d failed: %s" % (i, exc))
            import traceback
            traceback.print_exc()

    # Match the scene timeline to the (active) animation length, like the Max
    # importer. The active Action is the last one applied above.
    if set_timeline and count and active_end is not None and context is not None:
        scene = getattr(context, "scene", None)
        if scene is not None:
            try:
                scene.frame_start = start_frame
                scene.frame_end = max(active_end, start_frame)
                scene.frame_current = start_frame
            except Exception:  # noqa: BLE001
                pass
    return count
