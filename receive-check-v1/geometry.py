"""Read closed parts from GLB 2.0, triangulated OBJ or a metric JSON mesh."""

import json, struct, itertools, re
import numpy as np
from manifold3d import Mesh64, Manifold, Error


def glb(data, cap):
    magic, v, length = struct.unpack_from("<4sII", data)
    size, typ = struct.unpack_from("<I4s", data, 12)
    if magic != b"glTF" or v != 2 or length != len(data) or typ != b"JSON":
        raise ValueError
    tree = json.loads(data[20 : 20 + size])
    chunk, fmt = struct.unpack_from("<I4s", data, 20 + size)
    buf = memoryview(data)[28 + size :]
    if (
        fmt != b"BIN\0"
        or chunk != len(buf)
        or len(tree["buffers"]) != 1
        or any("uri" in obj for obj in tree.get("images", []) + tree["buffers"])
    ):
        raise ValueError
    if tree.get("skins") or tree.get("extensionsRequired"):
        raise ValueError

    def get(items, idx):
        if type(idx) != int or idx < 0:
            raise ValueError
        return items[idx]

    def array(idx, vector):
        a = get(tree["accessors"], idx)
        view = get(tree["bufferViews"], a["bufferView"])
        if "sparse" in a or view.get("buffer") != 0 or a["type"] != ("VEC3" if vector else "SCALAR"):
            raise ValueError
        typ = np.dtype(
            ({5126: "<f4"} if vector else {5121: "u1", 5123: "<u2", 5125: "<u4"})[a["componentType"]]
        )
        n = a["count"]
        cols = 3 if vector else 1
        base = view.get("byteOffset", 0)
        off = a.get("byteOffset", 0)
        stride = view.get("byteStride", cols * typ.itemsize)
        if (
            not 0 < n <= cap["triangles"] * 3
            or min(base, off) < 0
            or stride < cols * typ.itemsize
            or off + (n - 1) * stride + cols * typ.itemsize > view["byteLength"]
            or base + view["byteLength"] > len(buf)
        ):
            raise ValueError
        return np.ndarray(
            (n, cols), dtype=typ, buffer=buf, offset=base + off, strides=(stride, typ.itemsize)
        )

    def xform(node):
        if "matrix" in node:
            return np.asarray(node["matrix"], float).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        if abs(x * x + y * y + z * z + w * w - 1) > 0.0001:
            raise ValueError
        r = np.array(
            [
                [1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * z * w, 2 * x * z + 2 * y * w],
                [2 * x * y + 2 * z * w, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * x * w],
                [2 * x * z - 2 * y * w, 2 * y * z + 2 * x * w, 1 - 2 * x * x - 2 * y * y],
            ]
        )
        m = np.eye(4)
        m[:3, :3] = r * node.get("scale", [1, 1, 1])
        m[:3, 3] = node.get("translation", [0, 0, 0])
        return m

    seen = set()

    def node(idx, parent):
        if idx in seen:
            raise ValueError
        seen.add(idx)
        obj = get(tree["nodes"], idx)
        m = parent @ xform(obj)
        if "mesh" in obj:
            mesh = get(tree["meshes"], obj["mesh"])
            key = str(obj.get("name", mesh.get("name", "node"))) + "@" + str(idx)
            pts = []
            tris = []
            names = []
            base = 0
            for p in mesh["primitives"]:
                if p.get("mode", 4) != 4 or p.get("targets") or p.get("extensions"):
                    raise ValueError
                q = array(p["attributes"]["POSITION"], True) @ m[:3, :3].T + m[:3, 3]
                f = (
                    array(p["indices"], False).astype("i8") if "indices" in p else np.arange(len(q))
                ).reshape(-1, 3)
                if not f.size or f.min() < 0 or f.max() >= len(q):
                    raise ValueError
                if np.linalg.det(m[:3, :3]) < 0:
                    f = f[:, ::-1]
                mat = get(tree["materials"], p["material"]) if "material" in p else {}
                names.append(str(mat.get("name", "")).strip())
                pts.append(q)
                tris.append(base + f)
                base += len(q)
            yield key, np.vstack(pts), np.vstack(tris), names
        for child in obj.get("children", []):
            yield from node(child, m)

    for i in get(tree["scenes"], tree.get("scene", 0))["nodes"]:
        yield from node(i, np.eye(4))


def objfile(data, cap):
    points = []
    parts = {}
    piece = "mesh"
    material = ""
    nt = 0
    for line in data.decode("utf-8-sig").splitlines():
        tok = line.partition("#")[0].split()
        if not tok:
            continue
        if tok[0] == "v":
            points.append([float(c) for c in tok[1:4]])
        if tok[0] in ("g", "o"):
            piece = " ".join(tok[1:])
        if tok[0] == "usemtl":
            material = " ".join(tok[1:])
        if tok[0] == "f":
            f = [int(t.split("/")[0]) for t in tok[1:]]
            if any(v == 0 or v < -len(points) or v > len(points) for v in f) or len(f) < 3:
                raise ValueError
            f = [v - 1 if v > 0 else v + len(points) for v in f]
            faces, mats = parts.setdefault(piece, ([], set()))
            faces.extend((f[0], b, c) for b, c in zip(f[1:-1], f[2:]))
            mats.add(material)
            nt += len(f) - 2
            if nt > cap["triangles"]:
                raise ValueError
    points = np.asarray(points, float)
    for name, (faces, materials) in parts.items():
        used, f = np.unique(np.asarray(faces).ravel(), return_inverse=True)
        yield name, points[used], f.reshape(-1, 3), sorted(materials)


