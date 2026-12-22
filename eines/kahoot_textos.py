"""Què s'ha de dir en veu alta al KAHOOT: {clau: (llengua, text per a la veu)}. Ho fan servir eines/grava_kahoot.py i tests/test_veu_kahoot.py.
Les regles de quins trossos sonen són a web/juego/veu_kahoot.js; aquí es decideix com es pronuncia cada tros."""
import json
import os
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
DINAMICS = {"dobles", "abansdespres", "desenes", "monedes", "series", "problemes", "sumes", "restes", "taules", "calcul", "lletra"}
U = "zero u dos tres quatre cinc sis set vuit nou deu onze dotze tretze catorze quinze setze disset divuit dinou".split()
D = {2: "vint", 3: "trenta", 4: "quaranta", 5: "cinquanta", 6: "seixanta", 7: "setanta", 8: "vuitanta", 9: "noranta"}
LLETRES = dict(zip("abcdefghijklmnopqrstuvwxyzç", "a,be,ce,de,e,efa,ge,hac,i,jota,ca,ela,ema,ena,o,pe,cu,erra,essa,te,u,ve baixa,ve doble,ics,i grega,zeta,ce trencada".split(",")))
ROMANS = {"ii": "i, i.", "iii": "i, i, i.", "iv": "i, ve baixa."}


def lletra(n, forma=""):
    """Un número en paraules: 21 -> vint-i-u; forma m: vint-i-un (ous); forma f: vint-i-una, vint-i-dues (pomes)."""
    if n >= 1000:
        k, r = divmod(n, 1000)
        return ("mil" if k == 1 else lletra(k) + " mil") + (" " + lletra(r, forma) if r else "")
    if n >= 100:
        k, r = divmod(n, 100)
        cap = "cent" if k == 1 else ("dues" if k == 2 and forma == "f" else lletra(k)) + ("-cents" if forma != "f" else "-centes")
        return cap + (" " + lletra(r, forma) if r else "")
    if n < 20:
        return {(1, "m"): "un", (1, "f"): "una", (2, "f"): "dues"}.get((n, forma), U[n])
    d, u = divmod(n, 10)
    return D[d] + (("-i-" if d == 2 else "-") + lletra(u, forma) if u else "")


def amb_numeros(t):
    """Els números d'una frase, en paraules i amb el gènere que toca (2 potes -> dues potes)."""
    t = t.replace("B12", "be dotze").replace("l'1 ", "l'u ")
    t = re.sub(r"\b(\d{1,2}):00\b", lambda m: "la una" if m[1] == "1" else "les " + lletra(int(m[1]), "f"), t)
    t = re.sub(r"\b(\d{1,2}):30\b", lambda m: ("la una" if m[1] == "1" else "les " + lletra(int(m[1]), "f")) + " i trenta", t)

    def canvia(m):
        n, seg = int(m[1].replace(".", "")), t[m.end():]
        f = "f" if re.match(r"\s+(aranyes|formigues|gallines|potes|hores|hora)\b", seg) else "m" if re.match(r"\s+(?!en |de |i |d')\w", seg) else ""
        return lletra(n, f)
    return re.sub(r"(\d{1,3}(?:\.\d{3})+|\d+)", canvia, t)


def euros(t):
    if "cèntims" in t:
        return lletra(int(re.match(r"\d+", t)[0])) + " cèntims"
    e, c = re.match(r"(\d+)(?:,(\d+))?", t).groups()
    return ("un euro" if e == "1" else lletra(int(e)) + " euros") + (f" i {lletra(int(c))} cèntims" if c and int(c) else "")


def net(t):          # igual que net() de veu_kahoot.js
    t = re.sub(r"<[^>]*>", "", t.lower())
    t = "".join(ch for ch in t if unicodedata.category(ch)[0] in "LN" or ch.isspace() or ch in ",.'’€·:?!;-")
    return re.sub(r"\s+", " ", t).strip()


def generador():
    """concurs_pregunta() de app.py i concurs_temes, sense obrir l'app; també la llista de textos amb les majúscules originals."""
    os.chdir(ARREL); sys.path.insert(0, str(ARREL))
    src = open("app.py", encoding="utf-8").read()
    ns = {"__file__": "app.py"}
    exec(src.split("def local_css():")[0], ns)
    exec(src[src.index("def _pyramid_html"):src.index("def _remember(text):")], ns)
    return ns


