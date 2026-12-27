"""Export a single pose with self-contained glTF 2.0 materials."""

import argparse
import json
import struct
from collections import defaultdict
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from letters import DEFAULTS as SCRIPTS
from letters import STYLES, prepare
from objects import DEFAULTS, make


def y_up(v):
    return v[:, [0, 2, 1]] * [1.0, 1.0, -1.0]


class GLB:
    def __init__(self, scene, progress=1.0):
        self.data = bytearray()
        self.doc = d = {
            "asset": {"version": "2.0", "generator": "Writing surfaces 1"},
            "scene": 0,
            "scenes": [{"nodes": []}],
            "accessors": [],
            "bufferViews": [],
            "meshes": [],
            "materials": [],
            "nodes": [],
            "textures": [],
            "images": [],
        }
        self.materials = {}
        self.progress = progress
        grouped = defaultdict(lambda: defaultdict(list))
        for p in scene.parts:
            grouped[p.name][p.mat].append(p)
        for name, groups in grouped.items():
            primitives = []
            for material, parts in groups.items():
                p, n, t, uv = [
                    np.concatenate([getattr(i, k) for i in parts])
                    for k in ["p", "n", "t", "uv"]
                ]
                offsets = np.cumsum([0] + [len(i.p) for i in parts])
                idx = np.concatenate(
                    [i.f + offset for i, offset in zip(parts, offsets)]
                )
                a, b, c = p[idx].transpose(1, 0, 2)
                if (np.linalg.norm(np.cross(b - a, c - a), axis=1) < 1e-10).any():
                    raise ValueError("Zero area in " + name)
                attrs = {
                    "POSITION": self.attr(y_up(p) * 0.001, "VEC3", True),
                    "NORMAL": self.attr(y_up(n), "VEC3"),
                    "TANGENT": self.attr(
                        np.column_stack([y_up(t), -np.ones(len(t))]), "VEC4"
                    ),
                    "TEXCOORD_0": self.attr(uv, "VEC2"),
                }
                primitives.append(
                    {
                        "attributes": attrs,
                        "indices": self.attr(idx.ravel(), "SCALAR"),
                        "material": self.material(material),
                    }
                )
            d["scenes"][0]["nodes"].append(len(d["nodes"]))
            d["nodes"].append({"name": name, "mesh": len(d["meshes"])})
            d["meshes"].append({"name": name, "primitives": primitives})
        self.pad()
        d["buffers"] = [{"byteLength": len(self.data)}]

    def pad(self):
        self.data.extend(b"\0" * (-len(self.data) % 4))

    def block(self, data, target=None):
        self.pad()
        views = self.doc["bufferViews"]
        item = {"buffer": 0, "byteOffset": len(self.data), "byteLength": len(data)}
        if target:
            item["target"] = target
        views.append(item)
        self.data.extend(data)
        return len(views) - 1

    def attr(self, a, kind, bounds=False):
        if kind == "SCALAR":
            code, dt = (5123, "<u2") if a.max() < 65535 else (5125, "<u4")
        else:
            code, dt = 5126, "<f4"
        a = np.ascontiguousarray(a, dtype=dt)
        if not np.isfinite(a).all():
            raise ValueError("Invalid coordinate")
        spec = {
            "componentType": code,
            "count": len(a),
            "type": kind,
            "bufferView": self.block(a.tobytes(), 34963 if kind == "SCALAR" else 34962),
        }
        if bounds:
            spec.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        self.doc["accessors"].append(spec)
        return len(self.doc["accessors"]) - 1

    def image(self, key, rgb, quality):
        stream = BytesIO()
        Image.fromarray(rgb).save(
            stream, "JPEG", quality=quality, subsampling=0, optimize=True
        )
        idx = len(self.doc["images"])
        self.doc["images"].append(
            {
                "name": key,
                "bufferView": self.block(stream.getvalue()),
                "mimeType": "image/jpeg",
            }
        )
        self.doc["textures"].append({"source": idx})
        return idx

    def material(self, m):
        if m in self.materials:
            return self.materials[m]
        i = len(self.materials)
        self.materials[m] = i
        pbr = {
            "baseColorTexture": {
                "index": self.image(
                    m.name + "_color",
                    m.at(self.progress),
                    94 if m.clock is not None else 85,
                )
            },
            "roughnessFactor": m.roughness,
            "metallicFactor": m.metallic,
        }
        self.doc["materials"].append(
            {
                "name": m.name,
                "pbrMetallicRoughness": pbr,
                "doubleSided": True,
                "normalTexture": {
                    "index": self.image(m.name + "_normal", m.normal, 86),
                    "scale": 0.88,
                },
            }
        )
        return i

    def write(self, path):
        data = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        data += b" " * (-len(data) % 4)
        length = 28 + len(data) + len(self.data)
        if length > 20_000_000:
            raise ValueError("GLB size limit exceeded")
        with open(path, "xb") as fp:
            fp.write(struct.pack("<4s4I", b"glTF", 2, length, len(data), 0x4E4F534A))
            fp.write(data)
            fp.write(struct.pack("<2I", len(self.data), 0x004E4942))
            fp.write(self.data)
        print(path.name, length, len(self.doc["meshes"]), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=[*DEFAULTS, "tools"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--text", type=Path)
    parser.add_argument("--lang", choices=SCRIPTS)
    parser.add_argument("--style", choices=STYLES)
    for name, value in [
        ("open", 1.0),
        ("offset", 0.5),
        ("turn", 0.0),
        ("progress", 1.0),
        ("age", 0.47),
    ]:
        parser.add_argument("--" + name, type=float, default=value)
    parser.add_argument("--seed", type=int, default=2)
    parser.add_argument("--sealed", action="store_true")
    parser.add_argument("--page", type=int, default=0)
    args = parser.parse_args()
    try:
        for k in ("open", "offset", "turn", "progress", "age"):
            if not 0 <= getattr(args, k) <= 1:
                raise ValueError(k + " outside [0,1]")
        if args.seed < 0:
            raise ValueError("Seed cannot be negative")
        if args.sealed and args.kind != "letter":
            raise ValueError("Only a letter takes a seal")
        if (args.page or args.turn) and args.kind != "codex":
            raise ValueError("Only a book has pages")
        if args.kind == "tools":
            if args.text or args.style or args.lang:
                raise ValueError("Tools do not take text")
            scene = make("tools")
        else:
            if not args.text:
                raise ValueError("Supply --text")
            code, font = DEFAULTS[args.kind]
            lang = args.lang or (STYLES[args.style][0] if args.style else code)
            style = args.style or (font if code == lang else SCRIPTS[lang])
            pages = prepare(args.text.read_bytes().decode("utf-8"), lang, style)
            scene = make(
                args.kind,
                pages,
                style,
                args.age,
                args.seed,
                args.open,
                args.offset,
                args.page,
                args.turn,
                args.sealed,
            )
        GLB(scene, args.progress).write(args.output)
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
