"""Els temes del Kahoot que es fan al mòbil (web/juego/kahoot_preguntes.js) donen EXACTAMENT les mateixes preguntes que Python.

    python3 tests/test_kahoot_js.py [llistes | codi | barreges | exercicis]      sense res, tot; les parts es poden passar alhora
"""
import bisect
import collections
import json
import re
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
ns = generador(); PARTS = sys.argv[1:] or ["llistes", "codi", "barreges", "exercicis"]; assert set(PARTS) <= {"llistes", "codi", "barreges", "exercicis"}, PARTS


def clau(q):
    return q["text"], q["emoji"], tuple(sorted(q["opcions"])), q["opcions"][q["correcta"]]


for tema, quantes in (("rellotge", (12, 24, 48)),) if "llistes" in PARTS else ():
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
assert exporta_kahoot.PORTADA.read_text(encoding="utf-8") == exporta_kahoot.text_portada(), "torna a passar eines/exporta_kahoot.py"
d = exporta_kahoot.dades(); llistes = [t for t in d if "|" not in t and any(t == x for x, _, _ in ns["CT"].TEMES)]
M = 5000
JS2 = JS[:JS.index("const [tema, N]")] + """const N = +process.argv[2], out = {};
for (const t of JSON.parse(process.argv[1])) { if (!KP.te(t)) throw t; for (const d of ['Fàcil', 'Normal', 'Difícil']) out[t + '|' + d] = Array.from({ length: N }, () => { const p = KP.pregunta(t, d); return [p.text, p.emoji, p.correcta, ...p.opcions]; }); }
process.stdout.write(JSON.stringify(out));"""
js = json.loads(subprocess.run(["node", "-e", JS2, json.dumps(llistes if "llistes" in PARTS else []), str(M)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)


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
for t in llistes if "llistes" in PARTS else ():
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
if "llistes" in PARTS:
    print(len(llistes), "llistes,", tot, "preguntes possibles (sumant nivells), iguals a Python i al mòbil")

# ---- els temes amb codi i les barreges. Dues proves: (1) la bona es torna a calcular aquí, només llegint l'enunciat, i cap enganyosa val;
# (2) les preguntes surten amb les mateixes freqüències que a Python: enunciats, números, resposta i distància de les enganyoses.
CT = ns["CT"]; cx = d["|codi"]; codi = [t for t, _, _ in CT.TEMES if t not in d and t != "rellotge"]
barreges = ["barreja"] + ["barreja_" + c for c, _ in CT.CATEGORIES]
assert len(codi) + len(llistes) + 1 == len(CT.TEMES), "algun tema no es fa al mòbil"
toca = (codi if "codi" in PARTS else []) + (barreges if "barreges" in PARTS else [])
js = json.loads(subprocess.run(["node", "-e", JS2, json.dumps(toca), str(M)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)
xif = lambda t: [int(x) for x in re.findall(r"\d+", t)]
cent = lambda t: sum(int(e) * 100 + int(c or 0) for e, c in re.findall(r"(\d+)(?:,(\d\d))? €", t)) + sum(int(x) for x in re.findall(r"(\d+) CÈNTIMS", t))
up = lambda v: [x.upper() for x in v]
DIES, MESOS = up(cx["dies"]), up(cx["mesos"]); GRUP = {x.upper(): g for g, xs in cx["intrus"].items() for x in xs}
ANIMAL = dict(cx["animals"]); EN = {n: x.upper() for n, x in [*enumerate(cx["en_num"]), *cx["en_desenes"]]}
PARAULES = {x for ws in ns["PENJAT_PARAULES"].values() for x in ws} | {x for ws in ns["SOPA_WORDS"].values() for x in ws} | ns["CONCURS_PARAULES_COMUNES"] | ns["CONCURS_PARAULES_LLETGES"]


def valen(t, text, e, o):
    """Les opcions que responen bé la pregunta (n'hi ha d'haver exactament una)."""
    n = xif(text)
    if t in ("sumes", "restes", "taules"):
        r = eval(text[:-4].replace("×", "*"))
    elif t == "calcul":
        if "?" in text and "=" in text:
            a, b = text.replace("×", "*").split("="); return [v for v in o if eval(a.replace("?", v)) == eval(b.replace("?", v))]
        r = (2 * n[0] if "DOBLE" in text else n[0] / 2 if "MEITAT" in text else n[0] / n[1] if "REPARTEIX" in text else n[0] // 10 if "DESENES" in text else n[0] + n[1] if "GUANYES" in text
             else n[0] * n[1] if "CAIXES" in text else n[0] - n[1] if "CROMOS" in text or "AUTOBÚS" in text else sum(n) if "+" in text else 2 * n[2] - n[1])
    elif t == "dobles":
        r = n[0] * 2 if "DOBLE" in text else n[0] / 2
    elif t == "comptar":
        r = sum(e.count(x) for x in cx["coses"])
    elif t == "mesgran":
        r = (max if "GRAN" in text else min)(map(int, o))
    elif t == "abansdespres":
        r = n[0] + (10 if "+" in text else -10 if "−" in text else 1 if "DESPRÉS" in text else -1)
    elif t == "desenes":
        r = n[0] // (100 if "CENTENES" in text else 10 if "DESENES" in text else 1) % 10
    elif t == "monedes":
        return [v for v in o if cent(v) == cent(text)]
    elif t == "series":
        assert n[1] - n[0] == n[2] - n[1] == n[3] - n[2]; r = 2 * n[3] - n[2]
    elif t == "problemes":
        x = re.search(r"(\d) (?:RODES|POTES|MITJONS)|AMB (\d+)", text)
        r = n[0] * n[1] if x else n[0] - n[1] if "QUEDEN" in text else n[0] + n[1]
    elif t == "parells":
        return [v for v in o if int(v) % 2 == ("SENAR" in text)]
    elif t == "abecedari":
        if "DICCIONARI" in text:
            return [min(o)]
        ara = e.replace("?", "").replace("→", "").strip(); assert e.startswith("?") == ("ABANS" in text)
        return [chr(ord(ara) + (1 if "DESPRÉS" in text else -1))]
    elif t == "en_numeros":
        return [EN[int(e)]] if e else [str(k) for k, x in EN.items() if f"«{x}»" in text]
    elif t in ("dies", "mesos"):
        fix = [b.upper() for _, _, p, b, *_ in d[t + "|b"][1] if p.upper() == text]
        if fix:
            return fix
        cua = DIES if t == "dies" else MESOS; ara = re.search(r"SI AVUI ÉS (\w+)", text) or re.search(r"QUIN MES (?:VA|ÉS DOS MESOS) \w+ (?:DE |D')(\w+)", text)
        s = (2 if "PASSAT" in text else 1 if "DEMÀ" in text else -2 if "ABANS-D'AHIR" in text else -1) if t == "dies" else (2 if "DOS MESOS" in text else 1) * (1 if "DESPRÉS" in text else -1)
        return [cua[(cua.index(ara[1]) + s) % len(cua)]]
    elif t == "intrus":
        g = collections.Counter(GRUP[v] for v in o); return [v for v in o if g[GRUP[v]] == 1]
    elif t == "series_dib":
        s = e.split()[:-1]; bones = [p for p in (2, 3, 4) if len(s) >= 2 * p and all(s[i] == s[i - p] for i in range(p, len(s)))]
        return [s[-bones[0]]]
    elif t == "animals":
        return [ANIMAL[e]]
    elif t == "lletra":
        w = re.search(r"\?  (.+)  \(", text)[1].replace(" ", ""); return [v for v in o if w.replace("_", v) in PARAULES]
    return [v for v in o if int(v) == r]


def trets(text, e, o, bona):
    """(coses que es compten, números que es comparen per distribució)"""
    pl = re.sub(r"\d+", "#", text); n = xif(text); compta = [pl, (pl, bona), (pl, e)] + [(pl, i, x) for i, x in enumerate(n)]; mides = [(pl + str(i), x) for i, x in enumerate(n)]
    if len(n) > 1:
        compta.append((pl, "unitats", n[0] % 10, n[1] % 10)); mides.append((pl + "a-b", n[0] - n[1])); mides.append((pl + "a+b", n[0] + n[1]))
    if all(re.fullmatch(r"\d+", v) for v in o):
        mides.append((pl + "bona", int(bona))); compta += [(pl, "dif", int(v) - int(bona)) for v in o if v != bona]; mides += [(pl + "dif", int(v) - int(bona)) for v in o if v != bona]
    else:
        compta += [(pl, bona, v) for v in o if v != bona] + [(pl, "falsa", v) for v in o if v != bona]
    return compta, mides


def ks(x, y):
    x.sort(); y.sort(); return max(abs(bisect.bisect_right(x, v) / len(x) - bisect.bisect_right(y, v) / len(y)) for v in {*x, *y}) * (len(x) * len(y) / (len(x) + len(y))) ** .5


for t in toca:
    linia = []
    for diff in CT.NIVELLS:
        a, b, xa, xb = collections.Counter(), collections.Counter(), collections.defaultdict(list), collections.defaultdict(list)
        py = []
        while len(py) < M:
            q = ns["concurs_pregunta"](t, diff)
            if len(set(q["opcions"])) == 4:
                py.append((q["text"], q["emoji"], q["correcta"], *q["opcions"]))
        llocs = collections.Counter(q[2] for q in js[f"{t}|{diff}"]); assert min(llocs[i] for i in range(4)) > M / 4 * .85, (t, diff, llocs)
        for qs, cc, xx in ((py, a, xa), (js[f"{t}|{diff}"], b, xb)):
            for text, e, c, *o in qs:
                assert len(set(o)) == 4 and "undefined" not in text + e + "".join(o) and "NAN" not in text.split() + o, (t, diff, text, o)
                if t in codi:
                    assert valen(t, text, e, o) == [o[c]], (t, diff, "la bona no és l'única que val", text, e, o, o[c], valen(t, text, e, o))
                u, v = trets(text, e, o, o[c]); cc.update(u)
                for k, x in v:
                    xx[k].append(x)
        pitjor = max(((abs(a[k] - b[k]) / (a[k] + b[k]) ** .5, k) for k in set(a) | set(b)), key=lambda x: x[0]); assert pitjor[0] < 6, (t, diff, pitjor)
        k_ = max(((ks(xa[k], xb[k]), k) for k in set(xa) | set(xb) if len(xa[k]) + len(xb[k]) > 100), default=(0, ""), key=lambda x: x[0]); assert k_[0] < 2.7, (t, diff, "números amb una altra distribució", k_)
        linia.append(f"{pitjor[0]:.1f}/{k_[0]:.1f}")
    print(t, "bona recalculada i" if t in codi else "", "mateixes freqüències que Python:", " ".join(linia))

# ---- Mates, Càlcul mental i Repte: cada exercici, el mateix que faria app.py, i la resposta tornada a calcular
if "exercicis" in PARTS:
    JS3 = JS[:JS.index("const [tema, N]")] + """const N = +process.argv[1], out = {}, lots = {};
for (const [j, op] of JSON.parse(process.argv[2])) for (const d of ['Fàcil', 'Normal', 'Difícil']) { const k = [j, op, d].join('|');
  out[k] = Array.from({ length: N }, () => EX.exercici(j, op, d)); lots[k] = Array.from({ length: 40 }, () => EX.lot(j, op, d)); }
process.stdout.write(JSON.stringify([out, lots]));"""
    OPS_, KINDS = [m for _, m, _ in ns["OPS"]], [k for _, k in ns["CALCUL_KINDS"]]
    jocs = [("Mates", o) for o in OPS_] + [("Calcul", k) for k in KINDS] + [("Repte", "")]
    out, lots = json.loads(subprocess.run(["node", "-e", JS3, str(M), json.dumps(jocs)], cwd=ARREL, capture_output=True, text=True, check=True).stdout)
    noms, ajuda = cx["calcul_noms"], cx["ajuda"]; assert set(ajuda) == set(ns["CALCUL_ALL"])

    def d_app(joc, op, diff):          # com l'acció «lot» d'app.py
        if joc == "Mates" or joc == "Repte" and ns["random"].random() < .5:
            o = op or ns["random"].choice(OPS_); return [*ns["make_math"](diff, o), None, op or "Càlcul", ""]
        k = op if op and op != "Tots" else ns["random"].choice(ns["CALCUL_ALL"]); return [*ns["make_calcul"](diff, k), noms[k], ajuda[k]]

    def resposta(text, dib):
        if dib:
            v = [int(x) for x in re.findall(r"'brick'>(\d+)<", dib)]
            assert dib == ns["_pyramid_html"](v); return v[0] + v[1] if len(v) == 2 else v[0] + 2 * v[1] + v[2]
        if re.fullmatch(r"\d+ [-+x] \d+", text):
            return eval(text.replace("x", "*"))
        return None
    for joc, op in jocs:
        linia = []
        for diff in CT.NIVELLS:
            k = f"{joc}|{op}|{diff}"; a, b, xa, xb = collections.Counter(), collections.Counter(), collections.defaultdict(list), collections.defaultdict(list)
            for qs, cc, xx in (([d_app(joc, op, diff) for _ in range(M)], a, xa), (out[k], b, xb)):
                for text, bona, dib, tipus, aj in qs:
                    r = resposta(text, dib)
                    if r is None:
                        assert valen("calcul", text.replace("x", "*"), "", [str(bona), str(bona + 1), str(bona - 1)]) == [str(bona)], (k, text, bona)
                    else:
                        assert r == bona, (k, text, bona)
                    assert isinstance(bona, int) and 0 < bona < 100000, (k, text, bona)          # el teclat no té signe ni coma i hi caben 5 xifres
                    t_ = text + re.sub(r"<[^>]*>", " ", dib or ""); u, v = trets(t_, "", [str(bona)], str(bona)); cc.update([*u, (tipus, aj)])
                    for n_, x in v:
                        xx[n_].append(x)
            pitjor = max(((abs(a[i] - b[i]) / (a[i] + b[i]) ** .5, i) for i in set(a) | set(b)), key=lambda x: x[0]); assert pitjor[0] < 6, (k, pitjor)
            k_ = max(((ks(xa[i], xb[i]), i) for i in set(xa) | set(xb) if len(xa[i]) + len(xb[i]) > 100), default=(0, ""), key=lambda x: x[0]); assert k_[0] < 2.7, (k, k_)
            linia.append(f"{pitjor[0]:.1f}/{k_[0]:.1f}")
            for l in lots[k]:
                c = [p[0] + (p[2] or "") for p in l]; assert len(l) == (10 if joc == "Repte" else 20) and all(c[i] not in c[max(0, i - 5):i] for i in range(len(c))), (k, "exercici repetit", c)
        print(joc, op, "resposta recalculada i mateixes freqüències que Python:", " ".join(linia))

# ---- cada tros de les preguntes fetes al mòbil té el seu MP3
qs = [{"text": q[0], "emoji": q[1], "correcta": q[2], "opcions": q[3:]} for k, v in js.items() for q in v[:1500]]
sencers = re.search(r'"sencers":(\[.*?\])', (ARREL / "web/juego/veu_k/index.js").read_text()).group(1)
claus = json.loads(subprocess.run(["node", "eines/claus_kahoot.js", sencers], input=json.dumps(qs), cwd=ARREL, capture_output=True, text=True, check=True).stdout)
falten = [k for k, f in claus if not (ARREL / "web/juego" / f).is_file()]; assert not falten, ("sense MP3", falten[:20])
print(len(toca), "temes amb codi o barreges;", len(claus), "trossos de veu, tots gravats")
print("KAHOOT JS OK")
