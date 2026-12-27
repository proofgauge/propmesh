import io, json, csv, zipfile, math
import numpy as np


def samples(name, data, cap):
    if name.endswith(".npz"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            ids = z.namelist()
            if (
                not ids
                or len(ids) > cap["archive_members"]
                or len(set(ids)) != len(ids)
                or sum(m.file_size for m in z.infolist()) > cap["archive_bytes"]
            ):
                raise ValueError
            items = {}
            for item in ids:
                if "/" in item or not item.endswith(".npy"):
                    raise ValueError
                stream = io.BytesIO(z.read(item))
                version = np.lib.format.read_magic(stream)
                load = {
                    (1, 0): np.lib.format.read_array_header_1_0,
                    (2, 0): np.lib.format.read_array_header_2_0,
                }[version]
                shape, fortran, dt = load(stream)
                if (
                    dt.kind not in "ifub"
                    or math.prod(shape) > 3 * cap["points"]
                    or math.prod(shape) * dt.itemsize != len(stream.getbuffer()) - stream.tell()
                ):
                    raise ValueError
                items[item[:-4]] = np.frombuffer(stream.read(), dt).reshape(
                    shape, order="F" if fortran else "C"
                )
        if "base" in items and "acceleration" in items:
            b = items["base"]
            dd = items["acceleration"]
            if b.ndim != 2 or dd.shape[1:] != b.shape or items["ticks_per_metre"] <= 0:
                raise ValueError
            a = np.vstack((b[None], dd)).astype("d")
            np.cumsum(a[1:], axis=0, out=a[1:])
            np.cumsum(a, axis=0, out=a)
            a /= float(items["ticks_per_metre"])
            items.update(points=a, fps=float(items["hz"]))
        return items
    if name.endswith(".csv"):
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        if [int(r["frame"]) for r in rows] != list(range(len(rows))):
            raise ValueError
        obj = {
            "points": [[[float(r[f"{k}_{c}"]) for c in "xyz"] for k in ("left", "right")] for r in rows]
        }
        if "left_down" in rows[0]:
            obj.update(feet=[0, 1], contact=[[int(r["left_down"]), int(r["right_down"])] for r in rows])
        if "light" in rows[0]:
            obj.update(light=[float(r["light"]) for r in rows])
        if "fps" in rows[0]:
            obj.update(fps=float(rows[0]["fps"]))
        return obj
    return json.loads(data)


def runs(mask):
    bounds = np.flatnonzero(np.diff(np.r_[False, mask, False].astype("i1")))
    return bounds.reshape(-1, 2)


def measure(name, data, settings, report):
    c = settings["motion"]
    obj = samples(name, data, settings["limits"])
    a = np.asarray(obj["points"], float)
    fps = float(obj.get("fps", c["fps"]))
    if (
        a.ndim != 3
        or len(a) < 3
        or a.shape[2] != 3
        or a.shape[1] == 0
        or a.size > 3 * settings["limits"]["points"]
        or not np.isfinite(a).all()
        or not math.isfinite(fps)
        or fps <= 0
    ):
        raise ValueError
    out = {"file": name, "frames": len(a), "fps": fps, "slips": None, "flashes": None}
    step = np.empty(len(a) - 1)
    bow = np.zeros(len(a) - 1)
    norm = lambda x: np.sqrt((x * x).sum(-1))
    for i in range(0, len(step), 16):
        seg = a[i : i + 18]
        delta = np.diff(seg, axis=0)
        ct = min(16, len(delta))
        step[i : i + ct] = norm(delta[:ct]).max(1)
        if len(delta) > 1:
            dev = norm(np.diff(delta, axis=0)[:ct]).max(1) * 0.5
            bow[i : i + len(dev)] = dev

    def put(tag, frames):
        if len(frames):
            report(tag, name, ",".join(str(int(x)) for x in frames[:20]))

    jumps = np.flatnonzero((step > c["jump_m"]) | (bow > c["bend_m"])) + 1
    put("JUMP", jumps)
    stops = [int(i) for i, j in runs(step <= c["still_step_m"]) if (j - i) / fps >= c["stop_s"]]
    put("STOP", stops)
    out.update(
        jumps=len(jumps),
        stops=len(stops),
        max_step_m=round(float(max(step)), 7),
        max_bend_m=round(float(max(bow)), 7),
    )
    if "feet" in obj and len(obj["feet"]):
        ft = np.asarray(obj["feet"])
        down = np.asarray(obj["contact"])
        if (
            ft.dtype.kind not in "iu"
            or ft.ndim != 1
            or min(ft) < 0
            or max(ft) >= a.shape[1]
            or down.shape != (len(a), len(ft))
            or not np.isin(down, [0, 1]).all()
        ):
            raise ValueError
        axis = obj.get("up", "z")
        axes = [k for k in range(3) if k != "xyz".index(axis)]
        slips = []
        worst = 0.0
        for j, index in enumerate(ft):
            for lo, hi in runs(down[:, j]):
                dist = norm((a[lo:hi, index] - a[lo, index])[:, axes])
                worst = max(float(dist.max()), worst)
                ids = np.flatnonzero(dist > c["slip_m"])
                if len(ids):
                    slips.append(lo + ids[0])
        if not down.any() and c["require_contact"]:
            report("SUPPORT", name)
        put("SLIP", slips)
        out.update(slips=len(slips), max_slip_m=round(worst, 7))
    elif c["require_contact"]:
        report("SUPPORT", name)
    if "light" in obj:
        light = np.asarray(obj["light"], float)
        if light.shape[0] != len(a) or not np.isfinite(light).all() or light.min() < 0 or light.max() > 1:
            raise ValueError
        dy = np.abs(np.diff(light.reshape(len(a), -1), axis=0)).max(1)
        flashes = np.flatnonzero(dy > c["flash_step"]) + 1
        put("FLASH", flashes)
        out.update(flashes=len(flashes), max_light_step=round(float(dy.max()), 6))
    elif c["require_light"]:
        report("LUMA", name)
    return out
