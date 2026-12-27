"""Print the generated HTML. Optional, for the test set only."""

from pathlib import Path
import sys, zipfile, os
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

BASE = Path(__file__).resolve().parent


def print_examples(source, output):
    output.mkdir(exist_ok=True, parents=True)
    preview = BASE / "preview" / "receive.zip"
    preview.parent.mkdir(exist_ok=True)
    paths = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), headless=True
        )
        page = b.new_page(java_script_enabled=False)
        page.emulate_media(media="print")
        for i, number in enumerate([31, 18, 25], 1):
            folder = source / f"case{number}"
            for kind in ("summary", "sheet", "answer"):
                file = folder / (kind + ".html")
                page.set_content(file.read_text(), wait_until="load")
                page.evaluate("document.fonts.ready")
                if kind == "sheet":
                    assert page.locator("figure img").count() == 2
                    assert page.evaluate(
                        "Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)"
                    )
                    assert (
                        "vessel." not in file.read_text()
                        and "現行" not in page.locator("body").inner_text()
                    )
                over = page.evaluate(
                    'Array.from(document.querySelectorAll("td,th,.item span")).filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.innerText)'
                )
                if over:
                    raise ValueError(over)
                out = output / f"{i:02}-{kind}.pdf"
                page.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
                pdf = PdfReader(str(out))
                assert len(pdf.pages) == 1, (out, len(pdf.pages))
                assert "照合番号" in pdf.pages[0].extract_text()
                paths.append(out)
            paths.extend([folder / "report.json"])
        b.close()
    with zipfile.ZipFile(preview, "w", zipfile.ZIP_DEFLATED) as z:
        for i, p in enumerate(paths):
            num = i // 4 + 1
            if p.suffix == ".json":
                z.write(p, f"details/{num:02}.json")
            else:
                z.write(p, ("answers/" if "answer" in p.stem else "") + p.name)
        z.write(BASE / "results.csv", "results.csv")
    assert preview.stat().st_size < 25000000
    print("zip bytes", preview.stat().st_size)


if __name__ == "__main__":
    print_examples(Path(sys.argv[1]), Path(sys.argv[2]))
