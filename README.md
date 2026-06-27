# MT Framework (MOD/LMT) Importer for Blender

A Blender add-on for importing Capcom MT Framework character assets: `.mod`
models and `.lmt` animations, with textures bound from the `.mrl` material file.

## Features

- Geometry, skeleton, skin weights, UVs, and normals from `.mod` models
- Skeletal animation from `.lmt` files. On import, the scene timeline (and each
  Action's own range) is set to the animation's length, matching the 3ds Max
  MT Framework tool. This can be turned off in the import options.
- Automatic material and texture binding from the `.mrl`, including toon-style
  emission materials and dark inverted-hull outlines
- Two `.mod` generations supported (version 231 and version 230) with no manual
  setup; the texture binding resolves by material name, so it is independent of
  how each character orders its materials

## Requirements

- Blender 3.0 or newer

## Installation

1. Download or clone this repository.
2. Zip the `mt_framework_import` folder (the folder, not its contents), or copy
   it directly into your Blender add-ons directory.
3. In Blender: Edit > Preferences > Add-ons > Install, pick the zip, then enable
   "MT Framework (MOD/LMT) Importer".

## Usage

- File > Import > MT Framework Model (`.mod`) to import a model.
- File > Import > MT Framework Animation (`.lmt`) to import animation onto a
  previously imported skeleton.

Textures are loaded from the `.mrl` next to the `.mod` plus the texture images
(for example `.png`) extracted into the same folder. If the images are missing,
the model still imports; the materials just have no image.

## Notes and limitations

- Textures must already be extracted to image files alongside the model. This
  add-on does not convert `.tex`.
- Effect and glass materials (named `*A__`) are left two-sided. They are still
  rendered as opaque emission; full alpha blending is not yet implemented.
- Backface culling for solid materials is enabled for the newer model version
  that needs it and left off for the older one. If a model shows black artifacts
  on a solid surface, toggle Backface Culling on that material in Material
  Properties > Settings.
- IK rigs are not imported.

## Credits

- Add-on, Python port, and `.mrl` material/texture reverse-engineering:
  **axestyra**.
- The original **MT Framework Import Tool** for 3ds Max, which this port's
  model/skeleton/animation reading is based on, was written by **Lukas Cone**
  (PredatorCZ). That tool handled geometry, skeleton, and animation; the
  material and texture binding in this add-on is separate reverse-engineering
  work. The original MaxScript is not redistributed in this repository; please
  refer to its author's own releases for it.

## License

GNU General Public License v3.0 or later (GPL-3.0-or-later). See
[LICENSE](LICENSE).

Blender add-ons use Blender's GPL-licensed Python API and are distributed under
a GPL-compatible license for that reason.
