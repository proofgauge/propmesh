"""The flash tests use vectors only. No flashing footage is rendered."""

import csv, json
import numpy as np
import pytest
from media import flash_pairs, Motion, feature, tile_lights
from sheets import limits, scenes, speech
from analysis import runs, notices
from report import rows


def flash(count, red=False):
    t = np.arange(1 + count * 2, dtype=float) / 18
    x = np.zeros((len(t), 3, 144), dtype="f")
    if red:
        x[:, 0, :] = 0.26
        x[1::2, 1, :] = 0.9
        x[1::2, 2, :] = 0.28
    else:
        x[1::2, 0, :] = 0.42
    return t, x


@pytest.mark.parametrize("red", [True, False])
def test_flash_limit(red):
    c = limits()
    for n in [3, 4]:
        t, x = flash(n, red)
        pairs, area = flash_pairs(t, x, c)
        assert max(pairs) == n
        assert bool(max(area)) == (n > 3)
        slow, _ = flash_pairs(t * 9, x, c)
        assert slow.max() <= 3


def test_flash_area_and_direction():
    t, x = flash(4)
    x[:, :, 1:] = 0
    n, _ = flash_pairs(t, x, limits())
    assert n.max() == 0
    x[:, 0, :] = t[:, None] * 1.6
    n, _ = flash_pairs(t, x, limits())
    assert n.max() == 0
    assert tile_lights(np.full((72, 128, 3), 255, dtype="u1"))[0].min() > 0.999


def test_roi_and_exposure():
    s = [dict(start=0, end=3, boxes=[(0.25, 0.25, 0.5, 0.5)])]
    m = Motion(s, limits())
    image = np.full((72, 128, 3), 83, dtype="u1")
    m.update(0, image)
    m.update(0.2, image + 25)
    assert m.rows[-1][-1] and m.rows[-1][6] == 0 and m.rows[-1][2] == 1
    image[:12, :12] = 173
    m.update(0.4, image)
    assert m.rows[-1][6] == 0 and m.rows[-1][2] < 1
    image[23:40, 40:75] = 152
    m.update(0.6, image)
    assert m.rows[-1][6] > 0.12 and not m.rows[-1][-1]


def test_cue_and_layout(tmp_path):
    p = tmp_path / "input.csv"
    p.write_text(
        "start,end,objects,people,place,labels\n0,2,,A,1,\n2,6,鉢|cup,A,1,X\n6,7,cup,B,2,Y\n",
        encoding="utf-8",
    )
    shots = scenes(p)
    p.write_text(
        "start,end,text,items,units\n0,1,鉢とＣＵＰ,,\n1,3,,pot,8\n6,7,,鉢,2\n",
        encoding="utf-8",
    )
    a, b, d = speech(p, shots, limits())
    assert a["mentions"] == 2 and a["missing"] == 0
    assert b["missing"] == d["missing"] == 1 and b["speed"] == 4
    assert speech(p, shots, dict(limits(), cue_window_s=1.999))[0]["missing"] == 2
    test = feature(np.arange(72 * 128).reshape(72, 128))
    news, layout = notices(shots, [test, test, -test], 7.0, limits())
    assert layout[0]["cuts"] == 2 and layout[1]["cuts"] == 1
    assert (
        len(news) == 7 and sum(n["count"] for n in news if n["kind"] == "objects") == 2
    )


def test_invalid(tmp_path):
    p = tmp_path / "input.csv"
    for rows in ['0,1,"-.2,0,1,1"', "0,7,\n6,9,", "nan,3,", "3,1,"]:
        p.write_text("start,end,boxes\n" + rows + "\n")
        with pytest.raises(ValueError):
            scenes(p)
    p.write_text("key,value,unit\nunknown,5,s\n")
    with pytest.raises(ValueError):
        limits(p)


def test_clock():
    t = np.array([0, 0.24, 0.46, 1, 1.4, 1.45, 2.25])
    mask = np.array([1, 1, 0, 1, 0, 1, 1], bool)
    assert runs(t, mask, 2.4, 0.1) == [[0, 0.46], [1.0, 2.4]]


def test_lower_edge_crossing():
    s = [dict(start=0, end=4, boxes=[(0.2, 0.2, 0.6, 0.6)])]
    m = Motion(s, limits())
    im = np.full((72, 128, 3), 90, dtype="u1")
    m.update(0.0, im)
    im[50:61, 14:86] = 30
    m.update(0.2, im)
    assert m.rows[-1][6] > 0.04 and m.rows[-1][7] == 0
    im[30:42, 48:61] = 245
    m.update(0.4, im)
    assert m.rows[-1][7] > 0.04
