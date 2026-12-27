"""Regenerate all four frames for each sample, the controlled motion test and archive."""

from catalog import KEYS, ROOT, make
from cloth_look import generate
from cards import check
from pack import pack
from verify import files, movie
import subprocess


def build():
    check()
    target = ROOT / "work/final"
    target.mkdir(exist_ok=True, parents=True)
    for k in KEYS:
        print(k, flush=True)
        folder = ROOT / "work/batch" / (k + ".maps")
        generate(make(k), folder)
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            "4",
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "cycles.py"),
            "--",
            str(folder),
            str(target / (k + ".blend")),
            "render",
        ]
        if k == "rug":
            cmd.append("motion")
        subprocess.run(cmd, check=True)
    files()
    movie()
    pack()


if __name__ == "__main__":
    build()
