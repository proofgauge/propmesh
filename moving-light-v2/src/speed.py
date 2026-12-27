"""Interleaved static and advancing light timings. Identical shader, camera and output."""

import sys, time, statistics
from films import *


def bench(name):
    scene = View(name)
    for j in [6, 30, 46, 18, 22, 18]:
        scene.render(j)
    rows = []
    # Each fixed pass uses a single light setting for the entire clip.
    for run, hold in enumerate([29, 11, 47, 29]):
        for j in range(N):
            for move in [False, True] if (j + run) % 2 else [True, False]:
                k = j if move else hold
                t = time.perf_counter_ns()
                im = scene.render(k)
                ns = time.perf_counter_ns() - t
                rows.append(
                    dict(
                        example=name,
                        run=run,
                        frame=j,
                        advance=int(move),
                        light_key=k,
                        ms=ns / 1.0e6,
                        pixel=int(im[H // 2, W // 2, 1]),
                    )
                )
        print(
            name,
            run,
            *[
                round(
                    np.mean(
                        [v["ms"] for v in rows if v["advance"] == i and v["run"] == run]
                    ),
                    3,
                )
                for i in [0, 1]
            ],
            flush=True,
        )
    csvfile(NUM / f"{name}-timing.csv", rows)
    groups = [[r["ms"] for r in rows if r["advance"] == k] for k in range(2)]
    base, live = [np.mean(q) for q in groups]
    b, l = [np.median(q) for q in groups]
    metrics = dict(
        example=name,
        frames_per_condition=len(groups[0]),
        setup=scene.startup,
        sky_once=scene.cloud_time,
        fixed_s=base / 1000,
        moving_s=live / 1000,
        ratio=live / base,
        median_fixed_s=b / 1000,
        median_moving_s=l / 1000,
        median_ratio=l / b,
    )
    print(metrics, flush=True)
    return metrics


if __name__ == "__main__":
    rows = [bench(key) for key in sys.argv[1:] or TRACKS]
    if len(rows) == len(TRACKS):
        csvfile(NUM / "speed.csv", rows)
    assert all(r["ratio"] <= 1.15 and r["median_ratio"] <= 1.15 for r in rows), rows
