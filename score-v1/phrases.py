"""Seven tonal palettes, each with three new independent themes.
Numbers inside a cell are scale degrees from the local tonic. Not MIDI files.
"""

from dataclasses import dataclass
import numpy as np
from math import sin, pi
from dsp import FS, samples, rng

BOW, LOW, HARP, VOX, AIR, DRUM = range(6)


@dataclass(frozen=True)
class Palette:
    name: str
    tonic: int
    scale: tuple
    seconds: float
    # (strings, low strings, harp, vowels, flute, low drum)
    balance: tuple
    shape: tuple


PALETTES = {
    "morning": Palette(
        "静かな朝",
        62,
        (0, 2, 4, 6, 7, 9, 11),
        3.82,
        (0.21, 0.22, 0.78, 0.09, 0.53, 0),
        (0.52, 0.84, 0.72, 0.57),
    ),
    "night": Palette(
        "迫る夜",
        59,
        (0, 1, 3, 5, 7, 8, 10),
        3.27,
        (0.46, 0.75, 0.23, 0.13, 0.15, 0.99),
        (0.44, 0.51, 0.88, 0.94),
    ),
    "grief": Palette(
        "悲しみ",
        57,
        (0, 2, 3, 5, 7, 8, 10),
        4.67,
        (0.46, 0.79, 0.32, 0.27, 0.27, 0),
        (0.63, 0.81, 0.72, 0.36),
    ),
    "wonder": Palette(
        "驚き",
        63,
        (0, 2, 4, 6, 7, 9, 10),
        2.7,
        (0.47, 0.33, 0.71, 0.24, 0.48, 0.27),
        (0.47, 0.94, 0.82, 0.62),
    ),
    "thought": Palette(
        "考える",
        60,
        (0, 2, 3, 5, 7, 9, 10),
        3.4,
        (0.15, 0.47, 0.79, 0.035, 0.31, 0.08),
        (0.62, 0.52, 0.8, 0.55),
    ),
    "light": Palette(
        "光がさす",
        65,
        (0, 2, 4, 5, 7, 9, 11),
        3.94,
        (0.53, 0.36, 0.51, 0.66, 0.36, 0.14),
        (0.37, 0.68, 1, 0.84),
    ),
    "end": Palette(
        "終わり",
        60,
        (0, 2, 4, 5, 7, 9, 10),
        4.36,
        (0.38, 0.56, 0.51, 0.38, 0.28, 0),
        (0.7, 0.89, 0.54, 0.32),
    ),
}
# progression, lead, second voice, paired call / answer, spacing in eighths
DESIGNS = {
    "morning": [
        (
            (0, 1, 5, 4, 2, 1, -2, 0),
            AIR,
            HARP,
            (4, 8, 6, 9, 11, 8, 5, 7, 4, 2),
            (1, 3, 2, 4, 2, 1, 5, 1, 3, 6),
        ),
        (
            (5, 2, 0, 1, 4, -1, 3, 0),
            HARP,
            BOW,
            (7, 5, 9, 4, 6, 2, 4, 1, 3, 7),
            (2, 1, 4, 2, 5, 2, 2, 3, 2, 4),
        ),
        (
            (2, 1, 4, 0, -1, 2, 5, 0),
            BOW,
            AIR,
            (2, 5, 8, 7, 11, 10, 6, 4, 5, 9),
            (4, 1, 1, 3, 4, 2, 3, 2, 1, 4),
        ),
    ],
    "night": [
        (
            (0, 0, 1, 0, -2, 3, 1, 0),
            LOW,
            BOW,
            (7, 8, 4, 6, 5, 1, 5, 3, 4, 0),
            (2, 1, 5, 3, 2, 1, 3, 2, 6, 2),
        ),
        (
            (-2, -2, 0, 2, 1, -1, 0, 1),
            BOW,
            HARP,
            (1, 4, 3, 7, 4, 5, 2, 6, 2, 3),
            (3, 2, 2, 3, 5, 1, 3, 1, 2, 5),
        ),
        (
            (0, 3, 0, -1, 1, -2, 4, 0),
            HARP,
            VOX,
            (8, 5, 6, 2, 3, 7, 1, 4, 2, 0),
            (1, 4, 1, 6, 2, 3, 2, 1, 2, 4),
        ),
    ],
    "grief": [
        (
            (0, -2, -1, 3, 0, 2, -3, 0),
            BOW,
            AIR,
            (5, 4, 7, 6, 2, 3, 1, -1, 2, 0),
            (5, 1, 4, 3, 6, 3, 2, 4, 2, 6),
        ),
        (
            (3, 0, 2, -1, -2, 1, 3, 0),
            LOW,
            HARP,
            (4, 8, 7, 3, 5, 2, 1, 5, 3, 0),
            (4, 5, 2, 2, 4, 1, 3, 2, 3, 6),
        ),
        (
            (2, -2, 0, -3, 3, 1, -1, 0),
            VOX,
            BOW,
            (7, 4, 2, 6, 5, 8, 3, 4, 1, 0),
            (4, 3, 5, 2, 6, 2, 3, 1, 4, 5),
        ),
    ],
    "wonder": [
        (
            (1, 4, 0, 5, 2, -1, 3, 0),
            HARP,
            AIR,
            (3, 8, 10, 7, 9, 5, 11, 6, 7, 4),
            (1, 2, 1, 3, 2, 1, 4, 1, 1, 2),
        ),
        (
            (0, 2, -1, 4, 1, 3, 5, 0),
            AIR,
            HARP,
            (9, 4, 7, 11, 8, 12, 7, 6, 10, 9),
            (2, 1, 4, 1, 2, 2, 3, 1, 1, 4),
        ),
        (
            (4, 1, 3, 0, 5, -2, 2, 0),
            BOW,
            VOX,
            (5, 9, 8, 12, 6, 8, 4, 7, 5, 10),
            (3, 2, 1, 1, 4, 1, 2, 3, 1, 3),
        ),
    ],
    "thought": [
        (
            (0, 3, 1, 0, 4, -1, 2, 0),
            HARP,
            LOW,
            (1, 5, 3, 6, 1, 2, 5, 1, 0, 4),
            (2, 3, 2, 5, 1, 2, 1, 3, 2, 5),
        ),
        (
            (1, -2, 3, 2, 0, 1, -2, 0),
            AIR,
            HARP,
            (6, 9, 5, 4, 8, 3, 5, 7, 4, 6),
            (2, 1, 4, 3, 4, 1, 2, 4, 2, 3),
        ),
        (
            (-2, 0, -1, 2, 5, 1, 3, 0),
            BOW,
            HARP,
            (4, 2, 6, 3, 2, -1, 3, 5, 0, 1),
            (3, 3, 2, 1, 4, 1, 4, 3, 2, 4),
        ),
    ],
    "light": [
        (
            (-2, 1, 0, 4, 5, 3, 1, 0),
            VOX,
            AIR,
            (2, 6, 7, 5, 9, 8, 10, 6, 8, 11),
            (5, 3, 4, 2, 3, 3, 1, 4, 3, 6),
        ),
        (
            (3, 4, 2, 1, 5, 0, 4, 0),
            BOW,
            VOX,
            (4, 7, 11, 8, 10, 5, 6, 9, 7, 12),
            (3, 2, 1, 3, 4, 1, 3, 3, 2, 5),
        ),
        (
            (0, 5, 2, 4, 0, -2, 3, 0),
            AIR,
            HARP,
            (7, 11, 9, 12, 7, 10, 6, 8, 5, 7),
            (2, 3, 3, 1, 5, 1, 3, 2, 5, 4),
        ),
    ],
    "end": [
        (
            (3, 0, 1, 5, -1, 2, 3, 0),
            AIR,
            BOW,
            (8, 6, 10, 5, 7, 4, 1, 5, 2, 0),
            (2, 3, 5, 2, 3, 3, 2, 1, 3, 7),
        ),
        (
            (0, 4, -2, 3, 2, 0, 1, 0),
            HARP,
            VOX,
            (4, 9, 6, 8, 4, 2, 5, 0, 2, 7),
            (1, 4, 2, 3, 2, 4, 2, 3, 5, 5),
        ),
        (
            (-2, 1, 4, 3, 0, 5, -3, 0),
            BOW,
            LOW,
            (7, 5, 2, 4, 1, 3, 7, 3, -1, 0),
            (5, 2, 1, 4, 3, 2, 6, 2, 3, 6),
        ),
    ],
}


