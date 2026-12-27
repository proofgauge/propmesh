"""Measure isolated brightness reversals at two scales and single-frame jumps."""

import numpy as np
from pathlib import Path
import json, subprocess


def metrics(y):
    count, h, w = y.shape
    assert count == 120
    diff = np.array([np.abs(y[j].astype("f") - y[j - 1]).mean() for j in range(count)])
    p = np.pad(y, ((0, 0), (0, -h % 24), (0, -w % 24)), mode="edge")
    flashes = 0
    peak = 0
    for step, limit in ((24, 52), (8, 64)):
        b = p.reshape(count, -1, step, p.shape[2] // step, step).mean((2, 4))
        a = b - np.roll(b, 1, axis=0)
        c = b - np.roll(b, -1, axis=0)
        turn = np.where(a * c > 0, np.minimum(abs(a), abs(c)), 0.0)
        flashes += np.count_nonzero(turn > limit)
        peak = max(peak, float(turn.max()))
    jumps = 0
    for j in range(count):
        outer = np.abs(y[(j + 1) % count].astype("f") - y[j - 1]).mean()
        jumps += min(diff[j], diff[(j + 1) % count]) > max(
            1.9 * np.median(diff), 1.5 * outer
        )
    return dict(
        frames=count,
        jumps=int(jumps),
        flashes=int(flashes),
        peak_block_reversal=round(peak, 4),
        max_delta=round(float(diff.max()), 5),
        min_delta=round(float(diff.min()), 5),
    )


def inspect(target):
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", target]
        )
    )["streams"]
    assert len(info) == 1
    s = info[0]
    assert s["r_frame_rate"] == "24/1" and float(s["duration"]) == 5.0
    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            target,
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ]
    )
    return metrics(np.frombuffer(buf, "B").reshape(-1, s["height"], s["width"]))


def score(y, key, out):
    a, b = metrics(y), inspect(out / ("v" + key + ".mp4"))
    print(key, a, b, flush=True)
    (out / ("test" + key + ".json")).write_text(
        json.dumps(dict(source=a, decoded=b), indent=2) + "\n"
    )
    for r in (a, b):
        assert r["flashes"] == r["jumps"] == 0 and r["min_delta"] > 0
