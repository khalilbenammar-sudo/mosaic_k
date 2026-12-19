# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Programme d'ensemble (décembre 2026) : toutes les mesures retenues prises ensemble.

Écrit :
- resultats_reformes.csv : trajectoires 2027-2036 de la référence et des trois variantes du programme ;
- resultats_reformes_contributions.csv : apport de chaque bloc et de chaque thème (variante centrale, méthode
  « tout sauf un » : écart entre le programme complet et le programme sans ce bloc) ;
- reformes.png : figure de synthèse.

Usage : python programme.py
"""
import csv
from pathlib import Path

import numpy as np

import modele as m

ICI = Path(__file__).resolve().parent
ANS = list(range(2027, 2037))

# thèmes du classeur (onglet « Thèmes ») ; la fiscalité est un bloc à part dans le modèle
THEMES = {
    "1. Énergie et mines": ["phosphate", "energie", "nucleaire", "etap"],
    "2. Logistique, transports et industrie": ["infrastructures", "libye", "industrie"],
    "3. Agriculture, eau et pêche": ["cereales", "agriculture", "pole_agro_no"],
    "4. Finance, investissement et tourisme": ["tourisme", "finance"],
    "5. Protection sociale et fiscalité": ["social", "fiscalite"],
    "6. État, administration et justice": ["effectifs", "etat", "investissement_public", "regions", "pereq", "fonds_reg"],
    "7. Capital humain et recherche": ["capital_humain"],
    "8. Transformation structurelle": ["transformation"],
    "9. Banques et financement de l'État": ["banques_div", "banques_recap", "banques_bct"],
    "10. Réforme foncière": ["fonciere"],
}
LIB_FISC = "Fiscalité : TVA 15 %, IR 30 %, IS 25 %, cotisations à 15 % pour les emplois nouveaux"


def simuler(exo):
    M = m.MosaicK(exo=exo)
    H = M.simuler()
    ec = max(max(abs(v["somme_capacites_financement"]), abs(v["ecart_banque_centrale"]), abs(v["ecart_PIB"]))
             for v in M.verif)
    return H, ec


def annuel(H):
    A = {}
    for h in H:
        A.setdefault(int(np.floor(h["an"] - 1e-9)), []).append(h)
    pib_r = {y: np.mean([h["GDPr"] for h in v]) for y, v in A.items()}
    out = {}
    for y in ANS:
        v = A[y]
        out[y] = dict(
            croissance_pct=100 * (pib_r[y] / pib_r[y - 1] - 1),
            chomage_pct=100 * v[-1]["unemp"],
            dette_pub_pct_pib=100 * v[-1]["debt_pub"],
            inflation_pct=100 * np.mean([h["infl"] for h in v]),
            solde_courant_pct_pib=100 * np.mean([h["CA"] / h["GDP"] for h in v]),
            pib_reel_md=pib_r[y],
        )
    return out


def resume(a):
    return dict(croissance_moy=np.mean([a[y]["croissance_pct"] for y in ANS]),
                pib_2036=a[2036]["pib_reel_md"], chomage_2036=a[2036]["chomage_pct"],
                dette_2036=a[2036]["dette_pub_pct_pib"],
                solde_courant_moy=np.mean([a[y]["solde_courant_pct_pib"] for y in ANS]),
                inflation_moy=np.mean([a[y]["inflation_pct"] for y in ANS]))


def main():
    variantes = {"reference": m.scenario("reference"), "centrale": m.scenario("reformes"),
                 "prudente": m.scenario("reformes_prudente"), "succes": m.scenario("reformes_succes")}
    R, ecarts = {}, {}
    for k, exo in variantes.items():
        H, ecarts[k] = simuler(exo)
        R[k] = annuel(H)
    with open(ICI / "resultats_reformes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = list(R["reference"][2027])
        w.writerow(["variante", "annee"] + cols)
        for k, a in R.items():
            for y in ANS:
                w.writerow([k, y] + [round(a[y][c], 4) for c in cols])

    # contributions : tout sauf un bloc, puis tout sauf un thème
    S = resume(R["centrale"])
    lignes = []
    blocs = list(m.REFORMES) + ["fiscalite"]
    for b in blocs:
        H, ecarts["sans_" + b] = simuler(m.scenario_reformes("centrale", sans=(b,)))
        s = resume(annuel(H))
        lib = m.REFORMES[b]["libelle"] if b in m.REFORMES else LIB_FISC
        lignes.append(["bloc", lib, b] + [S[c] - s[c] for c in S])
    for t, bl in THEMES.items():
        H, ecarts["sans_" + t] = simuler(m.scenario_reformes("centrale", sans=tuple(bl)))
        s = resume(annuel(H))
        lignes.append(["theme", t, "+".join(bl)] + [S[c] - s[c] for c in S])
    with open(ICI / "resultats_reformes_contributions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["niveau", "programme", "cle", "croissance_moy_pts", "pib_2036_md", "chomage_2036_pts",
                    "dette_2036_pts", "solde_courant_moy_pts", "inflation_moy_pts"])
        for l in lignes:
            w.writerow(l[:3] + [round(v, 4) for v in l[3:]])

    print("écart comptable maximal :", f"{max(ecarts.values()):.1e}")
    print(f"{'':12s} croissance  chômage 2036  dette 2036  solde courant  inflation")
    for k, a in R.items():
        s = resume(a)
        print(f"{k:12s} {s['croissance_moy']:8.2f}   {s['chomage_2036']:9.1f}   {s['dette_2036']:9.1f}"
              f"   {s['solde_courant_moy']:9.1f}   {s['inflation_moy']:8.1f}")
    figure(R, [l for l in lignes if l[0] == "theme"])


def figure(R, themes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    COUL = {"reference": "#7a7a7a", "prudente": "#c9a227", "centrale": "#2f5f8a", "succes": "#5d7a12"}
    LIB = {"reference": "Référence", "prudente": "Programme, prudente", "centrale": "Programme, centrale",
           "succes": "Programme, succès"}
    fig, ax = plt.subplots(2, 3, figsize=(14, 7.4), gridspec_kw={"width_ratios": [1, 1, 1.25]})
    for (i, j), (c, t) in zip([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)],
                              [("croissance_pct", "Croissance du PIB réel (%)"), ("chomage_pct", "Chômage (%)"),
                               ("dette_pub_pct_pib", "Dette publique (% du PIB)"),
                               ("solde_courant_pct_pib", "Solde courant (% du PIB)"), ("inflation_pct", "Inflation (%)")]):
        for k, a in R.items():
            ax[i, j].plot(ANS, [a[y][c] for y in ANS], color=COUL[k], lw=2 if k == "centrale" else 1.4, label=LIB[k])
        ax[i, j].set_title(t, loc="left")
    ax[0, 0].legend(frameon=False, fontsize=8)
    noms = [t[1].split(". ", 1)[1] for t in themes]
    vals = [t[3] for t in themes]
    ax[1, 2].barh(noms[::-1], vals[::-1], color="#2f5f8a")
    ax[1, 2].axvline(0, color="#444", lw=0.8)
    ax[1, 2].set_title("Apport de chaque thème à la croissance\nmoyenne 2027-2036 (points)", loc="left")
    ax[1, 2].tick_params(axis="y", labelsize=8)
    fig.suptitle("MOSAIC-K : programme d'ensemble (toutes les mesures retenues), 2027-2036", x=0.01, ha="left",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(ICI / "reformes.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
