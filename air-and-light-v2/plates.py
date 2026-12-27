"""Make the demonstration inputs in a fresh Blender background process."""

import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room as R
from sunmap import shade

NAMES = ("desk", "dome", "morning", "supper", "letter", "predawn", "barn", "steps")


def set_camera(eye, aim, lens):
    cam = R.obj("View", bpy.data.cameras.new("View"))
    R.scene.camera = cam
    cam.location = eye
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.lens = lens
    return dict(eye=eye, look=aim, lens=lens)


def bright(kind, library):
    hall = kind == "dome"
    path = library / ("hall/Hall.glb" if hall else "cell/Cell.glb")
    bpy.ops.import_scene.gltf(filepath=str(path))
    for ob in R.scene.objects:
        if ob.name.startswith("Dust"):
            ob.hide_render = True
            ob.visible_shadow = False
        if ob.name.startswith(("Book", "Gospel")):
            ob.name = "Text " + ob.name
    if hall:
        cfg = set_camera((0, -8.36, 1.87), (0, 1.65, 3.81), 16.1)
        R.scene.world.color = (2.3, 2.43, 2.69)
        R.light("AREA", (0, 0, 8.4), 6400, (1, 0.921, 0.799), (0, 1, 0.3), 13)
        R.light("AREA", (0, 0, 6.4), 5700, (0.95, 0.961, 1), (0, 0, 15), 9)
        sun = (-math.sin(3 * math.pi / 8), math.cos(3 * math.pi / 8), 1.119)
        R.light("SUN", sun, 6.5, (1, 0.893, 0.727))
        panes = []
        for a in (math.pi / 8, math.pi / 4, 3 * math.pi / 8, math.pi / 2, 5 * math.pi / 8):

            def window(x, z, a=a):
                return [
                    x * math.cos(a) - 8.24 * math.sin(a),
                    x * math.sin(a) + 8.24 * math.cos(a),
                    z,
                ]

            border = [window(-0.711, 9.719), window(0.711, 9.719)]
            border.extend(
                window(
                    0.711 * math.cos(i * math.pi / 8), 11.267 + 0.711 * math.sin(i * math.pi / 8)
                )
                for i in range(9)
            )
            panes.append(border)
        cfg.update(bounds=[-9, -9, 0, 9, 9, 12.3], sun=sun, apertures=panes)
    else:
        if kind == "desk":
            cfg = set_camera((0.55, -2.28, 1.61), (-0.115, 0.756, 0.972), 20.4)
            sun = (-0.24, 1, 0.93)
        else:
            cfg = set_camera((-0.938, -0.877, 1.325), (-0.3, 1.51, 1.39), 34)
            sun = (-0.53, 1, 0.50)
        R.scene.world.color = (0.57, 0.69, 0.87)
        R.light("SUN", sun, 6.2, (1, 0.71, 0.437))
        R.light("AREA", (-0.36, 1.384, 1.457), 24, (0.721, 0.817, 1), (0, -0.5, 0.5), 1.05)
        R.light("AREA", (0.84, -0.91, 2.16), 66, (1, 0.862, 0.692), (0, 1.21, 1.25), 2.5)
        R.light("AREA", (-1.56, -0.74, 1.34), 26, (0.74, 0.87, 1), (0.47, 1.17, 0.77), 1.3)
        panes = [
            [[x, 1.50, z] for x, z in [(-0.88, 0.95), (0.121, 0.95), (0.121, 2.05), (-0.88, 2.05)]]
        ]
        cfg.update(bounds=[-1.92, -2.05, 0, 1.92, 1.5, 2.71], sun=sun, apertures=panes)
    return cfg


