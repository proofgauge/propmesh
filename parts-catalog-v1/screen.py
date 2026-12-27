"""Offline Chromium checks using the exact self-contained HTML payload."""

from pathlib import Path
import shutil, json, sys, csv, time, subprocess, zipfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
AFTER = """async()=>{await document.fonts.ready;await Promise.all([...document.images].map(el=>el.decode()));await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))}"""


def open_html(browser, w, h, source, scale=1, method="markup"):
    page = browser.new_page(
        viewport=dict(width=w, height=h),
        locale="ja-JP",
        offline=True,
        device_scale_factor=scale,
        has_touch=w < 700,
    )
    errs = []
    page.on(
        "request",
        lambda x: errs.append(x.url[:120]) if not x.url.startswith(("data:", "blob:")) else None,
    )
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda e: errs.append(e.text[:120]) if e.type == "error" else None)
    if method == "file":
        # Read a local HTML File in the browser without a server or an external request.
        page.set_content('<input type="file">')
    start = time.perf_counter()
    if method == "file":
        page.locator("input").set_input_files(source)
        url = page.evaluate("URL.createObjectURL(document.querySelector('input').files[0])")
        page.goto(url)
    else:
        page.set_content(source.read_text(encoding="utf8"))
    page.evaluate(AFTER)
    dt = time.perf_counter() - start
    assert not errs, errs
    return page, errs, round(dt, 5)


def changed(page, q):
    t = time.perf_counter()
    page.evaluate(
        """s=>{const input=document.querySelector('#q');input.value=s;input.dispatchEvent(new Event('input',{bubbles:true}))}""",
        q,
    )
    page.evaluate(AFTER)
    return round(time.perf_counter() - t, 5)


def performance(browser):
    tests = []
    big = WORK / "all.html"
    for w, h in [(1440, 940), (390, 844), (1280, 880)]:
        local, errors, file_dt = open_html(browser, w, h, big, method="file")
        assert not errors and local.locator("#amount").inner_text() == "300件"
        local.close()
        p, errs, dt = open_html(browser, w, h, big)
        print("open", w, dt, file_dt, flush=True)
        assert p.locator("#amount").inner_text() == "300件"
        assert p.locator("article").count() == 18
        assert p.evaluate(
            "images.length===300 && images.every(s=>s.length===4) && new Set(images.flat()).size===1200"
        )
        for q in ("7世紀 夜 机", "椅子", "水", "market", "灯", "港", "世紀", "指定なしの文字列"):
            took = changed(p, q)
            names = p.locator("article .book").evaluate_all(
                "els=>els.slice(0,10).map(e=>e.dataset.part)"
            )
            t = time.perf_counter()
            output = subprocess.check_output(
                [sys.executable, "catalog.py", "find", str(big), q, "--json"], cwd=ROOT
            )
            cmd = round(time.perf_counter() - t, 5)
            data = json.loads(output)
            assert names == [row["card"] for row in data], (q, names, data)
            if q == "7世紀 夜 机":
                assert len(data) == 10 and data[0]["name"] == "desk"
            tests.append((w, h, big.stat().st_size, dt, q, len(names), file_dt, took, cmd))
        print("tests", tests[-8:], flush=True)
        assert not errs, errs
        p.close()
    with (ROOT / "speed.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "width height bytes open_s query first_results file_s browser_s process_s".split()
        )
        writer.writerows(tests)
    assert max(max(r[3], r[6]) for r in tests) <= 2
    assert max(max(r[-2:]) for r in tests) <= 0.2
    assert big.stat().st_size <= 20_000_000


def assert_fit(p):
    assert p.evaluate("""()=>{
       const de=document.documentElement
       if(de.scrollWidth>innerWidth+1) return false
       const target=document.querySelector('#detail')
       if(target.open && target.scrollWidth>target.clientWidth+1)return false
       return [...document.querySelectorAll('img.art')].every(el=>el.width>0 && el.height>0 && el.naturalWidth>0 && el.width/el.height>=1.42)
    }""")


def ui(browser):
    small = WORK / "catalog.html"
    for w, h in [(1440, 1024), (390, 844), (320, 720)]:
        p, errors, _ = open_html(browser, w, h, small, 2 if w == 390 else 1)
        p.set_default_timeout(3000)
        p.evaluate(AFTER)
        assert_fit(p)
        if w == 1440:
            p.screenshot(path=WORK / "01-gallery.png")
        if w == 390:
            p.screenshot(path=WORK / "03-mobile.png")
        sel = p.locator
        assert sel("#amount").inner_text() == "30件"
        sel("#more").click()
        p.evaluate(AFTER)
        assert sel("article").count() == 30
        assert_fit(p)
        for i in (3, 1, 2, 0):
            sel("#modes button").nth(i).click()
            p.evaluate(AFTER)
            assert_fit(p)
        sel(".open").first.click()
        sel("#choices button").nth(2).click()
        p.evaluate(AFTER)
        assert_fit(p)
        assert sel("#partName").inner_text() == "写字机と巻物"
        if w == 1440:
            p.screenshot(path=WORK / "02-detail.png")
        p.keyboard.press("ArrowRight")
        assert sel("#choices button").nth(3).get_attribute("aria-pressed") == "true"
        sel("#keep").click()
        sel("#close").click()
        sel("#saved").click()
        assert sel("#amount").inner_text() == "1件"
        sel(".book").first.click()
        assert sel("#amount").inner_text() == "0件"
        sel("#all").click()
        if w < 700:
            sel("#filtersOpen").click()
        sel('#types button[data-kind="小物"]').click()
        sel('#eras input[value="7世紀"]').check()
        sel("#place").select_option("書斎")
        sel('#points input[value="立ち位置"]').check()
        if w < 700:
            sel("#apply").click()
        assert sel("#amount").inner_text() == "3件"
        sel("#home").click()
        sel("#q").fill("7世紀 夜 机")
        assert sel(".open").first.get_attribute("aria-label").startswith("写字机と巻物")
        sel("#clear").click()
        sel("#order").select_option("size")
        assert sel("#amount").inner_text() == "30件"
        assert not errors, errors
        p.close()
        print("ui passed", w, flush=True)
    dest = ROOT / "preview" / "parts-catalog-v1.zip"
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for path in [
            small,
            WORK / "01-gallery.png",
            WORK / "02-detail.png",
            WORK / "03-mobile.png",
        ]:
            out.write(path, path.name)
    assert dest.stat().st_size < 25_000_000 and small.stat().st_size <= 20_000_000
    with zipfile.ZipFile(dest) as check:
        assert len(check.namelist()) == 4 and not check.testzip()
        assert check.read("catalog.html") == small.read_bytes()
    print(dest.name, dest.stat().st_size)


if __name__ == "__main__":
    with sync_playwright() as tool:
        browser = tool.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        print("Chromium", browser.version)
        if "ui" not in sys.argv:
            performance(browser)
        if "speed" not in sys.argv:
            ui(browser)
        browser.close()
