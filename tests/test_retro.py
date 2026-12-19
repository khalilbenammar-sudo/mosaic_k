# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Rétrosimulation 2015-2024 : aucune modification ne doit dégrader le test.

Principe : « si le test passe moins bien, ne le faites pas, parce que la réalité ne saurait être changée ».
"""
import json
import pytest
import retro_2015 as r

PERTE_MAX = 44.7 + 0.05   # perte de la version validée (décembre 2026), plus une marge d'arrondi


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
