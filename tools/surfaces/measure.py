"""Blender fit and cost measurements. Use one fixed thread per repeated timing."""

import csv
import statistics
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import neutral, point, samples, setup

from materials import make, names


def measure(out, chosen, fast=False):
    out.mkdir(parents=True, exist_ok=True)
    path = out / ("fast.csv" if fast else "cost.csv")
    s = setup(208, 152, 4, 1)
    s.render.use_persistent_data = True
    s.camera.data.ortho_scale = 0.607
    s.camera.location = (0, -0.82, 0.29)
    point(s.camera, (0, 0, 0.14))
    plain = neutral((0.28, 0.26, 0.23))
    p = plain.node_tree.nodes.get("Principled BSDF")
    p.inputs["Emission Strength"].default_value = 0
    p.inputs["Specular IOR Level"].default_value = 0.5
    p.inputs["Roughness"].default_value = 0.5
    panel, orb = samples(0, plain)

    def test(material):
        panel.data.materials[0] = material
        orb.data.materials[0] = material
        t = time.process_time()
        bpy.ops.render.render()
        return time.process_time() - t

    def median(material):
        test(material)
        return statistics.median(test(material) for _ in range(3))

    test(plain)
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            ["blender", "name", "plain_s", "auto_s", "locked_s", "auto_ratio", "locked_ratio"]
        )
        baseline = median(plain)
        for j, k in enumerate(chosen):
            if j and j % 5 == 0:
                baseline = median(plain)
            auto = make(k, age=1.0, resolution=1024, pack=False)
            fixed = make(k, age=1.0, resolution=1024, pack=False, distance=0.22, fast=fast)
            t, u = median(auto), median(fixed)
            writer.writerow(
                [
                    bpy.app.version_string,
                    k,
                    round(baseline, 5),
                    round(t, 5),
                    round(u, 5),
                    round(t / baseline, 3),
                    round(u / baseline, 3),
                ]
            )
            stream.flush()
            print("COST", k, round(t / baseline, 3), round(u / baseline, 3), flush=True)
            panel.data.materials[0] = orb.data.materials[0] = plain
            bpy.data.materials.remove(auto)
            bpy.data.materials.remove(fixed)
            for image in list(bpy.data.images):
                if not image.users and image.source == "FILE":
                    bpy.data.images.remove(image)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    fast = "--fast" in args
    if fast:
        args.remove("--fast")
    measure(Path(args[0]), args[1:] or names(), fast)
