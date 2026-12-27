import sys
import zipfile
from pathlib import Path

from audit import inspect


def package(root):
    inspect(root)
    dest = Path("preview/cover-and-vertical-v1.zip")
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for k in ["index.html", "FONT-LICENSE.txt", "LICENSE", "出典.md", "弱点.md", "checks.json"]:
            z.write(k)
        for k in sorted(root.rglob("*")):
            if k.is_file() and k.suffix in (".jpg", ".mp4", ".png", ".json"):
                z.write(k, k.relative_to(root))
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and len(z.namelist()) == 66
    assert dest.stat().st_size <= 25_000_000
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
