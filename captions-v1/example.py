"""Build independent sample-accurate test clips with the local eSpeak C interface."""

import os, ctypes as C, ctypes.util, sys, random, json, wave, re
from pathlib import Path
import numpy as np
from script import parse


class Event(C.Structure):
    _fields_ = [(n, C.c_int) for n in ["type", "uid", "position", "length", "ms", "sample"]] + [
        ("user", C.c_void_p),
        ("id", C.c_uint64),
    ]


CB = C.CFUNCTYPE(C.c_int, C.POINTER(C.c_short), C.c_int, C.POINTER(Event))


class Synth:
    def __init__(self):
        s = self.s = C.CDLL(ctypes.util.find_library("espeak") or "libespeak.so.1")
        path = os.environ.get("ESPEAK_ROOT")
        self.hz = s.espeak_Initialize(2, 0, path.encode() if path else None, 0x8000)
        if self.hz < 1 or s.espeak_SetVoiceByName(b"en-us") != 0:
            raise RuntimeError("eSpeak en-us missing")
        self.call = CB(self.collect)
        s.espeak_SetSynthCallback(self.call)

    def collect(self, buf, n, events):
        if n:
            self.data.append(C.string_at(buf, n * 2))
        i = 0
        while events[i].type:
            e = events[i]
            if e.type == 1:
                self.events.append((e.position - 1, e.ms))
            i += 1
        return 0

    def say(self, phrase, rate):
        self.s.espeak_SetParameter(1, rate, 0)
        self.data = []
        self.events = []
        a = phrase.encode()
        if self.s.espeak_Synth(a, C.c_size_t(len(a) + 1), 0, 1, 0, 1, None, None):
            raise RuntimeError("synthesis failed")
        d = np.frombuffer(b"".join(self.data), dtype="<i2")
        return d, self.events


NAMES = "Adam Eve Abel Noah Abraham Sarah Isaac Rebekah Jacob Joseph Moses Aaron Miriam Joshua Ruth Samuel David Solomon Esther Daniel Isaiah Jeremiah Jonah Elijah Elizabeth Mary Martha John James Peter Andrew Thomas Philip Matthew Paul Luke Mark Stephen Timothy Lydia Rachel Benjamin Joel Enoch Deborah Eden Nazareth Bethlehem Galilee Jerusalem".split()
REFS = [
    "Genesis 1:1",
    "Exodus 3:2",
    "Numbers 6:24",
    "Joshua 1:9",
    "Ruth 2:3",
    "Job 1:5",
    "Psalm 23:1",
    "Proverbs 3:5",
    "Isaiah 9:6",
    "Daniel 6:10",
    "Matthew 5:3",
    "Mark 1:4",
    "Luke 2:8",
    "John 3:16",
    "Acts 2:4",
    "Romans 8:1",
    "James 1:2",
    "Hebrews 4:12",
    "Revelation 1:8",
    "1 John 4:8",
]


def lesson():
    return [
        dict(text="Read the names " + a + " and " + b + ".") for a, b in zip(NAMES[::2], NAMES[1::2])
    ] + [dict(text="Turn to " + r + ".", type="reference") for r in REFS]


def small():
    return [
        dict(text=t)
        for t in [
            "Bring the red basket to the table.",
            "Open the window and look outside.",
            "The last name is Benjamin.",
            "Follow the road from Nazareth to Jerusalem.",
            "On the first page you can find Abraham and Sarah.",
            "A small boat reached the shore.",
        ]
    ]


def long():
    rng = random.Random(177)
    begin = [
        "We carried",
        "They put",
        "She found",
        "He left",
        "They saw",
        "We found",
        "She carried",
        "They placed",
        "You left",
        "We kept",
    ]
    obj = [
        "the small book",
        "a heavy basket",
        "the blue cup",
        "the bread",
        "a clean towel",
        "a letter",
        "the green bag",
        "a silver coin",
        "a white stone",
        "the wooden box",
    ]
    end = [
        "near the window",
        "by the open door",
        "on the kitchen table",
        "under the old tree",
        "at the front of the house",
        "next to the water",
        "beside the garden wall",
        "in the middle of the room",
        "on the top shelf",
        "behind the big chair",
    ]
    lines = [f"{a} {b} {c}." for a in begin for b in obj for c in end]
    rng.shuffle(lines)
    return [dict(text=s) for s in lines]


