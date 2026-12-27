"""Produce both arms with identical geometry, shading, encoding and image dimensions."""

import argparse
import json
import random
from pathlib import Path
from time import perf_counter

import numpy as np
from dress import layout, solve
from model import stage
from optics import cameras, evaluate, hit, prepare
from space import ROOT, Refusal, check_space, paths, rules


def control(spec, seed):
    """Random unranked feasible set and an interior camera aimed at the group."""
    rng = random.Random(86321 + seed)
    r = rules()
    for i in range(160):
        try:
            people, items = layout(spec, r, rng, i)
            check_space(spec["room"], people, items, r)
            paths(spec["room"], people, items, r)
            solids, blocks = prepare(people, items)
            pool = [
                c
                for c in cameras(people, spec["row"], spec["room"], rng, r)
                if not any(hit(c["eye"], c["eye"], b, 0.07) for _, b in blocks)
            ]
            if not pool:
                continue
            cam = rng.choice(pool)
        except Refusal:
            continue
        try:
            metric = evaluate(cam, people, items, (solids, blocks), spec["row"], r)
        except Refusal as e:
            metric = dict(rule=e.key)
        return dict(actors=people, objects=items, camera=cam), metric
    raise RuntimeError("comparison failed")


def render(dest, indices):
    dest.mkdir(parents=True, exist_ok=True)
    order = list("AB" * 10)
    random.Random(92682).shuffle(order)
    for i in indices:
        t = perf_counter()
        spec = json.loads((ROOT / f"examples/room{i:02}.json").read_text(encoding="utf-8"))
        record = solve(spec, i)
        if not record["ok"]:
            raise ValueError(record)
        plan = record["plans"][0]
        random_plan, metric = control(spec, i)
        win = order[i - 1]
        stats = dict(answer=win, control=metric)
        for side in "AB":
            q = plan if win == side else random_plan
            pic, ids = stage(spec, q).render(q["camera"], 1920, 18, 2)
            pic.save(dest / f"{i:02}{side}.jpg", quality=90, subsampling=0, optimize=True)
            if side == win:
                stats["parts_px"] = [int(np.sum(ids == j)) for j in [10, 11, 12]]
                if min(stats["parts_px"]) <= 0:
                    raise ValueError("missing body part")
        (dest / f"{i:02}.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
        print(i, stats["parts_px"], round(perf_counter() - t, 1), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("directory", type=Path)
    ap.add_argument("indices", nargs="*", type=int)
    opts = ap.parse_args()
    render(opts.directory, opts.indices or range(1, 21))
