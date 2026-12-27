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
    metal: float = 0.
    transmit: float = 0.
    ior: float = 1.49
    coat: float = 0.
    sheen: float = 0.
    scatter: float = 0.


R = Recipe
LIBRARY = {
    'limestone': R('石灰岩・切り石','stone','cbbb9f','887454',2.48,9,.78),
    'limestone_rock': R('石灰岩・自然岩','stone','a89a80','584637',2.71,27,.89),
    'limestone_floor': R('石灰岩・磨いた床','stone','d3c2a6','988057',2.67,2.5,.29),
    'basalt': R('玄武岩','stone','49494a','202022',2.25,14,.77),
    'marble_white': R('白大理石','marble','e3dfd6','535669',2.70,1.2,.25,scatter=.035),
    'marble_green': R('緑大理石','marble','26483e','e7dfbc',2.74,1.6,.28),
    'marble_purple': R('赤紫の斑岩質大理石','marble','723440','e8c1ab',2.45,1.4,.25),
    'sandstone': R('砂岩','stone','cc9765','884931',2.6,13,.83),
    'adobe': R('日干しれんが','earth','ae8560','64412b',1.07,10,.9),
    'brick': R('焼きれんが','earth','b45533','51281e',.88,6.3,.81),
    'plaster': R('石灰しっくい','earth','e1d7bf','967152',2.42,9,.83),
    'clay': R('粘土','earth','996045','694635',.65,4.4,.6),
    'terracotta': R('素焼きの器','earth','ba6138','753320',.61,2.4,.54),
    'road_earth': R('道の土','earth','907056','4a3525',2.76,18,.88),
    'sand': R('砂','earth','d6b57f','977448',2.13,8,.84),
    'oak': R('オーク','wood','a57448','522f1a',1.23,2.5,.52),
    'cedar': R('杉','wood','ce9061','884126',1.54,2.2,.51),
    'olive': R('オリーブ','wood','c29254','533117',.84,1.4,.39),
    'sycamore_fig': R('いちじく桑','wood','cfa97c','8d6346',1.19,2.3,.62),
    'old_planks': R('古い板','wood','866749','473323',2.62,9,.76),
    'charred_wood': R('焼けた木','wood','352e29','110f0c',.93,6.2,.76),
    'wool_coarse': R('粗い毛織り','cloth','74533d','ae8967',.24,2.1,.85,sheen=.32),
    'wool_fine': R('細い毛織り','cloth','743634','b25f4a',.128,.87,.73,sheen=.37),
    'wool_worn': R('擦れた毛織り','cloth','655946','b29d7b',.246,1.7,.86,sheen=.21),
    'linen': R('生成りの亜麻','cloth','bfab85','ebdbb8',.148,1.15,.76,sheen=.21),
    'linen_white': R('晒した亜麻','cloth','e8e5db','c7bfa9',.12,.8,.74,sheen=.19),
    'silk': R('絹','cloth','58325d','b76c6a',.082,.39,.29,sheen=.58),
    'goat_tent': R('山羊毛の天幕','cloth','312621','8b7356',.352,2.9,.85,sheen=.23),
    'sandal_leather': R('サンダルの革','hide','8a4827','391c11',.46,1.7,.56),
    'belt_leather': R('帯の革','hide','5a2d1b','bf7c48',.39,.86,.4),
    'parchment': R('羊皮紙','hide','e4ca96','a3764e',.49,.55,.59,scatter=.022),
    'papyrus': R('パピルス','hide','cd9d57','83521f',.39,.9,.74),
    'bronze': R('磨いた青銅','metal','c78f53','51412b',.62,.6,.245,1.),
    'verdigris': R('緑青の浮いた青銅','metal','a07441','4d9a87',.69,2.5,.33,1.),
    'iron': R('黒鉄','metal','51535a','1a191d',.84,1.2,.38,.93),
    'rust': R('さびた鉄','metal','636367','b14f1e',.82,3.2,.42,.93),
    'silver': R('銀','metal','e8e7e4','473d45',.46,.38,.16,1.),
    'gold': R('金','metal','ffcb63','b96a22',.51,.43,.2,1.),
    'lead': R('鉛','metal','737883','c4c8c1',.76,1.8,.48,.89),
    'wax': R('蜜ろう','organic','e6bc64','a8652b',.36,1.2,.45,scatter=.28),
    'oil': R('油','organic','d79828','995c14',.47,.46,.095,transmit=.65,ior=1.47,coat=.37),
    'ink': R('墨','organic','201e21','5c4c42',.32,.48,.27,coat=.21),
    'bone': R('骨','organic','dcc7a0','785b38',.37,.97,.52,scatter=.05),
    'ivory': R('象牙','organic','e7d6ae','ad8055',.4,.45,.3,scatter=.115),
    'ancient_glass': R('気泡入りの古代ガラス','glass','90c6b2','487e71',.54,1.1,.184,transmit=.79,ior=1.51),
    'straw': R('わら','fibre','ce9a42','724320',.67,6.4,.73),
    'rope': R('撚り縄','fibre','ae854c','5b4129',.245,4.9,.78,sheen=.22),
    'bread': R('パンの皮','organic','cb742b','60301a',.43,7.4,.75,scatter=.04),
    'ash': R('灰','organic','aba59a','3d3836',.64,4.3,.94),
    'charcoal': R('炭','organic','343239','0c0b0e',.55,7,.62),
    'asphalt': R('アスファルト','road','4c4949','a49a84',2.53,8.6,.81),
    'painted_wall': R('ペンキの壁','earth','79a196','bbb6a3',2.68,3.8,.55),
    'plywood': R('合板','wood','d3ac7c','ae6b3d',2.5,1.8,.51),
    'cotton': R('綿織物','cloth','547695','a9c4ce',.13,.7,.74,sheen=.26),
    'car_paint': R('自動車の塗装','metal','a1111d','e56842',.6,.145,.24,.55,coat=1.),
    'window_glass': R('窓ガラス','glass','e0f1ec','a0b1ac',2.5,.18,.032,transmit=.985,ior=1.52),
}
ALIASES = dict(ashlar='limestone',rock='limestone_rock',polished_limestone='limestone_floor',
               marble='marble_white',porphyry='marble_purple',mudbrick='adobe',
               fired_brick='brick',lime_plaster='plaster',pottery='terracotta',earth='road_earth',
               sycamore='sycamore_fig',planks='old_planks',burnt_wood='charred_wood',
               wool='wool_coarse',goat_hair='goat_tent',leather='sandal_leather',
               patina='verdigris',black_iron='iron',rusty_iron='rust',glass='ancient_glass')
