"""Compare 10 neighbouring frames from one camera move."""

from films import *


def report():
    trials = ROOT / "work/bench"
    times = np.loadtxt(ROOT / "times.csv", delimiter=",", skiprows=1)
    base = times[:, 3]
    assert len(base) == 10
    records = []
    for method in ["clear", "scatter", "sheets", "depth"]:
        images = []
        energy = []
        for j in range(10):
            with np.load(trials / ("trial%d.npz" % j)) as src:
                im = tone(src[method])
                if j == 5:
                    Image.fromarray(im).save(DEST / (method + ".jpg"), quality=96)
                light = np.array([0.2126, 0.7152, 0.0722])
                energy.append((im / 255.0) ** 2.2 @ light)
                images.append(energy[-1] - (tone(src["clear"]) / 255.0) ** 2.2 @ light)
        change = np.diff(energy, axis=0)
        # Noise due to the added pass only, moving edges included.
        d = np.diff(images, axis=0)
        reversals = (d[1:] * d[:-1] < 0) & (np.minimum(abs(d[1:]), abs(d[:-1])) > 0.035)
        lengths = {
            "scatter": times[:, 4],
            "clear": base,
            "sheets": base + times[:, 6],
            "depth": base + times[:, 5],
        }[method]
        med = float(np.median(lengths))
        ratio = med / np.median(base)
        bake = times[0, 2] if method in ["sheets", "depth"] else 0.0
        total = (sum(lengths) + bake) / sum(base)
        records.append(
            [
                method,
                med,
                ratio,
                bake,
                total,
                np.max(lengths / base),
                np.abs(images).mean(),
                np.abs(change).mean(),
                np.abs(d).mean(),
                reversals.mean() * 100,
            ]
        )
        print(records[-1])
        if method == "depth":
            assert max(ratio, total, np.max(lengths / base)) <= 1.15
    write(
        "methods",
        "method median_s ratio sun_once_s total_ratio max_frame_ratio mean_effect mean_frame_delta effect_delta reverse_percent",
        records,
    )


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    report()
