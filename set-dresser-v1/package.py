"""Package the plans and a separate blind folder. Its key lives only in the source tree."""

import argparse
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from dress import solve
from PIL import Image
from plan import draw
from space import ROOT


def picture(im, fmt, **kwargs):
    buf = BytesIO()
    im.save(buf, fmt, **kwargs)
    return buf.getvalue()


def bundle(directory):
    dest = ROOT / "preview/set-dresser-v1.zip"
    dest.parent.mkdir(exist_ok=True)
    trial = {}
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
        z.write(ROOT / "compare.html", "blind/index.html")
        for i in range(1, 21):
            spec = json.loads((ROOT / f"examples/room{i:02}.json").read_text(encoding="utf-8"))
            plan = solve(spec, i)["plans"][0]
            pair = json.loads((directory / f"{i:02}.json").read_text(encoding="utf-8"))
            trial[f"{i:02}"] = pair
            side = pair["answer"]
            z.write(directory / f"{i:02}{side}.jpg", f"views/{i:02}/camera.jpg")
            z.writestr(f"views/{i:02}/plan.png", picture(draw(i, spec, plan), "PNG", optimize=True))
            for label in "AB":
                with Image.open(directory / f"{i:02}{label}.jpg") as im:
                    assert im.size == (1920, 1080)
                    crop = im.resize((1280, 720), Image.Resampling.LANCZOS)
                    z.writestr(
                        f"blind/{i:02}{label}.jpg", picture(crop, "JPEG", quality=90, optimize=True)
                    )
    (ROOT / "comparison.json").write_text(
        json.dumps(trial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with ZipFile(dest) as z:
        assert len(z.namelist()) == 81 and z.testzip() is None
        for name in z.namelist():
            if not name.endswith("html"):
                with Image.open(z.open(name)) as im:
                    im.verify()
    print(dest.name, dest.stat().st_size)
    assert dest.stat().st_size <= 25_000_000


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    bundle(parser.parse_args().directory)
