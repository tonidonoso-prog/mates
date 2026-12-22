"""Els set jocs passats a la cara nova el 22 des 2026: Memory, Penjat, Sopa, Lectura, Lletres, Coloreja i Golut. Hi juga com un nen,
llegint la pantalla: primer s'equivoca i després ho fa bé, a cada nivell, fins a la pantalla final. També el robot (treure una
fletxa del mig) i «Repassa» de Mates.

    python3 tests/navegador_classics.py [url] [mobil|petit|pc]      (sense 2n argument, les tres mides)
"""
import itertools
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401  (proves sempre en silenci: no han de sonar pels altaveus)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
MIDES = {"mobil": ("webkit", 390, 844), "petit": ("webkit", 320, 520), "pc": ("chromium", 1280, 800)}
TRIA = [a for a in sys.argv[2:] if a in MIDES] or list(MIDES)
SALTA = [a[1:] for a in sys.argv[2:] if a[0] == '-']          # -Memory: salta un joc
IFR = "iframe[title='app.aventura']"
ARREL = Path(__file__).resolve().parent.parent
subprocess.run([sys.executable, str(ARREL / "eines" / "exporta_jocs.py"), "comprova"], check=True)
D = json.loads(re.search(r"window\.JOCS = (\{.*\});", (ARREL / "web/juego/jocs_dades.js").read_text(), re.S).group(1))
NIV = ["Fàcil", "Normal", "Difícil"]


def b(f, fa, arg=None):
    return f.locator(f"button[data-fa='{fa}']" + (f"[data-arg='{arg}']" if arg is not None else ""))


def final(f):
    f.locator(".final").wait_for(timeout=15000)
    t = f.locator(".estrelles-grans").inner_text().replace("\n", " ")
    b(f, "jn_nou").click(); time.sleep(.5)
    assert f.locator(".final").count() == 0
    return t


def cap(f, nom):
    """Tot el joc es veu sense baixar i res no surt per la dreta."""
    m = f.evaluate("""() => { const r = document.getElementById('rodet'), bs = [...document.querySelectorAll('#app button')].filter((x) => !x.closest('.ll-tira'));
        return [Math.max(...bs.map((x) => x.getBoundingClientRect().bottom)) - innerHeight, Math.max(...bs.map((x) => x.getBoundingClientRect().right)) - innerWidth, r.scrollWidth - r.clientWidth]; }""")
    assert m[0] <= 0 and m[1] <= 0 and m[2] <= 0, (nom, m)


def memory(f, n):
    cares = {}
    cs = b(f, "jn_mm"); tot = cs.count()
    llegeix = lambda k: cs.nth(k).locator(".mm-cara").inner_text().strip()
    assert cs.first.locator(".mm-dors").is_visible() and not cs.first.locator(".mm-cara").is_visible()
    for k in range(0, tot, 2):                      # les gira totes de dues en dues (la següent, sense esperar que es tapin)
        for q in (k, k + 1):
            cs.nth(q).click(); time.sleep(.12); cares[q] = llegeix(q)
            assert cares[q] and cs.nth(q).locator(".mm-cara").is_visible()
    time.sleep(1.3)
    for c in set(cares.values()):
        a, d = [k for k, v in cares.items() if v == c]
        if "feta" in cs.nth(a).get_attribute("class"): continue
        cs.nth(a).click(); time.sleep(.08); cs.nth(d).click(); time.sleep(.12)
    return final(f)


