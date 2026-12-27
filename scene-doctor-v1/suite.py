"""Offline validation. The inspector receives only a GLB path, never the expected category."""

import argparse, csv, tempfile
from pathlib import Path
from time import perf_counter
from inspect_scene import check, save
from fixtures import CASES, room, save_glb

EXAMPLES = set(
    "FLOAT SINK BODY_HIT CLOTH_HIT PROP_HIT BEND_BACK GRIP EXTRA_HAND EXTRA_FOOT SLIDE TOE JUMP CROP COVER POST ROLL BLACK SHADOW CUP REPEAT".split()
)


def run(target, first=8011, repeat=2):
    target.mkdir(parents=True)
    hits = stops = 0
    worst = 0
    with (
        tempfile.TemporaryDirectory() as tmp,
        (target / "cases.csv").open("w", encoding="utf8", newline="") as f,
    ):
        csvout = csv.writer(f, lineterminator="\n")
        csvout.writerow(
            "index seed expected observed passed actors triangles width height cpu_wall_s".split()
        )
        path = Path(tmp) / "sample.glb"

        def trial(i, expect, seed, dense=False):
            count = save_glb(room(seed, expect, dense), path)
            start = perf_counter()
            report, v = check(path)
            actual = sorted(set(q["code"] for q in report["findings"]))
            save(report, v, tmp)
            elapsed = perf_counter() - start
            if (
                report["actors"] != 3
                or report["triangles"] != count
                or (dense and count < 1000000)
            ):
                raise ValueError("workload changed")
            ok = expect in actual if expect else not actual
            csvout.writerow(
                [
                    i,
                    seed,
                    expect or "clean",
                    "+".join(actual) or "clean",
                    int(ok),
                    report["actors"],
                    count,
                    v.w,
                    v.h,
                    "%.5f" % elapsed,
                ]
            )
            if not ok:
                print("mismatch", i, expect, actual, flush=True)
            if i <= len(CASES) and expect in EXAMPLES and ok:
                selected = next(
                    j for j, q in enumerate(report["findings"]) if q["code"] == expect
                )
                save(report, v, target / "examples" / (f"{i:02}-" + expect), selected)
            f.flush()
            return ok, elapsed

        n = len(CASES) * repeat
        for j, code in enumerate(CASES * repeat):
            ok, _ = trial(j + 1, code, first + j)
            hits += ok
        for j in range(n):
            ok, _ = trial(n + j + 1, None, first + 5000 + j)
            stops += not ok
        for j, code in enumerate((None, "CLOTH_HIT", "CROP")):
            ok, secs = trial(2 * n + j + 1, code, first + 10000 + j, True)
            if not ok:
                raise ValueError("million-triangle regression")
            worst = max(worst, secs)
    print(
        "Detected",
        hits,
        "of",
        n,
        "False stops",
        stops,
        "of",
        n,
        "Worst dense scene %.4f s" % worst,
    )
    return hits > n * 0.90 and stops <= n / 30 and worst <= 5


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--first", type=int, default=8011)
    args = p.parse_args()
    raise SystemExit(0 if run(args.output, args.first) else 1)
