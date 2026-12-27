"""Perspective framing and finite rays through the very same placement envelopes."""

from math import atan, atan2, cos, degrees, dist, radians, sin, sqrt

from space import Refusal, angle, bounds, hit, point


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def unit(a):
    k = sqrt(dot(a, a))
    return [v / max(k, 1e-12) for v in a]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def frame(cam):
    eye = cam["eye"]
    forward = unit(sub(cam["look"], eye))
    side = unit(cross(forward, [0, 0, 1]))
    up = cross(side, forward)
    focal = cam["lens_mm"] / 36

    def project(p):
        a = sub(p, eye)
        d = dot(a, forward)
        scale = focal / max(1e-6, d)
        return (0.5 + dot(a, side) * scale, 0.5 - dot(a, up) * scale * 16 / 9, d)

    return project


def fields(a):
    yaw = a["head_yaw"]
    th = radians(a["tilt"])
    yield (
        "head",
        [
            point(
                a["eye"],
                yaw,
                x,
                (0.081 if x else 0.105) * cos(th) - (z - 0.008) * sin(th),
                (0.081 if x else 0.105) * sin(th) + (z - 0.008) * cos(th),
            )
            for x, z in (
                (0, 0),
                (-0.075, 0.05),
                (0.075, 0.05),
                (-0.064, -0.068),
                (0.064, -0.068),
                (0, 0.095),
                (0, -0.095),
            )
        ],
    )
    for i, h in enumerate(a["hands"]):
        yield (
            ("right" if i == 0 else "left"),
            [
                point(h, a["yaw"], x, 0, z)
                for x, z in (
                    (0, -0.04),
                    (-0.042, -0.065),
                    (0.042, -0.065),
                    (-0.042, -0.018),
                    (0.042, -0.018),
                )
            ],
        )


def visibility(a, cam, project, blocks, r, full):
    eye = cam["eye"]
    normal = unit(sub(a["gaze"], a["eye"]))
    facing = dot(unit(sub(eye, a["eye"])), normal)
    if facing < cos(radians(r["face_angle"])):
        raise Refusal("face_angle", a["id"] + " 顔が反対を向く")
    for k, pts in fields(a):
        if k != "head" and not full:
            continue
        ignore = a["id"] + "/" + k
        for p in pts:
            u, v, d = project(p)
            if min(u, v, 1 - u, 1 - v) < r["frame_pad"] or d < 0.05:
                raise Refusal("frame_pad", a["id"] + " " + k + " が画面を出る")
            for key, b in blocks:
                if key != ignore and hit(eye, p, b, r["sight"]):
                    raise Refusal("sight", a["id"] + " " + k + " に " + key + " が重なる")
    return facing


def screen_box(project, b):
    pts = [project([x, y, z]) for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]
    if min(p[2] for p in pts) <= 0.05:
        return None
    x, y, z = zip(*pts, strict=True)
    v = (max(0, min(x)), max(0, min(y)), min(1, max(x)), min(1, max(y)), sum(z) / 8)
    if v[2] - v[0] < 0.014 or v[3] - v[1] < 0.02:
        return None
    return v


def depth_pair(project, solids, r):
    views = []
    for key, b in solids:
        box = screen_box(project, b)
        if box is not None:
            views.append((key, box))
    best = 0
    pair = []
    for i, (ka, a) in enumerate(views):
        for kb, b in views[:i]:
            if abs(a[4] - b[4]) < r["depth"]:
                continue
            dx = min(a[2], b[2]) - max(a[0], b[0])
            dy = min(a[3], b[3]) - max(a[1], b[1])
            if dx <= 0 or dy <= 0:
                continue
            small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
            f = dx * dy / small
            if f > best and f < 0.96:
                best = f
                pair = [ka, kb] if a[4] < b[4] else [kb, ka]
    if not pair or best < r["overlap"]:
        raise Refusal("overlap", "前後に重なる輪郭がない")
    return best, pair


def prepare(people, items):
    solids = [(v["id"], bounds(v)) for v in items]
    blocks = list(solids)
    for a in people:
        group = [(a["id"] + "/" + s["id"], bounds(s)) for s in a["parts"]]
        blocks.extend(group)
        span = tuple((min if i < 3 else max)(b[i] for _, b in group) for i in range(6))
        solids.append((a["id"], span))
    return solids, blocks


