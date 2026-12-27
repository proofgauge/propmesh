"""Build relief, pigments, reflectance and tile IDs from the cartoon."""

import math
from pathlib import Path

import cv2
import numpy as np
from cartoon import draw, palette, rgb

cv2.setNumThreads(3)


def clip(a):
    return np.clip(a, 0, 1)


def u8(a):
    return np.clip(a, 0, 255).astype("uint8")


def grad(a, d):
    return cv2.Sobel(a, cv2.CV_32F, 1 - d, d, ksize=3, scale=0.125)


def dist(a):
    return cv2.distanceTransform(a.astype("uint8"), cv2.DIST_L2, 5)


def index(col):
    return list(palette).index(col)


def mask(a, names):
    return np.isin(a, [index(n) for n in names.split()])


def res(a, w, h):
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


def warp(a, u, v, flag=1):
    return cv2.remap(a, u.astype("f"), v.astype("f"), flag, borderMode=cv2.BORDER_REPLICATE)


def tiles(ids, s, rng):
    # lay courses in the field and concentric tesserae around the nimbus
    h, w = ids.shape
    a = np.zeros((h, w), np.int32)
    records = [(0, 0, 0, 0, 0, 0)]
    n = 5.0

    def piece(x, y, angle, rise, run):
        i = max(0, min(int(x * s), w - 1))
        j = max(0, min(int(y * s), h - 1))
        t = rng.normal(0, 0.103)
        angle += t
        c, d = math.cos(angle), math.sin(angle)
        r = run * rng.uniform(0.433, 0.484)
        q = rise * rng.uniform(0.42, 0.472)
        pts = np.array(
            [
                (x + e * c - f * d, y + e * d + f * c)
                for e, f in [
                    (-r * 0.96, -q),
                    (0.87 * r, -q),
                    (r, -0.7 * q),
                    (0.94 * r, q),
                    (-r, q * 0.96),
                ]
            ]
        )
        corners = np.round(s * (pts + rng.normal(0, 0.092, (5, 2)))).astype("i")
        cv2.fillConvexPoly(a, corners, len(records))
        records.append(
            (i, j, ids[j, i], rng.normal(0, 0.098), rng.normal(0, 0.098), rng.uniform(0.79, 1.14))
        )

    for j in range(136):
        for i in range(241):
            x = (i + 0.49 * (j % 2)) * n + 1.4 * math.sin(j * 0.22)
            y = j * n + 1.55 * math.sin(i * 0.16 + j * 0.12)
            if 52 < y < 113 and abs(x - 600) > 213:
                continue
            if (x - 596) ** 2 + (y - 225) ** 2 < 176**2:
                continue
            piece(x, y, 0.037 * math.sin(0.22 * j + 0.12 * i), n, n)
    for u in (0, 815):
        for j in range(22):
            for i in range(139):
                piece(u + i * 2.8 + 1.4 * (j % 2), 54 + 2.8 * j, 0.02, 2.8, 2.8)
    for j in range(56):
        r = (j + 0.5) * 3.15
        m = round(2 * math.pi * r / 3.22)
        for t in range(m):
            angle = (t + 0.5 * (j % 2)) * 2 * math.pi / m
            x = 596 + r * math.cos(angle)
            y = 225 + r * math.sin(angle)
            piece(x, y, angle, 2 * math.pi * r / m, 3.15)
    return a, np.array(records, "f")


