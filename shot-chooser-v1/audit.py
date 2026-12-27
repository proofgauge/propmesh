"""Reproject the measured lenses independently of the optimiser. Run after bench.py."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from bench import lock
from choose import write
from composition import breaks, safe
from optics import anchors


def independent(people, cam):
    eye = np.array(cam["eye"])
    forward = cam["aim"] - eye
    forward /= np.linalg.norm(forward)
    right = np.array([forward[1], -forward[0], 0])
    right /= np.linalg.norm(right)
    vertical = np.cross(right, forward)
    xyz = np.array([anchors(p) for p in people]) - eye
    d = xyz @ forward
    horizontal = 0.5 + cam["mm"] / 36 * (xyz @ right) / d
    vertical = 0.5 - cam["mm"] / 20.25 * (xyz @ vertical) / d
    delta = eye - people[0]["at"]
    result = dict(
        size=float(vertical[0, 0] - vertical[0, -1]),
        bearing=math.degrees(math.atan2(delta[0], -delta[1])),
        level=float(delta[2]),
        positions={p["id"]: float(h[2]) for p, h in zip(people, horizontal, strict=True)},
    )
    for k in ("size", "bearing", "level"):
        assert abs(result[k] - cam[k]) < 0.00011
    assert all(abs(h - cam["positions"][i]) < 0.0001 for i, h in result["positions"].items())
    return result


def audit(folder):
    def read(name):
        return json.loads((folder / name).read_text())

    rows = json.loads(Path("manual.json").read_text())
    seq = read("sequence.json")
    assert len(seq) == 20
    slow = []
    mixed = 0
    history = []
    for group, size in [("choices", 10), ("sequence", 20), ("feel", 7)]:
        for n in range(1, size + 1):
            r = rows[n - 1 if group == "choices" else -1]
            result = read(f"{group}/{str(n) if group == 'feel' else str(n).zfill(2)}/cameras.json")
            options = result["choices"]
            assert len(options) == 6
            slow.append(result["seconds"])
            assert set(c["camera"]["light"] for c in options) == {"right", "left", "back"}
            mixed += len(set(c["score"]["measured"] for c in options)) == 2
            for option in options:
                assert safe(r, option["camera"])
                actual = independent(r["people"], option["camera"])
                if group == "sequence":
                    assert not breaks(actual, history)
            if group == "sequence":
                assert options[0]["camera"] == seq[n - 1]["camera"]
                history.append(independent(r["people"], options[0]["camera"]))
    maxratio = max(
        max(left["size"] / r["size"], r["size"] / left["size"])
        for left, r in zip(history[:-1], history[1:], strict=True)
    )
    assert maxratio <= 1.77
    assert len({(p["positions"]["a"] > p["positions"]["b"]) for p in history}) == 1
    assert len(set(tuple(m["camera"]["eye"]) for m in read("moods.json").values())) == 7
    assert max(slow) <= 20
    assert mixed == len(slow)
    assert len({tuple(r["camera"]["eye"]) for r in seq}) >= 3
    summary = dict(
        cases=len(slow),
        max_seconds=max(slow),
        median_seconds=float(np.median(slow)),
        max_pair_seconds=max(slow[:10]),
        mixed_light_dark=mixed,
        screen_swaps=0,
        repetitions_of_three=0,
        max_jump=maxratio,
    )
    print(summary)
    write(folder / "audit.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--assets", type=Path, default=Path("fixtures"))
    args = parser.parse_args()
    lock(args.assets)
    audit(args.folder)
