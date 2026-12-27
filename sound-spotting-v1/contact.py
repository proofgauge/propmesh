"""Motion in metres and source frames. Each track is a single physical pair."""

from math import sqrt, isfinite
import re


def number(x):
    result = float(x)
    if not isfinite(result):
        raise ValueError("non-finite number")
    return result


def xyz(value):
    if len(value) != 3:
        raise ValueError("3 coordinates required")
    return tuple(map(number, value))


def diff(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def mag(a):
    return sqrt(dot(a, a))


def unit(a):
    d = mag(a)
    if d <= 1.0e-12:
        raise ValueError("zero direction")
    return tuple(x / d for x in a)


def clip(x, a, b):
    return max(a, min(x, b))


ACTIONS = ("hit", "place", "release", "scrape", "drop", "close", "step")
LABELS = dict(zip(ACTIONS, ["当たった", "置いた", "離した", "こすれた", "落ちた", "閉まった", "足音"]))


def material_pair(source):
    m = source["materials"]
    if isinstance(m, str):
        m = m.split("+")
    if len(m) != 2 or not all(
        isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", x) for x in m
    ):
        raise ValueError("materials require two material codes")
    return [x.lower() for x in m]


def event(source, tag, f, p, speed, duration=0.0):
    if tag not in LABELS:
        raise ValueError("unknown event " + str(tag))
    mats = material_pair(source)
    mass = number(source.get("mass_kg", 1.0))
    if mass <= 0 or speed < 0 or duration < 0:
        raise ValueError("mass, speed or duration")
    # Equivalent normal kinetic energy. A scrape is driven by tangential speed.
    power = number(source.get("strength", 1.0 - 1.0 / (1.0 + sqrt(mass) * speed * 2.2)))
    if not 0 <= power <= 1:
        raise ValueError("strength outside [0,1]")
    return dict(
        actor=str(source["actor"]),
        target=str(source["target"]),
        materials=mats,
        action=tag,
        frame=f,
        point=p,
        duration=duration,
        speed_m_s=speed,
        strength=power,
        foot=tag == "step" or source.get("foot") is True,
        allow=source.get("footsteps") in (True, "出す"),
        distance_m=source.get("distance_m"),
        pan=source.get("pan"),
    )


def from_row(row, fps):
    if ("frame" in row) == ("time_s" in row):
        raise ValueError("supply frame or time_s")
    k = number(row["frame"]) if "frame" in row else number(row["time_s"]) * fps
    p = xyz(row.get("point", [row.get(a, 0) for a in "xyz"]))
    return event(
        row,
        row["action"],
        k,
        p,
        number(row.get("speed_m_s", 0.45)),
        number(row.get("duration_s", 0)) * fps,
    )


def trace(track, fps):
    """A sphere against a plane, a fixed point, or a second moving sphere."""
    for key in ("free", "hinged", "foot"):
        if key in track and type(track[key]) is not bool:
            raise ValueError("boolean " + key)
    rows = track["samples"]
    if len(rows) < 2:
        raise ValueError("short track")
    if len({len(row) for row in rows}) != 1:
        raise ValueError("inconsistent samples")
    n = len(rows[0])
    plane = track.get("plane")
    ref = track.get("target_point")
    if not ((n == 7 and plane is None and ref is None) or (n == 4 and (plane is None) != (ref is None))):
        raise ValueError("specify exactly one surface or point")
    if plane is not None:
        normal = unit(xyz(plane["normal"]))
        ref = plane["origin"]
    if ref is not None:
        ref = xyz(ref)
    r = number(track.get("radius_m", 0))
    other = number(track.get("target_radius_m", 0))
    if min(r, other) < 0:
        raise ValueError("negative radius")
    r += other
    times = []
    points = []
    local = []
    gap = []
    for row in rows:
        k = number(row[0])
        if times and k <= times[-1]:
            raise ValueError("sample frames must increase")
        times.append(k)
        p = xyz(row[1:4])
        points.append(p)
        q = diff(p, ref if n == 4 else xyz(row[4:]))
        local.append(q)
        gap.append((dot(q, normal) if plane is not None else mag(q)) - r)
    enter = number(track.get("contact_m", 0.0015))
    leave = number(track.get("release_m", 0.005))
    if not 0 <= enter < leave:
        raise ValueError("contact must be below release")
    if plane is not None and "free" not in track and not track.get("hinged") and not track.get("foot"):
        # Require sustained normal acceleration AND approach to this surface.
        # Linear lowering never triggers this inference.
        successive = 0
        for i in range(2, len(times)):
            dt0 = (times[i - 1] - times[i - 2]) / fps
            dt1 = (times[i] - times[i - 1]) / fps
            v0 = (gap[i - 2] - gap[i - 1]) / dt0
            v1 = (gap[i - 1] - gap[i]) / dt1
            accel = 2 * (v1 - v0) / (dt0 + dt1)
            if 8.4 < accel < 11.2 and gap[i - 1] > leave and v1 > 0.38:
                successive += 1
            else:
                successive = 0
            if successive >= 3:
                track = dict(track, free=True)
                break
    on = None
    intervals = []
    for j, d in enumerate(gap):
        if on is None and d <= enter:
            on = j
        elif on is not None and d > leave:
            intervals.append((on, j - 1))
            on = None
    if on is not None:
        intervals.append((on, len(rows) - 1))
    out = []

    def action(held):
        if track.get("foot"):
            return "step"
        if track.get("hinged"):
            return "close"
        if track.get("free"):
            return "drop"
        return "place" if held else "hit"

    def rate(i):
        return fps / (times[i + 1] - times[i])

    def swept(i, threshold):
        q = local[i]
        v = diff(local[i + 1], q)
        if plane is not None:
            return clip((gap[i] - threshold) / (gap[i] - gap[i + 1]), 0.0, 1.0)
        a = dot(v, v)
        if a < 1.0e-20:
            return None
        b = dot(v, q)
        c = dot(q, q) - (r + threshold) ** 2
        disc = b * b - a * c
        if disc < 0:
            return None
        t = (-b - sqrt(disc)) / a
        return t if 0 <= t <= 1 else None

    def between(i, u):
        return (
            times[i] + u * (times[i + 1] - times[i]),
            [x + (y - x) * u for x, y in zip(points[i], points[i + 1])],
        )

    if plane is None:
        # Catch pass-through when neither sampled endpoint is inside the sphere.
        for i in range(len(rows) - 1):
            if min(gap[i], gap[i + 1]) <= leave:
                continue
            u = swept(i, 0.0)
            if u is not None:
                k, p = between(i, u)
                out.append(event(track, action(False), k, p, mag(diff(local[i + 1], local[i])) * rate(i)))
    if plane is not None and track.get("free"):
        # A rapidly bouncing ball can be above the plane in both frames.
        # Infer the zero of ballistic height only if it also rebounds.
        gravity = number(track.get("gravity_m_s2", 9.81))
        if gravity <= 0:
            raise ValueError("gravity must be positive")
        for i in range(1, len(rows) - 2):
            if min(gap[i : i + 2]) <= enter:
                continue
            incoming = (gap[i - 1] - gap[i]) * rate(i - 1) + 0.5 * gravity / rate(i - 1)
            outgoing = (gap[i + 2] - gap[i + 1]) * rate(i + 1) + 0.5 * gravity / rate(i + 1)
            if min(incoming, outgoing) < 0.075 or gap[i - 1] <= gap[i]:
                continue
            hit_speed = sqrt(incoming**2 + 2 * gravity * gap[i])
            u = 2 * gap[i] * rate(i) / (hit_speed + incoming)
            if not 0 < u < 1:
                continue
            tail = (1 - u) / rate(i)
            if abs(gap[i + 1] - tail * (outgoing + 0.5 * gravity * tail)) > max(
                0.0025, 0.04 * gap[i + 1]
            ):
                continue
            k, p = between(i, u)
            depth = gap[i] * (1 - u) + gap[i + 1] * u
            out.append(event(track, "drop", k, [x - depth * y for x, y in zip(p, normal)], hit_speed))
    for start, end in intervals:
        held = (times[end] - times[start]) / fps >= 0.115

        def tangent(i):
            delta = diff(local[i + 1], local[i])
            return sqrt(max(0, dot(delta, delta) - (gap[i + 1] - gap[i]) ** 2)) * rate(i)

        def steady(a, b):
            return a > 0.04 and b > 0.04 and abs(a - b) < 0.18 * max(a, b)

        if start:
            i = start - 1
            s = (gap[i] - gap[start]) * rate(i)
            u = swept(i, 0.0) if gap[start] < 0 else None
            k, p = between(i, 1.0 if u is None else u)
            if plane is not None and held and i >= 2 and abs(gap[start]) < 0.0001:
                # A clipped stop often happens between samples. Intersect the
                # incoming trajectory with the surface, only inside the last step.
                incoming = (gap[i - 1] - gap[i]) * rate(i - 1)
                prior = (gap[i - 2] - gap[i - 1]) * rate(i - 2)
                gravity = number(track.get("gravity_m_s2", 9.81)) if track.get("free") else 0.0
                if gravity:
                    incoming += gravity * 0.5 / rate(i - 1)
                    prior += gravity * (0.5 / rate(i - 2) + 1.0 / rate(i - 1))
                if steady(incoming, prior):
                    contact_speed = sqrt(incoming**2 + 2 * gravity * gap[i])
                    frac = 2 * gap[i] * rate(i) / (incoming + contact_speed)
                    if 0.0 < frac < 1.0:
                        k, pos = between(i, frac)
                        depth = gap[i] * (1 - frac) + gap[start] * frac
                        p = [x - depth * y for x, y in zip(pos, normal)]
                        s = contact_speed
            # Last sample can have nearly zero speed after a cushioned stop.
            if i:
                s = max(s, 0.55 * (gap[i - 1] - gap[i]) * rate(i - 1))
            out.append(event(track, action(held), k, p, max(s, 0)))
        if held and not track.get("foot"):
            # Finite-state gate on speed in the tangent plane.
            begin = None
            peak = 0
            for i in range(start, end + 1):
                t = 0.0
                if i < end:
                    t = tangent(i)
                if begin is None and t >= 0.052:
                    begin = i
                if begin is not None:
                    peak = max(peak, t)
                    if t < 0.029:
                        start_rub = times[begin]
                        end_rub = times[i]
                        if i >= begin + 3:
                            if steady(tangent(begin + 1), tangent(begin + 2)):
                                start_rub += (
                                    max(0.0, 1 - tangent(begin) / tangent(begin + 1)) * fps / rate(begin)
                                )
                            if steady(tangent(i - 2), tangent(i - 3)):
                                end_rub -= (
                                    max(0.0, 1 - tangent(i - 1) / tangent(i - 2)) * fps / rate(i - 1)
                                )
                        span = end_rub - start_rub
                        if span / fps >= 0.072:
                            out.append(event(track, "scrape", start_rub, points[begin], peak, span))
                        begin = None
                        peak = 0
            if end + 1 < len(gap) and not track.get("free"):
                speed = (gap[end + 1] - gap[end]) * rate(end)
                k, p = between(end, clip((enter - gap[end]) / (gap[end + 1] - gap[end]), 0, 1))
                if end + 3 < len(gap) and -1.0e-8 <= gap[end] <= leave:
                    u = (gap[end + 2] - gap[end + 1]) * rate(end + 1)
                    v = (gap[end + 3] - gap[end + 2]) * rate(end + 2)
                    if steady(u, v):
                        k = max(times[end - 1], times[end + 1] - gap[end + 1] * fps / u)
                        p = points[end]
                        speed = u
                out.append(event(track, "release", k, p, speed))
    return sorted(out, key=lambda e: e["frame"])
