// SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
/* MOSAIC-K — moteur de simulation en JavaScript.
 * Traduction fidèle de MosaicK._flux / pas / simuler (modele.py), à partir du point de départ calé
 * en Python (etat_initial.json, produit par exporter_etat.py). Vérifié contre le modèle Python par
 * verifier_moteur.js. Utilisable dans le navigateur (global MOSAIC) et dans Node (module.exports).
 */
(function (root) {
  "use strict";
  const A = 0, I = 1, E = 2, C = 3, S = 4, O = 5, M = 6, NB = 7, MARCH = [I, C, S];   // O : pétrole brut ; M : mines

  // ---------------------------------------------------------------- petits outils vectoriels
  const z = (n = NB) => new Array(n).fill(0);
  const cp = (v) => (Array.isArray(v) ? v.map(cp) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, cp(x)])) : v);
  const sum = (v) => v.reduce((s, x) => s + x, 0);
  const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
  const vmap = (f, ...vs) => vs[0].map((_, i) => f(...vs.map((v) => (Array.isArray(v) ? v[i] : v))));
  const clip = (x, lo, hi) => Math.min(Math.max(x, lo), hi);
  const matvec = (M, v) => M.map((row) => dot(row, v));            // (M @ v)[i] = Σ_j M[i][j] v[j]
  const matTvec = (M, v) => v.map((_, j) => M.reduce((s, row, i) => s + row[j] * v[i], 0)); // (Mᵀ v)[j]
  // loi normale (Abramowitz et Stegun 7.1.26, même calcul qu'en Python)
  function phi(zv) {
    const xx = Math.abs(zv) / Math.sqrt(2), t = 1 / (1 + 0.3275911 * xx);
    const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-xx * xx);
    return 0.5 * (1 + (zv >= 0 ? y : -y));
  }
  // Gini entre quintiles (courbe de Lorenz par segments)
  function giniQuintiles(v) {
    const t = v.reduce((a, b) => a + b, 0);
    let L = 0, acc = 0;
    for (const x of v) { const L1 = L + x / t; acc += L1 + L; L = L1; }
    return 1 - 0.2 * acc;
  }
  // bloc distributif : inflation par catégorie de ménages, Gini, pauvreté par région (même calcul qu'en Python)
  function penurieModele(D, st, an, prem, cover, penAdd) {
    const pa = D.pen_an, ps = D.pen_s;
    if (an <= pa[pa.length - 1]) {
      let k = 0;
      while (k < pa.length - 2 && an > pa[k + 1]) k++;
      const w = Math.min(Math.max((an - pa[k]) / (pa[k + 1] - pa[k]), 0), 1);
      return ps[k] + w * (ps[k + 1] - ps[k]);
    }
    const s = ps[ps.length - 1] + D.pen_kp * (prem - st.prem26) +
      D.pen_kc * (Math.max(0, D.pen_cov - cover) - Math.max(0, D.pen_cov - st.cov26)) / D.pen_cov + penAdd;
    return Math.min(Math.max(s, 0), 0.9);
  }
  // reconstruction libyenne (même calcul qu'en Python, modele.libye) : volumes de la période pour l'intensité
  function libyeModele(P, x, an) {
    const z = { x: 0, btp: 0, rem: 0, fdi: 0 };
    const it = x.libye_int || 0;
    if (it <= 0 || !P.lib_x) return z;
    let k = x.libye_k !== undefined ? x.libye_k : -1;
    if (k < 0) { if (an < 2027 - 1e-9) return z; k = Math.min(Math.floor(an + 1e-9) - 2027, 9); }
    return { x: it * P.lib_x[k], btp: it * P.lib_btp[k], rem: it * P.lib_rem[k], fdi: it * P.lib_fdi[k] };
  }
  // module régional (même calcul qu'en Python, distribution.regions) : valeur ajoutée localisée (croissance réelle),
  // administration déconcentrée, fonds de péréquation à somme nulle ; déplace la dépense moyenne des régions
  function regionsModele(D, st, va, vaAdm, gdp, loc, deconc, pereq, maj, defl, dt, fonds, pole, libye) {
    const n = 7;
    if (!va) return { rel: new Array(n).fill(1), transfert: new Array(n).fill(0), pop: D.pop_r.slice(), cong: 0 };
    const W = D.reg_w, K = D.reg_k, pop = D.pop_r, aw = D.reg_adm, lam = D.reg_lambda;
    const v = va.map((x) => x / defl);
    if (st.reg_va === undefined) {
      st.reg_va = W.map((row) => row.map((w, s) => w * v[s]));
      st.reg_vaprec = v.slice();
      st.reg_y0 = st.reg_va.map((row, r) => row.reduce((a, x, s) => a + x * lam[s], 0) + aw[r] * vaAdm);
    }
    const dv = v.map((x, s) => x - st.reg_vaprec[s]);
    // clé de localisation : parts historiques, sites des projets (loc), pôle agroalimentaire du Nord-Ouest (A, I)
    const pl = pole || [0, 0];
    const kef = (r, s) => { let k = W[r][s] + loc * (K[r][s] - W[r][s]); if (s < 2 && pl[s] > 0) k = (1 - pl[s]) * k + (r === 2 ? pl[s] : 0); return k; };
    const vaR = st.reg_va.map((row, r) => row.map((x, s) => x + kef(r, s) * dv[s]));
    const base = vaR.map((row, r) => row.reduce((a, x, s) => a + x * lam[s], 0) + vaAdm / defl * (aw[r] + deconc * (pop[r] - aw[r])));
    const tb = base.reduce((a, x) => a + x, 0);
    const T = base.map((b, r) => pereq * gdp / defl * (D.reg_besoin[r] - b / tb));
    if (st.reg_pop === undefined) st.reg_pop = pop.slice();
    const pr = st.reg_pop.map((p, r) => p / pop[r]);                       // population relative à 2024
    // fonds régionaux : investissements dépensés dans les régions propriétaires au lieu de suivre le BTP national
    let TF = new Array(n).fill(0);
    if (fonds && sum(fonds) > 0) {
      const f = fonds.map((x) => x / defl), fs = sum(f), C3 = 3;
      TF = D.reg_ep.map((row, r) => lam[C3] * (row.reduce((a, w, s) => a + w * f[s], 0) - (W[r][C3] + loc * (K[r][C3] - W[r][C3])) * fs));
    }
    // reconstruction libyenne : exportations et chantiers surtout au Sud-Est, transferts selon l'origine des travailleurs
    let TL = new Array(n).fill(0);
    const lb = libye || [0, 0, 0];
    if (lb[0] > 0 || lb[1] > 0 || lb[2] > 0)
      TL = D.reg_lib.map((g, r) => lam[1] * lb[0] * (g - kef(r, 1)) + lam[4] * lb[1] * (g - kef(r, 4)) + lb[2] * (D.reg_lib_rem[r] - pop[r]));
    const idx = base.map((b, r) => (b + T[r] + TF[r] + TL[r]) / st.reg_y0[r] / Math.pow(pr[r], D.mig_eta));
    const dep = D.dep_r, sp = st.reg_pop.reduce((a, p, r) => a + p * dep[r], 0);
    const m = idx.reduce((a, x, r) => a + st.reg_pop[r] * dep[r] / sp * x, 0);
    const rel = idx.map((x) => x / m);
    // migrations internes : attractivité = écart de niveau de vie, moins l'encombrement ; somme nulle
    const niv = dep.map((d, r) => d * rel[r]), nm = st.reg_pop.reduce((a, p, r) => a + p * niv[r], 0);
    const att = niv.map((x, r) => Math.log(x / nm) - D.mig_theta * Math.log(pr[r]));
    const am = st.reg_pop.reduce((a, p, r) => a + p * att[r], 0);
    const flux = st.reg_pop.map((p, r) => D.mig_mu * p * (att[r] - am));
    const c = D.reg_cong, cp0 = c.reduce((a, x, r) => a + x * pop[r], 0);
    const cong = c.reduce((a, x, r) => a + x * pop[r] * Math.log(pr[r]), 0) / cp0;
    const popNow = pr.map((x, r) => x * pop[r]);
    if (maj) { st.reg_va = vaR; st.reg_vaprec = v; st.reg_pop = st.reg_pop.map((p, r) => p + dt * flux[r]); }
    return { rel, transfert: T.map((x) => x * defl), pop: popNow, cong, flux, fonds: TF.map((x) => x * defl) };
  }
  function pasDistribution(D, st, pc, C, Pop, n1, n2, cpi, inflMod, gEnc, dt, an, prem, cover, e, pwA, penAdd, sForce, loyer, loyerIns, wLoyer, va, vaAdm, gdp, regLoc, regDeconc, pereq, fonds, pole, libye) {
    const mv = (M, v) => M.map((r) => r.reduce((a, w, j) => a + w * v[j], 0));
    const pg = mv(D.map, pc);
    if (st.pg0 === undefined) {
      Object.assign(st, { e0: e, pwA0: pwA, prem0: prem, prem26: prem, cov26: cover,
        hist_v: [0, 1, 2, 3].map((j) => D.r_lag_v.map((r) => Math.pow(r, (4 - j) / 4))),
        peff0: (1 - D.pen_s[0]) + D.pen_s[0] * D.m0,
        pg0: pg.slice(), penc: 1, penc_ref: 1,
        hist_ref: [0, 1, 2, 3].map((j) => Math.pow(D.r_lag[D.i_ens], (4 - j) / 4)), C10: C[0] / n1, C20: C[1] / n2, Ct0: C[0] + C[1], Pop0: Pop, cpi0: cpi,
        hist: [0, 1, 2, 3].map((j) => D.r_lag.map((r) => Math.pow(r, (4 - j) / 4))) });
    }
    const rel = pg.map((v, g) => (st.pg0[g] > 0 ? v / st.pg0[g] : 0));
    rel[0] = st.penc;
    // loyers (groupe « Logement ») : baux en cours dans l'indice officiel, loyers de marché dans l'inflation vécue
    const iLog = 4, omL = wLoyer ? wLoyer / (D.pond_log || 0.19019019019019023) : 0, relLog = rel[iLog];
    if (loyerIns !== undefined && loyerIns !== null && omL > 0) rel[iLog] = (1 - omL) * relLog + omL * loyerIns;
    const Pd = mv(D.om, rel), ie = D.i_ens;
    if (an < D.pen_an[D.pen_an.length - 1] + 1e-9) { st.prem26 = prem; st.cov26 = cover; }
    let sPen = penurieModele(D, st, an, prem, cover, penAdd);
    if (sForce !== undefined && sForce !== null) sPen = Math.min(Math.max(sForce + penAdd, 0), 0.9);   // pénurie du modèle
    const mSub = D.m0 * ((1 + prem) / (1 + st.prem0)) * (e * pwA / (st.e0 * st.pwA0)) / st.penc;
    const relV = rel.slice(); relV[0] = st.penc * ((1 - sPen) + sPen * mSub) / st.peff0;
    if (loyer !== undefined && loyer !== null && omL > 0) relV[iLog] = (1 - omL) * relLog + omL * loyer;
    const PdV = mv(D.om, relV);
    const relRef = rel.slice(); relRef[0] = st.penc_ref;
    const Pref = D.om[ie].reduce((a, w, g) => a + w * relRef[g], 0);
    const Pk = Pd.map((v) => (cpi / st.cpi0) * v / Pref);
    const infl = Pd.map((v, k) => (1 + inflMod) * (v / st.hist[0][k]) / (Pref / st.hist_ref[0]) - 1);
    const PkV = PdV.map((v) => (cpi / st.cpi0) * v / Pref);
    const inflV = PdV.map((v, k) => (1 + inflMod) * (v / st.hist_v[0][k]) / (Pref / st.hist_ref[0]) - 1);
    const c1 = (C[0] / n1) / st.C10, c2 = (C[1] / n2) / st.C20;
    const sq = D.a_q.map((a, k) => a * (1 - 0.437) + D.b_q[k] * 0.437);
    const q = D.a_q.map((a, k) => (a * (1 - 0.437) * c1 + D.b_q[k] * 0.437 * c2) / sq[k]);
    const moy = ((C[0] + C[1]) / st.Ct0) / (Pop / st.Pop0);
    const sqq = sq.reduce((a, v, k) => a + v * q[k], 0);
    const cq = q.map((v) => v * moy / sqq);
    const reel = cq.map((v, k) => v / Pk[k]);
    const gini = D.gini_fact * giniQuintiles(sq.map((v, k) => v * cq[k]));
    const giniReel = D.gini_fact * giniQuintiles(sq.map((v, k) => v * reel[k]));
    const reg = regionsModele(D, st, va, vaAdm || 0, gdp || 0, regLoc || 0, regDeconc || 0, pereq || 0, true, cpi / st.cpi0, dt, fonds, pole, libye);
    const gr = mv(D.comp, cq).map((g, r) => g * reg.rel[r]);
    const mu = D.mu_r.map((m, r) => m + D.ln_F_dep + Math.log(gr[r]));
    const lOff = Math.log(Pk[ie]), lQ1 = Math.log(Pk[0]);
    const povR = mu.map((m, r) => phi((Math.log(D.z_off[r]) + lOff - m) / D.sig_r[r]));
    const povRQ1 = mu.map((m, r) => phi((Math.log(D.z_q1[r]) + lQ1 - m) / D.sig_r[r]));
    const lQ1v = Math.log(PkV[0]);
    const povRV = mu.map((m, r) => phi((Math.log(D.z_q1v[r]) + lQ1v - m) / D.sig_r[r]));
    const reelV = cq.map((v, k) => v / PkV[k]);
    const popR = reg.pop;
    const pov = povR.reduce((a, v, r) => a + popR[r] * v, 0), povQ1 = povRQ1.reduce((a, v, r) => a + popR[r] * v, 0);
    st.hist = st.hist.slice(1).concat([Pd.slice()]);
    st.hist_v = st.hist_v.slice(1).concat([PdV.slice()]);
    st.hist_ref = st.hist_ref.slice(1).concat([Pref]);
    st.penc *= 1 + dt * gEnc;
    st.penc_ref *= 1 + dt * D.g_enc;
    return { dist_prix: Pk, dist_infl: infl, dist_reel: reel, dist_gini: gini, dist_gini_reel: giniReel,
      dist_s8020: (sq[4] * reel[4]) / (sq[0] * reel[0]), dist_infl_Q1: infl[0], dist_pov_CO: povR[4], dist_pov_SE: povR[5], dist_pov_SO: povR[6], dist_pov_NO: povR[2],
      dist_infl_v: inflV, dist_prix_v: PkV, dist_reel_v: reelV, dist_gini_v: D.gini_fact * giniQuintiles(sq.map((v, k) => v * reelV[k])),
      dist_pov_r_v: povRV, dist_pov_v: povRV.reduce((a, v, r) => a + popR[r] * v, 0), dist_penurie: sPen, dist_m_subst: mSub, dist_pov_r: povR, dist_pov: pov, dist_pov_r_q1: povRQ1, dist_pov_q1: povQ1,
      dist_reg_rel: reg.rel, dist_reg_transfert: reg.transfert, dist_reg_pop: reg.pop, dist_reg_cong: reg.cong, dist_reg_fonds: reg.fonds || new Array(7).fill(0), dist_reg_dep: D.dep_r ? gr.map((g, r) => D.dep_r[r] * g / (D.dep_r[0] * gr[0])) : null };
  }
  // parts de la dette des entreprises privées dans les profils de Minsky (couvert, spéculatif, Ponzi)
  function minskyParts(MK, sigma, mat) {
    let tot = 0, h = 0, sp = 0, po = 0;
    for (let k = 0; k < MK.CF.length; k++) {
      const cf = MK.CF[k], it = MK.INT[k], d = MK.D[k];
      if (d <= 1e-9) continue;
      tot += d;
      if (cf <= 0) { po += d; continue; }
      const mu = Math.log(cf / d) - 0.5 * sigma * sigma;
      const i = Math.max(it / d, 1e-9);
      const pPon = phi((Math.log(i) - mu) / sigma);
      const pCov = 1 - phi((Math.log(i + 1 / mat) - mu) / sigma);
      po += d * pPon; h += d * pCov; sp += d * (1 - pPon - pCov);
    }
    tot = Math.max(tot, 1e-9);
    return [h / tot, sp / tot, po / tot];
  }
  function solve(M, b) {                                             // élimination de Gauss avec pivot partiel
    const n = b.length, a = M.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) {
      let p = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(a[r][c]) > Math.abs(a[p][c])) p = r;
      [a[c], a[p]] = [a[p], a[c]];
      for (let r = c + 1; r < n; r++) {
        const f = a[r][c] / a[c][c];
        for (let k = c; k <= n; k++) a[r][k] -= f * a[c][k];
      }
    }
    const x = z(n);
    for (let r = n - 1; r >= 0; r--) {
      let s = a[r][n];
      for (let k = r + 1; k < n; k++) s -= a[r][k] * x[k];
      x[r] = s / a[r][r];
    }
    return x;
  }

  // ---------------------------------------------------------------- scénarios (hypothèses exogènes)
  function makeScenarios(ET) {
    const SCANDALES = ET.scandales, K_CASH = ET.k_cash, ALIM_DOM = ET.alim_dom || { apres: 0 };
    const choc_scandales = (d, an, cas) => {
      const c = SCANDALES[cas];
      d.wo_extra = Math.floor(an) === 2025 ? [c.wo_A, c.wo_I, 0, 0, 0, 0, 0] : z();
      d.perte_patrimoine = an >= 2025 ? [c.perte_H1, c.perte_H2] : [0, 0];
      d.CAR_T_add = an >= 2025 && an < 2025 + c.duree ? c.coussin : 0;
      return d;
    };
    const exo_base0 = (an) => ({
      pi_w: 0.025, g_w: 0.028, r_w: 0.040, food_prem: 0.0, gas_idx: 1.0, carb_idx: 1.0, xprem: z(),
      rain: Math.pow(1 - 0.004, an - 2024), tour: 1.0, tour_prog: 0.0, reg_loc: 0.0, reg_deconc: 0.0, pereq: 0.0, fonds_reg: 0.0, pole_no_I: 0.0, pole_no_A: 0.0,
      ren_GW: 0.15, des_add: 15.0, irr_eff: 0.0, irr_inv: 0.0, irr_land: 0.0, conc: 0.0, g_adm: 0.04,
      tit_add: 0.0, credit_relax: 0.0, psi0: 0.0, kslope_mult: 1.0, kshift: 0.0, rationing_off: false, mort_boost: 0.0,
      form: 1.0, sb_extra: 0.0, risk_add: 0.0, fdi_mult: 1.0, wd_add: 0.0, oil_g: 0.0,
      k_cash: K_CASH[String(Math.floor(an))] !== undefined ? K_CASH[String(Math.floor(an))] : K_CASH.apres,
      reforme_cheque: an >= 2025 ? 1.0 : 0.0,
      g_padm: 0.0, fe_pol: an < 2027 ? 0.0 : 1.0,
      alim_dom: an < 2025 ? 0 : (ALIM_DOM[String(Math.floor(an))] !== undefined ? ALIM_DOM[String(Math.floor(an))] : ALIM_DOM.apres),
      wo_extra: z(), perte_patrimoine: [0, 0], CAR_T_add: 0.0,
      // programmes du scénario « Réformes » (inactifs ici)
      xI_add: 0.0, xS_add: 0.0, capA_add: 0.0, g_a_add: z(), lf_out: 0.0, nuc_GW: 0.0, dc_TWh: 0.0,
      q_oil: an > 2024 ? Math.pow(1 - 0.06, an - 2024) : 1.0, q_mine: 1.0,   // ressources : volumes / 2024
      ide_endo: 0.0, logist: 0.0, libye_add: 0.0, libye_int: 0.0, libye_k: -1.0, inv_priv: 0.0, transfo: 0.0, etap_q: 1.0, etap_gaz: 0.0,   // scénario « Réformes »
      // idées de Keen : financement direct BCT (lois de finances), crédit à la conso, politique budgétaire
      fin_bct: ({ 2024: 7.0, 2025: 7.0, 2026: 11.0 })[Math.floor(an)] !== undefined ? ({ 2024: 7.0, 2025: 7.0, 2026: 11.0 })[Math.floor(an)] : 9.8,
      qf: an >= ET.qf_debut ? (ET.qf_ref[Math.floor(an)] !== undefined ? ET.qf_ref[Math.floor(an)] : ET.qf_ref[ET.qf_fin]) : 0.0,
      fx_mult: ET.fx_mult_ref[Math.floor(an)] !== undefined ? ET.fx_mult_ref[Math.floor(an)] : 1.0,
      ...(ET.e_obs_ref && ET.e_obs_ref[Math.floor(an)] !== undefined ? { e_obs: ET.e_obs_ref[Math.floor(an)] } : {}),
      fin_bct_add: 0.0, cc_relax: 0.0, G_mult: 1.0, ig_add: 0.0, fc_mult: 1.0, g_NG_add: 0.0, gc_on: 0.0, gc_bct: 0.0,
      // fiscalité (programme d'ensemble et curseurs) : taux légaux de 2026, pas de taux réduit de cotisations
      tva_n: 0.19, ir_max: 0.36, is_max: 0.37, dcnss: 0.0, cnss_new: 1.0, part_new: 0.0,
      // audit de décembre 2026 : décote du gaz importé (GNL à Bizerte), prime de prix agricole, part locale
      gas_disc: 0.0, pxA_add: 0.0, lam_add: 0.0, app_change: 0.0,
    });
    // 2025-2026 : années observées (voir CALAGE_2526 dans modele.py)
    const exo_base = (an) => Object.assign(exo_base0(an), (ET.calage_2526 || {})[String(Math.floor(an + 1e-9))] || {});
    const exo_reference = (an) => choc_scandales(exo_base(an), an, "central");
    // scénario « Réformes » : programmes des entreprises publiques et d'investissement (table REFORMES du modèle)
    const REF = ET.reformes || {}, VREF = { centrale: [1.0, 0], prudente: [0.5, 2], succes: [1.5, 0] };
    const FISC = ET.fiscalite_programme || null, NON_ECH = ET.non_echelonnes || ["effectifs"];
    const PEREQ = ET.pereq_programme || 0, FREG = ET.fonds_reg_programme || 0, BQ = ET.banques_programme || null;
    const RIG = ET.rendement_ig || null;
    const reformes = (d, an, variante, sans) => {
      d = { ...d };
      const [f0, retard] = VREF[variante];
      const y0 = Math.floor(an + 1e-9);
      if (FISC && y0 >= 2027 && !(sans && sans.includes("fiscalite"))) {   // fiscalité du programme, dès 2027
        d.tva_n = FISC.tva_n; d.ir_max = FISC.ir_max; d.is_max = FISC.is_max;
        d.cnss_new = FISC.cnss_new; d.part_new = Math.min(FISC.max_new, FISC.pente_new * (y0 - 2026));
      }
      if (PEREQ && y0 >= 2027 && !(sans && sans.includes("pereq"))) d.pereq = PEREQ * (y0 === 2027 ? 0.5 : 1.0);   // fonds de péréquation
      if (FREG && y0 >= 2027 && !(sans && sans.includes("fonds_reg"))) d.fonds_reg = FREG;   // capital public aux fonds régionaux
      if (BQ && y0 >= 2027) {                     // banques : dividendes, recapitalisation, financement par la BCT
        const no = (b) => !(sans && sans.includes(b));
        if (no("banques_div")) d.div_b_cap = BQ.div_cap;
        if (no("banques_recap")) { d.recap_cible = BQ.recap_cible; d.recap_vitesse = BQ.recap_vitesse; }
        if (no("banques_bct")) d.fin_bct = d.fin_bct * (y0 === 2027 ? BQ.fin_bct_2027 : 0.0);
      }
      if (y0 >= 2027 && !(sans && sans.includes("energie"))) d.qf = (d.qf || 0) * Math.max(0, 1 - 0.5 * (y0 - 2026));   // STEG restructurée
      const y = y0 - retard;
      if (y < 2027) return d;
      const k = Math.min(y - 2027, 9);
      const g_a = [...d.g_a_add];
      for (const nom of Object.keys(REF)) {
        if (sans && sans.includes(nom)) continue;
        const prog = REF[nom], f = NON_ECH.includes(nom) ? 1.0 : f0;
        const v = (c) => (prog[c] ? f * prog[c][k] : 0.0);
        d.xI_add += v("xI_add"); d.xS_add += v("xS_add"); d.capA_add += v("capA_add");
        d.nuc_GW += v("nuc_GW"); d.dc_TWh += v("dc_TWh"); d.lf_out += v("lf_out");
        d.fdi_mult += v("fdi_add"); d.ren_GW += v("ren_GW_add"); d.des_add += v("des_add_add");
        d.conc += v("conc_add"); d.tour += v("tour_add"); d.tour_prog += v("tour_prog"); d.reg_loc += v("reg_loc"); d.tit_add = Math.min(0.85, (d.tit_add || 0) + v("tit")); if (prog.transfo) { const no = (b) => !(sans && sans.includes(b)); d.transfo += (0.3 * no("infrastructures") + 0.15 * no("nucleaire") + 0.15 * no("energie") + 0.4 * no("capital_humain")) * v("transfo"); } d.pole_no_I += v("pole_no_I"); d.pole_no_A += v("pole_no_A"); d.reg_deconc += v("reg_deconc"); if (!(sans && sans.includes("infrastructures"))) d.tour_prog += v("tour_infra"); d.ig_add += v("ig_add"); d.sb_extra += v("sb_extra_add");
        g_a[1] += v("g_aIS"); g_a[4] += v("g_aIS"); g_a[2] += v("g_aE"); g_a[0] += v("g_aA"); g_a[4] += v("g_aS");
        d.q_mine += v("q_mine_add"); d.logist += v("logist"); d.libye_add += v("libye_add"); if (prog.libye_int) { d.libye_int += v("libye_int"); d.libye_k = k; }
        d.etap_q += v("etap_q_add"); d.etap_gaz += v("etap_gaz");
        d.g_NG_add += v("g_NG_add"); d.risk_add += v("risk_add"); d.form += v("form_add");
        d.gas_disc += v("gas_disc"); d.pxA_add += v("pxA_add"); d.lam_add += v("lam_add");
        d.app_change += v("app_change");
        if (prog.ide_endo) d.ide_endo = 1.0;
      }
      if (RIG && !(sans && sans.includes("rendement"))) {
        // rendement de l'investissement public : le capital public ajouté élève la productivité (A, I, C, S)
        let kx = 0.0, dk = 0.0;
        for (let j = 0; j <= k; j++) {
          let igj = 0.0;
          for (const nom of Object.keys(REF)) {
            if (!(sans && sans.includes(nom)) && REF[nom].ig_add) igj += (NON_ECH.includes(nom) ? 1.0 : f0) * REF[nom].ig_add[j];
          }
          dk = igj - RIG.delta * kx;
          kx += dk;
        }
        const gk = f0 * RIG.elast * dk / RIG.kpub;
        g_a[0] += gk; g_a[1] += gk; g_a[3] += gk; g_a[4] += gk;
      }
      d.g_a_add = g_a;
      return d;
    };
    const choc_climat = (d, an) => {
      d = { ...d };
      if (an < 2027) return d;   // 2025-2026 : années observées (calage)
      d.rain = Math.pow(1 - 0.008, an - 2024);
      if (an < 2029) d.rain *= 0.80;
      d.gas_idx = an < 2029 ? 1.7 : 1.4; d.carb_idx = d.gas_idx;
      if (an < 2037) d.food_prem = 0.025;
      return d;
    };
    const adaptation = (d, an) => {
      d = { ...d };
      if (an >= 2027) {
        d.ren_GW = 0.70; d.des_add = 60.0; d.irr_eff = Math.min(0.35, 0.02 * (an - 2027)); d.irr_inv = 0.004;
        d.conc = an < 2037 ? 0.012 : 0.0; d.g_adm = 0.07;
      }
      return d;
    };
    const boom_credit = (d, an) => {
      d = { ...d };
      if (an >= 2027 && an < 2033) {
        d.credit_relax = -0.020; d.psi0 = 0.010 + 0.005 * (an - 2027); d.kslope_mult = 1.8; d.kshift = 0.50;
        d.mort_boost = 0.40; d.rationing_off = true; d.cc_relax = 0.30;
      }
      return d;
    };
    const politique = (d, an, genre) => {
      d = { ...d };
      if (an < 2027) return d;
      if (genre === "austerite") {
        d.G_mult = Math.max(0.85, 1 - 0.03 * (Math.floor(an + 1e-9) - 2026)); d.ig_add = -0.01; d.g_NG_add = -0.01;
        d.fc_mult = 2.0; d.fin_bct = 0.0;
      } else if (genre === "contracyclique") {
        d.gc_on = 1.0; d.gc_bct = 1.0; d.fc_mult = 0.0;
      } else if (genre === "sans_bct") d.fin_bct = 0.0;
      return d;
    };
    const tdech = (d, an) => {
      d = { ...d };
      if (an >= 2027 && an < 2037) d.xprem = [0.04, 0.012, 0.0, 0.0, 0.010, 0.0, 0.012];
      if (an >= 2027) { d.gas_idx = 0.75; d.carb_idx = 0.75; }
      return d;
    };
    const choc_monetaire = (d, an, severe) => {
      d = { ...d }; const t = an - 2027.0;
      if (t < 0) return d;
      d.r_w = 0.040 + (t < 1.5 ? 0.035 : Math.max(0.005, 0.035 - 0.0125 * (t - 1.5)));
      const [pic, duree] = severe ? [0.15, 1.5] : [0.08, 1.0];
      d.risk_add = t < duree ? pic : Math.max(0.0, pic * (1 - (t - duree) / 2.0));
      const [f0, pente] = severe ? [0.2, 0.4] : [0.4, 0.3];
      d.fdi_mult = t < 2.0 ? f0 : Math.min(1.0, f0 + pente * (t - 2.0));
      d.wd_add = t < 1.0 ? (severe ? 0.60 : 0.30) : 0.0;
      d.g_w = t < 1.25 ? 0.008 : t < 2.25 ? 0.018 : d.g_w;
      return d;
    };
    const choc_energie = (d, an) => {
      d = { ...d }; const t = an - 2027.0;
      if (t < 0) return d;
      d.gas_idx = t < 1.0 ? 1.7 : 1.4; d.carb_idx = d.gas_idx;
      d.oil_g = t < 1.0 ? 0.50 : t < 3.0 ? -0.10 : 0.0;
      return d;
    };
    const programme_fmi = (d, an) => {
      d = { ...d };
      if (an >= 2027.0 && an < 2030.0) d.conc = 0.015;
      if (an >= 2027.0) d.g_adm = 0.07;
      return d;
    };
    const TRIM = ["monetaire", "monetaire_fmi", "monetaire_severe", "energie", "double", "double_fmi", "double_austerite", "double_contracyclique", "therapie_choc", "therapie_choc_credit", "triple", "triple_fmi", "triple_austerite", "triple_contracyclique", "triple_sobre", "triple_offshore"];
    // thérapie de choc à l'argentine (identique à modele.py)
    const therapie_choc = (d, an, credit) => {
      d = { ...d }; const y = Math.floor(an + 1e-9);
      if (an >= 2027 - 1e-9) {
        d.G_mult = Math.max(0.85, 1 - 0.03 * (y - 2026)); d.ig_add = (d.ig_add || 0) - 0.01;
        d.g_NG_add = (d.g_NG_add || 0) - 0.01; d.fc_mult = 2.0; d.fin_bct = 0.0; d.g_adm = y === 2027 ? 0.15 : 0.07;
      }
      if (Math.abs(an - 2027) < 1e-6) d.deval = 0.5;
      if (credit && an >= 2028 - 1e-9 && an < 2030 - 1e-9) {
        d.credit_relax = (d.credit_relax || 0) - 0.02; d.cc_relax = (d.cc_relax || 0) + 0.5; d.mort_boost = 0.3; d.rationing_off = true;
      }
      if (credit && an >= 2030 - 1e-9 && an < 2032 - 1e-9) d.i_cb_add = (d.i_cb_add || 0) + 0.08;
      return d;
    };
    const VAR = { sans_scandales: "aucun", scandales_severe: "severe" };
    // variante « loi stricte » (modele_2031.py) : régimes de substitution au crédit par chèque
    const LOI = ET.loi_cheque || null;
    const regime = (d, an, r) => {
      d = { ...d }; const y = Math.floor(an + 1e-9);
      for (const [cle, marches] of Object.entries(LOI.regimes[r])) {
        let v = 0; for (const [debut, val] of marches) if (y >= debut) v = val;
        d[cle] = v;
      }
      return d;
    };
    function scenario(nom) {
      if (LOI) {
        const def = LOI.scenarios[nom];
        const base = def ? def[0] : nom, r = def ? def[1] : "observee";
        const f0 = scenarioBrut(base);
        const f = (an) => regime(f0(an), an, r);
        f.trimestriel = f0.trimestriel;
        return f;
      }
      return scenarioBrut(nom);
    }
    const OFFSHORE = { prudente: { oil: 35.0, gaz: 0.25, ide: 0.5, debut: 2029, plateau: 2033 },
      centrale: { oil: 45.0, gaz: 0.45, ide: 1.0, debut: 2029, plateau: 2032 },
      haute: { oil: 80.0, gaz: 0.80, ide: 2.0, debut: 2029, plateau: 2034 } };
    const offshore = (d, an, variante) => {   // hydrocarbures en mer (voir modele.offshore)
      d = { ...d };
      const o = OFFSHORE[variante];
      const r = Math.min(1, Math.max(0, (an - o.debut) / (o.plateau - o.debut)));
      const base = 29.863 * d.q_oil;
      const cible = base + r * Math.max(0, o.oil - base);
      d.etap_q = Math.max(d.etap_q, cible / Math.max(base, 1e-9));
      d.etap_gaz = Math.max(d.etap_gaz, r * o.gaz);
      if (an >= 2027 && an < o.plateau) d.fdi_mult = d.fdi_mult + o.ide;
      return d;
    };
    const sobre = (d, an) => {   // réformes sans nucléaire ni pôle libyen, transformation à moitié, +0,5 GW/an
      const r = reformes(d, an, "centrale", ["nucleaire", "libye"]);
      r.transfo = r.transfo * 0.5;
      if (an >= 2027) r.ren_GW = r.ren_GW + 0.5;
      return r;
    };
    function scenarioBrut(nom) {
      const f = (an) => {
        if (VAR[nom]) return choc_scandales(exo_reference(an), an, VAR[nom]);
        if (nom === "therapie_choc" || nom === "therapie_choc_credit") return therapie_choc(exo_reference(Math.floor(an + 1e-9)), an, nom === "therapie_choc_credit");
        if (TRIM.includes(nom)) {
          let d = exo_reference(Math.floor(an + 1e-9));
          if (nom.startsWith("triple")) {   // catastrophe : climat, pétrole et gaz, resserrement monétaire sévère
            if (nom === "triple_sobre") d = sobre(d, an);
            d = choc_monetaire(choc_energie(choc_climat(d, Math.floor(an + 1e-9)), an), an, true);
            if (nom === "triple_offshore") return offshore(d, an, "centrale");
            if (nom === "triple_fmi") return programme_fmi(d, an);
            if (nom === "triple_austerite" || nom === "triple_contracyclique") return politique(d, an, nom.split("_")[1]);
            return d;
          }
          if (nom !== "energie") d = choc_monetaire(d, an, nom === "monetaire_severe");
          if (["energie", "double", "double_fmi"].includes(nom)) d = choc_energie(d, an);
          if (["double_austerite", "double_contracyclique"].includes(nom)) return politique(choc_energie(d, an), an, nom.split("_")[1]);
          return ["monetaire_fmi", "double_fmi"].includes(nom) ? programme_fmi(d, an) : d;
        }
        const d = exo_reference(an);
        if (nom === "reference") return d;
        if (nom === "choc") return choc_climat(d, an);
        if (nom === "choc_fmi") return programme_fmi(choc_climat(d, an), an);
        if (nom === "adaptation") return adaptation(choc_climat(d, an), an);
        if (nom === "minsky") return boom_credit(d, an);
        if (nom === "tdech") return tdech(d, an);
        if (nom === "austerite" || nom === "contracyclique") return politique(d, an, nom);
        if (nom === "sans_financement_bct") return politique(d, an, "sans_bct");
        if (nom === "reformes") return reformes(d, an, "centrale");
        if (nom === "croissance_sobre") return sobre(d, an);
        if (nom === "norvege" || nom === "norvege_haute") {   // fonds souverain à la norvégienne dès 2029
          const v = nom === "norvege" ? "centrale" : "haute";
          const r = offshore(d, an, v);
          if (an >= OFFSHORE[v].debut) { r.fsw = 1.0; r.fsw_r = 0.03; }
          return r;
        }
        if (nom === "sobre_offshore") return offshore(sobre(d, an), an, "centrale");
        if (nom.startsWith("offshore")) return offshore(d, an, nom.includes("_") ? nom.split("_").slice(1).join("_") : "centrale");
        if (nom.startsWith("reformes_")) return reformes(d, an, nom.split("_").slice(1).join("_"));
        throw new Error("scénario inconnu : " + nom);
      };
      f.trimestriel = TRIM.includes(nom);
      return f;
    }
    return { scenario, exo_reference, choc_scandales };
  }

  // ---------------------------------------------------------------- le modèle
  class Modele {
    filieres(x, e, prem, w) {
      const P = this.P, s = this.s, lag = this.lag, dt = P.dt, R = P.fe_ref;
      if (!R || s.fe_K === undefined) return { prime: 0, s: P.pen_cal || 0, d: P.fe_d0 || 0, marge: P.fe_m0 || 0, K_new: 1, padm_new: 1, padmC_new: 1 };
      const K = s.fe_K, xg = (k, d) => (x[k] !== undefined ? x[k] : d);
      const c = P.fe_lw * w[A] / R.wA + P.fe_lf * e * s.pw[A] * (1 + prem) / (R.e * R.pwA * (1 + R.prem)) + P.fe_ld * s.p[A] / R.pA;
      const marge = s.fe_padm * (1 + P.fe_m0) / c - 1;
      const r_lib = (s.p[A] / R.pA) * (1 + (lag.fe_prime || 0)) / s.fe_padmC;
      const d_cible = clip(P.fe_d0 + P.fe_phid * (r_lib - 1) * xg("fe_contrebande", 1), 0, 0.8);
      const d0 = s.fe_d !== undefined ? s.fe_d : P.fe_d0;
      const d = d0 + dt * (d_cible - d0);
      const sig = P.fe_sig0 * K * (1 - d) / (1 - P.fe_d0);
      const f0 = 1 - P.pen_cal / (1 - P.fe_sig0);
      // enveloppe budgétaire fixe (voir modele.py)
      const a_c = P.fe_couv !== undefined ? P.fe_couv : 0.6;
      const n_l = P.fe_lag !== undefined ? P.fe_lag : 4;
      const env = x.fe_enveloppe;
      const cur = env === undefined || env === null ? null : [env, e * s.pw[A] / (R.e * R.pwA), s.fe_padmC, s.Pop];
      const h_q = (s.fe_qq || []).concat([cur]);
      const ref = s.fe_qref || [P.fe_env_ref !== undefined ? P.fe_env_ref : 3.601, 1, 1, P.Pop0];
      let ic = 1;
      if (h_q.length > n_l && h_q[h_q.length - 1 - n_l] !== null) {
        const v = h_q[h_q.length - 1 - n_l];
        const q = v[0] / Math.max(v[1] - a_c * v[2] * ref[1] / ref[2], 0.05 * ref[1]) / v[3];
        ic = q / (ref[0] / (ref[1] * (1 - a_c)) / ref[3]);
      }
      const f = clip((f0 + P.fe_af * (lag.cover - R.cov)) * xg("fe_import", 1) * ic, 0, 1);
      const s_fe = clip((1 - sig) * (1 - f), 0, 0.9);
      const prime = P.fe_eta * (s_fe - P.pen_cal);
      lag.fe_prime = prime;
      const ecart = marge - P.fe_m0;
      const bas = Math.min(ecart + P.fe_tol, 0), haut = Math.max(ecart - P.fe_tol, 0);
      const K_new = Math.max(K + dt * (P.fe_kdn * bas * K + P.fe_kup * haut * (1 - K) - P.fe_d_tend * K), 0.3);
      const g_pol = xg("fe_pol", 0) * P.fe_kpol * Math.max(0, P.fe_m0 - marge);
      const padm_new = s.fe_padm * (1 + dt * (xg("g_padm", 0) + g_pol));
      const padmC_new = s.fe_padmC * (1 + dt * xg("dist_g_enc", P.dist ? P.dist.g_enc : 0.02));
      return { prime, s: s_fe, d, marge, K_new, padm_new, padmC_new, g_pol, q: cur, ic };
    }
    accesLogement(iM, wbar, p_land) {
      const R = this.P.loy_ref;
      if (!R) return { prix_revenu: 1, mensualite_salaire: 1 };
      const ann = (i) => i / (1 - Math.pow(1 + i, -15));
      const pr = (p_land / R.pl) / Math.max(wbar / R.wbar, 1e-9);
      return { prix_revenu: pr, mensualite_salaire: pr * ann(iM) / ann(R.iM) };
    }
    carburant(x, e, prem) {
      const P = this.P, s = this.s, R = P.fe_ref;
      if (!R) return P.cf0 || 0;
      const r = (s.p_adm / R.padm) / ((e * (1 + prem)) / (R.e * (1 + R.prem)));
      return clip(P.cf0 * Math.pow(r, P.cf_eps) * (x.ctr_carburant !== undefined ? x.ctr_carburant : 1), 0, 0.6);
    }
    constructor(ET, exo, Pmod) {
      this.ET = ET;
      this.P = cp(ET.P);
      if (Pmod) Object.assign(this.P, Pmod);
      this.s = cp(ET.s);
      if (this.s.CS === undefined) this.s.CS = 0;
      this.lag = cp(ET.lag);
      this.tranches = ET.tranches.map((t) => ({ ...t, ech: Object.fromEntries(Object.entries(t.ech).map(([k, v]) => [Number(k), v])) }));
      this.exo = exo;
      this.hist = [];
      this.verif = [];
    }
    pK_of(key, p, p_imp, cmpf) {
      const P = this.P, keq = P.k_eq[key], mueq = P.mu_eq[key] * cmpf;
      const p_eq = (1 - mueq) * p[I] + mueq * p_imp[I];
      const p_st = (1 - P.mu_st) * p[C] + P.mu_st * p_imp[C];
      return keq * p_eq + (1 - keq) * p_st;
    }
    leontief(fd, cap, capE) {
      const Ad = this.P.Ad, theta = this.P.theta_E;
      const IA = Ad.map((r, i) => r.map((v, j) => (i === j ? 1 : 0) - v));
      let Y = vmap(Math.min, solve(IA, fd), cap), sE = 1.0;
      for (let it = 0; it < 200; it++) {
        const capeff = vmap((c, t) => c * (1 - t * (1 - sE)), cap, theta);
        const D = vmap((a, b) => a + b, matvec(Ad, Y), fd);
        const Ynew = vmap(Math.min, D, capeff);
        const DE = D[E];
        Ynew[E] = Math.min(DE, capE);
        const sE_new = DE > 0 ? Ynew[E] / DE : 1.0;
        let dmax = 0;
        for (let i = 0; i < NB; i++) dmax = Math.max(dmax, Math.abs(Ynew[i] - Y[i]));
        if (dmax < 1e-10 && Math.abs(sE_new - sE) < 1e-10) { Y = Ynew; sE = sE_new; break; }
        Y = vmap((a, b) => 0.5 * a + 0.5 * b, Y, Ynew);
        sE = 0.5 * sE + 0.5 * sE_new;
      }
      const D = vmap((a, b) => a + b, matvec(Ad, Y), fd);
      return [Y, D, sE];
    }
    simuler() {
      const n = Math.round((this.P.an1 - this.P.an0) / this.P.dt);
      for (let k = 0; k < n; k++) this.hist.push(this.flux());
      return this.hist;
    }
    flux() {
      const P = this.P, s = this.s, lag = this.lag, D = this.ET.donnees;
      const dt = P.dt, an = s.t;
      let x = this.exo(this.exo.trimestriel ? an + 1e-9 : Math.floor(an + 1e-9));
      if (s.cr_tr !== undefined) x = this.regles({ ...x }, an);
      // stabilisation après un défaut : programme avec le FMI et les bailleurs, resserrement monétaire
      { const t_def = s.def_t !== undefined ? s.def_t : -1;
        if (t_def >= P.stab_lag && t_def < P.stab_lag + P.stab_dur) {
          x = { ...x, conc: (x.conc || 0) + P.stab_conc, i_cb_add: (x.i_cb_add || 0) + P.stab_i, fin_bct: 0, fin_bct_add: 0 };
        } }
      const Ad = P.Ad, cal = true;
      const xget = (k, d) => (x[k] !== undefined ? x[k] : d);
      // fiscalité : taux effectifs à partir des taux légaux (identiques aux taux calibrés avec les taux de 2026)
      const tv = P.tau_v * (1 + P.fisc_ptva * (xget("tva_n", P.fisc_tva) / P.fisc_tva - 1));
      const tw = P.tau_w * (1 + P.fisc_pir * (xget("ir_max", P.fisc_ir) / P.fisc_ir - 1));
      const tcorp = P.tau_c * (1 + P.fisc_pis * (xget("is_max", P.fisc_is) / P.fisc_is - 1));
      const tsc0 = P.tau_sc + xget("dcnss", 0.0);
      const pnew = xget("part_new", 0.0);
      const tsc = tsc0 * (1 - pnew) + Math.min(xget("cnss_new", 1.0), tsc0) * pnew;

      // 1. Environnement mondial
      const oil = xget("oil_g", 0);
      const pw = s.pw.map((v, j) => v * (1 + dt * (x.pi_w + [x.food_prem, 0, oil, 0, 0, oil, 0][j])));
      const pwx = s.pwx.map((v, j) => v * (1 + dt * (x.pi_w + x.xprem[j] + [0, 0, oil, 0, 0, oil, 0][j])));
      const pw_m = s.pw_m * (1 + dt * x.pi_w);
      const Yw = s.Yw * (1 + dt * x.g_w);
      const wEU = s.wEU * (1 + dt * (x.pi_w + 0.01));
      const t_rel = an + dt - P.an0;
      // niveau cumulé des prix mondiaux (corrigé en décembre 2026 : (1 + pi_w) ** t_rel appliquait l'inflation mondiale
      // de l'année en cours à toute la période écoulée, ce qui gonflait la facture de gaz dès que pi_w variait : 2021-2024)
      const lpw = (s.lpw || 0) + dt * Math.log1p(x.pi_w);
      s.lpw = lpw;
      const pw_gas = x.gas_idx * (1 - xget("gas_disc", 0.0)) * Math.exp(lpw);   // gas_disc : GNL à Bizerte
      // produits raffinés ; surestaries des pétroliers quand la subvention de l'énergie dépasse son plafond (section 94)
      const sur_E = (P.sur_E_max || 0) * Math.min(1, (lag.sub_gap || 0) / (P.sur_gap || 0.3));
      const pw_carb = (x.carb_idx !== undefined ? x.carb_idx : x.gas_idx) * Math.exp(lpw) * (1 + sur_E);
      let s_imp = Math.min(0.95, P.s_imp0 * Math.pow(1 + P.g_sdg, t_rel));
      const s_imp_c = s_imp;   // produits raffinés (la STIR décline aussi)
      if ((x.etap_gaz || 0) > 0) s_imp *= 1 - x.etap_gaz;   // relance de l'ETAP : plus de gaz national

      // 2. Productivité, salaires
      const a = s.a.map((v, j) => v * (1 + dt * (P.g_a[j] + (x.g_a_add ? x.g_a_add[j] : 0))));
      // pression urbaine (module régional, période précédente) : congestion des transports et de la logistique
      const cong = (lag.cong || 0) - P.cong_cap * (x.logist || 0), dcong = cong - (s.cong_app || 0);   // réseau de transport : capacité
      if (dcong !== 0) for (const jj of [I, C, S]) a[jj] *= 1 - P.cong_ka * dcong;
      const XFE = P.ide_kx * (s.KFE || 0);                // exportations des usines étrangères nouvelles
      if (XFE !== 0) a[I] *= 1 + dt * P.ide_spill * XFE / Math.max(lag.Y[I], 1e-9);
      const aI = s.aI.map((v) => v * (1 + dt * P.g_aI));
      const lam = Math.min(lag.lam, 0.97);
      const Phi = P.phi1 * (1 / (1 - lam) ** 2 - 1 / (1 - P.lam0) ** 2);
      const dlam = (lag.lam_prev !== null && lag.lam_prev !== undefined && dt > 0) ? (lag.lam - lag.lam_prev) / dt : 0;
      const g_w_nom = P.g_a.map((g) => clip(P.theta_a * g + Phi + P.phi_dlam * dlam + P.gamma * lag.infl + (1 - P.gamma) * P.pi_T, -0.10, 0.40));
      const w = s.w.map((v, j) => v * (1 + dt * g_w_nom[j]));
      const wG = s.wG * (1 + dt * (P.gammaG * lag.infl + (1 - P.gammaG) * P.pi_T));

      // 3. Change, prime, taux
      const cover = lag.cover;
      let e_hat = P.ke1 * Math.max(0, -lag.dRes) / Math.max(lag.M_ann, 1e-6)
        - (P.ke_app !== undefined ? P.ke_app : 0.10) * Math.max(0, cover - P.cov_hi) / P.cov_hi
        + P.ke2 * (lag.infl - x.pi_w)
        + P.ke3 * Math.max(0, 1 - cover / P.cover_floor)
        + (x.glissement || 0)
        + (P.ke4 || 0) * Math.max(0, -lag.TB / Math.max(lag.GDP, 1e-9) - (P.tb_ref !== undefined ? P.tb_ref : 0.10));
      // politique de change du programme : appréciation permise au-delà de 4 mois de réserves
      e_hat -= xget("app_change", 0.0) * Math.max(0, cover - 4.0) / 4.0;
      e_hat = clip(e_hat, -0.10, 0.60);
      const e = x.e_obs !== undefined ? x.e_obs : s.e * (1 + dt * e_hat) * (1 + xget("deval", 0));   // dévaluation ponctuelle (scénario)   // change imposé (test sur le passé)
      const prem_T = P.pr0 + P.pr1 * Math.max(0, 1 - cover / 4.0) + P.pr2 * lag.gap_inf;
      const prem = clip(s.prem + dt * P.beta_pr * (prem_T - s.prem), 0.0, 1.5);
      // taux directeur exogène : décisions de la BCT, plus l'écart éventuel du scénario
      let i_base;
      if ((P.taylor_on || 0) > 0 && an >= P.taylor_debut - 1e-9) {   // règle de Taylor lissée après la dernière décision
        const i_T = Math.max(P.i_plancher, P.r_star + P.pi_cible + P.phi_pi * (lag.infl - P.pi_cible));
        i_base = s.i_base + dt * P.beta_i * (i_T - s.i_base);
      } else {
        i_base = P.taux_directeur_bct[0][1];
        for (const [debut, taux] of P.taux_directeur_bct) if (an >= debut - 1e-9) i_base = taux;
      }
      const i_cb = Math.max(0, i_base + xget("i_cb_add", 0));
      let spreadL = P.sL0 + P.sL1 * (lag.dsr_agg - (P.dsr_agg0 !== undefined ? P.dsr_agg0 : lag.dsr_agg)) * 10 + x.credit_relax - P.tit_s * xget("tit_add", 0);
      spreadL = Math.max(0.005, spreadL);
      const iL = s.iL + dt / P.mat_L * (i_cb + spreadL - s.iL);
      const iD = Math.max(0, s.iD + dt / P.mat_D * (Math.max(0, i_cb - P.mD) - s.iD));
      const iB = s.iB + dt / P.mat_B * (i_cb + P.sB0 + P.sB1 * Math.max(0, lag.debt - P.dB0)
        + P.s_ep * Math.max(0, (s.ep_ratio !== undefined ? s.ep_ratio : 0) - (P.ep0 !== undefined ? P.ep0 : 1)) - s.iB);   // risque des entreprises publiques
      const risk_brut = P.rk0 + xget("risk_add", 0) + P.rk1 * Math.max(0, lag.extd - P.xd0) ** 2 + P.rk2 * Math.max(0, 1 - cover / 3.0);
      // mémoire du risque : l'excès de prime d'une crise ne s'efface que lentement
      const risk = Math.max(risk_brut, P.rk0 + (s.risk_m || 0));
      // attractivité des IDE (scénario « Réformes »)
      let attract = 1.0;
      if ((x.ide_endo || 0) > 0 && s.ide_ref) {
        const r0 = s.ide_ref;
        attract = Math.pow(s.rerI / r0[0], P.ide_eps) * Math.exp(-P.ide_kpr * (prem - r0[1]) - P.ide_krk * (risk - r0[2]))
          * (1 + P.ide_phiL * (x.logist || 0));
      }
      const LIB = libyeModele(P, x, an);                  // reconstruction libyenne
      const fdi_eff = xget("fdi_mult", 1.0) + (attract - 1.0) + LIB.fdi;
      let avail = 1.0 / (1.0 + Math.exp(Math.min(50.0, P.av1 * (risk - P.av0))));
      // défaut souverain sur la dette extérieure : marchés fermés et réserves critiques, def_q trimestres de suite
      const DEF_CATS = ["marche", "bil", "afrex"];
      let def_t = s.def_t !== undefined ? s.def_t : -1;
      if (def_t < 0 && s.leg_rs) {
        s.def_n = (avail < P.def_av && cover < P.def_cov) ? s.def_n + 1 : 0;
        if (s.def_n >= P.def_q) {
          def_t = 0; s.def_t = 0;
          let dec = 0;
          this.tranches.forEach((t, k) => { if (DEF_CATS.includes(t.cat)) { dec += P.def_h * s.FXL[k]; s.FXL[k] *= 1 - P.def_h; s.leg_rs[k] = 1; } });
          dec += P.def_h * s.FXG; s.FXG *= 1 - P.def_h;
          s.def_dec = e * dec;
        }
      }
      const en_defaut = def_t >= 0;
      const susp = en_defaut && def_t < P.def_susp;           // arriérés : service suspendu, intérêts capitalisés
      if (en_defaut) avail *= Math.min(1, Math.max(0, (def_t - P.def_excl) / P.def_reent));
      const iFXG = s.iFXG + dt / P.mat_FX * (x.r_w + P.k_risk_new * risk - s.iFXG);
      const an_c = Math.floor(an + 1e-9);
      const leg_rs = s.leg_rs || this.tranches.map(() => 0);
      const P_leg = this.tranches.map((t, k) => (leg_rs[k] > 0 ? (susp ? 0 : s.FXL[k] / P.def_mat) : Math.min(t.ech[an_c] || 0, s.FXL[k] / Math.max(dt, 0.25))));
      const taux_leg = this.tranches.map((t) => t.taux + t.var * (x.r_w - 0.040));
      const k_susp = leg_rs.map((v) => v * (susp ? 1 : 0));
      const AMORT_L = e * sum(P_leg);
      const INT_L = e * taux_leg.reduce((a, r, k) => a + r * (1 - k_susp[k]) * s.FXL[k], 0);
      const kG = susp ? 0 : 1;                                 // nouveaux emprunts de marché : même suspension
      const INT_FXG = kG * iFXG * e * s.FXG;
      const iFXF = s.iFXF + dt / P.mat_FX * (x.r_w + risk + 0.01 - s.iFXF);
      const iM = iL + 0.005;

      // 4. Prix
      let p = [...s.p];
      const p_adm = s.p_adm * (1 + dt * (x.g_adm + P.k_tarif * (lag.sub_gap || 0)));
      let pu = [...p]; pu[E] = p_adm;
      // énergie importée par unité d'énergie : gaz (part des centrales au gaz) et produits raffinés (demande d'énergie)
      const wc = P.w_carb || 0;
      const gas_unit = P.g_int * e * ((1 - wc) * lag.gas_share * s_imp * pw_gas + wc * P.gas_share0 * s_imp_c * pw_carb);
      const ppf = (lag.part_par_F || 0) * prem;   // prime payée sur la part des intrants achetée au marché parallèle
      const uc = vmap((ad, mi, wj, aj) => ad + mi * e * pw_m * (1 + P.tau_m) * (1 + ppf) + (1 + tsc) * wj / aj, matTvec(Ad, pu), P.m_int, w, a);
      uc[E] += gas_unit;
      const mu = P.mu0.map((m0, j) => m0 + P.mu1 * (lag.u_util[j] - P.u0[j]));
      mu[A] = P.mu0[A] + P.mu1A * (lag.shortA - 1.0 / 0.85);
      mu[E] = P.mu0[E];
      for (let j = 0; j < NB; j++) mu[j] = Math.max(mu[j], 0);
      const p_cost = mu.map((m, j) => (1 + m) * uc[j]);
      const p_par = pw.map((v) => e * v * (1 + P.tau_m));
      const p_T = p_par.map((v, j) => P.psi_ip[j] * v + (1 - P.psi_ip[j]) * p_cost[j]);
      const fe = this.filieres(x, e, prem, w);           // filières encadrées
      const sur_A = (P.sur_A_k || 0) * Math.max(0, 1 - (fe.ic !== undefined ? fe.ic : 1));   // surestaries des céréales
      const pA_base = p_T[A];                             // prix agricole cible hors choc et hors prime de pénurie
      p_T[A] *= 1 + (x.alim_dom || 0) + fe.prime;       // chocs d'offre alimentaire
      p_T[A] = Math.min(p_T[A], P.pA_plaf * p_par[A]);  // plafond : parité d'importation × pA_plaf
      const pA_ref = Math.min(pA_base, P.pA_plaf * p_par[A]);
      p = p.map((v, j) => v + dt * P.beta_p * (p_T[j] - v));
      p[E] = p_T[E];          // prix de revient de l'énergie : coût effectif, sans retard (base de la subvention)
      p[O] = e * pwx[O]; p[M] = e * pwx[M];              // ressources : prix mondial
      pu = [...p]; pu[E] = p_adm;
      const cmpf = 1 - P.cmp * Math.max(0, 1 - cover / P.cover_floor);
      const TR = x.transfo || 0, integ = 1 - P.tr_m * TR, cmpfE = cmpf * integ;   // transformation structurelle
      const p_imp = pw.map((v) => e * v * (1 + P.tau_m));
      // prix de vente des produits importés : transmission partielle et progressive du coût d'importation
      let p_impC = p_imp.slice();
      const Ri = P.imp_ref;
      if (Ri && s.p_impC) {
        const lr = P.erpt_lr !== undefined ? P.erpt_lr : 1, kv = Math.min(dt * (P.erpt_v !== undefined ? P.erpt_v : 100), 1);
        p_impC = p_imp.map((v, j) => {
          const cible = Math.pow(v, lr) * Math.pow(Ri.p_imp[j] * pu[j] / Ri.pu[j], 1 - lr);
          return s.p_impC[j] + kv * (cible - s.p_impC[j]);
        });
      }
      const mu_c_T = P.mu_c0.map((m0, j) => clip(m0 * Math.pow(p_impC[j] / p[j], -P.eps_m) * (j === I ? integ : 1) * cmpf, 0, 0.95));
      const mu_c = s.mu_c.map((v, j) => v + dt * P.beta_mu * (mu_c_T[j] - v));
      mu_c[E] = 0; mu_c[C] = 0;
      const pc = mu_c.map((m, j) => ((1 - m) * pu[j] + m * p_impC[j]) * (1 + tv));
      let cpi_w = P.bs[0].map((b0, j) => b0 * lag.C[0] + P.bs[1][j] * lag.C[1]);
      const cw = sum(cpi_w); cpi_w = cpi_w.map((v) => v / cw);
      const cpi_b = dot(cpi_w, pc);
      const Rl = P.loy_ref;
      let m_r = 1, loyer = 1, loyer_ins = 1, loyer_T = 1, w_l = 0, cpi = cpi_b;
      if (Rl && s.loyer !== undefined) {
        m_r = (s.Mort / Math.max(lag.GDP, 1e-9)) / Rl.mg;
        loyer_T = (s.p_land / Rl.pl) * (1 + P.loy_kc * Math.max(0, 1 - m_r)) * (1 + P.cong_kl * cong);
        loyer = s.loyer + Math.min(dt * P.loy_b, 1) * (loyer_T - s.loyer);
        loyer_ins = s.loyer_ins + Math.min(dt * P.loy_bins, 1) * (loyer - s.loyer_ins);
        w_l = P.loy_w;
        cpi = cpi_b * (1 - w_l) + w_l * Rl.cpi * loyer_ins;
      }
      const cpi_loy = cpi - cpi_b * (1 - w_l);
      const p_land_0 = s.p_land;
      const histc = lag.cpi_hist;
      const infl_now = cpi / histc[1] - 1;   // glissement sur 4 trimestres (histc : t-5 à t-1)
      const pK = this.pK_of("firm", p, p_imp, cmpfE);

      // 5. Contraintes physiques
      const rain = x.rain;
      const rain_dam = s.rain_dam + dt / P.tau_dam * (rain - s.rain_dam);
      const Wconv = P.Wconv0 * rain_dam;
      const Wsup = Wconv + 0.9 * s.Dcap + s.Rcap;
      const WH = P.wh0 * s.Pop;
      const Wna = dot(P.Wna_coef, lag.Y);
      const w_irr = P.w_irr0 * (1 - x.irr_eff);
      const need = s.Lirr * P.y_irr * w_irr;
      const WA_base = Wsup - WH - Wna;
      const OD = clip(need - WA_base, 0, P.OD_max * Math.max(0, s.Aq / P.Aq0));
      const WA = Math.max(0, WA_base) + OD;
      const Yirr_cap = Math.min(s.Lirr * P.y_irr, WA / w_irr);
      const Yrain_cap = s.Lrain * P.y_rain * Math.pow(rain, P.eta_rain);
      const capA = Yirr_cap + Yrain_cap;
      const water_gap = Math.max(0, need - WA) / Math.max(need, 1e-9);
      const ren_TWh = 8.76 * s.Kr * P.lfr;
      const capE_TWh = 8.76 * s.Kg * P.lfg + ren_TWh + 8.76 * (x.nuc_GW || 0) * (P.lfn !== undefined ? P.lfn : 0.9);
      let capE = capE_TWh * P.uE;
      let cap = s.K.map((k, j) => k / P.v[j]);
      cap[A] = capA * (1 + (x.capA_add || 0)) / (1 + (P.vol_alim || 0) * (x.alim_dom || 0)) * (1 - (P.fe_theta || 0) * (1 - (s.fe_K !== undefined ? s.fe_K : 1)));
      // énergie importée rationnée quand les réserves manquent (Keen : l'énergie n'est pas substituable)
      const s_en = 1 - (1 - P.s_en_min) * clip((P.cov_en - lag.cover) / (P.cov_en - P.cov_min), 0, 1);
      cap = cap.map((c, j) => c * (1 - P.theta_carb[j] * (1 - s_en)));
      capE = capE * (1 - s_imp * lag.gas_share * (1 - s_en));
      const s_ar = P.ar_cut * clip(((s.AR_E || 0) / Math.max(lag.GDP, 1e-9) - P.ar_lo) / (P.ar_hi - P.ar_lo), 0, 1);   // impayés au fournisseur de gaz
      capE = capE * (1 - s_imp * lag.gas_share * s_ar);
      cap[E] = 1e9;

      // 6a. Transferts des émigrés
      const prop = 1 + P.zeta_ur * Math.max(0, lag.unemp - (P.u_ref !== undefined ? P.u_ref : lag.unemp)) + P.zeta_r * Math.max(0, 1 - rain);
      const Rem_fx = (P.r_rem !== undefined ? P.r_rem : D.transferts_bdp / P.Migr0) * s.Migr * wEU * prop + LIB.rem;
      const s_inf = clip(P.s_inf0 + P.s_inf1 * (prem - P.pr0), 0.05, 0.80);
      const Rem_inf = s_inf * Rem_fx, Rem_f = Rem_fx - Rem_inf;
      const remit1 = P.share_H1 * e * Rem_f;
      const remit2 = (1 - P.share_H1) * e * Rem_f + e * Rem_inf;

      // 6b. Ménages
      const YD = lag.YD;
      // revenu permanent (Friedman) : suit l'inflation et la croissance tendancielle ; l'écart est d'abord épargné
      const YDp = s.YDp ? s.YDp : YD.slice();
      const YDp_new = YDp.map((v, h) => v * (1 + dt * (lag.infl + P.cons_g)) + dt * P.cons_lp * (YD[h] - v));
      const W1 = s.Dep1 + s.Cash1 + s.B1 + s.p_land * s.Land_H - s.Mort - s.CC1;
      const W2 = s.Dep2 + s.Cash2 + e * s.FX2;
      const rDreal = iD - lag.infl;
      const pp = xget("perte_patrimoine", [0, 0]);
      const Ctar = [0, 1].map((h) => (P.alpha1[h] - P.alpha_r * (rDreal - P.rDreal0)) * YDp[h] + P.cons_mt[h] * (YD[h] - YDp[h]) + P.alpha2[h] * ([W1, W2][h] - pp[h]));
      Ctar[0] += P.alpha_eq * s.p_eq * s.N_H;   // effet richesse du portefeuille boursier
      const Cplan = [0, 1].map((h) => s.C[h] + dt * P.beta_c * (Ctar[h] - s.C[h]));
      const gH = clip(P.zeta_H * (lag.g_land - lag.infl), -0.5, 0.5);
      const Hs = [P.h1 * (1 + x.mort_boost) * (1 + gH) * YD[0], P.h2 * Math.max(0, YD[1] - lag.remit2) + P.h_rem * lag.remit2]
        .map((v) => v * (1 + P.tit_h * xget("tit_add", 0)));   // réforme foncière : logements titrés finançables
      const TC_T = D.credit_cheque_menages * lag.GDP / (P.GDP0 !== undefined ? P.GDP0 : lag.GDP) * (1 - x.reforme_cheque * P.tc_cut * (1 - P.tc_repl));
      const dTC_H = P.beta_tc * (TC_T - s.TC_H);
      // crédit formel de substitution au chèque post-daté (microfinance, banques)
      const CS_T = xget("cs_part", 0) * x.reforme_cheque * D.credit_cheque_menages * lag.GDP / (P.GDP0 !== undefined ? P.GDP0 : lag.GDP);
      const dCS = P.beta_cs * (CS_T - s.CS);
      // crédit bancaire à la consommation des salariés (H1)
      const u_ref0 = P.u_ref !== undefined ? P.u_ref : lag.unemp;
      const f_u = clip(Math.exp(-P.cc_u * (lag.unemp - u_ref0)), 0.5, 1.5);
      const rat_cc = x.rationing_off ? 1.0 : clip(Math.pow(lag.CAR / (P.CAR_T + xget("CAR_T_add", 0)), P.eta_c), 0.3, 1.0);
      const CC_T = P.kappa_cc * YD[0] * f_u * rat_cc * (1 + xget("cc_relax", 0));
      const dCC1 = P.beta_cc * (CC_T - s.CC1);
      const C_cred = [dCC1, dTC_H + dCS];

      // 6c. Investissement (Keen)
      const CAR = lag.CAR;
      const rat = x.rationing_off ? 1.0 : clip(Math.pow(CAR / (P.CAR_T + xget("CAR_T_add", 0)), P.eta_c), 0.3, 1.0);
      let INV = z();
      const kappa = z(), INVpub = z();
      const INVp_new = s.INVp ? [...s.INVp] : z();
      const th = P.theta_pub;
      const f_pub = clip(1 - 2 * Math.max(0, lag.debt - P.debt_T), 0.3, 1.0);
      const ISTAR = z();
      for (const j of MARCH) {
        const kb = P.kslope * x.kslope_mult / P.k2;
        let kj = P.kbar[j] * (1 + x.kshift) + kb * (Math.exp(Math.min(5.0, P.k2 * (lag.pi_s[j] - P.pi0[j]))) - 1);
        kj *= Math.pow(Math.max(lag.u_util[j] / P.u0[j], 0.1), P.zeta_u);
        kj = clip(kj, 0.2 * P.kbar[j], 3.5 * P.kbar[j]);
        kappa[j] = kj;
        const VAFp = (1 - th[j]) * Math.max(lag.VAF[j], 0);
        let Istar = kj * VAFp;
        const IF = (1 - th[j]) * Math.max(lag.GIF[j], 0);
        if (Istar > IF) {
          const fx_av = 1 - P.phiFX[j] * (1 - avail);
          Istar = IF + rat * fx_av * (Istar - IF);
        }
        ISTAR[j] = Istar;
      }
      // investissement privé imposé (curseur, part du PIB) : remplace la fonction de Keen, répartition de l'investissement désiré
      const ipt = xget("inv_priv", 0);
      if (ipt > 0) {
        const tot = MARCH.reduce((a, j) => a + ISTAR[j], 0);
        for (const j of MARCH) ISTAR[j] = ipt * lag.GDP * (tot > 0 ? ISTAR[j] / tot : 1 / MARCH.length);
      }
      for (const j of MARCH) {
        const bI = ipt > 0 ? Math.max(P.beta_I, P.inv_priv_b) : P.beta_I;   // imposé : atteint en un an
        const Ipriv = s.INVp[j] + dt * bI * (ISTAR[j] - s.INVp[j]);
        INVp_new[j] = Ipriv;
        INVpub[j] = P.kpub[j] * th[j] * Math.max(lag.VAF[j], 0) * f_pub;
        INV[j] = Ipriv + INVpub[j];
      }
      INV[A] = P.kbar[A] * Math.max(lag.VAF[A], 0);
      kappa[A] = P.kbar[A];
      for (const j of [O, M]) { INV[j] = P.kbar[j] * Math.max(lag.VAF[j], 0); kappa[j] = P.kbar[j]; }
      INV[I] += P.fdi * fdi_eff * lag.GDP;
      // 6d. Énergie
      const g_exp = 0.03;
      const gapTWh = (1 + P.rm) * lag.DE_TWh * (1 + g_exp) ** 2 - capE_TWh;
      const dKg = Math.max(0, gapTWh) / (8.76 * P.lfg) * P.beta_E;
      const dKr = x.ren_GW;
      const f_steg = clip(1 - 1.5 * Math.max(0, lag.dsr[E] - 0.6), 0.1, 1.0);
      const fE = (1 - P.phiFX[E] * (1 - avail)) * f_steg;
      const fE_r = x.conc > 0 ? 1.0 : fE;
      const pK_E = this.pK_of("ener", p, p_imp, cmpfE);
      const f_rep = Math.max(f_steg, 0.5);
      const INVE_gas = pK_E * P.c_g * (dKg * fE + P.dg * s.Kg * f_rep);
      const INVE_ren = pK_E * P.c_r * (dKr * fE_r + P.dr * s.Kr * f_rep);
      INV[E] = INVE_gas + INVE_ren;
      const perte_F = P.tc_F_parts.map((q) => D.credit_cheque_entreprises * P.tc_F_net * (1 - P.tc_repl) * q);
      let sub_F = z();
      if (x.reforme_cheque > 0 && an < 2026) {
        sub_F = perte_F.map((v) => xget("sub_F", 0) * v);
        INV = INV.map((v, j) => Math.max(v - (perte_F[j] - sub_F[j]), 0));
      }
      if (xget("rattrapage_F", 0) > 0) INV = INV.map((v, j) => v + x.rattrapage_F * (1 - xget("sub_F", 0)) * perte_F[j]);
      INVpub[E] = INV[E];
      const dKg_eff = INVE_gas / (pK_E * P.c_g) - P.dg * s.Kg;
      const dKr_eff = INVE_ren / (pK_E * P.c_r) - P.dr * s.Kr;
      // 6e. Spéculation foncière
      let spec;
      if (x.psi0 > 0) {
        const psi = clip(x.psi0 * (1 + P.psi1 * 10 * (lag.g_land - iL)), 0, 0.08);
        spec = Math.min(psi * lag.GDP, s.Land_H * s.p_land * 0.5);
      } else {
        spec = -0.25 * Math.max(0, s.Land_F - P.LandF0) * s.p_land;
      }
      // 6f. État
      const GDPp = lag.GDP;
      const NG = s.NG * (1 + dt * (P.g_NG + xget("g_NG_add", 0)));
      const WG = wG * NG;
      const Gpur_real = P.g_pur.map((g) => g * P.Gr0 * NG * xget("G_mult", 1));
      Gpur_real[E] += P.e_ds * 0.9 * s.Dcap * P.uE;
      // fonds régionaux de développement : dividendes publics des pôles productifs (période précédente) investis
      // dans les régions propriétaires ; l'État les perd
      const FUND = (s.div_pub || new Array(NB).fill(0)).map((d, j) => xget("fonds_reg", 0) * P.fonds_br[j] * d);
      const INVG = Math.max(0, P.ig + xget("ig_add", 0)) * GDPp + sum(FUND);
      const INV_des = this.pK_of("des", p, p_imp, cmpfE) * P.c_des * (x.des_add + P.d_des * s.Dcap);
      const INV_irr = x.irr_inv * GDPp;
      const SB_cc = xget("gc_on", 0) * P.gc0 * GDPp * clip(Math.exp(P.gc1 * (lag.unemp - u_ref0)) - 1, -1, P.gc_max);
      const SB = (P.sb0 + x.sb_extra) * GDPp + P.sb1 * lag.U * lag.wbar + SB_cc;
      const SS = P.pi_ss * lag.SC;
      // 6g. Exportations
      const px = vmap((ps, wx, pj) => ps * e * wx + (1 - ps) * pj, P.psi_x, pwx, p);
      const rer = pwx.map((wx, j) => e * wx / px[j]);
      px[A] *= 1 + xget("pxA_add", 0.0);   // produits agricoles conditionnés : prime de prix à l'exportation
      let XT_I = (P.xI !== undefined ? P.xI : 30) * Yw * Math.pow(rer[I], P.eps_x) * (1 + (x.xI_add || 0)) * (1 + P.tr_x * (x.transfo || 0));
      let XT_S = (P.xS !== undefined ? P.xS : 9) * Yw * Math.pow(rer[S], P.eps_s) * x.tour * (1 + (x.xS_add || 0)) * (1 + P.theta_tour * (x.tour_prog || 0)) * (1 + P.tr_xs * (x.transfo || 0));
      if ((x.logist || 0) > 0) {   // logistique : coût de mise sur le marché plus bas pour tous les exportateurs
        const gL = 1 / (1 - P.log_c * x.logist);
        XT_I *= Math.pow(gL, P.eps_x); XT_S *= Math.pow(gL, P.eps_s);
      }
      if (en_defaut) {                                         // crédit commercial et assurance-crédit coupés
        const kx = 1 - P.def_x * Math.max(0, 1 - def_t / P.def_xd);
        XT_I *= kx; XT_S *= kx;
      }
      const Xr = z();
      Xr[I] = lag.X[I] + dt * P.beta_x * (XT_I - lag.X[I]);
      Xr[S] = lag.X[S] + dt * P.beta_x * (XT_S - lag.X[S]);
      Xr[A] = P.chi_A * lag.Y[A];
      // ressources : pétrole brut exporté ; phosphate non vendu au GCT exporté
      Xr[O] = P.Y0O * (x.q_oil !== undefined ? x.q_oil : 1) * (x.etap_q !== undefined ? x.etap_q : 1);
      Xr[M] = Math.max(0, P.Y0M * (x.q_mine !== undefined ? x.q_mine : 1) - Ad[M][I] * lag.Y[I]);
      if ((x.dc_TWh || 0) > 0) { Xr[E] = x.dc_TWh * P.uE; px[E] = p[E]; }   // électricité des data centers
      // arrêt temporaire de la production exportatrice : la tendance reprend dès la levée de l'arrêt
      const Xr_tend = [...Xr];
      Xr[I] *= 1 - (x.arret_x || 0);
      if (XFE !== 0) Xr[I] += XFE;                                   // usines étrangères nouvelles
      if ((x.libye_add || 0) > 0) { Xr[I] += 0.7 * x.libye_add; Xr[S] += 0.3 * x.libye_add; }   // marché libyen
      if (LIB.x > 0 || LIB.btp > 0) { Xr[I] += 0.7 * LIB.x; Xr[S] += 0.3 * LIB.x + LIB.btp; }   // reconstruction libyenne

      // 7. Ventilation de la demande
      let fd = z(), M_cif = 0, TARIF = 0, VAT = 0;
      const conf = x.confinement || 0;   // confinement (test sur le passé : 2020)
      const Cspend = [(Cplan[0] + C_cred[0]) * (1 - conf), (Cplan[1] + C_cred[1]) * (1 - conf)];
      const spend = [0, 1].map((h) => P.bs[h].map((b) => Cspend[h] * b));
      const spendE0 = spend[0][E] + spend[1][E];
      const cb_plan = [0, 1].map((h) => P.nu_cb[h] * spend[h][I]);
      const cbs = sum(cb_plan);
      // contrebande de carburant : écart à 2024
      const c_f = this.carburant(x, e, prem);
      const cbE = [0, 1].map((h) => (c_f - (P.cf0 || 0)) * (P.cf_phi || 0) * spend[h][E]);
      const cbEs = cbE[0] + cbE[1];
      const cb_plan_fx = (cbs + (P.cf_kfx || 0) * cbEs * (1 + P.mg_cb)) / (e * (1 + prem) * (1 + P.mg_cb));
      // migrants subsahariens : leurs envois au pays prennent des devises du marché parallèle
      let mig = 0;
      (P.mig_an || []).forEach((ak, k) => { if (an >= ak - 1e-9) mig = P.mig_v[k]; });
      mig *= (P.mig_k || 0) * xget("mig_mult", 1.0);
      const MIG_fx = (P.mig_rem || 0) * (P.mig_wr || 0) * lag.wbar * (P.mig_emp || 0) * mig / (e * (1 + prem));
      const cb_av_fx = Math.max(0, Rem_inf + P.beta_fx2 * Math.max(s.FX2, 0) - MIG_fx);
      const M_inf = Math.min(cb_plan_fx, cb_av_fx);
      const frac_srv = cb_plan_fx > 0 ? M_inf / cb_plan_fx : 0;
      const cb_real_spend = frac_srv * (cbs + cbEs);

      const frac_cb = frac_srv;
      for (let h = 0; h < 2; h++) { spend[h][I] -= cb_plan[h] * frac_cb; spend[h][E] -= cbE[h] * frac_cb; }
      const cb_margin = cb_real_spend - e * M_inf;
      const sp_dom = spend.map((r) => r.map((v, j) => v * (1 - mu_c[j])));
      const sp_imp = spend.map((r) => r.map((v, j) => v * mu_c[j]));
      // pénuries de produits encadrés : importations de l'État réduites, part non trouvée non dépensée
      const penCal = P.pen_cal !== undefined ? P.pen_cal : 0;
      const s_pen = lag.s_pen !== undefined ? lag.s_pen : penCal;
      const k_enc = P.part_imp_enc || 0;
      const r_pen = (1 - k_enc * s_pen) / (1 - k_enc * penCal);
      const spend_A_cut = [0, 1].map((h) => (sp_imp[h][A] + sp_dom[h][A]) * (1 - r_pen));
      for (let h = 0; h < 2; h++) { sp_imp[h][A] *= r_pen; sp_dom[h][A] *= r_pen; }
      const M_pen = (sp_imp[0][A] + sp_imp[1][A] + sp_dom[0][A] + sp_dom[1][A]) * k_enc * s_pen
        / Math.max(1 - k_enc * s_pen, 1e-9) / (1 + tv) * (P.c_imp_enc !== undefined ? P.c_imp_enc : 1);
      const pc_dom = pu.map((v) => v * (1 + tv));
      const cons_dom_real = sp_dom.map((r) => r.map((v, j) => v / pc_dom[j]));
      fd = fd.map((v, j) => v + cons_dom_real[0][j] + cons_dom_real[1][j]);
      const r_imp = p_imp.map((v, j) => v / Math.max(p_impC[j], 1e-12));
      const imp_c = sp_imp[0].map((v, j) => (v + sp_imp[1][j]) * r_imp[j] / ((1 + P.tau_m) * (1 + tv)));
      const marge_imp = sp_imp[0].map((v, j) => (v + sp_imp[1][j]) / (1 + tv) * (1 - r_imp[j]));
      M_cif += sum(imp_c);
      const M_vec = [...imp_c];
      const pw0 = P.pw0;
      let M_vol = dot(imp_c.map((v, j) => v / (e * pw[j])), pw0);
      TARIF += P.tau_m * sum(imp_c);
      VAT += (tv / (1 + tv)) * (sum(sp_imp[0]) + sum(sp_imp[1]));
      const vat_dom = sp_dom[0].map((v, j) => (tv / (1 + tv)) * (v + sp_dom[1][j]));
      const Gdom_real = Gpur_real.map((g, j) => g * (1 - P.mu_g[j] * cmpfE));
      const Gimp_real = Gpur_real.map((g, j) => g * P.mu_g[j] * cmpfE);
      fd = fd.map((v, j) => v + Gdom_real[j]);
      let Gpur_nom = dot(Gdom_real, pu) + dot(Gimp_real, pw.map((v) => e * v * (1 + P.tau_m)));
      const Gimp_cif = dot(Gimp_real, pw.map((v) => e * v));
      M_cif += Gimp_cif;
      for (let j = 0; j < NB; j++) M_vec[j] += Gimp_real[j] * e * pw[j];
      M_vol += dot(Gimp_real, pw0);
      TARIF += P.tau_m * Gimp_cif;
      const inv_list = [["firm", INV[A] + INV[I] + INV[C] + INV[S] + INV[O] + INV[M]], ["ener", INV[E]], ["hous", Hs[0] + Hs[1]],
        ["gov", INVG], ["des", INV_des], ["irr", INV_irr]];
      let INV_tot = 0;
      for (const [key, val] of inv_list) {
        const keq = P.k_eq[key], mueq = P.mu_eq[key] * cmpfE;
        const eq = keq * val, st = (1 - keq) * val;
        fd[I] += eq * (1 - mueq) / p[I];
        const imp_eq = eq * mueq / (1 + P.tau_m);
        fd[C] += st * (1 - P.mu_st) / p[C];
        const imp_st = st * P.mu_st / (1 + P.tau_m);
        M_cif += imp_eq + imp_st;
        M_vec[I] += imp_eq; M_vec[C] += imp_st;
        M_vol += imp_eq / (e * pw[I]) * pw0[I] + imp_st / (e * pw[C]) * pw0[C];
        TARIF += P.tau_m * (imp_eq + imp_st);
        INV_tot += val;
      }
      fd = fd.map((v, j) => v + Xr[j]);

      // 8. Production
      let [Y, Dm, sE] = this.leontief(fd, cap, capE);
      // intrants importés introuvables (devises ni officielles ni parallèles) : la production des branches
      // qui en dépendent est plafonnée, et la demande non servie n'est pas importée (pas de devises)
      // en défaut seulement : crédit fournisseur et crédits documentaires coupés, les entreprises rationnées
      // ne peuvent plus contourner la pénurie de devises (en 2015-2024 elles l'ont fait, sans perte de production)
      const g_in = cal && en_defaut ? (P.kap_int || 0) * (lag.gap_int || 0) : 0;
      let res_in = z();
      const f_prev = s.f_in !== undefined ? s.f_in : 1;
      const f_in = Math.min(1 - g_in, f_prev + (P.rho_int !== undefined ? P.rho_int : 0.5) * dt * (1 - f_prev));   // chute immédiate, reprise lente
      s.f_in = f_in;
      if (f_in < 1 - 1e-12) {
        const msk = Y.map((_, j) => (j === A || j === E ? 0 : 1));
        const cap_in = cap.map((c, j) => (msk[j] > 0 ? Math.min(c, f_in * Y[j]) : c));
        [Y, Dm, sE] = this.leontief(fd, cap_in, capE);
        const capeff0 = cap.map((c, j) => c * (1 - P.theta_E[j] * (1 - sE)));
        res_in = Dm.map((d, j) => msk[j] * Math.max(Math.min(d, capeff0[j]) - Y[j], 0));
      }
      const base_in = Xr.map((xv, j) => cons_dom_real[0][j] + cons_dom_real[1][j] + Gdom_real[j] + xv);
      res_in = res_in.map((r, j) => Math.min(r, Math.max(base_in[j], 0)));
      const c_in = base_in.map((b, j) => (b > 0 ? res_in[j] / Math.max(b, 1e-12) : 0));
      const res = Dm.map((d, j) => (j === E ? 0 : Math.max(d - Y[j], 0)) - res_in[j]);   // seule la pénurie de capacité est importée
      const spend_IN_cut = [0, 1].map((h) => dot(sp_dom[h], c_in));
      for (let j = 0; j < NB; j++) vat_dom[j] *= 1 - c_in[j];
      Gpur_nom -= dot(Gdom_real.map((g, j) => g * c_in[j]), pu);
      for (let j = 0; j < NB; j++) Xr[j] *= 1 - c_in[j];
      const rupt_in = dot(res_in, pu);
      const shortE = Dm[E] - Y[E];
      const fdE_hh = cons_dom_real[0][E] + cons_dom_real[1][E];
      const cut_hh = Math.min(shortE, fdE_hh);
      const cut_g = Math.min(shortE - cut_hh, Gdom_real[E]);
      const ratio_hh = fdE_hh > 0 ? 1 - cut_hh / fdE_hh : 1.0;
      const spend_E_cut = [sp_dom[0][E] * (1 - ratio_hh), sp_dom[1][E] * (1 - ratio_hh)];
      vat_dom[E] *= ratio_hh;
      Gpur_nom -= cut_g * pu[E];
      const Crealized = [Cspend[0] - spend_E_cut[0] - spend_A_cut[0] - spend_IN_cut[0], Cspend[1] - spend_E_cut[1] - spend_A_cut[1] - spend_IN_cut[1]];
      const M_res = dot(res, pw.map((v) => e * v));
      M_vol += dot(res, pw0);
      M_cif += M_res;
      for (let j = 0; j < NB; j++) M_vec[j] += res[j] * e * pw[j];
      const SUR_A = sur_A * e * pw[A] * res[A];   // surestaries payées en devises sur les céréales importées
      M_cif += SUR_A; M_vec[A] += SUR_A;
      TARIF += P.tau_m * M_res;
      const ren_gen = Math.min(Y[E], ren_TWh * P.uE);
      // nucléaire : sa production remplace celle des centrales au gaz
      const nuc_gen = Math.min(Y[E] - ren_gen, 8.76 * xget("nuc_GW", 0.0) * (P.lfn !== undefined ? P.lfn : 0.9) * P.uE);
      const gas_gen = Y[E] - ren_gen - nuc_gen;
      const gas_share = Y[E] > 0 ? gas_gen / Y[E] : 0;
      const GAS_g = (1 - wc) * P.g_int * gas_gen * s_imp * e * pw_gas;
      const CARB = wc * P.g_int * P.gas_share0 * Y[E] * s_imp_c * e * pw_carb;
      const GAS = GAS_g + CARB;   // facture d'énergie importée (gaz + produits raffinés)
      M_vol += P.g_int * s.pw_gas0 * ((1 - wc) * gas_gen * s_imp + wc * P.gas_share0 * Y[E] * s_imp_c);
      M_cif += GAS; M_vec[E] += GAS;
      const mY = dot(P.m_int, Y);
      const M_int = mY * e * pw_m;
      // marché parallèle, canal des entreprises : devises officielles rationnées → achats au marché parallèle
      const r_FX = P.k_rat * clip((P.cov_rat - lag.cover) / (P.cov_rat - P.cov_min), 0, 1);
      const D_par_F = r_FX * mY * pw_m;
      const S_par_F = Math.min(D_par_F, Math.max(0, cb_av_fx - M_inf));
      const gap_int = Math.max(0, D_par_F - S_par_F) / Math.max(mY * pw_m, 1e-12);   // intrants importés introuvables
      const PREM_F = prem * e * S_par_F;
      const PREM_Fv = Y.map((y, j) => PREM_F * P.m_int[j] * y / Math.max(mY, 1e-12));
      const dem_par = cb_plan_fx + D_par_F;
      const gap_inf = dem_par > 0 ? (dem_par - M_inf - S_par_F) / dem_par : 0;
      M_vol += mY * pw0[I];
      M_vol += M_inf * pw0[I] / pw[I];
      M_cif += M_int; M_vec[I] += M_int;
      TARIF += P.tau_m * M_int;
      let M_FE = 0;   // pièces importées des usines étrangères nouvelles
      if (XFE !== 0) {
        const lam_fe = (P.ide_lam0 + (P.ide_lam1 - P.ide_lam0) * Math.min(1, s.ide_t / P.ide_Tlam)
          + xget("lam_add", 0.0));   // clusters et sous-traitance : part locale en hausse
        const part_fe = Math.max(0, 1 - lam_fe - P.m_int[I]);
        M_FE = part_fe * XFE * e * pw_m;
        M_cif += M_FE; M_vec[I] += M_FE; M_vol += part_fe * XFE * pw0[I];
      }
      const M_total = M_cif + e * M_inf;
      M_vec[I] += e * M_inf;

      // 9. Comptes de production et de revenus
      const IC = matTvec(Ad, pu).map((v, j) => v * Y[j]);
      const IMint = P.m_int.map((m, j) => m * Y[j] * e * pw_m * (1 + P.tau_m));
      IMint[I] += M_FE;
      const GASv = z(); GASv[E] = GAS;
      const Y_E_dom = Y[E] - Xr[E];   // électricité des data centers vendue au prix de revient, hors subvention
      const sub_need = (p[E] - p_adm) * Y_E_dom;
      const sub_cap = P.cap_sub * GDPp;
      const subsidy_du = sub_need > 0 ? Math.min(sub_need, sub_cap) : sub_need;
      const QF = xget("qf", 0) * Math.max(subsidy_du, 0);   // part laissée à la STEG hors budget
      const subsidy = subsidy_du - QF;
      const p_rev = [...p];
      p_rev[E] = Xr[E] > 0 ? (p_adm * Y_E_dom + subsidy + p[E] * Xr[E]) / Math.max(Y[E], 1e-9) : p_adm + subsidy / Math.max(Y[E], 1e-9);
      const sub_gap = Math.max(0, sub_need - subsidy_du) / Math.max(p_adm * Y[E], 1e-9);
      const VAprod = Y.map((y, j) => p_rev[j] * y - IC[j] - IMint[j] - GASv[j] - PREM_Fv[j] + (px[j] - p[j]) * Xr[j]);
      const margin = res.map((r, j) => (p[j] - e * pw[j] * (1 + P.tau_m)) * r + marge_imp[j]);
      margin[A] -= SUR_A;
      const sig = s.sig;
      const VAinf = VAprod.map((v, j) => sig[j] * v);
      const VAF = VAprod.map((v, j) => (1 - sig[j]) * v + margin[j]);
      const NF = Y.map((y, j) => (1 - sig[j]) * y / a[j]);
      const NI = Y.map((y, j) => sig[j] * y / aI[j]);
      const NA_T = NF[A] + NI[A];
      const NA = s.NA !== null && s.NA !== undefined ? s.NA + dt * P.beta_NA * (NA_T - s.NA) : NA_T;
      if (NA_T > 0) { NF[A] *= NA / NA_T; NI[A] *= NA / NA_T; }
      const WB = w.map((wj, j) => wj * NF[j]);
      const SCv = WB.map((v) => tsc * v);
      const GOS = VAF.map((v, j) => v - WB[j] - SCv[j]);
      const DEP = s.K.map((k, j) => P.delta[j] * pK * k);
      DEP[E] = pK_E * (P.c_g * P.dg * s.Kg + P.c_r * P.dr * s.Kr);
      const INTL = s.L.map((l) => iL * l);
      const INTFX = s.LFX.map((l) => iFXF * e * l);
      const INTD = s.DepF.map((d) => iD * d);
      const NP = GOS.map((g, j) => g - INTL[j] - INTFX[j] + INTD[j] - DEP[j]);
      const Tc = NP.map((v) => tcorp * Math.max(v, 0));
      const Div = NP.map((v, j) => (P.theta_dv ? P.theta_dv[j] : P.theta_d) * Math.max(v - Tc[j], 0));
      Div[E] = 0;
      const Div_pub = Div.map((d, j) => P.theta_pub[j] * d);
      const Div_row = Div.map((d, j) => P.s_row[j] * (d - Div_pub[j]));
      const RE = NP.map((v, j) => v - Tc[j] - Div[j]);
      const GIF = RE.map((r, j) => r + DEP[j]);
      const pi_s = VAF.map((v, j) => (v > 1e-9 ? NP[j] / Math.max(v, 1e-9) : 0));
      const dsr = GOS.map((g, j) => (g > 1e-9 ? (INTL[j] + INTFX[j]) / Math.max(g, 1e-9) : 2.0));
      const dsr_agg = MARCH.reduce((s0, j) => s0 + INTL[j] + INTFX[j], 0) / Math.max(MARCH.reduce((s0, j) => s0 + GOS[j], 0), 1e-9);

      // 10. Emploi
      const LF = s.LF;
      const Nf_tot = sum(NF) + NG;
      // chômage frictionnel (u_min) : l'excès de demande de travail est pris sur l'emploi informel
      { const exces = Nf_tot + sum(NI) - (1 - P.u_min) * LF, ni = sum(NI);
        if (exces > 0 && ni > 0) { const f = Math.max(0, 1 - exces / ni); for (let j = 0; j < NI.length; j++) NI[j] *= f; } }
      // emplois informels tenus par des migrants subsahariens à la place de Tunisiens
      const NI_m = Math.min((P.mig_disp || 0) * (P.mig_emp || 0) * mig, sum(NI));
      const N_tot = Nf_tot + sum(NI) - NI_m;
      const U = Math.max(LF - N_tot, 0);
      const unemp = U / LF;
      const lamF = Nf_tot / LF;
      // chômage au sens de l'INS : population active mesurée, sans les découragés (section 97)
      const d0p = P.part_d0 || 0;
      const d_p = s.part_d !== undefined ? s.part_d : d0p;
      const LF_m = LF * (1 - d_p) / (1 - d0p);
      const unemp_ins = Math.max(LF_m - N_tot, 0) / LF_m;
      const LF_w = LF + (P.part_fb || 0) * (LF_m - LF);
      const lam_eff = (Nf_tot + P.psi_inf * (sum(NI) - NI_m)) / LF_w;
      const wbar = sum(WB) / Math.max(sum(NF), 1e-9);

      // 11. Créances douteuses, financement des entreprises
      const u_ref = P.u_ref !== undefined ? P.u_ref : unemp;
      let wo = s.L.map((l, j) => clip(P.wo0 + P.wo1 * Math.max(0, dsr[j] - (P.dsr0 ? P.dsr0[j] : dsr[j])) + P.wo2 * Math.max(0, unemp - u_ref), 0, 0.30) * l);
      wo[E] = 0;
      wo = wo.map((v) => v * (1 - P.tit_lgd * xget("tit_add", 0)));   // garanties foncières réalisables (réforme foncière)
      const woX = xget("wo_extra", z());
      wo = wo.map((v, j) => Math.min(v + woX[j], s.L[j] / Math.max(dt, 0.25)));
      const wo_m = (P.wo0m + P.wo2 * Math.max(0, unemp - u_ref)) * s.Mort * (1 - P.tit_lgd * xget("tit_add", 0));
      const dDepF = WB.map((wb, j) => P.beta_dep * (P.omega_f * wb + (P.CG0 ? s.CG[j] - P.CG0[j] : 0) - s.DepF[j]));
      const FDI = P.fdi * fdi_eff * GDPp;
      const land_buy = z(); land_buy[C] = spec;
      const FN = INV.map((v, j) => v + land_buy[j] + dDepF[j] - GIF[j]);
      FN[S] += dTC_H;
      FN[I] -= FDI;
      // levées de capitaux à la BVMT : souscrites par les ménages sur leurs dépôts, elles remplacent du crédit
      const PER_obs = s.p_eq * s.N_eq / Math.max(s.E_Ls, 1e-9);
      const EQI = P.eq_iss0 * GDPp * Math.pow(PER_obs / P.PER0, P.eq_iss_eps);
      const poids_eq = z(); for (const j of [A, I, C, S]) poids_eq[j] = Math.max(INV[j], 0);
      const pe_tot = Math.max(sum(poids_eq), 1e-9);
      for (let j = 0; j < NB; j++) FN[j] -= EQI * poids_eq[j] / pe_tot;
      const NB_fx = z(), NB_dom = z(), extra_dep = z();
      const forced = s.LFX.map((l) => P.aF * (1 - avail) * e * l);
      for (let j = 0; j < NB; j++) {
        if (FN[j] < 0) {
          const repay_cap = (s.L[j] + e * s.LFX[j]) / Math.max(dt, 0.25) * 0.5;
          if (-FN[j] > repay_cap) { extra_dep[j] = -FN[j] - repay_cap; FN[j] = -repay_cap; }
        }
        if (FN[j] >= 0) {
          NB_fx[j] = P.phiFX[j] * avail * FN[j];
          if (j === E && x.conc > 0) NB_fx[j] = P.phiFX[j] * FN[j];
        } else {
          const tot = s.L[j] + e * s.LFX[j];
          const sh = tot > 0 ? e * s.LFX[j] / tot : 0;
          NB_fx[j] = sh * FN[j];
        }
        NB_fx[j] -= forced[j];
        NB_dom[j] = FN[j] - NB_fx[j];
      }
      // part du coût non payé par l'État reportée en impayés au fournisseur de gaz (voir modele.py)
      let dAR = 0;
      if (QF > 0 && NB_dom[E] > 0) { dAR = Math.min(P.qf_ar * QF, NB_dom[E]); NB_dom[E] -= dAR; }
      else if (QF === 0 && (s.AR_E || 0) > 0) { dAR = -s.AR_E; NB_dom[E] -= dAR; }   // arriérés apurés en un an
      // (Moore) crédit de gestion : suit le chiffre d'affaires nominal ; le crédit nouveau se retrouve en dépôts
      const dCG = P.cg ? Y.map((y, j) => P.beta_cg * (P.cg[j] * s.p[j] * y - s.CG[j])) : z();
      for (let j = 0; j < NB; j++) { NB_dom[j] += dCG[j]; extra_dep[j] += dCG[j]; }
      for (let j = 0; j < NB; j++) { NB_dom[j] += sub_F[j]; extra_dep[j] += sub_F[j]; }

      // 12. Ménages, banques
      let Div_H1 = sum(Div.map((d, j) => d - Div_pub[j] - Div_row[j]));
      const Lsum = sum(s.L);
      const Bb = s.B - s.B1 - s.Bcb;
      const Dep_tot = s.Dep1 + s.Dep2 + sum(s.DepF) + s.DepRoW;
      const adv_rate = s.Adv >= 0 ? i_cb : Math.max(0, i_cb - 0.01);
      const i_CS = iL + P.s_cs + xget("s_cs_add", 0);
      const wo_cs = (P.wo_cs0 + P.wo2 * Math.max(0, unemp - u_ref)) * s.CS;
      let GAR = xget("gar_cs", 0) * wo_cs + xget("jub_comp", 0);   // + allègement de dette compensé par l'État
      const i_CC = iL + P.s_cc;
      const wo_cc = (P.wo_cc0 + P.wo2 * Math.max(0, unemp - u_ref)) * s.CC1;
      const Lh = Lsum + s.Mort + s.CS + s.CC1;
      const OCb = P.oc * Lh;
      const WOt = sum(wo) + wo_m + wo_cs + wo_cc;
      const CAR_now = s.Eq_b / Math.max(Lh, 1e-9);
      const RECAP = CAR_now < P.CAR_min ? Math.max(0, P.CAR_recap * Lh - s.Eq_b) : 0;
      // recapitalisation programmée des banques publiques (programme) : comptée avec les garanties publiques
      const REC_P = xget("recap_cible", 0) > 0 ? P.theta_bank_pub * xget("recap_vitesse", 0) * Math.max(0, xget("recap_cible", 0) * Lh - s.Eq_b) : 0;
      GAR += REC_P;
      const FEEb = (P.fee_b || 0) * Lh;                  // commissions bancaires payées par les ménages salariés
      const Pb = iL * Lsum + iM * s.Mort + i_CS * s.CS + i_CC * s.CC1 + iB * Bb - iD * Dep_tot - adv_rate * s.Adv - OCb - WOt + FEEb;
      const Tb = tcorp * Math.max(Pb, 0);
      // dividendes bancaires : réduits à zéro à mesure que le ratio fonds propres / crédits descend de son niveau
      // de 2024 vers la cible prudentielle CAR_T (mise en réserve)
      const c0 = P.CAR_div0;
      const th_b = P.theta_b * ((c0 !== undefined && c0 !== null && c0 > P.CAR_T)
        ? Math.min(1, Math.max(0, (CAR_now - P.CAR_T) / Math.max(c0 - P.CAR_T, 1e-3))) : 1);
      const Divb = Math.min(th_b, xget("div_b_cap", 1)) * Math.max(Pb - Tb, 0);
      const REb = Pb - Tb - Divb;
      const Divb_pub = P.theta_bank_pub * Divb;
      Div_H1 += Divb - Divb_pub;
      const INT_B1 = iB * s.B1, INT_M = iM * s.Mort;
      // autres recettes décomposées (exécution du budget 2025) : droits de consommation hors douane, autres impôts
      // indirects, autres impôts directs, écart de calage, mesures de consolidation (dette > 90 % du PIB)
      const OTH_p = [P.rev_dc * sum(Cplan), P.rev_aii * GDPp * (1 + P.tit_r * xget("tit_add", 0)), P.rev_aid * GDPp, P.other_rev * GDPp,
        P.fc * xget("fc_mult", 1) * Math.max(0, lag.debt - P.debt_T) * GDPp];
      const OTHr = sum(OTH_p);
      const INT_CC = i_CC * s.CC1;
      const YD1 = (1 - tw) * (sum(WB) + WG) + SS + Div_H1 + iD * s.Dep1 + INT_B1 - INT_M - INT_CC + remit1 - OTHr + (1 - tw) * OCb - FEEb;
      const vat_ev = sum(vat_dom.map((v, j) => v * sig[j]));
      const vat_col = sum(vat_dom.map((v, j) => v * (1 - sig[j])));
      VAT += vat_col;
      const YD2 = sum(VAinf) + vat_ev + cb_margin + PREM_F + SB + remit2 + iD * s.Dep2 - i_CS * s.CS;
      const YDv = [YD1, YD2];

      // 13. État
      const CB_prof = P.i_bcb * s.Bcb + adv_rate * s.Adv + x.r_w * e * s.Res;
      const REV = VAT + TARIF + tw * (sum(WB) + WG + OCb) + sum(SCv) + sum(Tc) + Tb + CB_prof
        + Math.max(-subsidy, 0) + OTHr + sum(Div_pub) + Divb_pub;
      const INT_new = INT_FXG + P.i_conc * e * s.FXC + P.i_imf * e * s.FXI;
      const INT_G = iB * (s.B - s.Bcb) + P.i_bcb * s.Bcb + INT_new + INT_L;
      const EXP = WG + Gpur_nom + SB + SS + Math.max(subsidy, 0) + INT_G + INVG + INV_des + INV_irr + RECAP + GAR;
      const DEF = EXP - REV;
      // fonds souverain à la norvégienne (voir modele.py)
      const INC_FSW = x.r_w * e * (s.FSW || 0);
      const PURCH = xget("fsw", 0) > 0 ? xget("fsw", 0) * (Div_pub[O] + Tc[O] + Math.max(-subsidy, 0)) - xget("fsw_r", 0.03) * e * (s.FSW || 0) : 0;
      const cov_T = P.cov_T + xget("cov_T_add", 0);    // règle de réserves : cible relevée
      const res_gap = P.phiR * Math.max(0, cov_T - cover) * lag.M_ann * e / 12;
      const need_fx = P.phiG * Math.max(0, -lag.TB) * Math.max(0, 1 - Math.max(0, cover - cov_T) / cov_T);
      const gross_fx = (need_fx + kG * P.aG * e * s.FXG + P.roll_ext * AMORT_L + res_gap) * avail * xget("fx_mult", 1);
      const repay_fx = kG * P.aG * e * s.FXG + AMORT_L;
      const CONC = x.conc * GDPp;
      const NFX_G = gross_fx - repay_fx;
      const dB = DEF - NFX_G - CONC + PURCH;
      const fin_bct = xget("fin_bct", 0) + xget("fin_bct_add", 0) * GDPp + xget("gc_bct", 0) * Math.max(SB_cc, 0) + xget("jub_comp", 0);
      const dBcb = Math.max(0, fin_bct) + P.theta_cb * Math.max(dB - Math.max(0, fin_bct), 0);
      const dB1 = 0.5 * (P.omegaB * Math.max(s.Dep1 + s.B1, 0) - s.B1);

      // 14. Reste du monde
      const X_nom = dot(px, Xr);
      const TB = X_nom - M_total;
      const INC_out = sum(INTFX) + INT_new + INT_L + sum(Div_row) + iD * s.DepRoW;
      const INC_in = x.r_w * e * s.Res + INC_FSW;
      const REM = e * Rem_fx;
      const CA = TB - INC_out + INC_in + REM;
      const dDepRoW = P.nu_d * e * Rem_f * Math.max(0, 1 - 3 * (prem - P.pr0)) - (P.wd + xget("wd_add", 0)) * s.DepRoW;
      const FX2_T = P.phi_fx2 * YD[1] / e;
      const CONV = 0.5 * Math.max(0, s.FX2 - FX2_T);
      const dFX2 = Rem_inf - M_inf - S_par_F - CONV;
      let FIN_in = NFX_G + CONC + sum(NB_fx) + FDI + dDepRoW - e * dFX2 - PURCH - INC_FSW + dAR;
      let dRes_d = CA + FIN_in;
      const Res_min = P.cov_min * (M_total / e) / 12;
      const Res_proj = s.Res + Math.max(dt, 0.25) * dRes_d / e;
      const EM = Math.max(0, (Res_min - Res_proj) / Math.max(dt, 0.25)) * e;
      FIN_in += EM; dRes_d += EM;
      const dRes = dRes_d / e;

      // 15. Capacités de financement
      const NL1 = YD1 - Crealized[0] - Hs[0] + spec + wo_m + wo_cc;
      const NL2 = YD2 - Crealized[1] - Hs[1] + wo_cs;
      const NLF = sum(GIF.map((g, j) => g - INV[j] - land_buy[j] + wo[j]));
      const NLB = REb + RECAP + GAR, NLG = REV - EXP + INC_FSW, NLW = -CA;
      const sum_NL = NL1 + NL2 + NLF + NLB + NLG + NLW;
      // onglet Gouvernement : recettes, dépenses et financement du déficit, poste par poste (flux annualisés) ;
      // somme des recettes = REV, somme des dépenses = EXP, somme du financement = EXP − REV
      const GOV_out = {
        rev: [VAT, TARIF, OTH_p[0], OTH_p[1], tw * (sum(WB) + WG + OCb), OTH_p[2], sum(Tc) + Tb, sum(SCv), CB_prof, sum(Div_pub) + Divb_pub, Math.max(-subsidy, 0), OTH_p[3], OTH_p[4]],
        dep: [WG, Gpur_nom, SB, SS, Math.max(subsidy, 0), INT_G, INVG + INV_des + INV_irr, RECAP + GAR],
        fin: [dBcb, dB1, dB - EM - dBcb - dB1, NFX_G, CONC, EM, -PURCH],
        REV, EXP, DEF,
      };

      // 14b. Balance des paiements détaillée
      const X_vec = px.map((v, j) => v * Xr[j]);
      const Mv = [...M_vec];
      const rS = P.part_mint_S || 0, rE = P.part_mint_E || 0;
      Mv[I] -= (rS + rE) * M_int; Mv[S] += rS * M_int; Mv[E] += rE * M_int;
      const BDP = {
        biens_agricoles: X_vec[A] - Mv[A], biens_energie: X_vec[E] - Mv[E],
        biens_industriels: X_vec[I] + X_vec[C] - Mv[I] - Mv[C], services: X_vec[S] - Mv[S],
        interets: -(sum(INTFX) + INT_new + INT_L + iD * s.DepRoW), dividendes: -sum(Div_row),
        revenus_reserves: INC_in, transferts: REM,
      };
      { const tp = x.tour_prog || 0; BDP.tourisme = X_vec[S] * P.theta_tour * (1 + tp) / (1 + P.theta_tour * tp); }
      BDP.biens = BDP.biens_agricoles + BDP.biens_energie + BDP.biens_industriels;
      // 14c. PIB par secteur et emploi
      const VA_br = VAprod.map((v, j) => v + margin[j]);
      const SECT = {
        va: VA_br, va_inf: VAinf, va_adm: WG, va_fin: OCb, va_commerce_inf: cb_margin + PREM_F,
        impots_nets: VAT + vat_ev + TARIF - subsidy, NF: [...NF], NI: [...NI], NG, LF, U,
      };
      // 15a. Public / privé
      const thb = P.theta_bank_pub;
      const S_G = REV - (EXP - INVG - INV_des - INV_irr - RECAP - GAR);
      const PP = {
        S_G, S_EP: dot(th, GIF), S_BP: thb * (REb + WOt), S_H: YD1 + YD2 - Crealized[0] - Crealized[1],
        S_FP: dot(th.map((t) => 1 - t), GIF), S_BV: (1 - thb) * (REb + WOt),
        I_G: INVG + INV_des + INV_irr, I_EP: sum(INVpub), I_FP: sum(INV) - sum(INVpub), I_H: Hs[0] + Hs[1],
        VA_pub: dot(th, VAF) + WG + thb * OCb, VA_priv: dot(th.map((t) => 1 - t), VAF) + sum(VAinf) + (1 - thb) * OCb,
      };
      PP.S_pub = PP.S_G + PP.S_EP + PP.S_BP; PP.S_priv = PP.S_H + PP.S_FP + PP.S_BV;
      PP.S_H1 = YD1 - Crealized[0]; PP.S_H2 = YD2 - Crealized[1]; PP.YD = YD1 + YD2; PP.I_H1 = Hs[0]; PP.I_H2 = Hs[1];   // affichage (onglet Épargne)
      PP.I_pub = PP.I_G + PP.I_EP; PP.I_priv = PP.I_H + PP.I_FP;
      const ecart_SI = PP.S_pub + PP.S_priv - PP.I_pub - PP.I_priv - CA;

      const GDP_exp = Crealized[0] + Crealized[1] + OCb + WG + Gpur_nom + INV_tot + X_nom - M_total;
      const GDP_inc = sum(VAprod) + sum(margin) + WG + OCb + VAT + vat_ev + TARIF + cb_margin + PREM_F - subsidy;
      // valeur ajoutée des banques et des autres activités financières (comptes nationaux), retirée des services
      // marchands à l'affichage ; aucun effet sur les calculs
      SECT.va_banques = OCb + Pb + WOt;
      SECT.va_finance = SECT.va_banques + (P.fin_autres || 0) * GDP_exp;
      // onglet Réconciliation : le PIB vu par la production (valeur ajoutée des branches, impôts nets sur les produits)
      // et par le revenu (salaires, revenu mixte informel, excédent des entreprises, impôts nets) ; même total GDP_inc
      const VAb = (j) => VAprod[j] + margin[j];
      // agriculture au prix des producteurs : la prime de pénurie (prix au-dessus de la cible hors pénurie) et les
      // marges sur les importations agricoles vont au commerce (intermédiaires, circuits parallèles, importateurs)
      const rentA = Math.min(Math.max(0, (p_rev[A] - pA_ref) * Y[A]), Math.max(VAprod[A], 0));
      const PY_out = {
        prod: [VAprod[A] - rentA, VAb(I), VAb(E), VAb(C), VAb(S) + OCb - SECT.va_finance, SECT.va_finance, VAb(O) + VAb(M), WG, cb_margin + PREM_F + rentA + margin[A], VAT + vat_ev + TARIF - subsidy],
        rev: [sum(WB) + sum(SCv) + OCb, WG, sum(VAinf) + vat_ev + cb_margin + PREM_F, sum(GOS) - (SECT.va_finance - OCb), SECT.va_finance - OCb, VAT + TARIF - subsidy],
        // du PIB au revenu national disponible brut : revenus reçus et versés à l'étranger, transferts des émigrés
        // (circuit formel, puis informel) ; leur somme avec le PIB est le RNDB
        rndb: [INC_in, -INC_out, e * Rem_f, e * Rem_inf],
      };
      const GDPr = (P.GDPr_scale || 1) * (dot(P.va0, Y) + NG * this.ET.D0_WG / P.NG0);
      const X_vol = sum(Xr);
      const Px = (X_nom / e) / Math.max(X_vol, 1e-9);
      const Pm = (M_total / e) / Math.max(M_vol, 1e-9);
      const ToT = (Px / Pm) / (P.ToT0 || Px / Pm);
      const gain_TdE = X_vol * (P.Px0 || Px) * (ToT - 1);
      const Mann = M_total / e;
      const GDP = GDP_exp;
      const u_util = cap.map((c, j) => (c < 1e8 ? Y[j] / Math.max(c, 1e-9) : P.u0[j]));
      const catEnc = {}, catAm = {}, catInt = {};
      for (const c of Object.keys(this.ET.categories_dette)) { catEnc[c] = 0; catAm[c] = 0; catInt[c] = 0; }
      this.tranches.forEach((t, k) => { catEnc[t.cat] += e * s.FXL[k]; catAm[t.cat] += e * P_leg[k]; catInt[t.cat] += e * taux_leg[k] * s.FXL[k]; });

      const NBm = Math.min(0.9, P.phi_m * (1 + x.mort_boost) * xget("ltv_mult", 1.0) * (1 + P.tit_k * xget("tit_add", 0))) * Hs[0] - P.am * s.Mort;   // crédit immobilier net
      const fl = {
        an: an + dt, GDP, GDPr, GDIr: GDPr + gain_TdE, unemp, unemp_ins, part_idx: LF_m / LF, LF_m, infl: infl_now, e, prem, cpi, i_cb, iL, risk, avail, defaut: en_defaut ? 1 : 0, def_t, def_dec: s.def_dec || 0, arrieres: susp ? 1 : 0, wbar_f: wbar,
        CA, TB, DEF, REV, EXP, subsidy, sub_need, RECAP, EM, Rem: REM, Rem_inf: e * Rem_inf, s_inf,
        NI: sum(NI), NF: sum(NF) + NG, capA, sE, capE_TWh, DE_TWh: Dm[E] / P.uE, water_gap,
        X_vol, M_vol, Px, Pm, ToT, gain_TdE, X_nom, M_total, wo: WOt, INT_G,
        BDP, SECT, GAS_g, CARB, mig, NI_m, MIG_fx, sur_A, sur_E, SUR: SUR_A + CARB * sur_E / (1 + sur_E), PP, sum_NL, ecart_PIB: GDP_exp - GDP_inc, ecart_SI, FDI, gross_fx,
        DEXT: { amort_existante: AMORT_L, interets_existante: INT_L, nouveaux_emprunts: gross_fx, interets_nouvelle: INT_new, taux_nouveaux: iFXG, encours_cat: catEnc, amort_cat: catAm, interets_cat: catInt },
        INV_firmes: sum(INV), INV_priv: MARCH.reduce((a, j) => a + INVp_new[j], 0), Hs: Hs[0] + Hs[1], C: Crealized[0] + Crealized[1], INVG,
        C2: Crealized[1], i_CS, CS_pertes: wo_cs, CS_garantie: GAR, credit_F: sum(sub_F),
        credit_flux: sum(NB_dom.map((v, j) => v - wo[j])) + NBm - wo_m + dCC1 - wo_cc + dCS - wo_cs,
        fiat: dBcb, s_en, SB_cc, i_CC,
        par_transferts: e * Rem_inf, par_valise: cb_real_spend, par_conversions: e * CONV,
        par_fuite: e * (Rem_inf - CONV), par_non_servi: gap_inf,
        gap_int, rupt_in, par_rat_F: r_FX, par_achats_F: e * S_par_F, par_demande_F: e * D_par_F, par_surcout_F: PREM_F,
        cpi_dom: (1 - w_l) * dot(cpi_w, mu_c.map((m, j) => (1 - m) * pu[j] * (1 + tv))),
        cpi_imp: (1 - w_l) * dot(cpi_w, mu_c.map((m, j) => m * p_impC[j] * (1 + tv))),
        cpi_loy, loyer, loyer_ins, loyer_T, credit_logement_pib: m_r, ...this.accesLogement(iM, wbar, p_land_0),
        WB_F: sum(WB), VAF_nom: sum(VAF), VAF_reel: sum(Y.map((y, j) => (1 - sig[j]) * P.va0[j] * y)),
        NF_F: sum(NF),
      };
      // profils de Minsky et crédit au secteur privé (stocks de début de trimestre, comme les intérêts)
      const PRIV = [A, I, C, S];
      const MK = { CF: PRIV.map(j => GOS[j] - Tc[j] + INTD[j]), INT: PRIV.map(j => INTL[j] + INTFX[j]), D: PRIV.map(j => s.L[j] + e * s.LFX[j]) };
      const cr_ratio = (sum(s.L) + e * sum(s.LFX) + s.Mort + s.CS + s.CC1) / Math.max(GDP, 1e-9);
      // part des entreprises publiques dans ce crédit (affichage : classée dans la dette publique élargie ; le
      // ratio total reste celui des calculs)
      const cr_ep = P.theta_pub.reduce((a, t, j) => a + t * (s.L[j] + e * s.LFX[j]), 0) / Math.max(GDP, 1e-9);
      const besoin_chq = D.credit_cheque_menages * lag.GDP / (P.GDP0 !== undefined ? P.GDP0 : lag.GDP);

      // 17. Mise à jour des stocks
      const e_old = s.e;
      const NWcb_flow = s.NWcb + (e - e_old) * s.Res;
      s.L = s.L.map((l, j) => l + dt * (NB_dom[j] - wo[j]));
      s.LFX = s.LFX.map((l, j) => l + dt * NB_fx[j] / e);
      s.DepF = s.DepF.map((d, j) => d + dt * (dDepF[j] + extra_dep[j]));
      s.K = s.K.map((k, j) => k + dt * (INV[j] / pK - P.delta[j] * k));
      // logements et équipements publics, en volume (prix de 2024), aux prix de leurs investissements
      const pKh = this.pK_of("hous", p, p_imp, cmpfE), pKg = this.pK_of("gov", p, p_imp, cmpfE);
      s.KH = s.KH.map((k, h) => k + dt * (Hs[h] / pKh - P.delta_h * k));
      s.KG += dt * ((INVG + INV_des + INV_irr) / pKg - P.delta_g * s.KG);
      s.pKh = pKh; s.pKg = pKg;
      s.K[E] = 0;
      s.Kg += dt * dKg_eff; s.Kr += dt * dKr_eff;
      s.EqRoW += dt * FDI;
      const dland = spec / s.p_land;
      s.Land_F += dt * dland; s.Land_H -= dt * dland;
      // prix de l'immobilier : inflation + accélération du crédit immobilier (Keen) + achats spéculatifs
      const flowM = (NBm - wo_m) / Math.max(GDP, 1e-9);
      const acc_brut = (lag.flowM !== null && lag.flowM !== undefined && dt > 0) ? (flowM - lag.flowM) / dt : 0;
      s.accM += dt * P.beta_acc * (acc_brut - s.accM);
      const g_land = clip(P.eps_land * spec / s.p_land + infl_now + P.kH * s.accM, -0.30, 0.50);
      s.p_land *= 1 + dt * g_land;
      s.Mort += dt * (NBm - wo_m);
      if (s.CG) s.CG = s.CG.map((v, j) => v + dt * dCG[j]);
      s.CC1 += dt * (dCC1 - wo_cc);
      s.B1 += dt * dB1;
      const cash_T = (x.k_cash + (x.reforme_cheque || 0) * (P.k_cheq || 0)) * GDP;   // billets : réforme du chèque (voir modele.py)
      const dCash1 = P.beta_cash * (P.part_cash_H1 * cash_T - s.Cash1);
      const dCash2 = P.beta_cash * ((1 - P.part_cash_H1) * cash_T - s.Cash2);
      s.Cash1 += dt * dCash1; s.Cash2 += dt * dCash2;
      s.Dep1 += dt * (NL1 - wo_m - wo_cc - dB1 + NBm + dCC1 - dCash1 - EQI);
      s.FX2 += dt * dFX2;
      s.Dep2 += dt * (NL2 - wo_cs + dTC_H + dCS - e * dFX2 - dCash2);
      s.TC_H += dt * dTC_H;
      s.CS += dt * (dCS - wo_cs);
      s.C = [...Cplan];
      s.B += dt * (dB - EM);
      s.FXI += dt * EM / e;
      s.Bcb += dt * dBcb;
      s.FXG += dt * (gross_fx - kG * P.aG * e * s.FXG) / e;
      s.FXG += dt * (1 - kG) * iFXG * s.FXG;                   // intérêts capitalisés (arriérés)
      s.FXC += dt * CONC / e;
      s.FSW = (s.FSW || 0) + dt * (PURCH + INC_FSW) / e;
      // impayés de la STEG et reprise de ses dettes par l'État au-delà de ar_bail (voir modele.py)
      s.AR_E = (s.AR_E || 0) + dt * dAR;
      let REPRISE = 0;
      const GDPp_ = lag.GDP;
      if (P.ar_bail !== undefined && s.AR_E / Math.max(GDPp_, 1e-9) > P.ar_bail) {
        REPRISE = s.L[E] + s.AR_E;
        s.repL_cum = (s.repL_cum || 0) + P.theta_pub[E] * s.L[E];   // dette bancaire reprise par l'État (affichage : flux de crédit privé)
        s.B += s.L[E]; s.FXG += s.AR_E / e; s.L[E] = 0; s.AR_E = 0;
      }
      this._reprise = REPRISE;
      s.ep_ratio = (P.theta_pub.reduce((a_, t, j) => a_ + t * (s.L[j] + e * s.LFX[j]), 0) + s.AR_E) / Math.max(GDPp_, 1e-9);
      s.FXL = s.FXL.map((v, k) => v - dt * P_leg[k] + dt * k_susp[k] * taux_leg[k] * v);   // intérêts capitalisés
      // mémoire du risque (demi-vie rk_hl) et horloge du défaut
      s.risk_m = Math.max(risk_brut > P.rk_crise ? risk_brut - P.rk0 : 0, (s.risk_m || 0) * Math.exp(-Math.log(2) * dt / P.rk_hl));
      if (en_defaut) s.def_t = def_t + dt;
      s.DepRoW += dt * dDepRoW;
      s.Res += dt * dRes;
      s.Eq_b += dt * (REb + RECAP + GAR);
      const Bb_new = s.B - s.B1 - s.Bcb;
      const Dep_tot_new = s.Dep1 + s.Dep2 + sum(s.DepF) + s.DepRoW;
      s.Rb = P.rho_r * Dep_tot_new;
      s.Adv = sum(s.L) + s.Mort + s.CS + s.CC1 + Bb_new + s.Rb - Dep_tot_new - s.Eq_b;
      const NWcb_stock = e * s.Res + s.Bcb + s.Adv - s.Rb - s.Cash1 - s.Cash2;
      s.NWcb = NWcb_flow;
      s.Dcap += dt * x.des_add;
      s.NA = NF[A] + NI[A];
      s.Aq = Math.max(0, s.Aq + dt * (P.rech * rain - OD));
      const sal = P.sal0 + P.sal1 * OD / P.OD_max;
      s.Lirr += dt * (-sal * s.Lirr + x.irr_land);
      s.Lrain *= 1 - dt * P.lrain_loss;
      s.rain_dam = rain_dam;
      const emig = (P.m_base + P.m_u * Math.max(0, unemp - P.u_m)) * LF;
      s.Migr += dt * (emig - P.m_ret * s.Migr);
      // investissement étranger exportateur : référence de l'attractivité, usines en construction puis en production
      if ((x.ide_endo || 0) > 0) {
        if (!s.ide_ref) s.ide_ref = [s.rerI, prem, risk];
        const arrivee = P.ide_sm * (attract - 1.0) * P.fdi * lag.GDP / pK;
        const mes = s.KFE_b / P.ide_Tb;
        s.KFE_b = s.KFE_b + dt * (arrivee - mes);
        s.KFE = s.KFE + dt * (mes - P.delta[I] * s.KFE);
        s.ide_t = s.ide_t + dt;
      }
      s.rerI = rer[I];
      s.LF = LF + dt * (P.g_LF * LF - emig - (x.lf_out || 0));
      { const u_s = s.part_us !== undefined ? s.part_us : unemp;   // découragement : chômage lissé, avec retard
        s.part_us = u_s + dt * (unemp - u_s) / (P.part_tau || 1.0);
        const dp0 = s.part_d !== undefined ? s.part_d : (P.part_d0 || 0);
        s.part_d = dp0 + dt * (P.part_beta || 0) * ((P.part_k || 0) * Math.max(0, u_s - (P.part_u0 !== undefined ? P.part_u0 : 0.16)) - dp0); }
      s.Pop *= 1 + dt * P.g_pop;
      s.NG = NG;
      const lamF0 = P.lamF0 !== undefined ? P.lamF0 : lamF;
      s.sig = sig.map((sg, j) => Math.max(sg - dt * P.sig_vmax, clip(sg + dt * P.beta_sig * (P.sig0[j] * (1 + P.sig1 * (lamF0 - lamF) / lamF0) * x.form - sg), 0, 0.9)));
      s.sig[E] = 0;
      if (s.fe_K !== undefined) {
        s.fe_K = fe.K_new; s.fe_padm = fe.padm_new; s.fe_padmC = fe.padmC_new; s.fe_d = fe.d; lag.fe_s = fe.s;
        if (fe.q !== undefined) {
          const n_l = P.fe_lag !== undefined ? P.fe_lag : 4;
          s.fe_qq = n_l > 0 ? (s.fe_qq || []).concat([fe.q]).slice(-n_l) : [];
          if (fe.q !== null && x.fe_an_ref !== undefined && x.fe_an_ref !== null && Math.floor(an + 1e-9) === x.fe_an_ref) {
            s.fe_qsum = (s.fe_qsum || [0, 0, 0, 0]).map((a, k) => a + fe.q[k]);
            s.fe_qn = (s.fe_qn || 0) + 1;
            s.fe_qref = s.fe_qsum.map((v) => v / s.fe_qn);
          }
        }
      }
      if (s.p_impC) s.p_impC = p_impC;
      if (s.loyer !== undefined && Rl) { s.loyer = loyer; s.loyer_ins = loyer_ins; }
      Object.assign(s, { cong_app: cong, div_pub: Div_pub.slice(), p, p_adm, w, wG, a, aI, e, prem, pw, pwx, pw_m, Yw, wEU, i_cb, i_base, iL, iD, iB, iFXG, iFXF, mu_c, t: an + dt, INVp: INVp_new, YDp: YDp_new });
      const FXtot = s.FXG + s.FXC + s.FXI + sum(s.FXL);
      const NPF_priv = [A, I, C, S].reduce((t, j) => t + Math.max(NP[j] - Tc[j], 0), 0);
      const BV = this.bourse(x, an, dt, NPF_priv, Pb - Tb, iB, unemp, prem, GDP, cpi, EQI, INV);
      lag.lam_prev = lag.lam;
      lag.flowM = flowM;
      Object.assign(lag, {
        YD: YDv, VAF, GIF, pi_s, dsr, dsr_agg, SC: sum(SCv) * P.tau_sc / tsc, unemp, U, lamF, lam: lam_eff, remit2, GDP, M_ann: Mann,
        TB, CAR: s.Eq_b / Math.max(sum(s.L) + s.Mort + s.CS + s.CC1, 1e-9),
        extd: (e * (FXtot + sum(s.LFX)) + s.DepRoW) / Math.max(GDP, 1e-9),
        debt: (s.B + e * FXtot) / Math.max(GDP, 1e-9),
        DE_TWh: Dm[E] / P.uE, wbar, X: Xr_tend, Y: [...Y], u_util, shortA: Dm[A] / Math.max(Y[A], 1e-9), dRes, gap_inf,
        g_land, C: Crealized, gas_share, avail, sub_gap, part_par_F: S_par_F / Math.max(mY * pw_m, 1e-12), gap_int,
      });
      lag.cover = s.Res / Math.max(Mann / 12, 1e-9);
      // réserves sans pénuries (importations rationnées cumulées depuis 2022) et nettes du service de la dette
      const M_rat = M_pen + GAS * (1 - s_en) / Math.max(s_en, 0.2);
      if (s.cum_rat === undefined) s.cum_rat = s_pen > 0 ? (P.rat_hist || 0) * M_pen / Math.max(s_pen, 1e-9) / e : 0;
      s.cum_rat += dt * M_rat / e;
      const cover_sr = (s.Res - s.cum_rat) / Math.max((Mann + M_rat / e) / 12, 1e-9);
      const DS_ext = (AMORT_L + INT_L + INT_FXG + P.i_conc * e * s.FXC + P.i_imf * e * s.FXI) / e;
      const cover_net = (s.Res - DS_ext) / Math.max(Mann / 12, 1e-9);
      histc.push(cpi); histc.shift();
      lag.infl = cpi / histc[0] - 1;
      this.verif.push({ an: an + dt, somme_capacites_financement: sum_NL, ecart_banque_centrale: NWcb_stock - NWcb_flow, ecart_PIB: GDP_exp - GDP_inc, ecart_SI });
      // onglet Réconciliation : matrice des bilans de fin de période (actif +, passif −) des sept secteurs ;
      // chaque ligne financière s'annule (actifs − passifs = 0), chaque colonne donne le patrimoine net du secteur
      {
        const Cash = s.Cash1 + s.Cash2, Dtot = s.Dep1 + s.Dep2 + sum(s.DepF) + s.DepRoW, Bb = s.B - s.B1 - s.Bcb;
        const Lent = sum(s.L), LH1 = s.Mort + s.CC1, FXp = e * (s.FXG + s.FXC + s.FXI + sum(s.FXL)), LFXe = e * sum(s.LFX);
        const Act = s.p_eq * (s.N_H + s.N_RoW);
        fl.BIL = {
          fin: [
            ["Billets et pièces", [s.Cash1, s.Cash2, 0, 0, 0, -Cash, 0]],
            ["Dépôts bancaires", [s.Dep1, s.Dep2, sum(s.DepF), -Dtot, 0, 0, s.DepRoW]],
            ["Réserves des banques à la BCT", [0, 0, 0, s.Rb, 0, -s.Rb, 0]],
            ["Refinancement net de la BCT aux banques", [0, 0, 0, -s.Adv, 0, s.Adv, 0]],
            ["Crédits aux entreprises", [0, 0, -Lent, Lent, 0, 0, 0]],
            ["Crédits aux ménages", [-LH1, -s.CS, 0, LH1 + s.CS, 0, 0, 0]],
            ["Crédit par chèque (commerçants)", [0, -s.TC_H, s.TC_H, 0, 0, 0, 0]],
            ["Titres de l'État", [s.B1, 0, 0, Bb, -s.B, s.Bcb, 0]],
            ["Dette extérieure de l'État", [0, 0, 0, 0, -FXp, 0, FXp]],
            ["Dette extérieure des entreprises", [0, 0, -LFXe, 0, 0, 0, LFXe]],
            ["Réserves de change", [0, 0, 0, 0, 0, e * s.Res, -e * s.Res]],
            ["Devises hors banques", [0, e * s.FX2, 0, 0, 0, 0, -e * s.FX2]],
            ["Actions cotées", [s.p_eq * s.N_H, 0, -Act, 0, 0, 0, s.p_eq * s.N_RoW]],
            ["Investissement direct étranger", [0, 0, -s.EqRoW, 0, 0, 0, s.EqRoW]],
          ],
          reel: [
            ["Capital productif", [0, 0, pK * sum(s.K), 0, 0, 0, 0]],
            ["Logements", [s.pKh * s.KH[0], s.pKh * s.KH[1], 0, 0, 0, 0, 0]],
            ["Équipements publics", [0, 0, 0, 0, s.pKg * s.KG, 0, 0]],
            ["Terrains", [s.p_land * s.Land_H, 0, s.p_land * s.Land_F, 0, 0, 0, 0]],
          ],
          eq_b: s.Eq_b, nwcb: s.NWcb,
        };
        fl.NLS = [NL1, NL2, NLF, NLB, NLG, NLW];
        fl.GOV = GOV_out;
        fl.PY = PY_out;
        fl.VER = this.verif[this.verif.length - 1];
      }
      Object.assign(fl, {
        Res: s.Res, cover: lag.cover, L: sum(s.L), LFX: e * sum(s.LFX), L_EP: P.theta_pub.reduce((a, t, j) => a + t * s.L[j], 0), L_EP_rep: s.repL_cum || 0, LFX_EP: e * P.theta_pub.reduce((a, t, j) => a + t * s.LFX[j], 0), Mort: s.Mort, B: s.B, FXpub: e * FXtot, FXI: e * s.FXI,
        CC1: s.CC1, p_land: s.p_land, accM: s.accM,
        TC_H: s.TC_H, CS: s.CS, chq_non_couvert: besoin_chq - s.TC_H - s.CS,
        M2: (1 - P.part_dep1_hors_m3) * s.Dep1 + s.Dep2 + sum(s.DepF) + s.Cash1 + s.Cash2, par_devises: e * s.FX2,
        mon_credit: sum(s.L) + s.Mort + s.CS + s.CC1, mon_etat: s.B - s.B1, mon_ext: e * s.Res,
        mon_autres: -(s.Eq_b + s.NWcb + s.DepRoW + P.part_dep1_hors_m3 * s.Dep1),
        Eq_b: s.Eq_b, Adv: s.Adv, Cash: s.Cash1 + s.Cash2, debt_pub_now: lag.debt, fsw: e * (s.FSW || 0) / Math.max(GDPp, 1e-9), qf: QF, dette_ep: (P.theta_pub.reduce((a, t, j) => a + t * (s.L[j] + e * s.LFX[j]), 0) + (s.AR_E || 0)) / Math.max(GDPp, 1e-9), ar_E: s.AR_E || 0, s_ar, dAR, extd_now: lag.extd, CAR_now: lag.CAR,
        M_rat, cum_rat: e * s.cum_rat, cover_sr, cover_net, s_pen,
        fe_K: s.fe_K !== undefined ? s.fe_K : 1, fe_s: fe.s, fe_d: fe.d, fe_marge: fe.marge, fe_prime: fe.prime,
        carb_part: c_f, carb_val: c_f * (P.cf_phi || 0) * spendE0, carb_rente: (1 - (P.cf_kfx || 0)) * c_f * (P.cf_phi || 0) * spendE0,
        encours_existante: e * sum(s.FXL), encours_nouvelle: e * (s.FXG + s.FXC + s.FXI), Migr: s.Migr, sig: [...s.sig],
      }, BV);
      // 19. Indicateurs de crise (Minsky, Goodwin, Keen)
      s.cr_tr += dt * (cr_ratio - s.cr_tr) / P.cr_tau;
      s.u_lis += dt * (unemp - s.u_lis);
      const [hed, spe, pon] = minskyParts(MK, P.minsky_sigma, P.minsky_mat);
      const VAFt = Math.max(sum(VAF), 1e-9);
      Object.assign(fl, {
        cr_lam: lam_eff, cr_omega: (sum(WB) + sum(SCv)) / VAFt, cr_pi: sum(NP) / VAFt,
        cr_dette: cr_ratio, cr_dette_prive: cr_ratio - cr_ep, cr_tendance: s.cr_tr, cr_gap: cr_ratio - s.cr_tr,
        mk_hedge: hed, mk_spec: spe, mk_ponzi: pon, cr_iB: iB, cr_gland: lag.g_land - lag.infl,
        cr_recap: RECAP, recap_prog: REC_P, titre_part: P.titre0 + xget("tit_add", 0), cr_ccyb: s.ccyb, cr_jubile: xget("jub_comp", 0),
        // rentabilité des banques : marge entre taux des crédits et des dépôts, rentabilité des fonds propres
        bk_marge: iL - iD, bk_net: Pb - Tb, bk_roe: (Pb - Tb) / Math.max(s.Eq_b, 1e-9),
        cr_dsrE: GOS[E] > 0 ? (INTL[E] + INTFX[E]) / Math.max(GOS[E], 1e-9) : 2.0,
        // onglet Dette privée (affichage seulement) : charge de la dette des entreprises privées et des ménages
        dp_int_ent: sum(MK.INT), dp_cf_ent: sum(MK.CF), dp_int_men: INT_M + INT_CC + i_CS * s.CS, dp_yd1: YD1,
      });
      // 20. Inflation par catégorie de ménages, inégalités, pauvreté par région (satellite)
      if (P.dist) {
        if (!s.dist) s.dist = {};
        Object.assign(fl, pasDistribution(P.dist, s.dist, pc, Crealized, s.Pop, lamF, (sum(NI) + U) / LF, cpi, infl_now,
          xget("dist_g_enc", P.dist.g_enc), dt, an + dt, prem, lag.cover, e, pw[A], xget("dist_penurie_add", 0),
          s.fe_K !== undefined ? fe.s : null, w_l > 0 ? loyer : null, w_l > 0 ? loyer_ins : null, w_l,
          SECT.va, SECT.va_adm, GDP, xget("reg_loc", 0), xget("reg_deconc", 0), Math.max(0, xget("pereq", 0)), FUND, [xget("pole_no_A", 0), xget("pole_no_I", 0)], [0.7 * LIB.x, 0.3 * LIB.x + LIB.btp, LIB.rem]));
      }
      if (P.dist) lag.s_pen = (P.pen_core === undefined || P.pen_core) ? fl.dist_penurie : penCal;
      if (P.dist) lag.cong = fl.dist_reg_cong;
      lag.cr_gap = cr_ratio - s.cr_tr; lag.ponzi = pon; lag.g_land_r = lag.g_land - lag.infl; lag.RECAP = RECAP;
      return fl;
    }

    // règles de prévention des crises (actives à partir de an_regles si le scénario les demande)
    regles(x, an) {
      const P = this.P, s = this.s, lag = this.lag;
      if (an < P.an_regles - 1e-9) return x;
      const g = (k, d) => (lag[k] !== undefined && lag[k] !== null ? lag[k] : d);
      if ((x.regle_ccyb || 0) > 0) {
        if (g("ponzi", 0) > P.ccyb_rel || g("RECAP", 0) > 0) s.ccyb = 0;
        else s.ccyb = P.ccyb_max * clip((g("cr_gap", 0) - P.ccyb_lo) / (P.ccyb_hi - P.ccyb_lo), 0, 1);
        x.CAR_T_add = (x.CAR_T_add || 0) + s.ccyb;
        x.rationing_off = false;
      }
      if ((x.regle_ltv || 0) > 0) {
        const f = clip((g("g_land_r", 0) - P.ltv_seuil) / P.ltv_plage, 0, 1);
        x.ltv_mult = 1 - P.ltv_coupe * f;
        x.cc_relax = (x.cc_relax || 0) - 0.3 * f;
      }
      if ((x.regle_reserves || 0) > 0) x.cov_T_add = (x.cov_T_add || 0) + P.cov_T_regle;
      if ((x.regle_budget || 0) > 0) {
        x.gc_on = 1; x.gc_bct = 0;
        const frein = clip((lag.debt - P.frein_lo) / (P.frein_hi - P.frein_lo), 0, 1);
        x.fc_mult = lag.unemp > s.u_lis + 0.0025 ? 0 : P.frein_fc * frein;
      }
      if ((x.regle_jubile || 0) > 0) {
        if (s.jub_fait === 0 && (g("ponzi", 0) > P.jub_seuil || g("RECAP", 0) > 0)) { s.jub_fait = 1; s.jub_debut = an; }
        if (s.jub_debut >= 0 && an < s.jub_debut + 1 - 1e-9) {
          const w = z();
          for (const j of [A, I, C, S]) w[j] = P.jub_frac * s.L[j];
          const w0 = x.wo_extra || z();
          x.wo_extra = w0.map((v, j) => v + w[j]);
          x.jub_comp = sum(w);
        }
      }
      return x;
    }

    // Bourse de Tunis (BVMT) : bénéfices des sociétés cotées, valeur fondamentale, cours (TUNINDEX = indice de
    // rentabilité, dividendes réinvestis), détenteurs
    bourse(x, an, dt, NPF_priv, PNb, iB, unemp, prem, GDP, cpi, EQI, INV) {
      const P = this.P, s = this.s, lag = this.lag;
      const xget = (k, d) => (x[k] !== undefined ? x[k] : d);
      const M2_new = (1 - P.part_dep1_hors_m3) * s.Dep1 + s.Dep2 + sum(s.DepF) + s.Cash1 + s.Cash2;
      if (lag.M2 !== undefined && lag.M2 !== null && dt > 0) {
        const liq_brut = (M2_new / lag.M2 - 1) / dt - (GDP / lag.GDP - 1) / dt;
        s.liq += dt * P.eq_beta_liq * (liq_brut - s.liq);
      }
      lag.M2 = M2_new;
      const p_old = s.p_eq;
      const MC_old = p_old * s.N_eq;
      const rdt = P.eq_payout * s.E_Ls / MC_old;
      const k_obs = Math.round((an - P.an0) / P.dt);
      const obs = P.tunindex_obs;
      const passe = k_obs < obs.length && xget("bourse_observee", 1.0) > 0;
      const E_mod = Math.max(P.sL_F * NPF_priv + P.sL_B * Math.max(PNb, 0), P.E_L_min);
      s.E_ms += dt * P.eq_beta_E * (E_mod - s.E_ms);
      if (k_obs === obs.length - 4) s.sc_E = s.E_Ls / Math.max(s.E_ms, 1e-9);
      let E_L;
      if (passe) {
        const serie = P.benef_obs;
        E_L = serie[Math.min(Math.floor(an + 1e-9) - P.an0, serie.length - 1)];
      } else {
        E_L = (s.sc_E !== null && s.sc_E !== undefined ? s.sc_E : 1.0) * E_mod;
      }
      s.E_Ls += dt * P.eq_beta_E * (E_L - s.E_Ls);
      const dk_taux = iB - P.eq_iB0, dk_chomage = P.eq_au * (unemp - P.eq_u0), dk_change = P.eq_apar * (prem - P.eq_prem0);
      const dk_liquidite = -P.eq_aliq * s.liq;
      const dk = dk_taux + dk_chomage + dk_change + dk_liquidite + xget("erp_add", 0.0);
      const PER_f = xget("per_long", P.PER_long) * Math.exp(-P.per_ak * dk);
      const MC_f = PER_f * s.E_Ls;
      if (passe) {
        const I_prev = k_obs > 0 ? obs[k_obs - 1] : P.tunindex0;
        s.p_eq = p_old * (obs[k_obs] / I_prev) / (1 + dt * rdt);
        s.TRI = obs[k_obs];
        s.G_eq = Math.log(s.p_eq * s.N_eq / MC_f);
      } else {
        s.G_eq *= Math.pow(0.5, dt / Math.max(xget("eq_demi_vie", P.eq_demi_vie), 0.1));
        const cible = MC_f * Math.exp(s.G_eq) / s.N_eq;
        s.p_eq = Math.exp(Math.log(p_old) + dt * P.eq_lambda * (Math.log(cible) - Math.log(p_old)));
        s.TRI *= (s.p_eq / p_old) * (1 + dt * rdt);
      }
      s.N_eq += dt * EQI / p_old;
      s.N_H += dt * EQI / p_old;
      const MC = s.p_eq * s.N_eq;
      const inv_priv = [A, I, C, S].reduce((t, j) => t + Math.max(INV[j], 0), 0);
      return {
        tunindex: s.TRI, tunindex_reel: s.TRI / cpi, cap_bvmt: MC, bv_cap_pib: MC / Math.max(GDP, 1e-9),
        bv_per: MC / s.E_Ls, bv_per_fond: PER_f, bv_euphorie: s.G_eq, bv_benefices: s.E_Ls,
        bv_dividendes: P.eq_payout * s.E_Ls, bv_rendement: P.eq_payout * s.E_Ls / MC,
        bv_levees: EQI, bv_part_invest: EQI / Math.max(inv_priv, 1e-9),
        bv_pf_menages: s.p_eq * s.N_H, bv_pf_etrangers: s.p_eq * s.N_RoW, bv_pf_etat: s.p_eq * (s.N_eq - s.N_H - s.N_RoW),
        bv_plus_values: s.N_H * (s.p_eq - p_old) / Math.max(dt, 1e-9),
        bv_effet_richesse: P.alpha_eq * (s.p_eq - 1.0) * s.N_H,
        bv_liq: s.liq, bv_dk: dk, bv_dk_taux: dk_taux, bv_dk_chomage: dk_chomage, bv_dk_change: dk_change,
        bv_dk_liquidite: dk_liquidite,
      };
    }
  }

  // chocs aléatoires (simulations de Monte-Carlo), identiques au Python (même générateur, même ordre de tirage)
  function mulberry32(graine) {
    let a = graine >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), a | 1) >>> 0;
      t = (((t + (Math.imul(t ^ (t >>> 7), t | 61) >>> 0)) >>> 0) ^ t) >>> 0;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function tirerChocs(c, graine, anDebut, anFin, dt = 0.25) {
    const u = mulberry32(graine);
    const zz = () => { const u1 = Math.max(u(), 1e-12), u2 = u(); return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2); };
    const n = Math.round((anFin - anDebut) / dt);
    let lt = 0, jt = 0, le = 0, rt = 0, ss = 0, gw = 0, rf = 1;
    const out = [];
    for (let k = 0; k < n; k++) {
      const z_rain = zz(), z_tour = zz(), u_tour = u(), z_en = zz(), z_rw = zz(), u_ss = u(), z_gw = zz();
      if (k % 4 === 0) rf = Math.exp(c.rain_sd * z_rain - 0.5 * c.rain_sd * c.rain_sd);
      lt = c.tour_rho * lt + c.tour_sd * z_tour;
      jt = Math.max(-0.6, jt * c.tour_dec + (u_tour < c.tour_p ? c.tour_saut : 0));
      const le_n = c.en_rho * le + c.en_sd * z_en;
      const oil_add = (le_n - le) / dt;
      le = le_n;
      rt = c.rw_rho * rt + c.rw_sd * z_rw;
      ss = ss * c.ss_dec + (u_ss < c.ss_p ? c.ss_saut : 0);
      gw = c.gw_rho * gw + c.gw_sd * z_gw;
      out.push({ rain: rf, tour: Math.exp(lt + jt), gas: Math.exp(le), oil: oil_add, rw: rt, ss, gw });
    }
    return out;
  }
  function exoAleatoire(c, base, graine, anDebut = 2027, anFin = 2037) {
    const ch = tirerChocs(c, graine, anDebut, anFin);
    const trim = !!base.trimestriel;
    const f = (an) => {
      const d = { ...base(trim ? an : Math.floor(an + 1e-9)) };
      const k = Math.floor((an - anDebut) / 0.25 + 1e-6);
      if (an < anDebut - 1e-9 || k >= ch.length) return d;
      const q = ch[k];
      d.rain *= q.rain; d.tour *= q.tour; d.gas_idx *= q.gas; d.carb_idx = (d.carb_idx !== undefined ? d.carb_idx : 1.0) * q.gas; d.oil_g = (d.oil_g || 0) + q.oil;
      d.r_w += q.rw; d.risk_add = (d.risk_add || 0) + q.ss; d.g_w += q.gw;
      return d;
    };
    f.trimestriel = true;
    return f;
  }
  // ---------------------------------------------------------------- crises
  // Événements de crise par trimestre (mêmes définitions dans le simulateur et dans crises_mc.js)
  const CRISES = {
    change: { lib: "Crise de change", def: "réserves < 2 mois, prime parallèle > 30 %, énergie rationnée de plus de 5 % ou financement d'urgence" },
    bancaire: { lib: "Crise bancaire (Minsky)", def: "recapitalisation publique des banques ou plus de 30 % de la dette des entreprises en profil Ponzi" },
    recession: { lib: "Récession", def: "PIB réel des quatre derniers trimestres en baisse de plus de 1 % sur un an" },
    inflation: { lib: "Flambée des prix", def: "inflation sur un an supérieure à 15 %" },
    souveraine: { lib: "Tension souveraine", def: "dette publique supérieure à 110 % du PIB" },
  };
  function evenementsCrise(H) {
    return H.map((h, i) => ({
      an: h.an,
      change: h.cover < 2 || h.prem > 0.30 || h.s_en < 0.95 || h.EM > 0,
      bancaire: h.RECAP > 0 || h.mk_ponzi > 0.30,
      recession: i >= 7 && (H[i].GDPr + H[i - 1].GDPr + H[i - 2].GDPr + H[i - 3].GDPr) / (H[i - 4].GDPr + H[i - 5].GDPr + H[i - 6].GDPr + H[i - 7].GDPr) - 1 < -0.01,
      inflation: h.infl > 0.15,
      souveraine: h.debt_pub_now > 1.10,
    }));
  }
  // Résumé d'une trajectoire pour les simulations de Monte-Carlo
  function resumeTrajectoire(H, anDebut = 2027, anFin = 2031) {
    const ev = evenementsCrise(H);
    const fen = (a1) => {
      const o = { toute: false };
      for (const k of Object.keys(CRISES)) o[k] = false;
      ev.forEach((e) => { if (e.an > anDebut + 1e-9 && e.an <= a1 + 1 + 1e-9) for (const k of Object.keys(CRISES)) if (e[k]) { o[k] = true; o.toute = true; } });
      return o;
    };
    const parAn = {};
    for (const h of H) (parAn[Math.floor(h.an - 1e-6)] = parAn[Math.floor(h.an - 1e-6)] || []).push(h);
    const moy = (q, f) => q.reduce((t, h) => t + f(h), 0) / q.length;
    const an = {};
    for (const y of Object.keys(parAn).map(Number)) {
      const q = parAn[y], qp = parAn[y - 1];
      if (q.length < 4) continue;
      an[y] = {
        croissance: qp && qp.length === 4 ? 100 * (moy(q, h => h.GDPr) / moy(qp, h => h.GDPr) - 1) : NaN,
        chomage: 100 * moy(q, h => h.unemp), reserves: q[3].cover, inflation: 100 * q[3].infl,
        dette: 100 * q[3].debt_pub_now, ponzi: 100 * q[3].mk_ponzi,
      };
    }
    const ys = Object.keys(an).map(Number).filter(y => y >= anDebut && y <= anFin);
    const fut = H.filter(h => h.an > anDebut + 1e-9 && h.an <= anFin + 1 + 1e-9);
    return {
      c3: fen(anDebut + 2), c5: fen(anFin), an,
      croissance: ys.reduce((t, y) => t + an[y].croissance, 0) / ys.length,
      chomage: an[anFin].chomage, dette: an[anFin].dette,
      reserves_min: Math.min(...fut.map(h => h.cover)), prime_max: 100 * Math.max(...fut.map(h => h.prem)),
    };
  }
  const api = { Modele, makeScenarios, exoAleatoire, tirerChocs, CRISES, evenementsCrise, resumeTrajectoire, A, I, E, C, S, O, M, NB };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.MOSAIC = api;
})(typeof self !== "undefined" ? self : this);
