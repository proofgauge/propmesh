"""Offline samples, fixed view height field and three moving geometries."""

import argparse
import csv
import subprocess
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from cartoon import kinds
from surface import build, clip, lit, res, u8, warp

W, H = 1920, 1080
fps = 24
count = 5 * fps
movies = ("panel", "book", "glass", "mosaic")
# center fractions and fraction of original width
details = dict(
    panel=(0.627, 0.317, 0.32),
    book=(0.631, 0.261, 0.32),
    stone=(0.605, 0.615, 0.39),
    glass=(0.317, 0.473, 0.365),
    print=(0.464, 0.381, 0.34),
    mosaic=(0.48, 0.339, 0.32),
)


def crop(pic, k):
    h, w = pic.shape[:2]
    x, y, r = details[k]
    a, b = int((x - r / 2) * w), int((y - r / 2) * h)
    return pic[b : b + int(r * h), a : a + int(r * w)]


def paint(target, pic):
    assert pic.shape == (H, W, 3)
    assert cv2.imwrite(str(target), pic[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


def still(k, kind, folder, out, timings):
    t = perf_counter()
    s = 3 if kind == "whole" else 4
    mat = build(k, folder, s)
    img = lit(mat, 0.57 if k == "panel" else 0.4)
    if kind == "detail":
        img = crop(img, k)
    frame = res(img, W, H)
    timings.append([k, kind, s, 1, round(perf_counter() - t, 4)])
    paint(out / f"{k}-{kind}.jpg", frame)


def normal_pair(mat):
    # moving lamp. keep normals and albedo stationary in the tangent plane
    h, w = mat["nx"].shape
    nx = mat["nx"] + (np.arange(w, dtype="f")[None, :] / w) * 0.52
    ny = mat["ny"] + (np.arange(h, dtype="f")[:, None] / h - 0.41) * 0.31
    weight = mat["shine"].copy()

    def frame(t):
        lx = (0.015 + 0.97 * t) * 0.52
        spec = (1 / (1 + 34 * ((nx - lx) ** 2 + ny**2))) ** 2 * weight
        return res(cv2.add(mat["color"], u8(spec[..., None] * np.array([133, 118, 93], "f"))), W, H)

    return frame


def laying(mat):
    a = mat["tile"]
    h, w = a.shape
    rec = mat["records"]
    x, y = rec[:, 0] / w, rec[:, 1] / h
    # one ordered approach interval per stone. Shadows shrink as the pieces seat.
    r = np.hypot((x - 0.496) * 1.57, y - 0.331) + 0.43 * rec[:, 3] + 0.029 * np.sin(20 * x + 7 * y)
    start = np.empty(len(rec), "f")
    start[np.argsort(r)] = np.linspace(0.013, 0.905, len(r))
    start[0] = 1.5
    board = np.random.default_rng(827).normal(0, 7, (h, w)).astype("f")
    raw = res(board, 104, 58)
    board += cv2.resize(raw, (w, h), interpolation=cv2.INTER_CUBIC) * 17
    board = u8(board[..., None] + np.array([118, 89, 66], "f"))
    pic = lit(mat, 0.56)
    yy, xx = np.indices(a.shape, dtype="f")

    def frame(t):
        p = 1 - clip((t - start) / 0.078)
        p = p * p * (3 - 2 * p)
        # projected displacement along panel normal in an oblique orthographic view
        off = p[a]
        z = off * 7
        m = warp(a, xx - 0.53 * z, yy + z, 0)
        z = p[m] * 7
        im = warp(pic, xx - 0.53 * z, yy + z)
        shadow = warp(off, xx - 4.5, yy - 7)
        light = 1 - 0.29 * (1 - shadow) * shadow * 4
        alpha = clip((1 - p[m]) * 4)
        base = board * (light * (1 - alpha))[..., None]
        return res(u8(base + im * alpha[..., None]), W, H)

    return frame


def book(mat, folder):
    w, h = 1680, 945
    cx, cy = W // 2, (H - h) // 2 + 44
    one = res(lit(mat), w, h)
    two = res(lit(build("book", folder, 2, Path(folder) / "verso.svg")), w, h)
    bottom = one
    rng = np.random.default_rng(17)
    wood = rng.normal(size=(H, 25)).astype("f")
    base = u8(
        cv2.resize(wood, (W, H), interpolation=cv2.INTER_CUBIC)[..., None] * 5
        + np.array([61, 32, 20], "f")
    )
    x0 = cx - w // 2
    cv2.rectangle(base, (x0 - 26, cy - 20), (cx + w // 2 + 26, cy + h + 21), (98, 48, 27), -1)
    for i in range(12):
        g = float(rng.uniform(0.62, 1.03))
        cv2.rectangle(
            base,
            (x0 - 12 + i, cy - 11 + i),
            (cx + w // 2 + 12 - i, cy + h + 12 - i),
            (161 * g, 113 * g, 69 * g),
            -1,
        )
    base[cy : cy + h, x0 : x0 + w] = bottom
    arclen = np.arange(w // 2, dtype="f")

    def frame(t):
        t = float(clip((t - 0.055) / 0.89))
        theta = np.pi * (0.5 - 0.5 * np.cos(t * np.pi))
        # fixed-length developable page, curled more at the fore edge
        angle = theta + np.sin(theta) * (arclen / (w // 2) - 0.46) * 1.2
        z = np.cumsum(np.sin(angle))
        u = cx + np.cumsum(np.cos(angle)) - 0.13 * z
        v = cy - 0.09 * z
        canvas = base.copy()
        if 0.01 < t < 0.99:
            shade = np.ones((W,), dtype="f")
            a = np.clip(np.rint(u + 0.41 * z).astype("i"), 0, W - 1)
            np.minimum.at(shade, a, 1 - 0.42 * np.sin(theta) * (0.78 + 0.22 * np.cos(angle)))
            shade = np.minimum.reduce([np.roll(shade, j) for j in (-2, -1, 0, 1, 2)])
            canvas[cy : cy + h] = u8(canvas[cy : cy + h] * shade[None, :, None])
        # Draw the two visibility runs in depth order as projected strips
        j = int(np.argmax(u))
        for start, end, front in [(0, j + 1, True), (j, len(u), False)]:
            if end - start < 2:
                continue
            order = slice(start, end)
            xp = u[order]
            src = arclen[order]
            if not front:
                xp, src = xp[::-1], src[::-1]
            screen = np.arange(int(np.ceil(xp[0])), int(np.floor(xp[-1])) + 1)
            if not len(screen):
                continue
            s = np.interp(screen, xp, src).astype("f")
            theta_s = np.interp(s, arclen, angle)
            heights = np.interp(s, arclen, v).astype("f")
            xs = w / 2 + s if front else w / 2 - 1 - s
            grid = np.arange(H, dtype="f")[:, None] - heights
            sheet = warp(two, np.broadcast_to(xs, grid.shape), grid)
            light = 0.56 + 0.44 * abs(np.cos(theta_s)) + 0.09 * np.sin(2 * theta_s)
            target = canvas[:, screen[0] : screen[-1] + 1]
            cv2.copyTo(
                u8(sheet * light[None, :, None].astype("f")),
                ((grid >= 0) & (grid < h)).astype("u1"),
                target,
            )
        return cv2.convertScaleAbs(canvas, alpha=0.88)

    return frame


def window(mat):
    # pinhole view with a vertical wall and horizontal floor
    rng = np.random.default_rng(272)
    join = 526
    a = res(lit(mat), 812, 457)
    wall = np.zeros((H, W, 3), "u1")
    y, x = np.indices((join, W), dtype="f")
    for j in range(6):
        for i in range(-1, 10):
            left = i * 238 + (j % 2) * 119
            g = rng.uniform(0.74, 1.03)
            cv2.rectangle(
                wall, (left, j * 93), (left + 235, j * 93 + 89), (82 * g, 70 * g, 57 * g), -1
            )
    noise = cv2.resize(
        rng.normal(0, 7, (198, 641)).astype("f"), (W, join), interpolation=cv2.INTER_CUBIC
    )
    wall[:join] = u8(wall[:join].astype("f") + noise[..., None])
    for pad, c in [(30, (29, 24, 22)), (25, (69, 57, 42)), (16, (37, 32, 24)), (9, (20, 18, 19))]:
        cv2.rectangle(wall, (554 - pad, 33 - pad), (1366 + pad, 490 + pad), c, -1)
    wall[33:490, 554:1366] = a
    y, x = np.indices((H - join, W), dtype="f")
    # floor coordinates. Camera height 1.6, wall distance 6.4
    depth = 6.4 / (1 + y / 398)
    side = (x - 960) * depth / 1592
    floor = 6.4 - depth
    tx = (side + 12) % 1.04
    ty = (floor + 0.21) % 0.82
    joints = np.minimum(np.minimum(tx, 1.04 - tx), np.minimum(ty, 0.82 - ty))
    pat = rng.uniform(0.77, 1.09, (8, 32)).astype("f")
    marble = pat[((floor + 0.21) / 0.82).astype("i"), ((side + 12) / 1.04).astype("i")]
    marble *= 0.70 + 0.3 * clip(joints / 0.009)
    marble *= 0.68 + 0.33 * clip(y / 93)
    marble += rng.normal(0, 0.032, y.shape).astype("f") + 0.043 * np.sin(
        15 * side + 7 * floor + 1.8 * np.sin(18 * side)
    )
    # z on the wall sampled by the reverse light ray
    z = floor * 0.66
    sy = 456 - (z - 0.145) * 249
    bg = marble[..., None] * np.array([74, 66, 59], "f")
    gain = marble * 0.59 * clip(0.94 - np.abs(x - 960) / 2400)
    facet = cv2.resize(
        rng.normal(0, 1.2, (45, 112)).astype("f"), (W, H - join), interpolation=cv2.INTER_CUBIC
    )
    rib = cv2.resize(
        rng.normal(0, 1.4, (46, 123)).astype("f"), (W, H - join), interpolation=cv2.INTER_CUBIC
    )

    def frame(t):
        u = 406 + 249 * (side - (0.068 - 0.136 * t) * floor)
        sky = cv2.remap(a, u + facet, sy + rib, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        wall[join:] = u8(bg + gain[..., None] * sky)
        return wall.copy()

    return frame


def animator(k, folder):
    m = build(k, folder, s=2)
    if k == "book":
        return book(m, folder)
    return dict(panel=normal_pair, mosaic=laying, glass=window)[k](m)


def movie(k, folder, out, timings):
    t = perf_counter()
    show = animator(k, folder)
    timings.append([k, "prepare", 2, 1, round(perf_counter() - t, 4)])
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "fast",
        "-crf",
        "22",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out / f"{k}.mp4"),
    ]
    times = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for j in range(count):
            t = perf_counter()
            a = show(j / (count - 1))
            times.append(perf_counter() - t)
            p.stdin.write(a.tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError(k)
    timings.append([k, "frame", 2, count, round(np.mean(times), 4)])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--drawings", type=Path, default=Path("drawings"))
    p.add_argument("--out", type=Path, default=Path("out"))
    p.add_argument("--only", choices=("still", "movie", "sample"), default=None)
    p.add_argument("kinds", nargs="*", default=list(kinds))
    args = p.parse_args()
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    for k in args.kinds:
        if k not in kinds:
            raise ValueError(k)
        if args.only in (None, "still"):
            for name in ("whole", "detail"):
                still(k, name, args.drawings, out, rows)
        if k in movies:
            if args.only in (None, "movie"):
                movie(k, args.drawings, out, rows)
            if args.only == "sample":
                f = animator(k, args.drawings)
                seq = [res(f(t), 512, 288) for t in (0, 0.27, 0.48, 0.70, 0.92, 1)]
                cv2.imwrite(
                    str(out / f"{k}.jpg"),
                    np.vstack([np.hstack(seq[i : i + 2]) for i in (0, 2, 4)])[:, :, ::-1],
                )
        if rows:
            print(k, rows[-1], flush=True)
            with open(out / ((args.only or "all") + ".csv"), "w", newline="") as file:
                csv.writer(file).writerows(
                    [["kind", "view", "samples_per_unit", "frames", "seconds_per_frame"], *rows]
                )


if __name__ == "__main__":
    main()
