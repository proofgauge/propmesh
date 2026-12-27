"""Verify native and replayed words and preserve raw measurements in a CSV."""

import csv
import time

import cv2
import numpy as np
import surfaces
from gallery import CLIPS, SPEC, cases

SRGB = np.arange(256, dtype=np.float32) / 255
LUT = np.where(SRGB < 0.04045, SRGB / 12.92, ((SRGB + 0.055) / 1.055) ** 2.4)


def luminance(rgb):
    return LUT[rgb[..., 0]] * 0.2126 + LUT[rgb[..., 1]] * 0.7152 + LUT[rgb[..., 2]] * 0.0722


def region(all_mask, word):
    a = cv2.resize(word, (640, 360), interpolation=cv2.INTER_AREA)
    core = cv2.erode(a, np.ones((3, 3), "f")) == 1
    ring = (cv2.dilate(a, np.ones((17, 17), "f")) > 0) & (
        cv2.dilate(all_mask, np.ones((5, 5), "f")) == 0
    )
    if not core.any() or not ring.any():
        raise ValueError("no centre or insufficient surround")
    return np.where(core), np.where(ring), np.where(a >= 0.99)


def ratio(y, inside, out):
    low, high = sorted([y[inside].mean(), y[out].mean()])
    return (high + 0.05) / (low + 0.05)


def record(folder, output):
    rows = []
    for n, i, m, words, heights, skip in cases(folder):
        sampler = getattr(surfaces, n)
        clip = n in CLIPS
        if clip:
            path = str(output / (n + ".mp4"))
            codec = cv2.VideoWriter_fourcc(*"vp09")
            writer = cv2.VideoWriter(path, codec, 24, (640, 360))
            if not writer.isOpened():
                raise RuntimeError("VP9 writer unavailable")
        a = cv2.resize(m, (640, 360), interpolation=cv2.INTER_AREA)
        regions = [region(a, word) for word in words]
        samples = [[] for word in words]
        decoded = [[] for word in words]
        contrast = [[] for word in words]
        encoded_luma = [[] for word in words]
        raw = [[] for word in words]
        elapsed = []
        checks = range(144) if clip or n == "night" else (0, 24, 96, 143)
        for j in checks:
            t = time.perf_counter()
            p = sampler(i, m, j / 24, exclude=skip)
            elapsed.append(time.perf_counter() - t)
            y = luminance(p)
            for k, (core, ring, inside) in enumerate(regions):
                samples[k].append(y[core])
                raw[k].append(p[core])
                contrast[k].append(ratio(y, inside, ring))
            if clip:
                writer.write(cv2.cvtColor(p, cv2.COLOR_RGB2BGR))
        if clip:
            writer.release()
            cap = cv2.VideoCapture(path)
            assert cap.get(cv2.CAP_PROP_FPS) == 24
            for _ in range(144):
                ok, img = cap.read()
                assert ok and img.shape == i.shape
                y = luminance(img[:, :, ::-1])
                for k, (core, ring, inside) in enumerate(regions):
                    decoded[k].append(ratio(y, inside, ring))
                    encoded_luma[k].append(y[core].mean())
            assert not cap.read()[0]
            cap.release()
        start = 0
        for k, label in enumerate(SPEC[n][0].split()):
            small = min(heights[start : start + len(label)])
            start += len(label)
            data = np.array(samples[k])
            swing = np.max(np.ptp(data, axis=0) / np.maximum(0.00001, data.mean(axis=0))) * 100
            change = int(np.ptp(raw[k], axis=0).max())
            replay = 100 * np.ptp(encoded_luma[k]) / np.mean(encoded_luma[k]) if clip else ""
            row = [
                n,
                label,
                len(elapsed),
                small,
                min(contrast[k]),
                min(decoded[k]) if clip else "",
                change,
                swing,
                replay,
                np.mean(elapsed),
                max(elapsed),
            ]
            print(row, flush=True)
            rows.append(row)
        with (output / "measurements.csv").open("w", encoding="utf-8", newline="") as f:
            csv_writer = csv.writer(f, lineterminator="\n")
            csv_writer.writerow(
                ["surface", "word", "frames", "min_height_px", "contrast_min", "decoded_contrast_min", "fixed_center_max_byte_diff", "max_center_change_pct", "decoded_mean_center_change_pct", "render_avg_s", "render_max_s"]
            )
            csv_writer.writerows(rows)
    for r in rows:
        assert (
            r[3] > 14.4
            and r[4] > 4.5
            and (r[5] == "" or r[5] > 4.5)
            and r[6] == 0
            and r[7] <= 1
            and (r[8] == "" or r[8] <= 1)
            and r[10] <= 0.3
        ), r
