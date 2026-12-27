"""Evidence and non-overlapping recommendations for a cut review."""

import math, time
from pathlib import Path
import numpy as np
from media import read_video, audio
from sheets import limits, scenes, speech

NAMES = {
    "hold": ("画面の静止", "動きが戻る直前まで切る"),
    "light": ("照明だけ変化", "人物か手元を動かす"),
    "person": ("上体枠が静止", "手元に近づくか視線を動かす"),
    "layout": ("構図の反復", "距離か視点を変える"),
    "news": ("新規要素の空白", "作業に関わる物を足す"),
    "miss": ("声と物のずれ", "呼んだ物を先に見せる"),
    "silence": ("音の空白", "意図した間か確認して詰める"),
    "fast": ("速い説明", "言葉を減らし間を空ける"),
    "flash": ("点滅に注意", "明暗差か切替回数を減らす"),
}


def runs(t, mask, stop, gap=0.0):
    # True bins cover the half-open interval until the next timestamp.
    d = np.diff(np.r_[0, mask.astype("i1"), 0])
    spans = []
    for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True):
        begin = float(t[a])
        end = float(t[b]) if b < len(t) else float(stop)
        if spans and begin - spans[-1][1] <= gap + 1e-7:
            spans[-1][1] = end
        else:
            spans.append([begin, end])
    return spans


def overlap(a, b):
    return max(0.0, min(a["end"], b["end"]) - max(a["start"], b["start"]))


def notices(shots, signatures, duration, c):
    seen = {k: set() for k in ("place", "people", "objects", "labels")}
    added = []
    last = {k: None for k in seen}
    first = 0.0
    prev = None
    groups = []
    for j, s in enumerate(shots):
        sig = signatures[j]
        for field in seen:
            new = s[field] - seen[field]
            if new:
                added.append(
                    dict(
                        time=s["start"],
                        kind=field,
                        count=len(new),
                        gap=(
                            None
                            if last[field] == None
                            else round(s["start"] - last[field], 4)
                        ),
                    )
                )
                last[field] = s["start"]
                seen[field].update(new)
        same = False
        if prev != None and abs(shots[prev]["end"] - s["start"]) < 1e-5:
            old = shots[prev]
            if s["layout"] and old["layout"]:
                same = s["layout"] == old["layout"]
            elif sig is not None and signatures[prev] is not None:
                same = (
                    float(np.linalg.norm(sig - signatures[prev]))
                    <= c["layout_distance"]
                )
        if not same:
            first = s["start"]
            groups.append(dict(start=first, end=s["end"], cuts=1))
        else:
            groups[-1]["end"] = s["end"]
            groups[-1]["cuts"] += 1
        prev = j
    return added, groups


