"""CONTES d'anglès: pestanya Contes -> prestatgeria -> un conte sencer (pàgines amb veu, paraules que sonen, «Què vol dir?»),
el test de 3 opcions amb un error que torna a sortir, estrelles a la tapa i progrés que es queda en aquest dispositiu.
Després (ordinador) llegeix TOTS els contes de cap a cap i respon bé, per veure que cap pàgina ni pregunta peta.

    python3 tests/navegador_contes.py [url] [carpeta_captures]
"""
import sys
import time

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
CAP = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
IFR = "iframe[title='app.aventura']"
VEU = """
window.__dit = [];
window.SpeechSynthesisUtterance = function (t) { this.text = t; };
Object.defineProperty(window, 'speechSynthesis', { value: { speak: (u) => window.__dit.push(u.text), cancel: () => {}, getVoices: () => [] } });
"""


def obre(p, motor, mida, mobil=False):
    nav = getattr(p, motor).launch()
    ctx = nav.new_context(viewport={"width": mida[0], "height": mida[1]}, has_touch=mobil, is_mobile=mobil and motor == "chromium")
    ctx.add_init_script(VEU)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    el = pg.wait_for_selector(IFR, timeout=120000)
    time.sleep(5)
    return nav, pg, el.content_frame(), errs


def dit(f):
    return f.evaluate("() => window.__dit.slice()")


def bona(f, ci):
    """La resposta bona de la pregunta que hi ha a la pantalla."""
    q = f.locator(".pregunta-en").inner_text()
    return f.evaluate("([ci, q]) => window.CONTES[ci].q.find(x => x[0] === q)[2]", [ci, q])


def respon(f, ci, malament=False):
    b = bona(f, ci)
    ops = f.locator(".op-ang")
    textos = [ops.nth(i).inner_text().strip() for i in range(ops.count())]
    assert ops.count() == 3 and b in textos, (b, textos)
    i = next(k for k, t in enumerate(textos) if (t != b) == malament)
    ops.nth(i).click()
    time.sleep(0.4)
    return b


def llegeix(f, ci, falla_un=False, cap=None):
    """Llegeix el conte obert de cap a cap. Torna quantes pàgines i preguntes ha vist."""
    C = f.evaluate("(ci) => window.CONTES[ci]", ci)
    pags = 0
    for k, p in enumerate(C["p"]):
        f.locator(".pagina-conte").wait_for(timeout=5000)
        text = f.locator(".text-conte").inner_text()
        assert text.replace("\n", " ").split() == p[1].split(), (text, p[1])
        assert f.locator(".figura").count() == len(p[0].split()), p[0]
        assert f.locator(".pagina-n").inner_text() == f"{k + 1} / {len(C['p'])}"
        veu = p[1].replace("“", "").replace("”", "").replace("…", ".")
        assert veu in dit(f)[-3:], (dit(f)[-3:], veu)                    # cada pàgina es llegeix en veu alta
        if cap and k == 0:
            f.page.screenshot(path=cap.replace(".png", "_pagina.png"))
        pags += 1
        f.locator("button[data-fa='ang_continua']").click(); time.sleep(0.35)
    # targeta del test
    assert "Quiz time!" in f.locator(".targeta-nova").inner_text()
    f.locator("button[data-fa='ang_continua']").click(); time.sleep(0.35)
    vistes, fallat = 0, False
    while vistes < 8:
        if f.locator(".final").count():
            return pags, vistes
        f.locator(".pregunta-en").wait_for(timeout=5000)
        if cap and vistes == 0:
            f.page.screenshot(path=cap.replace(".png", "_pregunta.png"))
        assert dit(f)[-1] == f.locator(".pregunta-en").inner_text()      # llegeix la pregunta en veu alta
        vistes += 1
        if falla_un and not fallat:
            b = respon(f, ci, malament=True); fallat = True
            assert "La resposta és" in f.locator(".full").inner_text() and b in f.locator(".full").inner_text()
            f.locator(".full button[data-fa='ang_continua']").click(); time.sleep(0.35)
        else:
            respon(f, ci)
            time.sleep(1.3)
    raise AssertionError("el test no s'acaba")


