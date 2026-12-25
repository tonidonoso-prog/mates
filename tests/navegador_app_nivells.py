"""A l'app: el nivell de cada joc puja i baixa sol, es recorda i es pot triar a mà; «Com va» diu què ha practicat i què li costa; i el botó del so.

    python3 tests/navegador_app_nivells.py [webkit|chromium]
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
# esperes 8 cops més curtes, i es guarda cada <audio> que es crea per mirar si és mut
JS = """(() => { const st = window.setTimeout; window.setTimeout = (f, ms, ...a) => st(f, (ms || 0) / 8, ...a);
  const A = window.Audio; window.__audios = []; window.Audio = function (...x) { const a = new A(...x); window.__audios.push(a); return a; };
  const G = AudioContext.prototype.createOscillator; window.__notes = 0; AudioContext.prototype.createOscillator = function () { window.__notes++; return G.call(this); }; })()"""


class Mut(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


serv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mut, directory=str(ARREL / "web/juego")))
threading.Thread(target=serv.serve_forever, daemon=True).start()
CASA = f"http://127.0.0.1:{serv.server_port}/index.html"


def prova(p, motor):
    nav = getattr(p, motor).launch(); ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True); ctx.add_init_script(JS)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    toca = lambda fa, arg=None: pg.evaluate("([fa, arg]) => { const b = [...document.querySelectorAll(`[data-fa='${fa}']`)].find((x) => arg === null || x.dataset.arg === arg); if (!b) throw new Error('no hi és: ' + fa + ' ' + arg); b.click(); }", [fa, arg])
    pausa = lambda ms=70: pg.wait_for_timeout(ms)
    nivell = lambda: pg.locator(".nivells [aria-pressed='true']").inner_text()
    am = lambda: json.loads(pg.evaluate("() => localStorage.am_app || '{}'"))
    mut = lambda: json.loads(pg.evaluate("() => localStorage.am_qui || '{}'")).get("mut")
    globus = lambda: pg.evaluate("() => (document.getElementById('globus') || {}).textContent || ''")

    def obre(joc):
        while pg.locator(".graella").count() == 0: pg.evaluate("() => window.__enrere()"); pausa()
        toca("bloc", joc); pausa(120)

    def mates(be, primera=True):
        """Fa un exercici; be = l'acaba encertant; primera=False: s'equivoca abans un cop."""
        t = pg.locator(".operacio").inner_text(); x, o, y = re.search(r"(\d+)\s*([+−×])\s*(\d+)", t).groups(); x, y = int(x), int(y)
        r = x + y if o == "+" else x - y if o == "−" else x * y
        for v in ([r] if be and primera else [r + 1, r] if be else [r + 1, r + 1]):
            for d in str(v) + "k": toca("tecla", "ok" if d == "k" else d); pausa(35)
        pg.wait_for_function("(t) => { const e = document.querySelector('.operacio'); return e && e.innerText !== t && !document.querySelector('#avis').textContent; }", arg=t, timeout=5000)
        return x, y

    pg.goto(CASA); pg.locator(".gominola").first.wait_for(); assert pg.locator(".so, .peu-app").count() == 0 and not pg.evaluate("() => localStorage.am_app"), "la web ha de quedar com estava"
    pg.goto(CASA + "?app=1"); pg.locator(".gominola").first.wait_for()
    # --- puja: 6 seguides a la primera; una amb ajuda talla la ratxa
    obre("Mates"); assert nivell() == "Fàcil"
    for _ in range(3): mates(True)
    mates(True, primera=False)
    for _ in range(5): mates(True)
    assert nivell() == "Fàcil", "una amb ajuda no compta"
    mates(True); assert nivell() == "Normal" and "Puges al nivell Normal" in globus(), (nivell(), globus())
    x, y = mates(True); assert x > 10 and y > 10, ("l'exercici encara és del nivell d'abans", x, y)
    # --- cada operació i cada joc, el seu
    toca("op", "Restes"); pausa(); assert nivell() == "Fàcil"
    for joc in ("Robot", "Memory", "Recta", "Concurs"): obre(joc); assert nivell() == "Fàcil", joc
    pg.reload(); pg.locator(".gominola").first.wait_for(); obre("Mates"); assert nivell() == "Normal", "no se'n recorda"
    # --- baixa amb 3 dolentes de 5, i per tornar a pujar en calen el doble
    for be in (False, True, False, False): mates(be)
    assert nivell() == "Fàcil" and "Ara, un ratet al nivell Fàcil" in globus(), (nivell(), globus())
    for _ in range(11): mates(True)
    assert nivell() == "Fàcil"; mates(True); assert nivell() == "Normal"
    # --- a mà, i sense ajust automàtic
    toca("nivell", "Fàcil"); pausa(); obre("Mates"); assert nivell() == "Fàcil", "el que es tria a mà s'ha de recordar"
    obre("Robot"); pg.evaluate("() => window.__enrere()"); pausa(); toca("app_info"); pausa(); toca("app_auto"); pausa(); assert pg.locator(".interruptor").get_attribute("aria-checked") == "false"
    obre("Mates")
    for _ in range(7): mates(True)
    assert nivell() == "Fàcil", "amb l'ajust tret no ha de pujar"
    # --- encallat al robot: 8 programes que no arriben -> tauler nou, més fàcil, a la mateixa ronda (amb l'ajust tret, res)
    pg.evaluate("() => window.__enrere()"); pausa(); toca("app_info"); pausa(); toca("app_auto")
    obre("Robot"); toca("nivell", "Difícil"); pausa()
    for k in range(8):
        pg.wait_for_function("() => document.querySelector('[data-fa=rb_dir]:not(:disabled)')", timeout=6000)
        while pg.locator(".rb-ordre").count(): toca("rb_treu", "0"); pausa(40)
        toca("rb_dir", "amunt"); pausa(40); toca("rb_dir", "avall"); pausa(40); toca("rb_corre"); pausa(60)
    pg.wait_for_function("() => document.querySelectorAll('.rb-cel').length === 36", timeout=6000); assert nivell() == "Normal" and "1 / 5" in pg.locator(".barra").inner_text(); assert am()["dies"] and list(am()["dies"].values())[0]["Robot"] == [0, 1]
    # --- sopa: tres pistes seguides en dues sopes -> baixa, i la sopa que ja té a la pantalla continua acceptant diagonals
    obre("Sopa"); toca("nivell", "Normal"); pausa()
    for k in range(2):
        for _ in range(3): toca("jn_sp_pista"); pausa(30)
        if k == 0: obre("Sopa")
    assert nivell() == "Fàcil", "el botó del nivell no diu el que toca"
    print(motor, "nivells: bé")
    # --- concurs: dues partides molt bones pugen; el tema surt a «Com va»
    pg.evaluate("() => { const o = KP.partida; KP.partida = (...a) => (window.__p = o(...a)); }")
    for k in range(2):
        obre("Concurs"); toca("cat", "natura"); pausa(); assert nivell() == "Fàcil"; toca("tema", "dinosaures"); pausa()
        assert pg.locator(".marcador .so").count() == 1
        for i in range(10):
            pg.wait_for_function("(i) => { const m = document.querySelector('.marcador span'); return m && m.textContent.startsWith(i + ' de') && !document.querySelector('.resposta:disabled'); }", arg=i + 1, timeout=6000)
            toca("resposta", str(pg.evaluate("(i) => window.__p[i].correcta", i)))
        pg.locator(".final").wait_for(timeout=6000)
    assert "10 de 10" in pg.locator(".final").inner_text() and am()["nv"]["Concurs"]["n"] == "Normal", am()["nv"]
    # --- com va
    pg.evaluate("() => { const a = JSON.parse(localStorage.am_app); const d = Object.keys(a.dies)[0]; a.hab['Taula del 7'] = { r: '0100100', d }; a.hab['Taula del 2'] = { r: '1111', d }; a.hab['Taula del 3'] = { r: '000000', d: '2020-01-01' }; localStorage.am_app = JSON.stringify(a); }")
    pg.reload(); pg.locator(".gominola").first.wait_for(); toca("app_info"); pausa(); t = pg.locator(".info").inner_text()
    be, costa = pg.locator(".habs.si").inner_text(), pg.locator(".habs.no").inner_text()
    n = am()["dies"]; assert len(n) == 1; n = next(iter(n.values())); print(motor, n, "|", be.replace("\n", ", "), "|", costa)
    assert "Taula del 7 2 de 7 a la primera" in costa and "Taula del 3" not in costa and "Taula del 2" not in be and "Dinosaures" in be and "Sumes d'una xifra" in be
    assert f"{n['Mates|Sumes'][1]} exercicis, {n['Mates|Sumes'][0]} a la primera" in t and "20 preguntes, 20 bé" in t and "Operacions per repassar" in t
    assert pg.locator(".dies .si").count() == 1
    # --- dades estranyes: no peta
    pg.evaluate("() => { localStorage.am_app = JSON.stringify({ nv: { 'Mates|Sumes': 3, Robot: { n: 'x', r: [] } }, dies: { a: 5, b: { c: 'd' } }, hab: { 'Taula del 3': '<b>', 'Taula del 4': { r: 'x' } }, auto: 'si' }); }")
    pg.reload(); pg.locator(".gominola").first.wait_for(); toca("app_info"); pausa(); assert "Encara no hi ha res" in pg.locator(".info").inner_text(); obre("Robot"); assert nivell() == "Fàcil"
    # --- so
    muts = "() => window.__audios[0].muted"; pg.evaluate("() => { HTMLMediaElement.prototype.play = function () { return Promise.resolve(); }; }")     # silenci.py ho fa tot mut en sonar: aquí es mira el que fa el joc
    assert pg.evaluate(muts) is False; toca("app_so"); pausa(); assert pg.evaluate(muts) is True and pg.locator(".so").get_attribute("aria-label") == "Posa el so"
    a = pg.evaluate("() => window.__notes"); obre("Lletres"); toca("jn_ll_veu"); pausa(); assert pg.evaluate("() => window.__notes") == a, "sona un efecte amb el so tret"
    assert "El so està tret" in globus() and pg.locator("#globus.hi").count() == 1
    pg.reload(); pg.locator(".gominola").first.wait_for(); assert pg.evaluate(muts) is True and mut() is True, "el so tret s'ha de recordar"
    obre("Lletres"); toca("jn_ll_veu"); pausa(30); pg.evaluate("() => document.querySelector('#globus button').click()"); pausa(); assert pg.evaluate(muts) is False and mut() is False and pg.locator("#globus.hi").count() == 0
    assert pg.evaluate("() => window.__notes") > 0 and not errs, errs; print(motor, "com va i so: bé"); nav.close()


with sync_playwright() as p:
    for m in MOTORS: prova(p, m)
print("NAVEGADOR APP NIVELLS OK")
