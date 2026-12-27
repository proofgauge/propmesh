"""Self-contained lighting parts. Metres, Z up, scene-local azimuth from +Y."""

from study import *
import ast, inspect

LEX = {
    "dawn": (
        "草地を渡る朝の光",
        ["朝", "朝日", "草原", "dawn", "orchard", "moving sunlight"],
        "day",
        "木の上から足元へ下りる光",
    ),
    "moon": (
        "雲間の月明かり",
        ["夜", "月", "雲", "moonlight", "opening clouds"],
        "night",
        "銀の縁、雲の穴と海岸",
    ),
    "dusk": (
        "日没までの西の空",
        ["午後", "夕方", "日没", "dusk", "sunset"],
        "dusk",
        "石の床と夕空",
    ),
}


def component(key, frame):
    assert isinstance(frame, int) and 0 <= frame < N
    buf = params(key, frame)
    result = dict(
        source=buf[:3].tolist(),
        direct=buf[3:6].tolist(),
        shade=buf[6:9].tolist(),
        sky=buf[9:18].reshape(3, 3).tolist(),
        frame=frame,
        fps=FPS,
        seconds=frame / FPS,
    )
    if key == "moon":
        result.pop("sky")
        result.update(advance=float(buf[20]), distance=DIST)
    if key == "dawn":
        result.update(ground_y=float(buf[18]), width=float(buf[19]), rise=PITCH)
    return result


def dawn(frame=0):
    return component("dawn", frame)


def moon(frame=0):
    return component("moon", frame)


def dusk(frame=0):
    return component("dusk", frame)


def recipe(key):
    label, words, hour, says = LEX[key]
    _, (eye, look, angle) = TRACKS[key]
    obj = dict(
        name=key,
        kind="sky",
        ja=label,
        words=words,
        module="src/cards.py",
        call=key + "(frame=0)",
        world="bible",
        hours=["day", "dusk"] if key == "dusk" else [hour],
        views=[
            dict(
                eye=eye,
                look=look,
                lens=18 / np.tan(np.deg2rad(angle / 2)),
                hour="day" if key == "dusk" else hour,
                says=says,
            )
        ],
        never=["絶対照度の校正", "カメラ移動中の投影の固定", "全天候の予報"],
        **{"from": "手続き生成。根拠と使用許諾は出典.md と LICENSE。"},
    )
    if key != "moon":
        obj["light"] = dict(sun=component(key, 0)["source"], lamps=[])
    return obj


def save(key):
    path = ROOT / "cards" / (key + ".part.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(recipe(key), ensure_ascii=False, indent=2) + "\n")


def check(key):
    data = json.loads((ROOT / "cards" / (key + ".part.json")).read_text())
    assert data == recipe(key)
    assert (ROOT / data["module"]).resolve() == Path(__file__).resolve()
    assert data["kind"] == "sky" and "stand" not in data and "seat" not in data
    expr = ast.parse(data["call"], mode="eval").body
    fn = globals()[expr.func.id]
    assert fn.__name__ == key
    args = {a.arg: ast.literal_eval(a.value) for a in expr.keywords}
    assert args == {k: v.default for k, v in inspect.signature(fn).parameters.items()}
    assert fn(**args) == fn()
    rows = json.loads((NUM / (key + ".json")).read_text())["frames"]
    for i, row in enumerate(rows):
        obj = fn(frame=i)
        for k in ("source", "direct", "frame", "seconds"):
            assert row[k] == obj[k]
        assert row["shadow"] == obj["shade"]
        if key == "moon":
            assert row["opening_m"] == obj["advance"]
        if key == "dawn":
            assert row["edge_y_m"] == obj["ground_y"]
    for view in data["views"]:
        eye = np.float32(view["eye"])
        look = np.float32(view["look"])
        slope = np.ascontiguousarray(unit(look - eye), dtype="f")
        angle = np.rad2deg(2 * np.arctan(18 / view["lens"]))
        scene = View(key, 350, 250, 1, 2, 1)
        assert np.allclose(frame([eye, look, angle]), scene.camera)
        assert scene.lib.visible(
            ptr(eye), ptr(slope), ct.c_float(np.linalg.norm(look - eye) - 0.05)
        )
        assert (scene.tags == 0).mean() > 0.1
        change = np.abs(scene.render(0).astype(int) - scene.render(N - 1))
        assert change.mean() > 2
        print(
            key,
            "clear to target",
            np.linalg.norm(look - eye),
            "m, sky fraction",
            float((scene.tags == 0).mean()),
        )


if __name__ == "__main__":
    import sys

    for key in TRACKS:
        if "--write" in sys.argv:
            save(key)
        check(key)
