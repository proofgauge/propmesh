import csv
import json
from pathlib import Path

import numpy as np
import pytest
from pace import plan, read_table, run
from scipy.io import wavfile
from sound import breathe, loudness, normalize, read, stretch
from verify import fundamental


@pytest.mark.parametrize("fs", [16000, 24000, 44100, 48000])
@pytest.mark.parametrize("rate", [0.92, 1.0, 1.06])
def test_pitch(fs, rate):
    t = np.arange(fs * 2) / fs
    x = (0.16 * np.sin(2 * np.pi * t * 191.0) + 0.026 * np.sin(2 * np.pi * t * 382.0)).astype("f")
    y = stretch(x, fs, rate)
    assert abs(rate - len(x) / len(y)) < 0.009
    assert 0.92 <= len(x) / len(y) <= 1.06
    estimates = [
        fundamental(y[i : i + fs // 20], fs) for i in range(0, len(y) - fs // 20, fs // 20)
    ]
    assert np.max(np.abs(np.array(estimates) - 191.0)) < 1.0
    if rate == 1.0:
        np.testing.assert_array_equal(x, y)


def test_semantics_and_repeats(tmp_path):
    entries = [
        dict(text=t, wav="x.wav", kind=k)
        for t, k in [
            ("問い？", "line"),
            ("ひとこと", "line"),
            ("引用内の例", "scripture"),
            ("結び", "line"),
        ]
    ]
    table = tmp_path / "l.json"
    table.write_text(json.dumps(entries))
    rows = read_table(table)
    a, b, c, _ = plan(rows)
    assert a[1] >= 700 and "question" in a[2]
    assert b[1] >= 680 and "scripture_in" in b[2]
    assert "scripture_out" in c[2] and c[0] < 1 and c[1] >= 800
    sequence = plan([rows[-1]] * 35)
    assert np.min(abs(np.diff([v[0] for v in sequence]))) > 0.005
    assert np.min(abs(np.diff([v[1] for v in sequence[:-1]]))) >= 25
    assert sequence == plan([rows[-1]] * 35)


def test_csv_and_breath(tmp_path):
    path = tmp_path / "lines.csv"
    wav = Path("samples/shore/01.wav").resolve()
    path.write_text(
        "text,aim,important,paragraph,wav\n"
        + "".join(f"問い？,静か,問,{i},{wav}\n" for i in range(4))
    )
    for b in (False, True):
        r = run(path, tmp_path, target=-18.0, breath=b)
        assert r["breaths"] == (2 if b else 0)
        f, y = read(tmp_path / "after.wav")
        assert abs(loudness(y, f) + 18) < 0.5
        with (tmp_path / "changes.csv").open() as fp:
            items = list(csv.DictReader(fp))
        for p, q in zip(items[:-1], items[1:], strict=True):
            lo = int(p["after_end"])
            hi = int(q["after_start"])
            assert abs((hi - lo) - f * 0.001 * int(p["after_gap_ms"])) < 1
            assert bool(np.any(y[lo + round(0.03 * f) : hi - round(0.03 * f)])) == (
                p["breath"] == "True"
            )
    assert np.array_equal(breathe(20000, 24000, 1), breathe(20000, 24000, 1))


def test_boundaries(tmp_path):
    with pytest.raises(ValueError):
        stretch(np.zeros(2000, "f"), 24000, 1.2)
    with pytest.raises(ValueError):
        normalize(np.zeros(24000, "f"), 24000, -16.0)
    p = tmp_path / "a.wav"
    wavfile.write(p, 24000, np.zeros((12000, 2), "f"))
    with pytest.raises(ValueError):
        read(p)
    with pytest.raises(ValueError):
        normalize(np.ones(24000, "f"), 24000, -40)


def test_deliverables():
    for k in ["shore", "glass", "window"]:
        root = Path("examples") / k
        table = json.loads((root / "transcript.json").read_text())
        assert not table["before"]["diff"] and not table["after"]["diff"]
        stats = json.loads((root / "summary.json").read_text())
        assert stats["equal_pauses_25ms"][-1] == stats["equal_speeds_0_005"][-1] == 0
        for key in ("before", "after"):
            f, x = read(root / (key + ".wav"))
            assert np.max(np.abs(x)) < 1
            assert abs(loudness(x, f) + 16) <= 1
