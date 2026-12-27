"""Optional adapter for animated, labelled triangle data. No procedural extras."""

import json
from pathlib import Path

import numpy as np
from camera import Scene
from layout import validate
from stage import Mesh, actor, place


def vertices(values, faces):
    if values.ndim != 2 or values.shape[-1] != 3 or not np.isfinite(values).all():
        raise ValueError("Expected finite V x 3")
    if (
        faces.ndim != 2
        or faces.shape[-1] != 3
        or faces.dtype.kind not in "iu"
        or faces.min() < 0
        or faces.max() >= len(values)
    ):
        raise ValueError("Expected valid triangle indices")


def layer(points, f, c, k):
    vertices(points, f)
    if c.shape != f.shape or not np.isfinite(c).all() or c.min() < 0 or c.max() > 255:
        raise ValueError("Face RGB 0–255")
    if k.shape != (len(f),) or k.dtype.kind not in "iu":
        raise ValueError("One integer tag per triangle")
    mesh = Mesh()
    mesh.parts.append((points, f, c, k))
    return mesh


def source(path):
    path = Path(path)
    data = json.loads(path.read_text())
    if set(data) != {"person", "place", "light"}:
        raise ValueError("Exactly three inputs")
    p, s, light = (data[k] for k in ("person", "place", "light"))
    validate(p)

    def load(name):
        with np.load(path.parent / name, allow_pickle=False) as f:
            return dict(f)

    def build(stage):
        if "mesh" not in stage:
            return place(stage)
        a = load(stage["mesh"])
        f = a["triangles"]
        return layer(a["points"], f, a["rgb"], np.full(len(f), 5, "i"))

    if "mesh" not in p:
        return Scene(p, s, light, actor, build)
    a = load(p["mesh"])
    if not {1, 2, 3, 4}.issubset(a["tags"]) or not set(a["tags"]) <= set(range(1, 6)):
        raise ValueError("Label body, head, hands, main object")
    times = a["seconds"]
    if (
        times.ndim != 1
        or len(times) < 2
        or times[0] > 0
        or times[-1] < 6
        or not np.isfinite(times).all()
        or min(np.diff(times)) <= 0
    ):
        raise ValueError("Need an ordered 0–6 second motion")
    if (
        len(a["points"]) != len(times)
        or a["target"].shape != (len(times), 3)
        or not np.isfinite(a["target"]).all()
    ):
        raise ValueError("Clock mismatch")

    def frame(person, t):
        i = np.searchsorted(times, t, side="right") - 1
        i = min(i, len(times) - 2)
        k = (t - times[i]) / (times[i + 1] - times[i])

        def at(key):
            return a[key][i] * (1 - k) + a[key][i + 1] * k

        return layer(at("points"), a["triangles"], a["rgb"], a["tags"]), at("target")

    return Scene(p, s, light, frame, build)


if __name__ == "__main__":
    import sys

    from render import movie, posters

    scene = source(sys.argv[1])
    output = Path(sys.argv[2])
    posters(scene, output / "covers")
    movie(scene, output / "vertical.mp4")
