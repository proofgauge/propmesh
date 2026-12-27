"""Thresholded tests. No dependency on the fixture generator or case names."""

from pathlib import Path
from itertools import combinations
import json
import numpy as np
from glb import V, Z, unit, Part
from screen import INF, positive, sub, crop

DEFAULT = Path(__file__).with_name("limits.json")
GUIDE = {
    "FLOAT": ("支持面から浮く", "底を支持面まで下げる"),
    "SINK": ("支持面に沈む", "底を支持面まで上げる"),
    "BODY_HIT": ("人体と物の交差", "接触位置か姿勢をずらす"),
    "CLOTH_HIT": ("布と体の交差", "布の離隔を広げる"),
    "PROP_HIT": ("物同士の交差", "物の間に隙間を取る"),
    "BEND_BACK": ("指が逆に曲がる", "指の屈曲軸と回転符号を確認"),
    "BEND_HIGH": ("指の関節角が大きい", "関節の曲げを戻す"),
    "GRIP": ("握りの接触不足", "指先と掌を物の両側に寄せる"),
    "EXTRA_HAND": ("手が多い", "重複した手の表示を解除"),
    "EXTRA_FOOT": ("足が多い", "重複した足の表示を解除"),
    "SLIDE": ("接地中の足滑り", "接地から離地まで足を固定"),
    "TOE": ("つま先の向き", "進行方向と足首のねじれを確認"),
    "BALANCE": ("支持域外の重心", "腰を支持足側へ移動"),
    "JUMP": ("位置が飛ぶ", "前後のキーと補間を確認"),
    "BONE": ("骨の長さが変化", "伸縮を解除し関節位置を修正"),
    "HOLD": ("静止が長い", "間の長さと微動を確認"),
    "SWAP": ("人物の識別子が変化", "同じ配役に同じ個体を割り当てる"),
    "CROP": ("頭が画面外に出る", "画角を広げるか上へ振る"),
    "COVER": ("主対象が隠れる", "遮蔽物または視点を横に動かす"),
    "POST": ("柱が頭に重なる", "頭と柱の投影を左右に離す"),
    "ROLL": ("水平が傾く", "カメラのロールを戻す"),
    "NEAR": ("カメラが近い", "カメラを後退させる"),
    "FLAT": ("背景と明度が近い", "背景の明度または人物への光を変える"),
    "BLACK": ("暗部がつぶれる", "露光か補助光を上げる"),
    "WHITE": ("明部が飽和する", "露光か光量を下げる"),
    "SHADOW": ("影の方位が異なる", "主光源に合わせて影を修正"),
    "DOOR": ("戸の比率", "戸の有効高を確認"),
    "CHAIR": ("椅子の比率", "座面高を確認"),
    "CUP": ("杯の比率", "杯の単位と倍率を確認"),
    "HEIGHT": ("身長の範囲", "体格と単位を確認"),
    "REPEAT": ("同じ向きの反復", "間隔、向きか形を変える"),
}


def limits(overrides=None):
    t = json.loads(DEFAULT.read_text())
    if overrides:
        for k, v in overrides.items():
            if (
                k not in t
                or not isinstance(v, (float, int))
                or not np.isfinite(v)
                or v < 0
            ):
                raise ValueError("bad threshold " + str(k))
            t[k] = v
    return t


def degrees(a, b):
    return np.degrees(np.arccos(np.clip(unit(a) @ unit(b), -1, 1)))


def bearing(p, q):
    return abs((float(p) - float(q) + 180) % 360 - 180)