def meshfile(data, cap):
    for item in json.loads(data)["parts"]:
        yield (
            str(item["name"]),
            np.asarray(item["xyz"], float),
            np.asarray(item["faces"]),
            [str(item.get("material", "")).strip()],
        )


def analyse(name, data, meta, settings, report, verify):
    cfg = settings["shape"]
    cap = settings["limits"]
    is_glb = name.lower().endswith(".glb")
    up = meta.get("up", cfg["up_glb"] if is_glb else cfg["up_obj"])
    axis = "xyz".index(up)
    floor = float(meta.get("floor_m", cfg["floor_m"]))
    if not np.isfinite(floor):
        raise ValueError
    read = glb if is_glb else objfile if name.lower().endswith(".obj") else meshfile
    lo = np.full(3, np.inf)
    hi = -lo
    total = 0
    parts = []
    solids = []
    mass = 0.0
    overlaps = []
    for index, (key, p, f, materials) in enumerate(read(data, cap)):
        title = name + "#" + key
        total += len(f)
        if index >= cap["parts"] or total > cap["triangles"]:
            report("LIMIT", title)
            raise ValueError
        if (
            p.ndim != 2
            or p.shape[1] != 3
            or not np.isfinite(p).all()
            or f.ndim != 2
            or f.shape[1] != 3
            or f.dtype.kind not in "iu"
            or f.min() < 0
            or f.max() >= len(p)
        ):
            raise ValueError
        if not materials or not all(materials):
            report("MATERIAL", title)
        for label in materials:
            if label:
                verify(name + "#" + label, name)
        if (
            not key.strip()
            or re.search(settings["security"]["names"], key)
            or re.search(settings["security"]["hidden"], key)
        ):
            report("NAME", title)
        used = p[np.unique(f)]
        a = used.min(0)
        b = used.max(0)
        lo = np.minimum(a, lo)
        hi = np.maximum(b, hi)
        # Merge coincident vertices along UV seams before testing closed solids.
        mesh = Mesh64(np.ascontiguousarray(p, "d"), np.ascontiguousarray(f, "u8"))
        mesh.merge()
        solid = Manifold(mesh)
        vol = None
        if solid.status() != Error.NoError or solid.is_empty() or solid.volume() <= 0:
            if cfg["require_closed"]:
                report("SOLID", title)
        else:
            vol = solid.volume()
            for prev, x, y, other in solids:
                if np.min(np.minimum(b, y) - np.maximum(a, x)) <= cfg["overlap_m"]:
                    continue
                common = solid ^ other
                if common.status() != Error.NoError:
                    report("SOLID", title)
                    continue
                if common.is_empty():
                    continue
                for island in common.decompose():
                    bounds = np.asarray(island.bounding_box()).reshape(2, 3)
                    span = float(np.min(bounds[1] - bounds[0]))
                    if island.volume() > cfg["overlap_m3"] and span > cfg["overlap_m"]:
                        report("OVERLAP", title, prev)
                        overlaps.append(dict(a=prev, b=key, min_span_m=span, volume_m3=island.volume()))
            solids.append((key, a, b, solid))
        density = meta.get("density_kg_m3")
        if isinstance(density, dict):
            density = density.get(key)
        kg = None
        if vol is not None and density is not None:
            if not math_is_positive(density):
                raise ValueError
            kg = vol * density
        if kg is None:
            mass = None
        elif mass is not None:
            mass += kg
        parts.append(
            dict(
                name=key,
                faces=len(f),
                materials=list(materials),
                size_m=(b - a).tolist(),
                volume_m3=vol,
                kg=kg,
                bottom_m=float(a[axis] - floor),
            )
        )
    if not parts:
        raise ValueError
    span = hi - lo
    gap = float(lo[axis] - floor)
    if gap > cfg["float_m"]:
        report("FLOAT", name, str(round(gap, 6)))
    if gap < -cfg["sink_m"]:
        report("SINK", name, str(round(gap, 6)))
    if span.max() > cfg["span_max_m"] or span.max() < cfg["span_min_m"]:
        report("SPAN", name)
    if "size_m" in meta:
        target = np.asarray(meta["size_m"], float)
        if target.shape != (3,) or not np.isfinite(target).all() or (target <= 0).any():
            raise ValueError
        if (abs(span / target - 1) > cfg["scale_error"]).any():
            report("SCALE", name)
    if mass is None and cfg["require_mass"]:
        report("MASS_NA", name)
    if mass is not None and mass > cfg["max_kg"]:
        report("MASS", name)
    return dict(
        file=name,
        size_m=span.tolist(),
        faces=total,
        bytes=len(data),
        kg=mass,
        bottom_m=gap,
        parts=parts,
        overlaps=overlaps,
    )


def math_is_positive(v):
    return isinstance(v, (int, float)) and 0 < v and np.isfinite(v)
