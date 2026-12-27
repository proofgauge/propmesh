"""Generate six CPU camera studies from a scene description."""

import argparse
import json
import time
from pathlib import Path

from composition import MOODS, proposals
from optics import Stage
from PIL import Image, ImageDraw, ImageFont
from scoring import measure, select_best


def sheet(images, winners):
    h, w = images[0].shape[:2]
    out = Image.new("RGB", (3 * (w + 16) + 16, 2 * (h + 84) + 14), "#151817")
    ctx = ImageDraw.Draw(out)
    f = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=13)
    for j, (rgb, choice) in enumerate(zip(images, winners, strict=True)):
        c = choice["camera"]
        s = choice["score"]
        x = 16 + (j % 3) * (w + 16)
        y = 15 + (j // 3) * (h + 84)
        out.paste(Image.fromarray(rgb), (x, y))
        pale = "#fed18f" if not j else "#e8e4d9"
        ctx.text(
            (x + 4, y + h + 9),
            f"{j + 1:02d}    {c['mm']} mm    h {c['level']:.2f} m    {c['light'].upper()} / {s['measured'].upper()}",
            font=f,
            fill=pale,
        )
        ctx.text((x + w - 7, y + h + 9), f"{s['total']:.1f}", font=f, fill=pale, anchor="ra")
        ctx.text(
            (x + 4, y + h + 35),
            f"Attention {s['attention']:.0f}       Depth {s['depth']:.0f}       Balance {s['balance']:.0f}",
            font=small,
            fill="#b2bdb8",
        )
    return out


def write(path, report):
    path.write_text(
        json.dumps(report, ensure_ascii=False, allow_nan=False, indent=1) + "\n", encoding="utf8"
    )


def relight(stage, picks):
    """Try a narrower bounded key if even the brightest view reads as a silhouette."""
    if len({p["score"]["measured"] for p in picks}) > 1:
        return
    from composition import direction

    dark = picks[0]["score"]["measured"] == "dark"
    attempts = []
    for index, p in enumerate(picks):
        cam = p["camera"]
        if cam["light"] == "back":
            continue
        key = direction(cam, int(cam["light"] == "right"), dark)
        for gain in [2.4, 5.6, 11.5] if dark else [1]:
            test = dict(
                cam,
                tone="light" if dark else "dark",
                sun=key.tolist(),
                source=(stage.center + key * (1.507 if dark else 2.38)).tolist(),
                spot_gain=gain,
            )
            attempts.append((index, test))
    pool = []

    def ok(score):
        return (
            score
            and (score["measured"] == "light") == dark
            and abs(score["subject_luma"] - score["background_luma"]) > 3
        )

    for (j, c), im in zip(attempts, stage.render([c for _, c in attempts], 192), strict=True):
        s = measure(stage, c, im)
        if ok(s):
            pool.append((s["total"] - picks[j]["score"]["total"] - 0.56 * c["spot_gain"], j, c))
    for _, j, c in sorted(pool, key=lambda t: -t[0])[:4]:
        im = stage.render([c], 448, 2)[0]
        s = measure(stage, c, im)
        if ok(s):
            picks[j] = dict(camera=c, score=s, image=im[0])
            return


def solve(stage, folder=None):
    t = time.perf_counter()
    cams = proposals(stage)
    scored = []
    for c, img in zip(cams, stage.render(cams, 160, 1, False), strict=True):
        score = measure(stage, c, img)
        if score is not None:
            scored.append(dict(camera=c, score=score))
    # Preserve a diverse shortlist, then re-evaluate every finalist on the actual displayed pixels.
    while True:
        picks = select_best(scored)
        final = stage.render([q["camera"] for q in picks], 448, 2)
        for q, im in zip(picks, final, strict=True):
            q["score"] = measure(stage, q["camera"], im)
            q["image"] = im[0]
        bad = [p["camera"]["point"] for p in picks if p["score"] is None]
        if not bad:
            break
        scored = [q for q in scored if q["camera"]["point"] not in bad]
    relight(stage, picks)
    picks.sort(key=lambda x: -x["score"]["total"])
    images = [q.pop("image") for q in picks]
    report = dict(
        lead=stage.row["lead"],
        mood=stage.row["mood"],
        shortlist=len(cams),
        valid=len(scored),
        choices=picks,
    )
    if folder:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        sheet(images, picks).save(folder / "sheet.jpg", quality=94, subsampling=0)
        for i, rgb in enumerate(images):
            Image.fromarray(rgb).save(folder / f"{i + 1}.png")
    report["choose_seconds"] = round(time.perf_counter() - t, 5)
    return report, images


def choose(row, folder, output):
    t = time.perf_counter()
    if row["mood"] not in MOODS:
        raise ValueError(f"Unknown mood. Use {list(MOODS)}")
    with Stage(row, folder) as stage:
        result, _ = solve(stage, output)
    result["seconds"] = round(time.perf_counter() - t, 5)
    if output:
        write(Path(output) / "cameras.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("json", type=Path)
    p.add_argument("--row", type=int, default=1)
    p.add_argument("--assets", type=Path)
    p.add_argument("--out", type=Path, default=Path("out/choices"))
    p.add_argument("--previous", type=Path, nargs="+")
    p.add_argument("--mood", choices=list(MOODS))
    args = p.parse_args()
    row = json.loads(args.json.read_text(encoding="utf8"))
    if isinstance(row, list):
        row = row[args.row - 1]
    if args.previous:
        row["previous"] = [
            json.loads(f.read_text())["choices"][0]["camera"] for f in args.previous[-2:]
        ]
    if args.mood:
        row["mood"] = args.mood
    res = choose(row, args.assets or args.json.parent, args.out)
    print(args.out / "sheet.jpg", res["seconds"], "s")
