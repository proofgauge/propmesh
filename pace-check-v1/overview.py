"""Concatenate five short test cases to exercise the ten-interval limit."""

import csv, sys, subprocess as sp
from pathlib import Path
from examples import table
from report import run


def overview(root, dest):
    inputs = [root / f"clip-{i:02d}" for i in [1, 3, 5, 7, 9]]
    folder = root / "overview"
    folder.mkdir(exist_ok=True)
    for name in ["scenes.csv", "cues.csv"]:
        records = []
        for i, src in enumerate(inputs):
            with open(src / name) as f:
                for row in csv.DictReader(f):
                    records.append(
                        dict(
                            row,
                            start=float(row["start"]) + 120 * i,
                            end=float(row["end"]) + 120 * i,
                        )
                    )
        table(folder / name, records)
    cmd = ["ffmpeg", "-loglevel", "error", "-y"]
    signal = ""
    trim = ""
    for i, src in enumerate(inputs):
        cmd += ["-i", str(src / "view.mp4")]
        trim += f"[{i}:a:0]atrim=duration=120,asetpts=PTS-STARTPTS[a{i}];"
        signal += f"[{i}:v:0][a{i}]"
    cmd += [
        "-filter_complex",
        trim + signal + "concat=n=5:v=1:a=1[v][a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "ultrafast",
        "-c:a",
        "aac",
        "-b:a",
        "48k",
        "-t",
        "600",
        str(folder / "view.mp4"),
    ]
    sp.run(cmd, check=True)
    r = run(
        folder / "view.mp4",
        folder / "scenes.csv",
        folder / "cues.csv",
        dest / "overview",
    )
    print(r["duration_s"], len(r["top"]), r["frames"], r["max_pairs"])


if __name__ == "__main__":
    overview(Path(sys.argv[1]), Path(sys.argv[2]))
