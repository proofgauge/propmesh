"""Time -> lamp, sky and shadow colour, with a separate single scattering reference."""

import csv, math, json
from pathlib import Path
from datetime import date
from functools import lru_cache
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
NUM = ROOT / "numeric"
N = 60
FPS = 12
SEC = (N - 1) / FPS
LAT, LON = 31.8, 35.2
DAY = "2024-04-07"
Y = np.array([0.2126, 0.7152, 0.0722])
PITCH = 1.57
DIST = 1340.0
WIDTH = 2.88
FORWARD = 319.0
TRACKS = {
    "dawn": ("orchard", [[0.16, -5.3, 2.824], [-0.14, 4.71, 1.796], 69.0]),
    "moon": ("bay", [[-38, -129, 27.6], [0, 72, 29.3], 65.0]),
    "dusk": ("terrace", [[0.18, -5.1, 1.473], [-0.368, 2.714, 1.667], 64.0]),
}


def direction(a, h):
    a, h = np.deg2rad([a, h])
    return np.array([np.sin(a) * np.cos(h), np.cos(a) * np.cos(h), np.sin(h)])


def usno(hour, lat=LAT, lon=LON, day=DAY):
    # Approximate Solar Coordinates. Mean solar hours at the site.
    jd = (
        2451544.5
        + (date.fromisoformat(day) - date(2000, 1, 1)).days
        + (hour - lon / 15) / 24
    )
    d = jd - 2451545.0
    q = 280.459 + 0.98564736 * d
    g = math.radians(357.529 + 0.98560028 * d)
    lam = math.radians(q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    e = math.radians(23.439 - 0.00000036 * d)
    ra = math.degrees(math.atan2(math.cos(e) * math.sin(lam), math.cos(lam)))
    dec = math.asin(math.sin(e) * math.sin(lam))
    angle = math.radians(360 * ((jd % 1.0) - 1) + lon + (q - ra) % 360)
    phi = math.radians(lat)
    east = -math.sin(angle) * math.cos(dec)
    north = math.sin(dec) * math.cos(phi) - math.cos(dec) * math.sin(phi) * math.cos(
        angle
    )
    up = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(angle)
    return math.degrees(math.atan2(east, north)) % 360, math.degrees(math.asin(up))


def sunset():
    lo, hi = 15.0, 22.0
    for _ in range(48):
        m = 0.5 * (lo + hi)
        if usno(m)[1] > -0.833:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


END = sunset()


def sat(x):
    q = np.clip(x, 0.0, 1.0)
    return q * q * (3 - 2 * q)


def mix(a, b, t):
    return np.array(a) * (1 - t) + np.array(b) * t


def yscale(a, y):
    return np.array(a) * (y / max(1.0e-8, np.dot(a, Y)))


def look(time):
    # Artwork control points. Independent of the reference integrator below.
    az, h = usno(time)
    k = sat((usno(15.0)[1] - h) / (usno(15.0)[1] + 0.833))
    gold = sat((27.0 - h) / 23.0)
    late = sat((11.0 - h) / 11.833)
    sun = yscale(
        mix([1, 0.955, 0.861], [1, 0.48, 0.163], gold), 1.412 - 0.566 * k - 0.486 * late
    )
    sun = yscale(mix(sun, [1, 0.216, 0.059], late), np.dot(sun, Y)) * max(
        0, 1 - sat((4.0 - h) / 4.833)
    )
    low = mix(
        mix([0.969, 1.326, 1.821], [1.721, 0.943, 0.495], gold),
        [1.63, 0.414, 0.142],
        late,
    )
    mid = mix(
        mix([0.334, 0.709, 1.364], [0.764, 0.754, 0.977], gold),
        [0.67, 0.376, 0.528],
        late,
    )
    high = mix(
        mix([0.097, 0.364, 0.878], [0.226, 0.419, 0.784], k),
        [0.129, 0.177, 0.412],
        late,
    )
    shade = yscale(
        mix([0.856, 0.937, 1.113], [0.489, 0.646, 1.09], k),
        0.388 - 0.128 * k - 0.11 * late,
    )
    return np.array([low, mid, high, sun, shade])


# Spectral coefficients in inverse km for three broad bands. Integrate the
# forward solar segment and the observer segment independently at each altitude.
R, T = 6371.0, 92.0
BR = np.array([0.00545, 0.0127, 0.0301])
BA = np.array([0.017, 0.022, 0.031])
BO = np.array([0.00074, 0.00194, 0.00010])


def leg(h, mu, n):
    h, mu = np.broadcast_arrays(h, mu)
    b = (R + h) * mu
    length = np.sqrt(b * b + (T - h) * (2 * R + h + T)) - b
    ticks = np.linspace(0, 1, n + 1) ** 2
    w = np.diff(ticks) * length[..., None]
    x = (ticks[:-1] + ticks[1:]) * 0.5 * length[..., None]
    z = np.sqrt((R + h[..., None]) ** 2 + x * (x + 2 * b[..., None])) - R
    rho = np.stack(
        (np.exp(-z / 8), np.exp(-z / 1.42), np.exp(-0.5 * ((z - 24) / 8.5) ** 2)), -1
    )
    return z, x, rho * w[..., None]


def loss(h, mu, n):
    optical = leg(h, mu, n)[2].sum(-2) @ np.array([BR, BA, BO])
    horizon = -np.sqrt(h * (2 * R + h)) / (R + h)
    return np.exp(-optical) * sat((mu - horizon + 0.00465) / 0.0093)[..., None]


def reference(hour, n=64):
    a, h = usno(hour)
    sun = direction(a, h)
    direct = loss(np.array(0.0), np.array(sun[2]), n) * [1.035, 1, 0.972]

    def sky(v):
        cs = sun @ v
        z, x, rho = leg(0.0, v[2], n)
        mu = (R * sun[2] + x * cs) / (R + z)
        sunbeam = loss(z, mu, n)
        dt = rho @ np.array([BR, BA, BO])
        trans = np.exp(-np.cumsum(dt, axis=0) + 0.5 * dt)
        ray = 3 * (1 + cs * cs) / (16 * np.pi)
        g = 0.75
        haze = (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * cs) ** 1.5)
        return (
            (rho[:, 0, None] * BR * ray + 0.918 * rho[:, 1, None] * BA * haze)
            * sunbeam
            * trans
        ).sum(0)

    bands = np.stack([sky(direction(FORWARD, b)) for b in [1.0, 12.48, 28.69]])
    fill = np.zeros(3)
    count = 40
    for i in range(count):
        e = (i + 0.5) / count
        fill += (
            sky(direction(i * 137.50776, np.rad2deg(np.arcsin(e))))
            * e
            * (2 * np.pi / count)
        )
    return np.vstack([bands * 16.0, direct * 1.756, fill * 2.0])


