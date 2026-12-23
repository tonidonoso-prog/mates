"""Un tema fet al mòbil es juga sencer SENSE connexió (el servidor no hi pinta res) i les partides següents porten preguntes noves.

    python3 tests/navegador_kahoot_js.py [url]
"""
import sys

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
LLEGEIX = """() => { const i = document.querySelector('.rellotge-dib'), s = atob(i.src.split('base64,')[1]);
  const [h, m] = [...s.matchAll(/x1='60' y1='60' x2='([\\d.]+)' y2='([\\d.]+)'/g)].map((x) => (Math.atan2(x[1] - 60, 60 - x[2]) / 2 / Math.PI + 1) % 1);
  const q = Math.round(m * 4) % 4, ho = Math.floor(h * 12 - q / 4 + .3 + 12) % 12, H = 'UNA DUES TRES QUATRE CINC SIS SET VUIT NOU DEU ONZE DOTZE'.split(' ');
  const seg = H[ho % 12], ara = H[(ho + 11) % 12];
  return q ? ['', 'UN QUART ', 'DOS QUARTS ', 'TRES QUARTS '][q] + (/^[UO]/.test(seg) ? "D'" : 'DE ') + seg : (ara === 'UNA' ? 'LA ' : 'LES ') + ara + ' EN PUNT'; }"""
# del toc a la pregunta, mesurat DINS la pàgina: sense connexió, Playwright pot trigar segons a adonar-se que ja hi és
CRONO = """() => { let t = 0; window.__ms = []; document.addEventListener('click', (e) => { if (e.target.closest("[data-fa='tema']")) t = performance.now(); }, true);
  new MutationObserver(() => { if (t && document.querySelector('.enunciat')) { window.__ms.push(Math.round(performance.now() - t)); t = 0; } }).observe(document.body, { childList: true, subtree: true }); }"""


def comenca(f, n):
    f.wait_for_function(f"() => window.__ms.length === {n}", timeout=15000)
    ms = f.evaluate("() => window.__ms"); assert ms[-1] < 1000, ("triga a començar", ms)
    return ms


with sync_playwright() as p:
    for motor, nivell in (("webkit", "Difícil"), ("chromium", "Fàcil")):
        nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True); pg = ctx.new_page()
        errs = []; # sense xarxa, les peticions pròpies de Streamlit fallen («Load failed»); el joc no en fa cap (ni fetch ni XHR)
        pg.on("pageerror", lambda e: errs.append(str(e)) if "Load failed" not in str(e) and "Failed to fetch" not in str(e) else None)
        pg.goto(URL); f = pg.wait_for_selector("iframe[title='app.aventura']", timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); pg.wait_for_timeout(3000)
        obre_bloc(f, "Concurs").click(); f.locator("button[data-fa='cat'][data-arg='temps']").click()
        f.locator(f"button[data-fa='nivell'][data-arg='{nivell}']").first.click(); pg.wait_for_timeout(2000)
        f.evaluate(CRONO); ctx.set_offline(True)
        f.locator("button[data-fa='tema'][data-arg='rellotge']").click(); comenca(f, 1)
        for i in range(10):
            f.locator(".marcador", has_text=f"{i + 1} de 10").wait_for(timeout=8000)
            bona = f.evaluate(LLEGEIX); f.locator(".resposta").filter(has_text=bona).first.click(); f.locator(".avis.si").wait_for(timeout=2000)
        f.locator("section.final", has_text="Has encertat 10 de 10").wait_for(timeout=8000)
        mem = f.evaluate("() => JSON.parse(localStorage.am_kahoot)"); assert len(mem[f"rellotge|{nivell}"]) == 10, mem
        f.locator("section.final button[data-fa='tema']").click(); ms = comenca(f, 2)
        n = len(f.evaluate("() => JSON.parse(localStorage.am_kahoot)")[f"rellotge|{nivell}"]); assert n == (20 if nivell == "Difícil" else 10), n
        print(motor, nivell, "10 de 10 sense connexió, i una altra partida; comencen en", ms, "ms | errors JS:", errs); assert not errs; nav.close()
print("NAVEGADOR KAHOOT JS OK")
