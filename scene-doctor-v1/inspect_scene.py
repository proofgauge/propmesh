"""Generate numerical evidence and a marked technical view for a local GLB."""

import argparse, json
from pathlib import Path
from time import perf_counter
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from glb import read
from screen import View
from rules import Doctor, limits


@lru_cache(None)
def font(size, bold=False):
    face = "NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc"
    try:
        return ImageFont.truetype(face, size, index=0)
    except OSError:
        return ImageFont.load_default(size=size)


def mark(view, issues, selected=0):
    # Keep all reported points visible, with details for the chosen finding.
    bitmap = view.present()
    if 0 <= selected < len(issues):
        q = issues[selected]
        for y, x in view.hit_pixels.get((q["object"], q.get("other")), []):
            bitmap[y, x] = 0.34 * bitmap[y, x] + 0.66 * np.array([255.0, 95.0, 46.0])
    im = Image.fromarray(bitmap)
    w, h = im.size
    scale = max(1, w / 1120)
    panel = round(340 * scale)
    margin = round(22 * scale)
    y0 = round(54 * scale)
    board = Image.new("RGB", (w + panel, max(h, round(468 * scale)) + y0), "#15212c")
    board.paste(im, (0, y0))
    pen = ImageDraw.Draw(board)
    pale = "#d6e0e6"
    warn = "#ff744d"
    good = "#80d5b2"
    ink = "#13202b"
    sx = w + margin

    def label(x, y, text, size=15, color=pale, bold=False, anchor=None):
        face = font(round(size * scale), bold)
        if x >= sx:
            while face.getlength(text) > panel - 2 * margin and size > 9:
                size -= 1
                face = font(round(size * scale), bold)
        pen.text((x, y), text, fill=color, font=face, anchor=anchor)

    color = warn if issues else good
    pen.rectangle((0, 0, board.width, 3), fill=color)
    label(margin, y0 * 0.23, "SCENE DOCTOR", 19, "white", True)
    label(w - 16, y0 * 0.52, f"{w} × {h}    /    CPU", 14, pale, False, "rm")
    label(sx, y0 * 0.24, f"{len(issues):02d}   FINDINGS", 17, color, True)
    if not issues:
        label(sx, y0 + margin, "NO FLAGS", 24, good, True)
        label(sx, y0 + margin * 3, "Review the coverage list in JSON.", 14)
        return board
    if not 0 <= selected < len(issues):
        raise ValueError("finding index out of range")
    for i in [j for j in range(len(issues)) if j != selected] + [selected]:
        q = issues[i]
        x, y = q["pixel"]
        r = round(max(12, min(w, h) * (0.064 if i == selected else 0.043)))
        x = int(np.clip(x, 2, w - 2))
        y = int(np.clip(y, 2, h - 2))
        box = (x - r, y - r + y0, x + r, y + r + y0)
        pen.ellipse(box, outline=ink, width=6)
        box = (box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1)
        pen.ellipse(box, outline=color if i == selected else "white", width=3)
        a = int(np.clip(x + r * 0.85, 14, w - 14))
        b = y0 + int(np.clip(y - r * 0.85, 15, h - 15))
        pen.ellipse(
            (a - 13, b - 13, a + 13, b + 13),
            fill=color if i == selected else "white",
            outline=ink,
            width=2,
        )
        label(a, b - 1, str(i + 1), 13, ink, True, "mm")
    q = issues[selected]
    sy = lambda k: y0 + round(scale * k)
    label(sx, sy(19), f'{selected+1:02d}   {q["code"]}', 16, warn, True)
    jp = hasattr(font(15), "path")
    label(sx, sy(49), q["problem"] if jp else q["code"], 23, "white", True)
    label(sx, sy(94), q["object"] + ("  ×  " + q["other"] if "other" in q else ""), 15)
    for a in (132, 298):
        pen.line((sx, sy(a), w + panel - margin, sy(a)), fill="#41545f")
    label(sx, sy(149), "MEASURED", 13, pale, True)
    label(sx, sy(174), f'{q["value"]:.5g}  {q["unit"]}', 29, "white", True)
    label(sx, sy(236), f'Limit    {q["bound"]}     /     {q["control"]}', 15)
    label(
        sx,
        sy(263),
        "Pixel    %d, %d" % tuple(q["pixel"])
        + (f'     Frame  {q["frame"]}' if "frame" in q else ""),
        15,
    )
    label(sx, sy(315), "SUGGESTION", 13, color, True)
    label(
        sx,
        sy(341),
        q["suggestion"] if jp else "See JSON for repair instructions.",
        16,
        "white",
    )
    if q["xyz_m"] is not None:
        label(sx, sy(399), "XYZ   /   METRES", 12, pale, True)
        label(sx, sy(422), "   ".join(f"{v:.3f}" for v in q["xyz_m"]), 16, "white")
    return board


def check(path, sidecar=None, frame=0, overrides=None):
    parts, points, cam, meta, notes = read(path, sidecar, frame)
    v = View(cam, meta, parts)
    thresholds = limits(overrides)
    doctor = Doctor(v, points, meta, thresholds, notes)
    issues = doctor.run()
    report = dict(
        schema=1,
        frame=frame,
        dimensions_px=[v.w, v.h],
        triangles=sum(len(p.f) for p in parts),
        actors=len(doctor.cast),
        checked=sorted(set(doctor.groups)),
        limitations=doctor.notes,
        thresholds=thresholds,
        findings=issues,
    )
    return report, v


def save(report, v, out, selected=0):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mark(v, report["findings"], selected).save(out / "view.png", compress_level=2)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("--sidecar", type=Path)
    p.add_argument("--limits", type=Path)
    p.add_argument("--frame", type=int, default=0)
    p.add_argument("--finding", type=int, default=1)
    p.add_argument("--out", type=Path, default=Path("review"))
    args = p.parse_args()
    t = perf_counter()
    over = json.loads(args.limits.read_text(encoding="utf8")) if args.limits else None
    report, v = check(args.model, args.sidecar, args.frame, over)
    save(report, v, args.out, args.finding - 1)
    print(len(report["findings"]), "findings in %.3f s" % (perf_counter() - t))
    for hit in report["findings"]:
        print(hit["code"], hit["object"], hit["value"], hit["unit"], hit["suggestion"])
    for note in report["limitations"]:
        print("SKIPPED OR LIMITED", note)
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
