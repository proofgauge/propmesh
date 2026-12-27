"""Flex the drape and all its trim together. Compare Cycles with an explicit no-yarn pass."""

from pathlib import Path
import bpy, sys, math
import numpy as np


def move(scene, obj, trim, g, d, root, view, render):
    k = d["name"]
    folder = root / "turn" / k
    folder.mkdir(exist_ok=True, parents=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 8
    scene.render.use_stamp = False
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = trim
    trim.select_set(True)
    bpy.ops.object.convert(target="MESH")
    trim = bpy.context.object
    for ob in [obj, trim]:
        m = ob.modifiers.new("Bend the rest sheet", "SIMPLE_DEFORM")
        m.deform_method = "BEND"
        m.deform_axis = "Z"
        for i in range(1, 49):
            t = (i - 1) / 24
            m.angle = 0.48 * math.sin(t * 2.53 + 0.05) + 0.096 * math.sin(t * 4.1)
            m.keyframe_insert(data_path="angle", frame=i)
            ob.rotation_euler[2] = 0.093 * math.sin(t * 2.49)
            ob.keyframe_insert(data_path="rotation_euler", frame=i)
    scene.frame_start = 1
    scene.frame_end = 48
    scene.render.fps = 24
    m = obj.active_material
    falloff = next(n for n in m.node_tree.nodes if n.label == "Resolve yarns only above Nyquist")
    assert falloff.inputs[3].default_value == 0 and falloff.inputs[4].default_value == 1
    view(scene, g, d, 1.0, "day")
    scene.render.resolution_x = 448
    scene.render.resolution_y = 252
    scene.cycles.samples = 2
    for i in range(48):
        scene.frame_set(i + 1)
        render(scene, folder / (f"{i:03}.png"))
        falloff.inputs[4].default_value = 0.0
        render(scene, folder / (f"no-{i:03}.png"))
        falloff.inputs[4].default_value = 1.0
    # A positive control at a resolvable spacing so that an unplugged normal map fails.
    scene.frame_set(1)
    view(scene, g, d, 0.072, "day")
    scene.render.resolution_x = 512
    scene.render.resolution_y = 288
    render(scene, folder / "close.png")
    falloff.inputs[4].default_value = 0
    render(scene, folder / "no-close.png")
    falloff.inputs[4].default_value = 1
