"""Local diagnostic geometry for the numerical placement outputs. Colours are sRGB."""

import ctypes as C
import math

import numpy as np
from PIL import Image
from space import ROOT, point

V = np.asarray
pi = np.pi


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-11)


def rgb(col):
    return V(list(bytes.fromhex(col)) if isinstance(col, str) else col) / 255


def grid(m, n):
    index = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1, 1)
    return np.vstack([index + [0, 1, n], index + [n, 1, n + 1]])


class Art:
    def __init__(self):
        self.parts = []

    def add(self, p, tri, col, tag=0, norm=None):
        a = V(p).reshape(-1, 3)[V(tri)]
        out = np.zeros((len(a), 22), np.float32)
        out[:, :18].reshape(-1, 3, 6)[:, :, :3] = a
        if norm is not None:
            out[:, :18].reshape(-1, 3, 6)[:, :, 3:] = V(norm).reshape(-1, 3)[V(tri)]
        out[:, 18:21] = rgb(col)
        out[:, 21] = tag
        self.parts.append(out)

    def box(self, c, size, yaw, col, tag=1):
        a = math.radians(yaw)
        m = V([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])
        xyz = (
            V([[i, j, k] for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]) * V(size) / 2 @ m + c
        )
        quads = V(
            [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [1, 3, 7, 5], [0, 4, 6, 2]]
        )
        self.add(xyz, np.vstack([quads[:, [0, 1, 2]], quads[:, [2, 3, 0]]]), col, tag)

    def turn(self, c, profile, col, tag=0, n=24, yaw=0, pleat=0, aspect=1):
        th = np.linspace(0, 2 * pi, n + 1)[None, :]
        h, r = V(profile).T
        r = r[:, None] * (1 + pleat * np.sin(th * 9 + h[:, None] * 1.84))
        a = math.radians(yaw)
        x = r * np.cos(th)
        y = r * np.sin(th) * aspect
        p = np.stack(
            [
                math.cos(a) * x - math.sin(a) * y,
                math.sin(a) * x + math.cos(a) * y,
                x * 0 + h[:, None],
            ],
            axis=-1,
        )
        dz = np.gradient(p, axis=0)
        da = np.roll(p, -1, 1) - np.roll(p, 1, 1)
        self.add(p + c, grid(len(profile), n + 1), col, tag, unit(np.cross(da, dz)))

    def oval(self, c, size, col, tag=0, yaw=0, n=16):
        t = np.linspace(0, pi, n // 2 + 1)
        self.turn(
            c,
            list(zip(-size[2] * np.cos(t), size[0] * np.sin(t), strict=True)),
            col,
            tag,
            n,
            yaw,
            0,
            size[1] / size[0],
        )

    def pipe(self, a, b, r, s, col, tag=0, n=14):
        z = unit(V(b) - a)
        x = unit(np.cross(z, np.eye(3)[np.argmin(abs(z))]))
        y = np.cross(z, x)
        t = np.linspace(0, 2 * pi, n + 1)[:, None]
        circ = x * np.cos(t) + y * np.sin(t)
        p = np.stack([a + 0 * circ, a + r * circ, b + s * circ, b + 0 * circ])
        self.add(p, grid(4, n + 1), col, tag, np.stack([-z + 0 * circ, circ, circ, z + 0 * circ]))

    def render(self, cam, width, n, spp):
        lib = C.CDLL(str(ROOT / "studio.so"))
        lib.studio.argtypes = [
            C.c_void_p,
            C.c_int,
            C.c_void_p,
            C.c_int,
            C.c_int,
            C.c_int,
            C.c_int,
            C.c_void_p,
            C.c_void_p,
        ]
        data = np.vstack(self.parts)
        args = np.array([*cam["eye"], *cam["look"], cam["lens_mm"]], np.float32)
        h = width * 9 // 16
        buf = np.empty((h, width, 3), np.uint8)
        tags = np.empty((h, width), np.int32)
        if lib.studio(
            data.ctypes.data,
            len(data),
            args.ctypes.data,
            width,
            h,
            n,
            spp,
            buf.ctypes.data,
            tags.ctypes.data,
        ):
            raise RuntimeError("Embree failed")
        return Image.fromarray(buf), tags


def actor(m, a, i, theme):
    p = a["p"]
    ang = a["yaw"]
    hip = a["hip"][2]
    top = a["eye"][2] + 0.119

    def loc(x, t, z):
        return V(point(p, ang, x, t, z))

    hues = {
        "study": ("24636D", "E3AE59"),
        "court": ("9E4634", "E4BB73"),
        "hall": ("4D5478", "D4AD60"),
        "store": ("46716C", "E1B976"),
    }
    cloth, border = (
        hues.get(theme, hues["study"])
        if i == 0
        else [("965F38", "EBCA8D"), ("597366", "D8B989")][i % 2]
    )
    skin = ["CC8D64", "AC6845", "DBA47C"][i % 3]
    hair = ["402925", "50372A", "544136"][i % 3]
    seated = a["pose"] == "sit"
    for s in (-1, 1):
        x = s * (0.114 if seated else 0.094)
        foot = 0.282 if seated else 0.018 - s * 0.030
        z = 0.47 if seated else hip * 0.55
        m.pipe(loc(x, foot, 0.055), loc(x, foot, z), 0.068, 0.083, "57483C")
        m.oval(
            loc(x, foot + 0.022, 0.054),
            [0.074, 0.113 if not seated else 0.061, 0.054],
            "422F29",
            yaw=ang,
        )
        if seated:
            m.pipe(loc(s * 0.10, 0, hip + 0.084), loc(x, foot, z + 0.023), 0.078, 0.079, cloth)
    if not seated:
        m.turn(
            p,
            [(0.20, 0.001), (0.2, 0.22), (0.218, 0.224), (0.57, 0.211), (hip + 0.13, 0.17)],
            cloth,
            n=64,
            yaw=ang,
            pleat=0.052,
            aspect=0.79,
        )
        m.turn(p, [(0.23, 0.225), (0.248, 0.225)], border, n=64, yaw=ang, pleat=0.051, aspect=0.791)
    else:
        m.turn(
            loc(0, 0, hip),
            [(0, 0.001), (0, 0.136), (0.045, 0.17), (0.17, 0.171)],
            cloth,
            n=32,
            yaw=ang,
            aspect=0.81,
        )
    waist = hip + 0.143
    m.turn(
        p,
        [
            (hip + 0.055, 0.169),
            (waist, 0.151),
            (top - 0.41, 0.175),
            (top - 0.339, 0.207),
            (top - 0.303, 0.189),
            (top - 0.271, 0.098),
            (top - 0.27, 0.02),
        ],
        cloth,
        n=54,
        yaw=ang,
        pleat=0.027,
        aspect=0.668,
    )
    m.turn(p, [(waist - 0.019, 0.158), (waist + 0.032, 0.164)], "563D2C", yaw=ang, aspect=0.69)
    m.oval(loc(0, 0.115, waist), (0.037, 0.016, 0.027), border, yaw=ang)
    m.pipe(loc(0, 0.012, top - 0.32), loc(0, 0.023, top - 0.148), 0.072, 0.058, skin)
    m.turn(
        p,
        [(top - 0.304, 0.183), (top - 0.287, 0.158), (top - 0.269, 0.097), (top - 0.269, 0.050)],
        border,
        n=36,
        yaw=ang,
        aspect=0.74,
    )
    for j, s in enumerate((-1, 1)):
        sh = a["shoulders"][j]
        hand = V(a["hands"][j])
        el = loc(0.28 * s, 0.045, min(top - 0.563, hand[2] + 0.052))
        wrist = point(hand, ang, -s * 0.006, -0.082, -0.053)
        m.pipe(sh, el, 0.076, 0.069, cloth)
        m.oval(sh, [0.079, 0.079, 0.071], cloth)
        m.oval(el, [0.068, 0.069, 0.067], cloth)
        m.pipe(el, wrist, 0.064, 0.045, cloth)
        m.pipe(V(wrist) * 0.81 + el * 0.19, wrist, 0.056, 0.051, border)
        tag = 11 + i * 10 + j
        m.turn(
            point(hand, ang, 0, -0.014, 0),
            [(-0.081, 0), (-0.073, 0.034), (-0.047, 0.053), (-0.023, 0.053), (0, 0.035), (0, 0)],
            skin,
            tag,
            18,
            ang,
            aspect=1.23,
        )
        for f in range(4):
            m.oval(
                point(hand, ang, (f - 1.5) * 0.022, 0.035, -0.023),
                [0.012, 0.037, 0.015],
                skin,
                tag,
                yaw=ang,
            )
        m.oval(
            point(hand, ang, -s * 0.047, 0.004, -0.031), [0.019, 0.036, 0.019], skin, tag, yaw=ang
        )
    start = len(m.parts)
    e = a["eye"]
    yaw = a["head_yaw"]
    tag = 10 + i * 10

    def face(x, t, z):
        return point(e, yaw, x, t, z)

    m.oval(face(0, 0.004, -0.005), [0.095, 0.098, 0.123], skin, tag, yaw, 28)
    m.oval(face(0, 0.031, -0.057), [0.074, 0.073, 0.068], skin, tag, yaw, 26)
    m.oval(face(0, -0.012, 0.058), [0.103, 0.105, 0.069], hair, tag, yaw, 24)
    m.oval(face(0, -0.062, -0.004), [0.095, 0.061, 0.092], hair, tag, yaw)
    for j in range(8):
        t = j * 2 * pi / 8
        m.oval(
            face(0.070 * math.sin(t), 0.063 * math.cos(t) - 0.015, 0.058 + 0.009 * math.cos(t)),
            [0.042, 0.037, 0.04],
            hair,
            tag,
            yaw,
        )
    for s in (-1, 1):
        m.oval(face(0.092 * s, 0.009, -0.032), [0.017, 0.019, 0.031], skin, tag, yaw)
        m.oval(face(s * 0.037, 0.092, -0.007), [0.009, 0.005, 0.006], "34292A", tag, yaw)
        m.pipe(
            face(s * 0.018, 0.100, 0.016), face(s * 0.055, 0.083, 0.015), 0.005, 0.003, hair, tag
        )
    m.oval(face(0, 0.101, -0.029), [0.014, 0.017, 0.025], skin, tag, yaw)
    m.oval(face(0, 0.103, -0.069), [0.023, 0.003, 0.0035], "884C3B", tag, yaw)
    theta = math.radians(-a["tilt"])
    u = V([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0])
    for part in m.parts[start:]:
        pts = part[:, :18].reshape(-1, 3, 6)
        for col, mid in [(0, e), (3, [0, 0, 0])]:
            q = pts[:, :, col : col + 3] - mid
            pts[:, :, col : col + 3] = (
                mid
                + q * math.cos(theta)
                + np.cross(u, q) * math.sin(theta)
                + (q @ u)[:, :, None] * u * (1 - math.cos(theta))
            )


def furniture(m, o):
    p = o["p"]
    a = o["yaw"]
    k = o["kind"]
    w, span, h = o["size"]

    def here(x, d, z):
        return point(p, a, x, d, z)

    def cube(x, d, z, u, v, t, c="966342", tag=1):
        m.box(here(x, d, z), [u, v, t], a, c, tag)

    if k in ("desk", "seat", "bench"):
        t = 0.057
        cube(0, 0, h - t / 2, w, span, t, "AD774B")
        cube(0, 0, h - 0.083, w - 0.075, span - 0.055, 0.062, "714731")
        for s in (-1, 1):
            for j in (-1, 1):
                x = s * (w / 2 - 0.064)
                d = j * (span / 2 - 0.058)
                cube(x, d, (h - t) / 2, 0.077, 0.074, h - t, "815032")
                cube(x, d, 0.057, 0.087, 0.088, 0.044, "563926")
                cube(x, d, h - 0.155, 0.082, 0.082, 0.021, "B98956")
    elif k in ("chest", "shelf", "plinth"):
        if k == "shelf":
            cube(0, -span * 0.45, h / 2, w, 0.1 * span, h, "563729")
            for s in (-1, 1):
                cube(s * (w / 2 - 0.032), 0, h / 2, 0.064, span, h)
            for j in range(5):
                z = 0.039 + j * (h - 0.078) / 4
                cube(0, 0, z, w, span, 0.078, "78482F")
                if j == 4:
                    continue
                for a0 in range(12):
                    ww = (w - 0.22) / 12
                    hh = 0.12 + 0.135 * (0.52 + 0.46 * math.cos(j * 2.6 + a0 * 13.87))
                    cube(
                        (a0 - 5.5) * ww,
                        0.042,
                        z + 0.039 + hh / 2,
                        ww * 0.95,
                        span * 0.59,
                        hh,
                        ["B47844", "643B24", "805A35", "AA8D67", "885544"][(j + a0) % 5],
                    )
        elif k == "plinth":
            cube(0, 0, h / 2, w * 0.8, span * 0.8, h, "BB9D77", 3)
            for z in (0.07, h - 0.07):
                cube(0, 0, z, w, span, 0.14, "CFB18D", 3)
        else:
            cube(0, 0, h / 2, w - 0.023, span - 0.035, h)
            for z in (0.036, h - 0.048):
                cube(0, 0, z, w, span, 0.072, "683F2B")
            for x in (-0.32 * w, 0.32 * w):
                cube(x, 0, h / 2, 0.058, span, h, "614936")
            cube(0, span * 0.5 - 0.009, h * 0.69, 0.075, 0.018, 0.13, "C9A35A")
    elif k in ("jug", "jar", "amphora", "cup", "bowl", "plate"):
        profile = (
            [
                (0, 0),
                (0, 0.65),
                (0.045, 0.65),
                (0.39, 0.91),
                (0.91, 0.98),
                (1, 1),
                (1, 0.92),
                (0.85, 0.9),
                (0.095, 0.51),
                (0.095, 0),
            ]
            if k in ("plate", "bowl", "cup")
            else [
                (0, 0),
                (0, 0.48),
                (0.07, 0.51),
                (0.28, 0.82),
                (0.49, 0.99),
                (0.65, 0.95),
                (0.79, 0.6),
                (0.86, 0.405),
                (0.94, 0.4),
                (0.96, 0.5),
                (1, 0.51),
                (1, 0.411),
                (0.91, 0.327),
                (0.75, 0.3),
                (0.75, 0),
            ]
        )
        c = dict(
            jug="9C5032",
            jar="C9804E",
            amphora="AC5F38",
            plate="E2C8A0",
            bowl="D2965A",
            cup="8F502E",
        )[k]
        m.turn(p, [(z * h, v * w * 0.5) for z, v in profile], c, n=28, yaw=a, aspect=span / w)
        for low, hi in [(0.416, 0.446), (0.515, 0.53)]:

            def rr(z):
                for (y, r), (y1, r1) in zip(profile[:-1], profile[1:], strict=True):
                    if y <= z < y1:
                        return r + (r1 - r) * (z - y) / (y1 - y)
                raise ValueError()

            m.turn(
                p,
                [(z * h, rr(z) * 0.504 * w) for z in [low, hi]],
                "513A32",
                n=28,
                yaw=a,
                aspect=span / w,
            )
    elif k in ("book", "paper"):
        if k == "book":
            cube(0, 0, h * 0.438, w, span, 0.876 * h, "774231")
        cube(
            0,
            0,
            h * 0.934,
            w * 0.966,
            span * 0.948,
            h * 0.132,
            "EBD5A3" if k == "book" else "EFDDBD",
            0,
        )
        for j in range(8):
            for s in (-1, 1):
                cube(
                    s * w * 0.236,
                    span * (j - 3.5) * 0.089,
                    h - 0.00012,
                    w * (0.335 + 0.037 * math.cos(s + j)),
                    0.002,
                    0.00032,
                    "74573C",
                    0,
                )
    else:
        cube(0, 0, h / 2, w, span, h, "C0A583" if k in ("pier", "wall") else "954E34")


def room(m, stage):
    w, d, h = stage["size"]
    door, width = stage["door"]
    theme = stage.get("theme", "study")
    color = {"hall": "B6BEC0", "court": "E1CAAA", "study": "DFC6A2", "store": "BD9D7D"}.get(
        theme, "DBC8AB"
    )
    paint = {"hall": "525E71", "court": "A04F3E", "study": "7D8671", "store": "8C694B"}.get(
        theme, "695949"
    )
    m.box(
        [w / 2, d / 2, -0.055],
        [w + 0.6, d + 0.6, 0.11],
        0,
        "BDAC91" if theme != "hall" else "ACAA9D",
        2,
    )
    for j, (origin, length) in enumerate(
        [([0, 0, 0], w), ([w, 0, 0], d), ([w, d, 0], w), ([0, d, 0], d)]
    ):

        def segment(x, z, u, t, c=color, th=0.16, tag=3, j=j, origin=origin):
            if u > 0.0001 and t > 0.0001:
                m.box(point(origin, j * 90, x, th * 0.5, z + 0.5 * t), [u, th, t], j * 90, c, tag)

        parts = []
        if j == 0:
            parts = [(0, door - width / 2), (door + width / 2, length)]
            segment(door, min(h, 2.24), width, h - 2.24)
            segment(door, 2.17, width + 0.32, 0.14, "65422E", tag=1)
        elif j in (1, 3):
            cell = length / 3
            for z in range(3):
                x = cell * (z + 0.5)
                gap = cell * 0.405
                parts.extend([(z * cell, x - gap / 2), (x + gap / 2, (z + 1) * cell)])
                segment(x, 0, gap, 1.06)
                segment(x, 2.43, gap, h - 2.43)
                segment(x, 1.035, gap + 0.11, 0.078, "B1A082", 0.31)
                segment(x, 2.41, gap + 0.13, 0.12, "835734", 0.22, 1)
                for frac in (-0.26, 0, 0.26):
                    segment(x + gap * frac, 1.1, 0.034, 1.31, "70533B", 0.058, 1)
        else:
            parts = [(0, length)]
        for left, right in parts:
            mid = (left + right) / 2
            segment(mid, 0, right - left, h)
        bottom = parts if j == 0 else [(0, length)]
        for left, right in bottom:
            for z, t, c in [
                (0, 0.125, "695842"),
                (0.125, 0.58, paint),
                (0.705, 0.024, "E2B475"),
                (0.748, 0.036, paint),
            ]:
                m.box(
                    point(origin, j * 90, (left + right) * 0.5, -0.001, z + t / 2),
                    [right - left, 0.002, t],
                    j * 90,
                    c,
                    3,
                )
        for z, t, c in [(h - 0.366, 0.04, paint), (h - 0.30, 0.12, "765137")]:
            m.box(
                point(origin, j * 90, length / 2, -0.001, z + t / 2), [length, 0.002, t], j * 90, c
            )


def stage(spec, plan):
    m = Art()
    room(m, spec["room"])
    for o in plan["objects"]:
        furniture(m, o)
    for i, a in enumerate(plan["actors"]):
        actor(m, a, i, spec["room"].get("theme", "study"))
    return m
