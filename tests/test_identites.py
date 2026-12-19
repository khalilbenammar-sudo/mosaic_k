# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Les identités comptables du modèle tiennent dans chaque scénario."""
import pytest
import modele as m

TOL = 1e-6


@pytest.mark.parametrize("scenario", list(m.SCENARIOS))
def test_identites_comptables(scenario):
    M = m.MosaicK(exo=m.scenario(scenario))
    M.simuler()
    pire = max(max(abs(v["somme_capacites_financement"]), abs(v["ecart_banque_centrale"]), abs(v["ecart_PIB"]))
               for v in M.verif)
    assert pire < TOL, f"{scenario} : écart comptable {pire:.2e}"
