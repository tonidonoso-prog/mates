"""Els temes del Kahoot que es fan al mòbil (web/juego/kahoot_preguntes.js) donen EXACTAMENT les mateixes preguntes que Python.

    python3 tests/test_kahoot_js.py
"""
import collections
import json
import subprocess
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL / "eines"))
from kahoot_textos import generador  # noqa: E402

N = 6000
JS = """globalThis.btoa = globalThis.btoa || ((s) => Buffer.from(s, 'binary').toString('base64'));
const m = {}; globalThis.localStorage = { getItem: (k) => m[k] || null, setItem: (k, v) => { m[k] = v; } };
require('./web/juego/veu_kahoot.js'); require('./web/juego/kahoot_preguntes.js');
const [tema, N] = [process.argv[1], +process.argv[2]], out = {};
for (const d of ['Fàcil', 'Normal', 'Difícil']) out[d] = Array.from({ length: N }, () => KP.pregunta(tema, d));
out.partides = Array.from({ length: 6 }, () => KP.partida(tema, 'Difícil', 10).map((p) => p.emoji));
console.log(JSON.stringify(out));"""
ns = generador()


def clau(q):
    return q["text"], q["emoji"], tuple(sorted(q["opcions"])), q["opcions"][q["correcta"]]


for tema, quantes in (("rellotge", (12, 24, 48)),):
    js = json.loads(subprocess.run(["node", "-e", JS, tema, str(N)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)
    for diff, q_ in zip(("Fàcil", "Normal", "Difícil"), quantes):
        a = collections.Counter(clau(ns["concurs_pregunta"](tema, diff)) for _ in range(N)); b = collections.Counter(map(clau, js[diff]))
        assert set(a) == set(b) and len(a) == q_, (tema, diff, len(a), len(b), list(set(a) ^ set(b))[:2])
        pitjor = max(abs(a[k] - b[k]) / (a[k] + b[k]) ** .5 for k in a)
        assert pitjor < 5, (tema, diff, "una pregunta surt molt més en un costat", pitjor)
        llocs = collections.Counter(q["correcta"] for q in js[diff]); assert min(llocs.values()) > N / 4 * .85, llocs
        print(tema, diff, len(a), "preguntes possibles, iguals a Python i al mòbil")
    p = js["partides"]; assert all(len(set(x)) == 10 for x in p), "una partida repeteix pregunta"
    assert len(set(sum(p[:4], []))) == 40, "les 4 primeres partides no han de repetir res"
print("KAHOOT JS OK")
