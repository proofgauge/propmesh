"""Pair the measured Cycles plate render with the additional bake and processing."""

import re, statistics
from films import *


def run():
    table = []
    baked = {
        r["name"]: float(r["sun_setup_s"])
        for r in csv.DictReader((ROOT / "placement.csv").open())
    }
    raw = "\n".join(
        (ROOT / "work" / s).read_text() for s in ("beauty.log", "beauty-night.log")
    )
    base = {
        k: float(t)
        for k, t in re.findall(r"^PASSES (\S+) ([.0-9]+)", raw, re.MULTILINE)
    }
    for k in NAMES:
        loops = []
        for j in range(3):
            start = time.perf_counter()
            m, plate = load(k)
            image = m.frame(plate, 3.0, 0.74, actors=MOTION.get(k, []))
            loops.append(time.perf_counter() - start)
            assert np.isfinite(image).all()
        ratio = (base[k] + baked[k] + max(loops)) / base[k]
        print(k, ratio, flush=True)
        table.append([k, base[k], baked[k], *loops, ratio])
        assert ratio <= 1.15
    write(
        "still_time",
        "room plate_s bake_s trial1_s trial2_s trial3_s slowest_ratio",
        table,
    )


if __name__ == "__main__":
    run()
