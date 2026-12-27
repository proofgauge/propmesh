"""Generate static viewpoints independently of the control photographs."""

import math
from itertools import combinations

import numpy as np
from loader import yaw
from optics import GATE, RATIO, V, Z, anchors, axes, project, unit

# subject height fraction, eye level, view relative to facing, side, desired tone, desired focal length
MOODS = {
    "ひとり": (0.374, 1.666, 110, 0.326, "dark", 37),
    "こわい": (0.806, 0.857, -35, 0.395, "dark", 51),
    "しずか": (0.624, 1.395, 61, 0.367, "light", 45),
    "力": (0.805, 0.603, -23, 0.484, "light", 31),
    "希望": (0.445, 0.874, 160, 0.349, "dark", 25),
    "近い": (1.384, 1.522, 31, 0.452, "light", 63),
    "遠い": (0.247, 2.323, -107, 0.474, "light", 29),
}


def norm_angle(a):
    return (a + 180) % 360 - 180


def signature(row, camera):
    actors = row["people"]
    lead = next(p for p in actors if p["id"] == row["lead"])
    cam = camera.get("camera", camera)
    proj = project(cam, anchors(lead))
    size = abs(proj[0, 1] - proj[4, 1])
    p = V(lead["at"])
    delta = V(cam["eye"]) - p
    angle = math.degrees(math.atan2(float(delta[0]), -float(delta[1])))
    height = float(delta[2])
    screen = project(cam, [anchors(a)[2] for a in actors])
    positions = cam.get(
        "positions",
        {str(a["id"]): float(x) for a, (x, y, z) in zip(actors, screen, strict=True) if z > 0},
    )
    return dict(
        size=round(float(cam.get("size", size)), 5),
        level=round(float(cam.get("level", height)), 4),
        bearing=round(float(cam.get("bearing", angle)), 4),
        positions=positions,
    )


def previous(row):
    p = row.get("previous", [])
    if isinstance(p, dict):
        p = [p]
    return [signature(row, i) for i in p[-2:]]


def direction_bucket(angle):
    return math.floor((angle + 22.5) % 360 / 45)


def height_bucket(z):
    return int(z >= 1.031) + int(z >= 1.793)


def size_bucket(s):
    return int(np.searchsorted([0.30, 0.425, 0.603, 0.853, 1.207], s))


def breaks(c, history):
    if not history:
        return ""
    prior = history[-1]
    both = set(prior["positions"]) & set(c["positions"])
    for a, b in combinations(both, 2):
        u = prior["positions"][a] - prior["positions"][b]
        v = c["positions"][a] - c["positions"][b]
        if abs(u) > 0.008 and u * v <= 0:
            return "screen_order"
    if abs(math.log(max(c["size"], 1e-6) / max(prior["size"], 1e-6))) > math.log(1.77):
        return "jump"
    if len(history) < 2:
        return ""
    for k, fn in [("size", size_bucket), ("level", height_bucket), ("bearing", direction_bucket)]:
        vals = [v[k] for v in [*history[-2:], c]]
        if len(set(map(fn, vals))) == 1:
            return k
        if k == "level" and max(vals) - min(vals) < 0.34:
            return k
        if k == "size" and max(vals) < 1.22 * min(vals):
            return k
        if k == "bearing" and all(abs(norm_angle(v - vals[0])) < 23 for v in vals[1:]):
            return k
    return ""


def safe(row, cam):
    # Gender unknown uses the conservative boundary. Apply to every person in shot.
    for person in row["people"]:
        q = project(cam, anchors(person))
        if q[3, 2] < 0.19:
            continue
        h = q[0, 1] - q[4, 1]
        if person.get("sex") not in ("m", "male"):
            delta = V(cam["eye"]) - person["at"]
            angle = math.degrees(math.atan2(delta[0], -delta[1]))
            if (
                abs(norm_angle(angle - person.get("yaw", 0))) < 56
                and h > 0.736
                and -0.16 < q[3, 0] < 1.16
            ):
                return False
    return True


