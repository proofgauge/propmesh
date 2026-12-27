"""Constrained English line and cue breaks, render and independent output checks."""

import re, html, unicodedata, math
from dataclasses import dataclass
from align import issue
from script import REF


@dataclass
class Cue:
    start: int
    end: int
    lines: list
    unit: int
    begin: int
    stop: int

    @property
    def text(self):
        return " ".join(self.lines)

    @property
    def cps(self):
        return len(self.text) * 1000 / max(1, self.end - self.start)


def score(toks, k):
    if k == len(toks):
        return 0
    left = toks[k - 1].raw.lower()
    right = toks[k].raw.lower()
    if toks[k - 1].lock:
        return math.inf
    if left.endswith((".", "?", "!", ".”", "!”", "?”")):
        return 0
    if left.endswith((",", ":", ";", "—")):
        return 1
    if (
        left
        in "a an the my our this these his her their to at of from for in so that by on and or but can did will would was were is are".split()
    ):
        return 44
    if right in "i we you she he they it".split() and left not in ["and", "but", "or", "that"]:
        return 4
    if (
        right
        in "if before with to from at in and but for so then when while who because or after near beside until".split()
    ):
        return 4
    if right.startswith((",", ":", ";", "?", "!", "—")):
        return 58
    return 13


def display(u, i, j):
    return u.text[u.tokens[i].left : u.tokens[j - 1].right]


def wrap(u, i, j):
    s = display(u, i, j)
    if len(s) <= 42:
        return 0, [s]
    best = math.inf
    lines = []
    for k in range(i + 1, j):
        a, b = display(u, i, k), display(u, k, j)
        if max(len(a), len(b)) > 42:
            continue
        cost = score(u.tokens, k) + abs(len(a) - len(b)) * 0.36 + max(0, 9 - min(len(a), len(b))) * 2
        if cost < best:
            best, lines = cost, [a, b]
    return best + 6, lines


def make(units, total):
    out = []
    for n, u in enumerate(units):
        t = u.tokens
        sz = len(t)
        limit = units[n + 1].start if n + 1 < len(units) else total
        if u.kind == "sound":
            _, lines = wrap(u, 0, sz)
            out.append(Cue(u.start, u.end, lines or [u.text], n, 0, sz))
            continue
        best = {sz: (0, [])}
        for i in range(sz - 1, -1, -1):
            if i and t[i - 1].lock:
                continue
            choice = None
            for j in range(i + 1, sz + 1):
                length = t[j - 1].right - t[i].left
                if length > 85:
                    break
                if j not in best or j < sz and t[j - 1].lock:
                    continue
                loss, lines = wrap(u, i, j)
                if not lines:
                    continue
                a = t[i].start
                release = t[j - 1].end
                bound = t[j].start if j < sz else limit
                need = max(1000, math.ceil(length * 1000 / 17))
                want = max(release, a + need)
                end = min(bound, max(want, min(release + 180, bound - 80)), a + 6000)
                # Prefer continuity to an unintended one-frame blank.
                if 0 < bound - end < 80 and bound <= a + 6000:
                    end = bound
                penalty = max(0, want - end) * 50 + max(0, 1000 - (end - a)) * 75
                cost = best[j][0] + score(t, j) * 1.7 + loss + 38 + max(0, 16 - length) + penalty
                if choice is None or cost < choice[0]:
                    choice = (cost, [Cue(a, max(a + 1, end), lines, n, i, j)] + best[j][1])
            if choice:
                best[i] = choice
        if 0 in best:
            out.extend(best[0][1])
        else:
            out.append(Cue(u.start, u.end, [u.text], n, 0, sz))
    return out


def stamp(ms, sep):
    s, frac = divmod(ms, 1000)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h:02}:{m:02}:{s:02}{sep}{frac:03}"


