# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
MOSAIC-K
========
Modèle Ouvert, Stock-flux cohérent, Avec Informel et Contraintes physiques,
à dynamique de Keen-Minsky.

Prototype pour un pays à revenu intermédiaire de type Tunisie, synthétisant :
  * le noyau Keen-Minsky : courbe de Phillips (cycle de Goodwin) + investissement
    non linéaire fonction de la part des profits nets + dette privée endogène,
    spéculation foncière de type « Ponzi » (Grasselli & Costa Lima) ;
  * l'économie ouverte (inspirée de GEMMES-Tunisie) : balance des paiements, réserves,
    taux de change géré, risque pays, dette en devises (État, entreprises, entreprise
    publique d'énergie), arrêts brutaux du financement extérieur ;
  * 5 branches marchandes en entrées-sorties (Leontief) + administration non marchande ;
  * l'informel transversal (part informelle de chaque branche, productivité plus faible,
    pas de TVA ni de cotisations, pas d'accès au crédit, contrebande et marché parallèle) ;
  * les transferts des émigrés en deux canaux (formel / informel), dépôts de la diaspora ;
  * les contraintes physiques : eau (bilan, dessalement, nappes, salinisation),
    terres (irriguées / pluviales), capacité électrique installée (gaz / renouvelables).

Temps continu discrétisé (pas trimestriel, dt = 0,25 an) ; tous les flux sont des taux
annuels, les stocks évoluent de flux × dt. Les comportements dépendent des valeurs de la
période précédente : le modèle est récursif, sans résolution simultanée.

CALIBRAGE : Tunisie 2024, en milliards de dinars courants (voir donnees_tunisie.py). Les agrégats de
2024 sont reproduits exactement ; les paramètres de comportement ne sont pas estimés économétriquement,
les projections illustrent donc des mécanismes et ne sont pas des prévisions.
"""
import numpy as np
import donnees_tunisie as dt_
from donnees_tunisie import v as dv, HYPOTHESES as HY
import dette_exterieure as dx
import distribution as _dist

BRANCHES = ["Agriculture", "Industrie", "Énergie", "BTP-immobilier", "Services marchands"]
A, I, E, C, S, O, M = range(7)   # O : pétrole brut (extraction) ; M : mines (phosphate)
NB = 7
MARCH = [I, C, S]          # branches dont l'investissement suit la fonction de Keen


# =====================================================================================
# 1. PARAMÈTRES
# =====================================================================================
def parametres():
    P = dict(
        dt=0.25, an0=2024, an1=2037,   # horizon : dernière année complète simulée = 2036

        # ---------- Entrées-sorties (coefficients domestiques a[i, j] : intrant i par unité de j)
        Ad=np.array([
            #  A     I       E     C     S      O     M
            [0.10, 0.10,   0.00, 0.00, 0.02,  0.00, 0.00],   # Agriculture
            [0.12, 0.20,   0.05, 0.30, 0.08,  0.05, 0.08],   # Industrie
            [0.02, 0.03,   0.02, 0.02, 0.015, 0.02, 0.06],   # Énergie (électricité, gaz)
            [0.01, 0.01,   0.02, 0.05, 0.02,  0.03, 0.03],   # BTP
            [0.07, 0.12,   0.05, 0.10, 0.15,  0.08, 0.10],   # Services
            [0.00, 0.00,   0.00, 0.00, 0.00,  0.00, 0.00],   # Pétrole brut (exporté ; le raffiné est importé)
            # Mines : phosphate vendu au GCT (≈1,1 Md TND en 2024, rapporté à la production industrielle)
            [0.00, 0.0103, 0.00, 0.00, 0.00,  0.00, 0.00],
        ]),
        m_int=np.array([0.05, 0.30, 0.00, 0.08, 0.05, 0.05, 0.05]),   # intrants importés (hors gaz)

        # ---------- Fiscalité
        tau_v=0.15, tau_m=0.05, tau_w=0.20, tau_sc=0.25, tau_c=0.25, pi_ss=0.90,
        # passage des taux légaux (curseurs) aux taux effectifs : taux légaux de 2026 et part de la recette
        # concernée (classeur « Programmes retenus », onglet Fiscalité) : TVA au taux normal de 19 % (75 % de la
        # TVA), IR des tranches au-dessus de 30 % (35 % de l'IR, taux marginal moyen 36 %), IS des sociétés
        # imposées à 35-40 % (45 % de l'IS, taux moyen 37 %)
        fisc_tva=0.19, fisc_ptva=0.75, fisc_ir=0.36, fisc_pir=0.35, fisc_is=0.37, fisc_pis=0.45,

        # ---------- Investissement étranger exportateur, logistique (scénario « Réformes » ; inactifs sinon)
        # attractivité des IDE : élasticité au coût relatif de production en devises (compétitivité-prix de
        # l'industrie), freins de la prime parallèle et de la prime pays, gain logistique ; les usines nouvelles
        # entrent en production après ide_Tb années et exportent ide_kx fois leur capital ; leur part produite
        # localement passe de 44 % (entreprises totalement exportatrices 2024 : importations ≈ 56 % de leurs
        # exportations, Trésor français) à 55 % en dix ans ; diffusion de productivité vers l'industrie
        ide_eps=1.5, ide_kpr=2.0, ide_krk=4.0, ide_phiL=0.6, ide_sm=0.6, ide_Tb=2.5, ide_kx=1.5,
        ide_lam0=0.44, ide_lam1=0.55, ide_Tlam=10.0, ide_spill=0.02,
        log_c=0.06,          # baisse maximale du coût de mise sur le marché des exportations (indice logistique = 1)

        # ---------- Informel
        # part informelle de la production, calée pour reproduire ≈44 % d'emploi informel (agriculture ≈85 %,
        # industrie ≈30 %, BTP ≈60 %, services marchands ≈52 %)
        sig0=np.array([0.72, 0.16, 0.00, 0.40, 0.33, 0.0, 0.0]),
        rho_inf=0.45,        # productivité informelle / formelle
        sig1=1.5,            # sensibilité de l'informalité au recul de l'emploi formel
        beta_sig=0.5,        # vitesse d'ajustement de la part informelle
        sig_vmax=0.025,      # baisse maximale de la part informelle d'une branche : 2,5 points par an (décembre 2026)
        u_min=0.04,          # chômage frictionnel : plancher du taux de chômage (décembre 2026)
        psi_inf=0.30,        # poids de l'emploi informel dans la pression salariale
        nu_cb=np.array([0.04, 0.15]),   # part prévue de contrebande dans les achats de biens industriels (H1, H2)
        mg_cb=0.15,          # marge des commerçants informels
        beta_fx2=0.5,        # mobilisation annuelle du stock de devises informelles
        phi_fx2=0.08,        # encaisse en devises désirée par H2 (en part du revenu)

        # ---------- Productivité
        g_a=np.array([0.012, 0.015, 0.012, 0.008, 0.010, 0.0, 0.0]), g_aI=0.004,

        # ---------- Emploi et population initiaux (millions)
        # emploi par branche (millions, INS T1 2024) : services marchands = services − fonction publique ;
        # BTP = industries non manufacturières − énergie (≈30 000 emplois STEG et assimilés)
        # pétrole et gaz ≈ 8 000 emplois, mines (CPG, phosphate) ≈ 15 000, pris sur les industries non manufacturières
        N0=np.array([dv("emploi_agri"), dv("emploi_manuf"), 0.030, dv("emploi_ind_nonmanuf") - 0.030 - 0.023,
                     dv("emploi_services") - dv("effectif_public"), 0.008, 0.015]),
        NG0=dv("effectif_public"), LF0=dv("pop_active"), Pop0=dv("population"),
        g_pop=0.008, g_LF=0.011, g_NG=0.008,
        ws=np.array([0.40, 0.50, 0.30, 0.50, 0.50, 0.20, 0.60]),   # coût du travail / VA formelle initiale

        # ---------- Marché du travail : Phillips à la Keen/Goodwin
        # courbe de Phillips estimée (estimation.py, 1995-2021) : pente non significative, valeur retenue
        # dans l'intervalle de confiance (−0,1 pt de salaire par pt de chômage) ; indexation 0,32 ;
        # transmission de la productivité aux salaires 0,69
        phi1=0.0033, gamma=0.32, theta_a=0.69, gammaG=0.5, pi_T=0.045, infl0=dv("inflation"),   # pi_T : 6 % -> 4,5 % (décembre 2026)

        # ---------- Prix
        beta_p=1.2,          # vitesse d'ajustement des prix vers la cible
        pi_lag=0.0602,       # inflation des coûts en régime (marge cible) : calée sur l'inflation de 2025 (INS : 5,3 %),
                             # filières encadrées comprises
        vol_alim=0.3,        # choc alimentaire : baisse des volumes agricoles par point de prime de prix (le cheptel,
                             # environ 35-40 % de la production agricole, recule ; hypothèse)
        mu1=0.30,            # marge sensible à l'utilisation des capacités
        mu1A=0.40,           # marge agricole sensible à la pénurie
        pA_plaf=1.5,         # plafond du prix agricole : 1,5 fois la parité d'importation droits compris (décembre 2026)
        psi_ip=np.array([0.5, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]),   # poids de la parité importation dans le prix cible

        # ---------- Consommation
        bs=np.array([[0.10, 0.31, 0.03, 0.00, 0.56, 0.0, 0.0],    # coefficients budgétaires H1 (ménages formels)
                     [0.22, 0.31, 0.03, 0.00, 0.44, 0.0, 0.0]]),  # H2 (ménages modestes / informels / récepteurs)
        alpha2=np.array([0.03, 0.05]), alpha_r=0.3, beta_c=2.0,
        # consommation : propension marginale au revenu transitoire (salariés, autres ménages) et vitesse
        # d'intégration d'un revenu nouveau au revenu permanent (par an ; 0,15 : environ 6 à 7 ans)
        cons_mt=np.array([0.6, 0.4]), cons_lp=0.15, cons_g=0.012,
        # transformation structurelle (indice 0 à 1) : parts de marché à l'export de l'industrie et des services
        # (qualité, gamme, nouvelles branches) et intégration locale (baisse des parts importées des biens
        # industriels achetés par les ménages, les entreprises et l'État) ; intensité 1 = entre Maroc et Malaisie
        tr_x=0.30, tr_xs=0.15, tr_m=0.15,
        c_h2=0.95,
        # stocks de logements et d'équipements publics (bilans seulement, sans effet sur les comportements) :
        # valeur initiale en part du PIB 2024 : logements 2,55 = part du bâti (65 %) de la valeur de marché du parc
        # (4,27 millions de logements au RGPH 2024, 100 m² en moyenne, 1 840 TND/m² en ville d'après Tecnocasa 2024,
        # quartiers populaires et intermédiaires, et 800 TND/m² en milieu rural, hypothèse : environ 666 Md) ;
        # hypothèses : équipements publics
        # 0,8, ordre de grandeur des estimations du FMI pour les pays à revenu intermédiaire) et dépréciation
        kh0=2.55, delta_h=0.02, kg0=0.8, delta_g=0.03,           # propension moyenne à consommer des ménages modestes (H2) en 2024, sur leur revenu
        h_rem=0.25,          # part des transferts reçus par H2 consacrée au logement
        phi_m=0.40, am=0.05, # part du logement H1 financée à crédit ; amortissement des prêts immobiliers

        # ---------- Importations
        mu_c0=np.array([0.08, 0.55, 0.00, 0.00, 0.05, 0.0, 0.0]),  # propensions à importer (demande finale)
        eps_m=0.6, beta_mu=0.5, cmp=0.5, cover_floor=3.0,
        mu_st=0.03,          # contenu importé des structures (BTP)

        # ---------- Exportations
        eps_x=1.0, eps_s=0.8, chi_A=0.15, beta_x=1.0,
        # part du tourisme dans les exportations de services (BCT 2024 : 7,6 Md TND de recettes touristiques ;
        # exportations de services du modèle 18,2 Md)
        theta_tour=0.42,
        # prix à l'exportation : part fixée par le marché mondial (preneur de prix) vs coût domestique
        # part du prix à l'exportation fixée en devises : l'industrie exportatrice est surtout « offshore » (régime
        # totalement exportateur, facturation en euros) ; tourisme et transport en partie en devises (déc. 2026 :
        # 0,50 et 0,40 auparavant ; le test sur le passé sous-estimait le PIB nominal)
        psi_x=np.array([0.85, 0.85, 0.0, 0.0, 0.60, 1.0, 1.0]),

        # ---------- Investissement : fonction de Keen  I/VA = ka + kb·exp(k2·(π − π0))
        # fonction d'investissement estimée (estimation.py) : semi-élasticité aux profits 5,4 % par point
        # (FBCF privée 1994-2007) ; accélérateur ; ajustement partiel ρ = 0,80 (FBCF totale 1994-2021)
        k2=8.0, kslope=0.97, zeta_u=1.0, beta_I=0.22, inv_priv_b=1.0,
        k_eq=dict(firm=0.50, ener=0.70, hous=0.05, gov=0.25, des=0.60, irr=0.40),
        mu_eq=dict(firm=0.60, ener=0.80, hous=0.50, gov=0.55, des=0.85, irr=0.50),
        delta=np.array([0.05, 0.06, 0.04, 0.06, 0.04, 0.08, 0.06]),
        v=np.array([0.8, 0.35, 4.0, 0.65, 1.04, 3.0, 1.5]),   # coefficient de capital (capital / capacité de production brute)
        u0=np.array([1.0, 0.80, 0.80, 0.80, 0.80, 1.0, 1.0]),
        # entreprises publiques : part publique de la production formelle de chaque branche
        # (A, I : GCT, STIR ; E : STEG ; C ; S : transport, télécoms ; O : part de l'ETAP dans les concessions ;
        # M : CPG) et des banques
        theta_pub=np.array([0.0, 0.05, 1.0, 0.02, 0.06, 0.5, 1.0]), theta_bank_pub=0.38,
        theta_d=0.60,        # taux de distribution des dividendes (valeur de départ, recalé par branche)
        g_n=0.07,            # croissance nominale de référence pour caler l'endettement initial
        s_row=np.array([0.0, 0.3, 0.0, 0.0, 0.10, 0.5, 0.0]),   # part des dividendes versée à l'étranger (IDE)
        fdi=dv("ide") / dv("pib"),   # IDE entrants (part du PIB)
        omega_f=0.25, beta_dep=1.0,
        phiFX=np.array([0.0, 0.20, 0.60, 0.05, 0.10, 0.30, 0.10]),   # part désirée d'endettement en devises
        aF=0.30,             # remboursement forcé des prêts en devises en cas de fermeture des marchés

        # ---------- Spéculation foncière (Ponzi)
        psi1=0.6, eps_land=0.8,

        # ---------- Créances douteuses
        wo0=0.010, wo1=0.25, wo2=0.15, wo0m=0.004,

        # ---------- Banques
        CAR_T=0.095, eta_c=2.0, rho_r=0.03, theta_b=0.484, oc=0.020,
        # bénéfice net des banques résidentes 2024 : 1 576 MD, dividendes 48,4 % (BCT, supervision bancaire) ;
        # les commissions et revenus hors intérêts (fee_b, en part des crédits, calé) sont imputés aux ménages
        # salariés, faute de répartition entre ménages et entreprises
        benef_b0=1.576, fee_b=0.0,
        # valeur ajoutée des activités financières au sens des comptes nationaux (affichage seulement) : produit net
        # bancaire du modèle (marge d'intérêts + commissions = salaires bancaires + bénéfice avant impôt + provisions)
        # plus les autres activités financières (assurances, leasing, microfinance), en part du PIB, calées pour que le
        # total fasse 4,11 % du PIB en 2024 (INS, comptes de la nation 2020-2024 : « activités financières et
        # d'assurances », 6 564,8 MD sur 159 760,6 MD). Retirée des services marchands : le PIB total ne change pas.
        fin_autres=0.0079,
        # réforme foncière (programme) : part des logements titrés 11 % en 2024 (environ 480 000 sur 4,27 millions,
        # Africa Housing Finance Yearbook 2024 et RGPH 2024) ; par point de part titrée en plus (tit_add) :
        # nouveaux crédits immobiliers × (1 + tit_k·tit_add), pertes sur créances × (1 − tit_lgd·tit_add) (garanties
        # réalisables), marge de crédit − tit_s·tit_add, droits d'enregistrement et autres impôts indirects
        # × (1 + tit_r·tit_add) (ventes enregistrées) : hypothèses
        titre0=0.11, tit_k=2.0, tit_lgd=0.6, tit_s=0.012, tit_r=0.2,
        tit_h=0.3,           # investissement logement des ménages × (1 + tit_h·tit_add) : construction finançable à crédit
        part_cash_H1=0.6, beta_cash=2.0,   # part des billets détenue par H1 ; vitesse d'ajustement (par an)
        # crédit par chèque post-daté (voir donnees_tunisie.py, « credit_cheque_menages » et « credit_cheque_entreprises »)
        tc_cut=0.60,         # part du crédit par chèque qui disparaît avec la réforme
        tc_repl=0.25,        # part remplacée par d'autres crédits (microfinance, crédit bancaire)
        beta_tc=2.0,         # vitesse de dénouement (par an) : l'essentiel en un an
        tc_F_net=0.5,        # part du crédit fournisseur détruit qui n'est compensée ni par le liquide ni par les traites
        tc_F_parts=np.array([0.0, 0.25, 0.0, 0.15, 0.60, 0.0, 0.0]),   # répartition de la perte de crédit fournisseur
        # crédit formel de substitution aux ménages modestes (microfinance, crédit bancaire à la consommation,
        # paiement fractionné bancaire) : inactif dans le modèle principal, utilisé par modele_2031.py
        beta_cs=1.0,         # vitesse de montée en charge (par an)
        s_cs=0.07,           # marge moyenne au-dessus du taux des crédits (mélange microfinance / banques)
        wo_cs0=0.03,         # taux de pertes de base (encours à risque de la microfinance)

        # ---------- Idées de Steve Keen (novembre 2026)
        # (1) crédit bancaire à la consommation des ménages salariés : l'encours cible suit le revenu, recule
        #     quand le chômage monte et quand les banques manquent de fonds propres ; sa variation s'ajoute à la
        #     dépense (le crédit nouveau fait partie de la demande : monnaie créée par les banques)
        beta_cc=1.0, s_cc=0.03, wo_cc0=0.01, cc_u=3.0,
        # (3) énergie importée (gaz, carburants) payée en devises : sous un seuil de couverture des réserves, les
        #     importations d'énergie sont rationnées et la production des branches qui en dépendent baisse d'autant ;
        #     le rationnement est maximal (s_en_min, soit 20 % d'énergie importée en moins) au plancher cov_min
        cov_en=2.5, s_en_min=0.8, theta_carb=np.array([0.7, 0.6, 0.0, 0.7, 0.5, 0.5, 0.5]),
        # (4) prix de l'immobilier tirés par l'accélération du crédit immobilier (Keen), qui en retour stimulent
        #     l'investissement logement des ménages
        kH=4.0, beta_acc=2.0, zeta_H=1.0,
        # (5) Phillips à trois facteurs : la variation du taux d'emploi accélère les salaires (estimation.py)
        phi_dlam=0.1,
        # (Moore) crédit de gestion : la part court terme des crédits aux entreprises (escompte, facilités de
        # caisse, préfinancement) suit le chiffre d'affaires nominal ; les crédits font les dépôts des fournisseurs
        # et des salariés. Recalage de décembre 2026 sur la croissance observée du crédit (+2,8 % en 2024,
        # +3,1 % en 2025 ; court terme professionnel +5,8 % en 2025) et sur la part du crédit privé dans la
        # création monétaire (47 % en 2019-2024)
        cg_part=0.5, beta_cg=1.0,
        # marché parallèle, canal des entreprises : quand la couverture des réserves passe sous cov_rat, la BCT
        # rationne les devises des importateurs ; une part (jusqu'à k_rat au plancher) de leurs intrants importés
        # doit être payée en devises achetées au marché parallèle, au prix e·(1 + prime)
        cov_rat=3.0, k_rat=0.30,
        kap_int=0.5,   # part des intrants importés non substituables à court terme : faute de devises, la production manque
        rho_int=0.5,   # vitesse de reprise de la production après les ruptures (par an) : faillites, chaînes à reconstituer

        # pénuries de produits encadrés (céréales, sucre, huile, café ; achats de l'État par l'OCT et l'ODC) : à
        # court de devises, l'État importe moins ; la part s des achats non trouvée (bloc distributif) n'est pas
        # dépensée (épargne forcée). part_imp_enc : part des produits encadrés dans la dépense alimentaire des
        # ménages (INS 2015, comme le bloc distributif) ; pen_cal : pénurie moyenne de 2024, déjà contenue dans
        # les données de calage ; c_imp_enc : importations évitées par dinar de dépense non faite (coût à
        # l'importation 1,85 fois le prix subventionné, 80 % importé : estimation) ; rat_hist : pénuries
        # cumulées 2022-2024 en années de consommation encadrée (0,17 + 0,35 + 0,35)
        part_imp_enc=4.4 / 28.9, pen_cal=0.35, c_imp_enc=1.5, rat_hist=0.87,
        # --- filières agricoles et agroalimentaires encadrées (prix homologués, contingents) : déc. 2026 -------------
        # Un prix administré à la production sous le coût de revient fait reculer la capacité de production
        # (cheptel bovin −26 % en 2025 ; lait payé 1,340 DT/l pour un coût d'environ 1,7 DT) et pousser une part de la
        # production hors circuit (marché parallèle, Algérie, Libye) ; les offices (céréales, commerce) complètent
        # par des importations limitées par les devises ; le manque est la pénurie, qui renchérit l'alimentation libre.
        fe_m0=-0.15,         # marge 2024 des filières encadrées (lait −21 %, céréales moins) : hypothèse
        fe_lw=0.35, fe_lf=0.35, fe_ld=0.30,   # coût de revient : travail, aliments et intrants importés, intrants nationaux
        fe_kdn=1.0,          # érosion de la capacité par point de marge sous celle de 2024 (par an) : calée
        fe_kup=0.25,         # reconstitution, deux fois plus lente (cheptel, investissements)
        fe_d_tend=0.01,      # recul tendanciel (vaches laitières : 458 000 en 2013, 339 000 en 2025 ; céréales stables)
        fe_tol=0.05,         # écart de marge toléré avant que la capacité ne recule ou ne se reconstitue
        fe_theta=0.33,       # part des filières encadrées dans la capacité agricole
        fe_d0=0.20,          # part de la production encadrée vendue hors circuit en 2024 : hypothèse
        fe_phid=0.2,         # détournement : sensibilité à l'écart prix libre / prix administré (ajustement en un an)
        fe_kpol=2.0,         # revalorisation des prix à la production : part de l'écart de marge rattrapée par an,
                             # à partir de 2027 (comportement de 2020-2023 : trois hausses en trente mois)
        fe_sig0=0.35,        # part de la demande encadrée servie par l'offre nationale officielle en 2024
        fe_af=0.10,          # capacité d'importation des offices : sensibilité à la couverture (par mois d'importations)
        fe_eta=4.0,          # prime sur l'alimentation libre par point de pénurie au-delà de 2024 : calée
        # --- contrebande de carburant (Algérie, Libye) -------------------------------------------------------------
        # « grossièrement 25 % des carburants consommés en Tunisie proviennent d'importations informelles à partir de
        # l'Algérie » (étude citée par African Manager) ; 40 % selon un responsable libyen (2018). Les variations
        # par rapport à 2024 passent par le marché parallèle des devises ; elles réduisent les ventes officielles,
        # les importations d'énergie et la subvention.
        cf0=0.25,            # part de contrebande dans les carburants en 2024
        cf_phi=0.5,          # part des carburants dans la dépense d'énergie des ménages : hypothèse
        cf_eps=1.0,          # élasticité à l'écart de prix (prix à la pompe / prix du carburant passé en fraude)
        cf_kfx=0.3,          # part du prix de vente payée en devises aux fournisseurs (le reste : marge des passeurs)
        # --- transmission du change aux prix à la consommation des produits importés (déc. 2026) -----------------
        # Les importateurs et distributeurs n'ajustent leurs prix de vente que progressivement et en partie (prix
        # fixés en fonction du marché intérieur) ; l'écart avec le coût d'importation est leur marge, comptée dans la
        # valeur ajoutée. erpt_lr = 1 et erpt_v très grand redonnent la transmission complète et immédiate.
        erpt_lr=0.87,        # transmission de long terme (part du coût d'importation dans le prix cible) :
                             # recalée sur 2015-2019 (test sur le passé, PIB nominal compris)
        erpt_v=100.0,        # vitesse d'ajustement du prix de vente (par an)
        # --- loyers (déc. 2026) -------------------------------------------------------------------------------
        # Loyers de marché : suivent les prix de l'immobilier (rendement locatif stable) et la demande de location,
        # qui monte quand le crédit immobilier recule par rapport au PIB (ménages qui ne peuvent plus acheter).
        # Loyers relevés par l'INS : baux existants, ajustés lentement. En 2025 : logements +7 %, loyers +7,5 %
        # (Moboueb) ou +5,25 % ; encours des crédits logement en baisse, une première depuis 2011 (BCT).
        loy_w=0.075,         # poids des loyers dans l'IPC (groupe « Logement » 19 %) : hypothèse 6 à 9 %
        loy_kc=0.3,          # demande de location : hausse du loyer cible par point de recul du crédit logement / PIB
        # pression urbaine (migrations internes) : effet sur la productivité de I, C, S et sur les loyers de marché
        # (hypothèses : 10 % de population en plus dans les régions encombrées → productivité −3 %, loyers +10 %)
        cong_ka=0.3, cong_kl=1.0,
        # fonds régionaux : branches dont la part publique est transférée (pôles productifs : GCT, STIR, El Fouladh ;
        # ETAP ; CPG) ; les entreprises de réseau (ports, transport, télécoms, STEG) restent à l'État
        fonds_br=np.array([0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 1.0]),
        # reconstruction libyenne, trajectoires pour une intensité 1 (2027 à 2036, Md TND de 2024) : exportations de
        # biens et services (Zarzis, circuit formel), chantiers et ingénierie tunisiens en Libye (exportations de
        # services), transferts des travailleurs tunisiens revenus en Libye, investissements libyens (IDE)
        lib_x=[0.1, 0.2, 0.35, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7],
        lib_btp=[0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
        lib_rem=[0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5],
        lib_fdi=[0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.1, 0.1, 0.1, 0.1],
        cong_cap=0.03,       # capacité ajoutée par le réseau de transport à plein (équivaut à 3 % de population en plus)
        loy_b=1.0,           # vitesse d'ajustement des loyers de marché (par an)
        loy_bins=0.33,       # vitesse d'ajustement des loyers des baux en cours (renégociation tous les 3 ans environ)
        mort_g0=-0.015,      # croissance initiale de l'encours de crédit à l'habitat : −1,5 % en 2025 (BCT, 13,523 → 13,325 Md)
        # (7) État contracyclique non linéaire (Keen, Costa Lima et al. 2014) : transferts qui croissent
        #     exponentiellement avec le chômage au-delà de sa valeur de référence (actif si le scénario l'active)
        gc0=0.01, gc1=20.0, gc_max=4.0,

        # ---------- Bourse des valeurs mobilières de Tunis (BVMT), décembre 2026
        # Valeur fondamentale : bénéfices des sociétés cotées × PER, et le PER baisse quand le rendement exigé
        # (taux des bons du Trésor + prime de risque actions) monte : semi-élasticité per_ak (Gordon : 1/(k − g)).
        # La prime de risque monte avec le chômage et la prime du marché parallèle (risque de change), baisse
        # avec l'excès de liquidité (croissance de M2 au-delà du PIB nominal, idée de Keen : la monnaie créée
        # gonfle les prix des actifs plutôt que ceux des biens). L'indice observé jusqu'à fin 2026 est imposé ;
        # l'écart qu'il présente avec la valeur fondamentale (« euphorie ») se résorbe ensuite avec une demi-vie
        # eq_demi_vie. Les cours s'ajustent vers la valeur fondamentale à la vitesse eq_lambda.
        per_ak=20.0, eq_lambda=2.0, eq_beta_E=2.0, eq_au=0.2, eq_apar=0.05, eq_aliq=0.2, eq_beta_liq=1.0,
        eq_demi_vie=3.0,
        eq_part_H=0.75, eq_part_RoW=0.19,   # détenteurs : Tunisiens privés (dont OPCVM, assurances), étrangers ;
        #                                      le reste (6 %) : participations de l'État dans les banques publiques
        alpha_eq=0.02,       # effet richesse : 2 millimes de consommation par dinar de portefeuille et par an
        eq_iss_eps=2.0,      # les levées de capitaux suivent la valorisation (fenêtre d'introduction en Bourse)
        tunindex0=8751.0, cap_bvmt0=24.455,   # fin 2023 (fin 2024 : 9 954 points, 26,46 Md TND)
        # PER d'équilibre aux taux et aux risques de 2024 (hypothèse) : entre le plus bas de la série de 2007-2024
        # (8,9 en mai 2024) et le plus haut (22,1 en août 2012) ; le PER observé fin 2023 (8,9) traduisait une décote
        PER_long=12.0,

        # ---------- Crises : indicateurs de vulnérabilité et règles de prévention (décembre 2026)
        # Profils de Minsky des entreprises privées : dans chaque branche, le rapport flux de trésorerie / dette
        # des entreprises suit une loi log-normale autour de la moyenne de la branche (écart type minsky_sigma,
        # calé pour que la part « Ponzi » de la dette privée = taux de créances classées des entreprises
        # privées fin 2024, 19,9 %) ; le capital est remboursé sur minsky_mat années.
        minsky_mat=5.0, cr_tau=10.0,
        # règles (désactivées par défaut, actives à partir de 2027) :
        ccyb_max=0.025, ccyb_lo=0.02, ccyb_hi=0.10, ccyb_rel=0.25,   # coussin contracyclique (Bâle III)
        ltv_seuil=0.03, ltv_plage=0.07, ltv_coupe=0.5,               # crédit immobilier et à la consommation
        cov_T_regle=1.0,                                             # +1 mois de réserves visé
        frein_lo=0.90, frein_hi=1.00, frein_fc=1.0,                  # frein à l'endettement public
        jub_frac=0.10, jub_seuil=0.30,                               # allègement de dette (Keen)
        an_regles=2027.0,


        # ---------- Banque centrale et taux
        # taux directeur : décidé par la BCT, exogène (pas de règle de Taylor) ; (date d'effet, taux)
        taux_directeur_bct=[[2024.0, 0.08], [2025.25, 0.075], [2026.0, 0.07]],   # 26/03/2025 : 7,5 % ; 31/12/2025 : 7 %
        sL0=0.020, sL1=0.010, mD=0.010, sB0=0.010, sB1=0.03, dB0=0.75,
        i_bcb=0.0,          # facilités de la BCT au Trésor : sans intérêt (lois de février 2024, 2025, 2026)
        # dette des entreprises publiques et crise de financement (décembre 2026) :
        s_ep=0.05,          # prime sur la dette intérieure par point de dette des entreprises publiques au-delà de 2024
        qf_ar=0.5,          # part du coût non payé par l'État que la STEG reporte en impayés à son fournisseur de gaz
                            # (le reste : crédit bancaire aux entreprises publiques, +2,2 Md en 2025). Un plafond bancaire
                            # sur la STEG a été essayé et écarté : il dégradait le rétro-test (les banques ont continué de
                            # prêter à la STEG en 2015-2024)
        ar_lo=0.01, ar_hi=0.03, ar_cut=0.5,   # impayés au fournisseur de gaz (% du PIB) : livraisons réduites de 0 à
                                              # 50 % du gaz importé pour l'électricité entre 1 et 3 % du PIB
        ar_bail=0.02,       # reprise par l'État des dettes de la STEG (banques et fournisseur) au-delà de 2 % du PIB
        mat_L=0.5, mat_B=6.0, mat_FX=7.0, mat_D=1.0,   # crédits à taux variable indexés sur le marché monétaire
        rk0=0.035, rk1=0.40, rk2=0.06, xd0=0.65, av0=0.12, av1=25.0,
        # mémoire du risque : après une crise, la prime pays ne retombe que lentement (demi-vie rk_hl ans) ; la
        # réputation se reconstruit lentement (Égypte, Sri Lanka, Liban)
        # seule une crise de marché (prime au-delà de rk_crise, où l'accès aux marchés se ferme) laisse une trace
        rk_hl=3.0, rk_crise=0.12,
        # défaut souverain sur la dette extérieure (tous les scénarios) : déclenché quand l'accès aux marchés tombe
        # sous def_av et la couverture des réserves sous def_cov mois d'importations (seuil critique ; 3 mois : seuil d'adéquation usuel du FMI) pendant def_q trimestres de suite ; la dette
        # extérieure commerciale et bilatérale (hors multilatéraux et FMI, créanciers privilégiés) est suspendue
        # def_susp ans (intérêts capitalisés), puis restructurée avec une décote def_h (moyenne historique 37 % :
        # Cruces et Trebesch, 2013) et amortie sur def_mat ans ; exclusion des marchés def_excl ans, retour
        # progressif sur def_reent ans ; perte d'exportations def_x qui s'efface en def_xd ans (crédit commercial,
        # assurance-crédit : Rose, 2005 ; Borensztein et Panizza, 2009). La dette intérieure n'est pas touchée.
        def_av=0.2, def_cov=2.0, def_q=2, def_h=0.37, def_susp=2.0, def_mat=10.0, def_excl=3.0, def_reent=2.0,
        def_x=0.06, def_xd=3.0,
        # stabilisation après un défaut : un an après (stab_lag), programme avec le FMI et les bailleurs pendant
        # stab_dur ans : financement concessionnel stab_conc du PIB par an (Sri Lanka 2023, Ghana, Zambie : 3 à 5 %
        # du PIB sur 3-4 ans, FMI et multilatéraux), hausse du taux directeur stab_i, arrêt du financement
        # direct du Trésor par la BCT
        stab_lag=1.0, stab_dur=3.0, stab_conc=0.015, stab_i=0.03,

        # ---------- Taux de change
        ke1=0.6, ke2=0.85, ke3=0.10, g_ss=0.03, cov_hi=4.5,   # cov_hi : 6 -> 4,5 mois (décembre 2026)
        # règle de taux (après la dernière décision connue de la BCT) et appréciation du dinar quand les réserves
        # dépassent cov_hi mois d'importations (coefficient ke_app)
        taylor_on=1.0, taylor_debut=2026.25, r_star=0.02, phi_pi=0.5, pi_cible=0.05, beta_i=0.5, i_plancher=0.03,
        ke_app=0.15,
        cov_min=1.5, i_imf=0.05,   # plancher de réserves (mois) déclenchant un financement exceptionnel
        pr0=0.04, pr1=0.3, pr2=0.3, beta_pr=2.0,

        # ---------- État
        ig=HY["fbcf"]["administrations"] / dv("pib"),
        # part du déficit commercial financée par emprunt extérieur de l'État (2024 : 13 % des ressources
        # d'emprunt seulement, dette extérieure en baisse de 7 %)
        sb0=0.035,           # transferts aux ménages modestes, y c. subventions alimentaires (CGC)
        sb1=0.15, other_rev=0.03, fc=0.30, debt_T=0.90,
        # autres recettes de l'État (exécution 2025 : droits de consommation 4 237,5 MD dont environ 2 040 perçus à
        # l'importation et comptés dans les droits du modèle ; autres impôts indirects 7 084,6 MD ; autres impôts
        # directs 1 384 MD = 46,5 % × 44 749,8 − IR 12 913,3 − IS 6 511), en part de leur base de 2025
        rev_dc=0.018, rev_aii=0.0406, rev_aid=0.0079,
        phiR=0.5, cov_T=4.0, phiG=0.25, aG=0.10, theta_cb=0.0, omegaB=0.15,   # theta_cb : achats BCT au-delà des facilités votées
        g_pur=np.array([0.02, 0.30, 0.10, 0.00, 0.58, 0.0, 0.0]),  # composition des achats publics
        mu_g=np.array([0.05, 0.40, 0.00, 0.00, 0.03, 0.0, 0.0]),
        i_conc=0.017,        # taux des prêts concessionnels
        roll_ext=0.55,       # part des remboursements contractuels refinancée par de nouveaux prêts extérieurs
                             # (2024 : 6,5 Md de décaissements pour 11,8 Md de principal remboursé, BCT)
        k_risk_new=0.5,      # taux des nouveaux emprunts = taux mondial + 0,5 × prime de risque pays

        # ---------- Transferts des émigrés
        Migr0=dv("diaspora"), m_base=0.004, m_u=0.03, u_m=0.12, m_ret=0.01,
        zeta_ur=0.8, zeta_r=0.5, s_inf0=0.20, s_inf1=1.0,
        share_H1=0.30, nu_d=0.15, wd=0.10,

        # ---------- Eau (millions de m3 par an)
        Wconv0=0.9 * dv("eau_mobilisable"), Dcap0=dv("dessalement"), Rcap0=60.0,
        wh0=0.13 * dv("eau_mobilisable") * 0.9 / dv("population"),   # m3 par habitant (13 % des usages)
        OD_max=350.0, Aq0=20000.0, rech=150.0,
        w_na=np.array([0.0, 6.0, 4.0, 3.0, 5.0, 2.0, 6.0]),    # m3 par unité de production non agricole
        irr_share0=0.45, eta_rain=1.2, tau_dam=2.0, beta_NA=0.5, sal0=0.002, sal1=0.008, lrain_loss=0.002,
        e_ds=3.5e-3,         # TWh par Mm3 dessalé
        c_des=0.0186,        # Md TND par Mm3/an de capacité (≈ 0,68 Md pour 100 000 m3/j)
        c_irr=0.6, d_des=0.03,

        # ---------- Électricité
        TWh0=dv("demande_electricite"), Kg0=dv("capacite_gaz"), Kr0=dv("capacite_renouvelable"),
        lfg=0.55, lfr=0.17, rm=0.15, beta_E=0.5,
        c_g=2.8, c_r=2.2,    # coût d'investissement, Md TND par GW (≈0,9 et 0,7 Md USD)
        dg=0.035, dr=0.04, s_imp0=0.60, g_sdg=0.03, gas_cost_share=0.65, lcE=0.20,
        # part des produits raffinés (gasoil, essence) dans la valeur de l'énergie importée (ONEM 2024 : 3,9 Mt de
        # produits contre 2,7 Mtep de gaz algérien) ; leur volume suit la demande d'énergie et non la production
        # d'électricité au gaz, et leur prix suit le gasoil (carb_idx) et non le gaz (gas_idx) ; section 93
        w_carb=0.65,
        # surestaries (section 94) : quand l'Office des céréales ne peut payer (enveloppe des produits de base
        # insuffisante, ic < 1), les navires attendent au large (≈ 30 000 dinars par jour et par navire en 2023) ;
        # quand la subvention de l'énergie dépasse son plafond (impayés de la STIR, sub_gap), les pétroliers aussi
        # valeurs mesurées : sur_A_k = 0,035, sur_E_max = 0,02 ; désactivées par défaut (0) parce qu'elles dégradent
        # l'erreur hors échantillon 2020-2024 du rétrotest (144,4 → 145,4) ; les fixer à ces valeurs les active
        sur_A_k=0.0, sur_E_max=0.0, sur_gap=0.30,
        # migrants d'Afrique subsaharienne en situation irrégulière (section 95), en millions : pas de recensement ;
        # OIM 20 000 à 25 000 (avril 2026), ONG 25 000 à 30 000 (novembre 2026), ≈ 50 000 dans la région de Sfax
        # (début 2025) ; années antérieures à 2022 : hypothèse. La moitié travaille (agriculture, bâtiment), la moitié
        # de ces emplois est prise sur l'emploi informel tunisien, salaire = 40 % du salaire moyen formel, 30 % des
        # gains envoyés au pays par des devises achetées au marché parallèle
        mig_an=[2014, 2019, 2021, 2022, 2023, 2025, 2026], mig_v=[0.010, 0.015, 0.020, 0.030, 0.050, 0.035, 0.027],
        mig_emp=0.5, mig_disp=0.5, mig_wr=0.4, mig_rem=0.3,
        # désactivé par défaut (mig_k = 0) : il dégrade légèrement le rétrotest (41,925 → 41,931 ; hors échantillon
        # 144,4 → 144,5) ; mig_k = 1 l'active
        mig_k=0.0,
        # taux d'activité endogène (section 97) : les chômeurs découragés sortent de la population active mesurée par
        # l'INS. Part découragée part_d (de la population active à taux d'activité constant) : elle tend vers
        # part_k × (chômage lissé sur part_tau an − part_u0) à la vitesse part_beta par an. Calé sur le taux d'activité
        # de l'INS 2015-2024 (rétrotest) : part_k = 1,6, part_beta = 0,25, part_u0 = 16 %. part_d0 : part de départ
        # (2024 : 1 − 46,0 / 47,16 = 0,0246, écart au taux d'activité moyen de 2015-2019). part_fb : poids de la
        # population active mesurée dans la pression salariale (0 = les découragés pèsent comme les chômeurs)
        part_k=1.6, part_beta=0.25, part_u0=0.16, part_tau=1.0, part_d0=0.0246, part_fb=0.0,
        sub_E0=4.019,        # subvention STEG 2024 (Md TND), cible de calage
        theta_E=np.array([0.3, 1.0, 0.0, 0.6, 0.6, 0.3, 0.8]),   # dépendance des branches à l'électricité
        cap_sub=0.030,       # plafond budgétaire de la subvention énergétique (part du PIB)
        k_tarif=0.5,         # hausse de tarif déclenchée par l'écart non subventionné
        CAR_min=0.06, CAR_recap=0.10,   # recapitalisation publique des banques
        mu0_E=0.15,
    )
    return P


def _phi(z):
    """Fonction de répartition de la loi normale (Abramowitz et Stegun 7.1.26, même calcul qu'en JavaScript)."""
    x = abs(z) / np.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-x * x)
    return 0.5 * (1.0 + (y if z >= 0 else -y))


def minsky_parts(MK, sigma, mat):
    """Parts de la dette des entreprises privées dans les profils de Minsky (couvert, spéculatif, Ponzi).
    Dans chaque branche, le rapport trésorerie / dette des entreprises est log-normal autour de la moyenne
    de la branche : Ponzi si la trésorerie ne couvre pas les intérêts, spéculatif si elle couvre les
    intérêts mais pas le capital (remboursé sur `mat` années), couvert sinon."""
    tot = 0.0; h = sp = po = 0.0
    for cf, it, d in zip(MK["CF"], MK["INT"], MK["D"]):
        if d <= 1e-9:
            continue
        tot += d
        if cf <= 0:
            po += d
            continue
        mu = np.log(cf / d) - 0.5 * sigma * sigma
        i = max(it / d, 1e-9)
        p_pon = _phi((np.log(i) - mu) / sigma)
        p_cov = 1 - _phi((np.log(i + 1.0 / mat) - mu) / sigma)
        po += d * p_pon; h += d * p_cov; sp += d * (1 - p_pon - p_cov)
    tot = max(tot, 1e-9)
    return h / tot, sp / tot, po / tot


# Chocs aléatoires (simulations de Monte-Carlo), identiques en JavaScript (même générateur, même ordre de tirage)
CHOCS = dict(
    rain_sd=0.08,                      # récolte : facteur annuel log-normal (pluviométrie, calé sur la volatilité de la croissance)
    tour_rho=0.8, tour_sd=0.06,        # tourisme : écart persistant (log), par trimestre
    tour_p=0.01, tour_saut=-0.35, tour_dec=0.85,   # effondrement rare (attentats 2015, pandémie 2020)
    en_rho=0.85, en_sd=0.08,           # prix de l'énergie (log), par trimestre (≈ 30 % par an)
    rw_rho=0.9, rw_sd=0.002,           # taux d'intérêt mondiaux
    ss_p=0.0075, ss_saut=0.06, ss_dec=0.8,         # arrêt brutal des capitaux : +6 points de prime pays
    gw_rho=0.7, gw_sd=0.004,           # croissance mondiale
)


def _mulberry32(graine):
    a = graine & 0xFFFFFFFF

    def suivant():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (a | 1)) & 0xFFFFFFFF
        t = ((t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0
    return suivant


def tirer_chocs(graine, an_debut, an_fin, dt=0.25):
    """Trajectoire trimestrielle des chocs aléatoires, de an_debut à an_fin."""
    u = _mulberry32(graine)

    def z():
        u1 = max(u(), 1e-12); u2 = u()
        return float(np.sqrt(-2 * np.log(u1)) * np.cos(2 * np.pi * u2))
    c = CHOCS
    n = int(round((an_fin - an_debut) / dt))
    lt = jt = le = rt = ss = gw = 0.0
    rf = 1.0
    out = []
    for k in range(n):
        z_rain, z_tour, u_tour, z_en, z_rw, u_ss, z_gw = z(), z(), u(), z(), z(), u(), z()
        if k % 4 == 0:
            rf = float(np.exp(c["rain_sd"] * z_rain - 0.5 * c["rain_sd"] ** 2))
        lt = c["tour_rho"] * lt + c["tour_sd"] * z_tour
        jt = max(-0.6, jt * c["tour_dec"] + (c["tour_saut"] if u_tour < c["tour_p"] else 0.0))
        le_n = c["en_rho"] * le + c["en_sd"] * z_en
        oil_add = (le_n - le) / dt
        le = le_n
        rt = c["rw_rho"] * rt + c["rw_sd"] * z_rw
        ss = ss * c["ss_dec"] + (c["ss_saut"] if u_ss < c["ss_p"] else 0.0)
        gw = c["gw_rho"] * gw + c["gw_sd"] * z_gw
        out.append(dict(rain=rf, tour=float(np.exp(lt + jt)), gas=float(np.exp(le)), oil=oil_add, rw=rt, ss=ss, gw=gw))
    return out


def exo_aleatoire(base, graine, an_debut=2027.0, an_fin=2037.0):
    """Ajoute des chocs aléatoires (à partir de an_debut) à un scénario."""
    ch = tirer_chocs(graine, an_debut, an_fin)
    trim = getattr(base, "trimestriel", False)

    def f(an):
        d = dict(base(an if trim else int(np.floor(an + 1e-9))))
        k = int(np.floor((an - an_debut) / 0.25 + 1e-6))
        if an < an_debut - 1e-9 or k >= len(ch):
            return d
        c = ch[k]
        d["rain"] = d["rain"] * c["rain"]; d["tour"] = d["tour"] * c["tour"]
        d["gas_idx"] = d["gas_idx"] * c["gas"]; d["carb_idx"] = d.get("carb_idx", 1.0) * c["gas"]; d["oil_g"] = d.get("oil_g", 0.0) + c["oil"]
        d["r_w"] = d["r_w"] + c["rw"]; d["risk_add"] = d.get("risk_add", 0.0) + c["ss"]; d["g_w"] = d["g_w"] + c["gw"]
        return d
    f.trimestriel = True
    return f


# =====================================================================================
# 2. SCÉNARIOS (variables exogènes)
# =====================================================================================
# Affaires révélées en avril 2025 (voir donnees_tunisie.py, « exposition_groupe_oleicole » et « pertes_tsi ») :
#  - groupe exportateur d'huile d'olive : 450,7 MD d'engagements chez BH Bank, 70 MD chez Banque Zitouna,
#    chèques impayés aux fournisseurs ;
#  - intermédiaire en Bourse TSI : 250 à 400 MD de pertes présumées pour les épargnants.
# Pertes en Md TND. wo_I / wo_A : pertes sur crédits (agro-industrie / agriculture) passées en 2025.
SCANDALES = {
    "aucun": dict(wo_I=0.0, wo_A=0.0, perte_H1=0.0, perte_H2=0.0, coussin=0.0, duree=0),
    # hypothèse centrale : perte en cas de défaut de 60 % chez BH Bank et de 80 % chez Zitouna ; 0,1 Md de
    # défauts en chaîne chez les fournisseurs ; 0,3 Md de pertes TSI ; 0,16 Md de chèques impayés aux
    # agriculteurs ; les banques exigent 1 point de fonds propres de plus avant de prêter en 2025-2026
    "central": dict(wo_I=0.6 * 0.4507 + 0.8 * 0.070, wo_A=0.10, perte_H1=0.30, perte_H2=0.16,
                    coussin=0.01, duree=2),
    # hypothèse sévère : pertes totales, 0,3 Md de défauts en chaîne et 0,2 Md d'autres engagements cachés
    # dans le système bancaire ; 0,4 Md de pertes TSI ; coussin exigé +2,5 points en 2025-2027
    "severe": dict(wo_I=0.4507 + 0.070 + 0.20, wo_A=0.30, perte_H1=0.40, perte_H2=0.16,
                   coussin=0.025, duree=3),
}


def choc_scandales(d, an, cas):
    c = SCANDALES[cas]
    d["wo_extra"] = np.array([c["wo_A"], c["wo_I"], 0.0, 0.0, 0.0, 0.0, 0.0]) if int(np.floor(an)) == 2025 else np.zeros(NB)
    d["perte_patrimoine"] = np.array([c["perte_H1"], c["perte_H2"]]) if an >= 2025 else np.zeros(2)
    # resserrement du crédit : les banques, plus prudentes, rationnent davantage (coussin de fonds propres)
    d["CAR_T_add"] = c["coussin"] if 2025 <= an < 2025 + c["duree"] else 0.0
    return d


# Calage des années 2025 et 2026, devenues historiques (décembre 2026). Le point de départ reste fin 2024 ; ces
# hypothèses observées remplacent celles de la référence, et tous les chocs et réformes des scénarios commencent en 2027.
# - inflation de la zone euro : 2,1 % en 2025, ≈ 2,6 % en 2026 (Eurostat, Banque de France) ; demande mondiale :
#   0,7 × zone euro (1,5 % en 2025, ≈ 1,0 % en 2026 ; OFCE, Commission) + 0,3 × monde (3,2 % ; ≈ 2,9 %) ;
#   taux mondial : bons du Trésor américain à 10 ans ≈ 4,3 %
# - énergie importée : 35 % gaz (Brent moyen de l'année et de la précédente) + 65 % gasoil de l'année (EIA : Brent
#   69,14 $ en 2025, ≈ 96,2 $ en 2026 avec la crise d'Ormuz ; gasoil 2,222 et ≈ 3,741 $/gallon contre 2,365 en 2024),
#   2024 = 1, hors inflation mondiale ; produits pétroliers exportés : variation du Brent ; en 2027, retour au niveau
#   réel de 2024 (hypothèse de la référence, qui suppose l'énergie au niveau réel de 2024)
# - prix alimentaires mondiaux : indice FAO 122,0 (2024), 127,2 (2025), ≈ 130 (2026)
# - tourisme : recettes en devises hors effet de la demande européenne (BCT : +6,3 % en dinars en 2025, +2,5 % en 2026)
# - récoltes : pluviométrie calée sur la croissance agricole de l'INS (+7 à +12 % par trimestre en 2025, +6,8 % au
#   T1 2026 ; céréales ≈ 1,45 Mt en 2025 contre 0,5 en 2024) ; à partir de 2027, retour au climat de 2024 (choix du
#   30 décembre 2026), d'où un recul de l'agriculture en 2027
# - tarifs de l'énergie inchangés en 2025-2026 ; change observé (panier 65 % euro, 35 % dollar, 1 = fin 2023) ;
#   désendettement extérieur de l'État (dette extérieure 62,5 Md fin 2024, ≈ 57 fin 2025, ≈ 31 % de la dette publique
#   fin 2026 ; réserves 25,2 Md début janvier 2026, ≈ 23 Md mi-décembre 2026) : emprunts extérieurs bruts réduits
CALAGE_2526 = {
    2025: dict(pi_w=0.021, g_w=0.0201, r_w=0.043, gas_idx=0.9254, carb_idx=0.9355, oil_g=-0.1734, food_prem=0.0207, tour=1.014,
               rain=1.15, g_adm=0.0, e_obs=0.989, fx_mult=0.6),
    2026: dict(pi_w=0.026, g_w=0.0157, r_w=0.043, gas_idx=1.0026, carb_idx=1.5447, oil_g=0.3043, food_prem=-0.0042, tour=1.012,
               rain=1.18, g_adm=0.0, e_obs=0.994, fx_mult=0.45),
    2027: dict(oil_g=-0.1309),
}
# ratio cible billets et pièces / PIB annualisé (calé sur les données de la BCT, voir donnees_tunisie.py)
# (avant décembre 2026 : 2025 0,159 et ensuite 0,167, calés sur les observations ; désormais, la hausse due à la
# réforme du chèque est calculée par le modèle, voir k_cheq)
K_CASH = {2024: 0.1414, "apres": 0.1414}
# choc d'offre alimentaire intérieure (viandes, volailles, fruits : cheptel réduit par la sécheresse, marges des
# intermédiaires) : prime sur le prix cible des produits agricoles, en niveau, par rapport à 2024. Calée sur le
# groupe « Alimentation » de l'IPC tel que le bloc distributif le mesure (INS : +6,2 % de décembre 2024 à décembre
# 2025, +9,0 % sur un an en novembre 2026) ; maintenue ensuite (hypothèse : pas de retour des prix en arrière)
ALIM_DOM = {2025: 0.0, 2026: 0.0, "apres": 0.0}   # remplacé par les filières encadrées (déc. 2026)


def exo_reference(an):
    """Hypothèses du scénario de référence (y compris les événements de 2025 : réforme du chèque,
    affaires du groupe oléicole et de TSI en hypothèse centrale)."""
    return choc_scandales(_exo_base(an), an, "central")


def taux_bct(P, an):
    """Taux directeur décidé par la BCT à la date an (le dernier taux décidé reste en vigueur)."""
    v = P["taux_directeur_bct"][0][1]
    for debut, taux in P["taux_directeur_bct"]:
        if an >= debut - 1e-9:
            v = taux
    return v


def _exo_base(an):
    d = dict(
        i_cb_add=0.0,   # écart du taux directeur aux décisions de la BCT (hypothèse de scénario)
        pi_w=0.025, g_w=0.028, r_w=0.040,
        food_prem=0.0, gas_idx=1.0, carb_idx=1.0,
        xprem=np.zeros(NB),   # hausse annuelle des prix mondiaux à l'exportation au-delà de l'inflation mondiale
        rain=(1 - 0.004) ** (an - 2024),
        tour=1.0,
        tour_prog=0.0,       # programme touristique : recettes touristiques × (1 + tour_prog)
        reg_loc=0.0, reg_deconc=0.0, pereq=0.0,   # module régional : localisation, déconcentration, péréquation
        fonds_reg=0.0,       # part du capital public des entreprises publiques transférée aux fonds régionaux
        pole_no_I=0.0, pole_no_A=0.0,
        inv_priv=0.0,        # investissement privé imposé (part du PIB ; 0 = fonction de Keen)
        transfo=0.0,         # indice de transformation structurelle (0 à 1, × intensité)
        libye_int=0.0, libye_k=-1.0,   # reconstruction libyenne : intensité (1 = programme) et année du profil   # pôle agroalimentaire du Nord-Ouest : part de la croissance fixée dans la région
        ren_GW=0.15, des_add=15.0, irr_eff=0.0, irr_inv=0.0, irr_land=0.0,
        conc=0.0, g_adm=0.04,
        tit_add=0.0, credit_relax=0.0, psi0=0.0, kslope_mult=1.0, kshift=0.0, rationing_off=False, mort_boost=0.0,
        form=1.0, sb_extra=0.0,
        risk_add=0.0,        # prime de risque pays supplémentaire (aversion mondiale au risque)
        fdi_mult=1.0,        # multiplicateur des investissements directs étrangers
        wd_add=0.0,          # retraits supplémentaires des dépôts des non-résidents (part du stock par an)
        oil_g=0.0,           # hausse annuelle des prix mondiaux des produits pétroliers au-delà de l'inflation
        alim_dom=0.0 if an < 2025 else ALIM_DOM.get(int(np.floor(an)), ALIM_DOM["apres"]),
        # prix administrés à la production (lait, céréales) : inchangés depuis février 2023 jusqu'en 2026 ; ensuite,
        # l'État les revalorise quand la marge des producteurs se dégrade (règle fe_kpol), plus g_padm (scénario)
        g_padm=0.0, fe_pol=0.0 if an < 2027 else 1.0,
        # préférence pour la monnaie fiduciaire (billets et pièces / PIB) : la loi sur le chèque, entrée en
        # vigueur en février 2025, a fait bondir la circulation fiduciaire (22,6 Md fin 2024, 26,9 Md fin 2025,
        # 30 Md en août 2026)
        k_cash=K_CASH.get(int(np.floor(an)), K_CASH["apres"]),
        # réforme du chèque (loi 41-2024, en vigueur le 2 février 2025) : fin du chèque post-daté
        reforme_cheque=1.0 if an >= 2025 else 0.0,
        # substituts formels au crédit par chèque (inactifs ici ; voir modele_2031.py) : part du besoin couvert
        # par du crédit formel aux ménages, part du crédit fournisseur perdu remplacée par du crédit bancaire
        # en 2025, réduction de marge, garantie publique des pertes, rattrapage de l'investissement différé
        cs_part=0.0, sub_F=0.0, s_cs_add=0.0, gar_cs=0.0, rattrapage_F=0.0,
        # (2) financement direct du Trésor par la BCT, Md TND par an : lois de finances 2024 (7), 2025 (7),
        #     2026 (11) et projet 2027 (9,8), maintenu ensuite à 9,8 Md ; + écart en % du PIB (scénario)
        fin_bct={2024: 7.0, 2025: 7.0, 2026: 11.0}.get(an, 9.8), fin_bct_add=0.0,
        # part de la subvention énergétique laissée à la STEG (impayés, crédit bancaire) hors budget, et frein aux
        # emprunts extérieurs de l'État (désendettement extérieur 2024-2026, financé par la BCT et le marché intérieur)
        qf=QF_REF.get(an, QF_REF[max(QF_REF)]) if an >= min(QF_REF) else 0.0,
        fx_mult=FX_MULT_REF.get(an, 1.0),
        **({"e_obs": E_OBS_REF[an]} if an in E_OBS_REF else {}),
        # (1) assouplissement du crédit à la consommation ; (7) politique budgétaire : multiplicateur des
        #     achats publics, écart d'investissement public, intensité de la consolidation, État contracyclique
        cc_relax=0.0, G_mult=1.0, ig_add=0.0, fc_mult=1.0, g_NG_add=0.0, gc_on=0.0, gc_bct=0.0,
        # affaires du groupe oléicole et de TSI (hypothèse centrale), réécrites par choc_scandales()
        wo_extra=np.zeros(NB), perte_patrimoine=np.zeros(2), CAR_T_add=0.0,
        # programmes de réforme des entreprises publiques et d'investissement (scénario « Réformes », inactifs ici) :
        # exportations industrielles et de services en plus (part de la tendance), capacité agricole en plus,
        # gain de productivité par branche, départs à la retraite anticipée (millions par an), capacité nucléaire
        # (GW), électricité des data centers (TWh par an, vendue à des entreprises exportatrices)
        xI_add=0.0, xS_add=0.0, capA_add=0.0, g_a_add=np.zeros(NB), lf_out=0.0, nuc_GW=0.0, dc_TWh=0.0,
        # branches de ressources : volume de production rapporté à 2024. Pétrole brut : 28 800 b/j en 2024, déclin
        # observé de 6 % par an (25 400 b/j au premier semestre 2026) ; phosphate : production stable (≈3,4 Mt)
        q_oil=(1 - 0.06) ** (an - 2024) if an > 2024 else 1.0, q_mine=1.0,
        # scénario « Réformes » : IDE endogènes, indice logistique (0 à 1), exportations en plus vers la Libye
        # (Md TND, prix 2024), relance de l'ETAP (multiplicateur de la production de brut, baisse de la part
        # importée du gaz)
        ide_endo=0.0, logist=0.0, libye_add=0.0, etap_q=1.0, etap_gaz=0.0,
        # fiscalité (programme d'ensemble et curseurs) : taux légaux. Taux normal de TVA, taux marginal moyen des
        # tranches hautes de l'IR, taux moyen des sociétés imposées à 35-40 %, écart du taux global de cotisations,
        # taux réduit des emplois nouveaux et part de la masse salariale qui en bénéficie (1 = pas de taux réduit)
        tva_n=0.19, ir_max=0.36, is_max=0.37, dcnss=0.0, cnss_new=1.0, part_new=0.0,
        # audit de décembre 2026 : décote du gaz importé (GNL à Bizerte), prime de prix agricole, part locale
        gas_disc=0.0, pxA_add=0.0, lam_add=0.0, app_change=0.0,
    )
    d.update(CALAGE_2526.get(int(np.floor(an + 1e-9)), {}))   # 2025-2026 : années observées
    return d


# -------------------------------------------------------------------------------------
# Scénario « Réformes » : programmes retenus pour les entreprises publiques et l'investissement
# (classeur « Entreprises publiques : programmes retenus », onglet « Scénario chiffré »).
# Écart à la référence, variante centrale, de 2027 à 2036 (la dernière valeur est maintenue ensuite).
# Les ouvertures de capital (25 %) se font par augmentation de capital : elles entrent comme IDE.
# -------------------------------------------------------------------------------------
# fonds de péréquation entre régions du programme d'ensemble, en part du PIB (curseur dans le simulateur)
PEREQ_PROGRAMME = 0.01
# part du capital de l'État dans les entreprises publiques transférée aux fonds régionaux de développement, en
# proportion de la localisation de leur valeur ajoutée (curseur dans le simulateur)
FONDS_REG_PROGRAMME = 1.0
# banques (programme, dès 2027) : (2) dividendes plafonnés à 35 % du bénéfice (règle de la BCT pour 2024) ;
# (3) recapitalisation programmée des banques publiques (STB, BNA, BH : 38 % du secteur) : l'État apporte chaque
# année la moitié de leur part de l'écart à un ratio fonds propres / crédits de 10 % ; (4) fin du financement
# direct du Trésor par la BCT (moitié en 2027, rien ensuite) : le Trésor emprunte aux banques et au marché
BANQUES_PROGRAMME = dict(div_cap=0.35, recap_cible=0.10, recap_vitesse=0.5, fin_bct_2027=0.5)

# programme touristique (part Open Sky et hôtels ; part transports et eau), calé sur l'objectif du bloc « tourisme »
_T_TOUR = 0.486          # recettes touristiques en devises × 3 de 2025 à 2036 (variante centrale)
_F_TOUR = [0.04, 0.10, 0.18, 0.28, 0.40, 0.52, 0.64, 0.76, 0.88, 1.0]
_F_INFRA = [0.0, 0.0, 0.0, 0.15, 0.30, 0.50, 0.70, 0.85, 1.0, 1.0]
TOUR_PROG = [round(0.7 * _T_TOUR * f, 4) for f in _F_TOUR]
TOUR_INFRA = [round(0.3 * _T_TOUR * f, 4) for f in _F_INFRA]

REFORMES = {
    "phosphate": dict(
        libelle="Phosphate, GCT et STIR",
        # production de la CPG : de 3,4 Mt (2024) vers 8 Mt en 2031 (niveau de 2010)
        q_mine_add=[0.1, 0.3, 0.6, 0.9, 1.2, 1.35, 1.35, 1.35, 1.35, 1.35],
        # nouvelle unité du GCT (engrais) et carburant aviation de la STIR ; à partir de 2030, marge de raffinage
        # de la STIR portée à 50-60 000 b/j avec un partenaire qui apporte le brut (≈ 0,45 Md TND par an)
        xI_add=[0, 0, 0.005, 0.013, 0.026, 0.031, 0.031, 0.031, 0.031, 0.031],
        fdi_add=[0.13, 0.26, 0.26, 0.26, 0.13, 0, 0, 0, 0, 0]),
    "energie": dict(
        libelle="Énergie et eau (STEG)",
        ren_GW_add=[0.55] * 5 + [0.25] * 5,
        des_add_add=[45] * 10,
        conc_add=[0.005] * 10,
        # port de Bizerte : terminal de gaz naturel liquéfié (gaz importé moins cher grâce à la concurrence avec
        # le gazoduc) et avitaillement des navires (services exportés)
        gas_disc=[0, 0, 0.03, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05],
        xS_add=[0, 0, 0.002, 0.004, 0.005, 0.005, 0.005, 0.005, 0.005, 0.005]),
    "nucleaire": dict(
        libelle="Nucléaire et data centers",
        nuc_GW=[0, 0, 0, 0, 0, 0, 0, 0, 0.3, 0.6],
        fdi_add=[0, 0, 0.7, 0.7, 1.1, 1.1, 1.1, 1.1, 0.75, 0.4],
        xS_add=[0, 0, 0, 0, 0.02, 0.03, 0.04, 0.05, 0.07, 0.08],
        dc_TWh=[0, 0, 0, 0, 0.6, 0.9, 1.2, 1.5, 2.0, 2.4]),
    "tourisme": dict(
        libelle="Tourisme : Open Sky et plages",
        # objectif : recettes touristiques en devises × 3 entre 2025 et 2036 (Maroc après l'Open Sky : 41 Md DH en
        # 2005, 59 Md en 2007). Leviers : Open Sky et baisse des redevances, occupation de 43,6 % vers 65 % (178 000
        # lits exploités en 2025), réouverture des hôtels fermés (holding hôtelière), montée en gamme. Les transports
        # publics et l'eau (bloc « infrastructures ») portent environ 30 % du gain, à partir de 2030.
        tour_prog=TOUR_PROG,
        tour_infra=TOUR_INFRA,
        # holding hôtelière (rénovation des hôtels fermés, part publique) et partenaires étrangers (nouveaux lits) :
        # environ 15 Md TND de 2027 à 2035, dont la moitié en investissement étranger
        ig_add=[0.001, 0.002, 0.002, 0.002, 0.002, 0.002, 0.0015, 0.001, 0.0005, 0.0005],
        fdi_add=[0.05, 0.1, 0.15, 0.2, 0.25, 0.25, 0.25, 0.25, 0.2, 0.15]),
    "cereales": dict(
        libelle="Céréales et terres",
        capA_add=[0, 0.003, 0.006, 0.01, 0.013, 0.015, 0.017, 0.02, 0.02, 0.02]),
    "infrastructures": dict(
        libelle="Infrastructures et logistique",
        ig_add=[0.004] * 8 + [0.002] * 2,
        fdi_add=[0, 0.12] + [0.24] * 8,
        # indice logistique : rail de fret, axes est-ouest, ports de Bizerte et d'Enfidha ; il attire aussi les
        # investisseurs étrangers (IDE endogènes : coût relatif, risque, logistique)
        logist=[0, 0, 0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0, 1.0],
        ide_endo=[1] * 10,
        g_aIS=[0, 0] + [0.001] * 8),
    "libye": dict(
        libelle="Zarzis et marché libyen",
        # exportations vers la Libye : 2,47 Md TND en 2025 (CEPEX) ; reconstruction libyenne et passage au
        # circuit formel par le port, la zone franche et le terminal de fret de Zarzis
        # intensité de la reconstruction libyenne (trajectoires lib_* des paramètres) ; curseur dans le simulateur
        libye_int=[1.0] * 10),
    "etap": dict(
        libelle="Relance de l'ETAP",
        # brut : déclin ramené de 6 % à 2 % par an, nouveaux gisements à terre (+3 000 b/j) dès 2031
        etap_q_add=[0.043, 0.087, 0.133, 0.181, 0.417, 0.482, 0.55, 0.621, 0.695, 0.772],
        # gaz national : part importée réduite
        etap_gaz=[0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.12, 0.12, 0.12],
        fdi_add=[0.05] + [0.1] * 9),
    "effectifs": dict(
        libelle="Effectifs et budget",
        sb_extra_add=[0.0015, -0.001] + [-0.0045] * 8,
        g_aE=[0.05, 0.05] + [0] * 8,
        g_aIS=[0.0015, 0.0015] + [0] * 8,
        lf_out=[0.0042, 0.0042] + [0] * 8),
    # --- mesures ajoutées en décembre 2026 (thèmes 2 à 7 du classeur) : programme d'ensemble
    "industrie": dict(
        libelle="Ports secs, clusters, foncière industrielle, constructeur national, El Fouladh",
        # exportations des clusters (pièces de rechange, textile intégré, défense, aéronautique, maintenance),
        # du constructeur national et de la mini-aciérie : environ 8 % de la tendance des exportations
        # industrielles en 2036
        xI_add=[0, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08],
        # partenaires étrangers (sidérurgiste à 49 %, licence de plateforme, investisseurs des clusters)
        fdi_add=[0.05, 0.1, 0.15, 0.2, 0.2, 0.2, 0.2, 0.2, 0.2, 0.2],
        # ports secs de Kairouan, Béja et Sidi Bouzid et zones viabilisées (≈ 2 Md TND sur 6 ans)
        ig_add=[0.002] * 6 + [0] * 4,
        # sous-traitance locale des clusters, foncière industrielle, constructeur national : la part locale des
        # achats des usines étrangères monte de 10 points de plus d'ici 2036
        lam_add=[0, 0, 0.01, 0.02, 0.03, 0.04, 0.06, 0.07, 0.08, 0.1]),
    "agriculture": dict(
        libelle="Eau, Chaâl, plan Sud légumes, race bovine, dattes, pêche",
        # capacité agricole : oliveraie de Chaâl, serres et plein champ du Sud, lait, aquaculture
        capA_add=[0, 0.002, 0.005, 0.008, 0.012, 0.016, 0.02, 0.024, 0.027, 0.03],
        g_aA=[0, 0] + [0.002] * 8,
        # huile en bouteille et de marque, dattes transformées : prime de prix à l'exportation (≈ 0,9 Md TND)
        pxA_add=[0, 0.01, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12, 0.12, 0.12],
        # ministère de l'Eau : renouvellement de 2 500 km de réseau par an, rejets (≈ 1 Md TND par an),
        # financé en partie par les bailleurs
        ig_add=[0.004] * 10,
        conc_add=[0.002] * 10),
    "finance": dict(
        libelle="Change, banques publiques, holding hôtelière, fonds souverain",
        # code des changes libéral, garantie de transfert, bilans bancaires assainis : prime de risque en baisse
        risk_add=[-0.003, -0.006, -0.009, -0.012, -0.015, -0.015, -0.015, -0.015, -0.015, -0.015],
        # co-investissements du fonds souverain et des investisseurs étrangers
        # (hôtels rouverts par la holding : désormais dans le bloc « tourisme »)
        fdi_add=[0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.3, 0.3, 0.3, 0.3]),
    "fonciere": dict(
        libelle="Réforme foncière : régularisation et titrage des logements, cadastre numérique",
        # part des logements titrés en plus de 11 % (2024) : régularisation des constructions sans permis et des
        # actes sous seing privé, immatriculation des lotissements publics ; 53 % du parc titré en 2036
        tit=[0.02, 0.06, 0.11, 0.16, 0.21, 0.26, 0.31, 0.35, 0.39, 0.42],
        # coût : relevés, Conservation de la propriété foncière, cadastre numérique, tribunaux immobiliers
        ig_add=[0.0005, 0.0005, 0.0005, 0.0005, 0.0005, 0.0005, 0, 0, 0, 0]),
    "pole_agro_no": dict(
        libelle="Pôle agroalimentaire céréalier du Nord-Ouest (pâtes, aliments du bétail, lait)",
        # céréales et fourrages du Nord-Ouest (blé dur, orge, triticale, maïs et fourrages irrigués), cheptel laitier
        capA_add=[0, 0.001, 0.003, 0.005, 0.008, 0.01, 0.012, 0.014, 0.015, 0.015],
        g_aA=[0, 0.0005, 0.001, 0.001, 0.001, 0.001, 0.001, 0.0005, 0.0005, 0.0005],
        # pâtes, couscous et produits laitiers exportés (Libye, Afrique de l'Ouest)
        xI_add=[0, 0, 0.001, 0.002, 0.003, 0.004, 0.004, 0.004, 0.004, 0.004],
        # silos et centres de collecte (Office des céréales), usines d'aliments du bétail, laiteries et semouleries :
        # environ 2 Md TND de 2027 à 2033, capital public détenu par le fonds régional du Nord-Ouest, partenaires privés
        ig_add=[0.0005, 0.001, 0.001, 0.001, 0.001, 0.001, 0.0005, 0, 0, 0],
        fdi_add=[0, 0.03, 0.05, 0.08, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1],
        # part de la croissance nouvelle de l'industrie et de l'agriculture fixée dans le Nord-Ouest
        pole_no_I=[0, 0.01, 0.02, 0.04, 0.05, 0.06, 0.07, 0.08, 0.08, 0.08],
        pole_no_A=[0, 0.02, 0.05, 0.08, 0.1, 0.12, 0.14, 0.15, 0.15, 0.15]),
    "transformation": dict(
        libelle="Transformation structurelle (recherche, compétences, énergie, logistique)",
        # indice 0 à 1 : rien avant 2029 (délai de la recherche, des formations et des grands équipements), puis
        # montée en S ; il n'agit qu'avec les infrastructures, l'énergie (nucléaire) et le capital humain
        transfo=[0.0, 0.0, 0.05, 0.12, 0.22, 0.35, 0.5, 0.65, 0.82, 1.0]),
    "regions": dict(
        libelle="Six régions, déconcentration et localisation des projets",
        # part des activités nouvelles localisée sur les sites du programme (ports secs, clusters, Zarzis, Plan Sud…)
        reg_loc=[0.1, 0.25, 0.4, 0.55, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0],
        # administration : part de l'écart entre la masse salariale publique régionale et la population comblée
        # (délégation des prérogatives aux régions, sauf les ministères régaliens ; départs non remplacés à Tunis)
        reg_deconc=[0.03, 0.08, 0.13, 0.18, 0.23, 0.27, 0.3, 0.3, 0.3, 0.3]),
    "social": dict(
        libelle="Caisses sociales (CNRPS, CNSS, CNAM)",
        # CNAM : dettes de la chaîne de santé payées en liquide par le Trésor en 2027 (1,2 Md TND) ; ensuite
        # économies de la CNRPS et de la CNSS (contribution de solidarité, retraite à 67 ans, recouvrement)
        sb_extra_add=[0.0065, -0.0005, -0.001, -0.0015, -0.002, -0.0025, -0.003, -0.0035, -0.004, -0.004]),
        # le taux réduit de cotisations (15 %) des emplois nouveaux passe par la fiscalité du programme
        # (FISCALITE_PROGRAMME). La sortie de l'informel n'est pas forcée ici : dans le modèle, baisser la part
        # informelle de façon exogène renchérit le travail au lieu de refléter la baisse du coût de la formalité.
    "etat": dict(
        libelle="Six régions, administration numérique, moins 35 % d'agents de pure administration",
        # départs à la retraite non remplacés sur les postes administratifs (≈ 45 000), moins les nouveaux
        # enseignants spécialisés (≈ 11 000) ; les 25 000 agents redéployés vers le terrain restent dans l'emploi
        # public et évitent autant de recrutements
        g_NG_add=[-0.005] * 10,
        # moins de formalités, d'autorisations et de signatures (≈ 1 point de PIB de charge en moins) : gain
        # d'efficacité des entreprises, prime de risque et attractivité
        g_aIS=[0] + [0.0005] * 9,
        risk_add=[0, -0.001, -0.002, -0.003, -0.004, -0.005, -0.005, -0.005, -0.005, -0.005],
        fdi_add=[0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.1, 0.1, 0.1, 0.1]),
    "capital_humain": dict(
        libelle="Enseignement (primaire, secondaire, supérieur) et fonds de la recherche",
        # ateliers et équipements des écoles et lycées, quatre centres de recherche, puis recherche publique
        ig_add=[0.002, 0.0025, 0.003, 0.0035, 0.004, 0.0045, 0.005, 0.005, 0.005, 0.005],
        # effet de long terme de l'éducation et de la recherche sur la productivité
        g_aIS=[0, 0, 0, 0, 0.0005, 0.001, 0.0015, 0.002, 0.0025, 0.003]),
    "investissement_public": dict(
        libelle="Économies de l'État et des entreprises publiques recyclées en investissement public",
        # économies de la masse salariale administrative (≈ 2,1 Md TND de 2026), des entreprises publiques
        # restructurées et des intérêts (baisse des taux) : investissement public relevé de 2 points de PIB en 2034
        ig_add=[0, 0.003, 0.006, 0.009, 0.012, 0.015, 0.018, 0.02, 0.02, 0.02]),
        # (l'appréciation du dinar au-delà de 4,5 mois de réserves fait désormais partie de la règle de change
        # générale : cov_hi et ke_app ; le levier app_change reste disponible pour les scénarios)
}
# variantes : facteur d'échelle et retard (années) ; les blocs de politique publique (effectifs, caisses
# sociales, État) ne sont que retardés
VARIANTES_REFORMES = {"centrale": (1.0, 0), "prudente": (0.5, 2), "succes": (1.5, 0)}
NON_ECHELONNES = ("effectifs", "social", "etat", "investissement_public")
# rendement de l'investissement public : élasticité de la production au capital public (Bom et Ligthart, 2014 :
# environ 0,12 pour les infrastructures), stock de capital public de 60 % du PIB (hypothèse), dépréciation 4 %
RENDEMENT_IG = dict(elast=0.12, kpub=0.6, delta=0.04)
# fiscalité du programme d'ensemble, dès 2027 et dans toutes les variantes : TVA normale à 15 %, IR plafonné
# à 30 %, IS plafonné à 25 %, cotisations à 15 % pour les emplois nouveaux (5 ans par salarié : la part de la
# masse salariale concernée monte de 3 points par an jusqu'à 15 %)
FISCALITE_PROGRAMME = dict(tva_n=0.15, ir_max=0.30, is_max=0.25, cnss_new=0.15, pente_new=0.03, max_new=0.15)


def reformes(d, an, variante="centrale", sans=()):
    """Applique les programmes de réforme à un dict d'hypothèses (an : date, annuelle ou trimestrielle)."""
    d = dict(d)
    f0, retard = VARIANTES_REFORMES[variante]
    y0 = int(np.floor(an + 1e-9))
    if y0 >= 2027 and "fiscalite" not in sans:
        F = FISCALITE_PROGRAMME
        d["tva_n"] = F["tva_n"]; d["ir_max"] = F["ir_max"]; d["is_max"] = F["is_max"]
        d["cnss_new"] = F["cnss_new"]; d["part_new"] = min(F["max_new"], F["pente_new"] * (y0 - 2026))
    if y0 >= 2027 and "pereq" not in sans:       # fonds de péréquation entre régions (part du PIB), dès 2027
        d["pereq"] = PEREQ_PROGRAMME * (0.5 if y0 == 2027 else 1.0)
    if y0 >= 2027 and "fonds_reg" not in sans:   # capital public des entreprises publiques aux fonds régionaux
        d["fonds_reg"] = FONDS_REG_PROGRAMME
    if y0 >= 2027:                               # banques : dividendes, recapitalisation, financement par la BCT
        B = BANQUES_PROGRAMME
        if "banques_div" not in sans:
            d["div_b_cap"] = B["div_cap"]
        if "banques_recap" not in sans:
            d["recap_cible"] = B["recap_cible"]; d["recap_vitesse"] = B["recap_vitesse"]
        if "banques_bct" not in sans:
            d["fin_bct"] = d["fin_bct"] * (B["fin_bct_2027"] if y0 == 2027 else 0.0)
    if y0 >= 2027 and "energie" not in sans:     # restructuration de la STEG : coûts réintégrés au budget en 2 ans
        d["qf"] = d.get("qf", 0.0) * max(0.0, 1.0 - 0.5 * (y0 - 2026))
    y = y0 - retard
    if y < 2027:
        return d
    k = min(y - 2027, 9)
    g_a = np.array(d["g_a_add"], dtype=float)
    for nom, prog in REFORMES.items():
        if nom in sans:
            continue
        f = 1.0 if nom in NON_ECHELONNES else f0
        v = {c: f * prog[c][k] for c in prog if c != "libelle"}
        d["xI_add"] += v.get("xI_add", 0.0)
        d["xS_add"] += v.get("xS_add", 0.0)
        d["capA_add"] += v.get("capA_add", 0.0)
        d["nuc_GW"] += v.get("nuc_GW", 0.0)
        d["dc_TWh"] += v.get("dc_TWh", 0.0)
        d["lf_out"] += v.get("lf_out", 0.0)
        d["fdi_mult"] += v.get("fdi_add", 0.0)
        d["ren_GW"] += v.get("ren_GW_add", 0.0)
        d["des_add"] += v.get("des_add_add", 0.0)
        d["conc"] += v.get("conc_add", 0.0)
        d["tour"] += v.get("tour_add", 0.0)
        d["tour_prog"] += v.get("tour_prog", 0.0)
        d["reg_loc"] += v.get("reg_loc", 0.0)
        d["tit_add"] = min(0.85, d["tit_add"] + v.get("tit", 0.0))
        if "transfo" in prog:
            # conditions : réseau de transport 30 %, énergie (nucléaire et Bizerte) 30 %, compétences et recherche 40 %
            en = (0.3 * ("infrastructures" not in sans) + 0.15 * ("nucleaire" not in sans)
                  + 0.15 * ("energie" not in sans) + 0.4 * ("capital_humain" not in sans))
            d["transfo"] += en * v["transfo"]
        d["pole_no_I"] += v.get("pole_no_I", 0.0)
        d["pole_no_A"] += v.get("pole_no_A", 0.0)
        d["reg_deconc"] += v.get("reg_deconc", 0.0)
        if "infrastructures" not in sans:          # transports et eau : leur part du gain touristique
            d["tour_prog"] += v.get("tour_infra", 0.0)
        d["ig_add"] += v.get("ig_add", 0.0)
        d["sb_extra"] += v.get("sb_extra_add", 0.0)
        d["q_mine"] += v.get("q_mine_add", 0.0)
        d["logist"] += v.get("logist", 0.0)
        d["libye_add"] += v.get("libye_add", 0.0)
        if "libye_int" in prog:
            d["libye_int"] += v["libye_int"]
            d["libye_k"] = float(k)
        d["etap_q"] += v.get("etap_q_add", 0.0)
        d["etap_gaz"] += v.get("etap_gaz", 0.0)
        d["g_NG_add"] += v.get("g_NG_add", 0.0)
        d["risk_add"] += v.get("risk_add", 0.0)
        d["form"] += v.get("form_add", 0.0)
        d["gas_disc"] += v.get("gas_disc", 0.0)
        d["pxA_add"] += v.get("pxA_add", 0.0)
        d["lam_add"] += v.get("lam_add", 0.0)
        d["app_change"] += v.get("app_change", 0.0)
        if prog.get("ide_endo"):
            d["ide_endo"] = 1.0
        g_a[1] += v.get("g_aIS", 0.0); g_a[4] += v.get("g_aIS", 0.0)
        g_a[2] += v.get("g_aE", 0.0)
        g_a[0] += v.get("g_aA", 0.0); g_a[4] += v.get("g_aS", 0.0)
    if "rendement" not in sans:
        # le capital public ajouté (somme des investissements publics des blocs, en points de PIB) élève la
        # productivité des branches qui l'utilisent (agriculture, industrie, construction, services)
        R = RENDEMENT_IG
        kx, dk = 0.0, 0.0
        for j in range(k + 1):
            igj = 0.0
            for nom, prog in REFORMES.items():
                if nom not in sans and "ig_add" in prog:
                    igj += (1.0 if nom in NON_ECHELONNES else f0) * prog["ig_add"][j]
            dk = igj - R["delta"] * kx
            kx += dk
        gk = f0 * R["elast"] * dk / R["kpub"]
        g_a[0] += gk; g_a[1] += gk; g_a[3] += gk; g_a[4] += gk
    d["g_a_add"] = g_a
    return d


def scenario_reformes(variante="centrale", sans=()):
    """Scénario « Réformes » hors liste (pour mesurer la contribution de chaque programme)."""
    def f(an):
        return reformes(exo_reference(an), an, variante, sans)
    f.trimestriel = False
    return f


TRIMESTRIELS = ("monetaire", "monetaire_fmi", "monetaire_severe", "energie", "double", "double_fmi",
                "double_austerite", "double_contracyclique", "therapie_choc", "therapie_choc_credit", "triple",
                "triple_fmi", "triple_austerite", "triple_contracyclique", "triple_sobre", "triple_offshore")
# « Croissance sobre » (décembre 2026) : le programme sans ses paris lointains, sous la contrainte extérieure
SOBRE = dict(sans=("nucleaire", "libye"), transfo=0.5, ren_GW_add=0.5)


# Hydrocarbures en mer (décembre 2026) : mise en valeur des réserves prouvées (≈ 425 Mbbl de pétrole, ≈ 65 Gm3 de gaz)
# et des découvertes possibles du bassin pélagien. Cibles de production de pétrole (kb/j, 29,9 en 2024), part des
# importations de gaz remplacée par du gaz national, surcroît d'IDE pendant l'exploration et le développement
# (multiplicateur), montée en production linéaire entre la première production et le plateau.
OFFSHORE = dict(prudente=dict(oil=35.0, gaz=0.25, ide=0.5, debut=2029, plateau=2033),
                centrale=dict(oil=45.0, gaz=0.45, ide=1.0, debut=2029, plateau=2032),
                haute=dict(oil=80.0, gaz=0.80, ide=2.0, debut=2029, plateau=2034))
Q_OIL_2024 = 29.863


def offshore(d, an, variante="centrale"):
    """Ajoute la mise en valeur des hydrocarbures en mer (sans double compte avec la relance de l'ETAP du programme :
    on retient le plus élevé des deux)."""
    d = dict(d)
    o = OFFSHORE[variante]
    r = float(np.clip((an - o["debut"]) / (o["plateau"] - o["debut"]), 0.0, 1.0))
    base = Q_OIL_2024 * d["q_oil"]
    cible = base + r * max(0.0, o["oil"] - base)
    d["etap_q"] = max(d["etap_q"], cible / max(base, 1e-9))
    d["etap_gaz"] = max(d["etap_gaz"], r * o["gaz"])
    if 2027 <= an < o["plateau"]:
        d["fdi_mult"] = d["fdi_mult"] + o["ide"]
    return d


# Financement quasi budgétaire (décembre 2026) : depuis 2025, une partie du coût de l'énergie n'est plus payée par
# le budget mais reportée sur la STEG (créances impayées, crédit bancaire aux entreprises publiques). Calée pour que le
# déficit simulé de 2025 rejoigne l'exécution (9,25 Md) à l'erreur d'intérêts près.
QF_REF = {2025: 0.55}
# Désendettement extérieur de l'État observé : emprunts extérieurs bruts réduits en 2024-2026 (dette extérieure de
# l'État 62,4 Md fin 2024, 55,5 Md fin 2025)
FX_MULT_REF = {2024: 1.0, 2025: 1.0, 2026: 1.0}
# Passifs des entreprises publiques non modélisés (caisses sociales, fournisseurs, autres entreprises publiques, État) :
# dette totale des entreprises publiques ≈ 40 % du PIB (Banque mondiale, 30 grandes entreprises), dont la part bancaire
# et extérieure est modélisée ; le reste est tenu à une part constante du PIB
PASSIFS_EP_HORS_MODELE = 0.31
# Répartition (BAD, Perspectives économiques en Afrique du Nord 2021 : sur ≈ 40 % du PIB, ≈ 20 % dus aux banques et
# aux fournisseurs, le reste aux caisses sociales, à d'autres entreprises publiques et à l'État) : dettes envers des
# tiers (fournisseurs) = 20 % moins la partie bancaire modélisée (9,5 %) ; dettes internes au secteur public = le reste,
# qui s'annule dans la dette publique élargie consolidée (État + entreprises publiques + caisses sociales)
PASSIFS_EP_TIERS = 0.105
PASSIFS_EP_INTERNES = PASSIFS_EP_HORS_MODELE - PASSIFS_EP_TIERS
# Change observé (panier 65 % euro, 35 % dollar, moyennes annuelles BCT), indice 1 = fin 2023 (3,27 TND) :
# 2024 : 3,369 TND/€ et 3,112 TND/$ (−0,2 % sur 2023) ; 2025 : euro quasi stable en moyenne (≈ 3,37), dollar ≈ 2,98
# (moyenne de janvier à septembre 3,019, puis sous 2,95). Imposé seulement sur les années complètes.
# Essai de décembre 2026 : {2024: 1.003, 2025: 0.989}. Écarté : meilleur sur les encours fin 2024 (3,1 % contre 3,6 %),
# la dette 2025 et l'inflation 2025 (4,6 % contre 5,2 % observés), mais pire sur l'inflation 2024 (6,2 % contre 7,0 %),
# la croissance 2025 (0,2 %) et le chômage 2025 (17,9 %) : le contrôle permanent 2024-2025 échoue. Laissé vide.
E_OBS_REF = {}


def norvege(d, an, variante="haute"):
    """Hydrocarbures en mer avec un fonds souverain à la norvégienne dès la première production (2029) : toute la rente
    pétrolière de l'État est placée à l'étranger, le budget n'en reçoit que 3 % de la valeur du fonds par an."""
    d = offshore(d, an, variante)
    if an >= OFFSHORE[variante]["debut"]:
        d["fsw"] = 1.0; d["fsw_r"] = 0.03
    return d


def croissance_sobre(d, an):
    """Programme de réformes sans le nucléaire ni le pôle libyen, gain d'exportations de la transformation
    structurelle réduit de moitié, 0,5 GW/an de solaire et d'éolien en plus à partir de 2027."""
    d = reformes(d, an, "centrale", SOBRE["sans"])
    d["transfo"] = d["transfo"] * SOBRE["transfo"]
    if an >= 2027:
        d["ren_GW"] = d["ren_GW"] + SOBRE["ren_GW_add"]
    return d
VARIANTES_SCANDALES = {"sans_scandales": "aucun", "scandales_severe": "severe"}


def scenario(nom):
    """Renvoie une fonction an -> dict d'hypothèses exogènes."""
    def choc_climat(d, an):
        d = dict(d)
        if an < 2027:
            return d                                # 2025-2026 : années observées (calage, CALAGE_2526)
        d["rain"] = (1 - 0.008) ** (an - 2024)
        if 2027 <= an < 2029:
            d["rain"] *= 0.80                       # sécheresse de deux ans
        d["gas_idx"] = 1.7 if an < 2029 else 1.4    # flambée puis plateau du prix du gaz
        d["carb_idx"] = d["gas_idx"]                # et des produits raffinés
        if an < 2037:
            d["food_prem"] = 0.025                  # inflation alimentaire mondiale supérieure
        return d

    def adaptation(d, an):
        d = dict(d)
        if an >= 2027:
            d["ren_GW"] = 0.70                      # programme solaire et éolien
            d["des_add"] = 60.0                     # dessalement supplémentaire (Mm3/an par an)
            d["irr_eff"] = min(0.35, 0.02 * (an - 2027))  # baisse de l'eau par unité agricole
            d["irr_inv"] = 0.004                    # investissement d'efficience (part du PIB)
            d["conc"] = 0.012 if an < 2037 else 0.0   # prêts concessionnels (part du PIB), 2027-2036
            d["g_adm"] = 0.07                       # réforme progressive des tarifs de l'énergie
        return d

    def boom_credit(d, an):
        d = dict(d)
        if 2027 <= an < 2033:
            d["credit_relax"] = -0.020              # baisse des marges de crédit
            d["psi0"] = 0.010 + 0.005 * (an - 2027)  # spéculation foncière croissante (part du PIB)
            d["kslope_mult"] = 1.8                  # euphorie : investissement plus réactif
            d["kshift"] = 0.50                      # esprits animaux : +50 % d'investissement désiré
            d["mort_boost"] = 0.40                  # boom du crédit immobilier aux ménages
            d["rationing_off"] = True               # règles prudentielles relâchées
            d["cc_relax"] = 0.30                    # crédit à la consommation : +30 % d'encours désiré
        return d

    def politique(d, an, genre):
        """Politique budgétaire à partir de 2027 (idées de Keen sur la monnaie publique et l'austérité).
        - austérité : achats publics réels réduits de 3 % par an (jusqu'à −15 %), investissement public −1 point de
          PIB, gel des recrutements, consolidation deux fois plus forte, fin du financement par la BCT ;
        - contracyclique : transferts qui croissent exponentiellement avec le chômage, financés par la BCT,
          consolidation suspendue ;
        - sans BCT : le Trésor se finance sur le marché intérieur à la place des facilités de la BCT."""
        d = dict(d)
        if an < 2027:
            return d
        if genre == "austerite":
            d["G_mult"] = max(0.85, 1 - 0.03 * (np.floor(an + 1e-9) - 2026))
            d["ig_add"] = -0.01
            d["g_NG_add"] = -0.01
            d["fc_mult"] = 2.0
            d["fin_bct"] = 0.0
        elif genre == "contracyclique":
            d["gc_on"] = 1.0
            d["gc_bct"] = 1.0
            d["fc_mult"] = 0.0
        elif genre == "sans_bct":
            d["fin_bct"] = 0.0
        return d

    def tdech_favorables(d, an):
        d = dict(d)
        if 2027 <= an < 2037:
            # envolée des prix mondiaux de l'huile d'olive, des dérivés du phosphate et du tourisme
            d["xprem"] = np.array([0.04, 0.012, 0.0, 0.0, 0.010, 0.0, 0.012])
        if an >= 2027:
            d["gas_idx"] = 0.75                     # gaz moins cher
            d["carb_idx"] = 0.75                    # produits raffinés moins chers
        return d

    def choc_monetaire(d, an, severe=False):
        """Resserrement monétaire mondial à partir du T1 2027 (an est trimestriel ici).
        Version centrale : prime pays +800 pb ; version sévère : +1 500 pb, fuite des dépôts de la diaspora
        deux fois plus forte et IDE divisés par 5 (arrêt brutal comparable à 2022 pour les émetteurs frontières)."""
        d = dict(d)
        t = an - 2027.0
        if t < 0:
            return d
        # taux mondiaux : +350 pb pendant 6 trimestres, puis décrue jusqu'à +50 pb en 2031
        d["r_w"] = 0.040 + (0.035 if t < 1.5 else max(0.005, 0.035 - 0.0125 * (t - 1.5)))
        # aversion au risque : la prime pays monte, puis se résorbe sur deux ans
        pic, duree = (0.15, 1.5) if severe else (0.08, 1.0)
        d["risk_add"] = pic if t < duree else max(0.0, pic * (1 - (t - duree) / 2.0))
        # IDE en chute en 2027-2028, retour à la normale ensuite
        f0, pente = (0.2, 0.4) if severe else (0.4, 0.3)
        d["fdi_mult"] = f0 if t < 2.0 else min(1.0, f0 + pente * (t - 2.0))
        # retraits des dépôts de la diaspora pendant un an (part du stock par an)
        d["wd_add"] = (0.60 if severe else 0.30) if t < 1.0 else 0.0
        # récession en Europe : demande mondiale et salaires européens freinés
        d["g_w"] = 0.008 if t < 1.25 else (0.018 if t < 2.25 else d["g_w"])
        return d

    def choc_energie(d, an):
        """Flambée de l'énergie à partir du T1 2027 : gaz ×1,7 pendant un an puis ×1,4 ; produits pétroliers
        +50 % en un an, puis repli de 10 %/an pendant deux ans (plateau ≈ +30 %)."""
        d = dict(d)
        t = an - 2027.0
        if t < 0:
            return d
        d["gas_idx"] = 1.7 if t < 1.0 else 1.4
        d["carb_idx"] = d["gas_idx"]
        d["oil_g"] = 0.50 if t < 1.0 else (-0.10 if t < 3.0 else 0.0)
        return d

    def therapie_choc(d, an, credit=False):
        """Thérapie de choc à l'argentine (décembre 2026) : dévaluation de 50 % au 1er trimestre 2027, austérité
        (dépenses −3 %/an, investissement public −1 point de PIB, emploi public −1 %/an, consolidation doublée),
        fin du financement direct par la BCT, rattrapage des prix administrés (+15 % en 2027, puis +7 %/an).
        Avec crédit : relâchement du crédit en 2028-2029 (marges −2 points, crédit à la consommation +50 %,
        crédit immobilier +30 %, règles prudentielles levées), puis hausse des taux de 8 points en 2030-2031."""
        d = dict(d)
        y = int(np.floor(an + 1e-9))
        if an >= 2027.0 - 1e-9:
            d["G_mult"] = max(0.85, 1 - 0.03 * (y - 2026)); d["ig_add"] = d.get("ig_add", 0.0) - 0.01
            d["g_NG_add"] = d.get("g_NG_add", 0.0) - 0.01; d["fc_mult"] = 2.0; d["fin_bct"] = 0.0
            d["g_adm"] = 0.15 if y == 2027 else 0.07
        if abs(an - 2027.0) < 1e-6:
            d["deval"] = 0.5
        if credit and 2028.0 - 1e-9 <= an < 2030.0 - 1e-9:
            d["credit_relax"] = d.get("credit_relax", 0.0) - 0.02; d["cc_relax"] = d.get("cc_relax", 0.0) + 0.5
            d["mort_boost"] = 0.3; d["rationing_off"] = True
        if credit and 2030.0 - 1e-9 <= an < 2032.0 - 1e-9:
            d["i_cb_add"] = d.get("i_cb_add", 0.0) + 0.08
        return d

    def programme_fmi(d, an):
        """Réponse : programme avec le FMI et les bailleurs (financement de 1,5 % du PIB par an,
        2027-2029) et réforme des tarifs de l'énergie."""
        d = dict(d)
        if 2027.0 <= an < 2030.0:
            d["conc"] = 0.015
        if an >= 2027.0:
            d["g_adm"] = 0.07
        return d

    def f(an):
        if nom in VARIANTES_SCANDALES:
            return choc_scandales(exo_reference(an), an, VARIANTES_SCANDALES[nom])
        if nom in ("therapie_choc", "therapie_choc_credit"):
            return therapie_choc(exo_reference(int(np.floor(an + 1e-9))), an, credit=(nom == "therapie_choc_credit"))
        if nom in TRIMESTRIELS:
            d = exo_reference(int(np.floor(an + 1e-9)))
            if nom.startswith("triple"):   # catastrophe : climat, pétrole et gaz, resserrement monétaire mondial sévère
                if nom == "triple_sobre":   # réponse : programme « croissance sobre » maintenu malgré la crise
                    d = croissance_sobre(d, an)
                d = choc_monetaire(choc_energie(choc_climat(d, int(np.floor(an + 1e-9))), an), an, severe=True)
                if nom == "triple_offshore":   # réponse : mise en valeur accélérée du gaz et du pétrole en mer
                    return offshore(d, an, "centrale")
                if nom == "triple_fmi":
                    return programme_fmi(d, an)
                if nom in ("triple_austerite", "triple_contracyclique"):
                    return politique(d, an, nom.split("_")[1])
                return d
            if nom != "energie":
                d = choc_monetaire(d, an, severe=(nom == "monetaire_severe"))
            if nom in ("energie", "double", "double_fmi"):
                d = choc_energie(d, an)
            if nom in ("double_austerite", "double_contracyclique"):
                d = choc_energie(d, an)
                return politique(d, an, nom.split("_")[1])
            return programme_fmi(d, an) if nom in ("monetaire_fmi", "double_fmi") else d
        d = exo_reference(an)
        if nom == "reference":
            return d
        if nom == "choc":
            return choc_climat(d, an)
        if nom == "choc_fmi":
            return programme_fmi(choc_climat(d, an), an)
        if nom == "adaptation":
            return adaptation(choc_climat(d, an), an)
        if nom == "minsky":
            return boom_credit(d, an)
        if nom == "tdech":
            return tdech_favorables(d, an)
        if nom in ("austerite", "contracyclique"):
            return politique(d, an, nom)
        if nom == "sans_financement_bct":
            return politique(d, an, "sans_bct")
        if nom == "reformes":
            return reformes(d, an, "centrale")
        if nom == "croissance_sobre":
            return croissance_sobre(d, an)
        if nom == "norvege":
            return norvege(d, an, "centrale")
        if nom == "norvege_haute":
            return norvege(d, an, "haute")
        if nom == "sobre_offshore":
            return offshore(croissance_sobre(d, an), an, "centrale")
        if nom.startswith("offshore"):
            return offshore(d, an, nom.split("_", 1)[1] if "_" in nom else "centrale")
        if nom.startswith("reformes_"):
            return reformes(d, an, nom.split("_", 1)[1])
        raise ValueError(nom)
    f.trimestriel = nom in TRIMESTRIELS
    return f


SCENARIOS = {
    # liste réduite en décembre 2026 : les anciens scénarios restent calculables par scenario(nom)
    "reference": "Référence",
    "reformes": "Programme d'ensemble : toutes les mesures retenues (2027)",
    "reformes_prudente": "Programme d'ensemble : variante prudente",
    "reformes_succes": "Programme d'ensemble : variante succès",
    "croissance_sobre": "Croissance sobre : réformes sans paris lointains, sous la contrainte extérieure (Thirlwall)",
    "offshore": "Hydrocarbures en mer : 45 kb/j de pétrole et 45 % des importations de gaz remplacées en 2032",
    "offshore_prudente": "Hydrocarbures en mer, variante prudente : 35 kb/j et 25 % du gaz importé remplacé en 2033",
    "offshore_haute": "Hydrocarbures en mer, découvertes majeures : 80 kb/j et 80 % du gaz importé remplacé en 2034",
    "sobre_offshore": "Croissance sobre + hydrocarbures en mer",
    "norvege": "Hydrocarbures en mer (45 kb/j) avec fonds souverain à la norvégienne (rente placée à l'étranger, règle des 3 %)",
    "norvege_haute": "Découvertes majeures (80 kb/j) avec fonds souverain à la norvégienne",
    "choc": "Double choc climatique et énergétique (sécheresse, gaz, alimentation)",
    "choc_fmi": "Double choc climatique et énergétique + programme FMI",
    "double": "Double choc monétaire et énergétique",
    "triple": "Catastrophe : choc climatique, pétrolier et monétaire sévère ensemble (2027)",
    "triple_fmi": "Catastrophe + programme FMI (1,5 % du PIB par an en 2027-2029, tarifs de l'énergie)",
    "triple_austerite": "Catastrophe + austérité (dépenses −3 %/an, investissement public −1 point, fin du financement BCT)",
    "triple_contracyclique": "Catastrophe + politique contracyclique (transferts liés au chômage, financés par la BCT)",
    "triple_sobre": "Catastrophe + programme « croissance sobre » maintenu",
    "triple_offshore": "Catastrophe + mise en valeur accélérée des hydrocarbures en mer",
    "sans_financement_bct": "Fin du financement direct par la BCT (2027)",
    "therapie_choc": "Thérapie de choc à l'argentine (dévaluation, austérité, fin du financement BCT, 2027)",
    "therapie_choc_credit": "Thérapie de choc à l'argentine, puis cycle du crédit (boom 2028-2029, hausse des taux 2030)",
}


# =====================================================================================
# 3. LE MODÈLE
# =====================================================================================
def libye(P, x, an):
    """Reconstruction libyenne : volumes de la période (Md TND de 2024, par an) pour l'intensité x["libye_int"].
    L'année du profil vient du programme (libye_k, qui tient compte du décalage de la variante prudente) ou, à
    défaut, du calendrier à partir de 2027."""
    z = dict(x=0.0, btp=0.0, rem=0.0, fdi=0.0)
    it = x.get("libye_int", 0.0)
    if it <= 0:
        return z
    k = x.get("libye_k", -1.0)
    if k < 0:
        if an < 2027 - 1e-9:
            return z
        k = min(int(np.floor(an + 1e-9)) - 2027, 9)
    k = int(k)
    return dict(x=it * P["lib_x"][k], btp=it * P["lib_btp"][k], rem=it * P["lib_rem"][k], fdi=it * P["lib_fdi"][k])

class MosaicK:
    def __init__(self, P=None, exo=None):
        self.P = P if P is not None else parametres()
        if "dist" not in self.P:
            self.P["dist"] = _dist.calibrage_modele()   # bloc distributif (satellite, sans rétroaction)
        self.exo = exo if exo is not None else scenario("reference")
        self.hist = []
        self.verif = []
        self._etalonner()
        self._ventiler_importations()
        self._caler_commissions()

    def _caler_commissions(self):
        """Commissions bancaires (fee_b) calées pour que le bénéfice net simulé des banques en 2024 soit celui
        observé (benef_b0) ; chaque essai simule l'année 2024 sur une copie, puis refait l'étalonnage."""
        P = self.P
        if not P.get("benef_b0"):
            return
        import copy
        for _ in range(8):
            essai = copy.deepcopy(self)
            essai.P["an1"] = P["an0"] + 1
            H = essai.simuler()
            an1 = [h for h in H if h["an"] <= P["an0"] + 1 + 1e-9]
            net = float(np.mean([h["banque"]["Pb"] - h["banque"]["Tb"] for h in an1]))
            Lh = float(np.mean([h["banque"]["Lh"] for h in an1])); tc = an1[0]["banque"]["tc"]
            ecart = P["benef_b0"] - net
            if abs(ecart) < 0.005:
                break
            P["fee_b"] = max(0.0, P["fee_b"] + ecart / ((1 - tc) * Lh))
            self.hist = []; self.verif = []
            self._etalonner()
            self._ventiler_importations()

    def _ventiler_importations(self):
        """Cale la ventilation des intrants importés (énergie / services / biens) pour que la balance
        des biens et le déficit énergétique de 2024 reproduisent les statistiques douanières de l'INS."""
        b = self.init_flux["BDP"]
        Mi = max(b["intrants_importes"], 1e-9)
        self.P["part_mint_E"] = float(np.clip((b["biens_energie"] - dv("deficit_energetique")) / Mi, 0, 0.5))
        self.P["part_mint_S"] = float(np.clip((dv("balance_biens_douane") - b["biens"]) / Mi, 0, 0.6))

    def _etalonner(self):
        """Boucle externe : ajuste l'échelle des propensions à importer (pour reproduire les importations
        2024) et le coût du gaz de l'énergie (pour reproduire la subvention STEG 2024)."""
        P = self.P
        base = {k: (P[k].copy() if isinstance(P[k], np.ndarray) else dict(P[k]) if isinstance(P[k], dict)
                    else P[k]) for k in ["mu_c0", "m_int", "mu_g", "mu_eq", "mu_st"]}
        lam = P.get("echelle_imp", 1.0)
        for _ in range(25):
            P["mu_c0"] = np.clip(base["mu_c0"] * lam, 0, 0.95)
            P["m_int"] = base["m_int"] * lam
            P["mu_g"] = np.clip(base["mu_g"] * lam, 0, 0.95)
            P["mu_eq"] = {k: min(0.95, x * lam) for k, x in base["mu_eq"].items()}
            P["mu_st"] = base["mu_st"] * lam
            self._initialiser()
            f = self.init_flux
            M_cible = dv("importations") * dv("pib")
            sub = f["subsidy"]
            ecart_M = f["M_total"] / M_cible
            ecart_S = sub / P["sub_E0"]
            ecart_Y = f["GDP"] - dv("pib")
            if abs(ecart_M - 1) < 1e-4 and abs(ecart_S - 1) < 1e-3 and abs(ecart_Y) < 0.01:
                break
            P["ajust_C"] = P.get("ajust_C", 0.0) + ecart_Y      # services bancaires imputés, etc.
            lam *= (1 / ecart_M) ** 1.3
            P["gas_cost_share"] *= (1 / ecart_S) ** 0.5
        P["echelle_imp"] = lam

    # ---------------------------------------------------------------------------------
    # 3.1 Initialisation et calibrage sur le point de départ
    # ---------------------------------------------------------------------------------
    def _initialiser(self):
        P = self.P
        s = {}
        s["t"] = float(P["an0"])
        ones = np.ones(NB)
        s["p"] = ones.copy()                 # prix producteurs (p[E] = prix de revient de l'énergie)
        P["pE0"] = (1 + P["mu0_E"]) * (P["Ad"][:, E].sum() + P["gas_cost_share"] + P["lcE"])
        PIB = dv("pib")
        s["p"][E] = P["pE0"]                 # prix de revient > tarif administré : subvention initiale
        s["p_adm"] = 1.0                     # prix administré de l'énergie
        s["e"] = 1.0                         # taux de change officiel (dinars par unité de devise)
        s["prem"] = P["pr0"]                 # prime du marché parallèle
        pw0 = 1.0 / (1 + P["tau_m"])         # prix mondiaux normalisés : prix rendu droits compris = 1
        s["pw"] = ones * pw0                 # prix mondiaux des importations (devises)
        s["pwx"] = ones.copy()               # prix mondiaux des produits exportés (devises), base 1
        P["pw0"] = ones * pw0
        s["pw_m"] = pw0
        s["pw_gas0"] = 1.0
        s["Yw"] = 1.0
        s["wEU"] = 1.0
        s["sig"] = P["sig0"].copy()
        s["mu_c"] = P["mu_c0"].copy()
        s["Pop"] = P["Pop0"]
        s["LF"] = P["LF0"]
        s["NG"] = P["NG0"]
        s["Migr"] = P["Migr0"]
        # taux
        s["i_cb"] = dv("taux_directeur")
        s["i_base"] = s["i_cb"]
        # taux effectifs moyens sur les encours : crédits ≈ TMM + 3 pts ; dette intérieure ≈ 6,5 %
        # (la facilité BCT ne porte pas intérêt) ; dette extérieure de marché ≈ 5 %
        s["iL"] = 0.110; s["iB"] = 0.065; s["iFXG"] = 0.050; s["iFXF"] = 0.070
        s["iD"] = s["i_cb"] - P["mD"]
        s["Xr"] = None
        # investissement étranger exportateur : usines en construction et en production (capital réel), date de
        # référence de l'attractivité, compétitivité-prix de l'industrie au trimestre précédent
        s["KFE_b"] = 0.0; s["KFE"] = 0.0; s["ide_t"] = 0.0; s["ide_ref"] = None; s["rerI"] = 1.0
        # eau / terre / énergie
        s["Dcap"] = P["Dcap0"]; s["Rcap"] = P["Rcap0"]; s["Aq"] = P["Aq0"]
        s["Lirr"] = 1.0; s["Lrain"] = 1.0; s["rain_dam"] = 1.0
        s["Kg"] = P["Kg0"]; s["Kr"] = P["Kr0"]
        s["eff"] = 0.0
        s["NA"] = None

        # ----- Dépenses initiales (nominales, prix = 1)
        # comptes nationaux 2024 (Md TND) ; la variation de stocks négative est imputée à la consommation
        C_tot = (dv("conso_menages") + dv("variation_stocks")) * PIB - P.get("ajust_C", 0.0)
        f_ = HY["fbcf"]; x_ = HY["exportations"]
        D0 = dict(C=np.array([(1 - HY["part_conso_H2"]) * C_tot, HY["part_conso_H2"] * C_tot]),
                  INV=np.array([f_["agriculture"], f_["industrie"], 0.0, f_["btp"], f_["services"], f_["petrole"], f_["mines"]]),
                  Hs=np.array([f_["logement_menages_formels"], f_["logement_menages_modestes"]]),
                  INVG=f_["administrations"], WG=dv("masse_salariale"),
                  Gpur=dv("conso_publique") * PIB - dv("masse_salariale"),
                  X=np.array([x_["agriculture"], x_["industrie"], 0.0, 0.0, x_["services"], x_["petrole"], x_["mines"]]),
                  INVE=f_["energie"])
        self.D0 = D0

        # ----- Demande finale domestique réelle et Leontief sans contrainte
        fd, imp = self._fd_initiale(D0, s)
        Ad = P["Ad"]
        Y = np.linalg.solve(np.eye(NB) - Ad, fd)
        Dtot = Ad @ Y + fd
        # l'agriculture ne couvre que 85 % de la demande intérieure : le reste est importé
        capA = 0.85 * Dtot[A]
        Y = self._leontief(fd, np.array([capA] + [1e9] * (NB - 1)), 1e9)[0]
        Dtot = Ad @ Y + fd
        s["Y"] = Y
        # branches de ressources : production 2024 (prix de base) ; le pétrole brut est exporté en totalité,
        # le phosphate est vendu au GCT (industrie) et le reste exporté
        P["Y0O"] = float(D0["X"][O]); P["Y0M"] = float(D0["X"][M] + Ad[M, I] * Y[I])

        P["Gr0"] = D0["Gpur"] / s["NG"]
        P["chi_A"] = D0["X"][A] / Y[A]
        P["LandF0"] = 0.1

        # ----- Électricité : unités physiques
        P["uE"] = Y[E] / P["TWh0"]
        ren_TWh = 8.76 * s["Kr"] * P["lfr"]
        gas_TWh = P["TWh0"] - ren_TWh
        P["g_int"] = P["gas_cost_share"] * Y[E] / (gas_TWh * P["uE"] * P["s_imp0"])
        P["gas_share0"] = gas_TWh / P["TWh0"]

        # ----- Eau et terres : calibrées pour que la capacité agricole = production initiale
        poids = np.array([0.0, 6.0, 4.0, 3.0, 5.0, 2.0, 6.0])          # intensités relatives en eau
        P["w_na"] = poids * (0.07 * 0.9 * dv("eau_mobilisable") / float(poids @ Y))
        Wna = float(P["w_na"] @ Y)
        WH = P["wh0"] * s["Pop"]
        Wsup = P["Wconv0"] + 0.9 * s["Dcap"] + s["Rcap"]
        P["Wna_coef"] = P["w_na"]
        self._caler_agri(Y[A], Wsup - WH - Wna)

        # ----- Productivités, salaires, marges
        Y0 = Y
        sig = s["sig"]
        P["a0"] = Y0 * ((1 - sig) + sig / P["rho_inf"]) / P["N0"]
        s["a"] = P["a0"].copy()
        s["aI"] = P["rho_inf"] * s["a"]
        va_coef = 1 - Ad.sum(axis=0) - P["m_int"]
        va_coef[E] += P["pE0"] - 1 - P["gas_cost_share"]
        P["va0"] = va_coef.copy()
        VAprod = Y0 * va_coef
        NF = (1 - sig) * Y0 / s["a"]
        s["w"] = P["ws"] * (1 - sig) * VAprod / ((1 + P["tau_sc"]) * NF)
        s["w"][E] = P["lcE"] * s["a"][E] / (1 + P["tau_sc"])
        s["wG"] = D0["WG"] / s["NG"]
        uc = Ad.sum(axis=0) + P["m_int"] + (1 + P["tau_sc"]) * s["w"] / s["a"]
        uc[E] += P["gas_cost_share"]
        # marge cible : les prix s'ajustent avec retard (beta_p) ; en régime d'inflation pi_lag, le prix courant reste
        # en dessous de sa cible d'environ pi_lag / beta_p. La marge observée en 2024 est donc une marge réalisée :
        # la marge cible est relevée d'autant, sinon les marges et l'inflation chutent mécaniquement dès le départ.
        k_lag = P.get("pi_lag", P["pi_T"]) / P["beta_p"] * np.array([1, 1, 0, 1, 1, 0, 0]) / (1 - P["psi_ip"])
        P["mu0"] = s["p"] / uc * (1 + k_lag) - 1.0
        if np.any(P["mu0"] <= 0):
            raise ValueError(f"Marges initiales négatives : {P['mu0']}")

        # ----- Capital
        s["K"] = P["v"] * Y0 / P["u0"]
        s["Kg"] = P["Kg0"]; s["Kr"] = P["Kr0"]

        # ----- Stocks financiers initiaux : valeurs fin 2023 (début de simulation) en Md TND (donnees_tunisie.DEPART).
        #       Le taux de change de référence est normalisé à 1 : une « unité de devise » vaut
        #       1 dinar aux prix de 2024 (soit 1/3,107 USD).
        GDP0 = PIB
        vaF = (1 - sig) * VAprod
        wgt = vaF[MARCH] / vaF[MARCH].sum()
        credit_ent = dt_.vd("credit_bancaire") - dt_.vd("credit_menages")
        s["L"] = np.zeros(NB)
        s["L"][A] = HY["credit_agriculture"]
        s["L"][E] = HY["credit_entreprise_publique_energie"]
        s["L"][MARCH] = (credit_ent - s["L"][A] - s["L"][E]) * wgt
        s["LFX"] = np.zeros(NB)
        s["LFX"][E] = HY["dette_ext_energie"]
        s["LFX"][I] = 0.7 * dt_.vd("dette_ext_ent_privees")
        s["LFX"][S] = 0.3 * dt_.vd("dette_ext_ent_privees")
        # crédits aux particuliers fin 2024 (29,4 Md) : habitat 13,6 Md, consommation 15,8 Md (BCT)
        # crédit à l'habitat (BCT, fin 2024) ; le reste de l'endettement des ménages est du crédit à la consommation
        s["Mort"] = dt_.vd("credit_habitat")
        s["CC1"] = dt_.vd("credit_menages") - s["Mort"]
        s["CG"] = P["cg_part"] * s["L"].copy()      # part court terme (crédit de gestion) des crédits aux entreprises
        dette_int = dt_.vd("dette_interieure_part") * dt_.vd("dette_publique")
        dette_ext = dt_.vd("dette_publique") - dette_int
        s["B"] = dette_int
        s["Bcb"] = dt_.hd("dette_int_bct")
        s["B1"] = dt_.hd("dette_int_non_bancaires")
        # dette extérieure existante : échéancier contractuel ligne par ligne (dette_exterieure.py)
        if dt_.DEPART_ACTIF:
            # départ fin 2023 : le stock de fin 2024 (sans les tirages de 2024) plus le principal échu en 2024
            ech24 = dt_.ECHEANCES_2024
            self.tranches = dx.tranches(dette_ext - ech24) + [dict(
                nom="Échéances 2024 (Euro-obligation 2017, Samouraï, FMI, multilatéraux)", cat="multi", enc=ech24,
                taux=0.045, var=0.0, ech={2024: ech24})]
        else:
            self.tranches = dx.tranches(dette_ext)
        s["FXL"] = np.array([t["enc"] for t in self.tranches])
        # mémoire du risque et défaut souverain : excès de prime retenu, temps écoulé depuis le défaut (−1 : aucun),
        # trimestres de suite sous les seuils, tranches restructurées, décote appliquée (dinars)
        s["risk_m"] = 0.0; s["def_t"] = -1.0; s["def_n"] = 0.0
        s["leg_rs"] = np.zeros(len(self.tranches)); s["def_dec"] = 0.0
        # nouveaux emprunts (endogènes) : refinancements et besoins nouveaux (FXG), prêts concessionnels
        # d'un programme (FXC), financement exceptionnel de type FMI (FXI)
        s["FXG"] = 0.0
        s["FXC"] = 0.0
        s["FXI"] = 0.0
        s["FSW"] = 0.0      # fonds souverain pétrolier (actifs étrangers de l'État, en devises), modèle norvégien
        s["DepRoW"] = HY["depots_non_residents"]
        s["FX2"] = HY["devises_informelles"]
        s["DepF"] = P["omega_f"] * s["w"] * NF
        s["Eq_b"] = HY["fonds_propres_banques"] * (s["L"].sum() + s["Mort"] + s["CC1"])
        s["Res"] = dt_.vd("reserves")
        s["Land_H"] = 0.9; s["Land_F"] = 0.1; s["p_land"] = HY["valeur_fonciere"] * PIB
        s["EqRoW"] = 0.25 * PIB
        # logements des ménages, répartis comme leur investissement logement de 2024 ; équipements publics
        hs0 = np.array([HY["fbcf"]["logement_menages_formels"], HY["fbcf"]["logement_menages_modestes"]])
        s["KH"] = P["kh0"] * PIB * hs0 / hs0.sum()
        s["KG"] = P["kg0"] * PIB
        # Bourse : cours normalisé (1 = TUNINDEX fin 2023), nombre de titres en Md TND au cours de départ
        s["p_eq"] = 1.0
        s["N_eq"] = P["cap_bvmt0"]
        s["N_H"] = P["eq_part_H"] * s["N_eq"]
        s["N_RoW"] = P["eq_part_RoW"] * s["N_eq"]
        s["liq"] = 0.0
        s["G_eq"] = 0.0
        # dépôts H1 : fixés de façon à ce que les avances de la banque centrale ≈ 8 % du PIB
        Bb = s["B"] - s["B1"] - s["Bcb"]
        loans = s["L"].sum() + s["Mort"] + s["CC1"]
        s["Dep1"] = None
        Adv_target = dt_.vd("refinancement")
        # actif bancaire = prêts + obligations + réserves ; passif = dépôts + avances + fonds propres
        # réserves = rho_r × dépôts → résoudre pour Dep1
        # dépôts des ménages : ceux des ménages modestes ≈ 10 % du total observé, les autres en solde
        s["Dep2"] = 0.10 * dt_.vd("depots")
        otherDep = s["Dep2"] + s["DepF"].sum() + s["DepRoW"]
        rr = P["rho_r"]
        Dep_tot = (loans + Bb - Adv_target - s["Eq_b"]) / (1 - rr)
        s["Dep1"] = Dep_tot - otherDep
        s["Rb"] = rr * Dep_tot
        s["Adv"] = loans + Bb + s["Rb"] - Dep_tot - s["Eq_b"]
        # billets et pièces en circulation (passif de la banque centrale, actif des ménages)
        s["Cash1"] = P["part_cash_H1"] * dt_.vd("monnaie_fiduciaire")
        s["Cash2"] = (1 - P["part_cash_H1"]) * dt_.vd("monnaie_fiduciaire")
        # M2 au sens de la BCT (M3) : une part des dépôts H1 (ressources bancaires hors agrégats monétaires) est exclue,
        # calée pour que M2 égale M3 observé au départ ; aucune incidence sur les bilans ni les flux
        M2_brut = s["Dep1"] + s["Dep2"] + s["DepF"].sum() + s["Cash1"] + s["Cash2"]
        P["part_dep1_hors_m3"] = float(np.clip((M2_brut - dt_.vd("masse_monetaire_m3")) / s["Dep1"], 0.0, 0.5))
        s["NWcb"] = s["e"] * s["Res"] + s["Bcb"] + s["Adv"] - s["Rb"] - s["Cash1"] - s["Cash2"]
        # crédit à la consommation par chèque post-daté : dette des ménages modestes envers les commerçants
        s["TC_H"] = dv("credit_cheque_menages")
        s["CS"] = 0.0      # crédit formel de substitution aux ménages modestes (voir modele_2031.py)
        s["accM"] = 0.0    # accélération lissée du crédit immobilier (points de PIB par an)

        # ----- Variables retardées initiales (seront écrasées par le calibrage)
        lag = dict(YD=np.array([60.0, 35.0]), C=D0["C"].copy(), Hs=D0["Hs"].copy(),
                   VAF=vaF.copy(), GIF=0.6 * D0["INV"].copy(), pi_s=np.full(NB, 0.15),
                   infl=P["pi_T"], u_util=P["u0"].copy(), shortA=1.0 / 0.85,
                   dRes=0.0, M_ann=0.5 * GDP0, TB=-0.06 * GDP0, GDP=GDP0, unemp=0.16, lamF=0.0, lam=0.0,
                   CAR=0.10, extd=0.85, debt=0.85, dsr_agg=0.3, dsr=np.full(NB, 0.3),
                   cover=4.0, g_land=0.0, gap_inf=0.0, DE_TWh=P["TWh0"], Y=Y0.copy(),
                   remit2=0.0, wbar=float(s["w"] @ NF / NF.sum()), SC=0.0, U=0.65,
                   cpi_hist=[1.0, 1.0, 1.0, 1.0], cpi=1.0, avail=0.9, rDreal=0.01,
                   gas_share=gas_TWh / P["TWh0"], X=D0["X"].copy(), GDPr=GDP0, lam_prev=None, flowM=None)
        self.s = s
        self.lag = lag

        # ----- Passe de calibrage : on calcule les flux de la période initiale avec les
        #       dépenses imposées, puis on cale les paramètres de comportement.
        self._calibrer()
        self.s["AR_E"] = 0.0
        self.P["ep0"] = float(self.P["theta_pub"] @ (self.s["L"] + self.s["e"] * self.s["LFX"])) / max(self.lag["GDP"], 1e-9)
        self.s["ep_ratio"] = self.P["ep0"]

    def _caler_agri(self, capA, WA_base):
        """Cale eau et terres pour que la capacité agricole initiale = capA, l'eau étant la
        contrainte qui lie (nappes déjà surexploitées au maximum), la terre irriguée disposant
        d'une marge de 15 %."""
        P = self.P
        Yirr = P["irr_share0"] * capA
        WA0 = WA_base + P["OD_max"]
        P["w_irr0"] = WA0 / Yirr                 # eau par unité de production irriguée
        P["y_irr"] = 1.15 * Yirr                 # rendement potentiel des terres irriguées
        P["y_rain"] = (1 - P["irr_share0"]) * capA

    def _fd_initiale(self, D0, s):
        """Demande finale domestique réelle au point initial (prix = 1)."""
        P = self.P
        fd = np.zeros(NB)
        imp = 0.0
        bs = P["bs"]
        mu = P["mu_c0"]
        for h in range(2):
            sp = bs[h] * D0["C"][h] / (1 + P["tau_v"])
            fd += sp * (1 - mu)
            imp += (sp * mu).sum()
        fdG = P["g_pur"] * D0["Gpur"]
        fd += fdG * (1 - P["mu_g"])
        for key, val in [("firm", D0["INV"].sum()), ("hous", D0["Hs"].sum()),
                         ("gov", D0["INVG"]), ("ener", D0["INVE"])]:
            keq = P["k_eq"][key]; mueq = P["mu_eq"][key]
            fd[I] += keq * val * (1 - mueq)
            fd[C] += (1 - keq) * val * (1 - P["mu_st"])
        fd += D0["X"]
        return fd, imp

    def _leontief(self, fd, cap, capE, theta=None):
        """Production = min(capacité, demande) avec importations résiduelles, et délestage
        électrique qui réduit la capacité des autres branches."""
        Ad = self.P["Ad"]
        theta = self.P["theta_E"] if theta is None else theta
        Y = np.minimum(np.linalg.solve(np.eye(NB) - Ad, fd), cap)
        sE = 1.0
        for _ in range(200):
            capeff = cap * (1 - theta * (1 - sE))
            D = Ad @ Y + fd
            Ynew = np.minimum(D, capeff)
            DE = D[E]
            Ynew[E] = min(DE, capE)
            sE_new = Ynew[E] / DE if DE > 0 else 1.0
            if np.max(np.abs(Ynew - Y)) < 1e-10 and abs(sE_new - sE) < 1e-10:
                Y = Ynew; sE = sE_new
                break
            Y = 0.5 * Y + 0.5 * Ynew
            sE = 0.5 * sE + 0.5 * sE_new
        D = Ad @ Y + fd
        return Y, D, sE

    def _calibrer(self):
        """Exécute la période initiale avec les dépenses imposées et cale les paramètres
        de comportement pour que les fonctions reproduisent ces dépenses."""
        P, s, lag = self.P, self.s, self.lag
        D0 = self.D0
        C_tot0 = float(D0["C"].sum())
        # première passe : flux avec dépenses imposées
        for it in range(8):
            fl = self._flux(imposer=D0, mise_a_jour=False)
            Yc = fl["Y"]
            # coefficient de capital tel que l'investissement initial fasse croître le capital au rythme g_ss
            P["v"][MARCH] = (D0["INV"][MARCH] / s["p"][MARCH] * P["u0"][MARCH]
                             / ((P["delta"][MARCH] + P["g_ss"]) * Yc[MARCH]))
            s["K"][MARCH] = P["v"][MARCH] * Yc[MARCH] / P["u0"][MARCH]
            s["K"][A] = P["v"][A] * Yc[A]
            DmA = fl["shortA"] * Yc[A]
            self._caler_agri(0.85 * DmA, fl["WA_base"])
            P["chi_A"] = D0["X"][A] / (0.85 * DmA)
            # recettes diverses calées pour reproduire le déficit budgétaire 2024
            P["other_rev"] += (fl["DEF"] - dv("deficit")) / fl["GDP"]
            # dividendes : l'autofinancement laisse un besoin de financement égal à g_n × dette
            th = np.full(NB, P["theta_d"])
            for j in [A, I, C, S, O, M]:
                debt_j = s["L"][j] + s["e"] * s["LFX"][j]
                GIF_T = fl["INV"][j] + fl["dDepF"][j] - P["g_n"] * debt_j - (fl["FDI"] if j == I else 0.0)
                base = fl["NP"][j] - fl["Tc"][j]
                if base > 0:
                    th[j] = 1 - (GIF_T - fl["DEP"][j]) / base
            th[E] = 0.0
            P["theta_dv"] = np.clip(th, 0.05, 0.95)
            lag["YD"] = fl["YD"].copy()
            # partage de la consommation entre groupes de ménages : les ménages modestes et informels (H2)
            # consomment c_h2 de leur propre revenu disponible ; les salariés (H1) le reste de la consommation
            # observée. Sans cela, la part fixe de 43,7 % laissait à H2 une épargne de 22 % de son revenu.
            if P.get("c_h2") is not None:
                C2 = P["c_h2"] * float(fl["YD"][1])
                D0["C"] = np.array([C_tot0 - C2, C2])
            lag["VAF"] = fl["VAF"].copy()
            lag["GIF"] = fl["GIF"].copy()
            lag["pi_s"] = fl["pi_s"].copy()
            lag["dsr"] = fl["dsr"].copy()
            lag["dsr_agg"] = fl["dsr_agg"]
            lag["SC"] = fl["SC"]
            lag["unemp"] = fl["unemp"]
            lag["U"] = fl["U"]
            lag["lamF"] = fl["lamF"]
            lag["lam"] = fl["lam_eff"]
            lag["remit2"] = fl["remit2"]
            lag["GDP"] = fl["GDP"]
            lag["M_ann"] = fl["M_cif"] / s["e"]
            lag["TB"] = fl["TB"]
            lag["cover"] = s["Res"] / (lag["M_ann"] / 12)
            lag["CAR"] = fl["CAR"]
            P["CAR_div0"] = fl["CAR"]          # ratio fonds propres / crédits de 2024, base de la règle de dividendes
            lag["extd"] = fl["extd"]
            lag["debt"] = fl["debt_pub"]
            lag["DE_TWh"] = fl["DE_TWh"]
            lag["wbar"] = fl["wbar"]
            lag["X"] = fl["Xr"].copy()
            lag["Y"] = fl["Y"].copy()
            lag["u_util"] = fl["u_util"].copy()
            lag["shortA"] = fl["shortA"]
            lag["GDPr"] = fl["GDP"]
        # --- calage des comportements
        W1 = s["Dep1"] + s.get("Cash1", 0.0) + s["B1"] + s["p_land"] * s["Land_H"] - s["Mort"] - s["CC1"]
        W2 = s["Dep2"] + s.get("Cash2", 0.0) + s["e"] * s["FX2"]
        # crédit à la consommation : encours cible proportionnel au revenu disponible des salariés
        P["kappa_cc"] = s["CC1"] / lag["YD"][0]
        # crédit immobilier : amortissement calé sur la croissance initiale observée de l'encours (mort_g0)
        P["am"] = float(np.clip((P["phi_m"] * D0["Hs"][0] - P["mort_g0"] * s["Mort"]) / s["Mort"], 0.03, 0.20))
        # crédit de gestion : encours proportionnel au chiffre d'affaires nominal de chaque branche
        P["cg"] = s["CG"] / np.maximum(s["p"] * s["Y"], 1e-9)
        P["CG0"] = s["CG"].copy()
        P["alpha1"] = np.array([(D0["C"][0] - P["alpha2"][0] * W1 - P["alpha_eq"] * s["p_eq"] * s["N_H"]) / lag["YD"][0],
                                (D0["C"][1] - P["alpha2"][1] * W2) / lag["YD"][1]])
        P["h1"] = D0["Hs"][0] / lag["YD"][0]
        # Bourse : bénéfices des sociétés cotées = parts fixes des bénéfices nets des entreprises privées et des
        # banques, calées sur 2024 ; lissés (publication annuelle), partant du niveau de 2023 (−13,3 %)
        bF, bB = dv("benefices_cotees")
        P["sL_F"] = bF / max(fl["NPF_priv"], 1e-9)
        P["sL_B"] = bB / max(fl["PNb"], 1e-9)
        s["E_Ls"] = (bF + bB) / 1.133
        s["E_ms"] = P["sL_F"] * fl["NPF_priv"] + P["sL_B"] * fl["PNb"]
        s["sc_E"] = None
        s["TRI"] = P["tunindex0"]
        P["E_L_min"] = 0.1 * s["E_Ls"]
        P["PER0"] = s["p_eq"] * s["N_eq"] / s["E_Ls"]
        P["eq_iB0"] = s["iB"]; P["eq_u0"] = fl["unemp"]; P["eq_prem0"] = s["prem"]
        P["eq_iss0"] = dv("levees_actions") / fl["GDP"]
        P["eq_payout"] = dv("dividendes_cotees") / (bF + bB)
        P["tunindex_obs"] = list(dv("tunindex_trim")); P["benef_obs"] = list(dv("benefices_cotees_serie"))
        # profils de Minsky : écart type calé sur le taux de créances classées des entreprises privées
        lo, hi = 0.05, 4.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if minsky_parts(fl["MK"], mid, P["minsky_mat"])[2] < dv("creances_classees_privees"):
                lo = mid
            else:
                hi = mid
        P["minsky_sigma"] = 0.5 * (lo + hi)
        s["cr_tr"] = fl["cr_ratio"]
        s["ccyb"] = 0.0; s["jub_fait"] = 0.0; s["jub_debut"] = -1.0; s["u_lis"] = fl["unemp"]
        P["h2"] = max(0.0, (D0["Hs"][1] - P["h_rem"] * lag["remit2"]) / (lag["YD"][1] - lag["remit2"]))
        hp = HY["fbcf_entreprises_publiques"]
        INVpub0 = np.array([0.0, hp["industrie"], 0.0, hp["btp"], hp["services"], hp["petrole"], hp["mines"]])
        th = P["theta_pub"]
        INVpriv0 = D0["INV"] - INVpub0; INVpriv0[I] -= P["fdi"] * lag["GDP"]; INVpriv0[E] = 0.0
        VAFp = (1 - th) * lag["VAF"]
        P["kbar"] = np.where(VAFp > 0, INVpriv0 / np.maximum(VAFp, 1e-9), 0)
        P["kbar"][A] = D0["INV"][A] / lag["VAF"][A]
        P["kbar"][O] = D0["INV"][O] / lag["VAF"][O]; P["kbar"][M] = D0["INV"][M] / lag["VAF"][M]
        P["kpub"] = np.where(th * lag["VAF"] > 0, INVpub0 / np.maximum(th * lag["VAF"], 1e-9), 0)
        s["INVp"] = INVpriv0.copy()
        s["YDp"] = None                      # revenu permanent, initialisé au premier pas
        P["pi0"] = lag["pi_s"].copy()
        P["dsr0"] = lag["dsr"].copy()
        P["dsr_agg0"] = lag["dsr_agg"]
        P["lam0"] = lag["lam"]
        P["lamF0"] = lag["lamF"]
        P["u_ref"] = lag["unemp"]
        P["rDreal0"] = s["iD"] - P["pi_T"]
        P["xI"] = D0["X"][I]
        P["xS"] = D0["X"][S]
        P["Y0M"] = float(D0["X"][M] + P["Ad"][M, I] * lag["Y"][I])
        P["Gr0"] = D0["Gpur"] / s["NG"]
        P["Rem0"] = dv("transferts_bdp")
        P["r_rem"] = P["Rem0"] / (P["Migr0"] * 1.0)
        P["SB0"] = None
        lag["infl"] = P["pi_T"]
        lag["C"] = D0["C"].copy()
        self.s["C"] = D0["C"].copy()
        self.P["GDP0"] = lag["GDP"]
        # billets qui remplacent le crédit par chèque post-daté après la réforme (loi 41-2024) : le crédit fournisseur
        # que les entreprises ne perdent pas (1 − tc_F_net) et le crédit aux ménages non remplacé par un autre crédit
        # (1 − tc_repl) doivent désormais être préfinancés en liquide ; en part du PIB de 2024
        self.P["k_cheq"] = (dv("credit_cheque_entreprises") * (1 - P["tc_F_net"])
                            + dv("credit_cheque_menages") * (1 - P["tc_repl"])) / lag["GDP"]
        P["va0"] = (fl["VAprod"] + fl["margin"]) / np.maximum(fl["Y"], 1e-9)
        self.P["GDPr_scale"] = lag["GDP"] / (float(P["va0"] @ lag["Y"]) + s["NG"] * s["wG"])
        self.P["calibre"] = True
        P["fe_ref"] = dict(wA=float(s["w"][A]), e=float(s["e"]), pwA=float(s["pw"][A]), prem=float(s["prem"]),
                           pA=float(s["p"][A]), padm=float(s["p_adm"]), cov=float(lag["cover"]))
        s["fe_K"] = 1.0; s["fe_padm"] = 1.0; s["fe_padmC"] = 1.0; s["fe_d"] = P["fe_d0"]
        P["imp_ref"] = dict(p_imp=(s["e"] * s["pw"] * (1 + P["tau_m"])).tolist(),
                            pu=np.where(np.arange(NB) == E, s["p_adm"], s["p"]).tolist())
        s["p_impC"] = s["e"] * s["pw"] * (1 + P["tau_m"])
        # passe finale : on vérifie que les fonctions comportementales reproduisent le point initial
        self.init_flux = self._flux(imposer=None, mise_a_jour=False)
        P["Px0"] = self.init_flux["Px"]
        P["ToT0"] = self.init_flux["Px"] / self.init_flux["Pm"]
        self.init_flux = self._flux(imposer=None, mise_a_jour=False)
        c0 = self.init_flux["cpi"]
        # historique de l'IPC sur 4 trimestres, cohérent avec une inflation passée égale à la cible
        lag["cpi_hist"] = [c0 * (1 + P["infl0"]) ** (-k / 4) for k in (4, 3, 2, 1, 0)]
        lag["infl"] = P["infl0"]
        lag["cpi"] = c0
        P["loy_ref"] = dict(cpi=float(c0), pl=float(s["p_land"]), mg=float(s["Mort"] / lag["GDP"]),
                            wbar=float(self.init_flux["wbar"]), iM=float(s["iL"]) + 0.005)
        s["loyer"] = 1.0; s["loyer_ins"] = 1.0

    def _bourse(self, fl, x, an, dt, NPF_priv, PNb, iB, unemp, prem, GDP, cpi, EQI, INV):
        """Bourse de Tunis (BVMT) : bénéfices des sociétés cotées, valeur fondamentale, cours, détenteurs.
        Le TUNINDEX est un indice de rentabilité (dividendes réinvestis) : il croît comme les cours plus le
        rendement en dividendes ; la capitalisation suit les cours et les émissions nouvelles."""
        P, s, lag = self.P, self.s, self.lag
        M2_new = fl["MON"]["M2"]
        if lag.get("M2") is not None and dt > 0:
            liq_brut = (M2_new / lag["M2"] - 1) / dt - (GDP / lag["GDP"] - 1) / dt   # croissance de M2 − PIB nominal
            s["liq"] = s["liq"] + dt * P["eq_beta_liq"] * (liq_brut - s["liq"])
        lag["M2"] = M2_new
        p_old = s["p_eq"]
        MC_old = p_old * s["N_eq"]
        rdt = P["eq_payout"] * s["E_Ls"] / MC_old                  # rendement en dividendes (annuel)
        k_obs = int(round((an - P["an0"]) / P["dt"]))
        obs = P["tunindex_obs"]
        passe = k_obs < len(obs) and x.get("bourse_observee", 1.0) > 0
        # bénéfices des sociétés cotées : observés jusqu'en 2026, puis évolution de ceux du modèle (entreprises
        # privées et banques), raccordée au dernier niveau observé
        E_mod = max(P["sL_F"] * NPF_priv + P["sL_B"] * max(PNb, 0.0), P["E_L_min"])
        s["E_ms"] = s["E_ms"] + dt * P["eq_beta_E"] * (E_mod - s["E_ms"])
        if k_obs == len(obs) - 4:          # début 2026 : raccord des bénéfices du modèle au niveau observé
            s["sc_E"] = s["E_Ls"] / max(s["E_ms"], 1e-9)
        if passe:
            serie = P["benef_obs"]
            E_L = serie[min(int(np.floor(an + 1e-9)) - P["an0"], len(serie) - 1)]
        else:
            E_L = (s["sc_E"] if s.get("sc_E") is not None else 1.0) * E_mod
        s["E_Ls"] = s["E_Ls"] + dt * P["eq_beta_E"] * (E_L - s["E_Ls"])
        # rendement exigé : écart à 2024 du taux des bons du Trésor et de la prime de risque actions
        dk = ((iB - P["eq_iB0"]) + P["eq_au"] * (unemp - P["eq_u0"]) + P["eq_apar"] * (prem - P["eq_prem0"])
              - P["eq_aliq"] * s["liq"] + x.get("erp_add", 0.0))
        PER_f = x.get("per_long", P["PER_long"]) * np.exp(-P["per_ak"] * dk)   # PER fondamental
        MC_f = PER_f * s["E_Ls"]                                                  # capitalisation fondamentale
        if passe:
            # passé (2024-2026) : l'indice observé est imposé ; l'écart à la valeur fondamentale mesure
            # l'euphorie (ou la décote) du marché
            I_prev = obs[k_obs - 1] if k_obs > 0 else P["tunindex0"]
            s["p_eq"] = p_old * (obs[k_obs] / I_prev) / (1 + dt * rdt)
            s["TRI"] = obs[k_obs]
            s["G_eq"] = float(np.log(s["p_eq"] * s["N_eq"] / MC_f))
        else:
            # avenir : l'euphorie se résorbe (demi-vie eq_demi_vie), les cours rejoignent la valeur fondamentale
            s["G_eq"] = s["G_eq"] * 0.5 ** (dt / max(x.get("eq_demi_vie", P["eq_demi_vie"]), 0.1))
            cible = MC_f * np.exp(s["G_eq"]) / s["N_eq"]
            s["p_eq"] = float(np.exp(np.log(p_old) + dt * P["eq_lambda"] * (np.log(cible) - np.log(p_old))))
            s["TRI"] = s["TRI"] * (s["p_eq"] / p_old) * (1 + dt * rdt)
        # les titres émis s'ajoutent au portefeuille des ménages (souscrits sur leurs dépôts)
        s["N_eq"] = s["N_eq"] + dt * EQI / p_old
        s["N_H"] = s["N_H"] + dt * EQI / p_old
        MC = s["p_eq"] * s["N_eq"]
        inv_priv = float(np.maximum(INV[[A, I, C, S]], 0.0).sum())
        fl["BVMT"] = dict(
            tunindex=s["TRI"], tunindex_reel=s["TRI"] / cpi, cours=s["p_eq"],
            cap=MC, cap_pib=MC / max(GDP, 1e-9), per=MC / s["E_Ls"], per_fond=PER_f,
            euphorie=s["G_eq"], benefices=s["E_Ls"], dividendes=P["eq_payout"] * s["E_Ls"],
            rendement=P["eq_payout"] * s["E_Ls"] / MC,
            levees=EQI, part_invest=EQI / max(inv_priv, 1e-9),
            portefeuille_menages=s["p_eq"] * s["N_H"], portefeuille_etrangers=s["p_eq"] * s["N_RoW"],
            portefeuille_etat=s["p_eq"] * (s["N_eq"] - s["N_H"] - s["N_RoW"]),
            plus_values_menages=s["N_H"] * (s["p_eq"] - p_old) / max(dt, 1e-9),
            effet_richesse=P["alpha_eq"] * s["p_eq"] * s["N_H"],
            effet_richesse_variation=P["alpha_eq"] * (s["p_eq"] - 1.0) * s["N_H"],
            liquidite=s["liq"], dk=dk, dk_taux=iB - P["eq_iB0"], dk_chomage=P["eq_au"] * (unemp - P["eq_u0"]),
            dk_change=P["eq_apar"] * (prem - P["eq_prem0"]), dk_liquidite=-P["eq_aliq"] * s["liq"])

    # ---------------------------------------------------------------------------------
    # 3.2 Un pas de temps
    # ---------------------------------------------------------------------------------
    def pas(self):
        fl = self._flux(imposer=None, mise_a_jour=True)
        self.hist.append(fl)
        return fl

    def _mig(self, an):
        """Stock de migrants subsahariens en situation irrégulière (millions), en escalier annuel."""
        P = self.P
        v = 0.0
        for a_k, v_k in zip(P.get("mig_an", []), P.get("mig_v", [])):
            if an >= a_k - 1e-9:
                v = v_k
        return v

    def _filieres(self, x, e, prem, w, cal):
        """Filières agricoles et agroalimentaires encadrées (identique en JavaScript)."""
        P, s, lag = self.P, self.s, self.lag
        dt = P["dt"]
        R = P.get("fe_ref")
        if not cal or R is None or "fe_K" not in s:
            return dict(prime=0.0, s=P.get("pen_cal", 0.0), d=P.get("fe_d0", 0.0), marge=P.get("fe_m0", 0.0),
                        K_new=s.get("fe_K", 1.0), padm_new=s.get("fe_padm", 1.0), padmC_new=s.get("fe_padmC", 1.0))
        K = s["fe_K"]
        # coût de revient (indice 2024 = 1) : travail, aliments et intrants importés (au change officiel et, pour la part
        # achetée hors circuit, à la prime parallèle), intrants nationaux
        c = (P["fe_lw"] * w[A] / R["wA"] + P["fe_lf"] * e * s["pw"][A] * (1 + prem) / (R["e"] * R["pwA"] * (1 + R["prem"]))
             + P["fe_ld"] * s["p"][A] / R["pA"])
        marge = s["fe_padm"] * (1 + P["fe_m0"]) / c - 1
        # détournement hors circuit : quand le prix libre s'écarte du prix administré à la consommation
        r_lib = (s["p"][A] / R["pA"]) * (1 + lag.get("fe_prime", 0.0)) / s["fe_padmC"]
        d_cible = float(np.clip(P["fe_d0"] + P["fe_phid"] * (r_lib - 1) * x.get("fe_contrebande", 1.0), 0.0, 0.8))
        d0 = s.get("fe_d", P["fe_d0"])
        d = d0 + dt * (d_cible - d0)
        sig = P["fe_sig0"] * K * (1 - d) / (1 - P["fe_d0"])
        f0 = 1 - P["pen_cal"] / (1 - P["fe_sig0"])
        # enveloppe budgétaire fixe : quantité subventionnée par habitant = enveloppe / (coût mondial en dinars − prix
        # administré), rapportée à celle d'une année de référence (2024 par défaut, où le prix administré couvre fe_couv
        # du coût). Elle joue avec fe_lag trimestres de décalage (importations commandées sur le budget précédent, stocks).
        a_c = P.get("fe_couv", 0.6)
        n_l = int(P.get("fe_lag", 4))
        env = x.get("fe_enveloppe")
        cur = None if env is None else [float(env), float(e * s["pw"][A] / (R["e"] * R["pwA"])), float(s["fe_padmC"]), float(s["Pop"])]
        h_q = s.get("fe_qq", []) + [cur]
        ref = s.get("fe_qref") or [P.get("fe_env_ref", 3.601), 1.0, 1.0, P["Pop0"]]
        ic = 1.0
        if len(h_q) > n_l and h_q[-1 - n_l] is not None:
            v = h_q[-1 - n_l]
            q = v[0] / max(v[1] - a_c * v[2] * ref[1] / ref[2], 0.05 * ref[1]) / v[3]
            ic = q / (ref[0] / (ref[1] * (1 - a_c)) / ref[3])
        f = float(np.clip((f0 + P["fe_af"] * (lag["cover"] - R["cov"])) * x.get("fe_import", 1.0) * ic, 0.0, 1.0))
        s_fe = float(np.clip((1 - sig) * (1 - f), 0.0, 0.9))
        prime = P["fe_eta"] * (s_fe - P["pen_cal"])
        lag["fe_prime"] = prime
        ecart = marge - P["fe_m0"]
        bas = min(ecart + P["fe_tol"], 0.0); haut = max(ecart - P["fe_tol"], 0.0)
        K_new = K + dt * (P["fe_kdn"] * bas * K + P["fe_kup"] * haut * (1 - K) - P["fe_d_tend"] * K)
        K_new = max(K_new, 0.3)
        g_pol = x.get("fe_pol", 0.0) * P["fe_kpol"] * max(0.0, P["fe_m0"] - marge)
        padm_new = s["fe_padm"] * (1 + dt * (x.get("g_padm", 0.0) + g_pol))
        padmC_new = s["fe_padmC"] * (1 + dt * x.get("dist_g_enc", P["dist"]["g_enc"] if "dist" in P else 0.02))
        return dict(prime=prime, s=s_fe, d=d, marge=marge, K_new=K_new, padm_new=padm_new, padmC_new=padmC_new, g_pol=g_pol,
                    q=cur, ic=ic)

    def _acces_logement(self, iM, wbar, p_land):
        """Coût d'accès à la propriété (2024 = 1) : prix en années de salaire, mensualité d'un crédit sur 15 ans
        rapportée au salaire."""
        R = self.P.get("loy_ref")
        if R is None:
            return dict(prix_revenu=1.0, mensualite_salaire=1.0)
        ann = lambda i: i / (1 - (1 + i) ** -15)
        pr = (p_land / R["pl"]) / max(wbar / R["wbar"], 1e-9)
        return dict(prix_revenu=pr, mensualite_salaire=pr * ann(iM) / ann(R["iM"]))

    def _carburant(self, x, e, prem, cal):
        """Part de contrebande dans les carburants : monte quand le prix à la pompe dépasse celui du carburant passé en
        fraude (prix algérien ou libyen converti au taux parallèle)."""
        P, s = self.P, self.s
        R = P.get("fe_ref")
        if not cal or R is None:
            return P.get("cf0", 0.0)
        r = (s["p_adm"] / R["padm"]) / ((e * (1 + prem)) / (R["e"] * (1 + R["prem"])))
        return float(np.clip(P["cf0"] * r ** P["cf_eps"] * x.get("ctr_carburant", 1.0), 0.0, 0.6))

    def simuler(self):
        P = self.P
        n = int(round((P["an1"] - P["an0"]) / P["dt"]))
        for _ in range(n):
            self.pas()
        return self.hist

    # ---------------------------------------------------------------------------------
    # 3.3 Le cœur : calcul des flux d'une période, puis mise à jour des stocks
    # ---------------------------------------------------------------------------------
    def _flux(self, imposer=None, mise_a_jour=True):
        P, s, lag = self.P, self.s, self.lag
        dt = P["dt"] if mise_a_jour else 0.0
        an = s["t"]
        x = self.exo(an + 1e-9 if getattr(self.exo, "trimestriel", False) else int(np.floor(an + 1e-9)))
        if mise_a_jour and "cr_tr" in s:
            x = self._regles(dict(x), an)
        # stabilisation après un défaut : programme avec le FMI et les bailleurs, resserrement monétaire
        t_def = s.get("def_t", -1.0)
        if t_def >= P["stab_lag"] and t_def < P["stab_lag"] + P["stab_dur"]:
            x = dict(x)
            x["conc"] = x.get("conc", 0.0) + P["stab_conc"]
            x["i_cb_add"] = x.get("i_cb_add", 0.0) + P["stab_i"]
            x["fin_bct"] = 0.0; x["fin_bct_add"] = 0.0
        Ad = P["Ad"]
        cal = P.get("calibre", False)
        # fiscalité : taux effectifs à partir des taux légaux (programme d'ensemble, curseurs) ; identiques aux
        # taux calibrés quand les taux légaux sont ceux de 2026
        tv = P["tau_v"] * (1 + P["fisc_ptva"] * (x.get("tva_n", P["fisc_tva"]) / P["fisc_tva"] - 1))
        tw = P["tau_w"] * (1 + P["fisc_pir"] * (x.get("ir_max", P["fisc_ir"]) / P["fisc_ir"] - 1))
        tcorp = P["tau_c"] * (1 + P["fisc_pis"] * (x.get("is_max", P["fisc_is"]) / P["fisc_is"] - 1))
        tsc0 = P["tau_sc"] + x.get("dcnss", 0.0)
        pnew = x.get("part_new", 0.0)
        tsc = tsc0 * (1 - pnew) + min(x.get("cnss_new", 1.0), tsc0) * pnew

        # -------------------- 1. Environnement mondial
        oil = x.get("oil_g", 0.0)                        # hausse des produits pétroliers au-delà de l'inflation
        pw = s["pw"] * (1 + dt * (x["pi_w"] + np.array([x["food_prem"], 0, oil, 0, 0, oil, 0])))
        pwx = s["pwx"] * (1 + dt * (x["pi_w"] + x["xprem"] + np.array([0, 0, oil, 0, 0, oil, 0])))
        pw_m = s["pw_m"] * (1 + dt * x["pi_w"])
        Yw = s["Yw"] * (1 + dt * x["g_w"])
        wEU = s["wEU"] * (1 + dt * (x["pi_w"] + 0.01))
        t_rel = an + dt - P["an0"]
        # niveau cumulé des prix mondiaux (corrigé en décembre 2026 : (1 + pi_w) ** t_rel appliquait l'inflation mondiale
        # de l'année en cours à toute la période écoulée, ce qui gonflait la facture de gaz dès que pi_w variait : 2021-2024)
        lpw = s.get("lpw", 0.0) + dt * float(np.log1p(x["pi_w"]))
        s["lpw"] = lpw
        pw_gas = x["gas_idx"] * (1 - x.get("gas_disc", 0.0)) * float(np.exp(lpw))   # gas_disc : GNL à Bizerte
        pw_carb = x.get("carb_idx", x["gas_idx"]) * float(np.exp(lpw))              # produits raffinés importés
        # surestaries des pétroliers : impayés de l'énergie au trimestre précédent
        sur_E = (P.get("sur_E_max", 0.0) * min(1.0, lag.get("sub_gap", 0.0) / P.get("sur_gap", 0.3))) if cal else 0.0
        pw_carb = pw_carb * (1 + sur_E)
        s_imp = min(0.95, P["s_imp0"] * (1 + P["g_sdg"]) ** t_rel)   # déclin du gaz national
        s_imp_c = s_imp                                               # produits raffinés (la STIR décline aussi)
        if x.get("etap_gaz", 0.0) > 0:
            s_imp = s_imp * (1 - x["etap_gaz"])                        # relance de l'ETAP : plus de gaz national

        # -------------------- 2. Productivité, salaires (Phillips à la Keen)
        a = s["a"] * (1 + dt * (P["g_a"] + x.get("g_a_add", 0.0)))
        # pression urbaine (module régional, période précédente) : la congestion des transports et de la logistique
        # pèse sur la productivité de l'industrie, du BTP et des services ; la décongestion la relève
        # le réseau de transport (rail, RFR, axes est-ouest, ports : indice logistique) élargit la capacité d'accueil
        cong = lag.get("cong", 0.0) - P["cong_cap"] * x.get("logist", 0.0)
        dcong = cong - s.get("cong_app", 0.0)
        if dcong != 0.0:
            for j in (I, C, S):
                a[j] *= 1 - P["cong_ka"] * dcong
        XFE = P["ide_kx"] * s.get("KFE", 0.0)               # exportations des usines étrangères nouvelles (prix 2024)
        if XFE != 0.0:
            a[I] *= 1 + dt * P["ide_spill"] * XFE / max(lag["Y"][I], 1e-9)   # diffusion vers l'industrie
        aI = s["aI"] * (1 + dt * P["g_aI"])
        lam = min(lag["lam"], 0.97)
        if cal:
            Phi = P["phi1"] * (1 / (1 - lam) ** 2 - 1 / (1 - P["lam0"]) ** 2)
        else:
            Phi = 0.0
        # Phillips (1958) : la variation du taux d'emploi s'ajoute à son niveau
        dlam = (lag["lam"] - lag["lam_prev"]) / dt if (cal and lag.get("lam_prev") is not None and dt > 0) else 0.0
        g_w_nom = P["theta_a"] * P["g_a"] + Phi + P["phi_dlam"] * dlam + P["gamma"] * lag["infl"] \
            + (1 - P["gamma"]) * P["pi_T"]
        g_w_nom = np.clip(g_w_nom, -0.10, 0.40)
        w = s["w"] * (1 + dt * g_w_nom)
        # salaires publics : négociés, indexés pour moitié sur l'inflation passée, pour moitié sur la cible
        wG = s["wG"] * (1 + dt * (P["gammaG"] * lag["infl"] + (1 - P["gammaG"]) * P["pi_T"]))

        # -------------------- 3. Taux de change, prime parallèle, taux d'intérêt
        cover = lag["cover"]
        # la banque centrale laisse filer le dinar quand elle perd des réserves, mais accumule
        # des réserves sans laisser le dinar s'apprécier tant que la couverture reste < cov_hi
        e_hat = (P["ke1"] * max(0.0, -lag["dRes"]) / max(lag["M_ann"], 1e-6)
                 - P.get("ke_app", 0.10) * max(0.0, cover - P["cov_hi"]) / P["cov_hi"]
                 + P["ke2"] * (lag["infl"] - x["pi_w"])
                 + P["ke3"] * max(0.0, 1 - cover / P["cover_floor"])
                 # glissement décidé par la BCT (politique de change) et pression du déficit commercial
                 + x.get("glissement", 0.0)
                 + P.get("ke4", 0.0) * max(0.0, -lag["TB"] / max(lag["GDP"], 1e-9) - P.get("tb_ref", 0.10)))
        # politique de change du programme : au-delà de 4 mois d'importations de réserves, la BCT laisse le dinar
        # s'apprécier au lieu d'accumuler des réserves (dans la référence, l'appréciation n'est permise qu'au-delà de
        # cov_hi = 6 mois)
        e_hat -= x.get("app_change", 0.0) * max(0.0, cover - 4.0) / 4.0
        e_hat = float(np.clip(e_hat, -0.10, 0.60))
        e = s["e"] * (1 + dt * e_hat) * (1 + x.get("deval", 0.0))   # dévaluation ponctuelle (scénario)
        if "e_obs" in x:                     # taux de change imposé (test sur le passé, retro_2015.py)
            e = float(x["e_obs"])
        prem_T = P["pr0"] + P["pr1"] * max(0.0, 1 - cover / 4.0) + P["pr2"] * lag["gap_inf"]
        prem = float(np.clip(s["prem"] + dt * P["beta_pr"] * (prem_T - s["prem"]), 0.0, 1.5))

        # taux directeur : décisions de la BCT jusqu'à la dernière connue, puis règle de Taylor lissée (ajoutée en
        # décembre 2026 : avec une inflation ramenée vers 5 %, un taux figé à 7 % donnerait des taux réels trop hauts)
        if P.get("taylor_on", 0.0) > 0 and an >= P["taylor_debut"] - 1e-9:
            # taux neutre (r_star + pi_cible) plus une réaction partielle à l'écart d'inflation : la BCT réagit moins
            # que un pour un (2023 : 8 % pour 9,3 % d'inflation ; 2025 : 7-7,5 % pour 5,3 %)
            i_T = max(P["i_plancher"], P["r_star"] + P["pi_cible"] + P["phi_pi"] * (lag["infl"] - P["pi_cible"]))
            i_base = s["i_base"] + dt * P["beta_i"] * (i_T - s["i_base"])
        else:
            i_base = taux_bct(P, an)
        i_cb = max(0.0, i_base + x.get("i_cb_add", 0.0))
        spreadL = P["sL0"] + P["sL1"] * (lag["dsr_agg"] - P.get("dsr_agg0", lag["dsr_agg"])) * 10 \
            + x["credit_relax"] - P["tit_s"] * x.get("tit_add", 0.0)
        spreadL = max(0.005, spreadL)
        iL_new = i_cb + spreadL
        iL = s["iL"] + dt / P["mat_L"] * (iL_new - s["iL"])
        iD = max(0.0, s["iD"] + dt / P["mat_D"] * (max(0.0, i_cb - P["mD"]) - s["iD"]))
        iB_new = (i_cb + P["sB0"] + P["sB1"] * max(0.0, lag["debt"] - P["dB0"])
                  + P["s_ep"] * max(0.0, s.get("ep_ratio", 0.0) - P.get("ep0", 1.0)))   # risque des entreprises publiques
        iB = s["iB"] + dt / P["mat_B"] * (iB_new - s["iB"])
        risk_brut = (P["rk0"] + x.get("risk_add", 0.0) + P["rk1"] * max(0.0, lag["extd"] - P["xd0"]) ** 2
                     + P["rk2"] * max(0.0, 1 - cover / 3.0))
        # mémoire du risque : l'excès de prime d'une crise ne s'efface que lentement
        risk = max(risk_brut, P["rk0"] + s.get("risk_m", 0.0))
        avail = 1.0 / (1.0 + np.exp(min(50.0, P["av1"] * (risk - P["av0"]))))
        # défaut souverain sur la dette extérieure : marchés fermés et réserves critiques, def_q trimestres de suite
        DEF_CATS = ("marche", "bil", "afrex")
        def_t = s.get("def_t", -1.0)
        if mise_a_jour and def_t < 0 and "leg_rs" in s:
            s["def_n"] = s["def_n"] + 1 if (avail < P["def_av"] and cover < P["def_cov"]) else 0.0
            if s["def_n"] >= P["def_q"]:
                def_t = 0.0
                s["def_t"] = 0.0
                dec = 0.0
                for k, tr_ in enumerate(self.tranches):
                    if tr_["cat"] in DEF_CATS:
                        dec += P["def_h"] * s["FXL"][k]
                        s["FXL"][k] *= 1 - P["def_h"]
                        s["leg_rs"][k] = 1.0
                dec += P["def_h"] * s["FXG"]
                s["FXG"] *= 1 - P["def_h"]
                s["def_dec"] = e * dec
        en_defaut = def_t >= 0
        susp = en_defaut and def_t < P["def_susp"]          # arriérés : service suspendu, intérêts capitalisés
        if en_defaut:                                         # exclusion des marchés puis retour progressif
            avail *= float(np.clip((def_t - P["def_excl"]) / P["def_reent"], 0.0, 1.0))
        iFXG = s["iFXG"] + dt / P["mat_FX"] * (x["r_w"] + P["k_risk_new"] * risk - s["iFXG"])
        # dette extérieure existante : principal contractuel de l'année et intérêts (part variable indexée) ;
        # tranches restructurées : rien pendant la suspension, puis amortissement linéaire sur def_mat ans
        an_c = int(np.floor(an + 1e-9))
        leg_rs = s.get("leg_rs", np.zeros(len(self.tranches)))
        P_leg = np.array([(0.0 if susp else s["FXL"][k] / P["def_mat"]) if leg_rs[k] > 0 else
                          min(t["ech"].get(an_c, 0.0), s["FXL"][k] / max(dt, 0.25)) for k, t in enumerate(self.tranches)])
        taux_leg = np.array([t["taux"] + t["var"] * (x["r_w"] - 0.040) for t in self.tranches])
        k_susp = leg_rs * (1.0 if susp else 0.0)              # tranches dont les intérêts sont capitalisés
        AMORT_L = e * float(P_leg.sum())
        INT_L = e * float((taux_leg * (1 - k_susp)) @ s["FXL"])
        kG = 0.0 if susp else 1.0                             # nouveaux emprunts de marché : même suspension
        INT_FXG = kG * iFXG * e * s["FXG"]
        iFXF = s["iFXF"] + dt / P["mat_FX"] * (x["r_w"] + risk + 0.01 - s["iFXF"])
        iM = iL + 0.005

        # -------------------- 4. Prix (coût unitaire × marge, ajustement progressif)
        p = s["p"].copy()
        p_adm = s["p_adm"] * (1 + dt * (x["g_adm"] + P["k_tarif"] * lag.get("sub_gap", 0.0)))
        pu = p.copy(); pu[E] = p_adm                # prix payés par les utilisateurs
        # énergie importée par unité d'énergie produite : gaz (selon la part des centrales au gaz) et produits
        # raffinés (selon la demande d'énergie, indépendante du parc électrique)
        wc = P.get("w_carb", 0.0)
        gas_unit = P["g_int"] * e * ((1 - wc) * lag["gas_share"] * s_imp * pw_gas
                                     + wc * P["gas_share0"] * s_imp_c * pw_carb)
        # le coût des intrants importés inclut la prime payée sur la part achetée au marché parallèle
        uc = Ad.T @ pu + P["m_int"] * e * pw_m * (1 + P["tau_m"]) * (1 + lag.get("part_par_F", 0.0) * prem) \
            + (1 + tsc) * w / a
        uc[E] += gas_unit * 1.0
        mu = P["mu0"] + P["mu1"] * (lag["u_util"] - P["u0"])
        mu[A] = P["mu0"][A] + P["mu1A"] * (lag["shortA"] - 1.0 / 0.85) * (1 if cal else 0)
        mu[E] = P["mu0"][E]
        mu = np.maximum(mu, 0.0)
        p_cost = (1 + mu) * uc
        p_par = e * pw * (1 + P["tau_m"])
        p_T = P["psi_ip"] * p_par + (1 - P["psi_ip"]) * p_cost
        # filières encadrées : marge, capacité, détournement, pénurie, prime sur l'alimentation libre
        fe = self._filieres(x, e, prem, w, cal)
        # surestaries des navires de céréales : enveloppe des produits de base insuffisante (ic < 1)
        sur_A = P.get("sur_A_k", 0.0) * max(0.0, 1.0 - fe.get("ic", 1.0)) if cal else 0.0
        p_T[A] = p_T[A] * (1 + x.get("alim_dom", 0.0) + fe["prime"])   # chocs d'offre alimentaire
        # plafond : au-delà de pA_plaf × la parité d'importation (droits compris), les importations prennent le relais
        p_T[A] = min(p_T[A], P["pA_plaf"] * p_par[A])
        p = p + dt * P["beta_p"] * (p_T - p)
        p[E] = p_T[E]          # prix de revient de l'énergie : coût effectif, sans retard (base de la subvention)
        p[O] = e * pwx[O]; p[M] = e * pwx[M]            # ressources : prix mondial (preneur de prix)
        pu = p.copy(); pu[E] = p_adm

        # composition des prix d'usage
        p_imp = e * pw * (1 + P["tau_m"])                # prix des importations droits compris
        # prix de vente des produits importés : transmission partielle et progressive du coût d'importation
        Ri = P.get("imp_ref")
        if cal and Ri is not None and "p_impC" in s:
            cible = p_imp ** P["erpt_lr"] * (np.asarray(Ri["p_imp"]) * pu / np.asarray(Ri["pu"])) ** (1 - P["erpt_lr"])
            k_v = min(dt * P["erpt_v"], 1.0)
            p_impC = s["p_impC"] + k_v * (cible - s["p_impC"])
        else:
            p_impC = p_imp.copy()
        mu_c_T = P["mu_c0"] * (p_impC / p) ** (-P["eps_m"])
        cmpf = 1 - P["cmp"] * max(0.0, 1 - cover / P["cover_floor"])
        TR = x.get("transfo", 0.0)
        integ = 1 - P["tr_m"] * TR                 # intégration locale (transformation structurelle)
        cmpfE = cmpf * integ                       # biens d'équipement et achats publics
        mu_c_T[I] *= integ
        mu_c_T = np.clip(mu_c_T * cmpf, 0.0, 0.95)
        mu_c = s["mu_c"] + dt * P["beta_mu"] * (mu_c_T - s["mu_c"])
        mu_c[E] = 0.0; mu_c[C] = 0.0
        pc = ((1 - mu_c) * pu + mu_c * p_impC) * (1 + tv)   # prix à la consommation
        cpi_w = (P["bs"][0] * lag["C"][0] + P["bs"][1] * lag["C"][1])
        cpi_w = cpi_w / cpi_w.sum()
        cpi_b = float(cpi_w @ pc)
        Rl = P.get("loy_ref")
        if cal and Rl is not None and "loyer" in s:
            m_r = (s["Mort"] / max(lag["GDP"], 1e-9)) / Rl["mg"]
            loyer_T = (s["p_land"] / Rl["pl"]) * (1 + P["loy_kc"] * max(0.0, 1 - m_r)) * (1 + P["cong_kl"] * cong)
            loyer = s["loyer"] + min(dt * P["loy_b"], 1.0) * (loyer_T - s["loyer"])
            loyer_ins = s["loyer_ins"] + min(dt * P["loy_bins"], 1.0) * (loyer - s["loyer_ins"])
            w_l = P["loy_w"]
            cpi = cpi_b * (1 - w_l) + w_l * Rl["cpi"] * loyer_ins
        else:
            m_r = 1.0; loyer = loyer_ins = loyer_T = 1.0; w_l = 0.0
            cpi = cpi_b
        cpi_loy = cpi - cpi_b * (1 - w_l)
        p_land_0 = s["p_land"]
        hist = lag["cpi_hist"]
        # glissement sur 4 trimestres : hist contient les 5 derniers trimestres (t-5 à t-1), donc hist[1] = t-4
        # (corrigé en décembre 2026 : hist[0] mesurait l'inflation sur 5 trimestres, soit environ 25 % de trop)
        infl_now = (cpi / hist[1]) - 1 if mise_a_jour else lag["infl"]

        def pK_of(key):
            keq = P["k_eq"][key]; mueq = P["mu_eq"][key] * cmpfE
            p_eq = (1 - mueq) * p[I] + mueq * p_imp[I]
            p_st = (1 - P["mu_st"]) * p[C] + P["mu_st"] * p_imp[C]
            return keq * p_eq + (1 - keq) * p_st
        pK = pK_of("firm")

        # -------------------- 5. Contraintes physiques
        rain = x["rain"]
        rain_dam = s["rain_dam"] + dt / P["tau_dam"] * (rain - s["rain_dam"]) if mise_a_jour else s["rain_dam"]
        Wconv = P["Wconv0"] * rain_dam                    # les barrages lissent les apports
        Wsup = Wconv + 0.9 * s["Dcap"] + s["Rcap"]
        WH = P["wh0"] * s["Pop"]
        Wna = float(P["Wna_coef"] @ lag["Y"])
        w_irr = P["w_irr0"] * (1 - x["irr_eff"])
        need = s["Lirr"] * P["y_irr"] * w_irr
        WA_base = Wsup - WH - Wna
        OD = float(np.clip(need - WA_base, 0.0, P["OD_max"] * max(0.0, s["Aq"] / P["Aq0"])))
        WA = max(0.0, WA_base) + OD
        Yirr_cap = min(s["Lirr"] * P["y_irr"], WA / w_irr)
        Yrain_cap = s["Lrain"] * P["y_rain"] * rain ** P["eta_rain"]
        capA = Yirr_cap + Yrain_cap
        water_gap = max(0.0, need - WA) / max(need, 1e-9)

        ren_TWh = 8.76 * s["Kr"] * P["lfr"]
        capE_TWh = 8.76 * s["Kg"] * P["lfg"] + ren_TWh + 8.76 * x.get("nuc_GW", 0.0) * P.get("lfn", 0.9)
        capE = capE_TWh * P["uE"]
        cap = s["K"] / P["v"]
        # choc d'offre alimentaire : la hausse de prix vient d'une baisse des volumes (cheptel), pas d'un gain des
        # producteurs ; la capacité agricole baisse dans la proportion vol_alim de la prime de prix
        cap[A] = capA * (1 + x.get("capA_add", 0.0)) / (1 + P.get("vol_alim", 0.0) * x.get("alim_dom", 0.0)) * (1 - P.get("fe_theta", 0.0) * (1 - s.get("fe_K", 1.0)))
        # (3) énergie importée payée en devises : rationnée quand la couverture des réserves passe sous cov_en ;
        #     la production qui en dépend baisse d'autant (l'énergie n'est pas substituable)
        s_en = (1 - (1 - P["s_en_min"]) * float(np.clip((P["cov_en"] - lag["cover"]) / (P["cov_en"] - P["cov_min"]),
                                                         0.0, 1.0))) if cal else 1.0
        cap = cap * (1 - P["theta_carb"] * (1 - s_en))
        capE = capE * (1 - s_imp * lag["gas_share"] * (1 - s_en))   # centrales au gaz importé
        # impayés de la STEG au fournisseur de gaz : livraisons réduites au-delà d'un seuil
        s_ar = P["ar_cut"] * float(np.clip((s.get("AR_E", 0.0) / max(lag["GDP"], 1e-9) - P["ar_lo"]) / (P["ar_hi"] - P["ar_lo"]), 0.0, 1.0)) if cal else 0.0
        capE = capE * (1 - s_imp * lag["gas_share"] * s_ar)
        cap[E] = 1e9

        # attractivité des IDE (scénario « Réformes ») : coût relatif, risque, logistique
        attract = 1.0
        if x.get("ide_endo", 0.0) > 0 and s.get("ide_ref") is not None:
            r0 = s["ide_ref"]
            attract = ((s["rerI"] / r0[0]) ** P["ide_eps"]
                       * np.exp(-P["ide_kpr"] * (prem - r0[1]) - P["ide_krk"] * (risk - r0[2]))
                       * (1 + P["ide_phiL"] * x.get("logist", 0.0)))
        fdi_eff = x.get("fdi_mult", 1.0) + (attract - 1.0)
        LIB = libye(P, x, an)
        fdi_eff += LIB["fdi"]

        # -------------------- 6. Décisions de dépense
        dec = {}
        # 6a. Transferts des émigrés (en devises)
        prop = 1 + P["zeta_ur"] * max(0.0, lag["unemp"] - P.get("u_ref", lag["unemp"])) \
            + P["zeta_r"] * max(0.0, 1 - rain)
        Rem_fx = P.get("r_rem", dv("transferts_bdp") / P["Migr0"]) * s["Migr"] * wEU * prop
        Rem_fx += LIB["rem"]                   # travailleurs tunisiens revenus en Libye (devises)
        s_inf = float(np.clip(P["s_inf0"] + P["s_inf1"] * (prem - P["pr0"]), 0.05, 0.80))
        Rem_inf = s_inf * Rem_fx
        Rem_f = Rem_fx - Rem_inf
        remit1 = P["share_H1"] * e * Rem_f
        remit2 = (1 - P["share_H1"]) * e * Rem_f + e * Rem_inf

        # 6b. Ménages
        YD = lag["YD"]
        # revenu permanent (Friedman) : un revenu nouveau n'est intégré au train de vie que progressivement
        YDp = s["YDp"] if s.get("YDp") is not None else np.asarray(YD, dtype=float).copy()
        # il suit l'inflation et la croissance tendancielle ; seul l'écart à cette tendance est d'abord épargné
        YDp_new = YDp * (1 + dt * (lag["infl"] + P["cons_g"])) + dt * P["cons_lp"] * (np.asarray(YD) - YDp)
        W1 = s["Dep1"] + s["Cash1"] + s["B1"] + s["p_land"] * s["Land_H"] - s["Mort"] - s["CC1"]
        W2 = s["Dep2"] + s["Cash2"] + e * s["FX2"]
        if imposer is not None:
            Cplan = imposer["C"].copy()
            Hs = imposer["Hs"].copy()
        else:
            rDreal = iD - lag["infl"]
            a1 = P["alpha1"] - P["alpha_r"] * (rDreal - P["rDreal0"])
            # les pertes des épargnants (TSI, chèques impayés) réduisent durablement le patrimoine perçu
            # revenu permanent consommé à la propension moyenne, écart transitoire à la propension marginale
            Ctar = a1 * YDp + P["cons_mt"] * (YD - YDp) \
                + P["alpha2"] * (np.array([W1, W2]) - x.get("perte_patrimoine", np.zeros(2)))
            Ctar[0] += P["alpha_eq"] * s["p_eq"] * s["N_H"]   # effet richesse du portefeuille boursier
            Cplan = s["C"] + dt * P["beta_c"] * (Ctar - s["C"]) if mise_a_jour else s["C"].copy()
            # (4) l'investissement logement des salariés suit la hausse réelle des prix de l'immobilier
            gH = float(np.clip(P["zeta_H"] * (lag["g_land"] - lag["infl"]), -0.5, 0.5))
            Hs = np.array([P["h1"] * (1 + x["mort_boost"]) * (1 + gH) * YD[0],
                           P["h2"] * max(0.0, YD[1] - lag["remit2"]) + P["h_rem"] * lag["remit2"]])
            Hs = Hs * (1 + P["tit_h"] * x.get("tit_add", 0.0))   # réforme foncière : logements titrés finançables

        # 6b'. Crédit par chèque post-daté aux ménages modestes : la dépense financée à crédit s'ajoute à la
        # consommation (impulsion de crédit). La réforme du chèque fait baisser l'encours cible.
        TC_T = dv("credit_cheque_menages") * lag["GDP"] / P.get("GDP0", lag["GDP"]) \
            * (1 - x["reforme_cheque"] * P["tc_cut"] * (1 - P["tc_repl"]))
        dTC_H = P["beta_tc"] * (TC_T - s["TC_H"])
        # crédit formel de substitution (microfinance, banques) : couvre une part cs_part du besoin
        # qu'assurait le chèque post-daté avant la loi
        CS_T = x.get("cs_part", 0.0) * x["reforme_cheque"] * dv("credit_cheque_menages") \
            * lag["GDP"] / P.get("GDP0", lag["GDP"])
        dCS = P["beta_cs"] * (CS_T - s["CS"])
        # (1) crédit bancaire à la consommation des salariés (H1)
        f_u = float(np.clip(np.exp(-P["cc_u"] * (lag["unemp"] - P.get("u_ref", lag["unemp"]))), 0.5, 1.5))
        rat_cc = 1.0 if x["rationing_off"] else float(np.clip((lag["CAR"] / (P["CAR_T"] + x.get("CAR_T_add", 0.0)))
                                                             ** P["eta_c"], 0.3, 1.0))
        CC_T = P.get("kappa_cc", 0.0) * YD[0] * f_u * rat_cc * (1 + x.get("cc_relax", 0.0)) if cal else s["CC1"]
        dCC1 = P["beta_cc"] * (CC_T - s["CC1"])
        C_cred = np.array([dCC1, dTC_H + dCS])
        if imposer is not None:
            Cplan = Cplan - C_cred                      # la consommation observée inclut la part à crédit

        # 6c. Investissement des entreprises (Keen) avec rationnement du crédit
        CAR = lag["CAR"]
        rat = 1.0 if x["rationing_off"] else float(np.clip((CAR / (P["CAR_T"] + x.get("CAR_T_add", 0.0)))
                                                          ** P["eta_c"], 0.3, 1.0))
        INV = np.zeros(NB)
        kappa = np.zeros(NB)
        INVpub = np.zeros(NB)                       # investissement des entreprises publiques
        INVp_new = s["INVp"].copy() if s.get("INVp") is not None else np.zeros(NB)
        if imposer is not None:
            INV = imposer["INV"].copy()
            kappa = np.where(lag["VAF"] > 0, INV / np.maximum(lag["VAF"], 1e-9), 0)
            hp = HY["fbcf_entreprises_publiques"]
            INVpub[I], INVpub[C], INVpub[S] = hp["industrie"], hp["btp"], hp["services"]
        else:
            th = P["theta_pub"]
            f_pub = float(np.clip(1 - 2 * max(0.0, lag["debt"] - P["debt_T"]), 0.3, 1.0))
            ISTAR = np.zeros(NB)
            for j in MARCH:
                kb = P["kslope"] * x["kslope_mult"] / P["k2"]
                kj = P["kbar"][j] * (1 + x["kshift"]) + kb * (np.exp(min(5.0, P["k2"] * (lag["pi_s"][j] - P["pi0"][j]))) - 1)
                kj *= max(lag["u_util"][j] / P["u0"][j], 0.1) ** P["zeta_u"]
                kj = float(np.clip(kj, 0.2 * P["kbar"][j], 3.5 * P["kbar"][j]))
                kappa[j] = kj
                VAFp = (1 - th[j]) * max(lag["VAF"][j], 0.0)
                Istar = kj * VAFp                                   # investissement privé désiré (Keen)
                IF = (1 - th[j]) * max(lag["GIF"][j], 0.0)
                if Istar > IF:
                    fx_av = 1 - P["phiFX"][j] * (1 - avail)
                    Istar = IF + rat * fx_av * (Istar - IF)
                ISTAR[j] = Istar
            # investissement privé imposé (curseur, part du PIB) : il remplace la fonction de Keen ; la répartition
            # entre l'industrie, le BTP et les services suit celle de l'investissement désiré ; le crédit suit
            ipt = x.get("inv_priv", 0.0)
            if ipt > 0:
                tot = float(ISTAR[MARCH].sum())
                for j in MARCH:
                    ISTAR[j] = ipt * lag["GDP"] * (ISTAR[j] / tot if tot > 0 else 1.0 / len(MARCH))
            for j in MARCH:
                # ajustement partiel estimé (inertie des projets)
                bI = P["beta_I"] if ipt <= 0 else max(P["beta_I"], P["inv_priv_b"])   # imposé : atteint en un an
                Ipriv = s["INVp"][j] + dt * bI * (ISTAR[j] - s["INVp"][j]) if mise_a_jour else s["INVp"][j]
                INVp_new[j] = Ipriv
                # entreprises publiques : investissement selon une règle budgétaire, freinée quand la dette
                # publique dépasse son seuil
                INVpub[j] = P["kpub"][j] * th[j] * max(lag["VAF"][j], 0.0) * f_pub
                INV[j] = Ipriv + INVpub[j]
            INV[A] = P["kbar"][A] * max(lag["VAF"][A], 0.0)
            kappa[A] = P["kbar"][A]
            for j in (O, M):                                # ressources : investissement proportionnel à la VA
                INV[j] = P["kbar"][j] * max(lag["VAF"][j], 0.0)
                kappa[j] = P["kbar"][j]
            INV[I] += P["fdi"] * fdi_eff * lag["GDP"]           # investissement des filiales étrangères
        # 6d. Énergie : règle d'équipement (marge de réserve) + programme renouvelable
        g_exp = 0.03
        gapTWh = (1 + P["rm"]) * lag["DE_TWh"] * (1 + g_exp) ** 2 - capE_TWh
        dKg = max(0.0, gapTWh) / (8.76 * P["lfg"]) * P["beta_E"]
        dKr = x["ren_GW"]
        # capacité de financement de l'entreprise publique d'énergie : elle réduit ses investissements
        # quand ses charges d'intérêts dépassent 60 % de son excédent d'exploitation
        f_steg = float(np.clip(1 - 1.5 * max(0.0, lag["dsr"][E] - 0.6), 0.1, 1.0)) if cal else 1.0
        fE = (1 - P["phiFX"][E] * (1 - avail)) * f_steg
        if x["conc"] > 0:
            fE_r = 1.0                                   # le renouvelable est financé sur prêts concessionnels
        else:
            fE_r = fE
        pK_E = pK_of("ener")
        f_rep = max(f_steg, 0.5)                        # même le renouvellement peut être différé
        INVE_gas = pK_E * P["c_g"] * (dKg * fE + P["dg"] * s["Kg"] * f_rep)
        INVE_ren = pK_E * P["c_r"] * (dKr * fE_r + P["dr"] * s["Kr"] * f_rep)
        INV[E] = INVE_gas + INVE_ren
        # perte de crédit fournisseur (chèques post-datés) non remplacée : les PME reconstituent leur trésorerie
        # en réduisant leurs dépenses d'investissement et de stocks pendant l'année de la réforme
        perte_F = dv("credit_cheque_entreprises") * P["tc_F_net"] * (1 - P["tc_repl"]) * P["tc_F_parts"]
        sub_F = np.zeros(NB)       # crédit bancaire (découvert, escompte) qui remplace le crédit fournisseur perdu
        if imposer is None and x["reforme_cheque"] > 0 and an < 2026:
            sub_F = x.get("sub_F", 0.0) * perte_F
            INV = np.maximum(INV - (perte_F - sub_F), 0.0)
        if imposer is None and x.get("rattrapage_F", 0.0) > 0:
            # affacturage et escompte d'effets électroniques : les PME rattrapent une partie de
            # l'investissement différé en 2025, financé par crédit bancaire (l'année où le scénario l'active)
            INV = INV + x["rattrapage_F"] * (1 - x.get("sub_F", 0.0)) * perte_F
        INVpub[E] = INV[E]                               # STEG : entreprise publique
        dKg_eff = INVE_gas / (pK_E * P["c_g"]) - P["dg"] * s["Kg"]
        dKr_eff = INVE_ren / (pK_E * P["c_r"]) - P["dr"] * s["Kr"]

        # 6e. Spéculation foncière (Ponzi) des promoteurs immobiliers
        if x["psi0"] > 0:     # euphorie : achats de terrains à crédit, d'autant plus que les prix montent
            psi = float(np.clip(x["psi0"] * (1 + P["psi1"] * 10 * (lag["g_land"] - iL)), 0.0, 0.08))
            spec = min(psi * lag["GDP"], s["Land_H"] * s["p_land"] * 0.5)
        else:                 # désendettement : ventes progressives des terrains détenus au-delà du niveau initial
            excess = max(0.0, s["Land_F"] - P["LandF0"])
            spec = -0.25 * excess * s["p_land"]

        # 6f. État
        GDPp = lag["GDP"]
        NG = s["NG"] * (1 + dt * (P["g_NG"] + x.get("g_NG_add", 0.0)))
        WG = wG * NG
        Gpur_real = P["g_pur"] * P["Gr0"] * NG * x.get("G_mult", 1.0)
        des_out = 0.9 * s["Dcap"]
        Gpur_real = Gpur_real.copy()
        Gpur_real[E] += P["e_ds"] * des_out * P["uE"]       # électricité du dessalement
        if imposer is not None:
            INVG = imposer["INVG"]
        else:
            INVG = max(0.0, P["ig"] + x.get("ig_add", 0.0)) * GDPp
        # fonds régionaux de développement : propriétaires de la part de l'État dans les entreprises publiques, ils
        # reçoivent ses dividendes (période précédente) et les investissent dans leur région ; l'État les perd
        FUND = x.get("fonds_reg", 0.0) * P["fonds_br"] * s.get("div_pub", np.zeros(NB))
        INVG = INVG + float(FUND.sum())
        pK_des = pK_of("des")
        INV_des = pK_des * P["c_des"] * (x["des_add"] + P["d_des"] * s["Dcap"])
        INV_irr = x["irr_inv"] * GDPp
        SB = (P["sb0"] + x["sb_extra"]) * GDPp * (1 if cal else 1) + P["sb1"] * lag["U"] * lag["wbar"]
        # (7) État contracyclique non linéaire : transferts qui croissent exponentiellement avec le chômage
        SB_cc = x.get("gc_on", 0.0) * P["gc0"] * GDPp * float(np.clip(
            np.exp(P["gc1"] * (lag["unemp"] - P.get("u_ref", lag["unemp"]))) - 1, -1.0, P["gc_max"])) if cal else 0.0
        SB += SB_cc
        SS = P["pi_ss"] * lag["SC"]     # prestations : cotisations aux taux de 2026 (un taux réduit ne réduit pas les pensions)

        # 6g. Exportations (volumes)
        Xr = np.zeros(NB)
        # prix à l'exportation (en dinars) : moyenne du prix mondial converti et du prix domestique
        px = P["psi_x"] * e * pwx + (1 - P["psi_x"]) * p
        rer = e * pwx / px                               # compétitivité-prix à l'exportation
        # produits agricoles conditionnés et de marque (huile en bouteille, dattes transformées) : prime de prix
        # à volume égal ; elle s'ajoute à la valeur ajoutée par l'écart entre prix d'exportation et prix domestique
        px[A] *= 1 + x.get("pxA_add", 0.0)
        XT_I = P.get("xI", 30.0) * Yw * rer[I] ** P["eps_x"]
        XT_S = P.get("xS", 9.0) * Yw * rer[S] ** P["eps_s"] * x["tour"]
        XT_I *= 1 + x.get("xI_add", 0.0)                   # programmes : phosphate, zones de transformation
        XT_I *= 1 + P["tr_x"] * TR                          # transformation structurelle : gamme, nouvelles branches
        XT_S *= 1 + x.get("xS_add", 0.0)                   # programmes : ports, fret aérien, services numériques
        XT_S *= 1 + P["tr_xs"] * TR                         # transformation structurelle : services à haute valeur
        XT_S *= 1 + P["theta_tour"] * x.get("tour_prog", 0.0)   # programme touristique (sur la part du tourisme)
        if x.get("logist", 0.0) > 0:
            # rail, axes est-ouest, ports : le coût de mise sur le marché baisse pour tous les exportateurs
            # (distances courtes : toutes les régions sont à moins de 200 km d'un port)
            gL = 1 / (1 - P["log_c"] * x["logist"])
            XT_I *= gL ** P["eps_x"]; XT_S *= gL ** P["eps_s"]
        if en_defaut:                                      # crédit commercial et assurance-crédit coupés
            kx = 1 - P["def_x"] * max(0.0, 1 - def_t / P["def_xd"])
            XT_I *= kx; XT_S *= kx
        Xprev = lag["X"]
        Xr[I] = Xprev[I] + dt * P["beta_x"] * (XT_I - Xprev[I])
        Xr[S] = Xprev[S] + dt * P["beta_x"] * (XT_S - Xprev[S])
        Xr[A] = P["chi_A"] * lag["Y"][A]
        # ressources : la production suit le volume extrait ; le pétrole brut est exporté, le phosphate non vendu
        # au GCT aussi
        Xr[O] = P["Y0O"] * x.get("q_oil", 1.0) * x.get("etap_q", 1.0)
        Xr[M] = max(0.0, P["Y0M"] * x.get("q_mine", 1.0) - P["Ad"][M, I] * lag["Y"][I])
        if x.get("dc_TWh", 0.0) > 0:
            # électricité vendue aux data centers (entreprises exportatrices payées en devises), au prix de revient
            Xr[E] = x["dc_TWh"] * P["uE"]
            px[E] = p[E]
        # arrêt temporaire de la production exportatrice (confinement, fermeture des frontières) : les commandes
        # perdues ne déplacent pas la tendance, qui reprend dès la levée de l'arrêt
        Xr_tend = Xr.copy()
        Xr[I] *= 1 - x.get("arret_x", 0.0)
        # usines étrangères nouvelles et marché libyen (hors tendance des exportations)
        if XFE != 0.0:
            Xr[I] += XFE
        if x.get("libye_add", 0.0) > 0:
            Xr[I] += 0.7 * x["libye_add"]; Xr[S] += 0.3 * x["libye_add"]
        if LIB["x"] > 0 or LIB["btp"] > 0:      # reconstruction libyenne : biens, services, chantiers
            Xr[I] += 0.7 * LIB["x"]; Xr[S] += 0.3 * LIB["x"] + LIB["btp"]
        if imposer is not None:
            Xr = imposer["X"] / px
            Xr[E] = 0.0; Xr[C] = 0.0

        # -------------------- 7. Ventilation de la demande : domestique / importée
        fd = np.zeros(NB)
        M_cif = 0.0           # importations formelles CAF (hors droits)
        TARIF = 0.0
        VAT = 0.0
        VAT_ev = 0.0
        # 7a. Consommation et contrebande
        Cspend = Cplan + C_cred                          # consommation totale (y compris à crédit)
        if x.get("confinement", 0.0) > 0:               # confinement (test sur le passé : 2020) : épargne forcée
            Cspend = Cspend * (1 - x["confinement"])
        spend = np.outer(Cspend, np.ones(NB)) * P["bs"]
        spendE0 = float(spend[:, E].sum())
        cb_plan = P["nu_cb"] * spend[:, I]
        # contrebande de carburant : écart à 2024 (le niveau de 2024 est dans les données de calage)
        c_f = self._carburant(x, e, prem, cal)
        cbE = (c_f - P.get("cf0", 0.0)) * P.get("cf_phi", 0.0) * spend[:, E]
        cb_plan_fx = (cb_plan.sum() + P.get("cf_kfx", 0.0) * cbE.sum() * (1 + P["mg_cb"])) / (e * (1 + prem) * (1 + P["mg_cb"]))
        # migrants subsahariens : leurs envois au pays prennent des devises du marché parallèle
        mig = self._mig(an) * P.get("mig_k", 0.0) * x.get("mig_mult", 1.0)
        MIG_fx = P.get("mig_rem", 0.0) * P.get("mig_wr", 0.0) * lag["wbar"] * P.get("mig_emp", 0.0) * mig / (e * (1 + prem))
        cb_av_fx = max(0.0, Rem_inf + P["beta_fx2"] * max(s["FX2"], 0.0) - MIG_fx)
        M_inf = min(cb_plan_fx, cb_av_fx)
        gap_inf = (cb_plan_fx - M_inf) / cb_plan_fx if cb_plan_fx > 0 else 0.0
        frac_srv = M_inf / cb_plan_fx if cb_plan_fx > 0 else 0.0
        cb_real_spend = frac_srv * (cb_plan.sum() + cbE.sum())
        frac_cb = frac_srv
        spend[:, I] -= cb_plan * frac_cb           # la part non servie revient au canal formel
        spend[:, E] -= cbE * frac_cb               # carburant passé en fraude (écart à 2024)
        cb_margin = cb_real_spend - e * M_inf     # revenu des commerçants informels (H2)
        sp_formal = spend.copy()
        sp_dom = sp_formal * (1 - mu_c)
        sp_imp = sp_formal * mu_c
        s_pen = lag.get("s_pen", P.get("pen_cal", 0.0)) if cal else P.get("pen_cal", 0.0)
        k_enc = P.get("part_imp_enc", 0.0)
        r_pen = (1 - k_enc * s_pen) / (1 - k_enc * P.get("pen_cal", 0.0))   # 1 au niveau de pénurie de 2024
        spend_A_cut = (sp_imp[:, A] + sp_dom[:, A]) * (1 - r_pen)
        sp_imp[:, A] = sp_imp[:, A] * r_pen
        sp_dom = sp_dom.copy(); sp_dom[:, A] = sp_dom[:, A] * r_pen
        # importations encadrées non faites, par rapport à une situation sans pénurie (dinars, rythme annuel)
        M_pen = (float((sp_imp[:, A] + sp_dom[:, A]).sum()) * k_enc * s_pen / max(1 - k_enc * s_pen, 1e-9)
                 / (1 + tv) * P.get("c_imp_enc", 1.0))
        pc_dom = pu * (1 + tv)
        cons_dom_real = sp_dom / pc_dom
        fd += cons_dom_real.sum(axis=0)
        r_imp = p_imp / np.maximum(p_impC, 1e-12)        # coût d'importation / prix de vente
        imp_c = sp_imp.sum(axis=0) * r_imp / ((1 + P["tau_m"]) * (1 + tv))
        marge_imp = sp_imp.sum(axis=0) / (1 + tv) * (1 - r_imp)   # marge des importateurs et distributeurs
        M_cif += imp_c.sum()
        M_vec = imp_c.copy()                             # importations par produit (CAF, hors droits)
        pw0 = P["pw0"]
        M_vol = float((imp_c / (e * pw)) @ pw0)          # volumes importés, valorisés aux prix de base (devises)
        TARIF += P["tau_m"] * imp_c.sum()
        VAT += (tv / (1 + tv)) * (sp_imp.sum())
        vat_dom = (tv / (1 + tv)) * sp_dom.sum(axis=0)
        # 7b. Achats publics
        Gdom_real = Gpur_real * (1 - P["mu_g"] * cmpfE)
        Gimp_real = Gpur_real * P["mu_g"] * cmpfE
        fd += Gdom_real
        Gpur_nom = float(Gdom_real @ pu + Gimp_real @ (e * pw * (1 + P["tau_m"])))
        M_cif += float(Gimp_real @ (e * pw))
        M_vec += Gimp_real * e * pw
        M_vol += float(Gimp_real @ pw0)
        TARIF += P["tau_m"] * float(Gimp_real @ (e * pw))
        # 7c. Investissements (équipements -> Industrie, structures -> BTP)
        inv_list = [("firm", INV[[A, I, C, S, O, M]].sum()), ("ener", INV[E]), ("hous", Hs.sum()),
                    ("gov", INVG), ("des", INV_des), ("irr", INV_irr)]
        INV_tot = 0.0
        for key, val in inv_list:
            keq = P["k_eq"][key]; mueq = P["mu_eq"][key] * cmpfE
            eq = keq * val
            st = (1 - keq) * val
            fd[I] += eq * (1 - mueq) / p[I]
            imp_eq = eq * mueq / (1 + P["tau_m"])
            fd[C] += st * (1 - P["mu_st"]) / p[C]
            imp_st = st * P["mu_st"] / (1 + P["tau_m"])
            M_cif += imp_eq + imp_st
            M_vec[I] += imp_eq; M_vec[C] += imp_st
            M_vol += imp_eq / (e * pw[I]) * pw0[I] + imp_st / (e * pw[C]) * pw0[C]
            TARIF += P["tau_m"] * (imp_eq + imp_st)
            INV_tot += val
        # 7d. Exportations
        fd += Xr

        # -------------------- 8. Production : Leontief sous contraintes
        Y, Dm, sE = self._leontief(fd, cap, capE)
        # intrants importés introuvables (devises ni officielles ni parallèles) : la production des branches
        # qui en dépendent est plafonnée, et la demande non servie n'est pas importée (pas de devises)
        # en défaut seulement : crédit fournisseur et crédits documentaires coupés, les entreprises rationnées
        # ne peuvent plus contourner la pénurie de devises (en 2015-2024 elles l'ont fait, sans perte de production)
        g_in = P.get("kap_int", 0.0) * lag.get("gap_int", 0.0) if (cal and en_defaut) else 0.0
        res_in = np.zeros(NB)
        f_prev = s.get("f_in", 1.0)
        f_in = min(1.0 - g_in, f_prev + P.get("rho_int", 0.5) * dt * (1.0 - f_prev))   # chute immédiate, reprise lente
        s["f_in"] = f_in
        if f_in < 1.0 - 1e-12:
            msk = np.array([0.0 if j in (A, E) else 1.0 for j in range(NB)])
            cap_in = np.where(msk > 0, np.minimum(cap, f_in * Y), cap)
            Y, Dm, sE = self._leontief(fd, cap_in, capE)
            capeff0 = cap * (1 - P["theta_E"] * (1 - sE))
            res_in = msk * np.maximum(np.minimum(Dm, capeff0) - Y, 0.0)
        res = np.maximum(Dm - Y, 0.0)
        res[E] = 0.0
        base_in = cons_dom_real.sum(axis=0) + Gdom_real + Xr
        res_in = np.minimum(res_in, np.maximum(base_in, 0.0))
        c_in = np.where(base_in > 0, res_in / np.maximum(base_in, 1e-12), 0.0)
        res = res - res_in                                             # seule la pénurie de capacité est importée
        spend_IN_cut = sp_dom @ c_in
        vat_dom = vat_dom * (1 - c_in)
        Gpur_nom -= float(Gdom_real * c_in @ pu)
        Xr = Xr * (1 - c_in)
        rupt_in = float(res_in @ pu)
        shortE = Dm[E] - Y[E]
        # le délestage est supporté d'abord par la consommation finale d'électricité
        fdE_hh = cons_dom_real[:, E].sum()
        cut_hh = min(shortE, fdE_hh)
        cut_g = min(shortE - cut_hh, Gdom_real[E])
        ratio_hh = 1 - cut_hh / fdE_hh if fdE_hh > 0 else 1.0
        spend_E_cut = sp_dom[:, E] * (1 - ratio_hh)
        vat_dom[E] *= ratio_hh
        Gpur_nom -= cut_g * pu[E]
        Crealized = Cspend - spend_E_cut - spend_A_cut - spend_IN_cut   # consommation effectivement réalisée
        # importations résiduelles (y compris pénurie alimentaire)
        M_res = float(res @ (e * pw))
        M_vol += float(res @ pw0)
        M_cif += M_res
        M_vec += res * e * pw
        SUR_A = sur_A * e * pw[A] * res[A]               # surestaries payées en devises sur les céréales importées
        M_cif += SUR_A
        M_vec[A] += SUR_A
        TARIF += P["tau_m"] * M_res
        # électricité
        ren_gen = min(Y[E], ren_TWh * P["uE"])
        # nucléaire : sa production remplace celle des centrales au gaz (corrigé en décembre 2026 : elle était
        # comptée dans la capacité mais pas déduite du gaz brûlé, donc sans effet sur la facture énergétique)
        nuc_gen = min(Y[E] - ren_gen, 8.76 * x.get("nuc_GW", 0.0) * P.get("lfn", 0.9) * P["uE"])
        gas_gen = Y[E] - ren_gen - nuc_gen
        gas_share = gas_gen / Y[E] if Y[E] > 0 else 0.0
        GAS_g = (1 - wc) * P["g_int"] * gas_gen * s_imp * e * pw_gas
        CARB = wc * P["g_int"] * P["gas_share0"] * Y[E] * s_imp_c * e * pw_carb
        GAS = GAS_g + CARB                               # facture d'énergie importée (gaz + produits raffinés)
        M_vol += P["g_int"] * s["pw_gas0"] * ((1 - wc) * gas_gen * s_imp + wc * P["gas_share0"] * Y[E] * s_imp_c)
        M_cif += GAS
        M_vec[E] += GAS
        M_int = float(P["m_int"] @ Y) * e * pw_m
        # marché parallèle, canal des entreprises : devises officielles rationnées → achats au marché parallèle
        r_FX = (P["k_rat"] * float(np.clip((P["cov_rat"] - lag["cover"]) / (P["cov_rat"] - P["cov_min"]), 0.0, 1.0))
                if cal else 0.0)
        D_par_F = r_FX * float(P["m_int"] @ Y) * pw_m                 # demande de devises (en devises)
        S_par_F = min(D_par_F, max(0.0, cb_av_fx - M_inf))            # servie par l'offre parallèle restante
        gap_int = max(0.0, D_par_F - S_par_F) / max(float(P["m_int"] @ Y) * pw_m, 1e-12)   # intrants importés introuvables
        PREM_F = prem * e * S_par_F                                    # surcoût payé aux détenteurs de devises (H2)
        PREM_Fv = PREM_F * P["m_int"] * Y / max(float(P["m_int"] @ Y), 1e-12)
        dem_par = cb_plan_fx + D_par_F
        gap_inf = (dem_par - M_inf - S_par_F) / dem_par if dem_par > 0 else 0.0
        M_vol += float(P["m_int"] @ Y) * pw0[I]
        M_vol += M_inf * pw0[I] / pw[I]                  # contrebande
        M_cif += M_int
        M_vec[I] += M_int                                # intrants importés (biens intermédiaires)
        TARIF += P["tau_m"] * M_int
        # usines étrangères nouvelles : pièces importées au-delà du contenu importé moyen de l'industrie (régime
        # totalement exportateur, sans droits) ; la part produite localement monte avec le temps
        M_FE = 0.0
        if XFE != 0.0:
            lam_fe = (P["ide_lam0"] + (P["ide_lam1"] - P["ide_lam0"]) * min(1.0, s["ide_t"] / P["ide_Tlam"])
                      + x.get("lam_add", 0.0))          # clusters et sous-traitance : part locale en hausse
            part_fe = max(0.0, 1 - lam_fe - P["m_int"][I])
            M_FE = part_fe * XFE * e * pw_m
            M_cif += M_FE; M_vec[I] += M_FE; M_vol += part_fe * XFE * pw0[I]
        M_total = M_cif + e * M_inf
        M_vec[I] += e * M_inf                            # contrebande (biens de consommation)

        # -------------------- 9. Comptes de production et de revenus des branches
        IC = (Ad * pu[:, None]).sum(axis=0) * Y        # consommations intermédiaires domestiques
        IMint = P["m_int"] * Y * e * pw_m * (1 + P["tau_m"])
        IMint[I] += M_FE
        GASv = np.zeros(NB); GASv[E] = GAS
        # subvention à l'énergie : l'État couvre l'écart prix de revient / tarif, dans la limite d'un plafond ;
        # au-delà, l'entreprise publique d'énergie supporte des pertes
        # l'électricité des data centers (Xr[E]) est vendue au prix de revient, hors subvention
        Y_E_dom = Y[E] - Xr[E]
        sub_need = (p[E] - p_adm) * Y_E_dom
        sub_cap = P["cap_sub"] * GDPp if cal else 1e9
        subsidy_dû = min(sub_need, sub_cap) if sub_need > 0 else sub_need
        # part laissée à la STEG hors budget (impayés, crédit bancaire) : la STEG s'endette d'autant
        QF = x.get("qf", 0.0) * max(subsidy_dû, 0.0)
        subsidy = subsidy_dû - QF
        p_rev = p.copy()
        if Xr[E] > 0:
            p_rev[E] = (p_adm * Y_E_dom + subsidy + p[E] * Xr[E]) / max(Y[E], 1e-9)
        else:
            p_rev[E] = p_adm + subsidy / max(Y[E], 1e-9)
        sub_gap = max(0.0, sub_need - subsidy_dû) / max(p_adm * Y[E], 1e-9)
        VAprod = p_rev * Y - IC - IMint - GASv - PREM_Fv  # VA de production (prix de base)
        VAprod = VAprod + (px - p) * Xr                 # écart entre prix d'exportation et prix domestique
        margin = (p - e * pw * (1 + P["tau_m"])) * res + marge_imp  # marges sur les importations résiduelles et de consommation
        margin[A] -= SUR_A                               # les surestaries réduisent la marge des importateurs
        sig = s["sig"]
        VAinf = sig * VAprod                            # revenu mixte informel
        VAF = (1 - sig) * VAprod + margin               # VA formelle
        NF = (1 - sig) * Y / a
        NI = sig * Y / aI
        NA_T = NF[A] + NI[A]
        NA = (s["NA"] + dt * P["beta_NA"] * (NA_T - s["NA"])) if (mise_a_jour and s.get("NA") is not None) else NA_T
        if NA_T > 0:                                    # l'ajustement de l'emploi agricole est progressif
            NF[A] *= NA / NA_T
            NI[A] *= NA / NA_T
        WB = w * NF
        SCv = tsc * WB
        GOS = VAF - WB - SCv
        DEP = P["delta"] * pK * s["K"]
        DEP[E] = pK_E * (P["c_g"] * P["dg"] * s["Kg"] + P["c_r"] * P["dr"] * s["Kr"])
        INTL = iL * s["L"]
        INTFX = iFXF * e * s["LFX"]
        INTD = iD * s["DepF"]
        NP = GOS - INTL - INTFX + INTD - DEP
        NP[E] += 0.0                                    # la subvention est déjà dans p[E]·Y[E]
        Tc = tcorp * np.maximum(NP, 0.0)
        Div = P.get("theta_dv", np.full(NB, P["theta_d"])) * np.maximum(NP - Tc, 0.0)
        Div[E] = 0.0
        Div_pub = P["theta_pub"] * Div                  # dividendes des entreprises publiques → État
        Div_row = P["s_row"] * (Div - Div_pub)
        RE = NP - Tc - Div
        GIF = RE + DEP
        pi_s = np.where(VAF > 1e-9, NP / np.maximum(VAF, 1e-9), 0.0)
        dsr = np.where(GOS > 1e-9, (INTL + INTFX) / np.maximum(GOS, 1e-9), 2.0)
        dsr_agg = float((INTL[MARCH] + INTFX[MARCH]).sum() / max(GOS[MARCH].sum(), 1e-9))

        # -------------------- 10. Emploi, chômage, informalité
        LF = s["LF"]
        Nf_tot = NF.sum() + NG
        # chômage frictionnel (u_min) : quand la demande de travail dépasse la population active disponible, la
        # production informelle se fait avec moins de travailleurs (ils sont attirés par l'emploi formel)
        exces = Nf_tot + NI.sum() - (1 - P["u_min"]) * LF
        if exces > 0 and NI.sum() > 0:
            NI = NI * max(0.0, 1 - exces / NI.sum())
        # emplois informels tenus par des migrants subsahariens à la place de Tunisiens (non comptés dans la
        # population active, que mesure l'enquête auprès des ménages)
        NI_m = min(P.get("mig_disp", 0.0) * P.get("mig_emp", 0.0) * mig, NI.sum())
        N_tot = Nf_tot + NI.sum() - NI_m
        U = max(LF - N_tot, 0.0)
        unemp = U / LF
        lamF = Nf_tot / LF
        # chômage au sens de l'INS : population active mesurée, sans les découragés
        d_p = s.get("part_d", P.get("part_d0", 0.0))
        LF_m = LF * (1 - d_p) / (1 - P.get("part_d0", 0.0))
        unemp_ins = max(LF_m - N_tot, 0.0) / LF_m
        LF_w = LF + P.get("part_fb", 0.0) * (LF_m - LF)
        lam_eff = (Nf_tot + P["psi_inf"] * (NI.sum() - NI_m)) / LF_w
        wbar = float(WB.sum() / max(NF.sum(), 1e-9))

        # -------------------- 11. Créances douteuses, financement des entreprises
        wo = np.clip(P["wo0"] + P["wo1"] * np.maximum(0.0, dsr - P.get("dsr0", dsr))
                     + P["wo2"] * max(0.0, unemp - P.get("u_ref", unemp)), 0.0, 0.30) * s["L"]
        wo[E] = 0.0                                     # dette de l'entreprise publique garantie par l'État
        wo = wo * (1 - P["tit_lgd"] * x.get("tit_add", 0.0))   # garanties foncières réalisables (réforme foncière)
        wo = np.minimum(wo + x.get("wo_extra", np.zeros(NB)), s["L"] / max(dt, 0.25))  # pertes exceptionnelles
        wo_m = (P["wo0m"] + P["wo2"] * max(0.0, unemp - P.get("u_ref", unemp))) * s["Mort"] * (1 - P["tit_lgd"] * x.get("tit_add", 0.0))
        # encaisses : besoin de transaction + produit du crédit de gestion nouveau (les crédits font les dépôts)
        DepF_T = P["omega_f"] * WB + (s["CG"] - P["CG0"] if "CG0" in P else 0.0)
        dDepF = P["beta_dep"] * (DepF_T - s["DepF"])
        FDI = P["fdi"] * fdi_eff * GDPp
        land_buy = np.zeros(NB); land_buy[C] = spec
        FN = INV + land_buy + dDepF - GIF
        FN[S] += dTC_H                                  # les commerçants financent le crédit accordé aux ménages
        FN[I] -= FDI                                   # l'investissement étranger est financé par les IDE
        # levées de capitaux à la BVMT (introductions, augmentations de capital) : souscrites par les ménages sur
        # leurs dépôts, elles remplacent du crédit bancaire ; elles suivent la valorisation (PER)
        bourse_ok = cal and "E_Ls" in s and "PER0" in P
        PER_obs = s["p_eq"] * s["N_eq"] / max(s["E_Ls"], 1e-9) if bourse_ok else 1.0
        EQI = (P["eq_iss0"] * GDPp * (PER_obs / P["PER0"]) ** P["eq_iss_eps"]) if bourse_ok else 0.0
        poids_eq = np.zeros(NB); poids_eq[[A, I, C, S]] = np.maximum(INV[[A, I, C, S]], 0.0)
        poids_eq = poids_eq / max(poids_eq.sum(), 1e-9)
        FN = FN - EQI * poids_eq
        NB_fx = np.zeros(NB)            # emprunts nets en devises (en dinars)
        NB_dom = np.zeros(NB)
        forced = P["aF"] * (1 - avail) * e * s["LFX"]   # remboursements forcés (arrêt brutal)
        extra_dep = np.zeros(NB)       # excédent de trésorerie placé en dépôts
        for j in range(NB):
            if FN[j] < 0:
                repay_cap = (s["L"][j] + e * s["LFX"][j]) / max(dt, 0.25) * 0.5
                if -FN[j] > repay_cap:
                    extra_dep[j] = -FN[j] - repay_cap
                    FN[j] = -repay_cap
            if FN[j] >= 0:
                NB_fx[j] = P["phiFX"][j] * avail * FN[j]
                if j == E and x["conc"] > 0:
                    NB_fx[j] = P["phiFX"][j] * FN[j]
            else:
                tot = s["L"][j] + e * s["LFX"][j]
                sh = (e * s["LFX"][j] / tot) if tot > 0 else 0.0
                NB_fx[j] = sh * FN[j]
            NB_fx[j] -= forced[j]
            NB_dom[j] = FN[j] - NB_fx[j]
        # la subvention que l'État ne paie pas, la STEG ne la paie pas non plus à son fournisseur de gaz pour une part
        # qf_ar (impayés : crédit commercial du reste du monde) ; le reste passe par le crédit bancaire
        dAR = 0.0
        if cal and QF > 0 and NB_dom[E] > 0:
            dAR = min(P["qf_ar"] * QF, NB_dom[E])
            NB_dom[E] -= dAR
        elif cal and QF == 0 and s.get("AR_E", 0.0) > 0:   # coûts réintégrés au budget : arriérés apurés en un an,
            dAR = -s["AR_E"]                              # refinancés par le crédit bancaire
            NB_dom[E] -= dAR
        # (Moore) crédit de gestion : suit le chiffre d'affaires nominal ; le crédit nouveau se retrouve en dépôts
        dCG = P["beta_cg"] * (P["cg"] * s["p"] * Y - s["CG"]) if (cal and "cg" in P) else np.zeros(NB)
        NB_dom = NB_dom + dCG
        extra_dep = extra_dep + dCG
        NB_dom = NB_dom + sub_F         # le crédit bancaire de substitution paie les fournisseurs plus tôt :
        extra_dep = extra_dep + sub_F   # il se retrouve dans leurs dépôts
        # emprunts en devises de l'entreprise d'énergie : sur prêts concessionnels si programme
        NB_fxconc_E = 0.0
        if x["conc"] > 0 and FN[E] > 0:
            NB_fxconc_E = min(NB_fx[E], INVE_ren)
        # -------------------- 12. Ménages : revenus disponibles
        Div_H1 = (Div - Div_pub - Div_row).sum()
        # banques
        Lsum = s["L"].sum()
        Bb = s["B"] - s["B1"] - s["Bcb"]
        Dep_tot = s["Dep1"] + s["Dep2"] + s["DepF"].sum() + s["DepRoW"]
        adv_rate = i_cb if s["Adv"] >= 0 else max(0.0, i_cb - 0.01)
        # crédit formel de substitution aux ménages modestes : taux, pertes, garantie publique
        i_CS = iL + P["s_cs"] + x.get("s_cs_add", 0.0)
        wo_cs = (P["wo_cs0"] + P["wo2"] * max(0.0, unemp - P.get("u_ref", unemp))) * s["CS"]
        GAR = x.get("gar_cs", 0.0) * wo_cs                # part des pertes prise en charge par un fonds public
        GAR += x.get("jub_comp", 0.0)                     # allègement de dette : l'État compense les banques
        # (1) crédit à la consommation des salariés : taux et pertes
        i_CC = iL + P["s_cc"]
        wo_cc = (P["wo_cc0"] + P["wo2"] * max(0.0, unemp - P.get("u_ref", unemp))) * s["CC1"]
        Lh = Lsum + s["Mort"] + s["CS"] + s["CC1"]          # crédits bancaires totaux
        OCb = P["oc"] * Lh                                # frais de fonctionnement (salaires bancaires)
        WOt = wo.sum() + wo_m + wo_cs + wo_cc             # pertes sur créances (provisions)
        CAR_now = s["Eq_b"] / max(Lh, 1e-9)
        # recapitalisation programmée des banques publiques (programme) : comptée avec les garanties publiques
        REC_P = (P["theta_bank_pub"] * x.get("recap_vitesse", 0.0)
                 * max(0.0, x.get("recap_cible", 0.0) * Lh - s["Eq_b"])) if x.get("recap_cible", 0.0) > 0 else 0.0
        GAR += REC_P
        RECAP = (max(0.0, P["CAR_recap"] * Lh - s["Eq_b"])
                 if (cal and CAR_now < P["CAR_min"]) else 0.0)   # injection de capital public (flux annuel)
        FEEb = P.get("fee_b", 0.0) * Lh                   # commissions bancaires payées par les ménages salariés
        Pb = (iL * Lsum + iM * s["Mort"] + i_CS * s["CS"] + i_CC * s["CC1"] + iB * Bb - iD * Dep_tot - adv_rate * s["Adv"] - OCb - WOt
              + FEEb)
        Tb = tcorp * max(Pb, 0.0)
        # dividendes bancaires : taux de 2024 tant que le ratio fonds propres / crédits reste à son niveau de
        # 2024, réduit à zéro à mesure qu'il descend vers la cible prudentielle CAR_T (mise en réserve)
        c0 = P.get("CAR_div0")
        th_b = P["theta_b"] * (float(np.clip((CAR_now - P["CAR_T"]) / max(c0 - P["CAR_T"], 1e-3), 0.0, 1.0))
                               if c0 is not None and c0 > P["CAR_T"] else 1.0)
        Divb = min(th_b, x.get("div_b_cap", 1.0)) * max(Pb - Tb, 0.0)
        REb = Pb - Tb - Divb
        Divb_pub = P["theta_bank_pub"] * Divb             # banques publiques → État
        Div_H1 += Divb - Divb_pub
        INT_B1 = iB * s["B1"]
        INT_M = iM * s["Mort"]
        # autres recettes, décomposées selon l'exécution du budget 2025 (ministère des Finances) : droits de
        # consommation hors douane (base : consommation des ménages), autres impôts indirects (enregistrement,
        # timbre, produits pétroliers, taxes diverses) et autres impôts directs (base : PIB), écart de calage (résidu
        # qui reproduit le déficit 2024), mesures de consolidation quand la dette dépasse 90 % du PIB
        OTH_p = np.array([P["rev_dc"] * float(np.sum(Cplan)), P["rev_aii"] * GDPp * (1 + P["tit_r"] * x.get("tit_add", 0.0)), P["rev_aid"] * GDPp,
                          P["other_rev"] * GDPp,
                          P["fc"] * x.get("fc_mult", 1.0) * max(0.0, lag["debt"] - P["debt_T"]) * GDPp])
        OTH = float(OTH_p.sum())
        INT_CC = i_CC * s["CC1"]
        YD1 = ((1 - tw) * (WB.sum() + WG) + SS + Div_H1 + iD * s["Dep1"] + INT_B1
               - INT_M - INT_CC + remit1 - OTH
               + (1 - tw) * OCb - FEEb)
        vat_ev = (vat_dom * sig).sum()                  # TVA non reversée par l'informel
        vat_col = (vat_dom * (1 - sig)).sum()
        VAT += vat_col
        YD2 = VAinf.sum() + vat_ev + cb_margin + PREM_F + SB + remit2 + iD * s["Dep2"] - i_CS * s["CS"]
        YDv = np.array([YD1, YD2])

        NPF_priv = float(np.maximum(NP - Tc, 0.0)[[A, I, C, S]].sum())   # bénéfices nets des entreprises privées
        # -------------------- 13. État
        CB_prof = P["i_bcb"] * s["Bcb"] + (adv_rate * s["Adv"]) + x["r_w"] * e * s["Res"]
        # autres impôts + consolidation (OTH, calculé avec le revenu des ménages)
        REV = (VAT + TARIF + tw * (WB.sum() + WG + OCb) + SCv.sum() + Tc.sum() + Tb + CB_prof
               + max(-subsidy, 0.0) + OTH + Div_pub.sum() + Divb_pub)
        INT_G = (iB * (s["B"] - s["Bcb"]) + P["i_bcb"] * s["Bcb"] + INT_FXG + P["i_conc"] * e * s["FXC"] + P["i_imf"] * e * s["FXI"]
                 + INT_L)
        EXP = (WG + Gpur_nom + SB + SS + max(subsidy, 0.0) + INT_G + INVG + INV_des + INV_irr + RECAP + GAR)
        DEF = EXP - REV
        # fonds souverain à la norvégienne : la rente pétrolière de l'État (dividendes et impôt sur les sociétés de la
        # branche pétrole, excédent de la péréquation énergétique) est placée à l'étranger ; le budget ne reçoit que
        # fsw_r (3 %) de la valeur du fonds ; les revenus du fonds sont réinvestis
        INC_FSW = x["r_w"] * e * s["FSW"]
        if x.get("fsw", 0.0) > 0:
            PURCH = x["fsw"] * (Div_pub[O] + Tc[O] + max(-subsidy, 0.0)) - x.get("fsw_r", 0.03) * e * s["FSW"]
        else:
            PURCH = 0.0
        TB_prev = lag["TB"]
        cov_T = P["cov_T"] + x.get("cov_T_add", 0.0)     # règle de réserves : cible relevée
        res_gap = P["phiR"] * max(0.0, cov_T - cover) * lag["M_ann"] * e / 12
        need_fx = P["phiG"] * max(0.0, -TB_prev) * max(0.0, 1 - max(0.0, cover - cov_T) / cov_T)
        gross_fx = (need_fx + kG * P["aG"] * e * s["FXG"] + P["roll_ext"] * AMORT_L + res_gap) * avail * x.get("fx_mult", 1.0)
        repay_fx = kG * P["aG"] * e * s["FXG"] + AMORT_L
        CONC = x["conc"] * GDPp
        NFX_G = gross_fx - repay_fx                       # emprunts nets sur les marchés (dinars)
        dB = DEF - NFX_G - CONC + PURCH     # (le financement exceptionnel éventuel est retranché plus bas)
        # (2) financement direct du Trésor par la BCT (création monétaire par le déficit) : montants votés dans
        #     les lois de finances, plus l'écart du scénario et, pour l'État contracyclique, ses transferts
        fin_bct = (x.get("fin_bct", 0.0) + x.get("fin_bct_add", 0.0) * GDPp
                   + x.get("gc_bct", 0.0) * max(SB_cc, 0.0) + x.get("jub_comp", 0.0)) if cal else 0.0
        dBcb = max(0.0, fin_bct) + P["theta_cb"] * max(dB - max(0.0, fin_bct), 0.0)
        B1_T = P["omegaB"] * max(s["Dep1"] + s["B1"], 0.0)
        dB1 = 0.5 * (B1_T - s["B1"])

        # -------------------- 14. Reste du monde, balance des paiements
        X_nom = float(px @ Xr)
        TB = X_nom - M_total
        INC_out = INTFX.sum() + INT_FXG + P["i_conc"] * e * s["FXC"] + P["i_imf"] * e * s["FXI"] + INT_L \
            + Div_row.sum() \
            + iD * s["DepRoW"]
        INC_in = x["r_w"] * e * s["Res"] + INC_FSW
        REM = e * Rem_fx
        CA = TB - INC_out + INC_in + REM
        dDepRoW = P["nu_d"] * e * Rem_f * max(0.0, 1 - 3 * (prem - P["pr0"])) - (P["wd"] + x.get("wd_add", 0.0)) * s["DepRoW"]
        # devises détenues par H2 : flux en devises
        FX2_T = P["phi_fx2"] * YD[1] / e
        CONV = 0.5 * max(0.0, s["FX2"] - FX2_T)          # ventes de devises au système bancaire
        dFX2 = Rem_inf - M_inf - S_par_F - CONV
        FIN_in = NFX_G + CONC + NB_fx.sum() + FDI + dDepRoW - e * dFX2 - PURCH - INC_FSW + dAR   # fonds souverain, impayés
        dRes_d = CA + FIN_in                             # variation des réserves (en dinars)
        # financement exceptionnel : si les réserves passent sous le plancher, l'État emprunte
        # auprès d'un prêteur officiel (type FMI) le montant nécessaire
        Res_min = P["cov_min"] * (M_total / e) / 12
        Res_proj = s["Res"] + max(dt, 0.25) * dRes_d / e
        EM = max(0.0, (Res_min - Res_proj) / max(dt, 0.25)) * e if cal else 0.0
        FIN_in += EM
        dRes_d += EM
        dRes = dRes_d / e

        # -------------------- 15. Capacités de financement par secteur (vérification)
        NL1 = YD1 - Crealized[0] - Hs[0] + spec + wo_m + wo_cc
        NL2 = YD2 - Crealized[1] - Hs[1] + wo_cs
        NLF = (GIF - INV - land_buy + wo).sum()
        NLB = REb + RECAP + GAR                          # REb est déjà net des pertes sur créances
        NLG = REV - EXP + INC_FSW
        NLCB = CB_prof - CB_prof
        NLW = -CA
        sum_NL = NL1 + NL2 + NLF + NLB + NLG + NLCB + NLW

        # -------------------- 14b. Décomposition du solde courant (balance des paiements)
        X_vec = px * Xr
        # ventilation des intrants importés (calée sur les statistiques douanières 2024) : une partie est
        # de l'énergie (produits pétroliers) et une partie des services (fret, assurance, services aux
        # entreprises) ; le total des importations n'est pas modifié
        M_vec = M_vec.copy()
        rS, rE = P.get("part_mint_S", 0.0), P.get("part_mint_E", 0.0)
        M_vec[I] -= (rS + rE) * M_int; M_vec[S] += rS * M_int; M_vec[E] += rE * M_int
        GOODS = [A, I, E, C]
        BDP = dict(
            biens=float(X_vec[GOODS].sum() - M_vec[GOODS].sum()),
            biens_alimentaires=float(X_vec[A] - M_vec[A]),
            biens_energie=float(X_vec[E] - M_vec[E]),
            biens_industriels=float(X_vec[I] + X_vec[C] - M_vec[I] - M_vec[C]),
            services=float(X_vec[S] - M_vec[S]),
            interets_dette_ext=-float(INTFX.sum() + INT_FXG + P["i_conc"] * e * s["FXC"]
                                      + P["i_imf"] * e * s["FXI"] + INT_L + iD * s["DepRoW"]),
            dividendes_ide=-float(Div_row.sum()),
            revenus_reserves=float(INC_in),
            transferts_emigres=float(REM),
            exportations=float(X_nom), importations=float(M_total),
            exp_vec=X_vec.copy(), imp_vec=M_vec.copy(), intrants_importes=float(M_int),
        )
        tp = x.get("tour_prog", 0.0)
        BDP["tourisme"] = float(X_vec[S] * P["theta_tour"] * (1 + tp) / (1 + P["theta_tour"] * tp))
        BDP["revenus_primaires"] = BDP["interets_dette_ext"] + BDP["dividendes_ide"] + BDP["revenus_reserves"]
        BDP["ecart"] = BDP["biens"] + BDP["services"] + BDP["revenus_primaires"] + BDP["transferts_emigres"] - CA

        # -------------------- 14c. PIB par secteur (optique production) et emploi par branche
        VA_br = VAprod + margin                          # valeur ajoutée des branches marchandes (prix de base)
        SECT = dict(
            va=VA_br.copy(), va_inf=VAinf.copy(), va_adm=WG, va_fin=OCb, va_commerce_inf=cb_margin + PREM_F,
            impots_nets=float(VAT + vat_ev + TARIF - subsidy),
            NF=NF.copy(), NI=NI.copy(), NG=NG, LF=LF, U=U,
        )

        # -------------------- 15a. Distinction secteur public / secteur privé
        # Secteur public = administrations (État, collectivités, sécurité sociale) + entreprises publiques
        # (part θ_j de chaque branche formelle, STEG = 100 %) + banques publiques (θ_b). Banque centrale à part.
        thp = P["theta_pub"]; thb = P["theta_bank_pub"]
        S_G = REV - (EXP - INVG - INV_des - INV_irr - RECAP - GAR)  # épargne des administrations
        S_EP = float(thp @ GIF)                                      # autofinancement des entreprises publiques
        S_BP = thb * (REb + WOt)                                     # banques publiques (avant pertes)
        S_H = YD1 + YD2 - Crealized.sum()                            # ménages (formels + informels)
        S_FP = float((1 - thp) @ GIF)                                # entreprises privées
        S_BV = (1 - thb) * (REb + WOt)                               # banques privées
        I_G = INVG + INV_des + INV_irr
        I_EP = float(INVpub.sum())
        I_FP = float(INV.sum() - INVpub.sum())                       # dont investissement direct étranger
        I_H = float(Hs.sum())
        VA_pub = float(thp @ VAF) + WG + thb * OCb
        VA_priv = float((1 - thp) @ VAF) + float(VAinf.sum()) + (1 - thb) * OCb
        S_pub, S_priv = S_G + S_EP + S_BP, S_H + S_FP + S_BV
        I_pub, I_priv = I_G + I_EP, I_H + I_FP
        ecart_SI = (S_pub + S_priv) - (I_pub + I_priv) - CA          # identité épargne − investissement = solde courant
        PP = dict(S_G=S_G, S_EP=S_EP, S_BP=S_BP, S_H=S_H, S_FP=S_FP, S_BV=S_BV, I_G=I_G, I_EP=I_EP,
                  I_FP=I_FP, I_H=I_H, VA_pub=VA_pub, VA_priv=VA_priv, S_pub=S_pub, S_priv=S_priv,
                  I_pub=I_pub, I_priv=I_priv, ecart_SI=ecart_SI, INVpub=INVpub.copy())

        # PIB : optique dépense et optique revenu
        GDP_exp = Crealized.sum() + OCb + WG + Gpur_nom + INV_tot + X_nom - M_total
        GDP_inc = (VAprod.sum() + margin.sum() + WG + OCb + VAT + vat_ev + TARIF + cb_margin + PREM_F
                   - subsidy)
        GDPr = P.get("GDPr_scale", 1.0) * (float(P["va0"] @ Y) + NG * self.D0["WG"] / P["NG0"])
        # valeur ajoutée des banques et des autres activités financières (comptes nationaux), retirée des services
        # marchands à l'affichage ; aucun effet sur les calculs
        SECT["va_banques"] = float(OCb + Pb + WOt)
        SECT["va_finance"] = SECT["va_banques"] + P.get("fin_autres", 0.0) * float(GDP_exp)

        # -------------------- 15b. Prix et volumes du commerce extérieur
        X_vol = float(Xr.sum())                          # volumes exportés aux prix de base (prix 2024 = 1)
        Px = (X_nom / e) / max(X_vol, 1e-9)              # prix unitaire des exportations (devises)
        Pm = (M_total / e) / max(M_vol, 1e-9)            # prix unitaire des importations (devises)
        ToT = (Px / Pm) / P.get("ToT0", Px / Pm)         # termes de l'échange (2024 = 1)
        gain_TdE = X_vol * P.get("Px0", Px) * (ToT - 1)  # gain (+) ou perte (−) de termes de l'échange, en volume
        GDIr = GDPr + gain_TdE                           # revenu intérieur brut réel

        # -------------------- 16. Ratios
        Mann = M_total / e
        GDP = GDP_exp
        extd = (e * (s["FXG"] + s["FXC"] + s["FXI"] + s["FXL"].sum() + s["LFX"].sum()) + s["DepRoW"]) / max(GDPp, 1e-9)
        debt_pub = (s["B"] + e * (s["FXG"] + s["FXC"] + s["FXI"] + s["FXL"].sum())) / max(GDPp, 1e-9)
        CARv = s["Eq_b"] / max(Lh, 1e-9)
        besoin_cheque = dv("credit_cheque_menages") * lag["GDP"] / P.get("GDP0", lag["GDP"])

        # (1) crédit bancaire nouveau (flux net, Md TND par an) et (2) création monétaire par le déficit
        NBm = min(0.9, P["phi_m"] * (1 + x["mort_boost"]) * x.get("ltv_mult", 1.0) * (1 + P["tit_k"] * x.get("tit_add", 0.0))) * Hs[0] - P["am"] * s["Mort"]   # crédit immobilier net
        credit_flux = float((NB_dom - wo).sum()) + NBm - wo_m + dCC1 - wo_cc + dCS - wo_cs
        # (6) décomposition de l'inflation à la Kalecki : prix intérieurs (coût salarial unitaire × marge) et
        #     prix importés, dans l'indice des prix à la consommation
        cpi_dom = (1 - w_l) * float(cpi_w @ ((1 - mu_c) * pu * (1 + tv)))
        cpi_imp = (1 - w_l) * float(cpi_w @ (mu_c * p_impC * (1 + tv)))
        VAF_reel = float(((1 - sig) * P["va0"] * Y).sum())
        fl = dict(
            an=an + dt, Y=Y.copy(), res=res, sE=sE, shortE=shortE / max(Dm[E], 1e-9),
            # marché parallèle des devises : prix (prime), quantités (devises hors banques, transferts détournés,
            # commerce à la valise), conversions vers les banques et demande non servie ; il absorbe la demande de
            # devises que le change officiel, géré, ne satisfait pas
            PAR=dict(prime=prem, devises_hors_banques=e * s["FX2"], transferts_detournes=e * Rem_inf,
                     valise=cb_real_spend, conversions=e * CONV, fuite_reserves=e * (Rem_inf - CONV),
                     non_servi=gap_inf, part_transferts=s_inf, rationnement_entreprises=r_FX,
                     achats_entreprises=e * S_par_F, demande_entreprises=e * D_par_F, surcout_entreprises=PREM_F),
            KEEN=dict(credit_flux=credit_flux, fiat=dBcb, fin_bct=fin_bct, CC1=s["CC1"], dCC1=dCC1, i_CC=i_CC,
                      s_en=s_en, accM=s["accM"], p_land=s["p_land"], SB_cc=SB_cc, INT_CC=INT_CC,
                      cpi_dom=cpi_dom, cpi_imp=cpi_imp, WB_F=float(WB.sum()), VAF_nom=float(VAF.sum()),
                      VAF_reel=VAF_reel, NF=float(NF.sum())),
            VAF=VAF, VAinf=VAinf, GIF=GIF, pi_s=pi_s, dsr=dsr, dsr_agg=dsr_agg, kappa=kappa,
            INV=INV, Hs=Hs, C=Crealized, Cplan=Cplan, YD=YDv, SC=SCv.sum(), unemp=unemp, U=U, unemp_ins=unemp_ins,
            part_idx=LF_m / LF, LF_m=LF_m,
            lamF=lamF, lam_eff=lam_eff, remit2=remit2, remit1=remit1, GDP=GDP, GDP_inc=GDP_inc,
            GDPr=GDPr, M_cif=M_cif, M_total=M_total, TB=TB, CA=CA, CAR=CARv, extd=extd,
            debt_pub=debt_pub, fsw=e * s["FSW"] / max(GDPp, 1e-9), qf=QF,
            dette_ep=(float(P["theta_pub"] @ (s["L"] + e * s["LFX"])) + s.get("AR_E", 0.0)) / max(GDPp, 1e-9),
            ar_E=s.get("AR_E", 0.0), s_ar=s_ar, dAR=dAR, DE_TWh=Dm[E] / P["uE"], capE_TWh=capE_TWh, wbar=wbar, Xr=Xr,
            u_util=np.where(cap < 1e8, Y / np.maximum(cap, 1e-9), P["u0"]),
            shortA=Dm[A] / max(Y[A], 1e-9), capA=capA, water_gap=water_gap, OD=OD,
            Wsup=Wsup, WA=WA, need=need, WA_base=WA_base, VAprod=VAprod, margin=margin,
            REV_autres=OTH_p.copy(),
            REV_parts=dict(TVA=VAT, droits=TARIF, IR=tw * (WB.sum() + WG), CS=SCv.sum(),
                           IS=Tc.sum() + Tb, BC=CB_prof, energie=max(-subsidy, 0.0)),
            EXP_parts=dict(salaires=WG, achats=Gpur_nom, transferts=SB, pensions=SS,
                           subvention=max(subsidy, 0.0), interets=INT_G, invest=INVG + INV_des + INV_irr), Rem=REM, Rem_inf=e * Rem_inf, s_inf=s_inf,
            M_inf=e * M_inf, gap_inf=gap_inf, prem=prem, e=e, cpi=cpi, infl=infl_now,
            i_cb=i_cb, iL=iL, risk=risk, avail=avail, DEF=DEF, REV=REV, EXP=EXP,
            defaut=1.0 if en_defaut else 0.0, def_t=def_t, def_dec=s.get("def_dec", 0.0), arrieres=1.0 if susp else 0.0,
            subsidy=subsidy, sub_need=sub_need, RECAP=RECAP, wo=WOt, NI=NI.sum(), NF=NF.sum() + NG, NG=NG, LF=LF,
            sum_NL=sum_NL, PP=PP,
            CHQ=dict(besoin=besoin_cheque, cheque=s["TC_H"], formel=s["CS"], non_couvert=besoin_cheque - s["TC_H"] - s["CS"],
                     impulsion=dTC_H + dCS, i_CS=i_CS, pertes=wo_cs, garantie=GAR,
                     credit_F=float(sub_F.sum()), perte_invest_F=float((perte_F - sub_F).sum()) if (x["reforme_cheque"] > 0 and an < 2026) else 0.0), BDP=BDP, SECT=SECT, GAS=GAS, GAS_g=GAS_g, CARB=CARB, mig=mig, NI_m=NI_m, MIG_fx=MIG_fx, sur_A=sur_A, sur_E=sur_E, SUR=SUR_A + CARB * sur_E / (1 + sur_E),
            DEXT=dict(amort_existante=AMORT_L, interets_existante=INT_L, nouveaux_emprunts=gross_fx,
                      interets_nouvelle=INT_FXG + P["i_conc"] * e * s["FXC"] + P["i_imf"] * e * s["FXI"],
                      encours_existante=e * float(s["FXL"].sum()),
                      encours_nouvelle=e * (s["FXG"] + s["FXC"] + s["FXI"]), taux_nouveaux=iFXG,
                      encours_cat={c: e * float(sum(s["FXL"][k] for k, t in enumerate(self.tranches)
                                                    if t["cat"] == c)) for c in dx.CATEGORIES}), gas_share=gas_share, WB=WB.sum(), GOS=GOS,
            X_vol=X_vol, M_vol=M_vol, Px=Px, Pm=Pm, ToT=ToT, gain_TdE=gain_TdE, GDIr=GDIr,
            X_nom=X_nom, px=px.copy(),
            FDI=FDI, dRes=dRes, INC_out=INC_out, spec=spec, Mann=Mann, FN=FN, NB_fx=NB_fx,
            NB_dom=NB_dom, dDepF=dDepF, NP=NP, DEP=DEP, Div=Div, RE=RE, Tc=Tc,
            banque=dict(Pb=Pb, REb=REb, Tb=Tb, Lh=Lh, tc=tcorp, FEEb=FEEb, OCb=OCb, wo=WOt, int_L=iL * Lsum, int_M=iM * s["Mort"] + i_CS * s["CS"],
                        int_B=iB * Bb, int_D=iD * Dep_tot, int_adv=adv_rate * s["Adv"]),
            NPF_priv=NPF_priv, PNb=Pb - Tb, EQI=EQI,
        )

        # profils de Minsky et crédit au secteur privé (stocks de début de trimestre, comme les intérêts)
        PRIV = [A, I, C, S]
        fl["IDE"] = dict(attract=attract, fdi_eff=fdi_eff, XFE=XFE, M_FE=M_FE, KFE=s.get("KFE", 0.0))
        fl["MK"] = dict(CF=(GOS - Tc + INTD)[PRIV], INT=(INTL + INTFX)[PRIV], D=(s["L"] + e * s["LFX"])[PRIV])
        fl["cr_ratio"] = (s["L"].sum() + e * s["LFX"].sum() + s["Mort"] + s["CS"] + s["CC1"]) / max(GDP, 1e-9)
        # crédit au secteur privé hors entreprises publiques (affichage ; leur dette est classée dans la dette publique
        # élargie) ; cr_ratio total reste celui des calculs
        fl["cr_ratio_prive"] = fl["cr_ratio"] - float(P["theta_pub"] @ (s["L"] + e * s["LFX"])) / max(GDP, 1e-9)
        if not mise_a_jour:
            return fl

        # ==================== 17. MISE À JOUR DES STOCKS =================================
        e_old = s["e"]
        # revalorisation : réserves de la banque centrale
        NWcb_flow = s["NWcb"] + (e - e_old) * s["Res"]
        # entreprises
        s["L"] = s["L"] + dt * (NB_dom - wo)
        s["CG"] = s["CG"] + dt * dCG
        s["LFX"] = s["LFX"] + dt * NB_fx / e
        s["DepF"] = s["DepF"] + dt * (dDepF + extra_dep)
        s["K"] = s["K"] + dt * (INV / pK - P["delta"] * s["K"])
        # logements et équipements publics, en volume (prix de 2024), aux prix de leurs investissements
        pKh, pKg = pK_of("hous"), pK_of("gov")
        s["KH"] = s["KH"] + dt * (Hs / pKh - P["delta_h"] * s["KH"])
        s["KG"] = s["KG"] + dt * ((INVG + INV_des + INV_irr) / pKg - P["delta_g"] * s["KG"])
        s["pKh"], s["pKg"] = pKh, pKg
        s["K"][E] = 0.0
        s["Kg"] = s["Kg"] + dt * dKg_eff
        s["Kr"] = s["Kr"] + dt * dKr_eff
        s["EqRoW"] = s["EqRoW"] + dt * FDI
        # foncier
        dland = spec / s["p_land"]
        s["Land_F"] += dt * dland
        s["Land_H"] -= dt * dland
        # ménages
        # (4) prix de l'immobilier : inflation + effet de l'accélération du crédit immobilier (Keen) + achats
        #     spéculatifs de terrains ; l'accélération est la variation du flux de crédit en points de PIB par an
        flowM = (NBm - wo_m) / max(GDP, 1e-9)
        acc_brut = (flowM - lag["flowM"]) / dt if (cal and lag.get("flowM") is not None and dt > 0) else 0.0
        s["accM"] = s["accM"] + dt * P["beta_acc"] * (acc_brut - s["accM"])
        g_land = P["eps_land"] * spec / (s["p_land"]) + infl_now + P["kH"] * s["accM"]
        g_land = float(np.clip(g_land, -0.30, 0.50))
        s["p_land"] = s["p_land"] * (1 + dt * g_land)
        s["Mort"] = s["Mort"] + dt * (NBm - wo_m)
        s["CC1"] = s["CC1"] + dt * (dCC1 - wo_cc)
        s["B1"] = s["B1"] + dt * dB1
        # retraits en billets : les ménages convertissent une partie de leurs dépôts en monnaie fiduciaire
        cash_T = (x["k_cash"] + x.get("reforme_cheque", 0.0) * P.get("k_cheq", 0.0)) * GDP
        dCash1 = P["beta_cash"] * (P["part_cash_H1"] * cash_T - s["Cash1"])
        dCash2 = P["beta_cash"] * ((1 - P["part_cash_H1"]) * cash_T - s["Cash2"])
        s["Cash1"] = s["Cash1"] + dt * dCash1
        s["Cash2"] = s["Cash2"] + dt * dCash2
        s["Dep1"] = s["Dep1"] + dt * (NL1 - wo_m - wo_cc - dB1 + NBm + dCC1 - dCash1 - EQI)
        s["FX2"] = s["FX2"] + dt * dFX2
        s["Dep2"] = s["Dep2"] + dt * (NL2 - wo_cs + dTC_H + dCS - e * dFX2 - dCash2)
        s["TC_H"] = s["TC_H"] + dt * dTC_H
        s["CS"] = s["CS"] + dt * (dCS - wo_cs)
        s["C"] = Cplan.copy()
        # État
        s["B"] = s["B"] + dt * (dB - EM)
        s["FXI"] = s["FXI"] + dt * EM / e
        s["Bcb"] = s["Bcb"] + dt * dBcb
        s["FXG"] = s["FXG"] + dt * (gross_fx - kG * P["aG"] * e * s["FXG"]) / e   # nouveaux emprunts (net)
        s["FXG"] = s["FXG"] + dt * (1 - kG) * iFXG * s["FXG"]                 # intérêts capitalisés (arriérés)
        s["FXC"] = s["FXC"] + dt * CONC / e
        s["FSW"] = s["FSW"] + dt * (PURCH + INC_FSW) / e
        # impayés de la STEG ; au-delà de ar_bail, l'État reprend ses dettes bancaires (en obligations) et ses impayés
        # (en dette extérieure) : reclassement de passifs, sans flux de l'exercice
        s["AR_E"] = s.get("AR_E", 0.0) + dt * dAR
        REPRISE = 0.0
        if cal and s["AR_E"] / max(GDPp, 1e-9) > P["ar_bail"]:
            REPRISE = s["L"][E] + s["AR_E"]
            s["B"] = s["B"] + s["L"][E]
            s["FXG"] = s["FXG"] + s["AR_E"] / e
            s["L"][E] = 0.0
            s["AR_E"] = 0.0
        s["ep_ratio"] = (float(P["theta_pub"] @ (s["L"] + e * s["LFX"])) + s["AR_E"]) / max(GDPp, 1e-9)
        s["FXL"] = s["FXL"] - dt * P_leg + dt * k_susp * taux_leg * s["FXL"]   # intérêts capitalisés (arriérés)
        # mémoire du risque (demi-vie rk_hl) et horloge du défaut
        s["risk_m"] = max(risk_brut - P["rk0"] if risk_brut > P["rk_crise"] else 0.0,
                          s.get("risk_m", 0.0) * float(np.exp(-np.log(2) * dt / P["rk_hl"])))
        if en_defaut:
            s["def_t"] = def_t + dt
        # reste du monde
        s["DepRoW"] = s["DepRoW"] + dt * dDepRoW
        s["Res"] = s["Res"] + dt * dRes
        # banques
        s["Eq_b"] = s["Eq_b"] + dt * (REb + RECAP + GAR)
        Bb_new = s["B"] - s["B1"] - s["Bcb"]
        Dep_tot_new = s["Dep1"] + s["Dep2"] + s["DepF"].sum() + s["DepRoW"]
        s["Rb"] = P["rho_r"] * Dep_tot_new
        s["Adv"] = s["L"].sum() + s["Mort"] + s["CS"] + s["CC1"] + Bb_new + s["Rb"] - Dep_tot_new - s["Eq_b"]
        # banque centrale : équation redondante
        NWcb_stock = e * s["Res"] + s["Bcb"] + s["Adv"] - s["Rb"] - s["Cash1"] - s["Cash2"]
        s["NWcb"] = NWcb_flow
        # physique
        s["Dcap"] = s["Dcap"] + dt * x["des_add"]
        s["NA"] = NF[A] + NI[A]
        s["Aq"] = max(0.0, s["Aq"] + dt * (P["rech"] * rain - OD))
        sal = P["sal0"] + P["sal1"] * OD / P["OD_max"]
        s["Lirr"] = s["Lirr"] + dt * (-sal * s["Lirr"] + x["irr_land"])
        s["Lrain"] = s["Lrain"] * (1 - dt * P["lrain_loss"])
        s["rain_dam"] = rain_dam
        # investissement étranger exportateur : référence de l'attractivité, usines en construction puis en
        # production
        if x.get("ide_endo", 0.0) > 0:
            if s.get("ide_ref") is None:
                s["ide_ref"] = [s["rerI"], prem, risk]
            arrivee = P["ide_sm"] * (attract - 1.0) * P["fdi"] * lag["GDP"] / pK
            mise_en_service = s["KFE_b"] / P["ide_Tb"]
            s["KFE_b"] = s["KFE_b"] + dt * (arrivee - mise_en_service)
            s["KFE"] = s["KFE"] + dt * (mise_en_service - P["delta"][I] * s["KFE"])
            s["ide_t"] = s["ide_t"] + dt
        s["rerI"] = float(rer[I])
        # démographie et migrations
        emig = (P["m_base"] + P["m_u"] * max(0.0, unemp - P["u_m"])) * LF
        s["Migr"] = s["Migr"] + dt * (emig - P["m_ret"] * s["Migr"])
        s["LF"] = LF + dt * (P["g_LF"] * LF - emig - x.get("lf_out", 0.0))
        # découragement : la part découragée suit le chômage lissé, avec retard
        u_s = s.get("part_us", unemp)
        s["part_us"] = u_s + dt * (unemp - u_s) / P.get("part_tau", 1.0)
        d_p0 = s.get("part_d", P.get("part_d0", 0.0))
        s["part_d"] = d_p0 + dt * P.get("part_beta", 0.0) * (P.get("part_k", 0.0) * max(0.0, u_s - P.get("part_u0", 0.16)) - d_p0)
        s["Pop"] = s["Pop"] * (1 + dt * P["g_pop"])
        s["NG"] = NG
        # informalité
        lamF0 = P.get("lamF0", lamF)
        sigT = P["sig0"] * (1 + P["sig1"] * (lamF0 - lamF) / lamF0) * x["form"]
        s["sig"] = np.clip(sig + dt * P["beta_sig"] * (sigT - sig), 0.0, 0.9)
        s["sig"] = np.maximum(s["sig"], sig - dt * P["sig_vmax"])   # formalisation : au plus sig_vmax par an
        s["sig"][E] = 0.0
        # prix, salaires, taux, change
        s["p"] = p; s["p_adm"] = p_adm; s["w"] = w; s["wG"] = wG; s["a"] = a; s["aI"] = aI
        s["cong_app"] = cong
        s["div_pub"] = Div_pub.copy()
        if "fe_K" in s:
            s["fe_K"] = fe["K_new"]; s["fe_padm"] = fe["padm_new"]; s["fe_padmC"] = fe["padmC_new"]; s["fe_d"] = fe["d"]
            lag["fe_s"] = fe["s"]
            if "q" in fe:
                n_l = int(P.get("fe_lag", 4))
                s["fe_qq"] = (s.get("fe_qq", []) + [fe["q"]])[-n_l:] if n_l > 0 else []
                if fe["q"] is not None and x.get("fe_an_ref") is not None and int(np.floor(an + 1e-9)) == x["fe_an_ref"]:
                    s["fe_qsum"] = [a + b for a, b in zip(s.get("fe_qsum", [0.0] * 4), fe["q"])]
                    s["fe_qn"] = s.get("fe_qn", 0) + 1
                    s["fe_qref"] = [v / s["fe_qn"] for v in s["fe_qsum"]]
        s["e"] = e; s["prem"] = prem; s["pw"] = pw; s["pwx"] = pwx; s["pw_m"] = pw_m; s["Yw"] = Yw; s["wEU"] = wEU
        s["i_cb"] = i_cb; s["i_base"] = i_base; s["iL"] = iL; s["iD"] = iD; s["iB"] = iB; s["iFXG"] = iFXG; s["iFXF"] = iFXF
        s["mu_c"] = mu_c
        if "p_impC" in s:
            s["p_impC"] = p_impC
        if "loyer" in s and P.get("loy_ref") is not None:
            s["loyer"] = loyer; s["loyer_ins"] = loyer_ins
        s["t"] = an + dt
        # contreparties de la masse monétaire (fin de période, identité exacte du bilan consolidé banques + BCT) :
        # M2 = crédit au secteur privé + créances sur l'État + avoirs extérieurs nets − fonds propres et autres
        fl["gap_int"] = gap_int; fl["rupt_in"] = rupt_in
        fl["MON"] = dict(M2=(1 - P["part_dep1_hors_m3"]) * s["Dep1"] + s["Dep2"] + s["DepF"].sum() + s["Cash1"] + s["Cash2"],
                         credit_prive=s["L"].sum() + s["Mort"] + s["CS"] + s["CC1"],
                         creances_etat=s["B"] - s["B1"], avoirs_ext=e * s["Res"],
                         autres=-(s["Eq_b"] + s["NWcb"] + s["DepRoW"] + P["part_dep1_hors_m3"] * s["Dep1"]))
        s["INVp"] = INVp_new
        s["YDp"] = YDp_new
        if "E_Ls" in s and "PER0" in P:
            self._bourse(fl, x, an, dt, NPF_priv, Pb - Tb, iB, unemp, prem, GDP, cpi, EQI, INV)
        else:
            lag["M2"] = fl["MON"]["M2"]
        # retards
        lag["lam_prev"] = lag["lam"]
        lag["flowM"] = flowM
        lag.update(YD=YDv, VAF=VAF, GIF=GIF, pi_s=pi_s, dsr=dsr, dsr_agg=dsr_agg, SC=SCv.sum() * P["tau_sc"] / tsc,
                   unemp=unemp, U=U, lamF=lamF, lam=lam_eff, remit2=remit2, GDP=GDP, M_ann=Mann,
                   TB=TB, CAR=s["Eq_b"] / max(s["L"].sum() + s["Mort"] + s["CS"] + s["CC1"], 1e-9),
                   extd=(e * (s["FXG"] + s["FXC"] + s["FXI"] + s["FXL"].sum() + s["LFX"].sum()) + s["DepRoW"]) / max(GDP, 1e-9),
                   debt=(s["B"] + e * (s["FXG"] + s["FXC"] + s["FXI"] + s["FXL"].sum())) / max(GDP, 1e-9),
                   DE_TWh=Dm[E] / P["uE"], wbar=wbar, X=Xr_tend if imposer is None else Xr, Y=Y.copy(),
                   u_util=fl["u_util"], shortA=fl["shortA"], dRes=dRes, gap_inf=gap_inf,
                   g_land=g_land, C=Crealized, gas_share=gas_share, avail=avail, sub_gap=sub_gap,
                   part_par_F=S_par_F / max(float(P["m_int"] @ Y) * pw_m, 1e-12), gap_int=gap_int)
        lag["cover"] = s["Res"] / max(Mann / 12, 1e-9)
        # réserves sans pénuries : importations rationnées (alimentation encadrée, énergie) cumulées depuis 2022
        M_rat = M_pen + GAS * (1 - s_en) / max(s_en, 0.2)
        if mise_a_jour:
            if "cum_rat" not in s:
                s["cum_rat"] = P.get("rat_hist", 0.0) * M_pen / max(s_pen, 1e-9) / e if s_pen > 0 else 0.0
            s["cum_rat"] = s["cum_rat"] + dt * M_rat / e
        cum_rat = s.get("cum_rat", 0.0)
        cover_sr = (s["Res"] - cum_rat) / max((Mann + M_rat / e) / 12, 1e-9)
        DS_ext = (AMORT_L + INT_L + INT_FXG + P["i_conc"] * e * s["FXC"] + P["i_imf"] * e * s["FXI"]) / e
        cover_net = (s["Res"] - DS_ext) / max(Mann / 12, 1e-9)
        fl.update(cpi_loy=cpi_loy, loyer=loyer, loyer_ins=loyer_ins, loyer_T=loyer_T, credit_logement_pib=m_r,
                  **self._acces_logement(iM, wbar, p_land_0))
        fl.update(M_rat=M_rat, cum_rat=e * cum_rat, cover_sr=cover_sr, cover_net=cover_net, s_pen=s_pen,
                  fe_K=s.get("fe_K", 1.0), fe_s=fe["s"], fe_d=fe["d"], fe_marge=fe["marge"], fe_prime=fe["prime"],
                  carb_part=c_f, carb_val=c_f * P.get("cf_phi", 0.0) * spendE0,
                  carb_rente=(1 - P.get("cf_kfx", 0.0)) * c_f * P.get("cf_phi", 0.0) * spendE0)
        hist = lag["cpi_hist"]
        hist.append(cpi); hist.pop(0)
        lag["infl"] = cpi / hist[0] - 1                   # glissement annuel (4 trimestres)

        # -------------------- 18. Vérifications de cohérence stock-flux
        self.verif.append(dict(an=an + dt, somme_capacites_financement=sum_NL,
                               ecart_banque_centrale=NWcb_stock - NWcb_flow,
                               ecart_PIB=GDP_exp - GDP_inc, ecart_epargne_invest=ecart_SI))
        # enregistrement des stocks utiles
        fl.update(Res=s["Res"], cover=lag["cover"], L=s["L"].sum(), LFX=e * s["LFX"].sum(),
                  Mort=s["Mort"], B=s["B"], FXG=e * (s["FXG"] + s["FXC"] + s["FXI"] + s["FXL"].sum()), FXI=e * s["FXI"], EM=EM, Eq_b=s["Eq_b"],
                  Adv=s["Adv"], Cash=s["Cash1"] + s["Cash2"], TC_H=s["TC_H"], dTC_H=dTC_H, CS=s["CS"], Dep_tot=Dep_tot_new, NWcb=s["NWcb"],
                  Kg=s["Kg"], Kr=s["Kr"], Dcap=s["Dcap"], Aq=s["Aq"],
                  Lirr=s["Lirr"], sig=s["sig"].copy(), Migr=s["Migr"], p_land=s["p_land"],
                  DepRoW=s["DepRoW"], FX2=e * s["FX2"], L_C=s["L"][C], Land_F=s["Land_F"],
                  debt_pub_now=lag["debt"], extd_now=lag["extd"], CAR_now=lag["CAR"])
        # -------------------- 19. Indicateurs de crise (Minsky, Goodwin, Keen)
        MK, cr_ratio = fl["MK"], fl["cr_ratio"]
        if "cr_tr" in s:
            if mise_a_jour:
                s["cr_tr"] = s["cr_tr"] + dt * (cr_ratio - s["cr_tr"]) / P["cr_tau"]
                s["u_lis"] = s["u_lis"] + dt * (unemp - s["u_lis"])     # chômage moyen de l'année écoulée
            hed, spe, pon = minsky_parts(MK, P["minsky_sigma"], P["minsky_mat"])
            VAFt = max(VAF.sum(), 1e-9)
            fl["CRISE"] = dict(
                lam=lam_eff, omega=float((WB.sum() + SCv.sum()) / VAFt), pi_agg=float(NP.sum() / VAFt),
                dette_privee=cr_ratio, cr_tendance=s["cr_tr"], cr_gap=cr_ratio - s["cr_tr"],
                hedge=hed, speculatif=spe, ponzi=pon, iB=iB, g_land_reel=g_land - lag["infl"],
                RECAP=RECAP, recap_prog=REC_P, ccyb=s.get("ccyb", 0.0), jubile=x.get("jub_comp", 0.0),
                dsr_E=float((INTL[E] + INTFX[E]) / max(GOS[E], 1e-9)) if GOS[E] > 0 else 2.0)
        # -------------------- 20. Inflation par catégorie de ménages, inégalités, pauvreté par région (satellite)
        fl["INV_priv"] = float(INVp_new[MARCH].sum()) if imposer is None else 0.0
        if "dist" in P and mise_a_jour and "cr_tr" in s:
            s.setdefault("dist", {})
            fl["DIST"] = _dist.pas_distribution(P["dist"], s["dist"], pc, Crealized, s["Pop"], lamF,
                                                (NI.sum() + U) / LF, cpi, infl_now,
                                                x.get("dist_g_enc", P["dist"]["g_enc"]), dt, True,
                                                an=an + dt, prem=prem, cover=lag["cover"], e=e, pwA=float(pw[A]),
                                                pen_add=x.get("dist_penurie_add", 0.0),
                                                s_force=fe["s"] if "fe_K" in s else None,
                                                loyer=loyer if w_l > 0 else None, loyer_ins=loyer_ins if w_l > 0 else None,
                                                w_loyer=w_l, va=SECT["va"], va_adm=float(SECT["va_adm"]), gdp=float(GDP),
                                                reg_loc=x.get("reg_loc", 0.0), reg_deconc=x.get("reg_deconc", 0.0),
                                                pereq=max(0.0, x.get("pereq", 0.0)), fonds=FUND,
                                                pole=(x.get("pole_no_A", 0.0), x.get("pole_no_I", 0.0)),
                                                libye=(0.7 * LIB["x"], 0.3 * LIB["x"] + LIB["btp"], LIB["rem"]))
            lag["s_pen"] = fl["DIST"]["penurie"] if P.get("pen_core", 1.0) else P.get("pen_cal", 0.0)
            lag["cong"] = fl["DIST"]["reg_cong"]
            lag["cr_gap"] = cr_ratio - s["cr_tr"]; lag["ponzi"] = pon
            lag["g_land_r"] = g_land - lag["infl"]; lag["RECAP"] = RECAP
        return fl

    def _regles(self, x, an):
        """Règles de prévention des crises (actives à partir de an_regles si le scénario les demande).
        Elles lisent les indicateurs du trimestre précédent."""
        P, s, lag = self.P, self.s, self.lag
        if an < P["an_regles"] - 1e-9:
            return x
        if x.get("regle_ccyb", 0.0) > 0:
            # coussin contracyclique : exigence de fonds propres relevée quand le crédit s'écarte de sa
            # tendance, libérée dès que les signes de crise apparaissent
            if lag.get("ponzi", 0.0) > P["ccyb_rel"] or lag.get("RECAP", 0.0) > 0:
                s["ccyb"] = 0.0
            else:
                s["ccyb"] = P["ccyb_max"] * float(np.clip((lag.get("cr_gap", 0.0) - P["ccyb_lo"])
                                                          / (P["ccyb_hi"] - P["ccyb_lo"]), 0.0, 1.0))
            x["CAR_T_add"] = x.get("CAR_T_add", 0.0) + s["ccyb"]
            x["rationing_off"] = False                   # le superviseur fait respecter les règles prudentielles
        if x.get("regle_ltv", 0.0) > 0:
            # crédit immobilier et à la consommation freinés quand l'immobilier s'emballe
            f = float(np.clip((lag.get("g_land_r", 0.0) - P["ltv_seuil"]) / P["ltv_plage"], 0.0, 1.0))
            x["ltv_mult"] = 1 - P["ltv_coupe"] * f
            x["cc_relax"] = x.get("cc_relax", 0.0) - 0.3 * f
        if x.get("regle_reserves", 0.0) > 0:
            x["cov_T_add"] = x.get("cov_T_add", 0.0) + P["cov_T_regle"]
        if x.get("regle_budget", 0.0) > 0:
            # stabilisateurs renforcés financés par emprunt, frein quand la dette dépasse 90 % du PIB
            x["gc_on"] = 1.0; x["gc_bct"] = 0.0
            # clause de sauvegarde : pas de consolidation quand le chômage monte
            frein = float(np.clip((lag["debt"] - P["frein_lo"]) / (P["frein_hi"] - P["frein_lo"]), 0.0, 1.0))
            x["fc_mult"] = 0.0 if lag["unemp"] > s.get("u_lis", lag["unemp"]) + 0.0025 else P["frein_fc"] * frein
        if x.get("regle_jubile", 0.0) > 0:
            # allègement de dette (Keen) : une fois, pendant un an, dès que la part Ponzi dépasse le seuil ou
            # que l'État doit recapitaliser les banques ; l'État compense les banques, la BCT le finance
            if s.get("jub_fait", 0.0) == 0.0 and (lag.get("ponzi", 0.0) > P["jub_seuil"] or lag.get("RECAP", 0.0) > 0):
                s["jub_fait"] = 1.0; s["jub_debut"] = an
            if s.get("jub_debut", -1.0) >= 0 and an < s["jub_debut"] + 1.0 - 1e-9:
                w = np.zeros(NB)
                for j in (A, I, C, S):
                    w[j] = P["jub_frac"] * s["L"][j]
                x["wo_extra"] = np.asarray(x.get("wo_extra", np.zeros(NB))) + w
                x["jub_comp"] = float(w.sum())
        return x
