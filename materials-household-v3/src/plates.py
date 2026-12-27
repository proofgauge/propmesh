"""Proof views. Near crops, the same item in a courtyard and a lamplit interior."""

from studio import *
import argparse
import subprocess
import time

# key, target, camera, horizontal film width at target and representative length
# The camera distance for the stone panels is the horizontal stand-off.
DETAIL = {
    "01": ("bookmatch", [0, 0, 1.07], [0.06, -3, 1.21], 2.192, 1.61),
    "02": ("burning", [0.006, -0.002, 0.016], [0.18, -0.174, 0.119], 0.141, 0.122),
    "03": ("pile", [0.036, 0.005, 0.012], [0.135, -0.219, 0.182], 0.215, 0.183),
    "04": ("sandals", [0.052, -0.053, 0.022], [0.219, -0.393, 0.145], 0.276, 0.257),
    "05": ("tools", [0.321, 0.0, 0.015], [0.528, -0.889, 0.747], 1.063, 0.731),
    "06": ("stand", [-0.102, 0, 1.19], [0.551, -1.87, 1.54], 1.042, 1.216),
    "07": ("lining", [0, 0, 1.14], [0, -3, 1.53], 4.31, 2.57),
    "08": ("lining", [0, 0, 0.939], [0, -8, 1.53], 9.08, 4.27),
    "09": ("lining", [0, 0, 0.219], [0, -20, 1.53], 20.521, 6.34),
    "10": ("cold", [0, 0, 0.014], [0.278, -0.174, 0.178], 0.226, 0.14),
    "11": ("silver", [0, 0, 0.0015], [-0.01346, -0.04697, 0.06833], 0.047, 0.033),
    "12": ("scatter", [-0.006, -0.006, 0.057], [0.151, -0.516, 0.538], 0.559, 0.318),
    "13": ("stand", [0, 0, 0.225], [0.633, -1.773, 0.783], 0.954, 0.805),
    "14": ("whip", [-0.056, 0, 0.009], [0.015, -0.224, 0.152], 0.179, 0.174),
    "15": ("staff", [0.616, 0.015, 0.017], [0.781, -0.381, 0.732], 0.481, 0.476),
}
SETS = {
    "1": ("lining", [0, 0, 1.031], [0.7, -6.43, 1.534], 7.926, 1.606),
    "2": ("hearth", [0.012, 0.049, 0.235], [0.611, -1.58, 1.13], 1.509, 0.937),
    "3": ("scatter", [-0.012, 0, 0.043], [0.14, -0.649, 0.431], 0.541, 0.437),
    "4": ("sandals", [0, 0, 0.031], [0.347, -0.553, 0.584], 0.53, 0.397),
    "5": ("tools", [0.006, 0, 0.032], [-0.147, -1.231, 1.754], 1.814, 1.18),
    "6": ("stand", [0, 0, 0.78], [1.431, -4.257, 1.467], 3.124, 1.879),
}
MOVES = {
    "1": ("lining", [0, 0, 1.209], [0, -5.692, 1.476], 6.187, 2.728),
    "2": DETAIL["02"],
    "3": DETAIL["03"],
    "4": ("sandals", [0, 0, 0.028], [0.332, -0.49, 0.418], 0.398, 0.334),
    "5": DETAIL["05"],
    "6": DETAIL["06"],
}


def objects(kind):
    if kind == "hearth":
        place("brazier", [-0.223, -0.066, 0])
        place("basket", [0.247, 0.244, 0], 0.326)
    elif kind == "tools":
        place("staff", [0, 0.102, 0])
        place("whip", [0.263, -0.141, 0], 0.071)
    else:
        place(kind)


def setpiece(s):
    for (name, k), chunks in s.groups.items():
        if k != 14:
            for typ in ("base", "normal"):
                a = MAPS[TEX[k]] + "_" + typ
                register(a, (ROOT / "textures" / ("near_" + a + ".jpg")).read_bytes())
        data, f = join(chunks)
        v = np.ones((len(data), 15), "f")
        v[:, :11] = data
        v[:, :3] *= 0.001
        n = v[:, 3:6]
        v[:, 11:14] = unit(np.cross(np.where((abs(n[:, 2]) > 0.97)[:, None], Y, Z), n))
        send(k, v, f)


