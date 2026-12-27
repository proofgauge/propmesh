"""Four tabletop studies. One timeline drives both surfaces and microphone cues."""

from math import sin, cos, pi, exp
from pathlib import Path
import json

FPS = 24
LENGTH = 7
COUNT = FPS * LENGTH
SETTINGS = ("tomb", "earth", "hall", "garden")
CAMERAS = (
    ([0.115, 1.012, 2.494], [0, 0.529, 0], 45),
    ([0.178, 0.482, 1.114], [0, 0.125, 0], 47),
    ([0.934, 0.985, 2.01], [0, 0.388, 0], 49),
    ([0.194, 0.794, 2.14], [0, 0.362, 0], 53),
)


def ease(x):
    u = min(1.0, max(0.0, x))
    return u * u * (3 - 2 * u)


def pendulum(t):
    # The string is taut. At each stop the horizontal velocity reverses.
    x = -0.428
    s0 = 0.0
    for j, k in enumerate([24, 63, 105, 152]):
        end = k / FPS
        x1 = 0.428 * (-1) ** j
        if t <= end:
            u = (t - s0) / (end - s0)
            # Segment of a pendular arc, with an impact before the turning point.
            p = 0.5 + 0.5 * sin((2 * u - 1) * 1.06) / sin(1.06)
            if j == 0:
                p = sin(u * 1.06) / sin(1.06)
            x = (x if j else 0) * (1 - p) + x1 * p
            break
        s0 = end
        x = x1
    else:
        x += 0.44 * sin((t - s0) * 1.21)
    return [x, 1.775 - (1.21**2 - x * x) ** 0.5, 0.0]


def pestle(t):
    k = t * FPS
    # A flat-bottomed mortar. The rounded toe stays on the base during rubbing.
    phase = k % 84
    side = 1 if k < 84 else -1
    a = ease((phase - 26) / 30)
    y = 0.129 + 0.39 * (1 - ease(phase / 17)) + 0.39 * ease((phase - 64) / 20)
    return [side * (-0.104 + 0.208 * a), y, 0.042 * sin(2 * pi * a)]


def angles(t):
    k = t * FPS
    lift = 0.955 * (1.0 - min(1.0, max(0.0, (k - 20) / 46)) ** 2.2)
    latch = 1.76 * (1.0 - min(1.0, max(0.0, (k - 88) / 21)) ** 2)
    return lift, latch


def lid(t):
    a, b = angles(t)
    return [0.0, 0.342 + 0.55 * sin(a), -0.275 + 0.55 * cos(a)]


def catch(t):
    a, b = angles(t)
    h = 0.054 - 0.14 * cos(b)
    z = 0.582 + 0.14 * sin(b)
    return [0, 0.342 + h * cos(a) + z * sin(a), -0.275 - h * sin(a) + z * cos(a)]


BALLS = [
    (21, -0.62, 1.32, 0.089, 0.172, 0.49),
    (66, 0.66, 1.216, 0.111, -0.106, 0.45),
    (112, 0.105, 1.49, 0.077, 0.134, 0.47),
]


def ball(i, t):
    start, x, h, r, speed, e = BALLS[i]
    dt = t - start / FPS
    g = 9.81
    v = (2 * g * h) ** 0.5
    if dt < 0:
        y = h - 0.5 * g * max(0.0, dt + v / g) ** 2
    else:
        u = dt
        y = 0.0
        for b in range(8):
            v *= e
            if v < 0.15:
                break
            if u <= 2 * v / g:
                y = v * u - 0.5 * g * u * u
                break
            u -= 2 * v / g
    return [
        x + speed * (max(-v / g, dt) if dt < 0 else (1 - exp(-1.36 * dt)) / 1.36),
        r + y,
        [-0.135, -0.062, 0.179][i],
    ]


def track(actor, target, materials, point, origin, normal, radius=0.0, mass=1.0, **meta):
    return dict(
        actor=actor,
        target=target,
        materials=materials.split(),
        radius_m=radius,
        mass_kg=mass,
        plane=dict(origin=origin, normal=normal),
        samples=[[k, *point(k / FPS)] for k in range(COUNT + 1)],
        **meta,
    )


def scene(idx):
    if idx == 0:
        paths = [
            track(
                "striker",
                "pier" + str(i),
                "bronze stone",
                pendulum,
                [d * 0.52, 0, 0],
                [-d, 0, 0],
                0.092,
                2.85,
            )
            for i, d in enumerate([-1, 1])
        ]
    if idx == 1:
        paths = [
            track("pestle", "mortar", "stone ceramic", pestle, [0, 0.074, 0], [0, 1, 0], 0.055, 0.75)
        ]
    if idx == 2:
        paths = [
            track("lid", "case", "wood wood", lid, [0, 0.342, 0], [0, 1, 0], mass=2.4, hinged=True),
            track("hasp", "lock", "bronze iron", catch, [0, 0, 0.307], [0, 0, 1], mass=0.2, hinged=True),
        ]
    if idx == 3:
        paths = [
            track(
                "ball" + str(i),
                "paving",
                material + " stone",
                lambda t: ball(i, t),
                [0, 0, 0],
                [0, 1, 0],
                BALLS[i][3],
                m,
                free=True,
            )
            for i, (material, m) in enumerate(zip(["ceramic", "wood", "stone"], [0.62, 0.35, 1.06]))
        ]
    if idx == 2:
        del paths[1]["plane"]
        paths[1]["target_point"] = [0, 0.256, 0.307]
    eye, look, _ = CAMERAS[idx]
    return dict(
        scene=SETTINGS[idx],
        fps=FPS,
        frames=COUNT,
        camera={"eye": eye, "look": look},
        room={"preset": SETTINGS[idx]},
        footsteps=False,
        tracks=paths,
        **({"voice_wav": "utterance.wav"} if idx == 1 else {}),
    )


if __name__ == "__main__":
    Path("examples").mkdir(exist_ok=True)
    for i, name in enumerate(SETTINGS):
        Path("examples", name + ".json").write_text(json.dumps(scene(i), separators=(",", ":")) + "\n")
