"""Read the default scene of a static self-contained GLB. Metres, Z up, +Y into the set."""

import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

V = np.asarray
Z = V([0.0, 0.0, 1.0])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def yaw(angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return V([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def transform(d):
    if "matrix" in d:
        return V(d["matrix"], float).reshape(4, 4).T
    x, y, z, w = d.get("rotation", (0, 0, 0, 1))
    r = np.eye(4)
    r[:3, :3] = V(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ) * V(d.get("scale", [1] * 3))
    r[:3, 3] = d.get("translation", [0] * 3)
    return r


def parse(path):
    data = Path(path).read_bytes()
    tag, version, size, n, fmt = struct.unpack_from("<4sIII4s", data)
    if tag != b"glTF" or version != 2 or fmt != b"JSON" or size != len(data):
        raise ValueError("Expected binary glTF 2.0")
    d = json.loads(data[20 : 20 + n])
    length, label = struct.unpack_from("<I4s", data, 20 + n)
    if label != b"BIN\0" or len(d["buffers"]) != 1 or "uri" in d["buffers"][0]:
        raise ValueError("Only self-contained GLB is supported")
    blob = memoryview(data)[28 + n : 28 + n + length]

    def buffer(i):
        item = d["bufferViews"][i]
        off = item.get("byteOffset", 0)
        return blob[off : off + item["byteLength"]]

    def get(i):
        a = d["accessors"][i]
        if "sparse" in a:
            raise ValueError("Expand sparse accessors before loading")
        w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = np.dtype(
            {5126: "<f4", 5121: "u1", 5120: "i1", 5123: "<u2", 5122: "<i2", 5125: "<u4"}[
                a["componentType"]
            ]
        )
        view = a["bufferView"]
        row = d["bufferViews"][view].get("byteStride", dt.itemsize * w)
        b = np.ndarray(
            (a["count"], w),
            dt,
            buffer=buffer(view),
            offset=a.get("byteOffset", 0),
            strides=(row, dt.itemsize),
        )
        if a.get("normalized"):
            b = np.maximum(-1, b.astype("f") / np.iinfo(dt).max)
        return b

    images = []
    cache = {}

    def texture(spec):
        if not spec:
            return -1
        src = d["textures"][spec["index"]]["source"]
        if src not in cache:
            im = d["images"][src]
            if "bufferView" not in im:
                raise ValueError("Embed the images in the GLB")
            with Image.open(io.BytesIO(buffer(im["bufferView"]))) as pic:
                # A small colour atlas per image suffices for the contact sheet.
                rgb = pic.convert("RGB").resize((256, 256), Image.Resampling.BOX)
                cache[src] = len(images)
                images.append(V(rgb))
        return cache[src]

    vertices = []
    faces = []
    count = 0

    def walk(i, parent, visited):
        nonlocal count
        if i in visited:
            raise ValueError("Cycle in node hierarchy")
        node = d["nodes"][i]
        m = (parent @ transform(node)).astype("f")
        if "mesh" in node:
            if "skin" in node:
                raise ValueError("Bake the current pose as a static mesh")
            for prim in d["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    raise ValueError("Export triangle primitives")
                mat = d["materials"][prim["material"]] if "material" in prim else {}
                pbr = mat.get("pbrMetallicRoughness", {})
                attrs = prim["attributes"]
                raw = get(attrs["POSITION"])
                a = np.zeros((len(raw), 14), "f")
                a[:, :3] = raw @ m[:3, :3].T + m[:3, 3]
                ix = (
                    get(prim["indices"]).astype("i").reshape(-1, 3)
                    if "indices" in prim
                    else np.arange(len(raw), dtype="i").reshape(-1, 3)
                )
                if ix.min() < 0 or ix.max() >= len(raw):
                    raise ValueError("Invalid triangle index")
                if "NORMAL" in attrs:
                    a[:, 3:6] = unit(get(attrs["NORMAL"]) @ np.linalg.inv(m[:3, :3]))
                else:
                    p, q, r = a[ix, :3].transpose(1, 0, 2)
                    normal = np.cross(q - p, r - p)
                    for col in ix.T:
                        np.add.at(a[:, 3:6], col, normal)
                    a[:, 3:6] = unit(a[:, 3:6])
                a[:, 6:9] = pbr.get("baseColorFactor", [1.0] * 4)[:3]
                if "COLOR_0" in attrs:
                    a[:, 6:9] *= get(attrs["COLOR_0"])[:, :3]
                a[:, 11] = -1
                tex = pbr.get("baseColorTexture")
                if tex:
                    uv = "TEXCOORD_" + str(tex.get("texCoord", 0))
                    if uv in attrs:
                        a[:, 9:11] = get(attrs[uv])
                        a[:, 11] = texture(tex)
                a[:, 13] = (
                    max(mat.get("emissiveFactor", [0] * 3)) * 5
                    + int("KHR_materials_transmission" in mat.get("extensions", {})) * 0.86
                )
                faces.append(ix + count)
                vertices.append(a)
                count += len(a)
        for j in node.get("children", []):
            walk(j, m, visited | {i})

    m0 = np.eye(4)
    m0[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    for i in d["scenes"][d.get("scene", 0)]["nodes"]:
        walk(i, m0, set())
    if count == 0:
        raise ValueError("Scene is empty")
    v = np.vstack(vertices)
    if not np.isfinite(v).all():
        raise ValueError("Non-finite coordinates")
    return v, np.vstack(faces), images


def figure():
    # Non-identifying standing proxy. Forward is -Y.
    vs = []
    fs = []
    count = 0

    def ringed(cx, cy, sections, hue, pleats=0):
        nonlocal count
        n = 32
        t = np.arange(n)[None, :] * math.tau / n
        h, w, d = V(sections).T[:, :, None]
        r = 1 + pleats * np.sin(t * 9)
        p = np.stack([cx + w * np.cos(t) * r, cy + d * np.sin(t) * r, h + t * 0], 2)
        q = np.arange(len(p) * n).reshape(-1, n)
        left = q[:-1].ravel()
        k = np.roll(q[:-1], -1, axis=1).ravel()
        ix = np.vstack([np.stack([left, k, left + n], 1), np.stack([k, k + n, left + n], 1)])
        v = np.zeros((p.size // 3, 14), "f")
        v[:, :3] = p.reshape(-1, 3)
        a, b, c = v[ix, :3].transpose(1, 0, 2)
        for ids in ix.T:
            np.add.at(v[:, 3:6], ids, np.cross(b - a, c - a))
        v[:, 3:6] = unit(v[:, 3:6])
        v[:, 6:9] = hue
        v[:, 11] = -1
        vs.append(v)
        fs.append(ix + count)
        count += len(v)

    for side in (-1, 1):
        ringed(
            0.116 * side,
            -0.051,
            [(0, 0.062, 0.129), (0.052, 0.068, 0.144), (0.112, 0.049, 0.081), (0.431, 0.078, 0.08)],
            [0.063, 0.044, 0.022],
        )
        ringed(
            0.224 * side,
            0,
            [(0.75, 0.037, 0.056), (0.949, 0.056, 0.087), (1.31, 0.068, 0.1), (1.379, 0.019, 0.04)],
            [0.21, 0.101, 0.067],
            0.052,
        )
    ringed(
        0,
        0,
        [
            (0.097, 0.293, 0.203),
            (0.56, 0.219, 0.157),
            (0.96, 0.183, 0.127),
            (1.034, 0.168, 0.129),
            (1.357, 0.227, 0.137),
            (1.428, 0.093, 0.093),
        ],
        [0.324, 0.139, 0.062],
        0.054,
    )
    ringed(0, 0, [(0.983, 0.208, 0.147), (1.056, 0.195, 0.142)], [0.061, 0.046, 0.023])
    ringed(
        0,
        -0.03,
        [
            (1.37, 0.074, 0.067),
            (1.503, 0.099, 0.112),
            (1.635, 0.093, 0.113),
            (1.694, 0.04, 0.055),
            (1.706, 0, 0),
        ],
        [0.41, 0.202, 0.12],
    )
    ringed(
        0,
        0.023,
        [
            (1.358, 0.124, 0.119),
            (1.581, 0.113, 0.132),
            (1.68, 0.103, 0.127),
            (1.736, 0.035, 0.064),
            (1.739, 0, 0),
        ],
        [0.145, 0.087, 0.063],
    )
    return np.vstack(vs), np.vstack(fs).astype("i"), []


def scene(row, folder):
    folder = Path(folder)
    parts = []
    indices = []
    images = []
    count = 0
    loaded = {}
    people = row["people"]
    if not 1 <= len(people) <= 254:
        raise ValueError("Expected 1 to 254 actors")
    ids = [person["id"] for person in people]
    if len(set(ids)) != len(ids) or row["lead"] not in ids:
        raise ValueError("Supply unique ids and one lead")
    for j, p in enumerate([dict(model=row["place"])] + people):
        path = p.get("model")
        if path not in loaded:
            raw, idx, atlas = parse(folder / path) if path else figure()
            raw[raw[:, 11] >= 0, 11] += len(images)
            images.extend(atlas)
            loaded[path] = (raw, idx)
        raw, idx = loaded[path]
        v = raw.copy() if j else raw
        if j:
            v[:, 12] = j
            r = yaw(p.get("yaw", 0)).astype("f")
            h = p.get("height", 1.7)
            if h <= 0:
                raise ValueError("Actor height must be positive")
            if not path:
                v[:, :3] *= h / 1.739
            v[:, :3] = v[:, :3] @ r.T + V(p["at"])
            v[:, 3:6] = v[:, 3:6] @ r.T
        indices.append(idx + count)
        count += len(v)
        parts.append(v)
    return (
        np.vstack(parts),
        np.ascontiguousarray(np.vstack(indices), "i"),
        np.ascontiguousarray(images, "u1"),
        ids.index(row["lead"]) + 1,
    )
