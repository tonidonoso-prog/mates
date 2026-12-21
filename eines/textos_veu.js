/* Treu tots els textos en anglès que el joc pot dir en veu alta (lliçons i contes), un per línia en JSON:
   {"clau": ..., "text": ...}. La clau es calcula igual que clauVeu() de web/juego/joc.js. Ho fa servir eines/grava_veu.py. */
global.window = {};
require("../web/juego/angles_dades.js");
require("../web/juego/contes_dades.js");
require("../web/juego/dialegs_dades.js");
const clauVeu = (t) => t.replace(/[“”«»"]/g, "").replace(/…/g, ".").replace(/\s+/g, " ").trim().toLowerCase();
const perVeu = (t) => t.replace(/[“”«»"]/g, "").replace(/…/g, ".").replace(/\s+/g, " ").trim();
const vist = new Map();
const afegeix = (t) => { if (!t || !/[a-z]/i.test(t)) return; const k = clauVeu(t); if (!vist.has(k)) vist.set(k, perVeu(t)); };
const mots = (t) => t.split(" ").map((m) => m.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "")).filter(Boolean);
for (const u of window.ANGLES) {
  u.w.forEach((w) => afegeix(w[0]));
  u.f.forEach((f) => { afegeix(f[0]); f[0].replace(/[.,!?]/g, "").split(/\s+/).forEach(afegeix); });
  (u.g || []).forEach((g) => afegeix(g[0].replace("___", g[1])));
}
for (const c of window.CONTES) {
  c.p.forEach((p) => { afegeix(p[1]); mots(p[1]).forEach(afegeix); });
  c.q.forEach((q) => { afegeix(q[0]); mots(q[0]).forEach(afegeix); afegeix(q[2]); });   // les paraules de la pregunta també es poden tocar
}
// jocs (joc.js, JOCS d'anglès): títols de les capses de «Sort it!», «Well done!» i les ordres d'«Escolta i pinta»
// (mantenir igual que PINTA_OBJ i PINTA_COL de joc.js)
for (const u of window.ANGLES) afegeix(u.en);
afegeix("Well done!");
for (const o of ["ball", "kite", "fish", "house", "car", "balloon"]) for (const c of ["red", "blue", "green", "yellow", "pink", "orange"]) {
  const t = `Colour the ${o} ${c}.`; afegeix(t); mots(t).forEach(afegeix);
}
// diàlegs: el que diu el personatge (i les seves paraules, que es poden tocar) i la resposta bona
for (const d of window.DIALEGS) d.t.forEach((t) => { afegeix(t[0]); mots(t[0]).forEach(afegeix); afegeix(t[2]); });
for (const [clau, text] of vist) console.log(JSON.stringify({ clau, text }));
