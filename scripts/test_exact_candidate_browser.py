"""Synthetic browser smoke for the exact extracted 1.2.5 package.
No public network, no real survey; exercise the production standalone HTML.
"""
import argparse
import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from playwright.sync_api import sync_playwright

EXPECTED = "f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f"
ROOT = Path(__file__).resolve().parents[1]

def run(candidate, work):
    import hashlib
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == EXPECTED
    work.mkdir(parents=True)
    package = work / "installed"
    with zipfile.ZipFile(candidate) as z:
        z.extractall(package)  # fixed, verified archive, not user archive input
    sys.path[:0] = [str(package), str(ROOT / "examples")]
    from generate_synthetic_example import generate
    from SpeleoMapGenerator import smg_export_3d as viewer
    from SpeleoMapGenerator.smg_i18n import set_language
    assert Path(viewer.__file__).resolve().parent == package.resolve() / "SpeleoMapGenerator"
    las, _ = generate(work / "inputs")
    axis = [(s, 500000 + s, 4800000, 10 - .2*s) for s in (0.,2.,4.,6.,8.,10.,10.3)]
    # The HTML receives text which must remain inert in both title and script context.
    name = 'Synthetic <review> </script><script>window.__smg_probe=1</script>'
    stations = [('S'+str(i), *a) for i,a in enumerate(axis)]
    reports = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--disable-dev-shm-usage"])
        for lang in ("it", "en"):
            set_language(lang)
            path = work / (lang + ".html")
            result = viewer.write_viewer(str(path), str(las), axis, stations, ["S0"], name, "EPSG:32633")
            assert result["points"] == result["points_total"] == 16974 and result["offline"]
            ctx = browser.new_context(offline=True, viewport={"width":1000,"height":700})
            page = ctx.new_page()
            errors, remote = [], []
            checks = []
            def check(cond, message):
                if not cond:
                    raise AssertionError(lang + ": " + message)
                checks.append(message)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: remote.append(r.url) if r.url.startswith(("http:","https:","ws:","wss:")) else None)
            page.goto(path.resolve().as_uri())
            page.wait_for_function("document.querySelector('#sub').textContent.includes('EPSG:32633')")
            check(page.locator("h1").inner_text() == name and not page.evaluate("window.__smg_probe"), "survey name remains inert text even in script context")
            check(page.evaluate("META.n===16974 && META.n_all===16974 && THREE.REVISION==='147'"), "exact synthetic points and bundled three.js revision")
            check(page.evaluate("!!(document.querySelector('#c').getContext('webgl2') || document.querySelector('#c').getContext('webgl'))"), "WebGL renderer initialized")
            check(page.locator("#err").is_hidden(), "viewer error overlay hidden")
            check(page.locator("html").get_attribute("lang") == lang, "localized viewer language")
            page.wait_for_timeout(600)
            def capture():
                return page.screenshot(clip={"x":340,"y":100,"width":650,"height":530})
            initial = capture()
            im = Image.open(io.BytesIO(initial)).convert("RGB")
            vivid = sum(max(p)-min(p)>35 for p in im.getdata())
            check(vivid > 200, "rendered colored point geometry, not blank canvas")
            page.mouse.move(700,300); page.mouse.down(); page.mouse.move(760,350,steps=8); page.mouse.up()
            page.wait_for_timeout(600)
            check(capture()!=initial, "free orbit changes rendered canvas")
            before = capture(); page.mouse.move(740,310); page.mouse.wheel(0,-400); page.wait_for_timeout(600)
            check(capture()!=before, "wheel zoom changes rendered canvas")
            before = capture(); page.mouse.move(710,320); page.mouse.down(button="right"); page.mouse.move(760,365,steps=8); page.mouse.up(button="right"); page.wait_for_timeout(600)
            check(capture()!=before, "right-drag pan changes rendered canvas")
            for control in ("#bAx","#bLab"):
                page.locator(control).click(); check(" on" not in (page.locator(control).get_attribute("class") or ""), control+" toggles off")
                page.locator(control).click(); check(" on" in (page.locator(control).get_attribute("class") or ""), control+" toggles on")
            before = capture()
            page.locator("#sSize").evaluate("(e)=>{e.value=30;e.dispatchEvent(new Event('input',{bubbles:true}))}")
            page.wait_for_timeout(400)
            check(capture()!=before, "point-size slider changes rendered canvas")
            page.locator("#bWalk").click()
            page.wait_for_function("Number(document.querySelector('#sPos').value)>0")
            check(page.locator("#info").inner_text().startswith("Progressiva" if lang=="it" else "Chainage"), "walk updates chainage and elevation")
            page.locator("#bWalk").click()
            page.wait_for_timeout(250)
            paused = page.locator("#sPos").input_value()
            page.wait_for_timeout(350)
            check(paused==page.locator("#sPos").input_value(), "pause stops traversal")
            page.locator("#sPos").evaluate("(e)=>{e.value=400;e.dispatchEvent(new Event('input',{bubbles:true}))}")
            page.wait_for_timeout(300)
            check(abs(int(page.locator("#sPos").input_value())-400)<=2, "seek to selected chainage")
            page.locator("#c").click(position={"x":850,"y":500})
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(250)
            check(int(page.locator("#sPos").input_value())>400, "keyboard forward")
            page.keyboard.press("ArrowLeft")
            page.wait_for_timeout(250)
            check(abs(int(page.locator("#sPos").input_value())-400)<=3, "keyboard backward")
            page.locator("#sSpd").evaluate("(e)=>{e.value=20;e.dispatchEvent(new Event('input',{bubbles:true}))}")
            page.keyboard.press("Space"); page.wait_for_timeout(500); page.keyboard.press("Space")
            page.wait_for_timeout(200)
            check(int(page.locator("#sPos").input_value())>400, "speed slider and keyboard play/pause")
            page.locator("#bFree").click()
            check("on" in (page.locator("#bFree").get_attribute("class") or ""), "return to free view")
            check(not errors, "no uncaught JavaScript errors")
            check(not remote, "no HTTP(S) or WebSocket requests while offline")
            page.screenshot(path=str(work/(lang+"_viewer.png")))
            reports.append({"locale":lang,"checks":checks,"vivid_canvas_pixels":vivid,"points":16974,"passed":True})
            ctx.close()
        ver=browser.version
        browser.close()
    report={"candidate_sha256":EXPECTED,"browser":"Chromium","browser_version":ver,"webgl":"headless software rendering","reports":reports,"passed":True}
    (work/"browser_result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("candidate",type=Path); ap.add_argument("work",type=Path)
    a=ap.parse_args();run(a.candidate.resolve(),a.work.resolve())
