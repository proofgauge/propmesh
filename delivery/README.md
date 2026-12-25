# Propmesh retained jar delivery
- Download the entire `delivery/` folder, then run `python assemble.py` (Python 3.8+; verifies and rejoins split files offline).
- Open `jar-delivery/jar.glb` for the actual mesh (metres, glTF Y-up), or `jar-delivery/jar.blend` in Blender 4.3.2 for the retained mixed material.
- Dimensions (Blender X/Y/Z, metres): 0.187184304 × 0.188612327 × 0.239763454; see `dimensions.json`.
- GLB UV0 = original, UV1 = outer, UV2 = inner; GLB is geometry/UV/masks, not the full Blender shader.
- `textures/{outer,inner}-basecolor-srgb.png` = ordinary RGB; `*-clay-rgb-roughness.png` = linear RGB + roughness alpha (16-bit); `*-height.png` = linear 16-bit height, metres = (value − 0.5) × 0.002.
- Keep `textures/` beside `jar.blend`. Generator: `blender -b --python source/generate_original.py -- source output.png 640` from the assembled folder (Blender with NumPy/SciPy); `export_delivery.py` exports to an existing empty folder.
- `verification.png` is a fresh actual 640 render; `verification.json` records reopen/UV/dimensions. All published parts are ≤7.5 MB.
- Own procedural model, maps and code: MIT (see assembled LICENSE); museum reference photographs are not included.
