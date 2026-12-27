"""Independent scoring. No reference onset or transcript from here is read by captions.py."""

from pathlib import Path
import json, csv, sys, time, resource, subprocess as sp, statistics, zipfile, os, re, tempfile
from script import parse
from example import NAMES, REFS
from layout import unpack
from report import Page, TEAL, SOFT, RED

ROOT = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def csvfile(name, rows):
    with (ROOT / "results" / name).open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def launch(key, out):
    p = ROOT / "work" / key
    cmd = [
        sys.executable,
        str(ROOT / "captions.py"),
        str(p / "source.json"),
        str(p / "voice.wav"),
        str(out),
    ]
    if key == "names":
        cmd += ["--word-times", str(p / "clock.json")]
    before = cpu()
    start = time.perf_counter()
    status = sp.run(cmd).returncode
    elapsed = time.perf_counter() - start
    usage = cpu() - before
    if status not in (0, 1):
        raise RuntimeError(key)
    return [round(elapsed, 4), round(usage, 4)]


def assess(key, out, times, onsets, spellings):
    p = ROOT / "work" / key
    r = read(out / "result.json")
    e = read(out / "evidence.json")
    srt = unpack(out / "captions.srt")
    vtt = unpack(out / "captions.vtt")
    assert srt == vtt
    units = parse(p / "source.json")
    grouped = [[] for u in units]
    starts = {}
    lines = []
    for meta, (a, b, text) in zip(e["cues"], srt, strict=True):
        i = meta["unit"]
        grouped[i].extend(text)
        starts.setdefault(i, a)
        lines.extend(text)
        if key != "faults":
            assert b - a >= 1000 and b - a <= 6000 and 1 <= len(text) <= 2
            assert len(" ".join(text)) * 1000 <= 17 * (b - a)
            assert all(1 <= len(s) <= 42 for s in text)
    for u, t in zip(units, grouped, strict=True):
        assert u.text == " ".join(t), (u.text, t)
    if key == "names":
        for category, items in [("name", NAMES), ("reference", REFS)]:
            assert len(set(items)) == (50 if category == "name" else 20)
            for word in items:
                k = next(
                    i
                    for i, u in enumerate(units)
                    if (u.kind == "reference") == (category == "reference")
                    and re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", u.text)
                )
                matches = sum(
                    1 for t in grouped[k] if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", t)
                )
                assert matches == 1, word
                spellings.append(dict(kind=category, source=word, line=k + 1, srt_exact=1, vtt_exact=1))
    data = []
    for truth in read(p / "truth.json"):
        i = truth["line"] - 1
        a = round(truth["start"] * 1000)
        delta = abs(a - starts[i])
        data.append(delta)
        onsets.append(dict(case=key, line=i + 1, gold_ms=a, actual_ms=starts[i], abs_error_ms=delta))
    assert max(data) <= 300 and statistics.mean(data) <= 100 and statistics.median(data) <= 100
    if key == "long":
        assert r["audio_ms"] == 1200000 and max(times) <= 300
    if key == "faults":
        only = [x for x in r["errors"] if x["code"] == "script_only"]
        extra = [x for x in r["errors"] if x["code"] == "audio_only"]
        assert len(only) == len(extra) == 1 and only[0]["line"] == 3 and "bell" in only[0]["detail"]
        assert (
            read(p / "truth.json")[3]["end"] * 1000
            < extra[0]["ms"]
            < read(p / "truth.json")[4]["start"] * 1000
        )
        assert r["status"] == "FAIL"
        csvfile("differences.csv", [only[0], extra[0]])
    result = dict(
        case=key,
        status=r["status"],
        clock=r["clock"],
        audio_s=r["audio_ms"] / 1000,
        spoken_lines=len(data),
        word_count=r["words"],
        cues=r["cues"],
        median_ms=statistics.median(data),
        mean_ms=round(statistics.mean(data), 3),
        max_ms=max(data),
        wall_s=times[0],
        cpu_s=times[1],
        max_lines=r["max_lines"],
        max_chars=r["max_width"],
        max_cps=r["max_cps"],
        min_s=r["min_ms"] / 1000,
        max_s=r["max_ms"] / 1000,
        local_checks=r["rechecked"],
        variants=r["reviews"],
        issues=len(r["errors"]),
    )
    print(result, flush=True)
    return result


