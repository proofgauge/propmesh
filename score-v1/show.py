"""Create and re-measure all 21 studies plus the three-minute demonstration."""

import csv, json
from pathlib import Path
import numpy as np
from meter import export, decode
from conductor import PALETTES, Scene, score, load, levels
from dsp import db, FS, samples


def demo():
    folder = Path("listening")
    folder.mkdir(exist_ok=True)
    jobs = []
    for version in (1, 2, 3):
        for k, mood in enumerate(PALETTES):
            jobs.append(
                (
                    str(k + 1) + f"-{mood}-{version}",
                    [Scene(30, mood, version)],
                    2719,
                    None,
                )
            )
    scenes, seed = load("example.json")
    pauses = json.loads(Path("example.json").read_text())["pauses"]
    jobs.append(("8-suite", scenes, seed, pauses))
    with open("levels.csv", "w") as f:
        log = csv.writer(f, lineterminator="\n")
        log.writerow(
            "study duration_s LUFS LRA_dB dBTP clips rise_dB core_min_dBFS".split()
        )
        for name, program, seed, quiet in jobs:
            y, changes = score(program, seed, quiet=quiet)
            path = folder / (name + ".m4a")
            numbers = export(y, path)
            log.writerow([name, *numbers])
            f.flush()
            print(name, numbers, flush=True)
            if changes:
                x = decode(path)
                with open("joins.csv", "w") as g:
                    notes = csv.writer(g, lineterminator="\n")
                    notes.writerow(
                        "requested_s actual_s status floor_dBFS rise_dB".split()
                    )
                    for a, b, tag in changes:
                        j = samples(b)
                        v = db(
                            np.sqrt(
                                np.mean(x[j - FS : j + FS].reshape(20, -1) ** 2, axis=1)
                            )
                        )
                        notes.writerow(
                            [
                                a,
                                round(b, 3),
                                tag,
                                round(float(v.min()), 4),
                                round(float(max(0, np.max(np.diff(v)))), 3),
                            ]
                        )
                        assert tag == "pause" and v.min() > -54
    with open("levels.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 22 and all(
        abs(float(r["LUFS"]) + 23) < 0.55
        and int(r["clips"]) == 0
        and float(r["dBTP"]) <= -1
        and float(r["rise_dB"]) <= 6
        and float(r["core_min_dBFS"]) > -60
        for r in rows
    )


if __name__ == "__main__":
    demo()