def evaluate(cam, people, items, layout, row, r):
    solids, blocks = layout
    if any(hit(cam["eye"], cam["eye"], b, 0.07) for _, b in blocks):
        raise Refusal("camera", "視点が物の中")
    for side in people[0].get("hold", {}):
        if cam["eye"][2] > people[0]["hands"][int(side == "L")][2] - r["palm"]:
            raise Refusal("palm", "持ち物の底に指が隠れる視点")
    proj = frame(cam)
    marks = [list(proj(a["eye"])) for a in people]
    sep = min((abs(a[1] - b[1]) for i, a in enumerate(marks) for b in marks[:i]), default=0.14)
    if sep < r["eye_step"]:
        raise Refusal("eye_step", "目線の高さがそろう")
    for mark in marks:
        if min(mark[0], 1 - mark[0], mark[1], 1 - mark[1]) < r["frame_pad"] or mark[2] <= 0.1:
            raise Refusal("frame_pad", "人物が画面を出る")
    for a in people:
        if row["shot"] == "wide":
            x, y, d = proj(a["p"])
            if min(x, y, 1 - x, 1 - y) < r["frame_pad"]:
                raise Refusal("wide", "全身が収まらない")
    scores = [visibility(a, cam, proj, blocks, r, i == 0) for i, a in enumerate(people)]
    coverage, pair = depth_pair(proj, solids, r)
    x, y, z = marks[0]
    width = z * 36 / cam["lens_mm"]
    ratio = abs(width / target_width(row) - 1)
    if ratio > 0.31:
        raise Refusal("shot", "画面幅の指定から離れすぎる")
    bias = abs(y - {"wide": 0.225, "medium": 0.295, "close": 0.265}[row["shot"]]) + min(
        abs(x - 1 / 3), abs(x - 2 / 3)
    )
    score = (
        r["weight_face"] * (scores[0] + sum(scores) / len(scores)) * 0.5
        - r["weight_thirds"] * bias
        - r["weight_size"] * ratio
        + r["weight_layers"] * min(coverage, 0.67)
        + r["weight_height"] * min(0.21, sep)
    )
    return dict(
        score=round(score, 7),
        frame_width=width,
        eyes=marks,
        layer_pair=pair,
        overlap=coverage,
        eye_step=sep,
        front=scores,
    )


def target_width(row):
    return row.get("width_m", {"wide": 4.55, "medium": 2.95, "close": 1.88}[row["shot"]])


def cameras(people, row, room, rng, r):
    a = people[0]
    yaw = a["yaw"]
    count = len(people)
    height = sum(m["eye"][2] for m in people) / count
    center = [sum(m["eye"][i] for m in people) / count for i in (0, 1)] + [height]
    width = target_width(row)
    center[2] -= width * {"wide": 0.147, "medium": 0.11, "close": 0.119}[row["shot"]]
    high = room["size"][2]
    for j in range(18):
        s = -1 if j % 2 else 1
        rot = yaw + s * (j // 2 % 3 * 17 + rng.uniform(5, 18))
        if a.get("talk") and len(people) == 2:
            # Normal to the line of conversation, through the midpoint.
            bearing = angle(a["eye"], people[1]["eye"])
            rot = bearing + 90
            if cos(radians(rot - yaw)) < 0:
                rot += 180
            rot += s * rng.uniform(0.05, 3.3)
        lens = (28, 36, 44, 32, 40, 52)[j // 3] if width < 4 else (23, 26, 30, 21, 27, 33)[j // 3]
        offset = 0 if count > 1 else width * s * (0.12 if j % 4 < 2 else -0.13)
        look = point(center, rot, offset, 0, rng.uniform(-0.035, 0.035))
        eye = point(look, rot, 0, lens * width / 36 * rng.uniform(0.90, 1.08), 0)
        eye[2] = min(high - 0.21, max(0.76, height + rng.uniform(-0.31, 0.72)))
        if a.get("talk") and len(people) == 2:
            eye[2] = height + rng.uniform(-0.29, 0.29)
        for side in a.get("hold", {}):
            # Keep a carried object's underside above its supporting fingers in projection.
            level = a["hands"][int(side == "L")][2] - r["palm"]
            eye[2] = min(eye[2], level - 0.022 * (j % 4))
        if not all(0.10 < eye[i] < room["size"][i] - 0.10 for i in (0, 1)):
            continue
        yield dict(
            eye=eye,
            look=look,
            yaw=angle(eye, look),
            pitch=degrees(atan2(look[2] - eye[2], dist(eye[:2], look[:2]))),
            lens_mm=lens,
            hfov=degrees(2 * atan(18 / lens)),
            aspect=[16, 9],
        )
