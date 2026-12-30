# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Régénère les sorties du test sur le passé 2015-2024 : retro_2015_resultats.json (onglet « Validation » des
simulateurs), retro_2015_scores.csv et retro_2015.csv. Quatre passages : paramètres par défaut (« brut ») et
paramètres recalés sur 2015-2019 (« recale », retro_2015_parametres.json), change imposé ou libre.
Les sources des séries observées et la règle de change sont reprises du fichier existant.

Usage : python exporter_retro.py"""
import csv
import json
import os

import numpy as np

import retro_2015 as r

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "retro_2015_resultats.json")
PERIODES = {"2015-2019": range(2015, 2020), "2020-2024": range(2020, 2025), "2015-2024": range(2015, 2025)}


def _serie(A, k):
    return {str(a): float(A[k][a]) for a in r.ANS if a in A[k] and np.isfinite(A[k][a])}


def _nombre(v):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else v


def main():
    ancien = json.load(open(SORTIE, encoding="utf-8")) if os.path.exists(SORTIE) else {}
    regl = json.load(open(os.path.join(ICI, "retro_2015_parametres.json"), encoding="utf-8"))
    passages = {}
    for nom, p in (("brut", {}), ("recale", regl)):
        H, A = r.simuler(True, p)
        Hl, Al = r.simuler(False, p)
        passages[nom] = (A, Al)
    series = list(passages["recale"][0].keys())
    obs = {k: [_nombre(r.OBS[k].get(a)) if isinstance(r.OBS[k].get(a), (int, float)) else None for a in r.ANS]
           for k in series if k in r.OBS}
    scores = []
    for nom, (A, _) in passages.items():
        for per, ans in PERIODES.items():
            for k, s in r.ecarts(A, ans).items():
                scores.append(dict(passage=nom, periode=per, serie=k,
                                   **{c: (None if not np.isfinite(v) else round(v, 3)) if isinstance(v, float) else v
                                      for c, v in s.items()}))
    out = dict(
        ans=list(r.ANS), obs=obs, sources=ancien.get("sources", {}), regle_change=ancien.get("regle_change", {}),
        parametres=regl,
        brut={k: _serie(passages["brut"][0], k) for k in series},
        recale={k: _serie(passages["recale"][0], k) for k in series},
        brut_libre={k: _serie(passages["brut"][1], k) for k in series},
        recale_libre={k: _serie(passages["recale"][1], k) for k in series},
        criteres={nom: r.criteres(A, Al) for nom, (A, Al) in passages.items()},
        scores=scores,
    )
    json.dump(out, open(SORTIE, "w", encoding="utf-8"), ensure_ascii=False, default=float)
    with open(os.path.join(ICI, "retro_2015_scores.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["passage", "periode", "serie", "biais", "rmse", "ecart_max", "corr_variations", "n"])
        for s in scores:
            w.writerow([s["passage"], s["periode"], s["serie"], s["biais"], s["rmse"], s["ecart_max"],
                        s["corr_variations"], s["n"]])
    with open(os.path.join(ICI, "retro_2015.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["passage", "serie", "annee", "modele", "observe", "ecart"])
        for nom, (A, Al) in passages.items():
            for suffixe, B in (("change_impose", A), ("change_libre", Al)):
                for k in series:
                    for a in r.ANS:
                        o = r.OBS.get(k, {}).get(a)
                        if a in B[k] and isinstance(o, (int, float)):
                            w.writerow([f"{nom}_{suffixe}", k, a, round(B[k][a], 3), o, round(B[k][a] - o, 3)])
    c = out["criteres"]["recale"]
    print("critères (recalé) :", {k: v["ok"] for k, v in c.items()}, "| perte 2015-2019 :", round(r.perte(regl), 4))


if __name__ == "__main__":
    main()
