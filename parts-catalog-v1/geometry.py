"""Small metre-scale mesh builder. +Z is up here, +Y in the packed glTF."""

import json
import struct
from collections import defaultdict
from functools import lru_cache
from math import cos, pi, sin

import numpy as np


rng = np.random.default_rng(747211)
R = rng.uniform
V = np.asarray
parts = defaultdict(lambda: defaultdict(list))


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-12)


def spin(a):
    return V([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1.0]])


def frame(d):
    z = unit(V(d))
    x = unit(np.cross([0, 0, 1] if abs(z[2]) < 0.98 else [0, 1, 0], z))
    return V([x, np.cross(z, x), z]).T


def add(part, mat, p, f, uv, col=1.0, n=None, rot=0, pos=0):
    p = V(p, dtype="f").reshape(-1, 3)
    f = V(f, dtype=np.int32).reshape(-1, 3)
    if n is None:
        e = p[f]
        a = unit(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]))
        n = np.zeros_like(p)
        for j in range(3):
            np.add.at(n, f[:, j], a)
        n = unit(n)
    else:
        n = np.broadcast_to(n, p.shape)
    if not np.isscalar(rot) or rot:
        m = spin(rot) if np.isscalar(rot) else rot
        p = p @ m.T
        n = n @ m.T
    uv = V(uv).reshape(-1, 2)
    if mat.startswith("w"):
        uv = uv * 1.7
    parts[part][mat].append(
        (
            np.float32(p + pos),
            np.float32(n),
            np.float32(uv),
            np.broadcast_to(np.float32(col), p.shape),
            f,
        )
    )


@lru_cache(None)
def grid(h, w):
    i = np.arange(w * (h - 1)).reshape(h - 1, w)[:, :-1].ravel()
    return np.stack((i, i + 1, i + w + 1, i, i + w + 1, i + w), axis=1).reshape(-1, 3)


def lathe(part, mat, pos, profile, col=1.0, k=24, rot=0, rough=0, flute=0, stretch=(1, 1)):
    profile = V(profile)
    a = np.linspace(0, 2 * pi, k + 1)
    r = profile[:, 0, None] * (1 + flute * np.cos(a * 14))
    if rough:
        r = r * (1 + R(-rough, rough, r.shape))
        r[:, -1] = r[:, 0]
    p = np.stack(
        (
            r * np.cos(a) * stretch[0],
            r * np.sin(a) * stretch[1],
            np.broadcast_to(profile[:, 1, None], r.shape),
        ),
        2,
    )
    h = np.r_[0, np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))]
    ds = np.roll(p, -1, axis=1) - np.roll(p, 1, axis=1)
    ds[:, 0] = ds[:, -1] = p[:, 1] - p[:, -2]
    n = unit(np.cross(ds, np.gradient(p, axis=0)))
    uv = np.stack(np.meshgrid(a * profile[:, 0].max(), h), 2)
    if mat.startswith("w"):
        uv = uv[:, :, [1, 0]]
    add(part, mat, p, grid(len(h), k + 1), uv, col, n.reshape(-1, 3), rot, pos)


def pole(part, mat, a, b, r, col=1, k=9, r2=None):
    a, b = V(a), V(b)
    l = np.linalg.norm(b - a)
    r2 = r if r2 is None else r2
    lathe(part, mat, a, [(r * 0.01, 0), (r, 0), (r2, l), (r2 * 0.01, l)], col, k, frame(b - a))


def tube(part, mat, path, r, col=1, k=5):
    path = V(path)
    tangent = unit(np.gradient(path, axis=0))
    x = frame(tangent[0])[:, 0]
    # Parallel transport, including on upright handles and winding cord.
    u = []
    for t in tangent:
        x = unit(x - t * np.dot(t, x))
        u.append(x)
    a = np.linspace(0, 2 * pi, k + 1)
    n = (
        V(u)[:, None, :] * np.cos(a)[None, :, None]
        + np.cross(tangent, u)[:, None, :] * np.sin(a)[None, :, None]
    )
    p = path[:, None, :] + r * n
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    uv = np.stack(np.meshgrid(a * r, s), 2)
    add(part, mat, p, grid(len(s), k + 1), uv, col, n.reshape(-1, 3))


