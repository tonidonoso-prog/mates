"""Obre TOTS els temes i totes les barreges (tot es fa al mòbil), sense connexió i en un mòbil petit: surt la pregunta amb 4 respostes diferents i res surt de la pantalla.

    python3 tests/navegador_kahoot_llistes.py [url] [webkit|chromium]
"""
import sys

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401

URL = next((a for a in sys.argv[1:] if "://" in a), "http://localhost:8599/")
MOTORS = [a for a in sys.argv[1:] if a in ("webkit", "chromium")] or ["webkit"]
# tot dins la pàgina: sense connexió, Playwright va lent
TOTS = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), out = [];
  const fins = async (f) => { for (let i = 0; i < 60; i++) { if (f()) return true; await espera(50); } return false; };
  const cats = [...document.querySelectorAll("button[data-fa='cat']")].map((b) => b.dataset.arg);
  for (const c of cats) {
    $(`button[data-fa='cat'][data-arg='${c}']`).click(); await fins(() => $("button[data-fa='tema']") && !$("button[data-fa='cat']")); await espera(320);
    for (const t of [...document.querySelectorAll("button[data-fa='tema']")].map((b) => b.dataset.arg)) {
      if (!KP.te(t)) { out.push([t, "no es fa al mòbil"]); continue; }
      $(`button[data-fa='tema'][data-arg='${t}']`).click();
      if (!await fins(() => $(".enunciat"))) { out.push([t, "no comença"]); return out; }
      const o = [...document.querySelectorAll(".resposta")], w = document.documentElement.clientWidth;
      const fora = [...document.querySelectorAll(".pregunta, .pregunta *, .resposta")].some((e) => { const r = e.getBoundingClientRect(); return r.right > w + 1 || r.left < -1; }) || o.some((b) => b.scrollWidth > b.clientWidth + 1);
      out.push([t, o.length !== 4 || new Set(o.map((b) => b.textContent)).size !== 4 ? "respostes" : !$(".enunciat").textContent.trim() ? "sense text" : fora ? "surt de la pantalla: " + $(".enunciat").textContent + " / " + o.map((b) => b.textContent).join(" / ") : "ok"]);
      await espera(320); $("button[data-fa='sortir']").click(); await fins(() => $("button[data-fa='tema']") && !$(".enunciat")); await espera(320);
    }
    $("button[data-fa='categories']").click(); await fins(() => $("button[data-fa='cat']")); await espera(320);
  }
  $("button[data-fa='tema'][data-arg='barreja']").click(); out.push(["barreja", await fins(() => $(".enunciat")) ? "ok" : "no comença"]);
  return out;
}"""
with sync_playwright() as p:
    for motor in MOTORS:
        nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 320, "height": 520}, has_touch=True); pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)) if "Load failed" not in str(e) and "Failed to fetch" not in str(e) else None)
        pg.goto(URL); f = pg.wait_for_selector("iframe[title='app.aventura']", timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); pg.wait_for_timeout(3000)
        obre_bloc(f, "Concurs").click(); f.locator("button[data-fa='cat']").first.wait_for(); pg.wait_for_timeout(2000); ctx.set_offline(True)
        r = f.evaluate(TOTS); mal = [x for x in r if x[1] != "ok"]
        quants = f.evaluate("() => KD['|codi'].temes.length") + 13
        print(motor, len(r), "temes sense connexió | mal:", mal, "| errors JS:", errs); assert not mal and not errs and len(r) == quants, (len(r), quants); nav.close()
print("NAVEGADOR KAHOOT LLISTES OK")
