"""Independent synthetic rooms, written as standard embedded binary glTF."""

import json, struct
from pathlib import Path
from math import pi, sin, cos
from primitives import Model, V, rz, X, Y, Z, unit
import numpy as np

CASES = "FLOAT SINK BODY_HIT CLOTH_HIT PROP_HIT BEND_BACK BEND_HIGH GRIP EXTRA_HAND EXTRA_FOOT SLIDE TOE BALANCE JUMP BONE HOLD SWAP CROP COVER POST ROLL NEAR FLAT BLACK WHITE SHADOW DOOR CHAIR CUP REPEAT".split()


class Room(Model):
    def __init__(self):
        super().__init__("room")
        self.info = {"nodes": {}, "markers": {}}

    def tag(self, name, role="decoration", **extra):
        self.node = name
        self.info["nodes"][name] = dict(role=role, **extra)

    def block(self, p, w, d, h, color, r=0):
        self.box(V(p) + Z * h * 0.5, [w, d, h], color, rz(r))

    def mark(self, key, p):
        self.info["markers"][key] = V(p).tolist()
        return key


def person(s, who, x, y, hue, hair, ratio, condition, rng, density):
    base = V([x, y, 0.0])

    def pt(u, v, w):
        return base + V([u, v, w]) * ratio

    def piece(key, role, **extra):
        s.tag(who + "-" + key, role, actor=who, **extra)

    face = rng.choice(["b6704a", "945137", "d79864"])
    for sign in (-1, 1):
        k = "L" if sign < 0 else "R"
        piece("leg" + k, "leg")
        s.rod(
            pt(0.116 * sign, 0, 0.103),
            pt(0.113 * sign, 0, 0.813),
            0.058 * ratio,
            "383439",
            12,
        )
        piece("foot" + k, "foot", support="floor")
        s.block(
            pt(0.118 * sign, -0.047, 0),
            0.137 * ratio,
            0.282 * ratio,
            0.099 * ratio,
            "412821",
        )
        s.mark(
            who + "-toe" + k,
            pt(
                0.118 * sign + (0.201 if condition == "TOE" and sign > 0 else 0),
                -0.179,
                0.044,
            ),
        )
        piece("arm" + k, "arm")
        a = pt(sign * 0.201, 0, 1.312)
        b = pt(sign * 0.286, -0.054, 1.091)
        p = pt(sign * 0.339, -0.226, 0.956)
        s.rod(a, b, 0.096 * ratio, hue, density, 0.074 * ratio)
        s.oval(a, V([0.098, 0.108, 0.091]) * ratio, hue, n=14, b=8)
        s.rod(b, p, 0.064 * ratio, face, 14, 0.044 * ratio)
        s.rod(b, 0.682 * b + 0.318 * p, 0.079 * ratio, hue, 13)
        piece("hand" + k, "hand")
        s.oval(p, [0.061, 0.055, 0.092], face, n=16, b=10)
        if sign < 0 or who != "A":
            for j in range(4):
                a = p + V([(j - 1.5) * 0.021, -0.025, -0.03])
                s.rod(a, a + V([0.002, -0.021, -0.09]), 0.012, face, 7)
    for kind in ("hand", "foot"):
        if condition == "EXTRA_" + kind.upper():
            piece("third-" + kind, kind, support="floor" if kind == "foot" else False)
            if kind == "foot":
                s.block(pt(0.323, -0.016, 0), 0.141, 0.27, 0.09, "4f3425")
            else:
                s.oval(pt(-0.432, -0.201, 1.03), [0.067, 0.055, 0.139], face, n=14, b=9)
    piece("tunic", "body")
    s.oval(
        pt(0, 0, 1.118),
        V([0.229, 0.146, 0.316]) * ratio,
        hue,
        n=density,
        b=18,
        power=0.774,
    )
    piece("hem", "body")
    s.spin(
        base,
        Z,
        [
            (a * ratio, b * ratio)
            for a, b in [
                (0.418, 0),
                (0.418, 0.191),
                (0.429, 0.218),
                (0.62, 0.198),
                (0.878, 0.169),
                (0.959, 0.178),
                (0.959, 0),
            ]
        ],
        hue,
        22,
    )
    piece("trim", "decoration", solid=False)
    for z, r in [(0.439, 0.222), (0.884, 0.186), (0.947, 0.181), (1.402, 0.11)]:
        s.ring(pt(0, 0, z), Z, r * ratio, 0.016 * ratio, "ca9f58", 25, 6)
    s.rod(pt(0, 0, 1.396), pt(0, 0, 1.55), 0.068 * ratio, face, 13)
    piece("head", "head")
    s.oval(pt(0, -0.01, 1.562), V([0.112, 0.116, 0.145]) * ratio, face, n=density, b=16)
    piece("hair", "decoration", solid=False)
    s.oval(pt(0, 0.024, 1.641), V([0.117, 0.119, 0.085]) * ratio, hair, n=18, b=12)
    for a in (-1, 1):
        s.oval(
            pt(a * 0.111, 0.012, 1.57), V([0.014, 0.043, 0.06]) * ratio, hair, n=9, b=5
        )
        s.oval(
            pt(a * 0.043, -0.122, 1.573),
            V([0.017, 0.009, 0.009]) * ratio,
            "312220",
            n=9,
            b=6,
        )
        s.rod(
            pt(a * 0.023, -0.131, 1.605), pt(a * 0.073, -0.111, 1.599), 0.007, hair, 6
        )
    s.oval(pt(0, -0.127, 1.538), V([0.016, 0.021, 0.024]) * ratio, face, n=10, b=6)
    s.rod(pt(-0.029, -0.115, 1.502), pt(0.029, -0.115, 1.502), 0.005, "642a21", 6)


