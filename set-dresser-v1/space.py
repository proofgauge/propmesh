"""Metre coordinates. A box is six bounds sorted as xmin,ymin,zmin,xmax,ymax,zmax."""

import csv
from collections import deque
from math import atan2, ceil, cos, degrees, dist, radians, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Refusal(Exception):
    def __init__(self, key, reason):
        self.key = key
        super().__init__(reason)


def rules(path=ROOT / "rules.csv"):
    with open(path, encoding="utf-8-sig") as f:
        pairs = list(csv.DictReader(f))
    tab = {r["key"]: float(r["value"]) for r in pairs}
    if len(tab) != len(pairs) or any(not 0 <= v < 1e8 for v in tab.values()):
        raise Refusal("rules", "重複した規則名か使えない数値")
    if tab["grid"] <= 0 or tab["pool"] < 3:
        raise Refusal("rules", "格子と候補数を確認")
    return tab


def point(p, yaw, x, d, z):
    a = radians(yaw)
    return [p[0] + x * cos(a) + d * sin(a), p[1] + x * sin(a) - d * cos(a), p[2] + z]


def angle(a, b):
    return degrees(atan2(b[0] - a[0], a[1] - b[1]))


def between(p, q, t):
    return [a + (b - a) * t for a, b in zip(p, q, strict=True)]


def size(item):
    w, d, h = item["size"]
    return (d, w, h) if item["yaw"] % 180 else (w, d, h)


def bounds(item):
    x, y, z = item["p"]
    w, d, h = size(item)
    return (x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h)


def block(key, p, ext, yaw=0, kind="box", parent="floor"):
    return dict(id=key, p=list(p), size=list(ext), yaw=yaw % 360, kind=kind, on=parent)


def shape(ident, p, yaw, x, d, z, w, span, h):
    return block(ident, point(p, yaw, x, d, z), (w, span, h), yaw)


def overlaps(a, b, eps):
    return all(min(a[i + 3], b[i + 3]) - max(a[i], b[i]) > eps for i in range(3))


def contains(a, b, eps):
    return all(a[i] <= b[i] + eps and a[i + 3] >= b[i + 3] - eps for i in [0, 1])


def fit(room, b, eps):
    return (
        contains((0, 0, 0, *room["size"]), b, eps)
        and b[2] >= -eps
        and b[5] <= room["size"][2] + eps
    )


def hit(a, b, box, pad=0):
    start = 0
    end = 1
    for i in range(3):
        delta = b[i] - a[i]
        low = box[i] - pad - a[i]
        high = box[i + 3] + pad - a[i]
        if abs(delta) < 1.0e-10:
            if low > 0 or high < 0:
                return False
            continue
        u = low / delta
        v = high / delta
        if u > v:
            u, v = v, u
        start = max(start, u)
        end = min(end, v)
        if start > end:
            return False
    return True