def build(kind, folder="drawings", s=3, source=None):
    rng = np.random.default_rng(610)
    ids = draw(source or Path(folder) / f"{kind}.svg", s)
    h, w = ids.shape
    yy, xx = np.indices(ids.shape, dtype="f")
    x = xx / s
    y = yy / s

    def noise(n, ny=None):
        if ny is None:
            ny = n
        return cv2.resize(
            rng.standard_normal((max(2, round(675 / ny)), max(2, round(1200 / n))), dtype="f"),
            (w, h),
            interpolation=cv2.INTER_CUBIC,
        )

    pore = noise(0.44)
    fleck = noise(1.33)
    grain = noise(3)
    wash = noise(24)
    tide = noise(110)
    edge = np.minimum(np.minimum(x, 1200 - x), np.minimum(y, 675 - y))
    ids = warp(
        ids,
        xx + s * (noise(15) * 0.59 + grain * 0.15 + pore * 0.16),
        yy + s * (noise(13) * 0.61 + fleck * 0.23 + pore * 0.17),
        0,
    )
    metal = mask(ids, "ground gold leaf").astype("f")
    ink = ids == index("ink")
    color = rgb[ids].astype("f")
    shine = metal * 0.8
    tile = None
    records = None
    # high-frequency roughness remains stationary in object space
    if kind == "mosaic":
        tile, records = tiles(ids, s, rng)
        tile = warp(tile, xx + 0.36 * pore, yy + 0.37 * fleck, 0)
        ids = records[:, 2].astype("u1")[tile]
        color = rgb[ids].astype("f")
        metal = mask(ids, "ground gold leaf").astype("f")
        pitch = records[:, 3][tile]
        roll = records[:, 4][tile]
        z = (
            0.85
            + (xx - records[:, 0][tile]) * pitch / s
            + (yy - records[:, 1][tile]) * roll / s
            + 0.06 * grain
            + 0.031 * pore
        )
        joints = tile == 0
        # add the hairline seam even where set pieces touch
        joints[:, 1:] |= tile[:, 1:] != tile[:, :-1]
        joints[1:] |= tile[1:] != tile[:-1]
        z = z * clip(0.64 * dist(~joints)) + 0.024 * pore
        shine = (metal + 0.14) * (~joints)
        color *= ((records[:, 5][tile] + 0.027 * fleck + 0.02 * pore) * (1 + 0.03 * wash))[
            ..., None
        ]
        color[joints] = [108, 80, 56] * (
            1 + 0.116 * grain[joints, None] + 0.07 * pore[joints, None]
        )
    elif kind == "panel":
        # vertical wood fibres under bole and leaf, overlaps, scored and punched contours
        fibre = noise(1.6, 217)
        goldlines = np.minimum(np.mod(x + 1.3 * wash, 108), np.mod(y + wash, 108))
        ring = np.hypot(x - 596, y - 225)
        punch = np.minimum(np.abs(ring - 138), np.abs(ring - 149))
        cracks = clip((0.018 - abs(wash + 0.09 * grain + 0.23 * noise(7))) * 94) * clip(1.4 - tide)
        damage = clip(
            (
                grain * 0.28
                + pore * 0.37
                + 0.35 * wash
                + 0.17 * fibre
                + np.maximum(0, 1.28 - edge * 0.048)
                - 1.33
            )
            * 4
        )
        shine = metal * (1 - 0.8 * damage)
        z = (
            0.48 * noise(35)
            + 0.12 * wash
            + 0.05 * grain
            + 0.033 * fibre
            + 0.021 * fleck
            + 0.012 * pore
            + 0.044 * metal
            + 0.048 * (goldlines < 2) * metal
            - 0.084 * clip(1 - punch)
            - 0.145 * cracks
        )
        color *= (
            (0.92 + 0.046 * wash + 0.022 * grain + 0.022 * pore + 0.053 * tide - 0.33 * cracks)
            + metal * 0.088 * (goldlines < 1.8)
        )[..., None]
        color = color * (1 - damage[..., None]) + np.array([119, 52, 24], "f") * damage[..., None]
        color[edge < 8] = [76, 36, 19] * (1 + 0.16 * fibre[edge < 8, None])
    elif kind == "book":
        # hair holes, rulings, rubrication, stretched parchment, edge dirt
        base = ids == index("page")
        weak = clip(pore * 0.22 + fleck * 0.12 + grain * 0.11 - 0.23) * 0.72 * (~base)
        hair = clip((pore - 0.38 * grain - 2.18) * 1.8)
        skin = (
            np.array([245, 220, 174], "f")
            * (
                0.94
                + 0.023 * pore
                + 0.02 * grain
                + 0.018 * wash
                + 0.03 * tide
                - 0.18 * hair
                - 0.028 * noise(0.6, 6)
                - 0.09 * clip(2 - edge / 26)
            )[..., None]
        )
        stain = clip(abs(wash - 1.6) * 17)
        skin *= 1 - 0.063 * (1 - stain[..., None])
        color = np.where(
            base[..., None], skin, color * (1 - weak[..., None]) + skin * weak[..., None]
        )
        color *= (0.95 + 0.035 * pore + 0.038 * wash + 0.042 * grain)[..., None]
        z = 0.1 * tide + 0.03 * grain + 0.011 * pore - 0.02 * hair + 0.14 * metal + 0.012 * (~base)
        if source is not None:  # a finer, scraped guard leaf
            parchment = np.array([220, 194, 149], "f")
            color[base] = 0.29 * color[base] + 0.71 * parchment
            z[base] *= 0.33
        shine = metal
    elif kind == "stone":
        # rounded steps measured from actual cut boundaries, continuous cheeks and drapery
        field = mask(ids, "ground")
        cut = ink | mask(ids, "umber wine")
        outer = dist(~field) / s
        inner = dist(~ink) / s
        roll = clip(outer / 28)
        z = 7 * clip(outer / 8) + 4.1 * np.sqrt(roll) + 6.3 * np.sqrt(clip(inner / 12))
        z += 4.3 * (~field) - 3.3 * cut - 3.6 * ink + 2.2 * metal
        z += clip(1 - ((x - 578) / 92) ** 2 - ((y - 228) / 134) ** 2) * 20
        z += clip(1 - ((x - 560) / 15) ** 2 - ((y - 265) / 27) ** 2) * 9
        z += 4.8 * clip(1 - ((y - 577) / 218) ** 2 - ((x - 601) / 298) ** 2)
        z += 0.18 * grain + 0.089 * fleck + 0.05 * pore + 0.77 * wash
        pocks = clip((0.28 * grain + 0.59 * fleck + 0.43 * pore - 1.48) * 2.2)
        z -= 0.3 * pocks
        z -= 1.8 * np.cos(0.68 * x + 0.33 * y + 0.75 * wash) * clip(dist(field) / 45) * 0.19
        z -= clip(1 - edge / 10) * 8
        z = z.astype("f")
        color = (1 + 0.032 * grain + 0.041 * wash + 0.053 * tide + 0.046 * pore - 0.3 * pocks)[
            ..., None
        ] * np.array([203, 179, 142], "f")
        shine *= 0
    elif kind == "glass":
        # fired paint and soldered lead are opaque, colour lives in transmitted light
        lead = dist(ink) > 0.59 * s
        div = (x > 49) & (x < 1151) & (y > 128) & (y < 622) & (np.hypot(x - 590, y - 231) > 172)
        fused = (
            mask(ids, "ruby scarlet wine terra") * 2
            + mask(ids, "spruce jade mint") * 3
            + mask(ids, "navy lapis sky") * 4
            + mask(ids, "gold leaf ground") * 5
        ).astype("u1")
        lead |= div & (cv2.morphologyEx(fused, cv2.MORPH_GRADIENT, np.ones((8, 8), "u1")) > 0)
        lead |= div & (np.abs(y - 391) < 2.0)
        lead |= (
            (np.minimum(np.abs(x - 600), np.minimum(np.abs(x - 330), np.abs(x - 870))) < 2.7)
            & (y > 128)
            & (y < 622)
            & (np.abs(x - 600) > 90)
        )
        z = 1.8 * wash + 0.28 * grain + 0.048 * fleck + 0.03 * pore + 4 * clip(dist(lead) / 4)
        tint = rgb[ids].astype("f") / 255
        tint = clip((tint - 0.22) * 1.52 + 0.22)
        tint[:, :, 2] += 0.28 * mask(ids, "lapis navy sky")
        tint[:, :, 0] += 0.31 * mask(ids, "wine ruby scarlet")
        tint[:, :, 1] += 0.19 * mask(ids, "spruce jade")
        color = (
            12
            + 236
            * tint
            * (
                1.03
                + 0.13 * wash
                + 0.055 * pore
                + 0.065 * grain
                + 0.047 * noise(1, 12)
                + 0.087 * tide
            )[..., None]
        )
        color[ink] = [21, 13, 19]
        color[lead] = [21, 18, 24]
        shine = lead * 0.28
    elif kind == "print":
        # dark is the part left standing on the block. Cut hatched areas to paper.
        tone = (color @ [0.28, 0.61, 0.11]).astype("f")
        v = y - 225
        u = x - 596
        curve = 0.1 * wash + grain * 0.07 + 0.065 * fleck
        spacing = 3.84
        a = (0.39 * x + y + 10 * np.sin(x * 0.025 + y * 0.011) + curve) % spacing / spacing
        b = (x - 0.38 * y + 0.00038 * v * u + curve) % 4.32 / 4.32
        density = clip((214 - tone) / 231)
        band = (y > 540) & (y < 620) & (x > 184) & (x < 1016)
        kept = ink | (a < density * 0.68) | ((b < (density - 0.35) * 0.81) & ~band)
        kept |= mask(ids, "umber hair wine navy")
        kept |= (a < 0.77 * density) & (np.abs(u) > 130)
        kept[band] = ink[band]
        kept[mask(ids, "linen")] = False
        kept = warp(kept.astype("u1"), xx + pore * 0.35, yy + 0.42 * fleck, 0) > 0
        face = clip(0.16 * grain + 0.16 * fleck + 0.27 * pore - 0.35) * 0.53
        paper = (
            0.97
            + 0.022 * grain
            + 0.02 * wash
            + 0.056 * tide
            + 0.028 * pore
            + 0.032 * noise(0.44, 6)
            - 0.095 * clip(1 - edge / 36)
        )[..., None] * np.array([244, 219, 173], "f")
        color = np.where(
            kept[..., None], np.array([42, 29, 24], "f") + face[..., None] * paper, paper
        )
        z = 0.023 * pore + 0.051 * fleck - 0.068 * kept
        shine *= 0
    else:
        raise KeyError(kind)
    z = z.astype("f")
    nx, ny = -s * grad(z, 0), -s * grad(z, 1)
    inv = 1 / np.sqrt(1 + nx**2 + ny**2)
    nx *= inv
    ny *= inv
    diffuse = clip(0.71 * inv - 0.59 * nx - 0.37 * ny)
    light = 0.64 + 0.45 * diffuse
    if kind == "stone":
        # visibility toward an upper left raking source, with open shade on the return
        shade = np.zeros_like(z)
        for off in [1, 2, 3, 5, 7, 10, 14, 20, 27, 36, 47, 62, 78, 94, 114, 140, 177]:
            oy = round(0.62 * off)
            shade[oy:, off:] = np.maximum(
                shade[oy:, off:],
                clip((z[:-oy, :-off] - z[oy:, off:] - 0.58 * off / s) / (0.7 + 0.09 * off / s)),
            )
        light = (0.39 + 0.81 * diffuse) * (1 - 0.51 * shade)
    if kind == "glass":
        light = 0.955 + 0.15 * diffuse
    if kind == "mosaic":
        light = 0.53 + 0.56 * diffuse
    if kind == "panel":
        light *= 1 - 0.29 * clip(1 - edge / 46)
    if kind == "book":
        light *= (0.39 + 0.65 * clip(abs(x - 600) / 48) ** 0.46) * (1 - 0.15 * clip(1 - edge / 13))
    shade = 0.18 * ((x - 587) / 670) ** 2 + 0.11 * ((y - 268) / 372) ** 2
    albedo = u8(color * (light * (1 - shade))[..., None])
    return dict(
        color=albedo, nx=nx, ny=ny, shine=shine.astype("f"), tile=tile, records=records, z=z
    )


def lit(mat, position=0.41):
    h, w = mat["nx"].shape
    nx = mat["nx"] + (np.arange(w, dtype="f")[None, :] / w - position) * 0.52
    ny = mat["ny"] + (np.arange(h, dtype="f")[:, None] / h - 0.41) * 0.31
    spec = (1 / (1 + 38 * (nx**2 + ny**2))) ** 2 * mat["shine"]
    return u8(mat["color"].astype("f") + spec[..., None] * np.array([108, 98, 67], "f"))
