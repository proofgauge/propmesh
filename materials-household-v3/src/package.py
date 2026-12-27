"""Verify all 33 examples, pack and read them back."""

import json
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from pathlib import Path
from PIL import Image
from stability import inspect
from build import ROOT


def main():
    folder = ROOT / "out"
    photos = [f"{i:02}.jpg" for i in range(1, 16)] + [
        f"{prefix}{i}.jpg" for prefix in "dl" for i in range(1, 7)
    ]
    files = {"index.html": (ROOT / "src/index.html").read_bytes()}
    for name in photos:
        with Image.open(folder / name) as a:
            assert a.size == (1280, 800) and not a.getexif()
            a.verify()
        files[name] = (folder / name).read_bytes()
    log = {}
    for i in range(1, 7):
        name = f"v{i}.mp4"
        log[name] = d = json.loads((folder / f"test{i}.json").read_text())
        assert inspect(folder / name) == d["decoded"]
        for report in d.values():
            assert (
                report["frames"] == 120
                and report["max_delta"] < 14
                and report["min_delta"] > 0
            )
            assert report["flashes"] == 0 and report["jumps"] == 0
        files[name] = (folder / name).read_bytes()
    assert len(files) == 34
    (ROOT / "stability.json").write_text(json.dumps(log, indent=2) + "\n")
    target = ROOT / "preview" / "materials-household-v3.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(files)
        for k, v in files.items():
            assert archive.read(k) == v
    print(target.name, len(files), target.stat().st_size, "bytes")
    assert target.stat().st_size <= 25_000_000


if __name__ == "__main__":
    main()
