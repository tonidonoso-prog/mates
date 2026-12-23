/* Preguntes del KAHOOT fetes al mateix mòbil (23 des 2026), sense esperar el servidor: primer pas per a l'app d'iOS i Android.
   Les llistes (kahoot_dades.js) surten de Python amb eines/exporta_kahoot.py; els temes amb codi propi s'escriuen aquí.
   Els temes que són aquí no els demana joc.js a Python; la resta, com sempre. Cada tema ha de donar les MATEIXES preguntes que el seu
   generador de concurs_temes.py / app.py, que el Kahoot en grup i les barreges encara fan servir: ho comprova tests/test_kahoot_js.py. */
(function (arrel) {
  "use strict";
  let atzar = Math.random;
  const enter = (a, b) => a + Math.floor(atzar() * (b - a + 1));
  function barreja(v) { v = v.slice(); for (let i = v.length - 1; i > 0; i--) { const j = enter(0, i); [v[i], v[j]] = [v[j], v[i]]; } return v; }

  // la bona i les 3 primeres enganyoses diferents (com _q() de concurs_temes.py)
  function q(text, bona, falses, emoji) {
    bona = bona.toUpperCase();
    const ops = [...new Set([bona, ...falses.map((f) => f.toUpperCase())])].slice(0, 4);
    if (ops.length < 4) return null;
    const o = barreja(ops);
    return { text: text.toUpperCase(), emoji: emoji || "", opcions: o, correcta: o.indexOf(bona) };
  }

  // ---------------------------------------------------------------- el rellotge
  const HORES = "una dues tres quatre cinc sis set vuit nou deu onze dotze".split(" ");
  function hora(h, minut) {                    // 8:00 «les vuit en punt»; 8:15, 8:30, 8:45 «un / dos / tres quarts de nou»
    if (!minut) return (h === 1 ? "la " : "les ") + HORES[h - 1] + " en punt";
    const seg = HORES[h % 12];
    return { 15: "un quart ", 30: "dos quarts ", 45: "tres quarts " }[minut] + ("uo".includes(seg[0]) ? "d'" : "de ") + seg;
  }
  function dibuixRellotge(h, minut) {
    const punta = (volta, r) => [(60 + r * Math.sin(volta * 2 * Math.PI)).toFixed(1), (60 - r * Math.cos(volta * 2 * Math.PI)).toFixed(1)];
    let xifres = "", ratlles = "";
    for (let n = 1; n <= 12; n++) { const [x, y] = punta(n / 12, 42); xifres += `<text x='${x}' y='${y}'>${n}</text>`; }
    for (let n = 0; n < 12; n++) { const [a, b] = punta(n / 12, 50), [c, d] = punta(n / 12, 53); ratlles += `<line x1='${a}' y1='${b}' x2='${c}' y2='${d}'/>`; }
    const agulla = ([x, y], color, gruix) => `<line x1='60' y1='60' x2='${x}' y2='${y}' stroke='${color}' stroke-width='${gruix}' stroke-linecap='round'/>`;
    const svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120' width='240' height='240'>"
      + "<circle cx='60' cy='60' r='55.5' fill='#fff' stroke='#7B57F2' stroke-width='6'/>"
      + `<g stroke='#3B2A5C' stroke-width='1.6'>${ratlles}</g>`
      + "<g font-family='Arial,Helvetica,sans-serif' font-size='13' font-weight='700' fill='#3B2A5C' text-anchor='middle' "
      + `transform='translate(0 4.6)'>${xifres}</g>`
      + agulla(punta((h % 12 + minut / 60) / 12, 21), "#3B2A5C", 6.5) + agulla(punta(minut / 60, 34), "#E9701E", 4)
      + "<circle cx='60' cy='60' r='4.5' fill='#3B2A5C'/></svg>";
    return `<img class='rellotge-dib' alt='rellotge' style='height:2.2em;width:auto;display:inline-block' src='data:image/svg+xml;base64,${btoa(svg)}'>`;
  }
  function rellotge(nivell) {
    const h = enter(1, 12), a = atzar(), seg = h % 12 + 1, abans = (h + 10) % 12 + 1, dues = (h + 1) % 12 + 1;
    let minut, altres;
    if (nivell === "Difícil") {
      minut = [0, 15, 15, 30, 45, 45][Math.floor(a * 6)];
      altres = minut ? [hora(abans, minut), ...[15, 30, 45].filter((x) => x !== minut).map((x) => hora(h, x))] : [hora(abans, 45), hora(h, 15), hora(seg, 0)];
    } else {
      minut = nivell !== "Fàcil" && a < .5 ? 30 : 0;
      altres = [hora(seg, 0), hora(h, 30 - minut), hora(abans, 30), hora(dues, 0), hora(abans, 0)];
    }
    return q("Quina hora marca el rellotge?", hora(h, minut), altres, dibuixRellotge(h, minut));
  }

  const TEMES = { rellotge: rellotge };

  // ---------------------------------------------------------------- les llistes (kahoot_dades.js)
  const NIVELL = { "Fàcil": 0, "Normal": 1, "Difícil": 2 }, un = (v) => v[enter(0, v.length - 1)];
  function delNivell(items, nivell) { const t = items.filter((x) => x[0] <= (NIVELL[nivell] || 0)); return t.length >= 12 ? t : items; }
  function deLlista(d, nivell) {
    if (d[0] === "m") return deLlista(arrel.KD[atzar() < d[3] ? d[2] : d[1]], nivell);
    if (d[0] === "b") { const [, emoji, text, bona, ...falses] = un(delNivell(d[1], nivell)); return q(text, bona, barreja(falses), emoji); }
    if (d[0] === "t") { const [, emoji, text, bona] = un(delNivell(d[2], nivell)); return q(text, bona, barreja(d[1].filter((v) => v !== bona)), emoji); }
    const g = un(d[1].filter((x) => x[0]));                                             // "g": la bona d'un grup, les altres de fora
    return q(g[0], un(g[1]), barreja([].concat(...d[1].filter((x) => x !== g).map((x) => x[1]))), "");
  }
  const propi = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
  const te = (tema) => propi(TEMES, tema) || (!tema.includes("|") && propi(arrel.KD, tema));
  function pregunta(tema, nivell) {
    for (let i = 0; i < 20; i++) { const p = propi(TEMES, tema) ? TEMES[tema](nivell) : deLlista(arrel.KD[tema], nivell); if (p) return p; }
    return null;
  }

  // ---------------------------------------------------------------- una partida
  // Què s'ha preguntat ja, només en aquest dispositiu (abans era a la memòria del servidor i es perdia en reiniciar-se): text curt, cap nom.
  const CLAU = "am_kahoot";
  const clau = (p) => arrel.VK.empremta(p.text + p.emoji + p.opcions[p.correcta]);
  function llegeix() { try { const v = JSON.parse(localStorage.getItem(CLAU) || "{}"); return v && typeof v === "object" && !Array.isArray(v) ? v : {}; } catch (e) { return {}; } }

  // n preguntes diferents: primer les no vistes; si no n'hi ha prou, s'omple amb vistes i es torna a començar la llista
  function partida(tema, nivell, n) {
    const mem = llegeix(), on = tema + "|" + nivell, vistes = new Set(Array.isArray(mem[on]) ? mem[on] : []);
    const noves = [], repes = [], ara = new Set();
    for (let i = 0; i < n * 40 && noves.length < n; i++) {
      const p = pregunta(tema, nivell); if (!p) continue;
      const c = clau(p); if (ara.has(c)) continue;
      ara.add(c); (vistes.has(c) ? repes : noves).push(p);
    }
    const tria = noves.concat(repes.slice(0, n - noves.length)), claus = tria.map(clau);
    if (claus.some((c) => vistes.has(c))) vistes.clear();
    claus.forEach((c) => vistes.add(c));
    mem[on] = [...vistes].slice(-400);
    try { localStorage.setItem(CLAU, JSON.stringify(mem)); } catch (e) { /* mode privat: no es desa */ }
    return tria;
  }
  arrel.KP = { te: te, pregunta: pregunta, partida: partida, atzar: (f) => { atzar = f; } };
})(typeof window === "object" ? window : globalThis);
