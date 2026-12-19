# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Le simulateur JavaScript reproduit exactement le modèle Python."""
import os
import shutil
import subprocess
import pytest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=".")


@pytest.mark.parametrize("variante", ["", "--2031"])
def test_parite_python_javascript(variante):
    args = [a for a in [variante] if a]
    subprocess.run(["python", "exporter_etat.py", *args], check=True, env=ENV)
    sortie = subprocess.run(["node", "app/verifier_moteur.js", *args], capture_output=True, text=True, check=True).stdout
    assert "OK : le moteur JavaScript reproduit le modèle Python." in sortie, sortie[-2000:]
