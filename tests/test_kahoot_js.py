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
import exporta_kahoot  # noqa: E402
from kahoot_textos import generador  # noqa: E402

N = 6000
JS = """globalThis.btoa = globalThis.btoa || ((s) => Buffer.from(s, 'binary').toString('base64'));
const m = {}; globalThis.localStorage = { getItem: (k) => m[k] || null, setItem: (k, v) => { m[k] = v; } };
globalThis.window = globalThis; require('./web/juego/kahoot_dades.js'); require('./web/juego/veu_kahoot.js'); require('./web/juego/kahoot_preguntes.js');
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

# ---- les llistes: el fitxer al dia, les mateixes preguntes a cada nivell, amb la mateixa freqüència, i cap enganyosa que no toqui
assert exporta_kahoot.SORTIDA.read_text(encoding="utf-8") == exporta_kahoot.text(), "torna a passar eines/exporta_kahoot.py"
d = exporta_kahoot.dades(); llistes = [t for t in d if "|" not in t and any(t == x for x, _, _ in ns["CT"].TEMES)]
M = 5000
JS2 = JS[:JS.index("const [tema, N]")] + """const N = +process.argv[2], out = {};
for (const t of JSON.parse(process.argv[1])) { if (!KP.te(t)) throw t; for (const d of ['Fàcil', 'Normal', 'Difícil']) out[t + '|' + d] = Array.from({ length: N }, () => { const p = KP.pregunta(t, d); return [p.text, p.emoji, p.correcta, ...p.opcions]; }); }
process.stdout.write(JSON.stringify(out));"""
js = json.loads(subprocess.run(["node", "-e", JS2, json.dumps(llistes), str(M)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)


def permeses(x, out):          # {(pregunta, emoji, bona): enganyoses possibles}, llegit de les dades de Python
    if x[0] == "m":
        permeses(d[x[1]], out); permeses(d[x[2]], out)
    elif x[0] == "b":
        for _, e, p, b, *f in x[1]:
            out[p.upper(), e, b.upper()] |= {v.upper() for v in f}
    elif x[0] == "t":
        for _, e, p, b in x[2]:
            out[p.upper(), e, b.upper()] |= {v.upper() for v in x[1]}
    else:
        for p, xs in x[1]:
            for b in xs if p else ():
                out[p.upper(), "", b.upper()] |= {v.upper() for q_, ys in x[1] if ys is not xs for v in ys}
    return out


tot = 0
for t in llistes:
    ok = permeses(d[t], collections.defaultdict(set))
    for diff in ("Fàcil", "Normal", "Difícil"):
        a = collections.Counter()
        for _ in range(M):
            q = ns["CT"].pregunta(t, diff); a[q["text"], q["emoji"], q["opcions"][q["correcta"]]] += 1
        b = collections.Counter()
        for text, emoji, c, *o in js[f"{t}|{diff}"]:
            k = (text, emoji, o[c]); b[k] += 1
            assert len(set(o)) == 4 and set(o) - {o[c]} <= ok[k], (t, diff, text, o)
        for k in set(a) ^ set(b):          # només pot faltar per atzar una pregunta molt poc freqüent
            assert a[k] + b[k] <= 9, (t, diff, k, a[k], b[k])
        pitjor = max(abs(a[k] - b[k]) / (a[k] + b[k]) ** .5 for k in set(a) | set(b)); assert pitjor < 6, (t, diff, pitjor)
        tot += len(b)
print(len(llistes), "llistes,", tot, "preguntes possibles (sumant nivells), iguals a Python i al mòbil")
print("KAHOOT JS OK")
