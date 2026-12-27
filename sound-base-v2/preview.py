"""Build the listening pairs and aligned measurements from scratch."""

import csv, shutil, tempfile, zipfile, json, base64
from pathlib import Path
import numpy as np
from dsp import FS, db, level, fade, silence, samples
from meter import export, native
import ambient, original
from rain import SURFACES, storm, intensity
from soak import save, COUNTS, inspect


def clips(new):
    engine = ambient if new else original
    events = []
    y = engine.ambience("town", 30, seed=1205, **({"events": events} if new else {}))
    if new:
        save("town30", "start_s end_s event seed gain pan cut_Hz", events)
    yield y
    y = silence(30)
    voices = []
    # Adjacent takes overlap for half a second. Equal power crossfade covers both cut edges.
    for j, count in enumerate(COUNTS):
        take = []
        a = max(0, j * 7.5 - 0.25)
        b = min(30, (j + 1) * 7.5 + 0.25)
        x = engine.people(b - a, count, 272 + j, **({"events": take} if new else {}))
        if j:
            x[: FS // 2] *= np.sin(np.linspace(0, np.pi / 2, FS // 2))[:, None]
        if j < 3:
            x[-FS // 2 :] *= np.cos(np.linspace(0, np.pi / 2, FS // 2))[:, None]
        y[samples(a) : samples(b)] += x
        voices.extend((i + a, e + a, count, *etc) for i, e, *etc in take)
    if new:
        save("people30", "start_s end_s count event speaker reference_Hz pan distance", sorted(voices))
    yield y
    if not new:
        yield original.ambience("rain", 30, seed=1204)
    else:
        y = silence(30)
        t = np.arange(len(y)) / FS
        rainlog = []
        for j, s in enumerate(SURFACES):
            drops = []
            x = ambient.ambience("rain", 30, seed=1204, surface=s, events=drops)

            def weight(sec):
                return np.clip((t - sec + 0.25) / 0.5, 0, 1)

            w = (weight(10 * j) if j else 1) - (weight(10 * j + 10) if j < 2 else 0)
            y += x * w[:, None]
            rainlog.extend(
                (q, k, g, p, w[min(len(w) - 1, samples(q))])
                for q, k, g, p in drops
                if w[min(len(w) - 1, samples(q))] > 0
            )
        save("rain30", "start_s surface gain pan share", sorted(rainlog))
        yield y


def plot(x, name, stem, bounds, labels):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.signal import stft

    fig, ax = plt.subplots(4, 1, figsize=(14, 7.6), height_ratios=[1.1, 1.5, 1.1, 1.5], sharex=True)
    fig.patch.set_facecolor("#f0ede3")
    fig.subplots_adjust(left=0.081, right=0.972, top=0.85, bottom=0.083, hspace=0.22)
    fig.text(0.081, 0.935, name, fontsize=21, fontweight="bold", color="#173743")
    fig.text(
        0.971,
        0.942,
        "30 s     /     48 kHz     /     stereo     /     equal programme loudness",
        ha="right",
        fontsize=10,
        color="#234650",
    )
    for i, (audio, tag) in enumerate(zip(x, ["v1", "v2"])):
        color = ("#6f6183", "#116568")[i]
        a, b = ax[2 * i : 2 * i + 2]
        a.set_facecolor("#fffdf7")
        v = 10 * np.log10(
            np.maximum(1e-12, (audio.reshape(-1, FS // 25, 2).astype(float) ** 2).mean((1, 2)))
        )
        t = np.arange(len(v)) / 25 + 0.02
        a.fill_between(t, -61, v, color=color, alpha=0.14)
        a.plot(t, v, color=color, lw=1.25)
        a.set(ylim=(-61, -12), yticks=[-55, -35, -15], ylabel="dBFS")
        a.grid(axis="y", alpha=0.2)
        a.text(
            -0.067,
            0.5,
            tag,
            transform=a.transAxes,
            fontweight="bold",
            fontsize=13,
            va="center",
            ha="center",
            color=color,
        )
        f, _, z = stft(audio.mean(1), FS, nperseg=1536, noverlap=1152)
        k = np.searchsorted(f, 6000)
        b.imshow(
            20 * np.log10(1e-8 + abs(z[:k])),
            origin="lower",
            aspect="auto",
            extent=(0, 30, 0, 6),
            cmap="inferno",
            interpolation="nearest",
            vmin=-94,
            vmax=-38,
        )
        b.set(ylabel="kHz", yticks=[1, 3, 5], xlim=(0, 30))
        for q in [a, b]:
            q.spines[:].set_visible(False)
            q.tick_params(length=0, pad=5, colors="#153447")
            for sec in bounds[1:-1]:
                q.axvline(sec, ls="--", lw=0.86, alpha=0.72, c="#244d55" if q == a else "white")
    for lo, hi, label in zip(bounds, bounds[1:], labels):
        ax[0].text(
            (lo + hi) * 0.5,
            1.13,
            label,
            transform=ax[0].get_xaxis_transform(),
            ha="center",
            fontsize=9,
            color="#173743",
        )
    ax[-1].set_xticks(range(0, 31, 2))
    ax[-1].set_xlabel("seconds     /     40 ms stereo RMS     /     mono spectrum, -94 to -38 dB")
    fig.savefig("results/" + stem + ".png", dpi=144)
    plt.close(fig)


def assemble():
    desc = [("01    Distant lane", "town"), ("02    Voices", "people"), ("03    Passing shower", "rain")]
    report = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for j, pair in enumerate(zip(clips(False), clips(True))):
            decoded = []
            name, stem = desc[j]
            for k, y in enumerate(pair):
                file = f"{j * 2 + k + 1:02}.mp3"
                x, record = export(y, folder / file, -26)
                assert (
                    len(x) == FS * 30 and native(folder / file) == "48000,2" and abs(record[0] + 26) <= 0.5
                )
                decoded.append(x)
                stats = inspect(x)
                report.append([file, stem, k + 1, *record, *stats])
                print(report[-1], flush=True)
            if j == 0:
                with open("results/town30.csv") as fp:
                    r = list(csv.DictReader(fp))
                bounds = [0] + [float(e["start_s"]) for e in r[1:]] + [30]
                labels = [e["event"] for e in r]
            if j == 1:
                bounds, labels = [0, 7.5, 15, 22.5, 30], ["4", "12", "40", "150"]
            if j == 2:
                bounds, labels = [0, 10, 20, 30], SURFACES
            plot(decoded, name, stem, bounds, labels)
        save(
            "pairs",
            "file name version LUFS LRA dBTP dBFS clips gain_dB seconds windows repeats jumps max_jump_dB window_start_s max_sample_step peak first20_range_dB range_dB",
            report,
        )
        package(folder)


def package(folder):
    embedded = {
        str(i): base64.b64encode((folder / f"0{i}.mp3").read_bytes()).decode("ascii") for i in [2, 4, 6]
    }
    page = Path("index.html").read_text(encoding="utf8")
    (folder / "index.html").write_text(page.replace("/* AUDIO */{}", json.dumps(embedded)), encoding="utf8")
    shutil.copyfile("guide.txt", folder / "guide.txt")
    for src in [
        "pairs.csv",
        "town30.csv",
        "people30.csv",
        "rain30.csv",
        "town.png",
        "people.png",
        "rain.png",
    ]:
        shutil.copyfile(Path("results") / src, folder / src)
    path = Path("preview/sound.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for q in sorted(folder.iterdir()):
            z.writestr(zipfile.ZipInfo(q.name), q.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    assert path.stat().st_size <= 25000000


if __name__ == "__main__":
    assemble()
