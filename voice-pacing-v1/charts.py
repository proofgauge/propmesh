"""Draw printable pause comparisons from the exported change tables."""

import csv
import json
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CASES = {
    "shore": "Stones on the shore",
    "glass": "A glass of water",
    "window": "The kitchen window",
}
PAPER = "#faf7f0"
INK = "#172f36"
FOG = "#9ca99e"
TEXT = "#51676a"
RULE = "#dddccf"
OCEAN = "#016b69"
CLAY = "#a94721"


@lru_cache(None)
def font(size, t):
    return ImageFont.truetype(
        {
            "title": "DejaVuSerif.ttf",
            "label": "DejaVuSans-Bold.ttf",
            "body": "DejaVuSans.ttf",
            "data": "DejaVuSansMono.ttf",
        }[t],
        size,
    )


def chart(key):
    root = Path("examples") / key
    report = json.loads((root / "summary.json").read_text())
    with (root / "changes.csv").open(newline="", encoding="utf8") as fp:
        rows = list(csv.DictReader(fp))
    im = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(im)

    def label(x, y, s, size, color=INK, t="body", anchor="lm"):
        d.text((x, y), str(s), font=font(size, t), fill=color, anchor=anchor)

    def rule(x, y, a, b, color=RULE, w=1):
        d.line((x, y, a, b), color, w)

    d.rectangle((0, 0, 1919, 12), OCEAN)
    label(
        82,
        72,
        "LISTENING STUDY     /     0" + str(list(CASES).index(key) + 1) + "     OF     03",
        21,
        OCEAN,
        "label",
    )
    label(78, 147, CASES[key], 64, INK, "title")
    for j, (name, value) in enumerate(
        [
            ("BEFORE", f"{report['before_sec']:.2f} s"),
            ("AFTER", f"{report['after_sec']:.2f} s"),
            ("LOUDNESS", f"{report['after']['lufs']:.1f} LUFS"),
        ]
    ):
        x = 1195 + 211 * j
        label(x, 93, name, 19, TEXT, "label")
        label(x, 141, value, 30, INK if j != 1 else OCEAN, "data")
    rule(82, 212, 1836, 212, INK, 2)
    label(82, 252, "LINE", 19, TEXT, "label")
    label(178, 252, "SPOKEN WORDS", 19, TEXT, "label")
    label(824, 252, "PAUSE AFTER THE LINE", 19, TEXT, "label")
    label(1751, 252, "SPEED", 19, TEXT, "label")
    for j, c in enumerate([FOG, OCEAN]):
        x = 1240 + 154 * j
        rule(x, 252, x + 37, 252, c, 9)
        label(x + 51, 252, ["Before", "After"][j], 20, TEXT)
    x0 = 825

    def pos(v):
        return round(x0 + v * 0.765)

    for val in [0, 250, 500, 750, 1000]:
        x = pos(val)
        label(x, 302, str(val) + (" ms" if val == 1000 else ""), 18, TEXT, "data", "mm")
        rule(x, 330, x, 967)
    for i, r in enumerate(rows):
        y = 367 + i * 80
        a, b = float(r["before_gap_ms"]), int(r["after_gap_ms"])
        if i:
            rule(82, y - 40, 1836, y - 40)
        label(82, y, f"{i + 1:02d}", 23, TEXT, "data")
        phrase = r["text"]
        words = phrase.split()
        while d.textlength(phrase, font=font(26, "body")) > 592:
            words.pop()
            phrase = " ".join(words) + " …"
        if phrase == r["text"]:
            label(178, y, phrase, 26)
        else:
            label(178, y - 14, " ".join(words), 24)
            label(178, y + 14, " ".join(r["text"].split()[len(words) :]), 24)
        color = (
            CLAY
            if "question" in r["rule"] or "quote" in r["rule"] or "hold" in r["rule"]
            else OCEAN
        )
        for j, (t, c) in enumerate([(a, FOG), (b, OCEAN)]):
            yp = y - 12 + 24 * j
            rule(x0, yp, pos(t), yp, c, 9)
            label(pos(t) + 14, yp, f"{t:.0f}", 19, TEXT if not j else color, "data")
        label(1836, y, f"{float(r['realized']):.3f}×", 24, INK, "data", "rm")
    rule(82, 967, 1836, 967, INK, 2)
    label(
        82,
        1014,
        "Durations in milliseconds. The final row measures the tail. Speed is relative to the source.",
        22,
        TEXT,
    )
    label(1836, 1014, "Question, quotation or hold", 21, CLAY, "label", "rm")
    im.save(root / "pauses.png")


if __name__ == "__main__":
    for key in CASES:
        chart(key)
