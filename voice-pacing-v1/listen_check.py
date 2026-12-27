"""Transcribe each full WAV from scratch, without prompting from the input text."""

import difflib
import json
import re
import sys
from pathlib import Path


def words(s):
    return re.findall("[a-z]+(?:'[a-z]+)?|[0-9]+", s.casefold().replace("’", "'"))


def check(model_path):
    from math import gcd

    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    from sound import read

    model = WhisperModel(
        model_path, device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True
    )
    ok = True
    for k in ["shore", "glass", "window"]:
        test = Path("examples") / k
        expected = words(
            " ".join(
                r["text"] for r in json.loads((Path("samples") / k / "lines.json").read_text())
            )
        )
        report = dict(total=len(expected))
        for side in ["before", "after"]:
            fs, pcm = read(test / (side + ".wav"))
            g = gcd(16000, fs)
            parts, _ = model.transcribe(
                resample_poly(pcm, 16000 // g, fs // g),
                language="en",
                beam_size=5,
                temperature=0.0,
                vad_filter=False,
                condition_on_previous_text=False,
            )
            raw = " ".join(part.text.strip() for part in parts)
            result = words(raw)
            diffs = [x for x in difflib.ndiff(expected, result) if x[0] in "+-"]
            report[side] = dict(words=len(result), text=raw, diff=diffs)
            print(k, side, raw, diffs, flush=True)
            ok = ok and result == expected
        (test / "transcript.json").write_text(json.dumps(report, indent=2) + "\n")
    return ok


if __name__ == "__main__":
    sys.exit(0 if check(sys.argv[1]) else 1)
