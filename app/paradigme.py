# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-or-later — © 2026 Khalil Ben Ammar
"""Schéma du paradigme de MOSAIC-K : les boucles de rétroaction qui relient les blocs du modèle.

Le schéma est décrit ici (nœuds, liens signés, groupes), mis en page par Graphviz (dot) au moment de
l'assemblage, puis ses couleurs sont remplacées par les couleurs de la page (thèmes clair et sombre).
Usage : python app/paradigme.py   → écrit app/paradigme.svg (et paradigme.png à la racine du projet)
"""
import os
import re
import subprocess

ICI = os.path.dirname(os.path.abspath(__file__))

# couleurs provisoires, remplacées dans le SVG par les variables CSS de la page
COUL = {"goodwin": "#0000a1", "minsky": "#0000a2", "externe": "#0000a3", "neutre": "#0000a4",
        "fond": "#0000a5", "cadre": "#0000a6", "texte2": "#0000a7"}
VARS = {"#0000a1": "var(--accent)", "#0000a2": "var(--ref)", "#0000a3": "var(--bad)", "#0000a4": "var(--ink2)",
        "#0000a5": "var(--panel)", "#0000a6": "var(--rule)", "#0000a7": "var(--ink3)"}
PNG = {"#0000a1": "#5d7a12", "#0000a2": "#2f68b0", "#0000a3": "#b3412e", "#0000a4": "#4b5862",
       "#0000a5": "#ffffff", "#0000a6": "#c9d1cc", "#0000a7": "#7c878e"}

GROUPES = [
    ("reel", "Cycle réel (Goodwin, Keen)", [
        ("dem", "Demande effective\n(revenus + crédit nouveau\n+ dépense publique)"),
        ("prod", "Production\n(Leontief, capacités)"),
        ("emp", "Emploi formel\n(taux d'emploi λ)"),
        ("sal", "Salaires nominaux\n(Phillips : λ et dλ/dt)"),
        ("prof", "Part des profits"),
        ("inv", "Investissement\n(Keen : κ(π))"),
    ]),
    ("prix", "Prix (Kalecki)", [
        ("cout", "Coût unitaire\n(salaire ÷ productivité,\nintrants importés)"),
        ("prix", "Prix = (1 + marge) × coût"),
        ("infl", "Inflation"),
    ]),
    ("minsky", "Dette privée (Minsky)", [
        ("besoin", "Besoin de financement\n(investissement − profits)"),
        ("dette", "Dette des entreprises\net des ménages"),
        ("charge", "Charge de la dette"),
        ("pertes", "Créances douteuses"),
    ]),
    ("moore", "Banques et monnaie (Moore)", [
        ("credit", "Crédit bancaire\n(les crédits font les dépôts)"),
        ("monnaie", "Monnaie M2\n(sans effet causal sur\nl'inflation : test de Moore)"),
        ("fp", "Fonds propres\ndes banques"),
        ("immo", "Prix des actifs : immobilier,\nBourse (TUNINDEX)"),
    ]),
    ("etat", "État et BCT", [
        ("tdir", "Taux directeur\n(fixé par la BCT)"),
        ("transf", "Transferts sociaux\n(stabilisateurs)"),
        ("deficit", "Déficit public"),
        ("finbct", "Financement direct BCT\n(lois de finances)"),
    ]),
    ("ext", "Contrainte extérieure", [
        ("imp", "Importations"),
        ("ca", "Solde courant"),
        ("res", "Réserves de change"),
        ("change", "Change officiel (géré)"),
        ("energie", "Énergie importée servie"),
    ]),
    ("par", "Marché parallèle des devises", [
        ("prime", "Prime parallèle"),
        ("detour", "Transferts des émigrés\ndétournés"),
        ("achats", "Devises achetées par\nles importateurs rationnés"),
    ]),
    ("phys", "Ressources physiques", [
        ("ressources", "Eau, terres irriguées,\nparc électrique"),
        ("cap", "Capacités de production\n(capital, eau, électricité)"),
    ]),
    ("inf", "Économie informelle", [
        ("informel", "Emploi informel"),
    ]),
]

