"""Offline programme metering with the EBU R128 filter. Stereo float32 48 kHz."""

from pathlib import Path
import re, subprocess, tempfile, shutil
import numpy as np
from dsp import FS, db

RAW = ["-f", "f32le", "-ar", str(FS), "-ac", "2", "-i", "pipe:0"]
METER = ["-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"]
BASE = ["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-threads", "1"]


def binary(x):
    if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError("invalid stereo buffer")
    return np.asarray(x, "<f4").tobytes()


def read_summary(txt):
    log = txt.decode(errors="replace").split("Summary:")[-1]

    def get(key):
        q = re.search(r"\b" + key + r":\s*(-?\d+(?:\.\d+)?|-inf)\s", log)
        if not q:
            raise RuntimeError("missing EBU meter result")
        return float(q.group(1))

    return get("I"), get("LRA"), get("Peak")


def measure(x):
    proc = subprocess.run(
        BASE + RAW + METER, input=binary(x), capture_output=True, check=True
    )
    return read_summary(proc.stderr)


def decode(path):
    args = BASE + [
        "-i",
        str(path),
        "-vn",
        "-ac",
        "2",
        "-ar",
        str(FS),
        "-f",
        "f32le",
        "-",
    ]
    p = subprocess.run(args, capture_output=True, check=True)
    return np.frombuffer(p.stdout, "<f4").reshape(-1, 2)


def master(y, target=-23.0, ceiling=-4.0):
    i, _, tp = measure(y)
    if not -59 <= target <= -18 or ceiling > -1:
        raise ValueError("unsafe target")
    if i <= -69.9:
        return y.copy(), 0.0
    gain = min(target - i, ceiling - tp)
    return (y * 10 ** (gain / 20)).astype("<f4"), gain


def export(y, path, target=-23):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    z, gain = master(y, target)
    if path.suffix == ".mp3":
        codec = [
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            "-write_xing",
            "1",
            "-id3v2_version",
            "0",
            "-write_id3v1",
            "0",
        ]
    elif path.suffix == ".wav":
        codec = ["-c:a", "pcm_s24le", "-fflags", "+bitexact"]
    else:
        raise ValueError("choose .wav or .mp3")
    # Encode into a fresh staging directory. Measure the decoded stream before publication.
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        for j in range(3):
            part = Path(folder) / (str(j) + path.suffix)
            subprocess.run(
                BASE
                + ["-loglevel", "error", "-n"]
                + RAW
                + ["-map_metadata", "-1"]
                + codec
                + [str(part)],
                input=binary(z),
                check=True,
            )
            x = decode(part)
            if len(x) != len(y):
                raise ValueError("encoder delay not compensated")
            i, lra, tp = measure(x)
            clips = int(np.sum(abs(x) >= 1))
            delta = target - i
            if j < 2 and i > -69.9 and abs(delta) > 0.46 and tp + delta <= -3.5:
                z *= 10 ** (delta / 20)
                gain += delta
                continue
            if clips or tp > -1:
                raise ValueError("decoded output exceeds ceiling")
            with path.open("xb") as dst, part.open("rb") as src:
                shutil.copyfileobj(src, dst)
            break
    return x, [
        i,
        lra,
        tp,
        round(float(db(np.max(abs(x)))), 3),
        clips,
        round(float(gain), 3),
    ]


def native(path):
    q = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels",
            "-of",
            "csv=p=0",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return q.stdout.strip()
