# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Assemble l'application en un seul fichier : simulateur.html (interface + moteur + point de départ calé
+ équations converties en MathML + police mathématique embarquée + traduction anglaise de l'interface, i18n_en.json).
Usage : python exporter_etat.py && python exporter_etat.py --2031 && python app/construire.py   (pandoc requis pour les équations)"""
import base64
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import equations  # noqa: E402
import paradigme  # noqa: E402

SOURCE_POLICE = "/usr/share/texmf/fonts/opentype/public/lm-math/latinmodern-math.otf"
lire = lambda n: open(os.path.join(ICI, n), encoding="utf-8").read()

eq = equations.exporter()
PARA = paradigme.svg_page()
police = os.path.join(ICI, "lmmath.woff")
try:  # régénère la police réduite si fontTools et Latin Modern Math sont disponibles
    from fontTools import subset
    if os.path.exists(SOURCE_POLICE):
        opts = subset.Options(); opts.flavor = "woff"; opts.layout_features = ["*"]
        f = subset.load_font(SOURCE_POLICE, opts)
        s = subset.Subsetter(opts); s.populate(text=equations.glyphes(eq)); s.subset(f)
        subset.save_font(f, police, opts)
except ImportError:
    pass

for etat, sortie, titre in [("etat_initial.json", "simulateur.html", None),
                            ("etat_initial_2031.json", "simulateur_2031.html", "Simulateur MOSAIC-K 2031")]:
    if not os.path.exists(os.path.join(ICI, etat)):
        continue
    page = lire("interface.html")
    if titre:
        page = page.replace("<title>Simulateur MOSAIC-K</title>", "<title>%s</title>" % titre)
    else:   # l'onglet Crises n'existe que dans la variante 2031
        page = page.replace(" Un onglet suit les crises : carte des vulnérabilités, diagrammes de phase, simulations aléatoires et règles de prévention.", "")
    page = page.replace("/*__MOTEUR__*/", lire("moteur.js"))
    page = page.replace("<!--__PARADIGME__-->", PARA)
    page = page.replace("/*__ETAT__*/null", lire(etat))
    page = page.replace("/*__I18N_EN__*/null", json.dumps(json.load(open(os.path.join(ICI, "i18n_en.json"), encoding="utf-8")), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") if os.path.exists(os.path.join(ICI, "i18n_en.json")) else "null")
    page = page.replace("/*__EQUATIONS__*/null", json.dumps(eq, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    retro = os.path.join(ICI, "..", "retro_2015_resultats.json")   # test sur le passé (retro_2015.py)
    page = page.replace("/*__VALIDATION__*/null", open(retro, encoding="utf-8").read() if os.path.exists(retro) else "null")
    page = page.replace("/*__POLICE_MATH__*/", base64.b64encode(open(police, "rb").read()).decode())
    with open(os.path.join(ICI, sortie), "w", encoding="utf-8") as f:
        f.write(page)
    print("%s : %.0f Ko" % (sortie, len(page.encode()) / 1024))
