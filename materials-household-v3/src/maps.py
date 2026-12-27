"""Small seamless material swatches. The final tint comes from vertex colours."""

from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAPS = [
    "clay",
    "grain",
    "stone",
    "reed",
    "linen",
    "oxide",
    "leather",
    "crumb",
    "skin",
    "coal",
    "bone",
    "rings",
    "fired",
    "ember",
]
MAPS += ["bullion", "char", "grainend", "hide", "scratch"] + [
    "vein%d" % i for i in range(8)
]


def make(idx, side, lod):
    rng = np.random.default_rng(318 + idx)
    y, x = np.mgrid[:side, :side].astype("f") / side

    def n(w, h=None, offset=0):
        a = rng.normal(size=(h or w, w)).astype("f")
        return map_coordinates(
            a,
            [side * 0 + (y + offset) * len(a), (x + 0.135 * offset) * w],
            mode="grid-wrap",
            order=1,
        )

    def clip(v):
        return v.clip(0, 1)

    r = n(6) + 0.56 * n(13) + 0.28 * n(35) + 0.176 * n(86)
    speck = n(156) + 0.64 * n(287) + 0.31 * n(458)
    dust = rng.normal(size=x.shape)
    pits = clip((speck + 0.215 * r - 1.44) * 1.8)
    veins = clip(np.abs(n(5, 17, 0.01 * r)) - 0.62)
    band = clip(n(4, 137) + 0.26 * dust - 0.33)
    t = 0.917 + 0.031 * r + 0.022 * dust + 0.026 * speck - 0.144 * pits
    h = 0.19 * r + 0.09 * speck + 0.073 * dust - 0.71 * pits
    base = [1, 0.962, 0.922]
    if idx in (0, 12):
        inclusions = clip((speck + 0.27 * dust - 1.72) * 4)
        wheel = 0.022 * np.cos(2 * np.pi * 43 * y + 0.14 * n(3, 8)) + 0.013 * n(3, 137)
        h = 0.047 * r + 0.045 * speck + 0.028 * dust - 0.18 * pits + 0.32 * inclusions
        t = (
            0.911
            + 0.043 * n(6)
            + 0.025 * n(18)
            + 0.024 * speck
            + 0.03 * dust
            + 0.148 * inclusions
            - 0.113 * pits
        )
        if idx == 0:
            h += 2.31 * wheel
            t += 0.72 * wheel
        base = [1, 0.919, 0.866]
    if idx == 1:
        warp = n(5, 7) * 0.018 + n(13, 4) * 0.009 + r * 0.0091
        rings = np.sin((y + warp) * np.pi * 82 + 0.44 * n(3, 57))
        grain = (
            0.10 * rings
            + 0.13 * n(7, 171, 0.678 * warp)
            + 0.058 * n(11, 389, 0.317 * warp)
        )
        t += grain - 0.219 * clip(-grain * 4 - 1.03)
        h += 2.46 * grain + 0.42 * n(4, 41, 0.572 * warp)
    if idx == 2:
        h += 0.49 * veins + 0.456 * speck + 0.28 * n(11)
        t += 0.112 * speck - 0.104 * veins - 0.107 * pits
    if idx == 3:
        a = n(7, 132, 0.003 * r) + 0.32 * n(33, 298)
        t += 0.138 * a - 0.16 * band
        h += 0.233 * a - 0.196 * band
    if idx == 4:
        u = 2 * np.pi * (36 * x + 0.035 * n(9, 7))
        v = 2 * np.pi * (40 * y + 0.053 * n(7, 10))
        w = np.where(np.sin(0.5 * u) * np.sin(0.5 * v) > 0, np.cos(u), np.cos(v))
        t += 0.178 * w + 0.084 * n(7, 48) + 0.061 * n(39, 5)
        h += w * 1.05
    if idx == 5:
        h += 0.277 * n(56) + 0.272 * n(151) - 0.451 * pits
        t += 0.112 * speck - 0.194 * clip(0.62 * r + 0.741 * n(49) - 0.35) - 0.22 * pits
    if idx == 6:
        t += 0.074 * r - 0.149 * clip((0.314 - abs(n(28, 47, 0.005 * r))) * 3)
        h += 0.347 * n(69) - 0.72 * clip((0.29 - abs(n(14, 19, 0.003 * r))) * 4)
    if idx == 7:
        cavities = clip(2.1 * (n(50, 51, 0.006 * r) + 0.35 * speck + 0.23 * r - 1.14))
        h = h + 0.48 * n(22) + 0.43 * n(67) - 1.67 * cavities
        t = t - 0.399 * cavities + 0.124 * n(31) + 0.076 * speck - 0.122 * pits
    if idx == 8:
        t += 0.046 * r - 0.116 * veins + 0.06 * band - 0.137 * pits
        h += 0.295 * n(97) + 0.097 * speck
    if idx == 9:
        h += 1.15 * veins + 1.31 * band
        t += 0.169 * n(5, 38, 0.003 * r) - 0.433 * veins - 0.36 * band
    if idx == 10:
        t += 0.03 * n(11, 87, 0.006 * r)
        h *= 0.42
    if idx in (11, 13):
        # One annulus map per sawn face. Faces never cross its tile boundary.
        xx = x - 0.478
        yy = y - 0.534
        d = np.hypot(xx, yy)
        a = np.arctan2(yy, xx)
        w = np.sin(2 * np.pi * (d * 21 + 0.06 * r + 0.32 * np.sin(a * 3) * d))
        split = clip((np.cos(9 * a + 0.12 * r) - 0.991) * 118) * clip(3 * d - 0.51)
        t = (
            0.876
            + 0.026 * speck
            + 0.041 * r
            + 0.031 * dust
            - 0.171 * clip(2 * w - 0.77)
            - 0.416 * split
        )
        h = 0.104 * w - 0.417 * split + 0.062 * speck
        if idx == 13:
            t += 0.139 * w + 0.13 * dust
            h *= 2.0
    if idx == 14:
        t = 0.963 + 0.023 * r + 0.018 * speck + 0.008 * dust - 0.066 * pits
        base = [1, 0.999, 0.988]
        h = 0.048 * r + 0.024 * speck - 0.15 * pits
    if idx == 15:
        grain = n(6, 94, 0.019 * r) + 0.48 * n(8, 161, 0.016 * r)
        split = clip((abs(grain) - 1.24) * 2.8)
        h = 0.18 * r + 0.41 * grain - 0.59 * split + 0.136 * dust
        t = 0.765 + 0.074 * r + 0.14 * grain - 0.28 * split + 0.119 * dust
        base = [1, 0.982, 0.956]
    if idx == 16:
        X = x - 0.471
        Y = y - 0.517
        a = np.arctan2(Y, X)
        d = np.hypot(X, Y) * (1 + 0.036 * np.sin(6 * a) + 0.023 * np.sin(11 * a + 1.2))
        ring = np.sin(2 * np.pi * (15.5 * d + 0.09 * r))
        split = np.zeros_like(x)
        for j, angle in enumerate((0.42, 2.31, 3.62, 5.1, 5.8)):
            width = (0.013 + 0.029 * d) * (1 + 0.4 * np.cos(j * 3.8))
            u = np.sin(0.5 * (a + 0.04 * r - angle))
            split += clip(2.2 - abs(u) / width) * clip(15 * (d - (0.071 + j * 0.057)))
        t = (
            0.721
            + 0.131 * r
            + 0.106 * speck
            + 0.109 * dust
            - 0.314 * clip(ring * 2 - 0.45)
            - 0.681 * split
        )
        h = 0.156 * ring + 0.083 * speck - 0.94 * split
        base = [1, 0.979, 0.947]
    if idx == 17:
        pores = clip((0.24 - abs(n(103, 79, 0.001 * r))) * 4)
        h = 0.061 * r + 0.043 * dust + 0.08 * speck - 0.181 * pores
        t = (
            0.923
            + 0.048 * r
            + 0.031 * speck
            + 0.021 * dust
            - 0.061 * pores
            - 0.047 * pits
        )
        base = [1, 0.979, 0.938]
    if idx == 18:
        t = clip(0.674 + 0.33 * n(8, 4) + 0.224 * r + 0.119 * speck + 0.122 * dust)
        h = 0.07 * r + 0.06 * speck
        base = [1, 0.92, 0.89]
    rgb = 255 * t[..., None] * base
    a, b = [(np.roll(h, 1, i) - np.roll(h, -1, i)) * 0.42 * side / 448 for i in (1, 0)]
    norm = np.stack([a, b, np.ones_like(x)], -1)
    for suffix, arr in [
        ("base", rgb),
        ("normal", 127.5 + 127.5 * norm / np.linalg.norm(norm, axis=-1, keepdims=True)),
    ]:
        p = ROOT / "textures" / f"{lod}_{MAPS[idx]}_{suffix}.jpg"
        Image.fromarray(arr.clip(0, 255).astype("B")).save(p, quality=91, subsampling=0)


