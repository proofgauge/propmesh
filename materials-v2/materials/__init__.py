"""Portable Cycles materials. Map export works without Blender."""

from .fields import Settings
from .library import LIBRARY
from .maps import bake

__all__ = ["bookmatch", "apply", "bake", "make", "names", "Settings", "LIBRARY"]


def names():
    return tuple(LIBRARY)


def make(
    name,
    age=0.25,
    wet=0.0,
    dust=0.0,
    soot=0.0,
    scale=1.0,
    seed=4,
    *,
    scratches=0.1,
    edge_wear=0.5,
    saturation=1.0,
    resolution=2048,
    projection="BOX",
    distance=None,
    pack=True,
    directory=None,
    fast=False,
    wide=False,
):
    """Return a Cycles material. For a locked shot, pass camera distance in metres."""
    from .cycles import build

    s = Settings(
        name,
        age,
        wet,
        dust,
        soot,
        scratches,
        edge_wear,
        saturation,
        scale,
        seed,
        resolution,
    )
    return build(s, projection, distance, pack, directory, fast, wide)


def apply(obj, material):
    """Identify sharp convex/concave regions and assign a generated material."""
    from .cycles import wear_masks

    wear_masks(obj)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return material


def bookmatch(left, right, material):
    """Pair equal stone slabs about their local X seam, origins at centre."""
    if left == right:
        raise ValueError("Choose two distinct objects")
    apply(left, material)
    apply(right, material)
    left["pm_pair"] = 1.0
    right["pm_pair"] = -1.0
    return material