def support_height(body, surface):
    # Sample a grid of vertical rays against the actual horizontal projection.
    xy = np.linspace(
        body.lo[:2] * 0.88 + body.hi[:2] * 0.12,
        body.lo[:2] * 0.12 + body.hi[:2] * 0.88,
        3,
    )
    p = surface.p[surface.f]
    mask = (
        (p[:, :, :2].min(1) <= body.hi[:2]) & (p[:, :, :2].max(1) >= body.lo[:2])
    ).all(1)
    p = p[mask]
    if not len(p):
        return None
    a = p[:, 0]
    u = p[:, 1] - a
    v = p[:, 2] - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    ok = abs(det) > 1.0e-10
    if not np.any(ok):
        return None
    a, u, v, det = [x[ok] for x in (a, u, v, det)]
    heights = []
    for x in xy[:, 0]:
        for y in xy[:, 1]:
            b = ((x - a[:, 0]) * v[:, 1] - (y - a[:, 1]) * v[:, 0]) / det
            c = ((y - a[:, 1]) * u[:, 0] - (x - a[:, 0]) * u[:, 1]) / det
            hit = (b >= 0) & (c >= 0) & (b + c <= 1.000001)
            if hit.any():
                heights.append(
                    float(np.max((a[:, 2] + b * u[:, 2] + c * v[:, 2])[hit]))
                )
    return float(np.median(heights)) if heights else None


def distance_to_segment(c, a, b):
    d = b - a
    h = np.clip((c - a) @ d / max(1.0e-12, d @ d), 0, 1)
    return np.linalg.norm(c - a - h * d)


def outside_hull(c, pts):
    # Monotone chain. Euclidean distance to the contact polygon in plan.
    def cross(a, b, d):
        return (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])

    def chain(seq):
        h = []
        for x in seq:
            while len(h) > 1 and cross(h[-2], h[-1], x) <= 0:
                h.pop()
            h.append(x)
        return h[:-1]

    v = sorted(set(map(tuple, pts)))
    if len(v) == 1:
        return np.linalg.norm(c - V(v[0]))
    q = chain(v) + chain(v[::-1])
    edges = list(zip(q, q[1:] + q[:1]))
    if len(q) >= 3 and all(cross(a, b, c) >= 0 for a, b in edges):
        return 0.0
    return min(distance_to_segment(c, V(a), V(b)) for a, b in edges)


