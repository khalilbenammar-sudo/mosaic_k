# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Inflation par catégorie de ménages, inégalités (Gini) et pauvreté par région pour MOSAIC-K.

Données (INS et confrontation externe) :
  * pondérations et indices des 12 groupes de l'IPC (base 2015), décembre 2021 à août 2026 (notes de l'INS) ;
  * dépense par personne par quintile, par région et par milieu, part de l'alimentation, pauvreté et Gini
    par région (EBCNV 2021, INS ; part de l'alimentation par quintile et région : UNICEF sur les microdonnées) ;
  * Gini, pauvreté, inflation confrontés à la Banque mondiale, au FMI et à l'UNICEF (voir CONFRONTATION).

Méthode :
  1. Paniers par catégorie (12 groupes). La part de l'alimentation de chaque catégorie vient de l'enquête ; les
     autres groupes suivent une courbe d'Engel w_g ∝ W_g (x/x̄)^(η_g − 1) (élasticités-dépense η_g usuelles),
     recalée pour que la moyenne pondérée par la dépense des quintiles redonne les pondérations de l'IPC.
  2. Indice des prix de chaque catégorie = Σ_g w_g × indice du groupe g (Laspeyres, comme l'INS).
     Passé : indices observés des 12 groupes. Avenir (modèle) : chaque groupe suit une combinaison fixe des prix à
     la consommation des 5 branches du modèle (agriculture, industrie, énergie, BTP, services).
  3. Dépense des quintiles = combinaison fixe de la consommation des ménages formels (H1) et modestes (H2) du
     modèle ; Gini = Gini entre quintiles × facteur calé sur le Gini de l'INS (35,3 en 2021).
  4. Régions : dépense log-normale (moyenne et Gini de l'enquête) ; seuil effectif calé sur le taux de pauvreté
     2021 de chaque région ; la dépense de chaque région suit celle des quintiles où vivent ses habitants.
"""
import math
import numpy as np

# ------------------------------------------------------------------ IPC : 12 groupes (INS, base 2015 = 100)
GROUPES = ["Alimentation à prix encadrés", "Alimentation à prix libres", "Boissons alcoolisées et tabac", "Habillement et chaussures",
           "Logement, eau, gaz, électricité", "Meubles et articles de ménage", "Santé", "Transports",
           "Communications", "Loisirs et culture", "Enseignement", "Restaurants et hôtels",
           "Autres biens et services"]
GROUPES_COURTS = ["Alim. encadrée", "Alim. libre", "Tabac", "Habillement", "Logement-énergie", "Meubles", "Santé", "Transports",
                  "Communications", "Loisirs", "Enseignement", "Restaurants", "Autres"]
POND_IPC = np.array([26.2, 2.8, 7.4, 19.0, 5.9, 5.8, 12.7, 4.6, 2.1, 3.2, 4.6, 5.6])
POND_IPC = POND_IPC / POND_IPC.sum()
POND_IPC12 = POND_IPC.copy()
# niveaux d'indice (INS, notes mensuelles de l'IPC) et indice d'ensemble publié
INDICES_IPC = {
    "2021-12": ([142.2, 177.0, 164.2, 136.1, 147.5, 138.6, 136.9, 105.7, 131.1, 159.1, 163.2, 157.3], 143.5),
    "2022-12": ([163.0, 188.8, 179.8, 145.6, 164.9, 144.2, 153.0, 108.1, 141.1, 170.6, 179.3, 173.3], 158.0),
    "2023-12": ([183.0, 205.6, 197.3, 152.2, 177.9, 150.5, 159.6, 109.9, 148.3, 186.8, 199.1, 189.2], 170.8),
    "2024-12": ([196.2, 206.7, 216.4, 158.5, 187.7, 163.2, 165.6, 112.3, 159.1, 197.5, 222.3, 199.8], 181.3),
    "2025-12": ([208.3, 207.3, 236.1, 163.9, 196.8, 169.2, 170.3, 112.9, 166.0, 208.3, 235.7, 211.4], 190.3),
    "2026-04": ([219.2, 207.9, 243.0, 166.1, 199.4, 170.3, 171.4, 113.1, 167.5, 208.8, 239.9, 214.4], 194.8),
    "2026-08": ([221.9, 210.3, 237.1, 169.5, 203.5, 173.6, 173.1, 113.3, 170.8, 210.9, 249.4, 218.3], 197.3),
}
# alimentation à prix encadrés (pain, semoule, huile, sucre, lait subventionnés) et à prix libres :
# glissement annuel en décembre (INS) ; 4,4 % de la consommation des ménages en 2015-2016, 8,3 % pour le premier
# quintile (Banque mondiale, Revue des dépenses publiques 2020), soit 15 % de la pondération alimentaire de l'IPC.
PART_ENCADRE = 4.4 / 28.9          # part des produits encadrés dans la dépense alimentaire (2015-2016)
RATIO_ENC_Q1 = 8.3 / 4.4           # premier quintile / ensemble
GLIS_ENCADRE = {"2022-12": 0.010, "2023-12": 0.033, "2024-12": 0.013, "2025-12": 0.003, "2026-04": 0.002,
                "2026-08": 0.002}
INDICE_ENC_2021 = 110.0            # hypothèse : prix encadrés quasi gelés de 2015 à 2021 (+10 %)

# ------------------------------------------------------------------ pénuries et marché parallèle
# Depuis mi-2022, les produits subventionnés (sucre, farine, semoule, riz, huile végétale, lait, café) manquent
# souvent dans les circuits officiels ; les ménages se rabattent sur des substituts non subventionnés, importés ou
# revendus hors circuit (marché parallèle, spéculation), à un prix bien supérieur au prix officiel. L'IPC de l'INS
# relève le prix officiel : il ne voit pas ce surcoût. On distingue donc l'inflation officielle et l'inflation
# « vécue », où le prix effectif des produits encadrés est p_adm × [(1 − s) + s × m] :
#   s : part des achats de produits encadrés faite hors circuit officiel (pénurie) ;
#   m : prix du substitut / prix officiel (sucre : 1,4 DT pour les ménages contre 2,9 DT pour les professionnels,
#       ministère du Commerce, mars 2026 ; café porté de 14,6 à 19,8 DT/kg en 2023 avant de réapparaître).
# HYPOTHÈSES (aucune statistique officielle ne mesure s) : pénuries ponctuelles fin 2021, généralisées en 2022
# (53 % des Tunisiens interrogés fin 2022 ne trouvaient pas les aliments nécessaires dans leurs commerces
# habituels), au plus fort en 2023 (rationnement des subventions : dépenses alimentaires du 1er trimestre 2023
# dix fois inférieures à celles de 2022, selon Carnegie), persistantes en 2024-2026 (sucre en mars 2026, riz,
# farine, semoule, thé et huile subventionnée en novembre 2026).
PENURIE_HIST = {"2021-12": 0.05, "2022-12": 0.30, "2023-12": 0.40, "2024-12": 0.30, "2025-12": 0.25,
                "2026-04": 0.30, "2026-08": 0.25}
M_SUBST_2023 = 2.0                 # prix du substitut / prix officiel fin 2023 (hypothèse, d'après le sucre)
PENURIE_MODELE = [(2024.0, 0.40), (2025.0, 0.30), (2026.0, 0.25), (2027.0, 0.27)]   # trajectoire observée retenue
ALIM_VULNERABLE = 45.0             # ménage « très alimentaire » : 45 % du budget (UNICEF : seuil de 40 %)
SOURCES_IPC = ("INS, notes de l'IPC base 2015 : décembre 2021 à 2025, avril et août 2026. Les indices de groupe "
               "redonnent l'indice d'ensemble publié à 0,2 point près.")

# élasticités-dépense des groupes non alimentaires (ordres de grandeur usuels des enquêtes budget des pays à
# revenu intermédiaire ; > 1 : bien dont la part monte avec le niveau de vie)
ETA = np.array([np.nan, np.nan, 0.9, 1.0, 0.85, 1.2, 1.1, 1.35, 0.95, 1.4, 1.3, 1.4, 1.1])

# prix des groupes en fonction des prix à la consommation des 5 branches du modèle (A, I, E, C, S)
#                A     I     E     C     S
MAP_BRANCHES = np.array([
    [0.00, 0.00, 0.00, 0.00, 0.00],   # alimentation encadrée : prix administré (croissance dist_g_enc)
    [0.45, 0.55, 0.00, 0.00, 0.00],   # alimentation libre : produits agricoles et agroalimentaires
    [0.00, 1.00, 0.00, 0.00, 0.00],   # tabac
    [0.00, 1.00, 0.00, 0.00, 0.00],   # habillement
    [0.00, 0.05, 0.40, 0.05, 0.50],   # logement : électricité, gaz, eau ; loyers et entretien
    [0.00, 1.00, 0.00, 0.00, 0.00],   # meubles
    [0.00, 0.40, 0.00, 0.00, 0.60],   # santé : médicaments et soins
    [0.00, 0.35, 0.35, 0.00, 0.30],   # transports : véhicules, carburants, services
    [0.00, 0.00, 0.00, 0.00, 1.00],   # communications
    [0.00, 0.50, 0.00, 0.00, 0.50],   # loisirs
    [0.00, 0.00, 0.00, 0.00, 1.00],   # enseignement
    [0.30, 0.00, 0.00, 0.00, 0.70],   # restaurants et hôtels
    [0.00, 0.50, 0.00, 0.00, 0.50],   # autres
])
# branches de ressources (pétrole brut, phosphate) : pas d'achat direct des ménages
MAP_BRANCHES = np.hstack([MAP_BRANCHES, np.zeros((MAP_BRANCHES.shape[0], 2))])

# ------------------------------------------------------------------ EBCNV 2021 (INS ; UNICEF microdonnées)
QUINTILES = ["Q1 (20 % les plus modestes)", "Q2", "Q3", "Q4", "Q5 (20 % les plus aisés)"]
DEP_Q = np.array([2014.0, 3258.0, 4382.0, 5921.0, 11767.0])      # DT par personne et par an, 2021
DEP_MOY = 5468.0
ALIM_Q = np.array([35.01, 32.99, 31.52, 29.62, 26.01])           # % du budget (moyenne des ménages)
REGIONS = ["Grand Tunis", "Nord-Est", "Nord-Ouest", "Centre-Est", "Centre-Ouest", "Sud-Est", "Sud-Ouest"]
DEP_R = np.array([6874.0, 5057.0, 4493.0, 6130.0, 3614.0, 4675.0, 4847.0])
POP_R = np.array([24.4, 14.1, 10.1, 24.0, 12.9, 9.1, 5.5]) / 100
ALIM_R = np.array([29.15, 30.35, 34.93, 30.71, 33.18, 30.57, 31.12])
POV_R = np.array([4.7, 15.2, 22.5, 13.2, 37.0, 23.2, 18.1]) / 100
POV_R_2015 = np.array([5.3, 11.6, 28.4, 11.5, 30.8, 18.6, 17.6]) / 100
POV_R_UNICEF_2023 = np.array([5.5, 16.7, 25.2, 14.8, 40.1, 25.1, 20.6]) / 100   # UNICEF (2024), microsimulation
GINI_R = np.array([30.4, 31.5, 34.7, 36.8, 34.4, 32.7, 32.7]) / 100
MILIEUX = ["Urbain", "Rural"]
DEP_M = np.array([6141.0, 4041.0])
POP_M = np.array([0.68, 0.32])
POV_M = np.array([12.7, 24.8]) / 100
GINI_INS = 0.353            # 2021 (36,5 en 2015)
POV_NAT = 0.166             # 2021 (15,2 en 2015)
SEUIL = 2536.0              # DT par personne et par an, 2021

# part de chaque quintile de dépense dans la consommation des ménages formels (H1) et modestes (H2) du modèle :
# les ménages modestes, informels et récepteurs de transferts (44 % de la consommation) pèsent surtout dans le bas
# de la distribution (89 % de la dépense du premier quintile, 18 % de celle du dernier) — hypothèse.
D_H2 = np.array([0.15, 0.21, 0.24, 0.22, 0.18])

CONFRONTATION = [
    # (indicateur, valeur INS, source INS, valeur externe, source externe, lecture)
    ("Indice de Gini 2021", "35,3", "INS, EBCNV 2021 (dépense totale par personne)", "33,7",
     "Banque mondiale, Poverty and Inequality Platform (consommation par personne)",
     "Écart de définition de l'agrégat de bien-être ; l'INS voit une baisse depuis 2015 (36,5), la Banque mondiale "
     "une hausse (32,8). Le sens de l'évolution n'est pas établi."),
    ("Indice de Gini 2015", "36,5", "INS, EBCNV 2015", "32,8",
     "Banque mondiale (WDI SI.POV.GINI) ; AFD (Boughzala et al.)",
     "Même écart de niveau en 2015. La Banque mondiale publie aussi 33,9 pour 2010 (fiche 2019) et 38,5 (WDI) : "
     "ses propres séries ne concordent pas."),
    ("Pénuries de produits subventionnés", "non mesurées", "INS : l'IPC relève le prix officiel",
     "53 % des Tunisiens interrogés ne trouvaient pas les aliments nécessaires dans leurs commerces habituels "
     "(déc. 2022 – janv. 2023) ; dépenses de subvention alimentaire du 1er trimestre 2023 dix fois inférieures à "
     "celles de 2022", "Enquête régionale citée par Al-Monitor ; Carnegie (2024) ; presse tunisienne 2023-2026",
     "Le modèle suppose qu'une part des achats subventionnés (40 % fin 2023, 25 à 30 % depuis) se fait au prix de "
     "substituts environ deux fois plus chers : l'inflation vécue dépasse alors l'officielle de 1,2 point sur "
     "2021-2023, et de 2,3 points pour les 20 % les plus modestes."),
    ("Taux de pauvreté 2021", "16,6 %", "INS, seuil national (2 536 DT)", "0,7 %",
     "Banque mondiale, seuil international de 3 $ par jour (PPA 2021)",
     "Seuils différents : la pauvreté tunisienne est une pauvreté relative au coût de la vie national, quasi "
     "absente au seuil d'extrême pauvreté mondiale."),
    ("Pauvreté 2023 (effet de l'inflation)", "non publiée", "INS : prochaine enquête en cours", "18,4 %",
     "UNICEF (2024), microsimulation sur l'EBCNV 2021",
     "Sert à caler le départ du modèle (taux national seulement)."),
    ("Pauvreté 2023 par région", "non publiée", "", "Grand Tunis 5,5 ; Centre-Ouest 40,1 ; Nord-Ouest 25,2 %",
     "UNICEF (2024)", "Le modèle, calé sur le seul taux national, retrouve les taux régionaux de l'UNICEF à 0,5 point "
     "près (Grand Tunis 5,6 ; Centre-Ouest 39,8 ; Nord-Ouest 24,7 %)."),
    ("Inflation 2025 et prévisions", "5,3 % (2025)", "INS, IPC base 2015", "5,5 % en 2026 ; 6,3 % en 2027",
     "FMI, Perspectives de l'économie mondiale (octobre 2026)",
     "Pas de mesure externe indépendante du réalisé : le FMI reprend l'IPC de l'INS. Ses prévisions sont au-dessus "
     "de la trajectoire de référence du modèle pour 2026-2027."),
    ("Part de l'alimentation, 1er quintile", "≈ 35 %", "INS, communiqué EBCNV 2021", "35,0 %",
     "UNICEF, profil de pauvreté 2022 (microdonnées INS)", "Concordance (même enquête)."),
    ("Part de l'alimentation, ensemble", "30,1 %", "INS, structure agrégée de la dépense 2021", "31,0 %",
     "UNICEF, moyenne des parts budgétaires des ménages",
     "L'écart illustre le biais « ploutocratique » : la part agrégée pèse les ménages selon leur dépense, la "
     "moyenne des ménages donne à chacun le même poids."),
    ("Pondération de l'alimentation dans l'IPC", "26,2 %", "INS, IPC base 2015 (enquête 2015)", "28,9 %",
     "INS, EBCNV 2015 (part dans la dépense)",
     "Le panier de l'IPC exclut une partie de l'autoconsommation et des achats non marchands."),
    ("Hausse des prix par catégorie, déc. 2021 – déc. 2023", "IPC +19,0 %", "INS (indices des 12 groupes)",
     "18,6 % à 19,5 % selon le décile ; +2,3 points pour les ménages dont l'alimentation dépasse 40 % du budget",
     "UNICEF (2024)", "Le calcul sur les indices de l'INS donne 18,6 % (Q1) à 19,1 % (Q5), 19,6 % au Nord-Ouest : "
     "même fourchette. Le gel des prix encadrés a protégé le bas de l'échelle ; les ménages très alimentaires, "
     "eux, ont subi la flambée des prix libres."),
]


# ------------------------------------------------------------------------------------------------------------------
# Module régional : localisation des branches, déconcentration de l'administration, fonds de péréquation
# Régions de l'INS : Grand Tunis, Nord-Est, Nord-Ouest, Centre-Est, Centre-Ouest, Sud-Est, Sud-Ouest.
# Parts régionales de la valeur ajoutée de chaque branche (A, I, E, C, S, O, M), en % (hypothèses à partir de
# l'emploi par gouvernorat du RGPH 2014 et de l'ENPE, de la carte industrielle de l'APII et des sites de l'ETAP
# et de la CPG ; l'INS ne publie pas de PIB régional par branche).
REG_W = np.array([
    #  A    I    E    C    S    O    M
    [  4,  30,  25,  28,  42,   0,   0],   # Grand Tunis
    [ 17,  20,  20,  14,  11,   0,   0],   # Nord-Est (Nabeul, Bizerte, Zaghouan)
    [ 20,   4,   5,   8,   5,   0,   5],   # Nord-Ouest (céréales, forêts ; Jérissa, Kef)
    [ 17,  35,  20,  24,  25,  10,   0],   # Centre-Est (Sousse, Monastir, Mahdia, Sfax)
    [ 25,   3,   5,  11,   5,   0,   5],   # Centre-Ouest (Kairouan, Kasserine, Sidi Bouzid)
    [  8,   6,  20,   9,   9,  70,   0],   # Sud-Est (Gabès, Médenine, Tataouine : GCT, El Borma)
    [  9,   2,   5,   6,   3,  20,  90],   # Sud-Ouest (Gafsa, Tozeur, Kébili : phosphate, dattes)
], dtype=float) / 100.0
# localisation des activités nouvelles dans le programme d'ensemble : ports secs de Kairouan et de Sidi Bouzid,
# clusters, Enfidha, Bizerte, Zarzis et le marché libyen, Chaâl, Plan Sud, pâturages du Centre, tourisme (Sahel,
# Jerba-Zarzis, Tabarka), énergies renouvelables du Sud ; le pétrole et les mines gardent leurs sites
REG_K = np.array([
    #  A    I    E    C    S    O    M
    [  2,  15,  10,  20,  30,   0,   0],
    [ 12,  18,  20,  13,  13,   0,   0],
    [ 20,   8,  15,  11,   6,   0,   5],
    [ 18,  27,  10,  20,  25,  10,   0],
    [ 25,  17,  10,  15,   7,   0,   5],
    [ 11,  12,  15,  12,  14,  70,   0],
    [ 12,   3,  20,   9,   5,  20,  90],
], dtype=float) / 100.0
# administration : part de chaque région dans la masse salariale publique (hypothèse : sièges et ministères à Tunis)
REG_ADM = np.array([40, 10, 9, 18, 10, 8, 5], dtype=float) / 100.0
# part de la valeur ajoutée de chaque branche qui reste aux ménages de la région (salaires et revenus mixtes) : forte
# dans l'agriculture et le BTP, faible dans le pétrole et les mines (rente de l'ETAP, de la CPG et de l'État)
REG_LAMBDA = np.array([0.8, 0.5, 0.3, 0.7, 0.6, 0.1, 0.3])
C_BTP = 3
# migrations internes : la population va vers les régions dont le niveau de vie dépasse la moyenne (Harris-Todaro),
# freinée par l'encombrement des régions qui grossissent. MIG_MU calé sur la croissance du Grand Tunis (≈ +0,1 point de
# part de la population par an, pour un niveau de vie 26 % au-dessus de la moyenne)
MIG_MU = 0.018          # vitesse d'ajustement (par an et par unité d'écart de log du niveau de vie)
MIG_THETA = 1.0         # désagrément de l'encombrement (par unité de log de la population relative)
MIG_ETA = 0.5           # part du revenu qui ne suit pas les migrants (dilution du revenu par habitant)
# poids de chaque région dans la pression urbaine (transports, logement, logistique) : Grand Tunis le plus encombré
REG_CONG = np.array([1.0, 0.5, 0.2, 0.7, 0.2, 0.3, 0.2])
# reconstruction libyenne : localisation des exportations et des chantiers (Médenine, Zarzis, Ben Guerdane, Sfax) et
# origine des travailleurs tunisiens en Libye (Sud-Est surtout, Sfax, intérieur)
REG_LIB = np.array([0.15, 0.05, 0.02, 0.20, 0.03, 0.50, 0.05])
REG_LIB_REM = np.array([0.05, 0.03, 0.07, 0.20, 0.15, 0.40, 0.10])
# localisation de la valeur ajoutée des entreprises publiques de chaque branche (clé des fonds régionaux), en % :
# industrie (GCT à Gabès, Sfax, Gafsa ; STIR et El Fouladh à Bizerte), énergie (STEG), BTP, services (ports de
# l'OMMP, Tunisair, Tunisie Télécom, SNCFT, transports), pétrole (part de l'ETAP), mines (CPG, bassin de Gafsa)
REG_EP = np.array([
    #  A    I    E    C    S    O    M
    [ 24,   0,  30,  24,  60,   0,   0],
    [ 14,  35,  15,  14,   8,   0,   0],
    [ 10,   0,  10,  10,   2,   0,   0],
    [ 24,  15,  20,  24,  15,  10,   0],
    [ 13,   0,   5,  13,   2,   0,   0],
    [  9,  35,  15,   9,  10,  70,   0],
    [  6,  15,   5,   6,   3,  20, 100],
], dtype=float) / 100.0

def indices13():
    """Indices des 13 groupes : l'alimentation est scindée en produits encadrés et libres (Laspeyres, base 2015)."""
    a = PART_ENCADRE
    out, I_enc = {}, INDICE_ENC_2021
    for d, (g, tot) in INDICES_IPC.items():
        if d in GLIS_ENCADRE:
            if d.endswith("-12"):
                I_enc = I_enc_dec * (1 + GLIS_ENCADRE[d])
                I_enc_dec = I_enc
            else:
                I_enc = I_enc_dec * (1 + GLIS_ENCADRE[d])   # approximation : glissement depuis décembre
        else:
            I_enc_dec = I_enc
        I_lib = (g[0] - a * I_enc) / (1 - a)
        out[d] = [I_enc, I_lib] + list(g[1:])
    return out


def indices13_vecus():
    """Indices des 13 groupes au prix effectivement payé : les produits encadrés achetés hors circuit le sont au
    prix du substitut, qui suit l'alimentation libre (m = 2 fin 2023)."""
    I = indices13()
    r = I["2023-12"]
    out = {}
    for d, g in I.items():
        m = M_SUBST_2023 * (g[1] / r[1]) / (g[0] / r[0])
        s = PENURIE_HIST[d]
        out[d] = [g[0] * ((1 - s) + s * m)] + list(g[1:])
    return out


def pond13():
    w = POND_IPC12
    return np.concatenate([[w[0] * PART_ENCADRE, w[0] * (1 - PART_ENCADRE)], w[1:]])


def phi(z):
    """Loi normale (même approximation qu'en JavaScript)."""
    x = abs(z) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * math.exp(-x * x)
    return 0.5 * (1.0 + (y if z >= 0 else -y))


def phi_inv(p):
    lo, hi = -8.0, 8.0
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if phi(m) < p:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def sigma_de_gini(g):
    """Écart type du logarithme d'une loi log-normale de Gini g."""
    return math.sqrt(2.0) * phi_inv((g + 1.0) / 2.0)


def gini_quintiles(parts):
    """Gini entre quintiles (courbe de Lorenz par segments) à partir des parts de la dépense des 5 quintiles."""
    s = np.asarray(parts, float) / np.sum(parts)
    L = np.concatenate([[0.0], np.cumsum(s)])
    return 1.0 - 0.2 * float(np.sum(L[1:] + L[:-1]))


def paniers(dep, alim):
    """Paniers (12 groupes, somme 1) de catégories de dépense moyenne `dep` et de part alimentaire `alim` (%)."""
    dep = np.asarray(dep, float)
    rel = dep / DEP_MOY
    # alimentation : profil de l'enquête ramené à la pondération de l'IPC (moyenne pondérée par la dépense)
    s_q = DEP_Q / DEP_Q.sum()
    alim_moy = float(s_q @ ALIM_Q)
    W13 = pond13()
    food = POND_IPC12[0] * np.asarray(alim, float) / alim_moy
    # produits encadrés : part du budget décroissante avec le niveau de vie (premier quintile : 1,9 fois la moyenne)
    rel_q = DEP_Q / DEP_MOY
    k_enc = math.log(RATIO_ENC_Q1) / math.log(rel_q[0])
    c_enc = W13[0] / float(s_q @ rel_q ** k_enc)
    enc = np.minimum(c_enc * rel ** k_enc, 0.9 * food)
    # autres groupes : courbe d'Engel recalée sur les pondérations de l'IPC (moyenne des quintiles)
    c = W13[2:].copy()
    food_q = POND_IPC12[0] * ALIM_Q / alim_moy
    for _ in range(200):
        Wq = c[None, :] * rel_q[:, None] ** (ETA[2:][None, :] - 1)
        Wq = Wq / Wq.sum(axis=1, keepdims=True) * (1 - food_q)[:, None]
        moy = s_q @ Wq
        c = c * W13[2:] / moy
    W = c[None, :] * rel[:, None] ** (ETA[2:][None, :] - 1)
    W = W / W.sum(axis=1, keepdims=True) * (1 - food)[:, None]
    return np.column_stack([enc, food - enc, W])


def categories():
    """Catégories suivies : quintiles, milieux, régions, ensemble (panier de l'IPC)."""
    alim_m = ALIM_Q.mean() + (-5.1) * np.log(DEP_M / DEP_MOY)     # milieux : estimé par la pente d'Engel
    noms = [f"Q{k + 1}" for k in range(5)] + MILIEUX + REGIONS + ["Très alimentaires"] + ["Ensemble"]
    W = np.vstack([paniers(DEP_Q, ALIM_Q), paniers(DEP_M, alim_m), paniers(DEP_R, ALIM_R),
                   paniers([DEP_Q[0]], [ALIM_VULNERABLE]), pond13()[None, :]])
    return noms, W


def historique(vecu=False):
    """Indices de prix des catégories aux dates observées (base 2015 = 100) et inflation décembre sur décembre.
    vecu=True : prix effectivement payés (pénuries, substituts du marché parallèle)."""
    noms, W = categories()
    I13 = indices13_vecus() if vecu else indices13()
    dates = list(I13)
    I = np.array([I13[d] for d in dates])                        # dates × groupes
    cat = I @ W.T                                                # dates × catégories
    infl = {}
    for a, b in zip(dates[:-1], dates[1:]):
        if b.endswith("-12"):
            infl[b[:4]] = (cat[dates.index(b)] / cat[dates.index(a)] - 1)
    return dict(noms=noms, dates=dates, indices=cat, inflation=infl,
                cumul_2015=cat[-1] / 100 - 1, cumul_2021_2023=cat[dates.index("2023-12")] / cat[0] - 1,
                cumul_2021_2026=cat[-1] / cat[0] - 1)


def calibrer_regions():
    """Paramètres log-normaux des régions, seuils effectifs, et composition par quintile national."""
    sig_n = sigma_de_gini(GINI_INS)
    mu_n = math.log(DEP_MOY) - sig_n ** 2 / 2
    seuils_q = [math.exp(mu_n + sig_n * phi_inv(j / 5)) for j in (1, 2, 3, 4)]
    sig_r = np.array([sigma_de_gini(g) for g in GINI_R])
    mu_r = np.log(DEP_R) - sig_r ** 2 / 2
    z_r = np.exp(mu_r + sig_r * np.array([phi_inv(p) for p in POV_R]))
    # part de la dépense de chaque région réalisée par ses habitants de chaque quintile national
    comp = np.zeros((7, 5))
    bornes = [-np.inf] + [math.log(q) for q in seuils_q] + [np.inf]
    for r in range(7):
        F = [0.0 if b == -np.inf else 1.0 if b == np.inf else phi((b - mu_r[r] - sig_r[r] ** 2) / sig_r[r]) for b in bornes]
        comp[r] = np.diff(F)
    # contrôle : moyennes des quintiles nationaux d'une log-normale de même Gini, comparées à l'enquête
    moy_q = []
    for k in range(5):
        a = -np.inf if k == 0 else math.log(seuils_q[k - 1]); b = np.inf if k == 4 else math.log(seuils_q[k])
        Fa = 0.0 if a == -np.inf else phi((a - mu_n - sig_n ** 2) / sig_n)
        Fb = 1.0 if b == np.inf else phi((b - mu_n - sig_n ** 2) / sig_n)
        moy_q.append(DEP_MOY * (Fb - Fa) / 0.2)
    return dict(sig_r=sig_r, mu_r=mu_r, z_r=z_r, comp=comp, seuils_q=seuils_q, moy_q_lognormale=np.array(moy_q))


def calibrage():
    """Tout ce dont le modèle a besoin (exporté vers le simulateur)."""
    noms, W = categories()
    reg = calibrer_regions()
    s_q = DEP_Q / DEP_Q.sum()
    g_between = gini_quintiles(s_q)
    return dict(
        dist_noms=noms, dist_W=W, dist_map=MAP_BRANCHES, dist_dh2=D_H2, dist_sq=s_q,
        dist_gini_fact=GINI_INS / g_between, dist_dep_q=DEP_Q, dist_dep_r=DEP_R, dist_pop_r=POP_R,
        dist_sig_r=reg["sig_r"], dist_mu_r=reg["mu_r"], dist_z_r=reg["z_r"], dist_comp=reg["comp"],
    )


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)
    noms, W = categories()
    print("Paniers (%) :")
    for n, w in zip(noms, W):
        print("  %-14s" % n, " ".join("%5.1f" % (100 * v) for v in w))
    H = historique()
    print("\nInflation décembre sur décembre (%) :")
    for an, v in H["inflation"].items():
        print("  %s" % an, " ".join("%s %.1f" % (n, 100 * x) for n, x in zip(H["noms"], v)))
    print("\nCumul 2015 → août 2026 :", " ".join("%s %.0f%%" % (n, 100 * x) for n, x in zip(H["noms"], H["cumul_2015"])))
    print("Cumul déc. 2021 → déc. 2023 :", " ".join("%s %.1f%%" % (n, 100 * x) for n, x in zip(H["noms"], H["cumul_2021_2023"])))
    reg = calibrer_regions()
    print("\nMoyennes des quintiles, log-normale de Gini 35,3 :", reg["moy_q_lognormale"].round(0), "enquête :", DEP_Q)
    print("Gini entre quintiles : %.3f ; facteur de calage : %.3f" % (gini_quintiles(DEP_Q), GINI_INS / gini_quintiles(DEP_Q)))
    print("Seuils effectifs par région :", reg["z_r"].round(0))
    print("Composition par quintile (part de la dépense de la région) :")
    for r, c in zip(REGIONS, reg["comp"]):
        print("  %-12s" % r, (100 * c).round(1))


# ------------------------------------------------------------------ bloc satellite du modèle
POV_UNICEF_2023 = 0.184     # pauvreté 2023 estimée par l'UNICEF (microsimulation de l'inflation sur l'EBCNV 2021)
DEMI_2021 = 1.033           # passage de décembre 2021 au milieu de 2021 (date moyenne de l'enquête) : 6,6 % / 2


def pauvrete_nationale(mu_r, sig_r, lignes):
    return float(sum(POP_R[r] * phi((math.log(lignes[r]) - mu_r[r]) / sig_r[r]) for r in range(7)))


def calibrage_modele():
    """Paramètres du bloc distributif du modèle (départ début 2024 = indices de décembre 2023)."""
    noms, W = categories()
    reg = calibrer_regions()
    I13 = indices13()
    I_anc = np.array(I13["2023-12"]); I_prec = np.array(I13["2022-12"]); I_21 = np.array(I13["2021-12"])
    om = W * I_anc[None, :]
    om = om / om.sum(axis=1, keepdims=True)
    cat_anc = W @ I_anc; cat_prec = W @ I_prec; cat_21 = W @ I_21
    r_lag = cat_prec / cat_anc                         # niveau d'il y a un an, relatif au départ
    Iv = indices13_vecus()
    catv_anc = W @ np.array(Iv["2023-12"]); catv_prec = W @ np.array(Iv["2022-12"]); catv_21 = W @ np.array(Iv["2021-12"])
    r_lag_v = catv_prec / catv_anc
    F_cat_v = catv_anc / catv_21 * DEMI_2021
    F_cat = cat_anc / cat_21 * DEMI_2021               # hausse des prix de chaque panier, milieu 2021 → départ
    i_ens, i_q1 = noms.index("Ensemble"), 0
    s_q = DEP_Q / DEP_Q.sum()
    h2 = 0.437                                          # part des ménages modestes dans la consommation (2024)
    a_q = (s_q - h2 * D_H2) / (1 - h2)
    # passerelle 2021 → début 2024 : dépense nominale par personne calée sur la pauvreté 2023 de l'UNICEF
    lignes = reg["z_r"] * F_cat[i_ens]
    lo, hi = 0.8, 1.6
    for _ in range(80):
        F = 0.5 * (lo + hi)
        if pauvrete_nationale(reg["mu_r"] + math.log(F), reg["sig_r"], lignes) > POV_UNICEF_2023:
            lo = F
        else:
            hi = F
    F_dep = 0.5 * (lo + hi)
    return dict(noms=noms, om=om, map=MAP_BRANCHES, a_q=a_q, b_q=D_H2, comp=reg["comp"], mu_r=reg["mu_r"],
                pond_log=float(POND_IPC12[3]),
                sig_r=reg["sig_r"], z_off=reg["z_r"] * F_cat[i_ens], z_q1=reg["z_r"] * F_cat[i_q1],
                pop_r=POP_R, gini_fact=GINI_INS / gini_quintiles(s_q), r_lag=r_lag, g_enc=0.02,
                ln_F_dep=math.log(F_dep), i_ens=i_ens, F_cat=F_cat, F_dep=F_dep,
                r_lag_v=r_lag_v, z_q1v=reg["z_r"] * F_cat_v[i_q1], z_offv=reg["z_r"] * F_cat_v[i_ens],
                pen_an=[a for a, _ in PENURIE_MODELE], pen_s=[v for _, v in PENURIE_MODELE],
                m0=M_SUBST_2023, pen_kp=1.0, pen_kc=0.5, pen_cov=4.0,
                reg_w=REG_W, reg_k=REG_K, reg_adm=REG_ADM, reg_lambda=REG_LAMBDA, dep_r=DEP_R,
                reg_besoin=POP_R * POV_R / float(POP_R @ POV_R), mig_mu=MIG_MU, mig_theta=MIG_THETA, mig_eta=MIG_ETA,
                reg_cong=REG_CONG, reg_ep=REG_EP, reg_lib=REG_LIB, reg_lib_rem=REG_LIB_REM,
                reg_omega=POP_R * DEP_R / float(POP_R @ DEP_R))


def penurie_modele(D, st, an, prem, cover, pen_add):
    """Part des achats de produits encadrés faite hors circuit officiel : trajectoire retenue jusqu'à fin 2026,
    puis réaction à la prime du marché parallèle et à la baisse des réserves (manque de devises pour importer)."""
    pa, ps = D["pen_an"], D["pen_s"]
    if an <= pa[-1]:
        k = 0
        while k < len(pa) - 2 and an > pa[k + 1]:
            k += 1
        w = min(max((an - pa[k]) / (pa[k + 1] - pa[k]), 0.0), 1.0)
        return ps[k] + w * (ps[k + 1] - ps[k])
    s = (ps[-1] + D["pen_kp"] * (prem - st["prem26"]) +
         D["pen_kc"] * (max(0.0, D["pen_cov"] - cover) - max(0.0, D["pen_cov"] - st["cov26"])) / D["pen_cov"] + pen_add)
    return min(max(s, 0.0), 0.9)


def pas_distribution(D, st, pc, C, Pop, n1, n2, cpi, infl_mod, g_enc, dt, maj, an=2024.0, prem=0.0, cover=4.0,
                     e=1.0, pwA=1.0, pen_add=0.0, s_force=None, loyer=None, loyer_ins=None, w_loyer=0.0,
                     va=None, va_adm=0.0, gdp=0.0, reg_loc=0.0, reg_deconc=0.0, pereq=0.0, fonds=None, pole=(0.0, 0.0), libye=(0.0, 0.0, 0.0)):
    """Une période du bloc distributif (identique en JavaScript). st : état du bloc (dict), modifié si maj.
    pc : prix à la consommation des 5 branches ; C : consommation des ménages formels et modestes ; n1, n2 :
    parts de la population active dans l'emploi formel et dans l'informel ou le chômage ; cpi : IPC du modèle."""
    pg = np.asarray(D["map"]) @ np.asarray(pc)
    if "pg0" not in st:
        st.update(e0=float(e), pwA0=float(pwA), prem0=float(prem), prem26=float(prem), cov26=float(cover),
                  hist_v=[np.asarray(D["r_lag_v"]) ** ((4 - j) / 4.0) for j in range(4)],
                  peff0=(1 - D["pen_s"][0]) + D["pen_s"][0] * float(D["m0"]),
                  pg0=pg.copy(), penc=1.0, penc_ref=1.0, hist_ref=[float(D["r_lag"][int(D["i_ens"])]) ** ((4 - j) / 4.0) for j in range(4)], C10=float(C[0]) / n1, C20=float(C[1]) / n2, Ct0=float(C[0] + C[1]),
                  Pop0=float(Pop), cpi0=float(cpi),
                  hist=[np.asarray(D["r_lag"]) ** ((4 - j) / 4.0) for j in range(4)])
    rel = np.where(st["pg0"] > 0, pg / np.where(st["pg0"] > 0, st["pg0"], 1.0), 0.0)
    rel[0] = st["penc"]
    # loyers (groupe « Logement ») : baux en cours dans l'indice officiel, loyers de marché dans l'inflation vécue
    i_log = 4
    om_l = w_loyer / float(D.get("pond_log", POND_IPC12[3])) if w_loyer else 0.0
    rel_log = rel[i_log]
    if loyer_ins is not None and om_l > 0:
        rel[i_log] = (1 - om_l) * rel_log + om_l * loyer_ins
    Pd = np.asarray(D["om"]) @ rel                     # indices des paniers (prix des groupes du bloc)
    # prix effectivement payés : pénuries et substituts importés via le marché parallèle
    if an < D["pen_an"][-1] + 1e-9:
        st["prem26"] = float(prem); st["cov26"] = float(cover)
    s_pen = penurie_modele(D, st, an, prem, cover, pen_add)
    if s_force is not None:              # pénurie calculée par le modèle (filières encadrées)
        s_pen = float(min(max(s_force + pen_add, 0.0), 0.9))
    m_sub = float(D["m0"]) * ((1 + prem) / (1 + st["prem0"])) * (e * pwA / (st["e0"] * st["pwA0"])) / st["penc"]
    rel_v = rel.copy(); rel_v[0] = st["penc"] * ((1 - s_pen) + s_pen * m_sub) / st["peff0"]
    if loyer is not None and om_l > 0:
        rel_v[i_log] = (1 - om_l) * rel_log + om_l * loyer
    Pd_v = np.asarray(D["om"]) @ rel_v
    ie = int(D["i_ens"])
    # panier d'ensemble avec les prix encadrés de référence (hausse g_enc de base) : l'IPC du modèle le suit ;
    # une hausse des prix encadrés au-delà (réforme des subventions) s'y ajoute
    rel_ref = rel.copy(); rel_ref[0] = st["penc_ref"]
    Pref = float(np.asarray(D["om"])[ie] @ rel_ref)
    Pk = (cpi / st["cpi0"]) * Pd / Pref
    infl = (1 + infl_mod) * (Pd / st["hist"][0]) / (Pref / st["hist_ref"][0]) - 1
    Pk_v = (cpi / st["cpi0"]) * Pd_v / Pref
    infl_v = (1 + infl_mod) * (Pd_v / st["hist_v"][0]) / (Pref / st["hist_ref"][0]) - 1
    # dépense des quintiles à structure de population constante (par tête de chaque groupe de ménages)
    c1 = (C[0] / n1) / st["C10"]; c2 = (C[1] / n2) / st["C20"]
    a_q = np.asarray(D["a_q"]); b_q = np.asarray(D["b_q"])
    s_q = a_q * (1 - 0.437) + b_q * 0.437
    q = (a_q * (1 - 0.437) * c1 + b_q * 0.437 * c2) / s_q     # évolution relative de la dépense de chaque quintile
    moy = ((C[0] + C[1]) / st["Ct0"]) / (Pop / st["Pop0"])   # dépense moyenne par personne (composition comprise)
    cq_rel = q * moy / float(s_q @ q)
    reel = cq_rel / Pk[:5]
    gf = float(D["gini_fact"])
    g_nom = gf * gini_quintiles(s_q * cq_rel)
    g_reel = gf * gini_quintiles(s_q * reel)
    gr = np.asarray(D["comp"]) @ cq_rel
    # module régional : revenu de chaque région (valeur ajoutée localisée, administration, péréquation) ; il déplace
    # la dépense moyenne des régions sans changer la moyenne nationale
    reg = regions(D, st, va, va_adm, gdp, reg_loc, reg_deconc, pereq, maj, cpi / st["cpi0"], dt, fonds, pole, libye)
    gr = gr * reg["rel"]
    mu = np.asarray(D["mu_r"]) + float(D["ln_F_dep"]) + np.log(gr)
    sig = np.asarray(D["sig_r"])
    l_off = np.log(np.asarray(D["z_off"]) * Pk[ie])
    l_q1 = np.log(np.asarray(D["z_q1"]) * Pk[0])
    pov_off = np.array([phi((l_off[r] - mu[r]) / sig[r]) for r in range(7)])
    pov_q1 = np.array([phi((l_q1[r] - mu[r]) / sig[r]) for r in range(7)])
    l_q1v = np.log(np.asarray(D["z_q1v"]) * Pk_v[0])
    pov_v = np.array([phi((l_q1v[r] - mu[r]) / sig[r]) for r in range(7)])
    pop = np.asarray(reg["pop"]) if "pop" in reg else np.asarray(D["pop_r"])
    if maj:
        st["hist"] = st["hist"][1:] + [Pd.copy()]
        st["hist_v"] = st["hist_v"][1:] + [Pd_v.copy()]
        st["hist_ref"] = st["hist_ref"][1:] + [Pref]
        st["penc"] = st["penc"] * (1 + dt * g_enc)
        st["penc_ref"] = st["penc_ref"] * (1 + dt * float(D["g_enc"]))
    return dict(prix=Pk, infl=infl, reel=reel, gini=g_nom, gini_reel=g_reel,
                s80s20=float(s_q[4] * reel[4] / (s_q[0] * reel[0])),
                pov_r=pov_off, pov=float(pop @ pov_off), pov_r_q1=pov_q1, pov_q1=float(pop @ pov_q1),
                infl_v=infl_v, prix_v=Pk_v, reel_v=cq_rel / Pk_v[:5], gini_v=gf * gini_quintiles(s_q * cq_rel / Pk_v[:5]),
                pov_r_v=pov_v, pov_v=float(pop @ pov_v), penurie=s_pen, m_subst=m_sub,
                reg_rel=reg["rel"], reg_transfert=reg["transfert"], reg_pop=np.asarray(reg.get("pop", D["pop_r"])),
                reg_cong=float(reg.get("cong", 0.0)), reg_fonds=np.asarray(reg.get("fonds", np.zeros(7))), reg_dep=np.asarray(DEP_R) * gr / float(DEP_R[0] * gr[0]))


def regions(D, st, va, va_adm, gdp, loc, deconc, pereq, maj, defl=1.0, dt=0.25, fonds=None, pole=(0.0, 0.0),
            libye=(0.0, 0.0, 0.0)):
    """Revenu relatif des 7 régions. La valeur ajoutée nouvelle de chaque branche est localisée par les parts
    historiques (REG_W) ou, à mesure que le programme avance (loc de 0 à 1), par les sites des projets (REG_K).
    L'administration se déconcentre (deconc : part de l'écart à la population comblée). Le fonds de péréquation
    (pereq, en part du PIB) prélève sur chaque région au prorata de son revenu et reverse au prorata de la
    pauvreté (population × taux de pauvreté de 2021) : la somme des transferts est nulle."""
    n = 7
    if va is None:
        return dict(rel=np.ones(n), transfert=np.zeros(n))
    va = np.asarray(va, dtype=float) / defl          # volumes (prix de la première période) : seule la croissance
                                                   # réelle est localisée, pas l'inflation
    W, K = np.asarray(D["reg_w"]), np.asarray(D["reg_k"])
    pop, aw = np.asarray(D["pop_r"]), np.asarray(D["reg_adm"])
    lam = np.asarray(D["reg_lambda"], dtype=float)
    if "reg_va" not in st:
        st["reg_va"] = W * va[None, :]
        st["reg_vaprec"] = va.copy()
        st["reg_y0"] = st["reg_va"] @ lam + aw * va_adm
    keff = W + loc * (K - W)
    # pôle agroalimentaire du Nord-Ouest : une part de la croissance de l'agriculture et de l'industrie y est fixée
    for j, ps in ((0, pole[0]), (1, pole[1])):
        if ps > 0:
            keff[:, j] = (1 - ps) * keff[:, j]
            keff[2, j] += ps
    va_r = st["reg_va"] + keff * (va - st["reg_vaprec"])[None, :]
    adm_r = va_adm / defl * (aw + deconc * (pop - aw))
    base = va_r @ lam + adm_r
    T = pereq * gdp / defl * (np.asarray(D["reg_besoin"]) - base / base.sum())
    # fonds régionaux : leurs investissements (dividendes des entreprises publiques) sont dépensés dans les régions
    # propriétaires, au lieu de suivre la localisation nationale du BTP ; la somme est nulle
    TF = np.zeros(n)
    if fonds is not None and float(np.sum(fonds)) > 0:
        f = np.asarray(fonds, dtype=float) / defl
        TF = lam[C_BTP] * (np.asarray(D["reg_ep"]) @ f - keff[:, C_BTP] * f.sum())
    # reconstruction libyenne : exportations et chantiers localisés surtout dans le Sud-Est (au lieu de la clé
    # nationale de l'industrie et des services), transferts des travailleurs selon leur région d'origine
    TL = np.zeros(n)
    if libye[0] > 0 or libye[1] > 0 or libye[2] > 0:
        lg = np.asarray(D["reg_lib"])
        TL = (lam[1] * libye[0] * (lg - keff[:, 1]) + lam[4] * libye[1] * (lg - keff[:, 4])
              + libye[2] * (np.asarray(D["reg_lib_rem"]) - pop))
    y = base + T + TF + TL
    if "reg_pop" not in st:
        st["reg_pop"] = pop.copy()
    pr = st["reg_pop"] / pop                                   # population relative à 2024
    idx = y / st["reg_y0"] / pr ** float(D["mig_eta"])         # revenu par habitant (dilution partielle)
    dep = np.asarray(D["dep_r"])
    om = st["reg_pop"] * dep / float(st["reg_pop"] @ dep)
    rel = idx / float(om @ idx)
    # attractivité : écart de niveau de vie à la moyenne, moins l'encombrement ; migrations à somme nulle
    niv = dep * rel
    att = np.log(niv / float(st["reg_pop"] @ niv)) - float(D["mig_theta"]) * np.log(pr)
    flux = float(D["mig_mu"]) * st["reg_pop"] * (att - float(st["reg_pop"] @ att))
    c = np.asarray(D["reg_cong"])
    cong = float((c * pop) @ np.log(pr)) / float(c @ pop)      # pression urbaine (0 en 2024)
    if maj:
        st["reg_va"] = va_r
        st["reg_vaprec"] = va.copy()
        st["reg_pop"] = st["reg_pop"] + dt * flux
    return dict(rel=rel, transfert=T * defl, pop=pr * pop, cong=cong, flux=flux, fonds=TF * defl)



def pour_simulateur():
    """Données du bloc pour l'onglet « Inégalités » du simulateur."""
    noms, W = categories()
    H = historique()
    Hv = historique(vecu=True)
    return dict(noms=noms, groupes=GROUPES_COURTS, paniers=W,
                infl_hist_v={an: v for an, v in Hv["inflation"].items()}, cumul_21_23_v=Hv["cumul_2021_2023"],
                cumul_21_26=H["cumul_2021_2026"], cumul_21_26_v=Hv["cumul_2021_2026"],
                penurie_hist=PENURIE_HIST, m_subst=M_SUBST_2023,
                infl_hist={an: v for an, v in H["inflation"].items()}, cumul_21_23=H["cumul_2021_2023"],
                cumul_15=H["cumul_2015"], regions=REGIONS, pop_r=POP_R, dep_r=DEP_R, alim_r=ALIM_R,
                pov_r=POV_R, pov_r_2015=POV_R_2015, pov_r_unicef=POV_R_UNICEF_2023, gini_r=GINI_R,
                dep_q=DEP_Q, alim_q=ALIM_Q, confrontation=[list(c) for c in CONFRONTATION], sources_ipc=SOURCES_IPC)
