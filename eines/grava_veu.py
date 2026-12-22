"""Grava en MP3 tot el que el joc diu en veu alta. Anglès (per defecte) o català (2n argument «ca», per a «Contes per llegir»).

    <python amb piper-tts> eines/grava_veu.py <model ca_ES-....onnx> ca     -> web/juego/veu_ca/ i window.VEU_CA

Anglès: grava tot el que el joc d'anglès diu en veu alta, amb la veu britànica «Cori» de Piper
(veu de domini públic, LibriVox; Piper és MIT). Així sona igual a tots els mòbils i no depèn de la veu del telèfon.

    <python amb piper-tts> eines/grava_veu.py <model en_GB-cori-high.onnx>

Paraules soltes i expressions curtes: Piper sol amb «bed.» es posa a balbucejar (el Toni: «habla en suajili, se inventa las
palabras»; 21 des 2026). Es graven DINS d'una frase («The word is, bed.») i es retalla la paraula amb els temps exactes de cada
fonema (cal `pip install onnx`). Després, SEMPRE: eines/escolta_veu.py, que escolta els MP3 i diu què s'hi entén.

Només grava el que falta (si canvies una frase, torna'l a passar) i esborra els fitxers que ja no fan servir.
Escriu web/juego/veu/*.mp3 i el mapa web/juego/veu/veu.js (text -> fitxer). El model (114 MB) NO va al repo.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import wave

import piper_2fils  # noqa: F401  (abans de piper: 2 fils i prioritat baixa)
import numpy as np
from piper import PiperVoice, SynthesisConfig

ARREL = pathlib.Path(__file__).resolve().parent.parent
CA = len(sys.argv) > 2 and sys.argv[2] == "ca"
VEU = ARREL / "web" / "juego" / ("veu_ca" if CA else "veu")
VEU.mkdir(exist_ok=True)

textos = [json.loads(l) for l in subprocess.run(["node", str(ARREL / "eines" / ("textos_veu_ca.js" if CA else "textos_veu.js"))], capture_output=True, text=True, check=True).stdout.splitlines()]
veu = PiperVoice.load(sys.argv[1], include_alignments=not CA)
config = SynthesisConfig(length_scale=1.12)          # una mica més a poc a poc: és per a nens que comencen
mapa, nous = {}, 0


def curt(t):
    """Text massa curt perquè Piper el digui bé tot sol (en català la veu Ona no té aquest problema: mesurat)."""
    return not CA and len(t.split()) <= 3 and not any(c in t[:-1] for c in ".!?")


def grava_curt(text, wf):
    if text[-1] not in ".!?":
        text += "."
    cfg = SynthesisConfig(length_scale=1.12, noise_scale=0.33, noise_w_scale=0.3)      # menys atzar: dicció estable
    tros = list(veu.synthesize("The word is, " + text, cfg, include_alignments=True))
    assert len(tros) == 1 and tros[0].phoneme_alignments, text
    au, ini, trobada = tros[0].audio_int16_array, 0, False
    for a in tros[0].phoneme_alignments:
        ini += a.num_samples
        if a.phoneme == ",":
            trobada = True
            break
    assert trobada, text
    # el tall cau dins la pausa de la coma: el punt més silenciós dels 120 ms del voltant
    sr = tros[0].sample_rate
    fin, pas = int(sr * .02), int(sr * .005)
    cands = range(max(0, ini - int(sr * .12)), ini + 1, pas)
    tall = min(cands, key=lambda i: float(np.abs(au[i:i + fin].astype(float)).mean()))
    paraula = au[tall:].astype(float)
    n = int(sr * .008)
    paraula[:n] *= np.linspace(0, 1, n)
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes(paraula.astype(np.int16).tobytes())


for t in textos:
    # les curtes porten un altre nom de fitxer que abans: així cap mòbil es queda la gravació dolenta desada
    nom = hashlib.sha1((("frase:" if curt(t["text"]) else "") + t["clau"]).encode()).hexdigest()[:10]
    mapa[t["clau"]] = nom
    mp3 = VEU / f"{nom}.mp3"
    if mp3.exists():
        continue
    text = t["text"] if len(t["text"].split()) > 1 or t["text"][-1] in ".!?" else t["text"] + "."   # una paraula sola, amb to de final
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as wf:
            if curt(t["text"]):
                grava_curt(t["text"], wf)
            else:
                veu.synthesize_wav(text, wf, syn_config=config)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp.name, "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.12",
                        "-ac", "1", "-ar", "22050", "-b:a", "40k", str(mp3)], check=True)
    nous += 1
sobrers = [p for p in VEU.glob("*.mp3") if p.stem not in set(mapa.values())]
for p in sobrers:
    p.unlink()
(VEU / "veu.js").write_text(f"/* Generat per eines/grava_veu.py: text en {'català' if CA else 'anglès'} (clau) -> fitxer MP3 d'aquesta carpeta. No ho editis a mà. */\n"
                            f"window.{'VEU_CA' if CA else 'VEU'} = " + json.dumps(mapa, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(f"{len(mapa)} textos, {nous} gravats ara, {len(sobrers)} esborrats")
