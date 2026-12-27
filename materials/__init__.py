"""Portable Cycles materials. Map export works without Blender."""
from .library import LIBRARY
from .fields import Settings
from .maps import bake


def names():
    return tuple(LIBRARY)


def make(name,age=.25,wet=0.,dust=0.,soot=0.,scale=1.,seed=4,*,
         scratches=.1,edge_wear=.5,saturation=1.,resolution=2048,
         projection='BOX',distance=None,pack=True,directory=None):
    """Return a Cycles material. For a locked shot, pass camera distance in metres."""
    from .cycles import build
    s=Settings(name,age,wet,dust,soot,scratches,edge_wear,saturation,scale,seed,resolution)
    return build(s,projection,distance,pack,directory)


def apply(obj,material):
    """Identify sharp convex/concave regions and assign a generated material."""
    from .cycles import wear_masks
    wear_masks(obj)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return material