# Spectrum and field interpolation adapted from the previous material library.
def sat(v):
    return np.clip(v, 0, 1)


def ease(v):
    a = sat(v)
    return a * a * (3 - 2 * a)


class Cloud:
    def __init__(self, n, seed):
        self.rng = np.random.default_rng(seed)
        self.size = n
        self.shift = (0, 0)
        a = (np.arange(n, dtype="f") + 0.5) / n
        self.x, self.y = a[None], a[:, None]

    def noise(self, nx, ny=None):
        """Separable Hermite interpolation of random lattice values."""
        ny = ny or nx
        if nx == ny and nx <= 600:
            # Random Fourier modes with a radial power spectrum. An integer
            # number of wavelengths always fits, including diagonal directions.
            n = self.size
            fx = np.fft.rfftfreq(n).astype("f") * n
            fy = np.fft.fftfreq(n).astype("f") * n
            d = (fx[None, :] ** 2 + fy[:, None] ** 2) / (nx * nx)
            window = np.exp(-4.55 * d) * (1 - np.exp(-84 * d))
            z = self.rng.standard_normal(
                d.shape, dtype="f"
            ) + 1j * self.rng.standard_normal(d.shape, dtype="f")
            field = np.fft.irfft2(z * window, s=(n, n)).astype("f")
            field *= 0.729 / max(1e-10, float(field.std()))
            return np.roll(field, self.shift, (1, 0)) if any(self.shift) else field

        def axis(u, n):
            index = np.floor(u * n).astype("i")
            return index % n, (index + 1) % n, ease(u * n - index.astype("f"))

        u, v, du = axis(self.x[0], nx)
        j, k, dv = axis(self.y, ny)
        data = self.rng.standard_normal((ny, nx), dtype="f")
        # Choose the less expensive intermediate for long grain or threads.
        if nx < ny:
            rows = data[j[:, 0]] * (1 - dv) + data[k[:, 0]] * dv
            return rows[:, u] * (1 - du) + rows[:, v] * du
        cols = data[:, u] * (1 - du) + data[:, v] * du
        return cols[j[:, 0]] * (1 - dv) + cols[k[:, 0]] * dv


