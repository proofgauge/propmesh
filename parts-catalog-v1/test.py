"""Round-trip the supplied parts. Verify selective rendering and graceful diagnostics."""

from pathlib import Path
from contextlib import redirect_stderr
from tempfile import TemporaryDirectory
import ast, io, json, shutil, time, csv, os
import numpy as np
from PIL import Image
from catalog import ROOT, build, read_json, PREFIX, SUFFIX, digest
from samples import load, ground


def records(path):
    return json.loads(path.read_text().split(PREFIX, 1)[1].split(SUFFIX, 1)[0])


def first_hit(eye, d, p, f):
    a, b, c = p[f].transpose(1, 0, 2)
    u = b - a
    v = c - a
    h = np.cross(d, v)
    r = eye - a
    z = np.cross(r, u)
    det = (u * h).sum(1)
    good = abs(det) > 1e-10
    denom = np.where(good, det, 1)
    i = (r * h).sum(1) / denom
    j = (z * d).sum(1) / denom
    t = (v * z).sum(1) / denom
    valid = good & (t > 0.00001) & (i >= 0) & (j >= 0) & (i + j <= 1)
    return np.min(t[valid], initial=np.inf)


def cards():
    rows = []
    for path in sorted((ROOT / "examples").glob("*/*part.json")):
        d = read_json(path)
        node = ast.parse(d["call"], mode="eval").body
        assert d["module"] == "samples.py" and node.func.id == "load"
        assert ast.literal_eval(node.args[0]) == d["name"] == path.parent.name
        v, f = load(ast.literal_eval(node.args[0]))
        p = v[:, :3].astype(float)
        dims = np.ptp(p, axis=0)
        assert abs(p[:, 2].min()) < 0.00001
        error = abs(dims - d["size_m"]).max()
        assert error < 0.00001 and f.min() >= 0 and f.max() < len(v)
        # Foot pairs of a 1.70 m figure. Z is the support level for each sole.
        foot = []
        for key in ("stand", "seat"):
            for pt in d.get(key, []):
                x, y = pt[:2]
                if key == "seat":
                    x0, y0, z, yaw = pt
                    assert 0.37 <= z <= 0.55
                    hit = first_hit(np.array([x0, y0, z + 0.13]), np.array([0, 0, -1]), p, f)
                    assert abs(hit - 0.13) < 0.01
                    y -= 0.42
                else:
                    yaw = pt[-1]
                    assert max(abs(x) - dims[0] / 2, abs(y) - dims[1] / 2) > 0.295
                a = np.deg2rad(yaw)
                for s in [-1, 1]:
                    leg = np.array([x + 0.088 * s * np.cos(a), y + 0.088 * s * np.sin(a), 0.0])
                    head = leg + [0, 0, 1.7 if key == "stand" else 1.283]
                    err = abs(ground(*leg[:2]) - leg[2])
                    assert err <= 0.01 and head[2] > 1.1
                    assert first_hit(leg + [0, 0, 0.001], np.array([0.0, 0.0, 1.0]), p, f) > 0.405
                    foot.append(err)
        view = d["views"][0]
        eye = np.array(view["eye"])
        front = np.array(view["look"]) - eye
        front /= np.linalg.norm(front)
        right = np.cross(front, [0, 0, 1])
        right /= np.linalg.norm(right)
        up = np.cross(right, front)
        z = (p - eye) @ front
        assert z.min() > 0.01
        frame = (view["lens"] / 36) * np.vstack(
            [abs((p - eye) @ right) / z, abs((p - eye) @ up) / z]
        )
        assert frame[0].max() < 0.45 and frame[1].max() < 0.28
        hits = sum(
            np.isfinite(first_hit(eye, front + 36 / view["lens"] * (right * x + up * y), p, f))
            for x in [-0.28, -0.14, 0, 0.14, 0.28]
            for y in [-0.146, 0, 0.146]
        )
        assert hits, d["name"]
        rows.append(
            [
                d["name"],
                len(p),
                len(f),
                round(error * 1000, 6),
                len(foot),
                max(foot, default=""),
                hits,
            ]
        )
    assert len(rows) == 30
    with (ROOT / "cards.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            "key vertices triangles max_size_error_mm feet foot_error_m visible_rays".split()
        )
        writer.writerows(rows)
    print("30 cards passed")


