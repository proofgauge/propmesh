"""Generate paired timing controls, local test sounds and a long H.264 clip."""

import csv, math, random, subprocess as sp, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from math import sin, cos, pi

W, H, F = 448, 252, 24
INK = (33, 45, 53)
palette = [
    (94, 149, 146),
    (191, 116, 64),
    (95, 117, 160),
    (178, 146, 71),
    (144, 83, 77),
]


def table(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def prepare(i, bad, seed):
    rng = random.Random(10000 * seed + i)
    length = 120 if i < 5 else 44
    at = rng.choice([8, 12, 16]) if length < 100 else 12 + i * 15
    mode = i % 5
    spans = [(at, at + 20)]
    if length >= 100:
        spans.append((88 if at <= 57 else 16, 112 if at <= 57 else 36))
    shots = []
    words = []
    states = []
    for start in range(0, length, 4):
        held = next((a for a, b in spans if a <= start < b), None)
        kind = (mode if held == at else (mode + 1) % 5) if bad and held != None else -1
        # An active long shot with changing products is a negative control.
        long_take = not bad and mode == 2 and held != None
        static_panel = not bad and mode == 0 and start % 16 == 8
        fixed = kind in (0, 1, 2, 3) or long_take
        source = (held if fixed else start) // 4
        angle = (source * 3 + i + seed - 3) % 5
        x = [105, 218, 332, 155, 279][angle]
        place = (source // 2 + i) % 7
        item = (source if kind in (0, 1, 2) else start // 4) + seed * 100
        label = "L" + str(item) if item % 3 == 1 else ""
        aid = f"P{(i+source//3)%4}"
        thing = f"K{item}"
        roi = f"{(x-80)/W:.5f},0.09,{160/W:.5f},0.76"
        shots.append(
            dict(
                start=start,
                end=start + 4,
                place=f"R{place}",
                people=aid,
                objects=thing,
                labels=label,
                layout=f"C{angle}",
                boxes=roi,
            )
        )
        n = rng.choice([5, 6, 7, 9])
        cue = start + 0.45
        # Timing-only cues. No dialogue or external recording.
        words.append(
            dict(
                start=cue,
                end=round(cue + (1.17 if kind == 4 else 2.72), 2),
                items=("absent" + str(item) if kind == 4 else thing),
                units=(17 if kind == 4 else n),
            )
        )
        states.append((x, angle, place, item, kind, static_panel))
    return shots, words, states, spans, mode


def box(d, x, y, s, c):
    top = tuple(min(255, k + 42) for k in c)
    side = tuple(round(k * 0.59) for k in c)
    d.rectangle((x - s, y - s, x + s, y + s), c, outline=INK)
    d.polygon(
        [
            (x - s, y - s),
            (x - s + 6, y - s - 5),
            (x + s + 6, y - s - 5),
            (x + s, y - s),
        ],
        top,
        outline=INK,
    )
    d.polygon(
        [
            (x + s, y - s),
            (x + s + 6, y - s - 5),
            (x + s + 6, y + s - 5),
            (x + s, y + s),
        ],
        side,
        outline=INK,
    )
    d.line((x - 3, y - s, x - 3, y + s), top, 3)


def base(state):
    x, angle, place, item, kind, _ = state
    im = Image.new("RGB", (W, H), (190 - 6 * place, 166 + 3 * place, 134 + 4 * place))
    d = ImageDraw.Draw(im)
    for j in range(0, 450, 58):
        d.rectangle((j, 0, j + 6, H), (119, 102, 83))
    shelf = 266 if x < 215 else 24
    d.rectangle((shelf, 30, shelf + 149, 198), INK)
    for j in range(3):
        for n in range(4):
            box(d, shelf + 18 + n * 35, 59 + j * 49, 12, palette[(place + n + j) % 5])
        d.rectangle((shelf, 74 + 49 * j, shelf + 151, 80 + 49 * j), (123, 83, 54))
    d.rectangle((0, 191, W, H), (91, 65, 45))
    d.rectangle((0, 195, W, 202), (146, 100, 55))
    d.rectangle((0, 0, W, 12), INK)
    return im


def frame(bg, state, time, phase):
    x, angle, place, item, kind, static = state
    t = 0 if kind in (0, 1) or static else time
    a = 2 * pi * t * (0.31 + 0.035 * angle) + phase
    cx = x + (0 if kind == 3 else int(23 * sin(a)))
    cy = 135 + (0 if kind == 3 else int(4 * sin(2 * a)))
    im = bg.copy()
    d = ImageDraw.Draw(im)
    cloth = palette[(place + angle) % 5]
    skin = (186, 121, 80)
    d.polygon(
        [(cx - 31, cy - 22), (cx + 30, cy - 22), (cx + 42, 190), (cx - 42, 190)],
        cloth,
        INK,
    )
    d.rectangle((cx - 8, cy - 39, cx + 8, cy - 18), skin)
    d.ellipse((cx - 24, cy - 70, cx + 24, cy - 21), skin, INK)
    d.pieslice((cx - 25, cy - 76, cx + 25, cy - 29), 167, 354, INK)
    for sign in [-1, 1]:
        d.ellipse((cx + sign * 10 - 2, cy - 48, cx + sign * 10 + 2, cy - 44), INK)
    d.line((cx - 5, cy - 33, cx + 7, cy - 34), INK, 2)
    for sign in [-1, 1]:
        theta = 0.33 * sin(a * 1.4 + sign) if kind != 3 else 0
        shoulder = (cx + sign * 24, cy - 13)
        elbow = (cx + sign * 40, cy + 15)
        hand = (cx + sign * int(14 + 24 * theta), cy + 26 + int(24 * theta))
        d.line([shoulder, elbow, hand], INK, 14)
        d.line([shoulder, elbow, hand], cloth, 11)
        d.ellipse((hand[0] - 6, hand[1] - 6, hand[0] + 6, hand[1] + 6), skin)
    px = (340 if x < 215 else 92) + int(52 * sin(t * 2.42 + phase))
    box(d, px, 195, 23, palette[item % 5])
    if item % 3 == 1:
        d.rounded_rectangle((px - 19, 188, px + 19, 204), 3, (246, 225, 180))
        d.text((px - 16, 189), "L" + str(item), INK, font_size=10)
    if kind == 1:
        shift = round(19 * sin(0.87 * time))
        im = im.point([min(255, max(0, k + shift)) for k in range(256)] * 3)
    return im


def tones(path, duration, states, words, seed, silent):
    rate = 12000
    rng = np.random.default_rng(seed)
    # Calibrated noise beds and pulses. No sampled audio or musical phrases.
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "NONE"))
        t = np.arange(rate * 4) / rate
        for i, (state, row) in enumerate(zip(states, words, strict=True)):
            noise = rng.standard_normal(len(t))
            steps = int(row["units"])
            v = t - 0.45
            z = v * steps / (row["end"] - row["start"])
            env = np.maximum(0, np.sin(pi * (z % 1))) ** 4 * ((z >= 0) & (z < steps))
            bed = 0.038 * np.sin(2 * pi * (188 if (i // 3) % 2 else 532) * t)
            audio = (
                bed
                + 0.006 * noise
                + 0.097 * env * np.sin(2 * pi * 316 * t + 0.18 * sin(i))
            )
            if silent or state[4] == 0 or i % 11 == 4:
                audio *= 0
            audio *= np.minimum(1, np.minimum(t, 4 - t) * 70)
            f.writeframes((audio * 32767).astype("<i2").tobytes())


def one(root, i, bad, seed):
    shots, words, states, spans, mode = prepare(i, bad, seed)
    out = root / f"clip-{2*i+int(bad):02d}"
    out.mkdir(exist_ok=True, parents=True)
    table(out / "scenes.csv", shots)
    table(out / "cues.csv", words)
    duration = shots[-1]["end"]
    tones(
        out / "signal.wav", duration, states, words, seed + i, (i % 7 == 5 and not bad)
    )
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
        f"{W}x{H}",
        "-r",
        str(F),
        "-i",
        "-",
        "-i",
        str(out / "signal.wav"),
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "48k",
        str(out / "view.mp4"),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for j, state in enumerate(states):
            bg = base(state)
            for k in range(4 * F):
                time = 4 * j + k / F
                proc.stdin.write(
                    frame(bg, state, time, 0.31 * seed + 0.59 * i).tobytes()
                )
        proc.stdin.close()
        assert proc.wait() == 0
    return dict(
        clip=out.name,
        issue=(
            ["hold", "lighting", "repeat", "presenter", "mismatch"][mode]
            if bad
            else "control"
        ),
        start=4 * math.ceil(spans[0][0] / 4) if bad else 0,
        end=4 * math.ceil(spans[0][1] / 4) if bad else 0,
    )


def long_case(root):
    # A continuous 1,200 s time base. Repeat an encoded 120 s control ten times.
    src = root / "clip-00"
    out = root / "long"
    out.mkdir(exist_ok=True)
    for name in ["scenes.csv", "cues.csv"]:
        with open(src / name) as f:
            rows = list(csv.DictReader(f))
        table(
            out / name,
            [
                dict(
                    row,
                    start=float(row["start"]) + 120 * n,
                    end=float(row["end"]) + 120 * n,
                )
                for n in range(10)
                for row in rows
            ],
        )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(src / "view.mp4"),
            "-vf",
            "scale=1280:720:flags=neighbor",
            "-an",
            "-threads",
            "3",
            "-c:v",
            "libx264",
            "-g",
            "48",
            "-bf",
            "0",
            "-preset",
            "ultrafast",
            "-crf",
            "18",
            str(out / "block.mp4"),
        ],
        check=True,
    )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-stream_loop",
            "9",
            "-i",
            str(out / "block.mp4"),
            "-stream_loop",
            "9",
            "-i",
            str(src / "signal.wav"),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-t",
            "1200",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "48k",
            str(out / "view.mp4"),
        ],
        check=True,
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    rows = []
    for i in range(20):
        for bad in [False, True]:
            rows.append(one(root, i, bad, seed))
        print("pair", i, flush=True)
    table(root / "expected.csv", rows)
    if "long" in sys.argv[3:]:
        long_case(root)