def textos(n=4000):
    random.seed(7)
    ns = generador(); CT = ns["CT"]
    originals, sencers, fixos, orig_q = {}, set(), set(), CT._q
    estat = {"fix": True, "ca": True}

    def q_(text, bona, falses, emoji=""):
        for x in [text, bona, *falses]:
            originals.setdefault(net(x.upper()), x)
        if estat["fix"]:
            sencers.add(net(text.upper()))
            if estat["ca"]:          # totes les respostes possibles, també les que la mostra no ha tret
                fixos.update("ca:" + net(x.upper()) for x in [text, bona, *falses] if re.search(r"[^\W\d_]", x))
        return orig_q(text, bona, falses, emoji)
    CT._q = q_
    preguntes = []
    for tid, _, _ in CT.TEMES:
        estat.update(fix=tid not in DINAMICS, ca=not tid.startswith("en_"))
        for _ in range(n):
            for d in CT.NIVELLS:
                preguntes.append(ns["concurs_pregunta"](tid, d))
    CT._q = orig_q
    for _, nom in ns["DIBUIXOS"]:
        originals.setdefault(net(nom), nom.lower())
    # empremtes de les preguntes fixes que porten números: es graven senceres i no es parteixen
    amb = sorted(t for t in sencers if re.search(r"\d", t))
    emp = json.loads(subprocess.run(["node", "-e", 'require("./web/juego/veu_kahoot.js");console.log(JSON.stringify(JSON.parse(process.argv[1]).map((t)=>VK.empremta("ca:"+t))))', json.dumps(amb)],
                                    capture_output=True, text=True, check=True).stdout)
    vist, uniques = set(), []
    for q in preguntes:
        k = (q["text"], tuple(q["opcions"]))
        if k not in vist:
            vist.add(k); uniques.append(q)
    claus = dict(json.loads(subprocess.run(["node", "eines/claus_kahoot.js", json.dumps(emp)], input=json.dumps(uniques), capture_output=True, text=True, check=True).stdout))
    for c in fixos:
        claus.setdefault(c, None)
    for k in range(0, 200):                     # tots els números, encara que la mostra no els hagi tret
        for f in ("", "m", "f"):
            c = "#" + str(k) + (f if k % 100 not in (11, 12) and (k % 10 == 1 and f or k % 10 == 2 and f == "f") else "")
            claus.setdefault(c, None)
    for k in [*range(200, 1000, 100), *range(1000, 10000, 1000)]:
        claus.setdefault(f"#{k}", None)
    out = {}
    for c in claus:
        if c[0] == "#":
            m = re.match(r"#(\d+)([mf]?)$", c); out[c] = ("ca", lletra(int(m[1]), m[2])); continue
        ll, t = c[:2], c[3:]
        if ll == "en":
            out[c] = ("en", t); continue
        if re.search(r"^\d[\d,]* (€|cèntims)$", t):
            out[c] = ("ca", euros(t)); continue
        o = originals.get(t, t)
        o = re.sub(r"[^\w\s,.'’·:?!;()«»-]", "", o).replace("_", "").strip()
        o = re.sub(r"\b[A-ZÀ-ÚÇ]{1,4}(?:-[A-ZÀ-ÚÇ]{1,4})+\b", lambda m: m[0].replace("-", "").lower(), o)   # AR-BRE -> arbre
        o = re.sub(r"\b[A-ZÀ-ÚÇ]{2,}\b", lambda m: m[0].lower() if m[0] != "NASA" else m[0], o)
        o = ROMANS.get(t) or LLETRES.get(t) or amb_numeros(o)
        out[c] = ("ca", o)
    return out, emp


if __name__ == "__main__":
    t, emp = textos(int(sys.argv[1]) if len(sys.argv) > 1 else 4000)
    print(len(t), "textos,", sum(len(x[1]) for x in t.values()), "lletres,", len(emp), "sencers amb números")
    if len(sys.argv) > 2:
        json.dump({"textos": t, "sencers": emp}, open(sys.argv[2], "w"), ensure_ascii=False)
