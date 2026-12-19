# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
MOSAIC-K 2031 : variante du modèle où le chèque post-daté ne sert plus du tout de crédit.

Pourquoi une variante. Dans le modèle principal (modele.py), la loi de 2024 sur le chèque ne supprime que 60 %
du crédit par chèque aux ménages, dont un quart est remplacé : l'encours visé reste à 55 % de son niveau
d'avant la loi, comme si le chèque post-daté continuait de financer la consommation. La loi interdit en fait
cet usage. Ici :
  1. le crédit par chèque aux ménages s'éteint entièrement en 2025 (tc_cut = 1, tc_repl = 0) ;
  2. le crédit fournisseur par chèque entre entreprises disparaît sans compensation implicite ;
  3. le besoin de crédit ainsi laissé ouvert n'est couvert que par des crédits formels, comptabilisés comme tels
     dans le bilan des banques : microfinance, crédit bancaire à la consommation et paiement fractionné pour les
     ménages ; découvert, escompte et affacturage pour les entreprises. Ces crédits portent un taux, des pertes,
     et consomment des fonds propres bancaires ;
  4. l'horizon est ramené à 2024-2031.

Trois régimes de substitution :
  - « substitution observée » (régime de référence de la variante) : 25 % du besoin, ce qu'indiquent la hausse
    des découverts (+0,8 Md) et de la microfinance (+0,4 Md) entre 2024 et 2025 ;
  - « sans substitut » : borne basse, aucun crédit formel ne prend le relais ;
  - « remèdes » (à partir de 2027) : fonds de garantie couvrant la moitié des pertes, baisse de 2 points de la
    marge, paiement fractionné bancaire réglementé, affacturage et effets de commerce électroniques pour les PME,
    qui portent la couverture du besoin des ménages à 70 % et permettent de rattraper la moitié de
    l'investissement que les PME avaient différé en 2025.

