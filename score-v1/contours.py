"""Quantify transposition-independent overlap without importing audio or fetching songs."""

import csv, argparse
import itertools, math
from pathlib import Path
from collections import Counter
from phrases import PALETTES, Scene, theme, arrange


def sequence(notes):
    if len(notes) < 5:
        raise ValueError("at least five timed notes per melody")
    return [
        (b - a, round(2 * math.log2(y / x))) for (a, x), (b, y) in zip(notes, notes[1:])
    ]


def compare(x, y):
    a, b = sequence(x), sequence(y)

    def triples(s, exact):
        t = [(i, d) if exact else i for i, d in s]
        return Counter(zip(t, t[1:], t[2:]))

    def overlap(full):
        aa, bb = triples(a, full), triples(b, full)
        return round(
            2 * sum((aa & bb).values()) / (sum(aa.values()) + sum(bb.values())), 5
        )

    # Longest contiguous common directed-interval run, with and without rhythm.
    def run(full):
        before = [0] * (len(a) + 1)
        best = 0
        for dy, ry in b:
            after = [0]
            for j, (dx, rx) in enumerate(a):
                k = 1 + before[j] if dx == dy and (not full or ry == rx) else 0
                after.append(k)
                best = max(best, k)
            before = after
        return best

    return (run(False), run(True), overlap(False), overlap(True))


def material(raw=False):
    out = {}
    for mood in PALETTES:
        for variant in (1, 2, 3):
            lead = []
            if raw:
                lead = theme(mood, variant)
            else:
                arrange(Scene(30, mood, variant), 0, 30, 2719, 0, trace=lead)
            out[mood + "-" + str(variant)] = lead
    return out


def report(reference=None):
    with open(
        "reference-check.csv" if reference else "similarity.csv",
        "x" if reference else "w",
    ) as f:
        log = csv.writer(f, lineterminator="\n")
        log.writerow(
            "type first second pitch_run timed_run pitch_dice timed_dice".split()
        )
        if reference:
            with open(reference, encoding="utf-8") as src:
                table = [
                    (int(k["midi"]), float(k["seconds"])) for k in csv.DictReader(src)
                ]
            if any(
                not (0 <= n <= 127 and math.isfinite(t) and t > 0) for n, t in table
            ):
                raise ValueError("invalid notes")
            for name, line in material().items():
                log.writerow(("supplied", name, "local", *compare(line, table)))
            return
        for raw in [True, False]:
            corpus = material(raw)
            rows = []
            for x, y in itertools.combinations(corpus, 2):
                row = compare(corpus[x], corpus[y])
                log.writerow(["cell" if raw else "played", x, y, *row])
                rows.append(row)
            print("cell" if raw else "played", len(rows), list(map(max, zip(*rows))))
    # Check that key and time scaling alone leave the score unchanged.
    original = theme("morning", 1)
    assert compare(original, [(k + 3, t * 1.7) for k, t in original]) == (9, 9, 1, 1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--reference", type=Path)
    report(p.parse_args().reference)
