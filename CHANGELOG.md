# Changelog

This project uses a simple `major.minor.patch` version in `bl_info`.

## 0.16.0

- Animation Action names now zero-pad the animation index (e.g. `anim_004`,
  `anim_012`, `anim_100`) so Blender's alphabetical Action list sorts in numeric
  order. Consecutive emote animations (such as pre / idle / post) stay grouped.

## 0.15.0

- LMT import now sets the scene timeline (and each Action's own frame range) to
  the animation length, using the block's FrameCount so a held final pose is
  still covered. Matches the 3ds Max MT Framework tool's behavior. There is a
  "Set Timeline to Animation Length" import option (on by default) to disable it.

## 0.14.0

- Effect and glass materials (named `*A__`) are now always two-sided, fixing
  minor black artifacts on those surfaces for the newer model version.

## 0.13.0

- Added support for the newer model sub-format (MOD version 230) whose `.mrl`
  stores the albedo under a per-shader sampler hash. The albedo is now resolved
  structurally (first material property that points to a texture start) rather
  than by a hard-coded sampler hash, so it is independent of shader/version.
  Verified byte-identical to the previous read on all earlier models.
- Solid materials on MOD version 230 models are now backface-culled (they have
  double-walled geometry that shows black artifacts when two-sided). Older
  version 231 models remain two-sided.

## 0.12.0

- Made the albedo resolver tolerant of multiple `.mrl` sampler layouts, adding
  the first newer-format model. Older models read identically.

## 0.11.0

- Replaced positional material indexing with binding by material **name**: each
  mesh's MOD material name is matched to the `.mrl` material of the same name by
  hash (JAMCRC). This is independent of how a model orders its materials and
  fixes characters where the previous positional scheme bound the wrong
  textures.
- Outline materials are now identified by their `ol__` name prefix and rendered
  as dark, backface-culled inverted hulls.

## 0.1 - 0.10 (earlier development)

- Model import: geometry, skeleton, skin weights, UVs, and normals.
- Animation import from `.lmt`.
- Toon-style emission materials with outline meshes.
- Initial `.mrl` texture binding (positional; correct for some characters,
  superseded by name-based binding in 0.11.0).
