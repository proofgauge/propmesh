"""Build a small calibration set, plus a two-bone motion test for a posed GLB."""

import json
import struct
from pathlib import Path

import numpy as np


class GLB:
    def __init__(self, source=None):
        if source:
            data = Path(source).read_bytes()
            length = struct.unpack_from("<I", data, 12)[0]
            self.d = json.loads(data[20 : 20 + length])
            self.blob = bytearray(data[28 + length :])
        else:
            self.d = dict(
                asset=dict(version="2.0"),
                scenes=[dict(nodes=[])],
                scene=0,
                nodes=[],
                meshes=[],
                materials=[],
                buffers=[{}],
                bufferViews=[],
                accessors=[],
            )
            self.blob = bytearray()

    def array(self, a, kind="f", limits=False):
        a = np.array(a, dtype=kind).reshape(len(a), -1)
        d = self.d
        n = len(d["bufferViews"])
        self.blob.extend(bytes((-len(self.blob)) % 4))
        d["bufferViews"].append(dict(buffer=0, byteLength=a.nbytes, byteOffset=len(self.blob)))
        self.blob.extend(a.tobytes())
        e = dict(
            componentType={"f": 5126, "H": 5123, "I": 5125}[kind],
            bufferView=n,
            count=len(a),
            type={1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[a.shape[1]],
        )
        if limits:
            e.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        d["accessors"].append(e)
        return len(d["accessors"]) - 1

    def save(self, out):
        self.blob.extend(bytes((-len(self.blob)) % 4))
        self.d["buffers"][0]["byteLength"] = len(self.blob)
        data = json.dumps(self.d, separators=(",", ":")).encode()
        data += b" " * ((-len(data)) % 4)
        Path(out).write_bytes(
            struct.pack("<4sIII4s", b"glTF", 2, 28 + len(self.blob) + len(data), len(data), b"JSON")
            + data
            + struct.pack("<I4s", len(self.blob), b"BIN\0")
            + self.blob
        )

    def block(self, name, center, span, color):
        p = []
        n = []
        ix = []
        for i in range(3):
            for sign in [-1, 1]:
                off = len(p)
                ix.extend([off, off + 1, off + 2, off + 2, off + 3, off])
                for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    p.append(np.roll([sign, a * sign, b], i))
                    n.append(np.roll([sign, 0, 0], i))
        p = np.array(p) * np.array(span) * 0.5 + center
        n = np.array(n)
        j = len(self.d["nodes"])
        attrs = dict(
            POSITION=self.array(p[:, [0, 2, 1]] * [1, 1, -1], limits=True),
            NORMAL=self.array(n[:, [0, 2, 1]] * [1, 1, -1]),
        )
        self.d["materials"].append(
            dict(pbrMetallicRoughness=dict(baseColorFactor=[*color, 1], metallicFactor=0))
        )
        self.d["meshes"].append(
            dict(primitives=[dict(attributes=attrs, indices=self.array(ix, "I"), material=j)])
        )
        self.d["nodes"].append(dict(name=name, mesh=j))
        self.d["scenes"][0]["nodes"].append(j)


def rig(source, out):
    g = GLB(source)
    d = g.d
    base = len(d["nodes"])
    pivot = [0, 1.47, 0.032]
    for node in d["nodes"]:
        if "mesh" not in node:
            continue
        node["skin"] = 0
        for part in d["meshes"][node["mesh"]]["primitives"]:
            a = part["attributes"]
            acc = d["accessors"][a["POSITION"]]
            size = acc["count"]
            view = d["bufferViews"][acc["bufferView"]]
            p = (
                np.frombuffer(
                    g.blob,
                    "<f4",
                    count=size * 3,
                    offset=acc.get("byteOffset", 0) + view.get("byteOffset", 0),
                )
                .copy()
                .reshape(-1, 3)
            )
            joints = np.zeros((size, 4), "H")
            joints[:, 1] = 1
            weights = np.zeros((size, 4), "f")
            if node["name"] == "Body":
                weights[:, 1] = np.clip((p[:, 1] - 1.413) / 0.123, 0, 1) * np.clip(
                    (0.22 - abs(p[:, 0])) / 0.082, 0, 1
                )
            if node["name"] in ("Linen cap", "Cap folds"):
                weights[:, 1] = 1
            weights[:, 0] = 1 - weights[:, 1]
            a.update(JOINTS_0=g.array(joints, "H"), WEIGHTS_0=g.array(weights))
    d["nodes"].extend(
        [dict(name="Root", children=[base + 1]), dict(name="Neck", translation=pivot)]
    )
    d["scenes"][0]["nodes"].append(base)
    bind = np.stack([np.eye(4), np.eye(4)])
    bind[1, 3, :3] = -np.array(pivot)
    d["skins"] = [dict(inverseBindMatrices=g.array(bind), joints=[base, base + 1], skeleton=base)]
    time = np.linspace(0, 6, 49)
    yaw = np.deg2rad(27 * np.sin(time * np.pi / 3) - 8 * np.sin(time * np.pi * 2 / 3)) * 0.5
    pitch = np.deg2rad(4.5 * np.sin(time * np.pi * 2 / 3)) * 0.5
    q = np.stack(
        [
            np.cos(yaw) * np.sin(pitch),
            np.sin(yaw) * np.cos(pitch),
            -np.sin(yaw) * np.sin(pitch),
            np.cos(yaw) * np.cos(pitch),
        ],
        axis=1,
    )
    d["animations"] = [
        dict(
            name="look",
            channels=[dict(sampler=0, target=dict(node=base + 1, path="rotation"))],
            samplers=[
                dict(input=g.array(time, limits=True), output=g.array(q), interpolation="LINEAR")
            ],
        )
    ]
    g.save(out)


def blocks(path):
    yard = GLB()
    yard.block("Ground", [0, 0, -0.08], [25, 25, 0.16], [0.53] * 3)
    for i, x in enumerate([-1.65, 0, 1.65]):
        h = [0.79, 1.32, 1.76][i]
        yard.block(
            "Target" + str(i),
            [x, 0, h * 0.5],
            [0.69, 0.64, h],
            [[0.085, 0.014, 0.011], [0.011, 0.327, 0.026], [0.18, 0.32, 0.89]][i],
        )
    yard.save(path)


if __name__ == "__main__":
    Path("example").mkdir(exist_ok=True)
    blocks("example/blocks.glb")
    if Path("fixtures/watchman.glb").is_file():
        rig("fixtures/watchman.glb", "fixtures/turn.glb")
