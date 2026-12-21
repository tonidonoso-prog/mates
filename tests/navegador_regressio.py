"""REGRESSIÓ (21 des 2026, verificador abans d'enviar-ho a les famílies): Inici just després d'acabar una recta, canviar de nivell
mentre el robot corre o en acabar un sudoku, i doble toc a «Continua». Llegeix només la pantalla.

    python3 tests/navegador_regressio.py [url]
"""
import re, sys, time
from pathlib import Path
T = str(Path(__file__).resolve().parent)
sys.path.insert(0, T)
from playwright.sync_api import sync_playwright
from portes import obre_bloc
import silenci  # noqa
src = open(T + "/navegador_logica.py").read().split("with sync_playwright()")[0]
g = {"__name__": "x"}; sys.argv = sys.argv[:1] + sys.argv[1:2]; exec(src, g)
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
IFR = "iframe[title='app.aventura']"
ok = True
def mal(msg):
    global ok; ok = False; print("FALLA:", msg)
def robot_idx(f):
    return [i for i, t in enumerate(f.locator(".rb-cel").all_inner_texts()) if "🤖" in t]
with sync_playwright() as p:
    nav = p.webkit.launch(); pg = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); f = pg.wait_for_selector(IFR, timeout=120000).content_frame(); time.sleep(5)
    # 1. Recta: acaba (dues errades per casella) i toca Inici de seguida
    obre_bloc(f, "Recta").click(); time.sleep(1.5)
    for _ in range(30):
        av = f.locator("#avis").inner_text()
        if "Molt bé" in av or "segur" in av: break
        f.locator("button[data-fa='tecla'][data-arg='9']").click(); time.sleep(0.3)
        f.locator("button[data-fa='tecla'][data-arg='ok']").click(); time.sleep(0.5)
    print("   recta avís:", f.locator("#avis").inner_text())
    f.locator("button[data-fa='recta_inici']").click(); time.sleep(3.5)
    if f.locator(".graella").count() != 1 or f.locator(".recta-svg").count(): mal("Recta torna després d'Inici")
    else: print("1 recta + Inici: OK")
    # 2. Robot: canvia de nivell mentre corre
    obre_bloc(f, "Robot").click(); time.sleep(1.2)
    for d in ["dreta", "avall", "dreta", "avall", "dreta", "avall"]:
        f.locator(f"button[data-fa='rb_dir'][data-arg='{d}']").click(); time.sleep(0.25)
    f.locator("button[data-fa='rb_corre']").click(); time.sleep(0.8)
    f.locator("button[data-fa='nivell'][data-arg='Normal']").click(); time.sleep(0.6)
    abans = robot_idx(f); cons0 = f.locator(".rb-consigna").inner_text()
    time.sleep(5)
    despres = robot_idx(f); cons = f.locator(".rb-consigna").inner_text()
    if abans != despres or cons != cons0: mal(f"Robot: {abans}->{despres} | {cons0!r} -> {cons!r}")
    else: print("2 robot canvi de nivell corrent: OK")
    f.locator("button[data-fa='nivell'][data-arg='Fàcil']").click(); time.sleep(0.8)
    f.locator("button[data-fa='joc_inici']").first.click(); time.sleep(1.2)
    # 3. Sudoku: acaba el 1r tauler i canvia de nivell dins d'1,6 s -> ha de dir 1 / 3 i seguir-ho dient
    obre_bloc(f, "Sudoku").click(); time.sleep(1.5)
    n, dib, gr = g["llegeix_sudoku"](f); sol = g["resol"](gr[:], n)
    for i in [i for i, v in enumerate(gr) if v < 0]:
        f.locator(f"button[data-fa='sd_cel'][data-arg='{i}']").click(); time.sleep(0.15)
        f.locator(f"button[data-fa='sd_dib'][data-arg='{sol[i]}']").click(); time.sleep(0.2)
    time.sleep(0.3)
    f.locator("button[data-fa='nivell'][data-arg='Normal']").click(); time.sleep(3.2)
    x = f.locator(".barra .xip").first.inner_text()
    if not x.strip().startswith("1 /"): mal("Sudoku salta ronda: " + x)
    else: print("3 sudoku canvi de nivell en acabar: OK", x)
    f.locator("button[data-fa='nivell'][data-arg='Fàcil']").click(); time.sleep(0.8)
    f.locator("button[data-fa='joc_inici']").first.click(); time.sleep(1.2)
    # 4. Doble toc a Continua en un conte d'anglès
    obre_bloc(f, "Angles").click(); time.sleep(1.2)
    f.locator("button[data-fa='ang_contes']").first.click(); time.sleep(1)
    f.locator("button[data-fa='ang_conte']").first.click(); time.sleep(1.5)
    p0 = f.locator(".pagina-n").inner_text()
    f.locator("button[data-fa='ang_continua']").dblclick(); time.sleep(1.2)
    p1 = f.locator(".pagina-n").inner_text() if f.locator(".pagina-n").count() else "(no pàgina)"
    if p0.split("/")[0].strip() != "1" or p1.split("/")[0].strip() != "2": mal(f"doble toc: {p0} -> {p1}")
    else: print("4 doble toc a Continua: OK", p0, "->", p1)
    nav.close()

    # ---- repàs del 21 des 2026 (nit): Mates, teclat físic, nivell ja triat i micròfon
    nav = p.chromium.launch(); pg = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("""window.__obertes = 0; window.__aturades = 0;
        if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = () => new Promise((ok) => setTimeout(() => { window.__obertes++;
            ok({ getTracks: () => [{ stop: () => { window.__aturades++; } }] }); }, 1200));""")
    pg.goto(URL); f = pg.wait_for_selector(IFR, timeout=120000).content_frame(); f.locator(".gominola").first.wait_for(timeout=60000); time.sleep(4)
    def resultat():
        f.locator(".operacio").wait_for(timeout=30000); time.sleep(0.4)
        x, o, y = re.search(r"(\d+)\s*([+−×])\s*(\d+)", f.locator(".operacio").inner_text()).groups()
        return {"+": int(x) + int(y), "−": int(x) - int(y), "×": int(x) * int(y)}[o]
    obre_bloc(f, "Mates").click()
    for d in str(resultat()): f.locator(f"button[data-fa='tecla'][data-arg='{d}']").click(); time.sleep(0.25)
    f.locator("button[data-fa='tecla'][data-arg='ok']").click(); time.sleep(0.4)
    f.locator("button[data-fa='mates_inici']").click(); time.sleep(3)
    if f.locator(".graella").count() != 1: mal("Mates torna després d'Inici")
    else: print("5 mates + Inici: OK")
    obre_bloc(f, "Mates").click(); dolenta = int(str(resultat())[0]) % 9 + 1
    f.locator(f"button[data-fa='tecla'][data-arg='{dolenta}']").click(); time.sleep(0.4); pg.keyboard.press("Enter"); time.sleep(0.6)
    if f.locator("#escrit").inner_text().strip() != "?": mal("Enter torna a escriure la xifra")
    else: print("6 Enter del teclat: OK")
    f.locator("button[data-fa='mates_inici']").click(); time.sleep(1.5)
    obre_bloc(f, "Robot").click(); time.sleep(1.2)
    f.locator("button[data-fa='rb_dir']").first.click(); time.sleep(0.4)
    f.locator(".nivells button[aria-pressed='true']").click(); time.sleep(0.6)
    if f.locator(".rb-ordre").count() != 1: mal("tocar el nivell ja triat esborra la partida")
    else: print("7 nivell ja triat: OK")
    f.locator("button[data-fa='joc_inici']").first.click(); time.sleep(1.2)
    obre_bloc(f, "Angles").click(); time.sleep(1.2)
    f.locator(".tria-angles button[data-fa='ang_jocs']").click(); time.sleep(0.8)
    f.locator("button[data-fa='ang_joc'][data-arg='say']").click(); time.sleep(0.8)
    f.locator("button[data-fa='ang_grava']").click(); time.sleep(0.3)
    f.locator("button.tanca[data-fa='ang_jocs']").click(); time.sleep(2)      # surt mentre el mòbil demana permís
    mic = f.evaluate("() => [window.__obertes, window.__aturades]")
    if mic != [1, 1] or f.locator(".joc-tapa").count() != 8: mal(f"el micròfon es queda obert en sortir: {mic}")
    else: print("8 micròfon apagat en sortir: OK")
    print("errors JS:", errs); nav.close()
print("REGRESSIO OK" if ok and not errs else "REGRESSIO FALLA")
