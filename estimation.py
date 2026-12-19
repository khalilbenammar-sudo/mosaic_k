# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""
Estimation économétrique des fonctions de comportement de MOSAIC-K sur données tunisiennes.

  1. Fonction d'investissement de Keen : taux d'investissement = f(part des profits, accélérateur)
  2. Courbe de Phillips salariale à la Keen-Goodwin : croissance du salaire nominal par actif occupé
     = f(taux d'emploi, inflation passée)
  3. (contrôle) Courbe de Phillips en prix

Séries annuelles (téléchargées en octobre 2026) :
  - FBCF totale, FBCF privée (% PIB)    : Banque mondiale WDI NE.GDI.FTOT.ZS, NE.GDI.FPRV.ZS (privée jusqu'en 2007)
  - Part du travail dans le PIB          : Penn World Table 11.0 (labsh), via FRED LABSHPTNA156NRUG
  - PIB nominal (TND), croissance réelle : WDI NY.GDP.MKTP.CN, NY.GDP.MKTP.KD.ZG
  - Population active, chômage (OIT)     : WDI SL.TLF.TOTL.IN, SL.UEM.TOTL.ZS
  - Inflation (IPC)                      : WDI FP.CPI.TOTL.ZG
  - Crédit au secteur privé (% PIB)      : WDI FS.AST.PRVT.GD.ZS
  - Épargne nationale brute (% RNB)      : WDI NY.GNS.ICTR.ZS

La part du travail PWT est constante avant 1993 et après 2021 (imputation) et interpolée
linéairement entre 2012 et 2015 : l'échantillon d'estimation est donc 1994-2021.

Usage : python estimation.py  -> affiche les résultats et écrit estimations.json
"""
import json
import numpy as np
from scipy.optimize import minimize_scalar

ANNEES = np.arange(1990, 2025)

FBCF = [24.3608827907579, 24.0447924980048, 27.2045411431657, 28.1136193139194, 27.0567479037297,
        24.1657772200002, 23.1943271636343, 23.6717313039916, 24.0342362299869, 24.3549702746199,
        25.1666474141621, 25.3250762291157, 24.763838401031, 22.9003878642588, 22.1288154794856,
        21.4499295455088, 22.5836061561056, 23.0432471999118, 23.628811069379, 24.3334719448099,
        26.0078083562899, 23.1108457618913, 23.8562334816964, 23.3100539589265, 21.5386454071231,
        20.9814458888535, 20.4975710197309, 20.0462692931679, 19.6008337353023, 19.4346881701368,
        15.8455792827072, 15.8559150280589, 16.3148062490812, 15.7368610160164, 15.2116354094814]
FBCF_PRIVEE = [15.6263644516767, 15.9202954575685, 17.1079667002291, 12.8445747800587, 13.3293054167879,
               11.9157631452398, 12.2002160880716, 19.5097500806332, 18.3627026482731, 20.3936683838065,
               21.1484232198795, 21.0852254113852, 20.7010686540309, 19.0505806655886, 18.613489192425,
               18.3139380478135, 19.4633536001678, 20.1772367114881] + [np.nan] * 17
_LABSH = {  # PWT 11.0 via FRED, année : part
    1993: 0.541803956031799, 1994: 0.521433174610138, 1995: 0.518791675567627, 1996: 0.525175333023071,
    1997: 0.529354870319367, 1998: 0.524008274078369, 1999: 0.520744144916534, 2000: 0.513467013835907,
    2001: 0.510922431945801, 2002: 0.505126774311066, 2003: 0.512804448604584, 2004: 0.508707702159882,
    2005: 0.495366722345352, 2006: 0.488516539335251, 2007: 0.485464423894882, 2008: 0.472195565700531,
    2009: 0.486592411994934, 2010: 0.478873968124390, 2011: 0.503233850002289, 2012: 0.508588373661041,
    2013: 0.513942837715149, 2014: 0.519297361373901, 2015: 0.524651885032654, 2016: 0.525346994400024,
    2017: 0.538901507854462, 2018: 0.534227669239044, 2019: 0.522324502468109, 2020: 0.579667150974274,
    2021: 0.560900449752808}
PART_TRAVAIL = [_LABSH.get(a, np.nan) for a in range(1990, 2025)]
PIB_NOMINAL = [10815700000, 12028800000, 13705800000, 14663000000, 15813800000, 17051800000, 19066300000,
               22943400000, 24827500000, 27215800000, 29433400000, 31746400000, 32901200000, 35373200000,
               38838500000, 41871000000, 45756200000, 49864500000, 55273200000, 58677200000, 66139400000,
               67747200000, 73895300000, 79097200000, 85345200000, 89802200000, 95286900000, 102011500000,
               112985500000, 122969300000, 119502100000, 131544600000, 139444500000, 149733800000,
               159760600000]
CROISSANCE = [7.94981943665461, 3.90454530313198, 7.80572887722397, 2.18982886145824, 3.17841132209441,
              2.35166985086541, 7.14608096782061, 5.44094350107467, 4.78376247825665, 6.05463447898158,
              4.7099729138049, 3.79627166202512, 1.32255714828946, 4.70239953285241, 6.23579072222647,
              3.4865455430439, 5.24409983246916, 6.70952097453554, 4.23778147502819, 3.04345012371552,
              2.97113275066512, -2.04663389535644, 4.21667711535632, 2.42993096446429, 3.09032803070775,
              0.967834205635981, 1.117231963992, 2.25261437620587, 2.60696965356362, 1.55009304966742,
              -8.97512622934723, 4.73603648206102, 2.75228761004381, 0.184015548469745, 1.61444564976986]
POP_ACTIVE = [np.nan, 2629038, 2709741, 2794283, 2876850, 2955693, 3034707, 3114488, 3166879, 3218934,
              3270136, 3319983, 3367629, 3412860, 3455889, 3495960, 3585831, 3653322, 3722463, 3800334,
              3870527, 3932836, 4026524, 4026064, 4050207, 4077612, 4133705, 4149640, 4284730, 4418079,
              4082144, 4089131, 4232595, 4220581, 4241942]
CHOMAGE = [np.nan, 15.935, 15.598, 15.948, 16.006, 16.348, 16.061, 15.94, 15.473, 15.21, 14.94, 14.4,
           14.55, 14.51, 14.23, 12.872, 12.51, 12.365, 12.444, 13.29, 13.049, 18.334, 17.63, 15.934,
           14.259, 15.159, 15.557, 15.33, 15.459, 17.153, 17.651, 16.632, 15.3, 15.106, 15.341]
INFLATION = [6.54529307282414, 8.19371509544085, 5.82434514637906, 3.9749563191613, 4.73323063996595,
             6.24415028747146, 3.72514472690715, 3.65202620723071, 3.12536579655862, 2.6901248581158,
             2.96230794738605, 1.98333333333337, 2.72103284850455, 2.71259247474352, 3.63228004956625,
             2.01778641357144, 3.22525337438917, 2.96694432477349, 4.34502807623045, 3.66490330642919,
             3.33897963601069, 3.24002842009531, 4.6118443220664, 5.31623531326689, 4.62555099534031,
             4.437371273215, 3.62939937384381, 5.30884839565844, 7.30759176031652, 6.72007532863799,
             5.63415115897625, 5.706350208307, 8.30646124447623, 9.32899597507865, 7.20661657168794]
CREDIT_PRIVE = [55.0763334781845, 53.7573324022346, 54.0047206292227, 53.9262361044807, 53.8139220174784,
                54.3861703749751, 49.1576236605949, 45.9382218851609, 46.5764736683113, 46.5734132378986,
                53.482353380853, 49.600324767946, 50.6744247756009, 49.5788001954205, 49.6164802183182,
                50.065558636163, 48.5995857004839, 48.0115559813836, 48.5083070989921, 49.9770695318279,
                52.247103865602, 57.9347986271264, 57.8520427359494, 57.9598823065191, 59.8085555890782,
                60.1365541399108, 62.2469554675417, 64.7537285373031, 63.5224389825305, 59.2903583224447,
                67.6567184648518, 64.667534646183, 66.0067667517737, 62.7305652264979, 60.6117249735149]
EPARGNE_NAT = [np.nan, 22.2349828822053, 21.8615460490389, 19.5901261967934, 21.1321748527964,
               20.3331102907324, 22.604279348265, 21.6724623912108, 21.8866176618669, 22.7621455184121,
               22.1717495258948, 22.0384057587018, 20.2664330063587, 20.2749528169456, 21.1027729156311,
               20.2065858532109, 21.1623779946761, 20.7418092237249, 21.2131749939469, 20.9578848343138,
               21.4283277441283, 16.4969739959665, 16.8895701302522, 14.8872881086215, 14.8704877368616,
               12.9451171574861, 11.6645618978206, 10.9631757203845, 10.6811983757021, 10.2513718214976,
               5.62003933498274, 9.03803665369847, 6.33286329618031, 4.87772181502032, 5.48958163489181]

S = {k: np.array(v, dtype=float) for k, v in dict(
    fbcf=FBCF, fbcf_priv=FBCF_PRIVEE, labsh=PART_TRAVAIL, pib=PIB_NOMINAL, g=CROISSANCE,
    lf=POP_ACTIVE, u=CHOMAGE, pi=INFLATION, credit=CREDIT_PRIVE, epargne=EPARGNE_NAT).items()}


def an(a):
    return int(a - 1990)


# --------------------------------------------------------------------------------------------
# MCO avec écarts-types robustes (Newey-West, 2 retards)
# --------------------------------------------------------------------------------------------
def mco(y, X, noms, nw_lags=2):
    n, k = X.shape
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    XtX_inv = np.linalg.inv(X.T @ X)
    S0 = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, nw_lags + 1):
        w = 1 - l / (nw_lags + 1)
        G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None])
        S0 += w * (G + G.T)
    V = XtX_inv @ S0 @ XtX_inv * n / (n - k)
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    dw = np.sum(np.diff(e) ** 2) / (e @ e)
    return dict(coef=dict(zip(noms, b.tolist())), se=dict(zip(noms, se.tolist())),
                t=dict(zip(noms, (b / se).tolist())), r2=float(r2), dw=float(dw), n=int(n),
                sigma=float(np.sqrt(e @ e / (n - k))))


def affiche(titre, r):
    print(f"\n{titre}   (n = {r['n']}, R² = {r['r2']:.3f}, DW = {r['dw']:.2f})")
    for k in r["coef"]:
        print(f"   {k:<26} {r['coef'][k]:10.4f}   (é.-t. {r['se'][k]:.4f} ; t = {r['t'][k]:6.2f})")


# --------------------------------------------------------------------------------------------
# 1. Fonction d'investissement
# --------------------------------------------------------------------------------------------
def estimer_investissement():
    res = {}
    profit = 100 * (1 - S["labsh"])                     # part des profits bruts (% du PIB)
    annees = np.arange(1994, 2022)
    idx = np.array([an(a) for a in annees])
    y = S["fbcf"][idx]
    d2011 = (annees == 2011).astype(float)
    d2020 = (annees == 2020).astype(float)
    # (a) linéaire : FBCF_t = a + b·profit_{t−1} + c·croissance_{t−1} + muettes
    X = np.column_stack([np.ones_like(y), profit[idx - 1], S["g"][idx - 1], d2011, d2020])
    res["lineaire_totale"] = mco(y, X, ["constante", "part_profits_t-1", "croissance_t-1", "muette_2011",
                                        "muette_2020"])
    # (b) avec effet du crédit (contrainte de financement)
    X2 = np.column_stack([X, S["credit"][idx - 1]])
    res["avec_credit"] = mco(y, X2, ["constante", "part_profits_t-1", "croissance_t-1", "muette_2011",
                                     "muette_2020", "credit_prive_t-1"])
    # (c) investissement privé, 1994-2007
    a2 = np.arange(1994, 2008); i2 = np.array([an(a) for a in a2])
    yp = S["fbcf_priv"][i2]
    Xp = np.column_stack([np.ones_like(yp), profit[i2 - 1], S["g"][i2 - 1]])
    res["prive_1994_2007"] = mco(yp, Xp, ["constante", "part_profits_t-1", "croissance_t-1"])
    # (c') ajustement partiel (investissement privé) : I_t = a + ρ·I_{t−1} + b·π_{t−1} + c·g_{t−1}
    Xpa = np.column_stack([np.ones_like(yp), S["fbcf_priv"][i2 - 1], profit[i2 - 1], S["g"][i2 - 1]])
    rpa = mco(yp, Xpa, ["constante", "fbcf_privee_t-1", "part_profits_t-1", "croissance_t-1"])
    rho = rpa["coef"]["fbcf_privee_t-1"]
    rpa["effet_long_terme_profits"] = rpa["coef"]["part_profits_t-1"] / (1 - rho)
    res["prive_ajustement_partiel"] = rpa
    # (c'') ajustement partiel, FBCF totale
    Xta = np.column_stack([np.ones_like(y), S["fbcf"][idx - 1], profit[idx - 1], S["g"][idx - 1], d2011, d2020])
    rta = mco(y, Xta, ["constante", "fbcf_t-1", "part_profits_t-1", "croissance_t-1", "muette_2011",
                       "muette_2020"])
    rta["effet_long_terme_profits"] = rta["coef"]["part_profits_t-1"] / (1 - rta["coef"]["fbcf_t-1"])
    res["totale_ajustement_partiel"] = rta
    # (d) forme exponentielle de Keen : FBCF = a + b·exp(k·(π − π̄)) + c·g + muettes, k par profilage
    pbar = float(np.mean(profit[idx - 1]))

    def ssr(kk):
        Xk = np.column_stack([np.ones_like(y), np.exp(kk * (profit[idx - 1] - pbar) / 100),
                              S["g"][idx - 1], d2011, d2020])
        b, *_ = np.linalg.lstsq(Xk, y, rcond=None)
        e = y - Xk @ b
        return e @ e
    opt = minimize_scalar(ssr, bounds=(0.5, 40), method="bounded")
    kk = float(opt.x)
    Xk = np.column_stack([np.ones_like(y), np.exp(kk * (profit[idx - 1] - pbar) / 100),
                          S["g"][idx - 1], d2011, d2020])
    rk = mco(y, Xk, ["constante", "exp_k_profit", "croissance_t-1", "muette_2011", "muette_2020"])
    rk["k"] = kk
    rk["profit_moyen"] = pbar
    res["keen_exponentielle"] = rk
    # semi-élasticités retenues : spécification (c), investissement privé, la seule où l'effet des profits
    # est significatif ; la FBCF totale (qui inclut l'investissement public, décidé par le budget) sert
    # de borne basse
    yp_m = float(np.mean(yp))
    res["semi_elasticite"] = float(res["prive_1994_2007"]["coef"]["part_profits_t-1"] / yp_m)
    res["semi_elasticite_borne_basse"] = float(res["lineaire_totale"]["coef"]["part_profits_t-1"] / np.mean(y))
    res["accelerateur_semi_elasticite"] = float(res["prive_1994_2007"]["coef"]["croissance_t-1"] / yp_m)
    return res


# --------------------------------------------------------------------------------------------
# 2. Courbe de Phillips salariale
# --------------------------------------------------------------------------------------------
def estimer_phillips():
    res = {}
    emploi = S["lf"] * (1 - S["u"] / 100)
    salaire = S["labsh"] * S["pib"] / emploi                 # rémunération moyenne par actif occupé
    gw = 100 * np.diff(np.log(salaire))                       # croissance en % (année t par rapport à t−1)
    annees = np.arange(1995, 2022)
    idx = np.array([an(a) for a in annees])
    y = gw[idx - 1]
    lam = 1 - S["u"][idx] / 100
    d2011 = (annees == 2011).astype(float)
    d2020 = (annees == 2020).astype(float)
    # productivité apparente : croissance réelle − croissance de l'emploi
    prod = S["g"][idx] - 100 * np.diff(np.log(emploi))[idx - 1]
    # (a) linéaire : ŵ = a + β·u + γ·π_{t−1} + δ·productivité + muettes
    X = np.column_stack([np.ones_like(y), S["u"][idx], S["pi"][idx - 1], prod, d2011, d2020])
    res["lineaire"] = mco(y, X, ["constante", "chomage", "inflation_t-1", "productivite", "muette_2011",
                                 "muette_2020"])
    # (b) forme de Keen : ŵ = a + φ·1/(1−λ)² + γ·π_{t−1} + δ·productivité + muettes
    Xk = np.column_stack([np.ones_like(y), 1 / (1 - lam) ** 2, S["pi"][idx - 1], prod, d2011, d2020])
    res["keen"] = mco(y, Xk, ["constante", "inv_chomage_carre", "inflation_t-1", "productivite",
                              "muette_2011", "muette_2020"])
    # (b') Phillips à trois facteurs (Phillips 1958, repris par Keen) : niveau du chômage, variation du chômage,
    #      coût de la vie : ŵ = a + β·u + β_Δ·Δu + γ·π_{t−1} + δ·productivité + muettes
    du = S["u"][idx] - S["u"][idx - 1]
    X3f = np.column_stack([np.ones_like(y), S["u"][idx], du, S["pi"][idx - 1], prod, d2011, d2020])
    res["trois_facteurs"] = mco(y, X3f, ["constante", "chomage", "variation_chomage", "inflation_t-1", "productivite",
                                         "muette_2011", "muette_2020"])
    # (c) courbe de Phillips en prix (contrôle) : π_t = a + b·u_t + c·π_{t−1}, 1992-2024
    a3 = np.arange(1992, 2025); i3 = np.array([an(a) for a in a3])
    X3 = np.column_stack([np.ones(len(i3)), S["u"][i3], S["pi"][i3 - 1]])
    res["prix"] = mco(S["pi"][i3], X3, ["constante", "chomage", "inflation_t-1"])
    return res


def parametres_modele(inv, ph, kbar_moyen=0.18, lam0=0.597, kappa_ref=None):
    """Transpose les estimations dans les paramètres du modèle.
    - kslope : pente d(I/VA)/dπ dans le modèle telle que la semi-élasticité d ln I/dπ estimée soit
      respectée au point de départ : kslope = κ̄ × 100 × semi-élasticité (π en fraction).
    - zeta_u : élasticité de l'investissement à l'utilisation ≈ semi-élasticité à la croissance × 100
      (un point de croissance ≈ un point d'utilisation), bornée à [0 ; 1].
    - phi1 : pente de Φ(λ) au point de départ égale à |∂ŵ/∂u| estimé :
      dΦ/dλ = 2 φ1 / (1 − λ0)³  ⇒  φ1 = |β_u|/100 × (1 − λ0)³ / 2.
    - gamma : coefficient d'indexation sur l'inflation passée (borné à [0 ; 1])."""
    sem = inv["semi_elasticite"] * 100
    kslope = kbar_moyen * sem
    zeta_u = float(np.clip(inv["accelerateur_semi_elasticite"] * 100, 0.0, 1.0))
    bu = ph["lineaire"]["coef"]["chomage"]
    se = ph["lineaire"]["se"]["chomage"]
    # la pente estimée a le mauvais signe et n'est pas significative : on retient une pente de −0,1 point de
    # croissance salariale par point de chômage, à l'intérieur de l'intervalle de confiance à 95 %
    beta_u = -0.10
    assert bu - 1.96 * se <= beta_u <= bu + 1.96 * se
    phi1 = abs(beta_u) / 100 * (1 - lam0) ** 3 / 2 * 100
    gamma = float(np.clip(ph["lineaire"]["coef"]["inflation_t-1"], 0.0, 1.0))
    theta_a = float(np.clip(ph["lineaire"]["coef"]["productivite"], 0.0, 1.0))
    rho = inv["totale_ajustement_partiel"]["coef"]["fbcf_t-1"]
    beta_I = float(-np.log(rho))                       # vitesse d'ajustement continue équivalente
    # variation de l'emploi (Phillips 1958) : ∂ŵ/∂(dλ/dt) = −β_Δ (λ en fraction, ŵ en %, Δu en points)
    # comme pour le niveau, l'estimation a le mauvais signe et n'est pas significative (données annuelles, n = 27) ;
    # on retient −0,1 point de croissance salariale par point de hausse annuelle du chômage, à l'intérieur de
    # l'intervalle de confiance à 95 %, soit la même sensibilité que pour le niveau du chômage
    bdu = ph["trois_facteurs"]["coef"]["variation_chomage"]
    sdu = ph["trois_facteurs"]["se"]["variation_chomage"]
    beta_du = -0.10
    assert bdu - 1.96 * sdu <= beta_du <= bdu + 1.96 * sdu
    phi_dlam = float(-beta_du)          # ŵ (fraction) par unité de dλ/dt (fraction par an) : 0,001 / 0,01 = 0,1
    return dict(kslope=float(kslope), zeta_u=zeta_u, phi1=float(phi1), gamma=gamma, theta_a=theta_a, beta_I=beta_I, phi_dlam=phi_dlam,
                beta_du_retenu=beta_du, beta_du_estime=float(bdu), beta_du_ic95=[float(bdu - 1.96 * sdu), float(bdu + 1.96 * sdu)], beta_du_t=float(ph['trois_facteurs']['t']['variation_chomage']),
                beta_u_retenu=beta_u, beta_u_estime=float(bu), beta_u_ic95=[float(bu - 1.96 * se), float(bu + 1.96 * se)])


if __name__ == "__main__":
    inv = estimer_investissement()
    ph = estimer_phillips()
    print("=" * 78)
    print("1. FONCTION D'INVESTISSEMENT (variable dépendante : FBCF en % du PIB)")
    affiche("(a) Linéaire, FBCF totale, 1994-2021", inv["lineaire_totale"])
    affiche("(b) Avec crédit au secteur privé", inv["avec_credit"])
    affiche("(c) FBCF privée, 1994-2007", inv["prive_1994_2007"])
    affiche("(c') Ajustement partiel, FBCF privée 1994-2007", inv["prive_ajustement_partiel"])
    print(f"   effet de long terme des profits : {inv['prive_ajustement_partiel']['effet_long_terme_profits']:.3f}")
    affiche("(c'') Ajustement partiel, FBCF totale 1994-2021", inv["totale_ajustement_partiel"])
    print(f"   effet de long terme des profits : {inv['totale_ajustement_partiel']['effet_long_terme_profits']:.3f}")
    affiche(f"(d) Forme exponentielle de Keen (k = {inv['keen_exponentielle']['k']:.2f})",
            inv["keen_exponentielle"])
    print(f"\n   Semi-élasticité retenue (privé) : +1 point de part des profits → +{inv['semi_elasticite']*100:.1f} % "
          f"d'investissement (borne basse, FBCF totale : +{inv['semi_elasticite_borne_basse']*100:.1f} %)")
    print("=" * 78)
    print("2. COURBE DE PHILLIPS SALARIALE (croissance du salaire nominal par actif occupé, %)")
    affiche("(a) Linéaire, 1995-2021", ph["lineaire"])
    affiche("(b) Forme de Keen 1/(1−λ)²", ph["keen"])
    affiche("(b') À trois facteurs (Phillips 1958) : niveau et variation du chômage, inflation", ph["trois_facteurs"])
    affiche("(c) Contrôle : Phillips en prix, 1992-2024", ph["prix"])
    pm = parametres_modele(inv, ph)
    print("=" * 78)
    print("3. PARAMÈTRES TRANSPOSÉS DANS LE MODÈLE")
    for k, v in pm.items():
        print(f"   {k:<14} = " + (f"[{v[0]:.3f} ; {v[1]:.3f}]" if isinstance(v, list) else f"{v:.4f}"))
    with open("estimations.json", "w", encoding="utf-8") as f:
        json.dump(dict(investissement=inv, phillips=ph, parametres=pm), f, ensure_ascii=False, indent=1)
