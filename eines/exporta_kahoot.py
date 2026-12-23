"""Passa els temes del KAHOOT que són llistes (concurs_temes.py i temes_extra/) a web/juego/kahoot_dades.js, perquè el mòbil en faci les
preguntes sense servidor (kahoot_preguntes.js). La font és SEMPRE Python: el Kahoot en grup i les barreges el fan servir.

    python3 eines/exporta_kahoot.py              escriu el fitxer
    python3 eines/exporta_kahoot.py comprova     falla si no està al dia (ho fa tests/test_kahoot_js.py)

Formes:  b = banc    [nivell, emoji, pregunta, bona, enganyoses...]
         t = taula   valors + [nivell, emoji, pregunta, bona]; les enganyoses són els altres valors
         g = grups   [pregunta o null, membres]; les enganyoses són d'altres grups
         m = barreja de dos temes: [base, extra, probabilitat de l'extra]
"|codi" = les dades que necessiten els temes amb codi propi (paraules, enunciats dels problemes, grups de l'intrús...) i la llista de temes.
"""
import ast
import json
import pathlib
import sys

ARREL = pathlib.Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "web" / "juego" / "kahoot_dades.js"
PORTADA = ARREL / "web" / "juego" / "portada_dades.js"      # portada i llista de temes, per arrencar sense servidor
sys.path.insert(0, str(ARREL)); sys.path.insert(0, str(ARREL / "eines"))


def bandera(e):         # com pregunta() de concurs_temes.py
    return f"<span class='bandera'>{e}</span>" if any("\U0001F1E6" <= ch <= "\U0001F1FF" for ch in e) else e


def dades():
    import concurs_temes as CT
    assert not CT.PROBLEMES, CT.PROBLEMES
    d = {}

    def passa(tid, gen):
        nom = gen.__qualname__.split(".")[0]
        c = dict(zip(gen.__code__.co_freevars, (x.cell_contents for x in gen.__closure__ or ())))
        if nom == "banc":
            d[tid] = ["b", [[n, bandera(p[0]), *p[1:]] for n, p in c["items"]]]
        elif nom == "taula":
            text = lambda k: c["plantilla"].format(clau=CT.de(k) if c["amb_de"] else k)
            d[tid] = ["t", c["valors"], [[n, bandera(e), text(k), v] for n, (e, k, v) in c["items"]]]
        elif nom == "grups":
            d[tid] = ["g", [[c["plantilles"].get(k), xs] for k, xs in sorted(c["g"].items())]]
        elif nom == "_amb_extra":
            passa(tid + "|base", c["base"]); passa(c["extra"], CT._GEN[c["extra"]])
            d[tid] = ["m", tid + "|base", c["extra"], c["prob"]]
        else:
            return False
        return True
    for tid, _, _ in CT.TEMES:
        if tid in CT._GEN:
            passa(tid, CT._GEN[tid])
    passa("dies|b", CT._GEN["dies_b"]); passa("mesos|b", CT._GEN["mesos_b"])
    d["|codi"] = codi(CT)
    return d


def codi(CT):
    from kahoot_textos import generador
    ns = generador(); penjat = ns["PENJAT_PARAULES"]
    conegudes = (ns["CONCURS_PARAULES_COMUNES"] | ns["CONCURS_PARAULES_LLETGES"] | {x for ws in penjat.values() for x in ws}
                 | {x for ws in ns["SOPA_WORDS"].values() for x in ws})
    lletra = {}          # nivell: [paraula, grup, [lloc, lletres falses que no formen cap altra paraula], ...]; mateixa regla que concurs_pregunta()
    for diff in CT.NIVELLS:
        lo, hi = ns["PENJAT_CFG"][diff]["llarg"]; lletra[diff] = []
        for cat, ws in penjat.items():
            for w in (w for w in ws if lo <= len(w) <= hi):
                llocs = []
                for i in range(1, len(w)):
                    if w[i] in CT._ABC:
                        falses = "".join(x for x in ("AEIOU" if w[i] in "AEIOU" else "BCDFGLMNPRSTV") if x != w[i] and w[:i] + x + w[i + 1:] not in conegudes)
                        if len(falses) >= 3:
                            llocs.append([i, falses])
                if llocs:
                    lletra[diff].append([w, cat, *llocs])
    ajuda = literal("AJUDA_CALCUL")
    return {"temes": [[t, c] for t, _, c in CT.TEMES], "coses": CT._COSES, "problemes": CT._PROBLEMES, "problemes_x": CT._PROBLEMES_X,
            "abc": CT._PARAULES_ABC, "en_num": CT._EN_NUM, "en_desenes": list(CT._EN_DESENES.items()), "dies": CT._DIES, "mesos": CT._MESOS,
            "intrus": CT._INTRUS, "series_dib": CT._SERIES_DIB, "animals": [x for x in ns["DIBUIXOS"] if not x[0].startswith("data:")][:40],
            "calcul": [k for k in ns["CALCUL_ALL"] if k != "Piràmide"], "lletra": lletra,
            # joc de Càlcul mental i Repte
            "calcul_tots": ns["CALCUL_ALL"], "calcul_noms": {k: l.capitalize() for l, k in ns["CALCUL_KINDS"]}, "ajuda": ajuda}


def literal(nom):          # constants d'app.py que són més avall del que carrega generador()
    return next(ast.literal_eval(n.value) for n in ast.parse((ARREL / "app.py").read_text(encoding="utf-8")).body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == nom)


def text_portada():          # el mateix que nova_cara() d'app.py envia al joc
    import concurs_temes as CT
    from kahoot_textos import generador
    ns = generador(); imgs, fins = literal("IMG_BLOC"), ns["NOU_FINS"]
    p = {"blocs": [{"id": b, "nom": nom, "desc": desc, "img": imgs[b], "nou_fins": str(fins.get(b, ""))} for _, nom, b, desc in ns["BLOCKS"] + literal("BLOCS_NOUS")],
         "calcul_tipus": [[k, l.capitalize()] for l, k in ns["CALCUL_KINDS"]],
         "categories": [{"id": c, "nom": nom.split(" ", 1)[1], "img": f"cat_{c}", "temes": [{"id": t, "nom": l} for t, l in CT.temes_de(c)]} for c, nom in CT.CATEGORIES],
         "nivells": [d for d, _ in ns["DIFFS"]], "n_preguntes": ns["CONCURS_N"], "segons": ns["CONCURS_SEGONS"]}
    return "/* Generat per eines/exporta_kahoot.py a partir d'app.py i concurs_temes.py. No l'editis a mà. */\nwindow.PD = " + json.dumps(p, ensure_ascii=False, indent=1) + ";\n"


def text():
    linies = ",\n".join(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in dades().items())
    return "/* Generat per eines/exporta_kahoot.py a partir de concurs_temes.py i temes_extra/. No l'editis a mà. */\nwindow.KD = {\n" + linies + "\n};\n"


if __name__ == "__main__":
    t = text()
    if "comprova" in sys.argv:
        assert PORTADA.exists() and PORTADA.read_text(encoding="utf-8") == text_portada(), "portada_dades.js no està al dia: python3 eines/exporta_kahoot.py"
        assert SORTIDA.exists() and SORTIDA.read_text(encoding="utf-8") == t, "kahoot_dades.js no està al dia: python3 eines/exporta_kahoot.py"
    else:
        SORTIDA.write_text(t, encoding="utf-8"); PORTADA.write_text(text_portada(), encoding="utf-8")
    print("kahoot_dades.js:", sum(1 for v in dades() if "|" not in v), "llistes,", len(t.encode()) // 1024, "KB")
