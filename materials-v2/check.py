"""Cycles tests for scale invariance and paired texture orientation."""

import bpy, csv, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import rig, layout, box, camera
from cases import load, recipe


def coverage(o):
    """Area and barycentric estimates over the actual loop triangles."""
    mesh = o.data
    mesh.calc_loop_triangles()
    # Symmetric equal-area subtriangles (both orientations).
    samples = (
        np.array(
            [
                (u + k / 3, v + k / 3, 32 - u - v - 2 * k / 3)
                for k in [1, 2]
                for u in range(32)
                for v in range(33 - u - k)
            ],
            dtype="f",
        )
        / 32
    )
    weights = []
    hits = []
    for tr in mesh.loop_triangles:
        weights.append(tr.area)
    for key in ["pm_convex", "pm_cavity"]:
        a = mesh.color_attributes[key]
        raw = np.zeros(len(mesh.loops) * 4, dtype="f")
        a.data.foreach_get("color", raw)
        table = raw.reshape((-1, 4))
        hit = np.array(
            [
                np.mean(np.max(samples @ table[list(tr.loops)], axis=1) > 0.965)
                for tr in mesh.loop_triangles
            ]
        )
        hits.append(round(float(np.average(hit, weights=weights)), 6))
    return hits


def run(api, folder, out):
    with open(out / "masks.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["shape", "factor", "convex", "cavity"])
        for mult in [0.4, 1, 2]:
            sc = rig(320, 200, 2)
            objects = layout(sc, "1_terracotta")
            mat = api.make(**recipe("1_terracotta"), directory=folder, pack=False)
            for name, o in zip(["sphere", "vase", "cube"], objects, strict=True):
                for v in o.data.vertices:
                    v.co *= mult
                o.data.update()
                api.apply(o, mat)
                hi, lo = coverage(o)
                print("MASK", name, mult, hi, lo, flush=True)
                w.writerow([name, mult, hi, lo])
                if name == "sphere":
                    assert hi == lo == 0
                elif name == "cube":
                    assert 0 < hi < 0.25 and lo == 0
                else:
                    assert hi + lo < 0.19
    sc = rig(512, 256, 1)
    camera(sc, 0.56, eye=(0, 0, 1))
    left = box((0.28, 0.28, 0.02), (-0.14, 0, 0), 0)
    right = box((0.28, 0.28, 0.02), (0.14, 0, 0), 0)
    mat = api.make(
        **recipe("6_marble_green"), directory=folder, distance=0.74, pack=False
    )
    # Compare shader base colour without lighting, subpixel jitter or reflections.
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    output = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    em = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(bs.inputs["Base Color"].links[0].from_socket, em.inputs[0])
    tree.links.new(em.outputs[0], output.inputs[0])
    sc.cycles.samples = 8
    for pair in [False, True]:
        if pair:
            api.bookmatch(left, right, mat)
        else:
            api.apply(left, mat)
            api.apply(right, mat)
        path = out / ("pair.png" if pair else "free.png")
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path))
        rgb = np.array(image.pixels[:]).reshape((256, 512, 4))[:, :, :3]
        a, b = rgb[:, :256], rgb[:, 256:]
        delta = np.abs(a - b[:, ::-1]).mean()
        direct = np.abs(a - b).mean()
        print(
            "SLABS",
            pair,
            round(float(delta), 6),
            round(float(direct), 6),
            a.mean(),
            b.mean(),
            flush=True,
        )
        if pair:
            assert delta < 0.008 and delta < 0.35 * direct
        else:
            assert min(delta, direct) > 0.01 and abs(a.mean() - b.mean()) > 0.0001


if __name__ == "__main__":
    folder, dest = sys.argv[sys.argv.index("--") + 1 :]
    dest = Path(dest).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    run(load(Path(__file__).parent), folder, dest)
