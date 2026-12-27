"""Run from the destination scene after appending a Loom material."""

import bpy


def attach(m, scene):
    assert scene.camera is not None
    drivers = m.node_tree.animation_data.drivers
    assert len(drivers) == 2
    for curve in drivers:
        for var in curve.driver.variables:
            var.targets[0].id = scene
    m.node_tree.update_tag()
    scene.frame_set(scene.frame_current)


if __name__ == "__main__":
    for mat in bpy.data.materials:
        if mat.name.startswith("Loom | ") and mat.library is None:
            attach(mat, bpy.context.scene)
