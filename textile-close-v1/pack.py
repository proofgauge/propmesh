"""Assemble a portable comparison with all original reference files."""

from catalog import ROOT, KEYS, make
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import csv, json
from PIL import Image


def pack():
    (ROOT / "preview").mkdir(exist_ok=True)
    path = ROOT / "preview/textiles.zip"
    with (ROOT / "references.csv").open(encoding="utf8") as f:
        rows = {r["sample"]: r for r in csv.DictReader(f)}
    items = []
    with ZipFile(path, "w") as z:

        def add(name, data):
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        for k in KEYS:
            c = make(k)
            r = rows[k]
            assert (
                r["写真"].startswith("https://images.metmuseum.org/")
                and r["許諾"] == "CC0"
                and r["作品ページ"].endswith("/" + str(c.museum))
            )
            detail = f"{c.weave} · {c.fiber} · {c.dye}　糸径 {c.mm:g} mm、ピッチ {c.pitch:.3f} mm　古さ {c.age:.2f}"
            items.append(
                dict(
                    id=k,
                    title=c.ja,
                    era=c.era,
                    detail=detail,
                    photo=c.museum,
                    number=r["番号"],
                    year=r["館の年代"],
                    memo=r["比較範囲"],
                )
            )
            name = f"references/{c.museum}.jpg"
            add(name, (ROOT / name).read_bytes())
            for size in ["mid", "near"]:
                for light in ["day", "lamp"]:
                    name = f"{k}-{size}-{light}.jpg"
                    pic = ROOT / "work/final" / name
                    with Image.open(pic) as im:
                        w = 1280 if size == "near" and c.mm < 0.34 else 960
                        assert im.size == (w, w)
                        im.verify()
                    add("samples/" + name, pic.read_bytes())
        assert len(items) == 12 and len(set(x["photo"] for x in items)) == 12
        data = json.dumps(items, ensure_ascii=False).replace("<", r"\u003c")
        page = (ROOT / "template.html").read_text(encoding="utf-8").replace("/* ITEMS */[]", data)
        add("index.html", page.encode())
        for name in ["references.csv", "LICENSE", "results/folds.mp4"]:
            add(name, (ROOT / name).read_bytes())
    print(path.name, path.stat().st_size)
    assert path.stat().st_size <= 25000000
    with ZipFile(path) as z:
        assert not z.testzip() and len(z.namelist()) == 64


if __name__ == "__main__":
    pack()
