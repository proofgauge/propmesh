"""Native timestamp sampling and non-semantic picture and sound measurements."""

import math
import av
import numpy as np

HEIGHT, WIDTH = 72, 128
RATE = 12000
CODES = np.arange(256, dtype="f") / 255
LINEAR = np.where(CODES <= 0.04045, CODES / 12.92, ((CODES + 0.055) / 1.055) ** 2.4)


def tile_lights(rgb):
    small = rgb.reshape(9, 8, 16, 8, 3).mean((1, 3), dtype="f").round().astype("u1")
    r, g, b = np.moveaxis(LINEAR[small], -1, 0)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    red = r / (r + g + b + 1e-7)
    return np.stack((lum, red, r - g - b)).reshape(3, -1)


def flash_pairs(ts, light, c):
    """Count non-overlapping opposite transitions per tile in rolling seconds.
    A conservative indicator, not a photosensitivity certification.
    """
    if len(ts) < 2:
        return np.zeros(len(ts), dtype=int), np.zeros(len(ts))
    window = np.searchsorted(ts, ts - c["flash_window_s"], side="right")
    lum, red, strength = np.moveaxis(light, 1, 0)
    step = np.diff(lum, axis=0)
    general = np.where(
        (abs(step) >= c["flash_step"])
        & (np.minimum(lum[1:], lum[:-1]) < c["flash_dark"]),
        np.sign(step),
        0,
    )
    change = np.diff(strength, axis=0)
    color = np.where(
        (np.maximum(red[1:], red[:-1]) >= c["red_ratio"])
        & (abs(change) >= c["red_step"]),
        np.sign(change),
        0,
    )

    def transitions(events):
        last = np.zeros(events.shape[1], dtype="i1")
        changes = np.zeros((len(ts), events.shape[1]), dtype="i4")
        for j, direction in enumerate(events, 1):
            use = (direction != 0) & (direction != last)
            changes[j] = changes[j - 1] + use
            last[use] = direction[use]
        # For a window that begins on a changing frame, include that edge.
        return (changes - changes[np.maximum(window - 1, 0)]) // 2

    cycles = np.maximum(transitions(general), transitions(color))
    k = max(1, math.ceil(cycles.shape[1] * c["flash_area"]))
    return np.partition(cycles, -k, axis=1)[:, -k], (cycles > c["flash_pairs"]).mean(
        axis=1
    )


def rectangles(shot):
    if not shot:
        return []
    out = []
    for x, y, w, h in shot["boxes"]:
        out.append(
            (
                slice(int(y * HEIGHT), math.ceil((y + h) * HEIGHT)),
                slice(int(x * WIDTH), math.ceil((x + w) * WIDTH)),
            )
        )
    return out


def feature(grey):
    # Contrast-normalised 16 x 9 layout and coarse edge field.
    v = grey.reshape(9, 8, 16, 8).mean((1, 3), dtype="f")
    v = (v - v.mean()) / max(5.0, float(v.std()))
    e = np.concatenate(
        [v.ravel(), np.diff(v, axis=0).ravel(), np.diff(v, axis=1).ravel()]
    )
    return e / max(1e-6, float(np.linalg.norm(e)))


class Motion:
    def __init__(self, shots, config):
        self.shots = shots
        self.config = config
        self.index = -1
        self.last = None
        self.rows = []
        self.samples = [[] for _ in shots]
        self.baseline = None
        self.changed = np.zeros((HEIGHT, WIDTH), dtype="f")

    def update(self, t, frame):
        c = self.config
        while (
            self.index + 1 < len(self.shots)
            and self.shots[self.index + 1]["start"] <= t + 1e-6
        ):
            self.index += 1
        ix = self.index if self.index >= 0 and t < self.shots[self.index]["end"] else -1
        shot = self.shots[ix] if ix >= 0 else None
        colors = frame.astype("f")
        grey = (
            colors[:, :, 0] * 0.2126
            + colors[:, :, 1] * 0.7152
            + colors[:, :, 2] * 0.0722
        )
        level = float(grey.mean())
        if ix >= 0:
            self.samples[ix].append(feature(grey))
        if self.last is None:
            self.last = colors.copy()
            self.baseline = colors.copy()
            self.changed[:] = t
            self.level = level
        # Median offsets remove uniform lighting ramps. Retain a separate
        # pixel anchor so very slow movement cannot disappear indefinitely.
        delta = colors - self.last
        offset = np.median(delta[::4, ::4], axis=(0, 1))
        self.baseline += offset
        drift = np.abs(colors - self.baseline)
        residual = np.abs(delta - offset)
        mask = (
            np.maximum(
                np.maximum(residual[:, :, 0], residual[:, :, 1]), residual[:, :, 2]
            )
            >= c["difference"]
        ) | (
            np.maximum(np.maximum(drift[:, :, 0], drift[:, :, 1]), drift[:, :, 2])
            >= c["difference"]
        )
        self.baseline[mask] = colors[mask]
        self.changed[mask] = t
        spans = np.maximum(0, t - self.changed)
        quiet = float(1 - mask.mean())
        boxes = rectangles(shot)
        actor = max((float(mask[sl].mean()) for sl in boxes), default=-1.0)
        # A hand prop crossing the lower edge should not count as torso
        # motion. Report both measurements so readers can see disagreement.
        core = -1.0
        for ys, xs in boxes:
            margin = min(
                (xs.stop - xs.start - 1) // 2,
                int((xs.stop - xs.start) * c["core_margin"]),
            )
            end = ys.start + max(1, round((ys.stop - ys.start) * c["core_height"]))
            region = mask[ys.start : end, xs.start + margin : xs.stop - margin]
            core = max(core, float(region.mean()))
        exposure = abs(level - self.level)
        light = exposure >= c["light_step"] and quiet >= c["quiet_area"]
        self.last, self.level = colors, level
        self.rows.append(
            [
                t,
                ix,
                quiet,
                float(np.mean(spans >= c["still_age_s"])),
                float(np.median(spans)),
                float(spans.max()),
                actor,
                core,
                level,
                exposure,
                int(light),
            ]
        )


