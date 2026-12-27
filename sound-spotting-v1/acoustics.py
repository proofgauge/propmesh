"""Midband room estimates and numerical speech intervals. Standard library only."""

from array import array
from math import log10, sqrt, log, ceil
import sys, wave
from contact import number, clip, mag, diff, dot, unit, xyz

# Planning coefficients chosen for an equivalent mid-band, diffuse field.
ABSORB = {
    "stone": 0.048,
    "wood": 0.136,
    "plaster": 0.09,
    "earth": 0.245,
    "rug": 0.52,
    "cloth": 0.53,
    "brick": 0.078,
    "foliage": 0.47,
    "grass": 0.57,
    "glass": 0.09,
    "open": 1.0,
}
PRESETS = {
    "tomb": ([4.2, 6.6, 2.75], "stone", "stone", "stone", False),
    "earth": ([3.35, 4.15, 2.4], "earth", "earth", "wood", False),
    "hall": ([14.0, 26.0, 9.8], "plaster", "stone", "wood", False),
    "garden": ([12.0, 16.0, 5.0], "foliage", "grass", "open", True),
}


def room_data(cfg):
    name = cfg.get("preset", "earth")
    dim, walls, floor, top, outdoor = PRESETS[name]
    x, z, y = xyz(cfg.get("size_m", dim))
    if min(x, y, z) <= 0:
        raise ValueError("room dimensions")
    outside = cfg.get("outdoor", outdoor)
    if not isinstance(outside, bool):
        raise TypeError("outdoor")
    materials = cfg.get("walls", walls)
    if isinstance(materials, str):
        materials = [materials] * 4
    if len(materials) != 4:
        raise ValueError("four walls")
    mats = [*materials, cfg.get("floor", floor), cfg.get("ceiling", top)]
    surface = [x * y, x * y, z * y, z * y, x * z, x * z]

    # In the open half of the perimeter leaks directly to the sky.
    def alpha(m):
        a = ABSORB[m] if isinstance(m, str) else number(m)
        if not 0 < a <= 1:
            raise ValueError("absorption coefficient")
        return a

    loss = [alpha(m) for m in mats]
    if outside:
        loss = [(1 + a) / 2 for a in loss[:4]] + [loss[4], 1.0]
    area = sum(a * s for a, s in zip(loss, surface))
    volume = x * z * y
    mean = area / sum(surface)
    # Sabine midband in the room, Eyring with open boundaries outdoors.
    eq = -sum(surface) * log(max(0.00001, 1.0 - mean)) if outside else area
    tail = clip(0.161 * volume / (eq + 0.003 * volume), 0.052, 6.0)
    return dict(
        preset=name,
        size_m=[x, z, y],
        materials=mats,
        volume_m3=round(volume, 5),
        absorption_m2=round(area, 5),
        open_air=outside,
        rt60_s=round(tail, 6),
        mean_path_m=round(4 * volume / sum(surface), 5),
        loss=loss,
    )


def locate(ev, camera, room):
    eye = xyz(camera["eye"])
    v = diff(xyz(camera["look"]), eye)
    right = unit((-v[2], 0.0, v[0])) if abs(v[2]) + abs(v[0]) > 1e-9 else (1, 0, 0)
    delta = diff(ev["point"], eye)
    distance = mag(delta) if ev["distance_m"] is None else number(ev["distance_m"])
    if distance < 0:
        raise ValueError("negative distance")
    pan = dot(delta, right) / max(0.001, mag(delta)) * 1.9 if ev["pan"] is None else number(ev["pan"])
    pan = clip(pan, -1, 1)
    # Critical distance and mean-free path approximate reverb and first reflection.
    critical = 0.057 * sqrt(room["volume_m3"] / room["rt60_s"])
    send = clip(-16 + 9 * log10(max(0.1, distance) / critical), -28, -5)
    if room["open_air"]:
        send -= 10
    return dict(
        distance_m=round(distance, 6),
        pan=round(pan, 5),
        left=round(sqrt((1 - pan) * 0.5), 6),
        right=round(sqrt((1 + pan) * 0.5), 6),
        rt60_s=room["rt60_s"],
        predelay_ms=round(1000 * clip((room["mean_path_m"] + 0.3 * distance) / 343, 0.004, 0.074), 3),
        wet_db=round(send, 3),
    )


def speech(path, threshold=-44.0):
    """Measure signed PCM16 speech stem by 10 ms RMS. Return voiced spans."""
    spans = []
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getcomptype() != "NONE":
            raise ValueError("use PCM16 for voice_wav")
        rate = w.getframerate()
        hop = max(1, round(rate * 0.01))
        start = 0
        while True:
            data = array("h", w.readframes(hop))
            if not data:
                break
            if sys.byteorder != "little":
                data.byteswap()
            db = 10 * log10(max(1.0e-10, sum(x * x for x in data) / len(data) / 32768**2))
            end = start + len(data) / w.getnchannels()
            if db >= threshold:
                if spans and start / rate <= spans[-1][1] + 0.065:
                    spans[-1][1] = end / rate
                    spans[-1][2] = max(spans[-1][2], db)
                else:
                    spans.append([start / rate, end / rate, db])
            start = end
    return spans


def merge(spans):
    result = []
    for start, end, level in sorted(spans):
        if end <= start or start < 0 or level > 0:
            raise ValueError("bad speech interval")
        if not result or start > result[-1][1]:
            result.append([start, end, level])
        else:
            result[-1][1] = max(result[-1][1], end)
            result[-1][2] = max(level, result[-1][2])
    return result


def db_ceiling(levels, step=5.0, cap=-8.0):
    # Largest envelope bounded above by the input and both neighbouring slopes.
    out = [min(x, cap) for x in levels]
    for j in range(1, len(out)):
        out[j] = min(out[j], out[j - 1] + step)
    for j in range(len(out) - 2, -1, -1):
        out[j] = min(out[j], out[j + 1] + step)
    return out


def forecast(cues, length, voice):
    """Estimate a 24 Hz power envelope from cue targets, voice and room tone."""
    n = ceil(length * 24)
    a = [10 ** (-52 / 10)] * n
    for start, end, level in voice:
        for j in range(max(0, int(start * 24)), min(n, ceil(end * 24))):
            a[j] += 10 ** (level / 10)
    for q in cues:
        if q["status"] != "play":
            continue
        first = int(q["time_s"] * 24)
        for j in range(first, min(n, first + ceil((q["duration_s"] + q["rt60_s"]) * 24) + 1)):
            age = (j - first) / 24
            db = q["level_db"]
            tail = max(0, age - q["duration_s"])
            direct = db - 60 * tail / 0.108
            wet = db + q["wet_db"] - 60 * tail / q["rt60_s"]
            a[j] += 10 ** (direct / 10) + 10 ** (wet / 10)
    before = [10 * log10(x) for x in a]
    after = db_ceiling(before)
    return [
        dict(
            time_s=round(j / 24, 7),
            estimate_db=round(a, 4),
            trim_db=round(b - a, 4),
            limited_db=round(b, 4),
        )
        for j, (a, b) in enumerate(zip(before, after))
    ]
