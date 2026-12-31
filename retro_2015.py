# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Test de MOSAIC-K sur le passé : simulation 2015-2024 à partir de la situation de fin 2014, face aux données
observées. Le modèle de 2024 n'est pas modifié : ce module remplace, le temps d'une simulation, les données de
calage de 2024 par celles de 2014, fixe l'année de départ à 2015, désactive ce qui n'existait pas avant 2025
(réforme du chèque, règles de prévention, Bourse observée) et applique les chocs extérieurs et les décisions
publiques observés, avec le taux de change officiel observé (dinar contre un panier 65 % euro, 35 % dollar).

Chaque donnée porte sa source ; « approx. » signale une valeur reconstituée (proportion de 2024 ramenée au PIB
de 2014, ou ordre de grandeur) faute de série publiée trouvée : ce sont les points faibles du test.

Usage :  python retro_2015.py        -> scores, retro_2015.csv
"""
import contextlib
import copy
import numpy as np

import modele as m
import donnees_tunisie as dt_

ANS = list(range(2015, 2025))
# Les flux de départ sont les moyennes de 2014 : ils décrivent l'économie au milieu de 2014, pas au 1er janvier
# 2015. La simulation part donc de la mi-2014 (deux trimestres de 2014 avant la période testée) ; partir du
# 1er janvier 2015 retirait un semestre de croissance nominale (environ −3 % sur tous les niveaux).
T0 = 2014.5
PIB14 = 85.3452          # Md TND, Banque mondiale WDI NY.GDP.MKTP.CN (estimation.py)
R = PIB14 / 159.7606     # PIB 2014 / PIB 2024 : échelle des données reconstituées

# =====================================================================================
# 1. Point de départ : fin 2014
# =====================================================================================
SOURCES_2014 = {}


def _d(cle, valeur, source):
    SOURCES_2014[cle] = (valeur, source)


_d("pib", PIB14, "Banque mondiale, WDI (PIB nominal 2014)")
_d("inflation", 0.0463, "Banque mondiale, WDI (IPC, moyenne 2014)")
_d("population", 10.983, "INS, recensement 2014")
_d("pop_active", 4.050, "Banque mondiale, WDI / OIT (population active 2014)")
_d("dette_publique", 0.5073 * PIB14, "FMI, WEO (dette brute des administrations, 50,7 % du PIB)")
_d("reserves", 13.097, "BCT : 13 097 MDT, 112 jours d'importation fin 2014")
_d("taux_directeur", 0.0475, "BCT (taux directeur relevé à 4,75 % en juin 2014)")
_d("transferts_bdp", 0.0467 * PIB14, "Banque mondiale, transferts reçus 4,67 % du PIB (FRED DDOI11TNA156NWDB)")
_d("ide", 0.017 * PIB14, "FMI, IDE 1,7 % du PIB (communiqué 18/232)")
_d("deficit", 0.037 * PIB14, "FMI, déficit 3,7 % du PIB, dons compris (communiqué 18/232)")
_d("importations", 0.532, "Banque mondiale WITS : importations de biens et services 26,7 Md$ / PIB 50,3 Md$")
_d("conso_publique", 0.190, "approx. : Banque mondiale, 20,0 % en 2016 (CEIC), ramené à 2014")
_d("variation_stocks", 0.0, "approx. : nulle")
# consommation des ménages : solde de l'identité (FBCF 21,5 %, exportations 43,0 %, WDI/WITS)
_d("conso_menages", 1 - 0.190 - 0.2154 - 0.0 - (0.4295 - 0.532), "solde : 1 − G − FBCF − ΔS − (X − M)")
_d("balance_biens_douane", -(24.793 - 16.760) * 1.6977, "Banque mondiale WITS : exportations FOB 16,76 Md$, "
   "importations CAF 24,79 Md$ ; 1,698 TND/$")
_d("deficit_energetique", -3.9, "approx. : ordre de grandeur du déficit énergétique 2014 (ONEM)")
_d("credit_bancaire", 118.6 / 159.7606 * 0.5981 / 0.6061 * PIB14,
   "Banque mondiale, crédit au secteur privé 59,8 % du PIB en 2014 (60,6 % en 2024), appliqué à l'encours 2024")
_d("depots", 0.70 * PIB14 - 9.0, "FMI : M3 ≈ 59,6 Md (rétropolé de 74,5 Md fin 2017) moins la monnaie fiduciaire")
_d("masse_monetaire_m3", 0.70 * PIB14, "FMI : M3 ≈ 59,6 Md (rétropolé de 74,5 Md fin 2017)")
_d("monnaie_fiduciaire", 9.0, "approx. : billets et pièces fin 2014 (BCT, ordre de grandeur)")
_d("refinancement", 5.0, "approx. : refinancement BCT moyen 2014 (ordre de grandeur)")
_d("masse_salariale", 0.124 * PIB14, "approx. : masse salariale publique 12,4 % du PIB (FMI : 15,0 % en 2017)")
_d("effectif_public", 0.59, "approx. : agents de la fonction publique 2014")
_d("dette_interieure_part", 0.37, "approx. : part intérieure de la dette publique fin 2014 (≈ 63 % extérieure)")
_d("diaspora", 1.3, "approx. : Tunisiens résidant à l'étranger (OTE)")
_d("demande_electricite", 17.5, "approx. : demande d'électricité 2014 (STEG)")
_d("capacite_gaz", 4.6, "approx. : capacité thermique 2014")
_d("capacite_renouvelable", 0.31, "approx. : éolien 245 MW + hydraulique 66 MW")
_d("dessalement", 60.0, "approx. : capacité de dessalement 2014")
_d("creances_classees_privees", 0.16, "approx. : taux de créances classées 2014")
_d("tunindex_trim", [5090.0] * 12, "TUNINDEX fin 2014 (5 090 points) ; Bourse observée désactivée")
# emploi : structure de 2024 appliquée à l'emploi total de 2014 (population active × (1 − chômage OIT 14,3 %))
_EMP14 = 4.050 * (1 - 0.1426)
for _k in ("emploi_agri", "emploi_manuf", "emploi_ind_nonmanuf", "emploi_services"):
    _d(_k, None, "approx. : structure de l'emploi 2024, emploi total 2014 (WDI)")
# données ramenées à l'échelle du PIB de 2014
for _k in ("credit_menages", "credit_consommation", "credit_habitat", "credit_cheque_menages", "credit_cheque_entreprises",
           "dette_ext_ent_privees", "benefices_cotees", "benefices_cotees_serie", "dividendes_cotees",
           "levees_actions"):
    _d(_k, "echelle", "approx. : valeur de 2024 × PIB 2014 / PIB 2024")

# hypothèses structurelles (HYPOTHESES de donnees_tunisie.py) : montants ramenés à 2014
FBCF14 = 0.2154 * PIB14
# pétrole brut 2014 : ≈2,8 Mt × 7,33 b/t × 99 $ × 1,70 TND/$ ≈ 3,4 Md, dont une partie raffinée par la STIR :
# exportations ≈ 3,0 Md (approx.) ; phosphate brut exporté ≈ 0,3 Md (approx.) ; pris sur l'industrie
EXPORT14 = dict(agriculture=2.4, industrie=22.9, services=0.4295 * PIB14 - 2.4 - 26.2, petrole=3.0, mines=0.3)

# =====================================================================================
# 2. Chocs extérieurs et décisions publiques observés, 2014-2024 (moyennes annuelles)
# =====================================================================================
OBS_EXO = dict(
    # inflation de la zone euro (Eurostat, IPCH) ; croissance : 0,7 × zone euro + 0,3 × monde (Eurostat, FMI)
    pi_w={2014: .004, 2015: .002, 2016: .002, 2017: .015, 2018: .018, 2019: .012, 2020: .003, 2021: .026, 2022: .084,
          2023: .054, 2024: .024},
    g_ea={2014: .014, 2015: .020, 2016: .019, 2017: .026, 2018: .018, 2019: .016, 2020: -.061, 2021: .059, 2022: .035,
          2023: .004, 2024: .009},
    g_monde={2014: .035, 2015: .034, 2016: .033, 2017: .038, 2018: .036, 2019: .028, 2020: -.028, 2021: .063, 2022: .035,
             2023: .033, 2024: .032},
    # taux d'intérêt mondial : rendement des bons du Trésor américain à 10 ans (Réserve fédérale)
    r_w={2014: .0254, 2015: .0214, 2016: .0184, 2017: .0233, 2018: .0291, 2019: .0214, 2020: .0089, 2021: .0145, 2022: .0295,
         2023: .0396, 2024: .0421},
    # 2013-2014 (second semestre 2014 simulé) : IPCH 2014 0,4 %, croissance zone euro 1,4 % (Eurostat), monde
    # 3,5 % (FMI), bons du Trésor américain 2,54 % (Réserve fédérale), Brent 2013 108,6 $ (EIA), FAO 2013 119,1 ;
    # billets et pièces 2014 : 9,0 Md / PIB (approx.) ; huile d'olive 2013 : approx., égale à 2014
    # Brent, $/baril (EIA) ; indice FAO des prix alimentaires
    brent={2013: 108.6, 2014: 99.0, 2015: 52.4, 2016: 43.7, 2017: 54.2, 2018: 71.3, 2019: 64.3, 2020: 41.8, 2021: 70.9,
           2022: 99.0, 2023: 82.5, 2024: 80.5},
    fao={2013: 119.1, 2014: 115.0, 2015: 93.0, 2016: 91.9, 2017: 98.0, 2018: 95.9, 2019: 95.1, 2020: 98.1, 2021: 125.7,
         2022: 144.5, 2023: 124.7, 2024: 122.0},
    # prix de l'huile d'olive vierge extra, €/kg (Espagne, Poolred / COI, moyennes annuelles, approx.) :
    # l'huile d'olive fait environ 45 % des exportations agroalimentaires tunisiennes
    olive={2013: 2.6, 2014: 2.6, 2015: 3.4, 2016: 3.1, 2017: 3.8, 2018: 2.9, 2019: 2.3, 2020: 2.1, 2021: 3.0, 2022: 3.6,
           2023: 7.3, 2024: 6.9},
    # recettes touristiques, Md TND (BCT, ONTT ; 2014 : 3,6 Md ; 2018 : 4,04 Md au 31 décembre)
    tourisme={2014: 3.63, 2015: 2.35, 2016: 2.32, 2017: 2.82, 2018: 4.04, 2019: 5.63, 2020: 2.04, 2021: 2.33,
              2022: 4.30, 2023: 6.89, 2024: 7.43},
    # IDE, % du PIB (FMI 2013-2017 et 2019-2020 ; Banque mondiale en $ convertis ensuite)
    # production de pétrole brut, kt (INS 2015-2023 ; 2014 et 2024 approx. : ONEM, 28 800 b/j en 2024)
    petrole={2014: 2760, 2015: 2547, 2016: 2429, 2017: 2055, 2018: 1987, 2019: 1824, 2020: 1686, 2021: 2041,
             2022: 1755, 2023: 1662, 2024: 1430},
    # production de phosphate de la CPG, Mt (approx. : presse et rapports de la CPG)
    phosphate={2014: 3.8, 2015: 2.8, 2016: 3.7, 2017: 4.1, 2018: 3.3, 2019: 4.1, 2020: 3.1, 2021: 3.7,
               2022: 3.6, 2023: 3.2, 2024: 3.4},
    ide={2014: .017, 2015: .018, 2016: .020, 2017: .025, 2018: .024, 2019: .021, 2020: .016, 2021: .012, 2022: .014,
         2023: .015, 2024: .015},
    # récoltes : céréales (Mt) et huile d'olive de la campagne qui s'achève (kt), ministère de l'Agriculture
    cereales={2014: 2.3, 2015: 1.3, 2016: 1.3, 2017: 1.6, 2018: 1.4, 2019: 2.4, 2020: 1.6, 2021: 1.6, 2022: 0.75,
              2023: 0.6, 2024: 1.15},
    huile={2014: 70, 2015: 340, 2016: 140, 2017: 100, 2018: 280, 2019: 140, 2020: 350, 2021: 140, 2022: 240,
           2023: 180, 2024: 220},
    # billets et pièces / PIB (BCT ; 2014-2019 approx., interpolé ; 2024 : 14,1 %)
    k_cash={2014: .105, 2015: .111, 2016: .115, 2017: .118, 2018: .120, 2019: .118, 2020: .135, 2021: .138, 2022: .135,
            2023: .138, 2024: .1414},
    # financement direct du Trésor par la BCT, Md TND (loi de finances complémentaire 2020 ; loi 2024)
    fin_bct={2020: 2.81, 2024: 7.0},
)
# taux directeur de la BCT (date d'effet, taux)
TAUX_BCT = [[2015.0, .0475], [2015.75, .0425], [2017.25, .0475], [2017.42, .05], [2018.17, .0575],
            [2018.42, .0675], [2019.13, .0775], [2020.25, .0675], [2020.75, .0625], [2022.42, .07],
            [2022.83, .0725], [2023.0, .08]]
# taux de change moyens : TND/$ (Banque mondiale WDI ; 2024 : CNUCED) ; $/€ (BCE)
TND_USD = {2014: 1.6977, 2015: 1.9616, 2016: 2.1480, 2017: 2.4194, 2018: 2.6469, 2019: 2.9344, 2020: 2.8124,
           2021: 2.7945, 2022: 3.1036, 2023: 3.1062, 2024: 3.112}
USD_EUR = {2014: 1.3285, 2015: 1.1095, 2016: 1.1069, 2017: 1.1297, 2018: 1.1810, 2019: 1.1195, 2020: 1.1422,
           2021: 1.1827, 2022: 1.0530, 2023: 1.0813, 2024: 1.0824}
TND_EUR = {a: TND_USD[a] * USD_EUR[a] for a in TND_USD}
PANIER = {a: 0.65 * TND_EUR[a] + 0.35 * TND_USD[a] for a in TND_USD}

# =====================================================================================
# 3. Séries à reproduire
# =====================================================================================
OBS = dict(
    croissance=dict(zip(ANS, [0.97, 1.12, 2.25, 2.61, 1.55, -8.98, 4.74, 2.75, 0.18, 1.61]),
                    src="Banque mondiale, WDI"),
    inflation=dict(zip(ANS, [4.44, 3.63, 5.31, 7.31, 6.72, 5.63, 5.71, 8.31, 9.33, 7.21]),
                   src="Banque mondiale, WDI (IPC, moyenne annuelle)"),
    dette=dict(zip(ANS, [52.40, 58.91, 67.10, 72.91, 67.30, 77.71, 79.73, 82.99, 84.01, 83.39]),
               src="FMI, WEO (dette brute des administrations, % du PIB)"),
    deficit_energetique=dict({2021: -5.220, 2022: -10.566, 2023: -9.666, 2024: -10.8},
                             src="INS (balance commerciale énergétique, Md TND)"),
    solde_courant=dict(zip(ANS, [-9.14, -9.71, -9.68, -10.80, -8.08, -5.97, -5.97, -9.00, -2.14, -1.29]),
                       src="FMI (via FRED TUNBCAGDPGDPPT), % du PIB"),
    chomage=dict(zip(ANS, [15.16, 15.56, 15.33, 15.46, 17.15, 17.65, 16.63, 15.30, 15.11, 15.34]),
                 src="Banque mondiale, WDI (OIT)"),
    change_panier=dict({a: PANIER[a] for a in ANS}, src="WDI et BCE (65 % euro, 35 % dollar)"),
    reserves_jours=dict({2015: 117, 2018: 77, 2019: 106, 2020: 161, 2021: 133, 2022: 97, 2024: 121},
                        src="BCT (indicateurs monétaires, dates proches de la fin d'année)"),
)
# PIB nominal, Md TND (Banque mondiale, WDI NY.GDP.MKTP.CN, via estimation.py)
import estimation as _es
OBS["pib_nominal"] = dict(zip(ANS, [v / 1e9 for v in _es.PIB_NOMINAL[-10:]]), src="Banque mondiale, WDI NY.GDP.MKTP.CN")
RETOURNEMENTS = {2015: "attentats : croissance < 1,5 %", 2016: "dépréciation 2016-2018 : change +9 %/an",
                 2020: "Covid : croissance < −5 %", 2022: "inflation > 8 % en 2022-2023"}


# =====================================================================================
# 4. Construction du modèle de 2015
# =====================================================================================
def _interp(serie, t):
    """Interpolation linéaire d'une série annuelle placée en milieu d'année."""
    ks = sorted(serie)
    x = t - 0.5
    if x <= ks[0]:
        return serie[ks[0]]
    if x >= ks[-1]:
        return serie[ks[-1]]
    a = int(np.floor(x)); w = x - a
    return serie[a] * (1 - w) + serie[a + 1] * w


# part des produits raffinés dans la valeur des importations d'énergie (ONEM : 3,9 Mt de produits importés en
# 2024, contre 2,7 Mtep de gaz algérien acheté) : fixée avant le test, non ajustée
W_PROD = 0.65
# gasoil, port de New York (ULSD), moyenne annuelle en $/gallon (EIA, EER_EPD2DXL0_PF4_RGC_DPG)
GASOIL = {2013: 2.966, 2014: 2.707, 2015: 1.575, 2016: 1.321, 2017: 1.620, 2018: 2.047, 2019: 1.884, 2020: 1.195,
          2021: 2.017, 2022: 3.509, 2023: 2.734, 2024: 2.365, 2025: 2.222}
ENV_BASE = {2020: 2.4, 2021: 2.2, 2022: 3.771, 2023: 3.805, 2024: 3.601}


def exo_retro(change_impose=True, regl=None):
    """Hypothèses exogènes observées 2015-2024 (trimestrielles pour le change)."""
    regl = regl or {}
    o = OBS_EXO
    e0 = _interp(PANIER, T0)
    gas0 = 0.5 * (o["brent"][2014] + o["brent"][2014])
    # indices de récolte et de tourisme (2014 = 1)
    rec = {a: 0.5 * o["cereales"][a] / o["cereales"][2014] + 0.5 * o["huile"][a] / np.mean(list(o["huile"].values()))
           for a in o["cereales"]}
    rec14 = rec[2014]
    hicp = {2013: 1 / (1 + o["pi_w"][2014]), 2014: 1.0}
    for a in ANS:
        hicp[a] = hicp[a - 1] * (1 + o["pi_w"][a])
    tour_reel = {a: o["tourisme"][a] / TND_EUR[a] / hicp[a] / (o["tourisme"][2014] / TND_EUR[2014]) for a in hicp if a >= 2014}

    def f(an):
        y = int(np.floor(an + 1e-9))
        y = min(max(y, 2014), 2024)
        d = m._exo_base(y)
        d.update(
            pi_w=o["pi_w"][y], g_w=0.7 * o["g_ea"][y] + 0.3 * o["g_monde"][y], r_w=o["r_w"][y],
            # taux de croissance logarithmiques : le modèle les cumule trimestre par trimestre
            oil_g=(np.log(o["brent"][y] / o["brent"][y - 1]) - o["pi_w"][y]),
            food_prem=np.log(o["fao"][y] / o["fao"][y - 1]) - o["pi_w"][y],
            xprem=np.array([0.45 * (np.log(o["olive"][y] / o["olive"][y - 1]) - o["pi_w"][y]), 0, 0, 0, 0, 0, 0]),
            # énergie importée : gaz (contrats indexés sur le pétrole avec retard : moyenne du Brent de l'année et de
            # l'année précédente) et produits raffinés (gasoil, essence : prix de l'année), part w_prod en valeur
            # (section 93 : les deux prix sont désormais séparés dans le modèle, part w_carb = W_PROD)
            gas_idx=0.5 * (o["brent"][y] + o["brent"][y - 1]) / gas0 / hicp[y - 1],
            carb_idx=GASOIL[y] / GASOIL[2014] / hicp[y - 1],
            # récoltes : céréales et olives font environ 35 % de la production agricole
            rain=1 + regl.get("rain_el", 0.35) * (rec[y] / rec14 - 1),
            # tourisme : 45 % des exportations de services (Banque mondiale WITS 2013-2014)
            tour=1 + 0.45 * (tour_reel[y] - 1),
            fdi_mult=o["ide"][y] / 0.017,
            q_oil=o["petrole"][y] / o["petrole"][2014], q_mine=o["phosphate"][y] / o["phosphate"][2014],
            k_cash=o["k_cash"][y], fin_bct=o["fin_bct"].get(y, 0.0), reforme_cheque=0.0,
            wo_extra=np.zeros(m.NB), perte_patrimoine=np.zeros(2), CAR_T_add=0.0,
            des_add=0.0, ren_GW=0.0, bourse_observee=0.0,
            # financements extérieurs officiels de l'État (FMI, Banque mondiale, BAD, UE), % du PIB : abondants
            # en 2015-2021, presque taris ensuite (pas de programme FMI, marchés fermés) — paramètre recalé
            # compensation des produits de base réalisée (MDT → milliards ; lois de règlement et rapports sur la
            # compensation, ministère des Finances) : enveloppe budgétaire fixe des filières encadrées, avec 2020
            # pour référence (avant 2020 les montants sont incomplets : pas d'enveloppe, le bloc reste neutre)
            fe_enveloppe=ENV_BASE.get(y), fe_an_ref=(2020 if y >= 2020 else None),
            conc=(regl.get("conc", 0.0) if y <= 2021 else 0.0)
                 # instrument de financement rapide du FMI, avril 2020 : 545,2 M DTS = 745 M$ = 2 159 MDT (FMI, communiqué 20/144)
                 + (2.159 / OBS["pib_nominal"][2020] if y == 2020 else 0.0),
            # politique de change : glissement piloté par la BCT pendant le programme du FMI (mai 2016 -
            # avril 2020 : « flexibilité accrue du dinar »), stabilisation ensuite — paramètre estimé
            glissement=regl.get("glissement", 0.0) if 2016 <= y <= 2019 else 0.0,
            # filières encadrées : prix à la production revalorisés quand la marge se dégrade (lait : 2015-2019,
            # août 2020, avril 2021, février 2023 ; céréales : 2022-2023)
            fe_pol=1.0,
        )
        # confinement de 2020 (INS : PIB du 2e trimestre 2020 −21,6 % sur un an) : épargne forcée des ménages
        # et report d'investissement ; second confinement partiel au printemps 2021
        q = round((an - np.floor(an + 1e-9)) * 4)
        conf = {(2020, 1): 0.18, (2020, 2): 0.06, (2020, 3): 0.03, (2021, 0): 0.03, (2021, 1): 0.03}
        d["confinement"] = conf.get((int(np.floor(an + 1e-9)), q), 0.0)
        if d["confinement"] > 0:
            d["kshift"] = -0.30
        # arrêt de la production exportatrice (usines fermées, commandes européennes suspendues) : exportations
        # industrielles −11,7 % en valeur en 2020 (INS), concentrées au 2e trimestre ; part perdue par trimestre
        arret = {(2020, 1): regl.get("arret_t2", 0.40), (2020, 2): regl.get("arret_t2", 0.40) * 0.3,
                 (2020, 3): regl.get("arret_t2", 0.40) * 0.1}
        d["arret_x"] = arret.get((int(np.floor(an + 1e-9)), q), 0.0)
        if change_impose:
            d["e_obs"] = _interp(PANIER, an) / e0
        return d
    f.trimestriel = True
    return f


@contextlib.contextmanager
def donnees_2014():
    """Remplace, le temps d'un bloc, les données de calage de 2024 par celles de 2014."""
    D, HY = dt_.D, dt_.HYPOTHESES
    sauve_D = {k: copy.deepcopy(v["valeur"]) for k, v in D.items()}
    sauve_HY = copy.deepcopy(HY)
    sauve_tr = m.dx.tranches
    dt_.DEPART_ACTIF = False
    try:
        emp24 = {k: D[k]["valeur"] for k in ("emploi_agri", "emploi_manuf", "emploi_ind_nonmanuf", "emploi_services")}
        tot24 = sum(emp24.values())
        for k, (v, src) in SOURCES_2014.items():
            if k in emp24:
                D[k]["valeur"] = emp24[k] / tot24 * _EMP14
            elif v == "echelle":
                x = D[k]["valeur"]
                D[k]["valeur"] = [a * R for a in x] if isinstance(x, list) else x * R
            else:
                D[k]["valeur"] = v
        D["effectif_public"]["valeur"] = min(D["effectif_public"]["valeur"], 0.9 * D["emploi_services"]["valeur"])
        f = HY["fbcf"]; tot = sum(f.values())
        for k in f:
            f[k] = f[k] / tot * FBCF14
        HY["exportations"].update(EXPORT14)
        for k in ("dette_int_bct", "dette_int_non_bancaires", "credit_entreprise_publique_energie",
                  "credit_agriculture", "dette_ext_energie", "depots_non_residents", "devises_informelles"):
            HY[k] = HY[k] * R
        HY["dette_int_bct"] = 0.5           # pas de financement direct du Trésor avant 2020

        def tranches(dette_ext_totale, an0=2015):
            parts = [("marche", 0.15, 8, 0.055, 0.0), ("multi", 0.60, 15, 0.033, 0.44), ("bil", 0.25, 20, 0.015, 0.0)]
            return [dict(nom=c, cat=c, enc=p * dette_ext_totale, taux=t, var=v,
                         ech={an0 + k: p * dette_ext_totale / n for k in range(n)}) for c, p, n, t, v in parts]
        m.dx.tranches = tranches
        yield
    finally:
        for k, v in sauve_D.items():
            D[k]["valeur"] = v
        HY.clear(); HY.update(sauve_HY)
        m.dx.tranches = sauve_tr
        dt_.DEPART_ACTIF = True


