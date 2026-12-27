import ast
import json
import unittest
from pathlib import Path

import numpy as np
import parts


class TestCards(unittest.TestCase):
    def test_all(self):
        paths = list(Path("cards").glob("*.part.json"))
        self.assertEqual(len(paths), 10)
        for expected in parts.specs():
            c = json.loads((Path("cards") / (expected["name"] + ".part.json")).read_text("utf8"))
            self.assertEqual(c, expected)
            self.assertEqual(c["module"], "parts.py")
            # Image space only. Reject scene geometry until world-space tests exist.
            self.assertFalse({"ground", "views", "stand", "size_m", "seat"} & set(c))
            call = ast.parse(c["call"], mode="eval").body
            a = getattr(parts, call.func.id)(ast.literal_eval(call.args[0]))
            if c["kind"] == "act":
                start = a(0.0)
                end = a(1.0)
                self.assertFalse(np.shares_memory(start, end))
                self.assertGreater(np.count_nonzero(start != end), 20000)
                a = a(0.55)
            self.assertEqual(a.shape, (1080, 1920, 3))
            self.assertEqual(a.dtype, np.uint8)
            self.assertGreater(float(a.std()), 20)
            del a


if __name__ == "__main__":
    unittest.main()
