"""Quick self-tests, independent of the optional fixture download."""

import json
import math
import unittest
from pathlib import Path

from choose import choose
from composition import breaks, previous, safe


class Tests(unittest.TestCase):
    def test_protection(self):
        big = {"eye": [0, -2, 1.59], "aim": [0, 0, 1.29], "mm": 45}
        row = {"people": [{"id": "a", "at": [0, 0, 0]}]}
        self.assertFalse(safe(row, big))
        for sex in ["f", "female", "unknown"]:
            row["people"][0]["sex"] = sex
            self.assertFalse(safe(row, big))
        row["people"][0]["yaw"] = 65
        self.assertTrue(safe(row, big))
        row["people"][0]["yaw"] = 0
        row["people"][0]["sex"] = "m"
        self.assertTrue(safe(row, big))

    def test_history(self):
        a = dict(size=0.55, level=1.2, bearing=-36, positions={"p": 0.2, "q": 0.6})
        self.assertEqual(breaks(a, [a, a]), "size")
        self.assertEqual(breaks(dict(a, size=0.78), [a, a]), "level")
        self.assertEqual(breaks(dict(a, size=0.78, level=0.53), [a, a]), "bearing")
        self.assertEqual(breaks(dict(a, size=1.25), [a]), "jump")
        self.assertEqual(breaks(dict(a, positions={"p": 0.77, "q": 0.24}), [a]), "screen_order")
        self.assertFalse(breaks(dict(a, size=0.78, level=0.53, bearing=34), [a, a]))

    def test_demo(self):
        row = json.loads(Path("example/quiet.json").read_text())
        for heading in (row["people"][0]["yaw"], 0):
            row["people"][0]["yaw"] = heading
            result = choose(row, "example", None)
            self.assertEqual(len(result["choices"]), 6)
            for r in result["choices"]:
                c = r["camera"]
                self.assertEqual(c["motion"], "locked")
                x, y, _ = row["people"][0]["at"]
                angle = math.degrees(math.atan2(c["eye"][0] - x, y - c["eye"][1]))
                rel = abs((angle - heading + 180) % 360 - 180)
                if heading == 0:
                    self.assertTrue(abs(c["bearing"]) >= 56 or c["size"] <= 0.736)
                self.assertTrue(rel >= 56 or c["size"] <= 0.736)
                self.assertTrue(safe(row, c))
                self.assertEqual(previous(dict(row, previous=c))[0]["size"], c["size"])
                self.assertTrue(all(0 < v < 1 for v in c["head_xy"]))
            self.assertLess(result["seconds"], 20)


if __name__ == "__main__":
    unittest.main()
