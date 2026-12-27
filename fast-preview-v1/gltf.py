"""Read the default scene of an animated self-contained GLB. Metres, Z up, +Y into the set."""

import io
import json
import math
import struct
from dataclasses import dataclass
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


def srgb(rgb):
    return np.where(rgb < 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def interpolate(keys, t):
    kind, times, values, rotation = keys
    if t <= times[0]:
        return values[1 if kind == "CUBICSPLINE" else 0]
    if t >= times[-1]:
        return values[-2 if kind == "CUBICSPLINE" else -1]
    j = np.searchsorted(times, t, side="right")
    dt = times[j] - times[j - 1]
    f = (t - times[j - 1]) / dt
    if kind == "STEP":
        return values[j - 1]
    if kind == "CUBICSPLINE":
        a, b, c, d = values[3 * j - 2 : 3 * j + 2]
        v = (
            a * (1 + f * f * (2 * f - 3))
            + b * dt * f * (1 - f) ** 2
            + c * dt * f * f * (f - 1)
            + d * f * f * (3 - 2 * f)
        )
        return unit(v) if rotation else v
    a, b = values[j - 1], values[j]
    if not rotation:
        return a * (1 - f) + b * f
    dot = a @ b
    if dot < 0:
        b = -b
        dot = -dot
    if dot > 0.9995:
        return unit(a + (b - a) * f)
    theta = math.acos(dot)
    return (a * math.sin((1 - f) * theta) + b * math.sin(f * theta)) / math.sin(theta)


AXIS = np.array([[1.0, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])


@dataclass
class Asset:
    v: np.ndarray
    f: np.ndarray
    rgb: np.ndarray
    nodes: list
    tree: list
    bindings: list
    animations: dict

    def matrices(self, settings, t):
        clip = settings.get("animation")
        change = {}
        if clip is not None:
            length, channels = self.animations[clip]
            t = t * settings.get("speed", 1) + settings.get("offset", 0)
            if length > 0 and settings.get("loop", True):
                t %= length
            for index, path, keys in channels:
                change.setdefault(index, {})[path] = interpolate(keys, t)
        root = np.eye(4)
        root[:3, :3] = yaw(settings.get("yaw", 0)) * settings.get("scale", 1)
        root[:3, 3] = settings.get("at", [0, 0, 0])
        paths = {-1: root @ AXIS}
        for i, parent in self.tree:
            paths[i] = paths[parent] @ transform(self.nodes[i] | change.get(i, {}))
        joint = np.stack([paths[i] @ bind for i, bind in self.bindings])
        out = np.zeros((len(joint), 2, 3, 4), "f")
        out[:, 0] = joint[:, :3]
        out[:, 1, :, :3] = np.linalg.inv(joint[:, :3, :3]).transpose(0, 2, 1)
        if not np.isfinite(out).all():
            raise ValueError("Invalid pose")
        return out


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
        w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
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
                # Keep one fixed-resolution albedo tile per embedded source.
                rgb = pic.convert("RGB").resize((512, 512), Image.Resampling.BOX)
                cache[src] = len(images)
                images.append(srgb(V(rgb, dtype="f") / 255.0))
        return cache[src]

    vertices = []
    faces = []
    count = 0

    tree = []
    bindings = []
    palettes = {}

    def walk(i, parent, visited):
        nonlocal count
        if i in visited:
            raise ValueError("Cycle in node hierarchy")
        node = d["nodes"][i]
        tree.append((i, parent))
        if "mesh" in node:
            sk = node.get("skin")
            if sk is None:
                start = len(bindings)
                bindings.append((i, np.eye(4)))
            else:
                skin = d["skins"][sk]
                joints = skin["joints"]
                if sk not in palettes:
                    palettes[sk] = len(bindings)
                    inverse = (
                        get(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
                        if "inverseBindMatrices" in skin
                        else [np.eye(4)] * len(joints)
                    )
                    bindings.extend(zip(joints, inverse, strict=True))
                start = palettes[sk]
            for prim in d["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    raise ValueError("Export triangle primitives")
                mat = d["materials"][prim["material"]] if "material" in prim else {}
                pbr = mat.get("pbrMetallicRoughness", {})
                attrs = prim["attributes"]
                raw = get(attrs["POSITION"])
                a = np.zeros((len(raw), 22), "f")
                a[:, :3] = raw
                a[:, 12] = i
                if sk is None:
                    a[:, 14] = start
                    a[:, 18] = 1
                else:
                    if "JOINTS_1" in attrs:
                        raise ValueError("Limit bone weights to four per vertex")
                    ids = get(attrs["JOINTS_0"]).astype("i")
                    weights = get(attrs["WEIGHTS_0"]).astype("f")
                    if (
                        ids.min() < 0
                        or ids.max() >= len(joints)
                        or weights.min() < 0
                        or np.any(weights.sum(1) <= 0)
                    ):
                        raise ValueError("Invalid skin")
                    a[:, 14:18] = ids + start
                    a[:, 18:22] = weights / weights.sum(1, keepdims=True)
                ix = (
                    get(prim["indices"]).astype("i").reshape(-1, 3)
                    if "indices" in prim
                    else np.arange(len(raw), dtype="i").reshape(-1, 3)
                )
                if ix.min() < 0 or ix.max() >= len(raw):
                    raise ValueError("Invalid triangle index")
                if "NORMAL" in attrs:
                    a[:, 3:6] = unit(get(attrs["NORMAL"]))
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
            walk(j, i, visited | {i})

    for i in d["scenes"][d.get("scene", 0)]["nodes"]:
        walk(i, -1, set())
    if len({i for i, parent in tree}) != len(tree):
        raise ValueError("Each node needs one parent")
    if count == 0:
        raise ValueError("Empty mesh")
    v = np.vstack(vertices)
    if not np.isfinite(v).all():
        raise ValueError("Invalid vertices")
    clips = {}
    for index, animation in enumerate(d.get("animations", [])):
        name = animation.get("name", str(index))
        duration = 0
        channels = []
        for ch in animation["channels"]:
            sp = animation["samplers"][ch["sampler"]]
            kind = sp.get("interpolation", "LINEAR")
            path = ch["target"]["path"]
            if kind not in ["STEP", "LINEAR", "CUBICSPLINE"] or path not in [
                "translation",
                "rotation",
                "scale",
            ]:
                raise ValueError("Expected animated TRS")
            times = get(sp["input"]).ravel().astype(float)
            values = get(sp["output"]).astype(float)
            if len(values) != len(times) * (3 if kind == "CUBICSPLINE" else 1) or np.any(
                np.diff(times) <= 0
            ):
                raise ValueError("Invalid animation")
            duration = max(duration, float(times[-1]))
            channels.append((ch["target"]["node"], path, (kind, times, values, path == "rotation")))
        clips[name] = (duration, channels)
    return Asset(
        v,
        np.ascontiguousarray(np.vstack(faces), "i"),
        np.ascontiguousarray(images, "f"),
        d["nodes"],
        tree,
        bindings,
        clips,
    )
