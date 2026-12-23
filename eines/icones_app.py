"""Dibuixa la icona i la pantalla d'arrencada de l'app (mobil/) amb un dibuix propi: una gominola de la portada amb cara i un «+».

    python3 eines/icones_app.py            escriu totes les mides dins de mobil/ios i mobil/android, i les de les botigues a mobil/botigues/
"""
import re
import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL / "tests"))
import silenci  # noqa: E402,F401

CEL = '<rect width="1024" height="1024" fill="url(#cel)"/>'
DEFS = """<defs>
<linearGradient id="cel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5CC4F4"/><stop offset=".62" stop-color="#C9F1FF"/><stop offset="1" stop-color="#FFE2C4"/></linearGradient>
<linearGradient id="cos" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF7C6D"/><stop offset="1" stop-color="#F2544A"/></linearGradient>
<linearGradient id="mes" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFD766"/><stop offset="1" stop-color="#FFB91F"/></linearGradient></defs>"""
PLUS = "M-52,-150h104q26,0 26,26v72h72q26,0 26,26v52q0,26 -26,26h-72v72q0,26 -26,26h-104q-26,0 -26,-26v-72h-72q-26,0 -26,-26v-52q0,-26 26,-26h72v-72q0,-26 26,-26z"
NINOT = f"""<g>
<ellipse cx="512" cy="872" rx="300" ry="34" fill="#3B2A5C" opacity=".22"/>
<g transform="rotate(10 512 270)"><path transform="translate(512 262) scale(.92)" d="{PLUS}" fill="#C8900E"/><path transform="translate(512 240) scale(.92)" d="{PLUS}" fill="url(#mes)"/></g>
<rect x="192" y="372" width="640" height="490" rx="170" fill="#B93A33"/>
<rect x="192" y="350" width="640" height="470" rx="170" fill="url(#cos)"/>
<path d="M262 452q26-62 110-66h280q84 4 110 66" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="26" stroke-linecap="round"/>
<g><ellipse cx="400" cy="570" rx="66" ry="80" fill="#fff"/><ellipse cx="624" cy="570" rx="66" ry="80" fill="#fff"/>
<ellipse cx="412" cy="580" rx="38" ry="50" fill="#3B2A5C"/><ellipse cx="612" cy="580" rx="38" ry="50" fill="#3B2A5C"/>
<circle cx="426" cy="558" r="15" fill="#fff"/><circle cx="626" cy="558" r="15" fill="#fff"/></g>
<path d="M424 688q88 84 176 0z" fill="#7A1F2B" stroke="#7A1F2B" stroke-width="22" stroke-linejoin="round"/><path d="M470 722q42 26 84 0q-42-22-84 0z" fill="#FF9DB0"/>
<ellipse cx="292" cy="668" rx="42" ry="26" fill="#FFB0A5" opacity=".8"/><ellipse cx="732" cy="668" rx="42" ry="26" fill="#FFB0A5" opacity=".8"/></g>"""


def svg(w, h, dins, fons=True):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{f"<rect width={chr(34)}{w}{chr(34)} height={chr(34)}{h}{chr(34)} fill={chr(34)}url(#cel){chr(34)}/>" if fons else ""}{dins}</svg>'


def ninot(w, h, part):          # part = quant ocupa el dibuix del costat curt
    e = min(w, h) * part / 1024; return f'<g transform="translate({w / 2 - 512 * e} {h / 2 - 490 * e}) scale({e})">{NINOT}</g>'


def mida(p):
    return struct.unpack(">II", p.read_bytes()[16:24])


with sync_playwright() as p:
    nav = p.chromium.launch(); pg = nav.new_page()

    def desa(cami, w, h, dins, fons=True):
        cami.parent.mkdir(parents=True, exist_ok=True)
        pg.set_viewport_size({"width": w, "height": h}); pg.set_content(f"<style>*{{margin:0}}svg{{display:block}}</style>{svg(w, h, dins, fons)}")
        pg.screenshot(path=cami, omit_background=not fons)

    res = ARREL / "mobil/android/app/src/main/res"; ios = ARREL / "mobil/ios/App/App/Assets.xcassets"
    desa(ios / "AppIcon.appiconset/AppIcon-512@2x.png", 1024, 1024, ninot(1024, 1024, 1))
    for f in sorted(ios.glob("Splash.imageset/*.png")):
        desa(f, *mida(f), ninot(*mida(f), .3))
    for f in sorted(res.glob("mipmap-*/*.png")):
        w, h = mida(f)
        if "foreground" in f.name:
            desa(f, w, h, ninot(w, h, .62), fons=False)          # zona segura de les icones adaptables: el cercle central
        elif "round" in f.name:
            desa(f, w, h, f'<clipPath id="r"><circle cx="{w / 2}" cy="{h / 2}" r="{w / 2}"/></clipPath><g clip-path="url(#r)"><rect width="{w}" height="{h}" fill="url(#cel)"/>{ninot(w, h, .8)}</g>', fons=False)
        else:
            desa(f, w, h, f'<clipPath id="r"><rect width="{w}" height="{h}" rx="{w * .2}"/></clipPath><g clip-path="url(#r)"><rect width="{w}" height="{h}" fill="url(#cel)"/>{ninot(w, h, .92)}</g>', fons=False)
    for f in sorted(res.glob("drawable*/splash.png")):
        desa(f, *mida(f), ninot(*mida(f), .4))
    desa(ARREL / "mobil/botigues/icona-512.png", 512, 512, ninot(512, 512, 1))
    titol = '<text x="60" y="235" font-family="Lilita One" font-size="92" fill="#3B2A5C">Aventura</text><text x="60" y="335" font-family="Lilita One" font-size="92" fill="#3B2A5C">Matemàtica</text>'
    lletra = (ARREL / "web/juego/lletres/lletres.css").read_text()
    import base64
    lletra = re.sub(r"url\(([^)]+)\)", lambda m: "url(data:font/woff2;base64," + base64.b64encode((ARREL / "web/juego/lletres" / m[1].strip("'\"")).read_bytes()).decode() + ")", lletra)
    pg.set_viewport_size({"width": 1024, "height": 500})
    pg.set_content(f"<style>{lletra}*{{margin:0}}svg{{display:block}}</style>" + svg(1024, 500, titol + f'<g transform="translate(570 22) scale(.45)">{NINOT}</g>'))
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400); pg.screenshot(path=ARREL / "mobil/botigues/capcalera-1024x500.png")
    nav.close()
print("icones fetes")
