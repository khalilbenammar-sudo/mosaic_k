# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Simulation des quatre scénarios de MOSAIC-K, export des résultats annuels (CSV)
et tableau de bord graphique (PNG).

Usage :  python scenarios.py            -> resultats_scenarios.csv, tableau_de_bord.png
"""
import csv
import warnings
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

import modele as m
import donnees_tunisie as dtn

warnings.filterwarnings("ignore", category=RuntimeWarning)

# Palette catégorielle validée (ordre fixe)
COULEURS = {"reference": "#2a78d6", "choc": "#eb6834", "adaptation": "#1baf7a", "minsky": "#eda100",
            "tdech": "#e87ba4", "monetaire": "#7a4fc9", "monetaire_severe": "#b2263a", "monetaire_fmi": "#1baf7a",
            "energie": "#eda100", "double": "#b2263a", "double_fmi": "#1baf7a"}
STYLES = {"reference": "-", "choc": "--", "adaptation": "-.", "minsky": ":", "tdech": (0, (6, 2, 1, 2)),
          "monetaire": "--", "monetaire_severe": ":", "monetaire_fmi": "-.",
          "energie": (0, (6, 2, 1, 2)), "double": "--", "double_fmi": "-."}

INDICATEURS = [
    # clé, titre, fonction(annee_dict) -> valeur
    ("croissance", "Croissance du PIB réel (%)"),
    ("chomage", "Taux de chômage (%)"),
    ("inflation", "Inflation (glissement annuel, %)"),
    ("solde_courant", "Solde courant (% du PIB)"),
    ("reserves_mois", "Réserves de change (mois d'importations)"),
    ("change", "Taux de change (TND pour 1 USD)"),
    ("dette_publique", "Dette publique (% du PIB)"),
    ("dette_entreprises", "Dette des entreprises (% du PIB)"),
    ("ratio_fonds_propres", "Fonds propres des banques / crédits (%)"),
    ("capacite_agricole", "Capacité agricole (2024 = 100)"),
    ("marge_electrique", "Marge de capacité électrique (% de la demande)"),
    ("emploi_informel", "Emploi informel (% de l'emploi)"),
    ("electricite_servie", "Électricité servie (% de la demande)"),
    ("prime_parallele", "Prime du marché parallèle (%)"),
    ("transferts", "Transferts des émigrés (% du PIB)"),
    ("part_transferts_informels", "Transferts par canal informel (%)"),
    ("subvention_energie", "Subvention énergétique versée (% du PIB)"),
    ("deficit_public", "Déficit public (% du PIB)"),
    ("pib_nominal_md", "PIB nominal (Md TND courants)"),
    ("financement_exceptionnel", "Financement exceptionnel cumulé (% du PIB)"),
]

# Prix et volumes du commerce extérieur
INDICATEURS_TDE = [
    ("termes_echange", "Termes de l'échange (Px/Pm, 2024 = 100)"),
    ("prix_exportations", "Prix des exportations, en devises (2024 = 100)"),
    ("prix_importations", "Prix des importations, en devises (2024 = 100)"),
    ("volume_exportations", "Volume des exportations (2024 = 100)"),
    ("volume_importations", "Volume des importations (2024 = 100)"),
    ("gain_tde", "Gain / perte de termes de l'échange (% PIB réel)"),
    ("pib_reel_indice", "PIB réel (2024 = 100)"),
    ("rib_reel_indice", "Revenu intérieur brut réel (2024 = 100)"),
    ("balance_commerciale", "Balance commerciale (% du PIB)"),
]

# Secteur public / secteur privé (production, investissement, épargne)
INDICATEURS_PP = [
    ("va_publique", "Valeur ajoutée du secteur public (% de la VA)"),
    ("inv_public", "Investissement public : APU + entreprises publiques (% PIB)"),
    ("inv_prive", "Investissement privé : entreprises + ménages (% PIB)"),
    ("inv_apu", "dont investissement des administrations (% PIB)"),
    ("inv_ep", "dont investissement des entreprises publiques (% PIB)"),
    ("inv_entr_privees", "dont investissement des entreprises privées (% PIB)"),
    ("epargne_publique", "Épargne du secteur public (% PIB)"),
    ("epargne_privee", "Épargne du secteur privé (% PIB)"),
    ("epargne_apu", "dont épargne des administrations (% PIB)"),
    ("epargne_menages", "dont épargne des ménages (% PIB)"),
    ("solde_public_prive", "Écart épargne − investissement public (% PIB)"),
    ("solde_prive", "Écart épargne − investissement privé (% PIB)"),
]

# Choc monétaire externe de fin 2026
INDICATEURS_MON = [
    ("pib_reel_indice", "PIB réel (2024 = 100)"),
    ("croissance", "Croissance du PIB réel (%)"),
    ("chomage", "Taux de chômage (%)"),
    ("inflation", "Inflation (glissement annuel, %)"),
    ("reserves_mois", "Réserves de change (mois d'importations)"),
    ("change", "Taux de change (TND pour 1 USD)"),
    ("prime_parallele", "Prime du marché parallèle (%)"),
    ("solde_courant", "Solde courant (% du PIB)"),
    ("inv_entr_privees", "Investissement des entreprises privées (% PIB)"),
    ("dette_publique", "Dette publique (% du PIB)"),
    ("deficit_public", "Déficit public (% du PIB)"),
    ("emploi_informel", "Emploi informel (% de l'emploi)"),
]
SCEN_BASE = ["reference", "choc", "adaptation", "minsky", "tdech"]
SCEN_MON = ["reference", "monetaire", "monetaire_severe", "monetaire_fmi"]
SCEN_DOUBLE = ["reference", "monetaire", "energie", "double", "double_fmi"]
INDICATEURS_DOUBLE = INDICATEURS_MON[:8] + [
    ("subvention_energie", "Subvention énergétique versée (% du PIB)"),
    ("termes_echange", "Termes de l'échange (Px/Pm, 2024 = 100)"),
    ("dette_publique", "Dette publique (% du PIB)"),
    ("rib_reel_indice", "Revenu intérieur brut réel (2024 = 100)"),
]


def annualiser(hist):
    """Regroupe les pas trimestriels en années (moyenne des flux, fin d'année pour les stocks)."""
    par_an = {}
    for h in hist:
        an = int(np.floor(h["an"] - 1e-6))           # trimestres de l'année an (fin de pas en an+0,25 … an+1)
        par_an.setdefault(an, []).append(h)
    lignes = []
    prev_gdpr = None
    capA0 = hist[0]["capA"]
    q0 = hist[:4]
    b = {k: float(np.mean([x[k] for x in q0])) for k in ["Px", "Pm", "X_vol", "M_vol", "GDPr", "GDIr", "ToT"]}
    for an in sorted(par_an):
        q = par_an[an]
        if len(q) < 4:
            continue
        fin = q[-1]
        moy = lambda k: float(np.mean([x[k] for x in q]))
        gdp = moy("GDP")
        gdpr = moy("GDPr")
        lignes.append(dict(
            annee=an,
            croissance=(gdpr / prev_gdpr - 1) * 100 if prev_gdpr else np.nan,
            chomage=moy("unemp") * 100,
            inflation=fin["infl"] * 100,
            solde_courant=moy("CA") / gdp * 100,
            reserves_mois=fin["cover"],
            change=fin["e"] * dtn.TND_USD_2024,
            dette_publique=fin["debt_pub_now"] * 100,
            dette_entreprises=(fin["L"] + fin["LFX"]) / gdp * 100,
            ratio_fonds_propres=fin["CAR_now"] * 100,
            capacite_agricole=moy("capA") / capA0 * 100,
            electricite_servie=moy("sE") * 100,
            marge_electrique=(moy("capE_TWh") / moy("DE_TWh") - 1) * 100,
            emploi_informel=moy("NI") / (moy("NI") + moy("NF")) * 100,
            prime_parallele=fin["prem"] * 100,
            transferts=moy("Rem") / gdp * 100,
            part_transferts_informels=moy("Rem_inf") / moy("Rem") * 100,
            subvention_energie=moy("subsidy") / gdp * 100,
            deficit_public=moy("DEF") / gdp * 100,
            pib_nominal_md=gdp,
            financement_exceptionnel=fin["FXI"] / gdp * 100,
            termes_echange=moy("ToT") / b["ToT"] * 100,
            prix_exportations=moy("Px") / b["Px"] * 100,
            prix_importations=moy("Pm") / b["Pm"] * 100,
            volume_exportations=moy("X_vol") / b["X_vol"] * 100,
            volume_importations=moy("M_vol") / b["M_vol"] * 100,
            gain_tde=moy("gain_TdE") / gdpr * 100,
            pib_reel_indice=gdpr / b["GDPr"] * 100,
            rib_reel_indice=moy("GDIr") / b["GDIr"] * 100,
            balance_commerciale=moy("TB") / gdp * 100,
            pib_nominal=gdp, pib_reel=gdpr,
            **_public_prive(q, gdp),
        ))
        prev_gdpr = gdpr
    return lignes


def _public_prive(q, gdp):
    pp = lambda k: float(np.mean([x["PP"][k] for x in q]))
    va = pp("VA_pub") + pp("VA_priv")
    return dict(
        va_publique=pp("VA_pub") / va * 100,
        inv_public=pp("I_pub") / gdp * 100, inv_prive=pp("I_priv") / gdp * 100,
        inv_apu=pp("I_G") / gdp * 100, inv_ep=pp("I_EP") / gdp * 100, inv_entr_privees=pp("I_FP") / gdp * 100,
        inv_menages=pp("I_H") / gdp * 100,
        epargne_publique=pp("S_pub") / gdp * 100, epargne_privee=pp("S_priv") / gdp * 100,
        epargne_apu=pp("S_G") / gdp * 100, epargne_ep=(pp("S_EP") + pp("S_BP")) / gdp * 100,
        epargne_menages=pp("S_H") / gdp * 100, epargne_entr_privees=(pp("S_FP") + pp("S_BV")) / gdp * 100,
        solde_public_prive=(pp("S_pub") - pp("I_pub")) / gdp * 100,
        solde_prive=(pp("S_priv") - pp("I_priv")) / gdp * 100,
    )


def simuler_tout():
    res, verifs = {}, {}
    for cle in m.SCENARIOS:
        M = m.MosaicK(exo=m.scenario(cle))
        H = M.simuler()
        res[cle] = annualiser(H)
        verifs[cle] = dict(
            somme_capacites=max(abs(v["somme_capacites_financement"]) for v in M.verif),
            banque_centrale=max(abs(v["ecart_banque_centrale"]) for v in M.verif),
            pib=max(abs(v["ecart_PIB"]) for v in M.verif),
            epargne=max(abs(v["ecart_epargne_invest"]) for v in M.verif),
        )
    return res, verifs


def exporter_csv(res, chemin="resultats_scenarios.csv"):
    cles = (["annee"] + [k for k, _ in INDICATEURS + INDICATEURS_TDE + INDICATEURS_PP]
            + ["inv_menages", "epargne_ep", "epargne_entr_privees", "pib_reel"])
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario"] + cles)
        for sc, lignes in res.items():
            for l in lignes:
                w.writerow([m.SCENARIOS[sc]] + [("%.3f" % l[k]) if isinstance(l[k], float) else l[k] for k in cles])


def exporter_validation(chemin="validation_donnees.csv"):
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["donnee", "valeur_retenue", "unite", "source_nationale", "valeur_source_internationale",
                    "source_internationale", "ecart (% ou points)", "note"])
        for l in dtn.tableau_validation():
            fmt = lambda x: "" if x is None else (" ; ".join("%.4g" % v for v in x) if isinstance(x, (list, tuple))
                                                  else ("%.4g" % x))
            w.writerow([l["libelle"], fmt(l["valeur"]), l["unite"], l["source"], fmt(l["ext"]),
                        l["source_ext"], fmt(l["ecart"]), l["note"]])


