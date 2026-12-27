"""Optional glyph OCR for 160x90 exported covers only. Not a human recognition score."""

import json
import subprocess
import sys
import time
from io import BytesIO
from pathlib import Path

from layout import COVERS, TEXT, caption
from PIL import Image, ImageOps


def read(img, layout):
    tic = time.perf_counter()
    x, y, s, vert = TEXT[layout]
    margin = s * 90 * 0.54
    # Glyph cells are rearranged into a line, without using a candidate string.
    full = Image.open(img)
    q = round(margin * 2)
    strip = Image.new("RGB", (3 * q, q), "black")
    for i in range(3):
        dt = (i - 1) * q
        x1 = int(round(160 * x + dt * (not vert) - q / 2))
        y1 = int(round(90 * y + dt * vert - q / 2))
        strip.paste(full.crop((x1, y1, x1 + q, y1 + q)), (i * q, 0))
    cut = ImageOps.invert(strip.convert("L"))
    ink = cut.resize((cut.width * 4, cut.height * 4), Image.Resampling.BICUBIC).point(
        lambda a: max(0, min(255, 2 * a - 60))
    )
    buf = BytesIO()
    ImageOps.expand(ink, border=18, fill=255).save(buf, "PNG")
    cmd = ["tesseract", "stdin", "stdout", "-l", "jpn", "--psm", "7"]
    out = subprocess.run(cmd, input=buf.getvalue(), capture_output=True, check=True)
    return "".join(out.stdout.decode().split()), time.perf_counter() - tic


def run(root):
    examples = json.loads(Path("examples.json").read_text())
    total = 0
    for i, spec in enumerate(examples, 1):
        for j, shot in enumerate(COVERS, 1):
            text, t = read(root / str(i) / f"{j}.png", shot.title)
            match = text == caption(spec["person"], 160)
            print(i, j, repr(text), round(t, 3), match)
            total += match
    print("matched", total, "of", 8 * len(examples))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
