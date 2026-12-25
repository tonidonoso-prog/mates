"""A l'app: «Avui» (uns 5 minuts de tot una mica) es juga sencer, amb el que ha fallat i una cosa nova; i els germans, cadascú amb les seves dades.

    python3 tests/navegador_app_avui.py [webkit|chromium]
    python3 tests/navegador_app_avui.py mides [320x520 ...]      les preguntes més llargues de cada tema hi caben sense baixar
"""
import functools
import http.server
import json
import re
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

import silenci  # noqa: F401

ARREL = Path(__file__).resolve().parent.parent
MOTORS = [a for a in sys.argv[1:] if a in ("webkit", "chromium")] or ["webkit", "chromium"]
JS = """(() => { const st = window.setTimeout; window.setTimeout = (f, ms, ...a) => st(f, (ms || 0) / 8, ...a); window.__dit = [];
  // cada toc en un lloc diferent: si no, el filtre del doble toc se'ls menja
  let n = 0; HTMLElement.prototype.click = function () { n += 100; this.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, clientX: n })); }; })()"""


class Mut(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


serv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mut, directory=str(ARREL / "web/juego")))
threading.Thread(target=serv.serve_forever, daemon=True).start()
CASA = f"http://127.0.0.1:{serv.server_port}/index.html"
# respon el que hi ha a la pantalla llegint-la, bé o malament. Retorna de quin joc era, o null si encara no es pot tocar res
RESPON = """(be) => {
  const $ = (s) => document.querySelector(s), tots = (s) => [...document.querySelectorAll(s)], toca = (b) => { b.click(); return true; };
  if ($(".final") || $(".graella")) return "fi";
  if ($(".full:not([hidden]) .boto")) { $(".full .boto").click(); return "continua"; }
  if ($(".full:not([hidden])")) return null;
  if ($(".teclat")) {
    const e = $(".operacio"); if (!e || $("#avis").textContent && !/Torna-ho/.test($("#avis").textContent)) return null;
    const [, a, o, b] = e.textContent.match(/(\\d+)\\s*([+−×])\\s*(\\d+)/), r = o === "+" ? +a + +b : o === "−" ? a - b : a * b;
    for (const c of String(be ? r : r + 1)) $(`[data-fa=tecla][data-arg='${c}']`).click(); $("[data-fa=tecla][data-arg=ok]").click(); return "mates " + a + o + b;
  }
  if ($(".respostes")) {
    const bs = tots(".resposta"); if (bs[0].disabled) return null; const t = $(".enunciat").textContent, net = (x) => x.textContent.slice(1);
    const q = window.__q.find((x) => x.text === t && x.opcions.every((o) => bs.some((b) => net(b) === o)) && $(".dibuix, .pregunta").innerHTML.includes(x.emoji.slice(0, 2))); if (!q) throw new Error("pregunta desconeguda: " + t);
    const bona = q.opcions[q.correcta]; bs.find((b) => (net(b) === bona) === be).click(); return "pregunta " + q.tema + " " + t;
  }
  if ($("[data-fa=ang_continua]")) { const w = $(".paraula-en").textContent; $("[data-fa=ang_continua]").click(); return "nova " + w; }
  const ops = tots(".op-ang"); if (!ops.length || ops[0].disabled) return null;
  if ($("[data-fa=lg_op]")) { const f = $(".frase-llegir").textContent, x = LLEGEIX_TOCA.find((y) => y.f === f), net = (s) => s.replace(/\\s/g, ""); ops.find((b) => (net(b.textContent) === net(x.b)) === be).click(); return "llegir " + x.n; }
  const W = ANGLES.flatMap((u) => u.w), c = $(".consigna").textContent, p = $(".pregunta-ang"), txt = (x) => x.textContent.trim();
  const w = /Escolta/.test(c) ? W.find((x) => x[0] === __dit[__dit.length - 1]) : /Què vol dir/.test(c) ? W.find((x) => x[0] === txt($(".paraula-en"))) : $(".dibuix-gran") ? W.find((x) => x[3] && x[2] === txt($(".dibuix-gran"))) : W.find((x) => "«" + x[1] + "»" === txt($(".paraula-ca")));
  ops.find((b) => [w[0], w[1], w[2]].includes(txt(b)) === be).click(); return "angles " + w[0];
}"""


