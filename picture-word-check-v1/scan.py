"""Check actual decoded presentation intervals against independent UTF-8 sources."""

import argparse, base64, io, json, os, time, sys, math
from pathlib import Path
from collections import Counter
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import av
import numpy as np
from PIL import Image
from readers import OCR, listen, normalized, spoken, wc

MIN_TYPE = 14.0
PHONE_H = 360
MIN_CONTRAST = 4.5
BAR = 0.12
MIN_OCR = 75
MIN_ASR = 0.70
HUMAN = ("grc", "ell", "heb", "lat")
UNKNOWN = {"missing", "unreadable", "contrast", "voice_unknown", "uncertain", "truncated", "overflow"}
REVIEW = {"manual", "mask_unknown", "extra"}
LABEL = {
    "timing": "出入りのずれ",
    "missing": "字がない",
    "unreadable": "読取不能",
    "contrast": "明暗不足",
    "voice_unknown": "声が不明",
    "uncertain": "認識不確か",
    "truncated": "尺外・欠落",
    "overflow": "変化過多",
    "manual": "字形を対照",
    "mask_unknown": "保護枠なし",
    "extra": "表外の字",
    "text": "文字差",
    "script": "台本差",
    "passage": "箇所差",
    "duration": "時間不足",
    "phone": "小さい",
    "person": "人物と重複",
    "object": "物と重複",
    "player": "再生帯",
    "voice": "発話差",
    "edge": "画面端",
}
STATUS = ["合った", "ちがう", "読めない", "見る所"]


def stamp(r):
    tags = set(r["flags"])
    return STATUS[2 if tags & UNKNOWN else 1 if tags - REVIEW else 3 if tags else 0]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def diff(a, b):
    return [
        {"at": i + 1, "want": a[i:j], "seen": b[x:y]}
        for op, i, j, x, y in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
        if op != "equal"
    ]


