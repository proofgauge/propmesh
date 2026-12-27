"""Re-render the complete unchanged subset twice and compare binary products."""

from pathlib import Path
import tempfile, subprocess, sys, csv, filecmp, os
import original

PROGRAM = """
from examples import examples
from sound import render
from meter import binary,export
from pathlib import Path
import sys
root=Path(sys.argv[1])
for i,(name,scene,target) in enumerate(examples()):
    if name in ['town','rain'] or 'people' in scene:continue
    x,_=render(scene)
    base=root/(f'{i+1:02}-'+name)
    base.with_suffix('.raw').write_bytes(binary(x))
    export(x,base.with_suffix('.wav'),target)
    export(x,base.with_suffix('.mp3'),target)
"""


def compare(old):
    for name in (
        "examples.py",
        "dsp.py",
        "objects.py",
        "space.py",
        "meter.py",
        "checks.py",
        "ambient.py",
        "endurance.py",
        "test_audio.py",
        "timeline.py",
    ):
        assert (old / name).read_bytes() == Path(
            "original.py" if name == "ambient.py" else name
        ).read_bytes(), name
    with tempfile.TemporaryDirectory() as t:
        a, b = [Path(t) / n for n in ("before", "after")]
        for home, target in ((old, a), (Path.cwd(), b)):
            target.mkdir()
            subprocess.run(
                [sys.executable, "-c", PROGRAM, str(target)],
                cwd=home,
                check=True,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(home.resolve())},
            )
        rows = []
        assert len(list(a.iterdir())) == len(list(b.iterdir())) == 42 * 3
        for path in sorted(a.iterdir()):
            new = b / path.name
            assert path.read_bytes() == new.read_bytes(), path.name
            rows.append([path.name, path.stat().st_size, 0])
        with open("results/unchanged.csv", "w", newline="") as fp:
            w = csv.writer(fp, lineterminator="\n")
            w.writerow(["example", "bytes", "changed_bytes"])
            w.writerows(rows)
        print(len(rows), "files identical", sum(r[1] for r in rows), "bytes")


if __name__ == "__main__":
    compare(Path(sys.argv[1]).resolve())
