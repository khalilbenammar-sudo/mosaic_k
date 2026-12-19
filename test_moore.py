# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Test de la causalité monétaire de Basil Moore sur données tunisiennes (tests de Granger).

Deux lectures s'opposent :
  - monétariste (« verticaliste ») : la banque centrale fixe la masse monétaire ; la monnaie précède le crédit
    et cause l'inflation ;
  - Moore (« horizontaliste », monnaie endogène) : les crédits font les dépôts ; le crédit précède la monnaie,
    l'inflation et les coûts précèdent le crédit et la monnaie, et la monnaie ne cause pas l'inflation.

Séries annuelles 1990-2024 :
  - masse monétaire au sens large : FMI (IFS) en % du PIB, 1990-2020 (Banque mondiale FM.LBL.BMNY.GD.ZS),
    prolongée en 2021-2024 par les taux de croissance du FMI (Regional Economic Outlook, via FRED TUNFMBPCHPT) ;
  - crédit au secteur privé (% PIB, WDI) × PIB nominal (WDI) : estimation.py ;
  - inflation (IPC, WDI) : estimation.py ;
  - salaire nominal par actif occupé = part du travail (PWT) × PIB / emploi, 1993-2021 : estimation.py.

Le test : x « cause au sens de Granger » y si les valeurs passées de x améliorent la prévision de y, une fois
connues les valeurs passées de y (test F de nullité des coefficients des retards de x). Des muettes 2011 et 2020
neutralisent la révolution et la pandémie. Écrit test_moore.json et test_moore.png.

