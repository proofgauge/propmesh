"""Two generated speech probes. No recorded voice or trained model."""

import numpy as np
from scipy.io.wavfile import write
from dsp import (
    noise,
    norm,
    rng,
    ring,
    drift,
    fade,
    FS,
    pitch,
    TWOPI,
    clock,
    samples,
    click,
)

vowels = {
    "a": (775, 1224, 2631),
    "i": (304, 2271, 3167),
    "u": (361, 1265, 2323),
    "e": (523, 1983, 2732),
    "o": (468, 865, 2605),
    "m": (237, 1011, 2154),
    "n": (274, 1692, 2723),
    "g": (265, 931, 2228),
}


def syllables(code, base, shift):
    r = rng(912)
    marks = []
    q = 0.0
    for lab, dur, freq in code:
        if lab == "-":
            q += dur
            continue
        c = lab[:-1]
        pre = dict(m=0.056, n=0.048, g=0.064, k=0.062, t=0.059, s=0.096, ch=0.091).get(
            c, 0.0
        )
        marks.append((q, c, lab[-1], dur, freq, pre))
        q += dur
    t = clock(q + 0.2)
    contour = np.interp(
        t,
        [a + 0.5 * d for a, c, v, d, f0, p in marks],
        [f0 * base for a, c, v, d, f0, p in marks],
    )
    ph = pitch(contour * (1 + 0.0031 * drift(r, len(t), 0.022))) / TWOPI
    u = ph % 1
    glot = np.where(
        u < 0.4,
        0.5 * (1 - np.cos(np.pi * u / 0.4)),
        np.where(u < 0.65, np.cos(np.pi * (u - 0.4) / 0.50), 0),
    )
    impulse = norm(np.diff(glot, prepend=0)) + 0.043 * noise(r, len(t), 507, 3844)
    form = {}
    for v, (f1, f2, f3) in vowels.items():
        vs = (
            norm(ring(impulse, f1 * shift, 112))
            + 0.523 * norm(ring(impulse, f2 * shift, 141))
            + 0.247 * norm(ring(impulse, f3 * shift, 241))
            + 0.109 * norm(ring(impulse, 3967, 284))
        )
        if v in ["n", "m", "g"]:
            vs = norm(ring(impulse, f1 * shift, 81)) + 0.162 * norm(
                ring(impulse, f2 * shift, 138)
            )
        form[v] = vs
    y = np.zeros(len(t))
    for a, c, v, d, f0, p in marks:
        k = samples(a)
        j = samples(a + p)
        end = samples(a + d + 0.022)
        e = np.linspace(0, 1, end - j)
        env = (
            0.741
            * (1 - 0.331 * e)
            * np.clip(8.21 * e, 0, 1)
            * np.minimum(1, (1 - e) * 4.1)
        )
        if not p:
            env *= 0.976
        if c == "s":
            env *= 0.12
        y[j:end] += form[v][j:end] * env
        if c:
            if c in "mng":
                re = j + samples(0.031)
                y[k:re] += fade(form[c][k:re], 0.023, 0.026) * (
                    0.457 if c != "g" else 0.237
                )
            if c in ("k", "t", "g"):
                h = samples(0.026)
                y[j - h : j] += click(
                    r, 0.026, ((1540 if c == "k" else 2922), 7682), 0.011
                ) * (0.442 if c != "g" else 0.242)
            if c in ("s", "ch"):
                y[k:j] += (
                    fade(
                        noise(r, j - k, 4282 if c == "s" else 2536, 11200), 0.021, 0.023
                    )
                    * 0.284
                )
    return y


def capture(idx):
    start = [
        ("-", 0.943, 0),
        ("a" if not idx else "u", 0.211, 0.97),
        ("me" if not idx else "mi", 0.204, 1.118),
        ("no", 0.202, 1.073),
        ("o", 0.141, 0.963),
        ("to", 0.165, 0.912),
        ("ga", 0.21, 0.901),
        ("-", 0.131, 0),
        ("ki", 0.16, 1.092),
        ("ko", 0.153, 1.15),
        ("e", 0.125, 1.143),
        ("ma", 0.207, 1.026),
        ("su", 0.171, 0.84),
    ]
    text = start + [
        ("-", 0.96, 0),
        ("i", 0.124, 1.129),
        ("chi", 0.222, 0.96),
        ("-", 0.29, 0),
        ("ni", 0.334, 1.019),
        ("-", 0.33, 0),
        ("sa", 0.233, 0.98),
        ("n", 0.253, 0.881),
        ("-", 1.27, 0),
    ]
    text += start[1:] + [("-", 0.977, 0)]
    y = syllables(text, [182.0, 126.0][idx], [1.084, 1.0][idx])
    y = (0.094 * norm(y)).astype("f")
    return y


from pathlib import Path
import csv
from scipy.signal import butter, sosfilt
from conductor import score, Scene, accompany, voice_power
from dsp import db, level


def phone(x):
    return sosfilt(butter(4, [300, 3400], fs=FS, btype="bandpass", output="sos"), x)


def phone_test():
    with open("phone.csv", "w") as f:
        c = csv.writer(f, lineterminator="\n")
        c.writerow(
            "source voice_Hz target_s cut_s signal_to_music_dB music_reduction_dB corr rms_dBFS".split()
        )
        tests = Path("listening")
        tests.mkdir(exist_ok=True)
        for i in [0, 1]:
            v = capture(i)
            program = [
                Scene(2.79, "light"),
                Scene(3.15, "wonder"),
                Scene(len(v) / FS - 5.94, "night", 3),
            ]
            raw, changes = score(program, seed=91 + i, voice=v)
            backing, clean = accompany(raw, v)
            assert np.array_equal(clean, v)
            speak = phone(v)
            score0, score1 = phone(raw.mean(1)), phone(backing.mean(1))
            active = np.repeat(voice_power(v) > 0.009, FS // 100)[: len(v)]
            rms = lambda x: level(x[active])
            gap = db(rms(speak) / rms(score1))
            drop = db(rms(score0) / rms(score1))
            mix = speak + score1
            mix *= 10 ** (-36 / 20) / level(mix)
            match = np.corrcoef(speak[active], mix[active])[0, 1]
            write(
                tests / f"phone-{i+1}.wav",
                FS,
                (np.clip(mix, -1, 1) * 32767).astype("<i2"),
            )
            print(
                i,
                "drop",
                round(float(drop), 2),
                "gap",
                round(float(gap), 2),
                "corr",
                round(match, 4),
                changes,
                flush=True,
            )
            for wanted, actual, flag in changes:
                c.writerow(
                    [
                        i + 1,
                        [182, 126][i],
                        round(wanted, 4),
                        round(actual, 4),
                        round(float(gap), 2),
                        round(float(drop), 2),
                        round(match, 5),
                        round(float(db(level(mix))), 2),
                    ]
                )
                assert flag == "pause"
                assert level(v[samples(actual - 0.07) : samples(actual + 0.07)]) < 0.005
            assert drop >= 10 and gap >= 12 and match > 0.93 and abs(mix).max() < 1


if __name__ == "__main__":
    phone_test()
