"""Render and validate four soundtracks, including the final AAC streams."""

from pathlib import Path
import subprocess, json
import numpy as np
from motions import SETTINGS, COUNT, FPS
from spot import run
from mix import render, sliding, changes
from soundbench import SR


def one(i, silent=False):
    name = SETTINGS[i]
    base = Path("examples")
    src = base / (name + ".json")
    bank = base / "bank"
    folder = Path("work", name)
    plan = run(src, bank, folder)
    assert not plan["missing"]
    scene = json.loads(src.read_text())
    out = folder / "mix.wav"
    stats = render(scene, plan, base, bank, out, i)
    assert all(abs(q[-1]) <= 1 for q in stats["events"])
    if not silent:
        video = folder / (name + ".mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",
                "-i",
                f"work/{name}-silent.mp4",
                "-i",
                str(out),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "224k",
                "-movflags",
                "+faststart",
                str(video),
            ],
            check=True,
        )
        streams = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]
            )
        )["streams"]
        v, a = streams
        assert int(v["nb_frames"]) == COUNT and v["avg_frame_rate"] == str(FPS) + "/1"
        assert a["channels"] == 2 and int(a["sample_rate"]) == SR
        assert (
            max(
                abs(float(s[k]) - (COUNT / FPS if k == "duration" else 0))
                for k in ["duration", "start_time"]
                for s in streams
            )
            < 0.0001
        )
        data = subprocess.check_output(
            ["ffmpeg", "-loglevel", "error", "-i", str(video), "-map", "0:a", "-f", "f32le", "pipe:1"]
        )
        x = np.frombuffer(data, "<f4").reshape(-1, 2)[: SR * COUNT // FPS].astype(float)
        assert len(x) == SR * COUNT // FPS
        stats.update(
            decoded=sliding(x),
            decoded_aligned=changes(x),
            aac_peak_db=round(20 * np.log10(abs(x).max()), 3),
            audio_start_s=float(a["start_time"]),
            video_frames=int(v["nb_frames"]),
            video_bytes=video.stat().st_size,
        )
        assert abs(x).max() < 1.0
        # Cross-correlate the encoded track back to the original mix.
        from soundbench import load

        m = load(out).mean(axis=1)
        corr = np.fft.irfft(np.fft.rfft(x.mean(axis=1)) * np.fft.rfft(m).conj())
        d = int(np.argmax(corr))
        stats["codec_lag_samples"] = min(len(m) - d, d)
        assert stats["codec_lag_samples"] <= 2
    print(name, {k: v for k, v in stats.items() if k != "events"}, flush=True)
    assert max(stats["pcm"].values()) <= 6
    if not silent:
        assert max(stats["decoded"].values()) <= 6
    return stats


if __name__ == "__main__":
    result = {name: one(i) for i, name in enumerate(SETTINGS)}
    Path("checks/audio.json").write_text(json.dumps(result, indent=2) + "\n")
