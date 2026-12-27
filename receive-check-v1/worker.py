"""The sole numerical worker. All analysis is trusted local code, never a submission."""

import sys, os, json, io, struct, base64, traceback, zipfile, ast
import encodings.cp437, encodings.utf_8_sig, encodings.latin_1, encodings.ascii
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
import numpy as np
import numpy.ma, numpy.lib.format
from PIL import Image, PngImagePlugin, JpegImagePlugin
import sandbox, inspect_text, geometry, motion


def analyse(files, initial, settings):
    issues = []
    seen = set()
    cap = settings["limits"]
    issues_max = cap["issues"]

    def report(code, name="", detail=""):
        k = (code, name, detail)
        if k in seen or len(issues) > issues_max:
            return
        if len(issues) == issues_max:
            issues.append(["LIMIT", "…", ""])
            return
        seen.add(k)
        issues.append([str(code), str(name)[:480], str(detail)[:96]])

    for item in initial:
        report(*item)
    # Phase 1. Read-only inspection, including archives. No asset evaluation.
    file_count = len(files)
    total_bytes = sum(map(len, files.values()))
    inspect_text.audit_files(files, report, settings)
    verify, assets = inspect_text.permissions(files, report, settings)
    meshes = []
    clips = []
    try:
        meta = json.loads(files.get("receipt.json", b"{}"))
        if not isinstance(meta, dict):
            raise ValueError
        for key in ("models", "motion"):
            for file in meta.get(key, {}):
                if file not in files:
                    report("MISSING", file)
    except Exception:
        report("FORMAT", "receipt.json")
        meta = {}
    # Phase 2. Read data, not code. No rendering scripts or plugins from the folders.
    for name, data in files.items():
        path = name.lower()
        try:
            if path.endswith((".glb", ".obj", ".mesh.json")):
                meshes.append(
                    geometry.analyse(
                        name, data, meta.get("models", {}).get(name, {}), settings, report, verify
                    )
                )
            elif path.endswith((".motion.json", ".motion.csv", ".npz")) or name in meta.get("motion", []):
                verify(name)
                clips.append(motion.measure(name, data, settings, report))
            elif path.endswith(tuple(settings["security"]["unsupported_geometry"])):
                report("UNSUPPORTED", name)
            elif path.endswith((".motion.npy", ".npy")):
                report("UNSUPPORTED", name)
        except Exception as e:
            if isinstance(e, ModuleNotFoundError):
                report("DEP", name, e.name)
            report("FORMAT", name, type(e).__name__)
    return dict(
        files=file_count,
        bytes=total_bytes,
        findings=issues,
        assets=len(assets),
        meshes=meshes,
        motion=clips,
    )


def compare(pair, cfg, cap):
    name = cfg["image"]
    if not any(name in x for x in pair) and not cfg["require_images"]:
        return "absent", []
    if not all(name in x for x in pair):
        return "missing", []
    meta = cfg["metadata"]
    equal = False
    if any(meta in x for x in pair):
        a, b = (json.loads(x[meta]) for x in pair)
        if not all(k in a and k in b and a[k] and a[k] == b[k] for k in ("camera", "light")):
            return "conditions", []
        equal = True
    if cfg["require_metadata"] and not equal:
        return "metadata", []
    frames = []
    size = None
    for x in pair:
        with Image.open(io.BytesIO(x[name]), formats=("JPEG", "PNG")) as im:
            if im.width * im.height > cap["pixels"] or getattr(im, "n_frames", 1) > 1:
                raise ValueError
            if size and im.size != size:
                return "size", []
            size = im.size
            rgb = im.convert("RGB")
            rgb.info.clear()
            raw = io.BytesIO()
            rgb.save(raw, format="PNG", compress_level=4)
            frames.append(base64.b64encode(raw.getvalue()).decode("ascii"))
    return ("matched" if equal else "unconfirmed"), frames


def header(stream):
    (size,) = struct.unpack(">I", stream.read(4))
    return json.loads(stream.read(size))


def main():
    stream = sys.stdin.buffer
    settings = header(stream)
    Image.init()
    # Load trusted NumPy submodules and codecs before closing access to files.
    np.unique([0, 1], return_inverse=True)
    np.diff(np.r_[True, False])
    np.linalg.det(np.eye(3))
    np.lib.format.read_magic
    sandbox.seal(settings)
    folders = []
    sides = []
    for _ in range(2):
        names, initial = header(stream)
        files = {path: stream.read(size) for path, size in names}
        folders.append(files)
        sides.append(analyse(files, initial, settings))
    fresh, previous = sides
    try:
        status, frames = compare(folders, settings["compare"], settings["limits"])
    except Exception as e:
        status, frames = "invalid", []
    if not frames and status != "absent":
        fresh["findings"].append(["PAIR", settings["compare"]["image"], status])
    result = dict(
        ok=not fresh["findings"], sealed=True, new=fresh, current=previous, pair=status, images=frames
    )
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
