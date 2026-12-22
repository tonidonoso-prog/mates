"""Grava la veu del KAHOOT (22 des 2026): català amb la veu Ona i les paraules en anglès amb la Cori. -> web/juego/veu_k/

    <python amb piper-tts i onnx> eines/grava_kahoot.py <ca_ES-upc_ona-medium.onnx> <en_GB-cori-high.onnx>

Només grava el que falta i esborra el que sobra. Fa servir 2 fils i prioritat baixa. Torna-la a passar si canvies preguntes
(concurs_temes.py, temes_extra/, app.py): si no, la pregunta nova la llegeix la veu del mòbil. tests/test_veu_kahoot.py ho avisa."""
import json
import pathlib
import subprocess
import sys
import tempfile
import wave

import piper_2fils  # noqa: F401  (abans de piper)
import numpy as np
from piper import PiperVoice, SynthesisConfig

ARREL = pathlib.Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "web" / "juego" / "veu_k"
SORTIDA.mkdir(exist_ok=True)
with tempfile.NamedTemporaryFile(suffix=".json") as f:          # amb el python3 del sistema, que és el que té streamlit
    subprocess.run(["python3", "-W", "ignore", str(ARREL / "eines" / "kahoot_textos.py"), "4000", f.name], cwd=ARREL, stderr=subprocess.DEVNULL, check=True)
    d = json.load(open(f.name))
t, sencers = d["textos"], d["sencers"]
noms = json.loads(subprocess.run(["node", "-e", 'require("./web/juego/veu_kahoot.js");console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(0,"utf8")).map(VK.empremta)))'],
                                 input=json.dumps(list(t)), cwd=ARREL, capture_output=True, text=True, check=True).stdout)
assert len(set(noms)) == len(noms), "dues claus amb el mateix nom"
veu = {"ca": PiperVoice.load(sys.argv[1]), "en": PiperVoice.load(sys.argv[2], include_alignments=True)}


def catala(text, wf):
    if text[-1] not in ".!?,":
        text += "."
    veu["ca"].synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=1.1))


def angles(text, wf):
    """Paraula sola: dins d'una frase i retallada a la coma (com a eines/grava_veu.py; sola, la veu balbuceja)."""
    tros = list(veu["en"].synthesize(f"The word is, {text}.", SynthesisConfig(length_scale=1.12, noise_scale=.33, noise_w_scale=.3), include_alignments=True))[0]
    ini = 0
    for a in tros.phoneme_alignments:
        ini += a.num_samples
        if a.phoneme == ",":
            break
    au, sr = tros.audio_int16_array, tros.sample_rate
    fin = int(sr * .02)
    tall = min(range(max(0, ini - int(sr * .12)), ini + 1, int(sr * .005)), key=lambda i: float(np.abs(au[i:i + fin].astype(float)).mean()))
    x = au[tall:].astype(float); n = int(sr * .008); x[:n] *= np.linspace(0, 1, n)
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(x.astype(np.int16).tobytes())


nous = 0
for (clau, (ll, text)), nom in zip(t.items(), noms):
    mp3 = SORTIDA / f"{nom}.mp3"
    if mp3.exists():
        continue
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as wf:
            (catala if ll == "ca" else angles)(text, wf)
        cua = .05 if clau[0] == "#" else .1
        parcial = mp3.with_suffix(".tmp.mp3")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-threads", "1", "-i", tmp.name, "-af",
                        f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur={cua}",
                        "-ac", "1", "-ar", "22050", "-b:a", "32k", str(parcial)], check=True)
        parcial.rename(mp3)
    nous += 1
    if nous % 500 == 0:
        print(f"... {nous} gravats", flush=True)
sobrers = [p for p in SORTIDA.glob("*.mp3") if p.stem not in set(noms)]
for p in sobrers:
    p.unlink()
(SORTIDA / "index.js").write_text("/* Generat per eines/grava_kahoot.py: preguntes amb números que estan gravades senceres. */\n"
                                  "window.VEUK = " + json.dumps({"sencers": sencers}, separators=(",", ":")) + ";\n")
print(f"{len(t)} textos, {nous} gravats ara, {len(sobrers)} esborrats")
