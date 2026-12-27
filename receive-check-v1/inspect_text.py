"""Static inspection only. Never import, evaluate or execute received code."""

import ast, io, json, re, zipfile, stat, unicodedata as ud
from pathlib import PurePosixPath as PP


def outside(path):
    val = str(path).replace("\\", "/")
    return (
        val.startswith(("/", "~", "$", "%"))
        or ".." in PP(val).parts
        or bool(re.match(r"^[a-z]:", val, re.I))
    )


def literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
        a, b = literal(node.left), literal(node.right)
        if a is not None and b is not None:
            return a + ("/" if isinstance(node.op, ast.Div) else "") + b
    if isinstance(node, ast.Call) and node.args and getattr(node.func, "id", "") in ("Path", "PurePath"):
        return literal(node.args[0])
    return None


def pycheck(code, report, sec):
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        report("SYNTAX", 0)
        return
    aliases = {}
    paths = {}
    memory = set()
    # A direct local in-memory stream assignment immediately before a save.
    for block in ast.walk(tree):
        body = getattr(block, "body", None)
        if not isinstance(body, list):
            continue
        for prev, stmt in zip(body, body[1:]):
            if not (
                isinstance(prev, ast.Assign)
                and len(prev.targets) == 1
                and isinstance(prev.targets[0], ast.Name)
            ):
                continue
            if not (
                isinstance(prev.value, ast.Call)
                and ast.unparse(prev.value.func) in ("io.BytesIO", "io.StringIO")
            ):
                continue
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                if (
                    call.args
                    and isinstance(call.args[0], ast.Name)
                    and call.args[0].id == prev.targets[0].id
                ):
                    memory.add(call)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                aliases[a.asname or a.name] = (
                    n.module + "." if getattr(n, "module", None) else ""
                ) + a.name
        if isinstance(n, ast.Assign):
            for v in n.targets:
                if isinstance(v, ast.Name):
                    paths[v.id] = literal(n.value)

    def getpath(n):
        return paths.get(n.id) if isinstance(n, ast.Name) else literal(n)

    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        target = ast.unparse(n.func)
        first, sep, tail = target.partition(".")
        qualified = aliases.get(first, first) + sep + tail
        fn = qualified.rsplit(".", 1)[-1]
        if re.search(sec["network"], qualified + "(", re.I):
            report("NETWORK", n.lineno)
        if re.search(sec["launch"], qualified + "(", re.I):
            report("LAUNCH", n.lineno)
        if fn in ("exec", "eval", "compile", "__import__", "b64decode", "fromhex", "loads") and not (
            fn == "loads" and qualified.split(".")[0] in ("json", "tomllib")
        ):
            report("HIDDEN", n.lineno)
        if not re.search(sec["write"], fn):
            continue
        if fn == "save" and n in memory:
            continue
        args = list(n.args)
        method = isinstance(n.func, ast.Attribute) and not qualified.startswith(
            ("os.", "shutil.", "io.", "pathlib.", "tempfile.", "np.", "numpy.", "imageio.")
        )
        if method and fn in (
            "write_text",
            "write_bytes",
            "open",
            "mkdir",
            "touch",
            "rename",
            "unlink",
            "chmod",
            "rmdir",
            "symlink_to",
            "replace",
        ):
            args.insert(0, n.func.value)
        options = {q.arg: q.value for q in n.keywords}
        if fn == "open":
            mode = options.get("mode", args[1] if len(args) > 1 else ast.Constant("r"))
            m = literal(mode)
            if m is not None and not re.search("[wax+]", m):
                continue
        if not args and "file" in options:
            args = [options["file"]]
        if fn in ("copyfile", "copy", "copy2", "symlink"):
            args = args[1:2]
        elif fn in ("rename", "replace"):
            args = args[:2]
        else:
            args = args[:1]
        found = [getpath(a) for a in args]
        if any(p is not None and outside(p) for p in found):
            report("WRITE", n.lineno)
        elif not found or None in found:
            report("VARIABLE_WRITE", n.lineno)


