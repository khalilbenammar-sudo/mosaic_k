# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Règles que chaque donnée de donnees_tunisie.py doit respecter.

Une donnée mal saisie (unité, virgule, signe) est arrêtée ici, avant d'atteindre le modèle.
"""
import numbers
import donnees_tunisie as dt

# Écarts connus et expliqués entre source nationale et source externe (définitions différentes).
ECARTS_EXPLIQUES = {"pauvrete_2021": "seuil national contre seuil de pauvreté extrême international"}
SEUIL_ECART = 0.25   # au-delà, la donnée nationale et la source externe divergent de plus de 25 %


def test_chaque_donnee_a_une_source():
    sans = [k for k, x in dt.D.items() if not x.get("source")]
    assert not sans, f"données sans source : {sans}"


def test_valeurs_numeriques_et_finies():
    mauvaises = []
    for k, x in dt.D.items():
        v = x.get("valeur")
        if isinstance(v, numbers.Number) and not (v == v and abs(v) < 1e7):
            mauvaises.append(k)
    assert not mauvaises, f"valeurs non finies ou aberrantes : {mauvaises}"


def test_ecarts_avec_sources_externes():
    ecarts = []
    for k, x in dt.D.items():
        v, e = x.get("valeur"), x.get("ext")
        if k in ECARTS_EXPLIQUES or not isinstance(v, numbers.Number) or not isinstance(e, numbers.Number) or not v:
            continue
        if abs(e / v - 1) > SEUIL_ECART:
            ecarts.append(f"{k} : {v} contre {e} ({x.get('source_ext', '')})")
    assert not ecarts, "écarts non expliqués avec la source externe :\n" + "\n".join(ecarts)


def test_coherences_comptables():
    v = dt.v
    assert v("credit_habitat") <= v("credit_menages"), "crédit à l'habitat supérieur au crédit aux ménages"
    assert v("credit_menages") <= v("credit_bancaire"), "crédit aux ménages supérieur au crédit bancaire total"
    assert 0 < v("inflation") < 0.5, "inflation hors plage plausible (attendue en fraction : 0,07 pour 7 %)"
    assert -0.2 < v("croissance") < 0.2, "croissance hors plage plausible (attendue en fraction)"
