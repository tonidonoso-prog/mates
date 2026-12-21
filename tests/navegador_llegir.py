"""CONTES PER LLEGIR (lectura en català, 21 des 2026): porta «Lletres i lectura» -> Contes per llegir -> prestatgeria per
nivells -> un conte sencer (aquí llegeix el nen: la veu NO sona sola, només si toca una paraula o el 🔊), preguntes, «Toca la
imatge» amb un error que torna a sortir, majúscules/minúscules, «Llegeix i toca», estrelles que es queden al dispositiu.
Després (ordinador) llegeix TOTS els contes de cap a cap responent bé, per veure que cap pàgina ni pregunta peta.

    python3 tests/navegador_llegir.py [url] [carpeta_captures]
"""
import sys
import time

from playwright.sync_api import sync_playwright

from portes import obre_bloc
import silenci  # noqa: F401  (proves sempre en silenci: no han de sonar pels altaveus)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599/"
CAP = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
IFR = "iframe[title='app.aventura']"


def obre(p, motor, mida, mobil=False):
    nav = getattr(p, motor).launch()
    ctx = nav.new_context(viewport={"width": mida[0], "height": mida[1]}, has_touch=mobil, is_mobile=mobil and motor == "chromium")
    ctx.add_init_script("window.__dit = [];")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    el = pg.wait_for_selector(IFR, timeout=120000)
    time.sleep(5)
    f = el.content_frame()
    obre_bloc(f, "Llegir").click(); f.locator(".prestatge").first.wait_for(timeout=15000); time.sleep(0.5)
    return nav, pg, f, errs


def dit(f):
    return f.evaluate("() => window.__dit.slice()")


def respon_be(f, ci, equivoca=False):
    """Respon la pregunta o la imatge que hi ha a la pantalla. Torna 'Q' o 'I'."""
    c = f.evaluate(f"() => window.LLEGIR[{ci}]") if ci is not None else None
    if f.locator(".escena-op").count():
        ops = f.locator(".escena-op").evaluate_all("bs => bs.map(b => [...b.querySelectorAll('span')].map(s => s.textContent).join(' '))")
        frase = " ".join(f.locator(".frase-llegir .mot, .pregunta-en .mot").evaluate_all("es => es.map(e => e.textContent)"))
        if c:
            pag = [p for p in c["p"] if " ".join(p[1].split()) .replace(" ", "") == frase.replace(" ", "")]
            bona = pag[0][0] if pag else None
        else:
            bona = f.evaluate("(fr) => { const n = s => s.replace(/\\s+/g, ''); const t = window.LLEGEIX_TOCA.find(t => n(t.f) === n(fr)); return t && t.b; }", frase)
        assert bona, frase
        k = next(i for i, o in enumerate(ops) if o.split() == bona.split())
        if equivoca:
            k = (k + 1) % 3
        f.locator(".escena-op").nth(k).click()
        return "I"
    preg = " ".join(f.locator(".pregunta-en .mot").evaluate_all("es => es.map(e => e.textContent)"))
    q = [q for q in c["q"] if q[0].replace(" ", "") == preg.replace(" ", "")]
    assert q, preg
    ops = f.locator(".op-ang.text").evaluate_all("es => es.map(e => e.textContent)")
    k = [o.strip().lower() for o in ops].index(q[0][1].strip().lower())
    if equivoca:
        k = (k + 1) % 3
    f.locator(".op-ang.text").nth(k).click()
    return "Q"


def llegeix_conte(f, ci, equivoca_un=False):
    flux, equivocat = "", False
    for _ in range(40):
        if f.locator(".final").count():
            return flux
        if f.locator("#full:not([hidden]) button[data-fa='lg_continua']").count():
            f.locator("#full button[data-fa='lg_continua']").click(); time.sleep(0.35); continue
        if f.locator(".pagina-conte").count():
            flux += "P"; f.locator("button.continua[data-fa='lg_continua']").click(); time.sleep(0.35); continue
        if f.locator(".op-ang").count():
            e = equivoca_un and not equivocat
            flux += respon_be(f, ci, equivoca=e); equivocat = equivocat or e
            time.sleep(1.4 if not e else 0.4); continue
        time.sleep(0.3)
    raise AssertionError("el conte no s'acaba: " + flux)


