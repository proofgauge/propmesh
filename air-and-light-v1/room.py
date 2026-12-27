"""Synthetic interiors & linear pass writer for Blender 4.3 / Cycles."""

import bpy, numpy as np, sys, os, random, math, time, json, csv
from mathutils import Vector, Matrix
from math import cos, sin, pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "work"
ROOMS = ["study", "porch", "lamp", "hearth"]
PAPYRUS = (0.72, 0.481, 0.245)
IRON = (0.09, 0.064, 0.052)
HONEY = (0.62, 0.318, 0.073)
COPPER = (0.481, 0.14, 0.048)


def start(k, width, spp):
    global \
        scene, \
        case, \
        r, \
        matcache, \
        oak, \
        chalk, \
        tile, \
        stone, \
        paper, \
        teal, \
        metal, \
        gilt, \
        clay, \
        white, \
        black, \
        linen, \
        red
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Generate demo rooms in a fresh background Blender process.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    case = k
    r = random.Random(832 + ROOMS.index(k))
    matcache = {}
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.use_light_tree = True
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.max_bounces = 0
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.volume_bounces = 1
    scene.cycles.sample_clamp_indirect = 1.7
    scene.render.use_motion_blur = False
    scene.render.use_persistent_data = True
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.fps = 24
    scene.world = bpy.data.worlds.new("Atmosphere")
    scene.world.cycles.sampling_method = "NONE"
    scene.world.color = (
        (0.152, 0.215, 0.29) if k in ROOMS[:2] else (0.025, 0.052, 0.103)
    )
    oak = mat("heartwood", (0.195, 0.073, 0.026), grain=(1.4, 17, 31))
    chalk = mat("Lime", (0.474, 0.342, 0.233), grain=(2, 2, 2))
    stone = mat("stone", (0.31, 0.245, 0.19), grain=(4, 5, 7))
    tile = mat("pavers", (0.27, 0.178, 0.114), grain=(3, 3, 6))
    paper = mat("paper", PAPYRUS, grain=(11, 5, 11))
    teal = mat("blue", (0.032, 0.083, 0.092), grain=(6, 5, 6))
    metal = mat("metal", IRON, 0.59, 0.66)
    gilt = mat("brass", HONEY, 0.363, 0.72)
    clay = mat("earthenware", (0.382, 0.109, 0.051), grain=(9, 9, 24))
    white = mat("porcelain", (0.613, 0.557, 0.427), 0.326)
    black = mat("char", (0.019, 0.013, 0.009), grain=(21, 4, 28))
    linen = mat("warm wool", (0.539, 0.286, 0.126), grain=(21, 31, 24))
    red = mat("morocco", (0.203, 0.024, 0.013), grain=(17, 14, 25))


def mat(name, c, rough=0.76, met=0, grain=None, emit=0):
    if name in matcache:
        return matcache[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    matcache[name] = m
    t = m.node_tree
    n = t.nodes
    l = t.links.new
    b = n.get("Principled BSDF")
    b.inputs[0].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = met
    if grain:
        co = n.new("ShaderNodeTexCoord")
        a = n.new("ShaderNodeVectorMath")
        a.operation = "MULTIPLY"
        a.inputs[1].default_value = grain
        l(co.outputs["Object"], a.inputs[0])
        d = n.new("ShaderNodeTexNoise")
        d.inputs["Scale"].default_value = 1.8
        d.inputs["Detail"].default_value = 6
        d.inputs["Roughness"].default_value = 0.69
        l(a.outputs[0], d.inputs[0])
        mix = n.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (*(i * 0.19 for i in c), 1)
        mix.inputs[2].default_value = (*(i * 1.34 for i in c), 1)
        l(d.outputs[0], mix.inputs[0])
        l(mix.outputs[0], b.inputs[0])
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.27
        bump.inputs["Distance"].default_value = 0.016
        l(d.outputs[0], bump.inputs["Height"])
        l(bump.outputs[0], b.inputs["Normal"])
    if not emit:
        normal = n.new("ShaderNodeNewGeometry")
        dot = n.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (
            (0.35, -0.21, 0.47) if case in ROOMS[:2] else (-0.413, -0.114, 0.375)
        )
        l(normal.outputs["Normal"], dot.inputs[0])
        fill = n.new("ShaderNodeMath")
        fill.operation = "MULTIPLY_ADD"
        fill.inputs[1].default_value = 0.127 if case in ROOMS[:2] else 0.045
        fill.inputs[2].default_value = 0.112 if case in ROOMS[:2] else 0.051
        l(dot.outputs["Value"], fill.inputs[0])
        l(fill.outputs[0], b.inputs["Emission Strength"])
        if grain:
            l(mix.outputs[0], b.inputs["Emission Color"])
        else:
            b.inputs["Emission Color"].default_value = (*c, 1)
        m.cycles.emission_sampling = "NONE"
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
        m.cycles.emission_sampling = "NONE"
    return m


def obj(label, data):
    o = bpy.data.objects.new(label, data)
    scene.collection.objects.link(o)
    return o


def mesh(m, v, f, b=0, soft=False, label=None):
    name = label or m.name
    d = bpy.data.meshes.new(name)
    d.from_pydata(v, [], f)
    d.update()
    d.materials.append(m)
    if soft:
        d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), dtype=bool))
    o = obj(name, d)
    if b:
        mod = o.modifiers.new("edge", "BEVEL")
        mod.width = b
        mod.segments = 2
        mod.harden_normals = True
    return o


