"""ROBOT PROGRAMADOR i SUDOKU (21 des 2026). Llegeix el tauler de la pantalla, el resol (camí mínim per al robot, i
backtracking per al sudoku) i juga com un nen: primer s'equivoca un cop (el robot xoca / un dibuix que no hi va) i després
ho fa bé. Tots els nivells; mòbil (WebKit), pantalla petita i ordinador; sense errors JS.

    python3 tests/navegador_logica.py [url] [carpeta_captures]
"""
import sys
import time
from collections import deque

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401  (proves sempre en silenci: no han de sonar pels altaveus)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
CAP = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
IFR = "iframe[title='app.aventura']"
DIRS = {"amunt": (0, -1), "avall": (0, 1), "esquerra": (-1, 0), "dreta": (1, 0)}


def obre(p, motor, mida, mobil=False):
    nav = getattr(p, motor).launch()
    ctx = nav.new_context(viewport={"width": mida[0], "height": mida[1]}, has_touch=mobil)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    el = pg.wait_for_selector(IFR, timeout=120000)
    time.sleep(5)
    return nav, pg, el.content_frame(), errs


def nivell(f, n):
    f.locator(f"button[data-fa='nivell'][data-arg='{n}']").click(); time.sleep(0.6)


# ---------------------------------------------------------------- robot
def llegeix_robot(f):
    cel = f.locator(".rb-cel").all_inner_texts()
    n = int(round(len(cel) ** 0.5))
    pos = {t.strip(): (i % n, i // n) for i, t in enumerate(cel) if t.strip() in ("🤖", "⭐", "🍎")}
    obst = {(i % n, i // n) for i, t in enumerate(cel) if t.strip() in ("🌳", "🌲", "🌵")}
    return n, pos, obst


def cami(n, obst, a, b):
    prev, cua = {a: None}, deque([a])
    while cua:
        p = cua.popleft()
        if p == b:
            break
        for d, (dx, dy) in DIRS.items():
            q = (p[0] + dx, p[1] + dy)
            if 0 <= q[0] < n and 0 <= q[1] < n and q not in obst and q not in prev:
                prev[q] = (p, d); cua.append(q)
    out, p = [], b
    while prev[p]:
        p, d = prev[p]; out.append(d)
    return out[::-1]


def espera_robot(f):
    f.wait_for_function("""() => { const t = [...document.querySelectorAll('.rb-cel')].map(c => c.textContent.trim());
        return t.includes('🤖') && t.includes('⭐') && !document.querySelector('.rb-fletxa[data-fa="rb_dir"]:disabled'); }""", timeout=15000)


def resol_robot(f):
    espera_robot(f)
    n, pos, obst = llegeix_robot(f)
    r, e = pos["🤖"], pos["⭐"]
    if "🍎" in pos:
        return cami(n, obst, r, pos["🍎"]) + cami(n, obst, pos["🍎"], e)
    return cami(n, obst, r, e)


def programa(f, ordres):
    for d in ordres:
        f.locator(f"button[data-fa='rb_dir'][data-arg='{d}']").click(); time.sleep(0.25)
    f.locator("button[data-fa='rb_corre']").click()


def juga_robot(f, pg, tag, equivoca=True, taulers=5):
    for k in range(taulers):
        f.locator(".rb-cel").first.wait_for(timeout=10000); time.sleep(0.3)
        prog = resol_robot(f)
        assert prog, "tauler sense solució"
        if equivoca and k == 0:
            # xoca: surt pel costat del tauler des de la casella del robot
            espera_robot(f); n, pos, obst = llegeix_robot(f)
            x, y = pos["🤖"]
            fora = "esquerra" if x == 0 else "amunt" if y == 0 else "dreta" if x == n - 1 else "avall" if y == n - 1 else None
            if fora is None:
                fora = next(d for d, (dx, dy) in DIRS.items() if (x + dx, y + dy) in obst) if any((x + dx, y + dy) in obst for dx, dy in DIRS.values()) else None
            if fora:
                programa(f, [fora]); time.sleep(1.0)
                assert f.locator(".rb-ordre.mal").count() == 1, "la fletxa que xoca no surt en vermell"
                assert "Ups!" in f.locator(".rb-consigna").inner_text()
                pg.screenshot(path=f"{CAP}/robot_xoc_{tag}.png")
                time.sleep(1.6)
                f.locator("button[data-fa='rb_esborra']").click(); time.sleep(0.6)
        assert f.locator(".rb-ordre").count() == 0
        programa(f, prog)
        time.sleep(0.5 + 0.5 * len(prog))
        if k == 0:
            pg.screenshot(path=f"{CAP}/robot_be_{tag}.png")
        time.sleep(1.8)
    f.locator(".final").wait_for(timeout=10000)
    return f.locator(".final").inner_text().replace("\n", " | ")


# ---------------------------------------------------------------- sudoku
def llegeix_sudoku(f):
    cel = f.locator(".sd-cel").all_inner_texts()
    n = int(round(len(cel) ** 0.5))
    dib = f.locator(".sd-dib").all_inner_texts()
    g = [dib.index(t.strip()) if t.strip() else -1 for t in cel]
    return n, dib, g


def resol(g, n):
    bh, bw = (2, 3) if n == 6 else (2, 2)
    i = g.index(-1) if -1 in g else -1
    if i < 0:
        return g
    r, c = divmod(i, n)
    for v in range(n):
        if any(g[r * n + j] == v or g[j * n + c] == v for j in range(n)):
            continue
        br, bc = r - r % bh, c - c % bw
        if any(g[y * n + x] == v for y in range(br, br + bh) for x in range(bc, bc + bw)):
            continue
        g[i] = v
        if resol(g, n):
            return g
        g[i] = -1
    return None


def juga_sudoku(f, pg, tag, equivoca=True, rondes=3):
    for k in range(rondes):
        # espera el sudoku que toca (el joc passa al següent 1,6 s després d'acabar-ne un): si no, la prova llegia
        # l'acabat, no jugava res i perdia el compte de rondes (va fallar 3 de 5 cops en viu)
        try:
            f.wait_for_function(f"""() => {{ const x = document.querySelector('.barra .xip');
                return x && x.innerText.trim().startsWith('{k + 1} /') && document.querySelector('.sd-cel.buida'); }}""", timeout=15000)
        except Exception:
            pg.screenshot(path=f"{CAP}/sudoku_espera_{tag}_{k}.png")
            estat = f.evaluate("""() => ({ xip: (document.querySelector('.barra .xip') || {}).innerText, consigna: (document.querySelector('.sd-consigna') || {}).innerText,
                buides: document.querySelectorAll('.sd-cel.buida').length, cel: document.querySelectorAll('.sd-cel').length, final: !!document.querySelector('.final') })""")
            raise AssertionError(f"no arriba el sudoku {k + 1} ({tag}): {estat}")
        time.sleep(0.3)
        n, dib, g = llegeix_sudoku(f)
        sol = resol(g[:], n)
        assert sol, "sudoku sense solució"
        buides = [i for i, v in enumerate(g) if v < 0]
        for j, i in enumerate(buides):
            f.locator(f"button[data-fa='sd_cel'][data-arg='{i}']").click(); time.sleep(0.1)
            if equivoca and k == 0 and j == 0:
                mal = (sol[i] + 1) % n
                f.locator(f"button[data-fa='sd_dib'][data-arg='{mal}']").click(); time.sleep(0.3)
                msg = f.locator(".sd-consigna").inner_text()
                assert "Ja hi ha" in msg or "va en una altra casella" in msg, msg
                assert f.locator(".sd-cel.zona").count() >= n, "no s'il·lumina la fila/columna/quadre"
                pg.screenshot(path=f"{CAP}/sudoku_mal_{tag}.png")
                f.locator(f"button[data-fa='sd_cel'][data-arg='{i}']").click(); time.sleep(0.1)
            f.locator(f"button[data-fa='sd_dib'][data-arg='{sol[i]}']").click(); time.sleep(0.12)
        time.sleep(2.0)
    try:
        f.locator(".final").wait_for(timeout=10000)
    except Exception:
        pg.screenshot(path=f"{CAP}/sudoku_encallat_{tag}.png")
        estat = f.evaluate("""() => ({ xip: (document.querySelector('.barra .xip') || {}).innerText, consigna: (document.querySelector('.sd-consigna') || {}).innerText,
            buides: document.querySelectorAll('.sd-cel.buida').length, capa: (document.getElementById('capa') || {}).hidden })""")
        raise AssertionError(f"el sudoku no s'acaba ({tag}): {estat}")
    return f.locator(".final").inner_text().replace("\n", " | ")


with sync_playwright() as p:
    # 1) mòbil: els tres nivells de cada joc
    nav, pg, f, errs = obre(p, "webkit", (390, 844), mobil=True)
    noms = f.locator(".gominola .nom").all_inner_texts()
    assert "ROBOT PROGRAMADOR" in noms and "SUDOKU" in noms, noms
    obre_bloc(f, "Robot").click(); f.locator(".rb-tauler").wait_for(timeout=10000); time.sleep(0.4)
    assert f.locator(".nivells button").count() == 3                       # el nivell es tria dins del joc
    assert f.evaluate("document.documentElement.scrollWidth") <= 390
    for niv, mida in (("Fàcil", 5), ("Normal", 6), ("Difícil", 7)):
        nivell(f, niv)
        assert f.locator(".rb-cel").count() == mida * mida, (niv, f.locator(".rb-cel").count())
        assert (f.locator(".rb-cel", has_text="🍎").count() == 1) == (niv == "Difícil")
        print("mòbil robot", niv, ":", juga_robot(f, pg, f"mob_{niv}", equivoca=(niv == "Fàcil"), taulers=5 if niv == "Fàcil" else 2) if niv == "Fàcil" else "")
        if niv != "Fàcil":
            # dos taulers i sortir: el joc s'ha de poder deixar a mitges
            for _ in range(2):
                prog = resol_robot(f); programa(f, prog); time.sleep(0.5 + 0.5 * len(prog) + 1.8)
            print("mòbil robot", niv, ": 2 taulers ok, ronda", f.locator(".barra .xip").inner_text())
        if f.locator(".final").count():
            f.locator(".final button[data-fa='rb_nou']").click(); f.locator(".rb-tauler").wait_for(timeout=5000)
    f.locator("button[data-fa='joc_inici']").first.click(); f.locator(".graella").wait_for(timeout=5000)

    obre_bloc(f, "Sudoku").click(); f.locator(".sd-tauler").wait_for(timeout=10000); time.sleep(0.4)
    for niv, mida in (("Fàcil", 4), ("Normal", 4), ("Difícil", 6)):
        nivell(f, niv)
        assert f.locator(".sd-cel").count() == mida * mida
        fixes = f.locator(".sd-cel.fixa").count()
        print("mòbil sudoku", niv, ": pistes", fixes, "|", juga_sudoku(f, pg, f"mob_{niv}", equivoca=True, rondes=3 if niv == "Fàcil" else 1) if niv == "Fàcil" else "")
        if niv != "Fàcil":
            print("   ", juga_sudoku(f, pg, f"mob_{niv}", equivoca=True, rondes=3)[:60])
        f.locator(".final button[data-fa='sd_nou']").click(); f.locator(".sd-tauler").wait_for(timeout=5000)
    pg.screenshot(path=f"{CAP}/sudoku_6x6.png")
    f.locator("button[data-fa='joc_inici']").first.click(); f.locator(".graella").wait_for(timeout=5000)
    assert f.locator("input, textarea").count() == 0
    print("mòbil errors JS:", errs); assert not errs
    nav.close()

    # 2) pantalla petita (iPhone SE amb la barra de Safari): res fora de pantalla
    nav, pg, f, errs = obre(p, "webkit", (320, 520), mobil=True)
    for bloc, sel in (("Robot", ".rb-tauler"), ("Sudoku", ".sd-tauler")):
        obre_bloc(f, bloc).click(); f.locator(sel).wait_for(timeout=10000); time.sleep(0.4)
        if bloc == "Robot":
            nivell(f, "Difícil")
        else:
            nivell(f, "Difícil")
        assert f.evaluate("document.documentElement.scrollWidth") <= 320, bloc
        pg.screenshot(path=f"{CAP}/{bloc.lower()}_320.png", full_page=True)
        f.locator("button[data-fa='joc_inici']").first.click(); f.locator(".graella").wait_for(timeout=5000)
    print("petit errors JS:", errs); assert not errs
    nav.close()

    # 3) ordinador
    nav, pg, f, errs = obre(p, "chromium", (1280, 860))
    obre_bloc(f, "Robot").click(); f.locator(".rb-tauler").wait_for(timeout=10000); nivell(f, "Normal")
    print("pc robot:", juga_robot(f, pg, "pc", equivoca=True))
    pg.screenshot(path=f"{CAP}/robot_final_pc.png")
    f.locator("button[data-fa='joc_inici']").last.click(); f.locator(".graella").wait_for(timeout=5000)
    obre_bloc(f, "Sudoku").click(); f.locator(".sd-tauler").wait_for(timeout=10000); nivell(f, "Normal")
    print("pc sudoku:", juga_sudoku(f, pg, "pc"))
    print("pc errors JS:", errs); assert not errs
    nav.close()
print("NAVEGADOR LOGICA OK")
