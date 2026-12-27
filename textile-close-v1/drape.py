"""A developable fan. Map a flat annular sector onto a unit-speed curve on the sphere."""

import numpy as np

NX = 448
NY = 160


def grid(d, t=0.0):
    z, x = np.mgrid[0 : NY + 1, 0 : NX + 1].astype(float)
    x = x * 2 / NX
    z = z / NY
    ax = 1.0 + 0.244 * np.cos(0.142 * d["seed"])
    az = 3.447
    r = np.hypot(x - ax, az - z)
    theta = np.arctan2(x - ax, az - z)
    v = np.linspace(-0.66, 0.66, 49153)
    lat = np.zeros_like(v)
    derivative = np.zeros_like(v)
    for speed, amp, phase in [
        (53, 0.0081, 0.148 * d["seed"] + 0.51 * np.sin(2.3 * t)),
        (113, 0.00223, 0.47 + np.sin(t * 1.7) * 0.52),
        (178, 0.000894, 1.536),
        (336, 0.000216, d["seed"] * 0.048 - 0.31 * np.sin(t * 1.69)),
    ]:
        lat += amp * np.sin(speed * v + phase)
        derivative += amp * speed * np.cos(speed * v + phase)
    assert abs(derivative).max() < 1
    # In latitude and longitude the line element is dlat^2 + cos(lat)^2 dlon^2.
    dl = np.sqrt(1 - derivative**2) / np.cos(lat)
    lon = np.r_[0, np.cumsum(0.5 * (dl[1:] + dl[:-1]) * np.diff(v))]
    lon -= lon[len(v) // 2]
    a = np.interp(theta, v, lat)
    b = np.interp(theta, v, lon)
    return np.stack(
        [ax - 1 + r * np.cos(a) * np.sin(b), r * np.sin(a), az - r * np.cos(a) * np.cos(b)], axis=-1
    )


def at(g, x, y):
    s = np.clip(x * NX / 2, 0, NX - 0.00001)
    t = np.clip(y * NY, 0, NY - 0.00001)
    i = int(s)
    j = int(t)
    u = s - i
    v = t - j
    return ((1 - u) * g[j, i] + u * g[j, i + 1]) * (1 - v) + v * (
        (1 - u) * g[j + 1, i] + u * g[j + 1, i + 1]
    )


def frame(g, x, y):
    p = at(g, x, y)
    a = at(g, x + 0.0007, y) - at(g, x - 0.0007, y)
    b = at(g, x, y + 0.0007) - at(g, x, y - 0.0007)
    n = np.cross(a, b)
    return p, n / np.linalg.norm(n)


def focus(g, d, scale):
    x, y = (
        np.array(d["focus"]) / 1000
        if scale < 0.5
        else (1.0, 0.434 if d["name"] in ("tent", "vine", "round", "rug", "flax", "knot", "lace") else 0.49)
    )
    p, n = frame(g, x, y)
    if scale >= 0.5:
        n = np.array([0.0, -1.0, 0.0])
    return p, n