def penjat(f, n):
    base = str.maketrans("ÀÈÉÍÏÒÓÚÜ", "AEEIIOOUU"); tots = [w for ws in D["PENJAT_PARAULES"].values() for w in ws]
    for ronda in range(5):
        f.locator(".pj-tecla:not([disabled])").first.wait_for(timeout=9000)
        if ronda == 0:                              # una paraula perduda: ha d'ensenyar-la
            mal = [l for l in "WKXYQZÇJFVHB"]
            while f.locator(".pj-tecla:not([disabled])").count():
                l = mal.pop(0) if mal else f.locator(".pj-tecla:not([disabled])").first.inner_text()
                if b(f, "jn_pj", l).is_enabled(): b(f, "jn_pj", l).click(); time.sleep(.06)
        else:
            while f.locator(".pj-tecla:not([disabled])").count():
                ls = f.locator(".pj-lletra").all_inner_texts(); dites = {t for t in f.locator(".pj-tecla[disabled]").all_inner_texts()}
                cand = [w for w in tots if len(w) == len(ls) and all((x == c) if x else c.translate(base) not in dites for x, c in zip(ls, w))]
                l = next(c.translate(base) for x, c in zip(ls, cand[0]) if not x)
                b(f, "jn_pj", l).click(); time.sleep(.06)
        assert re.search("endevinada|Era aquesta", f.locator(".pj-msg").inner_text())
        x = f.locator("#jn-xip").inner_text()
        f.wait_for_function("(x) => { const e = document.querySelector('#jn-xip'); return document.querySelector('.final') || (e && e.innerText !== x); }", arg=x, timeout=9000)
    return final(f)


def sopa(f, pg, n):
    N = D["SOPA_CFG"][n]["n"]; cel = [t.strip() for t in f.locator(".sp-cel").all_inner_texts()]
    ws = f.locator(".sp-paraula").all_inner_texts(); assert len(cel) == N * N and len(ws) == D["SOPA_CFG"][n]["k"]
    g = f.locator("#sp").bounding_box(); c = g["width"] / N
    pt = lambda r, x: (g["x"] + (x + .5) * c, g["y"] + (r + .5) * c)
    b(f, "jn_sp_pista").click(); time.sleep(.3); assert f.locator(".sp-cel.pista").count() == 1
    for i, w in enumerate(ws):
        lloc = [(r, x, dr, dx) for r in range(N) for x in range(N) for dr, dx in itertools.product((-1, 0, 1), repeat=2) if (dr or dx)
                and 0 <= r + dr * (len(w) - 1) < N and 0 <= x + dx * (len(w) - 1) < N and all(cel[(r + dr * k) * N + x + dx * k] == w[k] for k in range(len(w)))]
        assert len(lloc) == 1, (w, lloc)
        r, x, dr, dx = lloc[0]; A, B = pt(r, x), pt(r + dr * (len(w) - 1), x + dx * (len(w) - 1))
        if i % 2: pg.mouse.click(*A); time.sleep(.1); pg.mouse.click(*B)              # tocant la primera i l'última
        else:                                                                          # arrossegant, una mica tort
            pg.mouse.move(*A); pg.mouse.down(); pg.mouse.move((A[0] + B[0]) / 2 + 3, (A[1] + B[1]) / 2 + 3, steps=4); pg.mouse.move(B[0] + c * .2, B[1] - c * .2, steps=4); pg.mouse.up()
        time.sleep(.15); assert f.locator(".sp-paraula.trobada").count() == i + 1, (w, f.locator("#sp-msg").inner_text())
    return final(f)


def lectura(f, n):
    for k in range(9):
        w = f.locator("#lc-paraula").inner_text(); assert w in D["LECTURA_WORDS"][n]
        time.sleep(max(.8, .17 * len(w)) if k != 1 else .38); b(f, "jn_lc").click()
        if k == 1: assert "sense pressa" in f.locator("#lc-msg").inner_text()
    t = f.locator(".final h1"); t.wait_for(timeout=5000); assert "guanyat" in t.inner_text(), t.inner_text()
    return final(f)