def audit_files(files, report, settings):
    sec = settings["security"]
    cap = settings["limits"]
    budget = cap["archive_bytes"]
    members = 0
    expanded = {}

    def inspect(name, data, depth=0):
        nonlocal budget, members
        low = name.lower()
        ext = PP(low).suffix

        def at(k, line=0):
            report(k, name, str(line) if line else "")

        if (
            re.search(sec["names"], name)
            or outside(name)
            or re.search(sec["hidden"], name)
            or ud.normalize("NFKC", name) != name
            or any(ud.category(c) in ("Cc", "Cs") for c in name)
        ):
            at("NAME")
        if data.startswith((b"\x7fELF", b"MZ", b"\x00asm", b"\xcf\xfa\xed\xfe")):
            at("BINARY")
        if ext in sec["archives"] or (data[:4] == b"PK\x03\x04" and ext != ".npz"):
            if depth >= cap["archive_depth"]:
                at("LIMIT")
                return
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    seen = set()
                    for member in z.infolist():
                        members += 1
                        budget -= member.file_size
                        if (
                            members > cap["archive_members"]
                            or budget < 0
                            or member.file_size > cap["file_bytes"]
                        ):
                            at("LIMIT")
                            return
                        rel = member.filename
                        if (
                            outside(rel)
                            or rel in seen
                            or "\\" in rel
                            or stat.S_ISLNK(member.external_attr >> 16)
                            or member.flag_bits & 1
                        ):
                            at("ARCHIVE")
                            continue
                        seen.add(rel)
                        if not member.is_dir():
                            key = name + "!/" + rel
                            if key in files or key in expanded:
                                at("ARCHIVE")
                                continue
                            payload = z.read(member)
                            expanded[key] = payload
                            inspect(key, payload, depth + 1)
            except Exception:
                at("ARCHIVE")
            return
        code_kind = (
            ext in sec["code_suffixes"] or low.endswith(("makefile", "dockerfile")) or data[:2] == b"#!"
        )
        active = ext in (".html", ".htm", ".svg", ".css")
        if not (
            code_kind
            or active
            or ext in (".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".toml", ".xml")
            or not ext
        ):
            if ext in (".gz", ".tar", ".xz", ".bz2", ".7z", ".rar", ".tgz", ".bin", ".pt", ".pth"):
                at("OPAQUE")
            return
        if len(data) > cap["text_bytes"]:
            at("LIMIT")
            return
        try:
            text = data.decode("utf-8-sig")
        except UnicodeError:
            at("HIDDEN")
            return
        if re.search(sec["hidden"], text):
            at("HIDDEN")
        if not (code_kind or active):
            return
        if re.search("[A-Za-z0-9+/]{" + str(sec["encoded_run"]) + ",}={0,2}", text) or re.search(
            r"(?:\\(?:x..|u....)){4,}", text
        ):
            at("HIDDEN")
        if ext == ".py":
            pycheck(text, at, sec)
        for num, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.lstrip().startswith(("#", "//")):
                continue
            if re.search(sec["network"], line) or (
                active and re.search(r'(?:src|href|action)\s*=\s*["\x27]?(?:https?:)?//', line, re.I)
            ):
                at("NETWORK", num)
            if re.search(sec["launch"], line):
                at("LAUNCH", num)
            if ext != ".py" and re.search(sec["write"], line):
                if re.search(
                    r"""(?:["']|>\s*|\s)(?:\.\.[/\\]|[a-zA-Z]:[/\\]|~[/\\]|/(?![/>])|\$HOME)""", line
                ):
                    at("WRITE", num)
            if ext in (".sh", ".bash", ".cmd", ".ps1", ".bat") and re.match(
                r"^\s*(?:sh|bash|cmd|python[0-9.]*|node|powershell|\.\/\S+)(\s|$)", line
            ):
                at("LAUNCH", num)

    if not files:
        report("EMPTY", "")
    for name, data in files.items():
        inspect(name, data)
    files.update(expanded)


def permissions(files, report, settings):
    sec = settings["security"]
    ledger = {}
    if "sources.json" in files:
        try:
            ledger = json.loads(files["sources.json"])
            if not isinstance(ledger, dict):
                raise ValueError
        except Exception:
            report("SOURCE", "sources.json")
            ledger = {}
    for name, data in files.items():
        if name.endswith("!/sources.json"):
            prefix = name[: -len("sources.json")]
            try:
                for filename, meta in json.loads(data).items():
                    item = dict(meta)
                    if item.get("license") == sec["generated"]:
                        item["source"] = prefix + item["source"]
                    ledger.setdefault(prefix + filename, item)
            except Exception:
                report("SOURCE", name)
    seen = set()

    def verify(key, parent=None):
        if key in seen:
            return
        seen.add(key)
        meta = ledger.get(key, ledger.get(parent, {}))
        if key + ".source.json" in files:
            try:
                meta = json.loads(files[key + ".source.json"])
            except Exception:
                meta = {}
        if not isinstance(meta, dict) or not all(
            isinstance(meta.get(f), str) and meta[f].strip() for f in ("source", "license")
        ):
            report("SOURCE", key)
            return
        if meta["license"] == sec["generated"]:
            if meta["source"] not in files or PP(meta["source"]).suffix not in sec["code_suffixes"]:
                report("GENERATOR", key)
        elif meta["license"] not in sec["allowed"]:
            report("LICENSE", key, meta["license"][:80])

    for name in files:
        if name.lower().endswith(tuple(sec["asset_types"])):
            verify(name)
    return verify, seen