def oil_light(x, y, z, height):
    # Gleam, dish, wick and two interlocking sections of the flame.
    R.profile(
        R.gilt,
        (x, y, z),
        [
            (0, 0.131),
            (0.03, 0.143),
            (0.06, 0.092),
            (0.094, 0.052),
            (0.115, 0.026),
            (height - 0.05, 0.024),
            (height - 0.03, 0.072),
            (height, 0.068),
        ],
    )
    R.profile(
        R.clay,
        (x, y, z + height),
        [(0, 0.077), (0.056, 0.136), (0.069, 0.152), (0.075, 0.144), (0.047, 0.098)],
    )
    wick = z + height + 0.063
    R.rod(R.black, (x, y, wick - 0.023), (x, y, wick + 0.026), 0.007)
    for i, mat in enumerate(
        (
            R.mat("HoneyFlame", (1, 0.178, 0.008), emit=6.1),
            R.mat("BrightCore", (1, 0.783, 0.178), emit=6.6),
        )
    ):
        p = R.profile(
            mat,
            (x, y - 0.016 * i, wick + 0.017),
            [
                (0, 0.014),
                (0.025, 0.021),
                (0.065 - 0.018 * i, 0.014),
                (0.131 - 0.077 * i, 0.001, 0.013, 0, 0.72),
            ],
            16,
        )
        p.visible_shadow = False
    point = [x, y - 0.032, wick + 0.081]
    R.light("POINT", point, 34, (1, 0.426, 0.102), size=0.035)
    return dict(point=point, color=[1, 0.548, 0.195], radius=0.90)


def bench(x, y, width):
    R.box(R.oak, (x, y, 0.474), (width, 0.37, 0.092))
    for side in (-1, 1):
        R.box(R.oak, (x + side * (width * 0.5 - 0.132), y, 0.214), (0.128, 0.329, 0.428))


