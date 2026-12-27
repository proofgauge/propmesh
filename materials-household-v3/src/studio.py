"""Studio plates and two household sets. Inputs are the delivered GLBs."""

from shapes import *
import ctypes as C, io, sys
from PIL import Image

lib = C.CDLL(str(ROOT / "work/light.so"))


def ptr(a):
    return C.c_void_p(a.ctypes.data)


bank = []
texseen = set()


def reset():
    lib.start()
    bank.clear()
    texseen.clear()


def send(k, v, f):
    v = np.ascontiguousarray(v, dtype="f")
    f = np.ascontiguousarray(f, dtype="i")
    bank.extend((v, f))
    lib.geometry(len(v), len(f), k, ptr(v), ptr(f))


def register(name, data):
    typ, kind = name.split("_")
    index = MAPS.index(typ) * 2 + (kind == "normal")
    if index in texseen:
        return
    a = np.array(Image.open(io.BytesIO(data)))
    texseen.add(index)
    for j in range(7):
        bank.append(a)
        lib.texture(index * 7 + j, len(a), ptr(a))
        if j != 6:
            n = len(a) // 2
            a = (
                (a.reshape(n, 2, n, 2, 3).sum(axis=(1, 3), dtype=np.uint16) + 2) // 4
            ).astype("B")


def decode(file):
    raw = file.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20 : 20 + size])

    def buf(i):
        b = d["bufferViews"][i]
        off = 28 + size + b["byteOffset"]
        return memoryview(raw)[off : off + b["byteLength"]]

    def read(i):
        a = d["accessors"][i]
        return np.frombuffer(
            buf(a["bufferView"]),
            dtype={5126: "f", 5123: "H", 5125: "I", 5121: "B"}[a["componentType"]],
        ).reshape(a["count"], -1)

    for im in d["images"]:
        register(im["name"], buf(im["bufferView"]))
    for node in d["nodes"]:
        for pr in d["meshes"][node["mesh"]]["primitives"]:
            a = pr["attributes"]
            k = NAMES.index(d["materials"][pr["material"]]["name"])
            p = read(a["POSITION"])
            nv = len(p)
            v = np.zeros((nv, 15), "f")

            def ungl(q):
                return q[:, [0, 2, 1]] * [1, -1, 1]

            v[:, :3] = ungl(p + node.get("translation", [0, 0, 0]))
            v[:, 3:6] = ungl(read(a["NORMAL"]))
            v[:, 8:11] = read(a["COLOR_0"])[:, :3] / 255.0
            v[:, 6:8] = read(a["TEXCOORD_0"])
            t = read(a["TANGENT"])
            v[:, 11:14] = ungl(t)
            v[:, 14] = t[:, 3]
            f = read(pr["indices"]).reshape(-1, 3)
            yield k, v, f


def place(i, o=(0, 0, 0), angle=0, axes=None, file=None):
    file = file or ROOT / "models" / (i + ".glb")
    a = rot(angle) if axes is None else axes
    cloud = []
    for k, v, f in decode(file):
        for l in (0, 3, 11):
            v[:, l : l + 3] = v[:, l : l + 3] @ a
        v[:, :3] += o
        cloud.append(v[:, :3])
        send(k, v, f)
    return np.vstack(cloud)


def shoot(eye, focus, fov, S, w, h, mode=0, lights=(), aa=2, samples=5, exp=0.758):
    cfg = V([*eye, *focus, fov, S, exp, *np.ravel(lights)], "f")
    out = np.zeros((h, w, 3), "B")
    lib.commit()
    lib.frame(w, h, aa, samples, mode, len(lights), ptr(cfg), ptr(out))
    return out


def framing(p, angle=-1.21, elev=0.521, aspect=1.36, fill=0.856):
    O = unit(V([cos(angle) * cos(elev), sin(angle) * cos(elev), sin(elev)]))
    R = unit(np.cross(Z, O))
    U = np.cross(O, R)
    ext = np.ptp(p, axis=0).max()
    D = ext * 3.23
    uvw = p @ V([R, U, O]).T
    c = (uvw.max(0) + uvw.min(0)) * 0.5
    for j in range(2):
        xy = (uvw[:, :2] - c[:2]) / (D + c[2] - uvw[:, 2:])
        c[:2] += (xy.min(0) + xy.max(0)) * D * 0.5
    center = c @ V([R, U, O])
    fov = np.rad2deg(2 * np.arctan(max(np.ptp(xy, axis=0) * [1, aspect]) * 0.5 / fill))
    return center + O * D, center, fov, ext
