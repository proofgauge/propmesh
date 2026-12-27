"""File checks, preserving case and all input boundaries."""

import csv
import json
import struct
import unittest
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from geometry import grid
from letters import STYLES, Lettering, glyph, prepare
from objects import DEFAULTS, make, scroll_points
from surface import paper

HERE = Path(__file__).resolve().parent
ASSETS = (*DEFAULTS, "sealed", "tools")


def unpack(path):
    raw = path.read_bytes()
    magic, v, length, js, tag = struct.unpack_from("<4s4I", raw)
    if (magic, v, length, tag) != (
        b"glTF",
        2,
        len(raw),
        0x4E4F534A,
    ) or length > 20_000_000:
        raise ValueError("Invalid header or oversize GLB")
    doc = json.loads(raw[20 : 20 + js])
    n, kind = struct.unpack_from("<2I", raw, 20 + js)
    data = raw[28 + js :]
    if kind != 0x004E4942 or n != len(data) or doc["buffers"] != [{"byteLength": n}]:
        raise ValueError("Invalid binary chunk")
    return doc, data


def extract(doc, data, view):
    v = doc["bufferViews"][view]
    i = v["byteOffset"]
    n = v["byteLength"]
    if i % 4 or i + n > len(data):
        raise ValueError("Invalid view")
    return data[i : i + n]


def check(path):
    doc, data = unpack(path)
    for img in doc["images"]:
        if "uri" in img:
            raise ValueError("External link")
        im = Image.open(BytesIO(extract(doc, data, img["bufferView"])))
        if im.format != "JPEG" or im.getexif():
            raise ValueError("Map metadata")
        im.load()

    def read(i):
        a = doc["accessors"][i]
        size = {"VEC3": 3, "VEC2": 2, "VEC4": 4, "SCALAR": 1}[a["type"]]
        arr = np.frombuffer(
            extract(doc, data, a["bufferView"]),
            dtype={5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]],
        )
        if not np.isfinite(arr).all():
            raise ValueError("Non-finite coordinate")
        return arr.reshape(a["count"], size)

    faces = 0
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            a = prim["attributes"]
            p, n, t, uv = [
                read(a[k]) for k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0")
            ]
            idx = read(prim["indices"]).reshape(-1, 3)
            if idx.max() >= len(p) or len({len(p), len(n), len(t), len(uv)}) != 1:
                raise ValueError("Index range")
            if not np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-5):
                raise ValueError("Invalid normals")
            if np.max(abs(np.sum(n * t[:, :3], axis=1))) > 1e-5:
                raise ValueError("Tangent frame")
            if p[:, 1].min() < -1e-6:
                raise ValueError("Below ground")
            faces += len(idx)
    return [
        path.stem,
        path.stat().st_size,
        len(doc["meshes"]),
        faces,
        len(doc["images"]),
    ]


class Checks(unittest.TestCase):
    def test_gltf(self):
        with (HERE / "objects.csv").open() as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual([r[0] for r in rows], list(ASSETS))
        for row in rows:
            path = HERE / "assets" / (row[0] + ".glb")
            self.assertEqual(row[:5], list(map(str, check(path))))

    def test_input(self):
        text = "  Η\r\nΑ\n\fΒ  \f"
        self.assertEqual("\f".join(prepare(text, "grc", "uncial")), text)
        for style, (lang, forms) in STYLES.items():
            for ch in forms:
                self.assertTrue(glyph(ch, style)[1])
            self.assertRaises(ValueError, prepare, "@", lang, style)
        for wrong in ("a", "aAΛ", "γ", "Ω0", "\ufeffΩ"):
            self.assertRaises(ValueError, prepare, wrong, "grc", "uncial")
        self.assertRaises(ValueError, prepare, "Α", "la", "uncial")
        self.assertRaises(ValueError, make, "papyrus", ("Η", "Δ"), "papyrus")
        self.assertRaises(ValueError, make, "codex", ("Η",), "uncial", page=1)
        self.assertRaises(
            ValueError,
            Lettering,
            "Α" * 999,
            "uncial",
            2,
            800,
            400,
            (0.0, 0.0, 1.0, 1.0),
        )

    def test_ink(self):
        x = paper("letter", "I I I", "capital", 0.51, 9)
        prev = 0
        for t in np.linspace(0, 1, 9):
            n = np.any(x.at(t) != x.base, axis=-1).sum()
            self.assertTrue(n > prev or t == 0)
            prev = n
        self.assertTrue(np.array_equal(x.at(0), x.base))
        self.assertTrue(np.array_equal(x.at(1), x.color))
        for style, direction, ch in [
            ("square", -1, "א"),
            ("aramaic", -1, "א"),
            ("uncial", 1, "Δ"),
            ("capital", 1, "X"),
            ("papyrus", 1, "Ω"),
        ]:
            obj = Lettering(ch + " " + ch, style, 7, 520, 380, (0.1, 0.1, 0.9, 0.9))
            ink, order = obj.layers()
            start = order == order.min()
            stop = order == order[order < 65535].max()
            self.assertGreater(
                (np.where(stop)[1].mean() - np.where(start)[1].mean()) * direction, 5
            )

    def test_roll(self):
        for k in ("papyrus", "skin"):
            for progress in np.linspace(0, 1, 11):
                for offset in (0, 0.5, 1):
                    p = scroll_points(k, *grid(266, 12), progress, offset, 2, 0.47)
                    self.assertTrue(np.isfinite(p).all())
                    self.assertGreater(np.min(p[:, :, 2]), 0)
                    self.assertGreater(np.max(p[:, :, 2]), 8)

    def test_reading(self):
        from readback import rows

        result = list(rows())
        with (HERE / "characters.csv").open(encoding="utf-8") as f:
            self.assertEqual(list(csv.reader(f))[1:], result)
        self.assertTrue(result and all(row[-1] == "OK" for row in result))


if __name__ == "__main__":
    unittest.main()
