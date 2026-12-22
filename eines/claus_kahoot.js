/* stdin: llista JSON de preguntes del Kahoot. stdout: totes les claus de veu que demanen (les regles, a web/juego/veu_kahoot.js). */
const fs = require("fs"), path = require("path");
const arrel = path.join(__dirname, "../web/juego");
globalThis.VEUK = { sencers: JSON.parse(process.argv[2] || "[]") };
require(path.join(arrel, "veu_kahoot.js"));
const tot = new Map();
for (const q of JSON.parse(fs.readFileSync(0, "utf8"))) for (const f of VK.frases(q)) for (const k of f) if (!tot.has(k)) tot.set(k, VK.fitxer(k));
console.log(JSON.stringify([...tot]));
