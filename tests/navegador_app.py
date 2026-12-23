"""El mode APP (?app=1): res que surti de l'app, pantalla de les famílies, esborrar amb porta d'adults, «enrere» d'Android i pausa en segon pla.

    python3 tests/navegador_app.py [webkit|chromium]
"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

import silenci  # noqa: F401

ARREL = Path(__file__).resolve().parent.parent
MOTORS = [a for a in sys.argv[1:] if a in ("webkit", "chromium")] or ["webkit", "chromium"]


class Mut(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


serv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mut, directory=str(ARREL / "web/juego")))
threading.Thread(target=serv.serve_forever, daemon=True).start()
CASA = f"127.0.0.1:{serv.server_port}"
# amb «enrere», des de cada joc i des de cada pantalla de dins, s'arriba sempre a la portada
ENRERE = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), mal = [];
  const ids = [...document.querySelectorAll("button[data-fa='bloc']")].map((b) => b.dataset.arg);
  for (const id of ids) for (const dins of [0, 1]) {
    $(`button[data-fa='bloc'][data-arg='${id}']`).click(); await espera(420);
    if (dins) { const b = [...document.querySelectorAll("#app button")].find((x) => !x.disabled && /^(cat|ang_jocs|ang_cami|ang_contes|lg_conte)$/.test(x.dataset.fa || "")); if (!b) { window.__enrere(); await espera(350); continue; } b.click(); await espera(420); }
    let n = 0; while (!$(".graella") && n < 6) { window.__enrere(); n++; await espera(350); }
    if (!$(".graella")) { mal.push([id, dins]); break; }
  }
  return [ids.length, mal, window.__enrere()];
}"""
# un sol «enrere» puja un sol nivell: del dibuix a la galeria (no a la portada) i de les llistes d'anglès a la tria (verificador, 23 des 2026)
UN_PAS = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), mal = [];
  const toca = async (s) => { if (!$(s)) throw new Error("no hi és: " + s); $(s).click(); await espera(500); };
  await toca("[data-arg='Colors']"); const n = document.querySelectorAll("#app button").length; await toca("#app button:not(.nav)"); if (!$("[data-fa='jn_cl_galeria']")) mal.push("no s'obre el dibuix");
  window.__enrere(); await espera(500); if ($(".graella") || document.querySelectorAll("#app button").length !== n) mal.push("Coloreja"); window.__enrere(); await espera(500); if (!$(".graella")) mal.push("Coloreja, galeria");
  for (const fa of ["ang_cami", "ang_contes", "ang_jocs"]) { await toca("[data-arg='Angles']"); await toca(`[data-fa='${fa}']`); window.__enrere(); await espera(500); if (!$("[data-fa='ang_jocs']") || $(".graella")) mal.push(fa); window.__enrere(); await espera(500); if (!$(".graella")) mal.push(fa + ", tria"); }
  return mal;
}"""
with sync_playwright() as p:
    for motor in MOTORS:
        nav = getattr(p, motor).launch(); fora, errs = [], []
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        ctx.route(lambda u: CASA not in u and not u.startswith(("data:", "blob:")), lambda r: (fora.append(r.request.url), r.abort())[0])
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        web = ctx.new_page(); web.goto(f"http://{CASA}/index.html"); web.locator(".gominola").first.wait_for()
        assert web.locator("[data-fa='app_info']").count() == 0, "a la web no hi ha d'haver el botó de l'app"; web.close()
        pg.goto(f"http://{CASA}/index.html?app=1"); pg.locator(".gominola").first.wait_for()
        assert not {"grup", "kahoot"} & set(pg.locator(".graella").inner_text().lower().split())
        n, mal, casa = pg.evaluate(ENRERE); print(motor, n, "jocs, enrere:", mal); assert n == 16 and not mal and casa is False
        mal = pg.evaluate(UN_PAS); print(motor, "un enrere, un nivell:", mal); assert not mal
        pg.locator("[data-arg='Concurs']").click(); pg.locator("[data-fa='cat']").first.wait_for(); assert "kahoot" not in pg.locator("#app").inner_text().lower(), "marca registrada"
        assert pg.locator("[data-fa='grup']").count() == 0
        # el rellotge s'atura en segon pla
        pg.locator("[data-arg='barreja']").click(); pg.locator("#num").wait_for(); pg.wait_for_timeout(300)
        amaga = "(v) => { Object.defineProperty(document, 'hidden', { get: () => v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
        pg.evaluate(amaga, True); a = int(pg.locator("#num").inner_text()); pg.wait_for_timeout(3000); pg.evaluate(amaga, False); pg.wait_for_timeout(300)
        b = int(pg.locator("#num").inner_text()); print(motor, "segons abans i després de 3 s fora:", a, b); assert a - b <= 1
        # la pregunta següent comença ja amagada: en tornar no pot tenir més segons dels que toca
        tot = pg.evaluate("() => +document.getElementById('num').textContent"); pg.locator(".resposta").first.click(); pg.wait_for_timeout(400); pg.evaluate(amaga, True); pg.wait_for_timeout(4500); pg.evaluate(amaga, False); pg.wait_for_timeout(300)
        c = int(pg.locator("#num").inner_text()); print(motor, "segons de la pregunta següent:", c, "de", tot); assert 23 <= c <= 25
        pg.evaluate("() => window.__enrere()"); pg.wait_for_timeout(400)
        # sense micròfon als jocs d'anglès
        pg.evaluate("() => localStorage.setItem('am_progres', JSON.stringify({ nivell: 'Normal', records: { 'sumes|Normal': 900 } }))"); pg.reload()
        pg.locator("[data-arg='Angles']").click(); pg.locator("[data-fa='ang_jocs']").first.click(); pg.wait_for_timeout(500); assert "Say it" not in pg.locator("#app").inner_text()
        pg.reload(); pg.locator("[data-fa='app_info']").click(); pg.locator(".info").wait_for()
        assert pg.locator(".info a").count() == 0 and "CC BY-SA" in pg.locator(".info").inner_text()
        for w, h in ((320, 520), (390, 844), (1024, 768)):
            pg.set_viewport_size({"width": w, "height": h}); assert pg.evaluate("() => { const r = document.getElementById('rodet'); return r.scrollWidth <= r.clientWidth; }"), w
        pg.locator("[data-fa='app_esborra']").click(); pg.locator("#porta-adults").fill("1"); pg.locator("[data-fa='app_esborra_si']").click(); pg.get_by_role("alert").wait_for()
        assert pg.evaluate("() => !!localStorage.am_progres"), "s'ha esborrat amb el resultat malament"
        x, y = pg.locator(".info p b").filter(has_text="×").inner_text().split(" × "); pg.locator("#porta-adults").fill(str(int(x) * int(y))); pg.locator("[data-fa='app_esborra_si']").click()
        pg.get_by_role("status").wait_for(); assert pg.evaluate("() => Object.keys(localStorage).filter((k) => k.startsWith('am_')).length") == 0
        assert not fora and not errs, (fora, errs); print(motor, "privacitat, crèdits i esborrar: bé"); nav.close()
print("NAVEGADOR APP OK")
