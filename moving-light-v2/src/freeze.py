"""Bake immutable surfaces once for both sides of each moving light study."""

import argparse, json
from sets import MATS, ROOT, geometry, collect, tangents, np


def freeze(room):
    (ROOT / "work").mkdir(exist_ok=True)
    groups = geometry(room)
    vertices = []
    faces = []
    ranges = []
    offset = 0
    for name, materials in groups.items():
        for mat, items in materials.items():
            p, n, uv, col, f = collect(items)
            vertices.append(np.float32(np.c_[p, n, tangents(p, n, uv, f), uv, col]))
            faces.append(
                np.int32(np.c_[f + offset, np.full(len(f), list(MATS).index(mat), "i")])
            )
            ranges.append((name, mat, len(p), len(f)))
            offset += len(p)
    path = ROOT / "work" / (room + ".npz")
    np.savez(
        path,
        v=np.vstack(vertices),
        f=np.vstack(faces),
        ranges=json.dumps(ranges),
        mats=json.dumps(MATS),
    )
    print(room, offset, path.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("rooms", nargs="*")
    for room in parser.parse_args().rooms or ["orchard", "bay", "terrace"]:
        freeze(room)
