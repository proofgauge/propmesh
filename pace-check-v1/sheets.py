"""UTF-8 tables. No transcript or original identifiers are copied into output."""

from pathlib import Path
import csv, math, re, unicodedata


def records(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("Empty input table")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("Duplicate header")
        for i, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"Incomplete CSV row {i}")
            yield row


def limits(path=None):
    defaults = Path(__file__).with_name("limits.csv")
    out = {}
    for row in records(path or defaults):
        k = row["key"]
        if k in out:
            raise ValueError("Duplicate setting")
        v = float(row["value"])
        if (
            not math.isfinite(v)
            or (
                v <= 0
                and k
                not in (
                    "silence_db",
                    "intro_bonus",
                    "length_bonus",
                    "max_bonus",
                    "min_gap_s",
                )
            )
            or (row["unit"] == "ratio" and k != "speed_jump" and v > 1)
        ):
            raise ValueError("Check " + k)
        if row["unit"] == "count" and not v.is_integer():
            raise ValueError("Counts must be integers")
        out[k] = v
    if path and out.keys() != limits().keys():
        raise ValueError("Use all settings from limits.csv")
    return out


def norm(s):
    return unicodedata.normalize("NFKC", s).casefold().strip()


def tags(s):
    return set(filter(None, (norm(q) for q in s.split("|"))))


def intervals(path):
    for i, row in enumerate(records(path)):
        s = float(row["start"])
        e = float(row["end"])
        if not 0 <= s < e < math.inf:
            raise ValueError(f"Invalid interval {i+2}")
        yield s, e, row


def scenes(path):
    out = []
    for s, e, r in sorted(intervals(path), key=lambda x: x[0]):
        if out and out[-1]["end"] > s:
            raise ValueError("Overlapping shots")
        boxes = []
        for box in r.get("boxes", "").split("|"):
            if not box:
                continue
            x, y, w, h = map(float, box.split(","))
            if not (0 <= x < x + w <= 1.000001 and 0 <= y < y + h <= 1.000001):
                raise ValueError("Use normalized x,y,width,height")
            boxes.append((x, y, w, h))
        out.append(
            dict(
                start=s,
                end=e,
                boxes=boxes,
                layout=norm(r.get("layout", "")),
                **{
                    k: tags(r.get(k, ""))
                    for k in ("place", "people", "objects", "labels")
                },
            )
        )
    if not out:
        raise ValueError("No shots")
    return out


def speech(path, shots, config):
    names = set().union(*(s["objects"] for s in shots))
    out = []
    for s, e, r in sorted(intervals(path), key=lambda x: x[0]):
        message = norm(r.get("text", ""))
        items = tags(r.get("items", ""))
        if not items and message:
            for obj in names:
                if obj.isascii() and obj.isalnum():
                    match = re.search(
                        r"(?<![a-z0-9])" + re.escape(obj) + r"(?![a-z0-9])", message
                    )
                else:
                    match = obj in message
                if match:
                    items.add(obj)
        units = float(
            r.get("units") or len(re.findall(r"[a-z0-9]+|[^\W_a-z0-9]", message))
        )
        if not 0 <= units < math.inf:
            raise ValueError("Invalid word count")
        visible = set()
        for shot in shots:
            if shot["start"] > s + config["cue_window_s"]:
                break
            if shot["end"] > s:
                visible.update(shot["objects"])
        out.append(
            dict(
                start=s,
                end=e,
                speed=units / (e - s),
                mentions=len(items),
                missing=len(items - visible),
            )
        )
    return out
