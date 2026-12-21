"""JOCS d'anglès (pestanya 🎮 Jocs): juga sencers Memory, Sort it!, Quick match i Listen and colour, en mòbil (WebKit)
i en ordinador (Chromium). En silenci: les proves no sonen pels altaveus.

    python3 tests/navegador_jocs.py [url] [carpeta_captures]
"""
import re
import sys
import time

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
CAP = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
IFR = "iframe[title='app.aventura']"
VEU = """
window.__dit = [];
const __play = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { this.muted = true; return __play.call(this); };
window.SpeechSynthesisUtterance = function (t) { this.text = t; };
Object.defineProperty(window, 'speechSynthesis', { value: { speak: (u) => {}, cancel: () => {}, getVoices: () => [] } });
"""


def obre(p, motor, mida):
    nav = getattr(p, motor).launch()
    ctx = nav.new_context(viewport={"width": mida[0], "height": mida[1]})
    ctx.add_init_script(VEU)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    el = pg.wait_for_selector(IFR, timeout=120000)
    time.sleep(5)
    f = el.content_frame()
    f.locator("button[data-arg='Angles']").click(); f.locator(".prestatge").wait_for(timeout=15000); time.sleep(0.5)
    return nav, pg, f, errs


def memory(f):
    e2w = f.evaluate("() => { const m = {}; window.ANGLES.forEach(u => u.w.forEach(w => { if (w[2] && w[3]) m[w[2]] = w[0]; })); return m; }")
    n = f.locator(".carta").count()
    vist, fetes = {}, set()
    llegeix = lambda k: f.locator(".carta").nth(k).inner_text().strip()
    clau = lambda t: e2w.get(t, t)                    # dibuix -> paraula
    for k in range(n):
        if k in fetes:
            continue
        f.locator(".carta").nth(k).click(); time.sleep(0.25)
        c = clau(llegeix(k))
        parella = next((j for j, cj in vist.items() if cj == c and j != k and j not in fetes), None)
        if parella is None:
            m = next(j for j in range(n) if j != k and j not in fetes and j not in vist)
            f.locator(".carta").nth(m).click(); time.sleep(0.25)
            cm = clau(llegeix(m))
            vist[k], vist[m] = c, cm
            if cm == c:
                fetes |= {k, m}; time.sleep(0.6)
            else:
                time.sleep(1.3)
        else:
            f.locator(".carta").nth(parella).click(); fetes |= {k, parella}; time.sleep(0.7)
        if f.locator(".final").count():
            break
    f.locator(".final").wait_for(timeout=5000)


def classifica(f):
    w2u = f.evaluate("() => { const m = {}; window.ANGLES.forEach(u => u.w.forEach(w => { m[w[0]] = u.en; })); return m; }")
    for _ in range(8):
        w = f.locator("#cls-item .paraula-en").inner_text().strip()
        caps = f.locator(".capsa b").all_inner_texts()
        f.locator(".capsa").nth(caps.index(w2u[w])).click(); time.sleep(0.9)
    f.locator(".final").wait_for(timeout=5000)


def rapid(f):
    w2e = f.evaluate("() => { const m = {}; window.ANGLES.forEach(u => u.w.forEach(w => { m[w[0]] = w[2]; })); return m; }")
    fi = time.time() + 70
    while time.time() < fi and not f.locator(".final").count():
        try:
            esq = f.locator(".parelles > div:first-child .par").all_inner_texts()
            dre = f.locator(".parelles > div:last-child .par").all_inner_texts()
            w = esq[0].strip(); j = [d.strip() for d in dre].index(w2e[w])
            f.locator(".parelles > div:first-child .par").nth(0).click()
            f.locator(".parelles > div:last-child .par").nth(j).click(); time.sleep(0.25)
        except Exception:
            time.sleep(0.3)
    f.locator(".final").wait_for(timeout=8000)


def pinta(f):
    for _ in range(4):
        t = f.locator(".joc-frase").inner_text().replace("\n", " ")
        m = re.match(r"Colour the (\w+) (\w+)\.", t)
        assert m, t
        assert f.evaluate("() => window.__dit[window.__dit.length - 1]") == t         # l'ordre es diu en veu alta
        f.locator(f".pot[aria-label='{m.group(2)}']").click(); time.sleep(0.2)
        f.locator(f".obj-pinta[aria-label='Dibuix {m.group(1)}']").click(); time.sleep(1.2)
    f.locator(".final").wait_for(timeout=5000)


with sync_playwright() as p:
    for motor, mida, tag in [("webkit", (390, 844), "mob"), ("chromium", (1280, 900), "pc")]:
        nav, pg, f, errs = obre(p, motor, mida)
        pest = [x.strip() for x in f.locator(".pestanya").all_inner_texts()]
        assert [x.split()[-1] for x in pest] == ["Contes", "Paraules", "Jocs"], pest
        f.locator("button[data-fa='ang_jocs']").click(); time.sleep(0.5)
        assert f.locator(".joc-tapa").count() == 4
        pg.screenshot(path=f"{CAP}/jocs_{tag}.png")
        for nom, fn in [("memory", memory), ("classifica", classifica), ("rapid", rapid), ("pinta", pinta)]:
            f.locator(f"button[data-fa='ang_joc'][data-arg='{nom}']").click(); time.sleep(0.6)
            pg.screenshot(path=f"{CAP}/joc_{nom}_{tag}.png")
            t0 = time.time(); fn(f)
            print(tag, nom, f"{time.time() - t0:.0f}s |", f.locator(".final").inner_text().replace("\n", " | "))
            f.locator("button[data-fa='ang_jocs']").click(); time.sleep(0.5)
        assert f.locator(".joc-tapa .estrelles").count() == 4                    # els 4 jocs ja tenen estrelles
        # sortir a mig joc (✕) torna als jocs i para el rellotge
        f.locator("button[data-fa='ang_joc'][data-arg='rapid']").click(); time.sleep(1.5)
        f.locator("button[data-fa='ang_jocs']").click(); time.sleep(1.5)
        assert f.locator(".joc-tapa").count() == 4 and not f.locator(".final").count()
        assert f.locator("input, textarea").count() == 0
        print(tag, "errors JS:", errs)
        assert not errs
        nav.close()
print("NAVEGADOR JOCS OK")
