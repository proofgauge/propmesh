"""Designs on a 1200 x 675 cartoon. All strokes, including type, originate here."""

import re
import xml.etree.ElementTree as ET
from math import cos, pi, sin
from pathlib import Path

import cv2
import numpy as np

# Shallow earth palette and stepped flesh and garment lights
palette = dict(
    ink="342127",
    umber="63322a",
    hair="723c25",
    chestnut="a4582f",
    terra="be6a47",
    flesh="df9359",
    light="f6c888",
    ivory="ffeab5",
    gold="d69a37",
    leaf="fac85c",
    ground="bf7e2d",
    ruby="aa3529",
    wine="681d29",
    scarlet="dc5634",
    sky="689cb4",
    lapis="235488",
    navy="152944",
    spruce="175452",
    jade="408478",
    mint="91b384",
    linen="f4deb2",
    page="e4c487",
    snow="fff6d9",
    wood="542b19",
)
# Capitals in ten units. Direct mappings where alphabets share majuscule forms.
glyph = dict(
    A="0 10 4 0 8 10/2 6 6 6",
    B="0 0 0 10 5 10 7 9 7 6 5 5 0 5 5 5 6.5 4 6.5 1 5 0 0 0",
    C="7 1 5 0 2 0 0 2 0 8 2 10 5 10 7 9",
    D="0 0 0 10 4 10 7 8 7 2 4 0 0 0",
    E="7 0 0 0 0 10 7 10/0 5 5 5",
    F="7 0 0 0 0 10/0 5 5 5",
    G="7 2 6 0 2 0 0 2 0 8 2 10 5 10 7 8 7 5 4 5",
    H="0 0 0 10/7 0 7 10/0 5 7 5",
    I="2 0 2 10/0 0 4 0/0 10 4 10",
    L="0 0 0 10 7 10",
    M="0 10 0 0 4 7 8 0 8 10",
    N="0 10 0 0 7 10 7 0",
    O="2 0 5 0 7 2 7 8 5 10 2 10 0 8 0 2 2 0",
    P="0 10 0 0 5 0 7 2 7 4 5 6 0 6",
    R="0 10 0 0 5 0 7 2 7 4 5 6 0 6/3 6 7 10",
    S="7 1 5 0 2 0 0 1 0 4 7 6 7 9 5 10 2 10 0 9",
    T="0 0 8 0/4 0 4 10",
    V="0 0 4 10 8 0",
    W="0 0 2 10 5 4 8 10 10 0",
    X="0 0 7 10/7 0 0 10",
    Y="0 0 4 5 8 0/4 5 4 10",
)


def text(s, x, y, w, h, c="ink", pen=1.48):
    def advance(ch):
        return {" ": 5, "I": 7, "M": 12, "W": 14}.get(ch, 11)

    dx = w / (sum(map(advance, s)) - 3)
    for ch in s:
        if ch != " ":
            for seg in glyph[ch].split("/"):
                xy = np.array(seg.split(), float).reshape(-1, 2)
                stroke(c, pen * min(dx, h / 10), xy * [dx, h / 10] + [x, y])
                for i in [0, -1]:
                    u, v = xy[i] * [dx, h / 10] + [x, y]
                    stroke(c, 0.7 * min(dx, h / 10), [(u - dx, v), (u + dx, v)])
        x += advance(ch) * dx


def stroke(c, w, p):
    path("none", p, c, w)


def path(fill, p, line="ink", width=3):
    if isinstance(p, str):
        d = "M" + p
    else:
        d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in p) + (" Z" if fill != "none" else "")
    attrs = dict(d=d, fill=fill, stroke=line)
    for key, c in [("fill", fill), ("stroke", line)]:
        if c != "none":
            attrs[key] = "#" + palette[c]
    attrs["stroke-width"] = str(width)
    ET.SubElement(root, "path", attrs)


