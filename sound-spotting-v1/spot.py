"""Offline point/scene cue sheet. Does not load, resample or invent effect files."""

from pathlib import Path
import json, csv, argparse
from bisect import bisect_right
from math import log10
from contact import number, trace, from_row, LABELS, clip
from acoustics import locate, room_data, speech, merge, forecast

CUE_FIELDS = "scene actor target action ja material_a material_b source_frame frame24 time_s duration_s x y z speed_m_s strength distance_m pan left right rt60_s predelay_ms wet_db sound status reason focus voice_overlap_s voice_db duck_db base_db level_db".split()
DURATION = dict(hit=0.29, place=0.26, drop=0.32, release=0.14, close=0.39, scrape=0.29, step=0.18)


class Clock:
    def __init__(self, scene, stretch, offset):
        self.fps = number(scene["fps"])
        self.length = number(scene["frames"])
        self.offset = number(offset)
        self.stretch = number(stretch)
        if min(self.length, self.fps, self.stretch) <= 0 or self.offset < 0:
            raise ValueError("invalid timing")
        points = scene.get("retime", [[0, 0], [self.length, self.length]])
        self.x, self.y = map(list, zip(*[(number(x), number(y)) for x, y in points]))
        if (
            self.x[0] != 0
            or self.y[0] != 0
            or self.x[-1] != self.length
            or any(a >= b for v in [self.x, self.y] for a, b in zip(v, v[1:]))
        ):
            raise ValueError("non-monotone retime or missing endpoint")
        self.seconds = self(self.length)

    def __call__(self, k):
        if not 0 <= k <= self.length:
            raise ValueError("cue outside scene")
        i = min(len(self.x) - 2, bisect_right(self.x, k) - 1)
        u = (k - self.x[i]) / (self.x[i + 1] - self.x[i])
        return self.offset + self.stretch * (self.y[i] + (self.y[i + 1] - self.y[i]) * u) / self.fps


def dialogue(scene, clock, base):
    spans = [list(map(number, row)) for row in scene.get("voice", [])]
    if scene.get("voice_wav"):
        spans += speech(Path(base, scene["voice_wav"]), number(scene.get("voice_threshold_db", -44)))
    out = []
    for t, u, db in merge(spans):
        if t >= clock.length / clock.fps:
            continue
        out.append([clock(t * clock.fps), clock(min(u * clock.fps, clock.length)), db])
    return out


def attenuation(start, end, spans, stops):
    overlap = 0.0
    maxdb = None
    i = bisect_right(stops, start)
    while i < len(spans) and spans[i][0] < end:
        a, b, db = spans[i]
        overlap += max(0, min(b, end) - max(a, start))
        maxdb = max(maxdb if maxdb is not None else -100.0, db)
        i += 1
    gain = 0.0 if maxdb is None else -clip(6.0 + (maxdb + 38.0) * 0.235, 6.0, 14.0)
    return round(overlap, 6), None if maxdb is None else round(maxdb, 3), round(gain, 3)


def name_for(e):
    return "__".join([e["action"], *sorted(e["materials"])]) + ".wav"


def choose(candidates):
    """Make the loudest one or two distinct attacks foreground in each scene."""
    last = {}
    leads = []
    for e in sorted(candidates, key=lambda x: (-x["base_db"], x["time_s"])):
        if e["status"] != "play":
            continue
        quiet = e["strength"] < 0.25 or e["base_db"] < -35
        stamp = e["time_s"]
        if quiet and (
            e["strength"] < 0.06
            or e["base_db"] < -52
            or any(b in last for b in range(int(stamp * 4) - 1, int(stamp * 4) + 2))
        ):
            e.update(status="skip", reason="small_or_crowded")
            continue
        last[int(stamp * 4)] = True
        primary = len(leads) < 2 and all(abs(stamp - t) > 0.37 for t in leads)
        e["focus"] = primary
        if primary:
            leads.append(stamp)
        e["level_db"] = round(e["base_db"] + e["duck_db"] - (0.0 if primary else 8.0), 3)


