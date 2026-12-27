"""Pen paths in writing order. Local y increases toward the baseline."""

import unicodedata
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

# Each hexadecimal pair sets a pen coordinate. Slashes lift the nib.
# Capitals use a ten-unit body. Wider forms receive a larger advance.
LATIN = {
    "A": "0a 40 8a/26 66",
    "B": "00 0a/00 50 71 72 63 44 04/44 65 76 78 69 4a 0a",
    "C": "82 60 30 11 03 07 19 3a 6a 89",
    "D": "00 0a/00 30 61 83 87 69 3a 0a",
    "E": "00 0a/00 70/05 55/0a 7a",
    "F": "00 0a/00 70/05 55",
    "G": "82 60 30 11 03 07 19 3a 6a 88 86/56 86",
    "H": "00 0a/70 7a/05 75",
    "I": "00 0a",
    "J": "60 68 59 3a 19 08",
    "K": "00 0a/70 06/34 8a",
    "L": "00 0a/0a 7a",
    "M": "0a 00 58 a0 aa",
    "N": "0a 00 8a 80",
    "O": "40 20 11 03 07 19 2a 4a 6a 79 87 83 71 60 40",
    "P": "00 0a/00 50 71 72 74 55 05",
    "Q": "40 20 11 03 07 19 2a 4a 6a 79 87 83 71 60 40/56 77 9a bc",
    "R": "00 0a/00 50 71 73 64 45 05/35 8a",
    "S": "72 60 30 11 02 13 24 55 76 87 79 6a 3a 19 08",
    "T": "00 80/40 4a",
    "U": "00 07 18 2a 5a 79 87 80",
    "V": "00 4a 80",
    "W": "00 3a 64 9a c0",
    "X": "00 8a/80 0a",
    "Y": "00 45 80/45 4a",
    "Z": "00 80 0a 8a",
    "Æ": "0a 50 5a/26 56/50 b0/55 a5/5a ba",
    "Œ": "70 40 21 03 07 29 4a 7a/70 7a/70 d0/75 c5/7a da",
}
GREEK = {g: LATIN[l] for g, l in zip("ΑΒΗΙΚΜΝΟΡΤΥΧ", "ABHIKMNOPTYX")}
GREEK.update(
    {
        "Γ": "00 0a/00 70",
        "Δ": "0a 40 8a/0a 8a",
        "Ε": "82 60 30 11 03 07 19 3a 6a 89/05 65",
        "Ζ": LATIN["Z"],
        "Θ": LATIN["O"] + "/15 75",
        "Λ": "0a 40 8a",
        "Ξ": "00 80/15 75/0a 8a",
        "Π": "10 1a/00 90/80 8a",
        "Σ": LATIN["C"],
        "Ϲ": LATIN["C"],
        "Φ": "50 5b/52 22 13 04 06 17 28 68 87 96 94 83 62 52",
        "Ψ": "00 23 25 36 57 76 85 83 a0/50 5a",
        "Ω": "30 11 03 07 19 3a 59 66 89 aa c9 d7 d3 c1 a0",
        "Ϛ": "81 60 30 11 03 15 36 66 88 89 7a 5b",
    }
)
EARLY = {
    **GREEK,
    "Α": "1a 40 7a/13 35 56 87",
    "Β": "10 1a/10 40 61 63 34 15 45 67 69 4a 0a",
    "Ε": "71 50 31 13 06 18 29 5a 79/15 85",
    "Κ": "00 1a/80 15 45 7a",
    "Μ": "0a 10 24 46 75 91 aa",
    "Ν": "0a 00 79 80",
    "Ξ": "00 70/05 76/0a 8a",
    "Π": "11 1a/01 40 80/70 79 9a",
    "Ρ": "10 1c/00 40 61 72 64 45 15",
    "Σ": "71 50 20 02 06 18 39 69 8a",
    "Υ": "00 24 45 65 84 90/45 4a",
    "Ω": "20 02 07 19 3a 59 66 62 66 79 9a b9 c6 b2 a0",
}

