# propmesh

[Blender Cycles 用の素材 56 種と画像出力](materials/README.md) · [確認用 ZIP](preview/materials-v1.zip) · [直し方](直し方.md)

**Commercial-use, MIT-licensed procedural 3D modular urban, architectural, and sci-fi props mesh generator** with valid **binary glTF 2.0 (`.glb`)** and **Wavefront (`.obj` + `.mtl`)** export, a CPU-only dark-studio turntable renderer, and a dark-mode local web studio.

Completes the `proofgauge` commercial-use procedural 3D `.glb` ecosystem alongside [citymesh](https://github.com/proofgauge/citymesh), [terramesh](https://github.com/proofgauge/terramesh), [floramesh](https://github.com/proofgauge/floramesh), and [mechmesh](https://github.com/proofgauge/mechmesh).

![propmesh turntable demo](docs/demo.gif)

## Features

- **100% Pure Python + NumPy + Pillow (CPU-only)** — no GPU, no Blender dependency, deterministic from any integer seed.
- **Commercial-Use Ready (MIT License)** — parametric hard-surface props with crisp outward normals, ribbed/fluted architectural detail, glowing emissive accents, and PBR-ready vertex colors.
- **Valid glTF 2.0 Binary (`.glb`) & Wavefront (`.obj` + `.mtl`)** — drag-and-drop into Blender, Unity, Unreal Engine, Godot, and Three.js.
- **6 Modular Prop Presets** — cyber streetlight, Japanese vending kiosk, 20-ft ISO shipping container, torii gate with stone lanterns, Martian solar/comms tower, and a sci-fi hydroponic pod.
- **Seeded variation** — accent colors, container paint, vending branding, weathering/grime and emissive accent hue shift.
- **Dark-Mode Local Web Studio (`propmesh studio`)** — turntable preview with sliders for Preset, Seed, Scale, Span, Detail Level, Weathering, Accent Hue, Camera Pitch and Azimuth, plus one-click `.glb`, `.obj`, and `.png` download.

## All 6 Prop Presets

![propmesh 3x2 proof sheet](docs/proof-sheet.png)

| Preset | Prop Class | Highlights |
| :--- | :--- | :--- |
| `cyber-streetlight` | Urban Furniture / Neon Infrastructure | Cantilevered futuristic streetlamp, glowing LED fixture, holographic signage bracket, junction box, neon pole strip |
| `vending-kiosk` | Japanese Street Retail / Kiosk | Two glowing drink vending machines with bottled rows, covered kiosk posts & roof, illuminated sign band, striped awning, bench |
| `shipping-container` | Industrial Logistics / 20-ft ISO | Corrugated ribbed walls, roof & end panels, 8 corner castings, twin door leaves with lock bars, hinges and handles |
| `torii-lantern` | Traditional Japanese Shrine Architecture | Vermilion Myojin torii with black bases and upturned kasagi, plaque strut, two carved stone toro lanterns with warm glowing cores, stone path |
| `mars-solar-tower` | Colonial Martian Power & Comms | Lattice mast on regolith pad, large tilted solar-concentrator dish with receiver, angled cobalt PV wings, comms relay mast & glowing beacon |
| `hydroponic-pod` | Sci-Fi Agriculture / Pressurized Pod | Ribbed transparent-look cylindrical pod on cradles, tiered grow trays with greenery, magenta grow-light strips, domed bulkheads & airlock |

## Quick Start

```bash
pip install -e .

# List presets
propmesh list

# Export a binary glTF 2.0 (.glb) ready for Blender / Unity / Unreal / Godot / Three.js
propmesh export --preset vending-kiosk --format glb -o kiosk.glb

# Export Wavefront .obj + .mtl (writes kiosk.obj and kiosk.mtl)
propmesh export --preset shipping-container --seed 7 --weathering 0.4 --format obj -o container.obj

# Render a dark-studio PNG preview
propmesh render --preset torii-lantern --azimuth 18 --pitch 10 -o torii.png

# Generate the 3x2 proof sheet or turntable demo GIF
propmesh sheet -o docs/proof-sheet.png
propmesh demo -o docs/demo.gif

# Launch the interactive dark-mode local studio
propmesh studio --port 8765
```

### Generator options

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `--preset` | `vending-kiosk` | One of the 6 preset keys |
| `--seed` | `42` | Deterministic RNG seed |
| `--scale` | `1.0` | Overall size multiplier (0.25–4.0) |
| `--span` | `1.0` | Arm / wing / width multiplier (0.5–2.0) |
| `--detail` | `1.0` | Tessellation / rib density (0.5–1.5) |
| `--weathering` | `0.0` | Grime / rust weathering amount (0–1) |
| `--hue` | `0.0` | Emissive accent hue shift (0–1 turns) |

## Python API

```python
from propmesh import generate_prop, export_glb, export_obj

mesh = generate_prop("hydroponic-pod", seed=42, detail=1.2, hue=0.1)
export_glb(mesh, "pod.glb")
export_obj(mesh, "pod.obj")
print(mesh.vertex_count, mesh.face_count, mesh.dimensions_m)
```

### Optional grouped GLB surface materials

The original GLB output remains the default and is unchanged for valid existing assets. For an opt-in grouped GLB with distinct surface proxies and actual glTF emission on uniformly luminous authored faces:

```bash
propmesh export --preset vending-kiosk --format glb --surface-materials -o kiosk-materials.glb
````

Python: `export_glb(mesh, "kiosk-materials.glb", surface_materials=True)`. This keeps all authored geometry and vertex base colors, grouping by source material and uniform strong luminous color; it does not make opaque glazing transparent or promise illumination of surrounding geometry in every viewer. Metallic/roughness values are artistic proxies, not measured materials. Mixed strong emissive triangles require a future emissive-texture implementation and are explicitly rejected. CLI/Python only; OBJ and local Studio retain their original output. See [evidence and constraints](docs/glb-surface-materials-20261225.md).


### Optional historical earthenware scene prop (Python / GLB)

An independent procedural domestic object inspired by ancient Egyptian desert-clay
vessels, with actual hollow geometry, a rounded lip, restrained hand-form variation,
and an optional generated tangent-space normal map:

```python
from pathlib import Path
from propmesh.earthenware import generate_earthenware_jar
from propmesh import export_glb
from propmesh.earthenware_pbr import mesh_to_earthenware_pbr_glb

jar = generate_earthenware_jar(seed=42, segments=160)
export_glb(jar, "jar-geometry.glb", surface_materials=True)
Path("jar-textured.glb").write_bytes(
    mesh_to_earthenware_pbr_glb(seed=42, segments=160, resolution=1024, desert_finish=True)
)
```

This is a scene asset, not a measured archaeological replica or usable ceramic vessel.
All dimensions and surface parameters are artist-authored; the primary visual
reference and actual comparison are documented in
[the research notes](docs/earthenware-desert-finish-20261225.md).
The six existing presets, render defaults and CLI/Studio are unchanged; import
the exported jar GLB in a compatible DCC (actual Blender import tested).
Normal textures encode relief rather than painted light/shadow; 512 / 1024 /
2048 texture options have different CPU and memory costs. No claim of
independent photographic quality acceptance.

## Importing into 3D Engines & DCC Tools

Every `.glb` uses standard right-handed **Y-up** coordinates in meters, centered on X/Z and ground-aligned at `y = 0`, with per-vertex `POSITION`, `NORMAL`, and linear `COLOR_0`:

- **Blender**: `File → Import → glTF 2.0 (.glb/.gltf)`. Plug the `Attribute` node (`COLOR_0`) into the Principled BSDF *Base Color*; for glow, also drive *Emission Color* from it. For `.obj`, import with `Wavefront (.obj)` — materials come from the sibling `.mtl`.
- **Unity**: Drag the `.glb` into `Assets/` (with `glTFast` or `UniGLTF`), or drop the `.obj` + `.mtl` directly. Use a vertex-color lit shader to show `COLOR_0`.
- **Unreal Engine**: Drag the `.glb` into the Content Browser (native glTF importer) and set **Vertex Color Import Option → Replace**; multiply Vertex Color into Base Color / Emissive in the material.
- **Godot 4**: Drop the `.glb` into `res://` — Godot imports vertex colors and normals natively; enable *Vertex Color → Use as Albedo* on the material.
- **Three.js**: Load with `GLTFLoader`; `material.vertexColors` is enabled automatically by glTF `COLOR_0`. For bloom on emissive accents, add an `UnrealBloomPass`.

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

## License

MIT License — see [LICENSE](LICENSE). Free for personal and commercial projects.
