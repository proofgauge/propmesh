"""Supplement the pixel test with sliding, one-second local field tests."""

from audit import *


def count(seq, excursion):
    lo = hi = seq[0]
    prior = 0
    turns = 0
    for x in seq[1:]:
        if x - lo >= excursion and prior != 1:
            if prior:
                turns += 1
            prior = 1
            lo = hi = x
        elif hi - x >= excursion and prior != -1:
            if prior:
                turns += 1
            prior = -1
            lo = hi = x
        lo = min(lo, x)
        hi = max(hi, x)
    return turns


def patches(a):
    return a.reshape(10, 64, 14, 64).mean((1, 3)).ravel()


def scan(key, mode):
    frames = raw(key) if mode == "raw" else decoded(key)
    light = []
    red = []
    sat_red = []
    for pair in frames:
        linear = GAMMA[pair].reshape(10, 64, 28, 64, 3).mean((1, 3))
        r, g, b = (
            linear.reshape(10, 2, 14, 3)
            .transpose(1, 0, 2, 3)
            .reshape(2, 140, 3)
            .transpose(2, 0, 1)
        )
        light.append(r * 0.2126 + g * 0.7152 + b * 0.0722)
        red.append(np.maximum(r - g - b, 0.0))
        sat_red.append((r >= 4 * (g + b)) & (r > 0))
    l, d, s = map(np.stack, (light, red, sat_red))
    results = []
    for j in range(2):
        worst = red_turns = exposed = 0
        for i in range(N - FPS + 1):
            sl = slice(i, i + FPS)
            worst = max(worst, max(count(seq, 0.1) for seq in l[sl, j].T))
            mask = s[sl, j].any(0)
            if mask.any():
                exposed += int(mask.sum())
                red_turns = max(
                    red_turns, max(count(seq, 0.0625) for seq in d[sl, j].T[mask])
                )
        results.append(
            dict(
                scene=key,
                kind=mode,
                side=["before", "after"][j],
                windows=(N - FPS + 1) * 140,
                turns=worst,
                saturated_windows=exposed,
                red_turns=red_turns,
            )
        )
        print(results[-1], flush=True)
    return results


if __name__ == "__main__":
    assert count([0, 0.5, 0.05, 0.4, 0.2, 0.8], 0.1) == 4
    assert count([0, 0.05, 0.13, 0.17, 0.02, 0.02], 0.1) == 1
    results = []
    for name in TRACKS:
        for mode in ["raw", "decoded"]:
            results += scan(name, mode)
    csvfile(NUM / "rolling.csv", results)
    assert all(r["red_turns"] == 0 and r["turns"] < 3 for r in results)
