"""Offline regression tests. The core requires only Python's standard library."""

import csv
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from acoustics import speech, room_data, db_ceiling
from contact import ACTIONS
from motions import scene
from spot import spot, run, catalogue
from trial import synthetic, thirty, retime


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = catalogue("examples/bank")

    def plan(self, s):
        return spot(s, self.bank, "examples")

    def test_thirty(self):
        with TemporaryDirectory() as d:
            t = thirty(Path(d))
            self.assertEqual(t["correct"], 30)
            self.assertLessEqual(t["max_delay_frames_24"], 1.0)

    def test_piecewise(self):
        with TemporaryDirectory() as d:
            self.assertEqual(retime(Path(d)), 24)

    def test_no_answer_in_tracks(self):
        for action in ACTIONS[:6]:
            _, s = synthetic(action, 0)
            self.assertNotIn("action", s["tracks"][0])
            self.assertNotIn("free", s["tracks"][0])
            self.assertNotIn("events", s)

    def test_camera_pan_distance(self):
        s = scene(0)
        a = self.plan(s)["cues"]
        self.assertEqual([c["pan"] < 0 for c in a], [False, True, False, True])
        for c in a:
            self.assertAlmostEqual(1.0, c["left"] ** 2 + c["right"] ** 2, places=5)
        s["camera"]["eye"][2] = 9.0
        b = self.plan(s)["cues"]
        self.assertTrue(all(x["base_db"] > y["base_db"] for x, y in zip(a, b)))

    def test_rebound_across_frames(self):
        q = self.plan(scene(3))["cues"]
        self.assertEqual(sum(e["action"] == "drop" for e in q), 12)
        for target in (33.20126, 76.75477, 124.43405):
            self.assertLess(min(abs(x["frame24"] - target) for x in q), 0.001)

    def test_room_absorption_and_size(self):
        a = room_data({"preset": "tomb"})
        b = room_data({"preset": "tomb", "walls": "cloth"})
        c = room_data({"preset": "tomb", "size_m": [9, 9, 7]})
        self.assertGreater(a["rt60_s"], b["rt60_s"])
        self.assertGreater(c["rt60_s"], a["rt60_s"])
        self.assertLess(room_data({"preset": "garden"})["rt60_s"], b["rt60_s"])
        with self.assertRaises(ValueError):
            room_data({"preset": "tomb", "walls": [0.4, 0.3, 0.2, 2.0]})

    def test_quiet_repeats(self):
        s = scene(0)
        s.pop("tracks")
        s["events"] = [
            dict(
                frame=24 + j,
                actor="hand",
                target="bench",
                action="hit",
                materials=["wood", "stone"],
                strength=0.12,
            )
            for j in range(8)
        ]
        cues = self.plan(s)["cues"]
        self.assertEqual(sum(q["status"] == "play" for q in cues), 1)
        self.assertTrue(all(q["reason"] == "small_or_crowded" for q in cues[1:]))

    def test_voice_file_and_numeric_ducking(self):
        spans = speech("examples/utterance.wav")
        self.assertTrue(1 <= len(spans) <= 2)
        s = scene(1)
        a = self.plan(s)["cues"]
        s.pop("voice_wav")
        b = self.plan(s)["cues"]
        self.assertEqual([q["duck_db"] < 0 for q in a], [False, False, False, True, True, False])
        for x, y in zip(a, b):
            self.assertEqual(x["voice_overlap_s"] > 0, x["duck_db"] < 0)
            self.assertAlmostEqual(x["level_db"] - y["level_db"], x["duck_db"], places=3)

    def test_event_boundary(self):
        s = scene(0)
        s["voice"] = [[0, 1, -19]]
        self.assertEqual(self.plan(s)["cues"][0]["duck_db"], 0.0)

    def test_swept_pair_without_hit(self):
        _, s = synthetic("hit", 1)
        for row in s["tracks"][0]["samples"]:
            row[2] += 0.044
        self.assertEqual(self.plan(s)["cues"], [])

    def test_swept_pair_with_hit(self):
        _, s = synthetic("hit", 2)
        a = s["tracks"][0]
        a["samples"] = [
            [0, -0.71, 0, 0, 0, 0, 0],
            [12, -0.181, 0, 0, 0, 0, 0],
            [13, 0.181, 0, 0, 0, 0, 0],
            [20, 0.71, 0, 0, 0, 0, 0],
        ]
        t = (12 + (0.181 - 2 * a["radius_m"]) / 0.362) / s["fps"]
        self.assertGreater(min(abs(row[1] - row[4]) for row in a["samples"]), 2 * a["radius_m"])
        self.assertAlmostEqual(self.plan(s)["cues"][0]["time_s"], t, places=6)

    def test_jitter_hysteresis(self):
        _, s = synthetic("place", 0)
        a = s["tracks"][0]
        for row in a["samples"]:
            if row[0] > 24:
                row[2] += 0.0027 * (int(row[0]) % 2)
        r = self.plan(s)["cues"]
        self.assertEqual([x["action"] for x in r], ["place"])

    def test_step_opt_in_and_missing(self):
        with TemporaryDirectory() as d:
            p = run("examples/notes.json", "examples/bank", d, "examples/events.csv")
            q = p["cues"]
            self.assertEqual(p["missing"], ["hit__copper__stone.wav"])
            self.assertEqual(q[-1]["reason"], "無い")
            self.assertEqual([c["status"] for c in q if c["action"] == "step"], ["skip", "play"])
            self.assertIsNone(q[2]["level_db"])
            with Path(d, "cues.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(json.loads(Path(d, "cues.json").read_text()), p)
            self.assertEqual([r["time_s"] for r in rows], [str(r["time_s"]) for r in q])

    def test_inputs_not_modified(self):
        for i in range(4):
            s = scene(i)
            copy = deepcopy(s)
            x = self.plan(s)
            self.assertEqual(s, copy)
            self.assertEqual(x, self.plan(copy))
            self.assertTrue(1 <= sum(c["focus"] for c in x["cues"]) <= 2)

    def test_invalid_inputs(self):
        for key, value in [("fps", 0), ("frames", 0), ("retime", [[0, 0], [20, 20], [168, 18]])]:
            s = scene(0)
            s[key] = value
            with self.assertRaises(ValueError):
                self.plan(s)
        for k, val in [
            ("materials", ["../out", "wood"]),
            ("radius_m", -1),
            ("mass_kg", float("nan")),
            ("samples", [[0, 0, 0, 0], [0, 1, 0, 0]]),
            ("plane", dict(normal=[0, 0, 0], origin=[0, 0, 0])),
        ]:
            s = scene(0)
            s["tracks"][0][k] = val
            with self.assertRaises(ValueError):
                self.plan(s)

    def test_level_bounds(self):
        a = [-57, -1, -10, -38, -50, -12, -30]
        y = db_ceiling(a)
        self.assertTrue(all(u <= v for u, v in zip(y, a)))
        self.assertLessEqual(max(abs(u - v) for u, v in zip(y, y[1:])), 5)
        for i in range(4):
            p = self.plan(scene(i))["envelope"]
            self.assertLessEqual(max(abs(u["limited_db"] - v["limited_db"]) for u, v in zip(p, p[1:])), 6)

    def test_no_file_fallback(self):
        s = scene(0)
        p = spot(s, {"hit__bronze__iron.wav"})
        self.assertTrue(all(x["status"] == "missing" and x["level_db"] is None for x in p["cues"]))

    def test_time_seconds(self):
        s = scene(2)
        s["tracks"] = []
        s["events"] = [
            dict(time_s=0.42, actor="A", target="B", action="hit", materials=["wood", "stone"])
        ]
        self.assertAlmostEqual(spot(s, self.bank, stretch=1.25, offset=2.0)["cues"][0]["time_s"], 2.525)


if __name__ == "__main__":
    unittest.main()
