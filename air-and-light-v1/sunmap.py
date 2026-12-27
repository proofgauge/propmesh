"""Bake only first-surface distances on the source plane. Runs in Blender."""

from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np, bpy


def shade(scene, cfg, target, width=320):
    if not cfg.get("apertures"):
        return
    sun = Vector(cfg["sun"]).normalized()
    pr = Vector((0, 0, 1)).cross(sun).normalized()
    up = sun.cross(pr).normalized()
    outline = [Vector(p) for cell in cfg["apertures"] for p in cell]
    u, v, d = np.array([[p.dot(pr), p.dot(up), p.dot(sun)] for p in outline]).T
    size = max(np.ptp(u), np.ptp(v)) / (width - 4)
    # Shoot from outside the wall. Objects right at the rim count as occluders.
    start = (
        pr * (u.min() - 2 * size) + up * (v.min() - 2 * size) + sun * (d.max() + 0.68)
    )
    graph = bpy.context.evaluated_depsgraph_get()
    verts = []
    faces = []
    for o in graph.objects:
        if o.type != "MESH" or o.hide_render or not o.visible_shadow:
            continue
        m = o.data
        off = len(verts)
        verts.extend(o.matrix_world @ p.co for p in m.vertices)
        faces.extend(tuple(off + i for i in f.vertices) for f in m.polygons)
    tree = BVHTree.FromPolygons(verts, faces)
    depth = np.empty((width, width), "f")
    for y in range(width):
        p = start + up * ((y + 0.5) * size)
        for x in range(width):
            _, _, _, t = tree.ray_cast(p + pr * ((x + 0.5) * size), -sun)
            depth[y, x] = 10000.0 if t is None else t
    frame = np.array([start, pr / size, up / size, -sun], dtype="f")
    np.savez(target, depth=depth, frame=frame)
