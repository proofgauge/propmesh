"""Build a self-contained catalogue. Cards and GLBs are treated only as input data."""

import json, re, sys, unicodedata

LIMIT = 20_000_000
WORLDS = {"bible": "古代", "7c": "7世紀", "medieval": "中世", "modern": "近現代"}
TYPES = {"place": "場所", "prop": "小物", "person": "人物", "act": "動き", "sky": "空"}
HOURS = {"day": "昼 日中", "dusk": "夕方 夕暮れ", "night": "夜 灯の夜"}
MODES = ["day", "dusk", "night", "close"]
PREFIX = '<script type="application/json" id="records">'
SUFFIX = "</script>"
IGNORE = {".git", ".venv", ".catalog-cache", "__pycache__", "node_modules"}


def encode(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def clean(s):
    return re.sub(r"[\s\-_/・]+", "", unicodedata.normalize("NFKC", s).lower())


def strings(o):
    if isinstance(o, str):
        o = [o]
    return [tidy(a) for a in o if tidy(a)] if isinstance(o, list) else []


def score_match(r, query):
    total = 0
    for token in dict.fromkeys(clean(t) for t in query.split()):
        if not token:
            continue
        best = 0
        for w, vs in r["search"].items():
            for v in vs:
                if token == v:
                    best = max(best, int(w) + 2)
                elif token in v:
                    best = max(best, int(w))
                elif len(token) > 2 and len(v) > 1 and v in token:
                    best = max(best, 3)
        if best:
            total += 50 + best
    return total


def ranked(records, query, count):
    rows = [(score_match(r, query), i, r) for i, r in enumerate(records)]
    rows.sort(key=lambda row: (-row[0], row[1]))
    return [(v, r) for v, i, r in rows if v or not query.strip()][:count]


def find(path, q, count, as_json):
    with open(path, "r", encoding="utf8") as f:
        for line in f:
            if line.startswith(PREFIX):
                data = json.loads(line[len(PREFIX) :].split(SUFFIX, 1)[0])
                break
        else:
            raise ValueError("見本帳の検索データなし")
    results = ranked(data["rows"], q, count)
    if as_json:
        print(
            encode(
                [
                    dict(match=v, name=r["key"], ja=r["title"], card=r["path"], call=r["call"])
                    for v, r in results
                ]
            )
        )
    else:
        for v, r in results:
            print(v, r["title"], r["era"], r["place"], r["key"], r["path"], sep="\t")


# Keep a plain query independent of image, mesh and command-builder dependencies.
if (
    __name__ == "__main__"
    and len(sys.argv) >= 4
    and sys.argv[1] == "find"
    and not any(a.startswith("-") and a != "--json" for a in sys.argv[3:])
):
    words = [x for x in sys.argv[3:] if x != "--json"]
    if words:
        find(sys.argv[2], " ".join(words), 10, "--json" in sys.argv[3:])
        raise SystemExit(0)

import argparse, base64, hashlib, importlib.util, io, math, os, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(o):
    return encode(o).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def tidy(s):
    return " ".join(str(s).split())[:240] if isinstance(s, (int, float, str)) else ""


def atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(raw)
        tmp = Path(f.name)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def inside(root, p):
    p = p.resolve()
    if not p.is_relative_to(root):
        raise ValueError("フォルダ外への参照")
    if p.exists() and not p.is_file():
        raise ValueError("ファイルではありません")
    return p


def read_json(p):
    if p.stat().st_size > 512000:
        raise ValueError("札が大きすぎる")

    def reject(x):
        raise ValueError("数値")

    x = json.loads(p.read_text("utf-8-sig"), parse_constant=reject)
    if not isinstance(x, dict):
        raise ValueError("札の形式")
    return x


def sources(root, cache):
    paths = []
    missing = []
    for base, folders, files in os.walk(root):
        d = Path(base)
        folders[:] = sorted(
            f
            for f in folders
            if f not in IGNORE
            and not f.startswith(".")
            and (d / f).resolve() != cache
            and not (d / f).is_symlink()
        )
        cards = sorted(f for f in files if f == "part.json" or f.endswith(".part.json"))
        if cards:
            paths.extend(d / f for f in cards)
        elif (any(f.endswith(".glb") for f in files) and d.name not in ("models", "glb")) or (
            not folders
            and d.parent == root
            and d.name not in ("models", "glb", "data", "preview", "src", "work")
        ):
            missing.append((d, "札なし"))
    return paths, missing


def locate(root, p, card):
    base = tidy(card.get("name"))
    stem = p.name.removesuffix(".part.json") if p.name != "part.json" else p.parent.name
    raw = tidy(card.get("asset") or card.get("glb"))
    if raw:
        return inside(root, p.parent / raw)
    for folder in (p.parent, p.parent.parent / "models", p.parent.parent / "glb"):
        for name in (stem, base, "model" if folder == p.parent else ""):
            if not name or Path(name).name != name:
                continue
            candidate = folder / (name + ".glb")
            if candidate.is_file():
                return inside(root, candidate)
    return None


def summarise(r, rel, problems):
    def field(key):
        return tidy(r.get(key))

    title = field("ja") or field("name")
    name = field("name")
    kind = TYPES.get(field("kind"), field("kind"))
    era = field("era") or WORLDS.get(field("world"), field("world"))
    region = field("region") or field("location") or field("place")
    terms = strings(r.get("words"))
    call = field("call")
    dims = r.get("size_m")
    if not (
        isinstance(dims, list)
        and len(dims) == 3
        and all(type(n) in (int, float) and math.isfinite(n) and n >= 0 for n in dims)
    ):
        dims = []
    times = strings(r.get("hours"))
    limits = strings(r.get("never")) or strings(r.get("weak")) or strings(r.get("limits"))
    points = {}
    for key, ja in [
        ("stand", "立ち位置"),
        ("seat", "座る位置"),
        ("views", "視点"),
        ("grip", "持ち手"),
    ]:
        data = r.get(key)
        if isinstance(data, list) and data:
            points[ja] = len(data)
    extra = r.get("points")
    if isinstance(extra, dict):
        for j, v in extra.items():
            if tidy(j) and isinstance(v, list) and v:
                points[tidy(j)] = len(v)
    elif isinstance(extra, list):
        for pt in extra:
            j = tidy(pt.get("name") if isinstance(pt, dict) else pt) or "指定点"
            points[j] = points.get(j, 0) + 1
    score = r.get("score", extra)
    if type(score) not in (float, int) or not math.isfinite(score):
        score = None
    missing = [
        k
        for k, v in [
            ("名前", name),
            ("種類", kind),
            ("時代", era),
            ("場所", region),
            ("寸法", dims),
            ("呼び方", call),
            ("点", points or score is not None),
            ("弱い所", limits),
        ]
        if not v
    ]
    if missing:
        problems.append("不足 " + "、".join(missing))
    version = field("version") or field("schema_version")
    if (version and not re.match(r"^v?[1-9]", version)) or field("deprecated") == "True":
        problems.append("古い札 " + version)
    order = r.get("order", 100000)
    if type(order) not in (float, int) or not math.isfinite(order):
        order = 100000
    buckets = [
        (12, [title]),
        (10, [era, field("world")]),
        (9, terms),
        (7, [region, kind, field("kind"), name]),
        (6, [*times, *[w for t in times for w in HOURS.get(t, "").split()], *points.keys()]),
    ]
    search = {str(w): list(dict.fromkeys(clean(t) for t in fields if t)) for w, fields in buckets}
    return dict(
        title=title or "名称未記入",
        key=name,
        kind=kind or "未記入",
        era=era or "未記入",
        place=region or "未記入",
        points=points,
        dims=dims,
        limits=limits,
        module=field("module"),
        call=call,
        tags=terms,
        times=times,
        order=order,
        score=score,
        path=rel,
        search=search,
        flags=problems,
    )


def adapter(path):
    if not path:
        import studio

        files = [ROOT / s for s in ("studio.py", "ray.cpp", "work/ray.so")]
        return (
            studio.render,
            digest(b"".join(p.read_bytes() if p.exists() else b"-" for p in files)),
            False,
        )
    spec = importlib.util.spec_from_file_location("local_catalog_adapter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.render, digest(path.read_bytes() + str(getattr(mod, "VERSION", "")).encode()), True


def compress(im, budget):
    from PIL import Image

    if not isinstance(im, Image.Image) or im.width * im.height > 16_000_000:
        raise ValueError("画像形式")
    im = im.convert("RGB")
    for q in (83, 74, 62, 49, 39, 30, 24):
        if q < 62:
            im = im.resize(
                (max(1, int(im.width * 0.85)), max(1, int(im.height * 0.85))),
                Image.Resampling.LANCZOS,
            )
        f = io.BytesIO()
        im.save(f, "WEBP", quality=q, method=3)
        if f.tell() <= budget:
            return f.getvalue()
    raise ValueError("画像容量超過")


def render_one(cache, key, fn, r, asset, quality, budget):
    from PIL import Image

    dest = cache / key
    paths = [dest / (tag + ".webp") for tag in MODES]
    try:
        data = [f.read_bytes() for f in paths]
        if [digest(b) for b in data] == json.loads((dest / "ready.json").read_text()):
            return data, False
    except (OSError, ValueError):
        pass
    images = list(fn(r, asset, quality))
    if len(images) != 4:
        raise ValueError("4枚必要")
    data = [compress(im, budget) for im in images]
    for p, b in zip(paths, data):
        with Image.open(io.BytesIO(b)) as im:
            im.load()
        atomic(p, b)
    atomic(dest / "ready.json", encode([digest(b) for b in data]).encode())
    return data, True


def compact(cache, data):
    # A separate encoding cache keeps the GLB render independent of book layout.
    from PIL import Image

    target = 2300
    if len(data) <= target:
        return data
    path = cache / "compact" / str(target) / (digest(data) + ".webp")
    try:
        prev = path.read_bytes()
        with Image.open(io.BytesIO(prev)) as im:
            im.load()
        if len(prev) <= target:
            return prev
    except (OSError, ValueError):
        pass
    with Image.open(io.BytesIO(data)) as im:
        im.thumbnail((288, 180), Image.Resampling.LANCZOS)
        out = compress(im, target)
    atomic(path, out)
    return out


def build(root, out, cache, renderer=None, quality="standard", quiet=False):
    root = root.resolve()
    cache = cache.resolve()
    if not root.is_dir():
        raise ValueError("入口のフォルダがありません")
    fn, version, external = adapter(renderer)
    paths, missing = sources(root, cache)
    warnings = {p.relative_to(root).as_posix(): [msg] for p, msg in missing}
    rows = []
    assets = []
    seen = {}
    rendered = 0
    reused = 0
    budget = 10700
    for p in paths:
        rel = p.relative_to(root).as_posix()
        problems = []
        warnings[rel] = problems
        try:
            r = read_json(inside(root, p))
        except Exception:
            problems.append("札を読めません")
            continue
        row = summarise(r, rel, problems)
        row["images"] = None
        rows.append(row)
        keys = []
        if row["key"]:
            keys.append("name:" + clean(row["key"]))
        if row["call"] and row["module"]:
            keys.append("call:" + row["module"] + "|" + row["call"])
        try:
            asset = locate(root, p, r)
            deps = [inside(root, p.parent / n) for n in strings(r.get("depends"))]
            if asset:
                deps.append(asset)
            if not asset and not external:
                raise ValueError("GLBなし")
            if any(d.stat().st_mtime > p.stat().st_mtime + 1 for d in deps):
                problems.append("古い札 部品のほうが新しい")
            contents = [digest(d.read_bytes()) for d in deps]
            if asset:
                keys.append("mesh:" + contents[-1])
            if external and not asset and not deps:
                contents.append(rel)
            key = digest(encode([version, quality, budget, r, contents]).encode())
            images, fresh = render_one(cache, key, fn, r, asset, quality, budget)
            rendered += fresh
            reused += not fresh
            row["images"] = len(assets)
            if quality == "small" or len(paths) > 300:
                images = [compact(cache, b) for b in images]
            assets.append([base64.b64encode(data).decode("ascii") for data in images])
        except Exception as ex:
            why = "入力または描画の失敗"
            if isinstance(ex, FileNotFoundError):
                why = "指定ファイルなし"
            elif isinstance(ex, ValueError) and not external:
                why = tidy(str(ex)).split("/")[-1][:50]
            problems.append("絵なし " + why)
        for key in keys:
            if key not in seen:
                seen[key] = rel
                continue
            first = seen[key]
            if not any(x.startswith("重複") for x in problems):
                problems.append("重複 " + first)
            if not any(x.startswith("重複") for x in warnings[first]):
                warnings[first].append("重複 " + rel)
        if not quiet and len(rows) % 50 == 0:
            print(len(rows), "件を処理", file=sys.stderr, flush=True)
    rows.sort(key=lambda r: (r["order"], r["path"]))
    warnings = {k: list(dict.fromkeys(v)) for k, v in warnings.items() if v}
    if not paths and not warnings:
        warnings["."] = ["札なし"]
    if not quiet:
        for rel, w in warnings.items():
            print(tidy(rel), " ／ ".join(map(tidy, w)), sep="　", file=sys.stderr)
    data = dict(rows=rows, issues=warnings)
    template = (ROOT / "page.html").read_text("utf8")
    a, b = template.split("<!--MEDIA-->")
    box = PREFIX + safe(data) + SUFFIX
    content = (
        a.replace("<!--RECORDS-->", box)
        + '<script type="application/json" id="media">'
        + safe(assets)
        + SUFFIX
        + b
    )
    raw = content.encode()
    if len(raw) > LIMIT:
        raise ValueError("20 MB 超過。札の説明を短くするか、複数冊に分けてください")
    atomic(out, raw)
    return dict(
        parts=len(rows),
        drawn=rendered,
        cache_hits=reused,
        missing=len(rows) - len(assets),
        warnings=len(warnings),
        bytes=len(raw),
    )


def cli():
    parser = argparse.ArgumentParser(description="部品の見本帳")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("root", type=Path)
    b.add_argument("-o", "--output", type=Path, default=Path("catalog.html"))
    b.add_argument("--cache", type=Path, default=Path(".catalog-cache"))
    b.add_argument("--renderer", type=Path, help="利用者が指定するローカルの描画アダプター")
    b.add_argument("--quality", choices=("standard", "small", "test"), default="standard")
    f = sub.add_parser("find")
    f.add_argument("html", type=Path)
    f.add_argument("words", nargs="+")
    f.add_argument("-n", type=int, default=10)
    f.add_argument("--json", action="store_true")
    x = parser.parse_args()
    if x.command == "find":
        find(x.html, " ".join(x.words), max(1, x.n), x.json)
    else:
        print(encode(build(x.root, x.output, x.cache, x.renderer, x.quality)))


if __name__ == "__main__":
    cli()
