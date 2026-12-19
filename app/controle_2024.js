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
};
if (process.argv.includes("--json")) console.log(JSON.stringify(r));
else {
  console.log("Encours fin 2024 : simulé / observé");
  for (const x of enc) console.log(`  ${x.nom.padEnd(28)} ${x.sim.toFixed(1).padStart(6)} / ${x.obs.toFixed(1)}  (${(100 * (x.sim / x.obs - 1)).toFixed(1)} %)`);
  console.log(`  écart absolu moyen : ${(100 * ecart_moyen).toFixed(1)} %`);
  const o = r.observe, p = (v) => (100 * v).toFixed(1) + " %";
  console.log(`Inflation 2024 ${p(r.inflation_2024)} (obs. ${p(o.inflation_2024)}) ; croissance 2025 ${p(r.croissance_2025)} (obs. ${p(o.croissance_2025)}) ; ` +
    `inflation 2025 ${p(r.inflation_2025)} (obs. ${p(o.inflation_2025)}) ; chômage 2025 ${p(r.chomage_2025)} (obs. ${p(o.chomage_2025)}) ; ` +
    `crédits aux ménages fin 2025 ${r.menages_2025.toFixed(1)} Md (obs. ${o.menages_2025})`);
}
