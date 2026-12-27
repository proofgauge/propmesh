"""Reproduce all measurements. Generate the key and MP4 with examples.py first."""

import os, sys, time, csv, json, zipfile, subprocess, resource, tempfile, platform
from pathlib import Path
from collections import Counter

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from scan import check, STATUS
from report import summary, proof, print_pages

work = Path("work")
out = Path("results")


def dump(name, header, rows):
    with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([header.split(), *rows])


def demo():
    out.mkdir(exist_ok=True)
    a = []
    all_rows = []
    logs = []
    scores = []
    docs = []
    for k in ["clean1", "clean2", "clean3", "faults", "letters"]:
        r = check(work / k, os.getenv("VOSK_MODEL"))
        logs.append([k, r["seconds"], r["frames"], r["scan_s"], *r["counts"].values()])
        rows = r["rows"]
        (work / (k + ".json")).write_text(json.dumps(r, ensure_ascii=False))
        print(logs[-1], flush=True)
        for q in rows:
            logsrow = [
                k,
                q["id"],
                q["start"],
                q["expected"],
                q["read"],
                q["status"],
                " ".join(q["flags"]),
                q.get("shown"),
                q.get("needed"),
                q.get("phone_px"),
                (q.get("voice") or {}).get("text", ""),
            ]
            all_rows.append(logsrow)
        if k.startswith("clean"):
            for q in rows:
                a.append(dict(q, id=chr(64 + int(k[-1])) + q["id"]))
        if k == "faults":
            answers = json.loads((work / "faults-key.json").read_text())
            by_id = {q["id"]: q for q in rows}
            for i, cause in answers.items():
                q = by_id[i]
                scores.append(
                    [
                        i,
                        cause,
                        " ".join(q["flags"]),
                        q["status"],
                        int(cause in q["flags"] and q["status"] != STATUS[0]),
                    ]
                )
            assert len(scores) == 40 and sum(z[-1] for z in scores) > 37
            assert by_id["36"]["status"] == by_id["37"]["status"] == STATUS[2]
            assert any(q["start"] == 158.5 and q["diff"] for q in by_id["40"]["variants"])
            bad = summary(r, "02", "誤りを入れた映像の照合")
        if k == "letters":
            assert len(rows) == r["counts"]["見る所"] == 6 and all(q["crop"] for q in rows)
            glyphs = proof(r)
    dump("trial", "video seconds frames scan_s match different unreadable review", logs)
    dump(
        "cases",
        "video id at expected observed status reasons shown_s need_s height_at_360 voiced",
        all_rows,
    )
    dump("detection", "id inserted found status detected", scores)
    total = Counter(q["status"] for q in a)
    false = sum(total[k] for k in STATUS[1:])
    assert false <= 3 and len(a) >= 30
    print("false alarms", false, flush=True)
    clean = summary(
        dict(rows=a, counts=total),
        "01",
        "正しい映像での照合",
        "3本・30項目　／　A　英語と年号　　B　書体と日本語　　C　音声と短縮",
    )
    docs = [
        (work / n, body)
        for n, body in zip(["01-clean.pdf", "02-findings.pdf", "03-letters.pdf"], [clean, bad, glyphs])
    ]
    print_pages(docs)
    p = Path("preview/words.zip")
    p.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for f, _ in docs:
            z.write(f, f.name)
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None and len(z.namelist()) == 3
    print(p.stat().st_size)
    assert p.stat().st_size <= 25000000


def measured():
    out.mkdir(exist_ok=True)
    inputs = work / "long"
    folder = Path(tempfile.mkdtemp(dir=work))
    t = time.monotonic()
    before = sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])
    proc = subprocess.run(
        [
            sys.executable,
            "audit.py",
            *[str(inputs / v) for v in ["test.mp4", "scenes.json", "script.json", "passages.json"]],
            str(folder),
            "--pdf",
        ]
    )
    elapsed = round(time.monotonic() - t, 3)
    cpu = round(sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2]) - before, 3)
    assert proc.returncode in (0, 1)
    r = json.loads((folder / "results.json").read_text())
    total = sum(1 for q in r["rows"] if q.get("voice") and q["voice"]["text"])
    line = [
        r["seconds"],
        r["frames"],
        *r["size"],
        len(r["rows"]),
        total,
        *r["counts"].values(),
        r["scan_s"],
        elapsed,
        cpu,
    ]
    dump(
        "speed",
        "seconds frames width height rows voiced match different unreadable review scan_s cli_wall_s process_cpu_s",
        [line],
    )
    print(line, flush=True)
    assert total == 120 and r["seconds"] == 1200 and r["frames"] == 28800 and elapsed <= 300
    assert (folder / "summary.pdf").is_file()


if __name__ == "__main__":
    if "--time" in sys.argv:
        measured()
    else:
        demo()