def box(m, xyz, dims, b=0.009, rot=0, label=None):
    x, y, z = [v / 2 for v in dims]
    v = [(a * x, c * y, d * z) for d in (-1, 1) for c in (-1, 1) for a in (-1, 1)]
    f = [
        (0, 2, 3, 1),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (1, 3, 7, 5),
        (3, 2, 6, 7),
        (2, 0, 4, 6),
    ]
    o = mesh(m, v, f, min(min(dims) * 0.4, b), label=label)
    o.location = xyz
    o.rotation_euler.z = rot
    return o


def profile(m, p, rows, n=32, label=None):
    v = []
    f = []
    for j, row in enumerate(rows):
        z, rad, *shift = row
        dx, dy, ratio = (shift + [0.0, 0.0, 1.0])[:3] if len(shift) == 3 else (0, 0, 1)
        for i in range(n):
            a = 2 * pi * i / n
            v.append((rad * cos(a) + dx, rad * sin(a) * ratio + dy, z))
            if j:
                a = (j - 1) * n + i
                c = (j - 1) * n + (i + 1) % n
                f.append((a, c, c + n, a + n))
    f.extend([tuple(reversed(range(n))), tuple(range(len(v) - n, len(v)))])
    o = mesh(m, v, f, soft=True, label=label)
    o.location = p
    return o


def oval(m, p, s, label=None):
    o = profile(
        m,
        p,
        [(sin(a), max(0.001, cos(a))) for a in np.linspace(-pi / 2, pi / 2, 15)],
        24,
        label,
    )
    o.scale = s
    return o


def rod(m, p, q, R, label=None):
    a = Vector(q) - Vector(p)
    o = profile(m, p, [(0, R), (a.length, R)], 12, label)
    o.rotation_euler = a.to_track_quat("Z", "Y").to_euler()
    return o