with sync_playwright() as p:
    # 1) mòbil (WebKit = Safari de l'iPhone)
    nav, pg, f, errs = obre(p, "webkit", (390, 844), mobil=True)
    assert f.locator(".seccio-contes").count() == 3
    n = f.evaluate("() => window.LLEGIR.length"); assert n >= 30, n
    assert f.locator(".tapa[data-fa='lg_conte']").count() == n
    assert f.evaluate("document.documentElement.scrollWidth") <= 390
    pg.screenshot(path=f"{CAP}/llegir_prestatge.png")
    # veu gravada en català (Ona): cada pàgina, cada paraula, cada pregunta i cada frase de «Llegeix i toca», i els MP3 hi són
    falten = f.evaluate("""() => { const k = (t) => t.replace(/[“”«»"]/g, '').replace(/…/g, '.').replace(/\\s+/g, ' ').trim().toLowerCase();
        const mots = (t) => t.split(' ').map(m => m.replace(/^[^\\p{L}\\p{N}]+|[^\\p{L}\\p{N}]+$/gu, '')).filter(Boolean);
        const f = [], mira = (t) => [t].concat(mots(t)).forEach(x => { if (!window.VEU_CA[k(x)]) f.push(x); });
        window.LLEGIR.forEach(c => { c.p.forEach(p => mira(p[1])); c.q.forEach(q => mira(q[0])); });
        window.LLEGEIX_TOCA.forEach(t => mira(t.f)); return f; }""")
    assert not falten, falten[:5]
    mp3 = f.evaluate("async () => { const r = await fetch('veu_ca/' + window.VEU_CA['la sopa té un ou.'] + '.mp3'); return [r.status, (await r.arrayBuffer()).byteLength]; }")
    assert mp3[0] == 200 and mp3[1] > 3000, mp3
    # un conte: la pàgina NO es llegeix sola (llegeix el nen); tocar una paraula sí que sona
    f.locator("button[data-fa='lg_conte'][data-arg='0']").click(); f.locator(".pagina-conte").wait_for(timeout=10000); time.sleep(0.8)
    assert dit(f) == [], dit(f)
    pg.screenshot(path=f"{CAP}/llegir_pagina.png")
    primer = f.locator(".text-conte .mot").first; paraula = primer.get_attribute("data-arg"); primer.click(); time.sleep(0.3)
    assert dit(f)[-1] == paraula
    f.locator("button[data-fa='lg_escolta']").click(); time.sleep(0.3)
    assert len(dit(f)[-1].split()) > 2                                       # el 🔊 llegeix la pàgina sencera
    # majúscules
    f.locator("button[data-fa='lg_surt']").click(); f.locator(".prestatge").first.wait_for(timeout=5000)
    f.locator("button[data-fa='lg_maj']").click(); time.sleep(0.3)
    assert f.locator(".tapa b.text-llegir").first.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
    f.locator("button[data-fa='lg_conte'][data-arg='0']").click(); f.locator(".pagina-conte").wait_for(timeout=10000)
    assert f.locator(".text-conte").evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
    # el que es VEU: les paraules són botons i no hereten text-transform (el verificador va veure «En Pip fa sopa.» en minúscula)
    assert f.locator(".text-conte .mot").first.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
    pg.screenshot(path=f"{CAP}/llegir_pagina_maj.png")
    flux = llegeix_conte(f, 0, equivoca_un=True)
    print("mòbil conte 0:", flux, "|", f.locator(".final").inner_text().replace("\n", " | "))
    assert "Conte llegit!" in f.locator(".final").inner_text()
    f.locator("button[data-fa='lg_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=5000)
    assert f.locator(".tapa.fet").count() == 1
    f.locator("button[data-fa='lg_maj']").click(); time.sleep(0.2)          # torna a minúscules
    # Llegeix i toca, nivell 1, amb un error
    f.locator("button[data-fa='lg_toques']").click(); f.locator("button[data-fa='lg_toca']").first.wait_for(timeout=5000)
    assert f.locator("button[data-fa='lg_toca']").count() == 3
    f.locator("button[data-fa='lg_toca'][data-arg='1']").click(); f.locator(".escena-op").first.wait_for(timeout=5000)
    pg.screenshot(path=f"{CAP}/llegir_toca.png")
    flux = llegeix_conte(f, None, equivoca_un=True)
    print("mòbil toca 1:", flux, "|", f.locator(".final").inner_text().replace("\n", " | "))
    assert flux.count("I") == 9                                               # 8 frases + la que s'ha fallat torna a sortir
    f.locator("button[data-fa='lg_toques']").click(); time.sleep(0.4)
    assert f.locator("button[data-fa='lg_toca'] .estrelles").count() == 1
    # sortir a mig conte torna a la prestatgeria; el progrés es queda en aquest dispositiu
    f.locator("button[data-fa='lg_contes']").click(); time.sleep(0.3)
    f.locator("button[data-fa='lg_conte'][data-arg='1']").click(); f.locator(".pagina-conte").wait_for(timeout=5000)
    f.locator("button[data-fa='lg_surt']").click(); f.locator(".prestatge").first.wait_for(timeout=5000)
    pg.reload(); el = pg.wait_for_selector(IFR, timeout=120000); time.sleep(5); f = el.content_frame()
    obre_bloc(f, "Llegir").click(); f.locator(".prestatge").first.wait_for(timeout=15000)
    assert f.locator(".tapa.fet").count() == 1
    assert f.locator("input, textarea").count() == 0
    print("mòbil errors JS:", errs); assert not errs
    nav.close()

    # 2) pantalla petita: res surt pels costats
    nav, pg, f, errs = obre(p, "webkit", (320, 520), mobil=True)
    assert f.evaluate("document.documentElement.scrollWidth") <= 320
    f.locator("button[data-fa='lg_conte']").last.click(); f.locator(".pagina-conte").wait_for(timeout=5000)
    assert f.evaluate("document.documentElement.scrollWidth") <= 320
    assert f.locator("button[data-fa='lg_surt']").bounding_box()["y"] >= 0
    pg.screenshot(path=f"{CAP}/llegir_320.png")
    nav.close()

    # 3) ordinador: tots els contes de cap a cap
    nav, pg, f, errs = obre(p, "chromium", (1280, 900))
    for ci in range(f.evaluate("() => window.LLEGIR.length")):
        f.locator(f"button[data-fa='lg_conte'][data-arg='{ci}']").click(); f.locator(".pagina-conte").wait_for(timeout=5000)
        llegeix_conte(f, ci)
        time.sleep(0.35)      # un 2n toc al mateix lloc en <300 ms és un doble toc i el joc l'ignora (com un nen de debò)
        f.locator("button[data-fa='lg_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=5000)
    print("ordinador: llegits", f.locator(".tapa.fet").count(), "contes | errors JS:", errs)
    assert f.locator(".tapa.fet").count() == f.evaluate("() => window.LLEGIR.length") and not errs
    nav.close()
print("NAVEGADOR LLEGIR OK")
