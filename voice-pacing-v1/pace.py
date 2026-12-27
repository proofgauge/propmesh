"""Repace a table of single-voice, single-sentence recordings, locally."""

import argparse
import csv
import json
import re
from pathlib import Path
from time import perf_counter

import numpy as np
from sound import breathe, loudness, normalize, prepare, read, save, stretch

QUOTES = ("quote", "scripture")
PAUSES = {
    "line": 325,
    "paragraph": 680,
    "question": 770,
    "quote_in": 585,
    "quote_out": 795,
    "scripture_in": 715,
    "scripture_out": 870,
    "turn": 470,
    "ask": 416,
    "hold": 825,
    "end": 390,
}
AIMS = [
    ("slow", "余韻|沈黙|祈り|重み|linger|solemn|pause", -0.044),
    ("fast", "急|緊張|加速|urgent|quick|hurry", 0.041),
    ("opening", "静|導入|quiet|soft|intro", -0.02),
    ("turn", "転換|発見|意外|転調|turn|reveal", -0.015),
    ("detail", "説明|手順|理由|explain|action|detail", 0.021),
    ("finish", "結び|結論|closing|conclude", -0.033),
]
STEPS = (0, -0.015, 0.018, -0.024, 0.027, -0.037, 0.04, -0.057, 0.058, 0.074, -0.084, 0.097)
OFFSETS = (0, 54, -62, 108, -113, 166, -175, 224)


def read_table(table):
    table = Path(table)
    with table.open(encoding="utf-8-sig", newline="") as fp:
        entries = json.load(fp) if table.suffix.lower() == ".json" else list(csv.DictReader(fp))
    if not isinstance(entries, list) or not entries:
        raise ValueError("expected one or more rows")
    rows = []
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            raise ValueError(f"row {i} is not an object")
        text = str(entry.get("text", "")).strip()
        if not text or not entry.get("wav"):
            raise ValueError(f"row {i}: text and wav required")
        kind = entry.get("kind") or "line"
        if kind not in ("line", "question", *QUOTES):
            raise ValueError(f"row {i}: unsupported kind {kind}")
        if kind == "line" and re.search(r'[?？][」”’"』）) ]*$', text):
            kind = "question"
        words = entry.get("important") or []
        if isinstance(words, str):
            words = [w.strip() for w in re.split("[|,、]", words) if w.strip()]
        if not isinstance(words, list) or any(not isinstance(w, str) for w in words):
            raise ValueError("important must be a list or string")
        aim = str(entry.get("aim", ""))
        mode, change = next(
            ((key, d) for key, pattern, d in AIMS if re.search(pattern, aim, re.I)),
            ("neutral", 0.0),
        )
        rows.append(
            dict(
                text=text,
                aim=aim,
                kind=kind,
                words=words,
                mode=mode,
                change=change,
                paragraph=str(entry.get("paragraph", 1)),
                file=table.parent / entry["wav"],
            )
        )
    return rows


def choose(goal, prev, try_offsets, minimum, maximum, separation):
    # First avoid a perceptual repeat, then minimise deviation from expressive intent.
    choices = [min(max(goal + d, minimum), maximum) for d in try_offsets]

    def loss(v):
        return abs(v - goal) + sum(
            max(0, separation - abs(v - last)) * cost
            for last, cost in zip(reversed(prev), [6.0, 1.1], strict=False)
        )

    return min(choices, key=loss)


def intent(row, following):
    words = [w for w in row["words"] if w and w.casefold() in row["text"].casefold()]
    speed = 1 + row["change"] - 0.013 * min(len(words), 2)
    kind = row["kind"]
    if kind in QUOTES:
        speed -= 0.041 if kind == "scripture" else 0.034
    if kind == "question":
        speed -= 0.022
    if following is None:
        return speed, PAUSES["end"], ["end"]
    rules = ["line"]
    if row["paragraph"] != following["paragraph"]:
        rules.append("paragraph")
    if kind == "question":
        rules.append("question")
    if kind in QUOTES and kind != following["kind"]:
        rules.append(kind + "_out")
    if following["kind"] in QUOTES and following["kind"] != kind:
        rules.append(following["kind"] + "_in")
    if following["mode"] == "turn":
        rules.append("turn")
    if following["kind"] == "question" and kind == "line" and rules == ["line"]:
        rules.append("ask")
    if row["mode"] == "slow" or re.search(r"^(wait|pause|待って|待つ)\b", row["text"], re.I):
        rules.append("hold")
    if rules == ["line"] and row["mode"] == "fast":
        return speed, 231, ["quick"]
    gap = max(PAUSES[r] for r in rules)
    if len(rules) > 2:
        gap += 44
    if words and row["mode"] != "fast":
        gap += 34
    return speed, gap, rules


