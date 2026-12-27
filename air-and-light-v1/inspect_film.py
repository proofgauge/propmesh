"""Measure every RGB source frame and every decoded frame, including red reversals."""

from films import *
from collections import deque


def cycles(v):
    low = high = v[0]
    rising = np.zeros_like(v[0])
    swings = []
    for x in v:
        up = (x >= low + 0.10) & (rising <= 0)
        down = (x <= high - 0.10) & (rising >= 0)
        rising = np.where(up, 1, np.where(down, -1, rising))
        swings.append(up | down)
        low = np.where(up, x, np.minimum(low, x))
        high = np.where(down, x, np.maximum(high, x))
    return max(
        int(np.max(np.sum(swings[j : j + FPS], 0))) // 2 for j in range(COUNT - FPS + 1)
    )


def check(k, encoded):
    source = DEST / (k + ".mp4")
    if encoded:
        info = json.loads(
            sp.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=duration,width,height,avg_frame_rate:frame=best_effort_timestamp_time",
                    "-of",
                    "json",
                    str(source),
                ]
            )
        )
        s = info["streams"][0]
        assert (
            s["width"] == W
            and s["height"] == H
            and s["avg_frame_rate"] == "24/1"
            and float(s["duration"]) == 8
        )
        assert (
            np.max(
                abs(
                    np.array(
                        [float(x["best_effort_timestamp_time"]) for x in info["frames"]]
                    )
                    - np.arange(COUNT) / FPS
                )
            )
            < 1.0e-6
        )
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "3",
            "-i",
            str(source),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    else:
        cmd = ["cat", str(ROOT / "work" / (k + ".rgb"))]
    tag = k + ("-mp4" if encoded else "-rgb")
    lut = np.arange(256, dtype="f") / 255.0
    lut = np.where(lut < 0.04045, lut / 12.92, ((lut + 0.055) / 1.055) ** 2.4)
    buffer = deque(maxlen=8)
    data = []
    blocks = []
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        for i in range(COUNT):
            rgb = np.frombuffer(p.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
            r, g, b = [lut[rgb[:, :, j]] for j in range(3)]
            lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
            red = r - g - b
            sat = r >= 0.80 * (r + g + b)
            blocks.append(
                np.r_[
                    lum.mean(), lum.reshape(8, H // 8, 8, W // 8).mean((1, 3)).ravel()
                ]
            )
            if i == 0:
                prev = lum
                old = red
                hot = sat
            delta = lum - prev
            dir = np.zeros(lum.shape, "i1")
            dir[delta >= 0.10] = 1
            dir[delta <= -0.10] = -1
            stress = (sat | hot) & (np.abs(red - old) > 0.0625)
            dir[stress] = np.sign((red - old)[stress])
            reversed = np.zeros_like(lum, bool)
            for d in buffer:
                reversed |= d * dir < 0
            adjacent = (buffer[-1] * dir < 0).mean() if buffer else 0.0
            data.append(
                [
                    i,
                    lum.mean(),
                    np.abs(delta).mean(),
                    abs(delta.mean()),
                    reversed.mean(),
                    adjacent,
                ]
            )
            buffer.append(dir)
            prev = lum
            old = red
            hot = sat
        assert not p.stdout.read(1)
    assert p.returncode == 0
    write("tests/" + tag, "i linear_y abs_change full_change opposite8 opposite1", data)
    a = np.array(data)
    flashes = (a[:, 4] >= 0.005).sum()
    jumps = ((a[:, 5] >= 0.005) | (a[:, 2] >= 0.06)).sum()
    score = [tag, len(a), *a[:, 2:].max(0), cycles(np.asarray(blocks)), flashes, jumps]
    print(*score, flush=True)
    assert flashes == jumps == 0 and score[-3] < 3
    return score


if __name__ == "__main__":
    results = [check(k, encoded) for k in MOTION for encoded in (False, True)]
    write(
        "movies",
        "test n max_abs max_full opposite8 opposite1 max_cycles_per_s flashes jumps",
        results,
    )
