/* Preguntes del KAHOOT fetes al mateix mòbil (23 des 2026), sense esperar el servidor: primer pas per a l'app d'iOS i Android.
   Les llistes (kahoot_dades.js) surten de Python amb eines/exporta_kahoot.py; els temes amb codi propi s'escriuen aquí i a Python.
   També hi ha els exercicis de Mates, Càlcul mental i Repte (window.EX).
   Hi són TOTS els temes i les barreges: joc.js ja no en demana cap a Python. Cada tema ha de donar les MATEIXES preguntes que el seu
   generador de concurs_temes.py / app.py, que el Kahoot en grup encara fa servir: ho comprova tests/test_kahoot_js.py. */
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

  // ---------------------------------------------------------------- eines dels temes amb codi
  const C = () => arrel.KD["|codi"], un = (v) => v[enter(0, v.length - 1)], mod = (a, n) => ((a % n) + n) % n;
  const mostra = (v, k) => barreja(v).slice(0, k), segons = (nivell, f, n, d) => (nivell === "Fàcil" ? f : nivell === "Normal" ? n : d);
  const elem = (n) => (n === 1 || n === 11 ? "'" : "e "), deNum = (n) => "d" + elem(n) + n, delNum = (n) => (n === 1 || n === 11 ? "de l'" : "del ") + n;
  const de = (p) => ("aeiouàèéíòóúh".includes(p[0].toLowerCase()) ? "d'" : "de ") + p;
  const perOrdre = (v, f) => v.map((x) => [f(x), x]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);      // f es calcula un sol cop per element
  const aProp = (n, salts, minim) => barreja([...new Set([].concat(...salts.map((s) => [n + s, n - s])))].filter((v) => v >= minim && v !== n));
  const num = (text, bona, falses, emoji) => q(text, String(bona), falses.map(String), emoji);
  function fins(fes, val) { let c = fes(); for (let i = 0; i < 80 && !val(c); i++) c = fes(); return c; }      // _pick() d'app.py
  const dos = (a, b, c, d, val) => fins(() => [enter(a, b), enter(c, d)], val || (() => true));

  // ---------------------------------------------------------------- mates (concurs_temes.py)
  function dobles(nivell) {
    const hi = segons(nivell, 10, 25, 50), doble = atzar() < .5, n = enter(1, hi) * (doble ? 1 : 2), bona = doble ? 2 * n : n / 2;
    return num(doble ? `Quin és el doble ${deNum(n)}?` : `Quina és la meitat ${deNum(n)}?`, bona, [...aProp(bona, [1, 2, 10], 0), n]);
  }
  function comptar(nivell) {
    const n = enter(...segons(nivell, [2, 10], [6, 15], [11, 20])), e = un(C().coses), files = [];
    for (let i = 0; i < n; i += 5) files.push(e.repeat(Math.min(5, n - i)));
    return num("Quants n'hi ha?", n, aProp(n, [1, 2], 1), files.join("<br>"));
  }
  function diferents(k, fes) { const s = new Set(); while (s.size < k) s.add(fes()); return [...s]; }
  function mesgran(nivell) {
    const hi = segons(nivell, 20, 100, 1000), v = diferents(4, () => enter(0, hi)), gran = atzar() < .5, bona = Math[gran ? "max" : "min"](...v);
    return num(`Quin és el número més ${gran ? "gran" : "petit"}?`, bona, v.filter((x) => x !== bona));
  }
  function abansdespres(nivell) {
    const hi = segons(nivell, 20, 100, 1000), dif = nivell === "Difícil", pas = dif && atzar() < .4 ? 10 : 1;
    let n = enter(pas, hi - pas);
    if (dif && pas === 1) { const k = enter(0, 196); n = k < 99 ? (k + 1) * 10 : (k - 98) * 10 + 9; }   // els que costen (199, 300...): 10, 20... 990 i 19, 29... 989
    const despres = atzar() < .5, bona = despres ? n + pas : n - pas;
    const text = pas === 1 ? `Quin número va just ${despres ? "després" : "abans"} ${delNum(n)}?` : `Quant fa ${n} ${despres ? "+" : "−"} 10?`;
    return num(text, bona, aProp(bona, [1, 2, 10, 11], 0).filter((v) => v !== n));
  }
  function desenes(nivell) {
    const cent = nivell === "Difícil" && atzar() < .5, n = cent ? enter(101, 999) : enter(...segons(nivell, [11, 49], [21, 99], [21, 99]));
    const xifres = [["desenes", Math.floor(n / 10) % 10], ["unitats", n % 10]]; if (cent) xifres.unshift(["centenes", Math.floor(n / 100)]);
    const [quina, bona] = un(xifres);
    return num(`Quina xifra hi ha a les ${quina} ${delNum(n)}?`, bona, xifres.map((x) => x[1]).concat([1, 9, 5, 3].map((s) => (bona + s) % 10)).filter((v) => v !== bona));
  }
  const euros = (c) => (c % 100 === 0 ? `${c / 100} €` : c < 100 ? `${c} cèntims` : `${Math.floor(c / 100)},${String(c % 100).padStart(2, "0")} €`);
  function monedes(nivell) {
    const quines = segons(nivell, [100, 200], [10, 20, 50], [10, 20, 50, 100, 200]), m = Array.from({ length: enter(2, nivell === "Fàcil" ? 3 : 4) }, () => un(quines));
    const total = m.reduce((a, b) => a + b), pas = nivell === "Fàcil" ? 100 : 10;
    return q("Quants diners són?  " + m.map(euros).join(" + "), euros(total), [1, -1, 2, -2, 5].map((k) => total + k * pas).filter((v) => v > 0).map(euros));
  }
  function series(nivell) {
    const pas = un(segons(nivell, [1, 2, 10], [2, 5, 10, 3], [3, 4, 5, 25, 50])), hi = segons(nivell, 20, 100, 500), baixa = nivell !== "Fàcil" && atzar() < .3;
    const ini = baixa ? enter(5 * pas, Math.max(hi, 5 * pas)) : enter(0, Math.max(1, hi - 5 * pas)), s = [0, 1, 2, 3, 4].map((i) => ini + (baixa ? -i : i) * pas), bona = s[4];
    return num(`Quin número ve després?  ${s.slice(0, 4).join(", ")}, ...`, bona, aProp(bona, [1, pas + 1, 2 * pas, 10], 0).filter((v) => v !== s[3]));
  }
  function problemes(nivell) {
    let a, b, bona, text, op, e;
    if (nivell === "Difícil" && atzar() < .5) { [text, op, e] = un(C().problemes_x); a = enter(2, 9); bona = a * op; } else {
      [text, op, e] = un(C().problemes); const hi = segons(nivell, 10, 20, 50); a = enter(3, hi);
      b = enter(2, op === "-" ? a - 1 : hi); bona = op === "+" ? a + b : a - b;                       // amb 1, el verb aniria en singular
    }
    return num(text.replace("{a}", a).replace("{b}", b), bona, aProp(bona, [1, 2, 10], 0), e);
  }
  function parells(nivell) {
    const mig = segons(nivell, 10, 50, 500), parell = atzar() < .5, v = (p) => 2 * enter(1, mig) - (p ? 0 : 1);
    return num(`Quin d'aquests números és ${parell ? "parell" : "senar"}?`, v(parell), diferents(5, () => v(!parell)));
  }

  // ---------------------------------------------------------------- llengua, anglès, calendari i lògica (concurs_temes.py)
  function abecedari(nivell) {
    if (nivell === "Difícil" && atzar() < .5) { const ws = mostra(C().abc, 4).sort(); return q("Quina paraula va primer en el diccionari?", ws[0], ws.slice(1)); }
    const L = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", i = enter(1, 24), despres = atzar() < .5 || nivell === "Fàcil", bona = L[despres ? i + 1 : i - 1];
    return q(`Quina lletra va ${despres ? "després" : "abans"}?`, bona, [i - 2, i + 2, i + 3, i - 3, i].map((j) => L[j]).filter((x) => x && x !== bona), despres ? `${L[i]} → ?` : `? → ${L[i]}`);
  }
  function enNumeros(nivell) {
    const e = C().en_num, grans = nivell === "Difícil" && atzar() < .5;
    const n = grans ? un(C().en_desenes)[0] : enter(nivell === "Fàcil" ? 1 : 0, nivell === "Fàcil" ? 10 : 20);
    const ops = new Map(grans ? C().en_desenes.concat([13, 14, 15, 20].map((k) => [k, e[k]])) : e.map((x, k) => [k, x]));
    const prop = perOrdre([...ops.keys()], (k) => Math.abs(k - n) + atzar() * 3).filter((k) => k !== n), bona = ops.get(n);
    return atzar() < .5 ? q("Com es diu aquest número en anglès?", bona, prop.map((k) => ops.get(k)), String(n)) : num(`Quin número és «${bona}»?`, n, prop);
  }
  function cicle(v, nivell, textos) {
    const n = v.length, i = enter(0, n - 1), salt = un(nivell === "Difícil" ? [1, -1, 2, -2] : [1, -1]), bona = v[mod(i + salt, n)];
    return q(textos(v[i])[salt], bona, [0, -salt, 2 * salt, 3, -3].map((s) => v[mod(i + s, n)]).filter((x) => x !== bona));
  }
  const dies = (nivell) => (atzar() < .2 ? deLlista(arrel.KD["dies|b"], nivell) : cicle(C().dies, nivell, (d) => ({ 1: `Si avui és ${d}, quin dia serà demà?`, "-1": `Si avui és ${d}, quin dia era ahir?`,
    2: `Si avui és ${d}, quin dia serà demà passat?`, "-2": `Si avui és ${d}, quin dia era abans-d'ahir?` })));
  const mesos = (nivell) => (atzar() < .3 ? deLlista(arrel.KD["mesos|b"], nivell) : cicle(C().mesos, nivell, (m) => ({ 1: `Quin mes va després ${de(m)}?`, "-1": `Quin mes va abans ${de(m)}?`,
    2: `Quin mes és dos mesos després ${de(m)}?`, "-2": `Quin mes és dos mesos abans ${de(m)}?` })));
  function intrus(nivell) {
    const g = C().intrus, [a, b] = mostra(Object.keys(g), 2);
    if (nivell === "Fàcil" && [a, b].sort().join() === "fruites,verdures") return intrus(nivell);     // costen massa de separar
    return q("Quin és l'intrús? (el que no és del mateix grup)", un(g[b]), mostra(g[a], 3));
  }
  function seriesDib(nivell) {
    const pat = un(segons(nivell, ["AB"], ["AB", "ABB", "ABC"], ["ABB", "ABC", "AABB", "ABCB"])), tots = C().series_dib, s = mostra(tots, 3);
    const seq = Array.from({ length: pat.length * 2 + enter(0, pat.length - 1) + 1 }, (_, i) => s["ABC".indexOf(pat[i % pat.length])]), bona = seq.pop();
    return q("Quin dibuix ve després?", bona, tots.filter((x) => s.includes(x)).concat(mostra(tots, 6)).filter((x) => x !== bona), seq.join(" ") + " ❓");
  }

  // ---------------------------------------------------------------- els que a Python són a app.py
  const properes = (n) => perOrdre([-10, -5, -2, -1, 1, 2, 5, 10].map((d) => n + d).filter((v) => v >= 0), (v) => Math.abs(v - n) + atzar() * 4).slice(0, 3);
  const compte = (text, bona) => num(text, bona, properes(bona));
  // les operacions: les fan servir el Kahoot i el joc de Mates; tornen [text, resposta] amb la «x» i el «-» de make_math()
  const OPERA = {};
  OPERA.Sumes = (nivell) => {
    const porta = ([a, b]) => a % 10 + b % 10 >= 10, desena = ([a, b]) => Math.floor(a / 10) % 10 + Math.floor(b / 10) % 10 >= 10;
    const [a, b] = segons(nivell, () => dos(2, 9, 2, 9, (c) => c[0] + c[1] >= 5), () => dos(11, 49, 11, 49, porta), () => dos(101, 499, 101, 499, (c) => porta(c) || desena(c)))();
    return [`${a} + ${b}`, a + b];
  };
  OPERA.Restes = (nivell) => {
    const porta = (minim) => ([a, b]) => a - b >= minim && a % 10 < b % 10;
    const [a, b] = segons(nivell, () => dos(5, 18, 2, 9, (c) => c[0] - c[1] >= 1), () => dos(21, 80, 11, 60, porta(5)), () => dos(150, 900, 30, 400, porta(30)))();
    return [`${a} - ${b}`, a - b];
  };
  OPERA["Multiplicació"] = (nivell) => {
    const [a, b] = segons(nivell, () => dos(2, 5, 2, 10), () => dos(3, 10, 3, 10, (c) => Math.max(...c) >= 6), () => dos(6, 12, 11, 30, (c) => c[1] % 10 !== 0))();
    return [`${a} x ${b}`, a * b];
  };
  const delKahoot = (op) => (nivell) => { const [text, bona] = OPERA[op](nivell); return compte(text + " = ?", bona); };
  const sumes = delKahoot("Sumes"), restes = delKahoot("Restes");
  function taules(nivell) {
    let a = un(segons(nivell, [2, 5, 10], [2, 3, 4, 5, 6, 7, 8, 9], [6, 7, 8, 9])), b = enter(2, 10); if (atzar() >= .5) [a, b] = [b, a];
    return num(`${a} × ${b} = ?`, a * b, barreja([a * (b - 1), a * (b + 1), (a - 1) * b, (a + 1) * b, a * b + 1, a * b - 2]).filter((v) => v > 0));
  }
  const rodo = (x) => x % 10 !== 0;
  const CALCUL = {
    Amics(v) {
      const t = un(segons(v, [10, 20], [20, 50, 100], [100, 200, 500])), a = fins(() => enter(1, t - 1), segons(v, () => true, (x) => t - x >= 5, (x) => t - x >= 20 && rodo(x)));
      return [`${a} + ? = ${t}`, t - a];
    },
    Descompon(v) {
      if (v === "Difícil") {                                                                           // la part coneguda no és canònica: 457 = 380 + ? obliga a restar
        const n = enter(210, 980), base = fins(() => enter(3, Math.floor((n - 20) / 10)) * 10, (b) => n - b >= 20 && b >= 20);
        return [`${n} = ${base} + ?`, n - base];
      }
      const n = v === "Fàcil" ? fins(() => enter(11, 99), rodo) : fins(() => enter(101, 999), (x) => !String(x).includes("0"));
      const parts = [Math.floor(n / 10) % 10 * 10, n % 10]; if (v !== "Fàcil") parts.unshift(Math.floor(n / 100) * 100);
      const i = enter(0, parts.length - 1); return [`${n} = ${parts.map((p, j) => (j === i ? "?" : p)).join(" + ")}`, parts[i]];
    },
    Dobles(v) { const n = segons(v, () => enter(2, 10), () => fins(() => enter(11, 50), rodo), () => fins(() => enter(55, 250), (x) => x % 5 !== 0))(); return [`DOBLE DE ${n}`, n * 2]; },
    "Sèries"(v) {
      const pas = enter(...segons(v, [2, 5], [3, 10], [7, 25])), baixa = v !== "Fàcil" && atzar() < .4;
      const s = baixa ? enter(pas * 4 + 1, pas * 4 + segons(v, 0, 40, 90)) : enter(...segons(v, [1, 20], [5, 40], [20, 90])), seq = [0, 1, 2, 3].map((i) => s + (baixa ? -i : i) * pas);
      return [seq.slice(0, 3).join(", ") + ", ?", seq[3]];
    },
    Meitats(v) { const n = segons(v, () => fins(() => enter(1, 10) * 2, (x) => x >= 4), () => fins(() => enter(6, 50) * 2, rodo), () => fins(() => enter(51, 200) * 2, rodo))(); return [`MEITAT DE ${n}`, n / 2]; },
    Repartir(v) { const d = enter(...segons(v, [2, 3], [2, 5], [3, 9])), r = enter(...segons(v, [2, 5], [3, 10], [5, 20])); return [`REPARTEIX ${d * r} EN ${d} GRUPS IGUALS`, r]; },
    Desenes(v) { const n = segons(v, () => enter(2, 9) * 10, () => fins(() => enter(30, 300), rodo), () => fins(() => enter(300, 3000), rodo))(); return [`QUANTES DESENES HI HA A ${n}?`, Math.floor(n / 10)]; },
    Inversa(v) { const [a, b] = segons(v, () => dos(2, 5, 2, 6), () => dos(3, 10, 3, 10, (c) => Math.max(...c) >= 6), () => dos(6, 12, 6, 20, (c) => c[0] * c[1] >= 80))(); return [`? x ${a} = ${a * b}`, b]; },
    Suma3(v) { const s = [0, 0, 0].map(() => enter(...segons(v, [1, 9], [5, 30], [20, 99]))); return [s.join(" + "), s[0] + s[1] + s[2]]; },
    Problema(v) {
      const [lo, hi] = segons(v, [2, 10], [5, 40], [20, 150]), t = enter(0, 3);
      if (t === 0) { const a = enter(lo + 2, hi), b = enter(lo, Math.max(lo + 1, a - lo)); return [`HI HA ${a} CROMOS I EN DONES ${b}. QUANTS EN QUEDEN?`, a - b]; }
      if (t === 1) { const a = enter(lo, hi), b = enter(lo, hi); return [`TENS ${a} CANIQUES I EN GUANYES ${b}. QUANTES TENS?`, a + b]; }
      if (t === 2) { const c = enter(...segons(v, [2, 5], [3, 9], [3, 9])), n = enter(...segons(v, [2, 6], [4, 12], [4, 12])); return [`${c} CAIXES AMB ${n} LLAPIS CADA UNA. QUANTS LLAPIS HI HA?`, c * n]; }
      const a = enter(lo + 5, hi), b = enter(Math.max(2, lo), Math.max(lo + 2, Math.floor(a / 2))); return [`UN AUTOBÚS PORTA ${a} PERSONES I EN BAIXEN ${b}. QUANTES QUEDEN?`, a - b];
    },
  };
  CALCUL["Piràmide"] = (v) => {                                          // només al joc de Càlcul mental: porta el dibuix com a tercer element
    const base = Array.from({ length: v === "Fàcil" ? 2 : 3 }, () => enter(...segons(v, [1, 9], [3, 20], [15, 60])));
    let f = base; while (f.length > 1) f = f.slice(1).map((x, i) => f[i] + x);
    const fila = (dins) => `<div class='pyr-row'>${dins}</div>`, mig = base.length === 2 ? "" : fila("<div class='brick empty'>+</div>".repeat(base.length - 1));
    return ["PIRÀMIDE", f[0], "<div class='pyr'>" + fila("<div class='brick ask'>?</div>") + mig + fila(base.map((b) => `<div class='brick'>${b}</div>`).join("")) + "</div>"];
  };
  const calcul = (nivell) => { const [text, bona] = CALCUL[un(C().calcul)](nivell); return compte(text.replace(" x ", " × "), bona); };
  function animals() { const t = mostra(C().animals, 4); return q("Quin animal és?", t[0][1], t.slice(1).map((x) => x[1]), t[0][0]); }
  function lletra(nivell) {                                              // cap lletra falsa forma una altra paraula: ho calcula exporta_kahoot.py
    const [w, grup, ...llocs] = un(C().lletra[nivell]), [i, falses] = un(llocs), p = [...w], bona = p[i]; p[i] = "_";
    return q(`Quina lletra falta?  ${p.join(" ")}  (${grup})`, bona, mostra([...falses], 3));
  }

  const TEMES = { rellotge, dobles, comptar, mesgran, abansdespres, desenes, monedes, series, problemes, parells, abecedari, en_numeros: enNumeros, dies, mesos, intrus,
    series_dib: seriesDib, sumes, restes, taules, calcul, animals, lletra };

  // ---------------------------------------------------------------- les llistes (kahoot_dades.js)
  const NIVELL = { "Fàcil": 0, "Normal": 1, "Difícil": 2 };
  function delNivell(items, nivell) { const t = items.filter((x) => x[0] <= (NIVELL[nivell] || 0)); return t.length >= 12 ? t : items; }
  function deLlista(d, nivell) {
    if (d[0] === "m") return deLlista(arrel.KD[atzar() < d[3] ? d[2] : d[1]], nivell);
    if (d[0] === "b") { const [, emoji, text, bona, ...falses] = un(delNivell(d[1], nivell)); return q(text, bona, barreja(falses), emoji); }
    if (d[0] === "t") { const [, emoji, text, bona] = un(delNivell(d[2], nivell)); return q(text, bona, barreja(d[1].filter((v) => v !== bona)), emoji); }
    const g = un(d[1].filter((x) => x[0]));                                             // "g": la bona d'un grup, les altres de fora
    return q(g[0], un(g[1]), barreja([].concat(...d[1].filter((x) => x !== g).map((x) => x[1]))), "");
  }
  const propi = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
  const teUn = (tema) => propi(TEMES, tema) || (!tema.includes("|") && propi(arrel.KD, tema));
  // "barreja" = tots els temes; "barreja_mates" = els d'una categoria
  const deBarreja = (tema) => (/^barreja(_|$)/.test(tema) ? C().temes.filter((x) => tema === "barreja" || tema === "barreja_" + x[1]).map((x) => x[0]) : null);
  const te = (tema) => { const b = deBarreja(tema); return b ? b.length > 0 && b.every(teUn) : teUn(tema); };
  function pregunta(tema, nivell) {
    const b = deBarreja(tema); if (b) return pregunta(un(b), nivell);
    for (let i = 0; i < 20; i++) { const p = propi(TEMES, tema) ? TEMES[tema](nivell) : deLlista(arrel.KD[tema], nivell); if (p) { p.tema = tema; return p; } }
    return null;
  }

  // ---------------------------------------------------------------- una partida
  // Què s'ha preguntat ja, només en aquest dispositiu (abans era a la memòria del servidor i es perdia en reiniciar-se): text curt, cap nom.
  const CLAU = "am_kahoot", desa = () => CLAU + (arrel.AM_QUI || "");          // AM_QUI: a l'app, quin germà juga (joc.js)
  const clau = (p) => arrel.VK.empremta(p.text + p.emoji + p.opcions[p.correcta]);
  function llegeix() { try { const v = JSON.parse(localStorage.getItem(desa()) || "{}"); return v && typeof v === "object" && !Array.isArray(v) ? v : {}; } catch (e) { return {}; } }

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
    try { localStorage.setItem(desa(), JSON.stringify(mem)); } catch (e) { /* mode privat: no es desa */ }
    return tria;
  }
  // ---------------------------------------------------------------- Mates, Càlcul mental i Repte (joc.js): abans, l'acció «lot» d'app.py
  // un exercici: [text, resposta, dibuix o null, tipus, ajuda]
  function exercici(joc, op, nivell) {
    if (joc === "Repte" && atzar() < .5) return [...OPERA[un(Object.keys(OPERA))](nivell), null, "Càlcul", ""];     // meitat operacions, meitat càlcul mental
    if (joc === "Mates") { op = propi(OPERA, op) ? op : "Sumes"; return [...OPERA[op](nivell), null, op, ""]; }
    const k = joc === "Calcul" && propi(CALCUL, op) ? op : un(C().calcul_tots), [text, bona, dibuix] = CALCUL[k](nivell);
    return [text, bona, dibuix || null, C().calcul_noms[k], C().ajuda[k]];
  }
  // una tanda; cap exercici no és igual que un dels 5 d'abans
  function lot(joc, op, nivell, abans) {
    const clauEx = (p) => p[0] + (p[2] || ""), ultims = (abans || []).map(clauEx), out = [];
    for (let i = 0; i < (joc === "Repte" ? 10 : 20); i++) {
      const p = fins(() => exercici(joc, op, nivell), (x) => !ultims.slice(-5).includes(clauEx(x)));
      ultims.push(clauEx(p)); out.push(p);
    }
    return out;
  }
  arrel.EX = { exercici: exercici, lot: lot };
  arrel.KP = { te: te, pregunta: pregunta, partida: partida, atzar: (f) => { atzar = f; } };
})(typeof window === "object" ? window : globalThis);
