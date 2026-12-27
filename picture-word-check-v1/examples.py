"""Produce the video first, with the answer key kept out of the scanner inputs."""

import json, os, subprocess as sp, wave, sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageFont, ImageDraw

ROOT = Path("work")
W, H, FPS = 1280, 720, 24
A = [142, 268, 1138, 418]
NORMAL = "The morning light"


def dump(file, x):
    file.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


@lru_cache(None)
def voice(t):
    cmd = ["espeak"]
    if os.getenv("ESPEAK_ROOT"):
        cmd.append("--path=" + os.environ["ESPEAK_ROOT"])
    wav = sp.check_output(cmd + ["-v", "en-us", "-s", "139", "--stdout", t])
    return sp.check_output(
        ["ffmpeg", "-loglevel", "error", "-i", "-", "-ar", "16000", "-ac", "1", "-f", "s16le", "-"],
        input=wav,
    )


def good(text, **kw):
    return dict(text=text, **kw)


def mistakes():
    rows = []
    for a, b in [
        ("A garden gate", "A gardan gate"),
        ("The eastern road", "The eastern roed"),
        ("Light and water", "Light and watter"),
        ("Open the gate", "Open the gates"),
        ("The seventh day", "The sevnth day"),
        ("Morning by the lake", "Morning by lake"),
        ("The quiet room", "The quiet"),
        ("The last word", "The last wor"),
        ("A small boat", "small boat"),
        ("Bread and fish", "Bread and"),
        ("First Light", "first Light"),
        ("West Gate", "West gate"),
        ("THE ROAD", "THE ROAd"),
        ("Blue water", "Blue Water"),
        ("The light.", "The light"),
        ("Bread, salt", "Bread salt"),
        ("“First light”", "“First light"),
        ("A new day!", "A new day?"),
        ("Year 1455", "Year 1456"),
        ("Year 1517", "Year 1571"),
        ("Year 1600", "Year 1500"),
    ]:
        rows.append(good(a, draw=b, expect="text"))
    for a, b in [("Genesis 1:3", "Genesis 1:8"), ("Psalm 23:1", "Psalm 23:2"), ("Luke 24:1", "Luke 24:11")]:
        rows.append(good(a, draw=b, passage=a, expect="text"))
    rows.extend(
        [
            good("Genesis 1:4", passage="Genesis 1:3", expect="passage"),
            good("Psalm 32:1", passage="Psalm 23:1", expect="passage"),
            good("From the hill", script="From the hills", expect="script"),
            good("Year 1601", script="Year 1600", expect="script"),
            good("The light above", length=1, expect="duration"),
            good("A boat by the shore", length=2, expect="duration"),
            good("Quiet room", size=26, expect="phone"),
            good("West Gate", size=31, expect="phone"),
            good("The open door", kind="person", expect="person"),
            good("The quiet gate", kind="object", expect="object"),
            good("Below the hill", box=[130, 565, 1150, 711], expect="player"),
            good("The southern road", draw="", expect="missing"),
            good("The next morning", faint=True, expect="unreadable"),
            good("The sky is blue", say="one two three", expect="voice"),
            good("One two three", say="close the door", expect="voice"),
            good("A boat by the shore", switch="A boat by the store", expect="text"),
        ]
    )
    assert len(rows) == 40
    return rows


def examples(key):
    if key == "faults":
        return mistakes()
    if key == "clean1":
        return [
            good(t)
            for t in [
                "The morning light",
                "A garden gate",
                "The eastern road",
                "Light and water",
                "The seventh day",
                "West Gate",
                "A new day!",
                "Year 1455",
                "Year 1517",
                "Year 1600",
            ]
        ] + [good("Genesis 1:3", passage="Genesis 1:3"), good("Psalm 23:1", passage="Psalm 23:1")]
    if key == "clean2":
        return [
            good(t, serif=True)
            for t in [
                "The quiet room",
                "Bread and fish",
                "A small boat",
                "The southern road",
                "A new day",
                "The open door",
                "Morning light",
                "The water is cold",
            ]
        ] + [good("朝の光", lang="jpn"), good("湖の岸", lang="jpn")]
    if key == "clean3":
        return [
            good(t, say=t.lower())
            for t in [
                "The sky is blue",
                "One two three",
                "Once upon a time",
                "Please come back",
                "Close the door",
            ]
        ] + [
            good("One two three", say="one two three four five", short=True),
            good("The last word", light=True),
            good("Bread and water", light=True),
        ]
    if key == "letters":
        return [
            good(t, lang=k, serif=(k != "heb"))
            for t, k in [
                ("φῶς", "grc"),
                ("ἐν ἀρχῇ", "grc"),
                ("אוֹר", "heb"),
                ("שָׁלוֹם", "heb"),
                ("Lux", "lat"),
                ("In principio", "lat"),
            ]
        ]
    if key == "long":
        return [
            good("One two three", say="one two three") if i % 2 else good("Year " + str(1400 + i))
            for i in range(240)
        ]
    raise KeyError(key)


