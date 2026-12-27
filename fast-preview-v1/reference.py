"""Run inside Blender 4.3, in a separate background process. Use Blender's own GLB importer."""

import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "references"
OUT.mkdir(parents=True, exist_ok=True)


def add_light(kind, rgb, scale):
    a = bpy.data.lights.new(kind, kind)
    power = max(rgb)
    a.energy = scale * power
    a.color = [c / power for c in rgb]
    b = bpy.data.objects.new(kind, a)
    bpy.context.scene.collection.objects.link(b)
    return b


def diffuse(mat, ambient):
    if not mat or not mat.use_nodes:
        return
    t = mat.node_tree
    nodes = t.nodes
    bs = next((q for q in nodes if q.type == "BSDF_PRINCIPLED"), None)
    if bs is None:
        return
    dest = next(q for q in nodes if q.type == "OUTPUT_MATERIAL")
    alb = bs.inputs["Base Color"]
    # A Lambert lobe for each explicit light, and constant sky irradiance.
    d = nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Roughness"].default_value = 0
    e = nodes.new("ShaderNodeEmission")
    e.inputs["Strength"].default_value = 1
    ray = nodes.new("ShaderNodeLightPath")
    t.links.new(ray.outputs["Is Camera Ray"], e.inputs["Strength"])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    emit = (
        max(bs.inputs["Emission Color"].default_value[:3]) * 5
        if bs.inputs["Emission Strength"].default_value > 0
        else 0
    )
    mat.cycles.emission_sampling = "NONE"
    if bs.inputs["Transmission Weight"].default_value > 0:
        emit += 0.86
    mix.inputs[2].default_value = [*(c + emit for c in ambient), 1.0]
    for target in (mix.inputs[1], d.inputs["Color"]):
        if alb.links:
            t.links.new(alb.links[0].from_socket, target)
        else:
            target.default_value = alb.default_value
    t.links.new(mix.outputs[0], e.inputs[0])
    add = nodes.new("ShaderNodeAddShader")
    t.links.new(d.outputs[0], add.inputs[0])
    t.links.new(e.outputs[0], add.inputs[1])
    t.links.new(add.outputs[0], dest.inputs[0])


def frame(name, s, calibration=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    # One primary sample for hard-edged ID boundaries. Mixing two objects invents greys that look like cast shadow.
    scene.cycles.samples = 1 if calibration else 8 if "lamp" in s["light"] else 3
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 0
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = 0.01
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.dither_intensity = 0
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    c = s["camera"]
    light = s["light"]
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    w = scene.world.node_tree.nodes.get("Background")
    w.inputs[0].default_value = [*(v * 1.47 for v in light["sky"]), 1]
    scene.world.cycles_visibility.diffuse = False
    scene.world.cycles.sampling_method = "NONE"
    lens = bpy.data.cameras.new("Lens")
    lens.sensor_width = 36
    lens.sensor_fit = "HORIZONTAL"
    lens.lens = c["mm"]
    lens.clip_start = 0.015
    lens.clip_end = 2000
    cam = bpy.data.objects.new("Eye", lens)
    scene.collection.objects.link(cam)
    cam.location = c["eye"]
    cam.rotation_euler = (Vector(c["aim"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    key = add_light("SUN", light["color"], math.pi)
    key.data.angle = 0 if calibration else 0.024
    key.rotation_euler = Vector(light["sun"]).to_track_quat("Z", "Y").to_euler()
    if "lamp" in light:
        lamp = add_light("POINT", light["power"], 4 * math.pi**2)
        lamp.data.shadow_soft_size = 0
        lamp.location = light["lamp"]
    for item in s["items"]:
        path = (
            HERE
            / ("example" if calibration else "fixtures")
            / item["file"].replace("turn.glb", "watchman.glb")
        )
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(path), import_shading="NORMALS")
        now = set(scene.objects) - before
        root = bpy.data.objects.new("Placement", None)
        scene.collection.objects.link(root)
        for obj in now:
            if obj.parent is None:
                obj.parent = root
        root.location = item.get("at", [0, 0, 0])
        root.rotation_euler[2] = math.radians(item.get("yaw", 0))
    for m in bpy.data.materials:
        diffuse(m, light["sky"])
    bpy.context.view_layer.update()

    def project(p):
        q = world_to_camera_view(scene, cam, Vector(p))
        return [640 * q.x, 360 * (1 - q.y)]

    # Blender projects both selected and independent local reference locations.
    points = []
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        geo = ob.data.vertices
        for k in sorted(set((0, len(geo) // 2, len(geo) - 1))):
            v = ob.matrix_world @ geo[k].co
            uv = project(v)
            if 0 <= uv[0] <= 640 and 0 <= uv[1] <= 360:
                points.append([*v, *uv])
    (OUT / (name + ".json")).write_text(json.dumps(points))
    scene.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("Rendered", name, len(points), flush=True)


if __name__ == "__main__":
    select = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for p in ("calibration", "setups"):
        for name, s in json.loads((HERE / (p + ".json")).read_text()).items():
            if not select or name in select:
                frame(name, s, p == "calibration")