with sync_playwright() as p:
    # 1) mòbil (WebKit = Safari de l'iPhone): un conte sencer, amb un error
    nav, pg, f, errs = obre(p, "webkit", (390, 844), mobil=True)
    f.locator("button[data-arg='Angles']").click(); f.locator(".cami").wait_for(timeout=15000); time.sleep(0.6)
    assert f.locator(".pestanya[aria-selected='true']").inner_text().endswith("Lliçons")
    f.locator("button[data-fa='ang_contes']").click(); f.locator(".prestatge").wait_for(timeout=5000); time.sleep(0.5)
    n = f.locator(".tapa").count()
    total = f.evaluate("() => window.CONTES.length")
    assert n == total >= 30, (n, total)
    pg.screenshot(path=f"{CAP}/contes_prestatge.png")
    f.locator("button[data-fa='ang_conte'][data-arg='1']").click(); time.sleep(0.6)       # Lulu's Kite
    # una paraula sona sola i «Què vol dir?» ensenya el català
    f.locator(".mot").first.click(); time.sleep(0.2)
    assert dit(f)[-1] == "Lulu", dit(f)[-3:]
    assert f.locator("#trad").is_hidden()
    f.locator("#tradueix").click(); time.sleep(0.2)
    assert f.locator("#trad").is_visible() and "Lulu" in f.locator("#trad").inner_text()
    barra0 = f.locator(".progres i").get_attribute("style")
    pags, preg = llegeix(f, 1, falla_un=True, cap=f"{CAP}/contes_mob.png")
    print("mòbil lulu:", pags, "pàgines,", preg, "preguntes |", f.locator(".final").inner_text().replace("\n", " | "))
    assert pags == 6 and preg == 4                                    # 3 + la que ha fallat, que torna a sortir
    assert "★★☆" in f.locator(".estrelles-grans").inner_text()
    pg.screenshot(path=f"{CAP}/contes_fi.png")
    f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.6)
    assert "★★☆" in f.locator("button[data-fa='ang_conte'][data-arg='1']").inner_text()
    # sortir a mig conte (✕) torna a la prestatgeria
    f.locator("button[data-fa='ang_conte'][data-arg='0']").click(); time.sleep(0.5)
    f.locator("button[data-fa='ang_continua']").click(); time.sleep(0.3)
    assert "width:0%" not in (f.locator(".progres i").get_attribute("style") or "").replace(" ", "")   # les pàgines fan avançar la barra
    f.locator("button[data-fa='ang_surt']").click(); time.sleep(0.5)
    assert f.locator(".prestatge").count() == 1
    # tornar a entrar: les estrelles del conte es queden en aquest dispositiu i compten a la ratxa
    pg.goto(URL); el = pg.wait_for_selector(IFR, timeout=120000); time.sleep(5); f = el.content_frame()
    f.locator("button[data-arg='Angles']").click(); f.locator(".cami").wait_for(timeout=15000); time.sleep(0.5)
    xips = f.locator(".barra .xip").all_inner_texts()
    assert xips == ["🔥 1", "⭐ 2"], xips
    f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.5)
    assert f.locator(".tapa.fet").count() == 1
    assert f.locator("input, textarea").count() == 0
    print("mòbil errors JS:", errs)
    assert not errs
    nav.close()

    # 2) ordinador (Chromium): tots els contes de cap a cap
    nav, pg, f, errs = obre(p, "chromium", (1280, 900))
    f.locator("button[data-arg='Angles']").click(); f.locator(".cami").wait_for(timeout=15000); time.sleep(0.5)
    f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.5)
    for ci in range(total):
        f.locator(f"button[data-fa='ang_conte'][data-arg='{ci}']").click(); time.sleep(0.4)
        pags, preg = llegeix(f, ci, cap=f"{CAP}/contes_pc.png" if ci == 0 else None)
        assert "★★★" in f.locator(".estrelles-grans").inner_text(), ci
        f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.4)
    assert f.locator(".tapa.fet").count() == total
    print("ordinador: llegits", total, "contes | errors JS:", errs)
    assert not errs
    nav.close()
print("NAVEGADOR CONTES OK")
