"""Fixed-camera scene, prepainted sky layers, CPU playback and image output."""

import argparse, ctypes as ct, json, time
from scipy.ndimage import map_coordinates
from PIL import Image
from track import *

TAGS = {
    "Hill": 2,
    "Blade": 3,
    "Grove": 4,
    "Bark": 5,
    "Foliage": 6,
    "Sea": 7,
    "City": 8,
    "Mountain": 9,
    "Floret": 10,
}
W, H = 896, 640


def unit(v):
    return v / np.maximum(1.0e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def basis(d):
    u = unit(np.cross(d, [0, 0, 1]))
    return u, np.cross(u, d)


def frame(camera):
    eye, aim, angle = camera
    d = unit(np.subtract(aim, eye))
    r, v = basis(d)
    scale = 2 * np.tan(np.deg2rad(angle * 0.5))
    return np.float32([eye, d, r * scale, v * scale])


def aperture(rel, source):
    u, v = basis(source)
    return np.hypot(rel @ u, 1.75 * (rel @ v))


def clouds(camera, source, w, h):
    # Paint the two cloud banks, silver lining and clear moon plate only once.
    rng = np.random.default_rng(7123)
    y, x = np.indices((h, w), dtype="f")
    eye, d, u, v = camera
    view = unit(
        d
        + ((x - w / 2 + 0.5) / w)[:, :, None] * u
        + ((h / 2 - y - 0.5) / w)[:, :, None] * v
    )
    a, b = basis(source)
    proj = view * (DIST / np.maximum(0.17, view @ source))[:, :, None]
    i, j = (proj @ a) / DIST, (proj @ b) / DIST
    bank = aperture(proj, source)
    noise = rng.standard_normal((967, 967)).astype("f")

    def field(p, q, n):
        return map_coordinates(
            noise,
            [q * n + rng.uniform(150, 682), p * n + rng.uniform(102, 711)],
            order=3,
            mode="grid-wrap",
            prefilter=True,
        )

    X = i + 0.043 * field(i, j, 6)
    Z = j + 0.025 * field(i, j, 5)
    f = np.zeros_like(i)
    for level in range(8):
        f += 0.56**level * field(X, Z * 1.67, 4 * (2**level))
    detail = field(i, j, 159)
    alpha = sat(0.617 + 0.28 * f + 0.046 * detail)
    radius = np.maximum(0, bank + (61 * f + 3 * detail) * sat(bank / 135.0))
    q = np.hypot(i, j)
    v = np.clip(view[:, :, 2], 0.0, 1.0)
    base = np.stack([0.047 - 0.042 * v, 0.102 - 0.116 * v, 0.224 - 0.214 * v], 2)
    halo = 0.27 * np.exp(-q * 9) + 0.509 * np.exp(-q * 28) + 0.86 * np.exp(-q * 68)
    moon = sat((0.0114 - q) * 800)
    circle = np.clip((0.011 - q) * 395, 0, 1)
    spot = 0.13 * field(i, j, 99) + 0.074 * field(i, j, 229)
    stars = (
        (rng.random(q.shape) > 0.99931) * rng.uniform(0.06, 0.51, q.shape) * sat(v * 8)
    )
    cold = base + (stars + halo)[:, :, None] * [0.66, 0.84, 1.22]
    disk = np.maximum(0.71, 2.9 + spot * 3 + circle)
    cold = mix(cold, disk[:, :, None] * [1.04, 1, 0.937], moon[:, :, None])
    # The cloud silhouette uses the very same projected plane as the direct light.
    mottled = np.clip(
        0.288 + 0.21 * field(X, Z * 1.91, 11) + 0.173 * f + 0.019 * detail, 0.0, 1.0
    )
    amount = 0.165 + 0.835 * mottled
    cloudy = (
        base * 0.051
        + amount[:, :, None] * [0.042, 0.067, 0.112]
        + np.exp(-q * 7)[:, :, None] * [0.023, 0.039, 0.079]
    )
    rim = (0.376 + 0.48 * alpha + 0.209 * mottled) * np.exp(-q * 4.71)
    rim = rim[:, :, None] * [0.183, 0.286, 0.414]
    return np.ascontiguousarray(np.dstack([cloudy, cold, rim, radius]), dtype="f")


def ptr(v):
    return ct.c_void_p(v.ctypes.data)


def display(pix):
    c = np.clip(pix, 0.0, 20.0)
    return np.uint8(np.clip(((c / (1.0 + c)) ** (1 / 2.2)) * 255 + 0.5, 0, 255))


class View:
    def __init__(self, name, w=W, h=H, spp=4, ao=7, taps=5):
        self.name = name
        self.w, self.h = w, h
        self.lib = lib = ct.CDLL(str(WORK / "render.so"))
        for key in ["prepare", "view", "reset_textures", "texture", "set_plates"]:
            getattr(lib, key).restype = None
        room, camera = TRACKS[name]
        self.camera = frame(camera)
        with np.load(WORK / (room + ".npz")) as m:
            self.v, self.f = m["v"], m["f"]
            mats = json.loads(m["mats"].item())
        self.images = {}
        lib.reset_textures()

        def add(file):
            if file not in self.images:
                rgb = np.asarray(Image.open(ROOT / "maps" / file).convert("RGB"))
                self.images[file] = rgb
                assert rgb.shape[0] == rgb.shape[1]
                lib.texture(len(rgb), ptr(rgb))
            return list(self.images).index(file)

        used = set(np.unique(self.f[:, 3]))
        info = []
        for key, (texture, size, rough, metal) in mats.items():
            if len(info) not in used:
                texture = None
            index = (
                [add(texture + "_" + suffix + ".jpg") for suffix in ["color", "normal"]]
                if texture
                else [-1, -1]
            )
            info.append((*index, TAGS.get(key, 1), rough, metal))
        if name == "moon":
            lib.gap_index.restype = None
            lib.gap_index(add("old_gap.png"))
        self.props = np.array(info, dtype="i,i,i,f,f")
        self.xyz = np.zeros((h, w, 3), "f")
        self.tags = np.zeros((h, w), "i")
        self.metrics = np.zeros((h, w, 2), "f")
        self.rgb = np.empty_like(self.xyz)
        self.mask = np.zeros((h, w), "f")
        buf = params(name, 0)
        start = time.perf_counter()
        lib.prepare(
            w,
            h,
            list(TRACKS).index(name),
            ptr(self.camera),
            len(self.v),
            ptr(self.v),
            len(self.f),
            ptr(self.f),
            ptr(self.props),
            ptr(buf),
            spp,
            ao,
            taps,
            ct.c_float(DIST),
            ct.c_float(PITCH),
            ptr(self.xyz),
            ptr(self.tags),
            ptr(self.metrics),
        )
        self.cloud_time = 0.0
        if name == "moon":
            ts = time.perf_counter()
            self.sky = clouds(self.camera, buf[:3], w, h)
            lib.set_plates(ptr(self.sky))
            self.cloud_time = time.perf_counter() - ts
        self.startup = time.perf_counter() - start
        self.lut = np.uint8(
            np.clip(
                ((np.arange(65536) / 6000.0) / (1 + np.arange(65536) / 6000.0))
                ** (1 / 2.2)
                * 255
                + 0.5,
                0,
                255,
            )
        )

    def light(self, buf):
        assert buf.shape == (23,) and buf.dtype == np.float32
        self.lib.view(ptr(buf), ptr(self.rgb), ptr(self.mask))
        return self.lut[np.clip(self.rgb * 6000, 0, 65535).astype("i")]

    def render(self, i, before=False):
        return self.light(params(self.name, i, before))

    def locate(self, point):
        eye, d, u, v = self.camera
        ray = np.subtract(point, eye)
        return self.w * (
            np.array([ray @ u / (u @ u), -ray @ v / (v @ v)]) / (ray @ d)
        ) + [self.w / 2, self.h / 2]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="*")
    p.add_argument("--width", type=int, default=672)
    p.add_argument("--spp", type=int, default=2)
    p.add_argument("--indices", nargs="+", type=int, default=[0, 12, 24, 36, 48, 59])
    p.add_argument("--both", action="store_true")
    a = p.parse_args()
    for n in a.names or TRACKS:
        view = View(n, a.width, a.width * 5 // 7, spp=a.spp, ao=5, taps=4)
        print(
            n,
            "setup",
            view.startup,
            "sky",
            view.cloud_time,
            np.bincount(view.tags.ravel()),
        )
        for k in range(2 if a.both else 1):
            for i in a.indices:
                t = time.perf_counter()
                rgb = view.render(i, k)
                print(
                    n,
                    k,
                    i,
                    "ms",
                    round((time.perf_counter() - t) * 1000, 2),
                    "mean",
                    rgb.mean((0, 1)).round(2),
                    flush=True,
                )
                Image.fromarray(rgb).save(
                    ROOT / "out" / f"{n}{'b' if k else ''}{i}.jpg",
                    quality=96,
                    subsampling=0,
                )