def tableau_de_bord(res, chemin="tableau_de_bord.png", indicateurs=None, scenarios=None, titre=None):
    indicateurs = indicateurs or INDICATEURS[:12]
    n = len(indicateurs)
    ncol = 3
    nrow = int(np.ceil(n / ncol))
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(nrow, ncol, figsize=(13, 3.0 * nrow + 0.9), dpi=150)
    fig.patch.set_facecolor("#fcfcfb")
    for ax, (cle, titre_ax) in zip(axes.flat, indicateurs):
        ax.set_facecolor("#fcfcfb")
        for sc, lignes in res.items():
            if scenarios and sc not in scenarios:
                continue
            x = [l["annee"] for l in lignes]
            y = [l[cle] for l in lignes]
            ax.plot(x, y, linestyle=STYLES[sc], color=COULEURS[sc], lw=2, label=m.SCENARIOS[sc])
        ax.set_title(titre_ax, fontsize=10, color="#0b0b0b", loc="left")
        ax.grid(axis="y", color="#e4e3df", lw=0.8)
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)
        for sp in ["left", "bottom"]:
            ax.spines[sp].set_color("#b9b8b2")
        ax.tick_params(colors="#52514e", labelsize=8)
        ax.set_xlim(2024, m.parametres()["an1"] - 1)
        ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(2))
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    h, l = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=min(len(h), 5), frameon=False, fontsize=9.5,
               bbox_to_anchor=(0.5, 0.995))
    fig.suptitle(titre or "MOSAIC-K Tunisie — comparaison des scénarios, 2025-2036 (calibrage sur données 2024)",
                 y=0.962, fontsize=12, color="#0b0b0b")
    fig.tight_layout(rect=[0, 0, 1, 0.945])
    fig.savefig(chemin, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    res, verifs = simuler_tout()
    exporter_csv(res)
    exporter_validation()
    tableau_de_bord(res, "tableau_de_bord.png", INDICATEURS[:12], scenarios=SCEN_BASE)
    tableau_de_bord(res, "tableau_de_bord_complement.png", INDICATEURS[12:], scenarios=SCEN_BASE)
    tableau_de_bord(res, "choc_monetaire.png", INDICATEURS_MON, scenarios=SCEN_MON,
                    titre="MOSAIC-K Tunisie — choc monétaire externe à partir du T4 2026")
    tableau_de_bord(res, "double_choc.png", INDICATEURS_DOUBLE, scenarios=SCEN_DOUBLE,
                    titre="MOSAIC-K Tunisie — double choc monétaire et énergétique à partir du T4 2026")
    tableau_de_bord(res, "termes_echange.png", INDICATEURS_TDE,
                    scenarios=["reference", "choc", "adaptation", "tdech"],
                    titre="MOSAIC-K Tunisie — prix, volumes et termes de l'échange (calibrage sur données 2024)")
    tableau_de_bord(res, "public_prive.png", INDICATEURS_PP,
                    titre="MOSAIC-K Tunisie — secteur public et secteur privé : production, investissement, épargne",
                    scenarios=SCEN_BASE)
    # restitution détaillée : PIB par secteur, emploi par catégorie, composition du solde courant
    import restitution as rs
    res_d = rs.simuler()
    rs.exporter(res_d)
    rs.graphiques(res_d)
    print("Vérifications de cohérence stock-flux (écart maximal absolu sur toute la période) :")
    for sc, v in verifs.items():
        print(f"  {m.SCENARIOS[sc]:<38} somme des capacités de financement {v['somme_capacites']:.1e} | "
              f"équation redondante (banque centrale) {v['banque_centrale']:.1e} | PIB dépense-revenu {v['pib']:.1e} | S−I=solde courant {v['epargne']:.1e}")
    print("\nIndicateurs en %d :" % res["reference"][-1]["annee"])
    for sc, lignes in res.items():
        l = lignes[-1]
        print(f"  {m.SCENARIOS[sc]:<38} croissance {l['croissance']:5.1f} | chômage {l['chomage']:5.1f} | "
              f"inflation {l['inflation']:5.1f} | dette publique {l['dette_publique']:5.0f} | "
              f"réserves {l['reserves_mois']:4.1f} mois | marge électrique {l['marge_electrique']:5.1f} % | "
              f"termes de l'échange {l['termes_echange']:5.1f} | gain TdE {l['gain_tde']:4.1f} % PIB")
    print("\nSecteur public / privé (en points de PIB) en 2025 et %d :" % res["reference"][-1]["annee"])
    for sc, lignes in res.items():
        for l in (lignes[0], lignes[-1]):
            print(f"  {m.SCENARIOS[sc]:<38} {l['annee']} VA pub {l['va_publique']:4.1f}% | I pub {l['inv_public']:4.1f} "
                  f"(APU {l['inv_apu']:3.1f}, EP {l['inv_ep']:3.1f}) | I priv {l['inv_prive']:4.1f} | "
                  f"S pub {l['epargne_publique']:5.1f} | S priv {l['epargne_privee']:4.1f} | "
                  f"S−I pub {l['solde_public_prive']:5.1f} | S−I priv {l['solde_prive']:4.1f}")
