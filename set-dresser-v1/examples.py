"""Independent numerical rooms, arranged as varied tasks, plus five conflicting inputs."""

import json
from copy import deepcopy

from space import ROOT


def make(i):
    shot, act, prop, sit, count, carry, peer, working, theme = [
        ("medium", "読む", "book", 1, 1, 0, 0, 1, "study"),
        ("wide", "器を渡す", "bowl", 0, 2, 1, 1, 0, "court"),
        ("medium", "封をする", "paper", 1, 2, 0, 0, 1, "study"),
        ("close", "器を見る", "jar", 0, 1, 1, 0, 0, "store"),
        ("wide", "計る", "bowl", 0, 2, 0, 0, 1, "store"),
        ("medium", "話す", "cup", 0, 2, 1, 1, 0, "court"),
        ("wide", "教える", "book", 1, 3, 0, 0, 1, "hall"),
        ("medium", "見せる", "box", 0, 1, 1, 0, 0, "court"),
        ("close", "書く", "paper", 1, 1, 0, 0, 1, "study"),
        ("wide", "迎える", "jug", 0, 2, 1, 0, 0, "hall"),
        ("medium", "食べる", "bowl", 1, 2, 0, 0, 1, "store"),
        ("medium", "差し出す", "cup", 1, 1, 1, 0, 1, "hall"),
        ("wide", "話を聞く", "jar", 0, 2, 1, 1, 0, "court"),
        ("close", "包みを調べる", "box", 1, 1, 0, 0, 1, "study"),
        ("wide", "食卓を見る", "bowl", 1, 2, 0, 1, 1, "hall"),
        ("medium", "運ぶ", "jar", 0, 1, 1, 0, 0, "store"),
        ("wide", "集まる", "cup", 0, 3, 1, 0, 0, "hall"),
        ("medium", "数える", "paper", 0, 1, 0, 0, 1, "study"),
        ("close", "器を掲げる", "bowl", 0, 1, 1, 0, 0, "store"),
        ("wide", "話し合う", "cup", 1, 2, 1, 1, 1, "court"),
    ][i]
    w = [5.2, 6.85, 5.85, 4.95, 6.4][i % 5] + 0.12 * i
    d = [5.1, 6.76, 5.7, 5.33, 6.55][i % 5] + 0.08 * i
    h = 3.15 + (i % 3) * 0.28
    actors = []
    items = []

    def item(k, kind, size, on="floor", yaw=0, **kw):
        items.append(dict(id=k, kind=kind, size=size, on=on, yaw=yaw, **kw))

    for j in range(count):
        a = dict(
            id="ABC"[j],
            action=act if not j else "聞く",
            pose="sit" if not j and sit or j == 2 else "stand",
            height=[1.71, 1.56, 1.81, 1.65, 1.75][(i + j * 2) % 5],
            look="front",
        )
        if not j and working or j == 2:
            a["desk"] = a["id"] + "_desk"
            item(
                a["desk"],
                "desk",
                [1.06 + 0.07 * (i % 3), 0.63, 0.745 if a["pose"] == "sit" else 1.035],
            )
            item("tray" + str(j), "plate", [0.268, 0.23, 0.032], a["desk"], offset=[-0.29, 0.145])
            item("urn" + str(j), "jug", [0.143, 0.147, 0.211], a["desk"], offset=[0.346, 0.105])
        if peer:
            a["talk"] = "A" if j else "B"
            a["look"] = a["talk"]
        if j == 0:
            if carry:
                hand = "L" if i % 2 else "R"
                a["hold"] = {hand: "focus"}
                parent = "A." + hand
            else:
                parent = a["desk"]
                if not peer:
                    a["look"] = "focus"
            a["use"] = "focus"
            item(
                "focus",
                prop,
                dict(
                    cup=[0.108, 0.108, 0.11],
                    jar=[0.148, 0.148, 0.159],
                    bowl=[0.183, 0.183, 0.089],
                    jug=[0.133, 0.134, 0.19],
                    paper=[0.248, 0.202, 0.009],
                    book=[0.274, 0.196, 0.052],
                    box=[0.187, 0.149, 0.085],
                )[prop],
                parent,
            )
        actors.append(a)
    for j in range(3 + i % 4):
        k = "piece" + str(j)
        kind = ["shelf", "chest", "plinth", "amphora", "chest", "bench"][(i + j) % 6]
        dim = dict(
            shelf=[1.35, 0.36, 1.88],
            chest=[1.01, 0.54, 0.63],
            plinth=[0.49, 0.48, 0.93],
            bench=[1.47, 0.4, 0.43],
            amphora=[0.45, 0.45, 0.84],
        )
        item(k, kind, dim[kind], "floor", 90 * ((i + j) % 4))
        if kind in ("chest", "plinth"):
            item("vase" + str(j), "jug" if i % 2 else "jar", [0.226, 0.226, 0.32], k)
    if i % 4 == 0:
        item("pier", "pier", [0.55, 0.55, h], at=[0.84, d - 0.85, 0])
    return dict(
        room=dict(
            size=[round(w, 3), round(d, 3), h],
            door=[round(w * (0.31 + 0.18 * (i % 3)), 3), 0.98 + (i % 3) * 0.09],
            theme=theme,
        ),
        row=dict(shot=shot, actors=actors),
        objects=items,
    )


def bad():
    cases = [deepcopy(make(0)) for _ in range(5)]
    cases[0]["room"]["door"][1] = 0.55
    for i in range(9):
        cases[1]["objects"].append(
            dict(id="stack" + str(i), kind="box", on="floor", size=[2, 2, 1])
        )
    cases[2]["objects"].append(
        dict(id="barrier", kind="wall", on="floor", size=[5.2, 0.21, 2.8], at=[2.6, 0.91, 0])
    )
    next(v for v in cases[3]["objects"] if v["id"] == "focus")["size"][0] = 1.8
    cases[4]["objects"][0]["size"][2] = 0.48
    cases[4]["objects"][0]["size"][1] = 1.28
    next(v for v in cases[4]["objects"] if v["id"] == "focus")["offset"] = [0, 0.51]
    return cases


if __name__ == "__main__":
    path = ROOT / "examples"
    path.mkdir(exist_ok=True)
    for kind, group in [("room", map(make, range(20))), ("conflict", bad())]:
        for i, v in enumerate(group, 1):
            (path / f"{kind}{i:02}.json").write_text(
                json.dumps(v, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
