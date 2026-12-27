"""Create, describe and export each independent object."""

import argparse
from cladding import cladding
from fuel import fuel
from money import money
from leather import tool
from export import ROOT, save
import numpy as np
import json

INDEX = {
    "slab": ("白大理石の板", "大理石 白い石 仕上げ 壁材 marble slab wall"),
    "bookmatch": (
        "左右に開いた大理石",
        "大理石 開き 壁板 石目 bookmatched marble pair",
    ),
    "lining": (
        "円形の壁と床の石張り",
        "丸い広間 床 大理石 石張り rotunda marble revetment",
    ),
    "cold": ("消えた枝炭", "炭 燃えさし 消し炭 spent charcoal branch"),
    "burning": ("火の付いた枝炭", "炭 残り火 赤い火 live charcoal embers"),
    "brazier": ("炭の火鉢", "火鉢 炭 火 暖をとる brazier fire"),
    "basket": ("炭を入れたかご", "かご 消し炭 炭かご charcoal basket"),
    "silver": ("横顔の銀貨", "銀 銀貨 お金 横顔 coin silver profile"),
    "scatter": (
        "革のさいふと床の銀貨",
        "さいふ 財布 銀貨 散らばった 床 pouch scattered silver coins",
    ),
    "pile": (
        "革のさいふと銀貨の山",
        "さいふ 財布 銀貨 山 積んだ purse stacked silver coins",
    ),
    "sandals": (
        "革のサンダル一足",
        "ぬいだ サンダル 革 くつ 履物 sandals leather pair",
    ),
    "whip": ("革ひものむち", "むち 鞭 革ひも whip leather lash"),
    "staff": ("羊飼いのつえ", "羊飼い 杖 つえ 枝 牧者 shepherd staff crook"),
    "stand": ("金の七枝の灯台", "灯台 燭台 金 七つ枝 七枝 神殿 lampstand gold menorah"),
}


def make(name, seed=17):
    if name not in INDEX or type(seed) != int or seed < 0:
        raise ValueError("unknown model or seed")
    if name in ("slab", "bookmatch", "lining"):
        return cladding(name, seed)
    if name in ("cold", "burning", "brazier", "basket"):
        return fuel(name, seed)
    if name in ("silver", "scatter", "pile"):
        return money(name, seed)
    return tool(name, seed)


def points(model):
    return np.vstack([v[:, :3] for v, f in model.fitted().values()])


def descriptor(name, model):
    ja, words = INDEX[name]
    p = points(model)
    size = np.ptp(p, axis=0)
    look = (p.min(0) + p.max(0)) * 0.5
    if name == "lining":
        look = np.array([0.0, 0.0, 0.939])
        eye = [0, -8, 1.53]
        lens = 36 * np.linalg.norm(eye - look) / 9.08
        says = "中央で左右に開く壁板と手前の床"
    else:
        a, e = (
            (-1.32, 0.22) if name in ("slab", "bookmatch", "stand") else (-1.35, 0.864)
        )
        direction = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
        eye = (look + direction * size.max() * 3.7).tolist()
        lens = 36.0
        says = ja + "の全体"
    sun = np.array([-0.493, -0.36, 1.363])
    return dict(
        name=name,
        kind="prop",
        ja=ja,
        words=words.split(),
        module="build.py",
        call=f"make('{name}', seed=17)",
        world="bible",
        hours=["day", "dusk", "night"],
        size_m=size.round(7).tolist(),
        views=[
            dict(eye=eye, look=look.tolist(), lens=float(lens), hour="day", says=says)
        ],
        light={"sun": (sun / np.linalg.norm(sun)).tolist()},
        never=["個別の出土品の実測復元として扱わない", "人体の足場や着席用に使わない"],
        **{
            "from": "Procedural. See SOURCES.md for the two base packages and licence terms."
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("models", nargs="*")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--out")
    args = parser.parse_args()
    if args.seed != 17 and not args.out:
        parser.error("use --out with a custom seed")
    folder = ROOT / args.out if args.out else ROOT / "models"
    folder.mkdir(parents=True, exist_ok=True)
    for key in args.models or INDEX:
        obj = make(key, args.seed)
        path = folder / (key + ".glb")
        faces = save(obj, path)
        if not args.out:
            info = descriptor(key, obj)
            (ROOT / "src" / (key + ".part.json")).write_text(
                json.dumps(info, indent=2, ensure_ascii=False) + "\n"
            )
        print(key, path.stat().st_size, faces, flush=True)


if __name__ == "__main__":
    main()