def plan(rows):
    speeds = []
    gaps = []
    result = []
    for row, nxt in zip(rows, [*rows[1:], None], strict=True):
        target, pause, why = intent(row, nxt)
        rate = choose(target, speeds[-2:], STEPS, 0.924, 1.056, 0.012)
        gap = choose(pause, gaps[-2:], OFFSETS, 185, 1100, 46) if nxt else pause
        speeds.append(rate)
        gaps.append(gap)
        result.append((round(rate, 4), gap, "+".join(why), round(target, 4), pause))
    return result


def run(table, output, *, target=-16.0, breath=False):
    started = perf_counter()
    rows = read_table(table)
    path = Path(output)
    for row in rows:
        if row["file"].resolve() in (
            (path / "after.wav").resolve(),
            (path / "before.wav").resolve(),
        ):
            raise ValueError("output would overwrite source audio")
    path.mkdir(exist_ok=True, parents=True)
    edits = plan(rows)
    parts = []
    original = []
    levels = []
    info = []
    fs = None
    cursor = 0
    for row, (rate, gap, why, base, default) in zip(rows, edits, strict=True):
        sr, x = read(row["file"])
        if fs is not None and fs != sr:
            raise ValueError("mixed sample rates")
        fs = sr
        clip, pad, raw = prepare(x, fs)
        result = stretch(clip, fs, rate)
        levels.append(loudness(result, fs))
        measured = len(clip) / len(result)
        if not 0.92 <= measured <= 1.06:
            raise ValueError("speed out of bounds")
        info.append(
            dict(
                line=len(parts) + 1,
                text=row["text"],
                aim=row["aim"],
                important="|".join(row["words"]),
                kind=row["kind"],
                paragraph=row["paragraph"],
                before_start=cursor + raw[0],
                before_end=cursor + len(x) - raw[1],
                desired=rate,
                realized=round(measured, 6),
                base_rate=base,
                base_gap_ms=default,
                rule=why,
            )
        )
        cursor += len(x)
        parts.append((result, pad, raw, gap))
        original.append(x)
    before = np.concatenate(original)
    original.clear()
    b, stats_b = normalize(before, fs, target)
    save(path / "before.wav", b, fs)
    source_size = len(b)
    del b, before
    # Mild per-line levelling, without making every utterance equally loud.
    center = np.median(levels)
    spans = [np.zeros(round(0.18 * fs), "f")]
    offset = len(spans[0])
    breaths = 0
    for i, ((a, pad, raw, gap), rec) in enumerate(zip(parts, info, strict=True)):
        amount = float(np.clip((center - levels[i]) * 0.66, -2, 2))
        spans.append(a * 10 ** (amount / 20))
        rec.update(
            after_start=offset + pad[0],
            after_end=offset + len(a) - pad[1],
            level_db=round(amount, 3),
        )
        offset += len(a)
        following = i + 1 < len(parts)
        next_guard = parts[i + 1][1][0] if following else 0
        n = round(gap * 0.001 * fs) - pad[1] - next_guard
        raw_gap = raw[1] + (parts[i + 1][2][0] if following else 0)
        take_breath = (
            breath
            and following
            and not (i and info[i - 1]["breath"])
            and gap >= 610
            and ("paragraph" in rec["rule"] or "question" in rec["rule"])
        )
        breaths += int(take_breath)
        rec.update(
            before_gap_ms=round(raw_gap * 1000 / fs, 2), after_gap_ms=gap, breath=bool(take_breath)
        )
        spans.append(
            breathe(n, fs, 941 + i) * 10 ** ((center - 25.0) / 20)
            if take_breath
            else np.zeros(n, "f")
        )
        offset += n
    after = np.concatenate(spans)
    spans.clear()
    parts.clear()
    a, stats_a = normalize(after, fs, target)
    save(path / "after.wav", a, fs)
    with (path / "changes.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(info[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(info)

    def repeats(items, tol):
        return int(np.sum(np.abs(np.diff(items)) < tol))

    report = dict(
        rate_hz=fs,
        lines=len(info),
        target=target,
        before=stats_b,
        after=stats_a,
        before_sec=source_size / fs,
        after_sec=len(a) / fs,
        breaths=breaths,
        equal_pauses_25ms=[
            repeats([r[k + "_gap_ms"] for r in info[:-1]], 25) for k in ["before", "after"]
        ],
        equal_speeds_0_005=[len(info) - 1, repeats([r["realized"] for r in info], 0.005)],
        cpu_wall_sec=round(perf_counter() - started, 4),
    )
    (path / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--target", type=float, default=-16.0)
    p.add_argument("--breath", action="store_true")
    print(json.dumps(run(**vars(p.parse_args())), indent=2))
