// SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
/* Contrôle de l'année 2024 et de 2025 : la simulation de référence, partie des encours de fin 2023,
 * est confrontée aux encours observés fin 2024 et aux grandeurs observées de 2025.
 * node app/controle_2024.js [--json] */
const fs = require("fs"), path = require("path"), M = require("./moteur.js");
const ET = JSON.parse(fs.readFileSync(path.join(__dirname, "etat_initial.json"), "utf8"));
const { scenario } = M.makeScenarios(ET);
const H = new M.Modele(ET, scenario("reference")).simuler();
const an = (y) => H.filter((h) => Math.floor(h.an - 1e-9) === y);
const fin = (y) => { const q = an(y); return q[q.length - 1]; };
const moy = (y, f) => { const q = an(y); return q.reduce((a, h) => a + f(h), 0) / q.length; };
const ENC = [   // observés fin 2024 (Md TND) : Finances, BCT
  ["Dette intérieure de l'État", 135.0 * 0.538, (h) => h.B],
  ["Dette extérieure de l'État", 135.0 * 0.462, (h) => h.FXpub],
  ["Crédits bancaires", 118.6, (h) => h.L + h.Mort + h.CC1 + (h.CS || 0)],
  ["Crédits aux ménages", 29.407, (h) => h.Mort + h.CC1],
  ["Masse monétaire M3", 132.7, (h) => h.M2],
  ["Réserves de change", 27.0, (h) => h.Res],
];
const enc = ENC.map(([nom, obs, f]) => ({ nom, obs, sim: f(fin(2024)) }));
const ecart_moyen = enc.reduce((a, x) => a + Math.abs(x.sim / x.obs - 1), 0) / enc.length;
const r = {
  encours_2024: enc, ecart_moyen,
  inflation_2024: moy(2024, (h) => h.infl), croissance_2025: moy(2025, (h) => h.GDPr) / moy(2024, (h) => h.GDPr) - 1,
  inflation_2025: moy(2025, (h) => h.infl), chomage_2025: moy(2025, (h) => h.unemp),
  menages_2025: fin(2025).Mort + fin(2025).CC1,
  observe: { inflation_2024: 0.070, croissance_2025: 0.025, inflation_2025: 0.052, chomage_2025: 0.152, menages_2025: 30.464 },
  // 2026 (décembre 2026, données partielles) : croissance T1-T3 2,6 / 2,3 / 1,9 % (INS), inflation 4,9 % en janvier à
  // 5,6 % en novembre (INS), chômage 15 % aux T1 et T3 (INS), avoirs nets en devises 23,0 Md au 11 décembre (BCT, 87 jours)
  croissance_2026: moy(2026, (h) => h.GDPr) / moy(2025, (h) => h.GDPr) - 1, inflation_2026: moy(2026, (h) => h.infl),
  chomage_2026: moy(2026, (h) => h.unemp), reserves_2026: fin(2026).Res,
  observe_2026: { croissance_2026: 0.022, inflation_2026: 0.054, chomage_2026: 0.150, reserves_2026: 23.0 },
};
// Le chômage du modèle (population active − emplois formels et informels, population active en croissance régulière)
// ne retire pas de la population active ceux qui cessent de chercher : il se compare au chômage de l'INS à taux
// d'activité constant (section 93). INS : T3 2026, 4 201,3 milliers d'actifs, 3 569,4 milliers d'occupés, taux
// d'activité 44,6 % ; T3 2025, 46,1 %. Nouvelle définition (19e CIST, bulletin INS de septembre 2025) : 17,2 %.
{ const pop15 = 4201.3 / 0.446, actifs = 0.461 * pop15;
  r.chomage_activite_constante_2026 = (actifs - 3569.4) / actifs; r.chomage_cist19 = 0.172; }
r.chomage_ins_modele_2025 = moy(2025, (h) => h.unemp_ins); r.chomage_ins_modele_2026 = moy(2026, (h) => h.unemp_ins);
if (process.argv.includes("--json")) console.log(JSON.stringify(r));
else {
  console.log("Encours fin 2024 : simulé / observé");
  for (const x of enc) console.log(`  ${x.nom.padEnd(28)} ${x.sim.toFixed(1).padStart(6)} / ${x.obs.toFixed(1)}  (${(100 * (x.sim / x.obs - 1)).toFixed(1)} %)`);
  console.log(`  écart absolu moyen : ${(100 * ecart_moyen).toFixed(1)} %`);
  const o = r.observe, p = (v) => (100 * v).toFixed(1) + " %";
  console.log(`Inflation 2024 ${p(r.inflation_2024)} (obs. ${p(o.inflation_2024)}) ; croissance 2025 ${p(r.croissance_2025)} (obs. ${p(o.croissance_2025)}) ; ` +
    `inflation 2025 ${p(r.inflation_2025)} (obs. ${p(o.inflation_2025)}) ; chômage 2025 ${p(r.chomage_2025)} (obs. ${p(o.chomage_2025)}) ; ` +
    `crédits aux ménages fin 2025 ${r.menages_2025.toFixed(1)} Md (obs. ${o.menages_2025})`);
  const o6 = r.observe_2026;
  console.log(`2026 (partiel) : croissance ${p(r.croissance_2026)} (obs. ≈ ${p(o6.croissance_2026)}) ; inflation ${p(r.inflation_2026)} (obs. ≈ ${p(o6.inflation_2026)}) ; ` +
    `chômage ${p(r.chomage_2026)} (obs. ${p(o6.chomage_2026)}) ; réserves fin 2026 ${r.reserves_2026.toFixed(1)} Md (obs. ≈ ${o6.reserves_2026})`);
  console.log(`Chômage, autres mesures : INS à taux d'activité constant (46,1 %) T3 2026 ${p(r.chomage_activite_constante_2026)} ; ` +
    `INS nouvelle définition (19e CIST) ${p(r.chomage_cist19)} ; modèle 2025 ${p(r.chomage_2025)}, 2026 ${p(r.chomage_2026)} ; ` +
    `modèle sans les découragés (section 97) 2025 ${p(r.chomage_ins_modele_2025)}, 2026 ${p(r.chomage_ins_modele_2026)}`);
}
