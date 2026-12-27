"""A two-metre test panel and a controlled quarter-pixel camera move at 20 m."""

import csv
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import apply, make, point, setup


def run(root, keys):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    with (root / "distance.csv").open("w", newline="") as log:
        writer = csv.writer(log, lineterminator="\n")
        writer.writerow(("material", "camera_m", "step_px", "median_abs_linear", "p95_abs_linear"))
        for k in keys:
            s = setup(768, 768, 6, 2)
            cam = s.camera
            for obj in list(s.objects):
                if obj != cam:
                    bpy.data.objects.remove(obj, do_unlink=True)
            cam.data.type = "PERSP"
            cam.data.lens = 35
            cam.data.sensor_width = 36
            cam.data.clip_start = 0.001
            s.render.image_settings.file_format = "PNG"
            s.render.image_settings.color_mode = "RGB"
            s.render.use_persistent_data = True
            bpy.ops.object.light_add(type="SUN", location=(2, -4, 5))
            sun = bpy.context.object
            point(sun, (0, 0, 0))
            sun.data.energy = 3.6
            sun.data.angle = math.radians(0.5)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.039))
            panel = bpy.context.object
            panel.dimensions = (2, 2, 0.078)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            m = make(k, age=0.6, dust=0.3, soot=0.1, pack=False, seed=4, wide=True)
            apply(panel, m)
            for distance in (0.10, 2.0, 20.0):
                cam.location = (0, 0, distance)
                point(cam, (0, 0, 0))
                s.render.resolution_x = s.render.resolution_y = 768
                s.render.use_border = False
                s.render.filepath = str(root / f"{k}-{distance:g}.png")
                bpy.ops.render.render(write_still=True)
            # At 20 m use the centre crop of the same lens at 1920 pixels.
            # The surface covers about 187 px. Exclude all silhouette edges.
            s.render.resolution_x = s.render.resolution_y = 1920
            s.render.use_border = True
            s.render.use_crop_to_border = True
            s.render.border_min_x = s.render.border_min_y = 0.466
            s.render.border_max_x = s.render.border_max_y = 0.534
            s.cycles.samples = 12
            previous = None
            for i in range(5):
                cam.location.x = i * 0.25 * 20 * 36 / (35 * 1920)
                f = root / f"{k}-step-{i}.png"
                s.render.filepath = str(f)
                bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(str(f), check_existing=False)
                data = np.empty(im.size[0] * im.size[1] * 4, "f")
                im.pixels.foreach_get(data)
                bpy.data.images.remove(im)
                luma = data.reshape(-1, 4)[:, :3] @ np.array([0.2126, 0.7152, 0.0722])
                if previous is not None:
                    err = np.abs(luma - previous)
                    med, high = np.percentile(err, [50, 95])
                    writer.writerow([k, 20, 0.25, round(med, 6), round(high, 6)])
                    log.flush()
                previous = luma
            print("CHECK", k, flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    run(Path(a[0]), a[1:] or ["limestone", "plaster", "oak", "wool_coarse"])