class Doctor:
    def __init__(self, view, points, info, t, notes):
        self.v, self.s, self.t, self.notes = view, info, t, notes
        self.parts = view.parts
        # A node can contain multiple materials, each a distinct primitive.
        # Use their union for size and support, keeping ray layers separate.
        self.mapping = {}
        for name, prims in view.shapes.items():
            p = prims[0]
            if len(prims) > 1:
                off = np.cumsum([0] + [len(q.p) for q in prims])
                p = Part(
                    name,
                    p.meta,
                    np.vstack([q.p for q in prims]),
                    np.vstack([q.f + k for q, k in zip(prims, off)]),
                    p.color,
                    p.heading,
                    p.index,
                )
                p.visible = sum(q.visible for q in prims)
            self.mapping[name] = p
        self.p = {
            **points,
            **{p.name: p.c for p in self.mapping.values()},
            **{name: V(x, float) for name, x in info.get("markers", {}).items()},
        }
        self.issues = []
        self.main = info.get("main")
        self.cast = {
            x: [p for p in self.parts if p.actor == x]
            for x in {p.actor for p in self.parts if p.actor}
        }
        self.groups = []

    def note(self, msg):
        if msg not in self.notes:
            self.notes.append(msg)

    def add(self, key, name, value, limit, units, *, pos=None, at=None, **data):
        label, hint = GUIDE[key]
        if pos is None:
            pos = self.p.get(name)
        if at is None:
            at = (
                self.v.project(pos)[:2]
                if pos is not None
                else [self.v.w / 2, self.v.h / 2]
            )
        self.issues.append(
            dict(
                code=key,
                problem=label,
                object=name,
                value=round(float(value), 6),
                unit=units,
                bound=self.t[limit],
                control=limit,
                xyz_m=None if pos is None else np.round(V(pos, float), 5).tolist(),
                pixel=np.rint(at).astype(int).tolist(),
                suggestion=hint,
                **data,
            )
        )

    def physical(self):
        t = self.t
        surfaces = [p for p in self.mapping.values() if p.role in ("floor", "table")]
        tested = 0
        for p in self.mapping.values():
            if p.visible < t["visible_px"]:
                continue
            support = p.meta.get("support")
            if not support and p.role not in (
                "object",
                "cup",
                "chair",
                "foot",
                "pillar",
            ):
                continue
            if support is False:
                continue
            candidates = []
            for q in surfaces:
                if support and q.name != support:
                    continue
                if not support and q.hi[2] > p.c[2]:
                    continue
                if (q.hi[:2] < p.lo[:2]).any() or (q.lo[:2] > p.hi[:2]).any():
                    continue
                z = support_height(p, q)
                if z is not None:
                    candidates.append((z, q.name))
            if not candidates:
                if support:
                    self.note("No support ray returned for " + p.name)
                continue
            z, other = max(candidates)
            mm = (float(p.lo[2]) - z) * 1000
            tested += 1
            if abs(mm) > t["floor_mm"] + 0.0001:
                self.add(
                    "FLOAT" if mm > 0 else "SINK",
                    p.name,
                    abs(mm),
                    "floor_mm",
                    "mm",
                    pos=[*p.c[:2], p.lo[2]],
                    support=other,
                    signed_mm=round(mm, 5),
                )
        if not tested:
            self.note("No checked supports. Map floor and table surfaces if needed.")
        if tested:
            self.groups.append("support")
        solids = [p for p in self.parts if p.active and p.visible >= t["visible_px"]]
        for a, b in combinations(solids, 2):
            if a.obj == b.obj:
                continue
            cloth = "cloth" in (a.role, b.role)
            if not cloth and a.actor and a.actor == b.actor:
                continue
            if a.name in b.meta.get("allow", []) or b.name in a.meta.get("allow", []):
                continue
            if (np.minimum(a.hi, b.hi) - np.maximum(a.lo, b.lo) <= 0).any():
                continue
            count, depth, at = self.v.overlap(a, b, t["overlap_mm"] / 1000)
            if count < t["overlap_px"] or not count:
                continue
            code = (
                "CLOTH_HIT"
                if cloth and (a.actor or b.actor)
                else "BODY_HIT" if (a.actor or b.actor) else "PROP_HIT"
            )
            p = (np.minimum(a.hi, b.hi) + np.maximum(a.lo, b.lo)) / 2
            self.add(
                code,
                a.name,
                count,
                "overlap_px",
                "px",
                other=b.name,
                pos=p,
                at=at,
                depth_mm=round(1000 * depth, 3),
            )
        if len(solids) > 1:
            self.groups.append("intersection")

    def rig(self):
        t = self.t
        if not self.cast:
            self.note("No actor roles supplied.")
        for name, cast in self.cast.items():
            for label, control, code in [
                ("hand", "hands", "EXTRA_HAND"),
                ("foot", "feet", "EXTRA_FOOT"),
            ]:
                visible = list(
                    dict.fromkeys(
                        p.obj
                        for p in cast
                        if p.role == label and p.visible >= t["visible_px"]
                    )
                )
                if len(visible) > t[control]:
                    obj = next(p for p in cast if p.obj == visible[-1])
                    self.add(code, obj.name, len(visible), control, "count")
        if self.cast:
            self.groups.append("limbs")
        rigs = self.s.get("rigs", {})
        if not rigs:
            self.note("Missing joint and stance annotations.")
        for actor, spec in rigs.items():
            self.groups.append("pose")
            for a, b, c, axis in spec.get("fingers", []):
                u = unit(self.p[b] - self.p[a])
                v = unit(self.p[c] - self.p[b])
                angle = np.degrees(np.arctan2(np.cross(u, v) @ unit(V(axis)), u @ v))
                if angle < -t["reverse_deg"]:
                    self.add("BEND_BACK", b, -angle, "reverse_deg", "degree")
                if angle > t["flexion_deg"]:
                    self.add("BEND_HIGH", b, angle, "flexion_deg", "degree")
            for grip in spec.get("grips", []):
                obj = self.mapping[grip["target"]]
                distances = []
                for tag in grip["tips"]:
                    x = self.p[tag]
                    # Closest surface of the target triangles to the fingertip.
                    dist = surface_distance(x, obj) * 1000
                    distances.append(float(dist))
                n = sum(d <= t["grip_mm"] for d in distances)
                if n < t["contact_count"]:
                    self.add(
                        "GRIP",
                        obj.name,
                        n,
                        "contact_count",
                        "count",
                        tip_gap_mm=np.round(distances, 3).tolist(),
                    )
            contacts = []
            for key, toe in spec.get("feet", []):
                delta = self.p[toe][:2] - self.p[key][:2]
                angle = degrees(delta, V(spec.get("forward", [0, -1]))[:2])
                if angle > t["toe_deg"]:
                    self.add("TOE", key, angle, "toe_deg", "degree")
                p = self.mapping[key]
                if key in spec.get("stance", []):
                    contacts.extend(p.p[p.p[:, 2] < p.lo[2] + 0.035, :2])
            if contacts and spec.get("mass"):
                weights = spec["mass"]
                mean = sum(self.p[x] * w for x, w in weights.items()) / sum(
                    weights.values()
                )
                d = outside_hull(mean[:2], contacts) * 1000
                if d > t["balance_mm"]:
                    self.add("BALANCE", actor, d, "balance_mm", "mm", pos=mean)
        if not any(r.get("grips") for r in rigs.values()):
            self.note("No declared grasp.")
        if not any(r.get("fingers") for r in rigs.values()):
            self.note("No finger axes.")

    def motion(self):
        s = self.s
        t = self.t
        frames = s.get("frames", [])
        if len(frames) < 2:
            self.note("Motion requires a clip or sampled landmark frames.")
            return
        fps = float(s.get("fps", 24))
        names = sorted(set.intersection(*(set(f) for f in frames)))
        points = {k: V([fr[k] for fr in frames], float) for k in names}
        if not names:
            self.note("No persistent motion landmarks.")
            return
        self.groups.append("motion")
        peak = np.zeros(len(frames) - 1)
        for key, p in points.items():
            if p.shape != (len(frames), 3) or not np.isfinite(p).all():
                raise ValueError("invalid track " + key)
            distance = np.linalg.norm(np.diff(p, axis=0), axis=1) * 1000
            k = int(np.argmax(distance))
            if distance[k] > t["jump_mm"]:
                self.add(
                    "JUMP", key, distance[k], "jump_mm", "mm", frame=k + 1, pos=p[k + 1]
                )
            peak = np.maximum(peak, distance)
        for key, start, end in s.get("planted", []):
            a = points[key][start : end + 1, :2]
            slip = np.linalg.norm(a - a[0], axis=1) * 1000
            i = int(np.argmax(slip))
            if slip[i] > t["slide_mm"]:
                self.add(
                    "SLIDE",
                    key,
                    slip[i],
                    "slide_mm",
                    "mm",
                    frame=start + i,
                    pos=points[key][start + i],
                )
        for a, b in s.get("bones", []):
            d = np.linalg.norm(points[a] - points[b], axis=1)
            change = abs(d / d[0] - 1) * 100 if d[0] > 0.0001 else np.zeros_like(d)
            i = int(np.argmax(change))
            if change[i] > t["stretch_pct"]:
                self.add(
                    "BONE",
                    b,
                    change[i],
                    "stretch_pct",
                    "%",
                    frame=i,
                    parent=a,
                    pos=points[b][i],
                )
        quiet = peak < t["still_mm"]
        edges = np.flatnonzero(np.diff(np.r_[0, quiet, 0]))
        for a, b in edges.reshape(-1, 2):
            span = (b - a) / fps
            if span > t["idle_s"]:
                self.add(
                    "HOLD",
                    names[0],
                    span,
                    "idle_s",
                    "s",
                    frame=int(a),
                    end=int(b),
                    pos=points[names[0]][a],
                )
        for slot, track in s.get("identities", {}).items():
            changes = [i for i in range(1, len(track)) if track[i] != track[i - 1]]
            if len(changes) > t["identity_changes"]:
                self.add(
                    "SWAP",
                    slot,
                    len(changes),
                    "identity_changes",
                    "count",
                    frame=changes[0],
                )
        for field in ["planted", "bones", "identities"]:
            if not s.get(field):
                self.note("No " + field + " annotation.")

    def framing(self):
        v = self.v
        t = self.t
        cast = self.cast.get(self.main, [])
        self.groups.append("camera")
        clipped = set()
        for code, mask in [
            ("BLACK", v.gray < t["low_luma"]),
            ("WHITE", v.gray > t["high_luma"]),
        ]:
            percent = 100 * mask.mean()
            if percent > t["clipped_pct"]:
                yy, xx = np.nonzero(mask)
                self.add(
                    code,
                    "camera",
                    percent,
                    "clipped_pct",
                    "%",
                    at=[xx.mean(), yy.mean()],
                    scope="frame",
                )
                clipped.add(code)
        if abs(v.roll) > t["roll_deg"]:
            self.add(
                "ROLL",
                "camera",
                abs(v.roll),
                "roll_deg",
                "degree",
                at=[v.w * 0.17, v.h * 0.48],
            )
        if not cast:
            self.note("Designate a main actor to test framing and subject contrast.")
            return
        first = next((p for p in cast if p.role == "body"), cast[0])
        dist = np.linalg.norm(first.c - v.eye)
        if dist < t["camera_m"]:
            self.add("NEAR", first.name, dist, "camera_m", "m")
        projected = v.main_z < INF
        visible = (v.z + 1.0e-4 >= v.main_z) & projected
        if np.any(projected):
            hidden = 100 * (1 - visible.sum() / projected.sum())
            if hidden > t["cover_pct"]:
                yy, xx = np.nonzero(projected & ~visible)
                self.add(
                    "COVER",
                    first.name,
                    hidden,
                    "cover_pct",
                    "%",
                    at=[float(xx.mean()), float(yy.mean())],
                )
        else:
            self.add("COVER", first.name, 100, "cover_pct", "%")
        heads = [p for p in cast if p.role == "head"]
        if not heads:
            self.note("No head landmark.")
        for p in heads:
            uv = v.project(p.p)
            x, y = uv[:, :2].min(0)
            r, b = uv[:, :2].max(0)
            cut = max(-x, -y, r - v.w, b - v.h)
            if cut > t["clip_px"]:
                self.add("CROP", p.name, cut, "clip_px", "px", at=[(x + r) / 2, y])
            if not p.visible:
                continue
            for pillar in [
                a
                for a in self.parts
                if a.role == "pillar" and a.visible >= t["visible_px"]
            ]:
                box = (
                    max(0, int(x)),
                    max(0, int(y - (b - y) * 0.4)),
                    min(v.w, int(r) + 1),
                    min(v.h, int(y) + 3),
                )
                if not positive(box):
                    continue
                pbox = crop(box, pillar.box)
                if not positive(pbox):
                    continue
                region = sub(v.whole, pbox)
                mask = (v.id[region] == pillar.index) & (
                    v.z[region] > np.median(uv[:, 2])
                )
                # The projected shaft must continue behind the head, not merely pass nearby.
                both = crop(p.box, pillar.box)
                if not positive(both):
                    continue
                depth = v.layers(pillar)[sub(pillar.box, both)][:, :, 0]
                part = v.id[sub(v.whole, both)] == p.index
                n = ((depth < INF) & part).sum()
                if n and mask.sum() >= t["pillar_px"]:
                    self.add(
                        "POST",
                        p.name,
                        mask.sum(),
                        "pillar_px",
                        "px",
                        at=[(x + r) * 0.5, y],
                        other=pillar.name,
                    )
        if not np.any(visible):
            return
        self.groups.append("light")
        a = v.gray[visible]
        for k, key in [("BLACK", a < t["low_luma"]), ("WHITE", a > t["high_luma"])]:
            pct = 100 * key.mean()
            if pct > t["clipped_pct"] and k not in clipped:
                self.add(k, first.name, pct, "clipped_pct", "%", scope="actor")
                clipped.add(k)
        # Background annulus around visible subject pixels.
        border = np.zeros_like(visible)
        n = max(3, v.h // 25)
        for ax in (0, 1):
            for step in (n, -n):
                other = np.roll(visible, step, axis=ax)
                skip = [slice(None), slice(None)]
                skip[ax] = slice(0, n) if step > 0 else slice(-n, None)
                other[tuple(skip)] = False
                border |= other
        border &= ~projected
        if not clipped and border.any() and t["low_luma"] < a.mean() < t["high_luma"]:
            contrast = abs(v.gray[border].mean() - a.mean())
            if contrast < t["contrast"]:
                self.add("FLAT", first.name, contrast, "contrast", "linear")
        for shadow in self.s.get("shadows", []):
            a, b = shadow
            direction = self.p[b][:2] - self.p[a][:2]
            if (
                np.linalg.norm(direction) > 0.0001
                and np.linalg.norm(v.source[:2]) > 0.0001
            ):
                delta = degrees(direction, -v.source[:2])
                if delta > t["shadow_deg"]:
                    self.add("SHADOW", b, delta, "shadow_deg", "degree")
        if not self.s.get("shadows"):
            self.note("No marked shadow tips.")

    def sizes(self):
        t = self.t
        people = []
        for name, cast in self.cast.items():
            parts = [p for p in cast if p.role in ("body", "head", "foot", "leg")]
            if not parts:
                continue
            h = float(max(p.hi[2] for p in parts) - min(p.lo[2] for p in parts))
            if h < 0.05:
                continue
            people.append(h)
            if not t["body_min_m"] <= h <= t["body_max_m"]:
                self.add(
                    "HEIGHT",
                    parts[0].name,
                    h,
                    "body_min_m" if h < t["body_min_m"] else "body_max_m",
                    "m",
                )
        h = self.s.get("reference_height", float(np.median(people)) if people else 1.7)
        if not people and "reference_height" not in self.s:
            self.note("Using 1.70 m reference height.")
        self.groups.extend(["size", "repeat"])
        groups = {}
        for p in self.mapping.values():
            if p.visible < t["visible_px"]:
                continue
            if p.role in ("door", "chair", "cup"):
                height = (
                    p.meta.get("seat_height", p.hi[2] - p.lo[2])
                    if p.role == "chair"
                    else p.hi[2] - p.lo[2]
                )
                ratio = height / h
                a, b = p.role + "_min", p.role + "_max"
                if not t[a] <= ratio <= t[b]:
                    self.add(
                        p.role.upper(),
                        p.name,
                        ratio,
                        a if ratio < t[a] else b,
                        "ratio",
                        reference_m=round(h, 4),
                    )
            if p.meta.get("family"):
                groups.setdefault(p.meta["family"], []).append(p)
        for family, props in groups.items():
            for p in props:
                same = [
                    q
                    for q in props
                    if bearing(q.heading, p.heading) <= t["bearing_deg"]
                ]
                if len(same) < max(3, t["copies"]):
                    continue
                xy = V([q.c for q in same])
                centered = xy - xy.mean(0)
                r = np.linalg.svd(centered, full_matrices=False)[2][0]
                u = centered @ r
                gaps = np.diff(np.sort(u))
                # An occluder can remove one copy from a regular row.
                pitch = np.median(gaps)
                if pitch > 1.0e-7:
                    gaps = gaps / np.clip(np.rint(gaps / pitch), 1, 2)
                err = np.max(np.linalg.norm(centered - u[:, None] * r, axis=1)) * 1000
                if (
                    err <= t["line_mm"]
                    and gaps.mean() > 0
                    and gaps.std() / gaps.mean() <= t["spacing_cv"]
                ):
                    self.add(
                        "REPEAT",
                        same[len(same) // 2].name,
                        len(same),
                        "copies",
                        "count",
                        family=family,
                    )
                    break

    def run(self):
        self.physical()
        self.rig()
        self.motion()
        self.framing()
        self.sizes()
        return self.issues


def surface_distance(x, obj):
    tri = obj.p[obj.f].astype(float)
    a, b, c = tri.transpose(1, 0, 2)
    n = unit(np.cross(b - a, c - a))
    best = np.full(len(a), np.inf)
    inside = np.linalg.norm(n, axis=1) > 0.99
    for u, v in [(a, b), (b, c), (c, a)]:
        d = v - u
        length = np.maximum(np.sum(d * d, axis=1), 1.0e-16)
        ratio = np.clip(np.sum((x - u) * d, axis=1) / length, 0, 1)
        edge = x - u - d * ratio[:, None]
        best = np.minimum(best, np.linalg.norm(edge, axis=1))
        inside &= np.sum(np.cross(d, x - u) * n, axis=1) >= 0
    best[inside] = abs(np.sum((x - a) * n, axis=1)[inside])
    return best.min()