def dump(path, rows):
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


def make(kind, s):
    out = Path("work") / kind
    out.mkdir(parents=True, exist_ok=True)
    full = kind == "long"
    rows = long() if full else lesson() if kind == "names" else small()
    if kind == "short":
        rows.insert(2, dict(text="[Two knocks]", type="sound", start=0, end=1.5))
        rows.insert(4, dict(text="“Let there be light.”", type="scripture"))
        rows.append(
            dict(
                text="After the morning rain, we walked across the old bridge and followed the narrow path to the open field."
            )
        )
    if kind == "faults":
        rows.insert(2, dict(text="The silver bell is broken."))
    dump(out / "source.json", rows)
    units = parse(out / "source.json")
    chunks = []
    offset = 0
    truth = []
    wordtimes = []

    def append(block):
        nonlocal offset
        chunks.append(block)
        offset += len(block)

    def silence(secs):
        append(np.zeros(round(secs * s.hz), dtype="<i2"))

    silence(0.39)
    for i, u in enumerate(units):
        if u.kind == "sound":
            rows[i]["start"] = round(offset / s.hz, 3)
            rows[i]["end"] = round(offset / s.hz + 1.5, 3)
            q = np.arange(round(1.5 * s.hz)) / s.hz
            rng = np.random.default_rng(4)
            clicks = sum(
                (q > on)
                * np.exp(-45 * np.maximum(q - on, 0))
                * (np.sin(2 * np.pi * 171 * q) + 0.18 * rng.normal(size=len(q)))
                for on in [0.25, 0.62]
            )
            append((clicks * 9000).astype("<i2"))
            silence(0.47)
            continue
        if kind == "faults" and i == 2:
            continue
        if kind == "faults" and i == 5:
            d, _ = s.say("my brother lives in a yellow house.", 139)
            append(d)
            silence(0.64)
        groups = [t.spoken for t in u.tokens]
        words = [v for g in groups for v in g]
        phrase = " ".join(words) + "."
        rate = [128, 132, 136, 140, 144][i % 5] if full else 132
        d, events = s.say(phrase, rate)
        if full and offset + len(d) > 1200 * s.hz:
            break
        starts = [m.start() for m in re.finditer(r"\S+", phrase)]
        positions = dict(events)
        if not events or 0 not in positions:
            raise ValueError((phrase, events))
        epoch = offset / s.hz
        tail = (np.flatnonzero(abs(d.astype(int)) > 30)[-1] + 1) / s.hz
        truth.append(dict(line=i + 1, start=round(epoch, 4), end=round(epoch + tail, 4)))
        # Some very short function words share one synthesizer event. Interpolate only those
        # optional hints; sentence truth is always the independent sample insertion index.
        pos = [k for k in starts if k in positions]
        times = list(
            epoch + np.interp(starts, pos + [len(phrase)], [positions[k] / 1000 for k in pos] + [tail])
        ) + [epoch + tail]
        ix = 0
        for t in u.tokens:
            next_ix = ix + len(t.spoken)
            wordtimes.append(dict(word=t.raw, start=round(times[ix], 3), end=round(times[next_ix], 3)))
            ix = next_ix
        append(d)
        if not full or offset + 1.1 * s.hz < 1200 * s.hz:
            silence([0.31, 0.54, 0.68, 0.43, 0.39][i % 5])
    if full:
        rows = rows[: len(truth)]
        append(np.zeros(1200 * s.hz - offset, dtype="<i2"))
    dump(out / "source.json", rows)
    dump(out / "truth.json", truth)
    if kind != "faults":
        dump(out / "clock.json", wordtimes)
    with wave.open(str(out / "voice.wav"), "wb") as f:
        f.setparams((1, 2, s.hz, 0, "NONE", ""))
        f.writeframes(np.concatenate(chunks).tobytes())
    print(kind, len(rows), len(wordtimes), offset / s.hz, flush=True)


if __name__ == "__main__":
    synth = Synth()
    for k in sys.argv[1:] or ["short", "names", "faults", "long"]:
        if k not in ("short", "names", "long", "faults"):
            raise SystemExit("unknown example")
        make(k, synth)
