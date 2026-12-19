// SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
// Vérifie que le moteur JavaScript reproduit le modèle Python (node verifier_moteur.js)
const fs = require("fs");
const path = require("path");
const M = require("./moteur.js");
const suf = process.argv.includes("--2031") ? "_2031" : "";   // node verifier_moteur.js [--2031]
const ET = JSON.parse(fs.readFileSync(path.join(__dirname, `etat_initial${suf}.json`), "utf8"));
const REF = JSON.parse(fs.readFileSync(path.join(__dirname, `reference_python${suf}.json`), "utf8"));
const { scenario } = M.makeScenarios(ET);
let pire = 0;
for (const sc of Object.keys(REF)) {
  let exo;
  if (sc.startsWith("__alea_")) {            // règles de prévention actives + chocs aléatoires (graine)
    const [, base, graine] = sc.match(/^__alea_(.*)_(\d+)$/);
    const b = scenario(base);
    const fr = (an) => ({ ...b(an), regle_ccyb: 1, regle_ltv: 1, regle_reserves: 1, regle_budget: 1, regle_jubile: 1 });
    fr.trimestriel = b.trimestriel;
    exo = M.exoAleatoire(ET.chocs, fr, Number(graine), 2027, ET.P.an1);
  } else exo = scenario(sc);
  const mod = new M.Modele(ET, exo);
  const t0 = Date.now();
  const H = mod.simuler();
  const ms = Date.now() - t0;
  let ecart = 0, ou = "";
  for (const k of Object.keys(REF[sc])) {
    REF[sc][k].forEach((v, i) => {
      const j = H[i][k];
      const d = Math.abs(j - v) / Math.max(1e-6, Math.abs(v));
      if (d > ecart) { ecart = d; ou = `${k} au pas ${i} (${v} contre ${j})`; }
    });
  }
  const sfc = Math.max(...mod.verif.map((v) => Math.max(Math.abs(v.somme_capacites_financement), Math.abs(v.ecart_banque_centrale), Math.abs(v.ecart_PIB))));
  pire = Math.max(pire, ecart);
  console.log(`${sc.padEnd(18)} écart relatif max ${ecart.toExponential(2)} ${ecart > 1e-8 ? "← " + ou : ""} | cohérence ${sfc.toExponential(1)} | ${ms} ms`);
}
console.log(pire < 1e-8 ? "OK : le moteur JavaScript reproduit le modèle Python." : "ÉCART à corriger");