def evaluate(movie, scene_table, cues, settings=None):
    started = time.perf_counter()
    c = limits(settings)
    shots = scenes(scene_table)
    voice = speech(cues, shots, c)
    duration, origin, heard, values, signatures, ts, pairs, area = read_video(
        movie, shots, c
    )
    if any(
        s["start"] >= duration
        or s["end"]
        > duration + max(0.001, float(np.max(np.diff(ts))) if len(ts) > 1 else 0.001)
        for s in shots + voice
    ):
        raise ValueError("Table extends past video")
    t, shot, quiet, aged, median, oldest, actor, core, level, change, lighting = (
        values.T
    )
    volumes, delta, bands = audio(movie, origin, heard, duration, c, t)
    added, layouts = notices(shots, signatures, duration, c)
    speed = np.zeros(len(t))
    switch = np.zeros(len(t), bool)
    shifts = []
    last = None
    for row in voice:
        part = (t >= row["start"]) & (t < row["end"])
        rate = row["speed"]
        speed[part] += rate
        if last and rate and max(last / rate, rate / last) >= c["speed_jump"]:
            shifts.append(
                dict(time=row["start"], before=round(last, 3), after=round(rate, 3))
            )
            switch[min(len(t) - 1, np.searchsorted(t, row["start"]))] = True
        if rate:
            last = rate
    candidates = []

    def add(key, a, b, bonus=0.0):
        b = min(b, duration)
        if b <= a:
            return
        score = (
            c["weight_" + key]
            + bonus
            + min(c["max_bonus"], (b - a) * c["length_bonus"])
        )
        if a < c["intro_s"]:
            score += c["intro_bonus"]
        reason, action = NAMES[key]
        candidates.append(
            dict(
                code=key,
                reason=reason,
                action=action,
                start=round(float(a), 4),
                end=round(float(b), 4),
                score=round(min(100.0, score), 2),
            )
        )

    for a, b in runs(t, quiet >= c["quiet_area"], duration, c["min_gap_s"]):
        section = (t >= a) & (t < b)
        only = np.mean(lighting[section]) >= c["light_fraction"]
        key = "light" if only else "hold"
        if b - a >= c["light_hold_s" if only else "quiet_hold_s"]:
            add(key, a, b)
    for a, b in runs(
        t, (core >= 0) & (core < c["region_motion"]), duration, c["min_gap_s"]
    ):
        if b - a >= c["person_hold_s"]:
            add("person", a, b)
    if heard:
        for a, b in runs(t, volumes <= c["silence_db"], duration):
            if b - a >= c["silence_s"]:
                add("silence", a, b)
    for a, b in runs(t, speed >= c["speed_high"], duration):
        add("fast", a, b)
    missing = [v for v in voice if v["missing"]]
    bursts = []
    for j, q in enumerate(missing):
        end = q["start"] + c["miss_window_s"]
        group = [q]
        for k in range(j + 1, len(missing)):
            if missing[k]["start"] > end:
                break
            group.append(missing[k])
        if sum(v["missing"] for v in group) < c["misses"]:
            continue
        stop = group[-1]["start"] + c["cue_window_s"]
        if bursts and q["start"] <= bursts[-1][1]:
            bursts[-1][1] = max(bursts[-1][1], stop)
        else:
            bursts.append([q["start"], stop])
    for a, b in bursts:
        add("miss", a, b)
    times = sorted(set([0.0, duration] + [x["time"] for x in added]))
    dry = []
    for a, b in zip(times, times[1:]):
        if b - a >= c["news_gap_s"]:
            dry.append(dict(start=a, end=b))
            add("news", a, b)
    for g in layouts:
        if g["end"] - g["start"] >= c["layout_hold_s"]:
            both = any(overlap(g, y) >= c["news_gap_s"] for y in dry)
            add("layout", g["start"], g["end"], c["weight_news"] if both else 0.0)
    for a, b in runs(ts, pairs > c["flash_pairs"], duration, c["min_gap_s"]):
        add("flash", max(0.0, a - c["flash_window_s"]), b)
    # Keep the full list. Suppress duplicate locations in the short review.
    ranked = []
    for v in sorted(candidates, key=lambda r: (-r["score"], r["start"], r["code"])):
        if any(
            overlap(v, u)
            >= c["merge_part"] * min(u["end"] - u["start"], v["end"] - v["start"])
            for u in ranked
        ):
            continue
        ranked.append(v)
        if len(ranked) >= c["rank_limit"]:
            break
    events = [
        dict(
            start=round(q["start"], 4),
            end=round(q["end"], 4),
            units_s=round(q["speed"], 3),
            mentions=q["mentions"],
            missing=q["missing"],
        )
        for q in voice
    ]

    def point(x):
        return round(float(x), 4)

    arr = dict(
        t=t,
        quiet=quiet,
        aged=aged,
        median=median,
        oldest=oldest,
        actor=actor,
        core=core,
        level=level,
        change=change,
        lighting=lighting,
        volumes=volumes,
        delta=delta,
        bands=bands,
        speed=speed,
        switch=switch,
        shot=shot,
    )
    report = dict(
        duration_s=point(duration),
        frames=len(ts),
        audio=heard,
        uncovered_s=point(
            max(0.0, duration - sum(s["end"] - s["start"] for s in shots))
        ),
        motion_samples=len(t),
        max_pairs=int(max(pairs)),
        peak_area=point(max(area)),
        new=added,
        layout=layouts,
        cues=events,
        rate_changes=shifts,
        bed_changes=[point(v) for v in t[bands]],
        alerts=sorted(candidates, key=lambda r: r["start"]),
        top=ranked,
        review=any(v["score"] >= c["alert_level"] for v in candidates),
        intro_s=point(min(duration, c["intro_s"])),
        intro_alerts=[v for v in candidates if v["start"] < c["intro_s"]],
        analysis_s=point(time.perf_counter() - started),
    )
    return report, arr, (ts, pairs, area), c