Usage : python test_moore.py
"""
import json
import os

import numpy as np
from scipy import stats

import estimation as est

ICI = os.path.dirname(os.path.abspath(__file__))
ANNEES = est.ANNEES                       # 1990-2024

# masse monétaire au sens large, % du PIB (FMI IFS via Banque mondiale), 1990-2020
M_PIB = [51.50, 48.99, 46.58, 46.21, 46.30, 45.76, 46.39, 44.91, 43.76, 47.46, 50.09, 54.97, 54.68, 53.27,
         52.48, 54.11, 55.35, 57.58, 58.87, 62.58, 62.05, 66.38, 65.76, 65.27, 65.30, 65.42, 66.61, 69.67,
         67.56, 68.85, 79.58]
# croissance de la masse monétaire au sens large (%), FMI, 2021-2024
G_M_FMI = {2021: 8.6970174991, 2022: 9.1200938007, 2023: 8.9535387286, 2024: 10.4162037762}
# même série FMI 2001-2020, pour contrôler la cohérence des deux sources
G_M_FMI_CONTROLE = {2001: 11.3085, 2002: 3.1006, 2003: 4.7360, 2004: 8.1640, 2005: 11.1625, 2006: 11.7618,
                    2007: 13.3836, 2008: 13.3379, 2009: 12.8628, 2010: 11.7606, 2011: 9.5710, 2012: 8.0718,
                    2013: 6.2466, 2014: 7.9381, 2015: 5.4042, 2016: 8.0480, 2017: 11.9726, 2018: 7.0951,
                    2019: 10.9523, 2020: 10.2878}


def series():
    pib = est.S["pib"] / 1e9                                         # Md TND
    M = np.full(len(ANNEES), np.nan)
    M[:31] = np.array(M_PIB) / 100 * pib[:31]
    for a, g in G_M_FMI.items():
        k = a - 1990
        M[k] = M[k - 1] * (1 + g / 100)
    C = est.S["credit"] / 100 * pib
    emploi = est.S["lf"] * (1 - est.S["u"] / 100)
    W = est.S["labsh"] * est.S["pib"] / emploi
    g = lambda x: np.r_[np.nan, 100 * np.diff(np.log(x))]
    return dict(monnaie=g(M), credit=g(C), inflation=est.S["pi"].copy(), salaires=g(W)), M, C


def adf(y, retards=1):
    """Test de Dickey-Fuller augmenté avec constante : statistique t (valeur critique 5 % ≈ −2,96 pour n ≈ 30)."""
    y = y[~np.isnan(y)]
    dy = np.diff(y)
    X = [np.ones(len(dy) - retards), y[retards:-1]] + [dy[retards - k - 1:len(dy) - k - 1] for k in range(retards)]
    X = np.column_stack(X)
    z = dy[retards:]
    b, *_ = np.linalg.lstsq(X, z, rcond=None)
    e = z - X @ b
    s2 = e @ e / (len(z) - X.shape[1])
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return float(b[1] / se)


def granger(S, cause, effet, p=1, controles=()):
    """Test F : les retards de `cause` expliquent-ils `effet`, à retards de `effet` et contrôles donnés ?"""
    y = S[effet]
    lignes = [t for t in range(p, len(ANNEES)) if not np.isnan(y[t])
              and all(not np.isnan(S[v][t - k]) for v in (cause, effet) + tuple(controles) for k in range(1, p + 1))]
    t = np.array(lignes)
    an = ANNEES[t]
    base = [np.ones(len(t)), (an == 2011).astype(float), (an == 2020).astype(float)]
    base += [S[effet][t - k] for k in range(1, p + 1)]
    for v in controles:
        base += [S[v][t - k] for k in range(1, p + 1)]
    Xr = np.column_stack(base)
    Xu = np.column_stack(base + [S[cause][t - k] for k in range(1, p + 1)])
    z = y[t]
    rss = lambda X: float(np.sum((z - X @ np.linalg.lstsq(X, z, rcond=None)[0]) ** 2))
    rr, ru = rss(Xr), rss(Xu)
    ddl = len(z) - Xu.shape[1]
    F = ((rr - ru) / p) / (ru / ddl)
    bu = np.linalg.lstsq(Xu, z, rcond=None)[0]
    return dict(cause=cause, effet=effet, retards=p, controles=list(controles), n=int(len(z)),
                periode=f"{an[0]}-{an[-1]}", F=float(F), p_valeur=float(1 - stats.f.cdf(F, p, ddl)),
                somme_coef=float(np.sum(bu[-p:])))


PAIRES = [("credit", "monnaie"), ("monnaie", "credit"),
          ("inflation", "monnaie"), ("monnaie", "inflation"),
          ("inflation", "credit"), ("credit", "inflation"),
          ("salaires", "monnaie"), ("monnaie", "salaires"),
          ("salaires", "credit"), ("salaires", "inflation")]


def main():
    S, M, C = series()
    # cohérence des deux sources de masse monétaire (2001-2020)
    ecart = [abs(S["monnaie"][a - 1990] - g) for a, g in G_M_FMI_CONTROLE.items()]
    res = dict(stationnarite={k: adf(v) for k, v in S.items()},
               coherence_sources_monnaie=dict(ecart_moyen_points=float(np.mean(ecart)),
                                              correlation=float(np.corrcoef([S["monnaie"][a - 1990] for a in G_M_FMI_CONTROLE],
                                                                            list(G_M_FMI_CONTROLE.values()))[0, 1])),
               tests=[])
    for p in (1, 2):
        for c, e in PAIRES:
            res["tests"].append(granger(S, c, e, p))
    # test central à trois variables : la monnaie cause-t-elle l'inflation une fois le crédit pris en compte ?
    for p in (1, 2):
        res["tests"].append(granger(S, "monnaie", "inflation", p, controles=("credit",)))
        res["tests"].append(granger(S, "credit", "monnaie", p, controles=("inflation",)))
    res["series"] = {k: [None if np.isnan(x) else float(x) for x in v] for k, v in S.items()}
    res["annees"] = [int(a) for a in ANNEES]
    json.dump(res, open(os.path.join(ICI, "test_moore.json"), "w"), ensure_ascii=False, indent=1)

    print("Stationnarité (ADF, valeur critique 5 % ≈ −2,96) :",
          {k: round(v, 2) for k, v in res["stationnarite"].items()})
    print("Cohérence des sources de monnaie 2001-2020 : écart moyen %.1f pt, corrélation %.2f" % (
        res["coherence_sources_monnaie"]["ecart_moyen_points"], res["coherence_sources_monnaie"]["correlation"]))
    print("\n%-10s → %-10s %-3s %-12s %-10s %3s %6s %7s %7s" % ("cause", "effet", "p", "contrôle", "période", "n", "F", "p-val", "Σcoef"))
    for r in res["tests"]:
        print("%-10s → %-10s %-3d %-12s %-10s %3d %6.2f %7.3f %7.2f %s" % (
            r["cause"], r["effet"], r["retards"], ",".join(r["controles"]) or "-", r["periode"], r["n"], r["F"],
            r["p_valeur"], r["somme_coef"], "**" if r["p_valeur"] < 0.05 else ("*" if r["p_valeur"] < 0.10 else "")))
    graphique(S)
    return res


def graphique(S):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for k, lib, col in [("credit", "Crédit au secteur privé", "#b5452f"), ("monnaie", "Masse monétaire (M2)", "#2f5f8a"),
                        ("inflation", "Inflation", "#5d7a12"), ("salaires", "Salaire nominal par actif occupé", "#9a6a00")]:
        ax.plot(ANNEES, S[k], color=col, lw=2 if k != "salaires" else 1.3, label=lib, ls="-" if k != "salaires" else "--")
    ax.axhline(0, color="#999", lw=0.8)
    ax.set_title("Tunisie : croissance du crédit, de la monnaie, des salaires et inflation (%)", loc="left", fontsize=12)
    ax.legend(frameon=False, fontsize=9, ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "test_moore.png"), dpi=125)


if __name__ == "__main__":
    main()
