"""Fixed CPU rig. Run inside Blender. See README for arguments."""

import math
from math import sin, cos, pi
from pathlib import Path
import sys
from time import perf_counter
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import load, cases, recipe


def rig(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.cycles.filter_type = "BOX"
    sc.cycles.seed = 449
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_stamp = False
    sc.render.dither_intensity = 0
    sc.render.use_motion_blur = False
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.145,
        0.17,
        0.215,
        1,
    )
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    for loc, power, w, h, color in [
        ((-0.9, -0.8, 1.12), 41, 0.55, 0.77, (1, 0.88, 0.74)),
        ((0.65, 0.35, 0.83), 30, 0.29, 0.62, (0.76, 0.88, 1)),
        ((0.92, -0.8, 0.16), 8, 0.12, 0.75, (1, 0.94, 0.76)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        o = bpy.context.object
        o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.energy = power
        o.data.shape = "RECTANGLE"
        o.data.size = w
        o.data.size_y = h
        o.data.color = color
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    return sc


def camera(sc, width, center=(0, 0, 0), eye=(0.44, -0.9, 0.43)):
    c = sc.camera
    c.data.type = "ORTHO"
    c.data.ortho_scale = width
    c.location = Vector(center) + Vector(eye).normalized() * 1.15
    c.rotation_euler = (Vector(center) - c.location).to_track_quat("-Z", "Y").to_euler()


def box(size, location, bevel=0.001):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    o = bpy.context.object
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("Arris", "BEVEL")
        b.width = bevel
        b.segments = 3
        bpy.ops.object.modifier_apply(modifier=b.name)
    return o


def shell(name, verts, faces, pos, smooth=True):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.location = pos
    for f in m.polygons:
        f.use_smooth = smooth
    return o


def vessel(pos, r=0.105):
    profile = [(0.01, 0), (0.50, 0), (0.58, 0.035), (0.57, 0.078), (0.51, 0.105)]
    profile += [
        (0.44 + 0.57 * sin(t * pi) ** 0.94, 0.11 + 1.36 * t)
        for t in [j / 22 for j in range(1, 23)]
    ]
    profile += [
        (0.385, 1.56),
        (0.37, 1.73),
        (0.46, 1.77),
        (0.48, 1.815),
        (0.43, 1.844),
        (0.35, 1.839),
        (0.315, 1.79),
        (0.31, 1.55),
        (0.4, 1.4),
        (0.76, 1.03),
        (0.7, 0.38),
        (0.41, 0.16),
        (0.01, 0.15),
    ]
    n = 64
    vs = [
        (rad * r * cos(2 * pi * j / n), rad * r * sin(2 * pi * j / n), h * r)
        for rad, h in profile
        for j in range(n)
    ]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(profile) - 1)
        for j in range(n)
    ]
    faces += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return shell("Vase", vs, faces, pos)


def drape(pos, thickness=0.005):
    nx, ny = 101, 69
    vs = []
    for j in range(ny):
        for i in range(nx):
            x, y = i / (nx - 1) - 0.5, j / (ny - 1) - 0.5
            z = (
                0.032
                + 0.011 * cos(19 * x + 1.9 * y + 0.77 * sin(7 * y + 5 * x))
                + 0.007 * sin(28 * x - 4 * y)
                + 0.006 * sin(9 * y - 7 * x)
                + 0.005 * cos(7 * y + 7 * x)
            )
            vs.append((0.35 * x, 0.225 * y, z))
    fs = [(k, k + 1, k + 1 + nx, k + nx) for k in range(nx * (ny - 1)) if (k + 1) % nx]
    o = shell("Fold", vs, fs, pos)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("Cut", "SOLIDIFY")
    mod.thickness = thickness
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def ground(z):
    g = box((12, 12, 0.1), (0, 0, z - 0.05), 0)
    m = bpy.data.materials.new("Slate")
    m.diffuse_color = (0.047, 0.055, 0.059, 1)
    g.data.materials.append(m)


def layout(sc, case):
    g, kind = case.split("_", 1)
    ground(-0.0003)
    if g == "1":
        camera(sc, 0.757, (0, 0, 0.091), (0.09, -1, 0.31))
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=24, ring_count=12, radius=0.096, location=(-0.24, 0, 0.096)
        )
        orb = bpy.context.object
        for p in orb.data.polygons:
            p.use_smooth = True
        pot = vessel((0, 0, 0), 0.119)
        block = box((0.154, 0.154, 0.154), (0.247, 0, 0.077), 0)
        block.rotation_euler.z = -0.3
        return [orb, pot, block]
    if g == "3":
        camera(sc, 0.56, (0, 0, 0.062), (0.6, -1, 0.69))
        return [
            box((0.386, 0.091, 0.039), (0, y, 0.082), 0.002) for y in (-0.097, 0, 0.097)
        ] + [box((0.048, 0.268, 0.062), (x, 0, 0.031)) for x in (-0.14, 0.14)]
    if g in "45":
        camera(sc, 0.393, (0, 0, 0.097), (0.18, -1, 0.43))
        return [vessel((0, 0, 0), 0.105)]
    if g == "7":
        camera(sc, 0.513, (0, 0, 0.032), (0.19, -0.73, 0.86))
        return [drape((0, 0, 0), 0.0055 if kind.endswith("leather") else 0.0007)]
    if g == "6":
        camera(sc, 1.127, (0, 0, 0.015), (0.09, -0.32, 0.86))
        return [box((0.28, 0.50, 0.024), (x, 0, 0.012)) for x in (-0.29, 0, 0.29)]
    camera(sc, 1.126, (0, 0, 0.032), (0.13, -0.32, 0.94))
    return [box((0.773, 0.474, 0.048), (0, 0, 0.024), 0.002)]


def paint(api, folder, case, out, width=720, samples=12):
    sc = rig(width, round(0.625 * width), samples)
    objects = layout(sc, case)
    mat = api.make(**recipe(case), directory=folder, pack=False)
    for o in objects:
        api.apply(o, mat)
    sc.render.filepath = str(out.resolve())
    start = perf_counter()
    bpy.ops.render.render(write_still=True)
    return perf_counter() - start


if __name__ == "__main__":
    root, folder, dest, width, samples, *subset = sys.argv[sys.argv.index("--") + 1 :]
    api = load(root)
    dest = Path(dest)
    dest.mkdir(exist_ok=True, parents=True)
    for case in subset or cases():
        t = paint(api, folder, case, dest / (case + ".png"), int(width), int(samples))
        print("DRAW", case, round(t, 5), flush=True)