def lletres(f, pg):
    for s in ("ABECEDARI", "NUMEROS"):
        b(f, "jn_ll_set", s).click(); time.sleep(.6)
        assert f.locator("#ll-tira button").count() == len(D[s])
        assert s != "ABECEDARI" or f.locator(".ll-peu").inner_text().startswith("A d'avió"), f.locator(".ll-peu").inner_text()
        g = f.locator("#ll").bounding_box(); pg.mouse.move(g["x"] + 5, g["y"] + 5); b(f, "jn_ll_gruix").click()
        for q in range(int(g["y"]) + 12, int(g["y"] + g["height"]) - 8, 20):            # pinta tot el full: la lletra queda resseguida
            pg.mouse.move(g["x"] + 6, q); pg.mouse.down(); pg.mouse.move(g["x"] + g["width"] - 6, q, steps=6); pg.mouse.up()
        assert "Molt bé" in f.locator("#ll-msg").inner_text(), s
        b(f, "jn_ll_net").click(); assert f.locator("#ll-msg").inner_text() == ""
        b(f, "jn_ll_mou", "-1").click(); time.sleep(.3); assert f.locator("#ll-tira [aria-pressed='true']").inner_text() == D[s][-1][0]
        b(f, "jn_ll_mou", "1").click(); time.sleep(.3); assert f.locator("#ll-tira [aria-pressed='true']").inner_text() == D[s][0][0]
        b(f, "jn_ll_gruix").click(); b(f, "jn_ll_gruix").click()
    f.evaluate("() => { window.__dit = []; }"); b(f, "jn_ll_veu").click(); assert f.evaluate("() => window.__dit") == [D["NUMEROS"][0][3]]


def colors(f, pg):
    assert b(f, "jn_cl_tria").count() == len(D["DIBUIXOS"]) + 1
    b(f, "jn_cl_tria", 3).click(); time.sleep(.6); cap(f, "Coloreja")
    assert f.evaluate("() => document.querySelector('.cl-full img').naturalWidth > 0")
    px = lambda: f.evaluate("() => [...document.getElementById('cl').getContext('2d').getImageData(320, 320, 1, 1).data].slice(0, 3)")
    g = f.locator("#cl").bounding_box(); cx, cy = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2
    ratlla = lambda: (pg.mouse.move(cx - 40, cy), pg.mouse.down(), pg.mouse.move(cx + 40, cy, steps=5), pg.mouse.up())
    b(f, "jn_cl_color", 6).click(); ratlla(); assert px() == [30, 144, 255], px()
    b(f, "jn_cl_color", 0).click(); ratlla(); assert px() == [238, 82, 83]
    b(f, "jn_cl_desfes").click(); assert px() == [30, 144, 255]
    b(f, "jn_cl_galeria").click(); time.sleep(.4); b(f, "jn_cl_tria", 3).click(); time.sleep(.5); assert px() == [30, 144, 255], "torna al dibuix i s'ha perdut"
    b(f, "jn_cl_fet").click(); b(f, "jn_cl_net").click(); assert px() == [255, 255, 255]


def golut(f, op):
    b(f, "jn_gl_op", op).click(); time.sleep(.5); val = (lambda ns: sum(ns)) if op == "suma" else (lambda ns: ns[0] * ns[1])
    for ronda in range(5):
        obj = int(f.locator(".gl-num").inner_text()); ps = [int(x) for x in f.locator(".gl-plat").all_inner_texts()]; k = f.locator(".gl-forat").count()
        bona = next(c for c in itertools.combinations(range(len(ps)), k) if val([ps[i] for i in c]) == obj)
        dolenta = next(c for c in itertools.combinations(range(len(ps)), k) if val([ps[i] for i in c]) != obj)
        x = f.locator("#jn-xip").inner_text()
        for tanda in ([dolenta, dolenta] if ronda == 0 else [dolenta, bona] if ronda == 1 else [bona]):
            f.wait_for_function("() => !document.querySelector('.gl-plat.triat')", timeout=6000)
            for i in tanda: b(f, "jn_gl", i).click(); time.sleep(.06)
            if tanda is dolenta: assert " fa " in f.locator(".gl-msg").inner_text()
        f.wait_for_function("(x) => { const e = document.querySelector('#jn-xip'); return document.querySelector('.final') || (e && e.innerText !== x); }", arg=x, timeout=9000)
    return final(f)


def robot(f):
    obre_bloc(f, "Robot").click(); time.sleep(1)
    ordres = lambda: [t for t in f.locator(".rb-ordre").all_inner_texts()]
    for d in ("dreta", "avall", "dreta"): b(f, "rb_dir", d).click(); time.sleep(.22)
    b(f, "rb_treu", 1).click(); time.sleep(.25); assert ordres() == ["→", "→"] and f.locator(".rb-forat").count() == 1
    b(f, "rb_dir", "amunt").click(); time.sleep(.25); assert ordres() == ["→", "↑", "→"], ordres()
    b(f, "rb_final").click(); time.sleep(.25); b(f, "rb_dir", "esquerra").click(); time.sleep(.25); assert ordres() == ["→", "↑", "→", "←"]
    b(f, "rb_esborra").click(); time.sleep(.25); assert ordres() == ["→", "↑", "→"]
    b(f, "joc_inici").first.click(); time.sleep(.8)


