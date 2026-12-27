from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image
import csv

root = Path(__file__).resolve().parent
src = root / "work/review"


def read(name):
    return list(csv.DictReader((root / (name + ".csv")).open()))


m = read("movies")
assert len(m) == 6 and all(
    int(s["n"]) == 192
    and not int(s["jumps"])
    and not int(s["flashes"])
    and int(s["max_cycles_per_s"]) < 3
    for s in m
)
assert len(read("placement")) == 4 and all(
    float(s["max_gap_mm"]) <= 10 and int(s["view_hits"]) == 35
    for s in read("placement")
)
assert (
    len(read("openings")) == 51 and max(float(s["deg"]) for s in read("openings")) < 1
)
assert max(float(s["slowest_ratio"]) for s in read("still_time")) <= 1.15
assert (
    float(next(s for s in read("methods") if s["method"] == "depth")["total_ratio"])
    <= 1.15
)
p = root / "preview/air-and-light-v1.zip"
with ZipFile(p, "w", ZIP_DEFLATED, compresslevel=7) as z:
    for k in ("study", "porch", "lamp", "hearth"):
        for suffix in ("-off.jpg", "-on.jpg"):
            f = src / (k + suffix)
            with Image.open(f) as img:
                assert img.size == (1280, 720)
                img.verify()
            z.write(f, f.name)
        if k != "hearth":
            z.write(src / (k + ".mp4"), k + ".mp4")
    for a in ("clear", "scatter", "sheets", "depth"):
        z.write(src / (a + ".jpg"), a + ".jpg")
    z.write(root / "blind.html", "index.html")
    for pattern in [
        "*.md",
        "LICENSE",
        "*.part.json",
        "recipes/*.json",
        "*.csv",
        "tests/*.csv",
    ]:
        for f in sorted(root.glob(pattern)):
            z.write(f, str(f.relative_to(root)))
with ZipFile(p) as z:
    assert z.testzip() is None
    print(p.name, len(z.namelist()), p.stat().st_size)
assert p.stat().st_size <= 25_000_000
