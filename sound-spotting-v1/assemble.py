"""Pack the four films, their inspection data and a local player."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
import json, subprocess
import numpy as np
from motions import SETTINGS, FPS, COUNT
from mix import sliding, SR

SCENES = [
    (
        "石の墓",
        "振り子と石柱",
        "青銅が左右の柱に当たります。打点の移動と、石に囲まれた場所の長い余韻を聴き比べてください。",
    ),
    (
        "土壁の小部屋",
        "すり鉢とすりこぎ",
        "石を置き、すり、離す動きを繰り返します。後半は合成した声に重なる音を抑えました。",
    ),
    ("大広間", "ふたと留め金", "箱の木の響きが消えていく途中で、小さな金具が閉まります。"),
    (
        "屋外の庭",
        "石畳と三つの球",
        "焼き物、木、石の順に落ちます。跳ね返るほど音が小さくなり、近接する弱い音が一部省かれます。",
    ),
]


def package():
    files = {}
    records = []
    audio = json.loads(Path("checks/audio.json").read_text())
    for s, (room, title, note) in zip(SETTINGS, SCENES, strict=True):
        root = Path("work", s)
        movie = root / (s + ".mp4")
        files[movie.name] = movie.read_bytes()
        assert len(files[movie.name]) == audio[s]["video_bytes"]
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-i",
                str(movie),
                "-map",
                "0:a:0",
                "-f",
                "f32le",
                "pipe:1",
            ]
        )
        arr = np.frombuffer(raw, "<f4").reshape(-1, 2)[: SR * COUNT // FPS].astype(float)
        assert sliding(arr) == audio[s]["decoded"] and max(sliding(arr).values()) <= 6
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-xerror",
                "-i",
                str(movie),
                "-map",
                "0:v:0",
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        peaks = np.max(np.abs(arr.reshape(800, -1)), axis=1)
        plan = json.loads((root / "cues.json").read_text())
        assert not plan["missing"]
        assert sum(e["status"] == "play" for e in plan["cues"]) == len(audio[s]["events"])
        for fn in ("cues.csv", "cues.json", "levels.csv"):
            files["sheets/" + s + "/" + fn] = (root / fn).read_bytes()
        records.append(
            dict(
                room=room,
                file=s,
                title=title,
                note=note,
                voice=plan["dialogue"],
                rt=plan["room"]["rt60_s"],
                rows=plan["cues"],
                wave=np.power(peaks / peaks.max(), 0.48).round(4).tolist(),
            )
        )
    for name in ("README.md", "LICENSE", "SOURCES.md", "直し方.md", "弱い所.md", "検査.md"):
        files[name] = Path(name).read_bytes()
    for folder in ("checks", "examples"):
        for fn in sorted(Path(folder).rglob("*")):
            if fn.is_file():
                files[str(fn)] = fn.read_bytes()
    template = Path("playback.html").read_text()
    assert template.count("__DATA__") == 1
    files["index.html"] = template.replace(
        "__DATA__", json.dumps(records, ensure_ascii=False, allow_nan=False)
    ).encode()
    packed = BytesIO()
    with ZipFile(packed, "w", compression=ZIP_DEFLATED, compresslevel=7) as z:
        for k, v in files.items():
            z.writestr(k, v)
    data = packed.getvalue()
    assert len(data) <= 25_000_000
    with ZipFile(BytesIO(data)) as z:
        assert z.testzip() is None
        assert sum(f.endswith(".mp4") for f in z.namelist()) == 4
        for path, content in files.items():
            assert z.read(path) == content
    Path("preview").mkdir(exist_ok=True)
    Path("preview/sound-spotting-v1.zip").write_bytes(data)
    print(len(files), "entries,", len(data), "bytes")


if __name__ == "__main__":
    package()