def repassa(f):
    def escriu(v):
        for d in str(v): b(f, "tecla", d).click(); time.sleep(.2)
        b(f, "tecla", "ok").click()
    def llegeix():
        x, o, y = re.search(r"(\d+)\s*([+−×])\s*(\d+)", f.locator(".operacio").inner_text()).groups(); x, y = int(x), int(y)
        return x + y if o == "+" else x - y if o == "−" else x * y
    f.evaluate("() => localStorage.removeItem('am_mates')")
    obre_bloc(f, "Mates").click(); f.locator(".operacio").wait_for(timeout=30000); time.sleep(.5)
    assert f.locator(".repassa").count() == 0
    r = llegeix(); op = f.locator(".operacio").inner_text().split("=")[0]
    for _ in range(2): escriu(r + 1); time.sleep(.5)
    time.sleep(2.2); assert "(1)" in f.locator(".repassa").inner_text()
    f.locator(".repassa").click(); time.sleep(.6)
    for k in range(2):                              # l'ha de fer bé dues vegades
        assert f.locator(".operacio").inner_text().split("=")[0] == op; escriu(r); time.sleep(1.8)
    assert "Tot repassat" in f.locator(".final h1").inner_text()
    b(f, "torna_mates").click(); f.locator(".operacio").wait_for(timeout=20000); time.sleep(.5); assert f.locator(".repassa").count() == 0
    b(f, "mates_inici").click(); time.sleep(.8)


with sync_playwright() as p:
    for mida in TRIA:
        motor, w, h = MIDES[mida]; nav = getattr(p, motor).launch(); pg = nav.new_context(viewport={"width": w, "height": h}, has_touch=w < 700).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); f = pg.wait_for_selector(IFR, timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); time.sleep(4)
        for joc in ("Memory", "Penjat", "Sopa", "Lectura", "Golut"):
            if joc in SALTA: continue
            obre_bloc(f, joc).click(); f.locator(".joc-compacte").wait_for(timeout=8000); time.sleep(.4); out = []
            for n in NIV:
                if f.locator(".nivells [aria-pressed='true']").inner_text() != n: b(f, "nivell", n).click(); time.sleep(.6)
                cap(f, f"{joc} {n}")
                if joc == "Memory": out.append(memory(f, n))
                elif joc == "Penjat": out.append(penjat(f, n))
                elif joc == "Sopa": out.append(sopa(f, pg, n))
                elif joc == "Lectura": out.append(lectura(f, n))
                else: out += [golut(f, "suma"), golut(f, "mult")]
            b(f, "nivell", "Fàcil").click(); time.sleep(.5); b(f, "joc_inici").first.click(); time.sleep(1); assert f.locator(".graella").count() == 1
            print(mida, joc, out, flush=True)
        obre_bloc(f, "Lletres").click(); time.sleep(1); cap(f, "Lletres"); lletres(f, pg); b(f, "joc_inici").first.click(); time.sleep(.8); print(mida, "Lletres OK", flush=True)
        obre_bloc(f, "Colors").click(); time.sleep(1); colors(f, pg); b(f, "joc_inici").first.click(); time.sleep(.8); print(mida, "Coloreja OK", flush=True)
        robot(f); repassa(f); print(mida, "Robot i Repassa OK", flush=True)
        # Inici just després d'encertar: no ha de tornar sol al joc
        obre_bloc(f, "Lectura").click(); time.sleep(1)
        for _ in range(9): time.sleep(.4); b(f, "jn_lc").click()
        b(f, "joc_inici").first.click(); time.sleep(2.2); assert f.locator(".graella").count() == 1, "torna sol al joc"
        print(mida, "errors JS:", errs); assert not errs; nav.close()
print("NAVEGADOR CLASSICS OK")
