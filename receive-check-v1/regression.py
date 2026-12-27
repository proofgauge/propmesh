"""Boundary checks independent of the fifty-item count. No fixture is imported."""

from pathlib import Path
import json, sys, tempfile, subprocess, re, io, base64, csv
from PIL import Image
import fixtures as f

BASE = Path(__file__).resolve().parent


def verify(root):
    def trial(ident, files, needed, current=None, limits=None):
        dest = root / ident
        dest.mkdir()
        for name, blob in files.items():
            (dest / name).write_bytes(blob)
        out = root / (ident + "-result")
        args = [
            sys.executable,
            "-IB",
            str(BASE / "receive.py"),
            str(dest),
            str(current or control),
            "--out",
            str(out),
        ]
        if limits:
            config = root / (ident + ".toml")
            config.write_text(limits)
            args += ["--config", str(config)]
        p = subprocess.run(args, stdout=subprocess.PIPE, timeout=300)
        r = json.loads((out / "report.json").read_text())
        assert r["sealed"] and r["ok"] == (not needed) and p.returncode == (2 if needed else 0), (
            ident,
            r,
        )
        found = {k for k, *_ in r["new"]["findings"]}
        assert set(needed) <= found, (ident, found)
        return r, out

    control = root / "control"
    control.mkdir()
    (control / "a.py").write_bytes(b"raise AssertionError")
    trial("read-only", {"bad-if-called.py": b"raise AssertionError"}, [])
    trial("archived", {"trial.zip": f.archive("folder/part.png", b"")}, ["SOURCE"])
    trial("unknown-path", {"control.py": b"import io\nimage.save(path)"}, ["VARIABLE_WRITE"])
    trial("quoted", {"<script>.py": b"import subprocess"}, ["LAUNCH"])
    trial("incomplete", {"test.motion.json": b'{"points":[[0]]}'}, ["FORMAT", "SOURCE"])
    trial("read-bytes", {"test.py": b'open("inside.txt","rb").read()'}, [])
    trial(
        "tiny",
        {"file.dat": bytes(41)},
        ["SIZE"],
        limits=(BASE / "limits.toml").read_text().replace("file_bytes = 50000000", "file_bytes = 40"),
    )
    stream = io.StringIO()
    w = csv.writer(stream)
    w.writerow("frame,left_x,left_y,left_z,right_x,right_y,right_z,left_down,right_down,light".split(","))
    for i in range(48):
        w.writerow([i, 0, 0, 0, i * 0.003, 0.3, 0.2, 1, 0, 0.5])
    rr, _ = trial(
        "track",
        {
            "j.motion.csv": stream.getvalue().encode(),
            "sources.json": f.text({"j.motion.csv": f.filemeta()}),
            "pottery.py": (BASE / "pottery.py").read_bytes(),
        },
        [],
    )
    assert rr["new"]["motion"][0]["frames"] == 48
    # Bounding boxes intersect, but the second, smaller cube sits in the hollow.
    obj = f.pot.vessel(0)
    inside = f.pot.cube("inner", (-0.005, -0.005, 0.06), 0.01)
    objfile = {
        "x.mesh.json": f.text(dict(parts=[obj, inside])),
        "sources.json": f.text({"x.mesh.json": f.filemeta()}),
        "pottery.py": (BASE / "pottery.py").read_bytes(),
    }
    rr, _ = trial("void", objfile, [])
    assert not rr["new"]["meshes"][0]["overlaps"]
    _, folder = trial(
        "settings",
        {"plain.py": b"pass"},
        ["PAIR"],
        limits=(BASE / "limits.toml")
        .read_text()
        .replace("require_images = false", "require_images = true"),
    )
    assert not (folder / "sheet.html").exists()
    print("10 independent checks passed")


def compare(examples, out):
    for case, number in [("case31", 0), ("case18", 1), ("case25", 2)]:
        result = out / case
        body = (result / "sheet.html").read_text()
        key = (result / "answer.html").read_text()
        r = json.loads((result / "report.json").read_text())
        assert r["ticket"] in body and r["ticket"] in key
        side = re.search("納品<strong>([AB])", key)[1] == "B"
        raw = re.findall("data:image/png;base64,([a-zA-Z0-9+/=]+)", body)
        assert len(raw) == 2
        for i, name in enumerate([case, "ref" + str(number)]):
            pic = Image.open(io.BytesIO(base64.b64decode(raw[i ^ side])))
            assert pic.tobytes() == Image.open(examples / name / "view.png").convert("RGB").tobytes()
            assert not pic.info
    print("Image order and keys matched in all three examples")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        verify(Path(folder))
    if len(sys.argv) > 1:
        compare(Path(sys.argv[1]), Path(sys.argv[2]))
