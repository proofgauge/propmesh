"""Common camera setups for side-by-side renders."""

from pathlib import Path
import sys

groups = [
    ["terracotta", "iron", "cedar"],
    ["plaster", "road_earth"],
    ["oak", "cedar", "olive", "sycamore_fig", "old_planks", "charred_wood", "plywood"],
    ["bronze", "silver", "gold", "iron"],
    ["verdigris", "rust"],
    ["basalt", "marble_green", "marble_purple", "marble_white"],
    ["sandal_leather", "belt_leather", "papyrus", "parchment"],
]


def cases():
    for group, names in enumerate(groups, 1):
        for name in names:
            yield str(group) + "_" + name


def recipe(case):
    group, name = case.split("_", 1)
    return dict(
        name=name,
        age={
            "1": 1.0,
            "2": 0.89,
            "3": 0.32,
            "4": 0.48,
            "5": 0.67,
            "6": 0.24,
            "7": 0.36,
        }[group],
        resolution=2048 if group in "236" else 1024,
        seed=17,
        edge_wear=0.95 if group == "1" else 0.5,
    )


def load(root, alias="bench_materials"):
    import importlib.util

    root = Path(root).resolve()
    package = importlib.util.spec_from_file_location(
        alias, root / "materials" / "__init__.py"
    )
    api = importlib.util.module_from_spec(package)
    sys.modules[package.name] = api
    package.loader.exec_module(api)
    return api


if __name__ == "__main__":
    import time

    lib = load(sys.argv[1])
    for case in list(cases()):
        start = time.monotonic()
        spec = lib.Settings(**recipe(case))
        directory = sys.argv[2]
        lib.maps.cache(spec, directory)
        if spec.resolution >= 2048 and spec.spec.period > 0.72:
            lib.maps.micro(spec, directory)
        print(case, round(time.monotonic() - start, 4), flush=True)
