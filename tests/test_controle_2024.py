# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Contrôle 2024-2025 : la simulation partie des encours de fin 2023 ne doit pas s'éloigner davantage des
observations (encours fin 2024 ; croissance, inflation, chômage 2025) que la version adoptée en décembre 2026."""
import json, shutil, subprocess
import pytest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")
MARGE = 0.002
REF = dict(ecart_moyen=0.036, inflation_2024=0.0686, croissance_2025=0.0060, inflation_2025=0.0682, chomage_2025=0.175)


@pytest.fixture(scope="module")
def r():
    return json.loads(subprocess.run(["node", "app/controle_2024.js", "--json"], capture_output=True, text=True, check=True).stdout)


def test_encours_fin_2024(r):
    assert r["ecart_moyen"] <= REF["ecart_moyen"] + MARGE, f"écart moyen {r['ecart_moyen']:.3f}"


@pytest.mark.parametrize("k", ["inflation_2024", "croissance_2025", "inflation_2025", "chomage_2025"])
def test_grandeurs_observees(r, k):
    o = r["observe"][k]
    assert abs(r[k] - o) <= abs(REF[k] - o) + MARGE, f"{k} : {r[k]:.4f} contre {o} (référence {REF[k]:.4f})"
