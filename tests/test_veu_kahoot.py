"""Totes les preguntes del Kahoot en solitari tenen veu gravada: genera milers de preguntes i comprova que cada tros té el seu MP3.

    python3 tests/test_veu_kahoot.py
"""
import json
import random
import re
import subprocess
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL / "eines"))
from kahoot_textos import generador, lletra  # noqa: E402

assert [lletra(n) for n in (0, 1, 16, 21, 22, 35, 100, 101, 342, 1000, 1492, 2000)] == [
    "zero", "u", "setze", "vint-i-u", "vint-i-dos", "trenta-cinc", "cent", "cent u", "tres-cents quaranta-dos", "mil", "mil quatre-cents noranta-dos", "dos mil"]
assert lletra(22, "f") == "vint-i-dues" and lletra(21, "m") == "vint-i-un" and lletra(102, "f") == "cent dues"
q = lambda t, *o: {"text": t, "opcions": list(o), "correcta": 0}
def frases(p):
    js = 'globalThis.VEUK={sencers:[]};require("./web/juego/veu_kahoot.js");console.log(JSON.stringify(VK.frases(JSON.parse(process.argv[1]))))'
    return json.loads(subprocess.run(["node", "-e", js, json.dumps(p)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)
assert frases(q("HI HA 9 POMES A LA CISTELLA I ENS EN MENGEM 8. QUANTES EN QUEDEN?", "1", "2", "22"))[1:] == [["#1f"], ["#2f"], ["#22f"]]
assert frases(q("EN UN ARBRE HI HA 9 OCELLS I SE'N VAN 8. QUANTS EN QUEDEN?", "1", "2"))[1:] == [["#1m"], ["#2"]]
assert frases(q("7 + 5 = ?", "1", "12")) == [["#7", "ca:més", "#5", "ca:quant fa?"], ["#1"], ["#12"]]
assert frases(q("QUIN ÉS EL DOBLE D'11?", "22"))[0] == ["ca:quin és el doble d'11?"]
random.seed()
ns = generador(); qs = [ns["concurs_pregunta"](t, d) for t, _, _ in ns["CT"].TEMES for d in ns["CT"].NIVELLS for _ in range(400)]
sencers = re.search(r'"sencers":(\[.*?\])', (ARREL / "web/juego/veu_k/index.js").read_text()).group(1)
claus = json.loads(subprocess.run(["node", "eines/claus_kahoot.js", sencers], input=json.dumps(qs), cwd=ARREL, capture_output=True, text=True, check=True).stdout)
falten = [k for k, f in claus if not (ARREL / "web/juego" / f).is_file()]
print(len(qs), "preguntes,", len(claus), "trossos,", len(falten), "sense MP3", falten[:20])
assert not falten, "torna a passar eines/grava_kahoot.py"
print("VEU KAHOOT OK")
