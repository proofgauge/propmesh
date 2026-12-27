from shapes import *


def save(model, file):
    groups = model.fitted()
    lod = "far" if model.far else "near"
    total = sum(len(f) for v, f in groups.values())
    data = bytearray()
    D = dict(
        asset={"version": "2.0", "generator": "Household"},
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        accessors=[],
        bufferViews=[],
        materials=[],
        images=[],
        textures=[],
    )

    def push(key, item):
        D[key].append(item)
        return len(D[key]) - 1

    def view(raw, target=0):
        desc = dict(buffer=0, byteOffset=len(data), byteLength=len(raw))
        if target:
            desc.update(target=target)
        data.extend(raw)
        data.extend(bytes(-len(data) % 4))
        return push("bufferViews", desc)

    def acc(a, dtype="f", pos=False, motion=False):
        b = np.ascontiguousarray(a, dtype=dtype)
        desc = dict(
            componentType={"f": 5126, "H": 5123, "I": 5125, "B": 5121}[dtype],
            type="SCALAR" if b.ndim == 1 else "VEC" + str(b.shape[1]),
            count=len(b),
            bufferView=view(
                b.tobytes(), 0 if motion else (34963 if b.ndim == 1 else 34962)
            ),
        )
        if dtype == "B":
            desc.update(normalized=True)
        if pos:
            desc.update(
                min=b.reshape(len(b), -1).min(0).tolist(),
                max=b.reshape(len(b), -1).max(0).tolist(),
            )
        return push("accessors", desc)

    cache = {}

    def tex(index, channel):
        name = MAPS[index] + "_" + channel
        if name not in cache:
            p = ROOT / "textures" / (lod + "_" + name + ".jpg")
            i = push(
                "images",
                dict(name=name, mimeType="image/jpeg", bufferView=view(p.read_bytes())),
            )
            cache[name] = push("textures", dict(source=i))
        return cache[name]

    materials = {}
    nodes = {}
    for (node, k), (v, f) in groups.items():
        offset = model.origins.get(node, np.zeros(3))
        v[:, :3] -= offset
        name = NAMES[k]
        pbr = dict(
            metallicFactor=METALNESS[k],
            roughnessFactor=ROUGH[k],
            baseColorTexture=dict(index=tex(TEX[k], "base")),
        )
        m = dict(
            name=name,
            doubleSided=True,
            pbrMetallicRoughness=pbr,
            normalTexture=dict(
                index=tex(TEX[k], "normal"), scale=0.56 if k in (GLAZE, POLISH) else 1.0
            ),
        )
        if k == HOT:
            m.update(
                emissiveFactor=[1.0, 0.071, 0.007],
                emissiveTexture=dict(index=tex(TEX[k], "base")),
            )
        if k not in materials:
            materials[k] = push("materials", m)
        if k == GLASS:
            D["materials"][-1].update(alphaMode="BLEND")
            pbr["baseColorFactor"] = [1.0, 1.0, 1.0, 0.449]
        cols = np.round(
            np.column_stack([np.clip(v[:, 8:11], 0, 1), np.ones(len(v))]) * 255
        )
        a = dict(
            POSITION=acc(gl(v[:, :3]), pos=True),
            NORMAL=acc(gl(v[:, 3:6])),
            COLOR_0=acc(cols, "B"),
        )
        a["TEXCOORD_0"] = acc(v[:, 6:8])
        # Accumulate surface derivatives per vertex and encode UV handedness.
        va, vb, vc = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        u = vb - va
        w = vc - va
        det = u[:, 6] * w[:, 7] - u[:, 7] * w[:, 6]
        T = (u[:, :3] * w[:, 7:8] - w[:, :3] * u[:, 7:8]) * np.sign(det)[:, None]
        tang = np.zeros((len(v), 3))
        sign = np.zeros(len(v))
        for i in range(3):
            np.add.at(tang, f[:, i], T)
            np.add.at(sign, f[:, i], np.sign(det))
        N = v[:, 3:6].astype(float)
        tang = unit(np.cross(N, np.cross(tang, N)))
        weak = np.linalg.norm(tang, axis=1) < 0.99
        if np.any(weak):
            n = N[weak]
            tang[weak] = unit(np.cross(n, np.eye(3)[np.argmin(abs(n), axis=1)]))
        assert np.all(np.linalg.norm(tang, axis=1) > 0.99), (name, k)
        a["TANGENT"] = acc(np.column_stack([gl(tang), np.where(sign < 0, -1, 1)]))
        idx = acc(f.ravel(), "H" if len(v) < 65535 else "I")
        if node not in nodes:
            mesh = push("meshes", dict(name=node, primitives=[]))
            nodes[node] = mesh
            D["scenes"][0]["nodes"].append(
                push(
                    "nodes", dict(name=node, mesh=mesh, translation=gl(offset).tolist())
                )
            )
        D["meshes"][nodes[node]]["primitives"].append(
            dict(attributes=a, indices=idx, material=materials[k])
        )
    D["asset"]["extras"] = dict(seed=int(model.seed), spec=model.details)
    D["buffers"] = [dict(byteLength=len(data))]
    j = json.dumps(D, separators=(",", ":"), allow_nan=False).encode()
    j += b" " * (-len(j) % 4)
    file.write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(j) + len(data), len(j), 0x4E4F534A)
        + j
        + struct.pack("<2I", len(data), 0x004E4942)
        + data
    )
    assert file.stat().st_size <= 30000000
    return total
