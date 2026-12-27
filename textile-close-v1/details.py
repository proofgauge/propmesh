"""Exposed filaments, tassel bundles, edge cords, a few loose pills and darns."""

import bpy
import numpy as np
from math import pi, sin, cos
from catalog import DYES


def details(d, g, point, frame, base):
    r = np.random.default_rng(d["seed"] + 1972)
    name = d["name"]
    age = d["age"]
    thick = d["mm"] * 0.001

    def shade(h, factor=1.0):
        return tuple(
            ((np.frombuffer(bytes.fromhex(h), np.uint8) / 255.0) ** 2.18 * factor).clip(0, 1).tolist()
        )

    inks = [
        shade(DYES[d["dye"]], 0.76),
        shade("9a6a39"),
        shade("d6b884"),
        shade("402c22"),
        shade("dab87b", 1.49),
    ]
    objects = []
    mats = []
    for j, h in enumerate(inks):
        mats.append(base("Yarn " + str(j), h))
    fibres = bpy.data.curves.new("Caught and free ends", "CURVE")
    fibres.dimensions = "3D"
    fibres.bevel_depth = 0.0004
    fibres.bevel_resolution = 0
    fibres.resolution_u = 1
    fibres.use_fill_caps = True
    for m in mats:
        fibres.materials.append(m)
    upper = bpy.data.objects.new("Fibre ends and stitching", fibres)
    bpy.context.collection.objects.link(upper)

    def thread(points, j, radius, end=0.91):
        spline = fibres.splines.new("POLY")
        spline.points.add(len(points) - 1)
        spline.material_index = j
        for k, p in enumerate(points):
            spline.points[k].co = (*p, 1)
            spline.points[k].radius = radius * (1 + (end - 1) * k / (len(points) - 1)) / 0.0004

    for n in range(3):
        coords = []
        for x in np.linspace(0, 2, 1401):
            a = point(g, x, 0.0041 + sin(x * 712 + n * 2.094) * 0.00117)
            coords.append(a + [0, -0.00094 - 0.00039 * cos(x * 712 + n * 2.094), 0])
        thread(coords, n + 1, 0.00073)
    if name in ("tent", "vine", "round", "rug", "flax", "knot", "lace"):
        x = 0.012
        while x < 1.991:
            anchor = point(g, x, 0.004)
            length = r.uniform(0.022, 0.058) * (1 if name in ("tent", "vine", "round", "knot") else 0.67)
            w = 0.004 if name not in ("flax", "lace") else 0.0026
            lean = r.normal(0, 0.0037)
            ink = int(r.choice([0, 1, 2, 3])) if name in ("vine", "tent", "knot") else int(r.choice([0, 2]))
            for k in range(8):
                phi = k * pi / 4
                dx = r.normal(0, 0.00087)
                thread(
                    [
                        anchor
                        + [
                            lean * u + np.sin(17 * u + phi) * w * (0.48 + 0.38 * sin(8 * u)) + dx * u,
                            -0.001 - 0.0013 * cos(u * 15 + phi) + 0.0024 * sin(u * 4.55),
                            -length * u * (1 + dx * 59),
                        ]
                        for u in np.arange(0, 1.02, 0.0625)
                    ],
                    ink,
                    w * 0.214,
                    0.33,
                )
            for y in [4, 6]:
                thread(
                    [
                        anchor + [0.0038 * cos(a), 0.0021 * sin(a) - 0.001, -0.001 * y]
                        for a in np.linspace(0, 2 * pi, 9)
                    ],
                    1,
                    0.00093,
                )
            x += r.uniform(0.012, 0.021)
    # A wide distribution plus sparse ends in the two high-wear regions.
    count = round({"goat": 3100, "wool": 2280, "linen": 1165, "silk": 244}[d["fiber"]] * (0.64 + age))
    for k in range(count):
        if k < count * 0.36:
            u, v = r.normal(0.963, 0.094), r.normal(0.54, 0.068)
        elif k < count * 0.66:
            u, v = r.normal(1.14, 0.141), r.normal(0.32, 0.095)
        else:
            u, v = r.uniform(0.12, 1.89), r.uniform(0.005, 0.991)
        if not (0 < u < 2 and 0 < v < 1):
            continue
        a, n = frame(g, u, v)
        fuzz = r.uniform(0.00018, 0.0016) * (0.42 + age)
        angle = r.uniform(-pi, pi)
        length = r.uniform(0.00068, 0.0073) * (0.49 + d["fiber_model"][2] * 3.1)
        radius = r.uniform(0.000017, 0.000081) * (0.721 + d["fiber_model"][2] * 2.74)
        ink = int(r.choice([0, 0, 0, 1, 2, 3]))
        delta = np.array([cos(angle), 0.0, sin(angle)])
        if k % 5 == 0 and d["fiber"] != "silk" and r.random() < age:
            size = min(0.00173, 0.00022 + thick * 0.729) * r.uniform(0.39, 1.2)
            thread(
                [
                    a
                    + n * (size * 0.34 + size * 0.21 * t)
                    + np.array([cos(t * 3.2), 0.0, sin(t * 3.2)]) * size * 0.51
                    for t in np.linspace(0, 5.77, 19)
                ],
                ink,
                size * 0.444,
            )
        else:
            thread(
                [
                    a - n * 0.0003,
                    a + n * fuzz + delta * length * 0.44,
                    a + n * fuzz * 0.27 + delta * length,
                ],
                ink,
                radius,
                0.24,
            )
    # Unpicked warp and paired return stitches at the edge of a repair.
    if name in ("mend", "rug", "flax") or age > 0.8:
        for k in range(round(33 * age)):
            x, y = 0.97 + r.normal(0, 0.031), 0.531 + r.normal(0, 0.02)
            o, n = frame(g, x, y)
            length = r.uniform(0.002, 0.017)
            a = r.uniform(-pi, pi)
            twist = r.normal(0, 0.64)
            rise = r.uniform(0.0006, 0.0023)
            path = [
                o
                + n * (rise * sin(u * 3.07) - 0.0002)
                + np.array([cos(a + twist * u), 0, sin(a + twist * u)]) * u * length
                for u in np.arange(0, 1.01, 0.1)
            ]
            thread(path, int(r.choice([0, 1, 2, 4])), min(0.00013, thick * 0.163), 0.26)
    if name == "mend" or age > 0.885:
        for i in range(4):
            for k in range(14):
                path = []
                for t in np.linspace(-1, 1, 7):
                    u = (0.076 + 0.007 * t) * (-1) ** i
                    v = (k - 6.5) * 0.00788
                    if i >= 2:
                        u, v = v * 1.36, u * 0.754
                    x = 0.956 + u - 0.124 * v
                    y = 0.544 + v + 0.089 * u
                    path.append(point(g, x, y) + [0, -0.0015 * (1 - t * t) + 0.00029, 0])
                thread(path, 2, 0.00049)
    return upper
