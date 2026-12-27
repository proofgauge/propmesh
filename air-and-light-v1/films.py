"""Static camera studies. Dynamic atmosphere and tracked disturbance."""

import time, subprocess as sp, sys, csv, json
from look import tone
from air import *
from PIL import Image

DEST = ROOT / "work/review"
W = 1280
H = 720
FPS = 24
COUNT = 192
NAMES = ["study", "porch", "lamp", "hearth"]
# Three independent tracks, in metres. Point on an upper body or raised arm.
MOTION = {
    "study": [dict(point=[-0.374, 1.263, 1.383], velocity=[0.46, 0.08, 0], time=3.4)],
    "porch": [
        dict(point=[0.089, 0.776, 1.411], velocity=[-0.58, -0.187, 0], time=3.775)
    ],
    "lamp": [
        dict(point=[-0.478, -0.509, 1.29], velocity=[0.221, 0.12, 0.048], time=3.432)
    ],
}


def write(file, head, rows):
    with open(ROOT / (file + ".csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head.split())
        w.writerows(rows)


def table(k):
    t = time.perf_counter
    a = t()
    m, rgb = load(k)
    setup = t() - a
    states = []
    for level in (0, 0.74):
        c = m.frame(rgb, 3.0, level, actors=MOTION.get(k, []))
        assert level or np.array_equal(c, rgb)
        states.append(c)
        Image.fromarray(tone(c)).save(
            DEST / (k + ("-on" if level else "-off") + ".jpg"),
            quality=96,
            subsampling=0,
        )
    return m, rgb, setup


def film(k, m, rgb, setup):
    t0 = time.perf_counter()
    params = MOTION[k]
    weights = envelope(m, 0, FPS, COUNT, params)
    ramp = float(np.max(np.abs(np.diff(weights, axis=0))))
    assert ramp <= 1 / 6 + 1.0e-6
    seconds = time.perf_counter() - t0
    energy = []
    motion = []
    stats = []
    running = 0.0
    with open(ROOT / "work" / (k + ".rgb"), "wb") as dst:
        old = None
        for i in range(COUNT):
            t = i / FPS
            s = time.perf_counter()
            c = m.frame(rgb, t, actors=params, tint=weights[i])
            running += time.perf_counter() - s
            tone(c).tofile(dst)
            p = m.positions(t, params)
            w = m.energy(p)
            assert np.all(weights[i] <= w + 1.0e-6)
            assert not np.any(weights[i][w == 0])
            x, y, d, _ = m.project(p)
            inside = (d > 0) & (x >= 0) & (x < W) & (y >= 0) & (y < H)
            pick = inside & (weights[i].max(axis=1) > 0.07)
            xy = np.column_stack([x, y])
            step = 0
            if old is not None:
                index = pick & previous
                step = float(
                    np.max(np.linalg.norm((xy - old)[index], axis=1), initial=0)
                )
            swing = np.linalg.norm(m.positions(t) - p, axis=1)
            diff = np.linalg.norm((m.positions(t + 1 / FPS, params) - p) * FPS, axis=1)[
                pick
            ]
            specks = m.particles(t, params, weights[i])
            motion.append(
                [
                    i,
                    step,
                    swing[pick].max(initial=0),
                    np.max(swing),
                    len(diff),
                    np.percentile(diff, 10),
                    np.percentile(diff, 90),
                    np.max(specks[:, 3]),
                    np.sum(weights[i][:, 0]),
                ]
            )
            old = xy
            previous = pick
            if i % 48 == 47:
                print(k, i + 1, flush=True)
    a = np.array(motion)
    assert a[:, 1].max() < 5 and 0.001 < a[:, 2].max() < 0.12 and a[:, 7].max() < 2.2
    write(
        "tests/" + k,
        "i drift_px wake_visible_m wake_all_m in_view speed10_m_s speed90_m_s max_support_px red_sum",
        motion,
    )
    print(k, setup, seconds, running, a.max(axis=0), flush=True)
    sp.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            "1280x720",
            "-pix_fmt",
            "rgb24",
            "-r",
            "24",
            "-i",
            str(ROOT / "work" / (k + ".rgb")),
            "-an",
            "-codec:v",
            "libx264",
            "-crf",
            "12",
            "-threads",
            "4",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(DEST / (k + ".mp4")),
        ],
        check=True,
    )
    write(
        "tests/" + k + "-time",
        "scene init_s envelope_s render_192_s max_step_px max_wake_m max_tint_change",
        [[k, setup, seconds, running, a[:, 1].max(), a[:, 2].max(), ramp]],
    )


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    (ROOT / "tests").mkdir(exist_ok=True)
    for k in sys.argv[1:] or NAMES:
        m, rgb, setup = table(k)
        if k in MOTION:
            film(k, m, rgb, setup)
