"""Read local static GLB meshes. Source programs and embedded URIs are never run."""

from pathlib import Path
import ctypes as C
import math, json, struct
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
lib = None
V = np.asarray


def unit(p):
    return p / np.maximum(1e-9, np.linalg.norm(p, axis=-1, keepdims=True))


def matrix(node):
    if "matrix" in node:
        return V(node["matrix"]).reshape(4, 4).T
    x, y, z, w = unit(V(node.get("rotation", [0, 0, 0, 1]), float))
    m = np.eye(4)
    m[:3, :3] = V(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
        ]
    ) * V(node.get("scale", [1, 1, 1]))
    m[:3, 3] = node.get("translation", [0, 0, 0])
    return m


def load_mesh(path):
    raw = path.read_bytes()
    tag, version, size, jlen, fmt = struct.unpack_from("<4sIII4s", raw)
    if (tag, version, size, fmt) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("GLB 2.0 が必要")
    doc = json.loads(raw[20 : 20 + jlen])
    length, kind = struct.unpack_from("<I4s", raw, 20 + jlen)
    if kind != b"BIN\0" or length + jlen + 28 > size:
        raise ValueError("GLB のデータ境界")
    buf = memoryview(raw)[28 + jlen : 28 + jlen + length]

    def read(idx):
        a = doc["accessors"][idx]
        b = doc["bufferViews"][a["bufferView"]]
        if b["buffer"] != 0 or "sparse" in a:
            raise ValueError("外部または疎な配列")
        dtype = np.dtype(
            {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[
                a["componentType"]
            ]
        )
        cols = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        stride = b.get("byteStride", dtype.itemsize * cols)
        off = a.get("byteOffset", 0)
        n = a["count"]
        if (
            off < 0
            or not 0 < n <= 12000000
            or stride < dtype.itemsize * cols
            or off + stride * (n - 1) + cols * dtype.itemsize > b["byteLength"]
        ):
            raise ValueError("頂点または面の件数・境界")
        r = np.ndarray(
            (n, cols), dtype, buf, off + b.get("byteOffset", 0), (stride, dtype.itemsize)
        )
        if a.get("normalized"):
            r = r.astype(float) / np.iinfo(dtype).max
        return r

    vv = []
    ff = []
    total = 0

    def walk(i, base, trail):
        nonlocal total
        if i in trail or len(trail) > 64:
            raise ValueError("階層の循環または深さ")
        item = doc["nodes"][i]
        m = base @ matrix(item)
        for sub in item.get("children", []):
            walk(sub, m, trail + [i])
        if "mesh" not in item:
            return
        if "skin" in item:
            raise ValueError("スキニングには別の描画器が必要")
        for piece in doc["meshes"][item["mesh"]]["primitives"]:
            if piece.get("mode", 4) != 4:
                continue
            a = piece["attributes"]
            p = read(a["POSITION"]) @ m[:3, :3].T + m[:3, 3]
            f = (
                read(piece["indices"]).astype(np.int64) if "indices" in piece else np.arange(len(p))
            ).reshape(-1, 3)
            if f.min() < 0 or f.max() >= len(p) or total + len(p) > 3000000:
                raise ValueError("頂点範囲")
            if "NORMAL" in a:
                n = unit(read(a["NORMAL"]) @ np.linalg.inv(m[:3, :3]))
            else:
                n = np.zeros_like(p)
                x, y, z = p[f].transpose(1, 0, 2)
                for j in range(3):
                    np.add.at(n, f[:, j], np.cross(y - x, z - x))
                n = unit(n)
            mat = doc["materials"][piece["material"]] if "material" in piece else {}
            pbr = mat.get("pbrMetallicRoughness", {})
            color = V(pbr.get("baseColorFactor", [1, 1, 1, 1]))[:3]
            if "COLOR_0" in a:
                color = read(a["COLOR_0"])[:, :3] * color
            elif "baseColorFactor" not in pbr:
                color = [0.62, 0.576, 0.482]
            uv = read(a["TEXCOORD_0"]) if "TEXCOORD_0" in a else p[:, :2]
            finish = {
                "finish_w": 1,
                "finish_s": 2,
                "finish_f": 3,
                "finish_g": 4,
                "finish_p": 5,
                "finish_l": 6,
            }.get(mat.get("name"), 4 if pbr.get("metallicFactor", 0) > 0.5 else 0)
            vv.append(np.c_[p, n, np.broadcast_to(color, p.shape), uv, np.full(len(p), finish)])
            ff.append(f + total)
            total += len(p)

    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(i, V([[1.0, 0, 0, 0], [0, 0, -1.0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]]), [])
    if not vv:
        raise ValueError("三角形がない")
    v = np.ascontiguousarray(np.vstack(vv), "f")
    if v.shape[1] != 12 or not np.isfinite(v).all():
        raise ValueError("頂点の形式")
    return v, np.ascontiguousarray(np.vstack(ff), "i")


def camera(p):
    # Tight perspective fit with equal margins, horizontal field of view 29°.
    scale = 2 * math.tan(math.radians(14.5))
    axis = unit(V([0.523, -1, 0.478]))
    right = unit(np.cross(-axis, [0, 0, 1]))
    up = np.cross(right, -axis)
    target = (p.min(0) + p.max(0)) / 2
    for i in range(3):
        r = p - target
        x, y, z = r @ right, r @ up, r @ axis
        dist = np.max(z + np.maximum(abs(x) / 0.428, abs(y) / 0.260) / scale)
        delta = x / (dist - z)
        height = y / (dist - z)
        if i < 2:
            target += (
                dist
                * 0.5
                * ((delta.min() + delta.max()) * right + (height.min() + height.max()) * up)
            )
    return target + dist * axis, target, scale


def render(card, asset, quality):
    """An adapter receives data, an approved local asset path and a quality preset."""
    global lib
    if lib is None:
        lib = C.CDLL(str(ROOT / "work/ray.so"))
        lib.image.restype = None
    v, f = load_mesh(asset)
    p = v[:, :3]
    span = np.ptp(p, axis=0).max()
    if span <= 0:
        raise ValueError("寸法がゼロ")
    p -= (p.max(0) + p.min(0)) / 2
    p /= span
    p[:, 2] -= p[:, 2].min()
    ptr = lambda a: C.c_void_p(a.ctypes.data)
    if not lib.setup(ptr(v), len(v), ptr(f), len(f)):
        raise ValueError("描画器の初期化")
    eye, aim, scale = camera(p)
    dye = card.get("backdrop", "c4b5a2")
    if len(dye) != 6:
        raise ValueError("背景色")
    bg = (np.frombuffer(bytes.fromhex(dye), "B") / 255.0) ** 2.2
    if bg.shape != (3,):
        raise ValueError("背景色")
    width, aa, count = {"standard": (544, 3, 6), "small": (368, 2, 4), "test": (256, 1, 3)}[quality]
    result = []
    for i in range(4):
        cfg = np.array([*eye, *aim, scale * (0.57 if i == 3 else 1), *bg], "f")
        im = np.empty((width * 5 // 8, width, 3), "B")
        lib.image(width, len(im), i, aa, count, ptr(cfg), ptr(im))
        result.append(Image.fromarray(im))
    return result
