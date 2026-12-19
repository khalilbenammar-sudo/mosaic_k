# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Crises dans MOSAIC-K 2031 : diagrammes de phase (Goodwin, Keen, contrainte extérieure, dette publique),
profils de Minsky, carte de chaleur des vulnérabilités, et résultats des simulations de Monte-Carlo
(app/crises_mc.js → resultats_crises.json).

Usage : python crises.py   → crises_diagnostic.png, crises_prevention.png, resultats_crises.csv
"""
import csv
import json
import os
import numpy as np
import modele as m
import modele_2031 as v

ICI = os.path.dirname(os.path.abspath(__file__))
SC = [("reference", "Référence", "#2f5f8a"), ("double", "Double choc", "#b5452f"),
      ("monetaire_severe", "Choc monétaire sévère", "#7a3fa0"), ("minsky", "Boom du crédit (Minsky)", "#5d7a12")]

# Seuils d'alerte (orange, rouge) ; sens +1 : alerte quand l'indicateur monte, −1 quand il baisse.
# Mêmes seuils que l'onglet « Crises » du simulateur.
FAMILLES = [
    ("Dette privée (Minsky)", [
        ("Écart du crédit privé à sa tendance (points de PIB)", lambda h: 100 * h["CRISE"]["cr_gap"], 2, 10, 1),
        ("Dette des entreprises en profil Ponzi (%)", lambda h: 100 * h["CRISE"]["ponzi"], 20, 30, 1),
        ("Fonds propres des banques (% des crédits)", lambda h: 100 * h["CAR_now"], 10, 8, -1)]),
    ("Change et réserves", [
        ("Réserves (mois d'importations)", lambda h: h["cover"], 4, 3, -1),
        ("Prime du marché parallèle (%)", lambda h: 100 * h["prem"], 15, 25, 1)]),
    ("Dette souveraine", [
        ("Dette publique (% du PIB)", lambda h: 100 * h["debt_pub_now"], 90, 100, 1)]),
    ("Bulles d'actifs", [
        ("Surcote boursière (%)", lambda h: 100 * (np.exp(h["BVMT"]["euphorie"]) - 1), 15, 30, 1),
        ("Hausse réelle des prix de l'immobilier (%)", lambda h: 100 * h["CRISE"]["g_land_reel"], 3, 6, 1)]),
    ("Prix et salaires", [
        ("Inflation (%)", lambda h: 100 * h["infl"], 8, 12, 1)]),
    ("Ressources physiques", [
        ("Énergie importée servie (%)", lambda h: 100 * h["KEEN"]["s_en"], 99, 95, -1),
        ("Déficit en eau (%)", lambda h: 100 * h["water_gap"], 10, 20, 1)]),
]


def score(val, orange, rouge, sens):
    """0 (vert) sous le seuil orange, de 0,5 (seuil orange) à 1 (seuil rouge et au-delà)."""
    x, o, r = sens * val, sens * orange, sens * rouge
    if x < o:
        return 0.0
    return min(1.0, 0.5 + 0.5 * (x - o) / (r - o))


def fin_annee(H):
    return {int(round(h["an"])) - 1: h for h in H if abs(h["an"] % 1) < 1e-9}


def main():
    R = {sc: v.modele(sc).simuler() for sc, _, _ in SC}
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    # ------------------------------------------------------------ diagnostic
    fig = plt.figure(figsize=(19, 10.5))
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.05], hspace=0.38, wspace=0.42)
    diag = [
        ("Cycle de Goodwin", "Taux d'emploi (%)", "Part des salaires dans la VA formelle (%)",
         lambda h: 100 * h["CRISE"]["lam"], lambda h: 100 * h["CRISE"]["omega"]),
        ("Diagramme de Keen", "Dette privée (% du PIB)", "Part des profits nets (%)",
         lambda h: 100 * h["CRISE"]["dette_privee"], lambda h: 100 * h["CRISE"]["pi_agg"]),
        ("Contrainte extérieure", "Réserves (mois d'importations)", "Prime du marché parallèle (%)",
         lambda h: h["cover"], lambda h: 100 * h["prem"]),
        ("Dette publique", "Dette publique (% du PIB)", "Taux des bons du Trésor (%)",
         lambda h: 100 * h["debt_pub_now"], lambda h: 100 * h["CRISE"]["iB"]),
    ]
    for k, (titre, lx, ly, fx, fy) in enumerate(diag):
        ax = fig.add_subplot(gs[0, k])
        for sc, lib, col in SC:
            H = [h for h in R[sc] if h["an"] > 2024.2]
            xs, ys = [fx(h) for h in H], [fy(h) for h in H]
            ax.plot(xs, ys, color=col, lw=1.6, label=lib)
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-3], ys[-3]),
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=1.4))
            ax.scatter([xs[0]], [ys[0]], color=col, s=14, zorder=3)
        if k == 2:
            ax.axvspan(0, 3, color="#b5452f", alpha=0.07); ax.axhspan(25, 60, color="#b5452f", alpha=0.07)
            ax.set_xlim(left=max(0, ax.get_xlim()[0])); ax.set_ylim(top=max(ax.get_ylim()[1], 40))
        ax.set_title(titre, loc="left", fontsize=11, weight="bold")
        ax.set_xlabel(lx, fontsize=9); ax.set_ylabel(ly, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.2)
        if k == 0:
            ax.legend(fontsize=8, frameon=False)
    # profils de Minsky (boom du crédit)
    ax = fig.add_subplot(gs[1, 0])
    H = R["minsky"]; t = [h["an"] for h in H]
    hed = [100 * h["CRISE"]["hedge"] for h in H]; spe = [100 * h["CRISE"]["speculatif"] for h in H]
    pon = [100 * h["CRISE"]["ponzi"] for h in H]
    ax.stackplot(t, pon, spe, hed, colors=["#b5452f", "#e0b04f", "#7fa67a"], labels=["Ponzi", "Spéculatif", "Couvert"])
    ax.plot([h["an"] for h in R["reference"]], [100 * h["CRISE"]["ponzi"] for h in R["reference"]], color="black",
            lw=1.2, ls="--", label="Ponzi, référence")
    ax.set_ylim(0, 100); ax.set_title("Profils de Minsky de la dette des entreprises\n(boom du crédit)", loc="left",
                                     fontsize=11, weight="bold")
    ax.set_ylabel("% de la dette des entreprises privées", fontsize=9); ax.legend(fontsize=8, frameon=True, loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    # cartes de chaleur
    cmap = ListedColormap(["#cfe3c8", "#f2d27a", "#e07b5f"])
    for k, sc in enumerate(["reference", "double", "minsky"]):
        ax = fig.add_subplot(gs[1, k + 1])
        A = fin_annee(R[sc]); ans = [a for a in sorted(A) if 2024 <= a <= 2031]
        M = np.zeros((len(FAMILLES), len(ans)))
        for i, (_, inds) in enumerate(FAMILLES):
            for j, a in enumerate(ans):
                M[i, j] = max(score(f(A[a]), o, r, s_) for _, f, o, r, s_ in inds)
        ax.imshow(np.digitize(M, [0.5, 1.0 - 1e-9]), cmap=cmap, vmin=0, vmax=2, aspect="auto")
        ax.set_xticks(range(len(ans))); ax.set_xticklabels([str(a) for a in ans], fontsize=8)
        ax.set_yticks(range(len(FAMILLES)))
        ax.set_yticklabels([f for f, _ in FAMILLES] if k == 0 else [], fontsize=8.5)
        ax.set_title("Vulnérabilités : " + dict((a, b) for a, b, _ in SC)[sc], loc="left", fontsize=11, weight="bold")
        for s_ in ax.spines.values():
            s_.set_visible(False)
    fig.suptitle("MOSAIC-K 2031 : où mènent les dynamiques de Goodwin, Keen et Minsky", fontsize=13, weight="bold",
                 x=0.01, ha="left")
    fig.savefig(os.path.join(ICI, "crises_diagnostic.png"), dpi=120, bbox_inches="tight")

    # ------------------------------------------------------------ prévention (Monte-Carlo)
    MC = json.load(open(os.path.join(ICI, "resultats_crises.json"), encoding="utf-8"))
    N, FIN = MC["N"], MC["fin"]
    RR = MC["resultats"]
    regles = [("aucune", "Aucune règle"), ("ccyb", "Coussin contracyclique"), ("ltv", "Crédit immobilier encadré"),
              ("reserves", "Réserves renforcées"), ("budget", "Règle budgétaire"), ("jubile", "Allègement de dette"),
              ("reserves_budget", "Réserves + budget"), ("toutes", "Toutes les règles")]
    fig, axs = plt.subplots(1, 4, figsize=(18, 4.8), gridspec_kw=dict(width_ratios=[1, 1, 1.25, 1.25]))
    ans = list(range(2027, FIN + 1))
    for k, (ind, titre, unite) in enumerate([("croissance", "Croissance du PIB réel, double choc", "%"),
                                             ("reserves", "Réserves de change, double choc", "mois d'importations")]):
        ax = axs[k]
        for nom, col in [("aucune", "#b5452f"), ("toutes", "#2f5f8a")]:
            ev = RR["double"][nom]["eventail"][ind]
            lo = [ev[str(a)][0] for a in ans]; me = [ev[str(a)][1] for a in ans]; hi = [ev[str(a)][2] for a in ans]
            ax.fill_between(ans, lo, hi, color=col, alpha=0.15)
            ax.plot(ans, me, color=col, lw=2, label=("Sans règle" if nom == "aucune" else "Toutes les règles") + " (médiane, 10e-90e centiles)")
        ax.set_title(titre, loc="left", fontsize=11, weight="bold"); ax.set_ylabel(unite, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.2); ax.legend(fontsize=7.5, frameon=False)
    for k, sc in enumerate(["reference", "double"]):
        ax = axs[2 + k]
        noms = [lib for _, lib in regles]
        y = np.arange(len(regles))
        for j, (typ, col, lib) in enumerate([("recession", "#8a6d1f", "Récession"), ("change", "#b5452f", "Crise de change"),
                                             ("souveraine", "#7a3fa0", "Tension souveraine")]):
            ax.barh(y + (j - 1) * 0.26, [100 * RR[sc][n]["p5"][typ] for n, _ in regles], height=0.26, color=col, label=lib)
        ax.set_yticks(y); ax.set_yticklabels(noms if k == 0 else [], fontsize=8.5); ax.invert_yaxis()
        ax.set_xlabel("probabilité 2027-%d (%%)" % FIN, fontsize=9)
        ax.set_title(("Référence" if sc == "reference" else "Double choc") + " : probabilité de crise par règle",
                     loc="left", fontsize=11, weight="bold")
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", alpha=0.2)
        if k == 0:
            ax.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("Prévention des crises : %d tirages de chocs aléatoires par configuration (2027-%d)" % (N, FIN),
                 fontsize=13, weight="bold", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "crises_prevention.png"), dpi=120, bbox_inches="tight")

    with open(os.path.join(ICI, "resultats_crises.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "regle", "P(crise) 2027-2029", "P(crise) 2027-%d" % FIN, "change", "bancaire",
                    "recession", "inflation", "souveraine", "croissance moyenne", "chomage %d" % FIN, "dette %d" % FIN])
        for sc, rr in RR.items():
            for n, r in rr.items():
                w.writerow([sc, n] + [("%.3f" % x).replace(".", ",") for x in
                                      [r["p3"]["toute"], r["p5"]["toute"], r["p5"]["change"], r["p5"]["bancaire"],
                                       r["p5"]["recession"], r["p5"]["inflation"], r["p5"]["souveraine"],
                                       r["croissance"], r["chomage"], r["dette"]]])
    # résumé console
    for sc, _, _ in SC:
        A = fin_annee(R[sc])
        print(sc, " | ".join("%d %s" % (a, "".join("RO-"[0 if s_ >= 1 - 1e-9 else 1 if s_ >= 0.5 else 2] for s_ in [
            max(score(f(A[a]), o, r, se) for _, f, o, r, se in inds) for _, inds in FAMILLES])) for a in range(2024, 2032)))


if __name__ == "__main__":
    main()