def clock(h):
    s = round(h * 3600)
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}"


HOURS = np.r_[np.arange(15 * 60, math.floor(END * 60) + 1, 10) / 60, END]
TABLE = np.array([look(t) for t in HOURS])


def palette(hour):
    assert 15.0 <= hour <= END + 1e-8
    j = min(len(HOURS) - 1, max(1, np.searchsorted(HOURS, hour)))
    return mix(
        TABLE[j - 1], TABLE[j], (hour - HOURS[j - 1]) / (HOURS[j] - HOURS[j - 1])
    )


def params(name, i, before=False):
    assert name in TRACKS and 0 <= i < N
    t = i / (N - 1)
    a = 0.0
    w = WIDTH
    f = 0.0
    if name == "dawn":
        d = direction(59.0, 4.25)
        f = 11.754 - 12.53 * t
        k = sat(t)
        sun = yscale(mix([1, 0.43, 0.114], [1, 0.964, 0.885], k), 0.781)
        shade = [0.188, 0.243, 0.333]
        low, mid, high = (
            [1.781, 0.846, 0.258],
            [0.657, 0.824, 1.092],
            [0.114, 0.318, 0.785],
        )
        if before:
            sun = yscale([1, 0.763, 0.452], 0.529)
    elif name == "moon":
        d = direction(28.65, 13.98)
        sun = [0.463, 0.752, 1.247]
        shade = [0.076, 0.116, 0.206]
        low = mid = high = [0.0, 0.0, 0.0]
        a = -189.0 if before else -127.0 + 524.0 * t
    else:
        hour = 15.0 + (END - 15.0) * t
        az, h = usno(hour)
        d = direction(az - FORWARD, h)
        low, mid, high, sun, shade = palette(15.0 if before else hour)
    return np.float32(
        [*d, *sun, *shade, *low, *mid, *high, f, w, a, i / FPS, float(before)]
    )


def dump():
    for path in (WORK, NUM):
        path.mkdir(exist_ok=True)
    for name in TRACKS:
        frames = []
        for i in range(N):
            p = params(name, i)
            frames.append(
                dict(
                    frame=i,
                    seconds=i / FPS,
                    source=p[:3].tolist(),
                    direct=p[3:6].tolist(),
                    shadow=p[6:9].tolist(),
                    sky=p[9:18].reshape(3, 3).tolist(),
                    edge_y_m=float(p[18]),
                    width_m=float(p[19]),
                    opening_m=float(p[20]),
                )
            )
        (NUM / (name + ".json")).write_text(
            json.dumps(dict(fps=FPS, camera=TRACKS[name][1], frames=frames), indent=1)
            + "\n"
        )
    labels = ["low", "middle", "upper", "direct", "shade"]
    header = (
        ["mean_local", "azimuth_deg", "altitude_deg"]
        + [k + "_" + c for k in labels for c in "rgb"]
        + ["shade_b_over_r"]
    )
    with (NUM / "evening.csv").open("w") as a, (NUM / "integral.csv").open("w") as b:
        wr = [csv.writer(f, lineterminator="\n") for f in [a, b]]
        for w in wr:
            w.writerow(header)
        for hour in HOURS:
            for w, values in zip(wr, [palette(hour), reference(hour)]):
                w.writerow(
                    [
                        clock(hour),
                        *np.round(
                            [*usno(hour), *values.ravel(), values[4, 2] / values[4, 0]],
                            7,
                        ),
                    ]
                )
    print(len(HOURS), clock(END), usno(END), flush=True)


if __name__ == "__main__":
    dump()