def incremental(base):
    src = base / "input"
    for name in ["jar", "desk", "portal", "tent"]:
        shutil.copytree(ROOT / "examples" / name, src / name)
    out = base / "index.html"
    cache = base / "cache"

    def run():
        return build(src, out, cache, quality="test")

    a = run()
    files = {p: p.stat().st_mtime_ns for p in cache.rglob("*.webp")}
    assert a["drawn"] == 4 and len(files) == 16
    b = run()
    assert b["drawn"] == 0 and b["cache_hits"] == 4
    desk = src / "desk" / "part.json"
    r = read_json(desk)
    r["backdrop"] = "394841"
    desk.write_text(json.dumps(r))
    c = run()
    assert c["drawn"] == 1 and c["cache_hits"] == 3
    assert all(p.stat().st_mtime_ns == stamp for p, stamp in files.items())
    assert len(list(cache.rglob("*.webp"))) == 20
    shutil.copyfile(src / "desk" / "model.glb", src / "tent" / "model.glb")
    d = build(src, out, cache, quality="test", quiet=True)
    assert d["drawn"] == 1 and d["cache_hits"] == 3
    # Damage one image in each entry. All affected entries must be recovered.
    for group in cache.iterdir():
        if (group / "day.webp").is_file():
            (group / "day.webp").write_bytes(b"broken")
    assert build(src, out, cache, quality="test", quiet=True)["drawn"] == 4
    assert build(src, out, cache, quality="test", quiet=True)["drawn"] == 0
    print("changes", a["drawn"], b["drawn"], c["drawn"], d["drawn"])


def diagnostics(base):
    inputs = base / "fixtures"
    inputs.mkdir()
    for d in (
        "duplicate-a",
        "duplicate-b",
        "missing",
        "bad",
        "empty",
        "old",
        "edited",
        "escape",
        "broken",
    ):
        (inputs / d).mkdir()
    for d in ("duplicate-a", "duplicate-b", "old", "edited"):
        shutil.copyfile(ROOT / "examples" / "desk" / "model.glb", inputs / d / "model.glb")
        r = read_json(ROOT / "examples" / "desk" / "part.json")
        if d == "old":
            r["version"] = 0
        if d == "duplicate-a":
            r["ja"] = "</script><script>console.log(1)</script>"
        file = inputs / d / "part.json"
        file.write_text(json.dumps(r))
        if d == "edited":
            os.utime(file, (1, 1))
    (inputs / "bad" / "part.json").write_text("[")
    (inputs / "missing" / "part.json").write_text("{}")
    (inputs / "escape" / "part.json").write_text('{"asset":"../../outside.glb"}')
    (inputs / "broken" / "part.json").write_text('{"name":"broken"}')
    (inputs / "broken" / "broken.glb").write_bytes(b"invalid")
    output = base / "check.html"
    capture = io.StringIO()
    with redirect_stderr(capture):
        a = build(inputs, output, base / "cached", quality="test")
    report = records(output)["issues"]
    assert "console.log(1)</script>" not in output.read_text()
    assert len(report) == len(capture.getvalue().splitlines()) == 9
    assert a["parts"] == 7 and a["missing"] == 3
    for what, word in [
        ("missing", "不足"),
        ("missing", "絵なし"),
        ("bad", "読めません"),
        ("old", "古い札"),
        ("edited", "古い札"),
        ("duplicate-a", "重複"),
        ("escape", "絵なし"),
        ("broken", "絵なし"),
    ]:
        assert word in str(report[what + "/part.json"])
    assert report["empty"] == ["札なし"]
    print("9 one-line warnings passed")


def replacement(base):
    src = base / "strips"
    src.mkdir()
    p = Image.new("RGB", (320, 50))
    for i in range(4):
        p.paste((40 * i, 34 * i, 62 * i), (i * 80, 0, (i + 1) * 80, 50))
    p.save(src / "image.png")
    d = read_json(ROOT / "examples" / "desk" / "part.json")
    d.update(asset="image.png", score=4)
    (src / "part.json").write_text(json.dumps(d))
    output = base / "strip.html"
    result = build(src, output, base / "cache", ROOT / "strip.py")
    assert result["drawn"] == 1 and not result["warnings"]
    assert records(output)["rows"][0]["score"] == 4
    print("strip renderer passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cards()
    with TemporaryDirectory() as tmp:
        for fn in (incremental, diagnostics, replacement):
            fn(Path(tmp))
