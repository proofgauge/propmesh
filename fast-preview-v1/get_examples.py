"""Optional test fixtures from pinned public releases. No network in the preview renderer."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = "https://raw.githubusercontent.com/clarityframework/bible-props/"
SOLDIERS = "https://raw.githubusercontent.com/proofgauge/morphstage/24ceb7374f07c72cd2e821e694d6f3d5b89c82cc/soldier-1c-v1/"
ROOTS = dict(
    medieval=STAGES + "588ba83075f9c8d352d9232f481d8f0d2910acf0/medieval-v1/glb/",
    court=STAGES + "2d1602e248d11419386497216188e38e1f7fcada/governor-court-1c-v1/assets/",
    human=SOLDIERS + "models/",
    notice=SOLDIERS,
)


def source_name(name):
    if name in ("NOTICE.md", "Apache-2.0.txt"):
        return "notice"
    if name in ("watchman.glb", "recruit.glb", "veteran.glb"):
        return "human"
    if name == "court.glb":
        return "court"
    return "medieval"


def prepare(online=False):
    target = HERE / "fixtures"
    target.mkdir(exist_ok=True)
    pinned = json.loads((HERE / "inputs.json").read_text())
    for name in [
        "NOTICE.md",
        "Apache-2.0.txt",
        *sorted(set(pinned) - {"NOTICE.md", "Apache-2.0.txt"}),
    ]:
        out = target / name
        if out.exists():
            blob = out.read_bytes()
        elif (HERE / "example" / name).exists():
            blob = (HERE / "example" / name).read_bytes()
        elif online:
            with urllib.request.urlopen(ROOTS[source_name(name)] + name, timeout=120) as stream:
                blob = stream.read()
        else:
            raise FileNotFoundError(f"Provide fixtures/{name} or use --online")
        if name in pinned and hashlib.sha256(blob).hexdigest() != pinned[name]:
            raise ValueError("Unexpected fixture version " + name)
        if not out.exists():
            out.write_bytes(blob)
        print(name, len(blob))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--online", action="store_true")
    prepare(p.parse_args().online)
