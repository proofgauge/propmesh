"""Monotone edit alignment across a whole recording, with explicit gap operations."""

import json, numpy as np
from collections import Counter, defaultdict
from pathlib import Path


def sequence(a, b):
    """Anti-diagonal DP with a byte backpointer per word pair; do not truncate insertions."""
    n, m = len(a), len(b)
    if (n + 1) * (m + 1) > 128000000:
        raise ValueError("Split recordings above 128 million word pairs")
    code = {v: j for j, v in enumerate(dict.fromkeys(a + b))}
    A = np.array([code[w] for w in a], int)
    B = np.array([code[w] for w in b], int)
    prev = np.zeros((n + 1, m + 1), "B")
    d2 = np.zeros(n + 2, int)
    d1 = d2.copy()
    cur = d1.copy()
    for s in range(1, n + m + 1):
        ix = np.arange(max(1, s - m), min(n, s - 1) + 1)
        if s <= n:
            cur[s] = 3 * s
        if s <= m:
            cur[0] = 3 * s
        j = s - ix
        match = d2[ix - 1] + (A[ix - 1] != B[j - 1]) * 4
        drop = d1[ix - 1] + 3
        add = d1[ix] + 3
        lo = np.minimum(np.minimum(drop, add), match)
        cur[ix] = lo
        prev[ix, j] = np.where(match == lo, 0, np.where(drop == lo, 1, 2))
        d2, d1, cur = d1, cur, d2
    path = []
    while n or m:
        how = int(prev[n, m]) if n and m else (1 if n else 2)
        if how != 2:
            n -= 1
        if how != 1:
            m -= 1
        path.append((n if how != 2 else None, m if how != 1 else None))
    return path[::-1]


def issue(code, line, detail="", ms=None):
    return dict(code=code, line=line, detail=detail, ms=ms)


def flatten(units):
    return [t for u in units if u.kind != "sound" for t in u.tokens]


def hints(path, toks, total):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if len(data) != len(toks):
        raise ValueError("Word count in timing file differs from display tokens")
    end = 0
    for i, (t, r) in enumerate(zip(toks, data), 1):
        a = round(r["start"] * 1000)
        b = round(r["end"] * 1000)
        if t.raw != r["word"] or not end <= a < b <= total:
            raise ValueError("Timing mismatch at word " + str(i))
        end = b
        t.start = a
        t.end = b
        t.source = "provided"


def audit(units, rows, missing, total, clock=None):
    toks = flatten(units)
    key = []
    ids = []
    for j, t in enumerate(toks):
        key.extend(t.spoken)
        ids.extend([j] * len(t.spoken))
    if clock:
        hints(clock, toks, total)
    errors = []
    reviews = []
    lanes = {}
    for field in ["open", "guided"]:
        actual = [dict(w, block=j) for j, row in enumerate(rows) for w in row[field]]
        path = sequence(key, [w["word"] for w in actual])
        table = {}
        extras = []
        for i, j in path:
            if i is not None and j is not None:
                table[i] = actual[j]
            elif j is not None:
                extras.append(actual[j])
        lanes[field] = table, extras

    def found(field, i):
        return lanes[field][0].get(i, {})

    def exact(field, i):
        return found(field, i).get("word") == key[i]

    anchors = defaultdict(list)
    owners = defaultdict(list)
    support = Counter()
    for i, j in enumerate(ids):
        raw = found("open", i)
        guided = found("guided", i)
        take = guided if exact("guided", i) else raw if exact("open", i) else None
        if take:
            anchors[j].append(take)
            support[toks[j].unit] += 1
            owners[take["block"]].append(toks[j].unit)
    orphan = []
    for j, row in enumerate(rows):
        if not owners[j]:
            heard = " ".join(v["word"] for v in row["open"]) or "[unclear]"
            errors.append(issue("audio_only", None, heard, row["start"]))
            orphan.append(j)
    # Activity edges supply onsets for the first aligned unit in a speech island.
    by_unit = defaultdict(list)
    for j, candidates in owners.items():
        for k in set(candidates):
            by_unit[k].append(j)
    for k, u in enumerate(units):
        if u.kind == "sound":
            continue
        n = sum(len(t.spoken) for t in u.tokens)
        if not support[k]:
            errors.append(issue("script_only", k + 1, u.text))
            continue
        if support[k] * 2 < n:
            errors.append(issue("weak_match", k + 1, u.text))
        for t in u.tokens:
            if not t.spoken:
                reviews.append(issue("unvoiced_symbol", k + 1, t.raw))
    for i, j in enumerate(ids):
        t = toks[j]
        if not exact("open", i) or not exact("guided", i):
            a = found("open", i)
            g = found("guided", i)
            msg = " / ".join((key[i], a.get("word", "∅"), g.get("word", "∅")))
            event = issue("recognition_variant", t.unit + 1, msg, g.get("start", a.get("start")))
            reviews.append(event)
            if not exact("open", i) and not exact("guided", i) and support[t.unit]:
                errors.append(issue("word_mismatch", t.unit + 1, msg, event["ms"]))
    for field in lanes:
        for w in lanes[field][1]:
            if w["block"] in orphan:
                continue
            reviews.append(issue(field + "_extra", None, w["word"], w["start"]))
            if field == "guided":
                errors.append(issue("extra_word", None, w["word"], w["start"]))
    if missing:
        reviews.append(issue("out_of_vocabulary", None, ", ".join(missing)))
    for j, t in enumerate(toks):
        if not anchors[j]:
            continue
        a = min(x["start"] for x in anchors[j])
        b = max(x["end"] for x in anchors[j])
        if clock:
            if a > t.end + 300 or b < t.start - 300:
                errors.append(issue("clock_drift", t.unit + 1, t.raw, a))
        else:
            t.start = a
            t.end = b
            t.source = "recognizer"
    for k, u in enumerate(units):
        if not by_unit[k]:
            continue
        i, j = min(by_unit[k]), max(by_unit[k])
        a, b = rows[i]["start"], rows[j]["end"]
        if k == min(owners[i]):
            if clock:
                if abs(u.tokens[0].start - a) > 300:
                    errors.append(issue("onset_drift", k + 1, u.text, a))
            else:
                t = u.tokens[0]
                t.start = a
                t.source = "activity"
                if t.end <= a:
                    t.end = min(
                        b, a + max(30, (b - a) // sum(len(units[h].tokens) for h in set(owners[i])))
                    )
        if not clock and k == max(owners[j]):
            t = u.tokens[-1]
            if 0 <= t.start < b:
                t.end = b
    # Fill uncovered tokens only in the provisional timeline. Keep all disagreements.
    j = 0
    while j < len(toks):
        if toks[j].start >= 0:
            j += 1
            continue
        i = j
        while j < len(toks) and toks[j].start < 0:
            j += 1
        a = toks[i - 1].end if i else 0
        b = toks[j].start if j < len(toks) else total
        slots = max(b - a, j - i)
        for k in range(i, j):
            t = toks[k]
            t.start = a + slots * (k - i) // (j - i)
            t.end = a + slots * (k - i + 1) // (j - i)
            t.source = "interpolated"
    for u in units:
        if u.kind == "sound":
            continue
        u.start = u.tokens[0].start
        u.end = u.tokens[-1].end
    for i, t in enumerate(toks):
        if t.end <= t.start or (i and t.start < toks[i - 1].end) or t.end > total:
            errors.append(issue("word_clock", t.unit + 1, t.raw, t.start))
    return errors, reviews
