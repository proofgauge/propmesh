"""Run inside Blender on the default demonstration file."""

import bpy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bind import attach

scene = bpy.context.scene
m = next(a for a in bpy.data.materials if a.name.startswith("Loom | "))
assert all(n.image.packed_file for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
assert sum(n.type == "TEX_IMAGE" for n in m.node_tree.nodes) == 3
cam = scene.camera
attach(m, scene)
for kind, width, px, percent in [
    ("ORTHO", 0.10, 960, 100),
    ("ORTHO", 1.0, 1024, 50),
    ("PERSP", 1.0, 1600, 100),
]:
    scene.render.resolution_x = px
    scene.render.resolution_y = px
    scene.render.resolution_percentage = percent
    cam.data.type = kind
    cam.data.ortho_scale = width
    scene.frame_set(scene.frame_current + 1)
    bpy.context.view_layer.update()
    values = {n.label: n.outputs[0].default_value for n in m.node_tree.nodes if n.type == "VALUE"}
    r = values["Render resolution per horizontal unit"]
    ortho = kind == "ORTHO"
    assert values["Perspective depth selector"] == int(ortho)
    expect = px * percent * 0.01 * (1 / width if ortho else cam.data.lens / cam.data.sensor_width)
    assert abs(r - expect) < 0.001, (r, expect)
    print(kind, px, percent, r)