def write(cues, path):
    vtt = path.suffix == ".vtt"
    seq = ["WEBVTT\n\n"] if vtt else []
    fmt = lambda x: stamp(x, "." if vtt else ",")
    for j, c in enumerate(cues, 1):
        if not vtt:
            seq.append(f"{j}\n")
        seq.append(fmt(c.start) + " --> " + fmt(c.end) + "\n")
        seq.append("\n".join(html.escape(a, quote=False) for a in c.lines) + "\n\n")
    path.write_text("".join(seq), encoding="utf-8", newline="\n")


def unpack(path):
    data = path.read_text(encoding="utf-8")
    vtt = path.suffix == ".vtt"
    if vtt:
        if not data.startswith("WEBVTT\n\n"):
            raise ValueError("Missing signature")
        data = data[8:]
    values = []
    for n, para in enumerate(data.rstrip("\n").split("\n\n"), 1):
        lines = para.split("\n")
        if not vtt and lines.pop(0) != str(n):
            raise ValueError("Cue ID")

        def ms(raw):
            pat = r"(\d{2,}):([0-5]\d):([0-5]\d)" + (r"\." if vtt else ",") + r"(\d{3})"
            m = re.fullmatch(pat, raw)
            if not m:
                raise ValueError("Timestamp")
            h, m, s, f = map(int, m.groups())
            return ((h * 60 + m) * 60 + s) * 1000 + f

        start, end = map(ms, lines.pop(0).split(" --> "))
        values.append((start, end, [html.unescape(x) for x in lines]))
    return values


def validate(units, cues, total):
    issues = []
    gaps = []
    rebuilt = [[] for u in units]
    for j, c in enumerate(cues):
        n = c.unit
        u = units[n]

        def fail(code, detail=""):
            issues.append(issue(code, n + 1, detail, c.start))

        if c.start < 0 or c.end > total:
            fail("out_of_range")
        if j:
            gap = c.start - cues[j - 1].end
            if gap < 0:
                fail("overlap", str(gap))
            if gap > 0:
                gaps.append(dict(after=j, ms=gap))
                if gap < 80:
                    fail("short_gap", str(gap))
        if c.end - c.start < 1000:
            fail("too_short")
        if c.end - c.start > 6000:
            fail("too_long")
        if c.cps > 17:
            fail("fast", str(round(c.cps, 2)))
        if len(c.lines) > 2:
            fail("lines")
        if not c.lines or any(not s or len(s) > 42 for s in c.lines):
            fail("width")
        if any(
            unicodedata.category(ch).startswith("C") or ch == "\ufffd" or ch in "\u2028\u2029"
            for ch in c.text
        ):
            fail("unreadable")
        if "-->" in c.text:
            fail("cue_arrow")
        strings = rebuilt[n]
        strings.extend(c.lines)
        if c.begin and u.tokens[c.begin - 1].lock:
            fail("split_cue")
        if len(c.lines) == 2:
            p = c.begin + len(c.lines[0].split()) - 1
            if p < len(u.tokens) and u.tokens[p].lock:
                fail("split_line")
        if u.kind != "sound":
            if c.start > u.tokens[c.begin].start or c.end < u.tokens[c.stop - 1].end:
                fail("uncovered_speech")
    for i, u in enumerate(units):
        if " ".join(rebuilt[i]) != u.text:
            issues.append(issue("text_changed", i + 1, u.text))
        if u.kind == "sound" and not re.fullmatch(r"\[[^\[\]]+\]", u.text):
            issues.append(issue("sound_style", i + 1))
        if u.kind == "scripture" and not (u.text.startswith("“") and u.text.endswith("”")):
            issues.append(issue("quote_style", i + 1))
        if u.kind == "reference" and not REF.search(u.text):
            issues.append(issue("reference_style", i + 1))
        if u.kind == "speech" and u.text.startswith("["):
            issues.append(issue("speaker_style", i + 1))
    return issues, gaps


def glyphs(units, font):
    from fontTools.ttLib import TTFont

    with TTFont(font, lazy=True) as face:
        chars = set(face.getBestCmap())
    return [
        issue("missing_glyph", i + 1, f"U+{ord(c):04X}")
        for i, u in enumerate(units)
        for c in sorted(set(u.text))
        if ord(c) not in chars
    ]
