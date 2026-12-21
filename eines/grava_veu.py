"""Grava en MP3 tot el que el joc diu en veu alta. Anglès (per defecte) o català (2n argument «ca», per a «Contes per llegir»).

    <python amb piper-tts> eines/grava_veu.py <model ca_ES-....onnx> ca     -> web/juego/veu_ca/ i window.VEU_CA

Anglès: grava tot el que el joc d'anglès diu en veu alta, amb la veu britànica «Cori» de Piper
(veu de domini públic, LibriVox; Piper és MIT). Així sona igual a tots els mòbils i no depèn de la veu del telèfon.

    <python amb piper-tts> eines/grava_veu.py <model en_GB-cori-high.onnx>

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

from piper import PiperVoice, SynthesisConfig

ARREL = pathlib.Path(__file__).resolve().parent.parent
CA = len(sys.argv) > 2 and sys.argv[2] == "ca"
VEU = ARREL / "web" / "juego" / ("veu_ca" if CA else "veu")
VEU.mkdir(exist_ok=True)

textos = [json.loads(l) for l in subprocess.run(["node", str(ARREL / "eines" / ("textos_veu_ca.js" if CA else "textos_veu.js"))], capture_output=True, text=True, check=True).stdout.splitlines()]
veu = PiperVoice.load(sys.argv[1])
config = SynthesisConfig(length_scale=1.12)          # una mica més a poc a poc: és per a nens que comencen
mapa, nous = {}, 0
for t in textos:
    nom = hashlib.sha1(t["clau"].encode()).hexdigest()[:10]
    mapa[t["clau"]] = nom
    mp3 = VEU / f"{nom}.mp3"
    if mp3.exists():
        continue
    text = t["text"] if len(t["text"].split()) > 1 or t["text"][-1] in ".!?" else t["text"] + "."   # una paraula sola, amb to de final
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as wf:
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