# Jewish square letters. A separate, more cursive set is used for Aramaic.
SQUARE = {
    "א": "72 74 55 46/01 14 47 79 8a/34 16 09 1a 2a",
    "ב": "01 52 62 68 69/79 59 09",
    "ג": "11 32 48 59/38 19 0a",
    "ד": "01 31 72/52 59",
    "ה": "01 21 71 79/14 18 09",
    "ו": "01 21 32 39",
    "ז": "01 21 51/31 24 29",
    "ח": "01 21 71 79/12 19",
    "ט": "01 14 19 59 78 84 71 51 34",
    "י": "01 22 23 14",
    "כ": "01 21 61 72 77 69 09",
    "ך": "01 31 62 6d",
    "ל": "00 13 63 65 46 28 19",
    "מ": "01 23 41 61 72 79 39/23 16 09",
    "ם": "01 21 61 72 79 19 12",
    "נ": "21 42 48 49 09",
    "ן": "01 21 32 3d",
    "ס": "01 61 72 85 78 59 29 17 12",
    "ע": "01 12 35 48/71 63 58 29 0a",
    "פ": "21 71 82 88 79 09/22 13 14 35 45",
    "ף": "21 61 82 8d/22 13 15 35",
    "צ": "01 22 77 88 89 09/71 64 45",
    "ץ": "01 22 46 4d/81 74 45",
    "ק": "01 21 71 75 58 49/14 1d",
    "ר": "01 21 51 72 79",
    "ש": "01 13 28 39 69 87 91/41 52 35 26",
    "ת": "01 21 71 79/22 28 19 09",
}
ARAMAIC = {
    **SQUARE,
    "א": "72 55 46/01 44 79/45 17 0a",
    "ב": "02 31 52 67 79/79 49 09",
    "ג": "01 22 48 6a/37 19 0a",
    "ד": "02 31 62 79",
    "ה": "11 42 73 69/25 09",
    "ו": "01 22 2a",
    "ח": "02 63 79/11 19",
    "ט": "01 14 18 49 77 83 72 53 35",
    "י": "11 32 23 04",
    "כ": "01 41 62 77 69 29 09",
    "ל": "00 13 63 65 58 2a",
    "מ": "00 13 51 72 79 39/14 0a",
    "נ": "11 32 58 59 09",
    "ס": "02 41 72 76 58 29 17 12",
    "ע": "01 24 47/71 67 38 0a",
    "פ": "21 61 72 88 69 19/21 13 04 35",
    "ק": "01 51 72 75 58/14 0d",
    "ר": "02 41 62 69",
    "ש": "01 34 48 79 92/52 34 14",
    "ת": "01 51 72 79/22 17 09",
}
MARKS = {
    ".": "19 1a",
    ",": "19 0b",
    "·": "15 16",
    "·": "15 16",
    ":": "13 14/18 19",
    "׃": "13 14/18 19",
    ";": "13 14/19 0b",
    "-": "05 45",
    "־": "01 41",
    "'": "10 02",
    "’": "10 02",
    "?": "02 20 50 71 73 54 36/39 3a",
    "!": "10 17/19 1a",
}
STYLES = {
    "uncial": ("grc", GREEK),
    "papyrus": ("grc", EARLY),
    "square": ("he", SQUARE),
    "capital": ("la", LATIN),
    "aramaic": ("arc", ARAMAIC),
}
DEFAULTS = {"grc": "uncial", "he": "square", "la": "capital", "arc": "aramaic"}
RTL = {"he", "arc"}


@lru_cache(None)
def glyph(ch, style):
    lang, letters = STYLES[style]
    if ch == " ":
        return 4.9, []
    raw = letters.get(ch, MARKS.get(ch))
    extra = []
    if not raw and lang == "grc":
        # Analyse a precomposed capital for drawing only. Preserve the input.
        name = unicodedata.normalize("NFD", ch)
        raw = letters.get(name[0])
        symbols = {
            "\u0301": [(4, -1.1), (5.5, -2.9)],
            "\u0300": [(3, -2.9), (4, -1.1)],
            "\u0313": [(2, -3), (3, -2.6), (2, -1.1)],
            "\u0314": [(3, -3), (1.8, -2), (3, -1.1)],
            "\u0342": [(2, -1.3), (3, -2.1), (5, -1.3), (6, -2.1)],
            "\u0345": [(3, 11), (3, 12.5), (4, 12)],
            "\u0308": [(2.2, -2), (2.2, -1)],
        }
        for mark in name[1:]:
            if mark not in symbols:
                raw = None
                break
            extra.append(np.array(symbols[mark]))
            if mark == "\u0308":
                extra.append(np.array(symbols[mark]) + [3.5, 0])
    if not raw:
        raise ValueError(f"No {style} path for U+{ord(ch):04X}")
    paths = [
        np.array([[int(p[0], 16), int(p[1], 16)] for p in seg.split()], float)
        for seg in raw.split("/")
    ]
    width = max(p[:, 0].max() for p in paths)
    if lang == "la" and ch not in MARKS:
        for chain in paths.copy():
            for a, b in [(chain[0], chain[1]), (chain[-1], chain[-2])]:
                if a[1] in (0, 10) and abs((a - b)[1]) >= 3:
                    paths.append(np.array([a + [-0.92, 0], a + [0.92, 0]]))
    return float(max(width, 1)) + (2.88 if style == "papyrus" else 3.18), paths + extra