def check_space(room, people, items, r):
    """Check rigid envelopes, the ground plane, parent surfaces and reserved person volumes."""
    eps = r["inside"]
    boxes = {v["id"]: bounds(v) for v in items}
    if len(boxes) != len(items):
        raise Refusal("id", "物のIDが重複")
    supports = {}
    taken = []
    for a in people:
        k = a["id"]
        for i, p in enumerate(a["hands"]):
            supports[k + (".R" if i == 0 else ".L")] = p
            if dist(p, a["shoulders"][i]) > r["reach"] + eps:
                raise Refusal("reach", k + " 手が遠い")
        for seg in a["parts"]:
            b = bounds(seg)
            if not fit(room, b, eps):
                raise Refusal("inside", k + " が室外")
            for key, c in taken:
                if key != k and overlaps(b, c, eps):
                    raise Refusal("collision", key + " と " + k)
            taken.append((k, b))
        if a["pose"] == "sit":
            bench = a["id"] + "_seat"
            if (
                bench not in boxes
                or abs(boxes[bench][5] - a["hip"][2]) > r["support"]
                or not contains(boxes[bench], bounds(a["parts"][0]), eps)
            ):
                raise Refusal("support", "腰が座面から外れる")
            if a.get("desk") not in boxes:
                raise Refusal("front", k + " の前に台がない")
            v = next(o for o in items if o["id"] == a["desk"])
            dx, dy, h = v["size"]
            p = point(a["p"], a["yaw"], 0, 1, 0)
            ray = [p[i] - a["p"][i] for i in range(2)]
            diff = [v["p"][i] - a["p"][i] for i in range(2)]
            gap = sum(u * j for u, j in zip(ray, diff, strict=True)) - dy / 2
            side = abs(ray[0] * diff[1] - ray[1] * diff[0])
            if (
                v["yaw"] != a["yaw"]
                or gap <= 0
                or gap > r["front"]
                or side > dx / 2
                or h <= a["hip"][2]
            ):
                raise Refusal("front", k + " 着席方向に適切な台がない")
        if a.get("use"):
            obj = boxes[a["use"]]
            top = [(obj[i] + obj[i + 3]) / 2 for i in (0, 1)] + [obj[5]]
            if min(dist(p, top) for p in a["shoulders"]) > r["reach"] + eps:
                raise Refusal("reach", a["use"] + " の上面に届かない")
    for a in people:
        if a.get("talk"):
            b = next(q for q in people if q["id"] == a["talk"])
            if not r["talk_min"] <= dist(a["p"], b["p"]) <= r["talk_max"]:
                raise Refusal("talk", a["id"] + " と " + b["id"] + " の間隔")
    for v in items:
        key = v["id"]
        parent = v["on"]
        b = boxes[key]
        if not fit(room, b, eps):
            raise Refusal("inside", key + " が室外")
        tol = r["support"]
        if parent == "floor":
            ok = abs(b[2]) <= tol
        elif parent in supports:
            ok = dist(v["p"], supports[parent]) <= tol and max(v["size"][:2]) <= 0.23
        else:
            ok = (
                parent in boxes
                and abs(b[2] - boxes[parent][5]) <= tol
                and contains(boxes[parent], b, tol)
            )
        if not ok:
            raise Refusal("support", key + " の底面が " + parent + " に合わない")
        for other, c in taken:
            if overlaps(b, c, eps):
                raise Refusal("collision", key + " と " + other)
        taken.append((key, b))
    return taken


def paths(room, people, items, r):
    """Sweep a square along an orthogonal grid. Cell centres include the doorway axis."""
    w, d, h = room["size"]
    x, width = room["door"]
    radius = r["clearance"] / 2
    if width < 2 * radius or not radius <= x <= w - radius or d <= 2 * radius:
        raise Refusal("clearance", "入口に必要な幅がない")
    if radius <= 0:
        raise Refusal("rules", "通路幅は正の値")
    step = min(radius, r["grid"])
    nx = int((x - radius) / step)
    cols = nx + 1 + int((w - radius - x) / step)
    rows = 1 + int((d - 2 * radius) / step)
    if cols * rows > 150000:
        raise Refusal("grid", "通路検査の格子が大きすぎる")
    ox = x - step * nx

    def xy(i):
        return [ox + (i % cols) * step, radius + i // cols * step]

    free = bytearray([1]) * (cols * rows)
    objs = [v for v in items if v["p"][2] < 1.9] + [v for a in people for v in a["parts"]]
    for v in objs:
        a, b, _, c, e, _ = bounds(v)
        i = max(0, ceil((a - ox - radius + 1.0e-9) / step))
        j = min(cols, ceil((c - ox + radius - 1.0e-9) / step))
        if j <= i:
            continue
        zeros = bytes(j - i)
        for row in range(
            max(0, ceil((b - 2 * radius + 1.0e-9) / step)), min(rows, ceil((e - 1.0e-9) / step))
        ):
            free[row * cols + i : row * cols + j] = zeros
    if not free[nx]:
        raise Refusal("clearance", "入口の直後がふさがれている")
    previous = {nx: -1}
    q = deque([nx])
    targets = {a["id"]: a["p"][:2] for a in people}
    routes = {}
    while q and targets:
        i = q.popleft()
        p = xy(i)
        for key in list(targets):
            if dist(targets[key], p) <= r["approach"]:
                chain = []
                j = i
                while j >= 0:
                    chain.append(xy(j))
                    j = previous[j]
                routes[key] = chain[::-1]
                del targets[key]
        for j in (i + 1, i - 1, i + cols, i - cols):
            if j < 0 or j >= len(free) or not free[j] or j in previous:
                continue
            if abs(j - i) == 1 and i // cols != j // cols:
                continue
            previous[j] = i
            q.append(j)
    if targets:
        raise Refusal("clearance", "入口から到達できない " + ", ".join(targets))
    return routes