def parametres_2015(regl=None):
    P = m.parametres()
    P.update(an0=T0, an1=2025, taux_directeur_bct=TAUX_BCT, an_regles=9999.0,
             sub_E0=4.019 * R, tunindex0=5090.0, cap_bvmt0=17.3, pr0=0.02, mort_g0=0.05,
             # part importée du gaz : 60 % en 2024 dans le modèle, en hausse de 3 % par an (déclin du gaz
             # national) : 0,60 / 1,03^10 ≈ 0,45 en 2014
             s_imp0=0.60 / 1.03 ** 10,
             # pénuries de produits encadrés : aucune en 2014 ; trajectoire observée (bloc distributif) ensuite
             pen_cal=0.0, rat_hist=0.0,
             # taux d'activité : part découragée nulle au départ (taux d'activité de 2014 proche de la moyenne 2015-2019)
             part_d0=0.0,
             # inflation des coûts en régime au départ (marge cible) : 0,03, retenue avec le PIB nominal dans la perte
             pi_lag=0.03,
             # bénéfice des banques : pas de calage des commissions sur 2014 (donnée non reprise)
             benef_b0=None)
    D = m._dist.calibrage_modele()
    D.update(pen_an=[2014.0, 2021.0, 2022.0, 2023.0, 2024.0, 2025.0, 2026.0],
             pen_s=[0.0, 0.0, 0.05, 0.30, 0.40, 0.30, 0.25])
    P["dist"] = D
    for k, v in (regl or {}).items():
        if k == "psi_ip_mult":
            P["psi_ip"] = P["psi_ip"] * v
        elif k in P:
            P[k] = v
    return P


