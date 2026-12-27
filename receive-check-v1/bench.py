from pathlib import Path
import sys, subprocess, csv, time, json

ROOT = Path(__file__).resolve().parent


def run(examples, out):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for item in csv.DictReader((examples / "cases.csv").open()):
        tag, feature, want, ref = item.values()
        dest = out / tag
        start = time.monotonic()
        proc = subprocess.run(
            [
                sys.executable,
                "-IB",
                str(ROOT / "receive.py"),
                str(examples / tag),
                str(examples / ref),
                "--out",
                str(dest),
            ],
            capture_output=True,
            timeout=300,
        )
        wall = time.monotonic() - start
        if not (dest / "report.json").exists():
            raise RuntimeError(proc.stderr)
        r = json.loads((dest / "report.json").read_text())
        hits = sorted(set(a[0] for a in r.get("new", {}).get("findings", [])))
        errors = r.get("current", {}).get("findings", [])
        valid = (
            r.get("sealed")
            and not errors
            and wall < 300
            and (
                (want in hits and proc.returncode == 2 and not r["ok"])
                if want
                else (not hits and proc.returncode == 0 and r["ok"])
            )
        )
        rows.append(
            [
                tag,
                feature,
                want or "PASS",
                "+".join(hits) or ("PASS" if r["ok"] else "ERROR"),
                int(bool(valid)),
                round(wall, 4),
            ]
        )
        if not valid:
            print(tag, feature, want, hits, errors[:3], r.get("fatal"), flush=True)
    with (ROOT / "results.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "feature", "expected", "found", "matched", "wall_s"])
        w.writerows(rows)
    print(
        "matched",
        sum(r[4] for r in rows[:30]),
        sum(r[4] for r in rows[30:]),
        "max",
        max(r[5] for r in rows),
    )
    if len(rows) != 50 or not all(r[4] for r in rows):
        sys.exit(1)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
