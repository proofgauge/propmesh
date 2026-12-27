"""A single-page Japanese timeline, drawn from numbers and type only."""

from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import math
import numpy as np

BG = "#101d29"
PANEL = "#162838"
SUB = "#1b3143"
LINE = "#305064"
INK = "#edf6f5"
SOFT = "#aabfc9"
MINT = "#65d1bd"
GOLD = "#f6be66"
RED = "#ff836f"
LILAC = "#bdabf4"
SKY = "#7db8ed"
TRACKS = [
    "画面の静止率",
    "静止の継続",
    "上体枠の動き",
    "明るさ",
    "新しい要素",
    "同じ構図",
    "声と物",
    "音量と転換",
    "声の速さ",
    "明滅の回数",
]


def elapsed(s):
    n = round(max(0, s))
    return f"{n//60:02d}:{n%60:02d}"


def draw(path, r, data, flashes, c, font=None):
    w, h = 1960, 1412
    canvas = Image.new("RGB", (w, h), BG)
    g = ImageDraw.Draw(canvas)

    @lru_cache(None)
    def face(n):
        try:
            return ImageFont.truetype(font or "NotoSansCJK-Regular.ttc", n, index=0)
        except OSError as e:
            raise ValueError("Install Noto Sans CJK JP or specify --font") from e

    def text(x, y, s, n=22, color=INK, anchor="lm", limit=2000):
        while n > 12 and g.textlength(s, font=face(n)) > limit:
            n -= 1
        g.text((x, y), s, font=face(n), fill=color, anchor=anchor)

    def rect(x, y, b, z, col):
        g.rectangle((round(x), round(y), round(max(b, x)), round(max(z, y))), fill=col)

    def rule(x, y, b, z, col=LINE, l=1):
        g.line([x, y, b, z], fill=col, width=l)

    def panel(x, y, b, z):
        g.rounded_rectangle((x, y, b, z), radius=16, fill=PANEL)

    def signal(x, y, radius, col):
        g.ellipse((x - radius, y - radius, x + radius, y + radius), fill=col)

    dur = r["duration_s"]
    txt = "要確認" if r["review"] else "大きな停滞なし"
    rect(46, 34, 53, 99, MINT)
    text(76, 51, "PACE   /   TRACK REVIEW", 18, MINT)
    text(74, 91, "映像のリズムと確認箇所", 36)
    for j, (label, value) in enumerate(
        [
            ("再生時間", elapsed(dur)),
            ("全コマ", f"{r['frames']:,}"),
            ("声で示した物の不足", f"{sum(x['missing'] for x in r['cues'])} 件"),
            ("最大の明滅", f"{r['max_pairs']} 回"),
        ]
    ):
        x = 775 + j * 212
        text(x, 47, label, 18, SOFT)
        text(x, 86, value, 30)
    badge = RED if r["review"] else MINT
    g.rounded_rectangle((1638, 36, 1916, 103), radius=12, fill=badge)
    text(1777, 68, txt, 25, BG, "mm")
    panel(40, 137, 1920, 772)
    panel(40, 796, 1020, 1343)
    panel(1042, 796, 1920, 1343)
    text(66, 178, "01    全体", 26)
    for x, color, name in [
        (360, RED, "要確認"),
        (505, GOLD, "候補・光だけ"),
        (722, SKY, "音の転換"),
    ]:
        signal(x, 179, 6, color)
        text(x + 17, 177, name, 18, SOFT)
    text(1140, 177, "初出", 18, SOFT)
    for j, (color, name) in enumerate(
        zip([MINT, SKY, GOLD, LILAC], ["場所", "人物", "物", "文字"], strict=True)
    ):
        x = 1220 + j * 105
        rect(x, 174, x + 16, 184, color)
        text(x + 24, 178, name, 17, INK)
    text(1894, 177, "横軸は分と秒", 17, SOFT, "rm")

    def plot(x0, x1, y0, step, stop, detail):
        times = data["t"]
        keep = times < stop
        times = times[keep]

        def x(t):
            return int(x0 + np.clip(t / stop, 0, 1) * (x1 - x0))

        xs = np.rint(x0 + times / stop * (x1 - x0)).astype(int)
        count = 6 if detail else 10
        for j in range(count + 1):
            p = x(j * stop / count)
            label = elapsed(j * stop / count) if stop > count else f"{j*stop/count:.2f}"
            text(p, y0 - 27, label, 17, SOFT, "mm")
            rule(p, y0 - 9, p, y0 + 10 * step - 2)
        for j in range(10):
            yy = y0 + j * step
            if j % 2:
                rect(x0, yy, x1, yy + step - 2, SUB)
            rule(x0, yy + step - 1, x1, yy + step - 1)
            text(
                x0 - 23,
                yy + step * 0.48,
                TRACKS[j] if j != 1 else f"静止 {c['still_age_s']:g} 秒以上",
                18,
                INK,
                "rm",
            )
        keys = [
            ("hold", 0),
            ("person", 2),
            ("light", 3),
            ("news", 4),
            ("layout", 5),
            ("miss", 6),
            ("silence", 7),
            ("fast", 8),
            ("flash", 9),
        ]
        slots = dict(keys)
        for a in r["alerts"]:
            if a["start"] >= stop:
                continue
            j = slots[a["code"]]
            ci = RED if a["score"] >= c["alert_level"] else GOLD
            y = y0 + j * step
            rect(
                x(a["start"]),
                y,
                x(a["end"]),
                y + step - 2,
                "#523740" if ci == RED else "#453e36",
            )
            rect(x(a["start"]), y + step - 5, x(a["end"]), y + step - 2, ci)
            rect(x(a["start"]), y0 - 10, x(a["end"]), y0 - 6, ci)

        def line(index, arr, col):
            baseline = y0 + (index + 1) * step - 7
            v = np.asarray(arr)[keep]
            ys = baseline - (step - 14) * np.clip(v, 0, 1)
            pts = list(zip(xs.tolist(), ys.astype(int).tolist()))
            if pts:
                pts.append((x1, pts[-1][1]))
                g.line(pts, col, 2)

        line(0, data["quiet"], MINT)
        line(1, data["aged"], SKY)
        if (data["core"][keep] >= 0).any():
            line(2, np.sqrt(np.maximum(0, data["core"])), MINT)
            for t, z in zip(times, data["core"][keep], strict=True):
                if z < 0:
                    rect(
                        x(t),
                        y0 + 2 * step + 7,
                        x(t + 1 / c["sample_hz"]),
                        y0 + 3 * step - 7,
                        LINE,
                    )
        else:
            text(x0 + 12, y0 + 2.5 * step, "枠なし", 16, SOFT)
        line(3, data["level"] / 255, INK)
        for t in times[data["lighting"][keep] > 0]:
            rect(x(t), y0 + 4 * step - 11, x(t) + 1, y0 + 4 * step - 6, GOLD)
        for item in r["new"]:
            if item["time"] >= stop:
                continue
            j = ["place", "people", "objects", "labels"].index(item["kind"])
            y = y0 + (4 + (j + 0.5) / 4) * step
            rect(
                x(item["time"]),
                y - 3,
                x(item["time"]) + 6,
                y + 3,
                [MINT, SKY, GOLD, LILAC][j],
            )
        for j, item in enumerate(r["layout"]):
            if item["start"] >= stop:
                break
            y = y0 + 5 * step
            rect(
                x(item["start"]),
                y + step * 0.31,
                x(item["end"]) - 2,
                y + step * 0.69,
                SKY if j % 2 else "#6098b3",
            )
        for item in r["cues"]:
            if not item["mentions"] or item["start"] >= stop:
                continue
            y = y0 + 6 * step
            rect(
                x(item["start"]),
                y + step * 0.28,
                x(item["end"]) - 1,
                y + step * 0.70,
                RED if item["missing"] else MINT,
            )
        if r["audio"]:
            line(7, (data["volumes"] + 75) / 75, MINT)
            for t in times[data["bands"][keep]]:
                rule(x(t), y0 + 7 * step + 4, x(t), y0 + 8 * step - 6, SKY, 3)
        else:
            text(x0 + 12, y0 + 7.5 * step, "音声トラックなし", 16, SOFT)
        line(8, data["speed"] / (1.5 * c["speed_high"]), GOLD)
        for t in times[data["switch"][keep]]:
            signal(x(t), y0 + 8 * step + 8, 3, GOLD)
        native, flashes_n, areas = flashes
        y = y0 + 10 * step - 9
        rule(x0, y, x1, y, MINT, 2)
        for at, n in zip(
            native[(native < stop) & (flashes_n > 0)],
            flashes_n[(native < stop) & (flashes_n > 0)],
            strict=True,
        ):
            rule(
                x(at),
                y,
                x(at),
                y - (step - 13) * min(1, n / (c["flash_pairs"] + 1)),
                RED if n > c["flash_pairs"] else GOLD,
                2,
            )

    plot(249, 1873, 243, 50, dur, False)
    text(65, 833, "02    冒頭を拡大", 25)
    text(
        985,
        833,
        f"先頭から {r['intro_s']:g} 秒   /   {len(r['intro_alerts'])} 候補",
        19,
        MINT,
        "rm",
    )
    plot(230, 975, 889, 43, r["intro_s"], True)
    text(1067, 834, "03    直す順番", 25)
    text(1894, 834, f"重なる区間をまとめた上位 {len(r['top'])} 件", 18, SOFT, "rm")
    rule(1068, 868, 1892, 868)
    if not r["top"]:
        text(1080, 929, "設定した線を超える候補はありません。", 23, MINT)
    for j, z in enumerate(r["top"][:10]):
        y = 896 + j * 44
        color = RED if z["score"] >= c["alert_level"] else GOLD
        text(1070, y, f"{j+1:02d}", 18, SOFT)
        text(1112, y, f"{elapsed(z['start'])} – {elapsed(z['end'])}", 19, INK)
        text(1277, y, z["reason"], 19, color)
        text(1440, y, z["action"], 19, INK, limit=365)
        text(1880, y, f"{z['score']:.1f}", 21, color, "rm")
        rule(1068, y + 21, 1892, y + 21)
    text(
        48,
        1374,
        "静止率は露出差を除いた画面の面積比。上体は人物枠の上部で推定。水色の縦線は持続音の変化候補。",
        17,
        SOFT,
    )
    text(
        1915,
        1374,
        f"確認の目安   {c['alert_level']:g} 点以上     /     100",
        18,
        MINT,
        "rm",
    )
    canvas.save(path, compress_level=4)
