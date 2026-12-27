"""In a fresh Blender process, build and check each of the four demonstrations."""

from pathlib import Path
import ast, sys, time, importlib, csv, json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils import Vector
from sunmap import shade
import room as R
import numpy as np, bpy

LABELS = [
    ("格子窓の書斎", "窓 机 本 光の筋 study window desk shafts", "day"),
    ("朝の丸い戸口", "朝 アーチ もや 廊下 dawn arch doorway mist", "day"),
    ("燭台の書庫", "夜 ろうそく 顔 文字 lamp candle face type", "night"),
    ("石の炉", "火 たき火 石 薪 hearth campfire wood", "night"),
]


def data(k):
    title, words, hour = LABELS[R.ROOMS.index(k)]
    q = json.loads((R.ROOT / "recipes" / (k + ".json")).read_text())
    lights = {"lamps": [a["point"] for a in q["lamps"]]}
    if q["sun"]:
        lights["sun"] = q["sun"]
    # Dimensions describe the interior volume.
    size = np.subtract(q["bounds"][3:], q["bounds"][:3]).tolist()
    return dict(
        name=k,
        kind="place",
        ja=title,
        words=words.split(),
        module="room.py",
        call=f"make('{k}')",
        world="medieval",
        hours=[hour],
        size_m=size,
        ground="ground(x,y) -> z",
        stand=[[1.332, -1.55, 90]],
        views=[
            dict(eye=q["eye"], look=q["look"], lens=q["lens"], hour=hour, says=title)
        ],
        light=lights,
        never=["時代や建物の厳密な復元", "可燃物の安全設計"],
        **{"from": "Code-generated demonstration, MIT. See LICENSE and 出典.md"},
    )


def test(path):
    a = json.loads(path.read_text())
    k = a["name"]
    assert data(k) == a
    mod = importlib.import_module(Path(a["module"]).stem)
    call = ast.parse(a["call"], mode="eval").body
    assert call.func.id == "make"
    cfg = getattr(mod, call.func.id)(*[ast.literal_eval(x) for x in call.args])
    assert json.loads(json.dumps(cfg)) == json.loads(
        (R.ROOT / "recipes" / (k + ".json")).read_text()
    )
    graph = bpy.context.evaluated_depsgraph_get()
    lamp = [o for o in R.scene.objects if o.type == "LIGHT"]
    if "sun" in a["light"]:
        (o,) = [o for o in lamp if o.data.type == "SUN"]
        assert np.allclose(
            o.matrix_world.to_3x3() @ Vector([0, 0, 1]), a["light"]["sun"]
        )
    for xyz in a["light"]["lamps"]:
        assert any((o.location - Vector(xyz)).length < 1.0e-5 for o in lamp)
    # Check the central and neighbouring rays on the actual Cycles geometry.
    depths = []
    for v in a["views"]:
        eye = Vector(v["eye"])
        f = (Vector(v["look"]) - eye).normalized()
        cam = R.scene.camera
        assert (
            abs(cam.data.lens - v["lens"]) < 1.0e-5
            and (cam.location - eye).length < 1.0e-5
        )
        assert (f + cam.matrix_world.to_3x3().col[2]).length < 1.0e-5
        for sx in np.linspace(-0.9, 0.9, 7):
            for sy in np.linspace(-0.45, 0.45, 5):
                d = (
                    cam.matrix_world.to_3x3()
                    @ Vector([sx * 18 / v["lens"], sy * 18 / v["lens"], -1])
                ).normalized()
                hit, p, n, i, o, M = R.scene.ray_cast(graph, eye, d)
                if hit:
                    depth = (p - eye).length
                    depths.append(depth)
                    assert depth > 0.65, (k, o.name, depth)
                    if abs(sx) + abs(sy) < 1.0e-5:
                        assert o.name.split(".")[0] not in ["Lime", "pavers"]
    before = time.perf_counter()
    if cfg["sun"]:
        shade(R.scene, cfg, R.OUT / (k + "-test.npz"))
    bake = time.perf_counter() - before if cfg["sun"] else 0.0
    for x, y, angle in a["stand"]:
        assert angle == 90
        z = mod.ground(x, y)
        parts = []
        for s in [-1, 1]:
            parts.append(
                R.box(R.linen, (x + s * 0.102, y, z + 0.449), (0.116, 0.128, 0.898), 0)
            )
            parts.append(
                R.box(
                    R.linen,
                    (x + s * 0.102, y + 0.031, z + 0.034),
                    (0.119, 0.238, 0.068),
                    0,
                )
            )
        parts.append(R.box(R.teal, (x, y, z + 1.152), (0.424, 0.237, 0.597), 0))
        parts.append(R.oval(R.linen, (x, y, z + 1.563), (0.094, 0.111, 0.137)))
        bpy.context.view_layer.update()
        pts = np.array(
            [list(o.matrix_world @ a.co) for o in parts for a in o.data.vertices]
        )
        assert abs(np.ptp(pts[:, 2]) - 1.7) < 0.00001
        bottom = pts[pts[:, 2] < z + 0.00001]
        assert len(bottom) >= 8
        # Remove the proxy from the ray query, keeping its measured soles.
        for obj in parts:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.view_layer.update()
        gap = max(abs(mod.ground(i, j) - h) for i, j, h in bottom)
        assert gap <= 0.01
    row = [k, bake, len(bottom), gap * 1000, len(depths), min(depths)]
    print("CHECK", row, flush=True)
    return row


if __name__ == "__main__":
    checks = []
    for k in R.ROOMS:
        p = R.ROOT / (k + ".part.json")
        if "--make" in sys.argv:
            p.write_text(json.dumps(data(k), ensure_ascii=False, indent=2) + "\n")
        checks.append(test(p))
    with (R.ROOT / "placement.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("name sun_setup_s feet max_gap_mm view_hits nearest_m".split())
        w.writerows(checks)
