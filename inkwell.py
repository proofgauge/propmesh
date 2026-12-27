"""Build a 51 mm terracotta inkwell and photograph the exported GLB in Blender."""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
import numpy as np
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


def arc_lengths(profile):
    steps = np.diff(profile, axis=0)
    return np.r_[0, np.cumsum(np.hypot(*steps.T))]


# Coordinates are angle from the front and millimetres along the profile.
# The same broken edges appear in the mesh and the clay colour map.
def chips(angle, s):
    cut = 0
    for center, level, width, reach, depth in [
        (0.59, 100.45, 0.167, 2.94, 1.87),
        (0.745, 99.8, 0.084, 1.51, 0.86),
        (-1.89, 100.2, 0.104, 2.23, 1.05),
        (-0.63, 76.9, 0.092, 2.91, 1.68),
    ]:
        x, y = (angle - center) / width, (s - level) / reach
        edge = np.abs(x + 0.19 * y) ** 1.4 + np.abs(y) ** 1.55
        fracture = 1.04 + 0.09 * np.sin(13 * x + 6 * y) + 0.07 * np.cos(8 * y - 4 * x)
        cut = np.maximum(cut, depth * np.clip(1.33 * (fracture - edge), 0, 1))
    return cut


def revolve(name, profile, mat, clay=False):
    verts, faces, cracked = [], [], set()
    lengths = arc_lengths(profile)
    offsets = chips(tau * (np.arange(SEGMENTS) / SEGMENTS - 0.5), lengths[:, None]) if clay else None
    uv = []
    previous = []
    for i, (radius, height) in enumerate(profile):
        ring = []
        for j in range(SEGMENTS if radius else 1):
            angle = tau * (j / SEGMENTS - 0.5)
            z = height - offsets[i, j] if clay else height
            if clay and offsets[i, j] > 0.38:
                cracked.add(len(verts))
            ring.append(len(verts))
            verts.append((radius * sin(angle) * MM, -radius * cos(angle) * MM, z * MM))
        if previous:
            v0, v1 = lengths[i-1:i+1] / lengths[-1]
            for j in range(SEGMENTS):
                k = (j + 1) % SEGMENTS
                u0, u1 = j / SEGMENTS, (j + 1) / SEGMENTS
                if len(previous) == 1:
                    faces.append((previous[0], ring[k], ring[j]))
                    uv.extend([((u0 + u1) / 2, v0), (u1, v1), (u0, v1)])
                elif len(ring) == 1:
                    faces.append((previous[j], previous[k], ring[0]))
                    uv.extend([(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])
                else:
                    faces.append((previous[j], previous[k], ring[k], ring[j]))
                    uv.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        previous = ring
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if clay:
        layer = mesh.uv_layers.new()
        layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32).ravel())
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", [cracked.isdisjoint(face) for face in faces])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clay_maps():
    width, height = 1536, 1152
    rng = np.random.default_rng(51075)
    u = (np.arange(width, dtype=np.float32) + 0.5) / width
    v = (np.arange(height, dtype=np.float32) + 0.5) / height
    angle = tau * (u[None, :] - 0.5)
    s = v[:, None] * float(arc_lengths(BODY)[-1])

    def noise(nx, ny):
        # Wrap the lattice at the back of the pot so the seam is continuous.
        grid = rng.uniform(-1, 1, (ny + 1, nx + 1)).astype('f')
        grid[:, -1] = grid[:, 0]
        x, y = u * nx, v * ny
        i, j = x.astype(int), y.astype(int)
        fx, fy = x % 1, y % 1
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        row = grid[:, i] * (1 - fx) + grid[:, i + 1] * fx
        return row[j] * (1 - fy[:, None]) + row[j + 1] * fy[:, None]

    kiln = noise(11, 12) + 0.64 * noise(33, 38) + 0.4 * noise(78, 71)
    grit = noise(240, 190)
    sand = noise(740, 605)
    dust = noise(width, height)
    pores = np.clip((-sand - 0.705) * 6, 0, 1)
    flecks = np.clip((sand + 0.4 * grit - 0.87) * 6, 0, 1)
    worn = np.clip((kiln + 0.29 * grit + 0.30 * sand - 0.61) * 1.7, 0, 1)
    ridges = np.sin(s * 4.7 + 0.7 * noise(5, 10))
    broken = np.clip(chips(angle, s) * 2.4, 0, 1)
    tone = (0.049 * kiln + 0.029 * grit + 0.039 * sand + 0.044 * dust
            + 0.012 * ridges + 0.11 * flecks - 0.17 * pores + 0.128 * broken)
    color = np.array([0.583, 0.30, 0.19], dtype='f') + tone[..., None]
    color += worn[..., None] * np.array([0.062, 0.119, 0.128], dtype='f')

    # Absorbed ink at the waterline, pen wipes, a short run and a few drops.
    ragged = 0.3 * grit + 0.36 * sand + 0.14 * dust
    stain = np.clip((s - 103.45 + 0.83 * kiln + ragged) * 1.6, 0, 1)
    for a, center, half_angle, length, density in [
        (-0.71, 101.2, 0.188, 3.85, 0.91), (-0.67, 97.5, 0.062, 4.3, 0.92),
        (-0.62, 93.9, 0.077, 1.36, 0.95), (-0.76, 90.9, 0.038, 0.92, 0.84),
        (-0.54, 90.25, 0.018, 0.44, 0.96), (1.96, 101, 0.144, 3.25, 0.83),
        (1.8, 96.3, 0.045, 0.83, 0.78), (0.21, 100.6, 0.064, 1.54, 0.66),
    ]:
        y = (s - center) / length
        x = (angle - a) / half_angle + 0.45 * y
        stain = np.maximum(stain, density * np.clip((1 - x*x - y*y + ragged) * 1.9, 0, 1))
    stain *= 0.95 + 0.05 * sand
    color += stain[..., None] * (np.array([0.064, 0.042, 0.035], dtype='f') - color)

    relief = 0.085 * grit + 0.095 * sand + 0.042 * dust - 0.26 * pores + 0.10 * flecks
    dy, dx = np.gradient(relief + 0.04 * ridges + 0.13 * broken)
    normal = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return np.clip(color, 0, 1), 0.5 * normal + 0.5


