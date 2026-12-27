import unittest
from copy import deepcopy

from dress import solve
from examples import bad, make
from optics import evaluate, prepare
from space import Refusal, check_space, hit, rules
from verify import audit, read_examples


class Placement(unittest.TestCase):
    def setUp(self):
        self.r = rules()

    def test_all(self):
        self.assertEqual(len(read_examples()), 25)
        for path, spec in read_examples():
            if path.name.startswith("room"):
                idx = int(path.stem[-2:])
                with self.subTest(i=idx):
                    self.assertEqual(spec, make(idx - 1))
                    result = solve(spec, idx)
                    self.assertEqual(result, solve(spec, idx))
                    self.assertEqual(audit(spec, result, self.r)[0], 3)

    def test_refusals(self):
        for s, k in zip(
            bad(), ["clearance", "collision", "clearance", "support", "reach"], strict=True
        ):
            a = solve(s)
            self.assertFalse(a["ok"])
            self.assertFalse(a["plans"])
            self.assertEqual(a["issues"][0]["rule"], k)

    def test_tamper(self):
        scene = make(0)
        q = solve(scene, 1)["plans"][0]
        for height in (-0.0001, 0.0001):
            data = deepcopy(q["objects"])
            next(v for v in data if v["id"] == "focus")["p"][2] += height
            with self.assertRaises(Refusal):
                check_space(scene["room"], q["actors"], data, self.r)
        screen = deepcopy(q["objects"])
        eye = q["camera"]["eye"]
        p = [(x + y) * 0.5 for x, y in zip(eye, q["actors"][0]["face"], strict=True)]
        screen.append(dict(id="screen", on="floor", p=[*p[:2], 0], size=[0.4, 0.4, 2.5], yaw=0))
        with self.assertRaisesRegex(Refusal, "head"):
            evaluate(
                q["camera"], q["actors"], screen, prepare(q["actors"], screen), scene["row"], self.r
            )

    def test_editable(self):
        for key, value in [
            ("reach", 0.15),
            ("frame_pad", 0.52),
            ("clearance", 1.6),
            ("front", 0.20),
            ("depth", 100),
            ("overlap", 1.1),
        ]:
            result = solve(make(0), 1, {**self.r, key: value})
            self.assertFalse(result["ok"], key)
        result = solve(make(1), 2, {**self.r, "talk_min": 1.7})
        self.assertFalse(result["ok"])
        self.assertEqual(result["issues"][0]["rule"], "talk")

    def test_schema(self):
        for key, value in [
            ("height", float("inf")),
            ("look", "Z"),
            ("pose", "other"),
            ("hold", {"R": "no"}),
            ("id", "A_seat"),
        ]:
            spec = make(0)
            spec["row"]["actors"][0][key] = value
            self.assertFalse(solve(spec)["ok"])
        scene = make(0)
        scene["objects"][1]["on"] = scene["objects"][1]["id"]
        self.assertEqual(solve(scene)["issues"][0]["rule"], "support")

    def test_reorder(self):
        self.assertNotEqual(solve(make(4), 9)["plans"], solve(make(4), 10)["plans"])

    def test_handedness(self):
        for i in [2, 4, 13]:
            for p in solve(make(i - 1), i)["plans"]:
                a = p["actors"][0]
                from space import point

                left = point(a["p"], a["yaw"], 1, 0, 0)
                for j, h in enumerate(a["hands"]):
                    side = sum((left[k] - a["p"][k]) * (h[k] - a["p"][k]) for k in [0, 1])
                    self.assertEqual(side > 0, j == 1)
                key = next(iter(a["hold"]))
                self.assertEqual(
                    next(v["p"] for v in p["objects"] if v["id"] == "focus"),
                    a["hands"][int(key == "L")],
                )

    def test_geometric_edges(self):
        box = (1, 1, 1, 2, 2, 2)
        self.assertTrue(hit([0, 1, 1], [1, 1, 1], box))
        self.assertFalse(hit([0, 0, 0], [0.999, 0.999, 0.999], box))
        self.assertTrue(hit([1.1, 1.1, 0], [1.1, 1.1, 3], box))
        self.assertFalse(hit([0.999, 1.1, 0], [0.999, 1.1, 3], box))


if __name__ == "__main__":
    unittest.main()
