#!/usr/bin/env python3
"""Bake a physical yarn model and save a portable Cycles swatch .blend."""

from pathlib import Path
from catalog import ROOT, KEYS, WEAVES, FIBERS, DYES, make
import argparse, ctypes as C, json, subprocess as sp, os
from PIL import Image
import numpy as np
from ornament import Plan
import thread


def generate(c, folder, w=4096):
    folder.mkdir(exist_ok=True, parents=True)
    so = ROOT / "work/weather.so"
    so.parent.mkdir(exist_ok=True)
    src = ROOT / "src/weather.cpp"
    if not so.exists() or src.stat().st_mtime > so.stat().st_mtime:
        sp.run(
            [
                "g++",
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-shared",
                "-fopenmp",
                "-fno-math-errno",
                str(src),
                "-o",
                str(so),
            ],
            check=True,
        )
    grid = Plan(c, w).draw()
    out = np.empty_like(grid)
    wear = np.empty_like(grid)
    assert all(x.flags.c_contiguous for x in (grid, out, wear))
    C.CDLL(str(so)).weather(
        w,
        KEYS.index(c.name),
        c.seed,
        C.c_float(c.age),
        C.c_float(c.pitch),
        *[C.c_void_p(x.ctypes.data) for x in (grid, out, wear)],
    )
    for name, buf in [("face", out), ("wear", wear)]:
        Image.fromarray(buf).save(folder / (name + ".png"), compress_level=1)
    thread.build(c, folder)
    (folder / "plan.json").write_text(
        json.dumps(c.data(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sample", choices=KEYS, default="fruit")
    for key, options in [("weave", WEAVES), ("fiber", FIBERS), ("dye", DYES)]:
        p.add_argument("--" + key, choices=options)
    p.add_argument("--age", type=float)
    p.add_argument("--mm", type=float)
    p.add_argument("--seed", type=int)
    p.add_argument("--out", type=Path, default=Path("work/cloth.blend"))
    p.add_argument("--render", action="store_true")
    p.add_argument("--only-render", action="store_true")
    p.add_argument("--maps-only", action="store_true")
    p.add_argument("--motion", action="store_true")
    p.add_argument("--threads", type=int, default=4)
    a = p.parse_args()
    c = make(a.sample, **{k: getattr(a, k) for k in ("weave", "fiber", "dye", "age", "mm", "seed")})
    maps = a.out.resolve().with_suffix(".maps")
    generate(c, maps)
    if a.maps_only:
        return
    cmd = [
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        str(a.threads),
        "--python-exit-code",
        "1",
        "-P",
        str(ROOT / "cycles.py"),
        "--",
        str(maps),
        str(a.out.resolve()),
    ]
    if a.render or a.only_render:
        cmd.append("render")
    if a.motion:
        cmd.append("motion")
    if not a.only_render:
        cmd.append("save")
    sp.run(cmd, check=True, env={**os.environ, "BLENDER_USER_CONFIG": str(ROOT / "work/config")})


if __name__ == "__main__":
    main()