def light(kind, p, energy, color, aim=(0, 0, 0), size=0.3):
    d = bpy.data.lights.new(kind, kind)
    d.energy = energy
    d.color = color
    o = obj(kind, d)
    o.location = p
    if kind == "SUN":
        d.angle = 0.011
        o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()
    elif kind == "AREA":
        d.shape = "DISK"
        d.size = size
        o.rotation_euler = (Vector(aim) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    else:
        d.shadow_soft_size = size
    return o


def jug(p, s, m, handle=True):
    x, y, z = p
    rows = [
        (0, 0.69),
        (0.06, 0.77),
        (0.14, 0.73),
        (0.367, 0.912),
        (0.68, 1.0),
        (1.01, 0.967),
        (1.35, 0.806),
        (1.55, 0.511),
        (1.68, 0.426),
        (1.798, 0.512),
        (1.89, 0.49),
        (1.872, 0.4),
        (1.674, 0.366),
        (1.479, 0.456),
        (1.272, 0.747),
        (0.717, 0.902),
        (0.16, 0.68),
        (0.159, 0.02),
    ]
    profile(m, p, [(z * s, t * s) for z, t in rows])
    for h, w in [(1.344, 0.814), (0.712, 1.0)]:
        profile(
            gilt if m == teal else linen,
            p,
            [(h * s, w * s), ((h + 0.054) * s, (w - 0.043 * (h > 1)) * s)],
        )
    if handle:
        for j in [-1, 1]:
            pts = [
                (
                    x + j * s * (0.542 + 0.599 * sin(t) ** 0.73 + 0.197 * t / pi),
                    y,
                    z + s * (1.327 + 0.428 * cos(t)),
                )
                for t in np.linspace(0, pi, 18)
            ]
            for a, b in zip(pts, pts[1:]):
                rod(m, a, b, 0.059 * s)


def books(x, y, z, n):
    for j in range(n):
        h = r.uniform(0.052, 0.091)
        w = r.uniform(0.341, 0.473)
        t = r.uniform(-0.205, 0.195)
        m = r.choice([teal, red, oak])
        for dz in [0, h - 0.008]:
            box(m, (x, y, z + dz + 0.004), (w, 0.313, 0.008), 0.003, t)
        box(paper, (x, y, z + 0.5 * h), (w - 0.02, 0.287, h - 0.016), 0.004, t)
        xx = x + 0.149 * sin(t)
        yy = y - 0.149 * cos(t)
        box(m, (xx, yy, z + 0.5 * h), (w, 0.024, h), 0.011, t)
        for a in [-0.39, -0.31, 0.32, 0.4]:
            box(
                gilt,
                (xx + w * a * cos(t), yy + w * a * sin(t), z + h * 0.5),
                (0.008, 0.028, h + 0.002),
                0.002,
                t,
            )
        z += h


def table(x, y, h, w, d):
    for i in range(6):
        box(
            oak,
            (x, y + d * ((i + 0.5) / 6 - 0.5), h - 0.039),
            (w, d / 6 - 0.004, 0.078),
            0.009,
        )
    for a in [-1, 1]:
        box(oak, (x, y + 0.404 * d * a, h - 0.137), (w - 0.245, 0.06, 0.152), 0.012)
        for b in [-1, 1]:
            profile(
                oak,
                [x + a * (w * 0.5 - 0.14), y + b * (d * 0.5 - 0.112), 0],
                [
                    (0, 0.075),
                    (0.096, 0.064),
                    (0.129, 0.087),
                    (0.175, 0.074),
                    (0.41, 0.055),
                    (0.48, 0.093),
                    (0.56, 0.089),
                    (0.61, 0.058),
                    (h - 0.078, 0.079),
                ],
            )


def typeplate(x, y, z, s):
    box(teal, (x, y, z), (0.64 * s, 0.05 * s, 0.254 * s), 0.012)
    for j in [-1, 1]:
        box(
            gilt,
            (x, y - 0.026 * s, z + 0.113 * s * j),
            (0.597 * s, 0.012, 0.009 * s),
            0.003,
        )
    for path in [
        [(-0.224, 0.064), (-0.224, -0.064), (-0.132, -0.064)],
        [
            (-0.065, 0.064),
            (-0.065, -0.04),
            (-0.045, -0.064),
            (0.031, -0.064),
            (0.051, -0.04),
            (0.051, 0.064),
        ],
        [(0.114, 0.064), (0.223, -0.064)],
        [(0.114, -0.064), (0.223, 0.064)],
    ]:
        for a, b in zip(path, path[1:]):
            rod(
                gilt,
                [x + a[0] * s, y - 0.034 * s, z + a[1] * s],
                [x + b[0] * s, y - 0.034 * s, z + b[1] * s],
                0.009 * s,
                "Text",
            )


def outside(x, side):
    sky = mat("distance", (0.731, 0.825, 0.994), emit=2.7)
    o = box(sky, (x, 22, 6), (50, 0.03, 22), 0)
    o.visible_shadow = False
    box(tile, (0, 7, -0.08), (21, 10, 0.15), 0)
    green = mat("cypress", (0.078, 0.18, 0.058), grain=(8, 10, 7))
    for j in range(18):
        a = r.uniform(-6, 6)
        b = r.uniform(7, 12)
        h = r.uniform(1.7, 3.65)
        if abs(x - a) < 1.07:
            continue
        rod(oak, (a, b, 0), (a, b, h * 0.59), 0.074)
        profile(
            green,
            (a, b, h * 0.141),
            [
                (
                    h * t,
                    0.013
                    + sin(t * pi) ** 0.666 * (1 - 0.58 * t) * r.uniform(0.295, 0.49),
                )
                for t in np.linspace(0, 1, 18)
            ],
        )
    for j in range(9):
        box(
            chalk,
            (r.uniform(-6, 6), r.uniform(9, 14), 0.441),
            (2, 1.3, r.uniform(0.94, 3.23)),
        )


def walls(k):
    rough = [
        mat(
            "brick" + str(i),
            tuple(t * (0.63 + i * 0.097) for t in (0.381, 0.24, 0.127)),
            grain=(6, 4, 9),
        )
        for i in range(7)
    ]
    for j in range(15):
        for i in range(11):
            x = 0.892 * (i - 5) + 0.44 * (j % 2)
            box(
                r.choice(rough) if k == "porch" else tile,
                (x, 2.79 - 0.62 * j, -0.079),
                (0.885, 0.613, 0.158),
                0.009,
            )
    for i in [-1, 1]:
        box(stone, (i * 4.23, -1, 2.24), (0.46, 8, 4.48))
        box(oak, (i * 4.0, -1, 0.14), (0.181, 8, 0.28))
    box(oak, (0, -1, 4.41), (9, 8.2, 0.23))
    for x in range(-4, 5):
        box(oak, (x, -1, 4.18), (0.189, 8, 0.291))
    x = -1.68 if k == "study" else 1.37
    z0 = 1.229 if k == "study" else 0
    w = 0.73 if k == "study" else 0.886
    top = 3.25 if k == "study" else 2.197
    if k in ROOMS[2:]:
        box(chalk, (0, 2.849, 2.2), (8.6, 0.298, 4.4))
        return []
    for side in (-1, 1):
        edge = x + side * w
        end = 4.3 * side
        box(chalk, [(edge + end) * 0.5, 2.849, 2.2], [abs(end - edge), 0.298, 4.4])
        if k == "porch":
            for j in range(8):
                box(
                    r.choice(rough),
                    (edge + 0.138 * side, 2.716, (j + 0.5) * top / 8),
                    (0.276, 0.564, top / 8 - 0.008),
                )
            box(stone, (edge + 0.128 * side, 2.665, top - 0.069), (0.404, 0.679, 0.146))
        else:
            box(
                oak,
                (edge + 0.063 * side, 2.698, (top + z0) * 0.5),
                (0.125, 0.366, top - z0),
            )
            box(
                oak,
                (edge + 0.105 * side, 2.509, (top + z0) * 0.5),
                (0.191, 0.062, top - z0 + 0.39),
            )
    outside(x, 1)
    if k == "study":
        box(chalk, (x, 2.85, z0 * 0.5), (w * 2, 0.30, z0))
        box(chalk, (x, 2.85, top + (4.4 - top) * 0.5), (w * 2, 0.30, 4.4 - top))
        for z in [z0 - 0.055, top + 0.083]:
            box(oak, (x, 2.675, z), (2 * w + 0.48, 0.54, 0.149))
        for a in [-1, 1]:
            box(oak, (x + a * w / 3, 2.7, (top + z0) * 0.5), (0.071, 0.081, top - z0))
        box(oak, (x, 2.7, (top + z0) * 0.5), (2 * w, 0.081, 0.078))
        panes = []
        for a, b in zip(
            [x - w, x - w / 3 + 0.0355, x + w / 3 + 0.0355],
            [x - w / 3 - 0.0355, x + w / 3 - 0.0355, x + w],
        ):
            for u, v in [
                (z0 + 0.0195, (z0 + top) * 0.5 - 0.039),
                ((z0 + top) * 0.5 + 0.039, top),
            ]:
                panes.append([[a, u], [b, u], [b, v], [a, v]])
        return panes
    pts = []
    for j in range(24):
        p = pi * j / 24
        q = pi * (j + 1) / 24

        def ring(a, b):
            return (x + b * cos(a), top + b * sin(a))

        a, b = ring(p, w), ring(q, w)
        pts.append(list(a))
        for poly, y, d, m in [
            ([a, b, (b[0], 4.4), (a[0], 4.4)], 2.70, 0.3, chalk),
            (
                [
                    ring(p + 0.003, w),
                    ring(q - 0.003, w),
                    ring(q - 0.003, w + 0.282),
                    ring(p + 0.003, w + 0.282),
                ],
                2.402,
                0.601,
                r.choice(rough),
            ),
        ]:
            v = [(xx, yy, zz) for yy in [y, y + d] for xx, zz in poly]
            mesh(
                m,
                v,
                [
                    (3, 2, 1, 0),
                    (4, 5, 6, 7),
                    (1, 2, 6, 5),
                    (2, 3, 7, 6),
                    (3, 0, 4, 7),
                    (0, 1, 5, 4),
                ],
                0.006,
            )
    return [[[x - w, 0], [x + w, 0]] + pts + [[x - w, top]]]


def store(x, y, z, w, h):
    for s in (-1, 1):
        box(oak, (x + s * (w * 0.5 - 0.04), y, z + h * 0.5), (0.08, 0.482, h))
    for i in range(6):
        height = z + h / 5 * i
        box(oak, (x, y, height), (w + 0.087, 0.503, 0.062))
        if i == 5:
            continue
        a = x - 0.5 * w + 0.081
        while a < x + w * 0.5 - 0.184:
            width = r.uniform(0.045, 0.089)
            hh = h / 5 * r.uniform(0.54, 0.863)
            xx = a + 0.5 * width + 0.002
            yy = y + r.uniform(-0.04, 0.04)
            m = r.choice([oak, teal, black, red, clay])
            box(m, (xx, yy, height + 0.031 + hh * 0.5), (width, 0.269, hh), 0.012)
            for b in [0.094, 0.767, 0.829]:
                box(
                    gilt,
                    (xx, yy - 0.135, height + 0.031 + b * hh),
                    (width * 0.873, 0.003, 0.006),
                    0.001,
                )
            a += width + 0.006


def study():
    store(2.52, 2.389, 0, 1.713, 3.126)
    box(teal, (0.117, 2.676, 1.18), (2.19, 0.058, 2.36))
    for i in range(8):
        box(oak, (-0.97 + i * 0.323, 2.578, 1.212), (0.038, 0.139, 2.434))
    box(oak, (0.141, 2.56, 2.445), (2.51, 0.293, 0.091))
    table(0.29, 0.421, 0.866, 2.863, 1.144)
    books(0.93, 0.429, 0.866, 6)
    books(-0.36, 0.169, 0.866, 2)
    jug((0.18, 0.813, 0.866), 0.228, teal)
    jug((-1.953, 2.618, 1.25), 0.166, clay)
    typeplate(0.319, -0.175, 0.713, 0.922)
    for i in range(13):
        box(
            paper,
            (-0.719, 0.543, 0.868 + 0.002 * i),
            (0.562, 0.415, 0.002),
            0.0002,
            r.uniform(-0.115, 0.115),
        )
    for i in range(6):
        p = [-0.595, 0.329 + 0.027 * i, 0.895]
        rod(oak, p, (p[0] + 0.218, p[1], p[2]), 0.0025)
    for x, y, s in [
        (-2.512, 1.742, 0.315),
        (-2.018, 1.51, 0.217),
        (1.951, 0.321, 0.291),
    ]:
        jug((x, y, 0), s, clay)
    for j in range(4):
        a = j * pi / 2
        rod(
            oak,
            (0.524 + 0.246 * cos(a), -0.844 + 0.246 * sin(a), 0),
            (0.524 + 0.171 * cos(a), -0.844 + 0.171 * sin(a), 0.512),
            0.033,
        )
    profile(oak, (0.524, -0.844, 0.51), [(0, 0.26), (0.051, 0.27), (0.065, 0.265)])


def porch():
    for x in [-3.35, -1.595]:
        profile(
            stone,
            (x, 1.462, 0),
            [
                (0, 0.442),
                (0.168, 0.432),
                (0.241, 0.31),
                (0.316, 0.347),
                (0.395, 0.227),
                (3.24, 0.197),
                (3.374, 0.316),
                (3.487, 0.307),
                (3.572, 0.375),
                (4.37, 0.481),
            ],
        )
        for z in [0.139, 3.632]:
            box(stone, (x, 1.462, z), (0.813, 0.822, 0.181))
    for y in [0.833, -0.562, -1.965]:
        box(oak, (-1.91, y, 0.478), (2.587, 0.386, 0.097))
        box(oak, (-1.91, y + 0.148, 0.811), (2.587, 0.09, 0.391))
        for x in [-3.016, -0.788]:
            box(oak, (x, y + 0.13, 0.52), (0.102, 0.131, 1.033))
            box(oak, (x, y, 0.207), (0.162, 0.326, 0.437))
    box(stone, (1.362, 2.955, 0.032), (1.821, 0.67, 0.064))
    jug((3.03, 1.84, 0), 0.389, clay)
    jug((2.624, 1.312, 0), 0.197, teal)
    for x in [-2.445, -0.617]:
        box(teal, (x, 2.65, 2.247), (1.062, 0.094, 3.039))
        for a in [1.921, 2.753, 3.413]:
            box(gilt, (x, 2.595, a), (0.995, 0.019, 0.041))


def room(k, width, spp):
    start(k, width, spp)
    cam = obj("Lens", bpy.data.cameras.new("Lens"))
    scene.camera = cam
    apertures = walls(k)
    sun = [-0.889, 1, 0.676] if k == "study" else [0.768, 1, 0.356]
    lamps = []
    if k in ROOMS[:2]:
        source = light("SUN", sun, 6.35 if k == "study" else 4.766, (1.0, 0.754, 0.421))
        sun = list(source.rotation_euler.to_matrix() @ Vector([0, 0, 1]))
        light(
            "AREA",
            (-1.412 if k == "study" else 1.392, 2.33, 2.31),
            29,
            (0.722, 0.854, 1.0),
            (0, -1, 1.0),
            1.76,
        )

        if k == "study":
            study()
            eye = (0.561, -4.884, 1.883)
            at = (0.0, 1.186, 1.426)
            lens = 33.2
        else:
            porch()
            eye = (-0.64, -4.882, 1.341)
            at = (0.247, 1.348, 1.64)
            lens = 32
    else:
        sun = None
        from night import nocturne

        eye, at, lens, lamps = nocturne(globals(), k)
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.lens = lens
    bpy.context.view_layer.update()
    return dict(
        id=k,
        eye=eye,
        look=at,
        lens=lens,
        room=[8, 8, 4.3],
        bounds=[-4, -5.3, 0, 4, 2.7, 4.3],
        sun=sun,
        apertures=[[[x, 2.7, z] for x, z in p] for p in apertures],
        lamps=lamps,
        mist=k == "porch",
        seed=704 + ROOMS.index(k),
    )


def make(k="study"):
    """Construct a demonstration room and return its effect parameters."""
    return room(k, 1280, 40 if k in ROOMS[:2] else 48)


def ground(x, y):
    graph = bpy.context.evaluated_depsgraph_get()
    hit, p, *_ = scene.ray_cast(
        graph, Vector((x, y, 0.076)), Vector((0, 0, -1)), distance=0.111
    )
    if not hit:
        raise ValueError("off floor")
    return p.z


def passes(folder):
    scene.use_nodes = True
    scene.view_layers[0].use_pass_z = True
    scene.view_layers[0].use_pass_object_index = True
    for o in scene.objects:
        if o.type == "FONT" or o.name.startswith("Text"):
            o.pass_index = 2
        if o.name.startswith(("Head", "Face")):
            o.pass_index = 1
    t = scene.node_tree
    t.nodes.clear()
    ri = t.nodes.new("CompositorNodeRLayers")
    out = t.nodes.new("CompositorNodeOutputFile")
    out.base_path = str(folder)
    out.format.file_format = "OPEN_EXR"
    out.format.color_depth = "32"
    out.format.color_mode = "RGB"
    out.format.exr_codec = "ZIP"
    out.file_slots.clear()
    for key in ["Image", "Depth", "IndexOB"]:
        out.file_slots.new(key)
        t.links.new(ri.outputs[key], out.inputs[-1])


def save(folder, tag):
    def read(key):
        img = bpy.data.images.load(
            str(folder / (key + "0001.exr")), check_existing=False
        )
        w, h = img.size
        data = np.empty(w * h * 4, dtype="f")
        img.pixels.foreach_get(data)
        bpy.data.images.remove(img)
        return data.reshape(h, w, 4)[::-1]

    np.savez(
        folder / (tag + ".npz"),
        rgb=read("Image")[..., :3],
        z=read("Depth")[..., 0],
        ids=np.rint(read("IndexOB")[..., 0]).astype("u1"),
    )


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    stage = args[0]
    w = int(args[1])
    n = int(args[2])
    for k in args[3:] or ROOMS:
        settings = room(k, w, n)
        folder = OUT / stage
        folder.mkdir(exist_ok=True, parents=True)
        (ROOT / "recipes" / (k + ".json")).write_text(
            json.dumps(settings, indent=2) + "\n"
        )
        from sunmap import shade

        if stage == "shadows":
            shade(scene, settings, OUT / "beauty" / (k + "-sun.npz"))
            continue
        sun_start = time.perf_counter()
        shade(scene, settings, folder / (k + "-sun.npz"))
        print("BAKE", k, time.perf_counter() - sun_start, flush=True)
        passes(folder)
        t0 = time.perf_counter()
        bpy.ops.render.render()
        save(folder, k)
        print("PASSES", k, time.perf_counter() - t0, flush=True)


if __name__ == "__main__":
    main()
