"""Small closed test meshes and procedural stills. No file or network access."""

from math import pi
import numpy as np
import json, io, struct
from PIL import Image


def profile(kind, old):
    # height, radius in millimetres. Return through the hollow inside.
    outer = [
        [
            (0, 43),
            (4, 48),
            (8, 47),
            (14, 42),
            (26, 56),
            (48, 65),
            (75, 69),
            (94, 67),
            (112, 59),
            (129, 40),
            (139, 26),
            (147, 22),
            (171, 20),
            (178, 27),
            (184, 26),
            (186, 24),
        ],
        [
            (0, 34),
            (3, 39),
            (8, 39),
            (13, 33),
            (18, 47),
            (21, 58),
            (31, 76),
            (44, 89),
            (61, 98),
            (80, 102),
            (87, 106),
            (93, 106),
            (96, 103),
        ],
        [
            (0, 55),
            (2, 59),
            (5, 60),
            (9, 54),
            (18, 52),
            (39, 53),
            (137, 61),
            (144, 65),
            (149, 63),
            (152, 60),
        ],
    ][kind]
    if old:
        outer = [(0, outer[0][1]), (13, outer[2][1]), outer[len(outer) // 2], outer[-3], outer[-1]]
    inside = [(outer[-1][0], outer[-1][1] - 7)]
    inside += [(z, r - 8) for z, r in outer[-2::-1] if z > 15]
    inside.append((14, outer[0][1] - 10))
    return np.array(outer + inside, float) * 0.001, len(outer)


def vessel(kind, old=False):
    profile_m, _ = profile(kind, old)
    n = 28 if old else 64
    phi = np.arange(n) * (2 * pi / n)
    xyz = [[r * np.cos(a), r * np.sin(a), z] for z, r in profile_m for a in phi]
    end = len(xyz)
    xyz.extend([[0, 0, 0], [0, 0, profile_m[-1, 0]]])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend([[end, j, i], [end + 1, end - n + i, end - n + j]])
        for row in range(0, end - n, n):
            a, b = i + row, j + row
            faces.extend([[a, b, b + n], [a, b + n, a + n]])
    return {
        "name": "body",
        "xyz": xyz,
        "faces": faces,
        "material": ["fired clay", "slip", "bronze"][kind],
    }


def cube(key, origin=(0, 0, 0), size=0.05):
    coords = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]]
    f = []
    for a, b, c, d in [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]:
        f.extend([[a, b, c], [a, c, d]])
    return dict(name=key, xyz=(np.array(coords) * size + origin).tolist(), faces=f, material="clay")


def as_obj(p):
    lines = ["o " + p["name"], "usemtl " + p["material"]]
    lines.extend("v %.8f %.8f %.8f" % tuple(q) for q in p["xyz"])
    lines.extend("f %d %d %d" % tuple(q) for q in np.array(p["faces"]) + 1)
    return ("\n".join(lines) + "\n").encode()


def as_glb(p):
    xyz = np.array(p["xyz"], "<f4")
    faces = np.array(p["faces"], "<u4")
    raw = xyz.tobytes() + faces.tobytes()
    header = dict(
        asset={"version": "2.0"},
        scene=0,
        scenes=[{"nodes": [0]}],
        nodes=[{"mesh": 0, "name": p["name"]}],
        buffers=[{"byteLength": len(raw)}],
        bufferViews=[
            dict(buffer=0, byteLength=xyz.nbytes),
            dict(buffer=0, byteOffset=xyz.nbytes, byteLength=faces.nbytes),
        ],
        accessors=[
            dict(
                bufferView=0,
                componentType=5126,
                count=len(xyz),
                type="VEC3",
                min=xyz.min(0).tolist(),
                max=xyz.max(0).tolist(),
            ),
            dict(bufferView=1, componentType=5125, count=faces.size, type="SCALAR"),
        ],
        meshes=[dict(primitives=[dict(attributes={"POSITION": 0}, indices=1, material=0)])],
        materials=[dict(name=p["material"])],
    )
    text = json.dumps(header).encode()
    text += b" " * (-len(text) % 4)
    return (
        struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(raw), len(text), 0x4E4F534A)
        + text
        + struct.pack("<I4s", len(raw), b"BIN\0")
        + raw
    )


