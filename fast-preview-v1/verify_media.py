"""Decode sample audio and verify frame counts, narration timing and file reuse."""

import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from timeline import timeline


def inspect(stem, label):
    spec = json.loads(Path(f"fixtures/{stem}.json").read_text())
    prefix = Path("out") / stem / label
    movie = prefix.with_suffix(".mp4")
    measurement = json.loads(prefix.with_suffix(".json").read_text())
    assert measurement["glb_reads"] == measurement["unique_files"] == 12
    assert measurement["setup_builds"] == 10
    assert measurement["cuts"] == len(spec["cuts"])
    streams = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie])
    )["streams"]
    video = next(v for v in streams if v["codec_type"] == "video")
    audio = next(v for v in streams if v["codec_type"] == "audio")
    assert float(audio["start_time"]) == float(video["start_time"]) == 0
    assert int(video["nb_frames"]) == timeline(spec)[-1][1]
    assert float(video["duration"]) == float(audio["duration"]) == spec["end"]
    assert [video["width"], video["height"]] == spec["size"]
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            movie,
            "-map",
            "0:a:0",
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "48000",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
    )
    end = 0
    lags = []
    for cue in spec["voices"]:
        start = round(cue["at"] * 48000)
        with wave.open("fixtures/" + cue["file"]) as src:
            guide = np.frombuffer(src.readframes(src.getnframes()), "<i2").astype("f")
        samples = np.frombuffer(
            proc.stdout.read((start + len(guide) + 128 - end) * 2), "<i2"
        ).astype("f")
        end += len(samples)
        x = samples[-len(guide) - 256 :]
        corr = np.correlate(x, guide, mode="valid")
        lag = int(corr.argmax()) - 128
        lags.append(abs(lag))
        assert abs(lag) <= 1 and corr.max() / (np.linalg.norm(x) * np.linalg.norm(guide)) > 0.9
    proc.communicate()
    assert proc.returncode == 0
    return dict(
        frames=int(video["nb_frames"]),
        seconds=spec["end"],
        cues=len(lags),
        max_audio_lag_samples=max(lags),
        fps=spec["fps"],
    )


if __name__ == "__main__":
    out = {name: inspect(name, label) for name, label in [("minute", "one"), ("long", "full")]}
    print(out)
    Path("out/audio.json").write_text(json.dumps(out, indent=1) + "\n")
