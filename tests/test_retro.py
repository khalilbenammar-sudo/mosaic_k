# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Rétrosimulation 2015-2024 : aucune modification ne doit dégrader le test.

Principe : « si le test passe moins bien, ne le faites pas, parce que la réalité ne saurait être changée ».
"""
import json
import pytest
import retro_2015 as r

# perte de la version validée, plus une marge d'arrondi. Relevée le 28 décembre 2026 de 44,74 à 46,48 : correction
# d'une erreur du prix du gaz importé ((1 + pi_w) ** t_rel au lieu du niveau cumulé des prix mondiaux) et prix de
# revient de l'énergie sans retard. L'ancienne perte avait été obtenue avec l'erreur ; quatre critères remplis,
# erreur hors échantillon 2020-2024 réduite de 181 à 129 (README, section 87). Abaissée le 30 décembre 2026 à 41,93 :
# énergie importée indexée à 65 % sur le prix du gasoil de l'année (README, section 90).
PERTE_MAX = 41.93 + 0.05


@pytest.fixture(scope="module")
def retro():
    regl = json.load(open("retro_2015_parametres.json"))
    H, A = r.simuler(True, regl)
    Hl, Al = r.simuler(False, regl)
    return regl, A, Al


def test_les_quatre_criteres(retro):
    _, A, Al = retro
    C = r.criteres(A, Al)
    echecs = [k for k, c in C.items() if not c["ok"]]
    assert not echecs, f"critères non remplis : {echecs}"


def test_la_perte_ne_se_degrade_pas(retro):
    regl, _, _ = retro
    p = r.perte(regl)
    assert p <= PERTE_MAX, f"perte {p:.1f} > {PERTE_MAX} : la modification dégrade la rétrosimulation"
