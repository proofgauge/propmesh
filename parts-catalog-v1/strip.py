"""Alternative renderer for a local horizontal strip of four equal-width images."""

from PIL import Image

VERSION = 1


def render(card, asset, quality):
    with Image.open(asset) as strip:
        if strip.width % 4 or strip.width * strip.height > 16_000_000:
            raise ValueError("横に4等分できる見本が必要")
        w = strip.width // 4
        return [strip.crop((i * w, 0, (i + 1) * w, strip.height)).convert("RGB") for i in range(4)]
