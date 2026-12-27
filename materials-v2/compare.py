"""Run cached, interleaved v1/v2 timings in Blender."""

import csv, sys, statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import load, cases
from studio import paint


def compare(old, cache, out, width=384, samples=4, repeats=5):
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    libs = [load(old, "first"), load(Path(__file__).resolve().parent, "second")]
    assert libs[0].names() == libs[1].names()
    import inspect

    for name in ("bake", "make", "Settings"):
        assert inspect.signature(getattr(libs[0], name)) == inspect.signature(
            getattr(libs[1], name)
        )

    def draw(case, i):
        return paint(libs[i], cache, case, out / "last.png", width, samples)

    for i in (0, 1):
        draw("1_terracotta", i)
    with (out / "timings.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["case"]
            + [v + str(n + 1) for v in ["before_", "after_"] for n in range(repeats)]
            + ["v1_s", "v2_s", "ratio"]
        )
        totals = [0, 0]
        for number, case in enumerate(cases()):
            t = [[], []]
            for rep in range(repeats):
                i = (number + rep) % 2
                for side in (i, 1 - i):
                    t[side].append(round(draw(case, side), 5))
            a, b = map(statistics.median, t)
            w.writerow([case] + t[0] + t[1] + [a, b, round(b / a, 4)])
            totals[0] += a
            totals[1] += b
            f.flush()
    print("SECONDS", totals, totals[1] / totals[0], flush=True)
    assert totals[1] / totals[0] <= 1.20


if __name__ == "__main__":
    compare(*sys.argv[sys.argv.index("--") + 1 :])
