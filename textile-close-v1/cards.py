"""Write and verify the physical swatch cards. No walkable or sittable surfaces."""

import ast, json, sys
import numpy as np
from catalog import ROOT, KEYS, make
from drape import grid, focus


def card(c):
    d = c.data()
    g = grid(d)
    views = []
    for scale in [1.0, 0.1]:
        p, n = focus(g, d, scale)
        views.append(
            dict(
                eye=(p + n * scale).tolist(),
                look=p.tolist(),
                hour="day",
                says="布の垂れと文様" if scale == 1.0 else "糸の交差と色むら",
            )
        )
    return dict(
        name=c.name,
        kind="prop",
        ja=c.ja,
        words=[c.ja, "布", "textile", c.fiber, c.dye, c.weave],
        module="catalog.py",
        call=f"make({c.name!r})",
        hours=["day"],
        views=views,
        never=["人を載せる床面", "染料や年代の同定"],
        **{
            "from": f"Vector ornaments and weave code (MIT), The Met {c.museum} visual comparison (CC0), references.csv"
        },
    )


def check(write=False):
    for k in KEYS:
        path = ROOT / (k + ".part.json")
        if write:
            path.write_text(
                json.dumps(card(make(k)), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        obj = json.loads(path.read_text(encoding="utf-8"))
        assert obj["module"] == "catalog.py" and not obj.get("stand") and not obj.get("seat")
        expr = ast.parse(obj["call"], mode="eval").body
        assert isinstance(expr, ast.Call) and expr.func.id == "make" and not expr.keywords
        c = make(*map(ast.literal_eval, expr.args))
        assert c.name == k and obj["name"] == k and len(obj["views"]) == 2
        g = grid(c.data())
        assert g[:, :, 1].max() < 0.133
        for view, scale in zip(obj["views"], (1.0, 0.1)):
            a = np.array(view["eye"])
            b = np.array(view["look"])
            v = b - a
            p, n = focus(g, c.data(), scale)
            assert np.linalg.norm(p - b) < 1e-6 and np.linalg.norm(v + n * scale) < 1e-6
            assert v[1] > 0 and (0.133 - a[1]) / v[1] > 1, "backdrop before cloth"
    print(len(KEYS), "cards loaded and verified")


if __name__ == "__main__":
    check("--write" in sys.argv)
