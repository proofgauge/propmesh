"""Read glTF 2.0 geometry and animation without launching a modelling program.
Sidecar points are in metres, with Z up. Native positions are converted once.
"""

from dataclasses import dataclass
import json, struct, re
from pathlib import Path
import numpy as np

V = np.asarray
Z = V([0.0, 0.0, 1.0])
BASIS = V([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])


def unit(p):
    return p / np.maximum(1e-12, np.linalg.norm(p, axis=-1, keepdims=True))


def rotation(q):
    x, y, z, w = unit(V(q, dtype=float))
    return V(
        [
            [1 - 2 * y * y - 2 * z * z, 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * x * x - 2 * z * z, 2 * (z * y - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * x * x - 2 * y * y],
        ]
    )


def roleof(name):
    for word, key in [
        ("head", "head"),
        ("foot", "foot"),
        ("hand", "hand"),
        ("cup", "cup"),
        ("chair", "chair"),
        ("door", "door"),
        ("table", "table"),
        ("ground", "floor"),
        ("floor", "floor"),
        ("column", "pillar"),
        ("pillar", "pillar"),
        ("cloth", "cloth"),
        ("body", "body"),
        ("person", "body"),
        ("wall", "wall"),
    ]:
        if word in name.lower():
            return key
    return "object"


@dataclass
class Part:
    name: str
    meta: dict
    p: np.ndarray
    f: np.ndarray
    color: np.ndarray
    heading: float
    index: int

    def __post_init__(self):
        self.lo = self.p.min(0)
        self.hi = self.p.max(0)
        self.c = (self.lo + self.hi) * 0.5
        self.role = self.meta.get("role", roleof(self.name))
        self.actor = self.meta.get("actor", "")
        self.obj = self.meta.get("object", self.name)
        self.key = self.name
        self.active = self.meta.get(
            "solid",
            self.role
            not in (
                "decoration",
                "floor",
                "table",
                "wall",
                "backdrop",
                "shadow",
                "light",
            ),
        )


def read(path, sidecar=None, frame=0):
    blob = Path(path).read_bytes()
    m, v, size, n, t = struct.unpack_from("<4s4I", blob)
    if (m, v, size, t) != (b"glTF", 2, len(blob), 0x4E4F534A):
        raise ValueError("expected glTF 2.0 GLB")
    data = json.loads(blob[20 : 20 + n])
    off = 28 + n
    length, btype = struct.unpack_from("<II", blob, n + 20)
    if btype != 0x004E4942 or off + length > size:
        raise ValueError("bad BIN section")

    def array(i):
        a = data["accessors"][i]
        if "sparse" in a:
            raise ValueError("expand sparse accessors before export")
        view = data["bufferViews"][a["bufferView"]]
        if view.get("buffer", 0) != 0:
            raise ValueError("embed geometry in the first buffer")
        dtype = np.dtype(
            {
                5120: "i1",
                5121: "u1",
                5122: "<i2",
                5123: "<u2",
                5125: "<u4",
                5126: "<f4",
            }[a["componentType"]]
        )
        cols = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1, "MAT4": 16}[a["type"]]
        step = view.get("byteStride", dtype.itemsize * cols)
        pos = off + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        if pos < off or step < cols * dtype.itemsize or a["count"] < 1:
            raise ValueError("invalid accessor")
        out = np.ndarray(
            (a["count"], cols),
            dtype,
            buffer=blob,
            offset=pos,
            strides=(step, dtype.itemsize),
        )
        if a.get("normalized"):
            out = np.maximum(-1, out.astype("f") / np.iinfo(dtype).max)
        return out

    meta = dict(data.get("extras", {}).get("inspection", {}))
    if sidecar:
        opt = json.loads(Path(sidecar).read_text(encoding="utf8"))
        for k, x in opt.items():
            if isinstance(x, dict) and isinstance(meta.get(k), dict):
                meta[k] = {**meta[k], **x}
            else:
                meta[k] = x
    notes = []
    parts = []
    points = {}
    tracks = []
    channels = {}
    nodes = data["nodes"]
    fps = float(meta.get("fps", 24))
    if not 0 < fps <= 240 or frame < 0:
        raise ValueError("invalid time base")
    names = [node.get("name", "node-%d" % i) for i, node in enumerate(nodes)]
    counts = {}
    for j, key in enumerate(names):
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > 1:
            names[j] = key + "-" + str(j)
    if data.get("animations"):
        clip = data["animations"][meta.get("clip", 0)]
        for ch in clip["channels"]:
            dest = ch["target"]
            sam = clip["samplers"][ch["sampler"]]
            if dest["path"] not in ("translation", "rotation", "scale"):
                raise ValueError("bake morph targets to meshes")
            ts = array(sam["input"]).ravel()
            if (
                len(ts) < 1
                or not np.isfinite(ts).all()
                or ts[0] < 0
                or np.any(np.diff(ts) <= 0)
            ):
                raise ValueError("invalid times")
            interp = sam.get("interpolation", "LINEAR")
            if interp not in ("LINEAR", "STEP"):
                raise ValueError("bake cubic splines to linear keys")
            channels[(dest["node"], dest["path"])] = (ts, array(sam["output"]), interp)

    def eval_at(i, key, default, t):
        if (i, key) not in channels:
            return nodes[i].get(key, default)
        times, values, interp = channels[i, key]
        a = np.searchsorted(times, t, side="right") - 1
        if a < 0:
            return values[0]
        if a >= len(times) - 1 or interp == "STEP":
            return values[a]
        f = (t - times[a]) / (times[a + 1] - times[a])
        l, r = values[a : a + 2]
        if key == "rotation":
            w = l @ r
            if w < 0:
                r = -r
                w = -w
            if w < 0.9995:
                angle = np.arccos(w)
                return unit(np.sin((1 - f) * angle) * l + np.sin(f * angle) * r)
        return l * (1 - f) + r * f

    scene = data["scenes"][data.get("scene", 0)]
    visit = []

    def crawl(i, parent):
        if i < 0 or i >= len(nodes) or i in seen:
            raise ValueError("invalid node hierarchy")
        seen.add(i)
        visit.append((i, parent))
        for j in nodes[i].get("children", []):
            crawl(j, i)

    seen = set()
    for i in scene["nodes"]:
        crawl(i, None)

    def pose(t):
        world = {}
        for i, parent in visit:
            node = nodes[i]
            if "matrix" in node:
                m = V(node["matrix"], float).reshape(4, 4).T
            else:
                m = np.eye(4)
                m[:3, 3] = eval_at(i, "translation", [0, 0, 0], t)
                m[:3, :3] = rotation(eval_at(i, "rotation", [0, 0, 0, 1], t)) * eval_at(
                    i, "scale", [1, 1, 1], t
                )
            world[i] = m if parent is None else world[parent] @ m
        return world

    world = pose(frame / fps)

    def position(m):
        return BASIS @ m[:3, 3]

    if channels:
        end = max(t[0][-1] for t in channels.values())
        if end * fps > 14400:
            raise ValueError("inspect in shorter clips")
        # Expand channels at the requested frame rate including parent motion.
        anim = [
            i
            for i, k in visit
            if any(j == i for j, key in channels)
            or "skin" in nodes[i]
            or i in {j for sk in data.get("skins", []) for j in sk["joints"]}
        ]
        for t in np.arange(round(end * fps) + 1) / fps:
            w = pose(t)
            tracks.append({names[i]: position(w[i]).tolist() for i in anim})
        meta.setdefault("frames", tracks)
        meta.setdefault("fps", fps)
    camera = None
    for i, parent in visit:
        obj = nodes[i]
        w = world[i]
        name = names[i]
        points[name] = position(w)
        if "camera" in obj and camera is None:
            cam = data["cameras"][obj["camera"]]
            if cam["type"] == "perspective":
                f = cam["perspective"]
                camera = dict(
                    eye=points[name],
                    target=points[name] - BASIS @ w[:3, 2],
                    up=BASIS @ w[:3, 1],
                    vfov=np.degrees(f["yfov"]),
                    near=f["znear"],
                )
        if "mesh" not in obj:
            continue
        info = {
            **obj.get("extras", {}).get("check", {}),
            **meta.get("nodes", {}).get(name, {}),
        }
        chunks = data["meshes"][obj["mesh"]]["primitives"]
        if "family" not in info and len(chunks) == 1 and not info.get("actor"):
            info["family"] = "mesh-" + str(obj["mesh"])
        skin = None
        if "skin" in obj:
            rec = data["skins"][obj["skin"]]
            joints = rec["joints"]
            bind = (
                array(rec["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
                if "inverseBindMatrices" in rec
                else np.tile(np.eye(4), (len(joints), 1, 1))
            )
            skin = V([world[j] for j in joints]) @ bind
        for part in chunks:
            if part.get("mode", 4) != 4:
                raise ValueError("triangulate before export")
            attr = part["attributes"]
            p = array(attr["POSITION"])
            if skin is None:
                p = p @ (BASIS @ w[:3, :3]).T.astype("f") + points[name].astype("f")
            else:
                joints = array(attr["JOINTS_0"])
                weights = array(attr["WEIGHTS_0"])
                xyz = np.zeros_like(p, dtype=float)
                for k in range(4):
                    mat = skin[joints[:, k]]
                    xyz += (
                        np.einsum("ijk,ik->ij", mat[:, :3, :3], p) + mat[:, :3, 3]
                    ) * weights[:, k, None]
                p = xyz @ BASIS.T
            f = (
                array(part["indices"]) if "indices" in part else np.arange(len(p))
            ).reshape(-1, 3)
            if (
                not len(f)
                or f.min() < 0
                or f.max() >= len(p)
                or not np.isfinite(p).all()
            ):
                raise ValueError("invalid geometry")
            mat = (
                data.get("materials", [])[part["material"]]
                if "material" in part
                else {}
            )
            pbr = mat.get("pbrMetallicRoughness", {})
            color = V(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3], float)
            if "COLOR_0" in attr:
                color *= array(attr["COLOR_0"])[:, :3].mean(0)
            if "baseColorTexture" in pbr:
                notes.append("Base colour approximation excludes texture samples.")
            if mat.get("alphaMode", "OPAQUE") != "OPAQUE":
                notes.append("Transparent faces treated as opaque.")
            color += V(mat.get("emissiveFactor", [0.0, 0.0, 0.0]))
            angle = np.degrees(np.arctan2(-w[2, 0], w[0, 0]))
            # A rotated, baked mesh can have an identity node transform.
            # Take the principal horizontal axis modulo 180 for such groups.
            if (
                "family" in info
                and abs(angle) < 1e-6
                and not info["family"].startswith("mesh-")
            ):
                vals, axes = np.linalg.eigh(np.cov(p[:, :2].T))
                if vals[1] > 1.034 * vals[0]:
                    axis = axes[:, 1]
                    angle = np.degrees(np.arctan2(axis[1], axis[0])) % 180
            angle = float(info.get("heading", angle))
            parts.append(
                Part(
                    name,
                    info,
                    np.ascontiguousarray(p, "f"),
                    np.ascontiguousarray(f, "i"),
                    color,
                    angle,
                    len(parts),
                )
            )
    if not parts:
        raise ValueError("no triangle meshes")
    if "camera" in meta:
        camera = meta["camera"]
    if camera is None:
        raise ValueError("Supply a perspective camera in the GLB or sidecar.")
    return parts, points, camera, meta, sorted(set(notes))
