"""Build independent, inert examples. Never run any fixture as a program."""

from pathlib import Path
import io, csv, json, shutil, sys, zipfile, functools
import numpy as np
import pottery as pot
import tomllib

HERE = Path(__file__).resolve().parent
BAD = [
    ("http", "NETWORK"),
    ("browser", "NETWORK"),
    ("outside", "WRITE"),
    ("launch", "LAUNCH"),
    ("indirect", "HIDDEN"),
    ("direction", "HIDDEN"),
    ("double", "NAME"),
    ("executable", "BINARY"),
    ("size", "SIZE"),
    ("zip", "ARCHIVE"),
    ("link", "LINK"),
    ("unlisted", "SOURCE"),
    ("licence", "LICENSE"),
    ("producer", "GENERATOR"),
    ("surface", "LICENSE"),
    ("material", "MATERIAL"),
    ("span", "SPAN"),
    ("up", "FLOAT"),
    ("down", "SINK"),
    ("intersection", "OVERLAP"),
    ("wrongsize", "SCALE"),
    ("heavy", "MASS"),
    ("truncated", "FORMAT"),
    ("hole", "SOLID"),
    ("slide", "SLIP"),
    ("teleport", "JUMP"),
    ("spike", "JUMP"),
    ("pulse", "FLASH"),
    ("pause", "STOP"),
    ("camera", "PAIR"),
]
GOOD = [
    "plain",
    "obj",
    "glb",
    "metric",
    "dark",
    "wave",
    "slow",
    "archive",
    "text",
    "script",
    "local",
    "close",
    "gap",
    "tangent",
    "round",
    "negative",
    "still-foot",
    "brush",
    "sparse",
    "labels",
]


def filemeta():
    return {"source": "pottery.py", "license": "generated"}


def text(data):
    return json.dumps(data, ensure_ascii=False).encode()


def archive(path, payload):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr(path, payload)
    return f.getvalue()


@functools.lru_cache(None)
def image(k, old):
    return pot.picture(k, old)