def lamp(s, p, scale):
    x, y, z = V(p) * 1000
    s.pot(
        V(
            [
                (0, 0),
                (26, 0),
                (43, 14),
                (47, 20),
                (43, 24),
                (19, 29),
                (14, 33),
                (11, 32),
                (8, 25),
                (0, 23),
            ]
        )
        * scale,
        clay,
        CLAY,
        n=51,
        o=[x, y, z],
        xy=(1.26, 0.891),
        wear=0.27,
    )
    o = V([x, y, z]) + Z * scale * 22
    s.cord([o, o + Z * scale * 15], 2.7 * scale, walnut, LINEN, 9)
    a, h = np.meshgrid(lin(0, 2 * pi, 17), lin(0, 1, 13))
    r = scale * (0.16 + 5.84 * sin(pi * h) ** 0.815 * (1.38 - 0.94 * h))
    s.grid(
        14,
        xyz(r * cos(a) + scale * 5.7 * h * h, r * sin(a), scale * (37 + 34 * h))
        + [x, y, z],
        a,
        h,
        sand,
    )
    s.groups[s.name, 14][-1][0][:, 7] = h.ravel()
    return V(p) + Z * 0.054 * scale


def setting(i, night):
    s = Shape(0, seed=73)

    def block(p, d, c, k=ROCK, b=0.033):
        s.box(p, d, c, k, b, n=6)

    if i != "1":
        for row in range(-4, 6):
            for col0 in range(-6, 7):
                x = col0 * 680 + (row % 2) * 316
                y = row * 417 + 22
                block(
                    [x, y, -53],
                    [678, 415, 106],
                    stone * s.r.uniform(0.62, 0.975),
                    b=0.012,
                )
        block([0, 0, -51], [7050, 4700, 82], stone * 0.326)
        # Dressed blocks and a threshold opening onto the court.
        for row in range(13):
            for ix in range(-6, 7):
                x = ix * 538 + (row % 2) * 191
                if not night and -1720 < x < -790 and row < 9:
                    continue
                block(
                    [x, 1760 + s.r.uniform(-9, 9), 121 + row * 245],
                    [535, 330, 243],
                    stone * s.r.uniform(0.48, 1.06),
                )
        if not night:
            for ix in range(7):
                for iz in range(8):
                    block(
                        [-3585 + 558 * ix, 3814, 148 + 301 * iz],
                        [553, 380, 296],
                        stone * s.r.uniform(0.46, 0.972),
                    )
            block([-1483, 2686, -115], [4590, 3038, 212], stone)
            for ix in range(5):
                block(
                    [-1942 + 317 * ix, 1497, 860],
                    [314, 127, 1721],
                    wood * s.r.uniform(0.46, 0.682),
                    WOOD,
                )
            for z in (78, 1364):
                block([-1306, 1417, z], [1596, 63, 96], walnut, WOOD)
        for x in (-1390, 1390):
            s.pot(
                [
                    (0, 0),
                    (260, 0),
                    (260, 52),
                    (221, 61),
                    (216, 91),
                    (244, 116),
                    (187, 153),
                    (174, 186),
                    (148, 2544),
                    (232, 2588),
                    (252, 2640),
                    (0, 2640),
                ],
                stone * 1.35,
                ROCK,
                n=59,
                o=[x, 832, 0],
                wear=0.13,
            )
        if night:
            for i0 in (-1, 1):
                block([2361 * i0, -263, 1450], [247, 4166, 2902], stone * 0.641)
            for z in (531, 1106, 1751):
                block([319, 1381, z], [1614, 431, 77], wood, WOOD)
            block([0, 0, 3023], [5550, 6000, 112], wood, WOOD)
        else:
            for a in range(7):
                block([-755 + a * 283, 712, 2371], [68, 1101, 79], wood, WOOD)
        if i in ("2", "3", "4", "5"):
            step = [875, 528, 334, 331, 517][int(i) - 1]
            block([0, step + 181, 46], [2144, 341, 92], stone * 0.621)
            block([0, step + 434, 106], [2219, 221, 214], stone * 0.884)
            if i in ("3", "4"):
                for j in range(48):
                    tone = (rust if j in (2, 5, 7, 31, 32, 33, 34) else fiber) * 0.776
                    x, y = (-334 + j * 14, 228)
                    block([x, y, 3], [14, 134, 5], tone, REED, 0.12)
                    s.cord(
                        [
                            [x, 164, 2],
                            [x - 1, 153, 2],
                            [x + s.r.uniform(-6, 6), s.r.uniform(137, 151), 1.63],
                        ],
                        1.24,
                        oak,
                        LINEN,
                        7,
                    )
    else:
        for x in (-3266, 3266):
            s.pot(
                [
                    (0, 0),
                    (324, 0),
                    (323, 77),
                    (278, 88),
                    (271, 133),
                    (291, 148),
                    (291, 187),
                    (215, 215),
                    (189, 3551),
                    (249, 3587),
                    (316, 3671),
                    (321, 4011),
                    (0, 4011),
                ],
                stone,
                ROCK,
                n=56,
                o=[x, -782, 0],
                wear=0.012,
            )
        if night:
            block([0, -4000, 4112], [19500, 14100, 136], wood, WOOD)
    lamps = []
    if night:
        x, y, h, w = {
            "1": (-1.916, -1.02, 1.12, 1.56),
            "2": (-0.557, -0.077, 0, 1.238),
            "3": (-0.211, 0.088, 0, 0.849),
            "4": (-0.201, 0.104, 0, 0.87),
            "5": (-0.546, -0.291, 0, 1.331),
            "6": (-0.846, -0.24, 0.764, 1.245),
        }[i]

        def ledge(x, y, h, w):
            if h:
                s.pot(
                    [
                        (0, 0),
                        (137, 0),
                        (137, 44),
                        (87, 81),
                        (54, h * 1000 - 65),
                        (128, h * 1000 - 61),
                        (134, h * 1000),
                        (0, h * 1000),
                    ],
                    wood,
                    WOOD,
                    n=51,
                    o=[x * 1000, y * 1000, 0],
                    wear=0.122,
                )
            lamps.append(lamp(s, [x, y, h], w))

        ledge(x, y, h, w)
        # Second source at the near side, outside the field of view.
        lamps.append(V([(1.24 if i == "6" else 0.519), -0.61, 0.89]) * SETS[i][4])
        if i == "1":
            ledge(2.12, -1.129, 1.67, 1.66)
    setpiece(s)
    return lamps


