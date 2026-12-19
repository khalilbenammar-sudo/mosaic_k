# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Dette extérieure de l'État : lignes de crédit et échéancier contractuel du stock existant (fin 2024).

Chaque « tranche » a un encours initial (Md TND aux taux de change de 2024 : le modèle normalise le change
à 1 en 2024), un taux fixe, une part à taux variable (indexée sur le taux mondial r_w) et un échéancier de
remboursement du principal (Md TND par an). Les nouveaux emprunts sont endogènes dans modele.py.

Sources et hypothèses : voir le document « Dette extérieure de la Tunisie : maturités, coûts et échéancier
2026-2036 » et donnees_tunisie.py. Les montants en devises sont convertis à 3,107 TND/USD, 3,36 TND/EUR,
150 JPY/USD et 4,14 TND/DTS (moyennes 2024-2026, arrondies).
"""
USD, EUR, JPY, DTS = 3.107, 3.36, 3.107 / 150, 4.14

# --------------------------------------------------------------------- lignes connues (encours fin 2024)
LIGNES = [
    # nom, catégorie, encours fin 2024 (Md TND), taux fixe, part variable, échéancier {année: principal}
    dict(nom="Euro-obligation 700 M€ 6,375 % (2026)", cat="marche", enc=0.700 * EUR, taux=0.06375, var=0.0,
         ech={2026: 0.700 * EUR}),
    dict(nom="Obligation 1 Md$ 5,75 % (janv. 2025)", cat="marche", enc=1.000 * USD, taux=0.0575, var=0.0,
         ech={2025: 1.000 * USD}),
    dict(nom="Obligation 150 M$ 8,25 % (2027)", cat="marche", enc=0.150 * USD, taux=0.0825, var=0.0,
         ech={2027: 0.150 * USD}),
    dict(nom="Samouraï 30 Md¥ (2027)", cat="marche", enc=30 * JPY, taux=0.010, var=0.0, ech={2027: 30 * JPY}),
    dict(nom="Samouraï 15 Md¥ (2030)", cat="marche", enc=15 * JPY, taux=0.010, var=0.0, ech={2030: 15 * JPY}),
    dict(nom="Samouraï 20 Md¥ (2031)", cat="marche", enc=20 * JPY, taux=0.010, var=0.0, ech={2031: 20 * JPY}),
    dict(nom="Samouraï 30 Md¥ (2033)", cat="marche", enc=30 * JPY, taux=0.010, var=0.0, ech={2033: 30 * JPY}),
    # FMI : 5,3 Md TND fin 2024 (BCT) ; 548 M DTS fin 2025 ; 400 M DTS au 31 mars 2026
    dict(nom="FMI (mécanisme élargi 2016 et instrument de 2020)", cat="fmi", enc=5.30, taux=0.055, var=0.0,
         ech={2025: 5.30 - 0.5484 * DTS, 2026: 0.2785 * DTS, 2027: 0.150 * DTS, 2028: 0.090 * DTS,
              2029: 0.030 * DTS}),
    dict(nom="Afreximbank 2022 (700 M$, 5,76 %)", cat="afrex", enc=0.560 * USD, taux=0.0576, var=0.0,
         ech={y: 0.140 * USD for y in range(2025, 2029)}),
    dict(nom="Afreximbank 2023 (500 M$, 10,28 %)", cat="afrex", enc=0.500 * USD, taux=0.1028, var=0.0,
         ech={y: 0.500 * USD / 3 for y in range(2025, 2028)}),
    dict(nom="Afreximbank 2024 (500 M$, 5,51 %)", cat="afrex", enc=0.500 * USD, taux=0.0551, var=0.0,
         ech={y: 0.125 * USD for y in range(2026, 2030)}),
]

CATEGORIES = {"marche": "Obligations", "fmi": "FMI", "afrex": "Afreximbank",
              "multi": "Multilatéraux (BM, BAD, BEI, UE…)", "bil": "Bilatéraux"}

# Hypothèses pour le solde (prêts multilatéraux et bilatéraux, tableaux d'amortissement non publiés)
HYP = dict(part_multi=0.72,          # 68,8 % multilatéral dont FMI et Afreximbank (Managers, mars 2025)
           duree_multi=15, taux_multi=0.033, var_multi=0.44,   # ≈ 22,6 % de taux variable sur le total
           duree_bil=20, taux_bil=0.015)


def tranches(dette_ext_totale, an0=2025):
    """Liste des tranches du stock existant, le solde étant réparti entre multilatéraux et bilatéraux."""
    t = [dict(l) for l in LIGNES]
    reste = dette_ext_totale - sum(l["enc"] for l in t)
    reste = max(reste, 0.0)
    m, b = HYP["part_multi"] * reste, (1 - HYP["part_multi"]) * reste
    t.append(dict(nom="Multilatéraux hors FMI et Afreximbank", cat="multi", enc=m, taux=HYP["taux_multi"],
                  var=HYP["var_multi"], ech={an0 + k: m / HYP["duree_multi"] for k in range(HYP["duree_multi"])}))
    t.append(dict(nom="Bilatéraux", cat="bil", enc=b, taux=HYP["taux_bil"], var=0.0,
                  ech={an0 + k: b / HYP["duree_bil"] for k in range(HYP["duree_bil"])}))
    return t


def echeancier(dette_ext_totale, an_debut=2025, an_fin=2036, r_w=0.040, r_w0=0.040):
    """Échéancier du stock existant à change constant : principal, intérêts et encours par catégorie."""
    t = tranches(dette_ext_totale)
    enc = [l["enc"] for l in t]
    lignes = []
    for an in range(an_debut, an_fin + 1):
        d = dict(annee=an)
        for c in CATEGORIES:
            d["P_" + c] = d["I_" + c] = 0.0
        for k, l in enumerate(t):
            p = min(l["ech"].get(an, 0.0), enc[k])
            taux = l["taux"] + l["var"] * (r_w - r_w0)
            d["I_" + l["cat"]] += (enc[k] - p / 2) * taux
            d["P_" + l["cat"]] += p
            enc[k] -= p
        for c in CATEGORIES:
            d["E_" + c] = sum(enc[k] for k, l in enumerate(t) if l["cat"] == c)
        d["P"] = sum(d["P_" + c] for c in CATEGORIES)
        d["I"] = sum(d["I_" + c] for c in CATEGORIES)
        d["E"] = sum(enc)
        lignes.append(d)
    return lignes


if __name__ == "__main__":
    for l in echeancier(62.37):
        print(l["annee"], "principal %.2f  intérêts %.2f  encours fin %.2f" % (l["P"], l["I"], l["E"]))
