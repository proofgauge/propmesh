"""End-to-end camera-move benchmark, launched by a blank Blender process."""

import csv
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from air import Air
from plates import R, dark, shade

ROOT = Path(__file__).resolve().parent


def run():
    work = ROOT / "work" / "bench"
    work.mkdir(parents=True, exist_ok=True)
    R.start("lamp", 384, 24)
    cfg = dark("steps")
    cfg["seed"] = 716
    bpy.context.view_layer.update()
    R.passes(work)
    clock = time.perf_counter
    begin = clock()
    shade(R.scene, cfg, work / "sun.npz")
    with np.load(work / "sun.npz") as s:
        shadow = (s["frame"], s["depth"])
    bake = clock() - begin
    rows = []
    for j in range(-1, 10):
        now = 2 + j / 24
        eye = Vector(cfg["eye"])
        eye.x += 0.034 * math.sin(0.88 * now)
        cam = R.scene.camera
        cam.location = eye
        cam.rotation_euler = (Vector(cfg["look"]) - eye).to_track_quat("-Z", "Y").to_euler()
        R.scene.cycles.seed = 272
        start = clock()
        bpy.ops.render.render()
        base = clock() - start
        R.save(work, "frame")
        with np.load(work / "frame.npz") as f:
            z, ids, rgb = f["z"], f["ids"], f["rgb"]
        start = clock()
        fx = Air(dict(cfg, eye=list(eye)), z, ids, shadow=shadow)
        layer = fx.prepare(rgb)
        out = layer.frame(now)
        extra = clock() - start
        assert layer.stats["shaft"] and np.any(rgb != out)
        assert np.array_equal(out[~layer.active], rgb[~layer.active])
        if j >= 0:
            rows.append([j, now, base, extra, 1 + extra / base, bake if j == 0 else 0.0])
    with (ROOT / "work" / "move.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["i", "seconds", "render_s", "effect_s", "ratio", "sun_once_s"])
        w.writerows(rows)
    data = np.array(rows)
    overall = 1 + (bake + data[:, 3].sum()) / data[:, 2].sum()
    print("BENCHMARK", data[:, 4].max(), overall, flush=True)
    assert max(data[:, 4].max(), overall) <= 1.05


if __name__ == "__main__":
    run()