def articulate(s, fail, rng):
    s.tag("grip", "prop", allow=["A-handR", "A-fingers"], support=False)
    s.rod([0.391, -0.304, 0.791], [0.391, -0.304, 1.159], 0.031, "a86c33", 22)
    s.tag("A-fingers", "hand", actor="A", object="A-handR")
    fingers = []
    tips = []
    for j in range(4):
        z = 0.917 + 0.024 * j
        a = V([0.314, -0.251, z])
        b = V([0.349, -0.318, z])
        c = V([0.391, -0.335, z])
        if fail == "GRIP":
            c = b + V([0.026, -0.059, 0.001])
        if j == 1 and fail in ("BEND_BACK", "BEND_HIGH"):
            c = (
                b
                + rz(np.radians(-57 if fail == "BEND_BACK" else 137))
                @ unit(b - a)
                * 0.049
            )
        line = [s.mark("f%d%d" % (j, i), p) for i, p in enumerate([a, b, c])]
        fingers.append([*line, [0, 0, 1]])
        tips.append(line[-1])
        s.line([a, b, c], 0.011, "c77b54", 8)
    s.tag("clasp", "cloth", actor="A")
    s.block(
        [0.061, -0.112 if fail == "CLOTH_HIT" else -0.171, 1.163],
        0.165,
        0.026,
        0.105,
        "e9bb72",
    )
    if fail == "BALANCE":
        for part in s.parts:
            if (
                part.node.startswith("A-")
                and "leg" not in part.node
                and "foot" not in part.node
            ):
                part.p[:, 0] += 0.482
    s.info["rigs"] = {
        "A": dict(
            fingers=fingers,
            grips=[dict(tips=tips, target="grip")],
            feet=[["A-footL", "A-toeL"], ["A-footR", "A-toeR"]],
            stance=["A-footL", "A-footR"],
            mass={"A-tunic": 0.61, "A-hem": 0.25, "A-head": 0.14},
            forward=[0, -1],
        )
    }


def records(s, fail, rng):
    # Sampled world-space landmarks can also come from motion capture.
    frames = []
    count = int(rng.integers(56, 67))
    for i in range(count):
        q = 0 if fail == "HOLD" else i / 24
        x = 0.017 * sin(q * 5)
        shift = 0.31 if fail == "JUMP" and i == 21 else 0
        z = 0.068 if fail == "BONE" and i > 25 else 0
        frames.append(
            {
                "root": [x + shift, 0, 0.914],
                "chest": [x + shift, 0, 1.318 + z],
                "A-footL": [
                    -0.118 + (0.067 if fail == "SLIDE" else 0.004) * i / count,
                    -0.047,
                    0.049,
                ],
            }
        )
    s.info.update(
        fps=24,
        frames=frames,
        bones=[["root", "chest"]],
        planted=[["A-footL", 0, count - 1]],
        identities={
            "A-head": [
                "blue" if fail == "SWAP" and i >= 24 else "ochre" for i in range(count)
            ]
        },
    )


