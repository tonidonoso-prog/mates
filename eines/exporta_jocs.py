"""Passa les dades dels jocs (paraules, dibuixos, nivells) de app.py a web/juego/jocs_dades.js, que és el que llegeix la cara nova.
La font és SEMPRE app.py: el Kahoot i la cara d'abans (?antic=1) també fan servir aquestes llistes.

    python3 eines/exporta_jocs.py              escriu el fitxer
    python3 eines/exporta_jocs.py comprova     falla si el fitxer no està al dia (ho fan servir els tests)
"""
import ast
import json
import pathlib
import re
import sys

ARREL = pathlib.Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "web" / "juego" / "jocs_dades.js"
NOMS = ["ABECEDARI", "NUMEROS", "LECTURA_WORDS", "LECTURA_RITME", "SOPA_WORDS", "SOPA_CFG", "SOPA_FARCIT", "MEMORY_SETS",
        "MEMORY_CFG", "DIBUIXOS", "PENJAT_PARAULES", "PENJAT_CFG", "GOLUT_CFG"]


def de_o_d(p):          # la mateixa regla que app.py
    if p.upper().startswith(("IO", "IU", "HI", "UA", "UE", "UI")):
        return f"de {p.lower()}"
    return (f"d'{p.lower()}" if p[0].upper() in "AEIOUÀÈÉÍÒÓÚH" else f"de {p.lower()}")


def dades():
    d = {}
    for n in ast.parse((ARREL / "app.py").read_text()).body:
        nom = getattr(n.targets[0], "id", "") if isinstance(n, ast.Assign) else ""
        if nom in NOMS and nom not in d:
            d[nom] = ast.literal_eval(n.value)
    assert set(d) == set(NOMS), set(NOMS) - set(d)
    d["ABECEDARI"] = [[g, p, e, f"Lletra {v}, {de_o_d(p)}."] for g, p, e, v in d["ABECEDARI"]]
    d["NUMEROS"] = [[g, p, e, "Número zero. Cap poma." if g == "0" else f"Número {v}. {'Una poma' if g == '1' else ('Dues' if g == '2' else v.capitalize()) + ' pomes'}."]
                    for g, p, e, v in d["NUMEROS"]]
    fitxer = lambda e: "dibuixos_svg/" + "-".join(f"{ord(c):04X}" for c in e if ord(c) != 0xFE0F) + ".svg"
    propis = [["dibuixos/" + f.name, f.stem.replace("_", " ").replace("-", " ").upper()]
              for f in sorted((ARREL / "web" / "juego" / "dibuixos").iterdir()) if f.suffix.lower() in (".png", ".jpg", ".jpeg")]
    d["DIBUIXOS"] = propis + [[fitxer(e), nom] for e, nom in d["DIBUIXOS"]]
    propi = lambda t: t[0] + re.sub(r"noel|nadal|sant martí", lambda m: m[0].title(), t[1:].lower())
    d["DIBUIXOS"] = [[f, propi(nom)] for f, nom in d["DIBUIXOS"]]
    falten = [f for f, _ in d["DIBUIXOS"] if not (ARREL / "web" / "juego" / f).is_file()]
    assert not falten, falten
    return d


txt = ("/* Generat per eines/exporta_jocs.py a partir de app.py. No ho editis a mà. */\nwindow.JOCS = "
       + json.dumps(dades(), ensure_ascii=False, separators=(",", ":")) + ";\n")
if "comprova" in sys.argv:
    assert SORTIDA.read_text() == txt, "jocs_dades.js no està al dia: python3 eines/exporta_jocs.py"
    print("jocs_dades.js al dia")
else:
    SORTIDA.write_text(txt)
    print(f"{SORTIDA.name}: {len(txt) // 1024} KB")