def picture(j, c, t):
    a = c.get("box", A)
    x, y, X, Y = a
    # Purpose-built line art drawn at native resolution.
    im = Image.new("RGB", (W, H), ("#183648", "#3b2e45", "#1c3d3b")[j % 3])
    d = ImageDraw.Draw(im)
    for r in [210, 175, 144, 107, 53]:
        d.ellipse((149 - r, 115 - r, 149 + r, 115 + r), outline="#906446", width=3)
    d.ellipse((117, 83, 181, 147), fill="#fdc07e")
    for n in range(3):
        p = [
            (i, round(493 + 54 * n + 51 * np.sin(0.006 * i + j + n) + 14 * np.cos(i * 0.012 - n)))
            for i in range(0, W + 4, 4)
        ]
        d.polygon(p + [(W, H), (0, H)], fill=["#5c7880", "#315669", "#143040"][n])
    if c.get("kind"):
        if c["kind"] == "person":
            d.ellipse((553, 94, 727, 268), fill="#bc8f6d")
            d.rounded_rectangle((480, 268, 800, 686), 65, fill="#376a64")
        else:
            d.polygon([(405, 146), (871, 146), (800, 516), (453, 516)], fill="#bb804a")
    dark, white = "#101d2c", "#f9f2d9"
    if c.get("light"):
        dark, white = white, dark
    if c.get("faint"):
        white = "#233041"
    d.rounded_rectangle(a, 16, fill=dark)
    f = (
        "NotoSansCJK-Regular.ttc"
        if c.get("lang") == "jpn"
        else ("DejaVuSerif.ttf" if c.get("serif") else "DejaVuSans.ttf")
    )
    font = ImageFont.truetype(f, c.get("size", 64))
    if t:
        l, b, r, e = d.textbbox((0, 0), t, font=font)
        assert r - l < X - x - 18
        d.text(((x + X - r - l) // 2, (y + Y - e - b) // 2), t, font=font, fill=white)
    return im.tobytes()


def make(key):
    rows = examples(key)
    folder = ROOT / key
    folder.mkdir(exist_ok=True, parents=True)
    records = []
    script = {}
    verses = {}
    objects = []
    answers = {}
    length = 5 if key == "long" else 4
    # Feed one drawing per half second. The encoder produces a genuine 24 fps timeline.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-video_size",
        f"{W}x{H}",
        "-pix_fmt",
        "rgb24",
        "-r",
        "2",
        "-i",
        "-",
        "-vf",
        "fps=24",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "ultrafast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "96",
        str(folder / "visual.mp4"),
    ]
    pcm = bytearray(32000 * len(rows) * length)
    with sp.Popen(cmd, stdin=sp.PIPE) as v:
        for i, c in enumerate(rows):
            t = i * length
            id = f"{i + 1:02d}"
            expected = c["text"]
            b = c.get("box", A)
            d = dict(id=id, start=t, end=t + 4, text=expected, lang=c.get("lang", "eng"), box=b)
            if "passage" in c:
                d["passage"] = "p" + id
                verses[d["passage"]] = c["passage"]
            if c.get("kind"):
                objects.append(dict(kind=c["kind"], start=t, end=t + 4, box=[480, 164, 799, 540]))
            sc = {"screen": c.get("script", expected)}
            if "say" in c:
                d["spoken"] = True
                sc["voice"] = c["say"] if c.get("short") else expected
                if c.get("short"):
                    d["short"] = dict(voice=c["say"], screen=expected)
                sound = voice(c["say"])
                offset = t * 32000 + 7000
                assert len(sound) < 4 * 32000 - 7000
                pcm[offset : offset + len(sound)] = sound
            script[id] = sc
            records.append(d)
            if c.get("expect"):
                answers[id] = c["expect"]
            drawn = c.get("draw", expected)
            frame = picture(i, c, drawn)
            for j in range(2 * length):
                if j == 2 * c.get("length", 4):
                    frame = picture(i, c, "")
                if "switch" in c and j == 5:
                    frame = picture(i, c, c["switch"])
                v.stdin.write(frame)
    assert v.returncode == 0
    with wave.open(str(folder / "audio.wav"), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        w.writeframes(pcm)
    sp.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(folder / "visual.mp4"),
            "-i",
            str(folder / "audio.wav"),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "80k",
            str(folder / "test.mp4"),
        ],
        check=True,
    )
    dump(folder / "scenes.json", {"cues": records, "protected": objects})
    dump(folder / "script.json", script)
    dump(folder / "passages.json", verses)
    dump(ROOT / (key + "-key.json"), answers)
    print(key, len(rows), len(answers), flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["clean1", "clean2", "clean3", "faults", "letters", "long"]:
        make(name)
