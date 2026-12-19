# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Équations et paramètres de MOSAIC-K, pour l'onglet « Équations et paramètres » du simulateur.

Les équations sont écrites en LaTeX ci-dessous, fidèlement à moteur.js / modele.py, puis converties
en MathML par pandoc au moment de l'assemblage (construire.py) : la page reste autonome, hors ligne,
et le navigateur affiche une vraie notation mathématique.

Conventions : j ∈ {A, I, E, C, S} indice les branches ; X_{-1} est la valeur du pas précédent ;
Ẋ = dX/dt, intégré par Euler explicite au pas Δt = 0,25 an.
"""
import json
import re
import subprocess

# ------------------------------------------------------------------------------------------------
# Chaque bloc : titre, phrase d'introduction, équations [(LaTeX, commentaire)], paramètres
# [(code dans ET.P, symbole LaTeX, signification, unité)].
BLOCS = [
  {
    "id": "schema", "titre": "Schéma numérique et conventions",
    "intro": "Le modèle est un système d'équations différentielles ordinaires (version de novembre 2026, avec les idées de Steve Keen sur le crédit, la monnaie publique, l'énergie et les prix d'actifs) couplé à des relations algébriques (comptables et de comportement). Il est intégré trimestre par trimestre de 2024 à 2037.",
    "eqs": [
      (r"\dot X \equiv \frac{dX}{dt} = f\big(X,\,Z(t)\big)", "X : vecteur d'état (stocks, prix, taux, capacités) ; Z : hypothèses exogènes du scénario."),
      (r"X_{t+\Delta t} = X_t + \Delta t\; f\big(X_t,\,Z_t\big), \qquad \Delta t = 0{,}25", "Schéma d'Euler explicite, pas trimestriel."),
      (r"\dot X = \beta\,\big(X^{*} - X\big)", r"Forme générique d'ajustement partiel : $X$ rejoint sa cible $X^{*}$ à la vitesse $\beta$ (par an)."),
      (r"\frac{\dot X}{X} = g \;\Longleftrightarrow\; X_{t+\Delta t} = X_t\,(1 + \Delta t\, g)", "Les variables en croissance (prix mondiaux, productivité, salaires) suivent une équation en taux de croissance."),
    ],
    "params": [
      ("dt", r"\Delta t", "Pas de temps", "an"),
      ("an0", r"t_0", "Année de départ", ""),
      ("an1", r"t_1", "Année de fin", ""),
    ],
  },
  {
    "id": "monde", "titre": "Environnement mondial",
    "intro": "Prix et demande mondiaux, exogènes ; leurs trajectoires viennent du scénario.",
    "eqs": [
      (r"\frac{\dot p^{w}_{j}}{p^{w}_{j}} = \pi^{w} + \pi^{\mathrm{alim}}_{j} + g^{\mathrm{p\acute{e}t}}_{j}, \qquad \frac{\dot p^{wx}_{j}}{p^{wx}_{j}} = \pi^{w} + x^{\mathrm{prime}}_{j} + g^{\mathrm{p\acute{e}t}}_{j}", "Prix mondiaux à l'importation et à l'exportation (la prime alimentaire touche A, le choc pétrolier touche E)."),
      (r"\frac{\dot Y^{w}}{Y^{w}} = g^{w}, \qquad \frac{\dot w^{UE}}{w^{UE}} = \pi^{w} + 0{,}01", "Demande mondiale et salaires européens (moteur des transferts)."),
      (r"p^{w}_{\mathrm{gaz}} = I^{\mathrm{gaz}}\,(1+\pi^{w})^{\,t-t_0}, \qquad s_{\mathrm{imp}} = \min\!\big(0{,}95;\; s_{\mathrm{imp},0}\,(1+g_{sdg})^{\,t-t_0}\big)", "Prix du gaz importé et part importée du gaz consommé (déclin de la production nationale)."),
    ],
    "params": [
      ("s_imp0", r"s_{\mathrm{imp},0}", "Part importée du gaz en 2024", ""),
      ("g_sdg", r"g_{sdg}", "Croissance de la part importée du gaz", "/an"),
      ("g_int", r"g_{\mathrm{int}}", "Intensité gazière de la production électrique", ""),
    ],
  },
  {
    "id": "salaires", "titre": "Productivité et salaires (Goodwin-Keen)",
    "intro": "La courbe de Phillips non linéaire relie la croissance des salaires au taux d'emploi effectif ; elle est le cœur cyclique du modèle de Goodwin repris par Keen.",
    "eqs": [
      (r"\frac{\dot a_{j}}{a_{j}} = g_{a,j}, \qquad \frac{\dot a^{I}}{a^{I}} = g_{aI}", "Productivité du travail formel (par branche) et informel."),
      (r"\Phi(\lambda) = \varphi_1\left[\frac{1}{(1-\lambda)^2} - \frac{1}{(1-\lambda_0)^2}\right], \qquad \lambda = \min(\lambda^{\mathrm{eff}}_{-1};\,0{,}97)", r"Courbe de Phillips de Keen, nulle au taux d'emploi de référence $\lambda_0$."),
      (r"\frac{\dot w_{j}}{w_{j}} = \operatorname{clip}\Big(\theta_a\, g_{a,j} + \Phi(\lambda) + \varphi_{\dot\lambda}\,\dot\lambda + \gamma\,\pi_{-1} + (1-\gamma)\,\pi^{T};\; -0{,}10;\; 0{,}40\Big)", "Salaire nominal formel : partage des gains de productivité, tension du marché du travail, variation du taux d'emploi (troisième facteur de Phillips 1958, repris par Keen), indexation partielle sur l'inflation passée et ancrage sur la cible."),
      (r"\frac{\dot w_{G}}{w_{G}} = \gamma_G\,\pi_{-1} + (1-\gamma_G)\,\pi^{T}", "Salaire de la fonction publique."),
      (r"\lambda^{\mathrm{eff}} = \frac{N^{F} + N_{G} + \psi_{\mathrm{inf}}\,N^{I}}{LF}", "Taux d'emploi effectif : l'emploi informel pèse moins sur les salaires."),
    ],
    "params": [
      ("g_a", r"g_{a,j}", "Croissance de la productivité formelle", "/an"),
      ("g_aI", r"g_{aI}", "Croissance de la productivité informelle", "/an"),
      ("phi1", r"\varphi_1", "Pente de la courbe de Phillips (estimée)", ""),
      ("lam0", r"\lambda_0", "Taux d'emploi effectif de référence (Φ = 0)", ""),
      ("theta_a", r"\theta_a", "Répercussion de la productivité sur les salaires (estimée)", ""),
      ("gamma", r"\gamma", "Indexation sur l'inflation passée (estimée)", ""),
      ("pi_T", r"\pi^{T}", "Cible / ancrage d'inflation", "/an"),
      ("gammaG", r"\gamma_G", "Indexation des salaires publics", ""),
      ("psi_inf", r"\psi_{\mathrm{inf}}", "Poids de l'emploi informel dans λ", ""),
      ("phi_dlam", r"\varphi_{\dot\lambda}", "Effet de la variation du taux d'emploi (Phillips 1958 ; retenu dans l'intervalle de confiance)", "an"),
    ],
  },
  {
    "id": "change", "titre": "Change, marché parallèle et taux d'intérêt",
    "intro": "Change géré par la Banque centrale selon la couverture des réserves ; prime du marché parallèle ; taux directeur fixé par la BCT (exogène) ; prime de risque pays et accès logistique aux marchés.",
    "eqs": [
      (r"\frac{\dot e}{e} = \operatorname{clip}\!\Big(k_{e1}\tfrac{\max(0,\,-\dot R_{-1})}{M_{-1}} - 0{,}10\,\tfrac{\max(0,\,\mathrm{cov}-\mathrm{cov}_{hi})}{\mathrm{cov}_{hi}} + k_{e2}(\pi_{-1}-\pi^{w}) + k_{e3}\max\!\big(0,\,1-\tfrac{\mathrm{cov}}{\mathrm{cov}_{fl}}\big);\,-0{,}10;\,0{,}60\Big)", "Dépréciation du dinar : pertes de réserves, différentiel d'inflation, couverture sous le plancher."),
      (r"\dot{pr} = \beta_{pr}\,\big(pr^{*} - pr\big), \qquad pr^{*} = pr_0 + pr_1\max\!\big(0,\,1-\tfrac{\mathrm{cov}}{4}\big) + pr_2\, \mathrm{gap}^{\mathrm{inf}}_{-1}, \quad pr\in[0;\,1{,}5]", "Prime du marché parallèle des devises."),
      (r"i_{cb}(t) = \bar i^{\,BCT}(t) + x^{cb}", r"Taux directeur exogène : décisions de la BCT (8 % en 2024, 7,5 % à partir du 26 mars 2025, 7 % depuis le 31 décembre 2025, maintenu ensuite), plus l'écart $x^{cb}$ choisi dans le scénario. Ce n'est pas une variable d'ajustement : il ne réagit ni à l'inflation ni au change."),
      (r"\dot i_{L} = \frac{1}{T_L}\big(i_{cb} + s_L - i_L\big), \qquad s_L = \max\!\big(0{,}005;\; s_{L0} + 10\,s_{L1}(dsr_{-1} - dsr_0) + x^{\mathrm{cr}}\big)", "Taux des crédits : prime liée à la charge de la dette des entreprises."),
      (r"\dot i_{D} = \frac{1}{T_D}\big(\max(0,\,i_{cb} - m_D) - i_D\big), \qquad \dot i_{B} = \frac{1}{T_B}\big(i_{cb} + s_{B0} + s_{B1}\max(0,\,b_{-1} - b_0) - i_B\big)", "Taux des dépôts et des bons du Trésor (prime d'endettement public)."),
      (r"\rho = \rho_0 + \rho^{\mathrm{add}} + \rho_1 \max\!\big(0,\,d^{x}_{-1} - d^{x}_0\big)^2 + \rho_2\max\!\big(0,\,1-\tfrac{\mathrm{cov}}{3}\big)", "Prime de risque pays : dette extérieure / PIB et couverture des réserves."),
      (r"\alpha = \frac{1}{1 + \exp\!\big(a_1(\rho - a_0)\big)}", "Accès aux marchés extérieurs (logistique) : se ferme quand le risque dépasse $a_0$."),
      (r"\dot i^{FX}_{G} = \frac{1}{T_{FX}}\big(r^{w} + k_\rho\,\rho - i^{FX}_{G}\big), \qquad \dot i^{FX}_{F} = \frac{1}{T_{FX}}\big(r^{w} + \rho + 0{,}01 - i^{FX}_{F}\big)", "Coût des nouveaux emprunts extérieurs de l'État et des entreprises."),
      (r"i_k = \bar i_k + \nu_k\,(r^{w} - 0{,}04), \qquad i_M = i_L + 0{,}005", r"Taux de la dette extérieure héritée (tranche k, part variable $\nu_k$) ; taux immobilier."),
    ],
    "params": [
      ("ke1", r"k_{e1}", "Sensibilité du change aux pertes de réserves", ""),
      ("ke2", r"k_{e2}", "Sensibilité du change au différentiel d'inflation", ""),
      ("ke3", r"k_{e3}", "Sensibilité du change à une couverture insuffisante", ""),
      ("cov_hi", r"\mathrm{cov}_{hi}", "Couverture au-delà de laquelle le dinar s'apprécie", "mois"),
      ("cover_floor", r"\mathrm{cov}_{fl}", "Plancher de couverture", "mois"),
      ("pr0", r"pr_0", "Prime parallèle de long terme", ""),
      ("pr1", r"pr_1", "Prime : effet de la couverture", ""),
      ("pr2", r"pr_2", "Prime : effet de la demande de devises non satisfaite", ""),
      ("beta_pr", r"\beta_{pr}", "Vitesse d'ajustement de la prime", "/an"),
      ("taux_directeur_bct", r"\bar i^{\,BCT}", "Décisions de taux directeur de la BCT (date d'effet, taux)", ""),
      ("sL0", r"s_{L0}", "Marge de base sur les crédits", ""),
      ("sL1", r"s_{L1}", "Marge : effet de la charge de la dette", ""),
      ("dsr_agg0", r"dsr_0", "Charge de la dette des entreprises de référence", ""),
      ("mat_L", r"T_L", "Délai de répercussion sur les crédits", "an"),
      ("mD", r"m_D", "Marge des dépôts sous le taux directeur", ""),
      ("mat_D", r"T_D", "Délai de répercussion sur les dépôts", "an"),
      ("sB0", r"s_{B0}", "Marge de base des bons du Trésor", ""),
      ("sB1", r"s_{B1}", "Marge : effet de l'endettement public", ""),
      ("dB0", r"b_0", "Seuil d'endettement public (en PIB)", ""),
      ("mat_B", r"T_B", "Maturité moyenne de la dette intérieure", "an"),
      ("rk0", r"\rho_0", "Prime de risque de base", ""),
      ("rk1", r"\rho_1", "Prime : effet de la dette extérieure", ""),
      ("rk2", r"\rho_2", "Prime : effet de la couverture", ""),
      ("xd0", r"d^{x}_0", "Seuil de dette extérieure (en PIB)", ""),
      ("av0", r"a_0", "Prime de risque à 50 % d'accès aux marchés", ""),
      ("av1", r"a_1", "Raideur de la fermeture des marchés", ""),
      ("mat_FX", r"T_{FX}", "Maturité moyenne des nouveaux emprunts extérieurs", "an"),
      ("k_risk_new", r"k_\rho", "Part de la prime de risque dans le coût des nouveaux emprunts", ""),
    ],
  },
  {
    "id": "prix", "titre": "Prix et inflation",
    "intro": "Prix de coût majoré par branche, en partie alignés sur la parité importée ; prix administré de l'énergie ; indice des prix à la consommation pondéré par le panier des ménages.",
    "eqs": [
      (r"\frac{\dot p^{\mathrm{adm}}_{E}}{p^{\mathrm{adm}}_{E}} = g_{\mathrm{adm}} + k_{\mathrm{tarif}}\;\mathrm{gap}^{\mathrm{sub}}_{-1}", "Tarif administré de l'électricité et du gaz."),
      (r"c_j = \sum_i A_{ij}\,\tilde p_i + m_j\, e\, p^{w}_{m}(1+\tau_m) + (1+\tau_{sc})\frac{w_j}{a_j} \;\;\big[+\,c^{\mathrm{gaz}}\ \text{pour } E\big]", r"Coût unitaire : consommations intermédiaires ($\tilde p$ : prix avec tarif administré pour $E$), intrants importés, salaires chargés."),
      (r"\mu_j = \mu_{0,j} + \mu_1\,(u_{j,-1} - u_{0,j}), \qquad \mu_A = \mu_{0,A} + \mu_{1A}\Big(\frac{D_A}{Y_A}\Big|_{-1} - \frac{1}{0{,}85}\Big)", "Taux de marge pro-cyclique (taux d'utilisation ; pénurie agricole)."),
      (r"\dot p_j = \beta_p\big(p^{*}_j - p_j\big), \qquad p^{*}_j = \psi_j\, e\, p^{w}_j (1+\tau_m) + (1-\psi_j)(1+\mu_j)\,c_j", "Prix de production : coût majoré et parité importée."),
      (r"\dot\mu^{c}_j = \beta_\mu\big(\mu^{c*}_j - \mu^{c}_j\big), \qquad \mu^{c*}_j = \mu^{c}_{0,j}\Big(\frac{e\,p^{w}_j(1+\tau_m)}{p_j}\Big)^{-\varepsilon_m} f_{\mathrm{cmp}}", "Part importée de la consommation (élasticité-prix ; compression des importations quand les réserves manquent)."),
      (r"f_{\mathrm{cmp}} = 1 - \mathrm{cmp}\,\max\!\big(0,\,1 - \tfrac{\mathrm{cov}}{\mathrm{cov}_{fl}}\big)", "Rationnement administratif des importations."),
      (r"P^{F} = \frac{VAF}{VAF^{r}} = \underbrace{\frac{w^{F}}{a^{F}}}_{\text{coût salarial unitaire}}\times\underbrace{\frac{VAF}{WB}}_{\text{marge (Kalecki)}}, \qquad \pi \approx s^{dom}_{-1}\big(\hat w^{F} - \hat a^{F} + \hat m\big) + \frac{\Delta IPC^{imp}}{IPC_{-1}} + \text{autres}", r"Décomposition de l'inflation à la Kalecki, reprise par Keen : salaires nominaux, productivité, marges des entreprises et prix importés (énergie, change) ; le reste regroupe les tarifs administrés, la TVA et l'informel. Calculée dans la restitution et le simulateur, elle ne change pas la dynamique."),
      (r"p^{c}_j = \big[(1-\mu^{c}_j)\,\tilde p_j + \mu^{c}_j\, e\,p^{w}_j(1+\tau_m)\big](1+\tau_v), \qquad \mathrm{IPC} = \sum_j \omega_j\, p^{c}_j, \qquad \pi = \frac{\mathrm{IPC}_t}{\mathrm{IPC}_{t-1\,\mathrm{an}}} - 1", "Prix à la consommation et inflation sur un an glissant."),
    ],
    "params": [
      ("k_tarif", r"k_{\mathrm{tarif}}", "Rattrapage tarifaire en cas de subvention plafonnée", ""),
      ("Ad", r"A", "Matrice des coefficients techniques domestiques", ""),
      ("m_int", r"m_j", "Intrants importés par unité produite", ""),
      ("tau_m", r"\tau_m", "Droits de douane moyens", ""),
      ("tau_sc", r"\tau_{sc}", "Cotisations sociales employeur", ""),
      ("mu0", r"\mu_{0,j}", "Taux de marge de référence", ""),
      ("mu1", r"\mu_1", "Sensibilité de la marge à l'utilisation", ""),
      ("mu1A", r"\mu_{1A}", "Sensibilité de la marge agricole à la pénurie", ""),
      ("u0", r"u_{0,j}", "Taux d'utilisation normal", ""),
      ("psi_ip", r"\psi_j", "Poids de la parité importée dans le prix", ""),
      ("beta_p", r"\beta_p", "Vitesse d'ajustement des prix", "/an"),
      ("mu_c0", r"\mu^{c}_{0,j}", "Part importée de la consommation de référence", ""),
      ("eps_m", r"\varepsilon_m", "Élasticité-prix des importations", ""),
      ("beta_mu", r"\beta_\mu", "Vitesse d'ajustement de la part importée", "/an"),
      ("cmp", r"\mathrm{cmp}", "Intensité de la compression des importations", ""),
      ("tau_v", r"\tau_v", "TVA moyenne", ""),
    ],
  },
  {
    "id": "physique", "titre": "Contraintes physiques : eau, terres, électricité",
    "intro": "Les capacités de production agricole et électrique sont bornées par des stocks physiques : barrages, nappes, terres irriguées et parc de centrales.",
    "eqs": [
      (r"\dot{\bar r} = \frac{1}{\tau_{dam}}\big(r - \bar r\big)", "Remplissage des barrages : moyenne mobile de la pluviométrie r (indice 2024 = 1)."),
      (r"W^{\mathrm{sup}} = W^{\mathrm{conv}}_0\,\bar r + 0{,}9\,D^{\mathrm{cap}} + R^{\mathrm{cap}}, \qquad W_A = \max\!\big(0,\,W^{\mathrm{sup}} - w_h\,\mathrm{Pop} - \textstyle\sum_j w^{na}_j Y_{j,-1}\big) + OD", "Eau disponible pour l'agriculture après les ménages et les autres branches (Mm³)."),
      (r"OD = \operatorname{clip}\!\Big(L^{\mathrm{irr}} y^{\mathrm{irr}} w^{\mathrm{irr}} - W_A^{\mathrm{base}};\; 0;\; OD_{\max}\,\tfrac{Aq}{Aq_0}\Big), \qquad \dot{Aq} = \mathrm{rech}\cdot r - OD", "Surexploitation des nappes et dynamique de l'aquifère."),
      (r"\mathrm{cap}_A = \min\!\Big(L^{\mathrm{irr}} y^{\mathrm{irr}};\; \frac{W_A}{w^{\mathrm{irr}}}\Big) + L^{\mathrm{pl}}\, y^{\mathrm{pl}}\, r^{\eta}", "Capacité agricole : irrigué (limité par l'eau) + pluvial (sensible à la pluie)."),
      (r"\dot L^{\mathrm{irr}} = -\Big(s_0 + s_1\frac{OD}{OD_{\max}}\Big)L^{\mathrm{irr}} + x^{\mathrm{irr}}, \qquad \dot L^{\mathrm{pl}} = -\ell\, L^{\mathrm{pl}}, \qquad \dot D^{\mathrm{cap}} = x^{\mathrm{des}}", "Salinisation des terres irriguées, perte de terres pluviales, dessalement."),
      (r"\mathrm{cap}_E = 8{,}76\,\big(K_g\, lf_g + K_r\, lf_r\big)\,u_E, \qquad \mathrm{cap}_j = \frac{K_j}{v_j}\quad (j = I, C, S)", "Capacité électrique (GW → TWh → volume) et capacité des autres branches."),
      (r"s_{en} = 1 - (1 - s_{en}^{\min})\,\operatorname{clip}\!\Big(\frac{\mathrm{cov}_{en} - \mathrm{cov}_{-1}}{\mathrm{cov}_{en} - \mathrm{cov}_{\min}};\,0;\,1\Big), \quad \mathrm{cap}_j \leftarrow \mathrm{cap}_j\big[1 - \theta^{carb}_j(1 - s_{en})\big], \quad \mathrm{cap}_E \leftarrow \mathrm{cap}_E\big[1 - s_{\mathrm{imp}}\,s_{\mathrm{gaz}}(1 - s_{en})\big]", r"Énergie importée payée en devises (Keen : sans énergie, ni travail ni capital ne produisent) : quand la couverture des réserves passe sous $\mathrm{cov}_{en}$, gaz et carburants sont rationnés et la production qui en dépend baisse d'autant."),
      (r"w^{\mathrm{irr}} = w^{\mathrm{irr}}_0\,(1 - x^{\mathrm{eff}})", "Besoin en eau par unité irriguée (efficience de l'irrigation)."),
    ],
    "params": [
      ("tau_dam", r"\tau_{dam}", "Constante de temps des barrages", "an"),
      ("Wconv0", r"W^{\mathrm{conv}}_0", "Ressource conventionnelle mobilisable", "Mm³"),
      ("wh0", r"w_h", "Eau des ménages par habitant", "Mm³/M hab."),
      ("Wna_coef", r"w^{na}_j", "Eau non agricole par unité produite", ""),
      ("w_irr0", r"w^{\mathrm{irr}}_0", "Eau par unité de production irriguée", ""),
      ("y_irr", r"y^{\mathrm{irr}}", "Rendement irrigué", ""),
      ("y_rain", r"y^{\mathrm{pl}}", "Rendement pluvial", ""),
      ("eta_rain", r"\eta", "Élasticité du rendement pluvial à la pluie", ""),
      ("OD_max", r"OD_{\max}", "Surexploitation maximale des nappes", "Mm³/an"),
      ("Aq0", r"Aq_0", "Stock initial des nappes", "Mm³"),
      ("rech", r"\mathrm{rech}", "Recharge des nappes", "Mm³/an"),
      ("sal0", r"s_0", "Perte de terres irriguées (base)", "/an"),
      ("sal1", r"s_1", "Perte due à la salinisation", "/an"),
      ("lrain_loss", r"\ell", "Perte de terres pluviales", "/an"),
      ("lfg", r"lf_g", "Facteur de charge du thermique", ""),
      ("lfr", r"lf_r", "Facteur de charge du renouvelable", ""),
      ("uE", r"u_E", "Conversion TWh → volume", ""),
      ("v", r"v_j", "Coefficient de capital", ""),
      ("cov_en", r"\mathrm{cov}_{en}", "Couverture sous laquelle l'énergie importée est rationnée", "mois"),
      ("s_en_min", r"s_{en}^{\min}", "Part de l'énergie importée servie au plancher des réserves", ""),
      ("theta_carb", r"\theta^{carb}_j", "Dépendance de chaque branche aux carburants importés", ""),
    ],
  },
  {
    "id": "transferts", "titre": "Émigration et transferts",
    "intro": "Les transferts des Tunisiens de l'étranger augmentent avec le chômage et la sécheresse ; une partie passe par le marché parallèle quand la prime monte.",
    "eqs": [
      (r"Rem = r_{\mathrm{rem}}\; Migr\; w^{UE}\,\big[1 + \zeta_u\max(0,\,u_{-1} - u_{\mathrm{ref}}) + \zeta_r\max(0,\,1 - r)\big]", "Transferts en devises."),
      (r"s_{\mathrm{inf}} = \operatorname{clip}\big(s_{\mathrm{inf},0} + s_{\mathrm{inf},1}(pr - pr_0);\, 0{,}05;\, 0{,}80\big), \qquad Rem^{\mathrm{inf}} = s_{\mathrm{inf}}\,Rem", "Part des transferts qui contourne le circuit bancaire."),
      (r"\dot{Migr} = \big(m_0 + m_u\max(0,\,u - u_m)\big)\,LF - m_{\mathrm{ret}}\,Migr", "Stock de la diaspora : départs liés au chômage, retours."),
    ],
    "params": [
      ("r_rem", r"r_{\mathrm{rem}}", "Transfert par émigré (calé sur la BDP 2024)", ""),
      ("zeta_ur", r"\zeta_u", "Réaction des transferts au chômage", ""),
      ("zeta_r", r"\zeta_r", "Réaction des transferts à la sécheresse", ""),
      ("u_ref", r"u_{\mathrm{ref}}", "Chômage de référence", ""),
      ("s_inf0", r"s_{\mathrm{inf},0}", "Part informelle des transferts (base)", ""),
      ("s_inf1", r"s_{\mathrm{inf},1}", "Sensibilité à la prime parallèle", ""),
      ("share_H1", r"\chi_{H1}", "Part des transferts reçue par les ménages formels", ""),
      ("m_base", r"m_0", "Taux d'émigration de base", "/an"),
      ("m_u", r"m_u", "Émigration supplémentaire liée au chômage", ""),
      ("u_m", r"u_m", "Seuil de chômage déclenchant l'émigration", ""),
      ("m_ret", r"m_{\mathrm{ret}}", "Taux de retour", "/an"),
    ],
  },
  {
    "id": "menages", "titre": "Ménages, monnaie fiduciaire et crédit par chèque",
    "intro": "Deux ménages : H1 (formels, salariés, patrimoine financier) et H2 (informels). Consommation à la Godley-Lavoie avec ajustement partiel ; stock de billets ; crédit par chèques postdatés.",
    "eqs": [
      (r"C^{*}_h = \big(\alpha_{1,h} - \alpha_r(r^{D} - r^{D}_0)\big)\,YD_{h,-1} + \alpha_{2,h}\,\big(V_h - \Lambda_h\big), \qquad \dot C_h = \beta_c\big(C^{*}_h - C_h\big)", r"Consommation cible : revenu, patrimoine (diminué des pertes $\Lambda_h$ des affaires de 2025), taux réel des dépôts."),
      (r"V_1 = Dep_1 + Cash_1 + B_1 + p_{\mathrm{land}}\,Land_H - Mort - CC_1, \qquad V_2 = Dep_2 + Cash_2 + e\,FX_2", "Patrimoines nets."),
      (r"YD_1 = (1-\tau_w)(WB + WG + OC_b) + SS + Div_{H1} + i_D Dep_1 + i_B B_1 - i_M Mort - i_{CC}\,CC_1 + rem_1 - OTH", "Revenu disponible des ménages formels."),
      (r"YD_2 = \textstyle\sum_j VA^{\mathrm{inf}}_j + TVA^{\mathrm{\acute{e}v}} + \mathrm{marge}_{cb} + SB + rem_2 + i_D Dep_2 - i_{CS}\,CS", "Revenu disponible des ménages informels (dont commerce à la valise), net des intérêts du crédit de substitution."),
      (r"I^{H}_1 = h_1(1+x^{\mathrm{mort}})\big(1 + \zeta_H(g^{H}_{-1} - \pi_{-1})\big)\,YD_{1,-1}, \qquad I^{H}_2 = h_2\max(0,\,YD_{2,-1} - rem_{2,-1}) + h_{\mathrm{rem}}\,rem_{2,-1}", "Investissement logement : celui des salariés suit la hausse réelle des prix de l'immobilier."),
      (r"\dot{Mort} = \min\!\big(0{,}9;\,\phi_m(1+x^{\mathrm{mort}})\big)I^{H}_1 - a_m\,Mort - WO_m", "Encours de crédit immobilier."),
      (r"\frac{\dot p^{H}}{p^{H}} = \pi + k_H\,\mathcal{A}_M + \varepsilon_{land}\frac{spec}{p^{H}}, \qquad \dot{\mathcal{A}}_M = \beta_{acc}\Big(\frac{d}{dt}\Big[\frac{\dot{Mort}}{PIB}\Big] - \mathcal{A}_M\Big)", r"Prix de l'immobilier tirés par l'accélération du crédit immobilier $\mathcal{A}_M$ (Keen : la demande de logements en monnaie est le crédit nouveau ; son prix suit donc la variation de ce flux)."),
      (r"\dot{CC}_1 = \beta_{cc}\big(CC_1^{*} - CC_1\big) - WO_{cc}, \qquad CC_1^{*} = \kappa_{cc}\,YD_{1,-1}\,e^{-c_u(u_{-1} - u_{\mathrm{ref}})}\,\varrho\,(1 + x^{cc})", r"Crédit bancaire à la consommation des salariés (15,8 Md fin 2024) : il recule quand le chômage monte ou que les banques manquent de fonds propres ; sa variation s'ajoute à la dépense de H1 (le crédit nouveau fait partie de la demande et crée des dépôts)."),
      (r"i_{CC} = i_L + s_{cc}, \qquad WO_{cc} = \big(wo_{cc0} + wo_2\max(0,\,u - u_{\mathrm{ref}})\big)\,CC_1", "Taux et pertes du crédit à la consommation."),
      (r"\dot{TC}_H = \beta_{tc}\big(TC^{*}_H - TC_H\big), \qquad TC^{*}_H = TC_0\,\frac{PIB_{-1}}{PIB_0}\big(1 - \mathbb{1}_{\mathrm{r\acute{e}f}}\,c_{tc}(1 - r_{tc})\big)", "Crédit par chèques postdatés ; sa variation s'ajoute à la dépense de H2 (loi de 2024 : 𝟙 = 1 dès 2025). Variante 2031 : $c_{tc} = 1$, $r_{tc} = 0$, le crédit par chèque s'éteint."),
      (r"\dot{CS} = \beta_{cs}\big(CS^{*} - CS\big) - WO_{cs}, \qquad CS^{*} = s_{cs}^{\mathrm{part}}\;\mathbb{1}_{\mathrm{r\acute{e}f}}\;TC_0\,\frac{PIB_{-1}}{PIB_0}", r"Crédit formel de substitution (microfinance, crédit bancaire à la consommation, paiement fractionné) : il couvre la part $s^{\mathrm{part}}_{cs}$ de l'ancien besoin ; sa variation s'ajoute aussi à la dépense de H2. Inactif dans le modèle principal."),
      (r"i_{CS} = i_L + s_{cs} + x^{s}_{cs}, \qquad WO_{cs} = \big(wo_{cs0} + wo_2\max(0,\,u - u_{\mathrm{ref}})\big)\,CS, \qquad GAR = g_{cs}\,WO_{cs}", r"Taux, pertes, et part des pertes prise en charge par un fonds de garantie public $g_{cs}$."),
      (r"\dot{Cash}_1 = \beta_{\mathrm{cash}}\big(\kappa_1\, k_{\mathrm{cash}}\,PIB - Cash_1\big), \qquad \dot{Cash}_2 = \beta_{\mathrm{cash}}\big((1-\kappa_1)\, k_{\mathrm{cash}}\,PIB - Cash_2\big)", "Billets en circulation (29 Md TND visés en 2026)."),
      (r"\dot B_1 = 0{,}5\,\big(\omega_B(Dep_1 + B_1) - B_1\big)", "Bons du Trésor détenus par les ménages."),
      (r"\dot{Dep}_1 = NL_1 - WO_m - WO_{cc} - \dot B_1 + NB_m + \dot{CC}_1 - \dot{Cash}_1, \qquad \dot{Dep}_2 = NL_2 - WO_{cs} + \dot{TC}_H + \dot{CS} - e\,\dot{FX}_2 - \dot{Cash}_2", "Dépôts : solde des capacités de financement ($NB_m$ : nouveaux crédits immobiliers)."),
      (r"\dot{FX}_2 = Rem^{\mathrm{inf}} - M^{\mathrm{inf}} - \tfrac12\max\!\big(0,\,FX_2 - \phi_{fx2}\,YD_2/e\big)", "Devises détenues hors banques (marché parallèle)."),
    ],
    "params": [
      ("alpha1", r"\alpha_{1,h}", "Propension à consommer le revenu (H1, H2)", ""),
      ("alpha2", r"\alpha_{2,h}", "Propension à consommer le patrimoine (H1, H2)", ""),
      ("alpha_r", r"\alpha_r", "Effet du taux réel sur la consommation", ""),
      ("rDreal0", r"r^{D}_0", "Taux réel des dépôts de référence", ""),
      ("beta_c", r"\beta_c", "Vitesse d'ajustement de la consommation", "/an"),
      ("tau_w", r"\tau_w", "Taux moyen de l'impôt sur le revenu", ""),
      ("h1", r"h_1", "Investissement logement de H1 (part du revenu)", ""),
      ("h2", r"h_2", "Investissement logement de H2 hors transferts", ""),
      ("h_rem", r"h_{\mathrm{rem}}", "Part des transferts investie dans le logement", ""),
      ("phi_m", r"\phi_m", "Part du logement financée à crédit", ""),
      ("am", r"a_m", "Amortissement des crédits immobiliers", "/an"),
      ("beta_tc", r"\beta_{tc}", "Vitesse d'ajustement du crédit par chèque", "/an"),
      ("tc_cut", r"c_{tc}", "Réduction du crédit par chèque (loi)", ""),
      ("tc_repl", r"r_{tc}", "Part remplacée par d'autres crédits", ""),
      ("part_cash_H1", r"\kappa_1", "Part des billets détenue par H1", ""),
      ("beta_cash", r"\beta_{\mathrm{cash}}", "Vitesse d'ajustement de la monnaie fiduciaire", "/an"),
      ("omegaB", r"\omega_B", "Part des bons du Trésor dans l'épargne financière de H1", ""),
      ("phi_fx2", r"\phi_{fx2}", "Encaisse en devises désirée par H2", ""),
      ("beta_cs", r"\beta_{cs}", "Montée en charge du crédit de substitution", "/an"),
      ("s_cs", r"s_{cs}", "Marge du crédit de substitution sur le taux des crédits", ""),
      ("wo_cs0", r"wo_{cs0}", "Taux de pertes de base du crédit de substitution", "/an"),
      ("kappa_cc", r"\kappa_{cc}", "Encours de crédit à la consommation / revenu disponible (calé sur 2024)", ""),
      ("beta_cc", r"\beta_{cc}", "Vitesse d'ajustement du crédit à la consommation", "/an"),
      ("s_cc", r"s_{cc}", "Marge du crédit à la consommation", ""),
      ("wo_cc0", r"wo_{cc0}", "Taux de pertes de base du crédit à la consommation", "/an"),
      ("cc_u", r"c_u", "Recul du crédit à la consommation quand le chômage monte", ""),
      ("kH", r"k_H", "Effet de l'accélération du crédit immobilier sur les prix de l'immobilier", ""),
      ("beta_acc", r"\beta_{acc}", "Lissage de l'accélération du crédit", "/an"),
      ("zeta_H", r"\zeta_H", "Réaction de l'investissement logement aux prix de l'immobilier", ""),
    ],
  },
  {
    "id": "investissement", "titre": "Investissement (Keen-Minsky)",
    "intro": "La part de la valeur ajoutée investie dépend exponentiellement du taux de profit (fonction de Keen, estimée), est rationnée par le capital des banques et l'accès aux devises, et s'ajuste partiellement.",
    "eqs": [
      (r"\kappa_j = \operatorname{clip}\!\Big(\Big[\bar\kappa_j(1+x^{k}) + \frac{k_s\, x^{ks}}{k_2}\big(e^{\,k_2(\pi^{s}_{j,-1} - \pi_{0,j})} - 1\big)\Big]\Big(\frac{u_{j,-1}}{u_{0,j}}\Big)^{\zeta_u};\; 0{,}2\,\bar\kappa_j;\; 3{,}5\,\bar\kappa_j\Big)", "Fonction d'investissement de Keen, branches marchandes j = I, C, S."),
      (r"I^{*}_j = \kappa_j\,(1-\theta_j)\,VAF_{j,-1}; \quad \text{si } I^{*}_j > AF_j : \; I^{*}_j = AF_j + \varrho\, f^{FX}_j\,\big(I^{*}_j - AF_j\big), \quad AF_j = (1-\theta_j)\,GIF_{j,-1}", "Investissement privé désiré ; la partie financée par crédit est rationnée."),
      (r"\varrho = \operatorname{clip}\!\Big(\Big(\frac{CAR_{-1}}{CAR^{T} + x^{CAR}}\Big)^{\eta_c};\,0{,}3;\,1\Big), \qquad f^{FX}_j = 1 - \phi^{FX}_j\,(1-\alpha)", "Rationnement par le ratio de solvabilité des banques et par l'accès aux devises."),
      (r"\dot I^{p}_j = \beta_I\,\big(I^{*}_j - I^{p}_j\big)", "Ajustement partiel de l'investissement privé (estimé)."),
      (r"I^{\mathrm{pub}}_j = k^{\mathrm{pub}}_j\,\theta_j\, VAF_{j,-1}\; f_{\mathrm{pub}}, \qquad f_{\mathrm{pub}} = \operatorname{clip}\big(1 - 2\max(0,\,b_{-1} - b^{T});\,0{,}3;\,1\big)", "Entreprises publiques : investissement freiné quand la dette publique dépasse le seuil $b^{T}$."),
      (r"I_A = \bar\kappa_A\,VAF_{A,-1}, \qquad I_I \leftarrow I_I + \mathrm{fdi}\; x^{\mathrm{fdi}}\; PIB_{-1}", "Agriculture ; investissements directs étrangers."),
      (r"\dot K_j = \frac{I_j}{p_K} - \delta_j\,K_j", "Accumulation du capital ($p_K$ : prix de l'équipement, mélange local / importé)."),
      (r"\dot K_g = f_E\,\frac{\beta_E\max(0,\,\mathrm{gap}_{TWh})}{8{,}76\, lf_g} - \delta_g(1 - f_{\mathrm{rep}})K_g, \qquad \dot K_r = f^{r}_E\, x^{\mathrm{ren}} - \delta_r(1 - f_{\mathrm{rep}})K_r", "Parc électrique thermique et renouvelable (STEG) ; le déficit de capacité anticipe 2 ans de demande."),
      (r"\mathrm{gap}_{TWh} = (1+rm)\,D_{E,-1}\,(1{,}03)^2 - \mathrm{cap}_E, \qquad f_E = \big(1 - \phi^{FX}_E(1-\alpha)\big)\, f_{\mathrm{STEG}}", "Besoin d'équipement et contrainte de financement de l'opérateur."),
    ],
    "params": [
      ("kbar", r"\bar\kappa_j", "Part investie de la valeur ajoutée en régime normal", ""),
      ("kslope", r"k_s", "Sensibilité de l'investissement aux profits (estimée)", ""),
      ("k2", r"k_2", "Courbure de la fonction de Keen", ""),
      ("pi0", r"\pi_{0,j}", "Taux de profit de référence", ""),
      ("zeta_u", r"\zeta_u", "Effet accélérateur du taux d'utilisation", ""),
      ("CAR_T", r"CAR^{T}", "Ratio de solvabilité cible des banques", ""),
      ("eta_c", r"\eta_c", "Intensité du rationnement du crédit", ""),
      ("phiFX", r"\phi^{FX}_j", "Part de l'investissement financée en devises", ""),
      ("beta_I", r"\beta_I", "Vitesse d'ajustement de l'investissement (estimée)", "/an"),
      ("kpub", r"k^{\mathrm{pub}}_j", "Taux d'investissement des entreprises publiques", ""),
      ("theta_pub", r"\theta_j", "Part publique de chaque branche", ""),
      ("debt_T", r"b^{T}", "Seuil d'endettement public", ""),
      ("fdi", r"\mathrm{fdi}", "Investissements directs étrangers", "PIB"),
      ("delta", r"\delta_j", "Taux de déclassement du capital", "/an"),
      ("beta_E", r"\beta_E", "Vitesse de rattrapage du parc électrique", ""),
      ("rm", r"rm", "Marge de réserve électrique", ""),
      ("c_g", r"c_g", "Coût d'un GW thermique", "Md TND"),
      ("c_r", r"c_r", "Coût d'un GW renouvelable", "Md TND"),
      ("dg", r"\delta_g", "Déclassement thermique", "/an"),
      ("dr", r"\delta_r", "Déclassement renouvelable", "/an"),
      ("k_eq", r"k^{eq}", "Part équipement (vs bâtiment) par type d'investissement", ""),
      ("mu_eq", r"\mu^{eq}", "Part importée de l'équipement", ""),
      ("mu_st", r"\mu^{st}", "Part importée des matériaux de construction", ""),
    ],
  },
  {
    "id": "production", "titre": "Production (Leontief à capacités)",
    "intro": "La production répond à la demande finale tant que les capacités le permettent ; une pénurie d'électricité réduit la capacité des branches qui en dépendent (délestage).",
    "eqs": [
      (r"D = A\,Y + f, \qquad Y_j = \min\big(D_j,\;\mathrm{cap}^{\mathrm{eff}}_j\big)", "Demande totale (intermédiaire + finale) et production (point fixe)."),
      (r"\mathrm{cap}^{\mathrm{eff}}_j = \mathrm{cap}_j\,\big[1 - \theta^{E}_j\,(1 - s_E)\big], \qquad s_E = \frac{\min(D_E,\;\mathrm{cap}_E)}{D_E}", "Délestage électrique : $s_E$ est le taux de service."),
      (r"R_j = \max(D_j - Y_j,\; 0)\quad (j \neq E)", "Demande non servie par la production locale, importée."),
      (r"f = \sum_h \frac{(1-\mu^{c}) \odot C_h}{p^{c,\mathrm{dom}}} + G^{\mathrm{dom}} + \Big[\text{équipement, construction}\Big] + X", "Demande finale réelle adressée à la production locale."),
    ],
    "params": [
      ("theta_E", r"\theta^{E}_j", "Dépendance de chaque branche à l'électricité", ""),
      ("bs", r"b_{h,j}", "Paniers de consommation (H1, H2)", ""),
      ("g_pur", r"g_j", "Structure des achats publics", ""),
      ("mu_g", r"\mu^{g}_j", "Part importée des achats publics", ""),
    ],
  },
  {
    "id": "revenus", "titre": "Revenus, profits et subvention énergétique",
    "intro": "Comptes de production et d'exploitation par branche ; partage formel / informel ; dividendes publics, privés et étrangers.",
    "eqs": [
      (r"VA_j = \tilde p_j\,Y_j - IC_j - IM_j - GAS_j + (p^{x}_j - p_j)\,X_j", "Valeur ajoutée (au tarif administré + subvention pour E)."),
      (r"VAF_j = (1-\sigma_j)\,VA_j + \mathrm{marge}_j, \qquad VA^{\mathrm{inf}}_j = \sigma_j\,VA_j", r"Partage formel / informel ($\sigma_j$ : part informelle)."),
      (r"GOS_j = VAF_j - (1+\tau_{sc})\,w_j\,N^{F}_j", "Excédent brut d'exploitation."),
      (r"NP_j = GOS_j - i_L L_j - i^{FX}_F\, e\, L^{FX}_j + i_D\, Dep^{F}_j - \delta_j\, p_K K_j", "Profit net."),
      (r"T_j = \tau_c\max(NP_j,0), \quad Div_j = \theta^{d}_j\max(NP_j - T_j,0), \quad GIF_j = NP_j - T_j - Div_j + \delta_j p_K K_j", "Impôt, dividendes, autofinancement."),
      (r"\pi^{s}_j = \frac{NP_j}{VAF_j}, \qquad dsr_j = \frac{i_L L_j + i^{FX}_F\, e\, L^{FX}_j}{GOS_j}", "Part des profits et charge de la dette (entrées de la fonction de Keen et des créances douteuses)."),
      (r"S^{E} = \min\!\big((p_E - p^{\mathrm{adm}}_E)\,Y_E;\; \mathrm{cap}_{\mathrm{sub}}\cdot PIB_{-1}\big), \qquad \mathrm{gap}^{\mathrm{sub}} = \frac{\max(0,\,(p_E - p^{\mathrm{adm}}_E)Y_E - S^E)}{p^{\mathrm{adm}}_E\,Y_E}", "Subvention énergétique plafonnée ; l'excédent non couvert pousse les tarifs."),
    ],
    "params": [
      ("tau_c", r"\tau_c", "Impôt sur les sociétés", ""),
      ("theta_dv", r"\theta^{d}_j", "Taux de distribution des dividendes", ""),
      ("s_row", r"s^{RoW}_j", "Part des dividendes privés versée à l'étranger", ""),
      ("cap_sub", r"\mathrm{cap}_{\mathrm{sub}}", "Plafond de la subvention énergétique", "PIB"),
    ],
  },
  {
    "id": "emploi", "titre": "Emploi, chômage et informalité",
    "intro": "L'emploi découle de la production et de la productivité ; l'informalité augmente quand l'emploi formel recule.",
    "eqs": [
      (r"N^{F}_j = \frac{(1-\sigma_j)\,Y_j}{a_j}, \qquad N^{I}_j = \frac{\sigma_j\,Y_j}{a^{I}}, \qquad \dot N_A = \beta_{NA}\big(N^{*}_A - N_A\big)", "Emploi formel et informel ; inertie de l'emploi agricole."),
      (r"U = \max\!\big(LF - N^{F} - N_G - N^{I},\;0\big), \qquad u = \frac{U}{LF}, \qquad \lambda_F = \frac{N^{F} + N_G}{LF}", "Chômage et taux d'emploi formel."),
      (r"\dot\sigma_j = \beta_\sigma\Big[\sigma_{0,j}\Big(1 + \sigma_1\frac{\lambda_{F,0} - \lambda_F}{\lambda_{F,0}}\Big)x^{\mathrm{form}} - \sigma_j\Big]", "Dynamique de l'informalité."),
      (r"\dot{LF} = g_{LF}\,LF - \mathrm{\acute{e}mig}, \qquad \frac{\dot N_G}{N_G} = g_{NG}, \qquad \frac{\dot{Pop}}{Pop} = g_{pop}", "Population active (nette de l'émigration), emploi public, population."),
    ],
    "params": [
      ("sig0", r"\sigma_{0,j}", "Part informelle de référence par branche", ""),
      ("sig1", r"\sigma_1", "Sensibilité de l'informalité à l'emploi formel", ""),
      ("beta_sig", r"\beta_\sigma", "Vitesse d'ajustement de l'informalité", "/an"),
      ("lamF0", r"\lambda_{F,0}", "Taux d'emploi formel de référence", ""),
      ("beta_NA", r"\beta_{NA}", "Inertie de l'emploi agricole", "/an"),
      ("g_LF", r"g_{LF}", "Croissance de la population active", "/an"),
      ("g_NG", r"g_{NG}", "Croissance de l'emploi public", "/an"),
      ("g_pop", r"g_{pop}", "Croissance démographique", "/an"),
    ],
  },
  {
    "id": "entreprises", "titre": "Financement des entreprises et créances douteuses",
    "intro": "Le besoin de financement des entreprises est couvert par du crédit en dinars et en devises ; les créances douteuses montent avec la charge de la dette et le chômage (dynamique de Minsky).",
    "eqs": [
      (r"FN_j = I_j + \mathrm{terre}_j + \dot{Dep}^{F}_j - GIF_j \quad \big(-\,IDE \text{ pour } I;\; +\,\dot{TC}_H \text{ pour } S\big)", "Besoin de financement par branche."),
      (r"\dot{Dep}^{F}_j = \beta_{dep}\big(\omega_f\, WB_j + (CG_j - CG_{j,0}) - Dep^{F}_j\big)", "Encaisses de trésorerie des entreprises."),
      (r"\dot{CG}_j = \beta_{cg}\big(c_{g,j}\; p_j\, Y_j - CG_j\big), \qquad CG_{j,0} = 0{,}5\,L_{j,0}", r"Crédit de gestion (escompte, facilités de caisse) : la moitié des crédits aux entreprises suit le chiffre d'affaires nominal (Moore : les coûts entraînent la demande de crédit) ; le crédit nouveau s'ajoute au besoin de financement et se retrouve en dépôts. Recalage de décembre 2026 sur la croissance observée du crédit (2,8 % en 2024, 3,1 % en 2025)."),
      (r"e\,\dot L^{FX}_j = \phi^{FX}_j\,\alpha\, FN_j - a_F(1-\alpha)\,e\,L^{FX}_j \quad (FN_j \ge 0)", "Crédit en devises : se ferme et doit être remboursé quand l'accès aux marchés se tarit."),
      (r"\dot L_j = FN_j - e\,\dot L^{FX}_j - WO_j + \Sigma^{F}_j", r"Crédit bancaire en dinars ; $\Sigma^F_j$ : découvert ou escompte qui remplace en 2025 une part du crédit fournisseur par chèque (et se retrouve dans les dépôts des fournisseurs)."),
      (r"I_j \leftarrow I_j - (1 - s_F)\,\Pi^{F}_j \;\;(2025), \qquad \Pi^{F}_j = TC^{F}\,\tau^{F}_{tc}(1 - r_{tc})\,\varpi_j, \qquad \Sigma^{F}_j = s_F\,\Pi^{F}_j", r"Perte de crédit fournisseur : les PME réduisent leur investissement pour reconstituer leur trésorerie, sauf la part $s_F$ refinancée par les banques ; un rattrapage est possible les années suivantes (affacturage, effets électroniques)."),
      (r"WO_j = \operatorname{clip}\big(wo_0 + wo_1\max(0,\,dsr_j - dsr_{0,j}) + wo_2\max(0,\,u - u_{\mathrm{ref}});\,0;\,0{,}30\big)\,L_j + WO^{x}_j", "Passages en pertes ($WO^{x}$ : pertes exceptionnelles des affaires Ben Romdhane / TSI)."),
      (r"WO_m = \big(wo_{0m} + wo_2\max(0,\,u - u_{\mathrm{ref}})\big)\,Mort", "Pertes sur crédits immobiliers."),
    ],
    "params": [
      ("beta_dep", r"\beta_{dep}", "Vitesse d'ajustement des dépôts des entreprises", "/an"),
      ("cg_part", r"CG_{j,0}/L_{j,0}", "Part court terme (crédit de gestion) des crédits aux entreprises", ""),
      ("beta_cg", r"\beta_{cg}", "Vitesse d'ajustement du crédit de gestion", "/an"),
      ("cg", r"c_{g,j}", "Crédit de gestion / chiffre d'affaires (calé sur 2024)", ""),
      ("omega_f", r"\omega_f", "Encaisse désirée (en masse salariale)", ""),
      ("aF", r"a_F", "Remboursement forcé du crédit en devises", "/an"),
      ("wo0", r"wo_0", "Taux de pertes de base", "/an"),
      ("wo1", r"wo_1", "Pertes : effet de la charge de la dette", ""),
      ("wo2", r"wo_2", "Pertes : effet du chômage", ""),
      ("wo0m", r"wo_{0m}", "Pertes de base sur l'immobilier", "/an"),
      ("dsr0", r"dsr_{0,j}", "Charge de la dette de référence", ""),
      ("tc_F_net", r"\tau^{F}_{tc}", "Part nette du crédit-chèque inter-entreprises perdue", ""),
      ("tc_F_parts", r"\varpi_j", "Répartition de ce choc par branche", ""),
    ],
  },
  {
    "id": "banques", "titre": "Banques",
    "intro": "Les fonds propres bancaires absorbent les pertes ; sous le seuil réglementaire, l'État recapitalise ; les avances de la Banque centrale bouclent le bilan.",
    "eqs": [
      (r"P_b = i_L\textstyle\sum_j L_j + i_M Mort + i_{CS}\,CS + i_{CC}\,CC_1 + i_B B^{b} - i_D\, Dep - i_{\mathrm{adv}}\, Adv - OC_b - WO", "Profit bancaire (WO : toutes les pertes sur crédits)."),
      (r"\dot{Eq}_b = P_b - T_b - Div_b + RECAP + GAR, \qquad Div_b = \theta_b\max(P_b - T_b,\,0)", "Fonds propres."),
      (r"CAR = \frac{Eq_b}{\sum_j L_j + Mort + CS + CC_1}, \qquad RECAP = \max\!\big(0,\;CAR_{\mathrm{recap}}(\textstyle\sum L + Mort + CS + CC_1) - Eq_b\big)\;\text{ si } CAR < CAR_{\min}", "Solvabilité et recapitalisation publique."),
      (r"Adv = \textstyle\sum_j L_j + Mort + CS + CC_1 + B^{b} + R_b - Dep - Eq_b, \qquad R_b = \rho_r\, Dep, \qquad OC_b = oc\,(\textstyle\sum L + Mort)", "Avances de la Banque centrale (bouclage du bilan), réserves obligatoires, coûts d'exploitation."),
      (r"M2 = \underbrace{\textstyle\sum_j L_j + Mort + CC_1 + CS}_{\text{crédit privé}} + \underbrace{B - B_1}_{\text{créances sur l'État}} + \underbrace{e\,Res}_{\text{avoirs extérieurs}} - \big(Eq_b + NW_{cb} + Dep^{RoW}\big)", r"Contreparties de la masse monétaire (identité du bilan consolidé des banques et de la BCT). Basil Moore : les crédits font les dépôts ; la monnaie est endogène et le taux directeur exogène. Le test de Granger (test_moore.py) ne trouve aucun effet de la monnaie sur l'inflation en Tunisie."),
    ],
    "params": [
      ("theta_b", r"\theta_b", "Distribution des profits bancaires", ""),
      ("theta_bank_pub", r"\theta^{\mathrm{pub}}_b", "Part publique du capital bancaire", ""),
      ("oc", r"oc", "Coûts d'exploitation des banques", "/encours"),
      ("CAR_min", r"CAR_{\min}", "Seuil de recapitalisation", ""),
      ("CAR_recap", r"CAR_{\mathrm{recap}}", "Ratio rétabli par la recapitalisation", ""),
      ("rho_r", r"\rho_r", "Taux de réserves obligatoires", ""),
    ],
  },
  {
    "id": "etat", "titre": "État et dette publique",
    "intro": "Le déficit est financé par des bons du Trésor, des emprunts extérieurs (dont l'échéancier contractuel de la dette héritée), des prêts concessionnels et, en dernier recours, un financement d'urgence.",
    "eqs": [
      (r"DEF = EXP - REV", "Déficit public."),
      (r"EXP = WG + G + SB + SS + \max(S^{E},0) + INT_G + I_G + I^{\mathrm{des}} + I^{\mathrm{irr}} + RECAP + GAR", "Dépenses (GAR : garantie des pertes du crédit de substitution)."),
      (r"REV = TVA + DD + \tau_w(WB + WG + OC_b) + SC + T_c + T_b + \Pi_{cb} + OTH + Div^{\mathrm{pub}} + Div^{\mathrm{pub}}_b", "Recettes."),
      (r"SB = (sb_0 + x^{sb})PIB_{-1} + sb_1\,U_{-1}\,\bar w + SB_{cc}, \quad SS = \pi_{ss}\,SC, \quad I_G = i_g\,PIB_{-1}, \quad OTH = \big(o + f_c\,x^{fc}\max(0,\,b_{-1} - b^{T})\big)PIB_{-1}", "Transferts sociaux, sécurité sociale, investissement public, autres recettes (dont effort de consolidation)."),
      (r"SB_{cc} = g_{on}\,g_{c0}\,PIB_{-1}\,\operatorname{clip}\!\big(e^{\,g_{c1}(u_{-1} - u_{\mathrm{ref}})} - 1;\,-1;\,g_{\max}\big)", r"État contracyclique non linéaire (Keen ; Costa Lima, Grasselli, Wang et Wu 2014) : les transferts croissent exponentiellement avec le chômage, ce qui empêche l'économie de rester piégée dans le « mauvais équilibre » d'une crise de dette. Actif dans les scénarios « contracyclique »."),
      (r"G^{r} = g_j\,G_0\,N_G\,x^{G}, \qquad I_G = (i_g + x^{ig})\,PIB_{-1}, \qquad \frac{\dot N_G}{N_G} = g_{NG} + x^{NG}", "Leviers d'austérité : achats publics réels, investissement public, recrutements."),
      (r"\dot B = DEF - NFX_G - CONC - EM, \qquad \dot B_{cb} = F^{BCT}(t) + x^{F}PIB_{-1} + g_{bct}\max(SB_{cc},0)", r"Dette intérieure et financement direct par la BCT : $F^{BCT}$ = montants votés (7 Md en 2024 et 2025, 11 Md en 2026, 9,8 Md en 2027, puis 9,8 Md par an). Pour Keen, ce financement crée de la monnaie (des dépôts et des réserves) sans évincer le crédit privé."),
      (r"GF = \Big[\phi_G\max(0,\,-TB_{-1})\max\!\Big(0,\,1 - \tfrac{\max(0,\,\mathrm{cov} - \mathrm{cov}_T)}{\mathrm{cov}_T}\Big) + a_G\,e\,FX_G + r_{\mathrm{ext}}\,AMORT_L + \phi_R\max(0,\,\mathrm{cov}_T - \mathrm{cov})\tfrac{e\,M_{-1}}{12}\Big]\,\alpha", r"Emprunts extérieurs bruts : besoin de devises, refinancement, reconstitution des réserves, limités par l'accès $\alpha$."),
      (r"\dot{FX}_G = \frac{GF}{e} - a_G\,FX_G, \qquad \dot{FX}_{L,k} = -P_k(t), \qquad \dot{FX}_C = \frac{CONC}{e}, \qquad \dot{FX}_I = \frac{EM}{e}", "Dette extérieure nouvelle, dette héritée ($P_k(t)$ : échéancier contractuel de la tranche k), concessionnelle, d'urgence."),
      (r"NFX_G = GF - a_G\,e\,FX_G - AMORT_L, \qquad AMORT_L = e\textstyle\sum_k P_k(t)", "Emprunt extérieur net."),
      (r"INT_G = i_B B + i^{FX}_G\,e\,FX_G + i_c\,e\,FX_C + i_{\mathrm{FMI}}\,e\,FX_I + e\textstyle\sum_k i_k\,FX_{L,k}", "Intérêts de la dette publique."),
    ],
    "params": [
      ("ig", r"i_g", "Investissement public", "PIB"),
      ("sb0", r"sb_0", "Transferts sociaux de base", "PIB"),
      ("sb1", r"sb_1", "Transferts par chômeur (en salaire moyen)", ""),
      ("pi_ss", r"\pi_{ss}", "Prestations / cotisations sociales", ""),
      ("other_rev", r"o", "Autres recettes", "PIB"),
      ("fc", r"f_c", "Effort de consolidation au-delà du seuil de dette", ""),
      ("g_pur", r"g_j", "Structure des achats publics", ""),
      ("Gr0", r"G_0", "Achats publics réels par agent public", ""),
      ("phiG", r"\phi_G", "Part du déficit commercial financée par l'État", ""),
      ("aG", r"a_G", "Amortissement des nouveaux emprunts", "/an"),
      ("roll_ext", r"r_{\mathrm{ext}}", "Part des remboursements refinancée à l'extérieur", ""),
      ("phiR", r"\phi_R", "Effort de reconstitution des réserves", ""),
      ("cov_T", r"\mathrm{cov}_T", "Couverture visée", "mois"),
      ("i_conc", r"i_c", "Taux des prêts concessionnels", ""),
      ("i_imf", r"i_{\mathrm{FMI}}", "Taux du financement d'urgence", ""),
      ("theta_cb", r"\theta_{cb}", "Achats de la BCT au-delà des facilités votées (part de la dette nouvelle)", ""),
      ("gc0", r"g_{c0}", "Échelle des transferts contracycliques", "PIB"),
      ("gc1", r"g_{c1}", "Courbure de la réaction au chômage", ""),
      ("gc_max", r"g_{\max}", "Plafond de la réaction (multiple de g_c0)", ""),
    ],
  },
  {
    "id": "exterieur", "titre": "Secteur extérieur et réserves",
    "intro": "Exportations tirées par la demande mondiale et le change réel ; balance courante ; réserves de change, avec un financement d'urgence quand la couverture tombe sous le minimum.",
    "eqs": [
      (r"X^{*}_I = x_I\, Y^{w}\,(rer_I)^{\varepsilon_x}, \quad X^{*}_S = x_S\, Y^{w}\,(rer_S)^{\varepsilon_s}\,x^{\mathrm{tour}}, \quad \dot X_j = \beta_x\big(X^{*}_j - X_j\big), \quad X_A = \chi_A\,Y_{A,-1}", "Exportations industrielles, de services (tourisme) et agricoles."),
      (r"p^{x}_j = \psi^{x}_j\, e\, p^{wx}_j + (1-\psi^{x}_j)\,p_j, \qquad rer_j = \frac{e\,p^{wx}_j}{p^{x}_j}", "Prix à l'exportation et change réel."),
      (r"M^{\mathrm{inf}} = \min\!\Big(\frac{cb^{\mathrm{plan}}}{e(1+pr)(1+m_{cb})};\; Rem^{\mathrm{inf}} + \beta_{fx2}\,FX_2\Big), \qquad cb^{\mathrm{plan}} = \textstyle\sum_h \nu^{cb}_h\, C_{h,I}", "Commerce à la valise, financé par les devises du marché parallèle."),
      (r"\underbrace{e\,Rem^{\mathrm{inf}}}_{\text{offre}} = \underbrace{cb^{\mathrm{r\acute{e}el}}/\big((1+pr)(1+m_{cb})\big)}_{\text{commerce à la valise}} + \underbrace{e\,\dot{FX}_2}_{\text{thésaurisation}} + \underbrace{e\,CONV}_{\text{reventes aux banques}}, \qquad \mathrm{gap}^{\mathrm{inf}} = 1 - \frac{M^{\mathrm{inf}}}{cb^{\mathrm{plan}}/(e(1+pr)(1+m_{cb}))}", r"Équilibre du marché parallèle des devises. Le change officiel étant géré, c'est la prime $pr$ qui s'ajuste : elle monte quand la couverture des réserves baisse ou quand la demande parallèle n'est pas servie, ce qui détourne davantage de transferts ($s_{\mathrm{inf}}$) et prive les réserves officielles de devises."),
      (r"CA = \underbrace{X - M}_{TB} - INC^{\mathrm{out}} + r^{w} e\, Res + e\,Rem", "Balance courante."),
      (r"\dot{Dep}^{RoW} = \nu_d\, e\, Rem^{f}\max\!\big(0,\,1 - 3(pr - pr_0)\big) - (w_d + x^{wd})\,Dep^{RoW}", "Dépôts en devises des non-résidents."),
      (r"e\,\dot{Res} = CA + NFX_G + CONC + \textstyle\sum_j e\dot L^{FX}_j + IDE + \dot{Dep}^{RoW} - e\,\dot{FX}_2 + EM", "Réserves de change."),
      (r"\mathrm{cov} = \frac{Res}{M/12}, \qquad EM = e\,\max\!\Big(0,\;\frac{Res^{\min} - Res^{\mathrm{proj}}}{\Delta t}\Big), \qquad Res^{\min} = \mathrm{cov}_{\min}\frac{M/e}{12}", "Couverture en mois d'importations et financement d'urgence."),
    ],
    "params": [
      ("xI", r"x_I", "Échelle des exportations industrielles", ""),
      ("xS", r"x_S", "Échelle des exportations de services", ""),
      ("eps_x", r"\varepsilon_x", "Élasticité-prix des exportations industrielles", ""),
      ("eps_s", r"\varepsilon_s", "Élasticité-prix des services", ""),
      ("beta_x", r"\beta_x", "Vitesse d'ajustement des exportations", "/an"),
      ("chi_A", r"\chi_A", "Part exportée de la production agricole", ""),
      ("psi_x", r"\psi^{x}_j", "Poids du prix mondial dans le prix à l'exportation", ""),
      ("nu_cb", r"\nu^{cb}_h", "Part du commerce à la valise dans les achats industriels", ""),
      ("mg_cb", r"m_{cb}", "Marge du commerce à la valise", ""),
      ("beta_fx2", r"\beta_{fx2}", "Mobilisation des devises détenues hors banques", "/an"),
      ("nu_d", r"\nu_d", "Part des transferts placée en dépôts", ""),
      ("wd", r"w_d", "Retraits des dépôts des non-résidents", "/an"),
      ("cov_min", r"\mathrm{cov}_{\min}", "Couverture minimale (financement d'urgence)", "mois"),
    ],
  },
  {
    "id": "bourse", "titre": "Bourse de Tunis (BVMT)",
    "intro": "Les cours tendent vers une valeur fondamentale : bénéfices des sociétés cotées × PER, le PER baissant avec le rendement exigé (taux des bons du Trésor + prime de risque actions). La prime de risque monte avec le chômage et la prime du marché parallèle, baisse avec l'excès de liquidité (Keen). Le TUNINDEX observé est imposé jusqu'à fin 2026 ; l'écart à la valeur fondamentale qu'il révèle se résorbe ensuite. Les levées de capitaux remplacent du crédit bancaire ; le portefeuille des épargnants soutient leur consommation.",
    "eqs": [
      (r"E^{c} = s^{c}_{F}\sum_{j\neq E}\max\!\big(0,\,NP_j - T^{c}_j\big) + s^{c}_{B}\max\!\big(0,\,P^{b} - T^{b}\big), \qquad \dot{\bar E}^{c} = \beta_E\big(E^{c} - \bar E^{c}\big)", r"Bénéfices des sociétés cotées (entreprises privées et banques) ; observés de 2024 à 2026 (3,1 ; 3,3 ; 3,6 Md), puis raccordés au modèle."),
      (r"\dot\ell = \beta_\ell\Big(\frac{\dot M_2}{M_2} - \frac{\dot Y^{n}}{Y^{n}} - \ell\Big)", r"Excès de liquidité : croissance de la masse monétaire au-delà du PIB nominal."),
      (r"\Delta k = (i_B - i_{B,0}) + a_u\,(u - u_0) + a_{pr}\,(pr - pr_0) - a_\ell\,\ell + x^{erp}", r"Écart à 2024 du rendement exigé des actions : taux des bons du Trésor, chômage, prime du marché parallèle, liquidité."),
      (r"PER^{f} = PER^{*}\,e^{-a_k\,\Delta k}, \qquad V^{f} = PER^{f}\,\bar E^{c}", r"PER et capitalisation fondamentaux (Gordon : $a_k \approx 1/(k-g)$)."),
      (r"G = \ln\frac{p\,N}{V^{f}}\;(t \le 2026), \qquad \dot G = -\frac{\ln 2}{h}\,G\;(t > 2026)", r"Écart des cours à leur valeur fondamentale : mesuré jusqu'à fin 2026, il se résorbe ensuite avec une demi-vie $h$."),
      (r"\frac{\dot p}{p} = \lambda_p\,\Big(\ln\frac{V^{f}e^{G}}{N} - \ln p\Big), \qquad \frac{\dot I}{I} = \frac{\dot p}{p} + \theta^{c}\,\frac{\bar E^{c}}{p\,N}", r"Cours ; le TUNINDEX $I$ est un indice de rentabilité (dividendes réinvestis, $\theta^c$ : taux de distribution)."),
      (r"Q = q_0\,Y^{n}_{-1}\Big(\frac{PER}{PER_0}\Big)^{\varepsilon_Q}, \qquad \dot N = \dot N_H = Q/p", r"Levées de capitaux (introductions, augmentations de capital), souscrites par les ménages sur leurs dépôts ; elles réduisent d'autant le crédit bancaire des entreprises privées."),
      (r"C^{*}_{1} \mathrel{+}= \alpha_{eq}\,p\,N_H", r"Effet richesse du portefeuille boursier des ménages sur leur consommation."),
    ],
    "params": [
      ("PER_long", r"PER^{*}", "PER d'équilibre aux taux et risques de 2024 (hypothèse)", ""),
      ("per_ak", r"a_k", "Semi-élasticité du PER au rendement exigé", ""),
      ("eq_au", r"a_u", "Prime de risque : effet du chômage", ""),
      ("eq_apar", r"a_{pr}", "Prime de risque : effet de la prime du marché parallèle", ""),
      ("eq_aliq", r"a_\ell", "Prime de risque : effet de l'excès de liquidité", ""),
      ("eq_beta_liq", r"\beta_\ell", "Lissage de l'excès de liquidité", "/an"),
      ("eq_beta_E", r"\beta_E", "Lissage des bénéfices", "/an"),
      ("eq_lambda", r"\lambda_p", "Vitesse d'ajustement des cours", "/an"),
      ("eq_demi_vie", r"h", "Demi-vie de l'écart à la valeur fondamentale", "an"),
      ("eq_payout", r"\theta^{c}", "Taux de distribution des sociétés cotées", ""),
      ("eq_iss_eps", r"\varepsilon_Q", "Élasticité des levées de capitaux au PER", ""),
      ("alpha_eq", r"\alpha_{eq}", "Effet richesse du portefeuille boursier", "/an"),
      ("eq_part_H", r"N_H/N", "Part des Tunisiens privés dans la capitalisation (fin 2023)", ""),
      ("eq_part_RoW", r"N_{RoW}/N", "Part des étrangers (fin 2023)", ""),
    ],
  },
  {
    "id": "crises", "titre": "Crises : vulnérabilités et règles de prévention",
    "intro": "Indicateurs de fragilité (Minsky, Goodwin, Keen) calculés à chaque trimestre, et règles de prévention activables à partir de 2027 ; elles lisent les indicateurs du trimestre précédent. Les simulations aléatoires ajoutent des chocs à partir de 2027.",
    "eqs": [
      (r"\dot{\bar d} = \frac{d - \bar d}{\tau_d}, \qquad d = \frac{L + e\,L^{FX} + M + CS + CC_1}{Y^{n}}, \qquad gap = d - \bar d", r"Écart du crédit au secteur privé à sa tendance (Bâle III), en points de PIB."),
      (r"\ln x_i \sim \mathcal{N}\!\Big(\ln\frac{CF_j}{D_j} - \frac{\sigma^2}{2},\;\sigma^2\Big), \qquad CF_j = GOS_j - T^{c}_j + i_D\,Dep^{F}_j", r"Dans chaque branche privée, le rapport trésorerie / dette des entreprises est log-normal ; $\sigma$ est calé pour que la part Ponzi = 19,9 % fin 2024."),
      (r"Ponzi = \Pr\big(x < i_j\big), \qquad Couvert = \Pr\big(x \ge i_j + 1/m\big), \qquad Spéculatif = 1 - Ponzi - Couvert", r"Profils de Minsky (pondérés par la dette) ; $i_j$ : intérêts / dette, $m$ : durée de remboursement."),
      (r"CAR^{T} \mathrel{+}= \kappa_{max}\,\mathrm{clip}\Big(\frac{gap - g_{lo}}{g_{hi} - g_{lo}},0,1\Big)", r"Coussin contracyclique ; libéré si la part Ponzi dépasse 25 % ou si l'État recapitalise les banques."),
      (r"\phi_m \leftarrow \phi_m\Big(1 - c\,\mathrm{clip}\Big(\frac{\dot p_{H}/p_{H} - \pi - s}{r},0,1\Big)\Big)", r"Crédit immobilier freiné quand les prix réels de l'immobilier s'emballent (le crédit à la consommation aussi)."),
      (r"cov^{T} = 4 + \Delta cov, \qquad fc = \begin{cases} 0 & u > \bar u \\ f\,\mathrm{clip}\big(\frac{b - b_{lo}}{b_{hi} - b_{lo}},0,1\big) & \text{sinon} \end{cases}", r"Réserves renforcées ; règle budgétaire : transferts contracycliques financés par emprunt, consolidation au-delà de 90 % du PIB, suspendue quand le chômage monte."),
      (r"wo_j \mathrel{+}= j_f\,L_j, \qquad GAR \mathrel{+}= \textstyle\sum_j j_f\,L_j = \Delta B_{cb}", r"Allègement de dette (Keen) : une fois, pendant un an, en cas de crise bancaire ; l'État compense les banques, la BCT le finance."),
      (r"\ell_t = \rho\,\ell_{t-1} + \sigma\,\varepsilon_t, \qquad \varepsilon_t \sim \mathcal{N}(0,1)", r"Chocs aléatoires (tourisme, énergie, taux et croissance mondiaux) ; récolte : facteur annuel log-normal ; effondrements du tourisme et arrêts brutaux : sauts rares."),
    ],
    "params": [
      ("minsky_sigma", r"\sigma", "Dispersion du rapport trésorerie / dette entre entreprises", ""),
      ("minsky_mat", r"m", "Durée de remboursement du capital", "an"),
      ("cr_tau", r"\tau_d", "Constante de temps de la tendance du crédit", "an"),
      ("ccyb_max", r"\kappa_{max}", "Coussin contracyclique maximal", ""),
      ("ccyb_lo", r"g_{lo}", "Écart du crédit déclenchant le coussin", ""),
      ("ccyb_hi", r"g_{hi}", "Écart du crédit pour le coussin maximal", ""),
      ("ltv_seuil", r"s", "Hausse réelle des prix de l'immobilier tolérée", "/an"),
      ("ltv_coupe", r"c", "Réduction maximale du crédit immobilier", ""),
      ("cov_T_regle", r"\Delta cov", "Mois de réserves visés en plus", "mois"),
      ("frein_lo", r"b_{lo}", "Dette publique déclenchant la consolidation", ""),
      ("frein_fc", r"f", "Intensité de la consolidation", ""),
      ("jub_frac", r"j_f", "Part des crédits aux entreprises annulée", ""),
    ],
  },
  {
    "id": "inegalites", "titre": "Inflation par catégorie de ménages, inégalités, pauvreté",
    "intro": "Bloc satellite (sans rétroaction sur le reste du modèle). Catégories $k$ : 5 quintiles de dépense, 2 milieux, 7 régions, ensemble ; groupes $g$ : les 12 groupes de l'IPC, l'alimentation étant scindée en produits encadrés et libres. Données : EBCNV 2021 (INS ; UNICEF sur les microdonnées), indices de l'IPC de l'INS.",
    "eqs": [
      (r"w_{kg} \propto W_g \Big(\frac{x_k}{\bar x}\Big)^{\eta_g - 1}, \qquad w_{k,alim} = W_{alim}\,\frac{a_k}{\bar a}", r"Paniers : part alimentaire de l'enquête, courbes d'Engel pour le reste, recalées pour que la moyenne des quintiles pondérée par la dépense redonne les pondérations $W_g$ de l'IPC."),
      (r"p_g = \textstyle\sum_j M_{gj}\,pc_j, \qquad \dot p_{enc}/p_{enc} = g_{enc}", r"Prix des groupes : combinaison fixe des prix à la consommation des 5 branches ; prix alimentaires encadrés administrés (curseur)."),
      (r"P_k = \frac{CPI}{CPI_0}\,\frac{\sum_g \omega_{kg}\,p_g/p_{g,0}}{\sum_g \omega_{ens,g}\,p^{ref}_g/p_{g,0}}, \qquad \omega_{kg} \propto w_{kg}\,I_{g,2023}", r"Indice de prix de chaque catégorie (Laspeyres, comme l'INS), cohérent avec l'IPC du modèle."),
      (r"C_q = a_q\,\frac{C_1}{n_1} + b_q\,\frac{C_2}{n_2}, \qquad G = \gamma\,\Big(1 - \tfrac15 \textstyle\sum_q (L_q + L_{q-1})\Big)", r"Dépense des quintiles à structure de population constante ($n_1$ : emploi formel, $n_2$ : informel et chômage), Gini entre quintiles multiplié par $\gamma$ pour retrouver 35,3 en 2021."),
      (r"\ln x \sim \mathcal{N}(\mu_r, \sigma_r^2), \qquad G_r = 2\,\Phi(\sigma_r/\sqrt2) - 1, \qquad \mu_r(t) = \mu_r + \ln F + \ln \textstyle\sum_q s_{rq}\,c_q(t)", r"Dépense par personne dans chaque région ; $s_{rq}$ : part de la dépense de la région faite par ses habitants du quintile national $q$."),
      (r"pauv_r = \Phi\Big(\frac{\ln (z_r\,P_{ens}) - \mu_r(t)}{\sigma_r}\Big), \qquad pauv = \textstyle\sum_r \pi_r\, pauv_r", r"Pauvreté par région : seuil $z_r$ calé sur 2021, indexé sur l'IPC (ou sur le panier du premier quintile) ; $F$ calé sur la pauvreté nationale 2023 de l'UNICEF (18,4 %)."),
    ],
    "params": [],
  },
  {
    "id": "sfc", "titre": "Cohérence stock-flux",
    "intro": "Identités vérifiées à chaque trimestre ; leur écart (≈ 1e-9) est affiché en haut de la page.",
    "eqs": [
      (r"NL_{H1} + NL_{H2} + NL_{F} + NL_{B} + NL_{G} + NL_{RoW} = 0", "Somme des capacités de financement nulle."),
      (r"PIB^{\mathrm{d\acute{e}p}} = C + G + I + X - M \;=\; \textstyle\sum_j VA_j + WG + OC_b + \text{imp\^ots nets} = PIB^{\mathrm{rev}}", "PIB par les dépenses = PIB par les revenus."),
      (r"(S^{\mathrm{pub}} - I^{\mathrm{pub}}) + (S^{\mathrm{priv}} - I^{\mathrm{priv}}) = CA", "Épargne − investissement = balance courante."),
      (r"e\,Res + B_{cb} + Adv - R_b - Cash_1 - Cash_2 = NW_{cb}", "Équation redondante de la Banque centrale : le bilan reconstitué égale la richesse accumulée par les flux."),
    ],
    "params": [],
  },
]

# Variables exogènes du scénario (Z) et curseurs correspondants
EXOGENES = [
  (r"r^{w}", "Taux d'intérêt mondial", "Taux d'intérêt mondiaux"),
  (r"\rho^{\mathrm{add}}", "Prime de risque additionnelle", "Prime de risque Tunisie"),
  (r"g^{w},\ \pi^{w}", "Croissance et inflation mondiales", "Croissance mondiale"),
  (r"I^{\mathrm{gaz}},\ g^{\mathrm{p\acute{e}t}}", "Indice du prix du gaz, choc pétrolier", "Prix du gaz, choc pétrolier"),
  (r"x^{\mathrm{tour}},\ x^{\mathrm{fdi}}", "Demande touristique, IDE", "Demande touristique, IDE"),
  (r"r", "Pluviométrie (indice 2024 = 1)", "Pluviométrie"),
  (r"x^{\mathrm{ren}},\ x^{\mathrm{des}}", "Renouvelable (GW/an), dessalement (Mm³/an)", "Renouvelable, dessalement"),
  (r"CONC/PIB,\ g_{\mathrm{adm}}", "Prêts concessionnels, hausse des tarifs", "Financements concessionnels, tarifs"),
  (r"k_{\mathrm{cash}}", "Billets en circulation / PIB", "Billets en circulation"),
  (r"x^{cb}", "Écart du taux directeur aux décisions de la BCT", "Taux directeur de la BCT"),
  (r"x^{\mathrm{cr}},\ x^{k},\ x^{ks},\ x^{\mathrm{mort}}", "Relâchement du crédit (scénario Minsky)", "scénario « boom du crédit »"),
  (r"WO^{x},\ \Lambda_h,\ x^{CAR}", "Pertes des affaires de 2025 (scandales)", "scénarios scandales"),
  (r"x^{wd}", "Retraits de dépôts des non-résidents", "scénarios monétaires"),
]

# Brèves définitions des paramètres de calage non repris dans les blocs
AUTRES = {
  "N0": "Emploi formel initial par branche (millions)", "NG0": "Emploi public initial (millions)", "LF0": "Population active initiale (millions)",
  "Pop0": "Population initiale (millions)", "ws": "Part des salaires (calage)", "infl0": "Inflation initiale", "rho_inf": "Paramètre de calage de l'informel",
  "g_n": "Croissance nominale de référence (calage)", "psi1": "Spéculation foncière : sensibilité au rendement", "eps_land": "Élasticité du prix des terres",
  "g_ss": "Croissance des prestations (calage)", "Migr0": "Diaspora initiale (millions)", "Dcap0": "Capacité de dessalement initiale (Mm³)",
  "Rcap0": "Eaux usées traitées réutilisées (Mm³)", "w_na": "Eau non agricole par unité produite", "irr_share0": "Part irriguée de la production agricole",
  "e_ds": "Électricité par m³ dessalé", "c_des": "Coût d'investissement du dessalement", "c_irr": "Coût de l'irrigation", "d_des": "Déclassement du dessalement",
  "TWh0": "Production électrique 2024 (TWh)", "Kg0": "Parc thermique initial (GW)", "Kr0": "Parc renouvelable initial (GW)",
  "gas_cost_share": "Part du gaz dans le coût de l'électricité", "lcE": "Coût hors gaz de l'électricité", "sub_E0": "Subvention énergétique 2024 (Md TND)",
  "mu0_E": "Marge de l'électricité", "pE0": "Prix de revient initial de l'électricité", "pw0": "Prix mondiaux initiaux (base)", "LandF0": "Terres des entreprises (calage)",
  "gas_share0": "Part du gaz dans la production électrique 2024", "a0": "Productivité formelle initiale", "va0": "Valeur ajoutée réelle par unité produite (PIB en volume)",
  "Rem0": "Transferts 2024 (Md TND)", "SB0": "—", "GDP0": "PIB 2024 (Md TND)", "GDPr_scale": "Échelle du PIB en volume", "calibre": "Calage effectué",
  "Px0": "Prix des exportations de base", "ToT0": "Termes de l'échange de base", "ajust_C": "Ajustement de calage de la consommation",
  "echelle_imp": "Échelle des importations (calage douanes)", "part_mint_E": "Part énergie des intrants importés (calage douanes)",
  "part_mint_S": "Part services des intrants importés (calage douanes)", "dsr_agg0": "Charge de la dette agrégée de référence",
  "g_int": "Intensité gazière de l'électricité", "w_irr0": "Eau par unité irriguée",
}


def _pandoc(paragraphes):
    """Convertit des paragraphes Markdown (formules entre $…$) en HTML + MathML, en un seul appel à pandoc."""
    sep = "\n\n<!--SEP-->\n\n"
    html = subprocess.run(["pandoc", "-f", "markdown-smart", "-t", "html", "--mathml", "--wrap=none"],
                          input=sep.join(paragraphes), capture_output=True, text=True, check=True).stdout
    morceaux = [m.strip() for m in html.split("<!--SEP-->")]
    if len(morceaux) != len(paragraphes):
        raise RuntimeError("pandoc : %d morceaux pour %d paragraphes" % (len(morceaux), len(paragraphes)))
    out = []
    for m in morceaux:
        m = re.sub(r"^<p>|</p>$", "", m).strip()
        m = re.sub(r"<annotation.*?</annotation>", "", m, flags=re.S)
        m = m.replace("<semantics>", "").replace("</semantics>", "")
        m = m.replace(' xmlns="http://www.w3.org/1998/Math/MathML"', "")
        m = re.sub(r'<mo([^>]*?) form="(?:prefix|postfix)"([^>]*)>', r'<mo\1\2 lspace="0" rspace="0">', m)  # délimiteurs serrés
        m = re.sub(r"<mn>(\d+)</mn><mo>,</mo><mn>(\d+)</mn>", r"<mn>\1,\2</mn>", m)       # virgule décimale
        m = _etirer_si_besoin(m)
        out.append(m)
    return out


def _etirer_si_besoin(m):
    """Les délimiteurs ne s'étirent que s'ils entourent une fraction ou une somme : sinon ils sont rendus
    à taille normale et serrés (les délimiteurs étirés gardent des approches larges)."""
    morceaux = re.split(r"(<mrow>|</mrow>)", m)
    pile, sortie = [], []
    for t in morceaux:
        if t == "<mrow>":
            pile.append(len(sortie)); sortie.append(t)
        elif t == "</mrow>":
            debut = pile.pop() if pile else 0
            contenu = "".join(sortie[debut:])
            if '<mo stretchy="true"' in sortie[debut + 1][:40] if debut + 1 < len(sortie) else False:
                if not re.search(r"<mfrac|<munderover|<munder|∑", contenu):
                    sortie[debut:] = [contenu.replace('<mo stretchy="true"', '<mo stretchy="false"')]
            sortie.append(t)
        else:
            sortie.append(t)
    return "".join(sortie)


_GRAND = [(re.compile(r"\\[bB]ig{1,2}l?([(\[])"), r"\\left\1"), (re.compile(r"\\[bB]ig{1,2}r?([)\]])"), r"\\right\1")]


def _formule(tex):
    """Délimiteurs \\big / \\Big remplacés par \\left / \\right : ils s'étirent à la hauteur du contenu."""
    for rx, r in _GRAND:
        tex = rx.sub(r, tex)
    return "$%s$" % tex


