"""Compose from 3-D groups. The cover and portrait camera rigs share no raster input."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from camera import V, camera, project, rect
from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class Shot:
    yaw: float
    pitch: float
    distance: float
    height: float
    x: float
    y: float
    title: str
    time: float
    # Horizontal cover camera centres. Portrait rig is computed independently.


COVERS = [
    Shot(-4, -4, 5.4, 2.80, 0.61, 0.545, "left", 4.15),
    Shot(24, 6, 4.1, 2.46, 0.283, 0.58, "right", 3.72),
    Shot(-22, -8, 3.05, 1.72, 0.74, 0.69, "left", 4.68),
    Shot(7, 1, 6.5, 4.28, 0.46, 0.566, "corner", 2.65),
    Shot(-33, 4, 4.82, 2.95, 0.341, 0.58, "upright", 3.11),
    Shot(12, -6, 3.8, 2.25, 0.84, 0.598, "line", 4.99),
    Shot(0, -4, 7.0, 3.49, 0.24, 0.596, "edge", 1.11),
    Shot(34, -9, 3.15, 1.66, 0.56, 0.735, "slim", 4.47),
]
# 5 connected framings for one continuous six-second motion.
STORY = [
    (-5, -5, 5.8, 4.74, -0.062),
    (-24, 1, 4.25, 3.87, 0.035),
    (10, -4, 4.2, 3.37, -0.055),
    (28, 4, 3.75, 3.7, 0.038),
    (-3, -6, 6.35, 4.15, -0.048),
]
# Regions reserved for lettering and main-subject framing, in image coordinates.
TEXT = {
    "left": (0.130, 0.463, 0.181, True),
    "right": (0.862, 0.445, 0.182, True),
    "upright": (0.825, 0.56, 0.207, True),
    "corner": (0.244, 0.184, 0.177, False),
    "line": (0.262, 0.525, 0.217, False),
    "edge": (0.734, 0.307, 0.218, False),
    "slim": (0.12, 0.528, 0.213, True),
    "portrait": (0.5, 0.101, 0.069, False),
}
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"


def tags(arrays, labels):
    points, f, _, k = arrays
    return points[np.unique(f[np.isin(k, labels)])]


def limits(arrays, cam, size):
    return {
        key: rect(project(tags(arrays, group), cam, size))
        for key, group in (
            ("body", [1, 2, 3]),
            ("head", [2]),
            ("hands", [3]),
            ("tool", [4]),
            ("whole", [1, 2, 3, 4]),
        )
    }


def validate(spec):
    if type(spec.get("female")) is not bool:
        raise ValueError("Explicit face protection flag required")
    w = spec["words"]
    if (
        not isinstance(w, list)
        or not 1 <= len(w) <= 3
        or not all(isinstance(x, str) and x and len(x.split()) == 1 and x == x.strip() for x in w)
    ):
        raise ValueError("1–3 approved title words required")
    if any(k in spec for k in ("overlay", "replace", "extra")):
        raise ValueError("No additional objects")


def fit(g, target, s, size, protected=False):
    if protected and s.yaw > 12:
        raise ValueError("Portrait view not permitted")
    # Make two projections. Change both the magnification and the optical shift.
    a = camera(target, s.yaw, s.pitch, s.distance, s.height, (s.x, s.y), size)
    xs = 0.047 if s.title == "portrait" else 0.015
    if s.title == "portrait":
        left, top, right, bottom = xs, 0.181, 1 - xs, 0.735
        group = tags(g, [1, 2, 3, 4])
    else:
        left, top, right, bottom = 0.021, 0.057, 0.979, 0.952
        if s.title in ("left", "slim"):
            left = 0.212
        if s.title in ("right", "upright"):
            right = 0.746
        if s.title == "line":
            left = 0.495
        if s.title == "edge":
            right = 0.521
        if s.title == "corner":
            top = 0.321
        group = tags(g, [2, 3] if s.height < 2 else [1, 2, 3, 4])
    x0, y0, x1, y1 = rect(project(group, a, size))
    head = rect(project(tags(g, [2]), a, size))
    ratio = min(
        1,
        (right - left) / (x1 - x0),
        (bottom - top) / (y1 - y0),
        (0.14 / (head[3] - head[1])) if protected else 1,
    )
    a[4, 0] *= ratio
    x0, y0, x1, y1 = rect(project(group, a, size))
    shift = V([np.clip(0, left - x0, right - x1), np.clip(0, top - y0, bottom - y1)])
    a[4, 1:] += shift * size
    return a


def reel(scene, size, fps=24):
    """Fit a single, smooth camera to the complete swept volume of each shot."""
    n = round(6 * fps)
    validate(scene.person)
    offset = V([0.173, -0.12 if not scene.water else 0.25, 0.0])
    for i, (yaw, pitch, distance, height, x) in enumerate(STORY):
        if scene.person["female"]:
            yaw = -abs(yaw)
        turn = 1 if i % 2 == 0 else -1
        shots = []
        factor = 1.0
        frame_range = range(round(i * n / 5), round((i + 1) * n / 5))
        for j in frame_range:
            t = j / fps
            u = (j - frame_range.start) / len(frame_range)
            g, target = scene.subject(t, offset)
            cam = camera(
                target,
                yaw + turn * (u - 0.5) * 4,
                pitch,
                distance + 0.21 * (1 - u),
                height * (1.03 - 0.06 * u),
                (0.5, 0.47),
                size,
            )
            box = limits(g, cam, size)
            shots.append((j, g, cam, box))
        # A single solution for all samples; no frame-by-frame zoom or chase.
        while True:
            low = np.array([-1.0, -1.0])
            hi = -low
            for _, _, _, box in shots:
                w = box["whole"].reshape(2, 2) - [0.5, 0.47]
                low = np.maximum(low, [0.034, 0.201] - w[0] * factor)
                hi = np.minimum(hi, [0.966, 0.731] - w[1] * factor)
                for key in ("body", "head"):
                    b = box[key]
                    mid = ((b[0] + b[2]) * 0.5 - 0.5) * factor
                    low[0] = max(low[0], 0.35 - mid)
                    hi[0] = min(hi[0], 0.65 - mid)
                if scene.person["female"] and (box["head"][3] - box["head"][1]) * factor > 0.14:
                    hi[0] = -2
            if np.all(hi >= low):
                break
            factor *= 0.975
            if factor < 0.22:
                raise ValueError("Rejected framing")
        anchor = np.clip([0.5 + x, 0.477], low, hi)
        for j, g, cam, _ in shots:
            cam[4, 0] *= factor
            cam[4, 1:] = anchor * size
            yield j, g, cam, offset, i


def cover(scene, i, size):
    s = COVERS[i]
    if scene.person["female"]:
        from dataclasses import replace

        s = replace(s, yaw=-abs(s.yaw))
    g, target = scene.subject(s.time, [0, 0, 0])
    return g, fit(g, target, s, size, scene.person["female"]), s


def caption(person, width):
    s = "".join(person["words"])
    return "舟こぎ" if width == 160 and s == "舟漕ぎ" else s


def lum(c):
    a = V(c).astype(float) / 255
    return np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92) @ V(
        [0.2126, 0.7152, 0.0722]
    )


@lru_cache(128)
def lettering(size, text, layout, font=FONT):
    w, h = size
    x, y, em, vert = TEXT[layout]
    n = len(text)
    if n > 8:
        raise ValueError("Use a short caption or extend the layout")
    s = round(min(em * h, (h * 0.717 if vert else w * (0.67 if layout == "portrait" else 0.4)) / n))
    face = ImageFont.truetype(str(font), s, index=0)
    mask = Image.new("L", (w, h))
    draw = ImageDraw.Draw(mask)
    for i, c in enumerate(text):
        dt = (i - (n - 1) / 2) * s * 1.079
        x0, y0, x1, y1 = draw.textbbox((0, 0), c, font=face)
        px = round(w * x - (x0 + x1) / 2 + (0 if vert else dt))
        py = round(h * y - (y0 + y1) / 2 + (dt if vert else 0))
        if min(px + x0, py + y0) < 2 or px + x1 > w - 2 or py + y1 > h - 2:
            raise ValueError("Overlong caption")
        draw.text((px, py), c, font=face, fill=255, stroke_width=max(0, round(0.009 * s)))
    left, top, right, bottom = mask.getbbox()
    if vert:
        z = right + round(0.15 * s)
        draw.rectangle((z, top, z + max(0, s // 65), bottom), fill=255)
    else:
        z = bottom + round(s * 0.18)
        draw.rectangle((left, z, right, z + max(0, s // 65)), fill=255)
    u, v = np.ogrid[:h, :w]
    pad = np.maximum(np.maximum(left - v, v - right), 0) / s
    rise = np.maximum(np.maximum(top - u, u - bottom), 0) / s
    amount = np.maximum(np.hypot(pad, rise) - 0.24, 0)
    falloff = max(0.57, (0.42 * w if vert else 0.29 * h) / s)
    if layout == "portrait":
        falloff = 1.95
    alpha = np.clip(1 - amount / falloff, 0, 1)
    alpha = (alpha * alpha * (3 - 2 * alpha) * 0.855).astype("f")
    return V(mask), alpha


def label(scene, rgb, ids, layout):
    validate(scene.person)
    h, w = ids.shape
    text = caption(scene.person, w)
    m, a = lettering((w, h), text, layout, FONT.replace("Serif", "Sans") if w <= 160 else FONT)
    if np.any(np.isin(ids[m > 0], [1, 2, 3, 4])):
        raise ValueError("Overlaps foreground")
    out = rgb.copy()
    idx = a > 0.0001
    out[idx] = rgb[idx] * (1 - a[idx, None]) + V([9, 18, 25]) * a[idx, None]
    ink = V([255, 243, 211])
    on = m > 0
    bg = out[on]
    out[on] = np.rint(bg + (ink - bg) * (m[on, None] / 255))
    contrast = (float(lum(ink)) + 0.05) / (lum(bg).max() + 0.05)
    if contrast <= 4.5:
        raise ValueError("contrast")
    return Image.fromarray(out), contrast