def room(seed, fault=None, million=False):
    rng = np.random.default_rng(seed)
    s = Room()
    s.info["camera"] = dict(
        eye=[rng.uniform(-0.16, 0.16), -5.12, 1.32],
        target=[0, 0, 1.043],
        vfov=31.7,
        width=960,
        height=540,
        roll=float(rng.uniform(-1.5, 1.5)),
    )
    cam = s.info["camera"]
    cam["eye"][1] = float(rng.uniform(-5.62, -4.72))
    cam["eye"][2] = float(rng.uniform(1.241, 1.484))
    cam["vfov"] = float(rng.uniform(30.5, 33.1))
    s.info.update(
        main="A",
        light=dict(
            to_light=[-0.67, -0.616, 1.0],
            ambient=float(rng.uniform(0.323, 0.411)),
            direct=float(rng.uniform(0.68, 0.856)),
        ),
    )
    s.tag("floor", "floor")
    s.block([0, 0.01, -0.189], 14, 10, 0.189, "ae8b60")
    s.tag("paving")
    for a in range(-4, 5):
        for j in range(-4, 3):
            s.block(
                [a * 0.89 + 0.208 * (j % 2), j * 0.76, -0.021],
                0.884,
                0.752,
                0.022,
                rng.choice(["aa835b", "b98e64", "b9946a"]),
            )
    s.tag("wall", "wall")
    s.block([0, 2.63, 0], 17, 0.283, 5, "d8bd93")
    s.tag("framing")
    for j in range(10):
        s.block(
            [-3.312 + 0.731 * j, 2.371, 0.242],
            0.713,
            0.098,
            0.465,
            rng.choice(["b49772", "b58858", "c99969"]),
        )
    for x in (-3.64, -2.024, 2.627, 3.72):
        s.block([x, 2.177, 0], 0.286, 0.287, 4.45, "623d27")
    for z in (0.06, 0.914, 2.713, 3.03):
        s.block([0, 2.228, z], 12, 0.211, 0.118, "8f5734")
    for j in range(7):
        x = (j - 3) * 1.11
        s.block([x, 2.398, 1.683], 0.692, 0.113, 0.858, "578588")
        for k in (-1, 0, 1):
            s.block([x + k * 0.351, 2.312, 1.634], 0.057, 0.135, 0.911, "623d25")
        s.block([x, 2.293, 1.595], 0.903, 0.284, 0.081, "8a633d")
    # Four backdrops, independent of the injected problem.
    if seed % 4 == 1:
        s.tag("masonry")
        for j in range(11):
            for k in range(12):
                s.block(
                    [-0.36 * (j % 2) + (k - 5.5) * 0.69, 2.208, 0.267 * j],
                    0.678,
                    0.131,
                    0.251,
                    ("c5a077", "bb9368", "d9b688", "c89567")[(j * 13 + k**2) % 4],
                )
    if seed % 4 == 2:
        s.tag("alcoves")
        for j in (-1, 0, 1):
            x = 1.567 * j
            s.block([x, 2.167, 0.32], 1.098, 0.134, 1.911, "663a2d")
            for k in range(4):
                s.block([x, 2.097, 0.53 + k * 0.401], 1.118, 0.094, 0.055, "d49752")
                for i in range(5):
                    s.block(
                        [x + (i - 2) * 0.166, 2.062, 0.591 + k * 0.401],
                        0.134,
                        0.094,
                        0.291 - 0.035 * (i % 2),
                        ("a46945", "335460", "b95d33", "6f7539")[(k + 2 * i) % 4],
                    )
    if seed % 4 == 3:
        s.tag("curtains")
        for sign in (-1, 1):
            u, v = np.meshgrid(np.linspace(0, 1, 47), np.linspace(0, 1, 9))
            s.panel(
                np.stack(
                    [
                        sign * (1.123 + u * 1.88 + 0.115 * v),
                        2.142 + 0.071 * np.sin(31 * u),
                        0.056 + 2.53 * v,
                    ],
                    2,
                ),
                "844439",
            )
    s.tag("door", "door", solid=False)
    s.block(
        [2.091, 1.911, 0], 0.924, 0.176, 1.213 if fault == "DOOR" else 1.947, "794928"
    )
    s.tag("stool", "chair", support="floor")
    seat = 0.768 if fault == "CHAIR" else rng.uniform(0.409, 0.513)
    s.block([1.126, -0.352, seat - 0.068], 0.429, 0.451, 0.068, "96522f")
    for a in [-1, 1]:
        for b in [-1, 1]:
            s.block(
                [1.126 + 0.161 * a, -0.352 + 0.166 * b, 0],
                0.068,
                0.075,
                seat - 0.068,
                "6a3a24",
            )
    s.tag("table", "table")
    s.block([-1.129, -0.676, 0.608], 1.064, 0.601, 0.091, "885537")
    s.tag("supports")
    for a in (-1, 1):
        for b in (-1, 1):
            s.block(
                [-1.129 + a * 0.433, -0.676 + b * 0.194, 0],
                0.102,
                0.106,
                0.614,
                "503120",
            )
    z = 0.699 + rng.uniform(-0.00494, 0.00494)
    if fault in ("FLOAT", "SINK"):
        z = 0.699 + (1 if fault == "FLOAT" else -1) * rng.uniform(0.021, 0.083)
    s.tag("goblet", "cup", support="table")
    h = 0.376 if fault == "CUP" else rng.uniform(0.128, 0.184)
    s.spin(
        [-0.88, -0.727, z],
        Z,
        [
            (w * h, r)
            for w, r in [(0, 0), (0, 0.073), (0.518, 0.084), (1, 0.091), (1, 0)]
        ],
        "286878",
        18,
    )
    s.tag("jug", "object", support="table")
    s.post_x = -0.977 if fault == "PROP_HIT" else rng.uniform(-1.426, -1.267)
    s.spin(
        [s.post_x, -0.687, 0.699],
        Z,
        [
            (0, 0),
            (0, 0.069),
            (0.131, 0.136),
            (0.21, 0.133),
            (0.284, 0.063),
            (0.319, 0.054),
            (0.331, 0),
        ],
        "b75125",
        18,
    )
    s.tag("pillar", "pillar", support="floor")
    s.block(
        [0.009 if fault == "POST" else rng.uniform(0.817, 0.941), 1.158, 0],
        0.251,
        0.332,
        3.018,
        "b0764c",
    )
    s.tag("stand", "object", support="floor")
    s.block(
        [-0.197 if fault == "BODY_HIT" else -0.549, -0.097, 0],
        0.118,
        0.166,
        1.253,
        "824329",
    )
    # A deliberately invisible intersecting pair behind the opaque wall
    # exercises the exclusion of hidden geometry even in clean trials.
    for j in range(2):
        s.tag("store-" + str(j), "prop", support=False)
        s.block([0.124 * j, 3.308, 0.141], 0.397, 0.414, 0.861, "f2c798")
    if fault == "COVER":
        s.tag("screen", "backdrop")
        s.block([0, -0.957, 0.155], 0.821, 0.107, 1.437, "9a6632")
    for j in range(6):
        s.tag("finial-%s" % j, "decoration", family="lozenge")
        s.block(
            [(j - 2.5) * 0.693, 2.019, 2.213],
            0.233,
            0.211,
            0.194,
            "d99f44",
            0 if fault == "REPEAT" else j * 0.418,
        )
    for k, (x, y, m, h) in enumerate(
        [
            (0, 0, "25445b", "331c17"),
            (-1.612, 0.603, "943f25", "372b22"),
            (1.619, 0.66, "26635b", "5b382a"),
        ]
    ):
        person(
            s,
            "ABC"[k],
            x if k == 0 else x + rng.uniform(-0.076, 0.218),
            y if k == 0 else y + rng.uniform(-0.13, 0.58),
            ("25445b", "483545", "633023", "19534c")[seed % 4] if k == 0 else m,
            h,
            1.0 if k == 0 else rng.uniform(0.921, 1.156),
            fault if not k else None,
            rng,
            24,
        )
    articulate(s, fault, rng)
    records(s, fault, rng)
    s.mark("origin", [0.117, -0.048, 0.0])
    tip = V([0.117, -0.048, 0.0]) + V(
        [-0.311, 0.644, 0.0] if fault == "SHADOW" else [0.516, 0.474, 0.0]
    )
    s.mark("end", tip)
    s.info["shadows"] = [["origin", "end"]]
    s.tag("shadowA", "shadow")
    org = V([0.117, -0.048, 0.002])
    end = tip + Z * 0.002
    s.quad(org - X * 0.064, org + X * 0.064, end + X * 0.106, end - X * 0.116, "765237")
    cam = s.info["camera"]
    if fault == "ROLL":
        cam["roll"] = rng.choice([-1.0, 1.0]) * 9.8
    if fault == "CROP":
        cam["target"][2] = 0.021
    if fault == "NEAR":
        cam.update(eye=[0, -0.88, 1.172], target=[0, 0, 1.12], vfov=114.0)
    if fault in ("WHITE", "BLACK"):
        s.info["light"]["exposure"] = 87 if fault == "WHITE" else 0.0023
    if seed % 3 == 1:
        s.tag("A-cap", "decoration", actor="A", solid=False)
        s.oval([0, 0.018, 1.684], [0.137, 0.147, 0.081], "ca8d38", n=17, b=7)
        s.ring([0, 0.016, 1.666], Z, 0.137, 0.019, "935924", 20, 6)
    if fault == "FLAT":
        s.info["light"].update(direct=0, ambient=0.62)
        for p in s.parts:
            p.mat = "b1967d"
    if million:
        # Resolve the plaster grain on the visible rear wall as real triangles.
        s.tag("relief")
        a, b = np.meshgrid(np.linspace(-4.75, 4.75, 1001), np.linspace(0, 3.92, 501))
        s.panel(
            np.stack((a, 2.455 + 0.006 * np.sin(a * 234) * np.cos(b * 114), b), -1),
            "ceb387",
        )
    return s