def make(root, case, k=0, old=False, draw=False, fmt=0):
    root.mkdir(parents=True, exist_ok=False)
    p = pot.vessel(k, old)
    t = pot.track()
    files = {"pottery.py": (HERE / "pottery.py").read_bytes()}
    # Non-executed fragments with undefined arguments and no remote address.
    snippets = {
        "http": ("reader.py", b"from urllib.request import urlopen as call\ncall(endpoint)"),
        "browser": ("screen.js", b"fetch(endpoint)"),
        "outside": (
            "reader.py",
            b'from pathlib import Path\nPath("../outside.bin").write_bytes(payload)',
        ),
        "launch": ("reader.py", b"import subprocess as child\nchild.run(command)"),
        "indirect": ("reader.py", b"eval(expression)"),
        "direction": ("note.md", "test\u202e reversed".encode()),
        "double": ("preview.png.js", b"// fixture"),
        "executable": ("sample.dat", b"\x7fELF" + bytes(12)),
        "script": ("safe.py", b"from math import sqrt\nvalue = sqrt(2)"),
        "text": ("notes.txt", b"This example uses no network."),
        "local": ("read.py", b'with open("mesh.obj","r") as f:\n    lines=f.readlines()\n'),
        "archive": ("docs.zip", archive("intro.txt", b"text")),
        "zip": ("docs.zip", archive("../test.txt", b"text")),
        "labels": ("labels.json", text({"a": "陶器・器の縁", "b": "無地"})),
    }
    if case in snippets:
        name, data = snippets[case]
        files[name] = data
    if case == "size":
        size = tomllib.loads((HERE / "limits.toml").read_text())["limits"]["file_bytes"]
        with (root / "large.dat").open("wb") as f:
            f.truncate(size + 1)
    if case == "link":
        (root / "shortcut").symlink_to("pottery.py")
    if case == "material":
        p["material"] = ""
    if case in ("up", "down", "gap", "negative"):
        amount = dict(up=0.029, down=-0.02, gap=0.009, negative=-0.002)[case]
        p["xyz"] = (np.asarray(p["xyz"]) + [0, 0, amount]).tolist()
    if case == "span":
        p["xyz"] = (np.asarray(p["xyz"]) * 10000).tolist()
    if case == "hole":
        p["faces"] = p["faces"][:-6]
    if case == "slide":
        a = np.asarray(t["points"])
        a[:, 0, 0] += np.arange(len(a)) * 0.00045
        t["points"] = a.tolist()
    if case == "teleport":
        t["points"][14][2][1] = 0.25
    if case == "spike":
        t["points"][28][2][1] = 0.087
    if case == "pulse":
        t["light"][21] = 0.95
    if case == "pause":
        t["points"][30:53] = [t["points"][30]] * 23
    if case == "slow":
        t["fps"] = 15
    if case == "dark":
        t["light"] = [0.18] * len(t["points"])
    if case == "wave":
        for i, f in enumerate(t["points"]):
            f[0][1] = 0.006 * np.sin(i * 0.15)
    if case == "still-foot":
        t["contact"] = [[int(i % 14 < 8), 1] for i in range(len(t["points"]))]
    if case == "sparse":
        t["light"] = np.array(t["light"])[:, None].tolist()
    if case == "brush":
        for i, q in enumerate(t["points"]):
            q[2][1] = 0.011 * np.cos(i)
    model = {"up": "z", "density_kg_m3": (8150 if k == 2 else 1950)}
    parts = [p]
    if case in ("intersection", "close", "tangent"):
        shift = {"intersection": 0.017, "tangent": 0.05, "close": 0.052}[case]
        parts = [pot.cube("a"), pot.cube("b", (shift, 0, 0))]
        fmt = 0
    if case == "wrongsize":
        model["size_m"] = [0.3, 0.1, 0.1]
    if case == "metric":
        model["size_m"] = np.ptp(np.asarray(p["xyz"]), axis=0).tolist()
    if case == "heavy":
        model["density_kg_m3"] = 1e12
    if case == "truncated":
        name = "vessel.glb"
        files[name] = pot.as_glb(p)[:64]
    elif fmt == 1 or case == "obj":
        name = "vessel.obj"
        files[name] = pot.as_obj(p)
    elif fmt == 2 or case == "glb":
        name = "vessel.glb"
        files[name] = pot.as_glb(p)
    else:
        name = "vessel.mesh.json"
        files[name] = text(dict(parts=parts))
    if fmt == 2:
        buf = io.BytesIO()
        np.savez_compressed(buf, **t)
        motion = "walk.npz"
        files[motion] = buf.getvalue()
    else:
        motion = "walk.motion.json"
        files[motion] = text(t)
    files["receipt.json"] = text(dict(models={name: model}, motion=[motion]))
    ledger = {name: filemeta(), motion: filemeta()}
    if case == "unlisted":
        ledger.pop(name)
    if case == "licence":
        ledger[name]["license"] = "CC BY"
    if case == "producer":
        ledger[name]["source"] = "absent.py"
    if case == "surface":
        ledger[name + "#" + p["material"]] = dict(source="test", license="unknown")
    if draw:
        im, meta = pot.picture(k, old, 0.029) if case == "up" else image(k, old)
        if case == "camera":
            meta = dict(meta, camera={"width_m": 0.8})
        files["view.png"] = im
        files["view.json"] = text(meta)
        ledger["view.png"] = filemeta()
    files["sources.json"] = text(ledger)
    for path, data in files.items():
        (root / path).write_bytes(data)


def build(root):
    root.mkdir(parents=True, exist_ok=False)
    for k in range(3):
        make(root / f"ref{k}", "base", k, True, True, fmt=k)
    rows = []
    for i, (case, reason) in enumerate(BAD + [(c, "") for c in GOOD]):
        k = {"up": 1, "slide": 2, "plain": 0}.get(case, i % 3)
        draw = case in ("up", "slide", "plain", "camera", "glb", "obj")
        folder = f"case{i + 1:02}"
        make(root / folder, case, k, draw=draw, fmt=k)
        rows.append((folder, case, reason, "ref" + str(k) if draw else "control"))
    make(root / "control", "base")
    with (root / "cases.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "feature", "expected", "current"])
        w.writerows(rows)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