def spot(scene, library, base=".", stretch=1.0, offset=0.0):
    clock = Clock(scene, stretch, offset)
    room = room_data(scene["room"])
    voice = dialogue(scene, clock, base)
    stops = [row[1] for row in voice]
    raw = [from_row(r, clock.fps) for r in scene.get("events", [])]
    for t in scene.get("tracks", []):
        if t["samples"][0][0] < 0 or t["samples"][-1][0] > clock.length:
            raise ValueError("track outside scene")
        raw.extend(trace(t, clock.fps))
    rows = []
    for e in sorted(raw, key=lambda e: e["frame"]):
        k = e["frame"]
        if not 0 <= k < clock.length:
            raise ValueError("event outside scene")
        t = clock(k)
        length = (
            clock(min(clock.length, k + e["duration"])) - t if e["duration"] else DURATION[e["action"]]
        )
        length = min(clock.seconds - t, length)
        name = name_for(e)
        a, b = e["materials"]
        params = locate(e, scene["camera"], room)
        overlap, db, duck = attenuation(
            t, min(clock.seconds, t + length + params["rt60_s"] * 0.32), voice, stops
        )
        status, reason = "play", ""
        if e["foot"] and not (e["allow"] or scene.get("footsteps") in (True, "出す")):
            status, reason = "skip", "footsteps_off"
        elif name not in library:
            status, reason = "missing", "無い"
        level = clip(
            -20
            + 20 * log10(max(0.018, e["strength"]))
            - 17 * log10(max(0.75, params["distance_m"]) / 1.85),
            -72,
            -14,
        )
        x, y, z = e["point"]
        rows.append(
            dict(
                scene=str(scene["scene"]),
                actor=e["actor"],
                target=e["target"],
                action=e["action"],
                ja=LABELS[e["action"]],
                material_a=a,
                material_b=b,
                source_frame=round(k, 7),
                frame24=round(t * 24, 6),
                time_s=round(t, 8),
                duration_s=round(length, 8),
                x=round(x, 7),
                y=round(y, 7),
                z=round(z, 7),
                speed_m_s=round(e["speed_m_s"], 6),
                strength=round(e["strength"], 6),
                **params,
                sound=name,
                status=status,
                reason=reason,
                focus=False,
                voice_overlap_s=overlap,
                voice_db=db,
                duck_db=duck,
                base_db=round(level, 3),
                level_db=None,
            )
        )
    choose(rows)
    return dict(
        scene=scene["scene"],
        seconds=round(clock.seconds, 8),
        fps=clock.fps,
        room=room,
        dialogue=voice,
        cues=rows,
        missing=sorted({x["sound"] for x in rows if x["status"] == "missing"}),
        envelope=forecast(rows, clock.seconds, voice),
    )


def read_table(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return [
            {k: v.strip() for k, v in row.items() if v is not None and v.strip()}
            for row in csv.DictReader(f)
        ]


def catalogue(folder):
    root = Path(folder)
    return {p.name for p in root.glob("*.wav") if p.is_file() and p.stat().st_size > 0}


def write_rows(path, fields, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def publish(plan, dst):
    p = Path(dst)
    p.mkdir(parents=True, exist_ok=True)
    (p / "cues.json").write_text(
        json.dumps(plan, ensure_ascii=False, allow_nan=False, indent=1) + "\n", encoding="utf-8"
    )
    write_rows(p / "cues.csv", CUE_FIELDS, plan["cues"])
    write_rows(p / "levels.csv", ["time_s", "estimate_db", "trim_db", "limited_db"], plan["envelope"])


def run(src, library, out, table=None, stretch=1.0, offset=0.0):
    path = Path(src)
    data = json.loads(path.read_text(encoding="utf-8"))
    if table is not None:
        data.setdefault("events", []).extend(read_table(table))
    plan = spot(data, catalogue(library), path.parent, stretch, offset)
    publish(plan, out)
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene")
    parser.add_argument("--bank", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--table")
    parser.add_argument("--stretch", type=float, default=1.0)
    parser.add_argument("--offset", type=float, default=0.0)
    a = parser.parse_args()
    result = run(a.scene, a.bank, a.out, a.table, a.stretch, a.offset)
    print(len(result["cues"]), "events,", sum(c["status"] == "play" for c in result["cues"]), "play")
    for name in result["missing"]:
        print("無い", name)
