"""Independent frame test. Recover motion times from a rendered marker, then compare MP3."""

import csv
import argparse
from pathlib import Path
import numpy as np
from meter import decode
from dsp import FS
from checks import save, arrival
from examples import examples


def marker(u):
    # A small block traverses a 2-D scale. Brightness and area stay constant.
    x = round(8 + u * 112)
    px = np.zeros((24, 144), np.uint8)
    px[6:18, x : x + 11] = 180
    return px


def measure_frames(scene, k):
    fps = scene.get("fps", 24)
    cue = scene["cues"][0]
    a = int(cue["frame"])
    end = cue.get("stop_frame", a + {"door": 25, "stone": 37}.get(k, 12))
    observed = []
    for i in range(int(scene["seconds"] * fps)):
        image = marker(min(1, max(0, (i - a + 1) / (end - a + 1))))
        x = np.nonzero(image)[1]
        observed.append(x.mean())
    steps = np.nonzero(abs(np.diff(observed)) > 0.5)[0] + 1
    return fps, int(steps[0]), int(steps[-1])


def run(folder):
    with (folder / "sync.csv").open(encoding="utf-8") as fp:
        sync = list(csv.DictReader(fp))
    assert len(sync) == 30
    results = []
    for idx, (k, scene, _) in enumerate(examples()):
        if idx >= 30:
            break
        obs = sync[idx]
        fps, start, end = measure_frames(scene, k)
        x = decode(folder / obs["file"])
        measured = arrival(x)
        error = measured / FS * fps - start
        stop_error = ""
        if k in ("door", "stone"):
            cue = scene["cues"][0]
            expected = (
                cue["stop_frame"] / fps
                if "stop_frame" in cue
                else cue["frame"] / fps + {"door": 1.041, "stone": 1.539}[k]
            )
            stop_error = (expected + int(obs["stop_lag_samples"]) / FS) * fps - end
            assert abs(stop_error) <= 1
        assert abs(error) <= 1
        results.append(
            [
                obs["file"],
                fps,
                start,
                measured,
                error,
                end if stop_error != "" else "",
                stop_error,
            ]
        )
    save(
        folder / "frames.csv",
        "file fps image_motion_frame audio_sample onset_error_frames image_stop_frame stop_error_frames",
        results,
    )
    print("Largest movement error in frames", max(abs(v[4]) for v in results))
    print("Largest stop error in frames", max(abs(v[6]) for v in results if v[6] != ""))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    run(p.parse_args().folder)
