# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Données de calibrage de MOSAIC-K pour la Tunisie, année de base 2024.

Unité monétaire : milliards de dinars tunisiens (Md TND) courants de 2024.
Chaque donnée porte :
  - valeur      : valeur retenue dans le modèle
  - source      : source nationale (ou publication rapportant la source nationale)
  - ext         : valeur publiée par une source internationale indépendante (None si indisponible)
  - source_ext  : source internationale
  - note        : définition, écart, ou hypothèse

Les valeurs « HYPOTHÈSE » ne sont publiées nulle part sous cette forme : ce sont des répartitions
nécessaires au modèle (ventilation sectorielle de l'investissement, détenteurs de la dette, etc.).
Elles sont regroupées dans HYPOTHESES, séparément des données observées.

Consultation des sources : octobre 2026.
"""

PIB_2024 = 159.7606          # Md TND, INS (série en vigueur, reprise par la Banque mondiale)
TND_USD_2024 = 3.10745       # dinars par dollar, moyenne 2024

D = {
    # ------------------------------------------------------------------ Comptes nationaux
    "pib": dict(
        valeur=PIB_2024, unite="Md TND",
        libelle="PIB nominal 2024",
        source="INS, comptes trimestriels (somme des trimestres, série en vigueur)",
        ext=159.7606, source_ext="Banque mondiale, WDI NY.GDP.MKTP.CN",
        note="Une estimation antérieure (166,2 Md) circulait début 2025 ; le ratio de dette de 81,2 % "
             "du ministère des Finances est calculé sur ce PIB prévisionnel."),
    "croissance": dict(
        valeur=0.016, unite="%", libelle="Croissance du PIB réel 2024",
        source="INS (≈1,4 % en première estimation, révisé)",
        ext=0.0161, source_ext="Banque mondiale, WDI NY.GDP.MKTP.KD.ZG ; FMI PEM oct. 2024 : 1,6 %"),
    "inflation": dict(
        valeur=0.070, unite="%", libelle="Inflation moyenne 2024 (IPC)",
        source="INS (7,0 %)",
        ext=0.072, source_ext="Banque mondiale, WDI FP.CPI.TOTL.ZG ; FMI PEM : 7,1 %"),
    "conso_menages": dict(
        valeur=0.7950, unite="% PIB", libelle="Consommation finale des ménages",
        source="INS via Banque mondiale",
        ext=0.7950, source_ext="Banque mondiale, WDI NE.CON.PRVT.ZS",
        note="Le modèle retient 72,1 % : la variation de stocks négative de 2024 (−7,4 % du PIB) n'est pas "
             "modélisée et est imputée à la consommation (voir variation_stocks)."),
    "conso_publique": dict(
        valeur=0.1894, unite="% PIB", libelle="Consommation finale des administrations",
        source="INS via Banque mondiale", ext=0.1894, source_ext="Banque mondiale, WDI NE.CON.GOVT.ZS"),
    "fbcf": dict(
        valeur=0.1521, unite="% PIB", libelle="Formation brute de capital fixe",
        source="INS via Banque mondiale", ext=0.1521, source_ext="Banque mondiale, WDI NE.GDI.FTOT.ZS"),
    "variation_stocks": dict(
        valeur=0.0786 - 0.1521, unite="% PIB", libelle="Variation de stocks (FBC − FBCF)",
        source="INS via Banque mondiale", ext=0.0786 - 0.1521,
        source_ext="Banque mondiale, WDI NE.GDI.TOTL.ZS − NE.GDI.FTOT.ZS",
        note="Exceptionnellement négative en 2023-2024 ; non modélisée (imputée à la consommation)."),
    "exportations": dict(
        valeur=0.5000, unite="% PIB", libelle="Exportations de biens et services",
        source="INS via Banque mondiale", ext=0.5000, source_ext="Banque mondiale, WDI NE.EXP.GNFS.ZS"),
    "importations": dict(
        valeur=0.563, unite="% PIB", libelle="Importations de biens et services",
        source="INS via Banque mondiale", ext=0.563, source_ext="Banque mondiale, WDI NE.IMP.GNFS.ZS",
        note="Cible de calage : les propensions à importer du modèle sont ajustées pour la reproduire."),
    "va_agriculture": dict(
        valeur=0.0974, unite="% PIB", libelle="VA agriculture, forêt, pêche",
        source="INS via Banque mondiale", ext=0.0974, source_ext="Banque mondiale, WDI NV.AGR.TOTL.ZS"),
    "va_manufacture": dict(
        valeur=0.1479, unite="% PIB", libelle="VA industries manufacturières",
        source="INS via Banque mondiale", ext=0.1479, source_ext="Banque mondiale, WDI NV.IND.MANF.ZS"),
    "va_industrie": dict(
        valeur=0.2256, unite="% PIB", libelle="VA industrie y compris BTP, mines, énergie",
        source="INS via Banque mondiale", ext=0.2256, source_ext="Banque mondiale, WDI NV.IND.TOTL.ZS"),

    # ------------------------------------------------------------------ Population, emploi
    "population": dict(
        valeur=11.972, unite="millions", libelle="Population (recensement du 6 nov. 2024)",
        source="INS, RGPH 2024", ext=12.277, source_ext="Banque mondiale, WDI SP.POP.TOTL (estimation ONU)",
        note="L'écart de 2,5 % vient des projections de l'ONU, antérieures au recensement."),
    "pop_active": dict(
        valeur=4.145, unite="millions", libelle="Population active (T1 2024)",
        source="INS, Note emploi T1 2024", ext=4.242, source_ext="OIT (modèle) via Banque mondiale SL.TLF.TOTL.IN"),
    "emploi": dict(
        valeur=3.476, unite="millions", libelle="Population occupée (T1 2024)",
        source="INS, Note emploi T1 2024", ext=None, source_ext=""),
    "chomage": dict(
        valeur=0.162, unite="%", libelle="Taux de chômage (T1 2024 ; 16,4 % au T4)",
        source="INS", ext=0.1534, source_ext="OIT (modèle) via Banque mondiale SL.UEM.TOTL.ZS",
        note="L'OIT harmonise les définitions ; l'écart est habituel."),
    "emploi_agri": dict(valeur=0.533, unite="millions", libelle="Emploi agriculture et pêche",
                        source="INS, Note emploi T1 2024", ext=None, source_ext=""),
    "emploi_manuf": dict(valeur=0.656, unite="millions", libelle="Emploi industries manufacturières",
                         source="INS, Note emploi T1 2024", ext=None, source_ext=""),
    "emploi_ind_nonmanuf": dict(valeur=0.454, unite="millions",
                                libelle="Emploi industries non manufacturières (BTP, mines, énergie)",
                                source="INS, Note emploi T1 2024", ext=None, source_ext=""),
    "emploi_services": dict(valeur=1.828, unite="millions", libelle="Emploi services (y c. administration)",
                            source="INS, Note emploi T1 2024", ext=None, source_ext=""),
    "effectif_public": dict(
        valeur=0.657, unite="millions", libelle="Agents de la fonction publique",
        source="Loi de finances 2024 (656 961)", ext=None, source_ext=""),
    "masse_salariale": dict(
        valeur=23.711, unite="Md TND", libelle="Masse salariale publique 2024",
        source="Loi de finances 2024", ext=None, source_ext=""),
    "informel": dict(
        valeur=0.439, unite="% emploi", libelle="Emploi informel",
        source="INS (estimations nationales ≈ 44 %)", ext=0.439,
        source_ext="Banque mondiale, « Informalité et croissance inclusive au Moyen-Orient et en Afrique "
                   "du Nord » (2023)"),
    "diaspora": dict(
        valeur=1.8, unite="millions", libelle="Tunisiens résidant à l'étranger",
        source="Ministère des Affaires étrangères / OTE (inscrits, 1,8 M franchi en 2026 ; 2,54 M estimés)",
        ext=None, source_ext="",
        note="Sert uniquement à calculer le transfert moyen par émigré."),

    # ------------------------------------------------------------------ Finances publiques
    "recettes_etat": dict(
        valeur=47.0, unite="Md TND", libelle="Recettes de l'État 2024",
        source="Ministère des Finances, exécution provisoire du budget 2024", ext=None, source_ext=""),
    "depenses_etat": dict(
        valeur=56.4, unite="Md TND", libelle="Dépenses de l'État 2024",
        source="Ministère des Finances, exécution provisoire du budget 2024", ext=None, source_ext=""),
    "deficit": dict(
        valeur=10.0, unite="Md TND", libelle="Déficit budgétaire 2024 (6,3 % du PIB)",
        source="Ministère des Finances (≈10 Md TND)", ext=0.059 * PIB_2024,
        source_ext="FMI, PEM oct. 2024 : −5,9 % du PIB (rapporté par la DG Trésor française)",
        note="Fitch cite 6,8 % ; les écarts tiennent au périmètre et au PIB de référence."),
    "interets": dict(
        valeur=6.3, unite="Md TND", libelle="Intérêts de la dette publique 2024",
        source="Ministère des Finances", ext=None, source_ext=""),
    "dette_publique": dict(
        valeur=135.0, unite="Md TND", libelle="Dette publique fin 2024 (84,5 % du PIB révisé)",
        source="Ministère des Finances, résultats provisoires d'exécution du budget",
        ext=0.8366 * PIB_2024, source_ext="FMI, Perspectives régionales (via FRED, TUNGGDGDPGDPPT) : 83,7 %"),
    "dette_interieure_part": dict(
        valeur=0.538, unite="% dette", libelle="Part de la dette intérieure",
        source="Ministère des Finances", ext=None, source_ext=""),
    "dette_ext_administration": dict(
        valeur=62.537, unite="Md TND", libelle="Dette extérieure à long terme de l'administration",
        source="BCT, Rapport statistique de la dette extérieure 2024",
        ext=0.462 * 135.0, source_ext="Cohérent avec le ministère des Finances : 46,2 % de 135 Md"),
    "dette_ext_multilaterale": dict(
        valeur=49.279, unite="Md TND", libelle="Dette extérieure multilatérale (tous emprunteurs)",
        source="BCT, Rapport statistique de la dette extérieure 2024", ext=None, source_ext=""),
    "dette_ext_ent_publiques": dict(
        valeur=11.476, unite="Md TND", libelle="Dette extérieure à long terme des entreprises publiques",
        source="BCT, Rapport statistique de la dette extérieure 2024", ext=None, source_ext=""),
    "dette_ext_ent_privees": dict(
        valeur=1.907, unite="Md TND", libelle="Dette extérieure à long terme des entreprises privées",
        source="BCT, Rapport statistique de la dette extérieure 2024", ext=None, source_ext=""),
    "dette_exterieure_totale": dict(
        valeur=75.966, unite="Md TND", libelle="Dette extérieure à long terme (47,5 % du PIB)",
        source="BCT, Rapport statistique de la dette extérieure 2024",
        ext=None, source_ext="Banque mondiale, IDS : 77,7 % du RNB (dette totale, y c. court terme et dépôts)",
        note="Périmètres différents : la BCT ne compte ici que le long terme ; non comparable directement."),
    "subvention_energie": dict(
        valeur=7.086, unite="Md TND", libelle="Compensation hydrocarbures et électricité (budget 2024)",
        source="Projet de loi de finances 2024 : STEG 4,019 Md, STIR 3,067 Md", ext=None, source_ext="",
        note="Le modèle ne représente que la part électricité et gaz (STEG, 4,0 Md)."),
    "facilite_bct": dict(
        valeur=7.0, unite="Md TND", libelle="Financement direct du Trésor par la BCT en 2024",
        source="Loi de février 2024 (sans intérêt, 10 ans dont 3 de grâce)", ext=None, source_ext=""),

    # ------------------------------------------------------------------ Secteur public / privé
    "investissement_public_apu": dict(
        valeur=5.5, unite="Md TND", libelle="Investissement des administrations publiques 2024 (3,4 % du PIB)",
        source="Ministère des Finances (dépenses de développement)", ext=0.036 * PIB_2024,
        source_ext="Banque mondiale, Bulletin de conjoncture Tunisie automne 2025 : 3,6 % du PIB"),
    "part_fbcf_apu": dict(
        valeur=0.22, unite="% FBCF", libelle="Part des administrations dans la FBCF (2025)",
        source="INS, comptes des secteurs institutionnels (rapporté par Managers, sept. 2026)",
        ext=None, source_ext=""),
    "emploi_entreprises_publiques": dict(
        valeur=0.100, unite="millions", libelle="Emploi des entreprises publiques (hors administration)",
        source="Ministère des Finances (rapport sur les entreprises publiques)", ext=0.100,
        source_ext="FMI, Article IV 2021 (rapport pays 21/44) : ≈100 000 salariés"),
    "epargne_nationale": dict(
        valeur=0.0549, unite="% PIB", libelle="Épargne nationale brute 2024 (% du RNB)",
        source="INS via Banque mondiale", ext=0.0549, source_ext="Banque mondiale, WDI NY.GNS.ICTR.ZS",
        note="Inclut la variation de stocks négative (−7,4 % du PIB), que le modèle impute à la consommation : "
             "l'épargne du modèle est donc supérieure d'autant."),
    "epargne_publique_apu": dict(
        valeur=0.290 - (0.359 - 0.036), unite="% PIB",
        libelle="Épargne des administrations 2024 (recettes − dépenses courantes)",
        source="Ministère des Finances", ext=0.290 - (0.359 - 0.036),
        source_ext="Banque mondiale, Bulletin de conjoncture automne 2025 (recettes 29,0 %, dépenses 35,9 %, "
                   "investissement 3,6 %)"),

    # ------------------------------------------------------------------ Monnaie, banques
    "taux_directeur": dict(
        valeur=0.08, unite="%", libelle="Taux directeur BCT 2024",
        source="BCT", ext=0.08, source_ext="DG Trésor française, Brèves économiques février 2025"),
    "credit_bancaire": dict(
        valeur=118.6, unite="Md TND", libelle="Encours des crédits bancaires fin 2024",
        source="BCT, Rapport annuel 2024", ext=0.6061 * PIB_2024,
        source_ext="Banque mondiale, WDI FS.AST.PRVT.GD.ZS : crédit au secteur privé 60,6 % du PIB",
        note="La BCT inclut les entreprises publiques et l'administration ; la Banque mondiale ne retient "
             "que le secteur privé."),
    "credit_menages": dict(
        valeur=29.407, unite="Md TND", libelle="Endettement bancaire des ménages fin 2024",
        source="BCT, Rapport annuel 2024", ext=None, source_ext=""),
    "credit_consommation": dict(
        valeur=15.837, unite="Md TND", libelle="Crédits à la consommation des particuliers fin 2024 (amélioration de l'habitat comprise)",
        source="BCT, Rapport annuel 2024 (rapporté par Tunisie Numérique) ; dans le modèle : endettement des ménages moins crédit à l'habitat",
        ext=29.407 - 13.523, source_ext="BCT (B. Ennaifer, Business News, février 2026) : crédits à l'habitat 13,523 Md fin 2024",
        note="Dont amélioration de l'habitat 10,95 Md et consommation 5,03 Md fin 2024 ; l'amélioration de l'habitat finance "
             "souvent des dépenses courantes (BCT, La Presse, novembre 2025)."),
    "credit_habitat": dict(
        valeur=13.523, unite="Md TND", libelle="Crédits à l'acquisition de logements fin 2024",
        source="BCT, statistiques des crédits aux particuliers (B. Ennaifer, Business News et La Presse, février 2026)",
        ext=None, source_ext="",
        note="Fin 2025 : 13,325 Md (−1,5 %), premier recul depuis 2011 ; fin septembre 2026 : 13,2 Md (BCT, La Presse, "
             "décembre 2026). Encours 2025 repris dans mort_g0."),
    "logements_rgph2024": dict(
        valeur=4.2656, unite="millions", libelle="Parc de logements au recensement de 2024",
        source="INS, RGPH 2024, Flash Logements (septembre 2025)", ext=None, source_ext="",
        note="RGPH 2014 : 3,29 millions, soit 97 600 logements de plus par an entre 2014 et 2024. Occupés 3,44 millions (80,7 %) ; secondaires ou à la disposition de ménages à l'étranger 0,383 million ; "
             "vacants 0,425 million. 75 % des ménages sont propriétaires, 620 000 locataires (17,9 %)."),
    "prix_m2_marche_2024": dict(
        valeur=2800.0, unite="TND/m²", libelle="Prix médian au m² des appartements anciens en vente (Grand Tunis, Cap Bon, Sahel, Sfax), 2024",
        source="Tecnocasa Tunisie, revue n° 53 (juillet 2024) : 206 appartements ; quartiers populaires et intermédiaires 1 840 TND/m², "
               "appartements de 60 à 110 m² : prix médian 230 000 TND",
        ext=2270.0, source_ext="Logement social neuf : SNIT (Sidi Hassine, Ezzahrouni, 2025-2026) et SPROLS (Mourouj 3, 2026), "
                               "1 940 à 2 740 TND/m², prix médian 176 000 TND",
        note="Valeur du parc (4,27 millions de logements, 100 m² en moyenne, urbain 1 840 TND/m², rural 800 TND/m², hypothèses) : "
             "environ 666 Md, soit 3,9 fois le PIB 2024, dont bâti 65 % (2,55 fois le PIB, kh0) et terrain 35 %."),
    "prix_immobilier_2025": dict(
        valeur=0.056, unite="part", libelle="Hausse des prix de l'immobilier bâti, T4 2025 sur un an",
        source="INS, Indice des prix de l'immobilier, T4 2025 (appartements +5,7 %, maisons +5,6 %, terrains +3,9 %)",
        ext=0.07, source_ext="Mubawab, bilan 2025 : prix +7 %, loyers +7,5 %",
        note="Transactions en recul au T4 2025 (appartements −4,9 %, maisons −2,4 %, terrains −2,9 %)."),
    "facilites_bct_lf": dict(
        valeur=[7.0, 7.0, 11.0, 9.8], unite="Md TND", libelle="Financement direct du Trésor par la BCT 2024-2027",
        source="Lois de finances 2024, 2025, 2026 ; projet de loi de finances 2027", ext=None, source_ext=""),
    "creances_classees_privees": dict(
        valeur=0.199, unite="part", libelle="Créances classées des entreprises privées fin 2024",
        source="BCT, rapport annuel sur la supervision bancaire 2024 (La Presse, L'Économiste maghrébin, "
               "novembre 2025) : 19,9 % pour les entreprises privées, 14,5 % pour l'ensemble des engagements, "
               "8 % pour les particuliers", ext=None, source_ext=""),
    "tunindex_trim": dict(
        valeur=[9042.0, 9342.0, 9653.0, 9954.0, 10974.0, 11577.0, 12478.0, 13450.0,
                15367.0, 19864.0, 18331.0, 19751.0],
        unite="points", libelle="TUNINDEX en fin de trimestre, 2024T1-2026T4 (fin 2023 : 8 751)",
        source="BVMT : +13,75 % en 2024, +35,12 % en 2025 (13 449,95 fin 2025) ; 2025 T1 +10,25 %, S1 +16,31 % ; "
               "2026 T1 +14,25 %, S1 +47,69 %, 18 330,85 le 29 sept. 2026, 19 750,98 le 2 déc. 2026 "
               "(Webmanagercenter, La Presse, L'Économiste maghrébin, Trading Economics)",
        ext=None, source_ext="",
        note="Trimestres 2024 et 2025 T3 interpolés géométriquement ; la valeur du 2 décembre 2026 tient lieu de "
             "fin 2026."),
    "capitalisation_bvmt": dict(
        valeur=26.46, unite="Md TND", libelle="Capitalisation boursière de la BVMT fin 2024",
        source="BVMT (26,46 Md fin 2024 ; 34,66 Md fin 2025 ; 39,5 Md fin février 2026, 24,7 % du PIB)",
        ext=None, source_ext=""),
    "benefices_cotees": dict(
        valeur=[1.986, 1.115], unite="Md TND",
        libelle="Bénéfices 2024 des sociétés cotées : secteur financier, autres secteurs",
        source="BVMT, 64 sociétés : 3 101 MD (+13,3 %), dont financier 1 986 MD (banques 1 683) ; "
               "dividendes distribués en 2025 : 1 568 MD (Webmanagercenter, 15 juillet 2025)",
        ext=None, source_ext=""),
    "benefices_cotees_serie": dict(
        valeur=[3.101, 3.324, 3.580], unite="Md TND", libelle="Bénéfices des sociétés cotées 2024, 2025, 2026 (estimé)",
        source="BVMT : 3 101 MD en 2024 ; +7,2 % en 2025 (3 179 MD pour 65 sociétés, La Presse 8 juillet 2026) ; "
               "2026 estimé avec la hausse du premier semestre (+7,7 %, 1 702 MD, La Presse 28 octobre 2026)",
        ext=None, source_ext=""),
    "dividendes_cotees": dict(
        valeur=1.568, unite="Md TND", libelle="Dividendes distribués en 2025 par les sociétés cotées (exercice 2024)",
        source="BVMT (Webmanagercenter, 15 juillet 2025) ; 1 727 MD en 2026 pour l'exercice 2025", ext=None, source_ext=""),
    "levees_actions": dict(
        valeur=0.08, unite="Md TND/an", libelle="Capitaux levés en actions sur la BVMT (moyenne 2008-2025)",
        source="BVMT : 1 451 MD levés par 41 introductions de 2008 à 2025 (La Presse, 19 août 2026) ; "
               "aucune introduction en 2023 et 2024 ; 83,7 M$ d'émissions primaires en 2023-2025 (Sika Finance)",
        ext=None, source_ext=""),
    "depots": dict(
        valeur=114.6, unite="Md TND", libelle="Dépôts bancaires fin 2024",
        source="BCT, Rapport de supervision 2024", ext=None, source_ext=""),
    "masse_monetaire_m3": dict(
        valeur=132.7, unite="Md TND", libelle="Masse monétaire M3 fin 2024",
        source="BCT, rapport annuel 2024 (M3 : 132,7 Md, +10,7 % en moyenne) ; Banque mondiale : monnaie au sens large 85,3 % du PIB en 2025",
        ext=None, source_ext="",
        note="Les dépôts du modèle sont le solde du bilan des banques (crédits + titres publics − refinancement − fonds propres) : "
             "ils comprennent des ressources que la BCT ne compte pas dans M3 (dépôts d'organismes publics, ressources spéciales, "
             "emprunts). La part des dépôts des ménages aisés hors M3 est calée pour que M2 du modèle égale M3 au départ."),
    "monnaie_fiduciaire": dict(
        valeur=22.5947, unite="Md TND", libelle="Billets et pièces en circulation fin 2024",
        source="BCT (22 594,7 MD au 31 déc. 2024 ; 26 876,8 MD fin 2025, +19 % ; 30 040 MD le 21 août 2026)",
        ext=None, source_ext="",
        note="La loi sur le chèque (entrée en vigueur en février 2025) a fait chuter les paiements par chèque "
             "(−61 % en valeur entre le S1 2024 et le S1 2026) et reporté une partie des transactions sur le "
             "liquide. Trajectoire retenue : 26,9 Md fin 2025, ≈ 29 Md en moyenne 2026."),
    "monnaie_fiduciaire_2025": dict(
        valeur=26.8768, unite="Md TND", libelle="Billets et pièces en circulation fin 2025",
        source="BCT (rapporté par La Presse / AllAfrica, mai 2026)", ext=None, source_ext=""),
    "credit_cheque_menages": dict(
        valeur=1.5, unite="Md TND", libelle="Crédit à la consommation par chèque post-daté, encours fin 2024 (estimation)",
        source="Estimation MOSAIC-K (hypothèse centrale ; hypothèse haute : 3 Md)",
        ext=None, source_ext="",
        note="Aucune statistique officielle. L'association ALERT estime que 70 % des chèques servaient de "
             "crédit ; les flux de chèques avec délai représentaient 16 % à 59 % des 123 Md compensés en 2024 "
             "(Ilboursa, sept. 2026). Avec un délai moyen de deux mois, l'encours total serait de 3 à 12 Md."),
    "credit_cheque_entreprises": dict(
        valeur=3.1, unite="Md TND", libelle="Crédit fournisseur par chèque détruit par la réforme (estimation centrale)",
        source="Ilboursa (sept. 2026) : flux résiduel non remplacé ≈ 18,5 Md/an × délai moyen de 2 mois",
        ext=None, source_ext="",
        note="Fourchette : 2,6 à 3,5 Md (P10-P90 de la simulation d'Ilboursa). Les découverts bancaires ont "
             "augmenté de 0,8 Md et la microfinance de 0,4 Md entre 2024 et 2025, d'où un taux de "
             "remplacement de l'ordre de 25 % retenu dans le modèle."),
    "exposition_groupe_oleicole": dict(
        valeur=0.5207, unite="Md TND", libelle="Engagements bancaires du groupe exportateur d'huile d'olive (avril 2025)",
        source="Rapport des commissaires aux comptes de BH Bank sur 2024 (450,7 MD, ≈ 33 % de ses fonds propres) ; "
               "Banque Zitouna (70 MD, largement sans garanties), rapportés par Ilboursa",
        ext=None, source_ext="",
        note="Créance classée saine au 31/12/2024, à reclasser en créance douteuse. Bénéfice 2024 de BH Bank "
             "ramené de 108 à 70,4 MD. Passif total du groupe estimé à plus de 180 M€ (bancaire + chèques "
             "impayés) par Italia Oggi. Personne n'a été jugé à ce stade."),
    "pertes_tsi": dict(
        valeur=0.30, unite="Md TND", libelle="Pertes présumées des clients de l'intermédiaire en Bourse TSI",
        source="Presse (Entreprises Magazine, WMC, Business News : 250 à 400 MD) ; enquête judiciaire en cours",
        ext=None, source_ext="",
        note="Qualification de chaîne de Ponzi avancée par l'association ALERT (billets de trésorerie, rendements "
             "promis de plus de 10 % par mois), non établie par un tribunal."),
    "refinancement": dict(
        valeur=13.688, unite="Md TND", libelle="Refinancement BCT (moyenne 2024)",
        source="BCT, Rapport annuel 2024", ext=None, source_ext=""),
    "solvabilite": dict(
        valeur=0.144, unite="%", libelle="Ratio de solvabilité des banques 2024 (Tier 1 : 11,7 %)",
        source="BCT, Rapport de supervision 2024", ext=None,
        source_ext="Non disponible : la base WDI du FMI/BM (FB.BNK.CAPA.ZS) n'a pas pu être lue"),
    "creances_classees": dict(
        valeur=0.145, unite="%", libelle="Taux de créances classées fin 2024",
        source="BCT, Rapport de supervision 2024", ext=None,
        source_ext="Banque mondiale FB.AST.NPER.ZS : pas de valeur publiée pour la Tunisie"),

    # ------------------------------------------------------------------ Extérieur
    "taux_change": dict(
        valeur=TND_USD_2024, unite="TND/USD", libelle="Taux de change moyen 2024",
        source="BCT", ext=3.10745, source_ext="FMI, IFS via Banque mondiale PA.NUS.FCRF"),
    "solde_courant": dict(
        valeur=-0.015, unite="% PIB", libelle="Solde courant 2024",
        source="BCT, Rapport annuel 2024 (−1,5 %)", ext=-0.0160,
        source_ext="Banque mondiale, WDI BN.CAB.XOKA.GD.ZS"),
    "reserves": dict(
        valeur=27.0, unite="Md TND", libelle="Avoirs nets en devises fin 2024 (121 jours d'importation)",
        source="BCT, 31 déc. 2024 (27,3 Md dans le rapport annuel)",
        ext=9.3436 * TND_USD_2024, source_ext="FMI IFS via Banque mondiale FI.RES.TOTL.CD : 9,34 Md USD (4,5 mois)",
        note="Avoirs nets (BCT) contre réserves brutes or compris (FMI)."),
    "transferts": dict(
        valeur=8.13, unite="Md TND", libelle="Revenus du travail des Tunisiens à l'étranger 2024",
        source="BCT, 7 janv. 2025", ext=0.06335 * PIB_2024,
        source_ext="Banque mondiale, WDI BX.TRF.PWKR.DT.GD.ZS : 6,3 % du PIB",
        note="La Banque mondiale compte aussi la rémunération des salariés et d'autres transferts personnels. "
             "Le modèle retient cette mesure large (transferts_bdp), cohérente avec le solde courant."),
    "transferts_bdp": dict(
        valeur=0.06335 * PIB_2024, unite="Md TND",
        libelle="Transferts personnels reçus 2024 (définition balance des paiements)",
        source="BCT, balance des paiements (rémunération des salariés + transferts personnels)",
        ext=0.06335 * PIB_2024, source_ext="Banque mondiale, WDI BX.TRF.PWKR.DT.GD.ZS : 6,3 % du PIB"),
    "balance_biens_douane": dict(
        valeur=-18.9, unite="Md TND", libelle="Balance commerciale des biens 2024 (FOB/CAF, statistiques douanières)",
        source="INS, commerce extérieur 2024 (exportations 62,0 ; importations 81,0 ; couverture 76,6 %)",
        ext=-18.9, source_ext="BCT, rapport annuel 2024 (cité par Business News, déc. 2025)",
        note="La balance des paiements (MBP6) enregistre −30,4 Md pour les biens et +22,7 Md pour les "
             "services : le travail à façon des entreprises exportatrices y est classé en services. "
             "Le modèle suit la présentation douanière, plus lisible."),
    "deficit_energetique": dict(
        valeur=-10.8, unite="Md TND", libelle="Déficit de la balance énergétique 2024",
        source="INS, commerce extérieur 2024", ext=-10.87,
        source_ext="BCT, rapport annuel 2024 (cité par Business News, déc. 2025)"),
    "revenus_primaires_secondaires": dict(
        valeur=5.12, unite="Md TND", libelle="Revenus primaires et secondaires, solde 2024",
        source="BCT, rapport annuel 2024", ext=None, source_ext="",
        note="Inclut les revenus du travail des Tunisiens à l'étranger, les intérêts et les dividendes."),
    "tourisme": dict(
        valeur=7.49, unite="Md TND", libelle="Recettes touristiques 2024",
        source="BCT, 7 janv. 2025", ext=None, source_ext=""),
    "ide": dict(
        valeur=0.01471 * PIB_2024, unite="Md TND", libelle="IDE entrants nets 2024 (balance des paiements)",
        source="FIPA : 2,91 Md TND (définition plus large)", ext=0.01471 * PIB_2024,
        source_ext="Banque mondiale, WDI BX.KLT.DINV.WD.GD.ZS : 1,47 % du PIB",
        note="Le modèle retient la mesure de balance des paiements (cohérente avec le solde courant)."),

    # ------------------------------------------------------------------ Énergie
    "capacite_gaz": dict(
        valeur=5.65, unite="GW", libelle="Capacité thermique au gaz 2024",
        source="STEG (parc thermique)", ext=5.65, source_ext="BloombergNEF, Climatescope 2025"),
    "capacite_renouvelable": dict(
        valeur=1.084, unite="GW", libelle="Capacité renouvelable installée fin 2024 (dont hydro 66 MW)",
        source="STEG / ANME", ext=1.084, source_ext="IRENA, Renewable Capacity Statistics 2025"),
    "production_electricite": dict(
        valeur=19.6, unite="TWh", libelle="Production nationale d'électricité 2024",
        source="ONEM, conjoncture énergétique (17,97 TWh à fin novembre, annualisé)",
        ext=19.27 + 0.8, source_ext="BloombergNEF Climatescope : 19,27 TWh au gaz ; renouvelable ≈4 %",
        note="Les importations (Algérie, Libye) couvrent 14 % des besoins : demande ≈ 22,6 TWh."),
    "demande_electricite": dict(
        valeur=22.6, unite="TWh", libelle="Besoins du marché local (production + importations)",
        source="ONEM (importations = 14 % des besoins)", ext=None, source_ext=""),
    "pointe": dict(valeur=4.888, unite="GW", libelle="Pointe de consommation (14 août 2024)",
                   source="ONEM / STEG", ext=None, source_ext=""),

    # ------------------------------------------------------------------ Eau et terres
    "eau_mobilisable": dict(
        valeur=4800.0, unite="Mm3/an", libelle="Ressources en eau mobilisables (taux de mobilisation > 90 %)",
        source="Ministère de l'Agriculture (repris par la presse, 2024)", ext=4615.0,
        source_ext="FAO AQUASTAT : ressources renouvelables totales 4 615 Mm3/an"),
    "part_eau_agriculture": dict(
        valeur=0.77, unite="%", libelle="Part de l'agriculture dans les prélèvements",
        source="Ministère de l'Agriculture : ≈80 % (ménages 13 %, industrie 5 %, tourisme 2 %)",
        ext=0.774, source_ext="FAO (WEPS-NENA, AQUASTAT) : 77,4 %"),
    "superficie_irriguee": dict(
        valeur=0.435, unite="M ha", libelle="Superficie irriguée",
        source="Ministère de l'Agriculture (2018)", ext=0.435, source_ext="FAO WEPS-NENA (d'après MINAGRI 2018)"),
    "dessalement": dict(
        valeur=110.0, unite="Mm3/an", libelle="Capacité de dessalement (mer et eaux saumâtres)",
        source="ESTIMATION à partir des capacités annoncées par la SONEDE (Djerba, Zarat, Sfax, saumâtre)",
        ext=None, source_ext="",
        note="Valeur la moins sûre du jeu de données ; à remplacer par le chiffre officiel de la SONEDE."),

    # ------------------------------------------------------------------ Inégalités, pauvreté, inflation (§ 22)
    "gini_2021": dict(
        valeur=0.353, unite="%", libelle="Indice de Gini de la dépense par personne, 2021",
        source="INS, EBCNV 2021", ext=0.337, source_ext="Banque mondiale, Poverty and Inequality Platform",
        note="Agrégats de bien-être différents. Sens de l'évolution 2015-2021 opposé : INS 36,5 → 35,3 ; "
             "Banque mondiale 32,8 → 33,7."),
    "gini_2015": dict(
        valeur=0.365, unite="%", libelle="Indice de Gini de la dépense par personne, 2015",
        source="INS, EBCNV 2015", ext=0.328, source_ext="Banque mondiale, WDI SI.POV.GINI"),
    "pauvrete_2021": dict(
        valeur=0.166, unite="%", libelle="Taux de pauvreté monétaire 2021 (seuil national, 2 536 DT par an)",
        source="INS, EBCNV 2021", ext=0.007, source_ext="Banque mondiale, seuil international de 3 $ par jour (PPA 2021)",
        note="Seuils sans commune mesure : l'écart ne traduit pas une contradiction."),
    "pauvrete_2023": dict(
        valeur=0.184, unite="%", libelle="Taux de pauvreté 2023 (effet de l'inflation 2021-2023)",
        source="UNICEF (2024), microsimulation sur l'EBCNV 2021 (l'INS n'a pas publié d'estimation)", ext=None,
        source_ext="", note="Sert à caler la dépense par personne au départ du modèle (début 2024)."),
    "pauvrete_extreme_2021": dict(
        valeur=0.029, unite="%", libelle="Taux de pauvreté extrême 2021", source="INS, EBCNV 2021",
        ext=None, source_ext=""),
    "part_alimentaire_q1": dict(
        valeur=0.350, unite="%", libelle="Part de l'alimentation dans le budget du 1er quintile, 2021",
        source="INS, EBCNV 2021", ext=0.3501, source_ext="UNICEF, profil de pauvreté (microdonnées de l'INS)"),
    "part_alimentaire": dict(
        valeur=0.301, unite="%", libelle="Part de l'alimentation dans la dépense des ménages, 2021",
        source="INS, EBCNV 2021 (structure agrégée)", ext=0.3103,
        source_ext="UNICEF : moyenne des parts budgétaires des ménages",
        note="Agrégat « ploutocratique » contre moyenne « démocratique » des ménages."),
    "ponderation_alimentation_ipc": dict(
        valeur=0.262, unite="%", libelle="Pondération de l'alimentation dans l'IPC (base 2015)",
        source="INS, IPC base 2015", ext=0.289, source_ext="INS, EBCNV 2015 (part dans la dépense)",
        note="Le panier de l'IPC ne retient que la dépense marchande (autoconsommation exclue)."),
    "inflation_2025": dict(
        valeur=0.053, unite="%", libelle="Inflation moyenne 2025", source="INS, IPC",
        ext=None, source_ext="FMI (octobre 2026) : reprend l'IPC de l'INS ; prévoit 5,5 % en 2026 et 6,3 % en 2027"),
    "alim_subventionnee_q1": dict(
        valeur=0.083, unite="%", libelle="Produits alimentaires subventionnés dans la consommation du 1er quintile",
        source="Banque mondiale, revue des dépenses publiques (enquête 2015)", ext=None, source_ext="",
        note="4,4 % pour l'ensemble des ménages."),
    "chomage_jeunes": dict(
        valeur=0.402, unite="%", libelle="Taux de chômage des 15-24 ans, 2024 (moyenne T1-T3)",
        source="INS, indicateurs trimestriels de l'emploi et du chômage : 39,2 % (T1), 41,0 % (T2), 40,5 % (T3) ; "
               "pas d'enquête au T4 2024 (recensement)",
        ext=None, source_ext="",
        note="Chômeurs de 15-24 ans rapportés aux actifs de 15-24 ans (étudiants inactifs exclus)."),
}

# Couples trimestriels INS (chômage total, chômage des 15-24 ans), en fraction : base du lien
# entre les deux taux (rapport de cotes constant, voir chomage_jeunes() ci-dessous).
CHOMAGE_JEUNES_OBS = [
    ("2022T3", 0.153, 0.378), ("2023T1", 0.161, 0.402), ("2024T1", 0.162, 0.392),
    ("2024T2", 0.160, 0.410), ("2024T3", 0.160, 0.405), ("2025T1", 0.157, 0.377),
    ("2025T2", 0.153, 0.368), ("2025T3", 0.154, 0.401), ("2025T4", 0.152, 0.384),
]


def _cote(u):
    return u / (1 - u)


# rapport de cotes moyen (moyenne géométrique) entre chômage des jeunes et chômage total
RAPPORT_COTES_JEUNES = float(__import__("math").exp(sum(
    __import__("math").log(_cote(j) / _cote(t)) for _, t, j in CHOMAGE_JEUNES_OBS) / len(CHOMAGE_JEUNES_OBS)))


def chomage_jeunes(u):
    """Chômage des 15-24 ans associé à un taux de chômage total u (fractions).

    Indicateur satellite : le modèle ne distingue pas les âges. On suppose constant le rapport des cotes
    u_j/(1-u_j) ÷ u/(1-u), stable entre 2022 et 2025 dans les données de l'INS. Il ne rétroagit sur rien.
    """
    k = RAPPORT_COTES_JEUNES * _cote(u)
    return k / (1 + k)

# --------------------------------------------------------------------------------------------
# Hypothèses de répartition (non publiées sous cette forme) — en Md TND 2024
# --------------------------------------------------------------------------------------------
HYPOTHESES = dict(
    # répartition de la FBCF (24,3 Md) par investisseur
    # pétrole : IDE de l'énergie 0,69 Md en 2024 (FIPA) ; mines : CPG (estimation)
    fbcf=dict(agriculture=1.3, industrie=3.2, btp=1.0, services=6.4, energie=1.0, petrole=0.6, mines=0.2,
              logement_menages_formels=3.6, logement_menages_modestes=1.5, administrations=5.5),
    # répartition des exportations (79,9 Md) par branche
    # pétrole brut : 28 800 b/j × 365 × 80,5 $ × 3,107 TND/$ ≈ 2,6 Md (ONEM, Brent moyen 2024) ;
    # mines : phosphate brut non transformé par le GCT ≈ 0,4 Md (estimation)
    exportations=dict(agriculture=4.5, industrie=54.5, services=17.9, petrole=2.6, mines=0.4),
    # investissement des entreprises publiques hors énergie (inclus dans la FBCF des branches) : CPG/GCT,
    # STIR, transport, télécoms ; la STEG est la branche énergie
    fbcf_entreprises_publiques=dict(industrie=0.25, btp=0.05, services=0.60, petrole=0.20, mines=0.15),
    # part de la consommation des ménages modestes / informels (H2)
    part_conso_H2=0.437,
    # dette intérieure : détenteurs
    dette_int_bct=10.0,          # facilités 2024 (7 Md) et achats fermes antérieurs
    dette_int_non_bancaires=35.0,  # ménages, assurances, caisses sociales, emprunt national, dépôts au Trésor
    # dette extérieure de l'État : part concessionnelle / multilatérale
    part_concessionnelle_etat=0.67,
    # dette des entreprises
    credit_entreprise_publique_energie=5.0,  # STEG, en dinars
    credit_agriculture=4.0,
    dette_ext_energie=6.0,       # part de la STEG dans la dette extérieure des entreprises publiques
    depots_non_residents=5.0,
    devises_informelles=3.2,     # ≈2 % du PIB
    fonds_propres_banques=0.11,  # rapport fonds propres / crédits
    valeur_fonciere=0.8,         # en part du PIB
)


def v(cle):
    """Valeur retenue pour une donnée."""
    return D[cle]["valeur"]


# ------------------------------------------------------------------ Encours de départ (début 2024 = fin 2023)
# La simulation commence au 1er janvier 2024 : ses encours de départ sont ceux de fin 2023. Les données
# ci-dessus (fin 2024) restent les valeurs observées, qui servent à contrôler la simulation de l'année 2024.
# Les flux de calage (PIB, salaires, impôts, intérêts de 2024) ne changent pas.
DEPART_ACTIF = True   # mis à False par la rétrosimulation 2015-2024, qui a ses propres encours de départ
M3_2023 = 120.6
DEPART = {
    "dette_publique": (126.501, "Ministère des Finances, exécution du budget fin 2023 : 126 501 MD (79,8 % du PIB)"),
    "dette_interieure_part": (0.472, "Ministère des Finances : dette intérieure 47,2 % de l'encours fin 2023"),
    "credit_bancaire": (115.4, "BCT, rapport de supervision 2024 : 118,6 Md fin 2024, +2,8 % sur 2023 (115,4 Md)"),
    "credit_menages": (28.75, "BCT : 29,407 Md fin 2024, +2,3 % sur un an"),
    "credit_habitat": (13.42, "BCT : 13,523 Md fin 2024, +0,8 % sur un an"),
    "reserves": (26.11, "BCT, rapport annuel 2024 : 26,4 Md fin 2023 contre 27,3 Md fin 2024 (même rapport appliqué aux 27,0 Md retenus)"),
    "refinancement": (14.604, "BCT, rapport annuel 2024 : refinancement moyen 14,604 Md en 2023"),
    "depots": (114.6 * M3_2023 / 132.7, "dépôts fin 2024 ramenés à fin 2023 au rythme de M3"),
    "monnaie_fiduciaire": (20.842, "BCT, rapport annuel 2023 : billets et monnaies 20 842 MD fin 2023"),
    "masse_monetaire_m3": (M3_2023, "estimation : M3 fin 2024 (132,7 Md, BCT) divisé par 1,10, croissance de fin d'année "
                                    "cohérente avec la croissance moyenne de 10,7 % en 2024 (BCT)"),
    "dette_ext_ent_privees": (1.907 * 81.729 / 75.966, "dette extérieure à long terme : 81,729 Md fin 2023 contre "
                                                       "75,966 Md fin 2024 (BCT, rapport statistique 2024), même rapport"),
}
HY_DEPART = {
    "dette_int_bct": (3.0, "10 Md fin 2024 moins la facilité de 7 Md accordée en 2024"),
    "dette_int_non_bancaires": (35.0 * 126.501 * 0.472 / (135.0 * 0.538), "même part de la dette intérieure qu'en 2024"),
}
# Dette extérieure de l'État : 66,8 Md fin 2023 (126,5 × 52,8 %) ; 62,4 Md fin 2024 avec 5,19 Md de tirages en 2024
# (BCT). Principal remboursé en 2024 ≈ 66,8 − 62,4 + 5,19 ≈ 9,5 Md, porté par une tranche échue en 2024.
ECHEANCES_2024 = 9.5


def vd(cle):
    """Encours de départ (fin 2023) si la donnée en a un, sinon la valeur retenue."""
    return DEPART[cle][0] if DEPART_ACTIF and cle in DEPART else D[cle]["valeur"]


def hd(cle):
    """Hypothèse de départ (fin 2023) si elle en a une, sinon l'hypothèse retenue."""
    return HY_DEPART[cle][0] if DEPART_ACTIF and cle in HY_DEPART else HYPOTHESES[cle]


def tableau_validation():
    """Liste de lignes (libellé, valeur, unité, source nationale, valeur externe, source externe, écart %, note)."""
    lignes = []
    for cle, d in D.items():
        ext = d.get("ext")
        ecart = None
        if ext is not None and d["unite"].startswith("%"):
            ecart = (d["valeur"] - ext) * 100      # écart en points de pourcentage pour les ratios
        elif ext is not None and ext != 0:
            ecart = (d["valeur"] - ext) / abs(ext) * 100   # écart relatif en %
        lignes.append(dict(cle=cle, libelle=d["libelle"], valeur=d["valeur"], unite=d["unite"],
                           source=d["source"], ext=ext, source_ext=d.get("source_ext", ""),
                           ecart=ecart, note=d.get("note", "")))
    return lignes
