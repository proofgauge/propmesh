"""Reread output, separately sweep route segments and count empty or hidden facial marks."""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from dress import solve
from optics import evaluate, fields, prepare
from space import ROOT, check_space, fit, overlaps, paths, rules


def audit(spec, result, table):
    room = spec["room"]
    assert result["ok"] and result["room"] == room and len(result["plans"]) == 3
    scores = [p["score"] for p in result["plans"]]
    assert scores == sorted(scores, reverse=True)
    assert len({p["trial"] for p in result["plans"]}) == 3
    shots = points = segments = 0
    for p in result["plans"]:
        people = p["actors"]
        items = p["objects"]
        cam = p["camera"]
        assert [x["id"] for x in people] == [x["id"] for x in spec["row"]["actors"]]
        by_id = {v["id"]: v for v in items}
        assert len(items) == len(spec["objects"]) + sum(a["pose"] == "sit" for a in people)
        for obj in spec["objects"]:
            value = by_id[obj["id"]]
            for k in ("kind", "size", "on"):
                assert value[k] == obj[k], k
            if "at" in obj:
                assert value["p"] == obj["at"]
            if obj["on"] == "floor" and "at" in obj:
                assert value["yaw"] == obj.get("yaw", 0) % 360
        occupied = check_space(room, people, items, table)
        assert p["paths"] == paths(room, people, items, table)
        for actor in people:
            route = p["paths"][actor["id"]]
            assert math.dist(route[0], [room["door"][0], 0.30]) < 1.0e-7
            assert math.dist(route[-1], actor["p"][:2]) <= table["approach"]
            for a, b in zip(route[:-1], route[1:], strict=True):
                assert a[0] == b[0] or a[1] == b[1]
                sweep = (
                    min(a[0], b[0]) - 0.3,
                    min(a[1], b[1]) - 0.3,
                    0,
                    max(a[0], b[0]) + 0.3,
                    max(a[1], b[1]) + 0.3,
                    min(1.9, room["size"][2]),
                )
                assert fit(room, sweep, 1.0e-7)
                assert not any(overlaps(sweep, q, 1.0e-7) for _, q in occupied)
                segments += 1
        test = evaluate(cam, people, items, prepare(people, items), spec["row"], table)
        assert all(p[k] == v for k, v in test.items())
        points += sum(
            len(samples)
            for i, a in enumerate(people)
            for kind, samples in fields(a)
            if not i or kind == "head"
        )
        shots += 1
    return shots, points, segments


def inspect_pixels(spec, plan):
    """Compare full views with self-only tags. A lost pixel indicates another surface in front."""
    import numpy as np
    from model import Art, actor, stage

    scene = stage(spec, plan)
    cam = plan["camera"]
    width = 640
    _, all_ids = scene.render(cam, width, 1, 1)
    lost = 0
    min_part = width * width
    for i, a in enumerate(plan["actors"]):
        geom = Art()
        actor(geom, a, i, spec["room"]["theme"])
        _, single = geom.render(cam, width, 1, 1)
        for k in [10, 11, 12] if i == 0 else [10]:
            tag = k + 10 * i
            count = int(np.count_nonzero(single == tag))
            assert count > 0
            min_part = min(min_part, count)
            lost += int(np.count_nonzero((single == tag) & (all_ids != tag)))
    return lost, min_part


def read_examples():
    return [
        (f, json.loads(f.read_text(encoding="utf-8")))
        for f in sorted((ROOT / "examples").glob("*.json"))
    ]


def report(pixels=False):
    stats = []
    r = rules()
    for path, s in read_examples():
        i = int(path.stem[-2:])
        start = perf_counter()
        proc = subprocess.run(
            [sys.executable, str(ROOT / "dress.py"), str(path), "--seed", str(i)],
            capture_output=True,
        )
        duration = perf_counter() - start
        assert duration < 5.0
        answer = json.loads(proc.stdout)
        assert answer == solve(s, i)
        entry = dict(case=path.stem, seconds=round(duration, 5), seed=i)
        if path.stem.startswith("room"):
            assert proc.returncode == 0
            steps, marks, walk = audit(s, answer, r)
            entry.update(
                plans=steps,
                visible_points=marks,
                clear_segments=walk,
                score=[p["score"] for p in answer["plans"]],
            )
            if pixels:
                counts = [inspect_pixels(s, p) for p in answer["plans"]]
                entry.update(
                    lost_px=[c[0] for c in counts], smallest_mask_px=min(c[1] for c in counts)
                )
        else:
            assert (
                proc.returncode == 2
                and not answer["ok"]
                and not answer["plans"]
                and answer["issues"]
            )
            entry["issues"] = answer["issues"]
        stats.append(entry)
        print(entry["case"], entry["seconds"], entry.get("lost_px", ""), flush=True)
    assert len(stats) == 25
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pixels", action="store_true")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    result = report(args.pixels)
    if args.out:
        args.out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    assert all(not any(s.get("lost_px", [])) for s in result)
