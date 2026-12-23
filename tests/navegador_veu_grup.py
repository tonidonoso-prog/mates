"""KAHOOT EN GRUP: «ESCOLTA» de la pantalla gran fa sonar els MP3 de la pregunta i les respostes; en acabar la pregunta, calla;
i si falta un MP3, llegeix la veu de l'aparell. (Muts: silenci.py)

    python3 tests/navegador_veu_grup.py [url de l'app; en viu, https://aventura-matematica.streamlit.app/~/+/]
"""
import sys

from playwright.sync_api import sync_playwright

import silenci  # noqa: F401

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/").rstrip("/")
ESPIA = """() => { window.__src = []; window.__fi = 0; window.__sint = 0;
  const p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () {
    window.__src.push(this.getAttribute('src')); this.addEventListener('ended', () => window.__fi++, { once: true }); return p.call(this); };
  if (window.SpeechSynthesis) SpeechSynthesis.prototype.speak = () => { window.__sint++; };  /* al prototip: WebKit pot llençar l'objecte i perdre l'espia */ }"""


def clica(pg, sel, text=None):
    l = pg.locator(sel).filter(has_text=text) if text else pg.locator(sel)
    l.first.wait_for(timeout=60000); l.first.click(); pg.wait_for_timeout(1200)


def marc(pg):
    f = pg.locator(".st-key-escolta iframe").first; f.wait_for(timeout=20000)
    f = f.element_handle().content_frame(); f.wait_for_function("() => window.VK && window.VEUK", timeout=20000); f.evaluate(ESPIA)
    return f


with sync_playwright() as p:
    for motor in ("webkit", "chromium"):
        nav = getattr(p, motor).launch(); errs, mals = [], []
        for cat, tema in (("CALENDARI", "RELLOTGE"), ("MATES", "SUMES")):
            m = nav.new_page(viewport={"width": 1280, "height": 900}); m.on("pageerror", lambda e: errs.append(str(e)))
            m.on("response", lambda r: mals.append(r.url) if r.status >= 400 and "veu_k" in r.url else None)
            m.goto(URL + "/?antic=1"); clica(m, ".st-key-home_Concurs button"); clica(m, ".st-key-cq_grup button")
            clica(m, ".st-key-cg_cat label", cat); clica(m, ".st-key-cg_tema label", tema); clica(m, ".st-key-cg_seg label", "30") if m.locator(".st-key-cg_seg label").filter(has_text="30").count() else None
            clica(m, ".st-key-cg_crea button"); m.locator("img.cg-qr").first.wait_for(timeout=20000)
            pin = m.locator(".cg-url").first.get_attribute("data-pin")
            j = nav.new_page(viewport={"width": 390, "height": 844}); j.goto(f"{URL}/?sala={pin}"); j.locator(".cq-feedback").first.wait_for(timeout=60000)
            m.wait_for_timeout(2500); clica(m, ".st-key-cg_m_start button")
            f = marc(m); f.evaluate("() => { const v = VK.frases; VK.frases = (q) => { const r = v(q); window.__cal = r.flat().map(VK.fitxer); return r; }; }"); f.locator("#b").click()
            n = f.evaluate("() => window.__src.length"); assert n == 1, "no sona dins del toc"
            f.wait_for_function("() => window.__src.length >= window.__cal.length && window.__fi >= window.__cal.length", timeout=25000)   # la pagina es refresca cada segon i no el talla
            src = f.evaluate("() => window.__src"); assert [x.split("app.aventura/")[1] for x in src] == f.evaluate("() => window.__cal") and len(src) >= 5 and f.evaluate("() => window.__sint") == 0, src
            print(motor, tema, len(src), "MP3 seguits, cap veu de l'aparell")
            # acabar la pregunta: el boto desapareix i no segueix parlant; la seguent te la seva veu
            clica(m, ".st-key-cg_m_tanca button"); m.locator(".st-key-escolta iframe").wait_for(state="detached", timeout=15000)
            clica(m, ".st-key-cg_m_seg button"); f = marc(m); m.route("**/veu_k/*.mp3", lambda r: r.abort()); f.locator("#b").click()
            for _ in range(60):
                m.wait_for_timeout(200)
                if f.evaluate("() => window.__sint"):
                    break
            assert f.evaluate("() => window.__sint") == 1, "sense MP3 no llegeix ningu"
            m.close(); j.close()
        print(motor, "recanvi OK | errors JS:", errs, mals); assert not errs and not mals; nav.close()
print("NAVEGADOR VEU GRUP OK")