Usage : python modele_2031.py   (écrit resultats_2031.csv et loi_cheque_2031.png)
"""
import os
import numpy as np
import modele as m

ICI = os.path.dirname(os.path.abspath(__file__))
AN_FIN = 2031

# paramètres qui changent par rapport au modèle principal
PARAMETRES_LOI = dict(tc_cut=1.0, tc_repl=0.0, an1=AN_FIN + 1)

# régimes de substitution : clé exogène -> liste de (année de début, valeur), en escalier
REGIMES = {
    "observee": dict(cs_part=[(2025, 0.25)], sub_F=[(2025, 0.25)]),
    "sans": dict(cs_part=[(2025, 0.0)], sub_F=[(2025, 0.0)]),
    "remedes": dict(cs_part=[(2025, 0.25), (2027, 0.70)], sub_F=[(2025, 0.25)],
                    s_cs_add=[(2027, -0.02)], gar_cs=[(2027, 0.5)],
                    rattrapage_F=[(2027, 0.5), (2028, 0.0)]),
}

SCENARIOS_LOI = {
    "loi_sans_substitut": ("reference", "sans", "Loi stricte : aucun crédit de substitution"),
    "loi_remedes": ("reference", "remedes", "Loi stricte + remèdes (dès 2027)"),
    "double_remedes": ("double", "remedes", "Double choc + remèdes au crédit"),
}
SCENARIOS = dict(m.SCENARIOS)
SCENARIOS["reference"] = "Référence (loi stricte, substitution observée)"
SCENARIOS.update({k: v[2] for k, v in SCENARIOS_LOI.items()})


def valeur_regime(regime, cle, an):
    v = 0.0
    for debut, val in REGIMES[regime].get(cle, []):
        if an >= debut:
            v = val
    return v


def appliquer_regime(d, an, regime):
    d = dict(d)
    for cle in REGIMES[regime]:
        d[cle] = valeur_regime(regime, cle, an)
    return d


def scenario(nom):
    base, regime = (SCENARIOS_LOI[nom][0], SCENARIOS_LOI[nom][1]) if nom in SCENARIOS_LOI else (nom, "observee")
    f0 = m.scenario(base)

    def f(an):
        return appliquer_regime(f0(an), int(np.floor(an + 1e-9)), regime)
    f.trimestriel = f0.trimestriel
    return f


def parametres():
    P = m.parametres()
    P.update(PARAMETRES_LOI)
    return P


def modele(nom="reference"):
    return m.MosaicK(P=parametres(), exo=scenario(nom))


# ------------------------------------------------------------------------------------------------
def annuel(H, f, mode="moy"):
    """Agrège les trimestres en années civiles (moyenne des flux annualisés ou valeur de fin d'année)."""
    out = {}
    for h in H:
        an = int(np.floor(h["an"] - 1e-9))
        out.setdefault(an, []).append(f(h))
    return {a: (float(np.mean(v)) if mode == "moy" else float(v[-1])) for a, v in sorted(out.items())}


def croissance(H):
    g = annuel(H, lambda h: h["GDPr"])
    return {a: g[a] / g[a - 1] - 1 for a in g if a - 1 in g}


INDIC = [
    ("Croissance du PIB réel (%)", lambda H: {a: 100 * v for a, v in croissance(H).items()}),
    ("Chômage (%)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["unemp"]).items()}),
    ("Inflation (%)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["infl"], "fin").items()}),
    ("Consommation des ménages modestes (Md TND)", lambda H: annuel(H, lambda h: h["C"][1])),
    ("Crédit par chèque aux ménages (Md TND, fin d'année)", lambda H: annuel(H, lambda h: h["CHQ"]["cheque"], "fin")),
    ("Crédit formel de substitution (Md TND, fin d'année)", lambda H: annuel(H, lambda h: h["CHQ"]["formel"], "fin")),
    ("Besoin de crédit non couvert (Md TND, fin d'année)", lambda H: annuel(H, lambda h: h["CHQ"]["non_couvert"], "fin")),
    ("Taux du crédit de substitution (%)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["CHQ"]["i_CS"]).items()}),
    ("Garantie publique versée (Md TND)", lambda H: annuel(H, lambda h: h["CHQ"]["garantie"])),
    ("Ratio de solvabilité des banques (%)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["CAR"], "fin").items()}),
    ("Investissement des entreprises (Md TND)", lambda H: annuel(H, lambda h: float(np.sum(h["INV"])))),
    ("Déficit public (% PIB)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["DEF"] / h["GDP"]).items()}),
    ("Dette publique (% PIB)", lambda H: {a: 100 * v for a, v in annuel(H, lambda h: h["debt_pub_now"], "fin").items()}),
    ("Réserves (mois d'importations)", lambda H: annuel(H, lambda h: h["cover"], "fin")),
    ("Billets en circulation (Md TND)", lambda H: annuel(H, lambda h: h["Cash"], "fin")),
]


def simuler_tout(noms=None):
    noms = noms or list(SCENARIOS)
    R = {}
    for nom in noms:
        M = modele(nom)
        H = M.simuler()
        ecart = max(max(abs(v["somme_capacites_financement"]), abs(v["ecart_banque_centrale"]),
                        abs(v["ecart_PIB"]), abs(v["ecart_epargne_invest"])) for v in M.verif)
        R[nom] = dict(H=H, ecart=ecart)
    return R


def ancien_traitement():
    """Référence du modèle principal (chèque encore à 55 % de son encours), ramenée à 2031, pour comparaison."""
    P = m.parametres(); P["an1"] = AN_FIN + 1
    return m.MosaicK(P=P, exo=m.scenario("reference")).simuler()


def graphique(R):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ans = list(range(2024, AN_FIN + 1))
    COUL = {"ancien_traitement": "#9a9a9a", "loi_sans_substitut": "#b5452f", "reference": "#2f5f8a", "loi_remedes": "#5d7a12"}
    LIB = {"ancien_traitement": "Modèle principal (chèque encore crédit)", "loi_sans_substitut": "Loi stricte, sans substitut",
           "reference": "Loi stricte, substitution observée (25 %)", "loi_remedes": "Loi stricte + remèdes dès 2027"}
    fig, ax = plt.subplots(2, 2, figsize=(13, 8.2))
    a = ax[0, 0]
    for nom in COUL:
        H = R[nom]["H"]
        tot = annuel(H, lambda h: h["CHQ"]["cheque"] + h["CHQ"]["formel"], "fin")
        a.plot(ans, [tot[y] for y in ans], color=COUL[nom], lw=2, label=LIB[nom])
    bes = annuel(R["reference"]["H"], lambda h: h["CHQ"]["besoin"], "fin")
    a.plot(ans, [bes[y] for y in ans], color="#444", lw=1, ls="--", label="Besoin d'avant la loi (indexé sur le PIB)")
    a.set_title("Crédit à la consommation des ménages modestes\n(chèque + crédit formel), Md TND, fin d'année", fontsize=11, loc="left")
    a.set_ylim(0, 3.1); a.legend(fontsize=8, frameon=False, loc="upper left")
    a = ax[0, 1]
    for nom in COUL:
        g = croissance(R[nom]["H"])
        a.plot(ans[1:], [100 * g[y] for y in ans[1:]], color=COUL[nom], lw=2, marker="o", ms=3)
    a.set_title("Croissance du PIB réel, %", fontsize=11, loc="left")
    base = R["ancien_traitement"]["H"]
    for k, (titre, f) in enumerate([("Consommation des ménages modestes :\nécart au modèle principal, Md TND", lambda h: h["C"][1]),
                                    ("Investissement des entreprises :\nécart au modèle principal, Md TND", lambda h: float(np.sum(h["INV"])))]):
        a = ax[1, k]; b0 = annuel(base, f)
        for nom in ["loi_sans_substitut", "reference", "loi_remedes"]:
            v = annuel(R[nom]["H"], f)
            a.plot(ans, [v[y] - b0[y] for y in ans], color=COUL[nom], lw=2, marker="o", ms=3)
        a.axhline(0, color="#999", lw=0.8)
        a.set_title(titre, fontsize=11, loc="left")
    for a in ax.flat:
        a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.25); a.set_xticks(ans)
    fig.suptitle("MOSAIC-K 2031 : la loi sur le chèque appliquée strictement", fontsize=13, x=0.01, ha="left", weight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(ICI, "loi_cheque_2031.png"), dpi=130)


if __name__ == "__main__":
    import csv
    R = simuler_tout()
    R["ancien_traitement"] = dict(H=ancien_traitement(), ecart=float("nan"))
    libelles = dict(SCENARIOS, ancien_traitement="Modèle principal : chèque post-daté encore utilisé comme crédit")
    with open(os.path.join(ICI, "resultats_2031.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "libelle", "indicateur"] + list(range(2024, AN_FIN + 1)))
        for nom, r in R.items():
            for lib, fn in INDIC:
                v = fn(r["H"])
                w.writerow([nom, libelles[nom], lib] + [("%.3f" % v[a]).replace(".", ",") if a in v else "" for a in range(2024, AN_FIN + 1)])
    graphique(R)
    for nom in ["ancien_traitement", "loi_sans_substitut", "reference", "loi_remedes"]:
        g = croissance(R[nom]["H"]); u = annuel(R[nom]["H"], lambda h: h["unemp"])
        print("%-20s croissance 2025 %.2f %%  2026 %.2f %%  moy. 2025-31 %.2f %%  chômage 2031 %.1f %%  cohérence %.1e" % (
            nom, 100 * g[2025], 100 * g[2026], 100 * np.mean([g[a] for a in range(2025, AN_FIN + 1)]), 100 * u[AN_FIN], R[nom]["ecart"]))