def block(part, mat, pos, size, col=1.0, rot=0, b=0.012, wear=0.25, detail=0):
    # Four chipped courses per block. The top and bottom have independent UVs.
    w, d, h = V(size) * 0.5
    b = min(b, w * 0.38, d * 0.38, h * 0.55)
    sx, sy = detail, min(detail, round(detail * d / w)) if d < w else detail
    poly = []
    for j, (a, c, steps) in enumerate([(-w, -d, sx), (w, -d, sy), (w, d, sx), (-w, d, sy)]):
        m, l = ((w * 2, 0), (0, d * 2), (-w * 2, 0), (0, -d * 2))[j]
        uvb = b / (abs(m) + abs(l))
        start, stop = uvb * R(1, 1 + wear), 1 - uvb * R(1, 1 + wear)
        for t in np.linspace(start, stop, steps + 2):
            poly.append([a + m * t, c + l * t])
    poly = V(poly)
    k = len(poly)
    z = b * R(1 - 0.42 * wear, 1 + 0.63 * wear, (2, k))
    scale = R(0.6, 1.55, (2, k)) * wear + 1 - wear
    rings = np.tile(poly, (4, 1, 1))
    for i, j in [(0, 0), (3, 1)]:
        rings[i] *= 1 - (scale[j, :, None] * b * 0.85) / [w, d]
    rings += R(-0.41, 0.41, rings.shape) * b * wear
    p = np.concatenate(
        (rings, np.stack([-np.full(k, h), z[0] - h, h - z[1], np.full(k, h)])[:, :, None]), 2
    )
    p[:, :, 2] += R(-0.29, 0.29, (4, k)) * wear * b
    sides = np.concatenate([p, p[:, :1]], 1)
    # A small amount of edge wrap on the normals keeps the sunlit arrises narrow.
    ring_dir = unit(np.roll(poly, -1, axis=0) - poly)
    xy = unit(ring_dir + np.roll(ring_dir, 1, axis=0))[:, [1, 0]] * [1, -1]
    n = np.zeros((4, k + 1, 3))
    n[:, :k, :2] = xy
    n[:, :k, 2] = np.array([-0.99, -0.08, 0.08, 0.99])[:, None]
    n[:, -1] = n[:, 0]
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sides[1], axis=0), axis=1))]
    uv = np.stack(np.broadcast_arrays(t, sides[:, :, 2]), axis=2)
    if mat.startswith("w") and h > max(w, d):
        uv = uv[:, :, [1, 0]]
    tint = np.broadcast_to(col, 3) * R(1 - 0.18 * wear, 1 + 0.06 * wear, (4, k + 1, 1))
    if mat.startswith("s"):
        tint *= np.array([0.54, 0.83, 0.97, 0.82])[:, None, None]
    tint[:, -1] = tint[:, 0]
    add(part, mat, sides, grid(4, k + 1), uv, tint.reshape(-1, 3), unit(n).reshape(-1, 3), rot, pos)
    for i, sign in [(0, -1), (3, 1)]:
        cap = p[i]
        pts = np.vstack([cap, cap.mean(axis=0)])
        faces = np.array([[k, j, (j + 1) % k] for j in range(k)])[:, ::sign]
        norm = np.tile([0.0, 0.0, sign], (k + 1, 1))
        norm[:k, :2] = xy * (0.08 if mat.startswith("s") else 0.025)
        tint = V(col) * np.ones((k + 1, 1))
        if mat.startswith("s"):
            tint[:k] *= R(0.57, 0.91, (k, 1)) if wear > 0.52 else 0.93
        add(part, mat, pts, faces, pts[:, :2], tint, unit(norm), rot, pos)


def gltf(v):
    return v[:, [0, 2, 1]] * np.float32([1, 1, -1])


def collect(items):
    verts, ns, uv, colors, indices = zip(*items)
    offsets = np.cumsum([0] + [len(p) for p in verts])
    return (
        *[np.concatenate(x) for x in (verts, ns, uv, colors)],
        np.concatenate([f + i for f, i in zip(indices, offsets)]),
    )


def clear(seed):
    parts.clear()
    rng.bit_generator.state = np.random.default_rng(seed).bit_generator.state


def pack(dest, variant=0):
    streams = defaultdict(list)
    for part in parts.values():
        for key, items in part.items():
            color = (np.frombuffer(bytes.fromhex(key[1:]), "B").astype(float) / 255) ** 2.2
            p, n, uv, c, f = collect(items)
            streams[key[0]].append((p, n, uv, c * color, f))
    points = np.vstack([p for items in streams.values() for p, *_ in items])
    z0 = points[:, 2].min()
    center = points.mean(0)
    center[:2] = (points.min(0)[:2] + points.max(0)[:2]) / 2
    center[2] = z0
    scale = [1 + 0.007 * variant, 1 + 0.012 * variant, 1 + 0.018 * variant]
    doc = dict(
        asset=dict(version="2.0"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0)],
        meshes=[dict(primitives=[])],
        materials=[],
        bufferViews=[],
        accessors=[],
    )
    data = bytearray()

    def store(a, t):
        kind = 5125 if t == "SCALAR" else 5126
        a = np.ascontiguousarray(a, "<u4" if t == "SCALAR" else "<f4")
        elem = dict(bufferView=len(doc["bufferViews"]), type=t, count=len(a), componentType=kind)
        if t == "VEC3":
            elem.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        doc["bufferViews"].append(
            dict(
                buffer=0,
                byteOffset=len(data),
                byteLength=a.nbytes,
                target=34963 if kind == 5125 else 34962,
            )
        )
        doc["accessors"].append(elem)
        data.extend(a.tobytes())
        return len(doc["accessors"]) - 1

    for j, (key, items) in enumerate(sorted(streams.items())):
        p, n, uv, c, f = collect(items)
        c *= np.array([1 + 0.021 * variant, 1 - 0.019 * variant, 1 + 0.013 * variant])
        n = unit(n / scale)
        n[np.linalg.norm(n, axis=1) < 0.999] = [0, 0, 1]
        attr = dict(
            POSITION=store(gltf((p - center) * scale), "VEC3"),
            NORMAL=store(gltf(n), "VEC3"),
            TEXCOORD_0=store(uv, "VEC2"),
            COLOR_0=store(np.clip(c, 0, 1), "VEC3"),
        )
        mat = dict(
            name="finish_" + key,
            pbrMetallicRoughness=dict(
                metallicFactor=0.79 if key == "g" else 0.0,
                roughnessFactor={"g": 0.31, "p": 0.23}.get(key, 0.81),
            ),
            doubleSided=True,
        )
        if key == "l":
            mat["emissiveFactor"] = [1, 0.4, 0.05]
        doc["materials"].append(mat)
        doc["meshes"][0]["primitives"].append(
            dict(attributes=attr, indices=store(f.ravel(), "SCALAR"), material=j)
        )
    doc["buffers"] = [dict(byteLength=len(data))]
    js = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    js += b" " * (-len(js) % 4)
    dest.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(data), len(js), b"JSON")
        + js
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
    return np.ptp(points, axis=0) * scale, center
