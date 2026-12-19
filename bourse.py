# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
La Bourse de Tunis (BVMT) dans MOSAIC-K : prévisions du TUNINDEX par scénario, sensibilité aux hypothèses
de valorisation, et contribution de la Bourse à l'économie (effet richesse, financement des entreprises).

Usage : python bourse.py   → bourse.png, resultats_bourse.csv
"""
import csv
import os
import numpy as np
import modele as m

ICI = os.path.dirname(os.path.abspath(__file__))
FIN = 2036
SC = [("reference", "#2f5f8a"), ("double", "#b5452f"), ("monetaire_severe", "#7a3fa0"),
      ("austerite", "#8a6d1f"), ("double_contracyclique", "#5d7a12"), ("minsky", "#6b7780")]


def fin_annee(H, cle):
    """Valeur de fin d'année (dernier trimestre de l'année)."""
    return {int(round(h["an"])) - 1: h["BVMT"][cle] for h in H if abs(h["an"] % 1) < 1e-9}


def moy_annee(H, f):
    out = {}
    for h in H:
        a = int(np.floor(h["an"] - 1e-9))
        out.setdefault(a, []).append(f(h))
    return {a: float(np.mean(v)) for a, v in out.items()}


def simuler(sc, P=None, exo_mod=None):
    exo = m.scenario(sc)
    if exo_mod:
        f0 = exo

        def exo(an):
            d = dict(f0(an)); d.update(exo_mod); return d
        exo.trimestriel = f0.trimestriel
    return m.MosaicK(P=P, exo=exo).simuler() if P else m.MosaicK(exo=exo).simuler()


def contribution():
    """Économie avec et sans les canaux boursiers (effet richesse et levées de capitaux)."""
    H1 = simuler("reference")
    mod = m.MosaicK(exo=m.scenario("reference"))
    mod0 = m.MosaicK(exo=m.scenario("reference"))
    mod0.P["alpha_eq"] = 0.0
    mod0.P["eq_iss0"] = 0.0
    # sans effet richesse, la consommation de départ doit rester calée : on compense par alpha1
    W = mod.P["alpha_eq"] * mod.s["p_eq"] * mod.s["N_H"]
    mod0.P["alpha1"][0] += W / mod.lag["YD"][0]
    H0 = mod0.simuler()
    g = lambda H: moy_annee(H, lambda h: h["GDPr"])
    c = lambda H: moy_annee(H, lambda h: h["C"][0] + h["C"][1])
    L = lambda H: {int(round(h["an"])) - 1: h["L"] for h in H if abs(h["an"] % 1) < 1e-9}
    return dict(pib=g(H1), pib0=g(H0), conso=c(H1), conso0=c(H0), credit=L(H1), credit0=L(H0), H1=H1)


def main():
    R = {sc: simuler(sc) for sc, _ in SC}
    sens = {
        "PER d'équilibre 10": simuler("reference", exo_mod=dict(per_long=10.0)),
        "PER d'équilibre 14": simuler("reference", exo_mod=dict(per_long=14.0)),
        "Demi-vie 1 an": simuler("reference", exo_mod=dict(eq_demi_vie=1.0)),
        "Demi-vie 6 ans": simuler("reference", exo_mod=dict(eq_demi_vie=6.0)),
        "Prime de risque +1 pt": simuler("reference", exo_mod=dict(erp_add=0.01)),
    }
    C = contribution()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ans = list(range(2024, FIN + 1))
    obs = {2023: 8751, 2024: 9954, 2025: 13450, 2026: 19751}
    fig, ax = plt.subplots(1, 4, figsize=(18, 4.6))
    for sc, col in SC:
        idx = fin_annee(R[sc], "tunindex")
        ax[0].plot([2023] + ans, [8751] + [idx[a] for a in ans], color=col, lw=2 if sc == "reference" else 1.5,
                   label=m.SCENARIOS[sc])
        reel = fin_annee(R[sc], "tunindex_reel")
        ax[1].plot(ans, [reel[a] for a in ans], color=col, lw=2 if sc == "reference" else 1.5)
        per = fin_annee(R[sc], "per")
        ax[2].plot(ans, [per[a] for a in ans], color=col, lw=2 if sc == "reference" else 1.5)
    ax[0].scatter(list(obs), list(obs.values()), color="black", zorder=5, s=18, label="Observé")
    pf = fin_annee(R["reference"], "per_fond")
    ax[2].plot(ans, [pf[a] for a in ans], color="#2f5f8a", ls="--", lw=1.3, label="PER fondamental (référence)")
    ax[2].legend(fontsize=7.5, frameon=False)
    for nom, H in sens.items():
        idx = fin_annee(H, "tunindex")
        ax[3].plot(ans, [idx[a] for a in ans], lw=1.3, label=nom)
    idx = fin_annee(R["reference"], "tunindex")
    ax[3].plot(ans, [idx[a] for a in ans], color="#2f5f8a", lw=2.2, label="Référence (PER 12, demi-vie 3 ans)")
    ax[3].legend(fontsize=7.5, frameon=False)
    for a_, t in zip(ax, ["TUNINDEX nominal (fin d'année)", "TUNINDEX réel (prix de début 2024)",
                          "PER du marché (cours / bénéfices)", "Référence : sensibilité aux hypothèses"]):
        a_.set_title(t, loc="left", fontsize=10.5)
        a_.spines[["top", "right"]].set_visible(False)
        a_.grid(axis="y", alpha=0.25)
    ax[0].legend(fontsize=7.5, frameon=False)
    fig.suptitle("Bourse de Tunis : le TUNINDEX observé jusqu'en 2026, puis projeté par MOSAIC-K",
                 fontsize=12, weight="bold", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "bourse.png"), dpi=125)

    with open(os.path.join(ICI, "resultats_bourse.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "indicateur"] + ans)
        for sc, _ in SC:
            for cle, lib in [("tunindex", "TUNINDEX fin d'année"), ("tunindex_reel", "TUNINDEX réel"),
                             ("cap", "Capitalisation (Md TND)"), ("cap_pib", "Capitalisation / PIB"),
                             ("per", "PER"), ("per_fond", "PER fondamental"), ("benefices", "Bénéfices cotés (Md)"),
                             ("dividendes", "Dividendes (Md)"), ("levees", "Levées de capitaux (Md/an)")]:
                v = fin_annee(R[sc], cle)
                w.writerow([sc, lib] + [("%.4f" % v[a]).replace(".", ",") for a in ans])
        for nom, H in sens.items():
            v = fin_annee(H, "tunindex")
            w.writerow([nom, "TUNINDEX fin d'année"] + [("%.1f" % v[a]).replace(".", ",") for a in ans])

    # résumé
    for sc, _ in SC:
        idx = fin_annee(R[sc], "tunindex"); reel = fin_annee(R[sc], "tunindex_reel"); per = fin_annee(R[sc], "per")
        cap = fin_annee(R[sc], "cap_pib")
        mn = min(range(2027, FIN + 1), key=lambda a: idx[a])
        print("%-24s fin 2027 %6.0f | 2028 %6.0f | 2030 %6.0f | 2036 %6.0f | réel 2036 %6.0f | PER 2036 %4.1f | cap/PIB 2036 %4.1f %% | creux %d %6.0f" % (
            sc, idx[2027], idx[2028], idx[2030], idx[2036], reel[2036], per[2036], 100 * cap[2036], mn, idx[mn]))
    for nom, H in sens.items():
        idx = fin_annee(H, "tunindex")
        print("%-24s fin 2027 %6.0f | 2028 %6.0f | 2030 %6.0f | 2036 %6.0f" % (nom, idx[2027], idx[2028], idx[2030], idx[2036]))
    H = C["H1"]
    b = {a: [h["BVMT"] for h in H if int(np.floor(h["an"] - 1e-9)) == a] for a in range(2024, FIN + 1)}
    for a in [2024, 2025, 2026, 2027, 2030, 2036]:
        q = b[a]
        print("%d : PIB réel %+.2f %% sans Bourse | conso %+.2f Md | effet richesse %+.2f Md | levées %.2f Md (%.2f %% de l'inv. privé) | "
              "dividendes %.2f Md | plus-values %.1f Md | crédit entreprises %+.2f Md" % (
                  a, 100 * (C["pib"][a] / C["pib0"][a] - 1), C["conso"][a] - C["conso0"][a],
                  np.mean([x["effet_richesse_variation"] for x in q]), np.mean([x["levees"] for x in q]),
                  100 * np.mean([x["part_invest"] for x in q]), np.mean([x["dividendes"] for x in q]),
                  np.mean([x["plus_values_menages"] for x in q]), C["credit"][a] - C["credit0"][a]))


if __name__ == "__main__":
    main()
