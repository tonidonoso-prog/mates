"""Passa els temes del KAHOOT que són llistes (concurs_temes.py i temes_extra/) a web/juego/kahoot_dades.js, perquè el mòbil en faci les
preguntes sense servidor (kahoot_preguntes.js). La font és SEMPRE Python: el Kahoot en grup i les barreges el fan servir.

    python3 eines/exporta_kahoot.py              escriu el fitxer
    python3 eines/exporta_kahoot.py comprova     falla si no està al dia (ho fa tests/test_kahoot_js.py)

Formes:  b = banc    [nivell, emoji, pregunta, bona, enganyoses...]
         t = taula   valors + [nivell, emoji, pregunta, bona]; les enganyoses són els altres valors
         g = grups   [pregunta o null, membres]; les enganyoses són d'altres grups
         m = barreja de dos temes: [base, extra, probabilitat de l'extra]
"""
import json
import pathlib
import sys

ARREL = pathlib.Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "web" / "juego" / "kahoot_dades.js"
sys.path.insert(0, str(ARREL))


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
    return d


def text():
    linies = ",\n".join(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in dades().items())
    return "/* Generat per eines/exporta_kahoot.py a partir de concurs_temes.py i temes_extra/. No l'editis a mà. */\nwindow.KD = {\n" + linies + "\n};\n"


if __name__ == "__main__":
    t = text()
    if "comprova" in sys.argv:
        assert SORTIDA.exists() and SORTIDA.read_text(encoding="utf-8") == t, "kahoot_dades.js no està al dia: python3 eines/exporta_kahoot.py"
    else:
        SORTIDA.write_text(t, encoding="utf-8")
    print("kahoot_dades.js:", sum(1 for v in dades() if "|" not in v), "llistes,", len(t.encode()) // 1024, "KB")
