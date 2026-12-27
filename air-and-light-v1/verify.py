from films import *


def angular(k, cfg, rows):
    # Recover the ray of each edge by intersecting neighbouring side planes.
    src = unit([-0.889, 1, 0.676] if k == "study" else [0.768, 1, 0.356])
    diag = np.linalg.norm(np.subtract(cfg["bounds"][3:], cfg["bounds"][:3]))
    for i, points in enumerate(cfg["apertures"]):
        p = np.array(points)
        planes, area = opening(p, unit(cfg["sun"]))
        planes = planes.astype("f").astype(float)
        for j, q in enumerate(p):
            idx = [0, 1 + (j - 1) % len(p), j + 1]
            A = planes[idx, :3]
            b = -planes[idx, 3]
            # The first plane is the emitting face, evaluated on a second
            # parallel plane three metres down the solar direction.
            actual = np.linalg.solve(A, b)
            b[0] += 3 * (A[0] @ -src)
            downstream = np.linalg.solve(A, b)
            ray = unit(actual - downstream)
            degrees = np.rad2deg(np.arccos(np.clip(src @ ray, -1, 1)))
            offset = np.linalg.norm(actual - q)
            assert degrees < 1 and offset < 0.0001
            rows.append([k, i, j, degrees, offset])


def audit():
    rays = []
    shield = []
    scales = []
    for k in NAMES:
        a, rgb = load(k)
        cfg = a.cfg
        if cfg.get("sun"):
            angular(k, cfg, rays)
        lo, hi = np.reshape(cfg["bounds"], (2, 3))
        large = balance([*lo, *(lo + 2 * (hi - lo))], a.area)
        wide = balance(cfg["bounds"], a.area + 3)
        assert large < a.scale and wide < a.scale
        scales.append([k, a.area, a.scale, large, wide])
        zero = a.frame(rgb, 3, 0.0)
        assert np.array_equal(zero, rgb)
        for level in [-0.1, 1.1]:
            try:
                a.frame(rgb, 3, level)
            except ValueError:
                pass
            else:
                raise AssertionError("unbounded strength")
        held = a.frame(rgb, 3, 1.0, dust=False)
        with np.load(ROOT / "work/beauty" / (k + ".npz")) as g:
            ids = g["ids"]
        original = a.guard.copy()
        a.guard.fill(1.0)
        unheld = a.frame(rgb, 3, 1.0, dust=False)
        for code in (1, 2):
            pick = ids == code
            if not pick.any():
                continue
            den = np.abs(unheld[pick] - rgb[pick]).mean()
            num = np.abs(held[pick] - rgb[pick]).mean()
            assert den > 0 and num < den * 0.18
            shield.append([k, code, pick.sum(), den, num, num / den])
        a.guard = original
        if k in MOTION:
            time = np.genfromtxt(
                ROOT / "tests" / (k + "-time.csv"), delimiter=",", skip_header=1
            )
            assert time[4] < 5 and 0.001 < time[5] < 0.12 and time[6] < 0.17
            q = a.positions(2.0)
            assert not np.any(
                eddy(q, 2, [dict(point=[0.0, 0.0, 1.34], time=0, velocity=[0, 0, 0])])
            )
            assert not np.any(a.energy(np.array([[3.97, -5.19, 4.25]])))
    print(
        "Corners",
        len(rays),
        "max degrees and m",
        np.max(np.array([l[-2:] for l in rays]), 0),
        flush=True,
    )
    print(shield, scales)
    write("openings", "room pane corner deg offset_m", rays)
    write("protection", "room layer pixels unprotected retained fraction", shield)
    write("intensity", "room open_m2 normal double_dimensions add_three_m2", scales)


if __name__ == "__main__":
    audit()