def evening(name):
    R.walls("lamp")
    R.scene.world.color = (0.02, 0.036, 0.076)
    R.light("AREA", (2.7, 1.97, 3.35), 64, (0.316, 0.519, 1), (0, -0.7, 0.89), 1.81)
    R.light("AREA", (-1, -2.9, 2.04), 15, (1, 0.586, 0.318), (0, 0.57, 0.83), 2.7)
    R.box(R.teal, (-0.48, 2.643, 1.66), (3.19, 0.09, 3.32))
    for k in range(10):
        R.box(R.oak, (-2.02 + 0.338 * k, 2.57, 1.66), (0.044, 0.12, 3.32))
    for z in [1.13, 2.751]:
        R.box(R.oak, (-0.48, 2.49, z), (3.26, 0.11, 0.085))
    h = 0.863
    if name == "supper":
        cfg = set_camera((1.42, -3.19, 1.657), (-0.073, 0.424, 1.122), 38)
        R.table(0.013, 0.55, h, 3.4, 1.246)
        bench(0, -0.441, 2.71)
        R.jug((0.792, 0.788, h), 0.237, R.teal)
        R.jug((1.232, 0.524, h), 0.12, R.clay)
        R.jug((-0.267, 0.848, h), 0.105, R.white, False)
        R.jug((-1.351, 0.248, h), 0.212, R.clay)
        R.jug((2.1, 1.64, 0), 0.393, R.clay)
        for i, x in enumerate([-1.01, -0.309, 0.726]):
            R.profile(
                R.linen if i == 1 else R.clay,
                (x, 0.202, h),
                [
                    (0, 0.101),
                    (0.017, 0.113),
                    (0.079, 0.175),
                    (0.093, 0.174),
                    (0.094, 0.165),
                    (0.031, 0.101),
                ],
            )
        loaf = R.mat("Ochre", (0.512, 0.227, 0.058), grain=(27, 24, 22))
        for i in range(4):
            R.oval(
                loaf,
                (0.061 + 0.323 * (i % 2), 0.476 + 0.216 * (i // 2), h + 0.053),
                (0.168, 0.12, 0.071),
            )
        lamps = [oil_light(-0.793, 0.657, h, 0.513)]
    else:
        cfg = set_camera((1.436, -3.397, 1.813), (-0.205, 0.98, 1.234), 47)
        R.table(0.09, 1.19, h, 2.42, 0.947)
        bench(-1.32, -1.64, 1.99)
        bench(1.379, -1.64, 1.99)
        bench(1.392, -0.474, 1.98)
        for x in (1.66, 2.219):
            R.jug((x, 1.91, 0), 0.311, R.clay)
        R.books(0.742, 1.204, h, 3)
        R.box(R.red, (-0.05, 1.18, h + 0.019), (0.719, 0.55, 0.038), 0.007, -0.144)
        R.box(R.paper, (-0.05, 1.18, h + 0.043), (0.672, 0.479, 0.008), 0.004, -0.144, "TextPage")
        for i in range(10):
            a, b = -0.282, 0.223 - 0.03 * (i % 3)
            v = 1.01 + 0.037 * i
            R.rod(
                R.oak, (a, v + 0.04, h + 0.048), (b, v - 0.144 * b, h + 0.048), 0.0034, "TextMark"
            )
        lamps = [oil_light(-0.493, 1.402, h, 0.681)]
    cfg.update(lamps=lamps)
    return cfg


def dark(name):
    bounds = [-4, -5.3, 0, 4, 2.7, 4.3]
    if name in ("letter", "supper"):
        return dict(evening(name), bounds=bounds)
    stairs = name == "steps"
    early = name == "predawn"
    cells = R.walls("porch" if stairs else "study")
    R.scene.world.color = (0.028, 0.053, 0.112) if early else (0.122, 0.149, 0.202)
    sky = R.matcache["distance"].node_tree.nodes.get("Principled BSDF")
    sky.inputs["Emission Strength"].default_value = 0.127 if early else 1.4
    if early:
        sky.inputs["Emission Color"].default_value = (0.245, 0.523, 0.948, 1)
    if stairs:
        cfg = set_camera((0.111, -4.513, 1.204), (0.496, 1.42, 1.603), 29)
        sun = (0.943, 1, 0.792)
        for i in range(8):
            z = (i + 1) * 0.18
            R.box(R.stone, (1.342, -0.103 + i * 0.371, z * 0.5), (2.237, 0.364, z), 0.012)
            R.box(R.chalk, (1.342, -0.131 + i * 0.371, z - 0.023), (2.31, 0.392, 0.051), 0.012)
        for x in [-2.577, -1.018, 3.126]:
            R.profile(
                R.stone,
                (x, 1.82, 0),
                [
                    (0, 0.339),
                    (0.21, 0.346),
                    (0.24, 0.261),
                    (0.393, 0.21),
                    (3.366, 0.176),
                    (3.563, 0.335),
                    (4.25, 0.331),
                ],
            )
        R.box(R.teal, (-1.688, 2.652, 1.907), (3.987, 0.068, 3.814))
        R.jug((-1.386, 0.555, 0), 0.347, R.clay)
        R.jug((-1.916, 0.32, 0), 0.192, R.linen)
        R.light("AREA", (1.392, 2.293, 2.453), 68, (0.798, 0.85, 1), (1, 0.57, 0), 1.66)
    elif early:
        cfg = set_camera((0.947, -3.114, 1.307), (-0.775, 1.26, 1.331), 34)
        sun = (-0.954, 1, 0.405)
        R.box(R.teal, (0.846, 2.634, 1.94), (3.473, 0.084, 3.88))
        for x in [-0.764, 0.36, 1.552]:
            R.box(R.oak, (x, 2.537, 1.89), (0.059, 0.159, 3.78))
        R.light("AREA", (-3.023, -1.394, 2.463), 31, (0.631, 0.719, 1), (-2.41, 1.95, 0.963), 1.69)
        R.table(0.821, 1.786, 0.624, 2.846, 1.304)
        R.box(R.linen, (0.821, 1.786, 0.711), (2.719, 1.239, 0.174), 0.073)
        R.oval(R.paper, (1.75, 1.764, 0.846), (0.342, 0.483, 0.129))
        R.box(R.teal, (0.377, 1.743, 0.839), (1.764, 1.267, 0.084), 0.039)
        R.box(R.teal, (0.377, 1.129, 0.553), (1.764, 0.047, 0.589), 0.022)
        for j in range(24):
            R.rod(
                R.linen,
                (-0.457 + j * 0.0724, 1.092, 0.329),
                (-0.457 + j * 0.0724, 1.086, 0.242),
                0.005,
            )
        R.table(-1.636, 1.927, 0.654, 1.278, 0.641)
        R.jug((-1.908, 1.9, 0.654), 0.232, R.clay)
        R.jug((-1.137, 1.89, 0.654), 0.094, R.white, False)
        R.jug((-1.829, 0.766, 0), 0.224, R.teal)
        R.light("AREA", (-1.613, 2.336, 2.551), 24, (0.403, 0.635, 1), (-0.6, 0.2, 0.184), 1.22)
        cfg["beam_color"] = [0.447, 0.704, 1]
    else:
        cfg = set_camera((-0.614, -4.416, 1.437), (-0.127, 1.245, 1.574), 33)
        sun = (-0.974, 1, 0.541)
        for z in [1.576, 2.726]:
            R.box(R.oak, (-1.68, 2.605, z), (1.441, 0.11, 0.131))
        for i in range(28):
            x = -3.931 + i * 0.296
            if -2.58 < x < -0.786:
                continue
            R.box(R.black if x > -0.86 else R.oak, (x, 2.592, 2.136), (0.278, 0.136, 4.272), 0.013)
        for x in (-2.827, -0.53, 2.432):
            R.box(R.oak, (x, 2.42, 2.158), (0.194, 0.243, 4.316))
        R.rod(R.oak, (2.422, 2.306, 0.283), (-0.451, 2.306, 3.714), 0.086)
        R.box(R.oak, (0.1, 2.172, 3.16), (7.344, 0.224, 0.262))
        for x, y, h in [(1.243, 0.948, 1.103), (1.991, 1.224, 1.404), (-2.609, 0.211, 0.927)]:
            R.profile(
                R.oak,
                (x, y, 0),
                [(0, 0.361), (0.12 * h, 0.401), (0.47 * h, 0.46), (0.843 * h, 0.41), (h, 0.364)],
            )
            for t, rad in ((0.123, 0.414), (0.837, 0.421)):
                R.profile(R.metal, (x, y, h * t), [(0, rad), (0.052, rad)])
        for _ in range(270):
            x, y = R.r.uniform(-2.79, 2.64), R.r.uniform(-1.373, 1.103)
            R.rod(
                R.linen,
                (x, y, 0.006),
                (x + R.r.uniform(-0.21, 0.21), y + R.r.uniform(-0.25, 0.25), 0.009),
                0.004,
            )
        R.light("AREA", (-3.263, -1.421, 2.343), 84, (1, 0.68, 0.42), (-2.946, 2.297, 1.72), 2.712)
        R.light("AREA", (-1.469, 2.426, 2.31), 38, (1, 0.9, 0.721), (-1, 0, 0.346), 1.62)
    R.light(
        "AREA",
        (1.98, -2.24, 3.28),
        11 if early else 35,
        (0.899, 0.66, 0.426),
        (0, 0.22, 0.324),
        2.88,
    )
    R.light("SUN", sun, 0.74 if early else 4.462, (0.476, 0.724, 1) if early else (1, 0.753, 0.471))
    panes = [[[x, 2.7, z] for x, z in pts] for pts in cells]
    cfg.update(sun=sun, apertures=panes, bounds=bounds)
    return cfg


def draw(name, target, width, samples, library):
    R.start("study" if name in NAMES[:3] else "lamp", width, samples)
    cfg = bright(name, library) if name in NAMES[:3] else dark(name)
    cfg.update(seed=709 + NAMES.index(name))
    bpy.context.view_layer.update()
    target.mkdir(exist_ok=True, parents=True)
    (target / (name + ".json")).write_text(json.dumps(cfg, indent=2) + "\n")
    start = time.perf_counter()
    shade(R.scene, cfg, target / (name + "-sun.npz"))
    baking = time.perf_counter() - start
    R.passes(target)
    start = time.perf_counter()
    bpy.ops.render.render()
    rendered = time.perf_counter() - start
    R.save(target, name)
    print("PLATE", name, width, rendered, baking, flush=True)
    (target / (name + ".time")).write_text(f"{rendered} {baking}\n")


if __name__ == "__main__":
    library, target, width, count, *names = sys.argv[sys.argv.index("--") + 1 :]
    for name in names or NAMES:
        draw(name, Path(target).resolve(), int(width), int(count), Path(library).resolve())
