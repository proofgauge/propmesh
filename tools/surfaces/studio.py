"""Headless, code-only material preview stage, in metres. No HDRI or denoising."""

import argparse
import sys
import time
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from materials import apply, make, names


def point(obj, p):
    obj.rotation_euler = (Vector(p) - obj.location).to_track_quat("-Z", "Y").to_euler()


def neutral(col):
    m = bpy.data.materials.new("Neutral")
    if bpy.app.version[0] < 5:
        m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = 0.62
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = 0.18
    b.inputs["Specular IOR Level"].default_value = 0.09
    return m


def setup(width, height, samples, threads):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 3
    s.cycles.transmission_bounces = 5
    s.cycles.seed = 431
    s.render.threads_mode = "FIXED"
    s.render.threads = threads
    s.render.resolution_x = width
    s.render.resolution_y = height
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 95
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Soft north light")
    s.world.color = (0.26, 0.279, 0.328)
    bpy.ops.object.camera_add(location=(0, -2.15, 0.582))
    s.camera = bpy.context.object
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = 1.285
    point(s.camera, (0, 0, 0.139))
    for pos, energy, w, h, tint in [
        ((-0.74, -0.78, 1.22), 31, 0.89, 0.79, (1, 0.901, 0.787)),
        ((0.14, 0.61, 0.93), 23, 1.66, 0.23, (0.81, 0.89, 1.0)),
        ((1.07, -0.52, 0.54), 9.3, 0.104, 0.69, (1.0, 0.967, 0.89)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.data.energy = energy
        lamp.data.shape = "RECTANGLE"
        lamp.data.size = w
        lamp.data.size_y = h
        lamp.data.color = tint
        point(lamp, (0, 0, 0.11))
    bpy.ops.mesh.primitive_plane_add(size=14)
    bpy.context.object.data.materials.append(neutral((0.085, 0.086, 0.09)))
    return s


def samples(offset, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(offset - 0.144, 0.032, 0.1425))
    panel = bpy.context.object
    panel.dimensions = (0.252, 0.041, 0.285)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    panel.rotation_euler.z = radians(-14)
    apply(panel, material)
    bevel = panel.modifiers.new("Rolled edge", "BEVEL")
    bevel.width = 0.004
    bevel.segments = 4
    bevel.harden_normals = True
    panel.modifiers.new("Stable face normals", "WEIGHTED_NORMAL")
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=96, ring_count=64, radius=0.134, location=(offset + 0.143, -0.014, 0.134)
    )
    orb = bpy.context.object
    for p in orb.data.polygons:
        p.use_smooth = True
    orb.data.materials.append(material)
    return panel, orb


def plate(name, out, args):
    start = time.monotonic()
    s = setup(1280, 400, args.samples, args.threads)
    for side in (-1, 1):
        m = make(
            name,
            age=0.0 if side < 0 else 1.0,
            seed=6 if name == "marble_white" else 4,
            resolution=args.size,
            distance=0.22,
            pack=False,
        )
        samples(side * 0.318, m)
    s.render.filepath = str(out / (name + ".jpg"))
    bpy.ops.render.render(write_still=True)
    print("RESULT", name, round(time.monotonic() - start, 2), flush=True)


def detail(name, out, args):
    start = time.monotonic()
    s = setup(1170, 780, args.samples, args.threads)
    m = make(name, age=0.63, resolution=2048, distance=0.1, pack=False, projection="UV")
    panel, orb = samples(0.023, m)
    panel.rotation_euler.z = radians(-8)
    bpy.data.objects.remove(orb, do_unlink=True)
    # Ten centimetres to the sampled surface. Keep the clip plane in
    # front of the lens, well clear of the fibres and the rolled edge.
    s.camera.data.type = "PERSP"
    s.camera.data.lens = 31
    s.camera.data.clip_start = 0.001
    target = Vector((-0.085, 0.006, 0.204))
    # Inspect a feature, like a thin vein or the exposed edge of lime.
    # Rank square windows using the actual baked map, in metres.
    image = next(n.image for n in m.node_tree.nodes if n.label == "surface L0")
    values = np.empty(2048 * 2048 * 4, "f")
    image.pixels.foreach_get(values)
    field = values.reshape(2048, 2048, 4)
    span = max(40, min(410, int(0.103 * 2048 / m["tile_metres"])))
    candidates = []
    for j in range(span, 2048 - span, span):
        for i in range(span, 2048 - span, span):
            patch = field[j - span // 2 : j + span // 2, i - span // 2 : i + span // 2]
            score = patch[:, :, 2].std() + 0.23 * patch[:, :, 0].std()
            candidates.append((score, i / 2048, j / 2048))
    _, u, v = max(candidates)
    bpy.context.view_layer.update()
    centre = panel.matrix_world.inverted() @ target
    uv = panel.data.uv_layers.active.data
    for loop in panel.data.loops:
        q = panel.data.vertices[loop.vertex_index].co - centre
        uv[loop.index].uv = (u + q.x / m["tile_metres"], v + q.z / m["tile_metres"])
    s.camera.location = target + Vector((0.036, -0.092, 0.016)).normalized() * 0.100
    point(s.camera, target)
    s.render.filepath = str(out / ("macro-" + name + ".jpg"))
    bpy.ops.render.render(write_still=True)
    print("DETAIL", name, round(time.monotonic() - start, 2), flush=True)


DETAILS = [
    "limestone",
    "marble_green",
    "plaster",
    "terracotta",
    "oak",
    "olive",
    "wool_coarse",
    "linen",
    "belt_leather",
    "papyrus",
    "verdigris",
    "ancient_glass",
]


def main(args):
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("keys", nargs="*")
    p.add_argument("--detail", action="store_true")
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--skip", action="store_true")
    args = p.parse_args(args)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for name in args.keys or (DETAILS if args.detail else names()):
        f = out / (("macro-" if args.detail else "") + name + ".jpg")
        if not args.skip or not f.is_file():
            (detail if args.detail else plate)(name, out, args)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
