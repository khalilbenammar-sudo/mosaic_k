// SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
// Simulations de Monte-Carlo de MOSAIC-K 2031 : probabilités de crise par scénario et par règle de prévention.
// Usage : node crises_mc.js [N] [--principal]   → ../resultats_crises.json (ou ../resultats_crises_principal.json)
// Les chocs aléatoires (récoltes, tourisme, énergie, taux mondiaux, arrêts brutaux, croissance mondiale) sont
// tirés avec les mêmes graines pour toutes les règles (nombres aléatoires communs), de 2027 à la fin de l'horizon.
const fs = require("fs");
const path = require("path");
const M = require("./moteur.js");
const N = Number(process.argv.find((a) => /^\d+$/.test(a)) || 500);
const principal = process.argv.includes("--principal");
const ET = JSON.parse(fs.readFileSync(path.join(__dirname, principal ? "etat_initial.json" : "etat_initial_2031.json"), "utf8"));
const { scenario } = M.makeScenarios(ET);
const FIN = ET.P.an1 - 1;
const REGLES = {
  aucune: {},
  ccyb: { regle_ccyb: 1 }, ltv: { regle_ltv: 1 }, reserves: { regle_reserves: 1 },
  budget: { regle_budget: 1 }, jubile: { regle_jubile: 1 },
  reserves_budget: { regle_reserves: 1, regle_budget: 1 },
  toutes: { regle_ccyb: 1, regle_ltv: 1, regle_reserves: 1, regle_budget: 1, regle_jubile: 1 },
  // contrefactuel : règles en place dès 2025 (avant le début du boom du scénario Minsky)
  ccyb_2025: { regle_ccyb: 1, _an_regles: 2025 },
  toutes_2025: { regle_ccyb: 1, regle_ltv: 1, regle_reserves: 1, regle_budget: 1, regle_jubile: 1, _an_regles: 2025 },
};
const BASES = ["reference", "double", "minsky"];
const pct = (v, p) => { const s = [...v].sort((a, b) => a - b); const i = (s.length - 1) * p, k = Math.floor(i); return s[k] + (s[Math.min(k + 1, s.length - 1)] - s[k]) * (i - k); };
const out = { N, fin: FIN, crises: M.CRISES, chocs: ET.chocs, resultats: {} };
const t0 = Date.now();
for (const b of BASES) {
  out.resultats[b] = {};
  // trajectoire sans chocs (pour repère)
  for (const [nom, R] of Object.entries(REGLES)) {
    if (nom.endsWith("_2025") && b !== "minsky") continue;
    const pmod = R._an_regles ? { an_regles: R._an_regles } : undefined;
    const base = scenario(b);
    const fr = (an) => ({ ...base(an), ...R });
    fr.trimestriel = base.trimestriel;
    const runs = [];
    for (let g = 1; g <= N; g++) {
      const H = new M.Modele(ET, M.exoAleatoire(ET.chocs, fr, g, 2027, ET.P.an1), pmod).simuler();
      runs.push(M.resumeTrajectoire(H, 2027, FIN));
    }
    const proba = (w) => Object.fromEntries(["toute", ...Object.keys(M.CRISES)].map((k) => [k, runs.filter((r) => r[w][k]).length / N]));
    const eventail = {};
    for (const ind of ["croissance", "chomage", "reserves", "inflation", "dette", "ponzi"]) {
      eventail[ind] = {};
      for (let y = 2027; y <= FIN; y++) {
        const v = runs.map((r) => r.an[y][ind]).filter(isFinite);
        eventail[ind][y] = [pct(v, 0.1), pct(v, 0.5), pct(v, 0.9)];
      }
    }
    const moy = (f) => runs.reduce((t, r) => t + f(r), 0) / N;
    out.resultats[b][nom] = {
      p3: proba("c3"), p5: proba("c5"), eventail,
      croissance: moy((r) => r.croissance), chomage: moy((r) => r.chomage), dette: moy((r) => r.dette),
      reserves_min_p10: pct(runs.map((r) => r.reserves_min), 0.1), prime_max_p90: pct(runs.map((r) => r.prime_max), 0.9),
    };
    const r = out.resultats[b][nom];
    console.log(`${b.padEnd(10)} ${nom.padEnd(9)} P(crise 2027-${2029}) ${(100 * r.p3.toute).toFixed(0).padStart(3)} %  2027-${FIN} ${(100 * r.p5.toute).toFixed(0).padStart(3)} % | change ${(100 * r.p5.change).toFixed(0)} % banc ${(100 * r.p5.bancaire).toFixed(0)} % réc ${(100 * r.p5.recession).toFixed(0)} % infl ${(100 * r.p5.inflation).toFixed(0)} % souv ${(100 * r.p5.souveraine).toFixed(0)} % | croiss ${r.croissance.toFixed(2)} chô ${r.chomage.toFixed(1)} dette ${r.dette.toFixed(0)}`);
  }
}
out.duree_s = (Date.now() - t0) / 1000;
fs.writeFileSync(path.join(__dirname, "..", principal ? "resultats_crises_principal.json" : "resultats_crises.json"), JSON.stringify(out));
console.log(`${Object.values(out.resultats).reduce((t, r) => t + Object.keys(r).length, 0) * N} simulations en ${out.duree_s.toFixed(0)} s`);