def simuler(change_impose=True, regl=None):
    """Simulation 2015-2024 ; renvoie l'historique trimestriel et les séries annuelles du modèle."""
    with donnees_2014():
        M = m.MosaicK(P=parametres_2015(regl), exo=exo_retro(change_impose, regl))
        H = M.simuler()
    return H, annuel(H)


def annuel(H):
    """Séries annuelles comparables aux observations."""
    out = {k: {} for k in ("croissance", "inflation", "dette", "solde_courant", "chomage", "change_panier",
                           "reserves_jours", "pib_nominal")}
    e14 = _interp(PANIER, T0)
    for a in ANS:
        q = [h for h in H if a < h["an"] <= a + 1 + 1e-9]
        q0 = [h for h in H if a - 1 < h["an"] <= a + 1e-9]
        if len(q) < 4:
            continue
        Y = sum(h["GDPr"] for h in q) if "GDPr" in q[0] else None
        Y0 = sum(h["GDPr"] for h in q0) if q0 and "GDPr" in q0[0] else None
        if len(q0) < 4:                     # 2015 : le niveau de départ est celui de 2014
            Y0 = 4 * PIB14
        out["croissance"][a] = 100 * (Y / Y0 - 1)
        out["inflation"][a] = 100 * float(np.mean([h["infl"] for h in q]))
        out["dette"][a] = 100 * q[-1]["debt_pub"]
        out["solde_courant"][a] = 100 * sum(h["CA"] for h in q) / sum(h["GDP"] for h in q) if "CA" in q[0] else np.nan
        out["chomage"][a] = 100 * float(np.mean([h["unemp"] for h in q]))
        out["change_panier"][a] = float(np.mean([h["e"] for h in q])) * e14
        out["reserves_jours"][a] = 30.4 * q[-1]["cover"]
        out["pib_nominal"][a] = float(np.mean([h["GDP"] for h in q]))
    return out


