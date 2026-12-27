"""NumPy-only checks. No in-process Blender or external data needed."""

import numpy as np
import pytest
from PIL import Image

from materials import Settings, bake, names
from materials.fields import generate
from materials.maps import normal


@pytest.mark.parametrize("name", names())
def test_periodic_fields(name):
    s = Settings(
        name,
        age=0.6,
        seed=9,
        wet=0.24,
        soot=0.19,
        dust=0.33,
        scratches=0.58,
        saturation=1.25,
        resolution=256,
    )
    a, p = generate(s)
    assert np.isfinite(a).all() and np.isfinite(p).all()
    assert np.ptp(a) > 0.005 and np.ptp(p[:, :, 2]) > 0.002
    c, q = generate(s, (53, 81))
    for u, v in ((a, c), (p, q), (normal(p, s), normal(q, s))):
        np.testing.assert_allclose(
            np.roll(u, (53, 81), (1, 0)), v, atol=0.000002, rtol=0
        )
    d, r = generate(Settings(name, age=1.0, resolution=256))
    assert np.mean(abs(d - a)) > 0.0005
    assert np.mean(abs(r - p)) > 0.001


def test_bake(tmp_path):
    bake("limestone", tmp_path, resolution=2048)
    for name in ("color", "height", "normal", "roughness", "metallic"):
        with Image.open(tmp_path / (name + ".png")) as im:
            im.load()
            assert im.size == (2048, 2048)
            if name == "height":
                assert np.asarray(im).dtype.itemsize == 2


def test_repeatability_and_controls():
    a, p = generate(Settings("oak", resolution=256))
    b, q = generate(Settings("oak", resolution=256))
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(p, q)
    for k, v in dict(
        seed=3,
        age=0.75,
        wet=0.9,
        dust=0.5,
        soot=0.47,
        scratches=0.93,
        edge_wear=1.0,
        saturation=0.0,
    ).items():
        c, r = generate(Settings("oak", resolution=256, **{k: v}))
        assert np.max(abs(c - a)) > 0.0001 or np.max(abs(r - p)) > 0.0001, k
    for bad in ({"age": 1.002}, {"wet": -1.0}, {"scale": 0}, {"resolution": 257}):
        with pytest.raises(ValueError):
            Settings("oak", **bad)
