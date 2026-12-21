"""ESCOLTA els MP3 gravats i diu què s'hi entén (reconeixement de veu local, faster-whisper; res no surt de l'ordinador).
Que el fitxer existeixi no vol dir que digui la paraula: el 21 des 2026 «bed» era un balbuceig de 2 segons i cap prova ho veia.

    python3 eines/escolta_veu.py [ca] [curtes] [model]      (model per defecte: medium)

Una paraula sola és difícil fins i tot per al reconeixedor, i per això l'escolta de dues maneres: sola i repetida tres cops.
Dona per bona la que s'entén en alguna de les dues; la resta surt a la llista per escoltar-la o regravar-la.
"""
import difflib
import json
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

os.nice(15)          # 2 fils i prioritat baixa: amb 8 fils va saturar el Mac del Toni gairebé 3 hores (21 des 2026)
CA = "ca" in sys.argv[1:]
CURTES = "curtes" in sys.argv[1:]          # només paraules i expressions de fins a 3 mots (les que balbucejaven)
MODEL = next((a for a in sys.argv[1:] if a not in ("ca", "curtes")), "medium")
ARREL = pathlib.Path(__file__).resolve().parent.parent / "web" / "juego" / ("veu_ca" if CA else "veu")
mapa = json.loads(re.search(r"window\.\w+ = (\{.*\});", (ARREL / "veu.js").read_text(), re.S).group(1))
if CURTES:
    mapa = {k: v for k, v in mapa.items() if len(k.split()) <= 3}
m = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=2)
NUM = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten"}


def net(t):
    t = re.sub(r"[^\w' ]", " ", t.lower().replace("’", "'"))
    return " ".join(NUM.get(x, x) if not CA else x for x in t.replace("'", "").split())


def sent(au):
    seg, _ = m.transcribe(au, language="ca" if CA else "en", beam_size=5, condition_on_previous_text=False)
    return net(" ".join(s.text for s in seg))


dub, llargs = [], []
for i, (k, nom) in enumerate(mapa.items(), 1):
    if i % 50 == 0:
        print(f"... {i} de {len(mapa)}", flush=True)
    au = decode_audio(str(ARREL / f"{nom}.mp3"))
    d, vol, un = len(au) / 16000, net(k), len(k.split()) <= 3
    t = sent(au)
    igual = difflib.SequenceMatcher(None, t.replace(" ", ""), vol.replace(" ", "")).ratio()
    if un and igual < 1:
        sil = np.zeros(8000, dtype=np.float32)
        t3 = sent(np.concatenate([au, sil, au, sil, au]))
        if vol.replace(" ", "") in t3.replace(" ", ""):
            igual = 1
        t = f"{t} / {t3}"
    if d > 0.8 + 0.12 * len(k):
        llargs.append((k, round(d, 2)))
    if igual < (1 if un else .85):
        dub.append((round(igual, 2), k, t[:70], round(d, 2)))
        print("dubtós:", dub[-1], flush=True)          # a mesura que surt: si s'atura, no es perd la feina
dub.sort()
print(f"{len(mapa)} MP3 escoltats · {len(dub)} dubtosos · {len(llargs)} massa llargs {llargs}")
for x in dub:
    print(x)