# =====================================================================================
# 5. Écarts et critères de réussite (décidés avec l'utilisateur, décembre 2026)
# =====================================================================================
def ecarts(A, ans=ANS):
    """Pour chaque série : biais moyen, écart quadratique moyen, corrélation des variations annuelles."""
    res = {}
    for k, ser in A.items():
        o = OBS.get(k)
        if o is None:
            continue
        paires = [(ser[a], o[a]) for a in ans if a in ser and isinstance(o.get(a), (int, float)) and np.isfinite(ser[a])]
        if not paires:
            continue
        mo, ob = np.array(paires).T
        d = mo - ob
        if k == "change_panier":
            d = 100 * d / ob                       # en % pour le change
        dm, do = np.diff(mo), np.diff(ob)
        corr = float(np.corrcoef(dm, do)[0, 1]) if len(dm) > 2 and np.std(dm) > 0 and np.std(do) > 0 else np.nan
        res[k] = dict(biais=float(d.mean()), rmse=float(np.sqrt((d ** 2).mean())), ecart_max=float(np.abs(d).max()),
                      corr_variations=corr, n=len(d))
    return res


def criteres(A, A_libre):
    """Verdict sur les quatre critères retenus. A : change imposé ; A_libre : change calculé par le modèle."""
    o = OBS
    c = {}
    # 1. taux de change (passage de contrôle, change libre) : écart < 15 % chaque année
    err = [abs(A_libre["change_panier"][a] / PANIER[a] - 1) for a in ANS]
    c["change"] = dict(ok=max(err) < 0.15, detail="écart maximal %.0f %% (seuil 15 %%)" % (100 * max(err)))
    # 2. retournements
    dep = [(A_libre["change_panier"][a] / A_libre["change_panier"][a - 1] - 1) for a in (2016, 2017, 2018)]
    tests = {
        "2015 : croissance < 1,5 %": A["croissance"][2015] < 1.5,
        "2016-2018 : dépréciation ≥ 6 %/an (change libre)": min(dep) >= 0.06,
        "2020 : croissance < −5 %": A["croissance"][2020] < -5,
        "2021 : reprise (croissance > 0)": A["croissance"][2021] > 0,
        "2022-2023 : inflation > 8 %": min(A["inflation"][2022], A["inflation"][2023]) > 8,
    }
    c["retournements"] = dict(ok=all(tests.values()), detail=tests)
    # 3. inflation à moins de 2 points chaque année
    ei = [abs(A["inflation"][a] - o["inflation"][a]) for a in ANS]
    c["inflation"] = dict(ok=max(ei) < 2.0, detail="écart maximal %.1f pt ; années hors seuil : %s"
                          % (max(ei), [a for a, x in zip(ANS, ei) if x >= 2.0]))
    # 4. dette publique : < 5 points fin 2024 et trajectoire (corrélation des variations > 0,5)
    e24 = A["dette"][2024] - o["dette"][2024]
    dm = np.diff([A["dette"][a] for a in ANS]); do = np.diff([o["dette"][a] for a in ANS])
    r = float(np.corrcoef(dm, do)[0, 1])
    c["dette"] = dict(ok=abs(e24) < 5 and r > 0.5, detail="écart 2024 %.1f pt ; corrélation des variations %.2f" % (e24, r))
    return c


