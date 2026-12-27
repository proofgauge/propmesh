"""Verify front travel in world metres, visible anchors, and sky-to-ground direction."""

from study import *
from sets import hill


def stack(name):
    return np.genfromtxt(
        NUM / (name + "-light.csv"), names=True, delimiter=",", encoding="utf-8"
    )


def crossing(tab, key):
    return float(tab["time"][np.flatnonzero(tab[key] >= 0.5)[0]])


def edge_test():
    s = stack("dawn")
    assert len(s) == N and not s["backtracks"].any()
    assert np.all(np.diff(s["half"]) < 0)
    w = s["high"] - s["low"]
    n = int(np.isfinite(w).sum())
    assert n >= 54 and np.nanmin(w) >= 1 and np.nanmax(w) <= 3
    # Reproject the same measured 10/90 transition onto eight strips of actual sloping ground.
    widths = []
    yy = np.linspace(-2.7, 14, 6000)
    for x in np.linspace(-3.0, 3.0, 8):
        z = yy + PITCH * hill(x, yy)
        assert np.all(np.diff(z) > 0)
        width = np.interp(s["high"], z, yy) - np.interp(s["low"], z, yy)
        widths.extend(width[np.isfinite(width)])
    assert min(widths) >= 1 and max(widths) <= 3
    t = [
        crossing(s, k + "_exposed")
        for k in ("treetop", "trunk", "roots", "far", "near")
    ]
    assert t[0] < t[1] < t[2] and t[4] - t[3] > 4.0
    assert (
        s["treetop_Y"][0] < s["treetop_Y"][-1]
        and s["trunk_Y"][0] < s["trunk_Y"][-1]
        and s["roots_Y"][0] < s["roots_Y"][-1]
    )
    positions = np.stack([params("dawn", i) for i in range(N)])
    assert (
        np.ptp(positions[:, :3], axis=0).max() == 0
        and 1 <= np.degrees(np.arcsin(positions[0, 2])) <= 6
    )
    assert np.ptp(positions[:, 3:6] @ Y) < 1.0e-6 and np.all(
        np.diff(positions[:, 5] / positions[:, 3]) >= 0.0
    )
    return dict(
        tree_trunk_grass=t[:3],
        far_near=t[3:],
        travel=t[4] - t[3],
        flat_width=[np.nanmin(w), np.nanmax(w)],
        slope_width=[min(widths), max(widths)],
        observations=n,
        min_Y_increase=[
            float(s[k + "_Y"][-1] - s[k + "_Y"][0])
            for k in ["treetop", "trunk", "roots"]
        ],
    )


def direction_test():
    s = stack("moon")
    assert len(s) == N and not s["backtracks"].any()
    assert np.all(np.diff(s["opening_pixels"]) >= 0) and np.all(
        np.diff(s["ground_pixels"]) >= 0
    )
    times = [
        crossing(s, k)
        for k in (
            "rim_factor",
            "disk_factor",
            "range_1_exposed",
            "range_2_exposed",
            "range_3_exposed",
        )
    ]
    assert (
        min(np.diff(times)) > 0
        and s["opening_pixels"][0] == 0
        and s["ground_pixels"][0] == 0
    )
    assert s["town_Y"][-1] > s["town_Y"][0] + 3
    # Parallel rays from all visible triangles to the cloud sheet. Verify the
    # lateral distance in the sheet's own basis against the value used by C++.
    with np.load(WORK / "moon-field.npz") as data:
        tag = data["tag"]
        pos = data["xyz"][tag > 0].astype(float)
        radius = data["metrics"][tag > 0, 0]
        eye, d, right, up = frame(TRACKS["moon"][1])
        direction0 = unit(params("moon", 0)[:3].astype(float))
        center = eye + DIST * direction0
        hit = pos + ((center - pos) @ direction0)[:, None] * direction0
        q = aperture(hit - center, direction0)
        radius_error = float(np.max(abs(q - radius)))
        assert radius_error < 0.001
        row, col = np.nonzero(data["disk"])
        pixel_los = unit(
            d
            + (col.mean() + 0.5 - W / 2) / W * right
            + (H / 2 - row.mean() - 0.5) / W * up
        )
        err = np.rad2deg(np.arccos(np.clip(pixel_los @ direction0, -1.0, 1.0)))
        assert err < 0.1
        v = params("moon", 0)[:3]
        for i in range(N):
            assert np.array_equal(params("moon", i)[:3], v)
    return dict(
        rim_disk_ranges=times,
        ground_points=len(pos),
        ray_max_error_m=radius_error,
        center_error_deg=err,
        sky_pixels=int(s["opening_pixels"][-1]),
        surface_pixels=int(s["ground_pixels"][-1]),
        town_gain=s["town_Y"][-1] - s["town_Y"][0],
    )


def day_test():
    s = stack("dusk")
    assert (
        len(s) == N
        and np.all(np.diff(s["altitude"]) < 0)
        and np.all(np.diff(s["azimuth"]) > 0)
    )
    assert np.all(np.diff(s["shade_ratio"]) > 0)
    assert (
        HOURS[0] == 15
        and max(abs(np.diff(HOURS[:-1]) * 60 - 10)) < 1e-8
        and abs(usno(HOURS[-1])[1] + 0.833) < 1.0e-6
    )
    sun = TABLE[:, 3] @ Y
    assert np.all(np.diff(sun) <= 1.0e-6) and sun[-1] < 1e-6
    assert np.all(np.diff(TABLE[:, 0, 2] / TABLE[:, 0, 0]) <= 0.0)
    for key in ["evening", "integral"]:
        fields = np.genfromtxt(
            NUM / (key + ".csv"),
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
        assert [v for v in fields["mean_local"]] == [clock(h) for h in HOURS]
        for i, h in enumerate(HOURS):
            value = np.array(list(fields[i])[3:-1]).reshape(5, 3)
            assert np.isfinite(value).all() and np.min(value) >= 0
            if key == "evening":
                assert np.max(abs(value - palette(h))) < 1.0e-6
            if key == "integral" and i in [0, len(HOURS) // 2, len(HOURS) - 1]:
                assert np.max(abs(value - reference(h))) < 1.0e-6
    return dict(
        rows=len(HOURS),
        endpoint=clock(END),
        elevation=[float(s["altitude"][0]), float(s["altitude"][-1])],
        shade_blue_red=[float(s["shade_ratio"][0]), float(s["shade_ratio"][-1])],
    )


def check_all():
    tests = {"dawn": edge_test(), "moon": direction_test(), "dusk": day_test()}
    for key in TRACKS:
        for kind in ["raw", "decoded"]:
            s = np.genfromtxt(
                NUM / f"{key}-after-{kind}.csv", names=True, delimiter=","
            )
            changes = np.diff(s["Y"]) * (-1 if key == "dusk" else 1)
            assert min(changes) >= 0, (key, kind, min(changes))
            tests[key][kind + "_min_forward_step"] = float(min(changes))
        track = json.loads((NUM / (key + ".json")).read_text())["frames"]
        assert len(track) == N
        for i, record in enumerate(track):
            assert record["frame"] == i and record["seconds"] == i / FPS
            assert np.array_equal(record["source"], params(key, i)[:3])
    (NUM / "proof.json").write_text(json.dumps(tests, indent=2) + "\n")
    print(tests)


if __name__ == "__main__":
    check_all()
