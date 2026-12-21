"""CONTES d'anglès: pestanya Contes -> prestatgeria -> un conte sencer (pàgines amb veu, paraules que sonen, «Què vol dir?»),
preguntes enmig del conte (cada 3 pàgines) i «Toca la imatge», amb un error que torna a sortir, veu gravada i karaoke, estrelles a la tapa i progrés que es queda en aquest dispositiu.
Després (ordinador) llegeix TOTS els contes de cap a cap i respon bé, per veure que cap pàgina ni pregunta peta.

    python3 tests/navegador_contes.py [url] [carpeta_captures]
"""
import sys
import time

from playwright.sync_api import sync_playwright

import silenci  # noqa: F401  (proves sempre en silenci: no han de sonar pels altaveus)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
CAP = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
IFR = "iframe[title='app.aventura']"
VEU = """
window.__dit = [];
// en silenci: les proves no han de sonar pels altaveus del Mac (el Toni, 21 des 2026: «no paro de escuchar a la app»)
const __play = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { this.muted = true; return __play.call(this); };
window.SpeechSynthesisUtterance = function (t) { this.text = t; };
Object.defineProperty(window, 'speechSynthesis', { value: { speak: (u) => {}, cancel: () => {}, getVoices: () => [] } });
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
    q = f.locator(".pregunta-en").inner_text().replace("\n", " ")
    if f.locator(".escena-op").count():                                   # «Toca la imatge»: l'escena de la pàgina d'aquesta frase
        return f.evaluate("([ci, q]) => { const c = window.CONTES[ci]; return c.p[c.v[0] - 1][0].split(' ').join(''); }", [ci, q])
    return f.evaluate("([ci, q]) => window.CONTES[ci].q.find(x => x[0] === q)[2]", [ci, q])


def respon(f, ci, malament=False):
    b = bona(f, ci)
    ops = f.locator(".op-ang")
    textos = [ops.nth(i).inner_text().replace("\n", "").replace(" ", "").strip() if f.locator(".escena-op").count() else ops.nth(i).inner_text().strip() for i in range(ops.count())]
    assert ops.count() == 3 and b in textos, (b, textos)
    i = next(k for k, t in enumerate(textos) if (t != b) == malament)
    ops.nth(i).click()
    time.sleep(0.4)
    return b


def llegeix(f, ci, falla_un=False, cap=None):
    """Llegeix el conte obert de cap a cap. Torna l'ordre de pantalles: P = pàgina, Q = pregunta, I = toca la imatge."""
    C = f.evaluate("(ci) => window.CONTES[ci]", ci)
    ordre, k, fallat = "", 0, False
    for _ in range(30):
        time.sleep(0.35)
        if f.locator(".final").count():
            return ordre
        if f.locator(".pagina-conte").count():
            p = C["p"][k]
            text = f.locator(".text-conte").inner_text().replace("\n", " ")
            assert text.split() == p[1].split(), (text, p[1])
            assert f.locator(".figura").count() == len(p[0].split()), p[0]
            assert f.locator(".pagina-n").inner_text() == f"{k + 1} / {len(C['p'])}"
            veu = p[1].replace("“", "").replace("”", "").replace("…", ".")
            assert veu in dit(f)[-3:], (dit(f)[-3:], veu)                  # cada pàgina es llegeix en veu alta
            if k == 1:                                                     # (a la 1a pàgina la prova ja ha tocat una paraula sola)
                time.sleep(0.25)
                assert f.locator(".text-conte .mot.diu").count() == 1, "karaoke"   # una paraula il·luminada mentre sona
            if cap and k == 0:
                f.page.screenshot(path=cap.replace(".png", "_pagina.png"))
            ordre += "P"; k += 1
            f.locator("button.boto.continua[data-fa='ang_continua']").click()
            continue
        f.locator(".pregunta-en").wait_for(timeout=5000)
        imatge = f.locator(".escena-op").count() > 0
        ordre += "I" if imatge else "Q"
        assert dit(f)[-1].replace("“", "").replace("”", "") == f.locator(".pregunta-en").inner_text().replace("\n", " ").replace("“", "").replace("”", "")
        if cap and imatge:
            f.page.screenshot(path=cap.replace(".png", "_imatge.png"))
        if cap and not imatge and ordre.count("Q") == 1:
            f.page.screenshot(path=cap.replace(".png", "_pregunta.png"))
        if falla_un and not fallat:
            b = respon(f, ci, malament=True); fallat = True
            ple = f.locator(".full").inner_text()
            assert ("La resposta és" in ple and b in ple) or "Mira la imatge" in ple, ple
            f.locator(".full button[data-fa='ang_continua']").click()
        else:
            respon(f, ci)
            time.sleep(1.3)
    raise AssertionError("el conte no s'acaba")


