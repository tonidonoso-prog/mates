/* Treu tots els textos en CATALÀ que «Contes per llegir» pot dir en veu alta (pàgines, cada paraula, preguntes, frases de
   «Llegeix i toca»), un per línia en JSON {"clau", "text"}. La clau es calcula igual que clauVeu() de web/juego/joc.js.
   Ho fa servir eines/grava_veu.py <model> ca. */
global.window = {};
require("../web/juego/llegir_dades.js");
const clauVeu = (t) => t.replace(/[“”«»"]/g, "").replace(/…/g, ".").replace(/\s+/g, " ").trim().toLowerCase();
const perVeu = (t) => t.replace(/[“”«»"]/g, "").replace(/…/g, ".").replace(/\s+/g, " ").trim();
const vist = new Map();
const afegeix = (t) => { if (!t || !/\p{L}/u.test(t)) return; const k = clauVeu(t); if (!vist.has(k)) vist.set(k, perVeu(t)); };
const mots = (t) => t.split(" ").map((m) => m.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "")).filter(Boolean);
const totIMots = (t) => { afegeix(t); mots(t).forEach(afegeix); };
for (const c of window.LLEGIR) {
  totIMots(c.t);
  c.p.forEach((p) => totIMots(p[1]));
  c.q.forEach((q) => { totIMots(q[0]); });
}
for (const t of window.LLEGEIX_TOCA) totIMots(t.f);
for (const [clau, text] of vist) console.log(JSON.stringify({ clau, text }));
