"""In Blender. Time raw rendering, Z/ID extraction and the two alternative integrators."""

import sys, time, statistics, csv, math, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room as R, air
from sunmap import shade
from mathutils import Vector
import numpy as np, bpy

out = R.OUT / "bench"
out.mkdir(parents=True, exist_ok=True)


def volume():
    m = bpy.data.materials.new("scatter")
    m.use_nodes = True
    a = m.node_tree
    a.nodes.clear()
    b = a.nodes.new("ShaderNodeVolumeScatter")
    b.inputs["Color"].default_value = (0.967, 0.846, 0.691, 1.0)
    b.inputs["Density"].default_value = 0.042
    b.inputs["Anisotropy"].default_value = 0.29
    a.links.new(b.outputs[0], a.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    return R.box(m, (0, -1.28, 2.191), (7.98, 7.952, 4.371), 0)


def film(t):
    return 0.034 * math.sin(t * 0.88)


def clock():
    start = time.perf_counter
    cfg = R.room("study", 384, 16)
    R.passes(out)
    g = R.scene
    # Single-scattering estimate with common path depth for both renders.
    g.cycles.max_bounces = 1
    g.cycles.volume_bounces = 1
    o = volume()
    o.hide_render = True
    t = start()
    shade(g, cfg, out / "study-sun.npz")
    baked = start() - t
    print("SUNMAP", baked, flush=True)
    with np.load(out / "study-sun.npz") as a:
        shadow = (a["frame"], a["depth"])
    records = []
    for j in range(-1, 10):
        second = 2 + j / 24
        t = film(second)
        c = dict(cfg, eye=[cfg["eye"][0] + t, *cfg["eye"][1:]])
        g.camera.location = c["eye"]
        g.camera.rotation_euler = (
            (Vector(c["look"]) - Vector(c["eye"])).to_track_quat("-Z", "Y").to_euler()
        )
        shots = {}
        rec = {}
        for kind in ["clear", "scatter"] if j % 2 else ["scatter", "clear"]:
            o.hide_render = kind == "clear"
            g.cycles.seed = 272
            t0 = start()
            bpy.ops.render.render()
            R.save(out, kind)
            with np.load(out / (kind + ".npz")) as a:
                shots[kind] = np.ascontiguousarray(a["rgb"])
                if kind == "clear":
                    z = np.ascontiguousarray(a["z"])
                    ids = a["ids"]
            rec[kind] = start() - t0
        for mode in ["depth", "sheets"] if j % 2 else ["sheets", "depth"]:
            t0 = start()
            m = air.Air(
                c, z, ids, spacing=0 if mode == "depth" else 0.428, shadow=shadow
            )
            shots[mode] = m.frame(shots["clear"], second)
            rec[mode] = start() - t0
        if j < 0:
            continue
        print("BENCH", j, rec, flush=True)
        np.savez(out / ("trial%d.npz" % j), **shots)
        records.append(
            [
                j,
                second,
                baked,
                rec["clear"],
                rec["scatter"],
                rec["depth"],
                rec["sheets"],
            ]
        )
    with open(R.ROOT / "times.csv", "w", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(
            "frame t bake_s clear_s scatter_s depth_extra_s sheets_extra_s".split()
        )
        w.writerows(records)


if __name__ == "__main__":
    clock()
