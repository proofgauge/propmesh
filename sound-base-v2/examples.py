"""Create the listening set in a fresh directory. No voice data is included."""

from pathlib import Path
import argparse
from objects import OBJECTS, INSTRUMENTS, MASS, MOVING
from ambient import PLACES
from meter import decode
from dsp import FS, samples, level, fade
from checks import save, emit, FIELDS, TIMING, bands
from sound import track, duck
import numpy as np

ORDER = "paper cup parchment chain cloth stone coin fire pen door".split()


def examples():
    for j in range(3):
        for i, k in enumerate(ORDER):
            scene = dict(
                seed=9800 + 100 * j + i,
                seconds=2.871,
                cues=[dict(frame=5, kind=k)],
                room="small",
            )
            if j:
                fps = 25 if j == 1 else 30
                start = 9 + j * 3
                v = {
                    "frame": start,
                    "kind": k,
                    "pan": -0.46 if j == 1 else 0.46,
                    "mass": MASS[k] * (0.71 if j == 1 else 1.63),
                    "speed": 1.19 if j == 1 else 0.84,
                }
                if k in MOVING:
                    v["stop_frame"] = start + round(
                        fps * (0.89 if k == "door" else 1.34) / v["speed"]
                    )
                scene.update(
                    fps=fps,
                    cues=[v],
                    seconds=3.66 if j == 1 else 6.0,
                    room="outside" if j == 1 else "hall",
                )
            yield k, scene, -23
    for i, k in enumerate(PLACES):
        yield k, dict(seed=1200 + i, seconds=20, bed={"kind": k}, room=None), [
            -31,
            -27,
            -29,
            -27,
            -28,
            -28,
            -41,
            -28,
        ][i]
    for i, n in enumerate([4, 22, 83]):
        yield "crowd-" + str(n), dict(seconds=6, seed=41, people=n, room="hall"), -28
    for name in ["outside", "small", "hall"]:
        yield "response-" + name, dict(
            seed=322, seconds=5.4, room=name, cues=[dict(kind="cup", frame=18)]
        ), -23
    for i, k in enumerate(INSTRUMENTS):
        yield k, dict(
            seed=77 + i, seconds=4.15, room="small", cues=[dict(kind=k, frame=10)]
        ), -23


def generate(folder, voices=()):
    folder.mkdir()
    rows = []
    timing = []
    speech = []
    for i, (k, scene, target) in enumerate(examples()):
        file = f"{i+1:02}.mp3"
        row, measured = emit(folder, file, k, scene, target)
        print(*row[:8], flush=True)
        rows.append(row)
        if measured:
            timing.append(measured)
    for j, input_file in enumerate(voices):
        voice = decode(input_file)
        k = ("rain", "sea")[j]
        if len(voice) > 30 * FS or len(voice) < 2 * FS or level(voice) < 1e-5:
            raise ValueError("supply 2 to 30 seconds of speech")
        input_voice = voice
        voice = fade(voice, 0.002, 0.03)
        voice = voice * (0.061 / level(voice))
        file = f"{48+j:02}.mp3"
        scene = dict(
            seed=4913 + j,
            seconds=len(voice) / FS,
            room=None,
            bed=dict(kind=k),
            duck_db=15,
        )
        original = track(scene)[0]
        reduced = duck(original, voice, 15.0)
        speech.append([file, k, *bands(original, reduced, voice)])
        row, _ = emit(folder, file, "speech-" + k, scene, -23, input_voice)
        print(*row[:8], flush=True)
        rows.append(row)
    save(folder / "levels.csv", FIELDS, rows)
    save(folder / "sync.csv", TIMING, timing)
    if speech:
        save(
            folder / "duck.csv",
            "file bed voiced_bins_dB high_unvoiced_bins_dB overall_bed_dB",
            speech,
        )
    if sum(p.stat().st_size for p in folder.glob("*.mp3")) > 24800000:
        raise ValueError("excessive total size")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--voices", type=Path, nargs=2, default=())
    args = p.parse_args()
    generate(args.folder, args.voices)