# (origine, destination, libellé, boucle) ; boucle = goodwin, minsky, externe ou neutre
LIENS = [
    ("dem", "prod", "+", "goodwin"), ("prod", "emp", "+", "goodwin"), ("emp", "sal", "+ Φ(λ)", "goodwin"),
    ("sal", "prof", "−", "goodwin"), ("prof", "inv", "+", "goodwin"), ("inv", "dem", "+", "goodwin"),
    ("inv", "besoin", "+", "minsky"), ("prof", "besoin", "−", "neutre"), ("besoin", "credit", "+", "minsky"),
    ("credit", "dette", "+", "minsky"), ("dette", "charge", "+", "minsky"), ("charge", "prof", "−", "minsky"),
    ("charge", "pertes", "+", "neutre"), ("pertes", "fp", "−", "neutre"), ("fp", "credit", "+ rationnement", "neutre"),
    ("credit", "monnaie", "+ dépôts", "neutre"), ("credit", "dem", "+ crédit nouveau", "neutre"),
    ("credit", "immo", "+", "neutre"), ("immo", "dem", "+ patrimoine", "neutre"), ("monnaie", "immo", "+ liquidité", "neutre"),
    ("tdir", "credit", "taux + marge", "neutre"),
    ("sal", "cout", "+", "neutre"), ("cout", "prix", "+", "neutre"), ("prix", "infl", "+", "neutre"),
    ("infl", "sal", "+ indexation", "neutre"),
    ("emp", "transf", "−", "neutre"), ("transf", "dem", "+", "neutre"), ("transf", "deficit", "+", "neutre"),
    ("deficit", "finbct", "+", "neutre"), ("finbct", "monnaie", "+ monnaie publique", "neutre"),
    ("dem", "imp", "+", "externe"), ("imp", "ca", "−", "externe"), ("ca", "res", "+", "externe"),
    ("res", "change", "dépréciation si ↓", "neutre"), ("change", "cout", "+ prix importés", "neutre"),
    ("res", "energie", "+", "neutre"), ("energie", "prod", "borne (rationnement)", "neutre"),
    ("res", "prime", "−", "externe"), ("prime", "detour", "+", "externe"), ("detour", "res", "−", "externe"),
    ("res", "achats", "− rationnement", "neutre"), ("achats", "prime", "+", "neutre"),
    ("achats", "cout", "+ surcoût", "neutre"),
    ("ressources", "cap", "+", "neutre"), ("cap", "prod", "borne", "neutre"),
    ("emp", "informel", "−", "neutre"),
]


# mise en page à la main (points, origine en haut à gauche) : 3 × 3 groupes, le cycle réel au centre
H_TOT = 925
L_TOT = 1520
CADRES = {  # groupe : (x0, y0, largeur, hauteur)
    "phys": (20, 30, 360, 220), "etat": (420, 30, 500, 220), "moore": (960, 30, 540, 220),
    "inf": (20, 290, 360, 320), "reel": (420, 290, 500, 320), "minsky": (960, 290, 540, 320),
    "prix": (20, 650, 360, 240), "ext": (420, 650, 500, 240), "par": (960, 650, 540, 240),
}
POS = {
    "ressources": (125, 110), "cap": (270, 200),
    "deficit": (540, 90), "finbct": (785, 90), "transf": (540, 190), "tdir": (785, 190),
    "monnaie": (1060, 90), "fp": (1420, 90), "credit": (1060, 190), "immo": (1300, 190),
    "informel": (200, 450),
    "prod": (540, 350), "dem": (785, 350), "emp": (540, 450), "inv": (785, 450), "sal": (540, 550), "prof": (785, 550),
    "besoin": (1060, 350), "dette": (1250, 350), "charge": (1250, 470), "pertes": (1420, 470),
    "infl": (90, 690), "cout": (285, 715), "prix": (190, 830),
    "change": (540, 700), "imp": (780, 700), "res": (660, 780), "energie": (540, 860), "ca": (780, 860),
    "prime": (1060, 700), "detour": (1420, 790), "achats": (1060, 860),
}
# arêtes tracées à la main (lignes brisées) pour contourner les nœuds : (départ, arrivée) -> points
ROUTES = {  # points intermédiaires ; les extrémités sont prises sur le bord des nœuds
    ("dem", "imp"): ([(655, 395), (655, 640)], (14, 0)),
    ("emp", "transf"): ([(435, 440), (435, 190)], (0, 0)),
    ("energie", "prod"): ([(400, 860), (400, 362)], (0, -100)),
    ("achats", "cout"): ([(1060, 905), (285, 905)], (0, 0)),
}