def prova(p, motor):
    nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True); ctx.add_init_script(JS)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    toca = lambda fa, arg=None: pg.evaluate("([fa, arg]) => { const b = [...document.querySelectorAll(`[data-fa='${fa}']`)].find((x) => arg === null || x.dataset.arg === arg); if (!b) throw new Error('no hi és: ' + fa + ' ' + arg); b.click(); }", [fa, arg])
    pausa = lambda ms=90: pg.wait_for_timeout(ms)
    ls = lambda k: json.loads(pg.evaluate("(k) => localStorage.getItem(k) || 'null'", k))
    text = lambda s: pg.locator(s).inner_text()
    casa = lambda: pg.locator(".graella").wait_for(timeout=8000)
    vigila = lambda: pg.evaluate("() => { window.__q = window.__q || []; const o = KP.partida; KP.partida = (...a) => { const r = o(...a); window.__q.push(...r); return r; }; }")

    def juga(mal=(), para=None):
        """Juga fins al final (o fins que hagi fet `para` respostes); mal = quines respostes falla."""
        fets = []
        for _ in range(900):
            r = pg.evaluate(RESPON, len(fets) not in mal)
            if r == "fi": return fets
            if r and r != "continua":
                fets.append(r)
                if para and len(fets) >= para: return fets
            pausa(25)
        raise AssertionError(("no s'acaba", fets))

    pg.goto(CASA); pg.locator(".gominola").first.wait_for(); assert pg.locator(".dalt-app").count() == 0, "la web ha de quedar com estava"
    pg.goto(CASA + "?app=1"); casa(); vigila(); assert pg.locator(".qui-soc").count() == 0 and "5 minuts" in text(".avui")
    for w, h in ((1180, 820), (1280, 800), (1024, 768)):          # tauleta de costat: els 16 jocs a la vista, com abans de posar-hi «Avui»
        pg.set_viewport_size({"width": w, "height": h}); baix = pg.evaluate("() => Math.max(...[...document.querySelectorAll('.gominola')].map((x) => x.getBoundingClientRect().bottom)) - innerHeight"); assert baix <= 0, ("la portada no hi cap", w, h, baix)
    pg.set_viewport_size({"width": 390, "height": 844})
    # --- el primer dia, sense res fet: sumes fàcils (mai multiplicacions), tema nou, anglès nou i frases del nivell 1
    toca("avui"); pausa(); f = juga(); print(motor, "primer dia:", len(f), "respostes |", sorted({x.split()[0] for x in f}))
    assert sum(x.startswith("mates") for x in f) == 5 and all("+" in x for x in f if x.startswith("mates")), f
    assert sum(x.startswith("pregunta") for x in f) == 4 and sum(x.startswith("nova") for x in f) == 2 and sum(x.startswith("angles") for x in f) == 2 and [x for x in f if x.startswith("llegir")] == ["llegir 1"] * 4, f
    assert "15 respostes, i totes a la primera!" in text(".final") and "Tema nou d'avui" in text(".final"), text(".final")
    a = ls("am_app"); assert len(a["nous"]) == 1 and len(a["mots"]) == 2 and not a["fq"] and not a["nv"], a
    toca("inici"); casa(); assert "Ja està fet" in text(".avui"); toca("app_info"); pausa(); assert re.search(r"Avui\s*1 vegada", text(".info")), text(".info")[:300]
    # --- el que falla torna: al final del bloc, i un altre dia
    toca("inici"); casa(); toca("avui"); pausa(); f = juga(mal={0, 1, 8}); q = [x for x in f if x.startswith("pregunta")]; m = [x for x in f if x.startswith("mates")]
    assert m[0] == m[1] == m[-1] and len(m) == 7, ("l'operació que no surt ha de tornar al final", m)      # dos intents dolents i torna
    a = ls("am_app"); mt = ls("am_mates")["Mates"]; assert len(a["nous"]) == 2 and len(a["fq"]) == 1 and len(q) == 5 and len(mt) == 1, (a["fq"], mt)
    pg.evaluate("() => { const a = JSON.parse(localStorage.am_app); a.fq = [KP.partida('dinosaures', 'Fàcil', 1)[0]].map((q) => Object.assign(q, { d: a.avui })); a.hab.Banderes = { r: '00100', d: a.avui }; localStorage.am_app = JSON.stringify(a); localStorage.am_angles = JSON.stringify({ err: { cat: 3 } }); sessionStorage.q = JSON.stringify(window.__q); }")
    fallada = ls("am_app")["fq"][0]["text"]; vella = mt[0]["p"][0].replace(" ", "")
    pg.reload(); casa(); pg.evaluate("() => { window.__q = JSON.parse(sessionStorage.q); }"); vigila(); toca("avui"); pausa(); f = juga()
    assert any(x == "mates " + vella for x in f) and any(x.startswith("pregunta dinosaures") and fallada in x for x in f) and any("banderes" in x for x in f) and "angles cat" in f, (vella, fallada, f)
    a = ls("am_app"); assert not a["fq"], "encertada: ja no ha de tornar"; assert ls("am_angles")["err"] == {"cat": 2}; print(motor, "el que falla torna: bé")
    # --- surt a mitges i hi torna: continua on era; «enrere» també en surt
    toca("inici"); casa(); toca("avui"); pausa(); f1 = juga(para=7); pausa(400); pct = int(pg.locator(".progres").get_attribute("aria-valuenow")); pg.evaluate("() => window.__enrere()"); casa(); obre = "document.querySelector('.graella')"
    toca("bloc", "Mates"); pausa(); assert pg.locator(".nivells").count() == 1 and pg.locator(".ops").count() == 1, "Mates s'ha quedat en mode Avui"; pg.evaluate("() => window.__enrere()"); casa()
    toca("avui"); pausa(); ara = int(pg.locator(".progres").get_attribute("aria-valuenow")); assert abs(ara - pct) <= 3 and ara > 20, (pct, ara)
    f2 = juga(); n = int(re.search(r"(\d+) respostes", text(".final")).group(1)); assert n == len([x for x in f1 + f2 if not x.startswith("nova")]), (n, f1, f2)
    # --- passats 5 minuts no comença cap més bloc, però el repàs i la cosa nova sempre hi són
    toca("inici"); casa(); pg.evaluate("() => { const o = performance.now.bind(performance); performance.now = () => o() * 200; }"); toca("avui"); pausa(); f = juga(); assert {x.split()[0] for x in f} == {"mates", "pregunta"} and "Fet per avui" in text(".final"), f
    print(motor, "a mitges i temps: bé"); pg.reload(); casa()

    # --- GERMANS. El primer es queda el que ja tenia i el segon comença de zero
    adults = lambda: (lambda x, y: str(int(x) * int(y)))(*pg.locator(".info p b").filter(has_text="×").inner_text().split(" × "))
    jo = {k: ls(k) for k in ("am_app", "am_mates", "am_angles", "am_kahoot")}
    toca("app_info"); pausa(); toca("qui_afegeix"); pausa(700); assert "ja hi jugava" in text("h1") and pg.locator(".animal").count() == 12
    pg.evaluate("() => window.__enrere()"); pausa(); assert pg.locator(".info").count() == 1 and ls("am_qui") is None
    toca("qui_afegeix"); pausa(700); toca("qui_animal", "guineu"); toca("qui_animal", "gat"); pausa(700); assert "s'hi afegeix" in text("h1") and pg.locator(".animal").count() == 11; toca("qui_animal", "gos"); toca("qui_animal", "gos"); pausa(700)
    assert text(".animals").split() == ["Guineu", "Gos"] and ls("am_qui")["qui"] == [{"k": "", "a": "guineu"}, {"k": "@2", "a": "gos"}]
    toca("qui_soc", "@2"); casa(); pausa(200); assert "an_gos" in pg.locator(".qui-soc img").get_attribute("src") and "5 minuts" in text(".avui"), "el segon ha de començar de zero"
    toca("app_info"); pausa(); assert "Com va el gos" in text(".info") and "Encara no hi ha res" in text(".info"); toca("inici"); casa()
    vigila(); toca("bloc", "Mates"); pausa(); toca("nivell", "Difícil"); pausa(); toca("app_so"); pausa(); pg.evaluate("() => window.__enrere()"); casa(); toca("avui"); pausa(); juga(mal={0, 1, 8}); toca("inici"); casa()
    assert {k: ls(k) for k in jo} == jo, "les dades d'un germà han canviat les de l'altre"
    assert ls("am_app@2")["nv"]["Mates|Sumes"]["n"] == "Difícil" and ls("am_mates@2")["Mates"] and ls("am_kahoot@2"), "el segon no desa el seu"
    # --- en tornar a obrir l'app pregunta qui juga, i allà «enrere» no entra enlloc; el so tret és de tot l'aparell
    pg.goto("about:blank"); pg.evaluate("() => 0"); pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e))); pg.close(); pg2.goto(CASA + "?app=1"); pg2.locator(".qui").wait_for(); assert pg2.evaluate("() => window.__enrere()") is False and pg2.locator(".qui").count() == 1
    pg = pg2; pausa(700); toca("qui_soc", ""); casa(); pausa(200); assert "an_guineu" in pg.locator(".qui-soc img").get_attribute("src") and "Ja està fet" in text(".avui") and pg.locator(".so").get_attribute("aria-label") == "Posa el so"
    toca("bloc", "Mates"); pausa(); assert pg.locator(".nivells [aria-pressed='true']").inner_text() == "Fàcil"; pg.evaluate("() => window.__enrere()"); casa()
    # si torna després de més de 20 minuts i és a la portada, ho torna a preguntar; abans, o dins d'un joc, no
    amaga = "([v, min]) => { const n = Date.now; Date.now = () => n() + min * 60000; Object.defineProperty(document, 'hidden', { get: () => v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
    pg.evaluate(amaga, [True, 0]); pg.evaluate(amaga, [False, 5]); pausa(); assert pg.locator(".graella").count() == 1
    toca("bloc", "Robot"); pausa(); pg.evaluate(amaga, [True, 0]); pg.evaluate(amaga, [False, 30]); pausa(); assert pg.locator(".qui").count() == 0; pg.evaluate("() => window.__enrere()"); casa()
    pg.evaluate(amaga, [True, 0]); pg.evaluate(amaga, [False, 30]); pausa(700); assert pg.locator(".qui .animal").count() == 2; toca("qui_soc", ""); casa()
    # sense so, a «Avui» no surt mai «Escolta i toca el dibuix»
    pg.evaluate("() => { localStorage.am_angles = JSON.stringify({ err: { cat: 9, dog: 9 } }); }"); pg.reload(); pg.locator(".qui").wait_for(); toca("qui_soc", ""); casa()          # sense esperar: el primer toc, encara que sigui de seguida, ha de valer
    for _ in range(6):
        vigila(); toca("avui"); pausa(); vist = pg.evaluate("() => { window.__c = []; new MutationObserver(() => { const c = document.querySelector('.consigna'); if (c) window.__c.push(c.textContent); }).observe(document.getElementById('app'), { childList: true }); }"); juga(mal={7}); assert "Com es diu en anglès?" in pg.evaluate("() => window.__c") or "Què vol dir?" in pg.evaluate("() => window.__c"); assert "Escolta i toca el dibuix" not in pg.evaluate("() => window.__c"); toca("inici"); casa()
    # --- un tercer; treure'n un i esborrar-ne el progrés demana la porta d'adults i no toca els altres
    toca("app_info"); pausa(); toca("qui_afegeix"); pausa(700); assert pg.locator(".animal").count() == 10; toca("qui_animal", "panda"); pausa(); assert pg.locator(".animal").count() == 3; toca("inici"); casa()
    toca("app_info"); pausa(); toca("app_treu", "@2"); pausa(); assert "el gos" in text(".info") and "×" in text(".info"); pg.locator("#porta-adults").fill("1"); toca("app_esborra_si"); pausa(); assert pg.get_by_role("alert").count() == 1 and ls("am_app@2")
    pg.locator("#porta-adults").fill(adults()); toca("app_esborra_si"); pausa(200); assert "ja no hi és" in text(".info") and ls("am_app@2") is None and ls("am_mates@2") is None and [x["a"] for x in ls("am_qui")["qui"]] == ["guineu", "panda"]
    toca("app_esborra"); pausa(); assert "de la guineu" in text(".info"); pg.evaluate("() => { localStorage['am_app@3'] = JSON.stringify({ avui: 'x' }); }"); pg.locator("#porta-adults").fill(adults()); toca("app_esborra_si"); pg.get_by_role("status").wait_for()
    assert "la guineu torna a començar de zero" in text(".info") and ls("am_mates") is None and ls("am_app@3") and len(ls("am_qui")["qui"]) == 2
    # treure qui juga ara: queda un sol nen i l'app torna a ser com abans de tenir germans
    toca("app_treu", ""); pausa(); pg.locator("#porta-adults").fill(adults()); toca("app_esborra_si"); pg.get_by_role("status").wait_for(); pausa(200); assert "Com va\n" in text(".info") and pg.locator(".germans").count() == 0 and ls("am_qui")["ara"] == "@3"
    toca("inici"); casa(); assert pg.locator(".qui-soc").count() == 0; pg.reload(); casa()
    toca("app_info"); pausa(); toca("qui_afegeix"); pausa(700); assert "s'hi afegeix" in text("h1"); toca("qui_animal", "mico"); pausa(); assert ls("am_qui")["qui"][1] == {"k": "@4", "a": "mico"}
    # --- dades estranyes: no peta
    pg.evaluate("() => { localStorage.am_qui = JSON.stringify({ ara: 'x', qui: [3, { k: '@2', a: 'drac' }, { k: '', a: 'gat' }, { k: '', a: 'gos' }] }); localStorage.am_app = JSON.stringify({ fq: [1, { text: 'a' }], nous: 'x', mots: [3, 'zzz'], avui: 7 }); }")
    pg.reload(); casa(); vigila(); assert pg.locator(".qui-soc").count() == 0; toca("avui"); pausa(); juga(); assert not errs, errs
    print(motor, "germans: bé"); nav.close()


