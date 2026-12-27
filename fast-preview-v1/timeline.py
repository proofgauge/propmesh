"""Stream frames to FFmpeg. Input cut times are absolute positions on the narration timeline."""

import argparse
import json
import subprocess
import time
import wave
from collections import OrderedDict
from pathlib import Path

import numpy as np
from engine import Library, Scene
from PIL import Image


def sample_clock(spec, root, frames, fps, path):
    rate = 48000
    total = round(frames * rate / fps)
    events = []
    for cue in spec.get("voices", []):
        start = round(cue["at"] * rate)
        if not 0 <= start < total:
            raise ValueError("Cue outside timeline")
        with wave.open(str(root / cue["file"])) as src:
            if (src.getframerate(), src.getnchannels(), src.getsampwidth()) != (rate, 1, 2):
                raise ValueError("Convert narration to 48000 Hz mono PCM16 WAV")
            events.append(
                (start, start + src.getnframes(), root / cue["file"], cue.get("gain", 1.0))
            )
    with wave.open(str(path), "wb") as dst:
        dst.setparams((1, 2, rate, 0, "NONE", "NONE"))
        for begin in range(0, total, rate):
            block = np.zeros(min(rate, total - begin), dtype="f")
            for start, end, name, gain in events:
                a, b = max(begin, start), min(begin + len(block), end)
                if b <= a:
                    continue
                with wave.open(str(name), "rb") as src:
                    src.setpos(a - start)
                    block[a - begin : b - begin] += (
                        np.frombuffer(src.readframes(b - a), "<i2") * gain
                    )
            dst.writeframes(np.clip(block, -32768, 32767).astype("<i2").tobytes())


def timeline(spec):
    fps = spec["fps"]
    cuts = spec["cuts"]
    if not isinstance(fps, int) or fps < 1 or fps > 120 or not cuts or cuts[0]["at"] != 0:
        raise ValueError("Check fps and first cut")
    starts = [round(cut["at"] * fps) for cut in cuts] + [round(spec["end"] * fps)]
    if any(y <= x for x, y in zip(starts[:-1], starts[1:], strict=True)):
        raise ValueError("Put at least one frame in every cut")
    return [(a, b, cut) for a, b, cut in zip(starts[:-1], starts[1:], cuts, strict=True)]


def render(spec, root, target, passes=False):
    root = Path(root)
    target = Path(target)
    target.parent.mkdir(exist_ok=True, parents=True)
    scenes = OrderedDict()
    lib = Library(root)
    w, h = spec["size"]
    fps = spec["fps"]
    cuts = timeline(spec)
    total = cuts[-1][1]
    audio = target.with_suffix(".wav")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
    ]
    if spec.get("voices"):
        sample_clock(spec, root, total, fps, audio)
        cmd += ["-i", str(audio), "-c:a", "aac", "-b:a", "80k"]
    cmd += [
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(target),
    ]
    t0 = time.perf_counter()
    timings = []
    loads = []
    maps = {}
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for j, (start, stop, cut) in enumerate(cuts):
            choice = spec["setups"][cut["setup"]]
            code = json.dumps(choice["items"], sort_keys=True)
            if code not in scenes:
                if len(scenes) >= spec.get("max_scenes", 10):
                    scenes.popitem(last=False)[1].close()
                u = time.perf_counter()
                scenes[code] = Scene(lib, choice["items"])
                loads.append(time.perf_counter() - u)
            scenes.move_to_end(code)
            scene = scenes[code]
            maps[cut["setup"]] = scene.mapping
            cam = choice["camera"]
            for n in range(start, stop):
                s = cut.get("offset", 0) + (n - start) / fps
                if "to" in choice:
                    f = (n - start) / max(1, stop - start - 1)
                    f = f * f * (3 - 2 * f)
                    cam = {
                        **cam,
                        **{
                            k: np.array(choice["camera"][k]) * (1 - f) + np.array(v) * f
                            for k, v in choice["to"].items()
                        },
                    }
                a = time.perf_counter()
                out = scene.draw(cam, choice["light"], s, (w, h), cut=n == start)
                timings.append(time.perf_counter() - a)
                process.stdin.write(memoryview(out.rgb))
                if passes:
                    out.save(target.parent / "passes" / f"{n:06}")
                if j < 10 and n == start + (stop - start) // 4:
                    Image.fromarray(out.panels()).save(target.parent / f"passes{j + 1:02}.png")
            if j < 10 or j % 20 == 19:
                print(
                    "cuts",
                    j + 1,
                    "frames",
                    stop,
                    "time",
                    round(time.perf_counter() - t0, 1),
                    flush=True,
                )
    finally:
        for stage in scenes.values():
            stage.close()
        process.stdin.close()
        code = process.wait()
    if code:
        raise RuntimeError("FFmpeg returned " + str(code))
    summary = dict(
        cuts=len(cuts),
        frames=total,
        seconds=total / fps,
        setup_builds=len(loads),
        glb_reads=lib.reads,
        unique_files=len(lib.contents),
        elapsed=time.perf_counter() - t0,
        build_seconds=sum(loads),
        median=float(np.median(timings)),
        p95=float(np.percentile(timings, 95)),
        max=max(timings),
    )
    assert lib.reads == len(lib.contents)
    print(summary)
    target.with_suffix(".json").write_text(json.dumps(summary, indent=1) + "\n")
    target.with_suffix(".ids.json").write_text(json.dumps(maps, indent=1) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("spec", type=Path)
    p.add_argument("mp4", type=Path)
    p.add_argument("--passes", action="store_true")
    args = p.parse_args()
    render(json.loads(args.spec.read_text()), args.spec.parent, args.mp4, args.passes)
