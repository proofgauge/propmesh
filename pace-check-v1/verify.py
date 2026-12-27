"""Evaluate against interval annotations after decoding. CPU only."""

import argparse, time, sys
from pathlib import Path
from report import run, write_table
from sheets import records
from PIL import Image
from concurrent.futures import ProcessPoolExecutor

CODES = {
    "hold": "hold",
    "lighting": "light",
    "repeat": "layout",
    "presenter": "person",
    "mismatch": "miss",
    "control": "",
}


def measure(args):
    root, dest, item = args
    folder = root / item["clip"]
    out = dest / item["clip"]
    start = time.perf_counter()
    r = run(folder / "view.mp4", folder / "scenes.csv", folder / "cues.csv", out)
    elapsed = time.perf_counter() - start
    assert r["frames"] > 0 and r["intro_s"] == min(90.0, r["duration_s"])
    assert (out / "report.json").stat().st_size > 100
    with Image.open(out / "timeline.png") as im:
        im.verify()
    a, b = float(item["start"]), float(item["end"])
    expected = CODES[item["issue"]]
    detections = [z for z in r["alerts"] if z["score"] >= r["settings"]["alert_level"]]
    match = [
        z
        for z in detections
        if z["code"] == expected and min(z["end"], b) > max(z["start"], a)
    ]
    same = bool(match) if expected else not r["review"]
    overlap = max((min(z["end"], b) - max(z["start"], a) for z in match), default=0.0)
    hit = match[0] if match else {}
    result = dict(
        **item,
        duration_s=r["duration_s"],
        frames=r["frames"],
        flag=int(r["review"]),
        top=r["top"][0]["code"] if r["top"] else "none",
        found_start=hit.get("start", ""),
        found_end=hit.get("end", ""),
        overlap_s=round(overlap, 3),
        max_pairs=r["max_pairs"],
        bed_changes=len(r["bed_changes"]),
        elapsed_s=round(elapsed, 4),
        passed=int(same),
    )
    return result


def series(root, dest, jobs=1):
    items = list(records(root / "expected.csv"))
    assert len({v["clip"] for v in items}) == len(items) == 40
    assert sum(row["issue"] == "control" for row in items) == 20
    args = [(root, dest, i) for i in items]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        samples = list(pool.map(measure, args))
    write_table(dest / "results.csv", samples)
    good = sum(v["passed"] for v in samples if v["issue"] == "control")
    bad = sum(v["passed"] for v in samples if v["issue"] != "control")
    print(
        "Correctly localized", bad, "/ 20. False alarms", 20 - good, "/ 20.", flush=True
    )
    assert bad > 18 and good >= 18


def long_case(root, dest):
    root = root / "long"
    t = time.perf_counter()
    r = run(root / "view.mp4", root / "scenes.csv", root / "cues.csv", dest / "long")
    seconds = time.perf_counter() - t
    assert r["duration_s"] >= 1200 and r["frames"] == 28800
    row = dict(
        duration_s=r["duration_s"],
        frames=r["frames"],
        motion_samples=r["motion_samples"],
        opening_s=r["intro_s"],
        seconds=round(seconds, 4),
    )
    write_table(dest / "speed.csv", [row])
    print(row, flush=True)
    assert seconds <= 180


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--long", action="store_true")
    p.add_argument("--only-long", action="store_true")
    a = p.parse_args()
    if not a.only_long:
        series(a.root, a.dest, a.jobs)
    if a.long or a.only_long:
        long_case(a.root, a.dest)
