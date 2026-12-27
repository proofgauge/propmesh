"""Time bins for editors. No identifiers, filenames, cue text or copied frames."""

from pathlib import Path
import argparse, csv, json, time
import numpy as np
from analysis import evaluate
from chart import draw


def rows(report, data, flashes, c, opening):
    duration = report["intro_s" if opening else "duration_s"]
    step = c["intro_step_s" if opening else "line_s"]
    starts = np.arange(0, duration, step)
    ends = np.minimum(starts + step, duration)
    ts, pairs, area = flashes
    bins = np.searchsorted(data["t"], np.r_[starts, duration])
    native = np.searchsorted(ts, np.r_[starts, duration])
    counts = {
        field: np.zeros(len(starts), int)
        for field in ["place", "people", "objects", "labels", "mentions", "missing"]
    }
    for group in ["new", "cues"]:
        for row in report[group]:
            at = row.get("time", row.get("start"))
            i = int(at / step)
            if i >= len(starts) or at >= duration:
                continue
            if group == "new":
                counts[row["kind"]][i] += row["count"]
            else:
                for field in ["mentions", "missing"]:
                    counts[field][i] += row[field]
    ranks = np.zeros(len(starts))
    for finding in report["alerts"]:
        mask = (starts < finding["end"]) & (ends > finding["start"])
        ranks[mask] = np.maximum(ranks[mask], finding["score"])
    same = np.zeros(len(starts))
    for layout in report["layout"]:
        mask = (starts >= layout["start"]) & (starts < layout["end"])
        same[mask] = np.minimum(ends[mask], layout["end"]) - layout["start"]
    table = []
    for i, (start, end) in enumerate(zip(starts, ends, strict=True)):
        a, b = bins[i : i + 2]
        view = slice(a, b) if b > a else slice(max(0, a - 1), a)
        fx, fy = native[i : i + 2]

        def avg(k):
            return float(np.mean(data[k][view]))

        def high(k):
            return float(np.max(data[k][view]))

        active = data["actor"][view]
        active = active[active >= 0]
        r = dict(
            start=start,
            end=end,
            coverage=int(b - a),
            still_pct=100 * avg("quiet"),
            still_over_pct=100 * avg("aged"),
            median_still_s=high("median"),
            longest_still_s=high("oldest"),
            person_moving_pct=None if not len(active) else 100 * float(np.mean(active)),
            core_moving_pct=(
                None
                if not len(active)
                else 100 * float(np.mean(data["core"][view][data["core"][view] >= 0]))
            ),
            light_only=int(high("lighting")),
            brightness_pct=100 * avg("level") / 255,
            brightness_delta=high("change"),
            layout_s=same[i],
            **{k: int(v[i]) for k, v in counts.items()},
            audio_dbfs=avg("volumes") if report["audio"] else None,
            band_distance=high("delta") if report["audio"] else None,
            bed_change=int(high("bands")),
            units_s=high("speed"),
            speed_shift=int(high("switch")),
            flash_pairs=int(pairs[fx:fy].max(initial=0)),
            flash_pct=100 * float(area[fx:fy].max(initial=0)),
            priority=ranks[i],
        )
        table.append(
            {
                k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v
                for k, v in r.items()
            }
        )
    return table


def write_table(dest, table):
    with open(dest, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)


def run(source, scene, cues, out, settings=None, font=None):
    t = time.perf_counter()
    r, data, flashes, c = evaluate(source, scene, cues, settings)
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    for flag, file in [(False, "timeline.csv"), (True, "opening.csv")]:
        write_table(out / file, rows(r, data, flashes, c, flag))
    draw(out / "timeline.png", r, data, flashes, c, font)
    r["settings"] = c
    r["elapsed_s"] = round(time.perf_counter() - t, 4)
    (out / "report.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return r


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ["source", "scene", "cues", "out"]:
        p.add_argument(k)
    p.add_argument("--settings")
    p.add_argument("--font")
    r = run(**vars(p.parse_args()))
    print("review", r["review"], "frames", r["frames"], "seconds", r["elapsed_s"])
    for i in r["top"]:
        print(i["score"], i["start"], i["end"], i["reason"], i["action"])
