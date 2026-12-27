"""Read every GLB and instantiate each card. No scene or network dependency."""

from pathlib import Path
import ast
import importlib
import json
import struct
import tempfile
import sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist, cdist
from PIL import Image
from build import ROOT, INDEX, descriptor, save


def read(path):
    buf = path.read_bytes()
    magic, ver, n, js, kind = struct.unpack_from("<4s4I", buf)
    assert (
        magic == b"glTF"
        and ver == 2
        and n == len(buf) <= 30_000_000
        and kind == 0x4E4F534A
    )
    doc = json.loads(buf[20 : 20 + js])
    assert not any("uri" in i for i in doc["images"] + doc["buffers"])

    def arr(idx):
        a = doc["accessors"][idx]
        b = doc["bufferViews"][a["bufferView"]]
        fmt = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "B"}[a["componentType"]]
        return np.frombuffer(
            buf,
            fmt,
            b["byteLength"] // np.dtype(fmt).itemsize,
            28 + js + b["byteOffset"],
        ).reshape(a["count"], -1)

    result = {}
    tris = 0
    for node in doc["nodes"]:
        name = node["name"]
        assert name not in result
        batches = {}
        for pr in doc["meshes"][node["mesh"]]["primitives"]:
            material = doc["materials"][pr["material"]]["name"]
            assert material not in batches
            v = pr["attributes"]
            p = arr(v["POSITION"]) + node["translation"]
            p = p[:, [0, 2, 1]] * [1, -1, 1]
            n, t, uv = (arr(v[k]) for k in ("NORMAL", "TANGENT", "TEXCOORD_0"))
            f = arr(pr["indices"]).reshape(-1, 3)
            assert np.isfinite(np.c_[p, n, t, uv]).all()
            assert all(
                np.max(abs(np.linalg.norm(a, axis=1) - 1)) < 1.0e-5
                for a in [n, t[:, :3]]
            )
            assert abs((n * t[:, :3]).sum(axis=1)).max() < 1.0e-5
            assert (
                np.min(f) >= 0
                and np.max(f) < len(p)
                and (np.diff(np.sort(f, axis=1), axis=1) > 0).all()
            )
            batches[material] = (p, f)
            tris += len(f)
        result[name] = batches
    return result, tris, doc


def check_view(name, view, p, data):
    eye = np.array(view["eye"])
    axis = view["look"] - eye
    dist = np.linalg.norm(axis)
    axis /= dist
    right = np.cross(axis, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, axis)
    if name == "lining":
        # The panels themselves are the target. Trace nine rays and check the intervening space.
        for dy in (-0.083, 0, 0.083):
            for dx in (-0.136, 0, 0.136):
                d = axis + dx * right + dy * up
                best = 1e10
                for mats in data.values():
                    for pts, faces in mats.values():
                        a, b, c = pts[faces].transpose(1, 0, 2)
                        e = b - a
                        f = c - a
                        v = np.cross(d, f)
                        den = (v * e).sum(1)
                        inv = 1 / np.where(abs(den) > 1.0e-14, den, np.inf)
                        q = np.cross(eye - a, e)
                        x = ((eye - a) * v).sum(1) * inv
                        y = (q @ d) * inv
                        r = (q * f).sum(1) * inv
                        ok = (r > 0) & (x >= 0) & (y >= 0) & (x + y <= 1)
                        best = min(best, r[ok].min(initial=1e10))
                assert dist * 0.916 < best < dist * 1.08, (dx, dy, best)
        return
    delta = p - eye
    z = delta @ axis
    assert z.min() > 0.5 * dist
    u, v = np.abs(delta @ right / z), np.abs(delta @ up / z)
    assert max(u.max(), v.max() * 16 / 9) * view["lens"] / 18 < 1, name


def maximum_diameter(xy):
    return float(pdist(xy[ConvexHull(xy).vertices]).max())


