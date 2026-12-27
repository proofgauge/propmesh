"""Read only local audio, preserve time offsets, and compare open and guided decoding."""

import json, subprocess
from pathlib import Path
import numpy as np


def pcm(file):
    p = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(Path(file).resolve()),
            "-map",
            "0:a:0",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    samples = np.frombuffer(p.stdout, dtype="<i2")
    if len(samples) < 160:
        raise ValueError("Empty recording")
    return samples


def activity(samples, units):
    frames = samples[: len(samples) // 160 * 160].reshape(-1, 160).astype("f")
    level = np.sqrt(np.mean(frames * frames, axis=1))
    limit = max(
        14.0,
        min(
            np.percentile(level, 95) * 0.067,
            np.percentile(level, 8) * 2.4 + np.percentile(level, 95) * 0.014,
        ),
    )
    active = level > limit
    for u in units:
        if u.kind == "sound":
            active[u.start // 10 : (u.end + 9) // 10] = False
    hits = np.flatnonzero(active)
    if not len(hits):
        return []
    spans = np.split(hits, np.flatnonzero(np.diff(hits) > 37) + 1)
    return [(int(g[0]) * 10, int(g[-1] + 1) * 10) for g in spans if len(g) >= 5]


def open_model(path):
    from vosk import SetLogLevel, Model

    SetLogLevel(-1)
    if not path or not (Path(path) / "am/final.mdl").is_file():
        raise ValueError("VOSK_MODEL must point to a local Vosk model directory")
    return Model(str(path))


def decode(samples, lo, hi, model, grammar=None):
    from vosk import KaldiRecognizer

    start = max(0, lo - 151)
    block = samples[start * 16 : (hi + 176) * 16]
    grammar_args = [json.dumps(grammar)] if grammar else []
    rec = KaldiRecognizer(model, 16000, *grammar_args)
    rec.SetWords(True)
    found = []
    for n in range(0, len(block), 8000):
        if rec.AcceptWaveform(block[n : n + 8000].tobytes()):
            found.extend(json.loads(rec.Result()).get("result", []))
    found.extend(json.loads(rec.FinalResult()).get("result", []))
    return [
        dict(
            word=w["word"],
            start=max(lo, start + round(1000 * w["start"])),
            end=min(hi, start + round(1000 * w["end"])),
            conf=round(w["conf"], 3),
        )
        for w in found
        if start + 1000 * w["end"] > lo and start + 1000 * w["start"] < hi
    ]


def scan_samples(samples, units, model):
    lines = [(" ".join(w for t in u.tokens for w in t.spoken)) for u in units if u.kind != "sound"]
    vocab = {w for s in lines for w in s.split()}
    missing = sorted(w for w in vocab if model.vosk_model_find_word(w) < 0)
    guided = [s for s in dict.fromkeys(lines) if any(x not in missing for x in s.split())] + ["[unk]"]
    spans = activity(samples, units)
    if not spans:
        return [], missing
    rows = [dict(start=a, end=b, open=[], guided=[]) for a, b in spans]
    data = samples.copy()
    for u in units:
        if u.kind == "sound":
            data[u.start * 16 : u.end * 16] = 0
    # Keep adaptation across sentences, and allocate an acoustic result only once.
    lanes = [("open", None), ("guided", guided if len(guided) > 1 else None)]
    # Cut only in verified pauses. Both lanes see the same WAV samples.
    from concurrent.futures import ThreadPoolExecutor

    ranges = []
    origin = 0
    for j in range(1, len(spans)):
        if spans[j][0] - origin >= 174000:
            cut = (spans[j][0] + spans[j - 1][1]) // 2
            ranges.append((origin, cut))
            origin = cut
    ranges.append((origin, len(samples) // 16))

    def run(spec):
        field, gram, lo, hi = spec
        return field, decode(data, lo, hi, model, gram)

    with ThreadPoolExecutor(max_workers=4) as t:
        results = list(t.map(run, [(field, gram, lo, hi) for lo, hi in ranges for field, gram in lanes]))
    for field, output in results:
        pos = 0
        for word in output:
            if word["start"] >= word["end"]:
                continue
            mid = (word["start"] + word["end"]) / 2
            while pos + 1 < len(spans) and mid > (spans[pos][1] + spans[pos + 1][0]) * 0.5:
                pos += 1
            rows[pos][field].append(word)
    return rows, missing


def refine(samples, units, rows, model):
    """Local acoustic check, never force an entire missing utterance to fit."""
    from align import sequence
    from concurrent.futures import ThreadPoolExecutor

    expected = []
    index = []
    phrases = {}
    for k, u in enumerate(units):
        if u.kind == "sound":
            continue
        words = [w for t in u.tokens for w in t.spoken]
        phrases[k] = words
        expected += words
        index.extend([k] * len(words))
    owners = [set() for row in rows]
    sources = [set() for u in units]
    for field in ["open", "guided"]:
        wr = [(n, w["word"]) for n, r in enumerate(rows) for w in r[field]]
        heard = [w for n, w in wr]
        for i, j in sequence(expected, heard):
            if i is None or j is None or expected[i] != heard[j]:
                continue
            n, k = wr[j][0], index[i]
            owners[n].add(k)
            sources[k].add(n)

    def retry(pair):
        n, row = pair
        if len(owners[n]) != 1:
            return
        k = next(iter(owners[n]))
        if len(sources[k]) != 1:
            return
        want = phrases[k]
        g = [w["word"] for w in row["guided"]]
        free = [w["word"] for w in row["open"]]
        if g == want or free == want or len(want) < 3:
            return

        def score(obs):
            return sum(
                i is not None and j is not None and want[i] == obs[j] for i, j in sequence(want, obs)
            )

        if max(score(g), score(free)) < 0.55 * max(len(want), len(g)):
            return
        lo = max(0, row["start"] - 128)
        hi = row["end"] + 150
        y = samples[lo * 16 : hi * 16]
        gram = [" ".join(want), "[unk]"]
        # Rate changes apply to a diagnostic copy only. Never replace or resample the input file.
        row["checks"] = []
        for factor in [1.0, 0.95, 0.91, 1.09]:
            z = (
                y
                if factor == 1
                else np.interp(np.arange(0, len(y), factor), np.arange(len(y)), y).astype("<i2")
            )
            got = decode(z, 0, len(z) // 16, model, gram)
            row["checks"].append(dict(factor=factor, text=" ".join(w["word"] for w in got)))
            if [w["word"] for w in got] == want:
                for w in got:
                    w["start"] = lo + round(w["start"] * factor)
                    w["end"] = lo + round(w["end"] * factor)
                row["prior_guided"] = row["guided"]
                row["guided"] = got
                break
        if "prior_guided" not in row and len(g) == len(want):
            # One more pass over the contested phrase, retaining two words of verified context.
            differences = [j for j, (a, b) in enumerate(zip(g, want)) if a != b]
            start = max(0, min(differences) - 2)
            end = min(len(want), max(differences) + 3)
            if (start or end < len(g)) and end - start >= 4:
                before = row["guided"]
                a = before[start]["start"]
                b = before[end - 1]["end"] if end < len(g) else row["end"]
                phrase = want[start:end]
                got = decode(samples, a, b, model, [" ".join(phrase), "[unk]"])
                row["checks"].append(dict(factor=1, range=[a, b], text=" ".join(w["word"] for w in got)))
                if [w["word"] for w in got] == phrase:
                    row["prior_guided"] = before
                    row["guided"] = before[:start] + got + before[end:]

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(retry, enumerate(rows)))
