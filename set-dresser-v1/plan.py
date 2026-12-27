"""Draw an orthographic plan, same world axes and entrance as the numerical room."""

from functools import lru_cache
from math import ceil, cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from space import bounds, point

FONT = Path("/usr/share/fonts/opentype/noto")


@lru_cache(None)
def font(s, bold=False):
    return ImageFont.truetype(
        str(FONT / ("NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc")), s, index=0
    )


def draw(i, spec, plan):
    bg = "#F7F4EC"
    ink = "#213B3F"
    muted = "#4A6665"
    dark = "#17404A"
    key = "#A3412D"
    blue = "#247480"
    w, d, h = spec["room"]["size"]
    door, width = spec["room"]["door"]
    mag = min(984 / w, 946 / d)
    left = 572 - w * mag / 2
    bottom = 638 + d * mag / 2

    def pt(x, y, *z):
        return (round(left + x * mag), round(bottom - y * mag))

    def rect(a, b):
        return [pt(a[0], b[1]), pt(b[0], a[1])]

    im = Image.new("RGB", (1660, 1260), bg)
    g = ImageDraw.Draw(im)

    def label(x, y, txt, sz=23, c=ink, b=False, anchor="lm"):
        g.text((x, y), txt, font=font(sz, b), fill=c, anchor=anchor)

    label(62, 66, f"{i:02}    配置図", 40, dark, True)
    shot = {"medium": "中景", "close": "寄り", "wide": "全景"}[spec["row"]["shot"]]
    label(387, 70, spec["row"]["actors"][0]["action"] + "　／　" + shot, 28, muted)
    label(1070, 74, f"{w:.2f} × {d:.2f} m", 26, ink, True, "rm")
    g.line((66, 115, 1594, 115), dark, 4)
    cam = plan["camera"]
    eye = cam["eye"]

    def end(a):
        u, v = sin(radians(a)), -cos(radians(a))
        k = min(
            ((high - val) if s > 0 else -val) / s
            for val, s, high in [(eye[0], u, w), (eye[1], v, d)]
            if abs(s) > 1.0e-9
        )
        return (eye[0] + u * k, eye[1] + v * k)

    ends = [pt(*end(cam["yaw"] + cam["hfov"] * (j / 50 - 0.5))) for j in range(51)]
    g.rectangle(rect([0, 0], [w, d]), "white")
    g.polygon([pt(*eye), *ends], fill="#DDEBED")
    for j in range(1, ceil(w)):
        g.line([pt(j, 0), pt(j, d)], "#DBDEDA", 2)
    for j in range(1, ceil(d)):
        g.line([pt(0, j), pt(w, j)], "#DBDEDA", 2)
    for route in plan["paths"].values():
        for x, y in route:
            g.rectangle(rect([x - 0.3, y - 0.3], [x + 0.3, y + 0.3]), "#C4DFCA")
    for route in plan["paths"].values():
        g.line([pt(x, y) for x, y in route], fill="#417654", width=4)
    for side in (0, -1):
        g.line([pt(*eye), ends[side]], blue, 3)
    g.line(
        [pt(door - width / 2, 0), pt(0, 0), pt(0, d), pt(w, d), pt(w, 0), pt(door + width / 2, 0)],
        ink,
        10,
    )
    for v in sorted(plan["objects"], key=lambda x: x["p"][2]):
        a = bounds(v)
        x, y = pt(*v["p"])
        color = "#E0BF91" if v["on"] == "floor" else "#A75B3A"
        if v["kind"] == "seat":
            color = "#AB8056"
        if v["kind"] in ("pier", "wall"):
            color = "#808381"
        if v["kind"] in ("amphora", "jar", "cup", "bowl", "jug", "plate"):
            g.ellipse(rect(a, a[3:]), color, ink, 2)
        else:
            g.rectangle(rect(a, a[3:]), color, ink, 2)
        if v["on"] == "floor" and v["kind"] not in ("pier", "wall", "seat"):
            g.line(
                [pt(*v["p"]), pt(*point(v["p"], v["yaw"], 0, min(0.12, 0.5 * v["size"][1]), 0))],
                ink,
                4,
            )
    for j, a in enumerate(plan["actors"]):
        x, y = pt(*a["p"])
        radius = 0.175 * mag
        body = key if j == 0 else dark
        for shoulder, hand in zip(a["shoulders"], a["hands"], strict=True):
            tip = pt(*hand)
            g.line([pt(*shoulder), tip], body, max(5, int(0.088 * mag)))
            g.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), "#D7966A", ink, 2)
        g.ellipse((x - radius, y - radius, x + radius, y + radius), body)
        label(x, y - 1, a["id"], int(radius * 1.16), "white", True, "mm")
        g.polygon(
            [pt(*point(a["p"], a["head_yaw"], s, 0.199, 0)) for s in (-0.051, 0.051)]
            + [pt(*point(a["p"], a["head_yaw"], 0, 0.32, 0))],
            body,
        )
    x, y = pt(*eye)
    g.polygon([pt(*point(eye, cam["yaw"], s, 0.131, 0)) for s in (-0.12, 0.12)] + [pt(*eye)], blue)
    g.ellipse((x - 11, y - 11, x + 11, y + 11), blue, ink, 2)
    label(pt(door, 0)[0], bottom + 32, "入口", 21, ink, True, "mm")
    g.line((70, 1204, 70 + mag, 1204), ink, 6)
    for x in (70, 70 + mag):
        g.line((x, 1194, x, 1214), ink, 3)
    label(mag + 86, 1204, "1 m", 21)
    g.line((1126, 158, 1126, 1203), "#B6C1B9", 2)
    label(1174, 186, "人と物", 33, ink, True)
    for j, a in enumerate(plan["actors"]):
        yy = 266 + j * 72
        label(1174, yy, a["id"], 27, key if j == 0 else dark, True)
        label(1233, yy, "着席" if a["pose"] == "sit" else "立位", 23)
        label(1400, yy, f"{a['height']:.2f} m", 23)
    label(1174, 509, "カメラ", 32, ink, True)
    label(1174, 580, f"{cam['lens_mm']} mm　／　高さ {eye[2]:.2f} m", 25)
    label(1174, 635, f"主役の位置で幅 {plan['frame_width']:.2f} m", 24)
    label(1174, 691, f"水平画角 {cam['hfov']:.1f}°", 24)
    label(1174, 801, "図の見方", 31, ink, True)
    for j, (c, word) in enumerate(
        [
            (key, "主役と顔の向き"),
            (dark, "ほかの人と顔の向き"),
            ("#DAB481", "家具・道具"),
            ("#A75B3A", "台や手に載る物"),
            (blue, "カメラと画角"),
            ("#74A282", "幅 60 cm の経路"),
        ]
    ):
        y = 878 + j * 54
        g.rectangle((1177, y - 12, 1201, y + 12), c)
        label(1220, y, word, 23)
    return im
