"""Deterministic studio renders and examples. Build libpaper.so first."""

import argparse
import ctypes as ct
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from geometry import V, Z, grid, unit, xyz
from letters import Lettering, prepare
from objects import DEFAULTS, letter_points, make, pen
from surface import AREAS, SIZE

HERE = Path(__file__).resolve().parent
P = ct.c_void_p
I = ct.c_int


@lru_cache(None)
def native():
    fn = ct.CDLL(str(HERE / "libpaper.so")).render
    fn.argtypes = [P, I, P, I, P, P, P, I, I, I, I, P]
    fn.restype = I
    return fn


def render(
    sc, focus, span, eye=(0.12, -0.68, 1.26), width=1440, aa=2, rays=9, progress=1
):
    height = width * 5 // 8
    u, v = grid(1, 1)
    sc.panel(
        "Table", "desk", xyz(1800 * (u - 0.5), 1800 * (0.5 - v), -0.14), (9.75, 6.5)
    )
    mats = list(dict.fromkeys(p.mat for p in sc.parts))
    info = np.zeros((len(mats), 5), dtype="f")
    offset = 0
    for i, m in enumerate(mats):
        h, w = m.color.shape[:2]
        info.view("i")[i, :3] = [offset, w, h]
        info[i, 3:] = m.roughness, m.metallic
        offset += w * h * 6
    atlas = np.empty(offset, "uint8")
    for i, m in enumerate(mats):
        pos = info.view("i")[i, 0]
        tex = atlas[pos : pos + m.color.size * 2].reshape(-1, 6)
        tex[:, :3] = m.at(progress).reshape(-1, 3)
        tex[:, 3:] = m.normal.reshape(-1, 3)
    vertices = []
    faces = []
    start = 0
    for p in sc.parts:
        vertices.append(
            np.column_stack((p.p, p.n, p.t, p.uv, np.full(len(p.p), mats.index(p.mat))))
        )
        faces.append(p.f + start)
        start += len(p.p)
    sc.parts.pop()
    vert = np.concatenate(vertices).astype("f")
    idx = np.concatenate(faces).astype("i")
    forward = unit(-V(eye))
    right = unit(np.cross(forward, Z))
    scale = span / width
    cfg = V(
        [
            focus - forward * span * 1.61,
            forward * span * 1.61,
            right * scale,
            np.cross(right, forward) * scale,
        ],
        dtype="f",
    )
    rgb = np.empty((height, width, 3), "uint8")
    status = native()(
        vert.ctypes.data,
        len(vert),
        idx.ctypes.data,
        len(idx),
        info.ctypes.data,
        atlas.ctypes.data,
        cfg.ctypes.data,
        width,
        height,
        aa,
        rays,
        rgb.ctypes.data,
    )
    if status:
        raise RuntimeError("Renderer failed " + str(status))
    return Image.fromarray(rgb)


@lru_cache(None)
def sample(k, proof=None):
    if k == "tools":
        return (), None
    lang, style = DEFAULTS[k]
    data = (HERE / "samples" / ((proof or k) + ".txt")).read_bytes().decode("utf8")
    return tuple(prepare(data, lang, style)), style


FAR = {
    "papyrus": 557,
    "skin": 534,
    "letter": 342,
    "wax": 292,
    "sherd": 198,
    "codex": 461,
    "tools": 361,
    "sealed": 321,
}
NEAR = {
    "papyrus": ((-116, 68, 4), 184),
    "skin": ((-88, 32, 4), 219),
    "letter": ((-38, 37, 4), 156),
    "wax": ((-39, 28, 9), 123),
    "sherd": ((-9, -4, 22), 107),
    "codex": ((62, 23, 26), 154),
    "tools": ((66, 18, 11), 177),
    "sealed": ((0, 0, 20), 81),
}