def stone(i, n=1024):
    b = Cloud(n, 425 + i * 313)
    x, y = b.x, b.y
    low, mid, fine = b.noise(7), b.noise(28), b.noise(97)
    grit = b.noise(419)
    rng = b.rng
    field = 0.81 * low + 0.484 * mid + 0.261 * fine + 0.138 * grit
    tone = np.array([0.908, 0.836, 0.944, 0.879, 0.917, 0.852, 0.954, 0.861])[i]
    q = tone + 0.038 * field + 0.007 * grit
    # Thin calcite seams share a grain direction. Warped strata split in places.
    angle = rng.uniform(0.21, 0.441)
    axis = (
        y
        + angle * (x - 0.5)
        + 0.029 * low
        + 0.009 * mid
        + 0.0036 * fine
        + 0.0013 * grit
    )
    veins = np.zeros_like(field)
    for j, c in enumerate(np.linspace(-0.09, 1.1, 19) + rng.uniform(-0.023, 0.023, 19)):
        key = j == 8 + i % 5
        w = 0.0041 if key else rng.uniform(0.00083, 0.00346)
        gate = (
            0.51
            + 0.26 * low
            + 0.18 * mid
            + 0.25 * np.cos(x * rng.uniform(3, 17) + j * 7.38)
            + 0.07 * grit
        ).clip(0.06, 1)
        if key:
            gate = 0.53 + 0.47 * gate
        d = (axis - c + 0.008 * np.sin(x * 7 + j * 3.72) + 0.0021 * mid * np.cos(j)) / w
        layer = (
            np.exp(-abs(d))
            + 0.096 * np.exp(-abs(d) * 0.21)
            + 0.298 * np.exp(-abs(d + 2.8 * low))
        )
        seams = gate * layer * (0.208 if key else rng.uniform(0.063, 0.143))
        veins = np.maximum(veins, seams)
    q -= veins
    rgb = np.stack([q + 0.018 + 0.002 * field, q + 0.008, q - 0.013 + 0.026 * veins], 2)
    h = 0.067 * mid + 0.019 * fine + 0.004 * grit - 0.34 * veins
    a, b = np.gradient(h)
    normal = np.stack([-b * 1.15, -a * 0.65, np.ones_like(h)], 2)
    normal = normal / np.linalg.norm(normal, axis=2, keepdims=True)
    for suffix, arr in [("base", rgb), ("normal", 0.5 + 0.5 * normal)]:
        p = ROOT / "textures" / f"near_vein{i}_{suffix}.jpg"
        Image.fromarray((255 * arr.clip(0, 1) + 0.5).astype("B")).save(
            p, quality=96, subsampling=0
        )
    return (tone, float(q.mean()), float(veins.max()))


if __name__ == "__main__":
    (ROOT / "textures").mkdir(exist_ok=True)
    for i in [0, 1, 2, 3, 4, 5, 6, 10, 11, 12, 14, 15, 16, 17, 18]:
        make(i, 512, "near")
    for i in range(8):
        print(i, stone(i), flush=True)
