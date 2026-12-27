"""Test conservative failure handling and timing independently of the scorecard."""

import json, copy, tempfile
from pathlib import Path
from scan import Track, scan, normalized, spoken, wc, diff
from report import summary


def run():
    t = Path("work/clean3")
    scene, script, refs = [
        json.loads((t / (name + ".json")).read_text()) for name in ("scenes", "script", "passages")
    ]
    speech = {"text": "one two three four five", "confidence": 1}

    def short(pair, voice=speech):
        q = copy.deepcopy(scene["cues"][5])
        q["short"] = pair
        tr = Track(q, script[q["id"]], refs, scene, 1280, 720)
        tr.seen = tr.best = 4
        tr.snapshots = [dict(start=20, end=24, img=None, reverse=False, box=[356, 320, 952, 375], ratio=12)]
        return tr.finish(lambda *x: ("One two three", 92, []), voice)

    assert short(scene["cues"][5]["short"])["status"] == "合った"
    assert "voice" in short(None)["flags"]
    assert "voice" in short(dict(voice="other phrase", screen="One two three"))["flags"]
    assert "voice" in short(scene["cues"][5]["short"], dict(text="one two four", confidence=0.99))["flags"]
    assert short(None, dict(text="one two", confidence=0.28))["status"] == "読めない"
    assert diff("Year 1455", "Year 1456") == [dict(at=9, want="5", seen="6")]
    assert diff("A,", "A") and diff("a", "A") and diff("“X”", '"X"')
    assert wc("One two three") == 3 and wc("朝の光") == 3
    assert normalized("x\u0301") == normalized("x\u0301") and normalized("a\u0301") == "á"
    del scene["protected"]
    v = scan(t / "test.mp4", scene, script, refs, None)
    assert all(r["status"] == "読めない" for r in v["rows"][:6])
    assert all(r["status"] == "見る所" for r in v["rows"][6:])
    scene["cues"][1]["end"] = 42
    scene["cues"][0]["box"] = [-1, 0, 13, 16]
    try:
        scan(t / "test.mp4", scene, script, refs, None)
    except ValueError:
        pass
    else:
        raise AssertionError("negative boundary")
    v["rows"][0]["expected"] = "<img src=unsafe>"
    assert "<img src=unsafe>" not in summary(v)
    print(
        "Missing ASR, mask, incorrect shortening, punctuation, casing, accent, crop and HTML tests passed."
    )

    # Directly manufacture two different glyph patterns. Use a controlled reader
    # to isolate the frame change detector from recognition quality.
    import numpy as np

    cue = dict(id="a", start=0, end=4, box=[0, 0, 260, 120], text="A")

    def one():
        return Track(cue, {"screen": "A"}, {}, {"protected": []}, 260, 120)

    q = one()
    frame = np.zeros((120, 260), dtype="u1") + 20
    frame[40:76, 80:98] = 232
    for i in range(96):
        frame[63:69, 104:110] = 232 if i == 55 else 20
        q.add(i / 24, (i + 1) / 24, frame)

    def read(im, reverse, lang):
        return ("A." if im[58, 100] > 150 else "A", 95, [])

    rx = q.finish(read, None)
    assert len(rx["variants"]) == 3 and "text" in rx["flags"]
    assert rx["variants"][1]["diff"][0]["seen"] == "."
    q = one()
    q.add(0, 3.54, frame)
    assert q.finish(read, None)["status"] == "読めない"
    q = one()
    q.add(0, 4, frame)
    assert q.finish(lambda *x: ("", 0, []), None)["status"] == "読めない"
    q = one()
    q.add(0, 4, frame)
    assert q.finish(lambda *x: ("A", 44, []), None)["status"] == "読めない"
    q = one()
    q.add(0, 4, frame)
    assert q.finish(read, None)["status"] == "合った"
    print(
        "One-frame punctuation change, truncation, missing text, low-confidence and positive control passed."
    )


if __name__ == "__main__":
    run()