def summary(path, results):
    font = os.environ.get("CAPTION_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    p = Page(path, "English captions   /   Offline test", font)
    success = all(r["status"] == "PASS" for r in results[:3])
    p.text(37, 100, "PASS" if success else "REVIEW", 19, TEAL if success else RED)
    p.text(158, 98, "Three caption pairs and one negative control", 12)
    p.text(
        37,
        126,
        "All timings use the synthesis insertion sample as the reference. Lower error is better.",
        10,
        SOFT,
    )
    p.text(37, 165, "Sentence onset error   /   milliseconds", 14)
    headers = ["Case", "Voice (s)", "Lines", "Median", "Mean", "Worst", "Status"]
    for i, label in enumerate(headers):
        p.text([37, 135, 211, 274, 353, 416, 488][i], 195, label, 10, SOFT)
    for i, r in enumerate(results):
        for x, v in zip(
            [37, 135, 211, 274, 353, 416, 488],
            [
                r["case"],
                r["audio_s"],
                r["spoken_lines"],
                r["median_ms"],
                r["mean_ms"],
                r["max_ms"],
                r["status"],
            ],
        ):
            p.text(x, 223 + 27 * i, v, 10, TEAL if v == "PASS" else RED if v == "FAIL" else "#182c39")
    p.line(330)
    p.text(37, 362, "Written content and reading limits", 14)
    p.text(37, 389, "50 / 50 names and 20 / 20 references kept intact in both SRT and WebVTT.", 11)
    p.text(37, 412, "Text round-trip differences across all three pairs     0", 10)
    clean = results[:3]
    big = clean[2]
    p.text(
        37,
        435,
        f"Maximum   {max(r['max_lines'] for r in clean)} lines   /   {max(r['max_chars'] for r in clean)} characters per line   /   {max(r['max_cps'] for r in clean)} characters per second",
        10,
    )
    p.text(
        37,
        458,
        f"Duration   {min(r['min_s'] for r in clean):.3f} – {max(r['max_s'] for r in clean):.3f} s      •      Word timestamps supplied for names only.",
        10,
    )
    p.line(481)
    p.text(37, 512, "What the checks caught", 14)
    p.text(37, 539, "The faults control failed as intended. Neither difference was silently corrected.", 10)
    p.text(37, 562, "Source only    /    The silver bell is broken.", 10)
    p.text(37, 585, "Audio only     /    My brother lives in a yellow house.", 10)
    p.line(605)
    p.text(37, 637, "20 minutes   /   CPU only", 14)
    p.text(
        37,
        664,
        f"{big['wall_s']:.2f} s elapsed     •     {big['cpu_s']:.2f} s summed CPU     •     300 s limit",
        11,
        TEAL,
    )
    p.text(
        37,
        688,
        f"{big['local_checks']} local rechecks. {big['variants']} recognition notes retained for listening.",
        10,
    )
    p.text(
        37,
        723,
        "Synthetic English with pauses. These results do not predict accuracy on overlapping speech,",
        10,
        SOFT,
    )
    p.text(
        37,
        743,
        "music, other voices or untested names. A spelling check is not a pronunciation test.",
        10,
        SOFT,
    )
    p.close()


def run():
    if not __debug__:
        raise RuntimeError("Run without -O")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "preview").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=ROOT / "work", prefix="benchmark-"))
    (ROOT / "work/latest").write_text(folder.name)
    cases = ["short", "names", "long", "faults"]
    onsets = []
    spellings = []
    results = []
    for k in cases:
        out = folder / k
        times = launch(k, out)
        (out / "bench.json").write_text(json.dumps(times))
        results.append(assess(k, out, times, onsets, spellings))
    csvfile("onsets.csv", onsets)
    csvfile("spelling.csv", spellings)
    csvfile("results.csv", results)
    summary(folder / "summary.pdf", results)
    file = ROOT / "preview/captions.zip"
    with zipfile.ZipFile(file, "w") as z:

        def add(name, src):
            z.writestr(zipfile.ZipInfo(name), src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

        add("summary.pdf", folder / "summary.pdf")
        for k in cases[:3]:
            for suffix in ["srt", "vtt"]:
                add(k + "." + suffix, folder / k / ("captions." + suffix))
    with zipfile.ZipFile(file) as z:
        assert len(z.namelist()) == 7 and z.testzip() is None
    assert file.stat().st_size <= 25000000
    if not all(r["status"] == "PASS" for r in results[:3]):
        raise RuntimeError("See unsolved differences in results.csv")
    print(file, file.stat().st_size)


if __name__ == "__main__":
    run()
