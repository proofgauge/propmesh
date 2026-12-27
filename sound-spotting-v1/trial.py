"""Analytic trajectories with known event times. No answer key goes to the spotter."""

from math import sin, cos
from pathlib import Path
import json, time, tempfile, platform, sys
from spot import spot, catalogue, run, write_rows
from motions import SETTINGS, scene as demo
from contact import ACTIONS

BANK = Path("examples/bank")
PAIR = ["bronze stone", "ceramic stone", "stone ceramic", "stone ceramic", "wood stone", "bronze iron"]


def synthetic(tag, index):
    i = ACTIONS.index(tag)
    fps = (24, 25, 30, 48, 60)[index]
    tau = (0.691, 1.157, 1.323, 0.942, 1.076)[index] + 0.0173 * i
    plane = dict(origin=[0.0, 0.025, 0.0], normal=[0, 1, 0])
    r = 0.018 + index * 0.0013
    speed = (0.62, 0.94, 1.22, 0.366, 1.9)[index]
    data = []
    for k in range(fps * 3 + 1):
        t = k / fps
        u = t - tau
        if tag == "hit":
            # Sphere vs a moving receiver, including pairs that pass through
            # between two samples. Known first root in continuous time.
            q = [0.08 * sin(4 * t), 0.43 + 0.12 * t, -0.41]
            v = (2.4, 3.0, 4.7, 6.2, 9.4)[index]
            data.append([k, q[0] + 2 * r - u * v, *q[1:], *q])
            continue
        x = -0.55 + 0.18 * index
        if tag == "place":
            h = speed * max(0.0, -u)
        elif tag == "release":
            h = speed * max(0.0, u)
        elif tag == "scrape":
            x += speed * min(0.57, max(0.0, u))
            h = 0.0
        elif tag == "drop":
            flight = 0.35 + index * 0.032
            h = 4.905 * (flight**2 - min(flight, max(0, u + flight)) ** 2)
        else:
            angle = min(1.3, max(0.0, -u * (1.91 + index * 0.405)))
            arm = 0.356 + index * 0.025
            x += arm * cos(angle)
            h = arm * sin(angle)
        data.append([k, x, 0.025 + r + h, -0.042 * index])
    track = dict(
        actor="body", target="surface", materials=PAIR[i].split(), mass_kg=0.84, radius_m=r, samples=data
    )
    if tag == "hit":
        track["target_radius_m"] = r
    else:
        track["plane"] = plane
    if tag == "close":
        track["hinged"] = True
    return tau, dict(
        scene=f"{tag}-{index + 1}",
        fps=fps,
        frames=3 * fps,
        camera=dict(eye=[0, 1, 2], look=[0, 0.65, 0]),
        room={"preset": SETTINGS[(index + i) % 4]},
        tracks=[track],
    )


def thirty(folder):
    out = []
    bank = catalogue(BANK)
    for tag in ACTIONS[:-1]:
        for i in range(5):
            t, s = synthetic(tag, i)
            a = spot(s, bank)
            playable = [e for e in a["cues"] if e["status"] == "play"]
            good = [e for e in playable if e["action"] == tag]
            if len(good) != 1 or len(playable) != 1:
                raise AssertionError((s["scene"], a["cues"]))
            q = good[0]
            error = abs(q["time_s"] - t) * 24
            assert error <= 1.0, (s["scene"], error)
            shift = spot(s, bank, stretch=1.31, offset=0.49)["cues"][0]["time_s"]
            assert abs(shift - (q["time_s"] * 1.31 + 0.49)) < 0.000001
            out.append(
                dict(
                    motion=s["scene"],
                    sample_fps=s["fps"],
                    expected_s=round(t, 8),
                    actual_s=q["time_s"],
                    event=q["action"],
                    file=q["sound"],
                    error_frames_24=round(error, 6),
                    retimed_s=shift,
                )
            )
    assert len(out) == 30
    write_rows(folder / "thirty.csv", list(out[0]), out)
    return {
        "expected": 30,
        "correct": len(out),
        "missed": 30 - len(out),
        "false_positive": 0,
        "max_delay_frames_24": max(r["error_frames_24"] for r in out),
    }


def retime(folder):
    bank = catalogue(BANK)
    rows = []
    for i, k in enumerate(SETTINGS):
        s = demo(i)
        p = spot(s, bank, "examples")
        s.update(retime=[[0, 0], [72, 96], [168, 174]])
        b = spot(s, bank, "examples")
        for before, after in zip(p["cues"], b["cues"], strict=True):
            t = before["frame24"]
            new = t * 96 / 72 if t <= 72 else 96 + (t - 72) * 78 / 96
            assert abs(new - after["frame24"]) < 0.00001
            assert before["sound"] == after["sound"] and t != after["frame24"]
            rows.append([k, before["sound"], before["status"], t, round(new, 7), after["frame24"]])
        assert sum(c["focus"] for c in b["cues"]) <= 2
    fields = "scene name status frame expected_frame actual_frame".split()
    write_rows(folder / "retime.csv", fields, [dict(zip(fields, row, strict=True)) for row in rows])
    return len(rows)


def benchmark(folder):
    # Generate input first. Include I/O in both timed runs.
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        path = base / "scene.json"
        table = base / "rows.csv"
        n = 1200 * 24
        s = dict(
            scene="test",
            frames=n,
            fps=24,
            room={"preset": "hall"},
            camera={"eye": [0.2, 1.4, 3], "look": [0, 0.9, 0]},
            voice=[[j + 0.14, j + 1.417, -24.0] for j in range(0, 1200, 3)],
        )
        path.write_text(json.dumps(s))
        rows = [
            [
                k,
                "hand" + str(k % 3),
                "desk",
                "hit",
                "stone+wood",
                0.34 + (k % 7) * 0.04,
                (k % 11 - 5) * 0.13,
                0.72,
                0,
            ]
            for k in range(4, n, 8)
        ]
        write_rows(
            table,
            "frame actor target action materials strength x y z".split(),
            [
                dict(zip("frame actor target action materials strength x y z".split(), row))
                for row in rows
            ],
        )
        times = []
        for factor in [1.0, 0.95]:
            cpu = time.process_time()
            start = time.perf_counter()
            p = run(path, BANK, base / "out", table, stretch=factor)
            wall = time.perf_counter() - start
            proc = time.process_time() - cpu
            assert len(p["cues"]) == len(rows) == 3600 and not p["missing"]
            assert len(p["envelope"]) == round(n * factor)
            assert max(proc, wall) < 60
            assert sum(q["focus"] for q in p["cues"]) <= 2
            assert sum(q["duck_db"] < 0 for q in p["cues"]) > 0
            assert all(
                abs(x["limited_db"] - y["limited_db"]) <= 6
                for x, y in zip(p["envelope"], p["envelope"][1:])
            )
            times.append(
                dict(
                    source_seconds=1200,
                    stretch=factor,
                    wall_s=round(wall, 5),
                    cpu_s=round(proc, 5),
                    voice_spans=len(s["voice"]),
                    events=len(rows),
                    frames=len(p["envelope"]),
                    ducked=sum(q["duck_db"] < 0 for q in p["cues"]),
                )
            )
    return times


if __name__ == "__main__":
    folder = Path("checks")
    folder.mkdir(exist_ok=True)
    results = dict(
        python=sys.version.split()[0],
        arch=platform.machine(),
        analytic=thirty(folder),
        piecewise_retimed=retime(folder),
        timing=benchmark(folder),
    )
    (folder / "trial.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results)