def dot(x, y, r, c, edgecolor="none", w=1, b=None):
    ET.SubElement(
        root,
        "ellipse",
        dict(
            cx=str(x),
            cy=str(y),
            rx=str(r),
            ry=str(b or r),
            fill="#" + palette[c] if c != "none" else c,
            stroke="#" + palette[edgecolor] if edgecolor != "none" else edgecolor,
            **{"stroke-width": str(w)},
        ),
    )


def box(x, y, X, Y, c, edgecolor="none", w=2):
    path(c, [(x, y), (X, y), (X, Y), (x, Y)], edgecolor, w)


def star(x, y, r, c="leaf", n=8):
    path(
        c,
        [
            (
                x + sin(pi * i / n) * r * (0.35 if i % 2 else 1),
                y + cos(pi * i / n) * r * (0.35 if i % 2 else 1),
            )
            for i in range(n * 2)
        ],
        "none",
    )


def rose(x, y, r):
    dot(x, y, r, "wine", "leaf", 2)
    for a in np.arange(6) * pi / 3:
        dot(x + 0.54 * r * cos(a), y + 0.54 * r * sin(a), r * 0.24, "ivory")
    dot(x, y, r * 0.28, "gold", "ink", 1.5)


def wing(sign):
    def flip(pts):
        return [(600 + (x - 600) * sign, y) for x, y in pts]

    # each pinion grows outwards, with a pale vane and notched tip
    for i in range(12):
        t = i / 11
        x, y = 380 + 134 * t, 203 + 207 * t
        a, b = 139 + 154 * t * t, 195 + 371 * t
        path(
            ["spruce", "jade", "lapis", "navy"][i // 3],
            flip(
                [
                    (x, y),
                    (x - 82, y + 19),
                    (a + 18, b + 18),
                    (a, b - 13),
                    (a + 49, b - 10),
                    (x - 33, y - 53),
                ]
            ),
            "ink",
            5,
        )
        path(
            ["mint", "mint", "sky", "sky"][i // 3],
            flip([(x - 26, y - 36), (a + 19, b), (x - 40, y - 17)]),
            "none",
        )
        stroke("gold", 2.3, flip([(x - 46, y - 9), (a + 27, b + 8)]))
    top = [
        (539, 331),
        (486, 200),
        (402, 141),
        (320, 121),
        (256, 131),
        (149, 164),
        (250, 147),
        (352, 188),
        (405, 292),
        (463, 390),
    ]
    path("ruby", flip(top), "ink", 6)
    for j in range(3):
        for i in range(9):
            a = i / 8
            x, y = 443 - 202 * a + 19 * j, 259 - 124 * sin(a * 1.5) + 32 * j
            dx, dy = -42 - 19 * a, -9 - 31 * (1 - a) + j * 8
            path(
                ["terra", "scarlet", "ruby"][j],
                flip(
                    [
                        (x + 14, y - 11),
                        (x + dx, y + dy),
                        (x + dx + 14, y + dy + 17),
                        (x, y + 12),
                        (x + 14, y + 6),
                    ]
                ),
                "wine",
                2.5,
            )
            stroke("light", 2, flip([(x + 6, y - 5), (x + dx + 18, y + dy + 6)]))
    for j in range(2):
        for i in range(10):
            x = 456 - 183 * i / 9 + 17 * j
            y = 363 - 185 * sin(i * 0.147) + 43 * j
            path(
                ["gold", "terra"][j],
                flip([(x + 3, y - 4), (x - 58, y - 14), (x - 29, y + 15), (x + 9, y + 20)]),
                "umber",
                3,
            )
            stroke("ivory", 2, flip([(x - 43, y - 8), (x - 8, y + 1)]))


def mantle():
    path("navy", "298 630 Q310 459 389 407 L536 357 L689 361 Q818 388 864 466 L925 631 Z", "ink", 6)
    path("flesh", "542 299 L653 290 L669 356 L728 382 Q584 513 455 389 L536 360 Z")
    path("umber", "542 307 L645 328 L553 389 L496 386 L540 356 Z", "none")
    path("light", "636 335 L651 372 L596 404 L617 373 Z", "none")
    path("ruby", "419 633 L433 396 L495 373 Q601 487 699 366 L766 403 L726 634 Z")
    for i in range(6):
        x = 477 + i * 39
        path("wine", [(x, 409 + 11 * sin(i * 0.63)), (x + 33, 564), (x - 12, 628)], "none")
        stroke("scarlet", 5, [(x + 16, 443), (x + 32, 539)])
    path("gold", "451 384 L494 367 Q599 463 696 361 L734 382 Q584 511 451 384 Z", "umber", 4)
    for i in range(12):
        x = 484 + i * 20
        dot(x, 424 - (x - 594) ** 2 / 295, 5, "ivory", "wine", 1.3)
    path("lapis", "302 624 Q311 494 371 427 L470 378 L535 540 L619 622 Z", "navy", 6)
    path("lapis", "433 631 Q680 495 714 369 Q824 407 851 449 L921 636 Z", "navy", 5)
    for i in range(5):
        x = 774 + i * 24
        stroke("navy", 12, f"{x:.1f} {407 + i * 18} Q{x - 11} 556 {495 + 69 * i} 626")
        stroke("sky", 4.2, f"{x + 4:.1f} {410 + i * 18} Q{x + 1} 572 {514 + 69 * i} 626")
        path(
            "navy", [(339 + 21 * i, 507 - i * 23), (382 + 35 * i, 626), (361 + 36 * i, 624)], "none"
        )
        stroke("sky", 4, [(344 + 21 * i, 509 - i * 23), (390 + 35 * i, 607)])
    path("gold", "420 627 Q637 528 704 367 L733 377 Q663 547 492 628 Z", "ink", 4)
    stroke("wine", 4, "465 625 Q660 532 723 372")
    for i in range(11):
        t = i / 11
        dot(713 - 129 * t - 125 * t * t, 386 + 275 * t - 28 * t * t, 5, "leaf", "wine", 2)
    # mantle clasp, cabochon
    for r, c in [(39, "gold"), (29, "leaf"), (23, "wine"), (17, "ruby")]:
        dot(748, 427, r, c, "umber", 2)
    for a in np.arange(14) * pi / 7:
        dot(748 + 33 * cos(a), 427 + 33 * sin(a), 3, "ivory")
    dot(741, 422, 5, "ivory")


def head():
    path(
        "hair",
        "494 328 Q443 284 459 192 C465 51 714 48 731 190 Q746 277 690 362 Q639 386 607 365 L489 359 Z",
        "ink",
        7,
    )
    for i in range(14):
        a = i * 0.241 - 0.13
        x, y = 595 + 121 * cos(a), 219 - 103 * sin(a)
        dot(x, y, 29, "chestnut", "ink", 5)
        dot(x - 2, y + 4, 20, "hair", "umber", 4)
        stroke(
            "gold", 3.3, [(x + 19 * cos(u), y + 19 * sin(u)) for u in [-2.7, -2, -1.5, -1, -0.6]]
        )
    for x in [486, 703]:
        for i in range(4):
            a = x + 7 * sin(i)
            dot(a, 250 + i * 31, 21, "hair", "ink", 4)
            dot(a - 6, 246 + i * 31, 11, "chestnut", "umber", 3)
            stroke(
                "gold", 2.3, [(a - 11, 250 + 31 * i), (a - 8, 239 + 31 * i), (a + 3, 237 + 31 * i)]
            )
    dot(677, 257, 21, "terra", "ink", 4, 31)
    stroke("umber", 4, "674 248 Q704 233 676 275")
    path(
        "terra",
        "501 174 Q521 122 592 137 Q671 125 674 233 L662 282 Q651 313 595 350 Q563 365 540 342 Q499 302 498 272 Q481 225 501 174 Z",
        "ink",
        5,
    )
    path(
        "flesh",
        "502 194 Q530 137 618 158 L644 218 L630 253 L646 267 L621 308 L587 343 L559 342 Q507 298 506 273 Z",
        "none",
    )
    path(
        "light",
        "509 194 L527 167 L584 159 L623 178 L626 204 Q590 191 560 221 Q532 193 509 206 Z",
        "none",
    )
    path("light", "581 262 L628 251 L605 278 L579 289 Z", "none")
    path("light", "505 254 L541 264 L550 290 L517 277 Z", "none")
    path("light", "559 326 Q573 320 594 320 L577 338 Z", "none")
    for x, y, s in [(530, 235, 0.78), (605, 232, 1)]:

        def eye(points, x=x, y=y, s=s):
            return [(x + s * u, y + v) for u, v in points]

        path(
            "umber",
            eye([(-33, -14), (-20, -26), (8, -27), (36, -17), (16, -19), (-7, -21)]),
            "ink",
            1.8,
        )
        path(
            "ivory",
            eye([(-29, 4), (-12, -7), (3, -9), (20, -6), (32, 0), (9, 11), (-8, 12)]),
            "ink",
            3,
        )
        dot(x - 5, y, 10, "umber", "ink", 2)
        dot(x - 6, y, 6, "ink")
        dot(x - 9, y - 3, 2.7, "snow")
        stroke("ink", 4.1, eye([(-28, 2), (-12, -7), (6, -9), (31, 0), (37, -2)]))
        stroke("terra", 3.7, eye([(-25, 9), (-9, 16), (14, 14), (29, 6)]))
        stroke("ivory", 2.3, eye([(-28, -7), (-17, -14), (7, -14)]))
        for i in range(3):
            stroke("ivory", 2, eye([(22 + i * 4, 13), (12 + i * 5, 22)]))
    path("terra", "559 210 Q568 236 568 270 L579 282 L552 284 Z", "none")
    stroke("umber", 3.8, "560 221 L551 272 Q546 285 561 284")
    stroke("ivory", 3.4, "563 230 L561 266 L556 276")
    stroke("umber", 3.5, "566 283 Q582 272 578 284")
    path("ruby", "541 304 L560 296 L569 299 L577 295 L601 301 Q568 326 541 304 Z", "terra", 1.5)
    stroke("ink", 2.8, "541 304 L561 302 L568 304 L577 301 L600 301")
    stroke("light", 2.7, "558 310 L574 311")
    path(
        "chestnut",
        "483 204 Q464 135 554 112 Q676 79 703 222 L670 238 L652 197 Q597 184 557 147 L518 168 Z",
        "ink",
        5,
    )
    for i in range(4):
        stroke(
            "gold" if i % 2 else "hair",
            3.6,
            f"501 {176 - i * 10} Q544 {137 - i * 8} 574 {140 - i * 6} Q676 {215 - i * 22} 686 {214 - i * 5}",
        )
    stroke("linen", 9, "471 187 Q561 65 712 192")
    stroke("gold", 3, "471 187 Q561 65 712 192")
    rose(572, 135, 18)


def hands():
    # raised hand and sleeve
    path(
        "flesh",
        "382 535 Q399 493 393 467 L367 428 Q362 415 373 417 L400 435 L384 364 Q384 350 394 358 L416 416 L416 351 Q421 336 428 350 L436 419 L459 391 Q476 380 473 399 L461 424 Q483 421 478 440 L456 473 L433 544 Z",
        "ink",
        4.2,
    )
    stroke("umber", 3.5, "459 425 L443 446 L428 438 Q419 431 431 428 L445 431 L460 408")
    stroke("umber", 3.5, "477 434 L451 462 L426 447")
    stroke("terra", 4, "397 440 Q424 453 411 482 L416 510")
    stroke("ivory", 4, "422 355 L423 414")
    stroke("ivory", 4, "389 467 L402 485")
    path("lapis", "300 629 L355 503 L453 532 L466 624 Z", "navy", 5)
    path("gold", "351 524 L364 486 Q421 482 464 530 L451 561 Z", "ink", 4)
    for i in range(5):
        dot(373 + i * 18, 505 + i * 7, 5, "ivory", "wine", 2)
    # staff with foliate finial
    stroke("ink", 20, "806 628 L870 246")
    stroke("gold", 13, "806 628 L870 246")
    stroke("light", 3, "804 625 L867 246")
    for i in range(3):
        dot(870 + i * 2, 251 - i * 11, 15 - i * 2, "gold", "ink", 3, 7)
    path(
        "leaf",
        "873 231 Q834 209 839 182 L868 201 Q856 176 883 145 Q898 177 884 205 L918 185 Q915 219 873 231 Z",
        "ink",
        4,
    )
    path(
        "flesh",
        "862 587 L809 552 L788 495 L792 460 Q795 441 808 452 L811 476 L832 474 L850 476 Q865 479 852 492 Q866 501 850 510 Q859 522 845 525 Q850 535 840 539 L880 559 Z",
        "ink",
        4,
    )
    for i in range(3):
        stroke(
            "umber",
            3,
            f"813 {491 + i * 15} Q832 {484 + i * 14} {852 - 4 * i} {492 + i * 16}",
        )
        stroke("light", 3, f"824 {484 + i * 15} L844 {485 + i * 15}")
    path("gold", "770 629 L814 545 L892 511 L941 630 Z", "ink", 5)
    path("lapis", "813 626 L842 568 L901 539 L951 633 Z", "ink", 4)
    for i in range(4):
        dot(824 + i * 19, 558 - i * 9, 5, "ivory", "wine", 2)


def figure():
    for s in (1, -1):
        wing(s)
    for r, c, edgecolor, w in [
        (171, "wine", "ink", 4),
        (164, "leaf", "light", 3),
        (151, "gold", "ink", 3),
        (143, "leaf", "ground", 3),
    ]:
        dot(596, 225, r, c, edgecolor, w)
    for a in np.arange(72) * pi / 36:
        dot(596 + 158 * cos(a), 225 + 158 * sin(a), 3.7, "ivory", "ground", 1)
    mantle()
    head()
    hands()


def border(k):
    # border inlay and alternating bead chain
    for i, c in enumerate(["ink", "gold", "ruby", "wine", "gold", "ink"]):
        z = [3, 10, 15, 18, 41, 46][i]
        box(z, z, 1200 - z, 675 - z, "none", c, [6, 8, 4, 5, 6, 4][i])
    for s in (0, 1):
        for j, size in enumerate([1200, 675]):
            for i in range(43 if not j else 23):
                x = 26 if not s else size - 26
                u, v = (26 if not s else (1174 if j else 649)), 29 + i * (27.2 if not j else 28)
                x, y = (u, v) if j else (v, u)
                if i % 2 == 0:
                    rose(x, y, 11.8)
                else:
                    path("jade", [(x - 14, y), (x, y + 10), (x + 14, y), (x, y - 10)], "leaf", 1.7)
                    dot(x, y, 3.4, "ivory")
    for x in (29, 1171):
        for y in (29, 646):
            rose(x, y, 20)


def make(k):
    global root
    root = ET.Element(
        "svg",
        dict(
            xmlns="http://www.w3.org/2000/svg",
            viewBox="0 0 1200 675",
            **{"stroke-linecap": "round", "stroke-linejoin": "round"},
        ),
    )
    box(
        0,
        0,
        1200,
        675,
        dict(
            glass="navy", print="linen", book="page", stone="ground", panel="wood", mosaic="ground"
        )[k],
    )
    if k == "book":
        for s in range(2):
            x = 55 + s * 600
            box(x, 46, x + 485, 626, "none", "terra", 1.7)
            box(x + 6, 53, x + 479, 620, "none", "terra", 1)
        for y in range(100, 606, 49):
            stroke("terra", 0.65, [(676, y), (1124, y)])
            dot(1133, y, 2, "umber")
        box(68, 119, 529, 384, "lapis", "gold", 5)
        for x in range(88, 530, 35):
            for y in range(138, 379, 39):
                star(x, y, 6, "gold", 4)
        svg = root
        root = ET.SubElement(svg, "g", transform="matrix(0.453 0 0 0.453 27 94)")
        figure()
        root = svg
        box(66, 118, 531, 386, "none", "wine", 6)
        box(72, 123, 525, 382, "none", "leaf", 4)
        text("PAX VOBIS", 134, 67, 322, 37, "wine")
        for i, s in enumerate(["EGO SVM LVX", "MVNDI", "PAX VOBIS"]):
            text(
                s,
                298 - min(189, len(s) * 22),
                421 + i * 63,
                min(378, len(s) * 44),
                37,
                "ink" if i != 1 else "wine",
            )
        # braided initial
        box(679, 80, 793, 239, "lapis", "wine", 4)
        for x in [694, 779]:
            for y in range(93, 228, 22):
                dot(x, y, 6, "ruby", "leaf", 2)
        path(
            "gold",
            "693 92 L779 92 L755 116 L755 204 L779 227 L693 227 L718 203 L718 116 Z",
            "ink",
            3,
        )
        for i in range(6):
            rose(736, 108 + i * 21, 10.5)
        for i, s in enumerate(
            [
                "N",
                "PRINCIPIO",
                "ERAT",
                "VERBVM",
                "ET VERBVM",
                "ERAT APVD",
                "DEVM",
                "ET DEVS",
                "ERAT",
                "VERBVM",
            ]
        ):
            x = 818 if i < 3 else 695
            if len(s) < 7:
                xx = 868 if not i else x + len(s) * 40 + 26
                for u in np.arange(xx, 1112, 35):
                    star(u, 108 + 52 * i, 12, "ruby" if u % 2 else "gold", 6)
            text(
                s,
                x,
                92 + 52 * i,
                min(1101 - x, len(s) * 40),
                32,
                "wine" if i in (0, 3, 6, 9) else "ink",
                1.6,
            )
        for x in (31, 1169):
            stroke("spruce", 4, [(x + 11 * sin(y * 0.053), y) for y in range(66, 618, 3)])
            for i in range(9):
                rose(x, 97 + i * 59, 12)
    else:
        if k == "glass":
            for i in range(32):
                a = i * pi / 16
                stroke("ink", 6, [(596, 231), (596 + 1080 * cos(a), 231 + 1080 * sin(a))])
            for x in range(88, 1150, 92):
                for y in range(89, 639, 90):
                    dot(x, y, 23, "lapis", "ink", 5)
                    star(x, y, 18, "scarlet" if (x + y) % 4 else "leaf", 4)
        if k == "panel":
            box(34, 34, 1166, 641, "ground", "terra", 7)
            for x in range(88, 1151, 48):
                for y in range(84, 616, 48):
                    dot(x, y, 5, "none", "gold", 1.6)
        if k == "print":
            for i in range(109):
                a = i * 2 * pi / 109
                path(
                    "ink",
                    [
                        (596 + d * cos(a + t), 225 + d * sin(a + t))
                        for d, t in [(208, -0.005), (208, 0.005), (504 + 67 * sin(23 * a), 0)]
                    ],
                    "none",
                )
        for x in [104, 1096]:
            for i in range(7):
                y = 195 + i * 65
                dot(x, y, 19, "jade", "ink", 3)
                star(x, y, 17, "ivory", 6)
        figure()
        if k == "print":
            box(184, 541, 1016, 620, "linen", "ink", 5)
            text("IN THE BEGYNNYNGE WAS THAT WORDE", 212, 559, 772, 42, "ink")
        else:
            greek = k in ["mosaic", "panel"]
            for x, msg in [
                (120, "EIPHNH" if greek else "PAX"),
                (822, "YMIN" if greek else "VOBIS"),
            ]:
                if k in ("glass", "stone"):
                    box(x - 20, 56, x + 270, 114, "leaf", "ink", 4)
                text(msg, x, 65, 248, 40, "wine" if k == "panel" else "ink", 1.78)
        border(k)
    return root


def coords(d):
    # subset, absolute moves, lines and Beziers
    vals = re.findall(r"[a-zA-Z]|-?(?:[0-9]*\.)?[0-9]+", d)
    pts = []
    while vals:
        c = vals.pop(0)
        if c == "Z":
            pts.append(pts[0])
            break
        n = {"L": 2, "M": 2, "C": 6, "Q": 4}[c]
        p = np.array(vals[:n], float).reshape(-1, 2)
        del vals[:n]
        if n == 2:
            pts.append(p[0])
            continue
        q = np.vstack([pts[-1], p])
        for t in np.linspace(0, 1, 22)[1:]:
            z = q
            for _ in range(n // 2):
                z = z[:-1] * (1 - t) + z[1:] * t
            pts.append(z[0])
    return np.array(pts)


def draw(file, scale=3):
    # Palette IDs preserve the distinction between ink, metal and ground
    ids = np.zeros((675 * scale, 1200 * scale), np.uint8)
    colors = list(palette.values())

    def plots(node, T):
        for a in node:
            tag = a.tag.split("}")[-1]
            if tag == "g":
                vals = a.get("transform").removeprefix("matrix(").removesuffix(")").split()
                plots(a, T @ np.vstack([np.reshape(np.array(vals, float), (3, 2)).T, [0, 0, 1]]))
                continue
            if tag == "ellipse":
                x, y, r, b = [float(a.get(n)) for n in ("cx", "cy", "rx", "ry")]
                t = np.arange(0, 2 * pi + 0.04, 0.05)
                p = np.column_stack([x + r * np.cos(t), y + b * np.sin(t)])
            elif tag == "path":
                p = coords(a.get("d"))
            else:
                raise ValueError("expected path/ellipse/g")
            v = np.round((p @ T[:2, :2].T + T[:2, 2]) * scale).astype(np.int32)
            for key in ("fill", "stroke"):
                color = a.get(key, "none")
                if color == "none":
                    continue
                idx = colors.index(color[1:].lower())
                if key == "fill":
                    cv2.fillPoly(ids, [v], idx)
                else:
                    cv2.polylines(
                        ids,
                        [v],
                        False,
                        idx,
                        max(
                            1,
                            round(
                                scale * np.linalg.norm(T[:, 0]) * float(a.get("stroke-width", "1"))
                                - 0.5
                            ),
                        ),
                    )

    plots(ET.parse(file).getroot(), np.eye(3))
    return ids


rgb = np.array([tuple(bytes.fromhex(c)) for c in palette.values()], np.uint8)
kinds = ("mosaic", "book", "panel", "stone", "glass", "print")
if __name__ == "__main__":
    for k in kinds:
        out = Path("drawings") / f"{k}.svg"
        result = make(k)
        ET.indent(result)
        ET.ElementTree(result).write(out, encoding="utf-8")

if __name__ == "__main__":
    # Two faces of a single cross leaf. Paper is blank apart from sparse ink.
    root = ET.Element("svg", dict(xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1200 675"))
    box(0, 0, 1200, 675, "page")
    for x in (300, 900):
        box(x - 242, 51, x + 242, 624, "none", "terra", 2)
        box(x - 235, 58, x + 235, 617, "none", "terra", 1)
        for y in (53, 621):
            for u in (-236, 236):
                rose(x + u, y, 14)
        for r in (165, 160, 152):
            dot(x, 313, r, "none", "gold", 2)
        for a in np.arange(12) * pi / 6:
            star(x + 180 * cos(a), 313 + 180 * sin(a), 10, "gold", 6)
        box(x - 25, 138, x + 25, 491, "gold", "terra", 3)
        box(x - 130, 275, x + 130, 316, "gold", "terra", 3)
        for u, v in [(0, 142), (-130, 296), (130, 296), (0, 485)]:
            rose(x + u, v, 22)
        rose(x, 296, 38)
        text("PAX VOBIS" if x == 900 else "FIAT LVX", x - 150, 542, 300, 32, "wine", 1.35)
    result = root
    ET.indent(result)
    ET.ElementTree(result).write("drawings/verso.svg", encoding="utf-8")
