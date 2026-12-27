"""Render a cue table. Voice and comparative audio are read from local files only."""

import argparse, json
from math import fsum
from pathlib import Path
from conductor import score, load, accompany
from meter import decode, export
from dsp import samples


def render(table, path, voice_path=None, stem=False):
    scenes, seed = load(table)
    settings = json.loads(Path(table).read_text(encoding="utf-8"))
    voice = None
    if voice_path:
        voice = decode(voice_path)
        size = samples(fsum(q.seconds for q in scenes))
        if not size <= len(voice) < size + 1024:
            raise ValueError("voice must cover the programme exactly")
        voice = voice[:size]
    if stem and voice is None:
        raise ValueError("stem requires voice")
    y, cuts = score(scenes, seed, voice, settings.get("pauses"))
    if voice is not None:
        bed, clean = accompany(y, voice)
        if stem:
            y = bed
        else:
            y = bed + clean
    log = export(y, path, settings.get("target", -23))
    return dict(
        changes=cuts,
        seconds=log[0],
        LUFS=log[1],
        dBTP=log[3],
        clips=log[4],
        rise_dB=log[5],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--voice", type=Path)
    p.add_argument("--stem", action="store_true", help="export only the ducked music")
    a = p.parse_args()
    print(json.dumps(render(a.table, a.out, a.voice, a.stem), indent=2))
