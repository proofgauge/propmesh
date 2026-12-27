"""Headless integration check for Blender 4.x and 5.x."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import apply, make, names, point, setup

from materials.cycles import wear_masks


def check_corner():
    # Six-sided L profile: five convex corners, one re-entrant corner.
    curve = [(0, 0), (1, 0), (1, 0.33), (0.4, 0.33), (0.4, 0.9), (0, 0.9)]
    v = [(x, y, z) for z in (0, 0.4) for x, y in curve]
    faces = [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)]
    faces.extend((i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6))
    data = bpy.data.meshes.new("corner")
    data.from_pydata(v, [], faces)
    data.update()
    obj = bpy.data.objects.new("corner", data)
    wear_masks(obj)

    def boundary(name):
        raw = np.zeros((len(data.loops), 4), "f")
        data.color_attributes[name].data.foreach_get("color", raw.ravel())
        return set(data.loops[j].vertex_index for j in np.flatnonzero(raw.max(1) > 0.999999))

    assert boundary("pm_cavity") == {3, 9}, boundary("pm_cavity")
    assert {0, 6}.issubset(boundary("pm_convex"))
    bpy.data.objects.remove(obj, do_unlink=True)


def run():
    s = setup(688, 602, 2, 1)
    check_corner()
    s.camera.location = (0, 0, 2.8)
    point(s.camera, (0, 0, 0))
    s.camera.data.ortho_scale = 2.5
    for i, key in enumerate(names()):
        mat = make(key, age=0.6, wet=0, dust=0.3, soot=0.1, scale=1.0, seed=4, resolution=128)
        bpy.ops.mesh.primitive_cube_add(
            size=0.276, location=((i % 8 - 3.5) * 0.31, (i // 8 - 3) * 0.31, 0.15)
        )
        block = bpy.context.object
        apply(block, mat)
        tex = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
        assert len(tex) == 6 and all(n.image.packed_file for n in tex)
        assert any(
            n.type == "OUTPUT_MATERIAL" and n.inputs[0].is_linked for n in mat.node_tree.nodes
        )
    bpy.ops.render.render()
    print(
        "VERIFIED",
        bpy.app.version_string,
        len(names()),
        "shaders and signed corner masks",
        flush=True,
    )


if __name__ == "__main__":
    run()