def mides(p, mida):
    w, h = map(int, mida.split("x")); nav = p.webkit.launch(); ctx = nav.new_context(viewport={"width": w, "height": h}, has_touch=True)
    ctx.add_init_script(JS.replace("/ 8", "/ 30") + "; Date.prototype.getDate = () => 1;"); pg = ctx.new_page(); mal = []           # dia 1: les preguntes que ha fallat surten just després del tema nou
    pg.goto(CASA + "?app=1"); pg.locator(".graella").wait_for(); temes = pg.evaluate("() => PD.categories.flatMap((c) => c.temes.map((t) => t.id)).filter((t) => KP.te(t))")
    for t in temes:
        # les 3 preguntes amb més lletres de 40, amb les respostes incloses
        pg.evaluate("""(t) => { localStorage.clear(); const q = []; for (let i = 0; i < 40; i++) { const x = KP.pregunta(t, ["Fàcil", "Normal", "Difícil"][i % 3]); if (x && !q.some((y) => y.text === x.text && y.emoji === x.emoji)) q.push(Object.assign(x, { d: "2099-01-01" })); }
          const llarg = (x) => x.text.length + 2 * Math.max(...x.opcions.map((o) => o.length)) + (x.emoji ? 20 : 0) + x.emoji.replace(/<[^>]+>/g, "").length; q.sort((a, b) => llarg(b) - llarg(a)); localStorage.am_app = JSON.stringify({ fq: q.slice(0, 3) }); }""", t)
        pg.reload(); pg.locator(".graella").wait_for(); pg.evaluate("() => { window.__q = JSON.parse(localStorage.am_app).fq; const o = KP.partida; KP.partida = (...a) => { const r = o(...a); window.__q.push(...r); return r; }; document.querySelector('.avui').click(); }")
        vist = set()
        for _ in range(600):
            r = pg.evaluate("""() => { const e = document.querySelector(".avui-que"); if (!e || !/Tornem/.test(e.textContent)) return e && /Llegim/.test(e.textContent) ? "fi" : null;
              const b = [...document.querySelectorAll(".resposta")]; if (!b.length || b[0].disabled) return null; const r = b.map((x) => x.getBoundingClientRect());
              return [document.querySelector(".enunciat").textContent + document.querySelector(".pregunta").innerHTML.length, Math.round(Math.max(...r.map((x) => x.bottom)) - innerHeight), Math.round(Math.max(...r.map((x) => x.right)) - innerWidth), Math.max(...b.map((x) => x.scrollWidth - x.clientWidth))]; }""")
            if r == "fi": break
            if r and r[0] not in vist:
                vist.add(r[0])
                if r[1] > 0 or r[2] > 0 or r[3] > 1: mal.append((t, r))
            pg.evaluate(RESPON, True); pg.wait_for_timeout(15)
        assert len(vist) >= 1, t
    # els exercicis: el més llarg de cada tipus i nivell, com a fallat (surt el segon del bloc de mates)
    tipus = pg.evaluate("() => PD.calcul_tipus.map((x) => ['Calcul', x[0]]).concat(['Sumes', 'Restes', 'Multiplicació'].map((x) => ['Mates', x])).flatMap((x) => PD.nivells.map((n) => x.concat(n)))")
    for j, op, n in tipus:
        pg.evaluate("""([j, op, n]) => { localStorage.clear(); const llarg = (p) => (p[4] || "").length * 2 + p[0].length + (p[2] || "").length, v = [...Array(5)].flatMap(() => EX.lot(j, op, n, [])).sort((a, b) => llarg(b) - llarg(a));
          localStorage.am_mates = JSON.stringify(Object.assign({ Mates: [], Calcul: [] }, { [j]: [{ p: v[0], n: 2 }] })); window.__bona = v[0][1]; localStorage.am_app = JSON.stringify({ nv: { [j + "|" + op]: { n, r: [] } } }); }""", [j, op, n])
        pg.reload(); pg.locator(".graella").wait_for(); pg.evaluate("() => document.querySelector('.avui').click()"); pg.locator(".teclat").wait_for()
        for k in range(5):
            r = pg.evaluate("() => { const b = [...document.querySelectorAll('.tecla')].map((x) => x.getBoundingClientRect()), q = document.querySelector('.mates-pregunta'); return [Math.round(Math.max(...b.map((x) => x.bottom)) - innerHeight), Math.round(Math.min(...b.map((x) => x.height))), q.scrollWidth - q.clientWidth]; }")
            if r[0] > 0 or r[1] < 44 or r[2] > 1: mal.append((op, n, r)); break
            # dos intents dolents i surt el següent
            for _ in range(2): pg.evaluate("() => { for (const c of ['9', '9', '9', '9', '9', 'ok']) document.querySelector(`[data-fa=tecla][data-arg='${c}']`).click(); }")
            pg.wait_for_timeout(110)
    nav.close(); print(mida, len(temes), "temes i", len(tipus), "tipus d'exercici | no hi caben:", mal); assert not mal


if "mides" in sys.argv:
    with sync_playwright() as p:
        for m in [a for a in sys.argv[1:] if re.match(r"\d+x\d+$", a)] or ["320x520", "390x844"]: mides(p, m)
    print("AVUI MIDES OK"); sys.exit()
with sync_playwright() as p:
    for m in MOTORS: prova(p, m)
print("NAVEGADOR APP AVUI OK")