def save_glb(s, path):
    doc = dict(
        asset=dict(version="2.0", generator="Procedural workshop"),
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        materials=[],
        bufferViews=[],
        accessors=[],
        extras={"inspection": s.info},
    )
    data = bytearray()

    def add(x, kind):
        while len(data) % 4:
            data.append(0)
        a = np.ascontiguousarray(x, dtype="<f4" if kind == "VEC3" else "<u4")
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes)
        )
        data.extend(a.tobytes())
        spec = dict(
            bufferView=view,
            count=len(a),
            type=kind,
            componentType=5126 if kind == "VEC3" else 5125,
        )
        if kind == "VEC3":
            spec.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        doc["accessors"].append(spec)
        return len(doc["accessors"]) - 1

    mats = {}
    by = {}
    for p in s.parts:
        by.setdefault(p.node, {}).setdefault(p.mat, []).append(p)
    for name, colours in by.items():
        chunks = []
        for c, parts in colours.items():
            if c not in mats:
                mats[c] = len(mats)
                rgb = V(list(bytes.fromhex(c))) / 255.0
                doc["materials"].append(
                    dict(
                        pbrMetallicRoughness=dict(
                            baseColorFactor=[*(rgb**2).tolist(), 1],
                            metallicFactor=0,
                            roughnessFactor=0.85,
                        )
                    )
                )
            p = np.vstack([a.p for a in parts])
            indices = []
            base = 0
            for q in parts:
                indices.append(q.f + base)
                base += len(q.p)
            f = np.vstack(indices)
            a, b, d = p[f].transpose(1, 0, 2)
            f = f[np.linalg.norm(np.cross(b - a, d - a), axis=1) > 1.0e-11]
            used, ij = np.unique(f, return_inverse=True)
            xyz = p[used][:, [0, 2, 1]] * [1, 1, -1]
            chunks.append(
                dict(
                    attributes={"POSITION": add(xyz, "VEC3")},
                    indices=add(ij.ravel(), "SCALAR"),
                    material=mats[c],
                )
            )
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=name, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=name, primitives=chunks))
    doc["buffers"] = [dict(byteLength=len(data))]
    h = json.dumps(doc, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 4)
    Path(path).write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(h) + len(data), len(h), 0x4E4F534A)
        + h
        + struct.pack("<II", len(data), 0x004E4942)
        + data
    )
    return sum(
        doc["accessors"][p["indices"]]["count"] // 3
        for m in doc["meshes"]
        for p in m["primitives"]
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--inject", choices=CASES)
    p.add_argument("--seed", type=int, default=509)
    p.add_argument("--million", action="store_true")
    o = p.parse_args()
    if o.output.exists():
        p.error("choose a new filename")
    print(save_glb(room(o.seed, o.inject, o.million), o.output), "triangles")