@dataclass(frozen=True)
class Scene:
    seconds: float
    mood: str
    version: int = 1

    def __post_init__(self):
        if (
            not np.isfinite(self.seconds)
            or self.seconds < 0.25
            or self.mood not in PALETTES
            or type(self.version) != int
            or self.version not in (1, 2, 3)
        ):
            raise ValueError(
                "Use a known mood, version 1 to 3 and a duration of at least .25 s"
            )


def degree(pal, i):
    o, j = divmod(int(i), 7)
    return pal.tonic + pal.scale[j] + 12 * o


def theme(mood, version):
    line, durations = DESIGNS[mood][version - 1][-2:]
    return [
        (degree(PALETTES[mood], q), beats)
        for q, beats in zip(line, durations, strict=True)
    ]


def arrange(s, start, end, seed, number=0, trace=None):
    """Write native note rows. Adjacent cues share the same acoustic decay."""
    r = rng(seed, number + 101)
    pal = PALETTES[s.mood]
    prog, lead, reply, line, beats = DESIGNS[s.mood][s.version - 1]
    seconds = end - start
    bars = max(1, round(seconds / (pal.seconds * [1, 0.93, 1.09][s.version - 1])))
    speeds = 1 + r.normal(0, 0.031, bars)
    speeds[-1] *= 1.16 if s.mood != "night" else 0.97
    ticks = np.r_[start, start + np.cumsum(speeds * seconds / sum(speeds))]
    notes = []

    def play(inst, when, dur, step, vol, pan=0, accent=1, main=False):
        when = max(0, when + r.uniform(-0.022, 0.022))
        if when >= end - 0.055 or dur <= 0.036:
            return
        u = np.clip((when - start) / seconds, 0, 1)
        shape = np.interp(u, [0, 0.36, 0.77, 1], pal.shape)
        envelope = (
            (0.64 + 0.5 * shape)
            * (0.97 + 0.06 * r.uniform())
            * (0.81 + 0.18 * np.cos(2 * pi * u + number * 0.61) ** 2)
        )
        if inst == DRUM:
            key = 36 + int(step)
        else:
            key = degree(pal, step)
            lo, hi = [(50, 80), (34, 61), (42, 86), (48, 74), (62, 87), (28, 51)][inst]
            while key < lo:
                key += 12
            while key > hi:
                key -= 12
        intensity = (
            vol
            * envelope
            * (max(0.52, pal.balance[inst]) if main else pal.balance[inst])
        )
        if intensity <= 0.0001:
            return
        gate = min(dur, max(0.072, end - when + 0.16))
        note_seed = int(r.integers(1, 2**32))
        if main and trace is not None:
            trace.append((key, gate))
        notes.append(
            (
                samples(when),
                max(1, samples(gate)),
                inst,
                key,
                intensity,
                pan,
                accent,
                note_seed,
            )
        )

    roots = []
    for j in range(bars):
        at = ticks[j]
        bar = ticks[j + 1] - at
        cycle = j // len(prog)
        idx = (j + cycle * 3) % len(prog)
        step = prog[idx]
        if j == bars - 1:
            step = 0
        elif j % 4 == 3 and cycle > 0 and r.uniform() < 0.43:
            step += r.choice([-2, 2])
        # Legato bed. Notes held over bar lines make a common tail for the next cue.
        roots.append(step)
        airy = s.mood in ("morning", "thought")
        if airy and j == 0:
            pass
        elif j % 2 == 0 or lead != LOW:
            play(
                LOW,
                at,
                bar * (1.14 if s.mood == "end" else 0.964),
                step - 14,
                0.83,
                -0.17,
                1.41,
            )
        else:
            play(LOW, at, bar * 0.82, step - 10, 0.49, -0.1, 1.6)
        if (j % 3 != 1 or pal.balance[BOW] > 0.4) and not (airy and j % 2 == 0):
            play(BOW, at + 0.044, bar * 1.04, step - 3, 0.57, 0.18, 1.41)
        if not (airy and j == 0):
            play(BOW, at + 0.032, bar * 0.99, step + 2, 0.43, -0.31, 1.23)
        if s.mood in ("light", "night") or (not airy and (j + s.version) % 3 != 0):
            play(VOX, at + bar * 0.054, bar * 0.94, step + 4, 0.48, 0.11, 1.19)
            if s.mood == "light":
                play(VOX, at + bar * 0.12, bar * 0.86, step, 0.35, -0.18, 1.11)
        pattern = [(0, 4, 8, 2, 7), (0, 2, 6, 4, 8), (2, 0, 4, 9, 6)][
            (s.version + j) % 3
        ]
        slots = (
            [0.01, 0.344, 0.61, 0.823, 0.937]
            if s.mood == "wonder"
            else [0.04, 0.245, 0.572, 0.712, 0.84]
        )
        count = 5 if s.mood == "wonder" else (2 if j % 3 == 1 or lead == HARP else 3)
        if j == bars - 1:
            count = 1
        if s.mood == "morning" and j % 3 == 0:
            count = 4
        for i in range(count):
            d = step + pattern[i] - (0 if airy or s.mood == "wonder" else 7)
            if i == 0 and j % 2:
                d -= 2
            play(
                HARP,
                at + bar * slots[i],
                bar * 0.63,
                d,
                [0.49, 0.37, 0.31, 0.24, 0.18][i],
                -0.46 + i * 0.19,
            )
        play(DRUM, at + 0.034, 0.95, step % 4 - 2, 0.91, 0.05)
        if s.mood == "night" and j % 3 != 0:
            play(DRUM, at + bar * 0.648, 0.62, 5, 0.37, -0.12)
    # Breaths and held answers; a new contour is derived on each return.
    t = start + min(0.73, 0.18 * seconds)
    j = 0
    while t < end - 0.15:
        cycle, idx = divmod(j, len(line))
        step = line[idx]
        if cycle:
            if cycle % 4 == 1:
                step = step + int(r.choice([-2, 0, 2]))
            elif cycle % 4 == 2:
                step = 12 - line[(idx + 3) % len(line)]
            elif cycle % 4 == 3:
                step = line[-1 - idx] + 2
            if cycle > 3:
                step += int(r.choice([0, -2, 1]))
        actor = lead if (cycle * 2 + idx // 5) % 3 in [0, 2] else reply
        duration = pal.seconds * beats[idx] / 8 * (1 + r.uniform(-0.052, 0.073))
        if end - t < 1.1 * duration:
            step = 7 if step > 4 else 0
        length = 0.88 if idx % 5 != 4 else 0.78
        velocity = [0.82, 0.65, 0.78, 0.69, 0.9][idx % 5]
        # Anchor long tones to the active harmony. Let shorter passing tones breathe.
        bar_index = max(0, min(bars - 1, int(np.searchsorted(ticks, t + 0.07)) - 1))
        root = roots[bar_index]
        if s.mood not in ("night", "wonder") and duration > 1.11:

            def cost(v):
                intervals = [
                    abs(degree(pal, v) - degree(pal, root + k)) % 12 for k in (0, 2, 4)
                ]
                return abs(v - step) + sum(
                    2.6 if it in (1, 11) else 0.47 if it in (2, 10, 6) else 0
                    for it in intervals
                )

            step = min((step, step - 1, step + 1, step - 2, step + 2), key=cost)
        if bar_index == bars - 1 and s.mood != "night":
            step = min((0, 2, 4, 7, 9), key=lambda v: abs(v - step))
        if actor == LOW:
            step -= 7
        if actor == HARP:
            velocity *= 0.66
        if actor == AIR:
            velocity *= 0.77
        if actor == VOX:
            velocity *= 0.92
        play(
            actor,
            t,
            duration * length,
            step,
            velocity,
            -0.08 if actor == lead else 0.26,
            0.86,
            True,
        )
        t += duration
        if idx % 5 == 4:
            t += r.uniform(0.28, 0.61) * pal.seconds
        j += 1
    return notes
