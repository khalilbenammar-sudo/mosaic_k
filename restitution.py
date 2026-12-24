# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Restitution détaillée de MOSAIC-K :
  1. PIB par secteur (optique production) ;
  2. emploi et chômage par sexe, âge, diplôme et catégorie socioprofessionnelle (module satellite) ;
  3. décomposition du solde courant.

Le module satellite répartit l'emploi calculé par le modèle (par branche, formel / informel / public)
selon des clés tirées de l'enquête emploi de l'INS (ENPE 2024) et de l'OIT. Il n'agit pas en retour sur le
modèle : c'est une lecture plus fine de ses résultats.

Usage :  python restitution.py   (après ou à la place de scenarios.py)
"""
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import modele as m

A, I, E, C, S, O, M = range(7)          # O : pétrole brut et gaz, M : mines (phosphate)

# =====================================================================================
# 1. Clés de répartition et données de calage (2024)
# =====================================================================================
CLES = dict(
    # --- sexe ------------------------------------------------------------------------
    # part des femmes dans l'emploi, par segment. Calcul à partir de l'OIT (2019 : 9,0 % des femmes occupées
    # dans l'agriculture, 32,6 % dans l'industrie, 58,4 % dans les services) et de l'INS (T2 2024 : 1 014 500
    # femmes occupées sur 3 484 400) ; ≈ 40 % de femmes dans la fonction publique.
    part_femmes=dict(A=0.17, I=0.49, E=0.10, C=0.02, S=0.276, G=0.41, O=0.08, M=0.06),
    # O (pétrole, gaz) et M (CPG, GCT) : emplois surtout masculins, femmes surtout dans les fonctions support (hypothèse)
    part_femmes_actifs=0.311,          # INS, ENPE T2 2024 : 1 288 400 actives sur 4 146 100
    chomage_femmes_2024=0.213,         # INS, ENPE T2 2024
    part_hommes_15plus=0.493,          # RGPH 2024 : 50,7 % de femmes dans la population
    # --- travail féminin non déclaré (en plus de l'emploi mesuré par l'enquête) ------------------------------
    # agriculture : l'enquête emploi ne compte que 17 % de femmes ; aides familiales non rémunérées, saisonnières
    # absentes la semaine de l'enquête et femmes se déclarant « au foyer » n'y figurent pas. Part réelle des
    # femmes dans le travail agricole : « près de la moitié » (La Presse, août 2026), « plus de la moitié »
    # (La Presse, mai 2026) ; hypothèse retenue 50 %, à faire varier
    part_femmes_agri_reelle=0.50,
    # services : travailleuses domestiques, 40 000 à 50 000 selon les statistiques officielles et non officielles
    # (L'Économiste maghrébin) ; le travail à domicile (couture, coiffure, pâtisserie, vente en ligne) n'est pas
    # compté faute de source. En millions, suit l'emploi des services
    travailleuses_services_non_declarees=0.045,
    taux_activite_2024=0.460,          # INS, ENPE T2 2024
    # --- âge -------------------------------------------------------------------------
    chomage_jeunes_2024=0.410,         # 15-24 ans, INS ENPE T2 2024
    part_jeunes_actifs=0.090,          # estimation (≈ 370 000 actifs de 15-24 ans)
    sensibilite_jeunes=2.0,            # le chômage des jeunes varie 2 fois plus que le chômage total
    # --- diplôme ---------------------------------------------------------------------
    chomage_diplomes_2024=0.230,       # diplômés du supérieur, INS ENPE T2 2024
    # part des diplômés du supérieur dans l'emploi, par segment (hypothèses)
    part_diplomes_formel=dict(A=0.10, I=0.20, E=0.45, C=0.12, S=0.35, O=0.40, M=0.15),
    part_diplomes_informel=dict(A=0.02, I=0.05, C=0.03, S=0.10),
    part_diplomes_public=0.50,
    croissance_diplomes=0.008,         # les actifs diplômés croissent 0,8 pt/an plus vite que la population
                                       # active (2019 : 919 000 ; 2024 : ≈ 970 000)
    # --- catégories socioprofessionnelles --------------------------------------------
    # part des cadres et professions intermédiaires dans l'emploi formel privé (hypothèses)
    part_cadres=dict(I=0.15, E=0.35, C=0.08, S=0.25, O=0.30, M=0.10),
)

SECTEURS = [("va_agriculture", "Agriculture et pêche"),
            ("va_industrie", "Industries manufacturières"),
            ("va_energie", "Énergie et mines"),
            ("va_btp", "BTP"),
            ("va_services", "Services marchands (hors banques et assurances)"),
            ("va_finance", "Banques et assurances"),
            ("va_administration", "Administration publique"),
            ("impots_nets", "Impôts nets des subventions")]

CSP = [("csp_fonction_publique", "Fonction publique"),
       ("csp_cadres", "Cadres et professions intermédiaires (privé formel)"),
       ("csp_employes_ouvriers", "Employés et ouvriers (privé formel)"),
       ("csp_agriculture", "Agriculteurs et ouvriers agricoles"),
       ("csp_informel", "Indépendants et salariés non déclarés (hors agriculture)")]

BDP = [("bdp_biens_agricoles", "Produits agricoles bruts"),
       ("bdp_biens_energie", "Énergie"),
       ("bdp_biens_industriels", "Produits industriels (y c. agroalimentaire)"),
       ("bdp_services", "Services (tourisme, transport…)"),
       ("bdp_interets", "Intérêts de la dette extérieure"),
       ("bdp_dividendes", "Dividendes et bénéfices des IDE"),
       ("bdp_revenus_reserves", "Revenus des réserves"),
       ("bdp_transferts", "Transferts des Tunisiens à l'étranger")]


# =====================================================================================
# 2. Calculs
# =====================================================================================
def _parts(d, cles):
    return np.array([d.get(k, 0.0) for k in cles])


class Satellite:
    """Calage du module emploi sur la première période simulée."""

    def __init__(self, h0):
        K = CLES
        sc = h0["SECT"]
        NF, NI, NG, LF = sc["NF"], sc["NI"], sc["NG"], sc["LF"]
        self.LF0, self.an0 = LF, h0["an"] - 0.25
        pf = _parts(K["part_femmes"], "AIECSOM")
        Nf_brut = float(pf @ (NF + NI) + K["part_femmes"]["G"] * NG)
        LFf = K["part_femmes_actifs"] * LF
        Nf_cible = LFf * (1 - K["chomage_femmes_2024"])
        self.k_f = Nf_cible / Nf_brut                   # ajustement pour reproduire le chômage des femmes 2024
        Nd = self._diplomes_occupes(NF, NI, NG)
        self.LFd0 = Nd / (1 - K["chomage_diplomes_2024"])
        self.u0 = sc["U"] / LF
        self.NS0 = float(NF[S] + NI[S])

    def _femmes(self, NF, NI, NG):
        pf = _parts(CLES["part_femmes"], "AIECSOM")
        return self.k_f * float(pf @ (NF + NI) + CLES["part_femmes"]["G"] * NG)

    @staticmethod
    def _diplomes_occupes(NF, NI, NG):
        K = CLES
        return float(_parts(K["part_diplomes_formel"], "AIECSOM") @ NF
                     + _parts(K["part_diplomes_informel"], "AIECSOM") @ NI + K["part_diplomes_public"] * NG)

    def ventiler(self, h):
        K = CLES
        sc = h["SECT"]
        NF, NI, NG, LF, U = sc["NF"], sc["NI"], sc["NG"], sc["LF"], sc["U"]
        N = LF - U
        u = U / LF
        # sexe
        Nf = self._femmes(NF, NI, NG); Nm = N - Nf
        LFf = K["part_femmes_actifs"] * LF; LFm = LF - LFf
        pop15 = LF / K["taux_activite_2024"]
        popm, popf = K["part_hommes_15plus"] * pop15, (1 - K["part_hommes_15plus"]) * pop15
        # travail féminin non déclaré (agriculture, services) : en plus de l'emploi mesuré
        NA = float(NF[A] + NI[A])
        WdA = self.k_f * CLES["part_femmes"]["A"] * NA
        pr = K["part_femmes_agri_reelle"]
        HA = max(0.0, (pr * NA - WdA) / (1 - pr))
        HS = K["travailleuses_services_non_declarees"] * float(NF[S] + NI[S]) / max(self.NS0, 1e-9)
        H = HA + HS
        # âge
        LFj = K["part_jeunes_actifs"] * LF
        uj = float(np.clip(K["chomage_jeunes_2024"] + K["sensibilite_jeunes"] * (u - self.u0), 0.05, 0.9))
        Uj = uj * LFj
        # diplôme
        t = h["an"] - self.an0
        LFd = self.LFd0 * (LF / self.LF0) * (1 + K["croissance_diplomes"]) ** t
        Nd = min(self._diplomes_occupes(NF, NI, NG), LFd)
        # CSP
        pc = _parts(K["part_cadres"], "AIECSOM")
        cadres = float(pc @ NF)
        return dict(
            emploi_total=N, actifs=LF, chomeurs=U, chomage=u,
            emploi_formel_prive=float(NF.sum()), emploi_informel=float(NI.sum()), emploi_public=NG,
            emploi_agriculture=float(NF[A] + NI[A]), emploi_industrie=float(NF[I] + NI[I]),
            emploi_energie=float(NF[E] + NI[E] + NF[O] + NI[O] + NF[M] + NI[M]), emploi_btp=float(NF[C] + NI[C]),
            emploi_services=float(NF[S] + NI[S]),
            chomage_hommes=1 - Nm / LFm, chomage_femmes=1 - Nf / LFf,
            taux_activite=LF / pop15, taux_activite_hommes=LFm / popm, taux_activite_femmes=LFf / popf,
            taux_emploi=N / pop15, taux_emploi_hommes=Nm / popm, taux_emploi_femmes=Nf / popf,
            emploi_femmes=Nf, emploi_hommes=Nm,
            femmes_non_declarees_agri=HA, femmes_non_declarees_services=HS,
            emploi_femmes_elargi=Nf + H, taux_emploi_femmes_elargi=(Nf + H) / popf,
            taux_activite_femmes_elargi=(LFf + H) / popf, chomage_femmes_elargi=(LFf - Nf) / (LFf + H),
            part_femmes_agri_elargie=(WdA + HA) / (NA + HA),
            chomage_jeunes=uj, chomage_25plus=(U - Uj) / (LF - LFj),
            chomage_diplomes=1 - Nd / LFd, chomeurs_diplomes=LFd - Nd, actifs_diplomes=LFd,
            csp_fonction_publique=NG, csp_cadres=cadres,
            csp_employes_ouvriers=float(NF[[I, E, C, S, O, M]].sum()) - cadres,
            csp_agriculture=float(NF[A] + NI[A]), csp_informel=float(NI[[I, E, C, S, O, M]].sum()),
        )


def annualiser_detail(hist):
    """Moyennes annuelles des comptes par secteur, du module emploi et de la balance des paiements."""
    sat = Satellite(hist[0])
    par_an = {}
    for h in hist:
        par_an.setdefault(int(np.floor(h["an"] - 1e-6)), []).append(h)
    lignes = []
    for an in sorted(par_an):
        q = par_an[an]
        if len(q) < 4:
            continue
        moy = lambda f: float(np.mean([f(x) for x in q]))
        gdp = moy(lambda x: x["GDP"])
        va = np.mean([x["SECT"]["va"] for x in q], axis=0)
        l = dict(annee=an, pib_nominal=gdp)
        # 1. PIB par secteur (Md TND courants)
        l["va_agriculture"] = va[A]
        l["va_industrie"] = va[I]
        l["va_energie"] = va[E] + va[O] + va[M]          # énergie, pétrole-gaz et mines (phosphate)
        l["va_btp"] = va[C]
        # banques et assurances : valeur ajoutée au sens des comptes nationaux (produit net bancaire + autres activités
        # financières), retirée des services marchands ; le total ne change pas
        l["va_finance"] = moy(lambda x: x["SECT"]["va_finance"])
        l["va_services"] = va[S] + moy(lambda x: x["SECT"]["va_fin"] + x["SECT"]["va_commerce_inf"]) - l["va_finance"]
        l["va_administration"] = moy(lambda x: x["SECT"]["va_adm"])
        l["impots_nets"] = moy(lambda x: x["SECT"]["impots_nets"])
        l["va_informelle"] = moy(lambda x: x["SECT"]["va_inf"].sum() + x["SECT"]["va_commerce_inf"])
        for k, _ in SECTEURS:
            l[k + "_pct"] = l[k] / gdp * 100
        l["va_informelle_pct"] = l["va_informelle"] / gdp * 100
        l["ecart_pib_secteurs"] = sum(l[k] for k, _ in SECTEURS) - gdp
        # 2. Emploi (moyenne des trimestres)
        em = [sat.ventiler(x) for x in q]
        for k in em[0]:
            l[k] = float(np.mean([e[k] for e in em]))
        # 3. Solde courant (Md TND)
        b = lambda k: moy(lambda x: x["BDP"][k])
        l["bdp_biens_agricoles"] = b("biens_alimentaires")
        l["bdp_biens_energie"] = b("biens_energie")
        l["bdp_biens_industriels"] = b("biens_industriels")
        l["bdp_biens"] = b("biens")
        l["bdp_services"] = b("services")
        l["bdp_interets"] = b("interets_dette_ext")
        l["bdp_dividendes"] = b("dividendes_ide")
        l["bdp_revenus_reserves"] = b("revenus_reserves")
        l["bdp_revenus_primaires"] = b("revenus_primaires")
        l["bdp_transferts"] = b("transferts_emigres")
        l["bdp_solde_courant"] = moy(lambda x: x["CA"])
        for k, _ in BDP + [("bdp_biens", ""), ("bdp_revenus_primaires", ""), ("bdp_solde_courant", "")]:
            l[k + "_pct"] = l[k] / gdp * 100
        lignes.append(l)
    return lignes


def simuler(scenarios=None):
    scenarios = scenarios or list(m.SCENARIOS)
    return {sc: annualiser_detail(m.MosaicK(exo=m.scenario(sc)).simuler()) for sc in scenarios}


# =====================================================================================
# 3. Export CSV (séparateur « ; », virgule décimale : s'ouvre directement dans Excel en français)
# =====================================================================================
def _ecrire(chemin, res, colonnes):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "annee"] + [lib for _, lib in colonnes])
        for sc, lignes in res.items():
            for l in lignes:
                w.writerow([m.SCENARIOS[sc], l["annee"]]
                           + [("%.2f" % l[k]).replace(".", ",") for k, _ in colonnes])


def exporter(res):
    pct = lambda lst: [(k + "_pct", lib + " (% PIB)") for k, lib in lst]
    md = lambda lst: [(k, lib + " (Md TND)") for k, lib in lst]
    _ecrire("restitution_pib_secteurs.csv", res,
            [("pib_nominal", "PIB (Md TND)")] + md(SECTEURS) + pct(SECTEURS)
            + [("va_informelle_pct", "dont économie informelle (% PIB)")])
    emploi_cols = [("actifs", "Population active (millions)"), ("emploi_total", "Emploi (millions)"),
                   ("chomage", "Taux de chômage"), ("taux_activite", "Taux d'activité"),
                   ("taux_emploi", "Taux d'emploi"),
                   ("chomage_hommes", "Chômage hommes"), ("chomage_femmes", "Chômage femmes"),
                   ("taux_activite_hommes", "Activité hommes"), ("taux_activite_femmes", "Activité femmes"),
                   ("taux_emploi_hommes", "Taux d'emploi hommes"), ("taux_emploi_femmes", "Taux d'emploi femmes"),
                   ("chomage_jeunes", "Chômage 15-24 ans"), ("chomage_25plus", "Chômage 25 ans et plus"),
                   ("chomage_diplomes", "Chômage diplômés du supérieur"),
                   ("chomeurs_diplomes", "Chômeurs diplômés (millions)"),
                   ("taux_emploi_femmes_elargi", "Taux d'emploi femmes, travail non déclaré compris"),
                   ("taux_activite_femmes_elargi", "Activité femmes, travail non déclaré compris"),
                   ("chomage_femmes_elargi", "Chômage femmes, travail non déclaré compris"),
                   ("part_femmes_agri_elargie", "Part des femmes dans le travail agricole réel"),
                   ("femmes_non_declarees_agri", "Travailleuses agricoles non déclarées (millions)"),
                   ("femmes_non_declarees_services", "Travailleuses des services non déclarées (millions)")]
    with open("restitution_emploi.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        csp_cols = [(k, lib + " (milliers)") for k, lib in CSP]
        br = [("emploi_agriculture", "Agriculture"), ("emploi_industrie", "Industrie manufacturière"),
              ("emploi_energie", "Énergie, pétrole et mines"), ("emploi_btp", "BTP"), ("emploi_services", "Services marchands"),
              ("emploi_public", "Administration"), ("emploi_informel", "dont informel")]
        br_cols = [(k, "Emploi " + lib + " (milliers)") for k, lib in br]
        w.writerow(["scenario", "annee"] + [lib for _, lib in emploi_cols + br_cols + csp_cols])
        for sc, lignes in res.items():
            for l in lignes:
                vals = []
                for k, _ in emploi_cols:
                    v = l[k] * (100 if k.startswith(("chomage", "taux", "part")) else 1)
                    vals.append(("%.3f" % v if k in ("actifs", "emploi_total", "chomeurs_diplomes", "femmes_non_declarees_agri",
                                                     "femmes_non_declarees_services") else "%.1f" % v))
                vals += ["%.0f" % (l[k] * 1000) for k, _ in br_cols + csp_cols]
                w.writerow([m.SCENARIOS[sc], l["annee"]] + [v.replace(".", ",") for v in vals])
    _ecrire("restitution_solde_courant.csv", res,
            md(BDP) + [("bdp_biens", "Balance des biens (Md TND)"),
                       ("bdp_revenus_primaires", "Revenus primaires nets (Md TND)"),
                       ("bdp_solde_courant", "Solde courant (Md TND)")]
            + pct(BDP) + [("bdp_solde_courant_pct", "Solde courant (% PIB)")])


# =====================================================================================
# 4. Graphiques
# =====================================================================================
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


def _style(ax):
    ax.set_facecolor(SURF)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#b9b8b2")
    ax.tick_params(colors=INK2, labelsize=8)


def _barres_empilees(ax, res, scs, annees, cles, cle_total=None, unite=""):
    xs, labels = [], []
    pos = 0
    for sc in scs:
        d = {l["annee"]: l for l in res[sc]}
        for an in annees:
            l = d[an]
            bas_p, bas_n = 0.0, 0.0
            for j, k in enumerate(cles):
                v = l[k]
                if v >= 0:
                    ax.bar(pos, v, 0.72, bottom=bas_p, color=PAL[j], edgecolor=SURF, lw=1.5)
                    bas_p += v
                else:
                    ax.bar(pos, v, 0.72, bottom=bas_n, color=PAL[j], edgecolor=SURF, lw=1.5)
                    bas_n += v
            if cle_total:
                ax.plot(pos, l[cle_total], marker="D", ms=7, color=INK, mec=SURF, mew=1.5, zorder=5)
                ax.annotate(f"{l[cle_total]:.1f}", (pos, l[cle_total]), xytext=(9, -3),
                            textcoords="offset points", fontsize=8, color=INK)
            xs.append(pos); labels.append(str(an))
            pos += 1
        pos += 0.6
    ax.set_xticks(xs); ax.set_xticklabels(labels)
    # nom des scénarios sous les années
    pos = 0
    for sc in scs:
        ax.annotate(m.SCENARIOS[sc], ((pos + (len(annees) - 1) / 2), 0), xycoords=("data", "axes fraction"),
                    xytext=(0, -28), textcoords="offset points", ha="center", fontsize=8.5, color=INK2)
        pos += len(annees) + 0.6
    if unite:
        ax.set_ylabel(unite, color=INK2, fontsize=8.5)


def graphiques(res, scs=("reference", "double"), annees=(2024, 2030, 2036)):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    scs = [s for s in scs if s in res]

    # --- PIB par secteur
    fig, ax = plt.subplots(figsize=(11, 6), dpi=150); fig.patch.set_facecolor(SURF); _style(ax)
    _barres_empilees(ax, res, scs, annees, [k + "_pct" for k, _ in SECTEURS], unite="% du PIB")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=PAL[j]) for j in range(len(SECTEURS))],
              [lib for _, lib in SECTEURS], loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4,
              frameon=False, fontsize=8.5)
    ax.set_title("Répartition du PIB par secteur (% du PIB nominal)", loc="left", color=INK, fontsize=11)
    fig.tight_layout(); fig.savefig("pib_secteurs.png", facecolor=SURF); plt.close(fig)

    # --- Solde courant
    fig, ax = plt.subplots(figsize=(11, 6), dpi=150); fig.patch.set_facecolor(SURF); _style(ax)
    _barres_empilees(ax, res, scs, annees, [k + "_pct" for k, _ in BDP], cle_total="bdp_solde_courant_pct",
                     unite="% du PIB")
    ax.axhline(0, color=INK2, lw=0.8)
    h = [plt.Rectangle((0, 0), 1, 1, color=PAL[j]) for j in range(len(BDP))]
    h.append(plt.Line2D([], [], marker="D", color=INK, ls="", ms=7))
    ax.legend(h, [lib for _, lib in BDP] + ["Solde courant"], loc="upper center", bbox_to_anchor=(0.5, -0.12),
              ncol=3, frameon=False, fontsize=8.5)
    ax.set_title("Composition du solde courant (% du PIB)", loc="left", color=INK, fontsize=11)
    fig.tight_layout(); fig.savefig("solde_courant.png", facecolor=SURF); plt.close(fig)

    # --- Emploi et chômage par catégorie
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5), dpi=150); fig.patch.set_facecolor(SURF)
    styles = {"reference": "-", "double": "--", "double_fmi": "-.", "choc": ":", "monetaire": ":"}
    blocs = [("Chômage par sexe et par âge (%)",
              [("chomage_femmes", "Femmes"), ("chomage_hommes", "Hommes"), ("chomage_jeunes", "15-24 ans"),
               ("chomage_25plus", "25 ans et plus")]),
             ("Chômage des diplômés du supérieur et chômage total (%)",
              [("chomage_diplomes", "Diplômés du supérieur"), ("chomage", "Ensemble")]),
             ("Taux d'emploi (% de la population de 15 ans et plus)",
              [("taux_emploi_hommes", "Hommes"), ("taux_emploi_femmes", "Femmes"), ("taux_emploi", "Ensemble")])]
    for ax, (titre, series) in zip(axes.flat[:3], blocs):
        _style(ax)
        fins = []
        for j, (k, lib) in enumerate(series):
            for sc in scs:
                x = [l["annee"] for l in res[sc]]; y = [l[k] * 100 for l in res[sc]]
                ax.plot(x, y, color=PAL[j], ls=styles.get(sc, "-"), lw=2,
                        label=f"{lib} — {m.SCENARIOS[sc]}" if len(scs) > 1 else lib)
            fins.append([res[scs[0]][-1][k] * 100, lib, x[-1]])
        # étiquettes directes, écartées si elles se chevauchent
        fins.sort()
        ymin, ymax = ax.get_ylim(); ecart = 0.045 * (ymax - ymin)
        for i in range(1, len(fins)):
            fins[i][0] = max(fins[i][0], fins[i - 1][0] + ecart)
        for yv, lib, xv in fins:
            ax.annotate(lib, (xv, yv), xytext=(4, 0), textcoords="offset points", fontsize=8, color=INK,
                        va="center")
        ax.set_title(titre, loc="left", color=INK, fontsize=10)
        ax.set_xlim(2024, max(l["annee"] for l in res[scs[0]]) + 2.5)
    # structure par CSP
    ax = axes.flat[3]; _style(ax)
    _barres_empilees(ax, res, scs, annees, [k for k, _ in CSP])
    ax.set_title("Emploi par catégorie socioprofessionnelle (millions)", loc="left", color=INK, fontsize=10)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=PAL[j]) for j in range(len(CSP))],
              [lib for _, lib in CSP], loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1, frameon=False,
              fontsize=8)
    lg = [plt.Line2D([], [], color=INK2, ls=styles.get(sc, "-"), lw=2) for sc in scs]
    fig.legend(lg, [m.SCENARIOS[sc] for sc in scs], loc="upper center", ncol=len(scs), frameon=False, fontsize=9.5)
    fig.suptitle("MOSAIC-K Tunisie — emploi et chômage par catégorie de population", y=0.965, color=INK,
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.94]); fig.savefig("emploi_categories.png", facecolor=SURF); plt.close(fig)


if __name__ == "__main__":
    res = simuler()
    exporter(res)
    graphiques(res)
    r = res["reference"]
    print("Écart maximal PIB par secteurs − PIB : %.1e Md TND" % max(abs(l["ecart_pib_secteurs"]) for sc in res
                                                                   for l in res[sc]))
    for sc in ("reference", "double"):
        for l in (res[sc][0], res[sc][-1]):
            print(f"\n{m.SCENARIOS[sc]} — {l['annee']}")
            print("  PIB (% ) : " + " | ".join(f"{lib[:14]} {l[k + '_pct']:.1f}" for k, lib in SECTEURS))
            print(f"  Chômage : total {l['chomage']*100:.1f} | hommes {l['chomage_hommes']*100:.1f} | femmes "
                  f"{l['chomage_femmes']*100:.1f} | 15-24 ans {l['chomage_jeunes']*100:.1f} | diplômés "
                  f"{l['chomage_diplomes']*100:.1f} | taux d'emploi H {l['taux_emploi_hommes']*100:.1f} "
                  f"F {l['taux_emploi_femmes']*100:.1f}")
            print("  CSP (milliers) : " + " | ".join(f"{lib[:20]} {l[k]*1000:.0f}" for k, lib in CSP))
            print("  Solde courant (% PIB) : " + " | ".join(f"{lib[:16]} {l[k + '_pct']:.1f}" for k, lib in BDP)
                  + f" | TOTAL {l['bdp_solde_courant_pct']:.1f}")