def prepare(key):
    reset()
    if key.startswith(("d", "l")):
        kind, look, eye, width, span = SETS[key[1]]
        night = key[0] == "l"
        mode = 2 if night else 1
        lamps = setting(key[1], night)
        exposure = (0.416 if key == "l1" else 0.738) if night else 0.603
    else:
        kind, look, eye, width, span = (
            MOVES[key[-1]] if key.startswith("v") else DETAIL[key]
        )
        mode = int(kind == "lining")
        lamps = []
        exposure = 0.601 if mode else (0.527 if key == "11" else 0.712)
    objects(kind)
    return V(eye), V(look), width, span, mode, lamps, exposure


def photo(config, w, h, aa, ao, turn=0.0):
    eye, look, width, span, mode, lamps, exp = config
    d = np.linalg.norm(eye - look)
    fov = np.rad2deg(2 * np.arctan(width / (2 * d)))
    return shoot(
        look + (eye - look) @ rot(turn), look, fov, span, w, h, mode, lamps, aa, ao, exp
    )


def still(key, w, aa, ao, out):
    start = time.monotonic()
    cfg = prepare(key)
    a = photo(cfg, w, w * 5 // 8, aa, ao)
    Image.fromarray(a).save(
        out / (key + ".jpg"), quality=94, subsampling=0, optimize=True
    )
    print(key, round(time.monotonic() - start, 2), flush=True)


def film(key, w, out, aa=5, ao=2):
    cfg = prepare("v" + key)
    h = w * 5 // 8
    start = time.monotonic()
    target = out / ("v" + key + ".mp4")
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            "24",
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            target,
        ],
        stdin=subprocess.PIPE,
    )
    from stability import score

    frames = []
    for j in range(120):
        im = photo(
            cfg,
            w,
            h,
            aa,
            -ao,
            (0.046 if key == "1" else 0.115) * np.sin(2 * pi * j / 120),
        )
        frames.append((im @ [0.2126, 0.7152, 0.0722] + 0.5).astype("B"))
        ff.stdin.write(im.tobytes())
        if j % 24 == 0:
            print("v" + key, j, round(time.monotonic() - start, 2), flush=True)
    ff.stdin.close()
    assert not ff.wait()
    score(np.stack(frames), key, out)
    print(key, target.stat().st_size, "bytes", time.monotonic() - start, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--aa", type=int, default=6)
    ap.add_argument("--ao", type=int, default=6)
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    for key in args.keys or [
        *DETAIL,
        *["d" + i for i in SETS],
        *["l" + i for i in SETS],
    ]:
        if key[0] == "v":
            film(key[-1], args.width, out, args.aa, args.ao)
        else:
            still(key, args.width, args.aa, args.ao, out)
