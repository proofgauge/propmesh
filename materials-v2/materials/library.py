"""Physical tile widths are in metres. Colours describe a dry, clean surface in sRGB."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Recipe:
    label: str
    family: str
    base: str
    accent: str
    period: float
    depth: float  # peak-to-valley range, millimetres
    rough: float
    metal: float = 0.0
    transmit: float = 0.0
    ior: float = 1.49
    coat: float = 0.0
    sheen: float = 0.0
    scatter: float = 0.0


R = Recipe
LIBRARY = {
    "limestone": R("石灰岩・切り石", "stone", "cbbb9f", "887454", 2.48, 9, 0.78),
    "limestone_rock": R("石灰岩・自然岩", "stone", "a89a80", "584637", 2.71, 27, 0.89),
    "limestone_floor": R(
        "石灰岩・磨いた床", "stone", "d3c2a6", "988057", 2.67, 2.5, 0.29
    ),
    "basalt": R("玄武岩", "stone", "49494a", "202022", 2.25, 14, 0.77),
    "marble_white": R(
        "白大理石", "marble", "e3dfd6", "535669", 2.70, 1.2, 0.25, scatter=0.035
    ),
    "marble_green": R("緑大理石", "marble", "26483e", "e7dfbc", 2.74, 1.6, 0.28),
    "marble_purple": R(
        "赤紫の斑岩質大理石", "marble", "723440", "e8c1ab", 2.45, 1.4, 0.25
    ),
    "sandstone": R("砂岩", "stone", "cc9765", "884931", 2.6, 13, 0.83),
    "adobe": R("日干しれんが", "earth", "ae8560", "64412b", 1.07, 10, 0.9),
    "brick": R("焼きれんが", "earth", "b45533", "51281e", 0.88, 6.3, 0.81),
    "plaster": R("石灰しっくい", "earth", "e1d7bf", "967152", 2.42, 9, 0.83),
    "clay": R("粘土", "earth", "996045", "694635", 0.65, 4.4, 0.6),
    "terracotta": R("素焼きの器", "earth", "ba6138", "753320", 0.61, 2.4, 0.54),
    "road_earth": R("道の土", "earth", "907056", "4a3525", 2.76, 18, 0.88),
    "sand": R("砂", "earth", "d6b57f", "977448", 2.13, 8, 0.84),
    "oak": R("オーク", "wood", "a57448", "522f1a", 1.23, 2.5, 0.52),
    "cedar": R("杉", "wood", "ce9061", "884126", 1.54, 2.2, 0.51),
    "olive": R("オリーブ", "wood", "c29254", "533117", 0.84, 1.4, 0.39),
    "sycamore_fig": R("いちじく桑", "wood", "cfa97c", "8d6346", 1.19, 2.3, 0.62),
    "old_planks": R("古い板", "wood", "866749", "473323", 2.62, 9, 0.76),
    "charred_wood": R("焼けた木", "wood", "352e29", "110f0c", 0.93, 6.2, 0.76),
    "wool_coarse": R(
        "粗い毛織り", "cloth", "74533d", "ae8967", 0.24, 2.1, 0.85, sheen=0.32
    ),
    "wool_fine": R(
        "細い毛織り", "cloth", "743634", "b25f4a", 0.128, 0.87, 0.73, sheen=0.37
    ),
    "wool_worn": R(
        "擦れた毛織り", "cloth", "655946", "b29d7b", 0.246, 1.7, 0.86, sheen=0.21
    ),
    "linen": R(
        "生成りの亜麻", "cloth", "bfab85", "ebdbb8", 0.148, 1.15, 0.76, sheen=0.21
    ),
    "linen_white": R(
        "晒した亜麻", "cloth", "e8e5db", "c7bfa9", 0.12, 0.8, 0.74, sheen=0.19
    ),
    "silk": R("絹", "cloth", "58325d", "b76c6a", 0.082, 0.39, 0.29, sheen=0.58),
    "goat_tent": R(
        "山羊毛の天幕", "cloth", "312621", "8b7356", 0.352, 2.9, 0.85, sheen=0.23
    ),
    "sandal_leather": R("サンダルの革", "hide", "8a4827", "391c11", 0.46, 1.7, 0.56),
    "belt_leather": R("帯の革", "hide", "5a2d1b", "bf7c48", 0.39, 0.86, 0.4),
    "parchment": R(
        "羊皮紙", "hide", "e4ca96", "a3764e", 0.49, 0.55, 0.59, scatter=0.022
    ),
    "papyrus": R("パピルス", "hide", "cd9d57", "83521f", 0.39, 0.9, 0.74),
    "bronze": R("磨いた青銅", "metal", "c78f53", "51412b", 0.62, 0.6, 0.245, 1.0),
    "verdigris": R(
        "緑青の浮いた青銅", "metal", "a07441", "4d9a87", 0.69, 2.5, 0.33, 1.0
    ),
    "iron": R("黒鉄", "metal", "51535a", "1a191d", 0.84, 1.2, 0.38, 0.93),
    "rust": R("さびた鉄", "metal", "636367", "b14f1e", 0.82, 3.2, 0.42, 0.93),
    "silver": R("銀", "metal", "e8e7e4", "473d45", 0.46, 0.38, 0.16, 1.0),
    "gold": R("金", "metal", "ffcb63", "b96a22", 0.51, 0.43, 0.2, 1.0),
    "lead": R("鉛", "metal", "737883", "c4c8c1", 0.76, 1.8, 0.48, 0.89),
    "wax": R("蜜ろう", "organic", "e6bc64", "a8652b", 0.36, 1.2, 0.45, scatter=0.28),
    "oil": R(
        "油",
        "organic",
        "d79828",
        "995c14",
        0.47,
        0.46,
        0.095,
        transmit=0.65,
        ior=1.47,
        coat=0.37,
    ),
    "ink": R("墨", "organic", "201e21", "5c4c42", 0.32, 0.48, 0.27, coat=0.21),
    "bone": R("骨", "organic", "dcc7a0", "785b38", 0.37, 0.97, 0.52, scatter=0.05),
    "ivory": R("象牙", "organic", "e7d6ae", "ad8055", 0.4, 0.45, 0.3, scatter=0.115),
    "ancient_glass": R(
        "気泡入りの古代ガラス",
        "glass",
        "90c6b2",
        "487e71",
        0.54,
        1.1,
        0.184,
        transmit=0.79,
        ior=1.51,
    ),
    "straw": R("わら", "fibre", "ce9a42", "724320", 0.67, 6.4, 0.73),
    "rope": R("撚り縄", "fibre", "ae854c", "5b4129", 0.245, 4.9, 0.78, sheen=0.22),
    "bread": R(
        "パンの皮", "organic", "cb742b", "60301a", 0.43, 7.4, 0.75, scatter=0.04
    ),
    "ash": R("灰", "organic", "aba59a", "3d3836", 0.64, 4.3, 0.94),
    "charcoal": R("炭", "organic", "343239", "0c0b0e", 0.55, 7, 0.62),
    "asphalt": R("アスファルト", "road", "4c4949", "a49a84", 2.53, 8.6, 0.81),
    "painted_wall": R("ペンキの壁", "earth", "79a196", "bbb6a3", 2.68, 3.8, 0.55),
    "plywood": R("合板", "wood", "d3ac7c", "ae6b3d", 2.5, 1.8, 0.51),
    "cotton": R("綿織物", "cloth", "547695", "a9c4ce", 0.13, 0.7, 0.74, sheen=0.26),
    "car_paint": R(
        "自動車の塗装", "metal", "a1111d", "e56842", 0.6, 0.145, 0.24, 0.55, coat=1.0
    ),
    "window_glass": R(
        "窓ガラス",
        "glass",
        "e0f1ec",
        "a0b1ac",
        2.5,
        0.18,
        0.032,
        transmit=0.985,
        ior=1.52,
    ),
}
ALIASES = dict(
    ashlar="limestone",
    rock="limestone_rock",
    polished_limestone="limestone_floor",
    marble="marble_white",
    porphyry="marble_purple",
    mudbrick="adobe",
    fired_brick="brick",
    lime_plaster="plaster",
    pottery="terracotta",
    earth="road_earth",
    sycamore="sycamore_fig",
    planks="old_planks",
    burnt_wood="charred_wood",
    wool="wool_coarse",
    goat_hair="goat_tent",
    leather="sandal_leather",
    patina="verdigris",
    black_iron="iron",
    rusty_iron="rust",
    glass="ancient_glass",
)
