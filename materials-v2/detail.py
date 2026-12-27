"""Close camera studies and two exact orthographic camera tracks."""

from pathlib import Path
import csv, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from studio import rig, box, vessel, drape, camera, layout, ground
from cases import recipe, load

views = {
    "2_plaster": (0.31, (-0.208, 0.075, 0.046), (0.14, -0.49, 0.93)),
    "2_road_earth": (0.29, (-0.159, 0.123, 0.046), (0.42, -0.63, 0.58)),
    "3_oak": (0.147, (0.173, -0.086, 0.076), (0.79, -0.48, 0.59)),
    "4_bronze": (0.146, (0, -0.085, 0.095), (0.08, -0.99, 0.24)),
    "5_verdigris": (0.149, (0, -0.083, 0.093), (0.16, -1, 0.26)),
    "6_marble_purple": (0.179, (0.021, 0, 0.023), (0.1, -0.21, 0.98)),
    "7_belt_leather": (0.159, (0.024, -0.082, 0.028), (0.31, -0.83, 0.45)),
    "7_parchment": (0.136, (-0.034, 0, 0.023), (0.21, -0.41, 0.96)),
}


def finish(sc, path):
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def detail(api, folder, out, case):
    sc = rig(872, 545, 24)
    items = layout(sc, case)
    camera(sc, *views[case])
    mat = api.make(**recipe(case), directory=folder, pack=False, distance=0.16)
    for o in items:
        api.apply(o, mat)
    finish(sc, out / (case + ".png"))


def track(api, folder, out, number):
    # A fixed ray direction makes each ray reusable on every exposure.
    # Render each ray once in a common lattice, then address the rays by
    # the actual animated camera transform. One pixel = pitch metres.
    width, height, count = 960, 540, 120
    step = 4 if number == 0 else -4
    scan = abs(step) * (count - 1)
    pitch = 0.00064 if number == 0 else 0.00052
    sc = rig(width + scan, height, 32)
    ground(-0.001)

    def assign(o, case):
        api.apply(
            o, api.make(**recipe(case), distance=0.48, pack=False, directory=folder)
        )

    if number == 0:
        for x, kind in zip(
            (-0.34, -0.116, 0.116, 0.34),
            ("bronze", "verdigris", "gold", "rust"),
            strict=True,
        ):
            assign(
                vessel((x, 0, 0.045), 0.10),
                "4_" + kind if kind in ("bronze", "gold") else "5_" + kind,
            )
        assign(box((0.95, 0.238, 0.045), (0, 0, 0.0225), 0.003), "3_oak")
        camera(sc, (width + scan) * pitch, (0, 0, 0.111), (0, -1, 0.32))
    else:
        for x, kind in zip(
            (-0.296, -0.148, 0, 0.148, 0.296),
            ("basalt", "marble_white", "marble_green", "marble_purple", "marble_white"),
            strict=True,
        ):
            assign(box((0.144, 0.309, 0.018), (x, 0, 0.009), 0.002), "6_" + kind)
        camera(sc, (width + scan) * pitch, (0, 0, 0.012), (0, -0.29, 0.93))
    base = out / ("track-" + str(number))
    finish(sc, base.with_suffix(".png"))
    c = sc.camera
    full = c.location.copy()
    axis = c.rotation_euler.to_matrix() @ Vector((1, 0, 0))
    test = [Vector(p) for p in ((0, 0, 0), (0.04, 0.12, 0.13), (-0.14, 0.07, 0.08))]

    def projected():
        bpy.context.view_layer.update()
        return [world_to_camera_view(sc, c, p).x * sc.render.resolution_x for p in test]

    ref = projected()
    sc.render.resolution_x = width
    sc.render.fps = 24
    c.data.ortho_scale = width * pitch
    sc.frame_end = count
    with base.with_suffix(".csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["frame", "camera_x", "camera_y", "camera_z", "column", "error_px"])
        for i in range(count):
            sc.frame_set(i + 1)
            c.location = full + axis * ((i - (count - 1) * 0.5) * step * pitch)
            c.keyframe_insert("location", frame=i + 1)
            delta = [a - b for a, b in zip(ref, projected(), strict=True)]
            offset = round(delta[0])
            err = max(abs(v - offset) for v in delta)
            assert 0 <= offset <= scan and err < 0.001
            w.writerow(
                [i + 1, *[round(v, 7) for v in c.location], offset, round(err, 7)]
            )


if __name__ == "__main__":
    cache, dest, *items = sys.argv[sys.argv.index("--") + 1 :]
    api = load(Path(__file__).resolve().parent)
    out = Path(dest).resolve()
    out.mkdir(exist_ok=True, parents=True)
    for item in items or list(views) + ["0", "1"]:
        if item in ("0", "1"):
            track(api, cache, out, int(item))
        else:
            detail(api, cache, out, item)