with sync_playwright() as p:
    # 1) mòbil (WebKit = Safari de l'iPhone): un conte sencer, amb un error
    nav, pg, f, errs = obre(p, "webkit", (390, 844), mobil=True)
    # en entrar a Anglès, primer una tria (el Toni, 21 des): Contes / Paraules / Jocs, cadascun explicat, i encara sense pestanyes
    f.locator("button[data-arg='Angles']").click(); f.locator(".tria-angles").wait_for(timeout=15000); time.sleep(0.4)
    tries = f.locator(".tria-angles .tria").all_inner_texts()
    assert len(tries) == 3 and "Contes" in tries[0] and "Paraules" in tries[1] and "Jocs" in tries[2], tries
    assert all(len(t.split("\n")) >= 2 for t in tries), tries                       # cada opció diu què és
    assert f.locator(".pestanyes").count() == 0
    assert f.evaluate("document.documentElement.scrollWidth") <= 390
    f.locator(".tria-angles button[data-fa='ang_jocs']").click(); f.locator(".joc-tapa").first.wait_for(timeout=15000)
    assert f.locator(".pestanya[aria-selected='true']").inner_text().endswith("Jocs")    # després de triar, sí que hi ha el menú
    f.locator("button[data-fa='ang_tria']").click(); f.locator(".tria-angles").wait_for(timeout=15000)   # i es pot tornar a la tria
    f.locator(".tria-angles button[data-fa='ang_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=15000); time.sleep(0.6)
    pest = f.locator(".pestanya").all_inner_texts()
    assert pest[0].endswith("Contes") and pest[1].endswith("Paraules"), pest          # Contes primer i obert per defecte
    assert f.locator(".pestanya[aria-selected='true']").inner_text().endswith("Contes")
    # totes les frases, preguntes i paraules dels contes tenen la veu gravada, i els MP3 hi són
    falten = f.evaluate("""() => { const k = (t) => t.replace(/[“”«»"]/g, '').replace(/…/g, '.').replace(/\\s+/g, ' ').trim().toLowerCase();
        const f = []; window.CONTES.forEach(c => { c.p.forEach(p => { if (!window.VEU[k(p[1])]) f.push(p[1]); }); c.q.forEach(q => { if (!window.VEU[k(q[0])]) f.push(q[0]); }); });
        window.ANGLES.forEach(u => u.w.forEach(w => { if (!window.VEU[k(w[0])]) f.push(w[0]); })); return f; }""")
    assert not falten, falten[:5]
    mida = f.evaluate("async () => { const r = await fetch('veu/' + window.VEU['thank you'] + '.mp3'); return [r.status, (await r.arrayBuffer()).byteLength]; }")
    assert mida[0] == 200 and mida[1] > 3000, mida
    assert f.locator(".seccio-contes").count() == 2                     # Nivell 1 i Nivell 2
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
    ordre = llegeix(f, 1, falla_un=True, cap=f"{CAP}/contes_mob.png")
    print("mòbil lulu:", ordre, "|", f.locator(".final").inner_text().replace("\n", " | "))
    assert ordre == "PPPQPPPQQIQ", ordre                              # pregunta enmig, la fallada torna a sortir al final
    assert "★★☆" in f.locator(".estrelles-grans").inner_text()
    pg.screenshot(path=f"{CAP}/contes_fi.png")
    f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.6)
    assert "★★☆" in f.locator("button[data-fa='ang_conte'][data-arg='1']").inner_text()
    # sortir a mig conte (✕) torna a la prestatgeria
    f.locator("button[data-fa='ang_conte'][data-arg='0']").click(); time.sleep(0.5)
    f.locator("button[data-fa='ang_continua']").click(); time.sleep(0.3)
    assert "width:0%" not in (f.locator(".progres i").get_attribute("style") or "").replace(" ", "")   # les pàgines fan avançar la barra
    f.locator("button[data-fa='ang_surt']").click(); time.sleep(0.5)
    assert f.locator(".prestatge").count() >= 1
    # tornar a entrar: les estrelles del conte es queden en aquest dispositiu i compten a la ratxa
    pg.goto(URL); el = pg.wait_for_selector(IFR, timeout=120000); time.sleep(5); f = el.content_frame()
    f.locator("button[data-arg='Angles']").click(); f.locator(".tria-angles").wait_for(timeout=15000); f.locator(".tria-angles button[data-fa='ang_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=15000); time.sleep(0.5)
    xips = f.locator(".barra .xip").all_inner_texts()
    assert xips[0] == "🔥 1" and xips[1].startswith("⭐ 2"), xips
    assert f.locator(".tapa.fet").count() == 1
    f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.5)
    assert f.locator(".cami").count() == 1                            # la pestanya Paraules (les lliçons) segueix allà
    assert f.locator("input, textarea").count() == 0
    print("mòbil errors JS:", errs)
    assert not errs
    nav.close()

    # 2) ordinador (Chromium): tots els contes de cap a cap
    nav, pg, f, errs = obre(p, "chromium", (1280, 900))
    f.locator("button[data-arg='Angles']").click(); f.locator(".tria-angles").wait_for(timeout=15000); f.locator(".tria-angles button[data-fa='ang_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=15000); time.sleep(0.5)
    for ci in range(total):
        f.locator(f"button[data-fa='ang_conte'][data-arg='{ci}']").click(); time.sleep(0.4)
        ordre = llegeix(f, ci, cap=f"{CAP}/contes_pc.png" if ci == 0 else None)
        np_, nq = f.evaluate("(ci) => [window.CONTES[ci].p.length, window.CONTES[ci].q.length]", ci)
        assert ordre.startswith("PPPQ") and ordre.count("P") == np_ and ordre.endswith("I") and ordre.count("Q") == nq, (ci, ordre)
        if np_ > 6: assert ordre.startswith("PPPQ") and "PPPQ" in ordre[4:], (ci, ordre)        # nivell 2: preguntes també després de la 6a
        assert "★★★" in f.locator(".estrelles-grans").inner_text(), ci
        f.locator("button[data-fa='ang_contes']").click(); time.sleep(0.4)
    assert f.locator(".tapa.fet").count() == total
    print("ordinador: llegits", total, "contes | errors JS:", errs)
    assert not errs
    nav.close()
print("NAVEGADOR CONTES OK")