def perte(regl, ans=range(2015, 2020)):
    """Fonction de perte du recalage (2015-2019 seulement)."""
    try:
        _, A = simuler(True, regl)
    except Exception:
        return 1e6
    L = 0.0
    for a in ans:
        L += (A["inflation"][a] - OBS["inflation"][a]) ** 2
        L += 0.25 * (A["dette"][a] - OBS["dette"][a]) ** 2
        L += 0.5 * (A["solde_courant"][a] - OBS["solde_courant"][a]) ** 2
        L += 0.25 * (A["croissance"][a] - OBS["croissance"][a]) ** 2
        # PIB nominal (écart en %, poids 0,1) : il fixe tous les ratios
        L += 0.1 * (100 * np.log(A["pib_nominal"][a] / OBS["pib_nominal"][a])) ** 2
        if isinstance(OBS["reserves_jours"].get(a), (int, float)):
            L += 0.01 * (A["reserves_jours"][a] - OBS["reserves_jours"][a]) ** 2
    return float(L)


if __name__ == "__main__":
    H, A = simuler()
    for k, ser in A.items():
        print("%-15s" % k, " ".join("%7.2f" % ser.get(a, np.nan) for a in ANS))
        if k in OBS:
            print("%-15s" % "  observé", " ".join("%7.2f" % OBS[k].get(a, np.nan) if isinstance(OBS[k].get(a), (int, float)) else "    —  " for a in ANS))
