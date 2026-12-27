"""English captions. No remote API and no automatic rewriting of display text."""

import argparse, json, os, sys, subprocess, time
from pathlib import Path
from dataclasses import asdict
from script import parse
from voice import pcm, open_model, scan_samples, refine
from align import audit, issue, flatten
from layout import make, write, unpack, validate, glyphs


def save(file, obj):
    file.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def run(source, voice, out, model_path, word_times=None, names=None, font=None, strict=False):
    begin = time.monotonic()
    font = font or os.getenv("CAPTION_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if not Path(font).is_file():
        raise ValueError("Specify a local TrueType font via --font")
    protect = names.read_text(encoding="utf-8-sig").splitlines() if names else []
    if out.exists() and any(out.iterdir()):
        raise ValueError("Output must be empty")
    units = parse(source, protect)
    samples = pcm(voice)
    total = len(samples) // 16
    model = open_model(model_path)
    rows, oov = scan_samples(samples, units, model)
    refine(samples, units, rows, model)
    try:
        errors, notes = audit(units, rows, oov, total, word_times)
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        if word_times is None:
            raise
        # A bad hint must not hide an actual omission. Start clean and retain a blocking error.
        units = parse(source, protect)
        errors, notes = audit(units, rows, oov, total, None)
        errors.append(issue("invalid_clock", None, str(exc)))
        word_times = None
    for row in rows:
        if "prior_guided" in row:
            left = " ".join(q["word"] for q in row["prior_guided"])
            right = " ".join(q["word"] for q in row["guided"])
            notes.append(issue("local_recheck", None, left + " / " + right, row["start"]))
    cues = make(units, total)
    problems, gaps = validate(units, cues, total)
    errors += problems + glyphs(units, font)
    # Independently detect a voiced interval that has no timed captions.
    for row in rows:
        if not any(t.start < row["end"] and t.end > row["start"] for t in flatten(units)):
            if not any(e["code"] == "audio_only" and e["ms"] == row["start"] for e in errors):
                errors.append(issue("unassigned_audio", None, "", row["start"]))
    for u in units:
        if u.kind != "sound" and not any(u.start < r["end"] and u.end > r["start"] for r in rows):
            if not any(e["code"] == "script_only" and e["line"] == u.tokens[0].unit + 1 for e in errors):
                errors.append(issue("unvoiced_line", u.tokens[0].unit + 1))
    if strict and notes:
        errors.append(issue("strict_review", None, str(len(notes))))
    out.mkdir(exist_ok=True, parents=True)
    for suffix in ["srt", "vtt"]:
        file = out / ("captions." + suffix)
        write(cues, file)
        if unpack(file) != [(x.start, x.end, x.lines) for x in cues]:
            errors.append(issue("round_trip", None, suffix))
    save(
        out / "words.json",
        [
            dict(
                word=t.raw,
                unit=t.unit + 1,
                from_char=t.left,
                to_char=t.right,
                start=t.start / 1000,
                end=t.end / 1000,
                source=t.source,
            )
            for t in flatten(units)
        ],
    )
    save(
        out / "evidence.json",
        dict(
            blocks=rows,
            notes=notes,
            units=[asdict(u) for u in units],
            cues=[asdict(c) for c in cues],
            gaps=gaps,
        ),
    )
    result = dict(
        status="FAIL" if errors else "PASS",
        audio_ms=total,
        units=len(units),
        words=len(flatten(units)),
        cues=len(cues),
        clock="provided" if word_times else "estimated",
        rechecked=sum("prior_guided" in r for r in rows),
        reviews=len(notes),
        min_ms=min(c.end - c.start for c in cues),
        max_ms=max(c.end - c.start for c in cues),
        max_lines=max(len(c.lines) for c in cues),
        max_width=max(len(s) for c in cues for s in c.lines),
        max_cps=round(max(c.cps for c in cues), 3),
        gaps=len(gaps),
        errors=errors,
    )
    from report import page

    page(out / "verdict.pdf", result, notes, font)
    result["elapsed_s"] = round(time.monotonic() - begin, 4)
    save(out / "result.json", result)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("voice", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--model", dest="model_path", default=os.environ.get("VOSK_MODEL"))
    ap.add_argument("--word-times", type=Path)
    ap.add_argument("--names", type=Path)
    ap.add_argument("--font")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    try:
        res = run(**vars(args))
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        IndexError,
        subprocess.SubprocessError,
        RuntimeError,
    ) as e:
        print("Input or processing error:", e, file=sys.stderr)
        return 2
    print(
        res["status"],
        res["cues"],
        "cues,",
        len(res["errors"]),
        "issues,",
        res["reviews"],
        "notes",
        args.out / "result.json",
    )
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
