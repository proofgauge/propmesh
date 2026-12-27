"""Prepare anonymous panels. Keep the answer file separate until scoring."""

import csv, sys
from pathlib import Path
from random import SystemRandom
from PIL import Image, ImageDraw
from cases import cases


def prepare(old, new, out):
    out.mkdir(exist_ok=True, parents=True)
    hidden = out / "hidden.csv"
    deck = out / "deck"
    deck.mkdir(exist_ok=True)
    order = list(cases())
    rng = SystemRandom()
    rng.shuffle(order)
    with open(hidden, "x") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "case", "after"])
        for index, case in enumerate(order, 1):
            left = rng.choice([False, True])
            a, b = (new, old) if left else (old, new)
            w.writerow([index, case, "A" if left else "B"])
            pair = Image.new("RGB", (1448, 478), (20, 30, 39))
            d = ImageDraw.Draw(pair)
            for col, folder in enumerate([a, b]):
                img = Image.open(folder / (case + ".png")).convert("RGB")
                assert img.size == (720, 450)
                pair.paste(img, (728 * col, 28))
                d.text(
                    (728 * col + 12, 6),
                    f'{index:02d}    {("A","B")[col]}',
                    fill=(233, 243, 251),
                    font_size=15,
                )
            pair.save(deck / (f"{index:02d}.jpg"), quality=96, subsampling=0)


def score(out, picks):
    with (out / "hidden.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(picks) and set(picks) <= set("AB=")
    results = []
    for row, choice in zip(rows, picks, strict=True):
        results.append(
            [row["id"], row["case"], row["after"], choice, int(choice == row["after"])]
        )
    with (out / "review.csv").open("x") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "case", "after", "pick", "win"])
        w.writerows(results)
    print(sum(r[-1] for r in results), "/", len(results))


if __name__ == "__main__":
    if len(sys.argv) == 4:
        prepare(*map(Path, sys.argv[1:]))
    else:
        score(Path(sys.argv[1]), sys.argv[2])
