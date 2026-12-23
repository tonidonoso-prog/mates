"""El joc arrenca SENSE Streamlit (com a l'app d'iOS i Android): es serveix només la carpeta web/juego i no pot demanar res a cap altre lloc.

    python3 tests/navegador_sol.py [url de Streamlit] [webkit|chromium]
    python3 tests/navegador_sol.py https://…/component/app.aventura/index.html directe     només l'arrencada, a l'adreça pròpia del joc
"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

import silenci  # noqa: F401

ARREL = Path(__file__).resolve().parent.parent
URL = next((a for a in sys.argv[1:] if "://" in a), "http://localhost:8599/"); DIRECTE = "directe" in sys.argv
MOTORS = [a for a in sys.argv[1:] if a in ("webkit", "chromium")] or ["webkit", "chromium"]


class Mut(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


serv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mut, directory=str(ARREL / "web/juego")))
threading.Thread(target=serv.serve_forever, daemon=True).start()
SOL = URL if DIRECTE else f"http://127.0.0.1:{serv.server_port}/index.html"; CASA = SOL.split("/")[2]
JOCS = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), mal = [];
  const fins = async (f) => { for (let i = 0; i < 60; i++) { if (f()) return true; await espera(50); } return false; };
  const ids = [...document.querySelectorAll("button[data-fa='bloc']")].map((b) => b.dataset.arg);
  for (const id of ids) {
    $(`button[data-fa='bloc'][data-arg='${id}']`).click();
    if (!await fins(() => !$(".graella") && $("#app").children.length)) { mal.push([id, "no s'obre"]); break; }
    await espera(700); if ($(".carregant")) mal.push([id, "es queda carregant"]);
    const trencades = [...document.images].filter((i) => i.complete && !i.naturalWidth).map((i) => i.src); if (trencades.length) mal.push([id, trencades]);
    const inici = [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "Inici"); if (!inici) { mal.push([id, "sense botó Inici"]); break; }
    inici.click(); if (!await fins(() => $(".graella"))) { mal.push([id, "no torna a l'inici"]); break; } await espera(320);
  }
  return [ids, mal];
}"""
PARTIDA = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), fins = async (f) => { for (let i = 0; i < 160; i++) { if (f()) return true; await espera(50); } return false; };
  const pt = KP.partida; let qs; KP.partida = (...a) => qs = pt(...a);
  $("button[data-fa='bloc'][data-arg='Concurs']").click(); await fins(() => $("button[data-fa='cat']")); await espera(320);
  $("button[data-fa='nivell'][data-arg='Normal']").click(); await espera(400);
  $("button[data-fa='cat'][data-arg='mates']").click(); await fins(() => $("button[data-fa='tema'][data-arg='sumes']")); await espera(320);
  $("button[data-fa='tema'][data-arg='sumes']").click();
  for (let i = 0; i < 10; i++) { if (!await fins(() => $(".marcador") && $(".marcador").textContent.includes((i + 1) + " de 10") && $(".resposta:not([disabled])"))) return "encallat a la " + (i + 1); await espera(200); $(`.resposta[data-arg='${qs[i].correcta}']`).click(); }
  return await fins(() => $("section.final")) ? $("section.final").textContent.replace(/\\s+/g, " ") : "sense final";
}"""
with sync_playwright() as p:
    for motor in MOTORS:
        nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True); fora = []
        ctx.route(lambda u: CASA not in u and not u.startswith(("data:", "blob:")), lambda r: (fora.append(r.request.url), r.fulfill(status=200, content_type="text/html", body="fora"))[0])
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        no_hi_son = []; pg.on("response", lambda r: no_hi_son.append(r.url) if r.status >= 400 and "favicon" not in r.url else None)
        pg.goto(SOL); pg.locator(".gominola").first.wait_for(timeout=20000)
        fonts = pg.evaluate("async () => { await document.fonts.ready; return [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/\"/g, '')); }")
        assert {"Lilita One", "Andika"} <= set(fonts), fonts
        ids, mal = pg.evaluate(JOCS); print(motor, len(ids), "jocs oberts sense Streamlit | mal:", mal, "| peticions a fora:", fora); assert not mal and len(ids) == 16 and ids[0] == "Concurs" and not fora
        if not DIRECTE or motor == MOTORS[0]:
            fi = pg.evaluate(PARTIDA); assert "encertat 10 de 10" in fi and "primer rècord" in fi, fi
            pr = pg.evaluate("() => JSON.parse(localStorage.am_progres)"); assert pr["nivell"] == "Normal" and pr["records"]["sumes|Normal"] > 0 and set(pr) == {"nivell", "records"}, pr
            pg.reload(); pg.locator("button[data-fa='bloc'][data-arg='Concurs']").click(); pg.locator("button[data-fa='cat'][data-arg='mates']").click(); pg.wait_for_timeout(500)
            assert pg.locator("button[data-fa='nivell'][aria-pressed='true']").inner_text() == "Normal" and pg.locator("button[data-arg='sumes'] .rec").count() == 1; print(motor, "en tornar a obrir hi són el nivell i el rècord")
            for dolent in ('"x"', "[1", '{"nivell":3,"records":[1,"a"]}', '{"records":{"sumes|Normal":"<b>"}}'):          # dades malmeses: arrenca igual
                pg.evaluate("(d) => localStorage.setItem('am_progres', d)", dolent); pg.reload(); pg.locator(".gominola").first.wait_for(timeout=8000)
            if not DIRECTE:          # en viu, això ja obre la pàgina de Streamlit, que carrega scripts seus
                pg.locator("button[data-fa='bloc'][data-arg='Concurs']").click(); pg.locator("button[data-fa='grup']").click(); pg.wait_for_url("**/?grup=1", timeout=8000); fora.clear()
        assert not fora, fora
        assert not no_hi_son, no_hi_son; print(motor, "errors JS:", errs); assert not errs; nav.close()
    if not DIRECTE:
        # el que porta el joc a dins és el mateix que envia el servidor, i ?grup=1 obre el Kahoot en grup
        nav = p.webkit.launch(); pg = nav.new_page(viewport={"width": 1100, "height": 900}); pg.goto(URL)
        f = pg.wait_for_selector("iframe[title='app.aventura']", timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); pg.wait_for_timeout(2500)
        f.evaluate("() => addEventListener('message', (e) => { if (e.data && e.data.type === 'streamlit:render') window.__a = e.data.args; })")
        f.locator("button[data-fa='bloc'][data-arg='Mates']").click(); f.wait_for_function("() => window.__a", timeout=20000)
        a, d = f.evaluate("() => [window.__a, window.PD]")
        for k in ("categories", "calcul_tipus", "nivells", "n_preguntes", "segons"):
            assert a[k] == d[k], k
        net = lambda v: sorted([b["id"], b["nom"], b["desc"], b["img"]] for b in v); assert net(a["blocs"]) == net(d["blocs"]); print("mateixa portada i mateixos temes que el servidor")
        pg.goto(URL.split("?")[0] + "?grup=1"); pg.get_by_text("PANTALLA GRAN").first.wait_for(timeout=60000); print("?grup=1 obre el Kahoot en grup"); nav.close()
print("NAVEGADOR SOL OK")
