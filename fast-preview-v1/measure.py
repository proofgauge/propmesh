"""Measure hot and cold paths separately. Report mean, median, tail and first draw."""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from engine import Library, Scene


def usage():
    if os.name == "nt":
        import ctypes as c

        counters = (c.c_size_t * 14)()
        c.windll.psapi.GetProcessMemoryInfo(
            c.windll.kernel32.GetCurrentProcess(), counters, c.sizeof(counters)
        )
        return counters[1] if c.sizeof(c.c_size_t) == 8 else counters[2]
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1024 if sys.platform.startswith("linux") else 1
    )


def profile():
    log = {}
    setups = json.loads(Path("setups.json").read_text())
    s = setups["01"]
    lib = Library("fixtures")
    t = time.perf_counter()
    with Scene(lib, s["items"]) as stage:
        log["load_s"] = time.perf_counter() - t
        log["triangles"] = stage.triangles
        for w in (640, 1920):
            size = w, w * 9 // 16
            t = time.perf_counter()
            stage.draw(s["camera"], s["light"], 0, size, cut=True)
            log[str(w) + "_first_s"] = time.perf_counter() - t
            for mode in ["fixed", "travelling"]:
                timings = []
                for k in range(1, 31 if w == 640 else 11):
                    c = s["camera"].copy()
                    if mode == "travelling":
                        c["eye"] = np.array(c["eye"]) + [0.008 * k, 0, 0]
                    start = time.perf_counter()
                    im = stage.draw(c, s["light"], k / 24, size)
                    timings.append(time.perf_counter() - start)
                    assert np.unique(im.person).size == 4
                log[str(w) + "_" + mode] = dict(
                    count=len(timings),
                    mean=np.mean(timings),
                    median=np.median(timings),
                    p95=np.percentile(timings, 95),
                    max=max(timings),
                )
                print(w, mode, log[str(w) + "_" + mode], flush=True)
    items = [
        dict(file="gothic.glb"),
        dict(file="turn.glb", at=[0, 6, 0], person=1, animation="look"),
    ]
    for i in range(3):
        items.append(dict(file="recruit.glb", at=[i - 1, 8, 0], person=i + 2))
    with Scene(lib, items) as stage:
        result = stage.draw(setups["03"]["camera"], setups["03"]["light"], 1.1, (1920, 1080))
        assert result.depth.max() > 2
        log.update(stress_triangles=stage.triangles, peak_bytes=usage())
        assert stage.triangles >= 1_000_000 and 0 < log["peak_bytes"] < 4_000_000_000
    print(log, flush=True)
    Path("out").mkdir(exist_ok=True)
    Path("out/timing.json").write_text(json.dumps(log, indent=2) + "\n")


if __name__ == "__main__":
    profile()
