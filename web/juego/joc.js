/* Aventura Matemàtica · nova cara (23 nov 2026). Component de Streamlit fet a mà, sense dependències.
   Python dona les dades (jocs, categories, preguntes) i desa el progrés; aquí hi ha tota la partida,
   el compte enrere i les animacions, sense recarregar la pàgina a cada segon. */
(function () {
  "use strict";
  const $app = document.getElementById("app");
  const $capa = document.getElementById("capa");
  const COLORS = ["#F2544A", "#2F8FEA", "#12A982", "#7A5AF0", "#EC5C9F", "#E8701F"];
  const RESP = [["★", "#7A5AF0"], ["●", "#E8701F"], ["▲", "#12A982"], ["■", "#EC5C9F"]];
  const PAUSA = 2500;

  let A = null;              // el que envia Python
  let vista = "inici";
  let cat = null;            // categoria triada
  let pendent = null;        // id de la partida que hem demanat
  let P = null;              // partida en curs
  let avisosVistos = 0;
  let M = null;              // partida de mates: {op, cua, actual, escrit, intents, punts, ratxa, pendents}
  let lotDemanat = null;

  // ---------------------------------------------------------------- protocol de Streamlit
  function envia(tipus, dades) {
    window.parent.postMessage(Object.assign({ isStreamlitMessage: true, apiVersion: 1, type: tipus }, dades || {}), "*");
  }
  // Cada accio porta un id i es torna a enviar fins que Python diu que l'ha feta (A.ack): si se n'envien
  // dues seguides, Streamlit nomes veu l'ultim valor i la primera es perdia (24 nov 2026).
  let perEnviar = [], programat = false, ultimEnviament = 0;
  function demana(accio, extra) {
    perEnviar.push(Object.assign({ id: "a" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7), accio: accio }, extra || {}));
    programa();
  }
  function programa() {
    if (programat) return;
    programat = true;
    setTimeout(() => {
      programat = false;
      if (!perEnviar.length) return;
      ultimEnviament = Date.now();
      envia("streamlit:setComponentValue", { value: { n: Date.now() + Math.random(), accions: perEnviar.slice() }, dataType: "json" });
    }, 40);
  }
  setInterval(() => { if (perEnviar.length && Date.now() - ultimEnviament > 2500) programa(); }, 1000);
  window.addEventListener("message", function (e) {
    if (!e.data || e.data.type !== "streamlit:render") return;
    A = e.data.args || {};
    if (A.ack) perEnviar = perEnviar.filter((a) => A.ack.indexOf(a.id) < 0);
    if (A.lot && lotDemanat && A.lot.id === lotDemanat) {
      lotDemanat = null;
      if (M && A.lot.joc === M.joc && A.lot.op === M.op && A.lot.nivell === A.nivell) {
        M.cua = M.cua.concat(A.lot.problemes);
        if (!M.actual && vista === "mates") { seguentMates(); return; }
      }
    }
    if (A.partida && pendent && A.partida.id === pendent) {
      pendent = null;
      comencaPartida(A.partida);
    } else if (["partida", "carregant", "mates", "informe", "recta", "angles", "angles_tria", "llico", "angles_fi", "contes", "jocs", "joc_ang", "album", "familia", "llegir", "llegir_joc", "llegir_fi", "robot", "robot_fi", "sudoku", "sudoku_fi"].indexOf(vista) < 0) {
      const r = document.getElementById("rodet"), y = r ? r.scrollTop : 0;
      pinta();
      if (r) r.scrollTop = y;            // la mateixa pantalla refrescada: no ha de saltar a dalt
    }
    mostraAvisos();
  });
  envia("streamlit:componentReady");
  function adalt() { const r = document.getElementById("rodet"); if (r) r.scrollTop = 0; }
  function alcada() { envia("streamlit:setFrameHeight", { height: Math.max(window.innerHeight, 600) }); }
  window.addEventListener("resize", alcada);

  // ---------------------------------------------------------------- utilitats
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const punts = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const img = (nom) => "img/" + nom + ".png";

  let ac = null;
  function so(tipus) {
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      const notes = { toc: [[620, .045]], si: [[523, .09], [659, .09], [784, .18]], no: [[233, .22]],
        festa: [[523, .1], [659, .1], [784, .1], [1046, .3]] }[tipus];
      let t = ac.currentTime;
      for (const [f, d] of notes) {
        const o = ac.createOscillator(), g = ac.createGain();
        o.type = "triangle"; o.frequency.value = f;
        g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.16, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + d);
        o.connect(g).connect(ac.destination); o.start(t); o.stop(t + d + .03); t += d * .85;
      }
    } catch (e) { /* sense so, no passa res */ }
  }
  function parla(text) {
    const s = window.speechSynthesis; if (!s) return;
    s.cancel();
    const u = new SpeechSynthesisUtterance(text); u.lang = "ca-ES"; u.rate = .9;
    const v = s.getVoices().filter((x) => /^ca/i.test(x.lang))[0]; if (v) u.voice = v;
    s.speak(u);
  }
  function textVeu(q) {
    let t = q.text.toLowerCase().replace(/×/g, " per ").replace(/\+/g, " més ").replace(/−/g, " menys ").replace(/= \?/g, ", quant fa?");
    const ops = q.opcions.map((o) => o.toLowerCase().replace(/[^\p{L}\p{N}\s,.'€·:-]/gu, "").trim()).filter(Boolean);
    return t + ". " + ops.join(". ") + ".";
  }

  // aixafar i estirar a cada toc; l'acció arriba quan el bloc ja ha rebotat una mica
  document.addEventListener("pointerdown", (e) => { const b = e.target.closest("button"); if (b) b.classList.add("premut"); });
  ["pointerup", "pointercancel", "pointerleave"].forEach((ev) => document.addEventListener(ev, (e) => {
    const b = e.target.closest && e.target.closest("button"); if (!b) return;
    b.classList.remove("premut"); b.classList.remove("boing"); void b.offsetWidth; b.classList.add("boing");
  }, true));
  document.addEventListener("keydown", (e) => {
    const t = /^[0-9]$/.test(e.key) ? e.key : e.key === "Backspace" ? "esborra" : e.key === "Enter" ? "ok" : null;
    if (!t || (vista !== "mates" && vista !== "recta")) return;
    e.preventDefault();           // si no, Enter també premia el botó que tenia el focus i escrivia la xifra un altre cop
    if (vista === "mates") tecla(t); else if (vista === "recta") teclaRecta(t);
  });
  // Doble toc: després de «Continua» o de respondre, la pantalla nova surt al mateix lloc i el 2n toc d'un doble clic
  // queia sobre un botó nou (saltava una pàgina o responia sense voler). Un 2n toc AL MATEIX LLOC en menys de 300 ms
  // s'ignora; un toc deliberat en un altre lloc (✕, altaveu…) sí que val.
  const AVANCA = new Set(["ang_continua", "lg_continua", "ang_seg", "ang_comprova", "ang_op", "ang_resp", "lg_op", "resposta"]);
  let darrer = null;
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-fa]"); if (!b) return;
    const ara = performance.now();
    if (darrer && ara - darrer.t < 300 && Math.abs(e.clientX - darrer.x) < 40 && Math.abs(e.clientY - darrer.y) < 40) return;
    const fa = b.dataset.fa, arg = b.dataset.arg;
    darrer = AVANCA.has(fa) ? { t: ara, x: e.clientX, y: e.clientY } : null;
    so("toc");
    if (fa.indexOf("ang_") === 0 && fa !== "ang_inici" && fa !== "ang_cami") { accio(fa, arg); return; }
    if (fa.indexOf("lg_") === 0) { accioLg(fa, arg); return; }          // la veu a iOS només surt dins del toc
    setTimeout(() => accio(fa, arg), b.classList.contains("resposta") ? 0 : 170);
  });

  // ---------------------------------------------------------------- accions
  function accio(fa, arg) {
    if (/^(rb_|sd_)/.test(fa) || fa === "joc_inici") return accioLogica(fa, arg);
    if (fa === "bloc") {
      if (arg === "Concurs") { demana("obre", { bloc: arg }); vista = "categories"; pinta(); }
      else if (JOCS[arg]) { demana("obre", { bloc: arg }); comencaExercicis(arg); }
      else if (arg === "Recta") { demana("obre", { bloc: arg }); comencaRecta(RT ? RT.op : "suma"); }
      else if (arg === "Angles") { demana("obre", { bloc: arg }); obreAngles(); }
      else if (arg === "Llegir") { demana("obre", { bloc: arg }); pintaLlegir(); }
      else if (arg === "Robot") { demana("obre", { bloc: arg }); comencaRobot(); }
      else if (arg === "Sudoku") { demana("obre", { bloc: arg }); comencaSudoku(); }
      else demana("bloc", { bloc: arg });
    } else if (fa === "nivell") {
      if (arg === A.nivell) return;      // tocar el nivell ja triat esborrava la partida
      A.nivell = arg; demana("nivell", { nivell: arg });
      if (vista === "mates") comencaExercicis(M.joc, M.op);
      else if (vista === "recta") comencaRecta(RT.op);
      else if (vista === "robot") comencaRobot();
      else if (vista === "sudoku") comencaSudoku();
      else pinta();
    }
    else if (fa === "op") comencaExercicis(M.joc, arg);
    else if (fa === "repte_altre") comencaExercicis("Repte");
    else if (fa === "tecla") { if (vista === "recta") teclaRecta(arg); else tecla(arg); }
    else if (fa === "recta_op") comencaRecta(arg);
    else if (fa === "recta_inici") { enviaRecta(); vista = "inici"; pinta(); }
    else if (fa === "mates_inici") { enviaResultats(); vista = "inici"; pinta(); }
    else if (fa === "inici") { vista = "inici"; pinta(); }
    else if (fa === "categories") { vista = "categories"; pinta(); }
    else if (fa === "cat") { cat = arg; vista = "temes"; pinta(); }
    else if (fa === "tema") demanaPartida(arg);
    else if (fa === "resposta") respon(+arg);
    else if (fa === "escolta") parla(textVeu(P.preguntes[P.idx]));
    else if (fa === "sortir") { atura(); vista = cat ? "temes" : "categories"; pinta(); }
    else if (fa === "antic") demana("antic");
    else if (fa === "grup") demana("bloc", { bloc: "Concurs" });
    else if (fa === "ang_inici") { vista = "inici"; pinta(); }
    else if (fa === "ang_cami" || fa === "ang_surt" || fa === "ang_contes") {
      callaEn();
      const deConte = fa === "ang_contes" || (fa === "ang_surt" && L && L.ci != null);
      const deJoc = fa === "ang_surt" && L && L.repas;
      L = null; aturaJoc();
      if (deJoc) pintaJocs(); else if (deConte) pintaContes(); else { vista = "angles"; pintaAngles(false); }
    }
    else if (fa === "ang_jocs") { callaEn(); aturaJoc(); pintaJocs(); }
    else if (fa === "ang_tria") pintaTriaAngles();
    else if (fa === "ang_joc") { comencaJoc(arg); adalt(); }
    else if (fa === "ang_mem") memoriToc(+arg);
    else if (fa === "ang_cls") classificaToc(+arg);
    else if (fa === "ang_rap") rapidToc(arg);
    else if (fa === "ang_pcol") pintaColor(+arg);
    else if (fa === "ang_pobj") pintaObjecte(+arg);
    else if (fa === "ang_sons") sonsToc(+arg);
    else if (fa === "ang_dialeg") { comencaDialeg(+arg); adalt(); }
    else if (fa === "ang_resp") dialegToc(+arg);
    else if (fa === "ang_album") { callaEn(); aturaJoc(); pintaAlbum(); }
    else if (fa === "ang_familia") { callaEn(); aturaJoc(); pintaFamilia(); }
    else if (fa === "ang_grava") grava();
    else if (fa === "ang_seg") sayNext();
    else if (fa === "ang_jdiu") { if (G && G.diu) parlaEn(G.diu, false, G.id === "dialeg" ? ".bombolla.ara .mot" : ".joc-frase .mot"); }
    else if (fa === "ang_lentjoc") { if (G && G.diu) parlaEn(G.diu, true); }
    else if (fa === "ang_conte") { if (CONTES[+arg]) comencaConte(+arg); adalt(); }  // a pantalles baixes el ✕ quedava amagat a dalt
    else if (fa === "ang_ca") { const t = document.getElementById("trad"); if (t) { t.hidden = false; b_amaga("tradueix"); } }
    else if (fa === "ang_mot") { if (arg) parlaEn(arg); }
    else if (fa === "ang_llico") { const [u, l] = arg.split(":").map(Number); if (UNITATS[u] && oberta(u, l)) comencaLlico(u, l); }
    else if (fa === "ang_continua") { if (L) seguentAng(); }
    else if (fa === "ang_op") respostaAng(+arg);
    else if (fa === "ang_par") parellaAng(arg);
    else if (fa === "ang_fitxa" || fa === "ang_treu") fitxaAng(fa, +arg);
    else if (fa === "ang_comprova") comprovaFrase();
    else if (fa === "ang_lletra" || fa === "ang_casella") lletraAng(fa, +arg);
    else if (fa === "ang_escolta" || fa === "ang_lent") {
      if (L && L.actual) parlaEn(textAltaveu(), fa === "ang_lent", { pagina: ".text-conte .mot", pregunta: ".pregunta-en .mot", imatge: ".pregunta-en .mot" }[L.actual.t]);
    }
  }

  function demanaPartida(tema) {
    pendent = "p" + Date.now();
    vista = "carregant"; pinta();
    demana("comenca", { tema: tema, nivell: A.nivell, id: pendent });
  }

  // ---------------------------------------------------------------- pantalles
  function pinta() {
    if (!A) return;
    if (vista === "inici") pintaInici();
    else if (vista === "categories") pintaCategories();
    else if (vista === "temes") pintaTemes();
    else if (vista === "carregant") $app.innerHTML = "<p class='carregant'>Preparant les preguntes…</p>";
    else if (vista === "final") pintaFinal();
    adalt();
    alcada();
  }

  // Botons de navegació amb text: la fletxa sola no s'entenia (24 nov 2026, el Toni)
  const botoInici = (fa) => `<button class="nav inici" data-fa="${fa || "inici"}"><img src="${img("casa")}" alt="">Inici</button>`;
  const botoEnrere = (fa, text) => `<button class="nav" data-fa="${fa}"><span aria-hidden="true">‹</span> ${text}</button>`;

  function nivells() {
    return "<div class='nivells' role='group' aria-label='Nivell'>" + A.nivells.map((n) =>
      `<button data-fa="nivell" data-arg="${esc(n)}" aria-pressed="${n === A.nivell}">${esc(n)}</button>`).join("") + "</div>";
  }

  // PORTADA: tots els jocs en una pantalla, des de dalt de tot (el Toni, 21 des 2026: «subimos las aplicaciones arriba y
  // quitamos el muñeco»; «todo en una pantalla, que no hay demasiadas por ahora»). El nivell es tria dins de cada joc.
  function pintaInici() {
    const blocs = A.blocs.map((b, i) =>
      `<button class="gominola${b.nou ? " nou" : ""}" style="--c:${COLORS[i % COLORS.length]}" data-fa="bloc" data-arg="${esc(b.id)}">
        <img src="${img(b.img)}" alt=""><span class="nom">${esc(b.nom)}</span><span class="desc">${esc(b.desc)}</span></button>`).join("");
    $app.innerHTML = `<section class="graella" aria-label="Jocs">${blocs}</section>`;
  }

  function pintaCategories() {
    const cats = A.categories.map((c, i) =>
      `<button class="gominola" style="--c:${COLORS[(i + 2) % COLORS.length]}" data-fa="cat" data-arg="${esc(c.id)}">
        <img src="${img(c.img)}" alt=""><span class="nom">${esc(c.nom)}</span><span class="desc">${c.temes.length} temes</span></button>`).join("");
    $app.innerHTML = `
      <nav class="navegacio">${botoInici()}</nav>
      <div class="barra"><img class="mini" src="${img("concurs")}" alt=""><h1>Kahoot</h1></div>
      <p class="ajuda">Tria de què vols les preguntes. ${A.n_preguntes} preguntes, com més ràpid, més punts!</p>
      ${nivells()}
      <section class="categories">
        <button class="gominola" style="--c:#E8701F" data-fa="tema" data-arg="barreja">
          <img src="${img("barreja")}" alt=""><span class="nom">Barreja de tot</span><span class="desc">Una mica de cada</span></button>
        ${cats}
      </section>
      <h2 class="seccio">Tota la classe alhora</h2>
      <button class="targeta-grup" data-fa="grup">
        <img src="${img("festa")}" alt="">
        <span><b>Kahoot en grup</b>Una pantalla gran per a tothom i cada nen o nena respon amb el seu mòbil o tauleta.</span>
        <span class="fletxa" aria-hidden="true">›</span></button>`;
  }

  function pintaTemes() {
    const c = A.categories.find((x) => x.id === cat);
    const rec = (t) => { const r = A.records[t + "|" + A.nivell]; return r ? `<span class="rec">🏆 ${punts(r)}</span>` : ""; };
    const temes = [`<button class="tema barreja" data-fa="tema" data-arg="barreja_${esc(c.id)}">🎲 Barreja${rec("barreja_" + c.id)}</button>`]
      .concat(c.temes.map((t) => `<button class="tema" data-fa="tema" data-arg="${esc(t.id)}">${esc(t.nom)}${rec(t.id)}</button>`)).join("");
    $app.innerHTML = `
      <nav class="navegacio">${botoEnrere("categories", "Categories")}${botoInici()}</nav>
      <div class="barra"><img class="mini" src="${img(c.img)}" alt=""><h1>${esc(c.nom)}</h1></div>
      ${nivells()}
      <section class="temes">${temes}</section>`;
  }

  // ---------------------------------------------------------------- EXERCICIS AMB TECLAT
  // Un sol motor per a MATES (operacions), CÀLCUL MENTAL (12 tipus) i REPTE (10 barrejats + informe).
  const JOCS = {
    Mates: { titol: "Mates", img: "mates", ops: [["Sumes", "➕ Sumes"], ["Restes", "➖ Restes"], ["Multiplicació", "✖️ Multiplicacions"]] },
    Calcul: { titol: "Càlcul mental", img: "calcul", ops: null },
    Repte: { titol: "Repte", img: "repte", ops: null },
  };
  const REPTE_LEN = 10;

  function comencaExercicis(joc, op) {
    enviaResultats();
    const ops = joc === "Calcul" ? A.calcul_tipus : JOCS[joc].ops;
    op = op || (M && M.joc === joc ? M.op : (ops ? ops[0][0] : ""));
    M = { joc: joc, op: op, cua: [], actual: null, escrit: "", intents: 0,
          punts: M ? M.punts : 0, ratxa: M ? M.ratxa : 0, pendents: [],
          repte: joc === "Repte" ? { i: 0, ok: 0, log: [], t0: performance.now() } : null };
    lotDemanat = null;
    vista = "mates";
    pintaMates();
    adalt();                 // si venim de la portada baixada, el joc comença a dalt
    demanaLot();
  }
  function demanaLot() {
    if (lotDemanat) return;
    lotDemanat = "l" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    demana("lot", { joc: M.joc, op: M.op, nivell: A.nivell, id: lotDemanat });
  }
  function enviaResultats() {
    if (M && M.pendents.length) { demana("resultats", { respostes: M.pendents, repte: !!(M.repte && M.repte.i >= REPTE_LEN) }); M.pendents = []; }
  }
  function seguentMates() {
    if (M.repte && M.repte.i >= REPTE_LEN) return informeRepte();
    M.actual = M.cua.shift() || null; M.escrit = ""; M.intents = 0;
    if (!M.repte && M.cua.length < 4) demanaLot();
    pintaMates();
  }

  function caixaEscrit() {
    return `<span class="escrit${M.escrit ? "" : " buit"}" id="escrit">${M.escrit ? esc(M.escrit) : "?"}</span>`;
  }
  function enunciatHtml(p) {
    // si l'enunciat ja porta "?" (7 + ? = 10), la casella va al seu lloc; si no, va al final
    let t = esc(p[0]).replace(/ x /g, " × ").replace(/ - /g, " − ");
    // piràmide: la resposta s'escriu a la pedra de dalt (abans hi havia un segon "?" a sota que confonia)
    if (p[2]) return `<div class="piramide">${p[2].replace("<div class='brick ask'>?</div>", "<div class='brick ask'>" + caixaEscrit() + "</div>")}</div>`;
    const llarg = p[0].length > 16;
    t = t.indexOf("?") >= 0 ? t.replace("?", caixaEscrit()) : t + " = " + caixaEscrit();
    return `<p class="operacio${llarg ? " llarga" : ""}">${t}</p>`;
  }

  function pintaMates() {
    const J = JOCS[M.joc];
    const ops = M.joc === "Calcul" ? A.calcul_tipus : J.ops;
    const triaOps = ops ? `<div class="ops${M.joc === "Calcul" ? " moltes" : ""}" role="group" aria-label="Tipus">${ops.map(([op, nom]) =>
      `<button class="op-tria" aria-pressed="${M.op === op}" data-fa="op" data-arg="${esc(op)}">${esc(nom)}</button>`).join("")}</div>` : "";
    const p = M.actual;
    const comptador = M.repte ? `<p class="ajuda">Exercici ${Math.min(M.repte.i + 1, REPTE_LEN)} de ${REPTE_LEN}</p>` : "";
    const tecles = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "esborra", "0", "ok"].map((t) =>
      `<button class="tecla${t === "ok" ? " ok" : t === "esborra" ? " esborra" : ""}" data-fa="tecla" data-arg="${t}"
        aria-label="${t === "ok" ? "Comprovar" : t === "esborra" ? "Esborrar" : t}">${t === "ok" ? "✓" : t === "esborra" ? "⌫" : t}</button>`).join("");
    $app.innerHTML = `
      <nav class="navegacio">${botoInici("mates_inici")}</nav>
      <div class="barra"><img class="mini" src="${img(J.img)}" alt=""><h1>${J.titol}</h1>
        <span class="xips"><span class="xip">⭐ ${M.punts}</span><span class="xip">🔥 ${M.ratxa}</span></span></div>
      ${nivells()}
      ${triaOps}${comptador}
      <section class="exercici">
        <div class="pregunta mates-pregunta">${p && p[4] ? `<p class="consigna">${esc(p[4])}</p>` : ""}${p ? enunciatHtml(p) : "<p class='carregant'>Preparant…</p>"}</div>
        <p class="avis" id="avis"></p>
        <div class="teclat">${tecles}</div>
      </section>`;
    const fila = document.querySelector(".ops.moltes"), sel = fila && fila.querySelector('[aria-pressed="true"]');
    if (sel) fila.scrollLeft = sel.offsetLeft - fila.clientWidth / 2 + sel.clientWidth / 2;   // el tipus triat, a la vista
    alcada();
  }

  function tecla(t) {
    if (!M || !M.actual || M.bloquejat) return;
    if (t === "esborra") M.escrit = M.escrit.slice(0, -1);
    else if (t === "ok") return comprova();
    else if (M.escrit.length < 5) M.escrit += t;
    const e = document.getElementById("escrit");
    e.textContent = M.escrit || "?"; e.classList.toggle("buit", !M.escrit);
  }

  function apunta(be) {
    M.pendents.push(be);
    if (M.repte) {
      M.repte.i += 1; M.repte.ok += be ? 1 : 0;
      M.repte.log.push({ tipus: M.actual[3] || "", be: be });
    }
  }

  // el següent exercici només si encara som a la MATEIXA partida: si no, «Inici» just després d'encertar tornava a Mates
  function seguira(ms) {
    const m = M;
    setTimeout(() => { if (M !== m || vista !== "mates") return; M.bloquejat = false; seguentMates(); }, ms);
  }
  function comprova() {
    if (!M.escrit) return;
    const bona = +M.escrit === M.actual[1];
    const avis = document.getElementById("avis");
    if (bona) {
      M.punts += 1; M.ratxa += 1; apunta(true);
      avis.className = "avis si"; avis.textContent = ["Molt bé!", "Ho has clavat!", "Genial!", "Correcte!"][Math.floor(Math.random() * 4)];
      so("si"); confeti(18);
      document.querySelector(".mates-pregunta").classList.add("encert");
      M.bloquejat = true;
      seguira(1300);
    } else if (M.intents === 0) {
      M.intents = 1; so("no");
      avis.className = "avis no"; avis.textContent = "Gairebé! Torna-ho a provar";
      const c = document.querySelector(".mates-pregunta"); c.classList.remove("malament"); void c.offsetWidth; c.classList.add("malament");
      M.escrit = ""; const e = document.getElementById("escrit"); e.textContent = "?"; e.classList.add("buit");
    } else {
      M.ratxa = 0; apunta(false); so("no");
      avis.className = "avis no"; avis.textContent = "Era " + M.actual[1] + ". Seguim!";
      const e = document.getElementById("escrit"); e.textContent = M.actual[1]; e.classList.add("solucio");
      M.bloquejat = true;
      seguira(2000);
    }
    if (M.pendents.length >= 5 || (M.repte && M.repte.i >= REPTE_LEN)) enviaResultats();   // de cinc en cinc
  }

  function informeRepte() {
    const r = M.repte;
    const pct = Math.round(100 * r.ok / REPTE_LEN);
    const s = Math.round((performance.now() - r.t0) / 1000);
    const nota = pct >= 90 ? "Excel·lent!" : pct >= 70 ? "Molt bé!" : pct >= 50 ? "Bon treball!" : "Seguim practicant!";
    const fallats = {};
    r.log.forEach((e) => { if (!e.be) fallats[e.tipus || "Càlcul"] = (fallats[e.tipus || "Càlcul"] || 0) + 1; });
    const repassar = Object.keys(fallats).sort((a, b) => fallats[b] - fallats[a]).map((k) => `${esc(k)}: ${fallats[k]}`).join(" · ");
    vista = "informe";
    so("festa"); confeti(40);
    $app.innerHTML = `
      <section class="final">
        <img class="mascota arriba" src="img/mascota.png" alt="">
        <h1>${nota}</h1>
        <div class="xifra">${r.ok} de ${REPTE_LEN}</div>
        <div class="xips centrat"><span class="xip">🎯 ${pct}%</span><span class="xip">⏱️ ${Math.floor(s / 60)}m ${s % 60}s</span><span class="xip">📈 ${esc(A.nivell)}</span></div>
        <p class="rec">${repassar ? "A repassar: <b>" + repassar + "</b>" : "Cap error. Impecable! ✨"}</p>
        <div class="botons">
          <button class="boto" style="--c:#12A982" data-fa="repte_altre">Un altre repte</button>
          <button class="boto" style="--c:#2F8FEA" data-fa="inici">Inici</button>
        </div>
      </section>`;
    adalt();
  }

  // ---------------------------------------------------------------- RECTA NUMÈRICA
  // 24 + 17: salt de +10 fins al 34 i salt de +7 fins al 41; cada parada és una casella per omplir.
  // Les sumes van cap a la dreta i les restes cap a l'esquerra, com a l'escola (24 nov 2026, el Toni).
  let RT = null;
  const rnd = (a, b) => a + Math.floor(Math.random() * (b - a + 1));

  function genRecta(nivell, op) {
    let a, b;
    const sensRodo = (x) => x % 10 === 0 ? x + rnd(1, 9) : x;   // abans de triar a: la resta mai pot quedar negativa
    if (nivell === "Fàcil") { b = sensRodo(rnd(11, 29)); a = op === "suma" ? rnd(11, 60) : rnd(b + 5, 90); }
    else if (nivell === "Normal") { b = sensRodo(rnd(21, 39)); a = op === "suma" ? rnd(15, 59) : rnd(b + 10, 99); }
    else { b = sensRodo(rnd(21, 49)); a = op === "suma" ? rnd(101, 499) : rnd(b + 40, 599); }
    // Com a classe (Innovamat, linia numerica buida): primer les desenes, de 10 en 10 i una a una,
    // i al final les unitats. 210 + 43 -> 220, 230, 240, 250, 253.
    const salts = Array(Math.floor(b / 10)).fill(10);
    salts.push(b % 10);
    const punts = [a];
    salts.forEach((sx) => punts.push(punts[punts.length - 1] + (op === "suma" ? sx : -sx)));
    return { a: a, b: b, op: op, salts: salts, punts: punts };
  }

  function comencaRecta(op) {
    enviaRecta();
    RT = { op: op, punts: RT ? RT.punts : 0, ratxa: RT ? RT.ratxa : 0, pendents: [] };
    vista = "recta";
    novaRecta();
    adalt();
  }
  function enviaRecta() {
    if (RT && RT.pendents.length) { demana("resultats", { respostes: RT.pendents }); RT.pendents = []; }
  }
  function novaRecta() {
    RT.p = genRecta(A.nivell, RT.op);
    RT.actiu = 1; RT.escrit = ""; RT.intents = 0; RT.errors = 0;
    RT.fets = [String(RT.p.a)];              // el que hi ha escrit a cada casella
    RT.estat = ["donat"];                     // donat | be | ajuda
    pintaRecta();
  }

  function rectaSvg() {
    const p = RT.p, n = p.salts.length, W = 360, H = 170, Y = 92, M = 34;
    const amples = p.salts.map((sx) => sx >= 10 ? 1 : .85);   // no cal que siguin proporcionals; així les caselles no es trepitgen
    const total = amples.reduce((x, y) => x + y, 0);
    const xs = [0];
    amples.forEach((w) => xs.push(xs[xs.length - 1] + (W - 2 * M) * w / total));
    const X = (i) => p.op === "suma" ? M + xs[i] : W - M - xs[i];
    const CW = Math.min(54, Math.min(...xs.slice(1).map((x, i) => x - xs[i])) - 4);   // amplada de casella
    let svg = `<svg class="recta-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Recta numèrica">`;
    svg += `<line x1="8" y1="${Y}" x2="${W - 8}" y2="${Y}" stroke="#3B2A5C" stroke-width="4" stroke-linecap="round"/>`;
    svg += p.op === "suma" ? `<path d="M${W - 18} ${Y - 8} L${W - 6} ${Y} L${W - 18} ${Y + 8}" fill="none" stroke="#3B2A5C" stroke-width="4" stroke-linecap="round"/>`
                           : `<path d="M18 ${Y - 8} L6 ${Y} L18 ${Y + 8}" fill="none" stroke="#3B2A5C" stroke-width="4" stroke-linecap="round"/>`;
    for (let i = 0; i < n; i++) {
      const x1 = X(i), x2 = X(i + 1), h = Math.min(30, 14 + Math.abs(x2 - x1) * .16), mig = (x1 + x2) / 2;   // l'etiqueta mai surt per dalt
      const fet = i < RT.actiu - 0 && RT.estat[i + 1];
      svg += `<path d="M${x1} ${Y - 6} Q${mig} ${Y - 6 - 2 * h} ${x2} ${Y - 6}" fill="none" stroke="${fet ? "#12A982" : "#7A5AF0"}" stroke-width="4" stroke-dasharray="${fet ? "0" : "7 6"}" stroke-linecap="round"/>`;
      svg += `<path d="M${x2 - (p.op === "suma" ? 9 : -9)} ${Y - 14} L${x2} ${Y - 5} L${x2 - (p.op === "suma" ? 1 : -1)} ${Y - 17}" fill="none" stroke="${fet ? "#12A982" : "#7A5AF0"}" stroke-width="4" stroke-linecap="round"/>`;
      svg += `<text x="${mig}" y="${Y - 12 - h}" text-anchor="middle" class="salt">${p.op === "suma" ? "+" : "−"}${p.salts[i]}</text>`;
    }
    for (let i = 0; i <= n; i++) {
      const x = X(i), est = RT.estat[i], actiu = i === RT.actiu;
      const val = i === RT.actiu ? (RT.escrit || "?") : (RT.fets[i] || "");
      const cls = est === "donat" ? "donat" : est === "be" ? "be" : est === "ajuda" ? "ajuda" : actiu ? "actiu" : "buida";
      svg += `<line x1="${x}" y1="${Y - 9}" x2="${x}" y2="${Y + 9}" stroke="#3B2A5C" stroke-width="4" stroke-linecap="round"/>`;
      svg += `<g class="caixa ${cls}"><rect x="${x - CW / 2}" y="${Y + 18}" width="${CW}" height="40" rx="12"/>
              <text x="${x}" y="${Y + 46}" text-anchor="middle">${esc(val)}</text></g>`;
    }
    return svg + "</svg>";
  }

  function consignaRecta() {
    const p = RT.p, i = RT.actiu, n = p.salts.length;
    if (i > n) return "Fet!";
    const salt = (p.op === "suma" ? "+" : "−") + p.salts[i - 1];
    const v = +RT.fets[i - 1], des = (v === 1 || v === 11) ? `des de l'${v}` : `des del ${v}`;   // l'u i l'onze s'apostrofen
    return i < n ? `Salt ${i} de ${n}: ${des}, fes ${salt}. On arribes?`
                 : `Últim salt: ${des}, fes ${salt}. Aquesta casella és el resultat!`;
  }

  function pintaRecta() {
    const p = RT.p, signe = p.op === "suma" ? "+" : "−";
    const ultim = RT.estat[p.punts.length - 1];
    const tecles = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "esborra", "0", "ok"].map((t) =>
      `<button class="tecla${t === "ok" ? " ok" : t === "esborra" ? " esborra" : ""}" data-fa="tecla" data-arg="${t}"
        aria-label="${t === "ok" ? "Comprovar" : t === "esborra" ? "Esborrar" : t}">${t === "ok" ? "✓" : t === "esborra" ? "⌫" : t}</button>`).join("");
    $app.innerHTML = `
      <nav class="navegacio">${botoInici("recta_inici")}</nav>
      <div class="barra"><img class="mini" src="${img("recta")}" alt=""><h1>Recta numèrica</h1>
        <span class="xips"><span class="xip">⭐ ${RT.punts}</span><span class="xip">🔥 ${RT.ratxa}</span></span></div>
      ${nivells()}
      <div class="ops" role="group" aria-label="Operació">
        <button class="op-tria" aria-pressed="${RT.op === "suma"}" data-fa="recta_op" data-arg="suma">➕ Sumes ➡️</button>
        <button class="op-tria" aria-pressed="${RT.op === "resta"}" data-fa="recta_op" data-arg="resta">⬅️ Restes ➖</button></div>
      <section class="exercici">
        <div class="pregunta mates-pregunta recta">
          <p class="consigna">${consignaRecta()}</p>
          <p class="operacio llarga">${p.a} ${signe} ${p.b} = <span class="escrit${ultim ? " solucio" : " buit"}">${ultim ? RT.fets[p.punts.length - 1] : "?"}</span></p>
          ${rectaSvg()}
        </div>
        <p class="avis" id="avis"></p>
        <div class="teclat">${tecles}</div>
      </section>`;
    alcada();
  }

  function teclaRecta(t) {
    if (!RT || RT.bloquejat) return;
    if (t === "esborra") RT.escrit = RT.escrit.slice(0, -1);
    else if (t === "ok") return comprovaRecta();
    else if (RT.escrit.length < 4) RT.escrit += t;
    const caixa = document.querySelectorAll(".recta-svg .caixa")[RT.actiu];
    if (caixa) caixa.querySelector("text").textContent = RT.escrit || "?";
  }

  function comprovaRecta() {
    if (!RT.escrit) return;
    const p = RT.p, i = RT.actiu, bona = +RT.escrit === p.punts[i];
    const ultima = i === p.punts.length - 1;
    const avisa = (cls, text) => { const a = document.getElementById("avis"); a.className = "avis " + cls; a.textContent = text; };
    if (bona || RT.intents >= 1) {
      if (!bona) RT.errors += 1;
      RT.fets[i] = String(p.punts[i]); RT.estat[i] = bona ? "be" : "ajuda";
      RT.actiu = i + 1; RT.escrit = ""; RT.intents = 0;
      pintaRecta();
      if (!ultima) {
        if (bona) { so("toc"); avisa("si", "Molt bé! Ara el salt següent"); }
        else { so("no"); avisa("no", "Era " + p.punts[i] + ". Seguim saltant!"); }
        return;
      }
      const be = RT.errors === 0;
      RT.pendents.push(be);
      if (be) { RT.punts += 1; RT.ratxa += 1; so("si"); confeti(22); avisa("si", `Molt bé! ${p.a} ${p.op === "suma" ? "+" : "−"} ${p.b} = ${p.punts[i]}`); }
      else { RT.ratxa = 0; so("no"); avisa("no", `${p.a} ${p.op === "suma" ? "+" : "−"} ${p.b} = ${p.punts[i]}. La pròxima, segur!`); }
      document.querySelectorAll(".xip")[0].textContent = "⭐ " + RT.punts;
      document.querySelectorAll(".xip")[1].textContent = "🔥 " + RT.ratxa;
      if (RT.pendents.length >= 5) enviaRecta();
      RT.bloquejat = true;
      setTimeout(() => { if (vista !== "recta" || !RT || RT.p !== p) return; RT.bloquejat = false; novaRecta(); }, 2300);
    } else {
      RT.intents = 1; so("no"); avisa("no", "Gairebé! Torna-ho a provar");
      RT.escrit = "";
      const caixa = document.querySelectorAll(".recta-svg .caixa")[i];
      caixa.querySelector("text").textContent = "?";
      caixa.classList.remove("tremola"); void caixa.getBoundingClientRect(); caixa.classList.add("tremola");
    }
  }

  // ---------------------------------------------------------------- partida
  let rellotge = null;
  function atura() { if (rellotge) clearInterval(rellotge); rellotge = null; if (window.speechSynthesis) speechSynthesis.cancel(); }

  function comencaPartida(p) {
    P = { tema: p.tema, nivell: p.nivell, segons: p.segons, preguntes: p.preguntes, idx: 0, punts: 0, encerts: 0, respostes: [],
          record: p.record || 0 };
    vista = "partida";
    mostraPregunta();
  }

  function mostraPregunta() {
    const q = P.preguntes[P.idx];
    P.t0 = performance.now(); P.respost = false;
    const llarg = q.emoji.replace(/<[^>]+>|\s|️/g, "").length > 4;
    const C = 2 * Math.PI * 34;
    $app.innerHTML = `
      <section class="partida">
        <div class="marcador"><span>${P.idx + 1} de ${P.preguntes.length}</span>
          <div class="rellotge" role="timer" aria-label="Segons que queden">
            <svg width="78" height="78" viewBox="0 0 78 78"><circle cx="39" cy="39" r="34" fill="#fff" stroke="rgba(59,42,92,.12)" stroke-width="8"/>
            <circle id="arc" cx="39" cy="39" r="34" fill="none" stroke="#12A982" stroke-width="8" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="0"/></svg>
            <span class="num" id="num">${P.segons}</span></div>
          <span class="punts">⭐ ${punts(P.punts)}</span></div>
        <div class="pregunta">
          ${q.emoji ? `<div class="dibuix${llarg ? " llarg" : ""}">${q.emoji}</div>` : ""}
          <p class="enunciat">${esc(q.text)}</p>
          <button class="escolta" data-fa="escolta"><img src="${img("altaveu")}" alt="">Escolta</button>
        </div>
        <p class="avis" id="avis"></p>
        <div class="respostes">${q.opcions.map((o, i) =>
          `<button class="resposta" style="--c:${RESP[i][1]}" data-fa="resposta" data-arg="${i}"><span class="forma" aria-hidden="true">${RESP[i][0]}</span>${esc(o)}</button>`).join("")}</div>
        <div class="sortida"><button class="boto-sortir" data-fa="sortir">🚪 Sortir de la partida</button></div>
      </section>`;
    adalt();
    atura();
    rellotge = setInterval(() => {
      const passat = (performance.now() - P.t0) / 1000, queda = Math.max(0, P.segons - passat);
      const num = document.getElementById("num"), arc = document.getElementById("arc");
      if (!num) return;
      num.textContent = Math.ceil(queda);
      arc.setAttribute("stroke-dashoffset", String(C * (1 - queda / P.segons)));
      arc.setAttribute("stroke", queda <= 5 ? "#F2544A" : "#12A982");
      num.parentElement.classList.toggle("poc", queda <= 5);
      if (queda <= 0) respon(null);
    }, 100);
  }

  function respon(i) {
    if (!P || P.respost) return;
    P.respost = true; atura();
    const q = P.preguntes[P.idx];
    const t = (performance.now() - P.t0) / 1000;
    const be = i === q.correcta;
    const guanya = be ? Math.round(1000 * (1 - Math.min(t, P.segons) / (2 * P.segons))) : 0;
    P.punts += guanya; P.encerts += be ? 1 : 0;
    if (i !== null) P.respostes.push(be);             // el temps esgotat no resta
    document.querySelectorAll(".resposta").forEach((b, k) => {
      b.disabled = true;
      if (k === q.correcta) b.classList.add("bona");
      else if (k === i) b.classList.add("malament");
      else b.classList.add("apagada");
    });
    const avis = document.getElementById("avis");
    if (be) { avis.className = "avis si"; avis.textContent = `Correcte! +${guanya}`; so("si"); confeti(14); }
    else if (i === null) { avis.className = "avis no"; avis.textContent = "S'ha acabat el temps!"; so("no"); }
    else { avis.className = "avis no"; avis.textContent = "Gairebé! Era aquesta"; so("no"); }
    document.querySelector(".punts").textContent = "⭐ " + punts(P.punts);
    const p = P;
    setTimeout(() => {
      if (vista !== "partida" || P !== p) return;
      P.idx += 1;
      if (P.idx < P.preguntes.length) mostraPregunta();
      else acaba();
    }, PAUSA);
  }

  function acaba() {
    vista = "final";
    const clau = P.tema + "|" + P.nivell;
    P.nouRecord = P.punts > (A.records[clau] || 0) && (A.records[clau] || 0) > 0;
    P.primer = !(A.records[clau] > 0);
    demana("final", { tema: P.tema, nivell: P.nivell, punts: P.punts, encerts: P.encerts, respostes: P.respostes });
    pinta(); so("festa"); confeti(40);
  }

  function pintaFinal() {
    const rec = P.nouRecord ? `<p class="rec nou">🏆 Nou rècord!</p>`
      : P.primer ? `<p class="rec">Aquest és el teu primer rècord en aquest tema.</p>`
      : `<p class="rec">El teu rècord: ⭐ ${punts(A.records[P.tema + "|" + P.nivell] || 0)}</p>`;
    $app.innerHTML = `
      <section class="final">
        <img class="mascota arriba" src="img/mascota.png" alt="">
        <h1>${P.encerts >= P.preguntes.length * .7 ? "Molt bé!" : "Bona feina!"}</h1>
        <p>Has encertat ${P.encerts} de ${P.preguntes.length}</p>
        <div class="xifra">⭐ ${punts(P.punts)}</div>
        ${rec}
        <div class="botons">
          <button class="boto" style="--c:#12A982" data-fa="tema" data-arg="${esc(P.tema)}">Tornar a jugar</button>
          <button class="boto" style="--c:#7A5AF0" data-fa="${cat ? "cat" : "categories"}" data-arg="${esc(cat || "")}">Un altre tema</button>
          <button class="boto" style="--c:#2F8FEA" data-fa="inici">Inici</button>
        </div>
      </section>`;
  }

  // ---------------------------------------------------------------- celebracions
  function confeti(n) {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    for (let k = 0; k < n; k++) {
      const c = document.createElement("i");
      c.className = "confeti";
      c.style.left = Math.random() * 100 + "vw";
      c.style.background = COLORS[k % COLORS.length];
      c.style.animationDelay = Math.random() * 300 + "ms";
      c.style.animationDuration = 1000 + Math.random() * 900 + "ms";
      document.body.appendChild(c);
      setTimeout(() => c.remove(), 2400);
    }
  }

  // ---------------------------------------------------------------- ANGLÈS (20 des 2026)
  // Camí de lliçons per unitats (contingut a angles_dades.js). Tot passa aquí; el progrés queda NOMÉS en aquest
  // dispositiu (localStorage), sense noms. A Python només li diem que s'ha obert i quantes n'ha encertat.
  const UNITATS = (window.ANGLES || []).map((u, ui) => Object.assign({}, u, {
    w: u.w.map((x) => ({ en: x[0], ca: x[1], e: x[2], p: !!x[3], u: ui })) }));
  const TOTES = [].concat(...UNITATS.map((u) => u.w));
  const CONTES = window.CONTES || [];
  const CLAU_ANG = "am_angles";
  let AG = null;           // {fet: {"u:l": estrelles}, contes: {id: estrelles}, dies: ["2026-12-20", ...]}
  let L = null;            // lliçó en curs

  const barreja = (v) => { v = v.slice(); for (let i = v.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [v[i], v[j]] = [v[j], v[i]]; } return v; };
  const dia = (d) => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  function agCarrega() {
    if (AG) return AG;
    try { AG = JSON.parse(localStorage.getItem(CLAU_ANG) || "null"); } catch (e) { AG = null; }
    if (!AG || typeof AG !== "object") AG = {};
    AG.fet = AG.fet && typeof AG.fet === "object" ? AG.fet : {};
    AG.contes = AG.contes && typeof AG.contes === "object" ? AG.contes : {};
    AG.jocs = AG.jocs && typeof AG.jocs === "object" ? AG.jocs : {};
    AG.dies = Array.isArray(AG.dies) ? AG.dies.slice(-60) : [];
    return AG;
  }
  function agDesa() { try { localStorage.setItem(CLAU_ANG, JSON.stringify(AG)); } catch (e) { /* mode privat: no es desa */ } }
  function ratxaDies() {
    const s = new Set(agCarrega().dies), d = new Date();
    if (!s.has(dia(d))) d.setDate(d.getDate() - 1);
    let n = 0; while (s.has(dia(d))) { n++; d.setDate(d.getDate() - 1); }
    return n;
  }
  const suma = (o) => Object.values(o).reduce((a, b) => a + (+b || 0), 0);
  const estrellesTotals = () => { agCarrega(); return suma(AG.fet) + suma(AG.contes) + suma(AG.jocs); };
  function b_amaga(id) { const e = document.getElementById(id); if (e) e.hidden = true; }

  function llicons(u) {
    const n = u.w.length, k = Math.max(1, Math.round(n / 4.5)), mida = Math.ceil(n / k), ls = [];
    for (let i = 0; i < k; i++) ls.push({ tipus: "noves", w: u.w.slice(i * mida, (i + 1) * mida) });
    ls.push({ tipus: "frases" }, { tipus: "gramatica" }, { tipus: "repas" });
    return ls;
  }
  const oberta = (ui, li) => li === 0 || !!agCarrega().fet[ui + ":" + (li - 1)];

  // Veu gravada (21 des 2026, el Toni: «la persona que habla no es muy fina»): tot el que diu el joc està gravat amb una veu
  // britànica (veu/*.mp3, eines/grava_veu.py). Si un text no hi és, fa servir la veu del mòbil com abans.
  // Un sol element d'àudio: a l'iPhone, un cop ha sonat dins d'un toc, després també pot sonar sol (pas automàtic).
  const AUDIO = typeof Audio === "function" ? new Audio() : null;
  const clauVeu = (t) => t.replace(/[“”«»"]/g, "").replace(/…/g, ".").replace(/\s+/g, " ").trim().toLowerCase();
  const fitxerVeu = (t) => { const f = window.VEU && window.VEU[clauVeu(t)]; return f ? "veu/" + f + ".mp3" : null; };
  let karaoke = null;
  function aturaKaraoke() {
    if (karaoke) cancelAnimationFrame(karaoke.raf);
    karaoke = null;
    document.querySelectorAll(".mot.diu").forEach((m) => m.classList.remove("diu"));
  }
  // il·lumina cada paraula mentre sona (com els contes de Duolingo ABC): repartit pel llarg de cada paraula i les pauses
  function iniciaKaraoke(sel, durada) {
    const mots = [...document.querySelectorAll(sel)]; if (!mots.length) return;
    const pes = mots.map((m) => m.textContent.length + 2 + (/[.!?,…]$/.test(m.textContent) ? 4 : 0));
    const total = pes.reduce((a, b) => a + b, 0), inici = performance.now();
    karaoke = { raf: 0 };
    const pas = () => {
      const d = AUDIO && AUDIO.src && isFinite(AUDIO.duration) && AUDIO.duration > 0 ? AUDIO.currentTime / AUDIO.duration
        : (performance.now() - inici) / durada();
      let acc = 0, i = 0;
      while (i < pes.length - 1 && (acc + pes[i]) / total < d) { acc += pes[i]; i++; }
      mots.forEach((m, k) => m.classList.toggle("diu", k === i && d < .995));
      if (d < .995 && karaoke) karaoke.raf = requestAnimationFrame(pas); else aturaKaraoke();
    };
    karaoke.raf = requestAnimationFrame(pas);
  }
  function callaEn() {
    aturaKaraoke();
    if (AUDIO) { AUDIO.pause(); AUDIO.removeAttribute("src"); }
    if (window.speechSynthesis) speechSynthesis.cancel();
  }
  function precarrega(t) { const f = t && fitxerVeu(t); if (f) { const a = new Audio(); a.preload = "auto"; a.src = f; } }
  function parlaEn(text, lent, sel) {
    if (window.__dit) window.__dit.push(text);           // només per a les proves
    callaEn();
    const f = fitxerVeu(text);
    if (f && AUDIO) {
      AUDIO.src = f; AUDIO.playbackRate = lent ? .7 : 1;
      const pr = AUDIO.play();
      // AbortError = l'ha tallat un àudio nou o callaEn(): no és cap fallada. Abans hi posàvem la veu del mòbil a sobre
      // (verificador 21 des 2026). Només si aquest mateix MP3 no es pot reproduir, fem servir la veu del sistema.
      if (pr && pr.catch) pr.catch((e) => {
        if ((e && e.name === "AbortError") || AUDIO.getAttribute("src") !== f) return;
        AUDIO.removeAttribute("src"); parlaSintesi(text, lent);
      });
    } else parlaSintesi(text, lent);
    if (sel) iniciaKaraoke(sel, () => text.split(" ").length * (lent ? 700 : 430));
  }
  let veuEn = null;
  function parlaSintesi(text, lent) {
    const s = window.speechSynthesis; if (!s) return;
    s.cancel();
    const u = new SpeechSynthesisUtterance(text); u.lang = "en-GB"; u.rate = lent ? .55 : .85;
    if (!veuEn) { const vs = s.getVoices(); veuEn = vs.find((x) => /^en[-_]GB/i.test(x.lang)) || vs.find((x) => /^en/i.test(x.lang)) || null; }
    if (veuEn) u.voice = veuEn;
    s.speak(u);
  }

  // ---- el camí
  // En entrar a Anglès, primer una tria gran i explicada (el Toni, 21 des 2026: «un filtro inicial cuando entras a inglés,
  // que escojan contes, palabras o juegos… explicando qué es cada cosa»). Les pestanyes només surten després de triar.
  function obreAngles() { pintaTriaAngles(); }
  function pintaTriaAngles() {
    vista = "angles_tria"; agCarrega(); callaEn(); aturaJoc(); L = null;
    const nT = UNITATS.length;
    const porta = (fa, e, c, titol, que, quant) => `<button class="tria" style="--c:${c}" data-fa="${fa}">
        <span class="tria-e" aria-hidden="true">${e}</span>
        <span class="tria-t"><b>${titol}</b><span class="tria-que">${que}</span><span class="tria-quant">${quant}</span></span></button>`;
    $app.innerHTML = `
      <nav class="navegacio">${botoInici("ang_inici")}</nav>
      <div class="barra"><img class="mini" src="${img("angles")}" alt=""><h1>Anglès</h1>
        <span class="xips"><span class="xip" title="Dies seguits">🔥 ${ratxaDies()}</span><button class="xip" data-fa="ang_album" aria-label="Àlbum d'adhesius">⭐ ${estrellesTotals()} · 🦄 ${adhesiusGuanyats()}</button></span></div>
      <p class="ajuda">Què vols fer avui?</p>
      <div class="tria-angles">
        ${porta("ang_contes", "📚", "#7A5AF0", "Contes", "Escolta un conte amb dibuixos i després respon preguntes.", CONTES.length + " contes")}
        ${porta("ang_cami", "🔤", "#12A982", "Paraules", "Aprèn paraules noves pas a pas: escolta-les, toca-les i repeteix.", nT + " temes")}
        ${porta("ang_jocs", "🎮", "#F2944A", "Jocs", "Juga amb les paraules que ja saps: parelles, colors, xat i més.", JOCS_ANG.length + " jocs")}
      </div>${botoFamilia()}`;
    adalt(); alcada();
  }
  function pintaAngles(busca) {
    agCarrega();
    const OFS = [0, 52, 72, 52, 0, -52, -72, -52];
    let primeraPendent = null;
    const unitats = UNITATS.map((u, ui) => {
      const ls = llicons(u), fets = ls.filter((_, li) => AG.fet[ui + ":" + li]).length;
      const nodes = ls.map((l, li) => {
        const est = AG.fet[ui + ":" + li], obe = oberta(ui, li), actual = obe && !est;
        if (actual && fets > 0 && primeraPendent === null) primeraPendent = ui;
        const icona = { repas: "🏆", frases: "💬", gramatica: "✏️" }[l.tipus] || "⭐";
        const nom = { repas: "Repàs", frases: "Frases", gramatica: "Gramàtica" }[l.tipus] || "Paraules " + (li + 1);
        return `<div class="node-lloc" style="--x:${OFS[li % OFS.length]}px">
          ${actual ? `<span class="comenca">Comença!</span>` : ""}
          <button class="node${est ? " fet" : ""}${actual ? " actual" : ""}" data-fa="ang_llico" data-arg="${ui}:${li}"
            ${obe ? "" : "disabled"} aria-label="${esc(nom)}${est ? ", fet" : obe ? "" : ", tancat"}">${obe ? icona : "🔒"}</button>
          <span class="node-nom">${esc(nom)}${est ? `<b class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</b>` : ""}</span></div>`;
      }).join("");
      return `<section class="unitat" id="u${ui}" style="--c:${u.c}">
        <div class="unitat-cap"><span class="unitat-e">${u.e}</span><span class="unitat-t"><b>${esc(u.en)}</b>${esc(u.ca)}</span>
          <span class="unitat-n">${fets}/${ls.length}</span></div>
        <div class="nodes">${nodes}</div></section>`;
    }).join("");
    $app.innerHTML = capAngles("cami") + `
      <p class="ajuda">Tria un tema i toca la bombolla. Escolta, toca i aprèn!</p>
      <div class="cami">${unitats}</div>`;
    adalt(); alcada();
    if (busca && primeraPendent !== null) {
      const el = document.getElementById("u" + primeraPendent);
      if (el) el.scrollIntoView({ block: "start" });
    }
  }

  function capAngles(actiu) {
    const pest = (id, fa, txt) => `<button class="pestanya" role="tab" aria-selected="${actiu === id}" data-fa="${fa}">${txt}</button>`;
    return `
      <nav class="navegacio">${botoInici("ang_inici")}${botoEnrere("ang_tria", "Tria")}</nav>
      <div class="barra"><img class="mini" src="${img("angles")}" alt=""><h1>Anglès</h1>
        <span class="xips"><span class="xip" title="Dies seguits">🔥 ${ratxaDies()}</span><button class="xip" data-fa="ang_album" aria-label="Àlbum d'adhesius">⭐ ${estrellesTotals()} · 🦄 ${adhesiusGuanyats()}</button></span></div>
      <div class="pestanyes" role="tablist">${pest("contes", "ang_contes", "📚 Contes")}${pest("cami", "ang_cami", "🔤 Paraules")}${pest("jocs", "ang_jocs", "🎮 Jocs")}</div>`;
  }

  // ---- els contes (20 des 2026, el Toni: "te cuenta una historia y después te hace un test con 3 opciones")
  function pintaContes() {
    vista = "contes"; agCarrega();
    const tapa = (c, i) => {
      const est = AG.contes[c.id];
      return `<button class="tapa${est ? " fet" : ""}" style="--c:${c.c}" data-fa="ang_conte" data-arg="${i}" aria-label="${esc(c.en)}${est ? ", llegit" : ""}">
        <span class="tapa-e">${c.e}</span><b>${esc(c.en)}</b><span class="tapa-ca">${esc(c.ca)}</span>
        ${est ? `<span class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</span>` : ""}</button>`;
    };
    const nivells = [...new Set(CONTES.map((c) => c.n || 1))].sort();
    const prest = nivells.map((n) => `${nivells.length > 1 ? `<h2 class="seccio-contes">${n === 1 ? "🌱 Nivell 1 · contes curts" : "🌳 Nivell " + n + " · contes més llargs"}</h2>` : ""}
      <div class="prestatge">${CONTES.map((c, i) => (c.n || 1) === n ? tapa(c, i) : "").join("")}</div>`).join("");
    $app.innerHTML = capAngles("contes") + `
      <p class="ajuda">Tria un conte. Escolta'l i respon les preguntes!</p>${prest}${botoFamilia()}`;
    adalt(); alcada();
  }
  const nomesDibuix = (t) => !/[\p{L}\p{N}]/u.test(t);
  function comencaConte(ci) {
    const c = CONTES[ci], cua = [];
    const pregunta = (q) => ({ t: "pregunta", q, bona: q[2], ops: barreja([q[2]].concat(q[3])) });
    const pagina = (k) => ({ t: "pagina", p: c.p[k], k, de: c.p.length });
    // com a Duolingo: cada 3 pàgines, preguntes del que acabes de llegir (després de la 3a, la 6a i al final)
    const punt = (d) => Math.min(c.p.length, Math.ceil((+d || c.p.length) / 3) * 3);
    for (let k = 0; k < c.p.length; k++) {
      cua.push(pagina(k));
      if ((k + 1) % 3 === 0 || k + 1 === c.p.length) c.q.filter((q) => punt(q[4]) === k + 1).forEach((q) => cua.push(pregunta(q)));
    }
    if (c.v) {
      const [b, dol] = c.v, esc_ = (n) => c.p[n - 1][0];
      cua.push({ t: "imatge", frase: c.p[b - 1][1], bona: esc_(b), ops: barreja([esc_(b)].concat(dol.map(esc_))) });
    }
    L = { ci, cua, fetes: 0, errors: 0, primers: [], repetits: new Set(), actual: null, bloquejat: false };
    vista = "llico";
    seguentAng();
  }
  function motsTocables(t) {
    return t.split(" ").map((m) => {
      const net = m.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
      return net ? `<button class="mot" data-fa="ang_mot" data-arg="${esc(net)}">${esc(m)}</button>` : esc(m);
    }).join(" ");
  }
  const perVeu = (t) => t.replace(/[“”«»]/g, "").replace(/…/g, ".");

  // ---- la lliçó
  function opcions(w, pool, n, ambDibuix, camp) {
    const val = (x) => x.en !== w.en && x[camp] !== w[camp] && (!ambDibuix || (x.p && x.e !== w.e));
    let alt = barreja(pool.filter(val));
    if (alt.length < n - 1) alt = alt.concat(barreja(TOTES.filter((x) => val(x) && alt.indexOf(x) < 0)));
    const vist = new Set([w[camp]]), tria = [];
    for (const x of alt) { if (tria.length >= n - 1) break; if (!vist.has(x[camp])) { vist.add(x[camp]); tria.push(x); } }
    return barreja(tria.concat([w]));
  }
  function exercici(w, pool, tipus) {
    const pics = pool.filter((x) => x.p).length + (w.p ? 0 : 1);
    const poss = tipus ? [tipus] : (w.p ? (pics >= 3 ? ["escolta", "dibuix", "cat_en", "en_cat"] : ["dibuix", "cat_en", "en_cat"]) : ["cat_en", "en_cat", "en_cat"]);
    const t = poss[Math.floor(Math.random() * poss.length)];
    if (t === "escolta") return { t, w, ops: opcions(w, pool, 3, true, "en") };
    if (t === "dibuix") return { t, w, ops: opcions(w, pool, 3, true, "en") };   // distractors amb dibuix propi: cap altra resposta bona (☀️ i "hot")
    if (t === "cat_en") return { t, w, ops: opcions(w, pool, 3, false, "en") };
    return { t: "en_cat", w, ops: opcions(w, pool, 3, false, "ca") };
  }
  function parelles(ws) {
    ws = barreja(ws).slice(0, 4);
    const ambDibuix = ws.every((x) => x.p);
    return { t: "parelles", ws, dreta: barreja(ws.map((x, i) => i)), ambDibuix, fets: [], sel: {} };
  }
  // "Completa la frase" i "lletres a sota", com als llibres de l'escola (20 des 2026, el Toni)
  function buit(g) { return { t: "buit", g, ops: barreja([g[1]].concat(g[2])) }; }
  const potLletres = (w) => /^[a-z]+$/.test(w.en) && w.en.length >= 3 && w.en.length <= 8;
  function lletres(w) {
    const n = w.en.length, posicions = [...Array(n).keys()];
    const donar = n <= 4 ? 0 : n <= 6 ? 2 : 4;                      // les paraules llargues ja porten unes quantes lletres
    const donades = donar ? [0].concat(barreja(posicions.slice(1)).slice(0, donar - 1)) : [];
    const falten = posicions.filter((i) => donades.indexOf(i) < 0);
    // relleno només amb consonants: amb vocals "mum" podia acabar en "mom" (l'americà), bo però donat per dolent
    const extra = barreja("bdfghklmnprstw".split("").filter((c) => w.en.indexOf(c) < 0)).slice(0, 2);
    return { t: "lletres", w, donades, falten, banc: barreja(falten.map((i) => w.en[i]).concat(extra)), posades: falten.map(() => null) };
  }
  function fitxes(en) { return en.replace(/[.,!?]/g, "").split(/\s+/).filter(Boolean); }
  function frase(f, pool) {
    const bones = fitxes(f[0]), baixes = new Set(bones.map((x) => x.toLowerCase()));
    const extra = barreja(pool.concat(TOTES).filter((x) => /^[a-z]+$/.test(x.en) && !baixes.has(x.en)))
      .map((x) => x.en).filter((x, i, v) => v.indexOf(x) === i).slice(0, 2);
    return { t: "frase", f, bones, banc: barreja(bones.concat(extra)), posades: [] };
  }
  function comencaLlico(ui, li) {
    const u = UNITATS[ui], l = llicons(u)[li], pool = u.w, cua = [];
    if (l.tipus === "noves") {
      l.w.forEach((w) => { cua.push({ t: "nova", w }); cua.push(exercici(w, pool)); });
      barreja(l.w).forEach((w) => cua.push(exercici(w, pool)));
      barreja(l.w.filter(potLletres)).slice(0, 2).forEach((w) => cua.push(lletres(w)));
      const conegudes = u.w.slice(0, u.w.indexOf(l.w[l.w.length - 1]) + 1);
      if (conegudes.length >= 3) cua.push(parelles(conegudes.filter((x) => l.w.indexOf(x) >= 0).concat(barreja(conegudes.filter((x) => l.w.indexOf(x) < 0))).slice(0, 4)));
    } else if (l.tipus === "frases") {
      const ws = barreja(pool);
      u.f.forEach((f, i) => { cua.push(exercici(ws[i % ws.length], pool)); cua.push(frase(f, pool)); });
      cua.push(parelles(ws.slice(3, 7).length >= 3 ? ws.slice(3, 7) : ws.slice(0, 4)));
    } else if (l.tipus === "gramatica") {
      const gs = barreja(u.g || []), ls = barreja(pool.filter(potLletres)).slice(0, 3);
      gs.forEach((g, i) => { cua.push(buit(g)); if (ls[i]) cua.push(lletres(ls[i])); });
    } else {
      const ws = barreja(pool).slice(0, 6);
      ws.forEach((w) => cua.push(exercici(w, pool)));
      barreja(u.f).slice(0, 2).forEach((f) => cua.splice(Math.floor(Math.random() * cua.length) + 1, 0, frase(f, pool)));
      const abans = TOTES.filter((x) => x.u < ui);
      barreja(abans).slice(0, 2).forEach((w) => cua.push(exercici(w, UNITATS[w.u].w)));
      barreja(u.g || []).slice(0, 2).forEach((g) => cua.splice(Math.floor(Math.random() * cua.length) + 1, 0, buit(g)));
      const lw = barreja(pool.filter(potLletres))[0]; if (lw) cua.push(lletres(lw));
      cua.push(parelles(barreja(pool).slice(0, 4)));
    }
    L = { ui, li, cua, fetes: 0, errors: 0, primers: [], repetits: new Set(), actual: null, bloquejat: false };
    vista = "llico";
    seguentAng();
  }
  function seguentAng() {
    if (L.actual && L.actual.t === "pagina") L.fetes += 1;   // les pàgines també fan avançar la barra
    L.actual = L.cua.shift() || null;
    L.bloquejat = false;
    if (!L.actual) return acabaLlico();
    pintaLlico();
    const x = L.actual;
    if (x.t === "nova" || x.t === "escolta" || x.t === "en_cat" || x.t === "lletres") parlaEn(x.w.en);
    else if (x.t === "pagina") parlaEn(perVeu(x.p[1]), false, ".text-conte .mot");
    else if (x.t === "pregunta") parlaEn(x.q[0], false, ".pregunta-en .mot");
    else if (x.t === "imatge") parlaEn(perVeu(x.frase), false, ".pregunta-en .mot");
    const seg = L.cua[0];                                   // la següent ja va baixant mentre llegeix aquesta
    if (seg) precarrega(seg.t === "pagina" ? perVeu(seg.p[1]) : seg.t === "pregunta" ? seg.q[0] : seg.t === "imatge" ? perVeu(seg.frase) : seg.w && seg.w.en);
  }
  const dibuix = (w) => /^\d+$/.test(w.e) ? `<span class="xifra-gran">${w.e}</span>` : w.e;
  function pintaLlico() {
    const x = L.actual, total = L.fetes + L.cua.length + 1;
    const altaveu = (text) => `<div class="altaveus"><button class="altaveu" data-fa="ang_escolta" aria-label="Escolta">🔊</button>
      <button class="altaveu lent" data-fa="ang_lent" aria-label="Escolta a poc a poc">🐢</button></div>`;
    let cos = "";
    if (x.t === "nova") {
      cos = `<p class="etiqueta-nova">Paraula nova!</p>
        <div class="targeta-nova">${x.w.e ? `<span class="dibuix-gran">${dibuix(x.w)}</span>` : ""}
          <span class="paraula-en">${esc(x.w.en)}</span><span class="paraula-ca">${esc(x.w.ca)}</span>${altaveu()}</div>
        <button class="boto continua" data-fa="ang_continua">Continua</button>`;
    } else if (x.t === "escolta") {
      cos = `<p class="consigna">Escolta i toca el dibuix</p>${altaveu()}
        <div class="ops-ang dibuixos">${x.ops.map((o, i) => `<button class="op-ang" data-fa="ang_op" data-arg="${i}" aria-label="Opció ${i + 1}"><span class="dibuix-op">${dibuix(o)}</span></button>`).join("")}</div>`;
    } else if (x.t === "dibuix" || x.t === "cat_en") {
      const que = x.t === "dibuix" ? `<span class="dibuix-gran">${dibuix(x.w)}</span>` : `<span class="paraula-ca gran">«${esc(x.w.ca)}»</span>`;
      cos = `<p class="consigna">Com es diu en anglès?</p><div class="pregunta-ang">${que}</div>
        <div class="ops-ang">${x.ops.map((o, i) => `<button class="op-ang text" data-fa="ang_op" data-arg="${i}">${esc(o.en)}</button>`).join("")}</div>`;
    } else if (x.t === "en_cat") {
      cos = `<p class="consigna">Què vol dir?</p><div class="pregunta-ang"><span class="paraula-en">${esc(x.w.en)}</span>${altaveu()}</div>
        <div class="ops-ang">${x.ops.map((o, i) => `<button class="op-ang text" data-fa="ang_op" data-arg="${i}">${esc(o.ca)}</button>`).join("")}</div>`;
    } else if (x.t === "parelles") {
      const esq = x.ws.map((w, i) => `<button class="par${x.fets.indexOf(i) >= 0 ? " fet" : ""}${x.sel.e === i ? " triat" : ""}" data-fa="ang_par" data-arg="e:${i}"
        ${x.fets.indexOf(i) >= 0 ? "disabled" : ""}>${esc(w.en)}</button>`).join("");
      const dre = x.dreta.map((i) => `<button class="par${x.ambDibuix ? " dibuix" : ""}${x.fets.indexOf(i) >= 0 ? " fet" : ""}${x.sel.c === i ? " triat" : ""}" data-fa="ang_par" data-arg="c:${i}"
        ${x.fets.indexOf(i) >= 0 ? "disabled" : ""}>${x.ambDibuix ? dibuix(x.ws[i]) : esc(x.ws[i].ca)}</button>`).join("");
      cos = `<p class="consigna">Uneix les parelles</p><div class="parelles"><div>${esq}</div><div>${dre}</div></div>`;
    } else if (x.t === "buit") {
      const [abans, despres] = x.g[0].split("___");
      cos = `<p class="consigna">Completa la frase</p>
        <div class="pregunta-ang"><p class="frase-buit">${esc(abans)}<span class="buit-caixa" id="buit">?</span>${esc(despres)}</p>
          <span class="paraula-ca">«${esc(x.g[3])}»</span></div>
        <div class="ops-ang">${x.ops.map((o, i) => `<button class="op-ang text" data-fa="ang_op" data-arg="${i}">${esc(o)}</button>`).join("")}</div>`;
    } else if (x.t === "lletres") {
      const caselles = [...x.w.en].map((c, i) => {
        if (x.donades.indexOf(i) >= 0) return `<span class="casella donada">${esc(c)}</span>`;
        const k = x.falten.indexOf(i), b = x.posades[k];
        return b === null ? `<span class="casella"></span>` : `<button class="casella plena" data-fa="ang_casella" data-arg="${k}">${esc(x.banc[b])}</button>`;
      }).join("");
      const que = x.w.e && x.w.p ? `<span class="dibuix-gran">${dibuix(x.w)}</span>` : `<span class="paraula-ca gran">«${esc(x.w.ca)}»</span>`;
      cos = `<p class="consigna">Escriu la paraula amb les lletres</p><div class="pregunta-ang">${que}${altaveu()}</div>
        <div class="caselles" id="caselles">${caselles}</div>
        <div class="banc lletres">${x.banc.map((c, k) => `<button class="fitxa lletra${x.posades.indexOf(k) >= 0 ? " buida" : ""}" data-fa="ang_lletra" data-arg="${k}"
          ${x.posades.indexOf(k) >= 0 ? "disabled" : ""}>${esc(c)}</button>`).join("")}</div>`;
    } else if (x.t === "pagina") {
      const c = CONTES[L.ci], figures = x.p[0].split(" ").filter(Boolean);
      const mots = motsTocables(x.p[1]);
      cos = `<div class="pagina-conte" style="--c:${c.c}">
          <div class="escena${figures.length >= 4 ? " molts" : ""}" aria-hidden="true">${figures.map((f, i) => `<span class="figura" style="--i:${i}">${f}</span>`).join("")}</div>
          ${x.k === 0 ? `<p class="titol-conte">${esc(c.en)}</p>` : ""}
          <p class="text-conte">${mots}</p>${altaveu()}
          <button class="tradueix" id="tradueix" data-fa="ang_ca">Què vol dir?</button>
          <p class="trad" id="trad" hidden>«${esc(x.p[2])}»</p>
          <span class="pagina-n">${x.k + 1} / ${x.de}</span></div>
        <button class="boto continua" data-fa="ang_continua">Continua</button>`;
    } else if (x.t === "imatge") {
      const c = CONTES[L.ci];
      cos = `<p class="consigna">Toca la imatge</p>
        <div class="pregunta-ang"><span class="pregunta-en">${motsTocables(x.frase)}</span>${altaveu()}</div>
        <div class="ops-ang escenes">${x.ops.map((o, i) => `<button class="op-ang escena-op" style="--c:${c.c}" data-fa="ang_op" data-arg="${i}" aria-label="Imatge ${i + 1}">${o.split(" ").filter(Boolean).map((f) => `<span>${f}</span>`).join("")}</button>`).join("")}</div>`;
    } else if (x.t === "pregunta") {
      const dib = x.ops.every(nomesDibuix);
      cos = `<p class="consigna">Pregunta</p><div class="pregunta-ang"><span class="pregunta-en">${motsTocables(x.q[0])}</span>${altaveu()}
          <button class="tradueix" id="tradueix" data-fa="ang_ca">Què vol dir?</button>
          <span class="paraula-ca" id="trad" hidden>«${esc(x.q[1])}»</span></div>
        <div class="ops-ang${dib ? " dibuixos" : ""}">${x.ops.map((o, i) => `<button class="op-ang${dib ? "" : " text"}" data-fa="ang_op" data-arg="${i}">${dib ? `<span class="dibuix-op">${esc(o)}</span>` : esc(o)}</button>`).join("")}</div>`;
    } else if (x.t === "frase") {
      cos = `<p class="consigna">Posa la frase en anglès</p>
        <div class="pregunta-ang"><span class="paraula-ca gran">«${esc(x.f[1])}»</span>${altaveu()}</div>
        <div class="linia-frase">${x.posades.map((k, j) => `<button class="fitxa" data-fa="ang_treu" data-arg="${j}">${esc(x.banc[k])}</button>`).join("")}</div>
        <div class="banc">${x.banc.map((t, k) => `<button class="fitxa${x.posades.indexOf(k) >= 0 ? " buida" : ""}" data-fa="ang_fitxa" data-arg="${k}"
          ${x.posades.indexOf(k) >= 0 ? "disabled" : ""}>${esc(t)}</button>`).join("")}</div>
        <button class="boto continua" data-fa="ang_comprova" ${x.posades.length ? "" : "disabled"}>Comprova</button>`;
    }
    $app.innerHTML = `
      <div class="llico-cap"><button class="tanca" data-fa="ang_surt" aria-label="Surt de la lliçó">✕</button>
        <div class="progres${L.ci != null ? " conte" : ""}" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${L.fetes}"><i style="width:${Math.round(100 * L.fetes / total)}%"></i></div></div>
      <section class="exercici-ang">${cos}</section>
      <div class="full" id="full" hidden></div>`;
    alcada();
  }
  function textAltaveu() {
    const x = L.actual;
    return x.t === "frase" ? x.f[0] : x.t === "pagina" ? perVeu(x.p[1]) : x.t === "pregunta" ? x.q[0] : x.t === "imatge" ? perVeu(x.frase) : x.w ? x.w.en : "";
  }
  function full(be, text, continua) {
    const f = document.getElementById("full"); if (!f) return;
    f.className = "full " + (be ? "si" : "no");
    f.innerHTML = `<p><b>${be ? "Molt bé!" : "Gairebé!"}</b>${text ? `<span>${text}</span>` : ""}</p>
      ${continua ? `<button class="boto" style="--c:${be ? "#12A982" : "#F2544A"}" data-fa="ang_continua">Continua</button>` : ""}`;
    f.hidden = false;
  }
  function notaResposta(be) {
    const x = L.actual;
    if (!L.repetits.has(x)) L.primers.push(be);
    if (x.w && x.w.en) {                               // paraules que costen: tornen a sortir al joc «Repassa»
      agCarrega(); const e = AG.err || (AG.err = {});
      if (!be) e[x.w.en] = (e[x.w.en] || 0) + 1;
      else if (!L.repetits.has(x) && e[x.w.en]) { e[x.w.en] -= 1; if (e[x.w.en] <= 0) delete e[x.w.en]; }
      agDesa();
    }
    if (!be) {
      L.errors += 1;
      if (!L.repetits.has(x) || L.cua.length < 2) {      // torna a sortir al final, amb les opcions barrejades
        const copia = Object.assign({}, x, x.ops ? { ops: barreja(x.ops) } : {}, x.t === "frase" ? { banc: barreja(x.banc), posades: [] } : {},
          x.t === "lletres" ? { banc: barreja(x.banc), posades: x.falten.map(() => null) } : {});
        L.repetits.add(copia); L.cua.push(copia);
      }
    }
  }
  function respostaAng(i) {
    const x = L.actual; if (L.bloquejat || !x || !x.ops) return;
    L.bloquejat = true;
    const bona = x.t === "buit" ? x.g[1] : x.t === "pregunta" || x.t === "imatge" ? x.bona : x.w, be = x.ops[i] === bona;
    const botons = document.querySelectorAll(".op-ang");
    botons.forEach((b, k) => { b.disabled = true; if (x.ops[k] === bona) b.classList.add("bona"); });
    if (!be) botons[i].classList.add("dolenta");
    notaResposta(be);
    const sencera = x.t === "buit" ? x.g[0].replace("___", x.g[1]) : null;
    if (x.t === "buit") { const c = document.getElementById("buit"); if (c) { c.textContent = x.g[1]; c.classList.add("ple"); } }
    if (x.t === "pregunta") { if (!nomesDibuix(x.bona)) parlaEn(x.bona); }
    else if (x.t === "imatge") { /* la frase ja s'ha sentit */ }
    else parlaEn(sencera || x.w.en);
    L.fetes += 1;
    const explica = x.t === "imatge" ? "Mira la imatge verda" : x.t === "pregunta" ? `La resposta és: ${esc(x.bona)}` : sencera ? esc(sencera) : `${esc(x.w.en)} = ${esc(x.w.ca)}`;
    if (be) { so("si"); full(true, sencera ? esc(sencera) : ""); setTimeout(() => { if (L && L.actual === x) seguentAng(); }, sencera ? 1800 : 1100); }
    else { so("no"); full(false, explica, true); }
  }
  function parellaAng(arg) {
    const x = L.actual; if (!x || x.t !== "parelles") return;
    const [costat, n] = arg.split(":"); const i = +n;
    if (costat === "e") { x.sel.e = i; parlaEn(x.ws[i].en); } else x.sel.c = i;
    if (x.sel.e !== undefined && x.sel.c !== undefined) {
      if (x.sel.e === x.sel.c) { x.fets.push(i); so("si"); }
      else { so("no"); L.errors += 1; }
      const mal = x.sel.e !== x.sel.c, se = x.sel.e, sc = x.sel.c;
      x.sel = {};
      pintaLlico();
      if (mal) document.querySelectorAll(`.par[data-arg="e:${se}"], .par[data-arg="c:${sc}"]`).forEach((b) => b.classList.add("tremola"));
      if (x.fets.length === x.ws.length) { L.primers.push(true); L.fetes += 1; L.bloquejat = true; full(true, "Totes unides!"); setTimeout(() => { if (L && L.actual === x) seguentAng(); }, 1100); }
      return;
    }
    pintaLlico();
  }
  function fitxaAng(fa, k) {
    const x = L.actual; if (!x || x.t !== "frase" || L.bloquejat) return;
    if (fa === "ang_fitxa") { if (x.posades.indexOf(k) < 0) { x.posades.push(k); parlaEn(x.banc[k]); } }
    else x.posades.splice(k, 1);
    pintaLlico();
  }
  function lletraAng(fa, k) {
    const x = L.actual; if (!x || x.t !== "lletres" || L.bloquejat) return;
    if (fa === "ang_lletra") { const lliure = x.posades.indexOf(null); if (lliure < 0 || x.posades.indexOf(k) >= 0) return; x.posades[lliure] = k; }
    else x.posades[k] = null;
    pintaLlico();
    if (x.posades.indexOf(null) >= 0) return;
    L.bloquejat = true;
    const paraula = [...x.w.en].map((c, i) => x.donades.indexOf(i) >= 0 ? c : x.banc[x.posades[x.falten.indexOf(i)]]).join("");
    const be = paraula === x.w.en;
    notaResposta(be); L.fetes += 1;
    document.querySelectorAll(".lletra, .casella.plena").forEach((b) => { b.disabled = true; });
    document.getElementById("caselles").classList.add(be ? "bona" : "dolenta");
    parlaEn(x.w.en);
    if (be) { so("si"); full(true, esc(x.w.en)); setTimeout(() => { if (L && L.actual === x) seguentAng(); }, 1300); }
    else { so("no"); full(false, `${esc(x.w.en)} = ${esc(x.w.ca)}`, true); }
  }
  function comprovaFrase() {
    const x = L.actual; if (!x || x.t !== "frase" || L.bloquejat) return;
    L.bloquejat = true;
    const be = x.posades.map((k) => x.banc[k]).join(" ") === x.bones.join(" ");
    notaResposta(be);
    L.fetes += 1;
    document.querySelectorAll(".fitxa").forEach((b) => { b.disabled = true; });
    parlaEn(x.f[0]);
    if (be) { so("si"); full(true, esc(x.f[0])); setTimeout(() => { if (L && L.actual === x) seguentAng(); }, 1600); }
    else { so("no"); full(false, esc(x.f[0]), true); }
  }
  function acabaLlico() {
    if (L.ci != null) return acabaConte();
    if (L.repas) { const e = L.errors, n = L.primers.length, b = L.primers.filter(Boolean).length; L = null;
      return acabaJoc("repassa", e === 0 ? 3 : e <= 2 ? 2 : 1, `${b} de ${n} a la primera`); }
    const est = L.errors === 0 ? 3 : L.errors <= 2 ? 2 : 1, clau = L.ui + ":" + L.li;
    agCarrega();
    const millor = Math.max(+AG.fet[clau] || 0, est);
    AG.fet[clau] = millor;
    if (AG.dies.indexOf(dia(new Date())) < 0) AG.dies.push(dia(new Date()));
    agDesa();
    const bones = L.primers.filter(Boolean).length;
    if (L.primers.length) demana("resultats", { respostes: L.primers.slice(0, 20) });
    const u = UNITATS[L.ui];
    vista = "angles_fi";
    $app.innerHTML = `
      <section class="final">
        <img class="mascota" src="${img("angles")}" alt="">
        <h1>Lliçó acabada!</h1>
        <p class="estrelles-grans" aria-label="${est} estrelles de 3">${"★".repeat(est)}<span>${"☆".repeat(3 - est)}</span></p>
        <p class="rec">${esc(u.en)}: ${bones} de ${L.primers.length} a la primera</p>${adhesiuNou()}
        <p class="xips centrat"><span class="xip">🔥 ${ratxaDies() === 1 ? "1 dia" : ratxaDies() + " dies seguits"}</span><span class="xip">⭐ ${estrellesTotals()}</span></p>
        <button class="boto" style="--c:#12A982" data-fa="ang_cami">Continua</button>
      </section>`;
    adalt(); alcada();
    so("festa"); confeti(est === 3 ? 40 : 20);
    L = null;
  }

  function acabaConte() {
    const c = CONTES[L.ci], est = L.errors === 0 ? 3 : L.errors <= 2 ? 2 : 1;
    agCarrega();
    AG.contes[c.id] = Math.max(+AG.contes[c.id] || 0, est);
    if (AG.dies.indexOf(dia(new Date())) < 0) AG.dies.push(dia(new Date()));
    agDesa();
    const bones = L.primers.filter(Boolean).length;
    if (L.primers.length) demana("resultats", { respostes: L.primers.slice(0, 20) });
    vista = "angles_fi";
    $app.innerHTML = `
      <section class="final">
        <img class="mascota" src="${img("angles")}" alt="">
        <h1>Conte acabat!</h1>
        <p class="estrelles-grans" aria-label="${est} estrelles de 3">${"★".repeat(est)}<span>${"☆".repeat(3 - est)}</span></p>
        <p class="rec">${esc(c.en)}: ${bones} de ${L.primers.length} a la primera</p>${adhesiuNou()}
        <p class="xips centrat"><span class="xip">🔥 ${ratxaDies() === 1 ? "1 dia" : ratxaDies() + " dies seguits"}</span><span class="xip">⭐ ${estrellesTotals()}</span></p>
        <button class="boto" style="--c:#12A982" data-fa="ang_contes">Més contes</button>
      </section>`;
    adalt(); alcada();
    so("festa"); confeti(est === 3 ? 40 : 20);
    L = null;
  }

  // ================================================================ JOCS DE PENSAR (21 des 2026)
  // El Toni: «Robot programador me gusta» i «sudoku me gusta también para niños». Jocs propis; el nivell es tria a dins.

  // ---- ROBOT PROGRAMADOR: el nen fa el programa amb fletxes (amunt, avall, esquerra, dreta) i després el robot l'executa.
  // Fàcil 5x5 i camins curts; Normal 6x6; Difícil 7x7 i abans d'arribar a l'estrella ha d'agafar la poma.
  // 5 taulers per partida; estrelles segons els intents. Sempre té solució (es comprova amb un camí mínim, BFS).
  const RB_CFG = { "Fàcil": { n: 5, obst: 3, min: 3, max: 5, poma: false }, "Normal": { n: 6, obst: 7, min: 5, max: 8, poma: false },
    "Difícil": { n: 7, obst: 11, min: 7, max: 12, poma: true } };
  const RB_DIRS = { esquerra: [-1, 0, "←", "Esquerra"], amunt: [0, -1, "↑", "Amunt"], avall: [0, 1, "↓", "Avall"], dreta: [1, 0, "→", "Dreta"] };
  const RB_RONDES = 5, RB_MAX = 16;
  let RB = null;
  function rbDist(n, obst, a, b) {
    const k = (p) => p.y * n + p.x, vist = new Map([[k(a), 0]]), cua = [a];
    while (cua.length) {
      const p = cua.shift(), d = vist.get(k(p));
      if (p.x === b.x && p.y === b.y) return d;
      for (const [dx, dy] of Object.values(RB_DIRS)) {
        const q = { x: p.x + dx, y: p.y + dy };
        if (q.x < 0 || q.y < 0 || q.x >= n || q.y >= n || obst.has(k(q)) || vist.has(k(q))) continue;
        vist.set(k(q), d + 1); cua.push(q);
      }
    }
    return Infinity;
  }
  function genRobot(nivell) {
    const c = RB_CFG[nivell] || RB_CFG["Fàcil"], n = c.n, r = () => Math.floor(Math.random() * n);
    for (let t = 0; t < 2000; t++) {
      const inici = { x: r(), y: r() }, estrella = { x: r(), y: r() }, poma = c.poma ? { x: r(), y: r() } : null;
      const k = (p) => p.y * n + p.x, ocupades = new Set([k(inici), k(estrella)].concat(poma ? [k(poma)] : []));
      if (ocupades.size < (poma ? 3 : 2)) continue;
      const obst = new Set();
      while (obst.size < c.obst) { const o = r() * n + r(); if (!ocupades.has(o)) obst.add(o); }
      const d = poma ? rbDist(n, obst, inici, poma) + rbDist(n, obst, poma, estrella) : rbDist(n, obst, inici, estrella);
      if (d < c.min || d > c.max) continue;
      if (inici.x === estrella.x || inici.y === estrella.y) { if (nivell !== "Fàcil" && !poma) continue; }   // que calgui girar
      return { n, inici, estrella, poma, obst, minim: d, arbres: [...obst].map(() => ["🌳", "🌲", "🌵"][Math.floor(Math.random() * 3)]) };
    }
    return null;
  }
  function comencaRobot() {
    enviaJoc();
    RB = { ronda: 0, estrelles: [], pendents: [] };
    vista = "robot"; nouTaulerRobot(); adalt();
  }
  function nouTaulerRobot() {
    RB.ronda += 1; RB.t = genRobot(A.nivell); RB.prog = []; RB.pos = Object.assign({}, RB.t.inici);
    RB.poma = false; RB.corrent = false; RB.intents = 0; RB.pas = -1; RB.xoc = -1; RB.rastre = new Set();
    pintaRobot();
  }
  function pintaRobot(missatge) {
    const t = RB.t, n = t.n, k = (x, y) => y * n + x;
    const arbres = [...t.obst];
    let cel = "";
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let c = "";
      const i = arbres.indexOf(k(x, y));
      if (RB.pos.x === x && RB.pos.y === y) c = `<span class="rb-robot${RB.xoc >= 0 && RB.corrent ? " xoca" : ""}">🤖</span>`;
      else if (i >= 0) c = t.arbres[i];
      else if (t.estrella.x === x && t.estrella.y === y) c = "⭐";
      else if (t.poma && !RB.poma && t.poma.x === x && t.poma.y === y) c = "🍎";
      cel += `<div class="rb-cel${RB.rastre.has(k(x, y)) ? " pas" : ""}${i >= 0 ? " arbre" : ""}">${c}</div>`;
    }
    const prog = RB.prog.map((d, j) => `<span class="rb-ordre${j === RB.pas ? " ara" : ""}${j === RB.xoc ? " mal" : ""}">${RB_DIRS[d][2]}</span>`).join("")
      || `<span class="rb-buit">Toca les fletxes per fer el camí</span>`;
    const fletxa = (d) => `<button class="rb-fletxa rb-${d}" data-fa="rb_dir" data-arg="${d}" ${RB.corrent ? "disabled" : ""}>
      <span aria-hidden="true">${RB_DIRS[d][2]}</span><small>${RB_DIRS[d][3]}</small></button>`;
    $app.innerHTML = `
      <nav class="navegacio joc-compacte">${botoInici("joc_inici")}${nivells()}</nav>
      <div class="barra"><img class="mini" src="${img("robot")}" alt=""><h1>Robot programador</h1>
        <span class="xips"><span class="xip">${RB.ronda} / ${RB_RONDES}</span></span></div>
      <p class="consigna rb-consigna">${missatge || (t.poma ? "Porta el robot a la ⭐, però abans ha d'agafar la 🍎!" : "Porta el robot fins a l'estrella ⭐. Fes el camí amb les fletxes i prem Endavant!")}</p>
      <div class="rb-tauler" style="--n:${n}">${cel}</div>
      <div class="rb-programa" aria-label="Programa"><div class="rb-ordres">${prog}</div>
        <button class="rb-esborra" data-fa="rb_esborra" aria-label="Esborra l'última fletxa" ${RB.corrent || !RB.prog.length ? "disabled" : ""}>⌫</button></div>
      <div class="rb-controls">
        <div class="rb-creu">${fletxa("esquerra")}${fletxa("amunt")}${fletxa("avall")}${fletxa("dreta")}
          <button class="rb-fletxa rb-corre" data-fa="rb_corre" ${RB.corrent || !RB.prog.length ? "disabled" : ""}><span aria-hidden="true">▶</span><small>Endavant!</small></button></div>
      </div>`;
    alcada();
  }
  function correRobot() {
    if (RB.corrent || !RB.prog.length) return;
    const t = RB.t, n = t.n, k = (p) => p.y * n + p.x;
    RB.corrent = true; RB.intents += 1; RB.pos = Object.assign({}, t.inici); RB.poma = false; RB.pas = -1; RB.xoc = -1; RB.rastre = new Set([k(t.inici)]);
    pintaRobot("El robot segueix el teu programa…");
    let i = 0;
    const viu = () => RB && vista === "robot" && RB.t === t;
    const torna = (msg) => setTimeout(() => { if (!viu()) return;
      RB.corrent = false; RB.pos = Object.assign({}, t.inici); RB.poma = false; RB.pas = -1; RB.rastre = new Set(); pintaRobot(msg); }, 1300);
    const pas = () => {
      if (!viu()) return;
      if (i >= RB.prog.length) {
        const arriba = RB.pos.x === t.estrella.x && RB.pos.y === t.estrella.y;
        if (arriba && (!t.poma || RB.poma)) return guanyaRobot();
        so("no");
        return torna(arriba ? "Has arribat, però falta agafar la 🍎! Canvia el programa." : "El robot no ha arribat a l'estrella. Afegeix o canvia fletxes!");
      }
      const [dx, dy] = RB_DIRS[RB.prog[i]], q = { x: RB.pos.x + dx, y: RB.pos.y + dy };
      RB.pas = i;
      if (q.x < 0 || q.y < 0 || q.x >= n || q.y >= n || t.obst.has(k(q))) {
        RB.xoc = i; so("no"); pintaRobot(q.x < 0 || q.y < 0 || q.x >= n || q.y >= n ? "Ups! El robot surt del tauler. Mira la fletxa vermella." : "Ups! Un arbre! Mira la fletxa vermella.");
        return torna("Xoca a la fletxa vermella. Esborra amb ⌫ fins allà i canvia el camí.");
      }
      RB.pos = q; RB.rastre.add(k(q));
      if (t.poma && q.x === t.poma.x && q.y === t.poma.y) RB.poma = true;
      so("toc"); pintaRobot("El robot segueix el teu programa…");
      i += 1; setTimeout(pas, 480);
    };
    setTimeout(pas, 400);
  }
  function guanyaRobot() {
    const est = RB.intents === 1 ? 3 : RB.intents === 2 ? 2 : 1;
    RB.estrelles.push(est); RB.pendents.push(RB.intents === 1); RB.corrent = true;
    so("si"); pintaRobot(`Molt bé! ${"⭐".repeat(est)}`);
    const t = RB.t;
    setTimeout(() => { if (!RB || vista !== "robot" || RB.t !== t) return; if (RB.ronda >= RB_RONDES) fiJocLogica("robot"); else nouTaulerRobot(); }, 1500);
  }

  // ---- SUDOKU per a nens: dibuixos en lloc de números. Fàcil 4x4 amb moltes pistes, Normal 4x4 amb poques,
  // Difícil 6x6 (quadres de 2x3). Sempre amb UNA sola solució. En tocar una casella s'il·luminen la fila, la columna i el
  // quadre (així s'entén la regla). Si el dibuix no hi va, diu per què. 3 sudokus per partida.
  const SD_CFG = { "Fàcil": { n: 4, pistes: 10 }, "Normal": { n: 4, pistes: 6 }, "Difícil": { n: 6, pistes: 18 } };
  const SD_DIB = { 4: ["🍎", "🍌", "🍇", "🍊"], 6: ["🐶", "🐱", "🐸", "🐷", "🐰", "🐭"] };
  const SD_RONDES = 3;
  let SD = null;
  const sdCaixa = (n) => n === 6 ? [2, 3] : [2, 2];          // [files, columnes] de cada quadre
  function sdSolucions(g, n, limit) {
    const [bh, bw] = sdCaixa(n), i = g.indexOf(-1);
    if (i < 0) return 1;
    const r = Math.floor(i / n), c = i % n, br = r - r % bh, bc = c - c % bw;
    let tot = 0;
    for (let v = 0; v < n && tot < limit; v++) {
      let ok = true;
      for (let j = 0; j < n && ok; j++) if (g[r * n + j] === v || g[j * n + c] === v) ok = false;
      for (let y = br; y < br + bh && ok; y++) for (let x = bc; x < bc + bw && ok; x++) if (g[y * n + x] === v) ok = false;
      if (!ok) continue;
      g[i] = v; tot += sdSolucions(g, n, limit - tot); g[i] = -1;
    }
    return tot;
  }
  function genSudoku(nivell) {
    const c = SD_CFG[nivell] || SD_CFG["Fàcil"], n = c.n, [bh, bw] = sdCaixa(n);
    const perm = (m) => barreja([...Array(m).keys()]);
    // graella vàlida de base i barrejada: files dins de cada banda, bandes, columnes dins de cada pila, piles i dibuixos
    const files = [].concat(...perm(n / bh).map((b) => perm(bh).map((f) => b * bh + f)));
    const cols = [].concat(...perm(n / bw).map((p) => perm(bw).map((x) => p * bw + x)));
    const sims = perm(n), base = (r, cc) => (bw * (r % bh) + Math.floor(r / bh) + cc) % n;
    const sol = [];
    for (let r = 0; r < n; r++) for (let cc = 0; cc < n; cc++) sol.push(sims[base(files[r], cols[cc])]);
    const g = sol.slice();
    for (const i of barreja([...Array(n * n).keys()])) {
      if (g.filter((v) => v >= 0).length <= c.pistes) break;
      const v = g[i]; g[i] = -1;
      if (sdSolucions(g.slice(), n, 2) !== 1) g[i] = v;
    }
    return { n, sol, g, fixes: g.map((v) => v >= 0) };
  }
  function comencaSudoku() {
    enviaJoc();
    SD = { ronda: 0, estrelles: [], pendents: [] };
    vista = "sudoku"; nouSudoku(); adalt();
  }
  function nouSudoku() { SD.ronda += 1; SD.s = genSudoku(A.nivell); SD.sel = SD.s.g.indexOf(-1); SD.errors = 0; SD.mal = -1; pintaSudoku(); }
  function pintaSudoku(missatge) {
    const s = SD.s, n = s.n, [bh, bw] = sdCaixa(n), dib = SD_DIB[n];
    const zona = (i) => { if (SD.sel < 0) return false;
      const r = Math.floor(i / n), c = i % n, sr = Math.floor(SD.sel / n), sc = SD.sel % n;
      return r === sr || c === sc || (Math.floor(r / bh) === Math.floor(sr / bh) && Math.floor(c / bw) === Math.floor(sc / bw)); };
    const cel = s.g.map((v, i) => {
      const r = Math.floor(i / n), c = i % n;
      const cls = ["sd-cel", s.fixes[i] ? "fixa" : v >= 0 ? "posada" : "buida", i === SD.sel ? "sel" : zona(i) ? "zona" : "", i === SD.mal ? "mal" : "",
        (c + 1) % bw === 0 && c < n - 1 ? "dreta" : "", (r + 1) % bh === 0 && r < n - 1 ? "baix" : ""].filter(Boolean).join(" ");
      return s.fixes[i] || v >= 0 ? `<div class="${cls}">${dib[v]}</div>`
        : `<button class="${cls}" data-fa="sd_cel" data-arg="${i}" aria-label="Casella buida, fila ${r + 1}, columna ${c + 1}"></button>`;
    }).join("");
    $app.innerHTML = `
      <nav class="navegacio joc-compacte">${botoInici("joc_inici")}${nivells()}</nav>
      <div class="barra"><img class="mini" src="${img("sudoku")}" alt=""><h1>Sudoku</h1>
        <span class="xips"><span class="xip">${SD.ronda} / ${SD_RONDES}</span></span></div>
      <p class="consigna sd-consigna">${missatge || "Cada dibuix només una vegada a cada fila, a cada columna i a cada quadre."}</p>
      <div class="sd-tauler" style="--n:${n}">${cel}</div>
      <div class="sd-paleta" style="--n:${n}">${dib.map((d, v) => `<button class="sd-dib" data-fa="sd_dib" data-arg="${v}" aria-label="Posa ${d}">${d}</button>`).join("")}</div>`;
    alcada();
  }
  function posaSudoku(v) {
    const s = SD.s, n = s.n, i = SD.sel; if (i < 0 || s.g[i] >= 0) return pintaSudoku("Primer toca una casella buida.");
    if (s.sol[i] === v) {
      s.g[i] = v; SD.mal = -1; so("si");
      if (s.g.indexOf(-1) < 0) {
        const est = SD.errors === 0 ? 3 : SD.errors <= 2 ? 2 : 1;
        SD.estrelles.push(est); SD.pendents.push(SD.errors === 0); SD.sel = -1;
        pintaSudoku(`Sudoku acabat! ${"⭐".repeat(est)}`);
        const s0 = SD.s;
        setTimeout(() => { if (!SD || vista !== "sudoku" || SD.s !== s0) return; if (SD.ronda >= SD_RONDES) fiJocLogica("sudoku"); else nouSudoku(); }, 1600);
        return;
      }
      SD.sel = s.g.indexOf(-1, i + 1) >= 0 ? s.g.indexOf(-1, i + 1) : s.g.indexOf(-1);
      return pintaSudoku();
    }
    SD.errors += 1; SD.mal = i; so("no");
    const [bh, bw] = sdCaixa(n), r = Math.floor(i / n), c = i % n, d = SD_DIB[n][v];
    // si no es repeteix enlloc, el dibuix encara falta en aquesta fila: va en una altra casella de la fila (pista concreta; verificador)
    let per = `Aquí no. El ${d} va en una altra casella d'aquesta fila.`;
    if ([...Array(n).keys()].some((j) => s.g[r * n + j] === v)) per = `Ja hi ha un ${d} en aquesta fila.`;
    else if ([...Array(n).keys()].some((j) => s.g[j * n + c] === v)) per = `Ja hi ha un ${d} en aquesta columna.`;
    else { const br = r - r % bh, bc = c - c % bw; for (let y = br; y < br + bh; y++) for (let x = bc; x < bc + bw; x++) if (s.g[y * n + x] === v) per = `Ja hi ha un ${d} en aquest quadre.`; }
    pintaSudoku(per);
  }

  // ---- final comú i resultats (van al progrés de la classe com la resta de jocs, sense noms)
  function enviaJoc() {
    for (const J of [RB, SD]) if (J && J.pendents && J.pendents.length) { demana("resultats", { respostes: J.pendents.slice(0, 20) }); J.pendents = []; }
  }
  function fiJocLogica(quin) {
    const J = quin === "robot" ? RB : SD, est = J.estrelles.reduce((a, b) => a + b, 0), max = J.estrelles.length * 3;
    enviaJoc();
    vista = quin + "_fi";
    $app.innerHTML = `
      <section class="final">
        <img class="mascota" src="${img(quin)}" alt="">
        <h1>${quin === "robot" ? "Missió complerta!" : "Sudokus acabats!"}</h1>
        <p class="estrelles-grans" aria-label="${est} estrelles de ${max}">⭐ ${est} <span>/ ${max}</span></p>
        <p class="rec">${J.estrelles.filter((e) => e === 3).length} de ${J.estrelles.length} ${quin === "robot" ? "a la primera" : "sense cap error"}</p>
        <div class="botons-final">
          <button class="boto" style="--c:#7A5AF0" data-fa="${quin === "robot" ? "rb_nou" : "sd_nou"}">Una altra!</button>
          <button class="boto secundari" data-fa="joc_inici">Inici</button></div>
      </section>`;
    adalt(); alcada();
    so("festa"); confeti(est === max ? 40 : 20);
  }
  function accioLogica(fa, arg) {
    if (fa === "rb_dir") { if (RB && !RB.corrent && RB.prog.length < RB_MAX && RB_DIRS[arg]) { RB.prog.push(arg); RB.xoc = -1; so("toc"); pintaRobot(); } }
    else if (fa === "rb_esborra") { if (RB && !RB.corrent) { RB.prog.pop(); RB.xoc = -1; pintaRobot(); } }
    else if (fa === "rb_corre") correRobot();
    else if (fa === "rb_nou") comencaRobot();
    else if (fa === "sd_cel") { if (SD) { SD.sel = +arg; SD.mal = -1; pintaSudoku(); } }
    else if (fa === "sd_dib") { if (SD) posaSudoku(+arg); }
    else if (fa === "sd_nou") comencaSudoku();
    else if (fa === "joc_inici") { enviaJoc(); RB = null; SD = null; vista = "inici"; pinta(); }
  }

  // ================================================================ CONTES PER LLEGIR (lectura en català, 21 des 2026)
  // El Toni: «de tema de lectura, ¿qué podríamos añadir? cuentos». Aquí LLEGEIX EL NEN: la veu no sona sola; només si
  // toca una paraula que no sap o el 🔊. Nivells com a l'escola: 1 síl·labes directes, 2 travades i dígrafs, 3 textos llargs.
  // Botó ABC / abc: en majúscules (lletra de pal, 1r) o en minúscules. Progrés només al dispositiu (am_llegir), sense noms.
  const CLAU_LG = "am_llegir";
  let LG = null, LGd = null;
  function lgCarrega() {
    if (LGd) return LGd;
    try { LGd = JSON.parse(localStorage.getItem(CLAU_LG) || "null"); } catch (e) { LGd = null; }
    if (!LGd || typeof LGd !== "object") LGd = {};
    LGd.contes = LGd.contes && typeof LGd.contes === "object" ? LGd.contes : {};
    LGd.toca = LGd.toca && typeof LGd.toca === "object" ? LGd.toca : {};
    LGd.maj = LGd.maj === true;
    return LGd;
  }
  function lgDesa() { try { localStorage.setItem(CLAU_LG, JSON.stringify(LGd)); } catch (e) { /* mode privat */ } }
  const fitxerCa = (t) => { const f = window.VEU_CA && window.VEU_CA[clauVeu(t)]; return f ? "veu_ca/" + f + ".mp3" : null; };
  function parlaCa(text, sel) {
    if (window.__dit) window.__dit.push(text);
    callaEn();
    const f = fitxerCa(text);
    if (f && AUDIO) {
      AUDIO.src = f; AUDIO.playbackRate = 1;
      const pr = AUDIO.play();
      if (pr && pr.catch) pr.catch((e) => { if ((e && e.name === "AbortError") || AUDIO.getAttribute("src") !== f) return; AUDIO.removeAttribute("src"); parla(text); });
    } else parla(text);
    if (sel) iniciaKaraoke(sel, () => text.split(" ").length * 480);
  }
  const motsLg = (t) => t.split(" ").map((m) => {
    const net = m.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
    return net ? `<button class="mot" data-fa="lg_mot" data-arg="${esc(net)}">${esc(m)}</button>` : esc(m);
  }).join(" ");
  const NIVELLS_LG = { 1: "🌱 Nivell 1 · paraules senzilles", 2: "🌿 Nivell 2 · pl, tr, ny, ll, qu…", 3: "🌳 Nivell 3 · contes més llargs" };
  function capLlegir(actiu) {
    const d = lgCarrega();
    const pest = (id, fa, txt) => `<button class="pestanya" role="tab" aria-selected="${actiu === id}" data-fa="${fa}">${txt}</button>`;
    return `<nav class="navegacio">${botoInici()}<button class="nav lletra-maj" data-fa="lg_maj" aria-label="Canvia majúscules o minúscules">${d.maj ? "abc" : "ABC"}</button></nav>
      <div class="barra"><img class="mini" src="${img("llegir")}" alt=""><h1>Contes per llegir</h1></div>
      <div class="pestanyes dues" role="tablist">${pest("contes", "lg_contes", "📖 Contes")}${pest("toca", "lg_toques", "👆 Llegeix i toca")}</div>`;
  }
  function pintaLlegir() {
    vista = "llegir"; LG = null; callaEn();
    const d = lgCarrega(), C = window.LLEGIR || [];
    const nivells = [...new Set(C.map((c) => c.n || 1))].sort();
    const tapa = (c, i) => { const est = d.contes[c.id];
      return `<button class="tapa${est ? " fet" : ""}" style="--c:${c.c}" data-fa="lg_conte" data-arg="${i}" aria-label="${esc(c.t)}${est ? ", llegit" : ""}">
        <span class="tapa-e">${c.e}</span><b class="text-llegir">${esc(c.t)}</b>
        ${est ? `<span class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</span>` : ""}</button>`; };
    $app.innerHTML = `<div class="${d.maj ? "maj" : ""}">${capLlegir("contes")}
      <p class="ajuda">Tria un conte i llegeix-lo tu. Si una paraula no la saps, toca-la i sonarà.</p>
      ${nivells.map((n) => `<h2 class="seccio-contes">${NIVELLS_LG[n] || "Nivell " + n}</h2>
        <div class="prestatge">${C.map((c, i) => (c.n || 1) === n ? tapa(c, i) : "").join("")}</div>`).join("")}</div>`;
    adalt(); alcada();
  }
  function pintaToques() {
    vista = "llegir"; LG = null; callaEn();
    const d = lgCarrega(), T = window.LLEGEIX_TOCA || [];
    const nivells = [...new Set(T.map((t) => t.n || 1))].sort();
    const colors = { 1: "#12A982", 2: "#2F8FEA", 3: "#7A5AF0" };
    $app.innerHTML = `<div class="${d.maj ? "maj" : ""}">${capLlegir("toca")}
      <p class="ajuda">Llegeix la frase i toca el dibuix que hi va bé. Fixa't en cada paraula!</p>
      <div class="prestatge">${nivells.map((n) => { const est = d.toca[n];
        return `<button class="tapa joc-tapa" style="--c:${colors[n] || "#E8701F"}" data-fa="lg_toca" data-arg="${n}">
          <span class="tapa-e">${["", "🐣", "🐥", "🦉"][n] || "📖"}</span><b>Nivell ${n}</b><span class="tapa-ca">${T.filter((t) => (t.n || 1) === n).length > 8 ? 8 : T.filter((t) => (t.n || 1) === n).length} frases</span>
          ${est ? `<span class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</span>` : ""}</button>`; }).join("")}</div></div>`;
    adalt(); alcada();
  }
  function comencaLlegir(ci) {
    const c = (window.LLEGIR || [])[ci]; if (!c) return;
    const cua = [], punt = (d) => Math.min(c.p.length, Math.ceil((+d || c.p.length) / 3) * 3);
    for (let k = 0; k < c.p.length; k++) {
      cua.push({ t: "pagina", p: c.p[k], k, de: c.p.length });
      if ((k + 1) % 3 === 0 || k + 1 === c.p.length) c.q.filter((q) => punt(q[3]) === k + 1).forEach((q) => cua.push({ t: "pregunta", q, bona: q[1], ops: barreja([q[1]].concat(q[2])) }));
    }
    if (c.v) { const [b, dol] = c.v, e = (n) => c.p[n - 1][0]; cua.push({ t: "imatge", frase: c.p[b - 1][1], bona: e(b), ops: barreja([e(b)].concat(dol.map(e))) }); }
    LG = { tipus: "conte", ci, c, cua, fetes: 0, errors: 0, primers: [], repetits: new Set(), actual: null, bloquejat: false };
    vista = "llegir_joc"; seguentLg();
  }
  function comencaToca(n) {
    const T = (window.LLEGEIX_TOCA || []).filter((t) => (t.n || 1) === +n); if (!T.length) return;
    const cua = barreja(T).slice(0, 8).map((t) => ({ t: "imatge", frase: t.f, bona: t.b, ops: barreja([t.b].concat(t.d)) }));
    LG = { tipus: "toca", n: +n, c: { c: { 1: "#12A982", 2: "#2F8FEA", 3: "#7A5AF0" }[n] || "#E8701F" }, cua, fetes: 0, errors: 0, primers: [], repetits: new Set(), actual: null, bloquejat: false };
    vista = "llegir_joc"; seguentLg();
  }
  function seguentLg() {
    if (LG.actual && LG.actual.t === "pagina") LG.fetes += 1;
    LG.actual = LG.cua.shift() || null; LG.bloquejat = false;
    callaEn();
    if (!LG.actual) return acabaLg();
    pintaLg();
  }
  function textLg() { const x = LG.actual; return x.t === "pagina" ? x.p[1] : x.t === "pregunta" ? x.q[0] : x.frase; }
  function pintaLg() {
    const x = LG.actual, total = LG.fetes + LG.cua.length + 1, c = LG.c;
    const escolta = `<div class="altaveus"><button class="altaveu" data-fa="lg_escolta" aria-label="Escolta">🔊</button></div>`;
    let cos = "";
    if (x.t === "pagina") {
      const figures = x.p[0].split(" ").filter(Boolean);
      cos = `<div class="pagina-conte" style="--c:${c.c}">
          <div class="escena${figures.length >= 4 ? " molts" : ""}" aria-hidden="true">${figures.map((f, i) => `<span class="figura" style="--i:${i}">${f}</span>`).join("")}</div>
          ${x.k === 0 ? `<p class="titol-conte text-llegir">${esc(c.t)}</p>` : ""}
          <p class="text-conte text-llegir">${motsLg(x.p[1])}</p>${escolta}
          <span class="pagina-n">${x.k + 1} / ${x.de}</span></div>
        <button class="boto continua" data-fa="lg_continua">Continua</button>`;
    } else if (x.t === "pregunta") {
      cos = `<p class="consigna">Pregunta</p><div class="pregunta-ang"><span class="pregunta-en text-llegir">${motsLg(x.q[0])}</span>${escolta}</div>
        <div class="ops-ang">${x.ops.map((o, i) => `<button class="op-ang text text-llegir" data-fa="lg_op" data-arg="${i}">${esc(o)}</button>`).join("")}</div>`;
    } else {
      cos = `<p class="consigna">${LG.tipus === "toca" ? "Llegeix i toca el dibuix" : "Llegeix i toca la imatge"}</p>
        <div class="pregunta-ang"><span class="pregunta-en frase-llegir text-llegir">${motsLg(x.frase)}</span>${escolta}</div>
        <div class="ops-ang escenes">${x.ops.map((o, i) => `<button class="op-ang escena-op" style="--c:${c.c}" data-fa="lg_op" data-arg="${i}" aria-label="Imatge ${i + 1}">${o.split(" ").filter(Boolean).map((f) => `<span>${f}</span>`).join("")}</button>`).join("")}</div>`;
    }
    $app.innerHTML = `<div class="${lgCarrega().maj ? "maj" : ""}">
      <div class="llico-cap"><button class="tanca" data-fa="lg_surt" aria-label="Surt">✕</button>
        <div class="progres conte" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${LG.fetes}"><i style="width:${Math.round(100 * LG.fetes / total)}%"></i></div></div>
      <section class="exercici-ang">${cos}</section>
      <div class="full" id="full" hidden></div></div>`;
    alcada();
  }
  function fullLg(be, text) {
    const f = document.getElementById("full"); if (!f) return;
    f.className = "full " + (be ? "si" : "no");
    f.innerHTML = `<p><b>${be ? "Molt bé!" : "Gairebé!"}</b>${text ? `<span>${text}</span>` : ""}</p>
      ${be ? "" : `<button class="boto" style="--c:#F2544A" data-fa="lg_continua">Continua</button>`}`;
    f.hidden = false;
  }
  function respostaLg(i) {
    const x = LG && LG.actual; if (!x || LG.bloquejat || !x.ops) return;
    LG.bloquejat = true;
    const be = x.ops[i] === x.bona, botons = document.querySelectorAll(".op-ang");
    botons.forEach((b, k) => { b.disabled = true; if (x.ops[k] === x.bona) b.classList.add("bona"); });
    if (!be) botons[i].classList.add("dolenta");
    if (!LG.repetits.has(x)) LG.primers.push(be);
    LG.fetes += 1;
    if (be) { so("si"); fullLg(true, ""); setTimeout(() => { if (LG && LG.actual === x) seguentLg(); }, 1000); }
    else {
      so("no"); LG.errors += 1;
      if (!LG.repetits.has(x)) { const copia = Object.assign({}, x, { ops: barreja(x.ops) }); LG.repetits.add(copia); LG.cua.push(copia); }
      fullLg(false, x.t === "pregunta" ? `La resposta és: ${esc(x.bona)}` : "Mira el dibuix verd");
    }
  }
  function acabaLg() {
    const est = LG.errors === 0 ? 3 : LG.errors <= 2 ? 2 : 1, d = lgCarrega();
    if (LG.tipus === "conte") d.contes[LG.c.id] = Math.max(+d.contes[LG.c.id] || 0, est);
    else d.toca[LG.n] = Math.max(+d.toca[LG.n] || 0, est);
    lgDesa();
    const bones = LG.primers.filter(Boolean).length, tipus = LG.tipus;
    if (LG.primers.length) demana("resultats", { respostes: LG.primers.slice(0, 20) });
    vista = "llegir_fi";
    $app.innerHTML = `
      <section class="final">
        <img class="mascota" src="${img("llegir")}" alt="">
        <h1>${tipus === "conte" ? "Conte llegit!" : "Molt ben llegit!"}</h1>
        <p class="estrelles-grans" aria-label="${est} estrelles de 3">${"★".repeat(est)}<span>${"☆".repeat(3 - est)}</span></p>
        <p class="rec">${bones} de ${LG.primers.length} a la primera</p>
        <button class="boto" style="--c:#12A982" data-fa="${tipus === "conte" ? "lg_contes" : "lg_toques"}">${tipus === "conte" ? "Més contes" : "Més frases"}</button>
      </section>`;
    adalt(); alcada();
    so("festa"); confeti(est === 3 ? 40 : 20);
    LG = null;
  }
  function accioLg(fa, arg) {
    if (fa === "lg_contes") pintaLlegir();
    else if (fa === "lg_toques") pintaToques();
    else if (fa === "lg_conte") { comencaLlegir(+arg); adalt(); }
    else if (fa === "lg_toca") { comencaToca(+arg); adalt(); }
    else if (fa === "lg_mot") { if (arg) parlaCa(arg); }
    else if (fa === "lg_escolta") { if (LG && LG.actual) parlaCa(textLg(), ".text-llegir .mot"); }
    else if (fa === "lg_continua") { if (LG) seguentLg(); }
    else if (fa === "lg_op") respostaLg(+arg);
    else if (fa === "lg_surt") { const t = LG && LG.tipus; LG = null; callaEn(); if (t === "toca") pintaToques(); else pintaLlegir(); }
    else if (fa === "lg_maj") {
      const d = lgCarrega(); d.maj = !d.maj; lgDesa();
      const w = $app.firstElementChild; if (w) w.classList.toggle("maj", d.maj);
      const b = document.querySelector(".lletra-maj"); if (b) b.textContent = d.maj ? "abc" : "ABC";
    }
  }

  // ---- JOCS d'anglès (21 des 2026). El Toni: «analiza Duolingo Kids… quiero el mejor producto de inglés».
  // Mecàniques triades de l'estudi (Duolingo ABC/Stories, Lingokids, Studycat), fetes a la nostra manera:
  // Memory amb so, Classifica (cada cosa a la seva capsa), Ràpid (parelles contra rellotge) i Escolta i pinta (seguir una ordre).
  let G = null;
  const AMB_DIBUIX = () => TOTES.filter((w) => w.p && !/^\d+$/.test(w.e));
  const JOCS_ANG = [
    { id: "memory", e: "🃏", en: "Memory", ca: "Gira les cartes i troba les parelles", c: "#7A5AF0" },
    { id: "classifica", e: "📦", en: "Sort it!", ca: "Cada cosa a la seva capsa", c: "#12A982" },
    { id: "rapid", e: "⚡", en: "Quick match", ca: "Un minut per unir parelles", c: "#F59A23" },
    { id: "pinta", e: "🖍️", en: "Listen and colour", ca: "Escolta l'ordre i pinta", c: "#E8478B" },
    { id: "dialeg", e: "💬", en: "Chat", ca: "Parla amb els personatges", c: "#2F8FEA" },
    { id: "sons", e: "🔤", en: "First sounds", ca: "Amb quina lletra comença?", c: "#B8741A" },
    { id: "repassa", e: "🔁", en: "Practise", ca: "Les paraules que t'han costat", c: "#3B2A5C" },
    { id: "say", e: "🎤", en: "Say it!", ca: "Escolta, grava't i compara", c: "#F2544A" },
  ];
  function aturaJoc() { if (G && G.rellotge) clearInterval(G.rellotge); G = null; }
  function pintaJocs() {
    vista = "jocs"; agCarrega();
    const fitxes = JOCS_ANG.map((j) => {
      const est = j.id === "dialeg" ? null : AG.jocs[j.id];
      return `<button class="tapa joc-tapa" style="--c:${j.c}" data-fa="ang_joc" data-arg="${j.id}">
        <span class="tapa-e">${j.e}</span><b>${esc(j.en)}</b><span class="tapa-ca">${esc(j.ca)}</span>
        ${est ? `<span class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</span>` : ""}
        ${j.id === "rapid" && AG.rapid ? `<span class="tapa-ca">Rècord: ${AG.rapid}</span>` : ""}</button>`;
    }).join("");
    $app.innerHTML = capAngles("jocs") + `<p class="ajuda">Jocs amb les paraules que ja saps. Escolta i juga!</p><div class="prestatge">${fitxes}</div>${botoFamilia()}`;
    adalt(); alcada();
  }
  function capJoc(titol) {
    return `<div class="llico-cap"><button class="tanca" data-fa="ang_jocs" aria-label="Surt del joc">✕</button>
      <h2 class="joc-titol">${esc(titol)}</h2>${G && G.rellotge !== undefined ? `<span class="xip" id="temps">⏱ ${G.queda}</span>` : ""}</div>`;
  }
  function comencaJoc(id) {
    aturaJoc(); callaEn(); vista = "joc_ang";
    if (id === "dialeg") return pintaDialegs();
    if (id === "repassa") return comencaRepassa();
    if (id === "sons") {
      const ws = barreja(AMB_DIBUIX().filter((w) => /^[a-z]+$/.test(w.en) && w.en.length >= 3 && !SONS_NO.test(w.en))).filter((w, i, v) => v.findIndex((x) => x.e === w.e) === i).slice(0, 8);
      G = { id, ws, n: 0, errors: 0, fets: false };
      pintaSons(); parlaEn(ws[0].en);
      return;
    }
    if (id === "say") {
      const ws = barreja(AMB_DIBUIX().filter((w) => /^[a-z ]+$/.test(w.en))).slice(0, 5);
      G = { id, ws, n: 0, estat: "escolta" };
      pintaSay(); parlaEn(ws[0].en);
      return;
    }
    if (id === "memory") {
      const ws = barreja(AMB_DIBUIX()).filter((w, i, v) => v.findIndex((x) => x.e === w.e) === i).slice(0, 6);
      const cartes = barreja([].concat(...ws.map((w, i) => [{ i, dib: true }, { i, dib: false }])));
      G = { id, ws, cartes, oberta: [], fetes: [], intents: 0, bloc: false };
      pintaMemory();
    } else if (id === "classifica") {
      const us = barreja(UNITATS.filter((u) => u.w.filter((w) => w.p && !/^\d+$/.test(w.e)).length >= 5)).slice(0, 2);
      const items = barreja([].concat(...us.map((u, k) => barreja(u.w.filter((w) => w.p && !/^\d+$/.test(w.e))).slice(0, 4).map((w) => ({ w, k })))));
      G = { id, us, items, n: 0, errors: 0, bloc: false };
      pintaClassifica();
    } else if (id === "rapid") {
      const pool = barreja(AMB_DIBUIX()).filter((w, i, v) => v.findIndex((x) => x.e === w.e) === i);
      const ws = pool.splice(0, 4);
      G = { id, pool, esq: ws.slice(), dre: barreja(ws.slice()), sel: {}, punts: 0, queda: 60, rellotge: 0 };
      G.rellotge = setInterval(() => {
        if (!G || G.id !== "rapid") return;
        G.queda -= 1;
        const t = document.getElementById("temps"); if (t) t.textContent = "⏱ " + G.queda;
        if (G.queda <= 0) { clearInterval(G.rellotge); acabaRapid(); }
      }, 1000);
      pintaRapid();
    } else if (id === "pinta") {
      const objs = barreja(PINTA_OBJ.map((o, k) => k)).slice(0, 4), cols = barreja(PINTA_COL.map((c, k) => k)).slice(0, 4);
      G = { id, objs, ordres: objs.map((o, k) => ({ o, c: cols[k] })), pintats: {}, n: 0, color: null, errors: 0 };
      G.diu = textPinta(G.ordres[0]);
      pintaPinta(); parlaEn(G.diu, false, ".joc-frase .mot");
    }
  }
  function acabaJoc(id, est, rec) {
    agCarrega();
    const tornar = id.indexOf("d_") === 0 ? "dialeg" : id;
    AG.jocs[id] = Math.max(+AG.jocs[id] || 0, est);
    if (AG.dies.indexOf(dia(new Date())) < 0) AG.dies.push(dia(new Date()));
    agDesa();
    if (G && G.rellotge) clearInterval(G.rellotge);
    G = null; vista = "angles_fi";
    $app.innerHTML = `
      <section class="final">
        <img class="mascota" src="${img("angles")}" alt="">
        <h1>Well done!</h1>
        <p class="estrelles-grans" aria-label="${est} estrelles de 3">${"★".repeat(est)}<span>${"☆".repeat(3 - est)}</span></p>
        <p class="rec">${rec}</p>${adhesiuNou()}
        <div class="botons-final"><button class="boto" style="--c:#7A5AF0" data-fa="ang_joc" data-arg="${tornar}">Una altra!</button>
        <button class="boto" style="--c:#12A982" data-fa="ang_jocs">Més jocs</button></div>
      </section>`;
    adalt(); alcada();
    so("festa"); confeti(est === 3 ? 40 : 20); parlaEn("Well done!");
  }

  // Memory: cada carta diu la paraula en girar-la (com el memory de Studycat)
  function pintaMemory() {
    const g = G;
    $app.innerHTML = capJoc("Memory") + `<p class="ajuda centrat">Troba el dibuix i la paraula que van junts.</p>
      <div class="memory">${g.cartes.map((c, k) => {
        const vista_ = g.oberta.indexOf(k) >= 0 || g.fetes.indexOf(c.i) >= 0, w = g.ws[c.i];
        return `<button class="carta${vista_ ? " girada" : ""}${g.fetes.indexOf(c.i) >= 0 ? " feta" : ""}" data-fa="ang_mem" data-arg="${k}" aria-label="Carta ${k + 1}">
          ${vista_ ? (c.dib ? `<span class="carta-dib">${w.e}</span>` : `<span class="carta-mot">${esc(w.en)}</span>`) : "<span class='carta-dors'>?</span>"}</button>`;
      }).join("")}</div>`;
    alcada();
  }
  function memoriToc(k) {
    const g = G; if (!g || g.id !== "memory" || g.bloc) return;
    const c = g.cartes[k]; if (!c || g.oberta.indexOf(k) >= 0 || g.fetes.indexOf(c.i) >= 0) return;
    g.oberta.push(k); parlaEn(g.ws[c.i].en); pintaMemory();
    if (g.oberta.length < 2) return;
    g.intents += 1;
    const [a, b] = g.oberta.map((x) => g.cartes[x]);
    if (a.i === b.i) {
      g.fetes.push(a.i); g.oberta = []; so("si");
      setTimeout(() => { if (G === g) { pintaMemory(); if (g.fetes.length === g.ws.length) acabaJoc("memory", g.intents <= 11 ? 3 : g.intents <= 16 ? 2 : 1, `${g.ws.length} parelles en ${g.intents} intents`); } }, 500);
    } else {
      g.bloc = true;
      setTimeout(() => { if (G === g) { g.oberta = []; g.bloc = false; pintaMemory(); } }, 1100);
    }
  }

  // Classifica: la cosa surt al mig i va a la capsa del seu tema
  function pintaClassifica() {
    const g = G, it = g.items[g.n];
    $app.innerHTML = capJoc("Sort it!") + `
      <div class="progres"><i style="width:${Math.round(100 * g.n / g.items.length)}%"></i></div>
      <div class="cls-item" id="cls-item"><span class="dibuix-gran">${it.w.e}</span><span class="paraula-en">${esc(it.w.en)}</span>
        <button class="altaveu" data-fa="ang_cls" data-arg="-1" aria-label="Escolta">🔊</button></div>
      <div class="capses">${g.us.map((u, k) => `<button class="capsa" style="--c:${u.c}" data-fa="ang_cls" data-arg="${k}"><span>${u.e}</span><b>${esc(u.en)}</b></button>`).join("")}</div>`;
    alcada();
  }
  function classificaToc(k) {
    const g = G; if (!g || g.id !== "classifica" || g.bloc) return;
    const it = g.items[g.n];
    if (k < 0) { parlaEn(it.w.en); return; }
    if (k === it.k) {
      so("si"); g.bloc = true;
      const el = document.getElementById("cls-item"); if (el) el.classList.add(k === 0 ? "cap-esq" : "cap-dre");
      setTimeout(() => {
        if (G !== g) return;
        g.n += 1; g.bloc = false;
        if (g.n >= g.items.length) return acabaJoc("classifica", g.errors === 0 ? 3 : g.errors <= 2 ? 2 : 1, `${g.items.length} coses a la seva capsa`);
        pintaClassifica(); parlaEn(g.items[g.n].w.en);
      }, 550);
    } else {
      so("no"); g.errors += 1; parlaEn(g.us[k].en);
      document.querySelectorAll(".capsa")[k].classList.add("tremola");
      setTimeout(() => { const b = document.querySelectorAll(".capsa")[k]; if (b) b.classList.remove("tremola"); }, 450);
    }
  }

  // Ràpid: parelles contra rellotge (60 s); cada parella feta en porta una de nova
  function pintaRapid() {
    const g = G;
    const fila = (w, costat, i) => `<button class="par${costat === "d" ? " dibuix" : ""}${g.sel[costat] === i ? " triat" : ""}" data-fa="ang_rap" data-arg="${costat}:${i}">${costat === "d" ? w.e : esc(w.en)}</button>`;
    $app.innerHTML = capJoc("Quick match") + `<p class="punts-rapid">⚡ <b id="punts">${g.punts}</b></p>
      <div class="parelles"><div>${g.esq.map((w, i) => fila(w, "e", i)).join("")}</div><div>${g.dre.map((w, i) => fila(w, "d", i)).join("")}</div></div>`;
    alcada();
  }
  // Després de cada encert es barregen les dues columnes (el Toni, 21 des 2026: «tienes que ir mezclando, porque si no todo el
  // rato es lo mismo»): abans la parella nova sortia als dos forats que quedaven i s'encertava sense llegir.
  // La nova no surt mai al forat de l'anterior ni queda alineada amb el seu dibuix.
  function mesclaRapid(g, nova, fe, fd) {
    for (let k = 0; k < 60; k++) {
      const e = barreja(g.esq), d = barreja(g.dre), ie = e.indexOf(nova), id = d.indexOf(nova);
      if (ie === fe || id === fd || ie === id) continue;
      g.esq = e; g.dre = d; return;
    }
  }
  function rapidToc(arg) {
    const g = G; if (!g || g.id !== "rapid" || g.queda <= 0) return;
    const [costat, n] = arg.split(":"); const i = +n;
    g.sel[costat] = i;
    if (costat === "e") parlaEn(g.esq[i].en);
    if (g.sel.e !== undefined && g.sel.d !== undefined) {
      const a = g.esq[g.sel.e], b = g.dre[g.sel.d];
      if (a === b) {
        so("si"); g.punts += 1;
        if (!g.pool.length) g.pool = barreja(AMB_DIBUIX()).filter((w, j, v) => v.findIndex((x) => x.e === w.e) === j && g.esq.indexOf(w) < 0);
        let nova = g.pool.shift();
        while (nova && g.esq.some((x) => x.e === nova.e)) nova = g.pool.shift();
        if (nova) { g.esq[g.sel.e] = nova; g.dre[g.sel.d] = nova; mesclaRapid(g, nova, g.sel.e, g.sel.d); }
      } else so("no");
      g.sel = {};
    }
    pintaRapid();
  }
  function acabaRapid() {
    const g = G; if (!g) return;
    agCarrega();
    const record = g.punts > (+AG.rapid || 0);
    if (record) AG.rapid = g.punts;
    agDesa();
    acabaJoc("rapid", g.punts >= 15 ? 3 : g.punts >= 9 ? 2 : 1, `${g.punts} parelles en un minut${record ? " · rècord!" : ""}`);
  }

  // Escolta i pinta: «Colour the fish blue.» Tria el color i toca el dibuix
  const PINTA_COL = [["red", "#F2544A"], ["blue", "#2F8FEA"], ["green", "#12A982"], ["yellow", "#FFD23F"], ["pink", "#FF8CC6"], ["orange", "#F59A23"]];
  const PINTA_OBJ = [
    ["ball", '<circle cx="50" cy="52" r="36" class="omple"/><path d="M18 40 Q50 60 82 40 M24 74 Q50 54 76 74" class="ratlla"/>'],
    ["kite", '<polygon points="50,6 84,44 50,82 16,44" class="omple"/><path d="M50 6 V82 M16 44 H84" class="ratlla"/><path d="M50 82 q8 6 0 10 q-8 4 0 8" class="corda"/>'],
    ["fish", '<ellipse cx="44" cy="52" rx="32" ry="20" class="omple"/><polygon points="72,52 96,32 96,72" class="omple"/><circle cx="28" cy="46" r="4" class="ull"/>'],
    ["house", '<rect x="20" y="46" width="60" height="44" class="omple"/><polygon points="10,50 50,12 90,50" class="omple"/><rect x="42" y="64" width="16" height="26" class="porta"/>'],
    ["car", '<path d="M10 66 V54 Q12 46 22 46 L32 30 H66 L78 46 Q90 46 90 56 V66 Z" class="omple"/><circle cx="28" cy="68" r="10" class="roda"/><circle cx="72" cy="68" r="10" class="roda"/>'],
    ["balloon", '<ellipse cx="50" cy="40" rx="28" ry="33" class="omple"/><polygon points="46,73 54,73 50,79" class="omple"/><path d="M50 79 q-6 8 0 14 q6 4 0 8" class="corda"/>'],
  ];
  const textPinta = (o) => `Colour the ${PINTA_OBJ[o.o][0]} ${PINTA_COL[o.c][0]}.`;
  function pintaPinta() {
    const g = G;
    $app.innerHTML = capJoc("Listen and colour") + `
      <div class="pregunta-ang"><span class="pregunta-en joc-frase">${motsTocables(g.diu)}</span>
        <div class="altaveus"><button class="altaveu" data-fa="ang_jdiu" aria-label="Escolta">🔊</button></div></div>
      <div class="dibuixos-pinta">${g.objs.map((o) => `<button class="obj-pinta" data-fa="ang_pobj" data-arg="${o}" aria-label="Dibuix ${PINTA_OBJ[o][0]}"
          style="--f:${g.pintats[o] !== undefined ? PINTA_COL[g.pintats[o]][1] : "#FFFFFF"}"><svg viewBox="0 0 100 100" aria-hidden="true">${PINTA_OBJ[o][1]}</svg></button>`).join("")}</div>
      <div class="paleta">${PINTA_COL.map((c, k) => `<button class="pot${g.color === k ? " triat" : ""}" style="--f:${c[1]}" data-fa="ang_pcol" data-arg="${k}" aria-label="${c[0]}"></button>`).join("")}</div>`;
    alcada();
  }
  function pintaColor(k) { const g = G; if (!g || g.id !== "pinta") return; g.color = k; parlaEn(PINTA_COL[k][0]); pintaPinta(); }
  function pintaObjecte(o) {
    const g = G; if (!g || g.id !== "pinta" || g.bloc) return;
    if (g.color === null) { parlaEn(g.diu, false, ".joc-frase .mot"); document.querySelector(".paleta").classList.add("tremola"); return; }
    const ordre = g.ordres[g.n];
    if (o === ordre.o && g.color === ordre.c) {
      g.pintats[o] = g.color; g.color = null; g.n += 1; so("si"); g.bloc = true;
      pintaPinta();
      setTimeout(() => {
        if (G !== g) return; g.bloc = false;
        if (g.n >= g.ordres.length) return acabaJoc("pinta", g.errors === 0 ? 3 : g.errors <= 2 ? 2 : 1, "Has pintat els 4 dibuixos!");
        g.diu = textPinta(g.ordres[g.n]); pintaPinta(); parlaEn(g.diu, false, ".joc-frase .mot");
      }, 900);
    } else {
      so("no"); g.errors += 1;
      const b = document.querySelector(`.obj-pinta[data-arg="${o}"]`); if (b) b.classList.add("tremola");
      setTimeout(() => { if (G === g) parlaEn(g.diu, false, ".joc-frase .mot"); }, 450);
    }
  }

  // ---- Repassa: les paraules que més ha fallat (si encara no n'hi ha prou, paraules dels temes ja començats)
  function comencaRepassa() {
    agCarrega();
    const err = AG.err || {}, perEn = {}; TOTES.forEach((w) => { perEn[w.en] = w; });
    let ws = Object.keys(err).sort((a, b) => err[b] - err[a]).map((k) => perEn[k]).filter(Boolean).slice(0, 8);
    const comencats = new Set(Object.keys(AG.fet).map((k) => +k.split(":")[0]));
    const resta = barreja(TOTES.filter((w) => (comencats.size ? comencats.has(w.u) : w.u <= 2) && ws.indexOf(w) < 0));
    ws = ws.concat(resta).slice(0, 8);
    const cua = ws.map((w) => exercici(w, UNITATS[w.u].w));
    if (ws.filter((w) => w.p).length >= 3) cua.push(parelles(ws.filter((w) => w.p).slice(0, 4)));
    L = { repas: true, cua, fetes: 0, errors: 0, primers: [], repetits: new Set(), actual: null, bloquejat: false };
    vista = "llico"; seguentAng();
  }

  // ---- Sons: amb quina lletra (o dues: sh, ch, th, wh) comença? Fonètica com a Duolingo ABC, amb paraules que ja saps
  // paraules on la primera lletra no sona com s'escriu («one» sona /w/, «write» /r/): fora de «First sounds» (verificador 21 des 2026)
  const SONS_NO = /^(one|once|write|wrong|wrap|who|whose|whole|hour|honest|knee|know|knife|knock|eye)$/;
  const INICIS = ["b", "c", "d", "f", "g", "h", "l", "m", "n", "p", "r", "s", "t", "w", "sh", "ch", "th"];
  const inici = (w) => (/^(sh|ch|th|wh)/.exec(w) || [w[0]])[0];
  function pintaSons() {
    const g = G, w = g.ws[g.n], ini = inici(w.en);
    if (!g.ops) {
      const veta = { c: ["k"], k: ["c"], wh: ["w"], w: ["wh"] }[ini] || [];
      g.ops = barreja([ini].concat(barreja(INICIS.filter((x) => x !== ini && x !== w.en[0] && veta.indexOf(x) < 0)).slice(0, 2)));
    }
    $app.innerHTML = capJoc("First sounds") + `<div class="progres"><i style="width:${Math.round(100 * g.n / g.ws.length)}%"></i></div>
      <div class="pregunta-ang"><span class="dibuix-gran">${w.e}</span>
        <p class="frase-buit"><span class="buit-caixa${g.fet ? " ple" : ""}" id="buit">${g.fet ? esc(ini) : "?"}</span>${esc(w.en.slice(ini.length))}</p>
        <div class="altaveus"><button class="altaveu" data-fa="ang_jdiu" aria-label="Escolta">🔊</button></div></div>
      <div class="ops-ang dibuixos">${g.ops.map((o, i) => `<button class="op-ang text lletra-op" data-fa="ang_sons" data-arg="${i}">${esc(o)}</button>`).join("")}</div>`;
    g.diu = w.en; alcada();
  }
  function sonsToc(i) {
    const g = G; if (!g || g.id !== "sons" || g.fet) return;
    const w = g.ws[g.n], ini = inici(w.en), b = document.querySelectorAll(".lletra-op")[i];
    if (g.ops[i] === ini) {
      so("si"); g.fet = true; pintaSons(); parlaEn(w.en);
      setTimeout(() => {
        if (G !== g) return;
        g.n += 1; g.fet = false; g.ops = null;
        if (g.n >= g.ws.length) return acabaJoc("sons", g.errors === 0 ? 3 : g.errors <= 2 ? 2 : 1, `${g.ws.length} paraules`);
        pintaSons(); parlaEn(g.ws[g.n].en);
      }, 1200);
    } else { so("no"); g.errors += 1; if (b) { b.classList.add("tremola"); b.disabled = true; } parlaEn(w.en); }
  }

  // ---- Diàlegs (Chat): el personatge et parla i tu tries la resposta
  const DIALEGS = window.DIALEGS || [];
  function pintaDialegs() {
    G = null; vista = "jocs"; agCarrega();
    const tapes = DIALEGS.map((d, i) => { const est = AG.jocs["d_" + d.id];
      return `<button class="tapa" style="--c:${d.c}" data-fa="ang_dialeg" data-arg="${i}"><span class="tapa-e">${d.e}</span><b>${esc(d.en)}</b>
        <span class="tapa-ca">${esc(d.ca)}</span>${est ? `<span class="estrelles">${"★".repeat(est)}${"☆".repeat(3 - est)}</span>` : ""}</button>`; }).join("");
    $app.innerHTML = `<div class="llico-cap"><button class="tanca" data-fa="ang_jocs" aria-label="Torna als jocs">✕</button><h2 class="joc-titol">💬 Chat</h2></div>
      <p class="ajuda">Tria amb qui vols parlar. Escolta què et diu i contesta!</p><div class="prestatge">${tapes}</div>`;
    adalt(); alcada();
  }
  function comencaDialeg(i) {
    const d = DIALEGS[i]; if (!d) return;
    vista = "joc_ang";
    G = { id: "dialeg", d, k: 0, errors: 0, fet: [], ops: null };
    pintaDialeg(); G.diu = d.t[0][0]; parlaEn(G.diu, false, ".bombolla.ara .mot");
  }
  function pintaDialeg() {
    const g = G, d = g.d, t = d.t[g.k];
    if (!g.ops) g.ops = barreja([t[2]].concat(t[3]));
    const fets = g.fet.map((f) => `<div class="bombolla ell"><span class="cara">${d.e}</span><p>${esc(f[0])}</p></div><div class="bombolla jo"><p>${esc(f[1])}</p></div>`).join("");
    $app.innerHTML = capJoc(d.en) + `<div class="xat" style="--c:${d.c}">${fets}
        <div class="bombolla ell ara"><span class="cara">${d.e}</span><p>${motsTocables(t[0])}${t[4] ? `<span class="escena-xat">${t[4]}</span>` : ""}</p>
          <button class="altaveu petit" data-fa="ang_jdiu" aria-label="Escolta">🔊</button></div>
        <button class="tradueix" id="tradueix" data-fa="ang_ca">Què vol dir?</button><p class="trad" id="trad" hidden>«${esc(t[1])}»</p></div>
      <p class="consigna">Què li contestes?</p>
      <div class="ops-ang">${g.ops.map((o, i) => `<button class="op-ang text resposta-xat" data-fa="ang_resp" data-arg="${i}">${esc(o)}</button>`).join("")}</div>`;
    alcada();
    const x = document.querySelector(".xat .ara"); if (x && g.k) x.scrollIntoView({ block: "center" });
  }
  function dialegToc(i) {
    const g = G; if (!g || g.id !== "dialeg" || g.bloc) return;
    const t = g.d.t[g.k], b = document.querySelectorAll(".resposta-xat")[i];
    if (g.ops[i] === t[2]) {
      so("si"); g.bloc = true; parlaEn(t[2]);
      g.fet.push([t[0], t[2]]); g.k += 1; g.ops = null;
      if (b) b.classList.add("bona");
      setTimeout(() => {
        if (G !== g) return; g.bloc = false;
        if (g.k >= g.d.t.length) return acabaJoc("d_" + g.d.id, g.errors === 0 ? 3 : g.errors <= 2 ? 2 : 1, `Has parlat amb ${g.d.e} ${esc(g.d.en)}`);
        pintaDialeg(); g.diu = g.d.t[g.k][0]; parlaEn(g.diu, false, ".bombolla.ara .mot");
      }, 1400);
    } else { so("no"); g.errors += 1; if (b) { b.classList.add("dolenta"); b.disabled = true; } }
  }

  // ---- Say it!: escolta, grava't i compara (la gravació no surt del mòbil i s'esborra en acabar; no hi ha nota automàtica:
  // el reconeixement de veu falla molt amb nens, segons l'estudi)
  let gravacio = null;
  function pintaSay(msg) {
    const g = G, w = g.ws[g.n];
    $app.innerHTML = capJoc("Say it!") + `<div class="progres"><i style="width:${Math.round(100 * g.n / g.ws.length)}%"></i></div>
      <div class="targeta-nova">${w.e ? `<span class="dibuix-gran">${dibuix(w)}</span>` : ""}<span class="paraula-en">${esc(w.en)}</span>
        <div class="altaveus"><button class="altaveu" data-fa="ang_jdiu" aria-label="Escolta">🔊</button><button class="altaveu lent" data-fa="ang_lentjoc" aria-label="A poc a poc">🐢</button></div></div>
      <button class="boto grava${g.estat === "grava" ? " gravant" : ""}" style="--c:#F2544A" data-fa="ang_grava" ${g.estat === "grava" ? "disabled" : ""}>
        ${g.estat === "grava" ? "🔴 Parla ara…" : g.estat === "fet" ? "🎤 Torna-ho a dir" : "🎤 Ara tu!"}</button>
      ${msg ? `<p class="ajuda centrat">${msg}</p>` : ""}
      <button class="boto continua${g.estat === "fet" ? "" : " secundari"}" data-fa="ang_seg">${g.estat === "fet" ? "Continua" : "Ara no puc parlar · Continua"}</button>`;
    g.diu = w.en; alcada();
  }
  async function grava() {
    const g = G; if (!g || g.id !== "say" || g.estat === "grava" || g.demanant) return;
    if (!navigator.mediaDevices || !window.MediaRecorder) { g.estat = "fet"; return pintaSay("Aquest aparell no deixa gravar. Digues-ho en veu alta igualment!"); }
    const n = g.n, aqui = () => G === g && g.n === n;      // mateix joc i mateixa paraula
    let stream;
    g.demanant = true;
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) { g.demanant = false; if (!aqui()) return; g.estat = "fet"; return pintaSay("Cal donar permís al micròfon. Si no, digues-ho en veu alta igualment!"); }
    g.demanant = false;
    if (!aqui()) { stream.getTracks().forEach((t) => t.stop()); return; }     // ha sortit: el micròfon no es queda obert
    callaEn(); g.estat = "grava"; pintaSay();
    const trossos = [], rec = new MediaRecorder(stream);
    rec.ondataavailable = (e) => { if (e.data && e.data.size) trossos.push(e.data); };
    rec.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      if (!aqui()) return;
      if (gravacio) URL.revokeObjectURL(gravacio);
      gravacio = URL.createObjectURL(new Blob(trossos, { type: rec.mimeType || "audio/mp4" }));
      g.estat = "fet"; pintaSay("Escolta't… i ara la Cori!");
      const a = new Audio(gravacio);
      a.onended = () => { if (aqui()) parlaEn(g.ws[n].en); };
      a.play().catch(() => { if (aqui()) parlaEn(g.ws[n].en); });
    };
    rec.start();
    setTimeout(() => { if (rec.state !== "inactive") rec.stop(); }, 2200);
  }
  function sayNext() {
    const g = G; if (!g || g.id !== "say") return;
    if (gravacio) { URL.revokeObjectURL(gravacio); gravacio = null; }
    g.n += 1; g.estat = "escolta";
    if (g.n >= g.ws.length) return acabaJoc("say", 3, `Has dit ${g.ws.length} paraules en anglès!`);
    pintaSay(); parlaEn(g.ws[g.n].en);
  }

  // ---- Àlbum d'adhesius: un de nou cada 5 estrelles
  const ADHESIUS = "🦄 🐉 🦖 🚀 🛸 🌈 🐙 🦋 🐝 🦊 🐼 🐨 🦒 🦓 🐳 🐬 🦩 🦚 🦔 🦥 🍩 🍕 🍓 🍉 🧁 🍭 ⚽ 🏀 🎸 🥁 🎨 🏰 🚁 ⛵ 🌋 🌟 🪐 👑 🎩 🏆".split(" ");
  const adhesiusGuanyats = () => Math.min(ADHESIUS.length, Math.floor(estrellesTotals() / 5));
  function adhesiuNou() {
    agCarrega();
    const n = adhesiusGuanyats(), vistos = +AG.adh || 0;
    if (n <= vistos) return "";
    AG.adh = n; agDesa();
    return `<p class="adhesiu-nou">Adhesiu nou! <span>${ADHESIUS.slice(vistos, n).join(" ")}</span></p>`;
  }
  function pintaAlbum() {
    vista = "album"; agCarrega();
    const n = adhesiusGuanyats(), falten = 5 - (estrellesTotals() % 5);
    $app.innerHTML = `<div class="llico-cap"><button class="tanca" data-fa="ang_tria" aria-label="Torna">✕</button><h2 class="joc-titol">🦄 El meu àlbum</h2></div>
      <p class="ajuda">Tens ${n} de ${ADHESIUS.length} adhesius. ${n < ADHESIUS.length ? `Amb ${falten} estrelles més en guanyes un altre!` : "Els tens tots!"}</p>
      <div class="album">${ADHESIUS.map((a, i) => i < n ? `<span class="adhesiu">${a}</span>` : `<span class="adhesiu buit">?</span>`).join("")}</div>`;
    adalt(); alcada();
  }

  // ---- Per a la família: què ha fet, només amb les dades d'aquest mòbil
  const botoFamilia = () => `<button class="boto-familia" data-fa="ang_familia">👪 Per a la família: com va?</button>`;
  function pintaFamilia() {
    vista = "familia"; agCarrega();
    let paraules = 0, fetesLl = 0, totalLl = 0;
    UNITATS.forEach((u, ui) => llicons(u).forEach((l, li) => { totalLl++; if (AG.fet[ui + ":" + li]) { fetesLl++; if (l.tipus === "noves") paraules += l.w.length; } }));
    const contes = Object.keys(AG.contes).length, err = AG.err || {};
    const costen = Object.keys(err).sort((a, b) => err[b] - err[a]).slice(0, 6);
    const dades = [["🔥", ratxaDies() === 1 ? "1 dia seguit" : ratxaDies() + " dies seguits"], ["⭐", estrellesTotals() + " estrelles"],
      ["🔤", paraules + " paraules apreses"], ["🗺️", fetesLl + " de " + totalLl + " lliçons"], ["📚", contes + " de " + CONTES.length + " contes llegits"],
      ["🎮", Object.keys(AG.jocs).length + " jocs jugats"], ["📅", AG.dies.length + " dies que ha jugat"]];
    $app.innerHTML = `<div class="llico-cap"><button class="tanca" data-fa="ang_tria" aria-label="Torna">✕</button><h2 class="joc-titol">👪 Per a la família</h2></div>
      <div class="familia">${dades.map((d) => `<div class="dada"><span>${d[0]}</span><b>${esc(d[1])}</b></div>`).join("")}</div>
      ${costen.length ? `<h2 class="seccio-contes">Paraules que li costen</h2><p class="costen">${costen.map((w) => `<button class="fitxa" data-fa="ang_mot" data-arg="${esc(w)}">${esc(w)}</button>`).join(" ")}</p>
        <p class="ajuda">Surten al joc 🔁 Practise fins que les encerta.</p>` : ""}
      <p class="ajuda petita">Aquestes dades només són en aquest mòbil o tauleta. No hi ha noms i no s'envien enlloc.</p>`;
    adalt(); alcada();
  }

  // medalles: a pantalla completa, de una en una, i se'n van soles (mai una X petita)
  function mostraAvisos() {
    if (!A || !A.avisos || A.avisos.n <= avisosVistos) return;
    avisosVistos = A.avisos.n;
    const cua = A.avisos.llista.slice();
    const seguent = () => {
      const a = cua.shift();
      if (!a) { $capa.hidden = true; return; }
      $capa.innerHTML = `<div><img src="${img("medalla")}" alt=""><h2>${esc(a[1])}</h2><p>${esc(a[0])} ${esc(a[2])}</p></div>`;
      $capa.hidden = false; so("festa"); confeti(30);
      setTimeout(seguent, 2600);
    };
    setTimeout(seguent, vista === "final" ? 1200 : 0);
  }
})();
