"""Prova d'opcions tancades per a paraules soltes en anglès: no pregunta «què hi sents?» sinó «és pigs, peaks o picks?».
Una paraula sola, el reconeixedor l'escriu com la més freqüent; així es veu quant s'hi assembla de debò. Compara-ho amb les de control (cat, dog, milk).
Compte: si CAP veu aprova una paraula (wants/once, fall/full), pot ser biaix del reconeixedor i no una mala gravació.

    python3 eines/escolta_opcions.py        (2 fils; de dia)
"""
import json,re,pathlib,os,sys
os.nice(15)
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from faster_whisper.tokenizer import Tokenizer
R=pathlib.Path(__file__).resolve().parent.parent/"web"/"juego"/"veu"
mapa=json.loads(re.search(r"= (\{.*\});",(R/"veu.js").read_text(),re.S)[1])
ms=[WhisperModel(x,device="cpu",compute_type="int8",cpu_threads=2) for x in("small.en","medium")]
tk=[Tokenizer(m.hf_tokenizer,m.model.is_multilingual,task="transcribe",language="en") for m in ms]
sil=np.zeros(6400,dtype=np.float32)
ALT={"scissors":"sisters sizes sissies this seizes scissor citizens caesars","digs":"dicks ticks takes steaks digs dig tigs ducks dogs thinks","fall":"full fool for four fault ball wall foal","falls":"fools false faults force balls walls full","wants":"once ones want wands once's won",
"biscuits":"bisfits biscuit baskets brisket misfits business","pigs":"picks pics peaks pig bigs packs pegs","hears":"heirs hers here his haze heis ears he's hares",
"duck":"dock tuck dog luck","crab":"crap grab club cab","leg":"like lag lack log lake","big":"bick pig beg bag back","dog":"dock duck door doug","bed":"bet bad bird head","cat":"cut cap hat cart","milk":"mick silk mil","bag":"back bad beg big","frog":"fog rock frock","runs":"once rungs ones run","sings":"thinks sinks sing things"}
def prob(f,ws):
    a=decode_audio(str(f)); a=np.concatenate([sil,a,sil]); tot=None
    for m,t in zip(ms,tk):
        n=len(a)//160; feat=m.feature_extractor(a); feat=feat[:,:3000] if feat.shape[1]>=3000 else np.pad(feat,((0,0),(0,3000-feat.shape[1])),constant_values=feat.min())
        enc=m.encode(feat); L=[]
        for w in ws:
            v=[]
            for x in(" "+w.capitalize()+"."," "+w," "+w.capitalize()):
                ids=t.encode(x); r=m.model.align(enc,t.sot_sequence,[ids],[n//2 or 1])[0]
                v.append(float(np.sum(np.log(np.maximum(r.text_token_probs[:len(ids)],1e-9)))))
            L.append(np.logaddexp.reduce(v))
        L=np.array(L); L-=np.logaddexp.reduce(L); tot=L if tot is None else tot+L
        yield dict(zip(ws,np.exp(L)))
def fila(f,w):
    ws=list(dict.fromkeys([w]+ALT[w].split())); out=[]
    for d in prob(f,ws):
        o=sorted(d,key=lambda x:-d[x]); out.append((round(d[w],2)," ".join(f"{x}:{d[x]:.2f}" for x in o[:3])))
    return out
if __name__=="__main__":
    for w in ALT:
        if w in mapa: print(w,*[f"{p:.2f} [{s}]" for p,s in fila(R/(mapa[w]+".mp3"),w)],sep=" | ",flush=True)
