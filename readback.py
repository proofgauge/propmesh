"""Read only the pixels of the three fixed, face-on proof photographs.
No verse list or language model. The alphabet is known. No line contents,
glyph counts or positions are supplied to the recognizer.
"""

import argparse
import csv
from functools import lru_cache
from itertools import zip_longest
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from letters import STYLES, Lettering

HERE = Path(__file__).resolve().parent
# Framing and contrast of the three 1440 x 900 proofs.
PLATES = {
    "grc": ("papyrus", (256, 169, 1210, 443), 84),
    "he": ("square", (339, 164, 1190, 540), 91),
    "la": ("capital", (277, 192, 1136, 440), 98),
}


def runs(a):
    return np.flatnonzero(np.diff(np.concatenate([[0], a, [0]]))).reshape(-1, 2)


def features(bitmap):
    r, c = np.where(bitmap)
    cut = bitmap[r.min() : r.max() + 1, c.min() : c.max() + 1]
    h, w = cut.shape
    view = (
        np.asarray(
            Image.fromarray(cut.astype("uint8") * 255).resize(
                (32, 32), Image.Resampling.BOX
            ),
            dtype=float,
        )
        / 255.0
    )
    return view.ravel(), np.log(w / h)


@lru_cache(None)
def alphabet(style):
    letters = list(STYLES[style][1])
    if style == "square":
        letters.append("־")
    if "Ϲ" in letters:
        letters.remove("Ϲ")  # canonical reading of lunate sigma
    names = []
    masks = []
    ratios = []
    for ch in letters:
        for seq in range(6):
            glyph = Lettering(ch, style, 300 + seq, 174, 428, (0.1, 0.1, 0.9, 0.9))
            mask, r = features(glyph.layers()[0] > 0.5)
            names.append(ch)
            masks.append(mask)
            ratios.append(r)
    return (
        names,
        np.array(masks),
        np.array(ratios),
        np.array([distance(m) for m in masks]),
    )


def distance(mask):
    return distance_transform_edt(mask.reshape(32, 32) < 0.3).ravel()


def classify(style, bitmap):
    a, b = features(bitmap)
    names, candidates, ratios, maps = alphabet(style)
    score = (
        (maps**2 * a).sum(axis=1) / a.sum()
        + (distance(a) ** 2 * candidates).sum(axis=1) / candidates.sum(axis=1)
        + 2.3 * (b - ratios) ** 2
    )
    return names[np.argmin(score)]


def read_plate(path, lang):
    style, box, threshold = PLATES[lang]
    im = Image.open(path).convert("L")
    if im.size != (1440, 900):
        raise ValueError("Expected the original full-size proof")
    ink = np.asarray(im.crop(box)) < threshold
    lines = []
    for y0, y1 in runs(ink.sum(axis=1) > 6):
        if y1 - y0 < 6:
            continue
        row = ink[y0:y1]
        chunks = []
        for a, b in runs(row.sum(axis=0) >= (2 if lang == "la" else 1)):
            if lang == "la" and chunks and a - chunks[-1][1] < 4:
                chunks[-1][1] = b
            else:
                chunks.append([a, b])
        text = ""
        prev = None
        for a, b in chunks:
            if b - a < 3:
                continue
            if prev is not None and a - prev > 0.455 * (y1 - y0):
                text += " "
            text += classify(style, row[:, a:b])
            prev = b
        lines.append(text[::-1] if lang == "he" else text)
    return "\n".join(lines)


def rows(folder=None):
    # Decode every plate before opening the originals.
    decoded = {
        lang: (
            read_plate(folder / (lang + ".jpg"), lang)
            if folder
            else (HERE / "readings" / (lang + ".txt")).read_bytes().decode()
        )
        for lang in PLATES
    }
    for lang, reading in decoded.items():
        original = (HERE / "samples" / (lang + ".txt")).read_bytes().decode()

        def label(ch):
            return {"\n": "LF", " ": "SP", None: "MISSING"}.get(ch, ch)

        for n, (a, b) in enumerate(zip_longest(original, reading), 1):
            yield [lang, str(n), label(a), label(b), "OK" if a == b else "FAIL"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("proofs", type=Path)
    args = parser.parse_args()
    table = list(rows(args.proofs))
    with (HERE / "characters.csv").open(encoding="utf8") as f:
        expected = list(csv.reader(f))[1:]
    if table != expected or not all(r[-1] == "OK" for r in table):
        raise SystemExit(
            "Different reading " + str([r for r in table if r[-1] != "OK"])
        )
    print(len(table), "characters checked")


if __name__ == "__main__":
    main()
