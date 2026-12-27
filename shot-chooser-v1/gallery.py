"""Collect reproducible visual reports without including downloaded models."""

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path

from audit import audit
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("folder", type=Path)
root = parser.parse_args().folder
audit(root)
dest = Path("preview")
dest.mkdir(exist_ok=True)
name = dest / "shot-chooser-v1.zip"
book = json.loads((root / "key.json").read_text())
table = []


def addgrid(z, title, sources):
    w, h = 448, 252
    grid = Image.new("RGB", (4 * w + 5 * 6, ((len(sources) + 3) // 4) * (h + 6) + 6), "#19201d")
    for j, f in enumerate(sources):
        grid.paste(Image.open(root / f), (6 + j % 4 * (w + 6), 6 + j // 4 * (h + 6)))
    stream = io.BytesIO()
    grid.save(stream, format="JPEG", quality=94, subsampling=0)
    z.writestr(title + ".jpg", stream.getvalue())


with zipfile.ZipFile(name, "w", compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr(
        "index.html",
        Path("compare.html").read_text().replace("__PAIRS__", json.dumps(book, ensure_ascii=False)),
    )
    for f in [
        "README.md",
        "直し方.md",
        "SOURCES.md",
        "弱い所.md",
        "manual.json",
        "manual.sha256",
        "tests/review.txt",
    ]:
        z.write(f)
    for f in ["sequence.json", "moods.json", "key.json", "audit.json"]:
        z.write(root / f, f)
        (Path("tests") / f).write_bytes((root / f).read_bytes())
    for r in book:
        i = r["id"]
        for side in "AB":
            f = "pairs/" + i + side + ".png"
            z.write(root / f, f)
        for item in ["sheet.jpg", "cameras.json"]:
            f = f"choices/{i}/{item}"
            z.write(root / f, f)
        for j, entry in enumerate(json.loads((root / f).read_text())["choices"]):
            c = entry["camera"]
            table.append(
                dict(
                    id=i,
                    mood=r["mood"],
                    rank=j + 1,
                    seconds=r["seconds"],
                    mm=c["mm"],
                    level=c["level"],
                    distance=c["distance"],
                    bearing=c["bearing"],
                    key=c["light"],
                    **entry["score"],
                )
            )
    with Path("tests/scores.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        wr = csv.DictWriter(stream, fieldnames=table[0].keys(), lineterminator="\n")
        wr.writeheader()
        wr.writerows(table)
    z.write("tests/scores.csv", "scores.csv")
    addgrid(z, "sequence", [f"sequence/{i:02d}/1.png" for i in range(1, 21)])
    addgrid(z, "moods", [f"feel/{i}/1.png" for i in range(1, 8)])
with zipfile.ZipFile(name) as z:
    assert z.testzip() is None
    assert sum(f.endswith("/sheet.jpg") for f in z.namelist()) == 10
assert name.stat().st_size <= 25_000_000
print(name, name.stat().st_size)
