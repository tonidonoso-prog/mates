"""Mates, Càlcul mental i Repte es fan al mòbil: es juguen SENSE connexió, i el nivell que tria el nen no torna enrere.

    python3 tests/navegador_exercicis.py [url] [webkit|chromium]
"""
import sys

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401

URL = next((a for a in sys.argv[1:] if "://" in a), "http://localhost:8599/")
MOTORS = [a for a in sys.argv[1:] if a in ("webkit", "chromium")] or ["webkit", "chromium"]
# tot dins la pàgina: sense connexió, Playwright va lent. La resposta surt de la tanda que ha fet EX (test_kahoot_js.py ja la recalcula).
AJUDES = """() => {
  const $ = window.$$ = (s) => document.querySelector(s), espera = window.__espera = (ms) => new Promise((r) => setTimeout(r, ms));
  window.__fins = async (f) => { for (let i = 0; i < 80; i++) { if (f()) return true; await espera(50); } return false; };
  const lot = EX.lot; window.__fets = new Map(); window.__nivells = [];
  const net = (t) => t.replace(/×/g, "").replace(/[^0-9A-ZÀ-Ú]/gi, "");
  EX.lot = (j, o, n, a) => { const l = lot(j, o, n, a); window.__nivells.push(n);
    for (const p of l) __fets.set(net((p[2] || p[0]).replace(/<[^>]*>/g, "").replace(/ x /g, "")), p[1]); return l; };
  window.__respon = async () => {
    if (!await __fins(() => $(".mates-pregunta .escrit") && !$(".mates-pregunta.encert") && !$("#avis").textContent)) return "no surt cap exercici";
    const w = document.documentElement.clientWidth, b = $(".mates-pregunta");
    if ([b, ...b.querySelectorAll("*")].some((e) => { const r = e.getBoundingClientRect(); return r.right > w + 1 || r.left < -1; })) return "surt de la pantalla: " + b.textContent;
    const e = ($(".piramide") || $(".operacio")).textContent, r = __fets.get(net(e)); if (r === undefined) return "no el coneix: " + e;
    for (const d of String(r)) $(`.tecla[data-arg='${d}']`).click();      // el joc atén cada toc al cap de 170 ms
    await __fins(() => $("#escrit").textContent === String(r)); $(".tecla.ok").click(); await __fins(() => $("#avis").textContent); return $("#avis").classList.contains("si") ? "ok" : "malament: " + e + " " + r;
  };
}"""
JUGA = """async (joc) => {
  const mal = [], t0 = performance.now(); let n = 0;
  $$(`button[data-fa='bloc'][data-arg='${joc}']`).click(); if (!await __fins(() => $$(".mates-pregunta .escrit"))) return ["no comença", 0, 0];
  const ms = Math.round(performance.now() - t0), ops = [...document.querySelectorAll("button[data-fa='op']")].map((b) => b.dataset.arg).filter((o) => o !== "Repassa");
  for (const o of ops.length ? ops : Array(10).fill("")) {
    if (o) { await __espera(320); $$(`button[data-fa='op'][data-arg='${o}']`).click(); await __espera(320); }
    const r = await __respon(); n += 1; if (r !== "ok") mal.push([o, r]);
    if (r !== "ok") break;
    if (!o) await __fins(() => $$(".final") || !$$(".mates-pregunta.encert"));
  }
  if (joc === "Repte") { if (!await __fins(() => $$(".final"))) mal.push("no surt l'informe"); else if (!$$(".final").textContent.includes("10 de 10")) mal.push($$(".final").textContent); }
  await __espera(400); $$("button[data-fa='mates_inici'], .final button[data-fa='inici']").click(); await __fins(() => $$("button[data-fa='bloc']")); await __espera(400);
  return [mal, n, ms];
}"""
# dos canvis de nivell seguits just en obrir el joc, quan encara arriben refrescos del servidor
NIVELL = """async () => {
  const vist = []; $$("button[data-fa='bloc'][data-arg='Mates']").click(); await __fins(() => $$(".mates-pregunta .escrit")); await __espera(320);
  for (const n of ["Normal", "Difícil"]) { $$(`button[data-fa='nivell'][data-arg='${n}']`).click(); await __espera(350); }
  __nivells.length = 0;
  for (let i = 0; i < 40; i++) {
    $$("button[data-fa='op'][data-arg='" + (i % 2 ? "Restes" : "Sumes") + "']").click();
    await __espera(100); vist.push($$("button[data-fa='nivell'][aria-pressed='true']").dataset.arg);
  }
  return [[...new Set(vist)], [...new Set(__nivells)]];
}"""
# l'exercici més llarg de cada tipus i nivell, amb la resposta escrita, ha de cabre dins de la targeta a cada amplada
LLARGS = """() => {
  const out = []; window.__lot = EX.lot;
  for (const [j, ops] of [["Mates", ["Sumes", "Restes", "Multiplicació"]], ["Calcul", KD["|codi"].calcul_tots]]) for (const o of ops) for (const n of ["Fàcil", "Normal", "Difícil"]) {
    let m = null;
    for (let i = 0; i < 1500; i++) { const p = EX.exercici(j, o, n), l = (p[2] || p[0]).length + String(p[1]).length / 10; if (!m || l > m[0]) m = [l, p]; }
    out.push(m[1]);
  }
  window.__llargs = out; return out.length;
}"""
CAP = """async () => {
  const mal = []; let i = 0;
  for (const p of __llargs) {
    EX.lot = () => Array(20).fill(p); $$(`button[data-fa='op'][data-arg='${i++ % 2 ? "Meitats" : "Dobles"}']`).click(); await __espera(230);
    const e = $$("#escrit"); e.textContent = p[1]; e.classList.remove("buit");
    const b = $$(".mates-pregunta"), r = b.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents($$(".mates-pregunta .piramide, .mates-pregunta .operacio"));
    const t = g.getBoundingClientRect(), hiEs = p[2] ? $$(".piramide") : b.textContent.includes(p[0].match(/[0-9]+/)[0]);
    if (!hiEs || r.right > document.documentElement.clientWidth || t.right > r.right - 6 || t.left < r.left + 6) mal.push([p[0], Math.round(t.width), Math.round(r.width)]);
  }
  EX.lot = __lot; return mal;
}"""
with sync_playwright() as p:
    for motor in MOTORS:
        nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 320, "height": 568}, has_touch=True); pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)) if "Load failed" not in str(e) and "Failed to fetch" not in str(e) else None)
        pg.goto(URL); f = pg.wait_for_selector("iframe[title='app.aventura']", timeout=120000).content_frame()
        f.locator(".gominola").first.wait_for(timeout=60000); obre_bloc(f, "Mates").wait_for(timeout=60000); pg.wait_for_timeout(3000)
        f.evaluate(AJUDES); r = f.evaluate(NIVELL); assert r == [["Difícil"], ["Difícil"]], ("el nivell torna enrere", r)
        print(motor, "el nivell triat no torna enrere")
        torna = """() => $$("button[data-fa='mates_inici']").click()"""
        f.evaluate(torna); pg.wait_for_timeout(800); f.evaluate("""() => $$("button[data-fa='bloc'][data-arg='Calcul']").click()"""); pg.wait_for_timeout(800)
        n = f.evaluate(LLARGS)
        for w in (320, 390, 768):
            pg.set_viewport_size({"width": w, "height": 844}); pg.wait_for_timeout(300)
            mal = f.evaluate(CAP); print(motor, w, "px:", n, "exercicis llargs | no hi caben:", mal); assert not mal
        pg.set_viewport_size({"width": 320, "height": 568})
        pg.wait_for_timeout(1500); f.evaluate(torna); pg.wait_for_timeout(1500); ctx.set_offline(True)
        for joc, n in (("Mates", 3), ("Calcul", 12), ("Repte", 10)):
            mal, fets, ms = f.evaluate(JUGA, joc); print(motor, joc, fets, "exercicis sense connexió; comença en", ms, "ms | mal:", mal)
            assert not mal and fets == n and ms < 1000
        print(motor, "errors JS:", errs); assert not errs; nav.close()
print("NAVEGADOR EXERCICIS OK")
