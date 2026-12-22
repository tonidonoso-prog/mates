/* Veu del KAHOOT (22 des 2026): quins MP3 (web/juego/veu_k/) sonen per a cada pregunta. Abans llegia la veu del mòbil, que si no té
   català parla amb un altre accent. Les preguntes fixes estan gravades senceres; les que porten números es munten per trossos
   («quin és el doble de» + «dotze»). El nom del fitxer és l'empremta del text, així no cal cap llista de 7.000 entrades.
   eines/grava_kahoot.py grava els fitxers amb les MATEIXES regles (si canvies res aquí, canvia-ho allà; tests/test_veu_kahoot.py ho comprova). */
(function (arrel) {
  "use strict";
  function empremta(t) {                       // cyrb53
    let a = 0xdeadbeef, b = 0x41c6ce57;
    for (let i = 0; i < t.length; i++) { const c = t.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); }
    a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
    b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
    return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
  }
  const net = (t) => t.toLowerCase().replace(/<[^>]*>/g, "").replace(/[^\p{L}\p{N}\s,.'’€·:?!;-]/gu, "").replace(/\s+/g, " ").trim();
  const ca = (t) => "ca:" + net(t), en = (t) => "en:" + net(t);
  // 0-199 sencers; més amunt, «tres-cents» + «quaranta-dos». forma: "" (vint-i-u), "m" (vint-i-un ous), "f" (vint-i-dues pomes)
  function num(n, forma) {
    if (n >= 1000) return ["#" + Math.floor(n / 1000) * 1000].concat(n % 1000 ? num(n % 1000, forma) : []);
    if (n >= 200) return ["#" + Math.floor(n / 100) * 100].concat(n % 100 ? num(n % 100, forma) : []);
    const u = n % 10, d = n % 100, canvia = d !== 11 && d !== 12 && (u === 1 || (u === 2 && forma === "f"));
    return ["#" + n + (forma && canvia ? forma : "")];
  }
  const NOMS = /CROMOS|CANIQUES|CAIXES|PERSONES|AVELLANES|OCELLS|POMES|OUS|VAGONS|GLOBUS|GRANOTES|FLORS|COTXES|BOSSES|GATS|AMICS|CAPSES/;
  const FEM = /CANIQUES|PERSONES|AVELLANES|POMES|GRANOTES|FLORS/;              // tots els números del problema són d'aquesta cosa
  const SIGNES = { "+": "més", "-": "menys", "−": "menys", "×": "per", "X": "per", "x": "per", "=": "fa" };
  function trossosText(q) {
    const t = q.text.trim(); let m;
    if ((m = /^COM ES DIU «([^»]+)» EN CATALÀ\?$/.exec(t))) return [ca("com es diu"), en(m[1]), ca("en català?")];
    if ((m = /^QUIN NÚMERO ÉS «([^»]+)»\?$/.exec(t))) return [ca("quin número és"), en(m[1])];
    if ((m = /^QUINA LLETRA FALTA\?\s+(.+?)\s+\(/.exec(t))) return [ca("quina lletra falta?"), ca(m[1].replace(/ /g, "").replace("_", q.opcions[q.correcta]))];
    if (!/\d/.test(t) || (arrel.VEUK && arrel.VEUK.sencers.indexOf(empremta(ca(t))) >= 0)) return [ca(t)];
    if (/[DL]'\d+\?$/.test(t)) return [ca(t)];                                   // «el doble d'11», «de l'1»: gravades senceres, el «d'» sol no es pot dir
    // «Quants diners són?  1 € + 20 cèntims»
    if (/€|CÈNTIMS/.test(t)) return [ca("quants diners són?")].concat(...t.split("?")[1].split("+").map((x, i) => (i ? [ca("més")] : []).concat(ca(x))));
    const problema = NOMS.test(t), out = [], peces = t.match(/\d[\d.]*\d|\d|[^\d]+/g);
    peces.forEach((p, i) => {
      if (/^\d/.test(p)) {
        const seg = peces[i + 1] || "", f = !problema ? "" : FEM.test(t) || /^ (BOSSES|CAPSES|CAIXES)/.test(seg) ? "f" : "m";
        out.push(...num(+p.replace(/\./g, ""), f)); return;
      }
      if (/\p{L}{2}/u.test(p)) {                                                  // un tros de frase
        const s = p.trim().replace(/^[.,?]\s*/, ""); if (/\p{L}{2}/u.test(s)) out.push(ca(s)); return;
      }
      if (/,\s*\?/.test(p)) { out.push(ca("quin número ve després?")); return; }
      if (/=\s*\?/.test(p)) { out.push(ca("quant fa?")); return; }
      for (const ch of p) if (SIGNES[ch]) out.push(ca(SIGNES[ch])); else if (ch === "?" && peces.length > 1 && /[+\-−×xX=]/.test(t)) out.push(ca("quin número"));
    });
    if (/[+\-−×]/.test(t) && !/[?=]/.test(t)) out.push(ca("quant fa?"));
    return out;
  }
  function trossosOpcio(o, angles, forma) {
    const t = net(o); if (!t || !/[\p{L}\p{N}]/u.test(t)) return [];
    if (/^\d+$/.test(t) || /^\d{1,3}(\.\d{3})+$/.test(t)) return num(+t.replace(/\./g, ""), forma);
    return [(angles ? "en:" : "ca:") + t];
  }
  // [[trossos de la pregunta], [trossos de la 1a resposta], ...]
  function frases(q) {
    const angles = /EN ANGLÈS\?$/.test(q.text.trim());
    // «Quantes en queden?» -> una, dues; «Quants ocells…?» -> un, dos; si no compta coses, el número sol: u, dos
    const compta = q.text.match(/QUANT[EA]?S(?! DESENES)/g), forma = !compta ? "" : compta[compta.length - 1] === "QUANTES" ? "f" : "m";
    return [trossosText(q)].concat(q.opcions.map((o) => trossosOpcio(o, angles, forma))).filter((x) => x.length);
  }
  arrel.VK = { empremta, net, num, frases, fitxer: (clau) => "veu_k/" + empremta(clau) + ".mp3" };
})(typeof window === "object" ? window : globalThis);
