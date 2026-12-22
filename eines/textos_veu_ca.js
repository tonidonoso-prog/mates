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
// els jocs nous (22 des 2026): paraules del Penjat i de la Lectura, i les frases de Lletres i números
require("../web/juego/jocs_dades.js");
const JJ = window.JOCS;
Object.values(JJ.PENJAT_PARAULES).flat().forEach((w) => afegeix(w.toLowerCase()));
Object.values(JJ.LECTURA_WORDS).flat().forEach((w) => afegeix(w.toLowerCase()));
[...JJ.ABECEDARI, ...JJ.NUMEROS].forEach((x) => afegeix(x[3]));
for (const [clau, text] of vist) console.log(JSON.stringify({ clau, text }));
