"""Model a 51 mm Roman terracotta inkwell and render one view in Blender."""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector


MM = 0.001  # Model dimensions in millimetres, Blender coordinates in metres.
SEGMENTS = 192

# (radius, height) from the underside, around the shoulder and pen opening,
# then back down the inside of the vessel. The small foot sits at z = 0.
BODY = [
    (0, 1.1), (15, 1.1), (17, 0.85), (18, 0.2), (18.6, 0), (20.3, 0),
    (20.9, 0.25), (21.2, 0.7), (21.4, 1.6), (21.8, 2.3),
    (24.0, 5.1), (26.4, 8.5), (28.6, 12.1), (30.7, 16.1),
    (32.6, 20.4), (34.2, 24.8), (35.6, 29.7), (36.6, 34.5),
    (37.2, 39.0), (37.45, 42.5), (37.5, 44.6),
    (37.45, 45.2), (37.16, 45.6), (37.14, 45.95), (37.39, 46.4),
    (37.37, 47.4), (37.17, 48.65), (36.76, 49.7), (36.1, 50.5),
    (35.3, 50.9), (34.5, 51), (33.6, 50.85), (32.6, 50.35),
    (31.6, 49.52), (31.4, 49.18), (31.05, 49.04), (30.65, 49.14),
    (30.3, 49.12), (28.1, 48.4), (25.0, 47.65), (22.1, 47.4),
    (20, 47.5), (18.6, 47.95), (17.6, 48.6), (16.6, 49.65),
    (16.2, 50.25), (15.8, 50.5), (14.35, 50.53), (13.55, 50.3),
    (12.85, 49.8), (12.35, 49.05), (12.1, 48.15), (12.05, 47.0),
    (12.1, 45.9), (12.35, 44.6), (12.9, 43.5), (13.9, 42.95),
    (15.5, 42.7), (18, 42.85), (22.0, 43.1), (26, 43.55),
    (29.3, 44.5), (31.5, 44.9), (32.4, 44.55), (32.95, 43.7),
    (33.15, 42.25), (32.8, 36), (31.6, 30.0), (30, 24.5),
    (27.6, 18.5), (24.4, 12.2), (21, 7.9), (19, 6.4), (16, 5.7),
    (11, 5.35), (0, 5.35),
]

# The liquid curls up at the wall. Its outer edge ends inside the clay.
INK = [
    (0, 45.2), (12.25, 45.2), (12.22, 47.45), (12.0, 47.35),
    (11.85, 47.1), (11.6, 46.9), (11.2, 46.75), (10.5, 46.67),
    (9, 46.62), (7, 46.6), (4, 46.6), (0, 46.6),
]


def material(name, rgb, roughness, ior=1.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["IOR"].default_value = ior
    return mat


def revolve(name, profile, mat):
    verts, faces = [], []
    previous = []
    for radius, height in profile:
        ring = []
        for j in range(SEGMENTS if radius else 1):
            angle = tau * j / SEGMENTS
            ring.append(len(verts))
            verts.append((radius * cos(angle) * MM, radius * sin(angle) * MM, height * MM))
        if previous:
            for j in range(SEGMENTS):
                k = (j + 1) % SEGMENTS
                if len(previous) == 1:
                    faces.append((previous[0], ring[k], ring[j]))
                elif len(ring) == 1:
                    faces.append((previous[j], previous[k], ring[0]))
                else:
                    faces.append((previous[j], previous[k], ring[k], ring[j]))
        previous = ring
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_inkwell():
    clay = material("Fired clay", (0.38, 0.094, 0.037), 0.86)
    liquid = material("Black ink", (0.002, 0.0025, 0.003), 0.055, 1.34)
    return revolve("Terracotta", BODY, clay), revolve("Ink", INK, liquid)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def softbox(name, location, width, height, watts, tint):
    bpy.ops.object.light_add(type="AREA", location=location)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.shape = "RECTANGLE"
    lamp.data.size, lamp.data.size_y = width, height
    lamp.data.energy, lamp.data.color = watts, tint
    aim(lamp, (0, 0, 0.045))


def photograph(scene, output):
    bpy.ops.mesh.primitive_plane_add(size=3)
    bpy.context.object.data.materials.append(material("Stone", (0.44, 0.423, 0.39), 0.94))
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.16, 0.16, 0.16)
    softbox("Window", (-0.15, -0.10, 0.17), 0.105, 0.13, 0.76, (1, 0.94, 0.88))
    softbox("Fill", (0.16, -0.04, 0.1), 0.14, 0.18, 0.09, (0.84, 0.9, 1))
    softbox("Rim", (0.08, 0.13, 0.122), 0.10, 0.048, 0.14, (1, 0.97, 0.91))
    softbox("Reflection", (-0.021, 0.125, 0.115), 0.023, 0.006, 0.009, (1, 0.99, 0.95))
    bpy.ops.object.camera_add(location=(0, -0.231, 0.171))
    camera = scene.camera = bpy.context.object
    camera.data.lens = 85
    camera.data.clip_start = 0.001
    aim(camera, (0, 0, 0.029))
    scene.render.engine = "CYCLES"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.cycles.samples = 40
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 1280, 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run as a background Blender script.")
    output = Path(sys.argv[sys.argv.index("--") + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_inkwell()
    photograph(bpy.context.scene, output)
