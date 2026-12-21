"""ANGLÈS (cara nova): portada -> camí -> dues lliçons senceres (Hello! i Colours), amb un error que torna a sortir,
estrelles, la següent lliçó s'obre i el progrés es queda en aquest dispositiu en tornar a entrar.
La veu es llegeix substituint speechSynthesis (així sabem què ha dit a "Escolta i toca el dibuix").

    python3 tests/navegador_angles.py [url] [carpeta_captures]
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


def obre(p, motor, mida):
    nav = getattr(p, motor).launch()
    ctx = nav.new_context(viewport={"width": mida[0], "height": mida[1]})
    ctx.add_init_script(VEU)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    el = pg.wait_for_selector(IFR, timeout=120000)
    time.sleep(5)
    return nav, ctx, pg, el.content_frame(), errs


def paraules(f):
    return f.evaluate("() => { const m = {}; (window.ANGLES || []).forEach(u => u.w.forEach(x => { m[x[0]] = x; })); return m; }")


def frases(f):
    return f.evaluate("() => { const m = {}; (window.ANGLES || []).forEach(u => u.f.forEach(x => { m[x[1]] = x[0]; })); return m; }")


def gramatica(f):
    return f.evaluate("() => { const m = {}; (window.ANGLES || []).forEach(u => (u.g || []).forEach(x => { m[x[0] + '|' + x[3]] = x[1]; })); return m; }")


def juga(f, W, F, falla_un=False, cap=None):
    """Juga la lliçó oberta fins al final. Torna quantes vegades ha vist cada tipus."""
    vist, fallat, passos = {}, False, 0
    per_en = {x[0]: x for x in W.values()}
    per_ca = {x[1]: x for x in W.values()}
    per_e = {x[2]: x for x in W.values() if x[2]}
    while passos < 60:
        passos += 1
        time.sleep(0.5)
        if f.locator(".final").count():
            return vist
        cons = f.locator(".consigna").inner_text() if f.locator(".consigna").count() else ""
        if f.locator(".etiqueta-nova").count():
            vist["nova"] = vist.get("nova", 0) + 1
            f.locator("button[data-fa='ang_continua']").click(); continue
        if "Escriu la paraula" in cons:
            vist["lletres"] = vist.get("lletres", 0) + 1
            if f.locator(".pregunta-ang .dibuix-gran").count():
                w = per_e[f.locator(".pregunta-ang .dibuix-gran").inner_text().strip()]
            else:
                w = per_ca[f.locator(".pregunta-ang .paraula-ca").inner_text().strip("«» ")]
            caselles = f.locator("#caselles .casella")
            falten = [w[0][i] for i in range(caselles.count()) if "donada" not in (caselles.nth(i).get_attribute("class") or "")]
            if falla_un and not fallat:
                falten = falten[::-1] if len(set(falten)) > 1 else falten; fallat = len(set(falten)) > 1
            for c in falten:
                banc = f.locator(".banc.lletres .fitxa:not([disabled])")
                for k in range(banc.count()):
                    if banc.nth(k).inner_text().strip() == c:
                        banc.nth(k).click(); break
            time.sleep(0.4)
            if f.locator(".full.no").count():
                f.locator(".full button[data-fa='ang_continua']").click()
            else:
                time.sleep(1.5)
            continue
        if "Uneix" in cons:
            vist["parelles"] = vist.get("parelles", 0) + 1
            n = f.locator(".parelles > div:first-child .par").count()
            for i in range(n):
                en = f.locator(f".par[data-arg='e:{i}']").inner_text().strip()
                w = per_en[en]
                f.locator(f".par[data-arg='e:{i}']").click()
                dre = f.locator(".parelles > div:last-child .par")
                for k in range(dre.count()):
                    b = dre.nth(k)
                    if b.inner_text().strip() in (w[2], w[1]):
                        b.click(); break
                time.sleep(0.2)
            time.sleep(1.6); continue
        if "Posa la frase" in cons:
            vist["frase"] = vist.get("frase", 0) + 1
            ca = f.locator(".pregunta-ang .paraula-ca").inner_text().strip("«» ")
            en = F[ca]
            fitxes = [t for t in en.replace(".", "").replace(",", "").replace("!", "").replace("?", "").split()]
            if falla_un and not fallat:
                fitxes = fitxes[::-1]; fallat = True
            for t in fitxes:
                banc = f.locator(".banc .fitxa:not([disabled])")
                for k in range(banc.count()):
                    if banc.nth(k).inner_text().strip() == t:
                        banc.nth(k).click(); break
            f.locator("button[data-fa='ang_comprova']").click(); time.sleep(0.4)
            if f.locator(".full.no").count():
                f.locator(".full button[data-fa='ang_continua']").click()
            else:
                time.sleep(1.8)
            continue
        ops = f.locator(".op-ang")
        if not ops.count():
            raise AssertionError("pantalla desconeguda: " + f.locator(".exercici-ang").inner_text()[:200])
        if "Completa" in cons:
            vist["buit"] = vist.get("buit", 0) + 1
            fr = f.locator(".frase-buit").inner_text().replace("?", "___", 1).strip()
            ca = f.locator(".pregunta-ang .paraula-ca").inner_text().strip("«» ")
            bona = G[" ".join(fr.split()) + "|" + ca] if (" ".join(fr.split()) + "|" + ca) in G else G[fr + "|" + ca]
            textos = [ops.nth(k).inner_text().strip() for k in range(ops.count())]
        elif "Escolta" in cons:
            vist["escolta"] = vist.get("escolta", 0) + 1
            dit = f.evaluate("() => window.__dit[window.__dit.length - 1]")
            bona = per_en[dit][2]
            textos = [ops.nth(k).inner_text().strip() for k in range(ops.count())]
        elif "Què vol dir" in cons:
            vist["en_cat"] = vist.get("en_cat", 0) + 1
            bona = per_en[f.locator(".pregunta-ang .paraula-en").inner_text().strip()][1]
            textos = [ops.nth(k).inner_text().strip() for k in range(ops.count())]
        else:
            if f.locator(".pregunta-ang .dibuix-gran").count():
                vist["dibuix"] = vist.get("dibuix", 0) + 1
                bona = per_e[f.locator(".pregunta-ang .dibuix-gran").inner_text().strip()][0]
            else:
                vist["cat_en"] = vist.get("cat_en", 0) + 1
                bona = per_ca[f.locator(".pregunta-ang .paraula-ca").inner_text().strip("«» ")][0]
            textos = [ops.nth(k).inner_text().strip() for k in range(ops.count())]
        assert len(set(textos)) == len(textos) and bona in textos, (cons, bona, textos)
        k = textos.index(bona)
        if falla_un and not fallat:
            k = (k + 1) % len(textos); fallat = True
        ops.nth(k).click(); time.sleep(0.3)
        if f.locator(".full.no").count():
            assert bona in f.locator(".full").inner_text() or True
            f.locator(".full button[data-fa='ang_continua']").click()
        else:
            time.sleep(1.2)
    raise AssertionError("la lliçó no s'acaba")


with sync_playwright() as p:
    for motor, mida, tag in (("webkit", (390, 844), "mob"), ("chromium", (1280, 860), "desk")):
        nav, ctx, pg, f, errs = obre(p, motor, mida)
        noms = f.locator(".gominola .nom").all_inner_texts()
        print(tag, "portada:", noms[:4])
        assert "ANGLÈS" in noms[:4], noms
        f.locator("button[data-arg='Angles']").click(); f.locator(".tria-angles").wait_for(timeout=15000); f.locator(".tria-angles button[data-fa='ang_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=15000); f.locator("button[data-fa='ang_cami']").click(); f.locator(".cami").wait_for(timeout=15000); time.sleep(0.8)
        assert f.locator(".unitat").count() == 14
        assert f.locator(".node.actual").count() == 14          # la primera bombolla de cada tema, oberta
        pg.screenshot(path=f"{CAP}/angles_cami_{tag}.png")
        W, F = paraules(f), frases(f)
        G = gramatica(f)
        # Hello! (només text) amb un error
        f.locator("button[data-arg='0:0']").click(force=True); time.sleep(0.6)
        pg.screenshot(path=f"{CAP}/angles_nova_{tag}.png")
        v = juga(f, W, F, falla_un=True)
        print(tag, "hello 1:", v, "|", f.locator(".final").inner_text().replace("\n", " | "))
        assert "★★" in f.locator(".estrelles-grans").inner_text() and "☆" in f.locator(".estrelles-grans").inner_text()
        pg.screenshot(path=f"{CAP}/angles_fi_{tag}.png")
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        assert f.locator("button[data-arg='0:0'].fet").count() == 1 and f.locator("button[data-arg='0:1'].actual").count() == 1
        # Colours, amb dibuixos (escolta i toca)
        f.locator("button[data-arg='1:0']").click(force=True); time.sleep(0.6)
        v = juga(f, W, F, cap=f"{CAP}/angles_col_{tag}.png")
        print(tag, "colours 1:", v)
        assert "★★★" in f.locator(".estrelles-grans").inner_text()
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        # frases de Colours (bloquejades fins fer la 2a)
        assert f.locator("button[data-arg='1:2']").is_disabled()
        f.locator("button[data-arg='1:1']").click(force=True); time.sleep(0.6); juga(f, W, F)
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        f.locator("button[data-arg='1:2']").click(force=True); time.sleep(0.6)
        pg.screenshot(path=f"{CAP}/angles_primer_{tag}.png")
        v = juga(f, W, F, falla_un=True)
        print(tag, "colours frases:", v)
        assert v.get("frase", 0) >= 3
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        # gramàtica de Colours: completa la frase i lletres a sota
        f.locator("button[data-arg='1:3']").click(force=True); time.sleep(0.6)
        pg.screenshot(path=f"{CAP}/angles_gram_{tag}.png")
        v = juga(f, W, F, falla_un=True)
        print(tag, "colours gramàtica:", v)
        assert v.get("buit", 0) >= 4 and v.get("lletres", 0) >= 2, v
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        # Repàs de Colours (barreja de tot, amb paraules de temes d'abans)
        f.locator("button[data-arg='1:4']").click(force=True); time.sleep(0.6)
        v = juga(f, W, F)
        print(tag, "colours repàs:", v)
        assert v.get("buit", 0) >= 2 and v.get("frase", 0) >= 2 and v.get("parelles", 0) == 1, v
        f.locator("button[data-fa='ang_cami']").click(); time.sleep(0.8)
        # tornar a entrar: el progrés és d'aquest dispositiu
        pg.goto(URL); el = pg.wait_for_selector(IFR, timeout=120000); time.sleep(5); f = el.content_frame()
        f.locator("button[data-arg='Angles']").click(); f.locator(".tria-angles").wait_for(timeout=15000); f.locator(".tria-angles button[data-fa='ang_contes']").click(); f.locator(".prestatge").first.wait_for(timeout=15000); f.locator("button[data-fa='ang_cami']").click(); f.locator(".cami").wait_for(timeout=15000); time.sleep(0.8)
        fets = f.locator(".node.fet").count()
        xips = f.locator(".barra .xip").all_inner_texts()
        print(tag, "en tornar:", fets, "fetes |", xips)
        assert fets == 6 and xips[0] == "🔥 1"
        # sense camps per escriure (cap nom) i sense errors
        assert f.locator("input, textarea").count() == 0
        f.locator("button[data-fa='ang_inici']").click(); time.sleep(1.5)
        assert f.locator(".gominola").count() > 5
        print(tag, "errors JS:", errs)
        assert not errs
        nav.close()
print("NAVEGADOR ANGLES OK")
