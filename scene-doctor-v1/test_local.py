"""Integration tests for boundary values, hidden solids and native glTF tracks."""

import json, struct, tempfile, unittest
from pathlib import Path
import numpy as np
from fixtures import room, save_glb
from inspect_scene import check
from glb import read


def native(path):
    # Carry only the mesh, a glTF camera and one LINEAR node animation.
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20 : 20 + n])
    data = bytearray(b[n + 28 :])
    g.pop("extras")
    g["cameras"] = [
        {
            "type": "perspective",
            "perspective": {"yfov": 0.62, "znear": 0.02, "zfar": 300},
        }
    ]
    g["scenes"][0]["nodes"].append(len(g["nodes"]))
    g["nodes"].append({"camera": 0, "translation": [0, 1, 5.12]})
    a = len(g["accessors"])
    for kind, values in [
        ("SCALAR", [0, 0.5, 1]),
        ("VEC3", [[0, 0, 0], [0.4, 0, 0], [0, 0, 0]]),
    ]:
        v = np.array(values, dtype="<f4")
        k = len(g["bufferViews"])
        g["bufferViews"].append(
            dict(buffer=0, byteOffset=len(data), byteLength=v.nbytes)
        )
        data.extend(v.tobytes())
        acc = dict(bufferView=k, type=kind, count=3, componentType=5126)
        if kind == "SCALAR":
            acc.update(min=[0], max=[1])
        g["accessors"].append(acc)
    i = next(j for j, r in enumerate(g["nodes"]) if r.get("name") == "A-footL")
    g["animations"] = [
        dict(
            samplers=[dict(input=a, output=a + 1, interpolation="LINEAR")],
            channels=[dict(sampler=0, target=dict(node=i, path="translation"))],
        )
    ]
    g["buffers"][0]["byteLength"] = len(data)
    h = json.dumps(g, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 4)
    path.write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(h) + len(data), len(h), 0x4E4F534A)
        + h
        + struct.pack("<II", len(data), 0x004E4942)
        + data
    )


class TestLocal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "data.glb"

    def tearDown(self):
        self.temp.cleanup()

    def test_floor(self):
        for gap in (-6, -5, -4, 0, 4, 5, 6):
            model = room(873)
            for p in model.parts:
                if p.node == "goblet":
                    p.p[:, 2] += 0.699 + 0.001 * gap - p.p[:, 2].min()
            save_glb(model, self.path)
            result, v = check(self.path)
            violations = [
                q for q in result["findings"] if q["code"] in ("FLOAT", "SINK")
            ]
            self.assertEqual(bool(violations), abs(gap) > 5)
        self.assertFalse(
            [
                q
                for q in check(self.path, overrides={"floor_mm": 6.5})[0]["findings"]
                if q["code"] == "FLOAT"
            ]
        )

    def test_hidden(self):
        save_glb(room(8111), self.path)
        report, view = check(self.path)
        self.assertEqual(
            sum(x.visible for x in view.parts if x.name.startswith("store-")), 0
        )
        self.assertFalse(report["findings"])

    def test_occluded_blind_pair(self):
        scene = room(8015, "PROP_HIT")
        scene.tag("screen", "backdrop")
        scene.block([-0.971, -1.053, 0.377], 0.99, 0.115, 0.982, "5d3222")
        save_glb(scene, self.path)
        report, _ = check(self.path)
        self.assertNotIn("PROP_HIT", [h["code"] for h in report["findings"]])

    def test_animation(self):
        save_glb(room(8817), self.path)
        native(self.path)
        a, _, _, _, _ = read(self.path)
        b, _, cam, meta, _ = read(self.path, frame=12)
        get = lambda items: next(p for p in items if p.name == "A-footL")
        self.assertAlmostEqual(float(get(b).c[0] - get(a).c[0]), 0.4, 5)
        self.assertAlmostEqual(cam["eye"][1], -5.12, 5)
        self.assertEqual(len(meta["frames"]), 25)
        side = self.path.with_suffix(".json")
        side.write_text(json.dumps(dict(planted=[["A-footL", 0, 24]])))
        report, _ = check(self.path, side)
        issue = next(h for h in report["findings"] if h["code"] == "SLIDE")
        self.assertAlmostEqual(issue["value"], 400, 3)
        self.assertEqual(issue["frame"], 12)

    def test_bad_file(self):
        self.path.write_bytes(b"bad " * 30)
        with self.assertRaises(ValueError):
            check(self.path)


if __name__ == "__main__":
    unittest.main()