def fired_clay():
    mat = material("Fired clay", (0.38, 0.094, 0.037), 0.86)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    for name, pixels in zip(("Pigment", "Relief"), clay_maps()):
        height, width = pixels.shape[:2]
        image = bpy.data.images.new(name, width, height, alpha=False)
        if name == "Relief":
            image.colorspace_settings.name = "Non-Color"
        rgba = np.ones((height, width, 4), dtype='f')
        rgba[:, :, :3] = pixels
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image.pack()
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image
        if name == "Pigment":
            links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        else:
            normal = nodes.new("ShaderNodeNormalMap")
            links.new(tex.outputs["Color"], normal.inputs["Color"])
            links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return mat


def make_inkwell():
    liquid = material("Black ink", (0.002, 0.0025, 0.003), 0.055, 1.34)
    return revolve("Terracotta", BODY, fired_clay(), clay=True), revolve("Ink", INK, liquid)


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
    return lamp


def photograph(scene, output):
    bpy.ops.mesh.primitive_plane_add(size=3)
    bpy.context.object.data.materials.append(material("Stone", (0.44, 0.423, 0.39), 0.94))
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.16, 0.16, 0.16)
    softbox("Window", (-0.15, -0.10, 0.17), 0.105, 0.13, 0.76, (1, 0.94, 0.88))
    softbox("Fill", (0.16, -0.04, 0.1), 0.14, 0.18, 0.09, (0.84, 0.9, 1))
    softbox("Rim", (0.08, 0.13, 0.122), 0.10, 0.048, 0.14, (1, 0.97, 0.91))
    reflection = softbox("Reflection", (-0.021, 0.125, 0.115), 0.023, 0.006,
                         0.009, (1, 0.99, 0.95))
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
    scene.render.filepath = str(output / "near.png")
    bpy.ops.render.render(write_still=True)

    camera.location = (0.169, -0.348, 0.228)
    camera.data.lens = 78
    aim(camera, (0, 0, 0.027))
    reflection.location = (-0.075, 0.108, 0.106)
    aim(reflection, (0, 0, 0.0466))
    scene.render.filepath = str(output / "far.png")
    bpy.ops.render.render(write_still=True)


def build(output):
    (output / "preview").mkdir(parents=True, exist_ok=True)
    model = output / "inkwell.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_inkwell()
    bpy.ops.export_scene.gltf(filepath=str(model), export_format="GLB",
                              export_animations=False, export_tangents=True)
    if model.stat().st_size > 10_000_000:
        raise ValueError("Model exceeds 10 MB")

    # Both photographs use the self-contained model, including its packed maps.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(model))
    bpy.context.view_layer.update()
    if set(bpy.context.scene.objects.keys()) != {"Terracotta", "Ink"}:
        raise ValueError("Expected just the pot and its ink")
    if not np.allclose(bpy.data.objects["Terracotta"].dimensions, (0.075, 0.075, 0.051)):
        raise ValueError("Unexpected inkwell dimensions")
    photograph(bpy.context.scene, output / "preview")


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run as a background Blender script.")
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
