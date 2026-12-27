"""Bounded, deterministic search. No dependencies outside Python 3.11+."""

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

from optics import cameras, evaluate, prepare
from space import (
    ROOT,
    Refusal,
    angle,
    block,
    bounds,
    check_space,
    fit,
    overlaps,
    paths,
    point,
    rules,
    shape,
)


def validate(spec, r):
    try:
        json.dumps(spec, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise Refusal("schema", "入力は有限の数値を含むJSONにする") from exc
    room = spec["room"]
    row = spec["row"]
    w, d, h = room["size"]
    x, width = room["door"]
    if not (min(w, d, h) > 0 and 0 <= x - width / 2 < x + width / 2 <= w):
        raise Refusal("inside", "部屋の寸法か入口の位置が無効")
    if width < r["clearance"]:
        raise Refusal("clearance", "入口の幅が不足")
    cast = row["actors"]
    if not 1 <= len(cast) <= 5:
        raise Refusal("cast", "1〜5人を指定")
    if row["shot"] not in ("close", "medium", "wide") or row.get("width_m", 1) <= 0:
        raise Refusal("shot", "画面幅の指定")
    ids = [v["id"] for v in cast + spec["objects"]]
    if len(set(ids)) != len(ids) or not all(
        isinstance(k, str)
        and k
        and k not in ("floor", "front")
        and not k.endswith("_seat")
        and not any(x in k for x in "/.")
        for k in ids
    ):
        raise Refusal("id", "IDが空、予約済み、重複のいずれか")
    all_items = {o["id"]: o for o in spec["objects"]}
    persons = {a["id"] for a in cast}
    held = set()
    desks = set()
    for a in cast:
        if not a["action"] or a["pose"] not in ("sit", "stand") or not 1.40 <= a["height"] <= 2.05:
            raise Refusal("cast", a["id"] + " の姿勢、動作、身長を確認")
        k = a.get("desk")
        if a["pose"] == "sit" and not k:
            raise Refusal("front", a["id"] + " の台を指定")
        if k:
            if k not in all_items or k in desks or all_items[k]["on"] != "floor":
                raise Refusal("front", "床に置く独立した台が必要")
            desks.add(k)
        if a.get("talk") and (a["talk"] not in persons or a["talk"] == a["id"]):
            raise Refusal("talk", "話す相手が不明")
        if a.get("use") and a["use"] not in all_items:
            raise Refusal("reach", "使用対象が不明")
        if a["look"] not in {"front", *ids} or a["look"] == a["id"]:
            raise Refusal("look", "視線の先が不明")
        for side, key in a.get("hold", {}).items():
            if (
                side not in ("L", "R")
                or key not in all_items
                or key in held
                or all_items[key]["on"] != a["id"] + "." + side
            ):
                raise Refusal("support", "手と物の支持先が一致しない")
            held.add(key)
    pending = set(all_items) - held
    ready = {"floor", *held}
    while pending:
        valid = {k for k in pending if all_items[k]["on"] in ready}
        if not valid:
            raise Refusal("support", "載せる面が不明または循環 " + ",".join(sorted(pending)))
        ready.update(valid)
        pending -= valid
    area = 0
    for v in spec["objects"]:
        x, y, z = v["size"]
        if min(x, y, z) <= 0 or max(x, y, z) > max(w, d, h) or z > h or v.get("yaw", 0) % 90 != 0:
            raise Refusal("inside", v["id"] + " の寸法または向き")
        if v["on"] == "floor":
            area += x * y
        if v["on"] in all_items:
            p = all_items[v["on"]]["size"]
            if v.get("yaw", 0) % 180:
                x, y = y, x
            if x > p[0] or y > p[1]:
                raise Refusal("support", v["id"] + " が台より大きい")
    if area > w * d:
        raise Refusal("collision", "床置きの合計面積が部屋より大きい")
    if r["talk_min"] > r["talk_max"]:
        raise Refusal("talk", "会話の上下限が逆")


def actor(a, p, yaw, i):
    seated = a["pose"] == "sit"
    hip = 0.44 if seated else a["height"] * 0.49
    top = hip + 0.51 * a["height"]

    def loc(x, d, z):
        return point(p, yaw, x, d, z)

    def part(*v):
        return shape(v[0], p, yaw, *v[1:])

    hands = []
    shoulders = []
    parts = [
        part("hips", 0, 0, hip, 0.36, 0.305, 0.135),
        part("torso", 0, 0, hip + 0.10, 0.43, 0.285, top - 0.386 - hip),
        part("head", 0, 0.041, top - 0.275, 0.29, 0.29, 0.275),
    ]
    if seated:
        parts.extend(
            [
                part("lap", 0, 0.217, 0.44, 0.411, 0.292, 0.175),
                part("feet", 0, 0.28, 0, 0.412, 0.166, 0.47),
            ]
        )
    else:
        parts.append(part("feet", 0, 0.03, 0, 0.47, 0.385, hip + 0.105))
    for j, s in enumerate([-1, 1]):
        k = "right" if j == 0 else "left"
        held = ("R" if j == 0 else "L") in a.get("hold", {})
        sitting_at = bool(a.get("desk"))
        if held:
            z = max(0.943 if seated else 1.03, top - 0.464 + 0.032 * ((i + j) % 2))
            x, d = 0.215, 0.362
        elif sitting_at:
            z = max(0.872 if seated else 1.160, top - 0.575) + 0.056 * ((i + j) % 2)
            x, d = 0.204 + 0.027 * j, 0.349 + 0.025 * ((i + j) % 2)
        elif not a.get("hold") and (i + j) % 2:
            z = top - 0.511
            x, d = 0.22, 0.277
        else:
            z = top - 0.769
            x, d = 0.302, 0.216
        shoulders.append(loc(s * 0.175, 0.017, top - 0.326))
        hands.append(loc(s * x, d, z))
        elbow_z = min(top - 0.563, z + 0.052)
        lo = min(z - 0.102, elbow_z - 0.073)
        parts.append(part("arm" + str(j), s * 0.271, 0.04, lo, 0.193, 0.216, top - 0.242 - lo))
        parts.append(
            part(
                "forearm" + str(j),
                s * (x + 0.28) / 2,
                (d - 0.099 + 0.03) / 2,
                lo,
                0.182,
                d - 0.099 + 0.03,
                max(z - 0.006, elbow_z + 0.065) - lo,
            )
        )
        parts.append(part(k, s * x, d - 0.016, z - 0.094, 0.14, 0.179, 0.094))
    return {
        **a,
        "p": p,
        "yaw": yaw % 360,
        "hip": loc(0, 0, hip),
        "eye": loc(0, 0.041, top - 0.119),
        "shoulders": shoulders,
        "hands": hands,
        "parts": parts,
    }


def orient(group, items):
    aims = {a["id"]: a["eye"] for a in group}
    for v in items:
        aims[v["id"]] = [*v["p"][:2], v["p"][2] + v["size"][2] * 0.8]
    for a in group:
        e = a["eye"]
        yaw = a["yaw"]
        dest = aims.get(a["look"], point(e, yaw, 0, 2, -0.05))
        heading = angle(e, dest)
        turn = (heading - yaw + 180) % 360 - 180
        if abs(turn) > 102:
            raise Refusal("look", a["id"] + " 必要な首振りが大きい")
        a["gaze"] = dest
        a["head_yaw"] = (yaw + max(-75, min(turn, 75))) % 360
        a["pitch"] = math.degrees(math.atan2(dest[2] - e[2], math.dist(e[:2], dest[:2])))
        a["tilt"] = min(29, max(-32, a["pitch"] * 0.71))
        th = math.radians(a["tilt"])
        a["face"] = point(e, a["head_yaw"], 0, 0.105 * math.cos(th), -0.008 + 0.105 * math.sin(th))


def layout(spec, r, rng, t):
    room = spec["room"]
    row = spec["row"]
    w, d, h = room["size"]
    objects = {o["id"]: o for o in spec["objects"]}
    group = []
    items = {}
    occupied = []
    yaw = (t % 4) * 90
    middle = point(
        [w * 0.5, d * 0.5, 0], yaw, rng.uniform(-0.46, 0.46), -rng.uniform(0.42, 1.19), 0
    )
    side = rng.choice([-1, 1])
    gap = rng.uniform(max(0.91, r["talk_min"]), min(1.4, r["talk_max"]))
    for i, a in enumerate(row["actors"]):
        j = [0, side, -side, side * 2, -side * 2][i]
        shift = 0 if len(row["actors"]) % 2 else -0.5 * side
        p = point(middle, yaw, (j + shift) * gap, rng.uniform(-0.29, 0.22) if i else 0, 0)
        b = actor(a, p, yaw, i + t)
        group.append(b)
        occupied.extend(bounds(o) for o in b["parts"])
        if a["pose"] == "sit":
            k = a["id"] + "_seat"
            items[k] = block(k, p, [0.448, 0.38, 0.44], yaw, "seat")
        if a.get("desk"):
            k = a["desk"]
            o = objects[k]
            if o.get("yaw", 0) % 360 != 0:
                raise Refusal("front", "台の向きは座る向きに追従する")
            at = point(p, yaw, 0, 0.394 + o["size"][1] / 2, 0)
            items[k] = block(k, at, o["size"], yaw, o["kind"])
        for hand, k in a.get("hold", {}).items():
            o = objects[k]
            at = b["hands"][int(hand == "L")]
            items[k] = block(k, at, o["size"], yaw + o.get("yaw", 0), o["kind"], o["on"])
    for o in objects.values():
        if "at" in o:
            if o["on"] != "floor" or o["id"] in items:
                raise Refusal("at", "固定できるのは単独の床置きだけ")
            items[o["id"]] = block(o["id"], o["at"], o["size"], o.get("yaw", 0), o["kind"])
    occupied.extend(bounds(o) for o in items.values())
    uses = {a["use"]: a for a in group if a.get("use")}
    order = sorted(objects.values(), key=lambda v: (v["id"] not in uses, -math.prod(v["size"])))
    while len(items) < len(objects) + sum(a["pose"] == "sit" for a in group):
        prev = len(items)
        for o in order:
            k = o["id"]
            parent = o["on"]
            if k in items or parent != "floor" and parent not in items:
                continue
            x, y, z = o["size"]
            rot = o.get("yaw", 0)
            for attempt in range(72):
                if parent == "floor":
                    sw, sd = (x, y) if rot % 180 == 0 else (y, x)
                    pos = [
                        rng.uniform(sw / 2 + 0.04, w - sw / 2 - 0.04),
                        rng.uniform(sd / 2 + 0.04, d - sd / 2 - 0.04),
                        0,
                    ]
                    if attempt < 44:
                        axis = rng.choice([0, 1])
                        margin = (sw if axis == 0 else sd) * 0.5 + rng.uniform(0.008, 0.20)
                        pos[axis] = rng.choice([margin, (w if axis == 0 else d) - margin])
                    world = rot
                else:
                    v = items[parent]
                    pw, pd, ph = v["size"]
                    world = v["yaw"] + rot
                    sw, sd = (x, y) if rot % 180 == 0 else (y, x)
                    mx = (pw - sw) / 2
                    my = (pd - sd) / 2
                    u = rng.uniform(-mx, mx)
                    f = rng.uniform(-my, my)
                    if k in uses and parent == uses[k].get("desk"):
                        u = rng.uniform(-1, 1) * min(0.12, mx)
                        f = -my + min(0.02, my)
                    if "offset" in o:
                        u, f = o["offset"]
                    pos = point(v["p"], v["yaw"], u, f, ph)
                item = block(k, pos, o["size"], world, o["kind"], parent)
                box = bounds(item)
                if fit(room, box, r["inside"]) and not any(
                    overlaps(box, b, r["inside"]) for b in occupied
                ):
                    occupied.append(box)
                    items[k] = item
                    break
            else:
                raise Refusal("collision", k + " の空きがない")
        if len(items) == prev:
            raise Refusal("support", "置けない親子関係")
    values = list(items.values())
    orient(group, values)
    return group, values


def solve(spec, seed=0, table=None):
    failures = Counter()
    why = {}
    best = []

    def failed(exc, stage):
        failures[(stage, exc.key)] += 1
        why[stage, exc.key] = str(exc)

    try:
        r = rules() if table is None else table
        validate(spec, r)
        room = spec["room"]
        row = spec["row"]
        for trial in range(int(r["trials"])):
            rng = random.Random(seed * 100003 + trial)
            try:
                group, items = layout(spec, r, rng, trial)
                check_space(room, group, items, r)
                routes = paths(room, group, items, r)
            except Refusal as exc:
                failed(exc, 1)
                continue
            proxies = prepare(group, items)
            winner = None
            seen = False
            for cam in cameras(group, row, room, rng, r):
                seen = True
                try:
                    evidence = evaluate(cam, group, items, proxies, row, r)
                except Refusal as exc:
                    failed(exc, 2)
                    continue
                if winner is None or evidence["score"] > winner["score"]:
                    winner = dict(
                        **evidence,
                        trial=trial,
                        actors=group,
                        objects=items,
                        camera=cam,
                        paths=routes,
                    )
            if not seen:
                failed(Refusal("camera", "室内から必要な画角を取れない"), 2)
            if winner:
                best.append(winner)
            if len(best) >= r["pool"]:
                break
        best.sort(key=lambda e: -e["score"])
        if len(best) >= 3:
            return dict(ok=True, seed=seed, room=room, plans=best[:3])
    except Refusal as exc:
        failed(exc, 0)
    except (KeyError, TypeError, ValueError, IndexError, OverflowError, AttributeError) as exc:
        failed(Refusal("schema", "入力を確認 " + str(exc)), 0)
    issues = [
        dict(rule=k, reason=why[s, k], count=failures[s, k])
        for s, k in sorted(failures, key=lambda e: (-e[0], -failures[e], e[1]))
    ]
    return dict(
        ok=False,
        seed=seed,
        plans=[],
        status="できない",
        issues=issues or [dict(rule="pool", reason="候補が足りない")],
        valid=len(best),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rules", type=Path, default=ROOT / "rules.csv")
    ap.add_argument("-o", type=Path)
    args = ap.parse_args()
    try:
        result = solve(
            json.loads(args.input.read_text(encoding="utf-8-sig")), args.seed, rules(args.rules)
        )
    except (OSError, ValueError, Refusal, KeyError) as exc:
        result = dict(
            ok=False, status="できない", plans=[], issues=[dict(rule="input", reason=str(exc))]
        )
    s = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.o:
        args.o.write_text(s, encoding="utf-8")
    else:
        sys.stdout.write(s)
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