def candidates(stage):
    row = stage.row
    mood = row["mood"]
    ideal, desired, oblique, third, tone, lens = MOODS[mood]
    hero = stage.person
    floor = V(hero["at"])
    height = hero.get("height", 1.7)
    prev = previous(row)
    target = (
        ideal if not prev else np.clip(ideal, prev[-1]["size"] / 1.483, prev[-1]["size"] * 1.483)
    )
    options = []
    # Quasi-uniform orbit with incommensurate sequences for angle, height, and lens.
    for i in range(672):
        distance_ratio = 2 ** (1.031 * math.sin(i * 1.713))
        size = np.clip(target * distance_ratio, 0.197, 1.521)
        bearing = norm_angle(hero.get("yaw", 0) + oblique + i * 137.507764)
        axial = i >= 504
        if axial:
            # Add architectural axes and a slight skew to the orbital sweep.
            bearing = norm_angle((i % 4) * 90 + 7.05 * math.sin(i * 0.8686))
            size = np.clip(target * (1 + 0.296 * math.sin(i * 1.948)), 0.21, 1.426)
        rel = norm_angle(bearing - hero.get("yaw", 0))
        z = [desired, 0.65, 1.441, 2.192, desired, 1.206, 1.89][i % 7] + 0.117 * math.sin(i * 0.784)
        mm = [lens, 27, 36, 46, 61, 32, 53, 74][i % 8]
        if axial:
            z = desired + 0.271 * math.sin(i * 1.47)
            mm = [lens, 23 if mood == "希望" else 36, 46][i % 3]
        r = height * mm * RATIO / (GATE * size)
        to_eye = V([math.sin(math.radians(bearing)), -math.cos(math.radians(bearing)), 0])
        eye = floor + to_eye * r + Z * z
        close = np.clip((size - 0.789) / 0.553, 0, 1)
        base = floor + Z * height * (0.511 + 0.225 * close)
        # Orient the empty side along the gaze instead of cropping the nose.
        right = np.cross(-to_eye, Z)
        gaze = float((yaw(hero.get("yaw", 0)) @ V([0.0, -1.0, 0.0])) @ right)
        sign = 1 if gaze > 0 else -1
        if abs(gaze) < 0.16:
            sign = 1 if i % 2 else -1
        offset = (0.5 - third) * sign
        if i % 5 == 4:
            offset *= 0.146
        up = (
            min(0.255, 0.431 - size * 0.512)
            if mood == "希望"
            else (0.055 if size < 0.655 else 0.011)
        )
        if len(row["people"]) > 1 and i % 3 != 1:
            mid = np.mean([p["at"] for p in row["people"]], 0)
            offset = np.clip((mid - floor) @ right * mm / (r * GATE), -0.223, 0.223)
        aim = base + r * GATE / mm * (offset * right + up / RATIO * Z)
        cam = dict(eye=eye.tolist(), aim=aim.tolist(), mm=mm, motion="locked")
        projected = project(cam, stage.points)
        full = projected[0, 1] - projected[-1, 1]
        head = projected[4, 1]
        if not (0.023 < head < 0.616 and 0.176 < full < 1.762 and projected[2, 1] < 0.915):
            continue
        if 0.984 < projected[0, 1] < 1.137:
            continue
        sig = signature(row, cam)
        if breaks(sig, prev) or not safe(row, cam):
            continue
        cam.update(sig)
        cam["distance"] = round(float(np.linalg.norm(eye - stage.center)), 4)
        if len(sig["positions"]) < len(row["people"]):
            continue
        if any(x < 0.064 or x > 0.936 for x in sig["positions"].values()):
            continue
        if any(abs(a - b) < 0.113 for a, b in combinations(sig["positions"].values(), 2)):
            continue
        angle_diff = min(abs(norm_angle(rel - oblique)), abs(norm_angle(rel + oblique)))
        cost = (
            0.31 * abs(math.log(full / ideal))
            + 0.154 * abs(z - desired)
            + 0.21 * angle_diff / 149
            + 0.11 * abs(math.log(mm / lens))
        )
        if axial:
            cost -= 0.042
        if mood == "希望":
            cost += 0.213 * (180 - abs(rel)) / 180
        if mood in ["しずか", "こわい", "近い", "力"]:
            cost += 0.228 * max(abs(rel) - 72, 0) / 108
        if prev:
            change = abs(norm_angle(prev[-1]["bearing"] - bearing))
            if change < 25:
                cost += 0.223
            if change > 143:
                cost += 0.047
        cam["intent"] = round(min(1.0, math.exp(-1.952 * cost)), 5)
        cam["head_xy"] = projected[3, :2].tolist()
        cam["gaze"] = round(gaze, 4)
        options.append(cam)
    return sorted(options, key=lambda c: -c["intent"])


def clear(stage, cams):
    if not cams:
        return []
    eyes = V([c["eye"] for c in cams])
    batch = []
    # Three traces toward the lead and six short traces away from the lens.
    for p in stage.points[[1, 2, 3]]:
        batch.append(p - eyes)
    batch.extend([np.broadcast_to(e, eyes.shape) for e in np.vstack((np.eye(3), -np.eye(3)))])
    rays = np.stack(batch, axis=1)
    hits = stage.probe(
        np.stack([np.broadcast_to(eyes[:, None, :], rays.shape), rays], axis=2)
    ).reshape(len(eyes), -1, 2)
    keep = (
        (hits[:, 3:, 0].min(1) > 0.103)
        & (hits[:, 2, 1] == stage.lead)
        & (hits[:, 1, 1] == stage.lead)
    )
    return [cam for cam, valid in zip(cams, keep, strict=True) if valid]


def direction(cam, mode, light):
    f, r, u = axes(cam)
    towards = -f.copy()
    towards[2] = 0
    towards = unit(towards)
    sign = -1 if mode == 0 else 1
    if mode == 2:
        source = -towards * 0.91 + r * 0.068 + Z * 0.427
    else:
        source = (
            towards * (0.762 if light else -0.571)
            + r * (sign * 0.904)
            + Z * (0.734 if light else 0.491)
        )
    return unit(source)


def proposals(stage):
    pool = clear(stage, candidates(stage))
    if len(pool) < 6:
        raise ValueError(
            f"Only {len(pool)} safe views. Check space and the history or move the actors."
        )
    anchors0 = []
    for threshold in (21.0, 9.0, 0.0):
        for cam in pool:
            if len(anchors0) >= 38:
                break

            def separation(c, cam=cam):
                return (
                    abs(norm_angle(c["bearing"] - cam["bearing"]))
                    + 18 * abs(c["level"] - cam["level"])
                    + 36 * abs(math.log(c["size"] / cam["size"]))
                )

            if all(separation(other) > threshold for other in anchors0):
                anchors0.append(cam)
        if len(anchors0) >= 38:
            break
    poses = []
    for j, c in enumerate(anchors0):
        for mode, light in [(0, True), (1, True), (0, False), (1, False), (2, False)]:
            key = direction(c, mode, light)
            poses.append(
                dict(
                    c,
                    point=j,
                    light=["left", "right", "back"][mode],
                    tone="light" if light else "dark",
                    sun=key.tolist(),
                    source=(stage.center + key * (1.95 if light else 2.38)).tolist(),
                )
            )
    return poses