_TAILLES = {}


def tailles():
    """Largeur et hauteur (points) de chaque nœud, mesurées par Graphviz sans les arêtes tracées à la main."""
    if not _TAILLES:
        import json
        out = subprocess.run(["neato", "-n2", "-Tjson"], input=dot_source(False), capture_output=True, text=True,
                             check=True).stdout
        for o in json.loads(out)["objects"]:
            if "width" in o:
                _TAILLES[o["name"]] = (float(o["width"]) * 72, float(o["height"]) * 72)
    return _TAILLES


def bord(n, vers):
    """Point du bord du nœud n sur le segment qui va de son centre vers le point `vers`."""
    (cx, cy), (w, h) = POS[n], tailles()[n]
    dx, dy = vers[0] - cx, vers[1] - cy
    t = min(w / 2 / abs(dx) if dx else 1e9, h / 2 / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t


def route(a, b):
    """Attribut pos/lp Graphviz pour une ligne brisée de a à b (y retourné), flèche à la fin."""
    mil, (dlx, dly) = ROUTES[(a, b)]
    pts = [bord(a, mil[0])] + mil + [bord(b, mil[-1])]
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    d = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    q = pts[:-1] + [(x2 - 7 * (x2 - x1) / d, y2 - 7 * (y2 - y1) / d)]
    seq = [q[0]]
    for k in range(len(q) - 1):
        seq += [q[k], q[k + 1], q[k + 1]]
    f = lambda x, y: f"{x:.1f},{H_TOT - y:.1f}"
    k = max(range(len(pts) - 1), key=lambda k: abs(pts[k + 1][0] - pts[k][0]) + abs(pts[k + 1][1] - pts[k][1]))
    lx, ly = (pts[k][0] + pts[k + 1][0]) / 2 + dlx, (pts[k][1] + pts[k + 1][1]) / 2 + dly
    if pts[k][0] == pts[k + 1][0]:
        lx += 12
    else:
        ly -= 7
    return f'pos="e,{f(x2, y2)} ' + " ".join(f(*pt) for pt in seq) + f'", lp="{f(lx, ly)}"'


def dot_source(routes=True):
    L = ['digraph paradigme {',
         '  graph [splines=true, overlap=true, sep="+6", esep="+3", pad=0.15, '
         f'bgcolor="transparent", fontname="IBM Plex Sans", fontsize=13, fontcolor="{COUL["neutre"]}", '
         'labeljust=l];',
         f'  node [shape=box, style="rounded,filled", fillcolor="{COUL["fond"]}", color="{COUL["neutre"]}", '
         'penwidth=1, fontname="IBM Plex Sans", fontsize=13, margin="0.10,0.05"];',
         f'  edge [color="{COUL["neutre"]}", fontcolor="{COUL["neutre"]}", fontname="IBM Plex Sans", fontsize=11.5, '
         'arrowsize=0.7, penwidth=1];']
    for gid, titre, noeuds in GROUPES:
        for nid, lib in noeuds:
            lib = lib.replace("\n", "\\n")
            x, y = POS[nid]
            L.append(f'  {nid} [label="{lib}", pos="{x},{H_TOT - y}!"];')
    L.append(f'  coin1 [style=invis, label="", width=0.01, height=0.01, pos="0,0!"];')
    L.append(f'  coin2 [style=invis, label="", width=0.01, height=0.01, pos="{L_TOT},{H_TOT}!"];')
    for a, b, lib, boucle in LIENS:
        attrs = [f'label="{lib}"']
        if (a, b) in ROUTES and routes:
            attrs += [route(a, b)]
        if boucle != "neutre":
            attrs += [f'color="{COUL[boucle]}"', f'fontcolor="{COUL[boucle]}"', 'penwidth=2.2']
        L.append(f'  {a} -> {b} [{", ".join(attrs)}];')
    L.append('}')
    return "\n".join(L)


def svg_page():
    """SVG pour la page : couleurs remplacées par les variables CSS, taille fixée par viewBox."""
    svg = subprocess.run(["neato", "-n2", "-Tsvg"], input=dot_source(), capture_output=True, text=True, check=True).stdout
    svg = svg[svg.index("<svg"):]
    svg = ajouter_cadres(svg)
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    svg = re.sub(r'<title>[^<]*</title>', "", svg)
    svg = re.sub(r'\swidth="[^"]+"\s+height="[^"]+"', "", svg, count=1)
    for k, v in VARS.items():
        svg = svg.replace(k, v)
    svg = svg.replace('fill="black"', 'fill="currentColor"').replace('stroke="black"', 'stroke="currentColor"')
    svg = svg.replace('fill="white"', 'fill="none"').replace('stroke="transparent"', 'stroke="none"')
    svg = svg.replace('font-family="IBM Plex Sans"', 'font-family="IBM Plex Sans, system-ui, sans-serif"')
    svg = re.sub(r"<svg\s+", '<svg fill="currentColor" ', svg, count=1)
    svg = svg.replace("<svg ", '<svg role="img" aria-label="Schéma des boucles de rétroaction de MOSAIC-K : '
                      'cycle de Goodwin-Keen, dette de Minsky, monnaie endogène de Moore, prix de Kalecki, contrainte '
                      'extérieure et marché parallèle des devises" class="paradigme" ', 1)
    return svg


def ajouter_cadres(svg, couleurs=None):
    """Ajoute les cadres des groupes sous les nœuds (Graphviz n'en dessine pas en placement fixe), leurs titres
    par-dessus les arêtes, et un halo couleur de fond autour des étiquettes pour qu'aucun trait ne les barre."""
    c = couleurs or {k: k for k in VARS}
    titres = {g: t for g, t, _ in GROUPES}
    halo = f'stroke="{c["#0000a5"]}" stroke-width="4" stroke-linejoin="round" paint-order="stroke" '
    cadres, textes = [], []
    for g, (x0, y0, w, h) in CADRES.items():
        y = y0 - H_TOT
        cadres.append(f'<rect x="{x0}" y="{y}" width="{w}" height="{h}" rx="10" fill="none" '
                      f'stroke="{c["#0000a6"]}" stroke-dasharray="5 4"/>')
        textes.append(f'<text x="{x0 + 12}" y="{y + 18}" font-family="IBM Plex Sans" font-size="15" '
                      f'font-weight="600" {halo}fill="{c["#0000a7"]}">{titres[g]}</text>')
    svg = re.sub(r'(<g id="edge\d+" class="edge">.*?</g>)',
                 lambda m: m.group(1).replace("<text ", "<text " + halo), svg, flags=re.S)
    g0 = svg.index('<g id="graph0"')
    i = svg.index(">", svg.index("<polygon", g0)) + 1
    svg = svg[:i] + "".join(cadres) + svg[i:]
    k = svg.rindex("</g>")
    return svg[:k] + "".join(textes) + svg[k:]


def png(chemin):
    src = dot_source()
    for k, v in PNG.items():
        src = src.replace(k, v)
    svg = subprocess.run(["neato", "-n2", "-Tsvg"], input=src, capture_output=True, text=True, check=True).stdout
    svg = ajouter_cadres(svg[svg.index("<svg"):], PNG)
    svg = svg.replace('fill="transparent"', 'fill="white"', 1)
    tmp = chemin + ".svg"
    open(tmp, "w", encoding="utf-8").write(svg)
    try:
        import cairosvg
        cairosvg.svg2png(url=tmp, write_to=chemin, scale=2.0, background_color="white")
    except ImportError:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(device_scale_factor=2)
            pg.set_content('<body style="margin:0;background:#fff">' + svg + '</body>')
            pg.locator("svg").screenshot(path=chemin); b.close()
    os.remove(tmp)


if __name__ == "__main__":
    open(os.path.join(ICI, "paradigme.svg"), "w", encoding="utf-8").write(svg_page())
    png(os.path.join(os.path.dirname(ICI), "paradigme.png"))
    print("paradigme.svg et paradigme.png écrits")
