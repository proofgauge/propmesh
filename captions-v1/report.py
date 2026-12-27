"""A single-page local A4 report. English text uses an embedded subset of the selected font."""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor
from layout import stamp

INK = "#182c39"
SOFT = "#456172"
TEAL = "#006956"
RED = "#9a381e"


class Page:
    def __init__(self, file, heading, font):
        pdfmetrics.registerFont(TTFont("Body", str(font)))
        self.pdf = p = canvas.Canvas(str(file), pagesize=A4, invariant=1)
        p.setTitle(heading)
        p.setAuthor("Caption checks")
        self.text(37, 49, heading, 22)
        self.line(66)

    def text(self, x, y, s, sz=10, col=INK, limit=None):
        s = str(s).replace("\n", " ").replace("\r", " ")
        p = self.pdf
        q = limit if limit is not None else A4[0] - 36 - x
        s = s[:240]
        if pdfmetrics.stringWidth(s, "Body", sz) > q:
            while s and pdfmetrics.stringWidth(s + "…", "Body", sz) > q:
                s = s[:-1]
            s += "…"
        p.setFillColor(HexColor(col))
        p.setFont("Body", sz)
        p.drawString(x, A4[1] - y, s)

    def line(self, y):
        self.pdf.setStrokeColor(HexColor("#b8c7c5"))
        self.pdf.line(37, A4[1] - y, 558, A4[1] - y)

    def close(self):
        self.line(786)
        self.text(
            37, 807, "OFFLINE   /   English captions     •     Check the audio before release.", 9, SOFT
        )
        self.text(518, 807, "1 / 1", 9, SOFT)
        self.pdf.showPage()
        self.pdf.save()


def page(file, r, notes, font):
    p = Page(file, "Caption check", font)
    p.text(430, 48, r["status"], 22, RED if r["errors"] else TEAL)
    p.text(
        37,
        93,
        f"{r['audio_ms'] / 1000:.2f} s of audio     •     {r['units']} source units     •     {r['words']} words     •     {r['cues']} cues",
        12,
    )
    p.text(
        37,
        117,
        f"Word clock {r['clock']}     /     {r['gaps']} pauses     /     {r['rechecked']} local rechecks",
        10,
        SOFT,
    )
    for j, (k, v, limit) in enumerate(
        [
            ("Lines", r["max_lines"], "≤ 2"),
            ("Characters per line", r["max_width"], "≤ 42"),
            ("Characters per second", r["max_cps"], "≤ 17"),
            ("Cue duration", f"{r['min_ms'] / 1000:.3f} – {r['max_ms'] / 1000:.3f} s", "1 – 6 s"),
        ]
    ):
        p.text(37, 155 + 24 * j, k)
        p.text(248, 155 + 24 * j, v)
        p.text(453, 155 + 24 * j, limit, 10, SOFT)
    p.line(249)
    p.text(37, 278, f"Blocking checks   /   {len(r['errors'])}", 14, RED if r["errors"] else TEAL)

    def entry(y, it):
        mark = "Line " + str(it["line"]) if it.get("line") else "Audio"
        if it.get("ms") is not None:
            mark += "  " + stamp(it["ms"], ".")
        p.text(37, y, mark, 8, SOFT, 139)
        p.text(182, y, it["code"], 9, INK, 119)
        p.text(306, y, it["detail"], 9, INK, 251)

    for j, it in enumerate(r["errors"][:9]):
        entry(303 + j * 20, it)
    if not r["errors"]:
        p.text(37, 306, "No blocking errors. Recognition variants still require listening.")
        for i, s in enumerate(
            [
                "Display text preserved after SRT and WebVTT readback",
                "No overlap, clipped speech or brief blank frames detected",
                "No missing glyphs in the selected display font",
                "No protected expression broken at a line or cue boundary",
            ]
        ):
            p.text(37, 342 + 28 * i, "OK", 10, TEAL)
            p.text(73, 342 + 28 * i, s, 10, SOFT)
    p.line(487)
    p.text(37, 517, f"Listening notes   /   {r['reviews']}", 14)
    p.text(
        37, 541, "Recognition variants show expected, unrestricted and guided readings in order.", 9, SOFT
    )
    for j, it in enumerate(notes[:7]):
        entry(565 + j * 20, it)
    p.line(716)
    p.text(
        37,
        740,
        "First 9 blocking checks and 7 listening notes shown. Full log in result.json and evidence.json.",
        9,
    )
    p.text(
        37,
        759,
        "FAIL marks provisional files. The written words have not been replaced by recognition output.",
        9,
    )
    p.close()
