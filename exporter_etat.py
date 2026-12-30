# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Exporte le modèle calé sur 2024 (paramètres, stocks et retards initiaux, tranches de dette extérieure)
dans app/etat_initial.json, que l'application web lit pour simuler en temps réel.
Exporte aussi app/reference_python.json : des trajectoires de contrôle pour vérifier que le moteur
JavaScript reproduit le modèle Python.

Usage : python exporter_etat.py [--2031]   (à relancer après toute modification des données ou du calage)
"""
import json
import os
import numpy as np
import modele as m
import donnees_tunisie as dt
import restitution as rst

ICI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ICI, "app")


def _js(o):
    if isinstance(o, np.ndarray):
        return [_js(v) for v in o.tolist()]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, dict):
        return {str(k): _js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_js(v) for v in o]
    return o


def etat_initial(variante=None):
    M = m.MosaicK() if variante is None else variante.modele("reference")
    P = {k: v for k, v in M.P.items() if not callable(v)}
    return dict(
        P=_js(P), s=_js(M.s), lag=_js(M.lag), tranches=_js(M.tranches),
        D0_WG=float(M.D0["WG"]),
        donnees=dict(credit_cheque_menages=dt.v("credit_cheque_menages"),
                     credit_cheque_entreprises=dt.v("credit_cheque_entreprises"),
                     transferts_bdp=dt.v("transferts_bdp"), TND_USD_2024=dt.TND_USD_2024,
                     pib_2024=dt.v("pib")),
        scenarios=(m.SCENARIOS if variante is None else variante.SCENARIOS), scandales=_js(m.SCANDALES), reformes=_js({k: {c: v for c, v in p.items() if c != "libelle"} for k, p in m.REFORMES.items()}), fiscalite_programme=_js(m.FISCALITE_PROGRAMME), pereq_programme=float(getattr(m, "PEREQ_PROGRAMME", 0.0)), fonds_reg_programme=float(getattr(m, "FONDS_REG_PROGRAMME", 0.0)), banques_programme=_js(getattr(m, "BANQUES_PROGRAMME", None)), non_echelonnes=list(m.NON_ECHELONNES), rendement_ig=_js(m.RENDEMENT_IG), k_cash=_js(m.K_CASH), calage_2526=_js(m.CALAGE_2526), alim_dom=_js(getattr(m, "ALIM_DOM", {"apres": 0.0})),
        categories_dette=m.dx.CATEGORIES, chocs=m.CHOCS,
        jeunes=dict(rapport_cotes=dt.RAPPORT_COTES_JEUNES, obs=[list(o) for o in dt.CHOMAGE_JEUNES_OBS]),
        qf_ref={str(k): v for k, v in m.QF_REF.items()}, qf_debut=min(m.QF_REF), qf_fin=str(max(m.QF_REF)),
        fx_mult_ref={str(k): v for k, v in m.FX_MULT_REF.items()}, passifs_ep=m.PASSIFS_EP_HORS_MODELE, passifs_ep_tiers=m.PASSIFS_EP_TIERS, e_obs_ref={str(k): v for k, v in m.E_OBS_REF.items()},
        inegalites=_js(m._dist.pour_simulateur()),
        sexe={k: rst.CLES[k] for k in ("part_femmes", "part_femmes_actifs", "chomage_femmes_2024", "part_hommes_15plus",
                                       "taux_activite_2024", "part_femmes_agri_reelle",
                                       "travailleuses_services_non_declarees")},
        **({} if variante is None else dict(loi_cheque=dict(
            regimes=_js(variante.REGIMES), scenarios={k: [v[0], v[1]] for k, v in variante.SCENARIOS_LOI.items()}))),
    )


CONTROLE = ["GDP", "GDPr", "unemp", "infl", "e", "CA", "DEF", "subsidy", "prem", "cpi", "i_cb", "avail"]


def trajectoires_controle(variante=None):
    out = {}
    for sc in (m.SCENARIOS if variante is None else variante.SCENARIOS):
        H = (m.MosaicK(exo=m.scenario(sc)) if variante is None else variante.modele(sc)).simuler()
        out[sc] = {k: [float(h[k]) for h in H] for k in CONTROLE}
        out[sc]["Res"] = [float(h["Res"]) for h in H]
        out[sc]["debt_pub_now"] = [float(h["debt_pub_now"]) for h in H]
        out[sc]["tunindex"] = [float(h["BVMT"]["tunindex"]) for h in H]
        out[sc]["cap_bvmt"] = [float(h["BVMT"]["cap"]) for h in H]
        out[sc]["mk_ponzi"] = [float(h["CRISE"]["ponzi"]) for h in H]
        out[sc]["cr_gap"] = [float(h["CRISE"]["cr_gap"]) for h in H]
        for k_js, k_py in (("dist_gini", "gini"), ("dist_gini_reel", "gini_reel"), ("dist_pov", "pov"),
                           ("dist_pov_q1", "pov_q1"), ("dist_s8020", "s80s20")):
            out[sc][k_js] = [float(h["DIST"][k_py]) for h in H]
        out[sc]["dist_infl_Q1"] = [float(h["DIST"]["infl"][0]) for h in H]
        out[sc]["dist_pov_CO"] = [float(h["DIST"]["pov_r"][4]) for h in H]
        out[sc]["dist_pov_SE"] = [float(h["DIST"]["pov_r"][5]) for h in H]
        out[sc]["dist_reg_cong"] = [float(h["DIST"]["reg_cong"]) for h in H]
        out[sc]["dist_pov_SO"] = [float(h["DIST"]["pov_r"][6]) for h in H]
        out[sc]["dist_pov_NO"] = [float(h["DIST"]["pov_r"][2]) for h in H]
        out[sc]["INV_priv"] = [float(h["INV_priv"]) for h in H]
        for k_js, k_py in (("dist_pov_v", "pov_v"), ("dist_gini_v", "gini_v"), ("dist_penurie", "penurie"),
                           ("dist_m_subst", "m_subst")):
            out[sc][k_js] = [float(h["DIST"][k_py]) for h in H]
    # contrôle des règles de prévention et des chocs aléatoires : toutes les règles actives, graines 7 et 11
    REGLES = dict(regle_ccyb=1.0, regle_ltv=1.0, regle_reserves=1.0, regle_budget=1.0, regle_jubile=1.0)
    for base_nom, graine in (("reference", 7), ("minsky", 11)):
        base = m.scenario(base_nom) if variante is None else variante.scenario(base_nom)

        def f_reg(an, base=base):
            d = dict(base(an)); d.update(REGLES); return d
        f_reg.trimestriel = base.trimestriel
        P = None if variante is None else variante.parametres()
        an1 = (m.parametres() if variante is None else P)["an1"]
        exo = m.exo_aleatoire(f_reg, graine, 2027.0, an1)
        H = (m.MosaicK(exo=exo) if P is None else m.MosaicK(P=P, exo=exo)).simuler()
        cle = "__alea_%s_%d" % (base_nom, graine)
        out[cle] = {k: [float(h[k]) for h in H] for k in CONTROLE}
        out[cle]["mk_ponzi"] = [float(h["CRISE"]["ponzi"]) for h in H]
        out[cle]["cr_gap"] = [float(h["CRISE"]["cr_gap"]) for h in H]
        out[cle]["cr_ccyb"] = [float(h["CRISE"]["ccyb"]) for h in H]
        out[cle]["cr_jubile"] = [float(h["CRISE"]["jubile"]) for h in H]
    return out


if __name__ == "__main__":
    import sys
    os.makedirs(APP, exist_ok=True)
    if "--2031" in sys.argv:          # variante « loi stricte sur le chèque », horizon 2031
        import modele_2031 as v
        suffixe = "_2031"
    else:
        v, suffixe = None, ""
    with open(os.path.join(APP, "etat_initial%s.json" % suffixe), "w", encoding="utf-8") as f:
        json.dump(etat_initial(v), f, ensure_ascii=False)
    with open(os.path.join(APP, "reference_python%s.json" % suffixe), "w", encoding="utf-8") as f:
        json.dump(trajectoires_controle(v), f)
    print("app/etat_initial%s.json et app/reference_python%s.json écrits" % (suffixe, suffixe))