def data_url(im):
    b = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(im)).save(b, format="PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode("ascii")


def wcag(y):
    v = y / 255.0
    return 0.05 + (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)


def check_inputs(scene, script, refs, w, h):
    seen = set()
    if not scene.get("cues"):
        raise ValueError("no declared captions")
    for q in scene["cues"] + scene.get("protected", []):
        x, y, a, b = q["box"]
        if not (
            all(type(v) == int for v in q["box"])
            and 0 <= x < a <= w
            and 0 <= y < b <= h
            and 0 <= q["start"] < q["end"] < 1e6
        ):
            raise ValueError("invalid coordinates or interval")
        if "kind" in q and q["kind"] not in ("object", "person"):
            raise ValueError("bad protection class")
    for q in scene["cues"]:
        k = q["id"]
        if not isinstance(k, str) or not k or k in seen or not normalized(q["text"]):
            raise ValueError("bad id or empty text")
        if q.get("lang", "eng") not in ("eng", "jpn", *HUMAN):
            raise ValueError("unknown script")
        seen.add(k)
    for k in script:
        if k not in seen:
            raise ValueError("script row without screen interval")
    if not isinstance(refs, dict) or not isinstance(script, dict):
        raise ValueError("tables must be objects")


class Track:
    def __init__(self, cue, script, refs, scene, w, h):
        self.q = cue
        self.w = w
        self.h = h
        self.expected = normalized(cue["text"])
        self.codes = set()
        self.snapshots = []
        self.prior = None
        self.t0 = cue["start"]
        self.t1 = cue["end"]
        self.protect = [
            p for p in scene.get("protected", []) if p["end"] > self.t0 and p["start"] < self.t1
        ]
        if "protected" not in scene:
            self.codes.add("mask_unknown")
        self.manual = cue.get("lang") in HUMAN
        if self.manual:
            self.codes.add("manual")
        self.last = self.t0
        self.seen = 0.0
        self.streak = 0.0
        self.best = 0.0
        self.speak = script.get("voice", "")
        self.screen = script.get("screen", "")
        if normalized(self.screen) != self.expected:
            self.codes.add("script")
        self.reference = refs.get(cue.get("passage"), "")
        if "passage" in cue and normalized(self.reference) != self.expected:
            self.codes.add("passage")
        self.faint = None
        self.edges = 0

    def add(self, t, end, img):
        a, b = max(t, self.t0), min(end, self.t1)
        if b <= a:
            return
        if a > self.last + 0.001:
            self.streak = 0
        self.last = b
        self.seen += b - a
        x, y, X, Y = self.q["box"]
        # Avoid antialiased outer corners of a caption panel.
        margin = min(6, (Y - y) // 12, (X - x) // 12)
        sub = img[y + margin : Y - margin, x + margin : X - margin]
        lo = int(sub.min())
        hi = int(sub.max())
        if hi - lo < 25:
            if hi - lo >= 10:
                self.faint = sub.copy()
            self.streak = 0
            self.prior = None
            return
        if self.prior is not None:
            # A small, newly appearing punctuation mark must start another read.
            changes = np.count_nonzero(np.abs(np.subtract(sub, self.prior, dtype=np.int16)) > 36)
            if changes < 5:
                if self.last_clear:
                    self.streak += b - a
                    self.best = max(self.best, self.streak)
                self.snapshots[-1]["end"] = b
                return
        if len(self.snapshots) >= 128:
            self.codes.add("overflow")
            self.streak = 0
            return
        self.prior = sub.copy()
        border = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
        base = float(np.median(border))
        reverse = hi - base > base - lo
        threshold = (base + (hi if reverse else lo)) * 0.5
        ink = sub > threshold if reverse else sub < threshold
        indices = np.nonzero(ink)
        if len(indices[0]) < 6:
            self.streak = 0
            self.prior = None
            return
        top, left = [int(i.min()) for i in indices]
        bottom, right = [int(i.max()) + 1 for i in indices]
        box = [x + margin + left, y + margin + top, x + margin + right, y + margin + bottom]
        values = sub[indices]
        fg = float(np.median(values))
        ratio = wcag(max(base, fg)) / wcag(min(base, fg))
        self.last_clear = ratio >= MIN_CONTRAST
        if self.last_clear:
            self.streak += b - a
            self.best = max(self.best, self.streak)
        else:
            self.streak = 0
        self.snapshots.append(
            dict(
                start=a,
                end=b,
                img=sub.copy(),
                reverse=reverse,
                box=box,
                ratio=round(ratio, 2),
                offset=[x + margin, y + margin],
            )
        )

    def finish(self, read, speech):
        q = self.q
        flags = self.codes
        if self.seen + 1e-3 < self.t1 - self.t0:
            flags.add("truncated")
        if not self.snapshots:
            flags.add("unreadable" if self.faint is not None else "missing")
        variants = []
        duration = 1 + 0.3 * wc(self.expected)
        if self.best + 0.001 < duration:
            flags.add("duration")
        if self.snapshots and (
            self.snapshots[0]["start"] - self.t0 > 0.05
            or self.t1 - self.snapshots[-1]["end"] > 0.05
            or self.best + 0.05 < self.t1 - self.t0
        ):
            flags.add("timing")
        visual = None
        crop = None
        phone = None
        for snap in self.snapshots:
            a, b = snap["start"], snap["end"]
            rect = snap["box"]
            for other in self.protect:
                if other["start"] < b and other["end"] > a and overlap(rect, other["box"]):
                    flags.add(other["kind"])
            if rect[3] > self.h * (1 - BAR):
                flags.add("player")
            if min(rect[0], rect[1], self.w - rect[2], self.h - rect[3]) < 0.01 * min(self.h, self.w):
                flags.add("edge")
            if snap["ratio"] < MIN_CONTRAST:
                flags.add("contrast")
            sub = snap["img"]
            if self.manual and crop is None:
                x0, y0 = snap["offset"]
                l, t, r, d = rect
                pad = max(10, (d - t) // 3)
                crop = data_url(
                    sub[max(0, t - y0 - pad) : d - y0 + pad, max(0, l - x0 - pad) : r - x0 + pad]
                )
            t = ""
            conf = None
            words = []
            if not self.manual:
                t, conf, words = read(sub, snap["reverse"], q.get("lang", "eng"))
                if not t:
                    flags.add("unreadable")
                elif conf < MIN_OCR:
                    flags.add("uncertain")
                if t and t != self.expected:
                    flags.add("text")
                if t and self.reference and normalized(self.reference) != t:
                    flags.add("passage")
            # Use the smallest substantial word, not an isolated comma.
            heights = [v[2][3] - v[2][1] for v in words if any(c.isalnum() for c in v[0])]
            height = min(heights, default=rect[3] - rect[1]) * PHONE_H / self.h
            if height < MIN_TYPE:
                flags.add("phone")
            phone = min(height, phone) if phone is not None else height
            if visual is None or t != self.expected:
                visual = t
            variants.append(
                dict(
                    start=round(a, 5),
                    end=round(b, 5),
                    text=t,
                    confidence=conf,
                    ratio=snap["ratio"],
                    box=rect,
                    phone_px=round(height, 2),
                    diff=[] if self.manual else diff(self.expected, t),
                )
            )
        if q.get("spoken") or self.speak:
            if (
                not q.get("spoken")
                or not self.speak
                or not speech
                or not speech.get("text")
                or speech["confidence"] < MIN_ASR
            ):
                flags.add("voice_unknown")
            else:
                exception = q.get("short")
                allow = exception == {"voice": self.speak, "screen": self.expected} and wc(
                    self.expected
                ) < wc(self.speak)
                if spoken(speech["text"]) != spoken(self.speak):
                    flags.add("voice")
                if (
                    not self.manual
                    and not allow
                    and any(spoken(v["text"]) != spoken(speech["text"]) for v in variants)
                ):
                    flags.add("voice")
        row = dict(
            id=q["id"],
            expected=self.expected,
            read=visual or "",
            lang=q.get("lang", "eng"),
            start=self.t0,
            end=self.t1,
            shown=round(self.best, 4),
            needed=round(duration, 3),
            flags=sorted(flags),
            phone_px=phone,
            variants=variants,
            voice=speech,
            script=self.screen,
            passage=self.reference,
            crop=crop,
        )
        row["status"] = stamp(row)
        return row


def scan(path, scene, script, refs, model=None):
    tic = time.monotonic()
    engines = {}

    def engine(lang):
        if lang not in engines:
            try:
                engines[lang] = OCR(lang)
            except (OSError, RuntimeError):
                engines[lang] = None
        return engines[lang]

    def read(sub, reverse, lang):
        o = engine(lang)
        if not o:
            return "", 0, []
        a = 255 - sub if reverse else sub
        r = o.read(a)
        if r[1] < MIN_OCR:
            # Re-segment the same pixels, independent of the desired string.
            mono = np.where(a < (int(a.max()) + int(a.min())) / 2, 0, 255).astype("u1")
            alt = o.read(mono, 6)
            if alt[0] == r[0] and alt[1] > r[1]:
                return alt
            if not r[0] and alt[0]:
                return alt
        return r

    extras = []
    first = 0
    last = 0
    count = 0
    try:
        with av.open(str(path.resolve())) as video, ThreadPoolExecutor(1) as pool:
            s = video.streams.video[0]
            s.thread_type = "AUTO"
            s.thread_count = 3
            w, h = s.width, s.height
            check_inputs(scene, script, refs, w, h)
            cues = scene["cues"]
            voice = pool.submit(listen, path, cues, model)
            tracks = sorted(
                [Track(c, script.get(c["id"], {}), refs, scene, w, h) for c in cues], key=lambda a: a.t0
            )
            active = []
            index = 0
            period = 1 / float(s.average_rate or 24)
            check_at = 0
            for frame in video.decode(s):
                if frame.pts is None or (frame.width, frame.height) != (w, h):
                    raise ValueError("missing timestamp or size change")
                t = float(frame.time)
                end = t + (float(frame.duration * frame.time_base) if frame.duration else period)
                if count and t < last - 1e-4:
                    raise ValueError("overlapping frames")
                if not count:
                    first = t
                count += 1
                last = end
                active = [z for z in active if z.t1 > t + 1e-7]
                while index < len(tracks) and tracks[index].t0 < end - 1e-7:
                    active.append(tracks[index])
                    index += 1
                if not active and t < check_at:
                    continue
                if frame.format.name in ("yuv420p", "yuv422p", "yuv444p", "yuvj420p", "gray"):
                    p = frame.planes[0]
                    gray = np.frombuffer(p, dtype="u1").reshape(-1, p.line_size)[:h, :w]
                else:
                    gray = frame.to_ndarray(format="gray")
                for track in active:
                    track.add(t, end, gray)
                if t + 1e-5 >= check_at:
                    check_at += 1
                    # Screen unknown regions separately. Unexpected text always needs a person.
                    step = max(1, round(w / 800))
                    other = gray[::step, ::step].copy()
                    for z in active:
                        x, y, X, Y = z.q["box"]
                        other[y // step : math.ceil(Y / step), x // step : math.ceil(X / step)] = 29
                    o = engine("eng")
                    if o:
                        _, _, spotted = o.read(other, 11)
                        for string, confidence, box in spotted:
                            if confidence >= 85 and sum(ch.isalnum() for ch in string) >= 3:
                                extras.append(
                                    dict(
                                        time=round(t, 3),
                                        text=string,
                                        confidence=confidence,
                                        box=[x * step for x in box],
                                    )
                                )
            try:
                transcript = voice.result()
            except (OSError, ValueError, RuntimeError, ImportError):
                transcript = {}
            if not count:
                raise ValueError("no video frames")
            rows = [z.finish(read, transcript.get(z.q["id"])) for z in tracks]
    finally:
        for o in engines.values():
            if o:
                o.close()
    for extra in extras:
        rows.append(
            dict(
                id="+",
                expected="",
                read=extra["text"],
                start=extra["time"],
                flags=["extra"],
                status=STATUS[3],
            )
        )
    counts = Counter(x["status"] for x in rows)
    return dict(
        rows=rows,
        extras=extras,
        frames=count,
        seconds=round(last - first, 4),
        size=[w, h],
        counts={a: counts[a] for a in STATUS},
        scan_s=round(time.monotonic() - tic, 3),
    )


def check(folder, model=None):
    load = lambda k: json.loads((folder / (k + ".json")).read_text(encoding="utf-8"))
    return scan(folder / "test.mp4", load("scenes"), load("script"), load("passages"), model)