def prepare(text, lang, style):
    if style not in STYLES or STYLES[style][0] != lang:
        raise ValueError("Style does not match language")
    if not text:
        raise ValueError("Empty text")
    for i, c in enumerate(text):
        if c in "\r\n\f":
            continue
        try:
            glyph(c, style)
        except ValueError as exc:
            raise ValueError(f"Input character {i + 1}. {exc}") from exc
    # A page break is a real boundary. Never case-fold, trim or pad the text.
    return text.split("\f")


class Lettering:
    def __init__(self, text, style, seed, w, h, area):
        self.style = style
        self.text = text
        self.rtl = STYLES[style][0] in RTL
        self.w = w
        self.h = h
        self.strokes = []
        rng = np.random.default_rng(seed)
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        x0, y0, x1, y1 = np.array(area) * [w, h, w, h]
        widths = [sum(glyph(ch, style)[0] for ch in line) for line in lines]
        size = min(
            (x1 - x0) / (max(widths + [0.1]) + 2), (y1 - y0) / (18 * len(lines)), h / 69
        )
        if size < 1.65:
            raise ValueError("Text too dense. Insert line or page breaks.")
        self.height = size * 10
        self.baselines = []
        ink = 1.0
        remaining = 0
        for li, (line, width) in enumerate(zip(lines, widths)):
            base = y0 + (li * 18 + 13) * size
            amp = rng.uniform(-0.49, 0.49) * size
            self.baselines.append((x0, base, x1, amp))
            start = x1 - size if self.rtl else x0 + size
            for ch in line:
                advance, paths = glyph(ch, style)
                if self.rtl:
                    start -= size * advance
                if remaining <= 0:
                    ink = rng.uniform(0.905, 1.0)
                    remaining = int(rng.integers(4, 10))
                t = (start - x0) / (x1 - x0)
                line_y = base + amp * (4 * t * (1 - t))
                pen = {
                    "uncial": 1.54,
                    "capital": 1.03,
                    "square": 1.18,
                    "aramaic": 0.928,
                    "papyrus": 0.827,
                }[style]
                slant = {
                    "uncial": 0.006,
                    "capital": -0.019,
                    "square": 0.031,
                    "aramaic": -0.127,
                    "papyrus": 0.127,
                }[style] + rng.normal(0, 0.028)
                sy = size * rng.uniform(0.953, 1.047)
                sx = size * rng.uniform(0.939, 1.043)
                wobble = rng.uniform(-0.25, 0.25)
                for j, path in enumerate(paths):
                    values = path + rng.normal(0, 0.085, path.shape)
                    u = values[:, 0] + 1.06 + (10 - values[:, 1]) * slant
                    v = values[:, 1] - 10 + wobble
                    p = np.stack([start + u * sx, line_y + v * sy], 1)
                    length = np.linalg.norm(np.diff(p, axis=0), axis=1)
                    # Draw at sub-stroke resolution so the reveal follows the nib.
                    for a, b, d in zip(p, p[1:], length):
                        n = max(1, int(d / (0.72 * size)))
                        for k in range(n):
                            s0 = k / n
                            s1 = (k + 1) / n
                            width = pen * size * rng.uniform(0.939, 1.071)
                            self.strokes.append(
                                (
                                    a + (b - a) * s0,
                                    a + (b - a) * s1,
                                    width,
                                    ink,
                                    rng.uniform(-0.034, 0.034),
                                )
                            )
                if paths:
                    remaining -= 1
                    ink = max(0.636, ink - rng.uniform(0.017, 0.05))
                if not self.rtl:
                    start += advance * size

    def layers(self):
        # Ink and order use the same footprints. The earliest stroke at
        # an intersection keeps the crossing visible on the next stroke.
        alpha = Image.new("L", (self.w, self.h))
        order = Image.new("I", (self.w, self.h), 65535)
        mask = ImageDraw.Draw(alpha)
        clock = ImageDraw.Draw(order)
        for i in range(len(self.strokes) - 1, -1, -1):
            a, b, width, ink, drift = self.strokes[i]
            c = (
                0.36 + drift
                if self.style not in ("square", "aramaic")
                else 1.29 + drift
            )
            along = np.array([np.cos(c), np.sin(c)]) * width * 0.54
            axis = (b - a) / max(0.1, np.linalg.norm(b - a))
            cross = np.array([-axis[1], axis[0]])
            r = 0.168 * width
            nib = along if abs(along @ cross) > r else cross * r
            coords = [
                tuple(x)
                for x in [
                    a - nib - axis * r,
                    a + nib - axis * r,
                    b + nib + axis * r,
                    b - nib + axis * r,
                ]
            ]
            val = int(ink * 255)
            tick = round(65534 * (i + 1) / len(self.strokes))
            mask.polygon(coords, fill=val)
            clock.polygon(coords, fill=tick)
        return np.asarray(alpha).astype("f") / 255, np.asarray(
            order, dtype=np.int32
        ).astype("uint16")