def read_video(path, shots, c):
    tracker = Motion(shots, c)
    lights = []
    times = []
    next_sample = 0.0
    last_d = 0.0
    with av.open(str(path)) as source:
        if not source.streams.video:
            raise ValueError("Video stream required")
        st = source.streams.video[0]
        st.thread_count = 3
        st.thread_type = "AUTO"
        audio = bool(source.streams.audio)
        for f in source.decode(st):
            if f.pts is None:
                raise ValueError("Video has no timestamps")
            if not times:
                origin = float(f.time)
            t = float(f.time) - origin
            if times and t <= times[-1]:
                raise ValueError("Video clock must increase")
            if c["sample_hz"] <= 0:
                raise ValueError("Invalid sampling rate")
            rgb = f.reformat(
                WIDTH, HEIGHT, format="rgb24", interpolation="AREA"
            ).to_ndarray()
            times.append(t)
            lights.append(tile_lights(rgb))
            if t + 1e-8 >= next_sample:
                tracker.update(t, rgb)
                next_sample = (math.floor((t + 1e-8) * c["sample_hz"]) + 1) / c[
                    "sample_hz"
                ]
            last_d = float((getattr(f, "duration", 0) or 0) * f.time_base)
        if not times:
            raise ValueError("Empty video")
        duration = times[-1] + (
            last_d
            or (
                times[-1] - times[-2]
                if len(times) > 1
                else 1 / float(st.average_rate or 24)
            )
        )
    ts = np.array(times)
    pairs, area = flash_pairs(ts, np.asarray(lights), c)
    metrics = np.asarray(tracker.rows)
    layout = [
        np.mean(samples, axis=0) if samples else None for samples in tracker.samples
    ]
    return duration, origin, audio, metrics, layout, ts, pairs, area


def audio(path, origin, has_audio, duration, c, times):
    """Decode to mono and measure dBFS, persistent bands and spectral changes."""
    if not has_audio:
        return (
            np.full(len(times), -120.0),
            np.zeros(len(times)),
            np.zeros(len(times), bool),
        )
    samples = np.zeros(math.ceil(duration * RATE) + 1, dtype="f")
    with av.open(str(path)) as src:
        stream = src.streams.audio[0]
        convert = av.AudioResampler(format="s16", layout="mono", rate=RATE)
        cursor = 0

        def blocks():
            for f in src.decode(stream):
                yield from convert.resample(f)
            yield from convert.resample(None)

        for block in blocks():
            start = (
                round((float(block.time) - origin) * RATE)
                if block.pts != None
                else cursor
            )
            values = block.to_ndarray().ravel()
            cursor = start + len(values)
            a, b = max(0, start), min(len(samples), cursor)
            if a < b:
                samples[a:b] = values[a - start : b - start] / 32768.0
    # Spectra on a regular grid to avoid dependence on variable video cadence.
    rate = c["sample_hz"]
    n = max(1, math.ceil(duration * rate))
    size = max(2, round(RATE / rate))
    window = np.hanning(size).astype("f")
    edges = np.round(np.geomspace(1, size // 2 + 1, 34)).astype(int)
    edges = np.unique(edges)
    idx = np.arange(n)
    levels = np.empty(n)
    bands = np.zeros((n, len(edges) - 1))
    tone = np.zeros(n)
    for k in range(0, n, 256):
        steps = idx[k : k + 256]
        ix = np.rint(steps * RATE / rate).astype(int)[:, None] + np.arange(size)
        chunk = samples[np.minimum(ix, len(samples) - 1)]
        levels[steps] = 10 * np.log10(np.mean(chunk * chunk, axis=1) + 1e-12)
        power = abs(np.fft.rfft(chunk * window, axis=1)) ** 2
        bands[steps] = np.add.reduceat(power, edges[:-1], axis=1)
        tone[steps] = power.max(axis=1) / (power.sum(axis=1) + 1e-12)

    # Compare the persistent spectral floor on both sides of the cut.
    # Isolated bursts can dominate the mean of normalized spectra.
    def sustained(block):
        rank = len(block) // 4
        row = np.partition(block, rank, axis=0)[rank]
        return np.sqrt(row / (row.sum() + 1e-12))

    span = max(1, round(c["band_span_s"] * rate))
    gap = np.zeros(n)
    candidates = np.zeros(n, dtype=bool)
    for i in range(span, n - span):
        if levels[i - span : i + span].min() <= c["silence_db"]:
            continue
        left = sustained(bands[i - span : i])
        right = sustained(bands[i : i + span])
        gap[i] = np.linalg.norm(left - right) / math.sqrt(2)
        candidates[i] = (
            gap[i] >= c["band_shift"]
            and np.mean(tone[i - span : i + span]) >= c["tonality"]
        )
    kept = np.zeros(n, bool)
    for i in np.flatnonzero(candidates):
        if gap[i] >= max(gap[i - span : i + span + 1]) and not kept[i - span : i].any():
            kept[i] = True
    look = np.minimum(np.floor(times * rate + 1e-8).astype(int), n - 1)
    return levels[look], gap[look], kept[look]
