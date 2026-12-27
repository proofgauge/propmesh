"""Trusted local reader. No imports from, links into, or writes inside either input."""

import argparse, json, os, stat, sys, struct, subprocess, time, tomllib, secrets, math, io
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import pages


def packet(root, cap):
    entries = []
    bad = []
    total = 0
    count = 0
    packets = io.BytesIO()

    def fault(code, name):
        bad.append([code, name, ""])

    def failed(err):
        raise err

    for folder, dirs, names, fd in os.fwalk(root, follow_symlinks=False, onerror=failed):
        path = Path(folder).relative_to(root)
        dirs.sort()
        for name in sorted(dirs + names):
            count += 1
            rel = (path / name).as_posix()
            if count > cap["files"] or len(path.parts) > cap["path_depth"]:
                fault("LIMIT", rel)
                return entries, bad, packets.getvalue()
            meta = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(meta.st_mode):
                if name == ".git" and path == Path("."):
                    dirs.remove(name)
                continue
            if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
                fault("LINK", rel)
                continue
            if meta.st_size > cap["file_bytes"] or total + meta.st_size > cap["folder_bytes"]:
                fault("SIZE", rel)
                continue
            f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            with os.fdopen(f, "rb") as src:
                after = os.fstat(f)
                if (
                    not os.path.samestat(after, meta)
                    or after.st_nlink != 1
                    or not stat.S_ISREG(after.st_mode)
                ):
                    fault("LINK", rel)
                    continue
                data = src.read(meta.st_size + 1)
                if len(data) != meta.st_size:
                    fault("CHANGE", rel)
                    continue
            entries.append([rel, len(data)])
            total += len(data)
            packets.write(data)
    return entries, bad, packets.getvalue()


def trusted(path):
    if path.is_symlink() or not path.is_dir():
        raise ValueError("use real directories")
    return path.resolve(strict=True)


def check(args):
    start = time.monotonic()
    settings = tomllib.loads(args.config.read_text())
    if args.image:
        settings["compare"]["image"] = args.image
    cap = settings["limits"]
    paths = [trusted(args.new), trusted(args.current)]
    out = args.out.resolve()
    if any(out.is_relative_to(p) for p in paths):
        raise ValueError("output inside input")
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    token = secrets.token_hex(4).upper()
    try:
        stream = io.BytesIO()
        for folder in paths:
            entries, bad, data = packet(folder, cap)
            header = json.dumps([entries, bad]).encode()
            stream.write(struct.pack(">I", len(header)))
            stream.write(header)
            stream.write(data)
        header = json.dumps(settings).encode()
        raw = struct.pack(">I", len(header)) + header + stream.getvalue()
        deadline = cap["seconds"] - (time.monotonic() - start)
        proc = subprocess.run(
            [sys.executable, "-IB", str(ROOT / "worker.py")],
            cwd=ROOT,
            env={
                "OPENBLAS_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "LC_ALL": "C.UTF-8",
                "MKL_NUM_THREADS": "1",
            },
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=max(0.01, deadline),
            close_fds=True,
        )
        if proc.returncode:
            if args.debug:
                print(proc.stderr.decode(errors="replace")[-1500:], file=sys.stderr)
            raise RuntimeError("worker exited")
        result = json.loads(proc.stdout)
    except Exception as e:
        result = {"ok": False, "sealed": False, "fatal": type(e).__name__}
    seconds = time.monotonic() - start
    result.update(seconds=round(seconds, 4), ticket=token)
    if seconds >= cap["seconds"]:
        result.update(ok=False, fatal="timeout")
    pages.output(out, result, secrets.randbelow(2))
    print(
        json.dumps(
            {"status": "pass" if result["ok"] else "stop", "seconds": result["seconds"], "ticket": token}
        )
    )
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("new", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "limits.toml")
    parser.add_argument("--image", help="relative path in each input")
    parser.add_argument("--debug", action="store_true")
    sys.exit(check(parser.parse_args()))
