"""Command line. Write a fresh result into an empty directory for each inspection."""

import os, sys, time, argparse, json
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from scan import scan
from report import summary, proof, print_pages


def main():
    t = time.monotonic()
    p = argparse.ArgumentParser(
        description="Compare MP4 words, timings, spoken cues and passage references locally"
    )
    for k in ("video", "scenes", "script", "passages", "output"):
        p.add_argument(k, type=Path)
    p.add_argument("--model", default=os.getenv("VOSK_MODEL"))
    p.add_argument("--pdf", action="store_true")
    q = p.parse_args()
    out = q.output
    out.mkdir(parents=True, exist_ok=True)
    status = out / "results.json"
    if any(out.iterdir()):
        p.error("choose an empty report directory")
    load = lambda k: json.loads(k.read_text(encoding="utf-8-sig"))
    try:
        r = scan(q.video, load(q.scenes), load(q.script), load(q.passages), q.model)
        pages = [("summary", summary(r))]
        for j in range(0, sum("manual" in x["flags"] for x in r["rows"]), 6):
            pages.append(("forms-%02d" % (j // 6 + 1), proof(r, j)))
        for name, body in pages:
            (out / (name + ".html")).write_text(body, encoding="utf8")
        if q.pdf:
            print_pages([(out / (name + ".pdf"), body) for name, body in pages])
        r["total_s"] = round(time.monotonic() - t, 3)
        status.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        print(r["counts"], r["total_s"], "s")
        return 1 if any(row["flags"] for row in r["rows"]) else 0
    except Exception as e:
        status.write_text(
            json.dumps({"status": "読めない", "error": type(e).__name__}, ensure_ascii=False) + "\n",
            encoding="utf8",
        )
        print("読めない", type(e).__name__, str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