def track():
    t = np.arange(80) / 24.0
    points = np.zeros((len(t), 3, 3))
    points[:, 0, 0] = 0.11
    points[:, 1, 0] = -0.11
    points[:, 2, 0] = 0.085 * np.sin(3.1 * t)
    points[:, 2, 2] = 0.7 + 0.155 * np.cos(2.7 * t)
    return dict(
        points=points.tolist(),
        feet=[0, 1],
        contact=np.ones((len(t), 2), int).tolist(),
        light=(0.52 + 0.072 * np.sin(3.9 * t)).tolist(),
        fps=24,
    )


def picture(k, old=False, offset=0.0):
    p, num = profile(k, old)
    w, h = 704, 544
    W = [0.313, 0.346, 0.286][k]
    x, z = np.meshgrid(
        (np.arange(w) + 0.5 - w / 2) * W / w,
        (h / 2 - 0.5 - np.arange(h)) * W / w + [0.083, 0.05, 0.077][k],
    )
    angle = 0.359
    c, s = np.cos(angle), np.sin(angle)
    bg = np.clip(0.55 + 0.91 * z - 0.28 * x, 0.32, 0.86)
    shadow = np.exp(-((x - 0.022) ** 2 + (z + 0.002) ** 2 * 8) / (0.061**2))
    light = (bg - 0.202 * shadow - 0.31 * np.exp(-(x * x + z * z * 11) / 0.0026)).clip(0.066, 0.82)
    a = light[..., None] * [0.832, 0.774, 0.674]
    z = z - c * offset
    near = np.full_like(z, 1e6)
    # Orthographic rays through each conical frustum. Positive Y points away.
    pts = np.vstack([p, [p[-1, 0], 0.0]])
    for j, ((z0, r0), (z1, r1)) in enumerate(zip(pts, pts[1:])):
        if z0 == z1:
            choices = [(z - z0 * c) / s]
        else:
            slope = (r1 - r0) / (z1 - z0)
            r = r0 + slope * (z / c - z0)
            b = slope * s / c
            disc = r * r - x * x * (1 - b * b)
            q = np.sqrt(np.maximum(0, disc))
            choices = [(-r * b - q) / (1 - b * b), (-r * b + q) / (1 - b * b)]
        for y in choices:
            Z = (z - y * s) / c
            radius = np.hypot(x, y)
            take = (y < near) & (
                (radius >= min(r0, r1)) & (radius <= max(r0, r1))
                if z0 == z1
                else (disc >= 0) & (Z >= min(z0, z1)) & (Z <= max(z0, z1))
            )
            if not take.any():
                continue
            near[take] = y[take]
            theta = np.arctan2(x[take], -y[take])
            edge = Z[take]
            normal = np.arctan2(r0 - r1, z1 - z0)
            key = (-0.525 * np.sin(theta) + 0.642 * np.cos(theta)) * np.cos(normal) + 0.59 * np.sin(
                normal
            )
            speck = np.sin(152 * edge + 1.62 * np.cos(17 * theta))
            shade = 0.142 + 0.582 * np.maximum(0, key) + 0.073 * np.cos(theta) ** 2 + 0.021 * speck
            if j >= num:
                shade *= 0.46 + 0.51 * (edge / np.max(p[:, 0])) ** 6
            rgb = shade[:, None] * np.array(
                [[0.921, 0.344, 0.116], [0.75, 0.49, 0.242], [0.452, 0.304, 0.108]][k]
            )
            if k == 2:
                rgb += ((np.maximum(0, np.cos(theta + 0.59)) ** 26) * 0.42)[:, None] * [1, 0.824, 0.553]
            if not old:
                center = [0.086, 0.07, 0.103][k]
                delta = abs(edge - center)
                bands = (abs(delta - 0.017) < 0.0016) | (abs(delta - 0.012) < 0.00095)
                motif = np.abs(edge - center - 0.0063 * np.sin(theta * 11)) < 0.00145
                rgb[bands | motif] = shade[bands | motif, None] * (
                    [0.131, 0.088, 0.053] if k != 2 else [0.081, 0.167, 0.14]
                )
                rgb[abs(delta - 0.02) < 0.00095] = shade[abs(delta - 0.02) < 0.00095, None] * [
                    1.29,
                    0.874,
                    0.516,
                ]
            a[take] = rgb
    a += np.random.default_rng(47).normal(0, 0.004, (h, w, 1))
    out = io.BytesIO()
    Image.fromarray((255 * a.clip(0, 1) ** 0.48).astype("B")).save(out, format="PNG")
    return out.getvalue(), dict(
        camera=dict(width_m=W, elevation_rad=angle, target_z_m=[0.083, 0.05, 0.077][k]),
        light=[-0.525, -0.642, 0.59],
    )
