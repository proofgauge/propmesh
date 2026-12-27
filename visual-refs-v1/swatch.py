"""Summarize the central colours of an OA object, keeping only sRGB measurements."""

import io
from urllib.parse import urlsplit

import numpy as np
import requests
from PIL import Image

API = "https://collectionapi.metmuseum.org/public/collection/v1/objects/"


def measure(payload):
    # Measure pixel distributions, with a weak preference for central subjects.
    # Avoid assigning a grey studio surround as the main tone of thin objects.
    with Image.open(io.BytesIO(payload)) as im:
        pic = im.convert("RGB")
        pic.thumbnail((240, 240))
        a = np.asarray(pic, dtype=np.float32)
    h, w, _ = a.shape
    y, x = np.mgrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
    r2 = x * x + y * y
    frame = a[(abs(x) > 0.88) & (abs(y) > 0.88)]
    if len(frame) < 4:
        raise ValueError("insufficient field")
    back = np.median(frame, axis=0)
    dist = np.linalg.norm(a - back, axis=2)
    sigma = np.median(np.linalg.norm(frame - back, axis=1))
    mask = (abs(x) < 0.828) & (abs(y) < 0.828)
    enough = (dist > max(32, 3.4 * sigma)) & mask
    simple = sigma < 24 and enough.sum() >= 0.045 * mask.sum()
    mask = enough if simple else (r2 < 0.49)
    samples = a[mask]
    if len(samples) < 32:
        raise ValueError("too small")
    # Select observed values near three luma quantiles, never synthesize an image.
    light = samples @ np.array([0.2126, 0.7152, 0.0722])
    bands = np.quantile(light, [0.18, 0.5, 0.82])
    result = []
    for target in bands:
        group = samples[abs(light - target) <= 4]
        if not len(group):
            group = samples[[np.argmin(abs(light - target))]]
        center = np.median(group, 0)
        rgb = group[np.argmin(((group - center) ** 2).sum(1))]
        result.append("#{:02X}{:02X}{:02X}".format(*tuple(map(int, rgb))))
    return " ".join(result)


def swatch(k, number, domain):
    if domain != "Public Domain":
        raise ValueError("no public label")
    res = requests.get(API + str(int(k)), timeout=(7, 25))
    res.raise_for_status()
    record = res.json()
    if not (
        record["objectID"] == int(k)
        and record["isPublicDomain"] is True
        and record["accessionNumber"] == number
    ):
        raise ValueError("OA status or identity differs")
    src = record["primaryImageSmall"]
    u = urlsplit(src)
    if (
        u.scheme != "https"
        or u.hostname != "images.metmuseum.org"
        or not u.path.startswith("/CRDImages/")
        or "/web-large/" not in u.path
    ):
        raise ValueError("no confirmed preview")
    initial = requests.get(src, timeout=(8, 30), allow_redirects=False)
    if initial.is_redirect:
        nxt = initial.headers.get("location")
        if nxt != src.replace("https://images.metmuseum.org/", "https://images2.metmuseum.org/"):
            raise ValueError("unexpected CDN")
        initial.close()
        initial = requests.get(nxt, timeout=(8, 30), allow_redirects=False)
    with initial as im:
        im.raise_for_status()
        if im.status_code != 200 or not im.headers.get("content-type", "").lower().startswith(
            "image/"
        ):
            raise ValueError("no picture")
        return measure(im.content)