def check(name):
    card = json.loads((ROOT / "src" / (name + ".part.json")).read_text())
    assert card["kind"] == "prop" and not card.get("stand") and not card.get("seat")
    call = ast.parse(card["call"], mode="eval").body
    module = importlib.import_module(Path(card["module"]).stem)
    model = getattr(module, call.func.id)(
        *map(ast.literal_eval, call.args),
        **{k.arg: ast.literal_eval(k.value) for k in call.keywords},
    )
    assert card == descriptor(name, model)
    path = ROOT / "models" / (name + ".glb")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "model.glb"
        save(model, f)
        assert f.read_bytes() == path.read_bytes(), name
    data, tri, doc = read(path)
    p = {
        tag: np.vstack([v for v, f in mats.values()]) * 1000
        for tag, mats in data.items()
    }
    xyz = np.vstack(list(p.values()))
    assert np.max(abs(np.ptp(xyz, axis=0) - np.array(card["size_m"]) * 1000)) < 0.01
    if name != "lining":
        assert abs(xyz[:, 2].min()) < 0.001
    for view in card["views"]:
        check_view(name, view, xyz / 1000, data)
    m = dict(
        triangles=tri,
        bytes=path.stat().st_size,
        nodes=len(p),
        mm=np.ptp(xyz, axis=0).round(3).tolist(),
    )
    spec = doc["asset"]["extras"]["spec"]
    if name == "slab":
        assert np.allclose(m["mm"], [1000, 38, 2000])
    if name == "bookmatch":
        assert np.allclose(m["mm"], [2004, 38, 2000])
        uv = [v[0][0][:, 6:8] for v in model.groups.values()]
        assert np.allclose(uv[0][:, 0] + uv[1][:, 0], 1.0) and np.allclose(
            uv[0][:, 1], uv[1][:, 1]
        )
    if name == "lining":
        shades = [
            np.asarray(Image.open(ROOT / "textures" / f"near_vein{j}_base.jpg")).mean()
            for j in range(8)
        ]
        indices = {
            key: int(next(iter(v))[4:]) for key, v in data.items() if key != "Border"
        }
        for key, i in indices.items():
            tag, x, y = key.split("_")
            for a, b in ((int(x) + 1, int(y)), (int(x), int(y) + 1)):
                n = indices.get(
                    f"{tag}_{a:02}_{b:02}" if tag == "Floor" else f"{tag}_{a}_{b:02}"
                )
                if n is not None:
                    assert n != i and abs(shades[i] - shades[n]) > 0.1
        m.update(
            gray_mean=np.round(shades, 3).tolist(),
            wall=sum(k.startswith("Band") for k in p),
            floor=sum(k.startswith("Floor") for k in p),
        )
    if name in ("cold", "burning", "brazier", "basket"):
        lens = []
        for row in spec["pieces"]:
            tag = row["name"]
            span = np.ptp(p[tag] @ np.array(row["axis"]))
            assert abs(span - row["length_mm"]) < 0.001 and 30 <= span <= 80
            assert "cut" in data[tag] and ("fissure" in data[tag]) == row["lit"]
            lens.append(span)
        m.update(
            pieces=len(lens),
            min_length=round(min(lens), 4),
            max_length=round(max(lens), 4),
            hot=sum(q["lit"] for q in spec["pieces"]),
        )
    if name in ("pile", "scatter", "silver"):
        pos = []
        diam = []
        thick = []
        for node in doc["nodes"]:
            tag = node["name"]
            if not tag.startswith("Silver_"):
                continue
            x, z, y = node["translation"]
            pos.append(np.array([x, -y, z]) * 1000)
            points = p[tag]
            diam.append(maximum_diameter(points[:, :2]))
            thick.append(np.ptp(points[:, 2]))
            assert 24 <= diam[-1] <= 26 and abs(thick[-1] - 3) < 0.001
        assert len(pos) == (1 if name == "silver" else 30)
        for i, a in enumerate(pos):
            for b in pos[:i]:
                assert abs(a[2] - b[2]) >= 2.999 or np.linalg.norm(a[:2] - b[:2]) > 26
            if a[2] > 0:
                assert (
                    min(
                        np.linalg.norm(a[:2] - b[:2])
                        for b in pos
                        if abs(b[2] + 3 - a[2]) < 0.001
                    )
                    < 3.51
                )
        m.update(
            coin_count=len(pos),
            coin_diam_mm=np.round(diam, 4).tolist(),
            coin_height_mm=np.round(thick, 4).tolist(),
            top_mm=round(max(a[2] for a in pos) + 3, 3),
        )
    if name == "whip":
        diameter = maximum_diameter(p["Grip"][:, 1:])
        assert diameter <= 20
        distance = cdist(p["Grip"], p["Thongs"][:102]).min()
        assert distance < 1
        m.update(
            wrapped_diameter_mm=round(diameter, 4),
            fastening_mm=round(float(distance), 5),
        )
    if name == "sandals":
        assert set(p) == {"Left", "Right"}
        for tag in p:
            assert "reed" not in data[tag] and spec[tag]["layers"] == 3
            assert abs(p[tag][:, 2].min()) < 0.001
    if name == "staff":
        assert (
            list(p) == ["Branch"]
            and spec["max_step_mm"] < 7
            and len(model.groups["Branch", 1]) == 1
        )
        m.update(**spec)
    if name == "stand":
        assert abs(m["mm"][2] - 1600) < 0.001
        assert len([t for t in p if t.startswith("Cup")]) == 7
        assert all("gold" in mats for mats in data.values())
        gold = next(x for x in doc["materials"] if x["name"] == "gold")
        assert gold["pbrMetallicRoughness"]["metallicFactor"] == 1
        m.update(**spec)
    return m


if __name__ == "__main__":
    results = {}
    for name in sys.argv[1:] or INDEX:
        results[name] = check(name)
        print(name, results[name], flush=True)
    if not sys.argv[1:]:
        (ROOT / "results.json").write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + "\n"
        )
