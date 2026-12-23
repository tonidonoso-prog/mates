"""KAHOOT de la cara nova: «Escolta» fa sonar, un darrere l'altre, els MP3 de la pregunta i de les quatre respostes; en respondre,
calla; i si falta un MP3, llegeix la veu del mòbil. (Muts: silenci.py)

    python3 tests/navegador_veu_kahoot.py [url]
"""
import sys
import time

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
IFR = "iframe[title='app.aventura']"
ESPIA = """() => { window.__dit = []; window.__src = []; window.__sint = 0;
  const p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { window.__src.push(this.getAttribute('src')); return p.call(this); };
  if (window.SpeechSynthesis) SpeechSynthesis.prototype.speak = () => { window.__sint++; };  /* al prototip: WebKit pot llençar l'objecte i perdre l'espia */ }"""
with sync_playwright() as p:
    for motor in ("webkit", "chromium"):
        nav = getattr(p, motor).launch(); pg = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True).new_page()
        errs, mals = [], []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("response", lambda r: mals.append(r.url) if r.status >= 400 and "veu_k" in r.url else None)
        pg.goto(URL); f = pg.wait_for_selector(IFR, timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); time.sleep(4)
        f.evaluate(ESPIA)
        for cat, tema in (("natura", "dinosaures"), ("mates", "problemes"), ("angles", "en_animals"), ("mates", "sumes")):
            obre_bloc(f, "Concurs").click(); f.locator(f"button[data-fa='cat'][data-arg='{cat}']").click(); f.locator(f"button[data-fa='tema'][data-arg='{tema}']").click()
            f.locator(".enunciat").wait_for(timeout=30000); time.sleep(.3)
            f.evaluate("() => { window.__dit = []; window.__src = []; }"); f.locator("button[data-fa='escolta']").click()
            f.wait_for_function("() => window.__dit.length && window.__src.length >= window.__dit[0].length", timeout=20000)
            dit, src = f.evaluate("() => [window.__dit[0], window.__src]")
            assert src == dit and len(dit) >= 5, (tema, dit, src)
            print(motor, tema, len(dit), "MP3 seguits:", f.locator(".enunciat").inner_text()[:60])
            f.locator("button[data-fa='sortir']").click(); time.sleep(.5); f.locator("button[data-fa='inici']").first.click(); time.sleep(.6)
        # respondre a mitja lectura: calla
        obre_bloc(f, "Concurs").click(); f.locator("button[data-fa='tema'][data-arg='barreja']").click(); f.locator(".enunciat").wait_for(timeout=30000)
        f.evaluate("() => { window.__dit = []; window.__src = []; }"); f.locator("button[data-fa='escolta']").click(); time.sleep(.6); f.locator(".resposta").first.click(); time.sleep(.2)
        n = f.evaluate("() => window.__src.length"); time.sleep(1.8); assert f.evaluate("() => window.__src.length") == n, "segueix parlant després de respondre"
        assert f.evaluate("() => window.__sint") == 0 and not mals, mals
        # falta l'MP3: ho llegeix la veu del mòbil
        time.sleep(1.2); pg.route("**/veu_k/*.mp3", lambda r: r.abort()); f.locator("button[data-fa='escolta']").click()
        for _ in range(40):                 # el primer tros pot ser a la memòria cau i sonar; time.sleep no atén les rutes
            pg.wait_for_timeout(200)
            if f.evaluate("() => window.__sint"): break
        x = f.evaluate("() => [window.__sint, window.__src.slice(-2), document.querySelector(\"[data-fa=escolta]\") !== null]"); assert x[0] == 1, ("sense MP3 no llegeix ningú", x)
        print(motor, "calla en respondre i té recanvi: OK | errors JS:", errs); assert not errs; nav.close()
print("NAVEGADOR VEU KAHOOT OK")
