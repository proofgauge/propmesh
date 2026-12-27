"""Offline, numeric-image review. Only whitelisted outputs enter the archive."""

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from random import Random
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from materials.library import LIBRARY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

DETAILS = [
    "limestone",
    "marble_green",
    "plaster",
    "terracotta",
    "oak",
    "olive",
    "wool_coarse",
    "linen",
    "belt_leather",
    "papyrus",
    "verdigris",
    "ancient_glass",
]
SCALES = ["limestone", "plaster", "oak", "wool_coarse"]
GROUPS = ["石", "土", "木", "布", "革と皮", "金属", "その他", "現代"]
SIZES = [8, 7, 6, 7, 4, 7, 11, 6]


def catalog():
    draw = Random(5484).sample(list(LIBRARY), 50)
    rows = []
    groups = [g for g, n in zip(GROUPS, SIZES, strict=True) for _ in range(n)]
    assert len(groups) == len(LIBRARY) == 56
    for i, (name, s) in enumerate(LIBRARY.items()):
        rows.append(
            dict(
                id=f"{i + 1:02d}",
                jp=s.label,
                key=name,
                group=groups[i],
                seed=6 if name == "marble_white" else 4,
                tile_m=s.period,
                relief_mm=s.depth,
                detail=name in DETAILS,
                scale=name in SCALES,
                test=draw.index(name) + 1 if name in draw else 0,
            )
        )
    return rows


def jpeg(file, quality):
    buffer = io.BytesIO()
    file.convert("RGB").save(buffer, "JPEG", quality=quality, optimize=True, subsampling=0)
    return buffer.getvalue()


def main():
    p = argparse.ArgumentParser()
    for key in ["samples", "detail", "wall", "zip"]:
        p.add_argument(key, type=Path)
    args = p.parse_args()
    rows = catalog()
    sheet = io.StringIO()
    t = csv.DictWriter(sheet, fieldnames=rows[0], lineterminator="\n")
    t.writeheader()
    t.writerows(rows)
    data = io.BytesIO()
    with ZipFile(data, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        page = (
            (HERE / "review.html")
            .read_text()
            .replace("__CARDS__", json.dumps(rows, ensure_ascii=False))
        )
        z.writestr("index.html", page)
        z.writestr("catalog.csv", sheet.getvalue().encode("utf-8-sig"))
        for r in rows:
            n, i = r["key"], r["id"]
            with Image.open(args.samples / (n + ".jpg")) as img:
                assert img.size == (1280, 400)
                z.writestr("samples/" + i + ".jpg", jpeg(img, 91))
            if r["detail"]:
                with Image.open(args.detail / ("macro-" + n + ".jpg")) as img:
                    assert img.width >= 1100
                    z.writestr("detail/" + i + ".jpg", jpeg(img, 94))
            if r["scale"]:
                triptych = Image.new("RGB", (768 * 3 + 12, 768), "#242523")
                for j, d in enumerate(("0.1", "2", "20")):
                    with Image.open(args.wall / (n + "-" + d + ".png")) as piece:
                        assert piece.size == (768, 768)
                        triptych.paste(piece, (j * 774, 0))
                z.writestr("scale/" + i + ".jpg", jpeg(triptych, 91))
        for name, minimum in [("cost", 56), ("tiles", 56), ("distance", 16), ("fast", 3)]:
            source = ROOT / "materials" / ("checks/" + name + ".csv")
            with source.open() as f:
                items = list(csv.DictReader(f))
            if len(items) < minimum:
                raise ValueError("Missing reports " + name)
            if name in ("cost", "tiles") and set(r["name"] for r in items) != set(LIBRARY):
                raise ValueError("Missing recipes")
            z.write(source, name + ".csv")
        for name in ["notes", "sources"]:
            z.write(ROOT / "materials" / (name + ".md"), name + ".md")
    if data.tell() > 25000000:
        raise ValueError(f"Archive too large: {data.tell()}")
    with ZipFile(data) as z:
        assert not z.testzip()
        print("archive", len(z.namelist()), "entries", len(data.getvalue()), "bytes")
    with args.zip.open("xb") as f:
        f.write(data.getbuffer())


if __name__ == "__main__":
    main()