def still(k, near=False, proof=None, **opts):
    kind = "letter" if k == "sealed" else k
    sc = make(kind, *sample(kind, proof), sealed=k == "sealed")
    if proof:
        return render(sc, (0, 0, 6), FAR[k] * 0.927, (0, -0.007, 1), **opts)
    if near:
        return render(sc, *NEAR[k], (0.29, -0.88, 0.72), **opts)
    return render(
        sc, (0, 0, 17 if k == "codex" else 8), FAR[k], (0.113, -0.608, 1.38), **opts
    )


@lru_cache(None)
def handwriting():
    pages, style = sample("letter", "nib")
    return Lettering(pages[0], style, 73, *SIZE["letter"], AREAS["letter"])


def frame(action, t, **opts):
    s = np.clip((t - 0.055) / 0.89, 0, 1)
    ease = s * s * (3 - 2 * s)
    if action == "turn":
        sc = make("codex", *sample("codex"), turn=ease)
        return render(sc, (0, 0, 64), 556, (-0.24, -0.91, 1.35), **opts)
    if action == "open":
        sc = make(
            "papyrus",
            *sample("papyrus"),
            opening=0.06 + 0.94 * ease,
            offset=0.24 + 0.26 * ease,
        )
        return render(sc, (0, 0, 7), 563, (-0.14, -0.65, 1.32), **opts)
    sc = make("letter", *sample("letter", "nib"))
    h = handwriting()
    # Allocate real travel time for lifted nibs. Keep the ink clock
    # stationary while travelling between two separate strokes.
    cost = np.array([np.linalg.norm(b - a) for a, b, *_ in h.strokes])
    gap = np.array(
        [0.0] + [np.linalg.norm(b[0] - a[1]) for a, b in zip(h.strokes, h.strokes[1:])]
    )
    gap[gap < 2] = 0
    end = np.cumsum(cost + gap * 0.56)
    tick = s * end[-1]
    index = min(len(end) - 1, int(np.searchsorted(end, tick)))
    phase = (tick - end[index] + cost[index]) / cost[index]
    f = index + max(0.0, phase)
    a, b, *_ = h.strokes[min(int(f), len(h.strokes) - 1)]
    coords = (a + (b - a) * (f - int(f))) if s < 1 else b
    lift = 0.0
    if phase < 0 and gap[index] > 0:
        q = np.clip(1 + phase * cost[index] / (0.56 * gap[index]), 0, 1)
        coords = h.strokes[index - 1][1] * (1 - q) + a * q
        lift = 4.6 * np.sin(q * np.pi)
    u, v = coords / [h.w, h.h]
    pt = letter_points(u, v, 2, 0.47)
    pt[2] += lift + max(0, t - 0.94) * 143 + max(0, 0.055 - t) * 121
    pen(sc, pt)
    return render(
        sc, (-5, 39, 3), 207, (0.048, -0.644, 1.41), progress=f / len(h.strokes), **opts
    )


def video(action, dest):
    width = 960
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{width * 5 // 8}",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        str(dest / (action + ".mp4")),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for i in range(96):
            img = frame(action, i / 95, width=width, aa=1, rays=6)
            p.stdin.write(img.tobytes())
            if i % 16 == 0:
                print(action, i, flush=True)
    if p.returncode:
        raise RuntimeError(action)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "items",
        nargs="*",
        choices=[*FAR, "proof", "open", "turn", "write", "all"],
        default=["all"],
    )
    args = parser.parse_args()
    dest = args.out
    dest.mkdir(parents=True, exist_ok=True)
    for k in (
        [*FAR, "proof", "open", "turn", "write"] if "all" in args.items else args.items
    ):
        print(k, flush=True)
        if k in FAR:
            for near in (False, True):
                still(k, near).save(
                    dest / (k + ("-near" if near else "-far") + ".jpg"),
                    quality=95,
                    subsampling=0,
                )
        elif k == "proof":
            for lang, kind in [("grc", "papyrus"), ("he", "skin"), ("la", "letter")]:
                still(kind, proof=lang).save(
                    dest / (lang + ".jpg"), quality=96, subsampling=0
                )
        else:
            video(k, dest)


if __name__ == "__main__":
    main()
