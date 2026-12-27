"""Build packed Cycles material and a draped two-metre swatch. Run with Blender 4.3."""

from pathlib import Path
import bpy, sys, json, math, time
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))


def mesh(name, verts, faces, material, uv=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(material)
    if uv is not None:
        layer = data.uv_layers.new(name="Rest 2000 x 1000 mm")
        for loop in data.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    data.update()
    for poly in data.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def create_material(d, folder, scene, cam):
    m = bpy.data.materials.new("Loom | " + d["name"] + " | " + str(d["mm"]) + " mm")
    m.use_nodes = True
    m.use_fake_user = True
    m["diameter_mm"] = d["mm"]
    m["pitch_mm"] = d["pitch"]
    m["rest_dimensions_m"] = [2.0, 1.0]
    m["settings"] = json.dumps(d, ensure_ascii=False)
    m.asset_mark()
    tree = m.node_tree
    tree.nodes.clear()
    heights = {}

    def node(type, name, col, row):
        x = tree.nodes.new("ShaderNode" + type)
        x.location = (col * 257, row * 255)
        x.label = name
        return x

    def wire(dst, src):
        if hasattr(src, "node"):
            tree.links.new(src, dst)
        else:
            dst.default_value = src

    def mathnode(op, x, y, name, col, row):
        a = node("Math", name, col, row)
        a.operation = op
        wire(a.inputs[0], x)
        wire(a.inputs[1], y)
        return a.outputs[0]

    def vec(op, x, y, name, col, row):
        a = node("VectorMath", name, col, row)
        a.operation = op
        wire(a.inputs[0], x)
        wire(a.inputs[1], y)
        return a.outputs[0]

    def texture(name, uv, repeat, col, row):
        n = node("TexImage", name, col, row)
        img = bpy.data.images.load(str(folder / (name + ".png")))
        if name != "face":
            img.colorspace_settings.name = "Non-Color"
        img.pack()
        img.filepath_raw = "//" + name + ".png"
        n.image = img
        n.interpolation = "Linear"
        n.extension = "REPEAT" if repeat else "EXTEND"
        wire(n.inputs["Vector"], uv)
        return n.outputs[0]

    def maprange(x, lo, hi, a, b, label, col, row):
        q = node("MapRange", label, col, row)
        q.interpolation_type = "SMOOTHSTEP"
        q.clamp = True
        for slot, val in zip(q.inputs, [x, lo, hi, a, b]):
            wire(slot, val)
        return q.outputs[0]

    def mix(x, y, f, label, col, row, op="MIX"):
        a = node("MixRGB", label, col, row)
        a.blend_type = op
        for slot, val in zip(a.inputs, [f, x, y]):
            wire(slot, val)
        return a.outputs[0]

    def split(x, label, col, row):
        a = node("SeparateXYZ", label, col, row)
        wire(a.inputs[0], x)
        return list(a.outputs)

    coord = node("TexCoord", "Rest UV", -10, 1).outputs["UV"]
    uv = vec("MULTIPLY", coord, [2.0, 1.0, 1.0], "Rest lengths in m", -9, 1)
    detail = node("TexNoise", "Slubs and uneven tension", -8, 1)
    detail.inputs["Scale"].default_value = 29.0
    detail.inputs["Detail"].default_value = 2.0
    wire(detail.inputs[0], uv)
    variation = vec(
        "ADD",
        uv,
        vec("MULTIPLY", detail.outputs[1], [0.0011, 0.0011, 0], "Tension jitter", -7, 1),
        "Preserve rest phase",
        -6,
        1,
    )
    tiles = 1000 / (d["pitch"] * 40)
    yarnuv = vec("MULTIPLY", variation, [tiles, tiles, 1], "40 ends per sample", -5, 1)
    tex = texture("yarn", yarnuv, True, -4, 1)
    face = texture("face", coord, False, -5, 5)
    wear = texture("wear", coord, False, -5, 3)
    raised, abrasion, dust = split(wear, "Pilling / wear / dust", -4, 3)
    u, v, ao = split(tex, "Slope and occlusion", -3, 1)
    # Horizontal pixel footprint from the active render camera. The driver is self-contained.
    camera = node("CameraData", "Scene camera", -9, -3)
    function = node("Value", "Render resolution per horizontal unit", -9, -2)

    def driver(slot, expr, inputs):
        drv = slot.driver_add("default_value").driver
        for key, owner, prop in inputs:
            v = drv.variables.new()
            v.name = key
            target = v.targets[0]
            target.id_type = "SCENE"
            target.id = owner
            target.data_path = prop
        drv.expression = expr

    props = [
        ("px", scene, "render.resolution_x"),
        ("pct", scene, "render.resolution_percentage"),
        ("span", scene, "camera.data.ortho_scale"),
        ("lens", scene, "camera.data.lens"),
        ("sensor", scene, "camera.data.sensor_width"),
        ("kind", scene, "camera.data.type"),
    ]
    function.outputs[0].default_value = 1024.0
    driver(function.outputs[0], "px*pct*0.01*(1/span if kind==1 else lens/sensor)", props)
    q = node("Value", "Perspective depth selector", -9, -4)
    driver(q.outputs[0], "1 if kind==1 else 0", props[-1:])
    denom = mix(
        camera.outputs["View Z Depth"], (1, 1, 1, 1), q.outputs[0], "Orthographic or perspective", -8, -3
    )
    rate = mathnode("DIVIDE", function.outputs[0], denom, "Pixels per metre", -7, -3)
    facing = node("LayerWeight", "Foreshortening", -7, -4).outputs["Facing"]
    view = mathnode("SUBTRACT", 1, facing, "Incidence cosine", -6, -4)
    footprint = mathnode("MULTIPLY", rate, d["pitch"] * 0.001, "Pixels per pitch", -6, -3)
    projected = mathnode("MULTIPLY", footprint, view, "Projected spacing", -5, -3)
    filt = maprange(projected, 1.86, 4.21, 0.0, 1.0, "Resolve yarns only above Nyquist", -4, -3)
    # Host scene can override the sampling gain when the shader is appended to a new file.
    grain = maprange(ao, 0.19, 0.984, 0.205, 1.24, "Crossing depth", -2, 3)
    intensity = mix((0.944, 0.944, 0.944, 1), grain, filt, "Distance compensation", -1, 4)
    color = mix(face, intensity, 1.0, "Dye x yarn", 0, 4, "MULTIPLY")
    slope = node("CombineXYZ", "Tangent-space slope", -2, 1)
    wire(slope.inputs[0], u)
    wire(slope.inputs[1], v)
    wire(slope.inputs[2], 0.896)
    normal = node("NormalMap", "Round yarn", -1, 1)
    wire(normal.inputs["Color"], slope.outputs[0])
    wire(normal.inputs["Strength"], filt)
    bump = node("Bump", "Thread, worn cloth and stitches", 0, 1)
    wire(bump.inputs["Normal"], normal.outputs[0])
    wire(bump.inputs["Height"], raised)
    bump.inputs["Distance"].default_value = 0.00081
    bump.inputs["Strength"].default_value = 0.581
    bs = node("BsdfPrincipled", "Fibre response", 2, 4)
    base, sh, hair = d["fiber_model"]
    wire(bs.inputs["Base Color"], color)
    wire(bs.inputs["Normal"], bump.outputs[0])
    bs.inputs["Sheen Weight"].default_value = sh
    bs.inputs["Sheen Roughness"].default_value = 0.54
    bs.inputs["Specular IOR Level"].default_value = 0.198 if d["fiber"] != "silk" else 0.37
    wire(
        bs.inputs["Roughness"], maprange(abrasion, 0, 1, base, min(0.98, base + 0.18), "Rough wear", 0, 2.7)
    )
    if d["fiber"] == "silk":
        bs.inputs["Anisotropic"].default_value = 0.54
    output = node("OutputMaterial", "Cycles", 4, 3)
    wire(output.inputs[0], bs.outputs[0])
    return m


from drape import grid, at, frame, NX, NY


def shape(d, g, m):
    coords = g.reshape(-1, 3).tolist()
    faces = []
    uv = []
    for j in range(NY + 1):
        for i in range(NX + 1):
            uv.append((i / NX, j / NY))
            if i == NX or j == NY:
                continue
            k = j * (NX + 1) + i
            faces.append([k, k + 1, k + NX + 2, k + NX + 1])
    return mesh("2 m x 1 m | rest dimensions", coords, faces, m, uv)


def base(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value = (*color, 1)
    s.inputs["Roughness"].default_value = 0.82
    return m


def setscene(scene, d):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 3
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 1
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.use_animated_seed = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Skylight")
    scene.world.use_nodes = True
    cam = bpy.data.objects.new("Loom camera", bpy.data.cameras.new("Swatch"))
    cam.data.type = "ORTHO"
    cam.data.clip_start = 0.001
    cam.data.clip_end = 20
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, typ in [("light", "SUN"), ("lamp", "POINT")]:
        obj = bpy.data.objects.new(name, bpy.data.lights.new(name, typ))
        scene.collection.objects.link(obj)
    return cam


def view(scene, g, d, scale, light):
    cam = scene.camera
    from drape import focus

    p, n = focus(g, d, scale)
    cam.location = p + n * scale
    cam.rotation_euler = Vector(-n).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = scale
    scene.render.resolution_x = scene.render.resolution_y = 1280 if scale < 0.5 and d["mm"] < 0.34 else 960
    sun = bpy.data.objects["light"]
    lamp = bpy.data.objects["lamp"]
    sun.rotation_euler = Vector((0.69, 0.774, -0.72)).to_track_quat("-Z", "Y").to_euler()
    sun.data.angle = 0.1047
    sun.data.energy = 2.89 if light == "day" else 0.0
    sun.data.color = (1.0, 0.942, 0.821)
    lamp.location = p + np.array([-0.218, -0.411, 0.274])
    lamp.data.shadow_soft_size = 0.032
    lamp.data.energy = 0 if light == "day" else 6.31
    lamp.data.color = (1.0, 0.481, 0.152)
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.754, 0.87, 1.0, 1) if light == "day" else (0.813, 0.623, 0.461, 1.0)
    bg.inputs[1].default_value = 0.692 if light == "day" else 0.172
    bpy.context.view_layer.update()


def render(scene, file):
    scene.render.filepath = str(file)
    before = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print("CLOCK", file.name, round(time.perf_counter() - before, 3), flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder, out = map(Path, args[:2])
    d = json.loads((folder / "plan.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam = setscene(scene, d)
    material = create_material(d, folder, scene, cam)
    g = grid(d, 0.0)
    obj = shape(d, g, material)
    from details import details

    trim = details(d, g, at, frame, base)
    mesh(
        "Shadow plane",
        [(-5, 0.133, -3), (5, 0.133, -3), (5, 0.133, 3), (-5, 0.133, 3)],
        [(0, 1, 2, 3)],
        base("Slate", (0.037, 0.028, 0.021)),
    )
    view(scene, g, d, 0.1, "day")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if "save" in args:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    if "render" in args:
        for scale, name in [(0.1, "near"), (1.0, "mid")]:
            for light in ["day", "lamp"]:
                view(scene, g, d, scale, light)
                render(scene, out.parent / (out.stem + "-" + name + "-" + light + ".jpg"))
    if "motion" in args:
        from motion import move

        move(scene, obj, trim, g, d, out.parent, view, render)


if __name__ == "__main__":
    main()
