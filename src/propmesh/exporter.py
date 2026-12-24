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


def mesh_to_glb_bytes(mesh: MeshData) -> bytes:
    """Serialize MeshData into a spec-compliant glTF 2.0 binary (.glb) payload."""
    pos = np.ascontiguousarray(mesh.vertices, dtype="<f4")
    norm = np.ascontiguousarray(mesh.normals, dtype="<f4")
    # Boost emissive vertex colors slightly so they pop in standard PBR viewers
    col_srgb = np.clip(mesh.colors + mesh.emissive[:, None] * 0.22, 0.0, 1.0)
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

    json_bytes = _pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)

    header = struct.pack("<4sII", b"glTF", 2, total_length)
    chunk_json = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk_bin = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
    return header + chunk_json + chunk_bin


def export_glb(mesh: MeshData, path: str | Path) -> Path:
    """Write MeshData to a binary glTF 2.0 (.glb) file."""
    out = Path(path)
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
