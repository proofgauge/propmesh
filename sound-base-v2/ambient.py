"""Public v1 interfaces plus rain surface and optional event records."""

import numpy as np
import original
from original import PLACES, TILE, OVERLAP
from chatter import people
from village import lane
from rain import shower
from dsp import FS

__all__ = ["stream", "ambience", "people", "PLACES"]


def stream(kind, seconds=20, seed=19, wind=5.0, rain=42.0, count=24, surface="ground", events=None):
    if kind not in ("town", "rain"):
        yield from original.stream(kind, seconds, seed, wind, rain, count)
        return
    if not 0 < seconds <= 3600 or not 0 <= wind <= 80 or not 0 <= rain <= 280:
        raise ValueError("invalid duration or weather")
    y = (
        lane(seconds, seed, count, events)
        if kind == "town"
        else shower(seconds, seed, rain, surface, events)
    )
    span = (TILE - OVERLAP) * FS
    for i in range(0, len(y), span):
        yield y[i : i + span]


def ambience(kind, seconds=20, **kwargs):
    return np.concatenate(list(stream(kind, seconds, **kwargs)))
