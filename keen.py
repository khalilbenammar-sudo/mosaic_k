# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Les idées de Steve Keen dans MOSAIC-K : résultats et graphique (keen.png, resultats_keen.csv).

1. le crédit nouveau fait partie de la demande (impulsion du crédit et chômage) ;
2. le déficit financé par la BCT crée de la monnaie sans évincer le crédit privé ;
3. l'énergie importée, payée en devises, contraint la production ;
4. les prix de l'immobilier suivent l'accélération du crédit immobilier ;
5. Phillips à trois facteurs (dans les équations de salaire) ;
6. décomposition de l'inflation à la Kalecki ;
7. austérité contre État contracyclique.

Usage : python keen.py
"""
import csv
import os

import numpy as np

import modele as m

ICI = os.path.dirname(os.path.abspath(__file__))
FIN = 2036


def par_an(H):
    out = {}
    for h in H:
        out.setdefault(int(np.floor(h["an"] - 1e-9)), []).append(h)
    return {a: q for a, q in out.items() if len(q) == 4}


def moy(q, f):
    return float(np.mean([f(h) for h in q]))


def indicateurs(H):
    A = par_an(H)
    ans = sorted(A)
    r = {a: {} for a in ans}
    for k, a in enumerate(ans):
        q = A[a]
        gdp = moy(q, lambda h: h["GDP"])
        r[a]["croissance"] = 100 * (moy(q, lambda h: h["GDPr"]) / moy(A[ans[k - 1]], lambda h: h["GDPr"]) - 1) if k else np.nan
        r[a]["chomage"] = 100 * q[-1]["unemp"]
        r[a]["inflation"] = 100 * q[-1]["infl"]
        r[a]["credit_pib"] = 100 * moy(q, lambda h: h["KEEN"]["credit_flux"]) / gdp
        r[a]["fiat_pib"] = 100 * moy(q, lambda h: h["KEEN"]["fiat"]) / gdp
        r[a]["deficit_pib"] = 100 * moy(q, lambda h: h["DEF"]) / gdp
        r[a]["dette_pub"] = 100 * q[-1]["debt_pub_now"]
        r[a]["reserves_mois"] = q[-1]["cover"]
        r[a]["change"] = q[-1]["e"]
        r[a]["energie_servie"] = 100 * moy(q, lambda h: h["KEEN"]["s_en"])
        r[a]["prix_immo"] = q[-1]["KEEN"]["p_land"]
        r[a]["credit_conso"] = q[-1]["KEEN"]["CC1"]
        r[a]["transferts_cc_pib"] = 100 * moy(q, lambda h: h["KEEN"]["SB_cc"]) / gdp
        r[a]["impulsion_credit"] = r[a]["credit_pib"] - r[ans[k - 1]]["credit_pib"] if k else np.nan
        if k:   # décomposition de Kalecki (inflation en moyenne annuelle)
            p = A[ans[k - 1]]
            cpi1, cpi2 = moy(p, lambda h: h["cpi"]), moy(q, lambda h: h["cpi"])
            dom = moy(p, lambda h: h["KEEN"]["cpi_dom"]) / cpi1
            w = lambda qq: moy(qq, lambda h: h["KEEN"]["WB_F"]) / moy(qq, lambda h: h["KEEN"]["NF"])
            pr = lambda qq: moy(qq, lambda h: h["KEEN"]["VAF_reel"]) / moy(qq, lambda h: h["KEEN"]["NF"])
            mk = lambda qq: moy(qq, lambda h: h["KEEN"]["VAF_nom"]) / moy(qq, lambda h: h["KEEN"]["WB_F"])
            d = dict(salaires=dom * np.log(w(q) / w(p)), productivite=-dom * np.log(pr(q) / pr(p)),
                     marges=dom * np.log(mk(q) / mk(p)),
                     importes=(moy(q, lambda h: h["KEEN"]["cpi_imp"]) - moy(p, lambda h: h["KEEN"]["cpi_imp"])) / cpi1)
            d["autres"] = (cpi2 / cpi1 - 1) - sum(d.values())
            r[a]["infl_moy"] = 100 * (cpi2 / cpi1 - 1)
            for kk, v in d.items():
                r[a]["k_" + kk] = 100 * v
    base = r[ans[0]]["prix_immo"]
    for a in ans:
        r[a]["prix_immo"] = 100 * r[a]["prix_immo"] / base
    return r


SCEN = ["reference", "minsky", "sans_financement_bct", "austerite", "contracyclique",
        "monetaire_severe", "double", "double_austerite", "double_contracyclique"]


def main():
    R = {sc: indicateurs(m.MosaicK(exo=m.scenario(sc)).simuler()) for sc in SCEN}
    cles = [k for k in R["reference"][2025]]
    with open(os.path.join(ICI, "resultats_keen.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "libelle", "indicateur"] + list(range(2024, FIN + 1)))
        for sc in SCEN:
            for k in cles:
                w.writerow([sc, m.SCENARIOS[sc], k] + [("%.3f" % R[sc][a][k]).replace(".", ",")
                                                       if a in R[sc] and k in R[sc][a] and np.isfinite(R[sc][a][k]) else ""
                                                       for a in range(2024, FIN + 1)])
    graphique(R)
    ans = range(2025, FIN + 1)
    for sc in SCEN:
        r = R[sc]
        print("%-24s croissance %.2f %% | chômage 2031 %.1f %% | inflation 2036 %.1f %% | dette 2036 %.0f %% | "
              "change 2036 %.2f | énergie servie min %.0f %%" % (
                  sc, np.mean([r[a]["croissance"] for a in ans]), r[2031]["chomage"], r[FIN]["inflation"],
                  r[FIN]["dette_pub"], r[FIN]["change"], min(r[a]["energie_servie"] for a in ans)))
    imp = [(R["reference"][a]["impulsion_credit"], R["reference"][a]["croissance"]) for a in ans]
    print("Kalecki 2026 (référence) :", {k: round(R["reference"][2026][k], 2) for k in R["reference"][2026] if k.startswith("k_") or k == "infl_moy"})
    return R


def graphique(R):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ans = list(range(2025, FIN + 1))
    fig, ax = plt.subplots(2, 3, figsize=(16, 9))
    C = {"reference": "#2f5f8a", "minsky": "#b5452f", "austerite": "#9a6a00", "contracyclique": "#5d7a12",
         "sans_financement_bct": "#888888", "double": "#2f5f8a", "double_austerite": "#9a6a00",
         "double_contracyclique": "#5d7a12", "monetaire_severe": "#7a3fa0"}
    # 1. impulsion du crédit et croissance (référence et boom du crédit)
    a = ax[0, 0]
    for sc in ["reference", "minsky"]:
        a.plot(ans, [R[sc][y]["credit_pib"] for y in ans], color=C[sc], lw=2, label=m.SCENARIOS[sc] + " : crédit nouveau")
        a.plot(ans, [R[sc][y]["croissance"] for y in ans], color=C[sc], lw=1.2, ls="--", label=m.SCENARIOS[sc] + " : croissance")
    a.set_title("1. Crédit nouveau (% PIB) et croissance (%)", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False)
    # 2. création monétaire par le déficit
    a = ax[0, 1]
    for sc in ["reference", "sans_financement_bct", "contracyclique"]:
        a.plot(ans, [R[sc][y]["fiat_pib"] for y in ans], color=C[sc], lw=2, label=m.SCENARIOS[sc])
    a.set_title("2. Monnaie créée par le financement BCT (% PIB)", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False)
    # 3. énergie importée servie (choc sévère)
    a = ax[0, 2]
    for sc in ["monetaire_severe", "double", "double_contracyclique"]:
        a.plot(ans, [R[sc][y]["energie_servie"] for y in ans], color=C[sc], lw=2, label=m.SCENARIOS[sc])
    a.set_title("3. Énergie importée servie (% des besoins)", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False)
    # 4. prix de l'immobilier
    a = ax[1, 0]
    for sc in ["reference", "minsky"]:
        a.plot(ans, [R[sc][y]["prix_immo"] for y in ans], color=C[sc], lw=2, label=m.SCENARIOS[sc])
    a.set_title("4. Prix de l'immobilier (2024 = 100)", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False)
    # 6. Kalecki (référence)
    a = ax[1, 1]
    parts = [("k_salaires", "Salaires", "#2f5f8a"), ("k_productivite", "Productivité", "#7fa7c9"),
             ("k_marges", "Marges", "#b5452f"), ("k_importes", "Prix importés", "#9a6a00"),
             ("k_autres", "Autres", "#bbbbbb")]
    pos = np.zeros(len(ans)); neg = np.zeros(len(ans))
    for k, lib, col in parts:
        v = np.array([R["reference"][y][k] for y in ans])
        a.bar(ans, np.where(v > 0, v, 0), bottom=pos, color=col, label=lib)
        a.bar(ans, np.where(v < 0, v, 0), bottom=neg, color=col)
        pos += np.where(v > 0, v, 0); neg += np.where(v < 0, v, 0)
    a.plot(ans, [R["reference"][y]["infl_moy"] for y in ans], color="black", lw=1.5, marker="o", ms=3, label="Inflation")
    a.axhline(0, color="#666", lw=0.8)
    a.set_title("6. Inflation décomposée à la Kalecki (référence, points)", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False, ncol=2)
    # 7. austérité contre État contracyclique (avec le double choc)
    a = ax[1, 2]
    for sc in ["double", "double_austerite", "double_contracyclique"]:
        a.plot(ans, [R[sc][y]["chomage"] for y in ans], color=C[sc], lw=2, label=m.SCENARIOS[sc])
    a.set_title("7. Chômage (%) après le double choc : trois politiques", loc="left", fontsize=11)
    a.legend(fontsize=7.5, frameon=False)
    for a in ax.flat:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=0.25)
    fig.suptitle("MOSAIC-K : les idées de Steve Keen appliquées à la Tunisie", fontsize=13, weight="bold", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "keen.png"), dpi=125)


def marche_parallele():
    """Le marché parallèle des devises, variable d'ajustement du marché des changes (marche_parallele.png)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    SC = [("reference", "#2f5f8a"), ("monetaire_severe", "#7a3fa0"), ("double", "#b5452f"),
          ("double_contracyclique", "#5d7a12")]
    R = {}
    for sc, _ in SC:
        A = par_an(m.MosaicK(exo=m.scenario(sc)).simuler())
        R[sc] = {a: dict(prime=100 * q[-1]["PAR"]["prime"], part=100 * moy(q, lambda h: h["PAR"]["part_transferts"]),
                         fuite=moy(q, lambda h: h["PAR"]["fuite_reserves"]), couverture=q[-1]["cover"])
                 for a, q in A.items()}
    ans = list(range(2025, FIN + 1))
    fig, ax = plt.subplots(1, 4, figsize=(17, 4.4))
    for k, (cle, titre) in enumerate([("couverture", "Réserves officielles (mois d'importations)"),
                                      ("prime", "Prime du marché parallèle (%)"),
                                      ("part", "Part des transferts détournée (%)"),
                                      ("fuite", "Devises captées hors des banques (Md TND)")]):
        a = ax[k]
        for sc, col in SC:
            a.plot(ans, [R[sc][y][cle] for y in ans], color=col, lw=2, label=m.SCENARIOS[sc])
        a.set_title(titre, loc="left", fontsize=10.5)
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=0.25)
    ax[0].legend(fontsize=7.5, frameon=False)
    fig.suptitle("Quand les réserves manquent, le marché parallèle s'ajuste : la prime monte et capte les transferts",
                 fontsize=12, weight="bold", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "marche_parallele.png"), dpi=125)
    return R


if __name__ == "__main__":
    main()
    R = marche_parallele()
    for sc in R:
        pic = max(R[sc], key=lambda a: R[sc][a]["prime"])
        print("%-22s prime max %.1f %% (%d) | part détournée max %.0f %% | devises captées max %.1f Md" % (
            sc, R[sc][pic]["prime"], pic, max(v["part"] for v in R[sc].values()), max(v["fuite"] for v in R[sc].values())))
