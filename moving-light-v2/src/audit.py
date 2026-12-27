"""Raw and decoded image checks. Each half is evaluated separately."""

from films import *
from collections import deque

GAMMA = np.arange(256, dtype="f") / 255
GAMMA = np.where(GAMMA < 0.04045, GAMMA / 12.92, ((GAMMA + 0.055) / 1.055) ** 2.4)


def decoded(name):
    path = OUT / (name + ".mp4")
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=duration,avg_frame_rate,width,height:frame=pts_time",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    (stream,) = probe["streams"]
    assert stream["width"] == 2 * W and stream["height"] == H
    assert stream["avg_frame_rate"] == "12/1" and float(stream["duration"]) == 5.0
    assert (
        len(probe["frames"]) == N
        and max(
            abs(float(f["pts_time"]) - i / FPS) for i, f in enumerate(probe["frames"])
        )
        < 1.0e-6
    )
    size = H * W * 2 * 3
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(path),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-threads",
            "2",
            "-",
        ],
        stdout=subprocess.PIPE,
    ) as p:
        for i in range(N):
            yield np.frombuffer(p.stdout.read(size), np.uint8).reshape(H, W * 2, 3)
        assert not p.stdout.read(1) and p.wait() == 0


def raw(name):
    return np.memmap(
        WORK / (name + ".rgb"), mode="r", dtype="B", shape=(N, H, W * 2, 3)
    )


def step(rgb):
    r, g, b = np.ascontiguousarray(rgb.transpose(2, 0, 1)).astype(np.int32)
    y = ((54 * r + 183 * g + 19 * b + 128) // 256).astype(np.int16)
    r, g, b = GAMMA[r], GAMMA[g], GAMMA[b]
    return (
        y,
        r * 0.2126 + g * 0.7152 + b * 0.0722,
        r - g - b,
        (r >= 4 * (g + b)) & (r > 0.01),
    )


def inspect(name, kind):
    images = raw(name) if kind == "raw" else decoded(name)
    rows = [[], []]
    old = [None, None]
    first = []
    for i, full in enumerate(images):
        for j, rgb in enumerate([full[:, :W], full[:, W:]]):
            y, l, r, s = step(rgb)
            if not i:
                first.append(y)
            oy, ol, orr, os, dy, dl, dr, rs = (
                old[j] if i else (y, l, r, s, 0, 0, 0, False)
            )
            d = y - oy
            b = l - ol
            a = r - orr
            red = s | os
            # Opposite transitions on either side of the middle frame.
            edge = (abs(d) > 16) & (abs(dy) > 16) & (abs(d + dy) < 5)
            flash = (abs(d) > 32) & (abs(dy) > 32) & ((d > 0) != (dy > 0))
            g = ((b >= 0.1) & (dl <= -0.1) | (b <= -0.1) & (dl >= 0.1)) & (
                np.minimum(ol, l) < 0.8
            )
            z = (
                ((a > 0.0625) & (dr < -0.0625) | (a < -0.0625) & (dr > 0.0625))
                & red
                & rs
            )
            val = float(y.mean())
            mean = float(abs(d).mean())
            row = dict(
                frame=i,
                Y=val,
                linear=float(l.mean()),
                black=float((y < 16).mean()),
                change=float(abs(y - first[j]).mean()),
                mean_abs=mean,
                pct_full=100 * mean / 255,
                pct_step=100 * abs(val - oy.mean()) / max(1.0, oy.mean()),
                relative_abs=100 * mean / max(1.0, oy.mean()),
                pct_linear=100 * float(abs(b.mean())),
                linear_abs=100 * float(abs(b).mean()),
                edge16=float(edge.mean()),
                flash32=float(flash.mean()),
                general=float(g.mean()),
                red=float(z.mean()),
                red_transition=float(((abs(a) > 0.0625) & red).mean()),
                bright_transition=float(
                    ((abs(b) > 0.1) & (np.minimum(ol, l) < 0.8)).mean()
                ),
            )
            rows[j].append(row)
            old[j] = (y, l, r, s, d, b, a, red)
    totals = []
    for side, tab in zip(["before", "after"], rows):
        csvfile(NUM / f"{name}-{side}-{kind}.csv", tab)

        def hi(k):
            return round(float(max(v[k] for v in tab)), 7)

        def count(k, limit=0):
            return sum(v[k] > limit for v in tab)

        def rate(k):
            seq = np.array([v[k] for v in tab])
            # Only ignore variations smaller than a single output code value.
            peaks = []
            for t in range(1, len(seq) - 1):
                q = seq[max(0, t - 3) : t + 4]
                if seq[t] not in [q.min(), q.max()]:
                    continue
                if (
                    min(
                        abs(seq[t] - seq[max(0, t - 3)]),
                        abs(seq[t] - seq[min(N - 1, t + 3)]),
                    )
                    >= 1.0
                ):
                    peaks.append(t)
            return max(sum(i <= j < i + FPS for j in peaks) for i in range(N))

        result = dict(
            name=name,
            side=side,
            kind=kind,
            **{
                k: hi(k)
                for k in [
                    "mean_abs",
                    "pct_full",
                    "pct_step",
                    "relative_abs",
                    "pct_linear",
                    "linear_abs",
                    "edge16",
                    "flash32",
                    "general",
                    "red",
                    "red_transition",
                    "bright_transition",
                    "black",
                ]
            },
            general_events=count("general", 0.001),
            red_events=count("red", 0.001),
            turns_s=rate("Y"),
            net=round(tab[-1]["Y"] - tab[0]["Y"], 4),
            change=round(tab[-1]["change"], 4),
        )
        totals.append(result)
        print(json.dumps(result), flush=True)
    return totals


def guard(rows):
    for r in rows:
        assert r["mean_abs"] <= 4 and r["black"] <= 0.2 and r["change"] > 2, r
        assert r["flash32"] <= 0.001 and r["edge16"] <= 0.0001, r
        assert r["general_events"] == 0 and r["red_events"] == 0 and r["turns_s"] < 3, r
        if r["name"] == "dawn" and r["side"] == "after":
            assert (
                max(
                    r[k]
                    for k in [
                        "pct_full",
                        "pct_step",
                        "relative_abs",
                        "pct_linear",
                        "linear_abs",
                    ]
                )
                < 1
            ), r


if __name__ == "__main__":
    names = sys.argv[1:] or list(TRACKS)
    checks = []
    for name in names:
        for label in ["raw", "decoded"]:
            checks += inspect(name, label)
    if len(names) == len(TRACKS):
        csvfile(NUM / "flashes.csv", checks)
    guard(checks)
