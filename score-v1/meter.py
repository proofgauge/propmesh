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
    if len(x) < FS * 2 // 5:
        x = np.pad(x, ((0, FS * 2 // 5 - len(x)), (0, 0)))
    proc = subprocess.run(
        BASE + RAW + METER, input=binary(x), capture_output=True, check=True
    )
    return read_summary(proc.stderr)


def decode(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    args = BASE + [
        "-protocol_whitelist",
        "file",
        "-i",
        str(path.resolve()),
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


def dynamics(x):
    """Non-overlapping 100 ms blocks, full scale is 1.0."""
    hop = FS // 10
    m = len(x) // hop
    if m < 2:
        raise ValueError("track too short to measure")
    energy = np.empty(m)
    for i in range(0, m, 250):
        stop = min(i + 250, m)
        clip = x[i * hop : stop * hop]
        energy[i:stop] = np.mean(clip.reshape(-1, hop * 2) ** 2, axis=1)
    u = db(np.sqrt(energy))
    rise = np.diff(u)[u[1:] > -29].max(initial=0)
    core = u[min(10, m // 5) : max(m - 20, m * 4 // 5)]
    floor = float(np.min(core, initial=0))
    return round(float(rise), 4), round(floor, 3)


def export(y, path, target=-23.0):
    """Encode with a fixed gain, measure a fresh decode and honor the container trim."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    if path.suffix not in (".wav", ".m4a"):
        raise ValueError("use .wav or .m4a")
    if not -46 <= target <= -18:
        raise ValueError("target out of range")
    i, _, tp = measure(y)
    if not np.isfinite(i) or i <= -69:
        raise ValueError("too quiet")
    scale = min(target - i, -4.2 - tp)
    ext = path.suffix
    codecs = (
        ["-c:a", "pcm_s24le"]
        if ext == ".wav"
        else ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    )
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        file = Path(folder) / ("out" + ext)
        subprocess.run(
            BASE
            + ["-loglevel", "error", "-n"]
            + RAW
            + ["-map_metadata", "-1", "-fflags", "+bitexact"]
            + codecs
            + [str(file)],
            input=binary(y * 10 ** (scale / 20)),
            check=True,
        )
        duration = float(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "csv=p=0",
                    str(file),
                ]
            )
        )
        if abs(duration - len(y) / FS) > 0.00101:
            raise ValueError("incorrect track duration")
        data = decode(file)
        if not len(y) <= len(data) < len(y) + 1024:
            raise ValueError("unexpected AAC padding")
        data = data[: len(y)]
        integrated, lra, peak = measure(data)
        clips = int(np.count_nonzero(abs(data) >= 1))
        rise, floor = dynamics(data)
        if peak > -1 or clips:
            raise ValueError("not enough headroom")
        with path.open("xb") as out, file.open("rb") as source:
            shutil.copyfileobj(source, out)
        return [duration, integrated, lra, peak, clips, rise, floor]
