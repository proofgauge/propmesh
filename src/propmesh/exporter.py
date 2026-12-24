"""Valid binary glTF 2.0 (.glb) and Wavefront (.obj/.mtl) exporters for propmesh."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

from .generator import MATERIALS, MeshData


def _srgb_to_linear(srgb: np.ndarray) -> np.ndarray:
    """Convert sRGB [0,1] vertex colors to linear RGB required by glTF 2.0 COLOR_0."""
    c = np.clip(srgb.astype(np.float32), 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _pad4(data: bytes, pad_byte: bytes) -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + pad_byte * (4 - rem)


# Artist-authored dielectric/metal and roughness proxies, not measured substances.
# Paint, stone, wood and glazing remain dielectric: no all-metallic shortcut.
_SURFACE_PBR = {
    "gunmetal": (0.9, 0.35), "concrete": (0.0, 0.85),
    "painted_steel": (0.0, 0.38), "vermilion": (0.0, 0.52),
    "granite": (0.0, 0.76), "container_red": (0.0, 0.55),
    "container_blue": (0.0, 0.55), "vending_red": (0.0, 0.36),
    "white_panel": (0.0, 0.42), "glass": (0.0, 0.18),
    "foliage": (0.0, 0.72), "solar_cell": (0.0, 0.28),
    "glow_cyan": (0.0, 0.32), "glow_warm": (0.0, 0.32),
    "glow_magenta": (0.0, 0.32), "glow_green": (0.0, 0.32),
    "wood_dark": (0.0, 0.74), "black": (0.0, 0.52),
    "regolith": (0.0, 0.92),
}


def _validate_surface_arrays(mesh: MeshData):
    pos, norm, colors, emit = map(np.asarray, (mesh.vertices, mesh.normals, mesh.colors, mesh.emissive))
    ids, faces = map(np.asarray, (mesh.material_ids, mesh.faces))
    n = len(pos) if pos.ndim else 0
    if (not n or n >= 0xffffffff or pos.shape != (n, 3) or norm.shape != pos.shape
            or colors.shape != pos.shape or emit.shape != (n,)
            or faces.ndim != 2 or faces.shape[1] != 3 or not len(faces)
            or ids.shape != (len(faces),)):
        raise ValueError("Invalid authored surface shapes")
    bound = np.finfo(np.float32).max
    for label, arr in (("position", pos), ("normal", norm), ("color", colors), ("emissive", emit)):
        if arr.dtype.kind not in "fiu" or not np.isfinite(arr).all():
            raise ValueError(f"Invalid real finite {label} array")
        if np.any(arr > bound) or np.any(arr < -bound):
            raise ValueError(f"{label} cannot be represented as float32")
    if (not np.issubdtype(faces.dtype, np.integer) or np.any(faces < 0)
            or np.any(faces >= n) or np.any(faces >= 0xffffffff)
            or not np.issubdtype(ids.dtype, np.integer)
            or np.any(ids < 0) or np.any(ids >= len(MATERIALS))
            or np.any((emit < 0) | (emit > 1)) or np.any((colors < 0) | (colors > 1))
            or not np.allclose(np.linalg.norm(norm.astype(np.float64), axis=1), 1.0, rtol=0, atol=1e-5)):
        raise ValueError("Invalid authored surface ranges or unit normals")


def _surface_groups(mesh: MeshData, linear_colors: np.ndarray):
    """Preserve material labels and uniform authored luminous faces.

    glTF COLOR_0 only multiplies base color; true emission needs its own
    material factor. Existing presets' luminous faces are uniform; reject
    unsupported gradients rather than silently approximating their emission.
    Weak stylized glazing accents (<= float32 .3) are not literal lights.
    """
    ids, faces = map(np.asarray, (mesh.material_ids, mesh.faces))
    emit, colors = map(np.asarray, (mesh.emissive, mesh.colors))
    buckets = {}
    for row, face in enumerate(faces):
        mid = int(ids[row])
        values = emit[face]
        if float(values.max()) > float(np.float32(.3)):
            if not np.all(values == values[0]) or not np.all(colors[face] == colors[face[0]]):
                raise ValueError("Surface mode requires uniform authored luminous triangles")
            e = float(values[0])
            factor = tuple(float(v) * e for v in linear_colors[face[0]])
        else:
            e, factor = 0.0, (0.0, 0.0, 0.0)
        buckets.setdefault((mid, e, factor), []).append(row)
    return [(key, faces[rows]) for key, rows in buckets.items()]


def _replace_surface_primitives(gltf: dict, mesh: MeshData, colors_linear: np.ndarray,
                                pos_bytes: bytes, norm_bytes: bytes, col_bytes: bytes) -> bytes:
    gltf["materials"] = []
    gltf["meshes"][0]["primitives"] = []
    gltf["bufferViews"] = gltf["bufferViews"][:3]
    gltf["accessors"] = gltf["accessors"][:3]
    chunks = [pos_bytes, norm_bytes, col_bytes]
    offset = sum(map(len, chunks))
    for (mid, e, factor), faces in _surface_groups(mesh, colors_linear):
        name = MATERIALS[mid][0]
        metal, rough = _SURFACE_PBR[name]
        mat = {
            "name": name if e == 0 else f"{name}_luminous_{len(gltf['materials'])}",
            "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                "metallicFactor": metal, "roughnessFactor": rough,
            },
            "extras": {"sourceMaterial": name, "authoredLuminous": e},
        }
        if e:
            mat["emissiveFactor"] = list(factor)
        mat_index = len(gltf["materials"])
        gltf["materials"].append(mat)
        raw = np.ascontiguousarray(faces.ravel(), dtype="<u4").tobytes()
        view_index = len(gltf["bufferViews"])
        gltf["bufferViews"].append({
            "buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": 34963,
        })
        accessor_index = len(gltf["accessors"])
        gltf["accessors"].append({
            "bufferView": view_index, "componentType": 5125,
            "count": int(faces.size), "type": "SCALAR",
        })
        gltf["meshes"][0]["primitives"].append({
            "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
            "indices": accessor_index, "material": mat_index, "mode": 4,
        })
        chunks.append(raw)
        offset += len(raw)
    gltf["buffers"][0]["byteLength"] = offset
    return b"".join(chunks)


def mesh_to_glb_bytes(mesh: MeshData, *, surface_materials: bool = False) -> bytes:
    """Serialize a GLB; opt-in surface materials preserve authored face labels."""
    if not isinstance(surface_materials, bool):
        raise ValueError("surface_materials must be a boolean")
    if surface_materials:
        _validate_surface_arrays(mesh)
    pos = np.ascontiguousarray(mesh.vertices, dtype="<f4")
    norm = np.ascontiguousarray(mesh.normals, dtype="<f4")
    # Legacy export boosts emissive colors, unlike opt-in true material emission.
    col_srgb = (mesh.colors if surface_materials else
                np.clip(mesh.colors + mesh.emissive[:, None] * 0.22, 0.0, 1.0))
    col_lin = np.ascontiguousarray(_srgb_to_linear(col_srgb), dtype="<f4")
    idx = np.ascontiguousarray(mesh.faces.ravel(), dtype="<u4")

    pos_bytes = _pad4(pos.tobytes(), b"\x00")
    norm_bytes = _pad4(norm.tobytes(), b"\x00")
    col_bytes = _pad4(col_lin.tobytes(), b"\x00")
    idx_bytes = _pad4(idx.tobytes(), b"\x00")

    off_pos = 0
    off_norm = off_pos + len(pos_bytes)
    off_col = off_norm + len(norm_bytes)
    off_idx = off_col + len(col_bytes)
    bin_blob = pos_bytes + norm_bytes + col_bytes + idx_bytes

    pos_min = [float(x) for x in pos.min(axis=0)]
    pos_max = [float(x) for x in pos.max(axis=0)]

    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "propmesh 1.0.0",
            "copyright": "MIT License - Commercial Use Permitted",
        },
        "scene": 0,
        "scenes": [{"name": mesh.preset, "nodes": [0]}],
        "nodes": [{"name": f"{mesh.preset}_seed_{mesh.seed}", "mesh": 0}],
        "materials": [
            {
                "name": "propmesh_props_pbr",
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": 0.42,
                    "roughnessFactor": 0.40,
                },
            }
        ],
        "meshes": [
            {
                "name": mesh.preset,
                "primitives": [
                    {
                        "attributes": {
                            "POSITION": 0,
                            "NORMAL": 1,
                            "COLOR_0": 2,
                        },
                        "indices": 3,
                        "material": 0,
                        "mode": 4,
                    }
                ],
            }
        ],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": off_pos, "byteLength": len(pos.tobytes()), "target": 34962},
            {"buffer": 0, "byteOffset": off_norm, "byteLength": len(norm.tobytes()), "target": 34962},
            {"buffer": 0, "byteOffset": off_col, "byteLength": len(col_lin.tobytes()), "target": 34962},
            {"buffer": 0, "byteOffset": off_idx, "byteLength": len(idx.tobytes()), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": int(pos.shape[0]),
                "type": "VEC3",
                "min": pos_min,
                "max": pos_max,
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": int(norm.shape[0]),
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": 5126,
                "count": int(col_lin.shape[0]),
                "type": "VEC3",
            },
            {
                "bufferView": 3,
                "componentType": 5125,
                "count": int(idx.shape[0]),
                "type": "SCALAR",
            },
        ],
    }

    if surface_materials:
        bin_blob = _replace_surface_primitives(gltf, mesh, col_lin, pos_bytes, norm_bytes, col_bytes)

    json_bytes = _pad4(json.dumps(gltf, separators=(",", ":"), allow_nan=not surface_materials).encode("utf-8"), b" ")
    total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)

    header = struct.pack("<4sII", b"glTF", 2, total_length)
    chunk_json = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk_bin = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
    return header + chunk_json + chunk_bin


def export_glb(mesh: MeshData, path: str | Path, *, surface_materials: bool = False) -> Path:
    """Write MeshData to a binary glTF 2.0 (.glb) file."""
    if not isinstance(surface_materials, bool):
        raise ValueError("surface_materials must be a boolean")
    out = Path(path)
    if surface_materials:
        raw = mesh_to_glb_bytes(mesh, surface_materials=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(mesh_to_glb_bytes(mesh))
    return out


def mesh_to_obj_mtl(mesh: MeshData, mtl_filename: str = "model.mtl") -> tuple[str, str]:
    """Serialize MeshData into Wavefront .obj and companion .mtl text."""
    obj_lines = [
        f"# propmesh 1.0.0 - {mesh.preset} (seed={mesh.seed})",
        f"# vertices={mesh.vertex_count} faces={mesh.face_count} parts={mesh.part_count}",
        f"mtllib {mtl_filename}",
        f"o {mesh.preset}",
    ]

    v = mesh.vertices
    c = mesh.colors
    n = mesh.normals
    for i in range(mesh.vertex_count):
        obj_lines.append(
            f"v {v[i, 0]:.5f} {v[i, 1]:.5f} {v[i, 2]:.5f} {c[i, 0]:.4f} {c[i, 1]:.4f} {c[i, 2]:.4f}"
        )
    for i in range(mesh.vertex_count):
        obj_lines.append(f"vn {n[i, 0]:.5f} {n[i, 1]:.5f} {n[i, 2]:.5f}")

    # Group faces by material_id for clean multi-material import
    used_mats = np.unique(mesh.material_ids)
    for mid in used_mats:
        mat_name = MATERIALS[int(mid)][0]
        obj_lines.append(f"g {mesh.preset}_{mat_name}")
        obj_lines.append(f"usemtl {mat_name}")
        mask = np.nonzero(mesh.material_ids == mid)[0]
        for fi in mask:
            a, b, d = int(mesh.faces[fi, 0]) + 1, int(mesh.faces[fi, 1]) + 1, int(mesh.faces[fi, 2]) + 1
            obj_lines.append(f"f {a}//{a} {b}//{b} {d}//{d}")

    mtl_lines = [f"# propmesh 1.0.0 material library for {mesh.preset}"]
    for name, kd, ks, ns, ke_s in MATERIALS:
        ke = (kd[0] * ke_s, kd[1] * ke_s, kd[2] * ke_s)
        mtl_lines.extend(
            [
                f"newmtl {name}",
                f"Ka {kd[0] * 0.15:.4f} {kd[1] * 0.15:.4f} {kd[2] * 0.15:.4f}",
                f"Kd {kd[0]:.4f} {kd[1]:.4f} {kd[2]:.4f}",
                f"Ks {ks[0]:.4f} {ks[1]:.4f} {ks[2]:.4f}",
                f"Ke {ke[0]:.4f} {ke[1]:.4f} {ke[2]:.4f}",
                f"Ns {ns:.1f}",
                "d 1.0",
                "illum 2",
                "",
            ]
        )

    return "\n".join(obj_lines) + "\n", "\n".join(mtl_lines)


def export_obj(mesh: MeshData, path: str | Path) -> tuple[Path, Path]:
    """Write Wavefront .obj and sibling .mtl files."""
    obj_path = Path(path)
    obj_path.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = obj_path.with_suffix(".mtl")
    obj_text, mtl_text = mesh_to_obj_mtl(mesh, mtl_filename=mtl_path.name)
    obj_path.write_text(obj_text, encoding="utf-8")
    mtl_path.write_text(mtl_text, encoding="utf-8")
    return obj_path, mtl_path
