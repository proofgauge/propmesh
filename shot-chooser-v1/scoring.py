"""Raw evidence from a camera pass, in display RGB. Metrics are heuristics, not gaze measurements."""

import math

import numpy as np
from composition import MOODS, norm_angle
from optics import anchors, project


def sat(f):
    return min(1.0, max(0.0, float(f)))


def measure(stage, camera, image):
    rgb, ids, z = image
    height, width = ids.shape
    lead = ids == stage.lead
    if lead.sum() < 12:
        return None
    yy, xx = np.nonzero(lead)
    x0, x1, y0, y1 = xx.min(), xx.max(), yy.min(), yy.max()
    locs = project(camera, stage.points)
    head = locs[3]

    # Reject an isolated limb or an occluded face/torso even for a secondary silhouette.
    def visible(point, k):
        x, y = np.rint(point[:2] * [width, height]).astype(int)
        return (
            point[2] > 0.14
            and 0 <= x < width
            and 0 <= y < height
            and (ids[max(0, y - 2) : y + 3, max(0, x - 2) : x + 3] == k).any()
        )

    if not visible(head, stage.lead) or not visible(locs[2], stage.lead):
        return None
    if not all(
        visible(project(camera, anchors(p)[3]), i + 1) for i, p in enumerate(stage.row["people"])
    ):
        return None
    if (y1 - y0) / height < 0.13:
        return None
    if (x0 <= 0 or x1 >= width - 1) and (x1 - x0) / width < 0.2:
        return None
    y, x = np.ogrid[:height, :width]
    around = (
        (x >= x0 - (x1 - x0) * 0.68)
        & (x < x1 + (x1 - x0) * 0.68)
        & (y >= y0 - 0.09 * height)
        & (y <= y1 + 0.07 * height)
        & ~lead
    )
    if around.sum() < 16:
        return None
    img = rgb.astype("f") / 255
    light = img @ np.array([0.2126, 0.7152, 0.0722], dtype="f")
    centre = float(light[lead].mean())
    bg = float(light[around].mean())
    lum = centre - bg
    fgcol = img[lead].mean(0)
    bgcol = img[around].mean(0)
    chroma = float(np.linalg.norm((fgcol - centre) - (bgcol - bg)))
    edge = []
    for left, right in [(np.s_[:, 1:], np.s_[:, :-1]), (np.s_[1:, :], np.s_[:-1, :])]:
        mask = lead[left] ^ lead[right]
        if mask.any():
            edge.append(abs(light[left][mask] - light[right][mask]))
    outline = float(np.concatenate(edge).mean()) if edge else 0.0
    salience = (
        0.38 * sat(abs(lum) / 0.247) + 0.236 * sat(chroma / 0.184) + 0.384 * sat(outline / 0.267)
    )
    # Local gradients serve both the mass calculation and the tangent test.
    gy, gx = np.gradient(light)
    grad = np.hypot(gx, gy)
    mass = abs(light - float(light.mean())) + 0.871 * grad + 0.128 * lead
    cx = float(((x + 0.5) * mass).sum() / mass.sum() / width)
    cy = float(((y + 0.5) * mass).sum() / mass.sum() / height)
    balance = 1 - sat(math.hypot((cx - 0.5) * 2.7, (cy - 0.5) * 2.21))
    # Match a third or a strong central axis. Use the eyes, not the feet.
    thirds = math.exp(
        -min(
            (head[0] - v) ** 2 + (head[1] - u) ** 2 for u in [1 / 3, 2 / 3] for v in [1 / 3, 2 / 3]
        )
        / 0.046
    )
    if stage.row["mood"] == "力":
        thirds = max(thirds, math.exp(-(((head[0] - 0.5) / 0.145) ** 2)))
    dist = locs[2, 2]
    z = z / dist
    near = float(((z < 0.776) & (ids == 0)).mean())
    middle = float(((z >= 0.776) & (z < 1.43)).mean())
    far = float((z >= 1.43).mean())
    depth = 0.26 * sat(near / 0.124) + 0.34 * sat(middle / 0.223) + 0.4 * sat(far / 0.212)
    # A line pointing toward the subject has a gradient perpendicular to the radius.
    dx = x - head[0] * width
    dy = y - head[1] * height
    length = np.hypot(dx, dy)
    take = (length > 0.187 * height) & (grad > 0.043) & (ids == 0)
    norm = length[take] * grad[take]
    cross = abs((dx * gx + dy * gy)[take]) / np.maximum(1e-8, norm)
    lines = sat(float((cross < 0.194).mean()) / 0.228) if cross.size else 0
    lines *= sat(float(take.mean()) / 0.071)
    foreground = (z < 1.05) & (ids == 0)
    masks = [x < x0, x > x1, y < y0]
    frame = np.mean(
        [
            sat(float((foreground & k).mean()) / 0.092)
            * sat(float((grad * foreground * k).mean()) / 0.0036)
            for k in masks
        ]
    )
    frame = float(frame) * sat(far / 0.114)
    empty = float(((grad < 0.045) & ~lead).mean())
    space = sat(
        1 - abs(empty - (0.813 if stage.row["mood"] in ("ひとり", "遠い") else 0.631)) * 1.38
    )
    tone = "dark" if lum < 0 else "light"
    requested = MOODS[stage.row["mood"]][4]
    silhouette = sat(-lum / 0.308) * sat(outline / 0.208)
    contrast = silhouette if requested == "dark" else sat(lum / 0.224) * sat(outline / 0.18)
    artistic = 0.272 * thirds + 0.225 * frame + 0.195 * lines + 0.117 * space + 0.191 * contrast
    intent = camera.get("intent", 0)
    quality = (
        0.284 * salience
        + 0.122 * depth
        + 0.097 * balance
        + 0.17 * artistic
        + 0.263 * intent
        + 0.064 * contrast
    )
    # Inspect encroachment next to the projected face and shoulders in camera space.
    sy, cx0 = locs[2, 1], locs[2, 0]
    span = max(0.012, locs[0, 1] - locs[4, 1])
    lane = (
        (abs(x / width - cx0) < 0.145 * span)
        & (y / height > sy - 0.233 * span)
        & (y / height < sy + 0.381 * span)
    )
    blockage = float(((z < 0.879) & (ids != stage.lead) & lane).sum()) / max(1, lane.sum())
    if blockage > 0.114 or near > 0.496:
        return None
    blown = float((light[lead] > 0.875).mean())
    mood = stage.row["mood"]
    secondary = 0.0
    if len(stage.row["people"]) > 1:
        others = [ids == j + 1 for j, p in enumerate(stage.row["people"]) if j + 1 != stage.lead]
        fraction = max(float(o.sum() / lead.sum()) for o in others)
        secondary = sat(fraction - 1.083)
        group = list(camera["positions"].values())
        margin = min(min(group), 1 - max(group))
        quality -= 0.176 * sat((0.171 - margin) / 0.089)
        quality -= 0.27 * secondary
        if fraction > 2.48:
            return None
    quality -= 0.172 * sat(blown / 0.236) + 0.332 * blockage + 0.26 * sat((near - 0.134) / 0.286)
    quality -= 0.199 * sat((0.068 - head[1]) / 0.061)
    if mood in ["希望", "ひとり", "こわい"] and lum >= 0:
        quality -= 0.168
    if mood in ["力", "近い"] and lum < 0:
        quality -= 0.131
    if mood == "希望":
        upper = (y < height * 0.591) & ~lead
        window = ((light > 0.627) | (img.max(-1) - img.min(-1) > 0.38)) & upper
        lift = 0.61 * sat(float(window.mean()) / 0.103) + 0.39 * sat(far / 0.637)
        quality = 0.719 * quality + 0.281 * lift
    if mood == "こわい":
        quality += 0.053 * sat(span / 0.91) - 0.122 * sat((0.593 - span) / 0.26)
    if mood == "近い":
        quality -= 0.198 * sat((1.089 - span) / 0.342)
    if mood == "ひとり":
        quality -= 0.179 * sat((0.55 - far) / 0.36)
    if mood == "力":
        quality += 0.062 * sat((1.139 - camera["level"]) / 0.579)
    if min(centre, bg) < 0.084:
        quality -= 0.104
    if not 0.023 < head[1] < 0.61:
        quality -= 0.13
    # Prefer finished backgrounds over a bare horizon visible through a door.
    horizon = (ids == 255) & (y > height * 0.226)
    open_air = float(horizon.mean())
    distant_edges = float(((grad > 0.052) & (ids == 0) & (y < height * 0.64) & (z > 1.024)).mean())
    texture = sat(distant_edges / 0.129)
    coverage = (1 - sat(open_air / 0.083)) * 0.63 + texture * 0.37
    # A nearby brighter figure can take over even when occupying a small area.
    rival = (
        max((float(light[o].mean()) - centre for o in others), default=0.0)
        if len(stage.row["people"]) > 1
        else 0.0
    )
    # Reward light on the lead for bright moods and a readable dark contour otherwise.
    bright = sat((lum + 0.015) / 0.117) * 0.54 + sat((centre - 0.229) / 0.233) * 0.46
    dark = sat(-lum / 0.143) * 0.7 + sat(outline / 0.226) * 0.3
    fidelity = bright if requested == "light" else dark
    if mood == "希望":
        fidelity = fidelity * 0.43 + 0.57 * sat((head[1] - 0.242) / 0.243)
    if mood == "ひとり":
        fidelity = 0.45 * fidelity + 0.55 * sat((0.586 - span) / 0.221)
    if mood == "こわい":
        fidelity = 0.65 * fidelity + 0.35 * sat((0.938 - span) / 0.164)
    quality = (
        0.45 * quality
        + 0.18 * coverage
        + 0.19 * fidelity
        + 0.18 * intent
        - 0.132 * sat((rival - 0.022) / 0.213)
    )
    if requested == "light" and camera["tone"] != "light":
        quality -= 0.145
    if mood == "しずか" and camera["mm"] > 55:
        quality -= 0.056
    quality = sat(quality)
    return {
        k: round(float(v) * 100, 2)
        for k, v in dict(
            total=quality,
            attention=salience,
            depth=depth,
            balance=balance,
            thirds=thirds,
            frame=frame,
            lines=lines,
            space=space,
            silhouette=silhouette,
            expression=intent,
            subject_luma=centre,
            background_luma=bg,
            edge=outline,
            chroma=chroma,
            foreground=near,
            midground=middle,
            background=far,
            blockage=blockage,
            clipped=blown,
            competition=secondary,
            coverage=coverage,
            fidelity=fidelity,
        ).items()
    } | {"measured": tone}


