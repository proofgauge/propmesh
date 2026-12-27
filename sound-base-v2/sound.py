"""Offline stereo scene renderer. Accepts timeline dictionaries or UTF-8 JSON."""

import argparse, json
from pathlib import Path
from fractions import Fraction
import numpy as np
from dsp import FS, frame_sample, samples, rng, fade, level, join, silence
from objects import action, instrument, OBJECTS, INSTRUMENTS, MOVING
from ambient import ambience, people
from space import Chamber, reflect, duck
from meter import decode, export


def track(scene):
    duration = scene["seconds"]
    if not 0.1 <= duration <= 600:
        raise ValueError("scene length must be 0.1 to 600 seconds")
    fps = scene.get("fps", 24)
    if not 1 <= Fraction(str(fps)) <= 240:
        raise ValueError("invalid fps")
    seed = scene.get("seed", 19)
    y = silence(duration)
    bed = scene.get("bed")
    if bed:
        params = dict(bed)
        name = params.pop("kind")
        gain_db = params.pop("gain_db", 0)
        y += ambience(name, duration, seed=seed, **params) * 10 ** (gain_db / 20)
    count = scene.get("people", 0)
    if isinstance(count, dict):
        y += people(duration, seed=seed + 231, **count)
    elif count:
        y += people(duration, count, seed + 231)
    marks = []
    for index, cue in enumerate(scene.get("cues", [])):
        data = dict(cue)
        name = data.pop("kind")
        at = frame_sample(data.pop("frame"), fps)
        if at >= len(y):
            raise ValueError("cue outside timeline")
        seed_i = data.pop("seed", seed + index + 1)
        stop = data.pop("stop_frame", None)
        if stop is not None:
            if name not in MOVING:
                raise ValueError("stop_frame applies to door and stone")
            end = frame_sample(stop, fps)
            if end <= at or end >= len(y):
                raise ValueError("invalid stop")
            data["travel"] = (end - at) / FS
        gain = data.pop("gain_db", 0)
        pan = data.pop("pan", 0.0)
        if abs(pan) > 1 or not -80 <= gain <= 24:
            raise ValueError("invalid mix setting")
        if name in OBJECTS:
            x = action(name, seed_i, **data)
        elif name in INSTRUMENTS:
            x = instrument(name, seed_i, **data)
        else:
            raise ValueError("unknown sound")
        join(y, x, at / FS, 10 ** (gain / 20), pan)
        marks.append((name, at, end if stop is not None else None))
    room = scene.get("room", "outside")
    if isinstance(room, dict):
        room = Chamber(**room)
    if room:
        y = reflect(y, room, seed + 1307)
    # Preserve the leading edge and end at a quiet boundary.
    return fade(y, 0, 0.047), marks


def render(scene, voice=None):
    y, marks = track(scene)
    if voice is not None:
        src = np.array(voice, "f")
        if src.ndim == 1:
            src = np.column_stack([src, src])
        if src.ndim != 2 or src.shape[1] != 2:
            raise ValueError("one or two speech channels")
        speech = np.zeros_like(y)
        k = min(len(y), len(src))
        speech[:k] = src[:k]
        speech = fade(speech, 0.002, 0.03)
        if level(speech) > 1e-6:
            foreground = speech * (0.061 / level(speech))
            y = duck(y, foreground, scene.get("duck_db", 13.0)) + foreground
    return y, marks


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--voice", type=Path)
    args = ap.parse_args()
    scene = json.loads(args.scene.read_text(encoding="utf-8"))
    y, marks = render(scene, None if args.voice is None else decode(args.voice))
    _, numbers = export(y, args.output, scene.get("target_lufs", -23))
    print("sample cues", marks)
    print("LUFS LRA dBTP dBFS clips gain_dB", *numbers)