def glyphes(d):
    """Caractères utilisés par les formules (pour réduire la police mathématique embarquée)."""
    import html as _h
    txt = "".join(e["m"] for b in d["blocs"] for e in b["eqs"] + b["params"]) + "".join(x["m"] for x in d["exogenes"])
    return "".join(sorted(set(_h.unescape(re.sub(r"<[^>]+>", "", txt))) | set("()[]{}|0123456789+-−=,;.:*/∑")))


def exporter():
    sources = []
    for b in BLOCS:
        sources += [_formule(e) for e, _ in b["eqs"]] + [c for _, c in b["eqs"]] + [_formule(p[1]) for p in b["params"]]
    sources += [_formule(x[0]) for x in EXOGENES]
    mm = iter(_pandoc(sources))
    blocs = []
    for b in BLOCS:
        ms = [next(mm).replace('display="inline"', 'display="inline" displaystyle="true"') for _ in b["eqs"]]
        cs = [next(mm) for _ in b["eqs"]]
        eqs = [{"m": m, "tex": e, "c": c} for m, c, (e, _) in zip(ms, cs, b["eqs"])]
        params = [{"code": p[0], "m": next(mm), "lib": p[2], "u": p[3]} for p in b["params"]]
        blocs.append({"id": b["id"], "titre": b["titre"], "intro": b["intro"], "eqs": eqs, "params": params})
    exo = [{"m": next(mm), "lib": x[1], "curseur": x[2]} for x in EXOGENES]
    return {"blocs": blocs, "exogenes": exo, "autres": AUTRES}


if __name__ == "__main__":
    d = exporter()
    print(len(d["blocs"]), "blocs,", sum(len(b["eqs"]) for b in d["blocs"]), "équations,",
          sum(len(b["params"]) for b in d["blocs"]), "paramètres commentés,", len(json.dumps(d, ensure_ascii=False)) // 1024, "Ko")