def select_best(options):
    pool = sorted(options, key=lambda e: -e["score"]["total"])
    winners = []
    while len(winners) < 6:
        unused = [
            q for q in pool if all(q["camera"]["point"] != w["camera"]["point"] for w in winners)
        ]
        if not unused:
            raise ValueError(
                "Fewer than six distinct safe positions. Widen the working area or check blocking."
            )
        counts = {
            k: sum(w["camera"]["light"] == k for w in winners) for k in ("left", "right", "back")
        }
        if any(counts[q["camera"]["light"]] < 2 for q in unused):
            unused = [q for q in unused if counts[q["camera"]["light"]] < 2]
        if len(winners) >= 2 and len({w["score"]["measured"] for w in winners}) == 1:
            opposite = [
                q
                for q in unused
                if q["score"]["measured"] != winners[0]["score"]["measured"]
                and abs(q["score"]["subject_luma"] - q["score"]["background_luma"]) > 4
            ]
            if opposite:
                unused = opposite

        def rank(q, counts=counts):
            if not winners:
                return q["score"]["total"]
            c = q["camera"]

            def change(other):
                return (
                    abs(norm_angle(c["bearing"] - other["bearing"])) / 86
                    + abs(math.log(c["size"] / other["size"])) / 0.855
                    + abs(c["level"] - other["level"]) / 1.27
                    + abs(c["mm"] - other["mm"]) / 95
                )

            novelty = min(change(w["camera"]) for w in winners)
            return q["score"]["total"] + 12 * min(1.79, novelty) - 1.784 * counts[c["light"]]

        winners.append(max(unused, key=rank))
    return winners
