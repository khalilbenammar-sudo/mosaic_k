# MOSAIC-K

*[English](README.md) | Français*

**M**odèle **O**uvert, **S**tock-flux cohérent, **A**vec **I**nformel et **C**ontraintes physiques — dynamique de **K**een-Minsky.

Prototype de modèle macroéconomique hors équilibre général pour un pays à revenu intermédiaire de type Tunisie. Il réunit dans un seul cadre les éléments discutés :

| Élément | Où dans le modèle |
|---|---|
| Noyau Keen-Minsky : courbe de Phillips (cycle de Goodwin), investissement non linéaire fonction de la part des profits, dette privée endogène, spéculation « Ponzi » | blocs 2, 6c, 6e, 11 |
| Économie ouverte : balance des paiements, réserves, change géré, prime de risque, dette en devises, arrêt brutal des financements | blocs 3, 14 |
| 5 branches marchandes en entrées-sorties + administration non marchande | blocs 7, 8, 9 |
| Informel transversal (part informelle de chaque branche), contrebande, marché des changes parallèle | blocs 7a, 9, 10 |
| Transferts des émigrés en deux canaux, dépôts de la diaspora, émigration endogène | blocs 6a, 14 |
| Eau (barrages, dessalement, nappes, salinisation), terres irriguées et pluviales | bloc 5 |
| Capacité électrique installée (gaz / renouvelable), délestages, subvention plafonnée, entreprise publique d'énergie | blocs 5, 6d, 9 |
| Banques, créances douteuses, rationnement du crédit, recapitalisation publique | blocs 11, 12 |
| Fonctions d'investissement et courbe de Phillips **estimées** sur 1990-2024 | `estimation.py`, § 9 |
| Secteur public / secteur privé : production, investissement, épargne | bloc 15a, § 10 |

> **Calibrage sur les données tunisiennes 2024.** Les stocks et les flux sont exprimés en **milliards de dinars courants** (PIB 2024 = 159,8 Md TND) et proviennent de l'INS, de la BCT, du ministère des Finances, de l'ONEM et du ministère de l'Agriculture. Ils sont confrontés à des sources internationales (Banque mondiale, FMI, FAO, OIT, IRENA, BloombergNEF) : voir § 7 et `validation_donnees.csv`. Le modèle reproduit exactement les grands agrégats de 2024. La courbe de Phillips et la fonction d'investissement sont estimées économétriquement (§ 9) ; les autres paramètres de comportement restent des valeurs plausibles. Les projections illustrent des **mécanismes**, ce ne sont pas des prévisions.

---

## 1. Démarrage rapide

```bash
pip install numpy scipy matplotlib
python estimation.py     # facultatif : réestime l'investissement et la courbe de Phillips -> estimations.json
python scenarios.py
```

Sorties :
- `resultats_scenarios.csv` : 45 indicateurs annuels pour 5 scénarios (montants en Md TND courants, change en TND/USD) ;
- `validation_donnees.csv` : chaque donnée de calibrage, sa source nationale, la valeur d'une source internationale et l'écart ;
- `tableau_de_bord.png` et `tableau_de_bord_complement.png` : graphiques comparatifs ;
- `termes_echange.png` : prix, volumes, termes de l'échange, PIB réel et revenu réel ;
- `public_prive.png` : valeur ajoutée, investissement et épargne des secteurs public et privé ;
- `choc_monetaire.png` : choc monétaire externe de fin 2026 et ses variantes ;
- `double_choc.png` : double choc monétaire et énergétique ;
- `app/simulateur.html` : le simulateur en temps réel, à ouvrir dans un navigateur (§ 14) ;
- `marche_parallele.png` : le marché parallèle des devises comme variable d'ajustement (§ 18) ;
- `crises.py`, `crises_diagnostic.png`, `crises_prevention.png`, `resultats_crises.csv`, `resultats_crises.json` et `app/crises_mc.js` : crises, vulnérabilités, chocs aléatoires et règles de prévention (§ 21) ;
- `bourse.py`, `bourse.png` et `resultats_bourse.csv` : la Bourse de Tunis, prévisions du TUNINDEX par scénario et contribution à l'économie (§ 20) ;
- `paradigme.png` : schéma des boucles de rétroaction du modèle (§ 19), dessiné par `app/paradigme.py` ;
- `test_moore.py`, `test_moore.json` et `test_moore.png` : le test de causalité de Basil Moore (§ 17) ;
- `keen.py`, `resultats_keen.csv` et `keen.png` : les idées de Steve Keen et leurs effets (§ 16) ;
- `modele_2031.py`, `resultats_2031.csv`, `loi_cheque_2031.png` et `app/simulateur_2031.html` : la variante « loi stricte sur le chèque », horizon 2031 (§ 15) ;
- restitution détaillée (§ 11) : `restitution_pib_secteurs.csv`, `restitution_emploi.csv`, `restitution_solde_courant.csv` (séparateur « ; », virgule décimale, s'ouvrent directement dans Excel) et les graphiques `pib_secteurs.png`, `emploi_categories.png`, `solde_courant.png`.

Le script affiche aussi les contrôles de cohérence comptable.

En Python :

```python
import modele as m                        # lit donnees_tunisie.py
M = m.MosaicK(exo=m.scenario("choc"))   # "reference", "choc", "adaptation", "minsky", "tdech",
                                         # "monetaire", "monetaire_severe", "monetaire_fmi",
                                         # "energie", "double", "double_fmi"
H = M.simuler()                          # liste de dictionnaires trimestriels
P = m.parametres(); P["phi1"] = 0.01     # modifier un paramètre
M2 = m.MosaicK(P=P)
```

Pour créer un scénario, il suffit d'écrire une fonction `an -> dict` qui modifie `exo_reference(an)`, puis de la passer en `exo=`.

---

## 2. Architecture

- **Horizon.** De 2024 (année de base) à 2036. Le paramètre `an1` le modifie : `an1 = 2037` donne 2036 comme dernière année complète.
- **Temps.** Continu, discrétisé au trimestre (`dt = 0,25`). Tous les flux sont des taux annuels ; les stocks évoluent de flux × dt.
- **Résolution.** Récursive : les décisions de dépense dépendent des valeurs de la période précédente, et la production est résolue chaque période par Leontief sous contraintes. Aucun équilibre n'est imposé : les marchés des biens, du travail et des changes sont en déséquilibre et s'ajustent par les stocks, les importations, les prix et le chômage.
- **Branches.** Agriculture (A), Industrie (I), Énergie (E), BTP-immobilier (C), Services marchands (S). L'administration publique est non marchande.
- **Secteurs institutionnels.** Ménages formels (H1), ménages modestes, informels et récepteurs de transferts (H2), entreprises (une par branche, dont l'entreprise publique d'énergie), banques, État, banque centrale, reste du monde.

### 2.1 Matrice des bilans (simplifiée)

| | H1 | H2 | Entreprises | Banques | État | Banque centrale | Reste du monde | Σ |
|---|---|---|---|---|---|---|---|---|
| Dépôts en dinars | +Dep1 | +Dep2 | +DepF | −Dép | | | +DepRoW (diaspora) | 0 |
| Crédits en dinars | −Mort | | −L | +L +Mort | | | | 0 |
| Crédits en devises (× e) | | | −LFX | | | | +LFX | 0 |
| Obligations publiques | +B1 | | | +Bb | −B | +Bcb | | 0 |
| Dette publique en devises (× e) | | | | | −FXG −FXC −FXI | | +FXG +FXC +FXI | 0 |
| Réserves obligatoires | | | | +Rb | | −Rb | | 0 |
| Avances de la BC | | | | −Adv | | +Adv | | 0 |
| Réserves de change (× e) | | | | | | +Res | −Res | 0 |
| Devises informelles (× e) | | +FX2 | | | | | −FX2 | 0 |
| Fonds propres étrangers (IDE) | | | −EqRoW | | | | +EqRoW | 0 |
| Terrains | +p·Land_H | | +p·Land_F | | | | | p·Land |
| Capital | | | +K | | | | | K |

### 2.2 Flux principaux (matrice des transactions, lignes clés)

| Flux | Ménages | Entreprises | Banques | État | BC | RdM |
|---|---|---|---|---|---|---|
| Consommation, logement | −C −Hs | +ventes | | | | |
| Salaires formels, revenu mixte informel | +WB, +VAinf | −WB | | | | |
| Salaires publics, transferts, pensions | +WG +SB +SS | | | −WG −SB −SS | | |
| Impôts (TVA, IR, IS, cotisations, droits) | −IR | −IS −CS | −IS | +T | | |
| Subvention énergie | | +sub (E) | | −sub | | |
| Intérêts en dinars | ±iD·Dep, +iB·B1, −iM·Mort | −iL·L, +iD·DepF | ± | −iB·B | +iB·Bcb | −iD·DepRoW |
| Intérêts en devises | | −iFX·e·LFX | | −iFX·e·FXG… | +r_w·e·Res | ± |
| Dividendes | +Div | −Div | −Divb | | | +Div_RoW |
| Exportations, importations | | +X, −M | | | | −X +M |
| Transferts des émigrés | +e·Rem | | | | | −e·Rem |
| Pertes sur créances (transfert en capital) | +wo_m | +wo | −wo | | | |
| Recapitalisation bancaire | | | +RECAP | −RECAP | | |
| Σ = capacité de financement | NL_H | NL_F | NL_B | NL_G | 0 | −Solde courant |

---

## 3. Équations, bloc par bloc

Les numéros renvoient aux blocs commentés dans `modele.py` (méthode `_flux`).

### Bloc 2 : salaires, la courbe de Phillips à la Keen-Goodwin

ŵ = θ_a·g_a + Φ(λ) + γ·π₋₁ + (1−γ)·π_cible, avec Φ(λ) = φ₁·[1/(1−λ)² − 1/(1−λ₀)²]

Valeurs estimées (§ 9) : transmission de la productivité θ_a = 0,69, indexation γ = 0,32, pente φ₁ = 0,0033 (très faible : la courbe est presque plate en Tunisie).

λ = (emploi formel + emploi public + ψ·emploi informel) / population active, avec ψ = 0,3.

L'informel ne compte que partiellement dans la pression salariale : c'est l'« armée de réserve » qui amortit le cycle de Goodwin.

### Bloc 3 : change, prime parallèle, taux d'intérêt

- **Change officiel :** ê = k₁·max(0, −ΔRés/M) − 0,1·max(0, couverture − 6)/6 + k₂·(π − π_monde) + k₃·max(0, 1 − couverture/3). C'est un glissement en parité de pouvoir d'achat ; la banque centrale laisse filer le dinar quand elle perd des réserves.
- **Prime parallèle :** cible = p₀ + p₁·max(0, 1 − couverture/4) + p₂·pénurie de devises informelles, avec ajustement progressif.
- **Taux directeur :** exogène, fixé par les décisions de la BCT (8 % en 2024, 7,5 % à partir du 26 mars 2025, 7 % depuis le 31 décembre 2025, maintenu ensuite) ; un scénario peut s'en écarter par l'hypothèse `i_cb_add`. Ce n'est pas une variable d'ajustement : il ne réagit ni à l'inflation ni au change (mise à jour de novembre 2026, qui remplace la règle de Taylor). Les crédits sont à taux variable (taux directeur + marge). La marge augmente avec le ratio dette/excédent d'exploitation des entreprises.
- **Risque pays :** r₀ + r₁·max(0, dette extérieure/PIB − 0,65)² + r₂·max(0, 1 − couverture/3).
- **Accès aux financements extérieurs :** avail = 1/(1 + exp(25·(risque − 12 %))). Quand le risque dépasse ≈ 12 %, les marchés se ferment (arrêt brutal).

### Bloc 4 : prix

Le prix cible d'une branche est une marge sur le coût unitaire. Le coût unitaire comprend les consommations intermédiaires au prix d'usage, les intrants importés au prix e·p*·(1+droits), le coût salarial et, pour l'énergie, le gaz importé.

La marge augmente avec l'utilisation des capacités ; pour l'agriculture, elle augmente avec la pénurie. Pour l'agriculture et l'industrie, la cible est en partie alignée sur la parité d'importation, ce qui transmet le change et les prix mondiaux. Les prix s'ajustent progressivement vers la cible.

### Bloc 5 : contraintes physiques

**Eau**
- Ressources : apports conventionnels lissés par les barrages + dessalement + réutilisation des eaux usées.
- Priorités : ménages et activités non agricoles d'abord, l'agriculture reçoit le reliquat.
- Surexploitation des nappes : plafonnée et proportionnelle au stock de la nappe ; elle provoque la salinisation des terres irriguées.

**Terres et capacité agricole**
- Capacité agricole = min(terres irriguées × rendement, eau disponible / besoin unitaire) + terres pluviales × rendement × pluie^1,2.

**Électricité**
- Capacité = 8,76 × (gaz en GW × facteur de charge + renouvelable en GW × facteur de charge), exprimée en TWh.
- Le renouvelable est appelé en premier ; le gaz complète et son coût entre dans la balance des paiements.

### Bloc 6 : décisions de dépense

**6a. Transferts des émigrés**
- Montant (en devises) = r × nombre d'émigrés × salaire européen × propension.
- La propension augmente avec le chômage et avec la sécheresse.
- Part informelle = s₀ + s₁·(prime parallèle).
- Répartition : 30 % du canal formel vont à H1, le reste et tout l'informel vont à H2.

**6b. Ménages**
- Consommation : la cible est α₁·RDB₋₁ + α₂·patrimoine, avec ajustement progressif. α₁ baisse quand le taux créditeur réel monte.
- Logement : H2 consacre une part plus forte des transferts reçus au logement.

**6c. Investissement des entreprises (Keen)**
- **Entreprises privées** (part 1 − θ_j de chaque branche) : investissement désiré I*/VA_privée = κ̄·(1 + euphorie) + (pente/k₂)·[exp(k₂·(π − π₀)) − 1], multiplié par (u/u₀)^ζ. Ici π est la part des profits nets d'intérêts et d'amortissements dans la valeur ajoutée formelle. L'investissement effectif rejoint I* progressivement : ΔI = β_I·(I* − I). Valeurs estimées (§ 9) : pente 0,97, ζ = 1, β_I = 0,22 par an.
- **Entreprises publiques** (part θ_j : 6 % de l'industrie, 2 % du BTP, 6 % des services) : investissement = k_pub·VA publique, freiné quand la dette publique dépasse son seuil.
- Le financement externe est rationné quand les fonds propres bancaires sont insuffisants, et selon l'accès aux devises.
- Les IDE financent un investissement additionnel dans l'industrie.

**6d. Électricité**
- Investissement en gaz pour maintenir une marge de réserve de 15 %, plus un programme renouvelable exogène.
- L'entreprise publique d'énergie réduit ses investissements quand ses intérêts dépassent 60 % de son excédent d'exploitation.

**6e. Spéculation foncière (Ponzi)**
- Pendant une phase d'euphorie, les promoteurs achètent des terrains à crédit, d'autant plus que les prix fonciers montent plus vite que le taux d'intérêt.
- Ensuite, ils revendent progressivement, ce qui fait baisser les prix (déflation par la dette).

**6f. État**
- Salaires publics et achats publics.
- Investissement public de base, dessalement et irrigation.
- Transferts sociaux (une partie est contracyclique) et pensions.

**6g. Exportations**
- Fonction de la demande mondiale et du taux de change réel, avec ajustement progressif.
- Les exportations agricoles sont proportionnelles à la récolte.

### Blocs 7 et 8 : ventilation de la demande et production

- **Ventilation.** Chaque composante de la demande est répartie entre production domestique et importations, avec une propension qui dépend du taux de change réel. Ces propensions sont comprimées quand les réserves passent sous 3 mois.
- **Contrebande.** Une part des achats de biens industriels passe par la contrebande, payée avec les devises du canal informel. La part non servie revient au circuit formel.
- **Production :** Y = min(capacité effective, A_d·Y + demande finale), résolu par itération.
  - La demande non servie par la production domestique est importée (importations résiduelles, dont la pénurie alimentaire).
  - Un délestage électrique réduit la capacité des autres branches selon leur dépendance à l'électricité.
  - Le délestage est d'abord supporté par la consommation finale d'électricité.

### Blocs 9 et 10 : revenus, emploi, informel

- **Partage de la valeur ajoutée :** une part σ_j est informelle et va à H2 comme revenu mixte, sans TVA reversée ni cotisations ; le reste est formel.
- **Emploi :** formel = (1−σ)·Y/a, informel = σ·Y/(ρ·a), avec ρ = 0,45.
- **Agriculture :** l'emploi agricole s'ajuste progressivement, les exploitations familiales retenant la main-d'œuvre en cas de sécheresse.
- **Informalité :** la part σ_j augmente quand l'emploi formel recule.
- **Subvention énergétique :** elle couvre l'écart entre prix de revient et tarif, dans la limite de 2,5 % du PIB. Au-delà, l'entreprise publique d'énergie s'endette et les tarifs sont relevés partiellement.

### Bloc 11 : financement des entreprises, défauts

- **Besoin de financement :** investissement + achats de terrains + fonds de roulement − autofinancement − IDE.
- **Ventilation de l'emprunt :** une part en devises, selon la branche et l'accès aux marchés.
- **Arrêt brutal :** remboursement forcé d'une partie des prêts en devises quand les marchés se ferment.
- **Créances douteuses :** taux de passage en pertes = w₀ + w₁·(hausse du ratio intérêts/excédent) + w₂·(hausse du chômage). La dette de l'entreprise publique d'énergie est garantie par l'État et n'est pas passée en pertes.

### Blocs 12 et 13 : banques et État

- **Banques :**
  - Profit = marge d'intérêt − frais de fonctionnement − pertes sur créances.
  - Les avances de la banque centrale équilibrent le bilan. Quand les ménages retirent des billets, leurs dépôts baissent et le refinancement des banques augmente d'autant (§ 12).
  - Si le ratio fonds propres/crédits passe sous 6 %, l'État recapitalise les banques jusqu'à 10 %.
- **État :**
  - Déficit = dépenses − recettes. Une consolidation automatique s'enclenche au-delà de 85 % de dette.
  - Emprunts en devises : une part du déficit commercial + refinancement + reconstitution des réserves, le tout limité par l'accès aux marchés.
  - Le reste est financé en obligations ; la banque centrale en achète 10 %.

### Bloc 14 : balance des paiements

- **Solde courant :** X − M (y compris contrebande) − revenus versés (intérêts en devises, dividendes des IDE, intérêts de la diaspora) + intérêts des réserves + transferts.
- **Compte financier :** emprunts publics et privés en devises nets, concessionnels, IDE, dépôts de la diaspora, moins l'accumulation de devises informelles par H2.
- ΔRéserves = solde courant + compte financier.
- **Plancher de réserves :** si les réserves passent sous 1,5 mois, l'État obtient un financement exceptionnel de type FMI.

### Bloc 15b : prix, volumes et termes de l'échange

Les prix et les quantités du commerce extérieur sont suivis séparément.

- **Prix mondiaux.** Deux jeux de prix en devises coexistent : `pw` pour les produits importés (avec une prime alimentaire possible) et `pwx` pour les produits exportés (avec des primes par branche, `xprem`). Le gaz a son propre prix, `pw_gas`.
- **Prix d'exportation en dinars :** px_j = ψx_j·e·pwx_j + (1 − ψx_j)·p_j. L'agriculture est presque preneuse de prix (ψx = 0,85, huile d'olive) ; l'industrie est à moitié (0,5) ; le tourisme l'est moins (0,4). La différence (px − p)·X entre dans la valeur ajoutée des exportateurs, donc dans leurs profits, donc dans leur investissement (canal Keen).
- **Compétitivité :** le volume exporté dépend de e·pwx/px.
- **Volumes :** X_vol = Σ X_j ; M_vol = somme de toutes les importations, chacune déflatée par son propre prix mondial et revalorisée aux prix de 2024. Cela couvre la consommation, les achats publics, l'investissement, les intrants, le gaz, les importations résiduelles et la contrebande.
- **Prix unitaires et termes de l'échange :** Px = (X/e)/X_vol, Pm = (M/e)/M_vol, TdE = (Px/Pm), avec 2024 = 1.
- **Revenu réel :** le gain (ou la perte) de termes de l'échange vaut X_vol·Px₀·(TdE − 1). Le revenu intérieur brut réel est égal au PIB réel plus ce gain. Le PIB réel mesure ce que l'économie produit ; le RIB réel mesure ce que cette production permet d'acheter.

---

## 4. Vérifications de cohérence (à chaque pas)

1. **Somme des capacités de financement nulle :** ménages + entreprises + banques + État + banque centrale + reste du monde = 0.
2. **Équation redondante de la banque centrale :** sa valeur nette calculée par les stocks doit égaler celle calculée par les flux (seule la réévaluation des réserves la fait varier). Les dépôts des ménages, les crédits, les obligations, les avances et les réserves de change sont tous des soldes résiduels. Une seule erreur de flux n'importe où ferait donc échouer ce test.
3. **PIB par la dépense = PIB par les revenus.**
4. **Épargne − investissement = solde courant**, en additionnant les comptes des secteurs public et privé (§ 10).

Écart maximal sur 2024-2036 et dans tous les scénarios : environ 10⁻⁹, c'est-à-dire les arrondis machine.

---

## 5. Scénarios fournis

> **Mise à jour de novembre 2026 : taux directeur exogène.** Le taux directeur n'est plus déterminé par une règle de Taylor : il suit les décisions de la BCT (7 % depuis fin 2025) dans tous les scénarios. Les chiffres de ce README antérieurs à cette mise à jour ont été obtenus avec la règle de Taylor ; `resultats_scenarios.csv` et les graphiques sont recalculés. Dans les chocs monétaires, la règle portait le taux à 12-15 % vers 2030 ; à taux fixé, l'inflation et la dette publique de 2036 sont un peu plus basses (choc sévère : inflation 9,5 % au lieu de 10,2 %, dette 89 % du PIB au lieu de 99 %), car le modèle ne relie pas le change au taux d'intérêt. Le curseur « Taux directeur de la BCT : écart à 7 % » permet de simuler une décision différente.

| Scénario | Hypothèses |
|---|---|
| **Référence** | Croissance mondiale 2,8 %, pluviométrie −0,4 %/an, 0,15 GW renouvelables/an, +15 Mm³ de dessalement/an, tarifs de l'énergie +4 %/an (en dessous de l'inflation) |
| **Choc climatique et gazier** | Pluviométrie −0,8 %/an, sécheresse 2026-2027 (−20 %), prix du gaz ×1,7 puis ×1,4, inflation alimentaire mondiale +2,5 pts (2026-2035) |
| **Choc + adaptation et transition** | Même choc, plus 0,7 GW/an de solaire et d'éolien, +60 Mm³/an de dessalement, efficience de l'irrigation (−2 %/an d'eau par unité), prêts concessionnels de 1,2 % du PIB/an de 2026 à 2035, tarifs +7 %/an |
| **Boom du crédit (Minsky)** | 2025-2030 : marges de crédit −2 pts, investissement désiré +50 %, spéculation foncière croissante, boom des prêts immobiliers, règles prudentielles suspendues ; retour à la normale en 2031 |
| **Choc monétaire externe (fin 2026)** | À partir du T4 2026 : taux mondiaux +350 pb pendant 18 mois puis décrue, prime de risque pays +800 pb pendant un an résorbée en deux ans, IDE −60 % en 2027-2028, retraits de 30 % des dépôts de la diaspora, croissance mondiale 0,8 % puis 1,8 % |
| **Choc monétaire sévère (arrêt brutal)** | Même choc, avec prime pays +1 500 pb pendant 18 mois, IDE −80 %, retraits de 60 % des dépôts de la diaspora |
| **Choc monétaire + programme FMI** | Choc central, plus 1,5 % du PIB par an de financements officiels en 2027-2029 et hausse des tarifs de l'énergie de 7 %/an |
| **Choc énergétique (fin 2026)** | À partir du T4 2026 : gaz ×1,7 pendant un an puis ×1,4 ; produits pétroliers +50 % en un an, puis repli à ≈ +30 % |
| **Double choc monétaire et énergétique** | Choc monétaire central + choc énergétique, simultanés |
| **Double choc + programme FMI** | Double choc, plus financements officiels (1,5 % du PIB/an, 2027-2029) et tarifs de l'énergie +7 %/an |
| **Termes de l'échange favorables** | 2026-2035 : prix mondiaux à l'exportation au-delà de l'inflation mondiale (agriculture +4 %/an, industrie +1,2 %/an, tourisme +1 %/an) ; gaz 25 % moins cher à partir de 2026 |

> **Mise à jour du 29 octobre 2026.** Depuis l'intégration de l'échéancier de la dette extérieure (§ 14), les réserves sont plus basses (3,5 mois au plus bas en référence) et les chocs extérieurs se transmettent plus fortement au dinar et à l'inflation. Dans le choc monétaire sévère, par exemple, les réserves tombent à 1,6 mois, le dinar atteint 7,2 TND/USD en 2036 et l'inflation 10 %. Les tableaux ci-dessous datent d'avant cette intégration : les valeurs à jour sont dans `resultats_scenarios.csv` et dans le simulateur.
>
> **Mise à jour d'octobre 2026.** Les tableaux de cette section ont été établis avant l'intégration de la monnaie fiduciaire (§ 12). Celle-ci modifie les résultats de 2036 d'au plus 2 points de dette publique, 0,8 point d'inflation et 0,5 mois de réserves, sans changer les conclusions. Les valeurs à jour sont dans `resultats_scenarios.csv`.

### Ce que montrent les simulations (mécanismes, pas prévisions)

Horizon : 2025-2036. Le tableau donne les niveaux de 2036 ; les extrêmes atteints en cours de période sont entre parenthèses.

| | Référence | Choc climatique et gazier | Choc + adaptation | Boom du crédit | Termes de l'échange favorables |
|---|---|---|---|---|---|
| Croissance réelle (%) | 1,4 | 1,4 (min −1,9) | 1,1 (min −1,3) | 1,2 (max 2,2, min 0,1) | 2,2 |
| PIB réel (2024 = 100) | 115 | 112 | 115 | 114 | 126 |
| Revenu intérieur réel (2024 = 100) | 116 | 107 | 113 | 115 | 134 |
| Chômage (%) | 16,7 | 17,9 (max 19,8) | 16,6 (max 19,0) | 17,7 (min 15,0) | 12,6 |
| Inflation (%) | 7,0 | 8,7 | 6,1 | 6,8 | 7,0 |
| Dette publique (% PIB) | 108 | 117 | 106 | 111 | 89 |
| Réserves (mois d'importations) | 5,8 | 5,6 | 7,1 | 5,1 | 5,5 |
| Change (TND/USD) | 3,9 | 4,4 | 4,0 | 3,8 | 3,9 |
| Termes de l'échange (2024 = 100) | 101 | 94 | 97 | 101 | 111 |
| Capacité agricole (2024 = 100) | 94 | 89 (min 80) | 95 (min 81) | 94 | 93 |
| Marge de capacité électrique (%) | 11 | 6 | 32 | 15 | 14 |
| Investissement public / privé (% PIB) | 4,3 / 9,5 | 4,2 / 8,8 | 5,4 / 9,1 | 4,4 / 8,9 | 5,1 / 11,5 |

- **Référence.**
  - Croissance de 1,0 à 1,4 % par an, chômage quasi stable autour de 17 %, inflation remontant de 4 à 7 %.
  - Glissement du dinar vers 3,9 TND/USD. La dette publique passe de 84,5 % à 108 % du PIB.
  - L'investissement privé recule de 10,7 à 9,5 % du PIB : la part des profits stagne, et avec une courbe de Phillips plate, le chômage élevé ne fait pas baisser les salaires assez pour relancer l'investissement.
- **Choc climatique et gazier.**
  - La sécheresse de 2026-2027 fait reculer le PIB de 1,9 % et porte le chômage à près de 20 %.
  - La flambée du gaz dégrade les termes de l'échange de 6 % : le revenu réel progresse 5 points de moins que la production.
  - La subvention énergétique bute sur son plafond et l'entreprise publique d'énergie coupe ses investissements. La marge de capacité électrique fond à 6 % en 2036, ce qui annonce des délestages juste après l'horizon.
- **Choc + adaptation.**
  - Coût initial en devises : déficit courant de −7,5 % au pic, à cause des équipements importés.
  - Par rapport au choc seul, en 2036 : marge électrique de 32 %, capacité agricole presque restaurée, 11 points de dette publique et 1,3 point de chômage en moins.
- **Boom du crédit (Minsky).**
  - Avec l'inertie estimée de l'investissement (β_I = 0,22), le boom est plus lent et moins violent qu'avec la version non estimée : croissance de 2,2 % en 2025, chômage ramené à 15 %, déficit courant à 3,7 %.
  - La crise arrive quand même : en 2031, la croissance tombe à 0,1 %, les fonds propres bancaires à 5,7 % des crédits, et l'État recapitalise les banques.
  - En 2036, l'économie n'a pas fini de se désendetter.
- **Termes de l'échange favorables.**
  - Gain de revenu réel de 5,6 % du PIB, chômage ramené à 12,6 %, dette publique à 89 %.
  - C'est le seul scénario où l'investissement privé repart (11,5 % du PIB en 2036), parce que les profits à l'exportation remontent.

### Choc monétaire externe de fin 2026 (`choc_monetaire.png`)

| Écart à la référence | Choc central | Choc sévère | Choc + programme FMI |
|---|---|---|---|
| PIB réel, 2028 | −1,3 % | −1,3 % | −1,4 % |
| PIB réel, 2036 | −2,0 % | −1,1 % | −1,9 % |
| Chômage, pic 2028-2029 (pts) | +1,1 | +1,1 | +1,1 |
| Réserves, creux (mois d'importations) | 4,0 en 2027 (réf. 4,4) | 3,3 en 2028 (réf. 4,6) | 4,3 en 2027 |
| Dinar (TND/USD), 2028 / 2036 | 3,3 / 3,9 (comme la réf.) | 3,5 / 4,3 | 3,3 / 3,9 |
| Inflation, 2028 (pts) | +0,1 | +1,5 | +0,2 |
| Prime du marché parallèle, pic | inchangée | 8,8 % | inchangée |
| Investissement privé, creux (% PIB) | 5,9 (réf. 6,8) | 5,5 | 5,9 |
| Dette publique 2036 (pts de PIB) | +3,3 | +2,9 | +1,0 |

- **Canal principal : l'investissement.** La chute des IDE et le renchérissement du crédit en devises font perdre un point de PIB d'investissement privé. Avec l'inertie estimée, la reprise prend trois ans.
- **L'ajustement extérieur passe par la compression des importations**, pas par le change : le déficit courant se réduit d'un à deux points parce que l'économie importe moins d'équipements. Dans le choc central, les réserves ne baissent pas assez pour que la banque centrale laisse filer le dinar.
- **Le choc sévère franchit le seuil** : réserves sous 3,5 mois, dépréciation de 9 % en deux ans, prime parallèle qui double, inflation +1,5 point. La dépréciation n'est jamais rattrapée (la règle de change ne laisse pas le dinar s'apprécier sous 6 mois de réserves), d'où un dinar à 4,3 en 2036. Elle soutient ensuite les exportations, ce qui explique une perte de PIB plus faible à long terme que dans le choc central.
- **Le programme FMI protège les réserves et limite la hausse de la dette, mais pas la croissance** : les financements officiels remplacent les financements de marché perdus, sans relancer la demande.
- **Pourquoi l'impact reste modéré** : la Tunisie se finance déjà surtout sur le marché intérieur (banques, BCT), donc la fermeture des marchés internationaux touche peu de flux. Le choc passe surtout par les IDE, la diaspora et l'Europe.
- **Non modélisé** : le modèle n'a qu'une devise, donc pas d'effet de la hausse du dollar contre l'euro sur la dette libellée en dollars. La banque centrale suit une règle d'inflation et ne relève pas son taux pour défendre le dinar.

### Double choc monétaire et énergétique (`double_choc.png`)

| Écart à la référence | Choc monétaire seul | Choc énergétique seul | Double choc | Double choc + FMI |
|---|---|---|---|---|
| PIB réel, 2028 / 2036 | −1,3 % / −2,0 % | −1,2 % / −2,2 % | −2,2 % / −3,4 % | −2,3 % / −4,1 % |
| Revenu intérieur réel, 2028 | −1,4 % | −3,3 % | −4,7 % | −4,5 % |
| Croissance 2027 | 0,3 % | 0,3 % | −0,2 % | −0,2 % |
| Chômage, pic | 18,1 % | 18,1 % | 18,8 % | 18,9 % |
| Inflation 2028 (pts) | +0,1 | +1,2 | +2,2 | +1,6 |
| Réserves, creux (mois) | 4,0 | 3,9 | 3,5 | 3,8 |
| Dinar 2030 (écart) | +1 % | +3 % | +7 % | +4 % |
| Prime parallèle, pic | 4 % | 4 % | 7,5 % | 5,8 % |
| Dette publique 2036 (pts de PIB) | +3,3 | +5,8 | +8,2 | +8,8 |

- **Les deux chocs se renforcent.** Pour la production, les pertes s'additionnent à peu près. Mais pour l'inflation, le change et la prime parallèle, l'effet combiné dépasse la somme des effets séparés. Le choc énergétique creuse le déficit courant au moment où le choc monétaire coupe les financements. Les réserves passent alors sous le seuil où la banque centrale laisse filer le dinar, ce qui relance l'inflation.
- **La subvention énergétique est déjà à son plafond (3 % du PIB).** La hausse des prix mondiaux passe donc aux tarifs, et de là à l'inflation, ou bien dans les pertes de la STEG, qui investit moins : marge électrique de 8 % en 2036.
- **Programme FMI** : il limite la crise de change (prime parallèle, dinar, inflation), mais la hausse des tarifs pèse sur la demande. Le PIB est un peu plus bas et la dette publique un peu plus haute en 2036.

---

## 6. Paramètres clés à explorer

| Paramètre | Rôle |
|---|---|
| `phi1`, `gamma`, `theta_a`, `psi_inf` | Pente de la courbe de Phillips, indexation, transmission de la productivité, poids de l'informel dans la pression salariale |
| `k2`, `kslope`, `zeta_u`, `beta_I` | Non-linéarité et sensibilité de la fonction d'investissement de Keen, effet accélérateur, vitesse d'ajustement |
| `theta_pub`, `theta_bank_pub` | Part publique de chaque branche et des banques |
| `risk_add`, `fdi_mult`, `wd_add`, `r_w` (hypothèses exogènes) | Prime de risque, IDE, retraits de la diaspora, taux mondiaux : leviers du choc monétaire externe |
| `psi1`, `eps_land` | Intensité de la spéculation foncière et effet sur les prix |
| `wo0`, `wo1`, `wo2`, `CAR_T`, `eta_c` | Créances douteuses et rationnement du crédit |
| `ke1`, `ke2`, `ke3`, `cov_hi` | Régime de change |
| `rk0`, `rk1`, `rk2`, `av0`, `av1` | Risque pays et fermeture des marchés |
| `s_inf0`, `s_inf1`, `nu_cb`, `pr0`-`pr2` | Canal informel des transferts, contrebande, marché parallèle |
| `sig0`, `sig1`, `rho_inf` | Informalité initiale, élasticité, productivité relative |
| `Wconv0`, `OD_max`, `sal1`, `tau_dam`, `eta_rain` | Eau, nappes, salinisation, barrages |
| `Kg0`, `Kr0`, `lfg`, `lfr`, `rm`, `cap_sub`, `k_tarif` | Parc électrique, marge de réserve, subvention, tarifs |
| `psi_x`, `eps_x`, `eps_s`, `xprem`, `food_prem`, `gas_idx` | Formation des prix à l'exportation, élasticités-prix, chocs de prix mondiaux |

Le scénario peut aussi activer la formalisation (`form` < 1) ou des transferts compensatoires (`sb_extra`).

---

## 7. Calibrage sur les données tunisiennes de 2024

### 7.1 Principe

- **Données.** Toutes les données de départ sont dans `donnees_tunisie.py`, avec pour chacune la source nationale, la valeur publiée par une source internationale et une note.
- **Hypothèses.** Les répartitions qui ne sont publiées nulle part sous cette forme sont isolées dans le dictionnaire `HYPOTHESES` : ventilation de la FBCF par investisseur, des exportations par branche, des détenteurs de la dette intérieure, etc.
- **Unité.** Milliards de dinars courants de 2024. Le taux de change de référence est normalisé à 1 (1 unité de devise = 1 dinar aux prix de 2024) ; les sorties le convertissent en TND/USD (3,107 en 2024).
- **Étalonnage automatique.** La méthode `_etalonner` ajuste trois éléments pour reproduire exactement les comptes de 2024 :
  - l'échelle des propensions à importer, pour retrouver les importations de 56,3 % du PIB ;
  - le coût du gaz de l'énergie, pour retrouver la subvention STEG de 4,0 Md ;
  - les recettes diverses, pour retrouver un déficit de 10,0 Md.
- **Paramètres de comportement.** α₁, κ̄, les dividendes et les coefficients de capital sont calés sur ce point de départ.

### 7.2 Principales données et validation externe

| Donnée (2024) | Valeur retenue | Source nationale | Source internationale | Écart |
|---|---|---|---|---|
| PIB nominal | 159,8 Md TND | INS | Banque mondiale : 159,8 | 0 |
| Croissance réelle | 1,6 % | INS | Banque mondiale 1,6 % ; FMI 1,6 % | 0 |
| Inflation | 7,0 % | INS | Banque mondiale 7,2 % ; FMI 7,1 % | −0,2 pt |
| Exportations / importations | 50,0 / 56,3 % PIB | INS | Banque mondiale (mêmes séries) | 0 |
| FBCF | 15,2 % PIB | INS | Banque mondiale | 0 |
| Population | 11,97 M | INS, recensement 2024 | Banque mondiale (ONU) 12,28 M | −2,5 % |
| Chômage | 16,2 % (T1) | INS | OIT 15,3 % | +0,9 pt |
| Emploi informel | 43,9 % | INS | Banque mondiale 43,9 % | 0 |
| Dette publique | 135,0 Md (84,5 %) | Ministère des Finances | FMI 83,7 % | +0,8 pt |
| Déficit budgétaire | 10,0 Md (6,3 %) | Ministère des Finances | FMI −5,9 % | +0,4 pt |
| Solde courant | −1,5 % | BCT | Banque mondiale −1,6 % | +0,1 pt |
| Réserves | 27,0 Md TND | BCT (avoirs nets) | FMI 9,34 Md USD = 29,0 Md TND (brutes) | −7 % |
| Transferts des émigrés | 8,13 Md (revenus du travail) | BCT | Banque mondiale 6,3 % PIB = 10,1 Md | −20 % (définitions) |
| IDE | 2,35 Md | FIPA : 2,91 Md | Banque mondiale 1,47 % PIB | 0 (BdP) |
| Crédit bancaire | 118,6 Md | BCT | Banque mondiale : secteur privé 60,6 % PIB = 96,8 Md | périmètre |
| Taux directeur | 8 % | BCT | DG Trésor (France) 8 % | 0 |
| Capacité électrique | 5,65 GW gaz + 1,08 GW renouvelable | STEG | BloombergNEF ; IRENA | 0 |
| Eau | 4 800 Mm³ mobilisables ; 77 % agriculture | Ministère de l'Agriculture | FAO : 4 615 Mm³ ; 77,4 % | +4 % |
| Superficie irriguée | 435 000 ha | Ministère de l'Agriculture | FAO | 0 |

**Écarts notables à connaître**
- **PIB.** La série en vigueur de l'INS donne 159,8 Md pour 2024. Le ratio de dette de 81,2 % publié par le ministère des Finances repose sur un PIB prévisionnel de 166 Md ; sur le PIB révisé, la dette représente 84,5 %.
- **Variation de stocks.** Elle est exceptionnellement négative (−7,4 % du PIB) dans les comptes 2023-2024. Elle n'est pas modélisée et a été imputée à la consommation (72,1 % du PIB au lieu de 79,5 %).
- **Transferts.** La BCT publie les « revenus du travail » (8,13 Md). Le modèle utilise la définition plus large de la balance des paiements (10,1 Md), cohérente avec le solde courant.
- **Données non validées de façon indépendante :** ratios bancaires (solvabilité 14,4 %, créances classées 14,5 %), masse salariale publique, subvention énergétique. Pour ces derniers, seules les sources nationales étaient accessibles.
- **Donnée la plus fragile :** la capacité de dessalement (≈110 Mm³/an), estimée à partir des usines annoncées par la SONEDE.

### 7.3 Test hors échantillon : 2025

Le modèle part de 2024. Ses résultats de 2025 (scénario de référence) peuvent être comparés aux données publiées depuis par la Banque mondiale et l'INS :

| 2025 | Modèle | Observé | Commentaire |
|---|---|---|---|
| PIB nominal (Md TND) | 167,8 | 172,3 | −3 % |
| Croissance réelle | 0,55 % (1,1 % sans la réforme du chèque ni les affaires de 2025) | 2,5 % | sous-estimée |
| Inflation | 4,0 % | 5,2 % | désinflation trop rapide |
| Chômage | 17,2 % | 15,2 % (INS, T4) | trop élevé |
| Solde courant | −0,8 % | −2,3 % | trop peu déficitaire |
| Transferts (% PIB) | 6,6 % | 6,7 % | proche |

Le modèle reproduit bien les équilibres extérieurs, mais sous-estime le dynamisme de la demande et des prix en 2025. L'estimation de la courbe de Phillips et de l'investissement (§ 9) ne corrige pas cet écart : il vient surtout de la consommation et de la formation des prix, qui restent à estimer. Depuis l'ajout de la réforme du chèque (§ 12.4), l'écart sur la croissance de 2025 s'est creusé : soit l'effet de la réforme est surestimé, soit d'autres facteurs absents du modèle ont soutenu l'activité en 2025 (récolte d'olives record, consommation financée par le liquide).

### 7.4 Mettre à jour les données

1. Modifier les valeurs dans `donnees_tunisie.py`, qu'il s'agisse de nouvelles publications ou d'une autre année de base.
2. Relancer `python scenarios.py`. L'étalonnage se refait automatiquement et `validation_donnees.csv` est régénéré.

Les répartitions de `HYPOTHESES` sont les premières à remplacer par des données détaillées : TRE de l'INS, crédits par secteur de la BCT, détenteurs de la dette publique publiés par le ministère des Finances.

---

## 8. Limites connues et extensions

- **Estimation partielle** : seules la courbe de Phillips et la fonction d'investissement sont estimées, et sur des séries courtes (§ 9). Consommation, prix, exportations et importations restent à estimer, idéalement de façon jointe sur les séries trimestrielles de l'INS et de la BCT (par exemple par CMA-ES, comme dans GEMMES-Tunisie).
- **Secteur public stylisé** : les parts publiques θ_j sont des ordres de grandeur ; il faudrait les remplacer par les comptes des entreprises publiques (rapport annuel du ministère des Finances).
- **Branches agrégées.** Il faudrait séparer agriculture pluviale et irriguée, industries offshore et onshore, tourisme, ou phosphates.
- **Importations résiduelles.** Toute demande non servie par la production est importée, y compris pour les services. Une version plus fine rationnerait les biens non échangeables.
- **Ménages.** Deux groupes seulement. On pourrait ajouter une distinction rural/urbain, les déciles de revenu, l'émigration par qualification.
- **Absents pour l'instant :** la subvention alimentaire (Caisse générale de compensation), la Bourse et le prix des actions, les retraites par capitalisation.
- **Taux de change parallèle simplifié.** La prime touche le partage des transferts et le prix de la contrebande, mais pas les valorisations de bilan.

---

*Inspirations : Keen (1995, 2013) ; Grasselli et Costa Lima (2012) ; Godley et Lavoie (2007) ; Yilmaz et Godin (2020) ; Yilmaz et al. (2023), GEMMES-Tunisie (AFD/ITCEQ) ; Charpe, Chiarella, Flaschel et Semmler (2011).*

---

## 9. Estimation économétrique (`estimation.py`)

### 9.1 Données et méthode

Séries annuelles 1990-2024 de la Banque mondiale (WDI : FBCF, FBCF privée, PIB, croissance, chômage, inflation, crédit au secteur privé, population active) et part du travail de la Penn World Table 11.0 (via FRED, série LABSHPTNA156NRUG, 1993-2021). Part des profits = 100 − part du travail.

Moindres carrés ordinaires avec écarts-types de Newey-West (robustes à l'autocorrélation et à l'hétéroscédasticité), variables muettes pour 2011 (révolution) et 2020 (Covid). La forme exponentielle de Keen est estimée par moindres carrés non linéaires (profilage sur k₂). `python estimation.py` refait tout et écrit `estimations.json`.

### 9.2 Fonction d'investissement

Variable expliquée : FBCF en % du PIB.

| Équation | Échantillon | Part des profits (t-1) | Croissance (t-1) | Autre | R² |
|---|---|---|---|---|---|
| (a) Linéaire, FBCF totale | 1994-2021 | 0,32 (t = 1,2) | 0,32 (t = 2,1) | | 0,54 |
| (b) Avec crédit privé | 1994-2021 | 0,12 (t = 0,5) | 0,05 (t = 0,3) | crédit −0,25 (t = −4,0) | 0,67 |
| (c) FBCF **privée** | 1994-2007 | **0,98 (t = 2,8)** | **1,02 (t = 2,0)** | | 0,46 |
| (c′) Privée, ajustement partiel | 1994-2007 | 0,20 ; long terme 0,54 | 0,81 (t = 2,0) | I₋₁ : 0,63 (t = 3,7) | 0,79 |
| (c″) Totale, ajustement partiel | 1994-2021 | 0,19 ; long terme 0,95 | 0,05 | I₋₁ : 0,80 (t = 10,2) | 0,90 |
| (d) Exponentielle de Keen | 1994-2021 | k₂ non identifié (borne) | 0,32 (t = 2,2) | | 0,54 |

Lecture :
- **L'investissement privé répond aux profits** : 1 point de part des profits fait gagner environ 1 point de PIB d'investissement à long terme (estimations (c) et (c″)). C'est le cœur du mécanisme de Keen, et il est confirmé.
- **L'investissement total y répond moins** : il contient l'investissement public et celui des entreprises publiques, qui obéissent à d'autres règles. C'est ce qui justifie la séparation public/privé du § 10.
- **Forte inertie** : 63 % à 80 % de l'investissement d'une année se reporte sur la suivante. Le modèle retient une vitesse d'ajustement β_I = 0,22 par an.
- **Le coefficient négatif du crédit** (b) reflète la tendance : le crédit a monté pendant que l'investissement baissait depuis 2011. C'est un symptôme minskyen (dette qui finance de moins en moins d'investissement), pas un effet causal.
- **La non-linéarité de Keen n'est pas identifiée** : la part des profits a trop peu varié. Le modèle garde k₂ = 8 (valeur de la littérature) et calibre la pente sur l'estimation privée (0,97).

### 9.3 Courbe de Phillips

Variable expliquée : croissance du salaire nominal par actif occupé (%), 1995-2021.

| Équation | Chômage | Inflation (t-1) | Productivité | R² |
|---|---|---|---|---|
| (a) Linéaire | +0,33 (t = 0,7) | 0,32 (t = 0,7) | **0,69 (t = 2,2)** | 0,49 |
| (b) Forme de Keen 1/(1−λ)² | −0,05 (t = −0,8), mauvais signe | 0,32 | 0,70 (t = 2,2) | 0,49 |
| (c) Contrôle : Phillips en prix, 1992-2024 | +0,10 (t = 1,1) | **0,71 (t = 5,4)** | | 0,58 |

Lecture :
- **La courbe de Phillips tunisienne est plate** : aucune estimation ne trouve d'effet significatif du chômage sur les salaires. C'est cohérent avec une fixation institutionnelle des salaires (négociations triennales UGTT-UTICA, SMIG administré) et avec un informel qui absorbe le chômage.
- **Les salaires suivent surtout la productivité** (0,69, significatif) et, partiellement, l'inflation passée.
- **Paramètre retenu** : pente β_u = −0,10 point de salaire par point de chômage. C'est dans l'intervalle de confiance [−0,61 ; +1,27] et ça préserve le cycle de Goodwin, mais en très atténué. Converti dans la forme de Keen, cela donne φ₁ = 0,0033.
- **Conséquence pour les simulations** : un chômage élevé ne fait presque pas baisser les salaires. L'ajustement passe par l'informel, l'émigration et le change, pas par le marché du travail formel.

### 9.4 Limites

- Échantillons courts : 28 observations pour la FBCF totale, 14 seulement pour la FBCF privée (la Banque mondiale ne publie plus la série après 2007).
- La part du travail de la PWT est elle-même partiellement imputée pour la Tunisie.
- Ce sont des équations de forme réduite, estimées une par une. Une estimation jointe du système (méthode des moments simulés ou CMA-ES) serait plus rigoureuse.

---

## 10. Secteur public et secteur privé (bloc 15a)

### 10.1 Définition

| | Secteur public | Secteur privé |
|---|---|---|
| **Production** | Administrations (salaires publics) + part θ_j des branches formelles (entreprises publiques : STEG 100 %, 6 % de l'industrie avec CPG, GCT et STIR, 2 % du BTP, 6 % des services avec Tunisair, Tunisie Télécom, SNCFT et Transtu) + 38 % des banques (STB, BNA, BH) | Reste des branches formelles + **tout l'informel** + banques privées |
| **Investissement** | Administrations (y compris dessalement et irrigation) + entreprises publiques (dont STEG) | Entreprises privées (y compris IDE) + logement des ménages |
| **Épargne** | Administrations (recettes − dépenses courantes) + autofinancement des entreprises et banques publiques | Ménages + entreprises privées + banques privées |

Les dividendes des entreprises et des banques publiques sont versés à l'État.

L'identité comptable est vérifiée à chaque pas (écart de l'ordre de 10⁻¹⁰) :

(S_public − I_public) + (S_privé − I_privé) = solde courant

### 10.2 Situation de 2024 et validation

| 2024 (% du PIB) | Modèle | Source externe |
|---|---|---|
| Investissement des administrations | 3,6 | 3,6 (Banque mondiale, automne 2025) |
| Épargne des administrations | −3,4 | −3,3 (recettes 29,0 − dépenses courantes 32,3, Banque mondiale) |
| Part des administrations dans la FBCF | 23 % | 22 % (INS 2025) |
| Investissement des entreprises publiques (dont STEG) | 1,2 | non publié de façon consolidée |
| Valeur ajoutée du secteur public | 22,5 % de la VA | ≈ 1/5 de l'emploi (BERD 2019) |
| Épargne nationale | ≈ 13,8 | 5,5 (Banque mondiale, % du RNB) |

**Pourquoi l'épargne nationale diffère :** le chiffre officiel inclut une variation de stocks négative de −7,4 % du PIB. Le modèle n'a pas de stocks et impute ce montant à la consommation. L'épargne du modèle est donc plus élevée, mais l'écart S − I, qui donne le solde courant, est le même.

**Ménages :** l'INS attribue 33 % de la FBCF aux ménages contre 22 % dans le modèle, car l'INS y range les entrepreneurs individuels, que le modèle classe parmi les entreprises (informelles).

### 10.3 Ce que montrent les simulations (`public_prive.png`)

- **Le secteur public est structurellement emprunteur net, le privé prêteur net.** L'écart épargne − investissement du secteur public est de −7 % du PIB, et celui du secteur privé de +6 %. L'épargne privée finance donc l'État, via les banques. C'est l'effet d'éviction par le bilan bancaire souvent décrit en Tunisie.
- **En référence, l'investissement des entreprises publiques baisse** de 1,2 à 0,7 % du PIB. Deux causes : la dette publique au-dessus de son seuil freine leurs dotations, et les charges d'intérêts de la STEG brident ses investissements.
- **Le choc climatique creuse le déficit public de 2 points**, entre la subvention énergétique et les transferts sociaux. Le secteur privé, qui investit moins, voit son excédent d'épargne monter à 8 %. C'est le schéma de la « stagnation séculaire » à l'échelle d'un pays.
- **L'adaptation porte l'investissement public à 5,4-6,5 % du PIB** sans évincer l'investissement privé davantage que le choc seul, grâce aux prêts concessionnels.
- **Le boom du crédit est un boom privé** : l'investissement des entreprises privées passe de 7 à 8,5 % du PIB, puis s'effondre à 5,7 %.

---

## 11. Restitution détaillée (`restitution.py`)

`python scenarios.py` produit aussi la restitution détaillée. On peut la lancer seule avec `python restitution.py`. Les trois fichiers CSV couvrent tous les scénarios et toutes les années ; les graphiques comparent la référence et le double choc en 2024, 2030 et 2036.

### 11.1 PIB par secteur

Le PIB en optique production se décompose ainsi :

PIB = VA agriculture + VA industrie + VA énergie et mines + VA BTP + VA services marchands (y compris banques et commerce informel) + VA administration (salaires publics) + impôts nets des subventions

L'identité est vérifiée chaque année (écart de l'ordre de 10⁻¹⁰). La part de l'économie informelle est donnée en plus.

| 2024 (% du PIB) | Modèle | INS via Banque mondiale |
|---|---|---|
| Agriculture et pêche | 11,3 | 9,7 |
| Industries manufacturières | 13,5 | 14,8 |
| Énergie, mines et BTP | 7,7 | 7,8 |
| Services (marchands et administration) et impôts nets | 67,5 | 67,7 |

### 11.2 Emploi et chômage par catégorie : module satellite

Le modèle calcule l'emploi par branche, en distinguant l'emploi formel, l'emploi informel et la fonction publique. Le module satellite répartit ces emplois selon des clés fixes. Il ne rétroagit pas sur le modèle.

- **Sexe** : part des femmes dans chaque segment (17 % en agriculture, 49 % dans l'industrie manufacturière, 2 % dans le BTP, 28 % dans les services marchands, 41 % dans la fonction publique). Ces parts sont tirées de l'OIT (2019) et de l'INS (2024), et ajustées pour reproduire le chômage des femmes de 2024 (21,3 %). Les femmes forment 31,1 % de la population active. **Le chômage par sexe évolue donc avec la structure sectorielle de l'emploi** : la croissance des services et de l'administration favorise l'emploi féminin, le déclin de l'agriculture pèse sur l'emploi masculin.
- **Âge** : le chômage des 15-24 ans part de 41 % (INS 2024) et varie deux fois plus que le chômage total. Les jeunes représentent environ 9 % des actifs (estimation).
- **Diplômés du supérieur** : chaque segment emploie une part donnée de diplômés (50 % dans la fonction publique, 35 % dans les services formels, 10 % dans les services informels, etc.). On suppose que la population active diplômée croît de 0,8 point par an plus vite que la population active totale, rythme cohérent avec 2019-2024. **Cette hypothèse pèse beaucoup** : le chômage des diplômés monte à 30 % en 2036 en référence, parce que les emplois qualifiés (fonction publique, services formels) progressent moins vite que l'arrivée de diplômés. Avec une croissance de 0,4 point, il serait de 26 %.
- **Catégories socioprofessionnelles** : fonction publique ; cadres et professions intermédiaires du privé formel (15 % de l'emploi formel industriel, 25 % des services, 35 % de l'énergie, 8 % du BTP) ; employés et ouvriers du privé formel ; agriculteurs et ouvriers agricoles ; indépendants et salariés non déclarés hors agriculture. Un taux de chômage par CSP n'a pas de sens (un chômeur n'exerce pas de profession). Le module donne donc les effectifs de chaque catégorie.
- **Taux d'emploi et d'activité** : ils sont rapportés à la population de 15 ans et plus, avec un taux d'activité constant de 46 % (INS 2024) et 50,7 % de femmes (RGPH 2024).

| 2024 | Modèle | INS |
|---|---|---|
| Chômage des hommes / des femmes | 14,5 % / 21,3 % | 13,6 % / 21,3 % (T2) |
| Chômage des 15-24 ans | 41,2 % | 41,0 % (T2) |
| Chômage des diplômés du supérieur | 23,4 % | 23,0 % (T2) |
| Taux d'emploi des hommes / des femmes | 54,9 % / 22,2 % | 55,1 % / 25,3 % (RGPH 2024) |

Le chômage des hommes est un peu trop élevé, parce que le chômage total du modèle (16,7 %) dépasse celui de l'enquête (16,0 %).

**Travail féminin non déclaré (décembre 2026).** L'enquête emploi ne voit qu'une partie du travail des femmes. Le module ajoute, en plus de l'emploi mesuré et sans toucher au chômage officiel, deux catégories de travailleuses non déclarées. *Agriculture* : la part réelle des femmes dans le travail agricole est fixée à 50 % (« près de la moitié », « plus de la moitié » selon La Presse, 2026 ; aides familiales, saisonnières, femmes se déclarant « au foyer »), contre 17 % dans l'enquête. Cela représente environ 340 000 femmes en 2025, en recul avec l'emploi agricole. *Services* : 45 000 travailleuses domestiques (40 000 à 50 000 selon L'Économiste maghrébin) ; le travail à domicile (couture, coiffure, pâtisserie, vente en ligne) n'est pas compté faute de source. Résultat, scénario de référence 2025 : taux d'emploi des femmes de 30,6 % au lieu de 22,2 %, taux d'activité de 36,6 % au lieu de 28,2 %, chômage des femmes de 16,5 % au lieu de 21,4 % si ces travailleuses sont comptées comme actives occupées. Sensibilité (2024) : avec une part réelle de 40 %, environ 200 000 travailleuses agricoles non déclarées et un taux d'emploi de 27,5 % ; avec 60 %, environ 560 000 et 35,4 %. Ces femmes travaillent pour l'essentiel sans contrat ni protection sociale. Paramètres : `part_femmes_agri_reelle` et `travailleuses_services_non_declarees` dans `restitution.py` ; résultats dans `restitution_emploi.csv`.

**Limites** : les clés sont fixes à l'intérieur de chaque segment. Une politique ciblée (emploi des femmes, des jeunes ou des diplômés) ne peut donc être représentée qu'en modifiant ces clés à la main.

### 11.3 Composition du solde courant

Solde courant = biens (produits agricoles bruts + énergie + produits industriels) + services + revenus primaires (intérêts de la dette extérieure + dividendes des IDE + revenus des réserves) + transferts des Tunisiens à l'étranger

L'identité est exacte par construction.

**Présentation des biens et services.** Le modèle suit la présentation douanière de l'INS. La BCT, qui applique le 6ᵉ manuel de balance des paiements, classe le travail à façon des entreprises exportatrices en services : elle affiche −30,4 Md TND pour les biens et +22,7 Md pour les services en 2024. Le solde biens + services est le même dans les deux cas.

**Calage.** Une partie des intrants importés est reclassée en énergie (4,6 %) et en services (13,6 %) pour reproduire la balance des biens de 2024 (−18,9 Md TND) et le déficit énergétique (−10,8 Md). Ce reclassement ne change pas le total des importations.

| 2024 | Modèle | Source |
|---|---|---|
| Balance des biens | −19,2 Md TND (−11,8 % du PIB) | −18,9 Md (INS) |
| dont énergie | −11,3 Md | −10,8 Md (INS) |
| Services | +9,2 Md | ≈ +8,9 Md (déduit des comptes nationaux) |
| Revenus primaires et transferts | +7,2 Md | +5,1 Md (BCT) |
| Solde courant | −1,7 % du PIB | −1,6 % (BCT) |

**À noter.** Dans tous les scénarios, la balance des produits agricoles bruts se dégrade fortement : −1,1 % du PIB en 2024, −5,3 % en 2036 en référence. La capacité agricole recule sous la contrainte hydrique alors que la demande alimentaire augmente, et l'écart est importé. C'est un résultat de la contrainte physique du modèle. Il est probablement exagéré, car le modèle n'a ni substitution vers des cultures moins gourmandes en eau ni réponse de l'investissement agricole.

---

## 12. Monnaie fiduciaire et loi sur le chèque

### 12.1 Données

| | Billets et pièces en circulation | Source |
|---|---|---|
| Fin 2024 | 22,6 Md TND (14,1 % du PIB) | BCT |
| Fin 2025 | 26,9 Md (+19 %) | BCT |
| 21 août 2026 | 30,0 Md (+16 % sur un an) | BCT |

La nouvelle loi sur le chèque, entrée en vigueur en février 2025, a fait chuter les paiements par chèque : entre le premier semestre 2024 et celui de 2026, −70 % en nombre et −61 % en valeur. Une partie des transactions s'est reportée sur le liquide.

### 12.2 Dans le modèle

- **Bilans** : les billets sont un actif des ménages (60 % pour H1, 40 % pour H2, plus présents dans l'informel) et un passif de la banque centrale. Ils sont comptés dans le patrimoine qui entre dans la fonction de consommation.
- **Demande de billets** : les ménages visent un ratio billets/PIB donné et y convergent en six mois environ (`beta_cash` = 2). Ce ratio est fixé à 14,1 % en 2024, 15,9 % en 2025 et 16,7 % à partir de 2026 (`K_CASH` dans `modele.py`). Le modèle reproduit ainsi 26,8 Md fin 2025 et 28,8 Md en moyenne 2026. On suppose que le ratio reste à ce niveau ensuite ; pour simuler un retour vers les paiements électroniques, il suffit de le baisser.
- **Mécanisme** : un retrait de billets réduit les dépôts. Les banques compensent en empruntant davantage à la banque centrale, au taux directeur. Les ménages perdent les intérêts de ces dépôts. La banque centrale gagne les intérêts du refinancement (seigneuriage) et les reverse à l'État.
- **Effet sur le bilan de la banque centrale** : sans les billets, sa valeur nette ressortait à 47 Md TND, un chiffre irréaliste. Elle tombe à 24 Md, ce qui la rapproche de son bilan réel, où figurent aussi d'autres engagements (compte du Trésor, dépôts en devises).

### 12.3 Effets simulés de la loi sur le chèque

Comparaison avec un scénario où le ratio billets/PIB serait resté à son niveau de 2024 :

| | 2026 | 2030 | 2036 |
|---|---|---|---|
| Billets en circulation (Md TND) | 28,8 au lieu de 24,7 | 35,6 au lieu de 30,2 | 51,7 au lieu de 43,8 |
| Refinancement des banques par la BCT (Md TND) | +4,0 | +5,0 | +7,0 |
| Profits de la BCT reversés à l'État (Md TND) | +0,2 | +0,3 | +0,5 |
| Intérêts perçus par les ménages sur leurs dépôts (Md TND) | −0,2 | −0,3 | −0,5 |
| Consommation | −0,1 % | −0,1 % | −0,1 % |
| PIB réel | −0,04 % | −0,03 % | −0,01 % |

Dans le modèle, l'effet macroéconomique est minime. La hausse du liquide déplace surtout des revenus d'intérêt des ménages vers l'État, et accroît la dépendance des banques au refinancement de la BCT : sans elle, les banques deviendraient prêteuses nettes à la BCT fin 2028 ; avec elle, en 2030.

**Ce que le modèle ne capte pas** (les effets réels de la loi passent probablement par là) :
- **Le crédit commercial** : le chèque post-daté servait de crédit fournisseur et de crédit à la consommation. Sa disparition prive les petites entreprises et les ménages modestes d'une source de financement.
- **L'informalité** : davantage de transactions en liquide facilitent la sous-déclaration (TVA, impôt sur le revenu).
- **La liquidité bancaire** : dans le modèle, les banques obtiennent tout le refinancement dont elles ont besoin au taux directeur, sans plafond. En réalité, une liquidité tendue peut renchérir ou rationner le crédit.

Le premier canal est désormais intégré (§ 12.4).

### 12.4 La fin du chèque post-daté comme instrument de crédit

**Avant la réforme**, le chèque post-daté servait de crédit : crédit à la consommation accordé par les commerçants aux ménages modestes, et crédit fournisseur entre entreprises. Aucune statistique officielle n'en mesure l'encours. Deux indications existent :
- l'association ALERT estime que 70 % des chèques servaient de crédit ;
- Ilboursa (sept. 2026) estime que 18,5 Md TND de flux annuels de chèques ont disparu sans être remplacés par les traites, les virements ou les prélèvements. Avec un délai moyen de deux mois, cela représente environ 3,1 Md d'encours de crédit fournisseur (fourchette de 2,6 à 3,5 Md).

**Dans le modèle (hypothèse centrale)** :
- **Crédit aux ménages modestes (H2)** : encours de 1,5 Md fin 2024. Les dépenses financées par ce crédit s'ajoutent à la consommation de H2 : quand l'encours monte, la consommation est soutenue ; quand il se dénoue, elle baisse. À partir de février 2025, 60 % de l'encours disparaît, dont un quart est remplacé par la microfinance et le crédit bancaire. Le dénouement prend environ un an. Les commerçants, qui portent ce crédit, le financent par emprunt bancaire.
- **Crédit fournisseur** : sur les 3,1 Md détruits, la moitié n'est compensée ni par les paiements en liquide ni par les traites. Les banques en remplacent un quart, au vu de la hausse des découverts (+0,8 Md) et de la microfinance (+0,4 Md) entre 2024 et 2025. Le reste, soit 1,2 Md, est une perte de trésorerie pour les PME. Elles la compensent en réduisant leurs dépenses d'investissement et de stocks en 2025 (60 % dans le commerce et les services, 25 % dans l'industrie, 15 % dans le BTP).

**Effets simulés** (écart à une situation sans réforme) :

| | 2025 | 2026 | 2027 |
|---|---|---|---|
| Croissance du PIB réel | 0,6 % au lieu de 1,1 % | 1,5 % au lieu de 1,1 % | 1,0 % au lieu de 0,9 % |
| Niveau du PIB réel | −0,6 % | −0,2 % | −0,1 % |
| Chômage | +0,6 point | +0,0 | −0,0 |
| Consommation des ménages modestes | −1,5 % | −0,2 % | ≈ 0 |
| Investissement des entreprises privées | −10 % | −0,3 % | ≈ 0 |
| Valeur ajoutée du BTP / des services | −3,5 % / −0,6 % | −0,5 % / −0,3 % | ≈ 0 |

**Hypothèse haute** (crédit aux ménages de 3 Md, crédit fournisseur entièrement perdu) : la croissance de 2025 tombe à 0 % et le PIB recule de 1,1 % par rapport à une situation sans réforme. Comme la croissance observée en 2025 est de 2,5 %, l'hypothèse haute paraît peu compatible avec les données. C'est pourquoi l'hypothèse centrale a été retenue.

**Un choc transitoire** : dans le modèle, la réforme réduit une fois pour toutes l'encours de crédit. Une fois ce dénouement passé, la demande retrouve son niveau. Les pertes durables, comme les faillites de petites entreprises ou la hausse de l'informel, ne sont pas représentées.

**Pour tester d'autres hypothèses** : modifier `credit_cheque_menages` et `credit_cheque_entreprises` dans `donnees_tunisie.py`, ou `tc_cut`, `tc_repl` et `tc_F_net` dans `parametres()`. Pour simuler une situation sans réforme, mettre `reforme_cheque` à 0 dans les hypothèses.

---

## 13. Les affaires de 2025 : groupe oléicole et intermédiaire en Bourse TSI

### 13.1 Ce qui est établi et ce qui est présumé

Personne n'a été jugé dans ces deux affaires ; les dirigeants mis en cause sont à l'étranger et les enquêtes sont en cours. Les qualifications de « chaîne de Ponzi » viennent de la presse et de l'association ALERT. Pour le groupe oléicole, la presse décrit surtout une concentration de crédits et des ventes à prix cassés plutôt qu'un mécanisme de Ponzi au sens strict.

| | Groupe exportateur d'huile d'olive | Intermédiaire en Bourse TSI |
|---|---|---|
| Révélation | Rapport des commissaires aux comptes de BH Bank, avril 2025 | Communiqués du CMF, avril 2025 |
| Montants établis | 450,7 MD d'engagements chez BH Bank (≈ 33 % de ses fonds propres, au-delà de la limite de 25 % par groupe) ; 70 MD chez Banque Zitouna | Agrément du dirigeant retiré ; administrateur judiciaire nommé en mai 2025 |
| Montants estimés | Passif total de plus de 180 M€, y compris des chèques impayés aux fournisseurs (Italia Oggi) | 250 à 400 MD de pertes pour les épargnants (presse) |
| Mécanisme rapporté | Crédits concentrés, ventes à l'export sous les prix de référence, départ du dirigeant | Billets de trésorerie sans garantie, rendements promis de plus de 10 % par mois, fonds détournés vers des sociétés liées |

**Ce qu'on sait des suites** : BH Bank a ramené son bénéfice 2024 de 108 à 70,4 MD. En 2025, elle a passé 326 MD de provisions (huile d'olive et promotion immobilière) pour un bénéfice de 39,8 MD. Son ratio de solvabilité est pourtant passé de 14,4 % à 15,8 %, au-dessus du minimum de 10 %. Son taux de créances classées atteint 20,6 %. Aucune recapitalisation publique n'a été nécessaire.

### 13.2 Dans le modèle

Les deux affaires sont intégrées au scénario de référence (hypothèse centrale), au même titre que la réforme du chèque. Deux variantes permettent la comparaison : `sans_scandales` (contrefactuel) et `scandales_severe`.

| Canal | Hypothèse centrale | Hypothèse sévère |
|---|---|---|
| Pertes bancaires sur l'agro-industrie (2025) | 0,33 Md : 60 % de perte chez BH Bank, 80 % chez Zitouna | 0,72 Md : pertes totales, plus 0,2 Md d'autres engagements cachés |
| Défauts en chaîne des fournisseurs et agriculteurs | 0,1 Md | 0,3 Md |
| Pertes des épargnants TSI (patrimoine des ménages aisés) | 0,3 Md | 0,4 Md |
| Chèques impayés aux agriculteurs (patrimoine des ménages modestes) | 0,16 Md | 0,16 Md |
| Prudence accrue des banques (fonds propres exigés avant de prêter) | +1 point en 2025-2026 | +2,5 points en 2025-2027 |

Les pertes bancaires réduisent les fonds propres des banques et la dette des emprunteurs défaillants. Les pertes des épargnants réduisent durablement le patrimoine qui entre dans la fonction de consommation. La prudence accrue des banques renforce le rationnement du crédit.

### 13.3 Résultats

| Écart au contrefactuel sans affaires | Hypothèse centrale | Hypothèse sévère |
|---|---|---|
| PIB réel 2025 / 2027 | −0,02 % / −0,02 % | −0,03 % / −0,08 % |
| Ratio fonds propres / crédits du système bancaire, fin 2026 | −0,2 point (11,3 % au lieu de 11,5 %) | −0,6 point (10,9 %) |
| Encours de crédit 2027 | −0,4 % | −1,1 % |
| Investissement des entreprises privées 2027 | ≈ 0 | −1,6 % |
| Chômage, écart maximal | +0,02 point | +0,07 point |
| Recapitalisation publique | aucune | aucune |

Même combinée au double choc monétaire et énergétique, l'hypothèse sévère ne fait pas descendre le ratio de fonds propres du système sous 10,5 %. Le seuil de recapitalisation du modèle (6 %) n'est jamais atteint.

### 13.4 Lecture

- **Pas de risque systémique au niveau macroéconomique.** Les pertes bancaires représentent 3 à 8 % des fonds propres du système (13 Md TND) et les pertes des épargnants 0,2 % du PIB. La trajectoire de BH Bank en 2025 le confirme.
- **Le vrai risque est concentré**, sur trois points que le modèle agrégé ne voit pas :
  - la concentration des crédits des banques publiques sur quelques groupes ;
  - la surveillance des intermédiaires de marché ;
  - le financement de la chaîne de collecte de l'huile d'olive, qui reposait sur le chèque et sur quelques grands exportateurs.
- **La production future d'huile d'olive** dépend d'abord de la pluie (le modèle prévoit une récolte record pour 2025/26) et des prix mondiaux. Ceux-ci ont chuté de 46 % entre septembre 2024 et septembre 2025, pour des raisons mondiales indépendantes des affaires. Les affaires pèsent surtout sur la trésorerie des agriculteurs et des collecteurs et sur la commercialisation à l'export. Dans le modèle, la capacité agricole dépend de l'eau et des terres, pas du financement : cet effet n'apparaît donc pas. Pour le représenter, il faudrait isoler une filière oléicole avec ses propres contraintes de financement.

---

## 14. Échéancier de la dette extérieure et simulateur en temps réel

### 14.1 La dette extérieure de l'État ligne par ligne (`dette_exterieure.py`)

La dette extérieure de l'État de fin 2024 (62,4 Md TND) n'est plus remboursée selon une règle lissée, mais selon son échéancier contractuel :

| Ligne | Encours fin 2024 | Taux | Remboursement |
|---|---|---|---|
| Obligations : 1 Md$ (janv. 2025), 700 M€ (juil. 2026), 150 M$ (2027) ; samouraï 30, 15, 20 et 30 Md¥ (2027, 2030, 2031, 2033) | 7,9 Md TND | 1 % à 8,25 % | en une fois à l'échéance |
| FMI | 5,3 Md TND | ≈ 5,5 % | 2025-2029 |
| Afreximbank 2022, 2023, 2024 | 4,8 Md TND | 5,51 % à 10,28 % | 2025-2029 |
| Autres multilatéraux (BM, BAD, BEI, UE…) | 31,9 Md TND | 3,3 %, dont 44 % à taux variable | 15 ans |
| Bilatéraux | 12,4 Md TND | 1,5 % | 20 ans |

La part à taux variable suit les taux mondiaux du scénario. Les nouveaux emprunts sont endogènes. L'État refinance à l'extérieur 55 % des remboursements contractuels, comme en 2024 (6,5 Md de décaissements pour 11,8 Md de principal remboursé), dans la limite de l'accès aux marchés. Leur taux est égal au taux mondial plus la moitié de la prime de risque pays. Le reste est financé sur le marché intérieur et par les réserves.

Les hypothèses et les sources sont détaillées dans le document « Dette extérieure de la Tunisie : maturités, coûts et échéancier 2026-2036 ».

### 14.2 Le simulateur (`app/simulateur.html`)

Le simulateur exécute le modèle dans le navigateur et recalcule tous les résultats à chaque réglage (environ 25 ms par scénario). Il suffit d'ouvrir le fichier, sans installation ni connexion. Il comprend :

- **un panneau d'hypothèses** : un scénario de départ, une année de début et une vingtaine de curseurs (taux mondiaux, prime de risque, prix du gaz et du pétrole, tourisme, IDE, pluie, renouvelable, dessalement, financements concessionnels, tarifs de l'énergie, plafond de subvention, refinancement extérieur, billets en circulation, et quatre paramètres de comportement) ;
- **un tableau croisé à la Ravel** : on fait glisser les dimensions Scénario, Indicateur et Année entre les lignes, les colonnes et le filtre. L'année en filtre peut être réduite (moyenne, cumul, minimum, maximum). Le tableau affiche des niveaux, des écarts ou des écarts en %, colorés selon que l'écart est favorable ou non, et se copie dans Excel. « Ajouter au tableau » fige le scénario en cours pour le comparer aux autres ;
- **des graphiques** pour une cinquantaine d'indicateurs, au choix ;
- **l'échéancier de la dette extérieure** du scénario en cours.
- **les équations et les paramètres** : les 138 équations du modèle en notation mathématique, en 20 blocs (des prix mondiaux à la cohérence stock-flux), avec sous chaque bloc ses paramètres, leur signification et leur valeur. Les paramètres modifiés par les curseurs apparaissent en vert. Un index liste les 237 paramètres, une recherche filtre l'ensemble, et chaque équation se copie en LaTeX.

**Comment il est construit.** Le calage sur 2024 est fait en Python (`exporter_etat.py` écrit `app/etat_initial.json`). La dynamique trimestrielle est traduite en JavaScript (`app/moteur.js`). `node app/verifier_moteur.js` vérifie que les deux versions donnent les mêmes résultats sur les treize scénarios : l'écart relatif maximal est de 10⁻¹². Après toute modification de `modele.py` ou des données, il faut relancer `python exporter_etat.py`, puis `python app/construire.py`, puis la vérification. Toute modification de la dynamique doit être reportée dans `moteur.js`. Les équations affichées sont écrites en LaTeX dans `app/equations.py` et converties en MathML par pandoc au moment de l'assemblage ; une police Latin Modern Math réduite (`app/lmmath.woff`, 48 Ko) est embarquée pour un rendu identique sur tous les postes. Toute modification de la dynamique doit aussi y être reportée.

**Limite.** Les paramètres de comportement modifiés dans le simulateur ne relancent pas le calage. Leur effet commence dès 2024, et l'année de départ peut donc s'écarter légèrement des données.

---

## 15. Variante MOSAIC-K 2031 : la loi sur le chèque appliquée strictement (`modele_2031.py`)

### 15.1 Ce qui change

Dans le modèle principal, la loi de 2024 sur le chèque ne supprime que 60 % du crédit par chèque post-daté aux ménages, et un quart de cette perte est remplacé : l'encours visé reste à 55 % de son niveau d'avant la loi. Le chèque post-daté continue donc, implicitement, de financer la consommation. La loi interdit cet usage. La variante corrige ce point :

- **le crédit par chèque aux ménages s'éteint** en 2025 (`tc_cut = 1`, `tc_repl = 0`) ;
- **le crédit fournisseur par chèque entre entreprises disparaît** sans compensation implicite : les PME réduisent leur investissement en 2025 pour reconstituer leur trésorerie (1,55 Md au lieu de 1,16 Md) ;
- **le besoin de crédit laissé ouvert n'est couvert que par du crédit formel**, inscrit au bilan des banques : microfinance, crédit bancaire à la consommation et paiement fractionné pour les ménages modestes (nouveau stock `CS`, avec un taux égal au taux des crédits + 7 points, des pertes de 3 % par an qui montent avec le chômage, et une consommation de fonds propres bancaires) ; découvert et escompte pour les entreprises (crédit bancaire qui paie les fournisseurs plus tôt). Faute de données, la microfinance est regroupée avec les banques ;
- **l'horizon est ramené à 2024-2031**.

Trois régimes de substitution sont comparés :

| Régime | Ménages : part de l'ancien besoin couverte par du crédit formel | Entreprises | Mesures |
|---|---|---|---|
| Sans substitut (borne basse) | 0 % | 0 % | aucune |
| Substitution observée (référence de la variante) | 25 % | 25 % de la perte de crédit fournisseur refinancée par les banques | hausse observée des découverts (+0,8 Md) et de la microfinance (+0,4 Md) entre 2024 et 2025 |
| Remèdes, dès 2027 | 70 % | 25 %, puis rattrapage en 2027 de la moitié de l'investissement différé | fonds de garantie couvrant 50 % des pertes, marge réduite de 2 points, paiement fractionné bancaire réglementé, affacturage et effets de commerce électroniques pour les PME |

Tous les scénarios du modèle principal sont repris sous la loi stricte (substitution observée), plus `loi_sans_substitut`, `loi_remedes` et `double_remedes` (double choc monétaire et énergétique avec les remèdes). Le modèle principal n'est pas modifié : les nouveaux mécanismes y sont inactifs.

### 15.2 Résultats (`loi_cheque_2031.png`, `resultats_2031.csv`)

| | Modèle principal | Loi stricte, sans substitut | Loi stricte, substitution observée | Loi stricte + remèdes |
|---|---|---|---|---|
| Croissance 2025 | 0,59 % | 0,15 % | 0,38 % | 0,38 % |
| Croissance 2027 | 1,11 % | 1,18 % | 1,14 % | 1,49 % |
| Croissance cumulée 2025-2031 | 7,9 % | 7,8 % | 7,9 % | 7,9 % |
| Chômage 2025 | 17,1 % | 17,5 % | 17,2 % | 17,2 % |
| Consommation des ménages modestes 2025 (écart au modèle principal) | – | −0,9 Md | −0,6 Md | −0,6 Md |
| Besoin de crédit non couvert fin 2031 | 1,0 Md | 2,2 Md | 1,7 Md | 0,8 Md |
| Coût cumulé de la garantie publique 2027-2031 | – | – | – | 0,08 Md |

Ce que montrent les simulations :

1. **Le choc est concentré en 2025.** Appliquée strictement, la loi coûte 0,2 point de croissance en 2025 par rapport au modèle principal, et 0,4 point si aucun crédit formel n'avait pris le relais. Le chômage monte de 0,1 à 0,3 point.
2. **Il ne change pas la tendance.** La disparition d'un encours de crédit est un choc de niveau : la dépense financée à crédit baisse une fois, puis la croissance repart (2026 est même un peu plus forte, par effet de base). La croissance cumulée sur 2025-2031 est la même dans tous les cas.
3. **L'effet durable est social.** Fin 2031, 1,7 Md de besoin de crédit des ménages modestes reste sans réponse dans le régime observé (2,2 Md sans substitut). Le crédit formel qui le remplace coûte environ 15 % l'an.
4. **Les remèdes jouent sur le calendrier et l'accès, pas sur la tendance.** Ils ajoutent 0,4 point de croissance en 2027, puis en retirent 0,2 en 2028, quand les ménages commencent à rembourser. Ils ramènent le besoin non couvert à 0,8 Md pour un coût public faible (0,08 Md de garantie sur cinq ans) et un ratio de solvabilité des banques à peine réduit (−0,1 point). Ils comptent davantage en cas de crise : avec le double choc de fin 2026, ils portent la croissance de 2027 de −0,2 % à 0,2 % et la croissance cumulée de 8,0 % à 8,5 %.

**Limites.** Le besoin d'avant la loi est mesuré par l'encours estimé de 1,5 Md fin 2024, indexé sur le PIB : c'est une hypothèse centrale, l'hypothèse haute est de 3 Md (§ 12). Les entreprises sont traitées par un choc ponctuel sur l'investissement en 2025, pas par un stock permanent de crédit commercial. Les ménages qui perdent l'accès au crédit ne réduisent pas davantage leur consommation par précaution. Ces trois choix tendent à sous-estimer le coût de la loi.

### 15.3 Utilisation

```
py modele_2031.py                       (écrit resultats_2031.csv et loi_cheque_2031.png)
py exporter_etat.py --2031              (puis py app\construire.py pour reconstruire app\simulateur_2031.html)
node app\verifier_moteur.js --2031      (vérifie le moteur JavaScript contre Python)
```

`app/simulateur_2031.html` est le même simulateur, ramené à 2031, avec un thème d'indicateurs « Crédit et chèque post-daté » (consommation des ménages modestes, crédit par chèque, crédit formel, besoin non couvert, taux, garantie, investissement) et trois curseurs « Substituts au chèque » : part du besoin couverte, garantie publique, baisse de la marge.

---

## 16. Les idées de Steve Keen (`keen.py`, novembre 2026)

Sept idées tirées des cours de Steve Keen (Monnaie, Macroéconomie, Finance, erreur de Cobb-Douglas) et de *Money from First Principles* ont été intégrées. Le modèle principal, la variante 2031 et les deux simulateurs les contiennent ; le moteur JavaScript reproduit Python à 1e-12 près et la cohérence comptable reste vérifiée à 1e-9. `python keen.py` écrit `resultats_keen.csv` et `keen.png`.

| # | Idée de Keen | Ce qui change dans MOSAIC-K |
|---|---|---|
| 1 | Le crédit nouveau fait partie de la demande : les banques créent de la monnaie en prêtant (tableaux de Moore, BOMD contre fonds prêtables) | Nouveau stock de **crédit à la consommation des salariés** (15,8 Md fin 2024 ; le crédit à l'habitat passe à 13,6 Md) : il suit le revenu, recule avec le chômage et quand les banques manquent de fonds propres, et sa variation s'ajoute à la dépense. Nouveaux indicateurs : crédit bancaire nouveau (% PIB) et **impulsion du crédit** (sa variation). Le scénario « boom du crédit » assouplit aussi le crédit à la consommation. |
| 2 | Le déficit financé par la banque centrale crée de la monnaie (« fiat ») sans évincer le crédit privé | La règle fixe (10 % de la dette nouvelle achetée par la BCT) est remplacée par les **financements directs votés** : 7 Md en 2024 et 2025, 11 Md en 2026, 9,8 Md en 2027 (projet de loi de finances), puis 9,8 Md par an. Scénario `sans_financement_bct` : le Trésor se finance sur le marché à partir de 2027. |
| 3 | L'énergie n'est pas un facteur parmi d'autres : sans elle, ni le travail ni le capital ne produisent (critique de Cobb-Douglas) | Le gaz et les carburants importés sont payés en devises : quand la couverture des réserves passe sous 2,5 mois, ils sont **rationnés** (jusqu'à 20 % au plancher de 1,5 mois) et la capacité de production qui en dépend baisse d'autant. |
| 4 | Les prix d'actifs suivent l'**accélération** du crédit | Le prix de l'immobilier croît avec l'inflation et l'accélération du crédit immobilier (en points de PIB par an) ; l'investissement logement des salariés suit en retour la hausse réelle des prix. |
| 5 | La courbe de Phillips de Phillips (1958) a trois facteurs : niveau de l'emploi, sa variation, coût de la vie | Terme ajouté : la variation du taux d'emploi accélère les salaires. Sur les données tunisiennes (1995-2021), le coefficient a le mauvais signe et n'est pas significatif (t = 0,58) ; on retient, comme pour le niveau, −0,1 point de salaire par point de hausse annuelle du chômage, dans l'intervalle de confiance à 95 % (`estimation.py`). |
| 6 | L'inflation a trois causes (Kalecki) : marges, salaires nominaux, productivité ; plus l'énergie importée | **Décomposition de l'inflation** : salaires, productivité, marges, prix importés et reste (tarifs administrés, TVA, informel). Dans la référence, les salaires apportent 4 à 5 points, la productivité en retire 0,7 à 0,9, les marges baissent (−0,7 à −1 point), les prix importés ajoutent 0,8 à 1 point. |
| 7 | L'austérité peut déclencher une crise ; un État contracyclique empêche l'économie de rester piégée dans une crise de dette (Keen ; Costa Lima et al. 2014) | Scénarios `austerite` et `contracyclique` (à partir de 2027), seuls ou après le double choc. Austérité : achats publics réels −3 % par an jusqu'à −15 %, investissement public −1 point de PIB, gel des recrutements, consolidation doublée, fin du financement par la BCT. Contracyclique : transferts qui croissent exponentiellement avec le chômage, financés par la BCT. |

**Résultats (2025-2036, après le recalage du crédit et l'ajout des achats de devises des entreprises au marché parallèle, décembre 2026, §§ 18-19)**

| Scénario | Croissance moyenne | Chômage 2031 | Inflation 2036 | Dette publique 2036 | Dinar 2036 (TND/USD) |
|---|---|---|---|---|---|
| Référence | 1,2 % | 17,0 % | 7,1 % | 102 % | 4,0 |
| Sans financement BCT | 1,2 % | 17,0 % | 7,1 % | 103 % | 4,0 |
| Austérité | 1,0 % | 18,2 % | 6,4 % | 94 % | 3,9 |
| État contracyclique | 1,4 % | 15,8 % | 7,3 % | 120 % | 4,1 |
| Double choc | 1,0 % | 17,3 % | 8,0 % | 105 % | 5,1 |
| Double choc + austérité | 0,8 % | 19,0 % | 7,7 % | 95 % | 4,5 |
| Double choc + État contracyclique | 1,4 % | 15,3 % | 10,4 % | 113 % | 7,2 |

Ce que montrent les simulations :

1. **Le mode de financement du déficit change peu de choses.** Sans les facilités de la BCT, le Trésor emprunte aux banques et la croissance est identique ; la dette est un peu plus lourde (103 % contre 102 %) parce que les bons du Trésor portent intérêt. C'est la thèse de Keen : il n'y a pas d'éviction par des « fonds prêtables ».
2. **L'austérité réduit la dette au prix de la croissance.** La dette baisse de 8 points de PIB en 2036, mais la croissance perd 0,2 point par an, et le chômage monte de 1,2 point en 2031. Après le double choc, elle transforme un ralentissement en récession (−2,5 % en 2027).
3. **L'État contracyclique réduit le chômage, mais la Tunisie bute sur la contrainte de devises.** Il fait baisser le chômage d'un à deux points. Dans une économie fermée, Keen montre qu'il évite la crise ; ici, après un double choc, les transferts financés par la BCT font monter les importations, les réserves fondent (1,9 mois d'importations au plus bas), l'énergie importée est rationnée, les entreprises se reportent sur le marché parallèle et le dinar tombe à 7,2 TND/USD en 2036, contre 5,1 sans cette politique (inflation de 10 %). La limite n'est pas le financement, mais les devises.
4. **Le boom du crédit finit en crise.** Dans le scénario Minsky, le crédit nouveau dépasse 8 % du PIB, les prix de l'immobilier sont 20 % plus hauts en 2036, puis le crédit s'effondre en 2031 (−9,9 % du PIB) et la croissance passe à −4 %.
5. **Le rationnement de l'énergie freine la reprise après un choc de change.** Dans le choc monétaire sévère, 13 % de l'énergie importée manque en 2028-2029 et la croissance tombe à 0,4 % deux années de suite. Comme les capacités ne sont alors pas pleinement utilisées, la production ne s'effondre pas ; la contrainte mord davantage quand la demande reste forte, comme avec l'État contracyclique après le double choc.

**Limites.** Les paramètres nouveaux (crédit à la consommation, effet de l'accélération du crédit sur les prix, rationnement de l'énergie, réaction des transferts au chômage) sont calibrés et non estimés, faute de séries tunisiennes adaptées. Le crédit de 2025 reste sous-estimé (voir § 18).

**Non intégré** : la critique du modèle d'évaluation des actifs financiers (le modèle n'a pas de marché d'actions), la critique de la demande agrégée (aucun consommateur maximisateur) et le Bancor de Keynes (réforme du système international, hors des leviers tunisiens).

---

## 17. Le test de Basil Moore : la monnaie est-elle endogène en Tunisie ? (`test_moore.py`)

Basil Moore (*Horizontalists and Verticalists*, 1988) soutient que les crédits font les dépôts, que la banque centrale fixe le taux d'intérêt mais pas la quantité de monnaie, et que la causalité va du crédit et des coûts vers la monnaie, non de la monnaie vers l'inflation. `python test_moore.py` teste ces affirmations par des tests de Granger sur les séries annuelles tunisiennes 1990-2024 (masse monétaire au sens large du FMI, crédit au secteur privé, inflation, salaire nominal par actif occupé), avec 1 et 2 retards et des muettes 2011 et 2020. Il écrit `test_moore.json` et `test_moore.png`.

| Relation testée | Moore prédit | Résultat (p-valeur, 1 / 2 retards) |
|---|---|---|
| Monnaie → inflation | non | **non** (0,80 / 0,80 ; 0,73 / 0,85 en contrôlant le crédit ; idem avec l'inflation en différence) |
| Crédit → monnaie | oui | non détecté (0,26 / 0,62) |
| Monnaie → crédit | non | non à 5 %, limite à 2 retards (0,13 / 0,05) |
| Inflation → crédit | oui, positif | **oui, mais négatif** (0,07 / 0,03) ; non significatif avec l'inflation en différence |
| Salaires → monnaie, crédit, inflation | oui | non (échantillon court, 1995-2022) |

**Lecture.**

1. **La thèse monétariste est rejetée** : la croissance de la monnaie n'aide jamais à prévoir l'inflation. L'inflation tunisienne vient des coûts (salaires, prix importés, tarifs), comme le suppose le modèle (§ 16, décomposition de Kalecki).
2. **Le lien crédit → monnaie n'apparaît pas en données annuelles**, pour deux raisons. Il est simultané (un prêt crée son dépôt le jour même) et les tests de Granger ne voient que les effets décalés. Surtout, la monnaie tunisienne a d'autres sources que le crédit privé : la corrélation entre les deux croissances n'est que de 0,11. Entre 2019 et 2024, le crédit privé n'explique que 47 % de la hausse de la masse monétaire (72 % en 2000-2010, 88 % en 2010-2019) : le reste vient des créances sur l'État et des avoirs extérieurs.
3. **Le crédit ralentit après une poussée d'inflation**, ce que l'horizontalisme pur ne prévoit pas : c'est la réaction de la BCT (hausses de taux de 2018-2023, restrictions du crédit à la consommation) et le rationnement par les banques, ce que les post-keynésiens « structuralistes » ajoutent à Moore. Le résultat n'est pas robuste à la mise en différence de l'inflation.

**Ce qui est intégré au modèle.** Les **contreparties de la masse monétaire**, identité exacte du bilan consolidé des banques et de la BCT : M2 = crédit au secteur privé + créances sur l'État + avoirs extérieurs − fonds propres et autres. Elles sont calculées en Python et dans les deux simulateurs (thème « Crédit, monnaie et budget (Keen) » : M2 en % du PIB, part de chaque contrepartie dans la création monétaire de l'année), et figurent dans l'onglet Équations.

**Impact.** Le test valide les trois choix structurels du modèle : prix fixés par les coûts sans canal monétaire, monnaie endogène, taux directeur exogène. Aucune équation de comportement n'est modifiée. Il révélait en revanche un écart de calibrage : le crédit privé ne fournissait que 8 % de la création monétaire de 2025-2031 dans la référence, et baissait de 73 % à 54 % du PIB d'ici 2031. Le recalage du § 18 corrige ce point.

**Limites.** Une trentaine d'observations annuelles donne peu de puissance aux tests ; l'inflation est à la limite de la non-stationnarité (ADF −2,2). Des séries mensuelles de la BCT (M3, crédits, créances nettes sur l'État, taux du marché monétaire) permettraient de tester la causalité à l'horizon où Moore la situe.

---

## 18. Recalage du crédit privé et rôle du marché parallèle (décembre 2026)

### 18.1 Le recalage

**Le diagnostic.** Dans le modèle, l'encours des crédits aux entreprises stagnait autour de 88-90 Md : l'industrie autofinançait son investissement et remboursait chaque année, et les nouveaux crédits ne compensaient que les pertes sur créances. Le crédit privé ne croissait que de 1 % par an. Les données de la BCT montrent +2,8 % en 2024 et +3,1 % en 2025, portés par le **court terme** : +5,8 % pour les crédits professionnels à court terme en 2025, dont +13,2 % pour l'escompte commercial, contre +0,7 % pour le moyen et long terme.

**Ce qui manquait est le mécanisme de Moore** : les coûts de production entraînent la demande de crédit. Deux changements :

- **Crédit de gestion.** La moitié des crédits aux entreprises (escompte, facilités de caisse, préfinancement) suit le chiffre d'affaires nominal de chaque branche. Le crédit nouveau s'ajoute au besoin de financement et se retrouve en dépôts des fournisseurs et des salariés : les crédits font les dépôts. Son coût réel pour les entreprises est l'écart entre le taux des crédits et celui des dépôts.
- **Crédit à l'habitat.** Son amortissement est calé sur une croissance initiale de 1 % (et non plus sur celle du PIB nominal), puisque les crédits au logement ont reculé en 2025.

| Référence | Avant | Après | Données |
|---|---|---|---|
| Croissance annuelle du crédit privé, 2026-2031 | 1,0 à 1,4 % | 2,5 à 3,4 % | 2,8 % (2024), 3,1 % (2025) |
| Crédit privé / PIB en 2031 | 54 % | 60 % | 73 % en 2024, en baisse |
| Part du crédit privé dans la création monétaire, 2025-2031 | 8 % | 17 % | 19 % (2023), 23 % (2024) ; 47 % en moyenne 2019-2024 |

**Impact sur l'économie réelle : faible.** Le crédit de gestion gonfle les deux côtés des bilans (crédits et dépôts) sans financer de dépense nouvelle. La croissance, le chômage et l'inflation changent d'au plus 0,1 point dans la référence ; seul le coût du crédit pèse un peu sur les profits. Le crédit de 2025 reste sous-estimé (+0,1 % contre +3,1 %) : le modèle passe en pertes dès 2025 les créances des affaires de 2025 et la perte de crédit fournisseur liée à la loi sur le chèque, que les banques gardent en réalité à leur bilan comme créances classées.

### 18.2 Le marché parallèle des devises est-il touché ?

**Peu.** Le crédit de gestion reste en dinars, dans le système bancaire ; il ne crée pas de demande de devises supplémentaire. Dans la référence, la prime, la part des transferts détournés et les devises détenues hors banques sont inchangées à 0,1 point près. Dans les chocs, le recalage améliore un peu le solde courant à partir de 2031, et la prime parallèle de 2036 est plus basse (choc monétaire sévère : 4,5 % au lieu de 6,2 % ; double choc : 6,7 % au lieu de 8,5 %).

### 18.3 Joue-t-il le rôle de variable d'ajustement ?

**Oui, sur le marché des changes.** Le change officiel est géré par la BCT : il ne s'ajuste que lentement aux pertes de réserves. Quand les devises officielles manquent, c'est le marché parallèle qui s'ajuste, par les prix et par les quantités :

1. **la prime monte** avec la baisse de la couverture des réserves et avec la demande parallèle non servie ;
2. **elle détourne les transferts des émigrés** du circuit bancaire (la part détournée suit la prime) ;
3. **ces devises financent le commerce à la valise et la thésaurisation** des ménages informels ; l'excédent est revendu aux banques ;
4. la demande qui ne trouve pas de devises parallèles **se reporte sur les importations formelles**.

| Scénario | Prime maximale | Part des transferts détournée (max.) | Devises captées hors des banques en 2029 (Md TND) |
|---|---|---|---|
| Référence | 8,1 % (2027) | 24 % | 3,1 |
| Double choc | 22,5 % (2028) | 39 % | 5,1 |
| Choc monétaire sévère | 36,0 % (2029) | 52 % | 8,8 |
| Double choc + État contracyclique | 34,8 % (2029) | 51 % | 8,6 |

(Chiffres après l'ajout du canal des entreprises, § 19.)

Ce rôle a un coût : en captant les transferts, le marché parallèle **prive les réserves officielles** des devises dont elles manquent le plus au moment du choc, ce qui aggrave la baisse de la couverture et le rationnement de l'énergie importée (§ 16). Avec l'État contracyclique, qui soutient la demande, la prime reste la plus élevée et la plus durable (encore 11 % en 2036) : les devises hors banques restent les plus abondantes. Les ménages informels accumulent aussi des devises pendant la crise : jusqu'à 16 Md TND en 2036 dans le choc sévère, une thésaurisation qui ne revient que lentement aux banques.

**Il apparaît désormais explicitement** dans `modele.py` (sorties `PAR`), dans les deux simulateurs (thème « Marché parallèle des devises » : prime, part des transferts détournée, transferts détournés, devises captées hors du système bancaire, devises détenues hors banques, commerce à la valise, demande non servie), dans l'onglet Équations (équilibre du marché parallèle) et dans `marche_parallele.png` (`python keen.py`).

L'emploi informel joue un rôle comparable sur le marché du travail : sa part augmente quand l'emploi formel recule (§ 3, bloc emploi).

**Limite levée (§ 19).** Dans la première version, seul le commerce à la valise passait par le marché parallèle. Les entreprises rationnées sur le marché officiel y achètent désormais aussi des devises pour leurs importations.

## 19. Entreprises rationnées, tableau de bord par thème et schéma du paradigme (décembre 2026)

### 19.1 Les entreprises rationnées achètent leurs devises au marché parallèle

Quand la couverture des réserves passe sous 3 mois d'importations (`cov_rat`), la BCT et les banques rationnent l'accès des entreprises aux devises officielles. La part rationnée de leurs intrants importés monte linéairement jusqu'à 30 % (`k_rat`) au plancher de couverture. Ces entreprises achètent les devises manquantes au marché parallèle, dans la limite des devises qui y sont disponibles (transferts détournés moins commerce à la valise) ; le reste n'est pas servi.

- **Coût** : la prime payée s'ajoute au coût unitaire des branches au prorata de leurs intrants importés, et remonte dans les prix par la marge de Kalecki.
- **Revenu** : cette prime est un revenu des cambistes informels (ménages informels), ce qui garde les comptes cohérents.
- **Réserves** : les devises achetées par les entreprises ne sont plus revendues aux banques ; en contrepartie, la demande de devises officielles baisse d'autant.

| Scénario | Prime maximale | Devises achetées par les entreprises (max., Md TND/an) | Surcoût (max., Md TND/an) | Part des intrants importés rationnée (max.) |
|---|---|---|---|---|
| Référence | 8,1 % | 0 | 0 | 0 % |
| Double choc | 22,5 % | 3,4 | 0,8 | 10 % |
| Choc monétaire sévère | 36,0 % | 6,5 | 2,3 | 23 % |
| Double choc + État contracyclique | 34,8 % | 6,1 | 2,1 | 21 % |

**Le marché parallèle sert de soupape aux réserves officielles.** Dans le choc monétaire sévère, les réserves ne descendent plus au plancher (1,8 mois au plus bas au lieu de 1,5) et le financement d'urgence disparaît. Le dinar officiel se déprécie moins (6,6 TND/USD en 2036 au lieu de 7,7), l'inflation aussi (8,9 % en 2036 au lieu de 10,2 %). En revanche, le surcoût pèse sur les marges et l'emploi : le chômage de 2031 est plus élevé de 0,6 point et la croissance moyenne perd 0,2 point. La référence n'est pas touchée, car la couverture y reste au-dessus de 3 mois.

Le canal est reproduit dans le simulateur (indicateurs « Devises achetées au parallèle par les entreprises », « Surcoût », « Part rationnée ») et décrit dans l'onglet Équations.

### 19.2 Tableau de bord par thème

L'onglet « Tableau de bord » des deux simulateurs regroupe désormais les graphiques par mécanisme, chacun sous un chapeau qui en résume la logique : activité et emploi, prix et inflation (Kalecki), monnaie et crédit (Moore), contrainte extérieure, marché parallèle des devises, finances publiques, contraintes physiques (énergie, eau), et loi sur le chèque dans la variante 2031. Les thèmes se replient ; une section « Votre sélection » permet toujours de choisir librement les indicateurs.

### 19.3 Le paradigme du modèle (`paradigme.png`, onglet « Paradigme »)

Le schéma ramène les 124 équations à leurs boucles de rétroaction, en neuf blocs :

- **Cycle réel de Goodwin-Keen (vert)** : demande → production → emploi → salaires (Phillips) → part des profits → investissement (κ(π)) → demande. La hausse de l'emploi rogne les profits, ce qui freine l'investissement : le cycle est endogène.
- **Dette de Minsky (bleu)** : l'investissement non couvert par les profits est financé à crédit ; la dette alourdit sa charge, qui ronge les profits. La boucle amplifie le cycle réel.
- **Monnaie endogène de Moore** : le crédit crée les dépôts, au taux directeur fixé par la BCT majoré d'une marge ; la monnaie n'a pas d'effet causal sur l'inflation (§ 17).
- **Prix de Kalecki** : marge sur les coûts salariaux et importés ; l'inflation revient sur les salaires par l'indexation.
- **Contrainte extérieure et marché parallèle (rouge)** : la demande fait monter les importations et baisser les réserves ; le rationnement fait monter la prime, qui détourne les transferts des émigrés et réduit encore les réserves. Les entreprises rationnées paient le surcoût, qui remonte dans les prix.
- **État et BCT** (stabilisateurs, financement direct), **ressources physiques** (eau, énergie, capacités) et **économie informelle** complètent le schéma.

Le schéma est décrit dans `app/paradigme.py` (nœuds, liens signés, positions) et dessiné par Graphviz : `python app/paradigme.py` écrit `paradigme.png` et `app/paradigme.svg`, que `app/construire.py` insère dans l'onglet « Paradigme » (couleurs du thème clair ou sombre, bouton « Agrandir »).

## 20. La Bourse de Tunis (BVMT) et le TUNINDEX (`bourse.py`, décembre 2026)

### 20.1 Données

| | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| TUNINDEX en fin d'année | 8 751 | 9 954 (+13,75 %) | 13 450 (+35,1 %) | 19 751 le 2 décembre (+46,8 %) |
| Capitalisation (Md TND) | 24,5 | 26,5 | 34,7 | 39,5 fin février |
| Bénéfices des sociétés cotées (Md TND) | 2,7 | 3,1 | 3,3 (+7,2 %) | 3,6 estimé (S1 : +7,7 %) |
| Dividendes versés l'année suivante (Md TND) | 1,38 | 1,57 | 1,73 | |
| PER (cours / bénéfices) | 8,9 | 8,5 | 10,5 | 12,7 fin février ; 13,4 estimé fin 2026 |

Le TUNINDEX a atteint son record (21 691 points) en juillet 2026. Les étrangers détiennent environ 19 % de la capitalisation, et le secteur financier en représente plus de la moitié. La Bourse finance peu les entreprises : 1,45 Md TND levés par 41 introductions de 2008 à 2025, soit 80 millions par an, et aucune introduction en 2023 et en 2024. Les emprunts obligataires des sociétés (1,25 Md TND environ en 2025) sont surtout émis par les banques et les sociétés de leasing.

### 20.2 Le bloc boursier

- **Valeur fondamentale.** Les bénéfices des sociétés cotées sont une part fixe des bénéfices nets des entreprises privées et des banques du modèle, calée sur 2024. Ils sont observés jusqu'en 2026, puis évoluent comme ceux du modèle.
- **PER fondamental.** Le PER d'équilibre (12 aux taux et aux risques de 2024, hypothèse réglable) baisse quand le rendement exigé monte, avec une semi-élasticité de 20 (formule de Gordon). Le rendement exigé suit :
  - le taux des bons du Trésor, qui monte avec la dette publique ;
  - le chômage ;
  - la prime du marché parallèle (risque de change) ;
  - en sens inverse, l'excès de liquidité, c'est-à-dire la croissance de M2 au-delà du PIB nominal. C'est l'idée de Keen : la monnaie créée gonfle les prix des actifs. Elle est cohérente avec le test de Moore (§ 17), qui montre que la monnaie ne cause pas l'inflation des biens.
- **Cours.** Le TUNINDEX observé est imposé jusqu'à fin 2026. L'écart à la valeur fondamentale qu'il révèle (une décote de 26 % fin 2023 et de 35 % fin 2024, une surcote de 17 % fin 2026) se résorbe ensuite avec une demi-vie de 3 ans. Les cours rejoignent leur cible en six mois environ.
- **TUNINDEX.** C'est un indice de rentabilité : il croît comme les cours plus le rendement en dividendes, ce qui explique qu'il monte plus vite que la capitalisation (+13,75 % contre +8,2 % en 2024).
- **Contribution à l'économie**, en restant cohérent stock-flux :
  - les levées de capitaux, souscrites par les ménages sur leurs dépôts, remplacent du crédit bancaire et suivent la valorisation (fenêtre d'introduction en Bourse) ;
  - le portefeuille des épargnants tunisiens soutient leur consommation (2 millimes par dinar et par an) ;
  - les dividendes, déjà comptés dans les revenus des ménages, de l'État et du reste du monde, sont isolés pour les sociétés cotées.

### 20.3 Prévisions du TUNINDEX

| Scénario | Fin 2027 | Fin 2028 | Fin 2030 | Fin 2036 | Fin 2036, aux prix de 2024 | PER fin 2036 |
|---|---|---|---|---|---|---|
| Référence | 20 100 | 20 500 | 22 400 | 39 700 | 19 200 | 8,0 |
| Double choc | 15 000 | 13 600 | 19 400 | 44 600 | 17 800 | 7,7 |
| Choc monétaire sévère | 17 700 | 15 000 | 23 000 | 72 000 | 24 300 | 8,9 |
| Austérité | 18 100 | 17 700 | 20 600 | 44 200 | 21 900 | 8,1 |
| Double choc + État contracyclique | 16 400 | 14 200 | 20 100 | 68 500 | 21 300 | 7,3 |
| Boom du crédit (Minsky) | 19 800 | 20 200 | 22 200 | 37 200 | 16 900 | 7,7 |

**Sensibilité de la référence** (fin 2028 / fin 2036) :
- PER d'équilibre de 10 : 19 400 / 35 900 ;
- PER d'équilibre de 14 : 21 500 / 43 400 ;
- résorption de l'écart en 1 an : 19 400 / 39 800 ; en 6 ans : 21 000 / 40 300 ;
- prime de risque actions plus élevée d'un point : 19 200 / 35 600.

Ce que montrent les simulations :

1. **La hausse de 2025-2026 est en grande partie expliquée.** Elle combine trois éléments : un rattrapage de la décote de 2023, la baisse du taux directeur (8 % à 7 %) et l'excès de liquidité, avec le financement de l'État par la BCT et une monnaie qui croît plus vite que le PIB. Il reste une surcote de 17 % fin 2026.
2. **Dans la référence, l'indice marque le pas en 2027-2028 (20 000 à 20 500 points), puis progresse d'environ 10 % par an** : les bénéfices croissent de 6 à 7 % par an en valeur nominale, et les dividendes réinvestis s'y ajoutent. En termes réels, l'indice stagne jusqu'en 2030.
3. **Le PER baisse de 13,4 à 8 en 2036.** Le taux des bons du Trésor monte avec la dette publique (102 % du PIB en 2036), l'excès de liquidité se tarit et la surcote disparaît. La dette publique pèse ainsi sur la valorisation de la Bourse.
4. **Les chocs extérieurs font chuter l'indice de 25 à 30 % en 2027-2028.** Le chômage et la prime du marché parallèle relèvent la prime de risque. Après un choc de change, l'indice nominal rebondit fortement : les actions protègent de l'inflation et de la dépréciation, et la dépréciation relève les bénéfices des exportateurs. En termes réels, le rebond est plus modeste.
5. **La contribution de la Bourse à l'économie reste faible**, comparée à un modèle sans effet richesse ni levées de capitaux :
   - les levées de capitaux couvrent 0,6 à 1,4 % de l'investissement privé ;
   - le crédit bancaire aux entreprises est plus faible de 0,35 Md en 2027 et de 1,1 Md en 2036 ;
   - l'effet richesse ajoute au plus 0,5 Md de consommation par an et 0,13 point au PIB réel (2027) ;
   - les dividendes versés par les sociétés cotées passent de 1,5 Md en 2024 à 3,6 Md en 2036, et les plus-values des épargnants tunisiens ont atteint environ 10 Md TND en 2026.

La Bourse figure dans les deux simulateurs :
- thème « Bourse de Tunis (BVMT) » du tableau de bord ;
- TUNINDEX de 2036 parmi les indicateurs clés ;
- trois curseurs : PER d'équilibre, demi-vie de l'écart, prime de risque actions ;
- onglet Équations (bloc « Bourse de Tunis ») ;
- schéma du paradigme (prix des actifs alimentés par la liquidité) ;
- `bourse.png` et `resultats_bourse.csv` (`python bourse.py`).

L'effet richesse modifie à peine les autres résultats : au plus 0,2 point sur l'inflation ou le taux de change de 2036. Les tableaux des §§ 16 à 19 en tiennent compte.

**Limites.**
- **Hypothèses non estimées.** Le PER d'équilibre et la vitesse de résorption de l'écart sont des hypothèses, et la sensibilité ci-dessus en donne la portée. La sensibilité à la liquidité est calibrée, faute d'une série assez longue pour l'estimer.
- **Bénéfices.** Les bénéfices des sociétés cotées suivent ceux du modèle, qui ne distingue pas les entreprises cotées des autres.
- **Ce qui n'est pas modélisé.** Les étrangers ne font pas de flux de portefeuille ; ils ne bénéficient que de la revalorisation de leurs titres. Les obligations cotées, de l'État et des sociétés, ne sont pas isolées. L'investissement ne réagit pas au cours de Bourse (pas de q de Tobin), conformément à Keen et parce que la Bourse finance peu les entreprises tunisiennes.

## 21. Visualiser, caractériser et prévenir les crises (MOSAIC-K 2031, décembre 2026)

Le simulateur de la variante 2031 a un onglet « Crises ». Les indicateurs, les règles et les chocs aléatoires sont dans le moteur commun (`modele.py`, `app/moteur.js`, vérifiés l'un contre l'autre, chocs et règles compris) ; `crises.py` et `app/crises_mc.js` produisent les figures et les simulations du README.

### 21.1 Visualiser : diagrammes de phase

Quatre diagrammes tracent une variable contre une autre, trimestre par trimestre (`crises_diagnostic.png` et onglet « Crises ») :
- **cycle de Goodwin** : taux d'emploi et part des salaires dans la valeur ajoutée formelle ;
- **diagramme de Keen** : crédit au secteur privé (% du PIB) et part des profits ;
- **contrainte extérieure** : mois de réserves et prime du marché parallèle, avec la zone de danger (moins de 3 mois, prime au-delà de 25 %) ;
- **dette publique** et taux des bons du Trésor.

### 21.2 Caractériser : indicateurs, seuils et profils de Minsky

- **Profils de Minsky.** Dans chaque branche privée, le rapport trésorerie / dette des entreprises suit une loi log-normale autour de la moyenne de la branche. Une entreprise est Ponzi si sa trésorerie ne couvre pas ses intérêts, spéculative si elle couvre les intérêts mais pas le capital (remboursé sur 5 ans), couverte sinon. La dispersion est calée pour que la dette Ponzi égale le taux de créances classées des entreprises privées fin 2024 : 19,9 % (BCT, rapport sur la supervision bancaire 2024). Dans la référence, cette part baisse à 10 % en 2032, avec le désendettement des entreprises.
- **Carte des vulnérabilités.** Six familles, chacune avec ses seuils d'alerte et critiques :

| Famille | Indicateurs | Seuils (alerte / critique) |
|---|---|---|
| Dette privée (Minsky) | Écart du crédit à sa tendance ; dette Ponzi ; fonds propres des banques | 2 / 10 points de PIB ; 20 / 30 % ; 10 / 8 % des crédits |
| Change et réserves | Réserves ; prime parallèle | 4 / 3 mois ; 15 / 25 % |
| Dette souveraine | Dette publique | 90 / 100 % du PIB |
| Bulles d'actifs | Surcote boursière ; hausse réelle de l'immobilier | 15 / 30 % ; 3 / 6 % par an |
| Prix et salaires | Inflation | 8 / 12 % |
| Ressources physiques | Énergie servie ; déficit en eau | 99 / 95 % ; 10 / 20 % |

Un indice de vulnérabilité (0 à 100) moyenne les six familles. Dans la référence, il culmine à 45 en 2026 (réserves, dette publique, surcote boursière), puis la dette publique devient critique à partir de 2028.

- **Crises.** Une simulation compte une crise dès qu'un trimestre de la période remplit l'une de ces conditions :
  - crise de change : moins de 2 mois de réserves, prime parallèle au-delà de 30 %, énergie rationnée de plus de 5 % ou financement d'urgence ;
  - crise bancaire : recapitalisation publique des banques, ou plus de 30 % de la dette des entreprises en profil Ponzi ;
  - récession : PIB réel des quatre derniers trimestres en baisse de plus de 1 % sur un an ;
  - flambée des prix : inflation au-delà de 15 % ;
  - tension souveraine : dette publique au-delà de 110 % du PIB.

### 21.3 Intégrer : chocs aléatoires et règles de prévention

**Chocs aléatoires (à partir de 2027).** Chaque trimestre, le modèle tire au hasard :
- la récolte (facteur annuel, écart type de 8 %) ;
- le tourisme (écart persistant, et 4 % de risque par an d'un effondrement de 35 %, comme en 2015 ou en 2020) ;
- les prix de l'énergie (environ 30 % par an) ;
- les taux et la croissance mondiaux ;
- les arrêts brutaux des capitaux (3 % de risque par an, +6 points de prime pays).

La croissance annuelle simulée varie alors d'environ 1,5 point d'écart type et recule de plus de 1 % une année sur douze, l'ordre de grandeur observé hors 2011 et 2020. Le même générateur pseudo-aléatoire est programmé en Python et en JavaScript : une graine donne la même trajectoire dans les deux.

**Règles de prévention.** Désactivées par défaut, elles s'appliquent à partir de 2027 et lisent les indicateurs du trimestre précédent :
- **coussin contracyclique** : jusqu'à 2,5 points de fonds propres en plus quand le crédit dépasse sa tendance de 2 à 10 points de PIB, libéré dès les premiers signes de crise ; les règles prudentielles sont appliquées ;
- **crédit immobilier encadré** : crédit immobilier (jusqu'à −50 %) et à la consommation freinés quand les prix réels de l'immobilier montent de plus de 3 % par an ;
- **réserves renforcées** : 5 mois d'importations visés au lieu de 4, financés par des emprunts extérieurs dans les bonnes années ;
- **règle budgétaire contracyclique** : transferts qui augmentent avec le chômage, financés par emprunt et non par la BCT ; consolidation quand la dette dépasse 90 % du PIB, suspendue quand le chômage monte ;
- **allègement de dette** (Keen) : en cas de crise bancaire, 10 % des crédits aux entreprises privées annulés pendant un an, les banques étant compensées par l'État et la BCT finançant.

### 21.4 Résultats (500 tirages par configuration, mêmes chocs pour toutes les règles)

| Scénario et règle | Crise 2027-2029 | Crise 2027-2031 | Change | Récession | Souveraine | Croissance 2027-2031 | Chômage 2031 | Dette 2031 |
|---|---|---|---|---|---|---|---|---|
| Référence, aucune règle | 25 % | 39 % | 0 % | 39 % | 5 % | 1,10 % | 17,1 % | 103 % |
| Référence, règle budgétaire | 15 % | 34 % | 0 % | 24 % | 18 % | 1,26 % | 16,7 % | 105 % |
| Double choc, aucune règle | 53 % | 63 % | 11 % | 59 % | 9 % | 0,93 % | 17,4 % | 103 % |
| Double choc, réserves renforcées | 55 % | 66 % | 2 % | 65 % | 19 % | 0,69 % | 18,0 % | 106 % |
| Double choc, règle budgétaire | 74 % | 79 % | 68 % | 31 % | 37 % | 1,22 % | 16,8 % | 105 % |
| Double choc, réserves + budget | 45 % | 72 % | 18 % | 31 % | 58 % | 0,98 % | 17,4 % | 109 % |
| Boom du crédit, aucune règle | 100 % | 100 % | 0 % | 99 % | 22 % | 0,17 % | 19,3 % | 107 % |
| Boom du crédit, coussin contracyclique | 100 % | 100 % | 0 % | 69 % | 7 % | 0,56 % | 17,5 % | 105 % |
| Boom du crédit, toutes les règles | 100 % | 100 % | 0 % | 52 % | 74 % | 0,75 % | 17,1 % | 112 % |
| Boom du crédit, coussin dès 2025 | 83 % | 100 % | 0 % | 57 % | 8 % | 0,77 % | 17,7 % | 105 % |

Dans le boom du crédit, la crise bancaire survient dans tous les tirages, avec ou sans règle.

Ce que montrent les simulations :

1. **Les risques de la Tunisie sont d'abord extérieurs.** Dans la référence, il y a une crise dans 39 % des tirages d'ici 2031, presque toujours une récession causée par un choc (récolte, tourisme). Les crises bancaires et de change n'y apparaissent pas.
2. **Chaque règle déplace le risque plus qu'elle ne le supprime.** Après un double choc :
   - les réserves renforcées réduisent la probabilité d'une crise de change de 11 % à 2 %, mais les emprunts extérieurs supplémentaires pèsent sur la croissance (0,69 % au lieu de 0,93 %) ;
   - la règle budgétaire réduit celle d'une récession de 59 % à 31 %, mais ses transferts augmentent les importations, et la crise de change devient probable (68 %) ;
   - combinées, les deux règles se compensent : récession à 31 %, crise de change à 18 %, au prix d'une dette publique plus lourde (109 % du PIB en 2031).
   
   C'est la contrainte de devises du § 16 : en Tunisie, la politique contracyclique doit s'accompagner de réserves.
3. **Contre un boom du crédit, le levier décisif est prudentiel, et il doit agir tôt.** Faire respecter les règles prudentielles avec un coussin contracyclique ramène la probabilité de récession de 99 % à 69 % et le chômage de 2031 de 19,3 % à 17,5 %. Mais le boom ayant commencé en 2025, la crise bancaire survient quand même. Avec le coussin en place dès 2025, la probabilité d'une crise en 2027-2029 tombe à 83 %, et à 68 % avec toutes les règles. C'est l'enseignement de Minsky : la stabilité se prépare pendant l'euphorie, pas pendant la crise.
4. **L'allègement de dette de Keen est coûteux pour l'État dans ce modèle.** Il annule environ 12 Md TND de crédits sur un an, compensés par la BCT. Il réduit les pertes des banques, mais il pousse la dette publique au-delà de 110 % du PIB dans 70 % des tirages, sans relancer la croissance (0,05 % par an en 2027-2031 au lieu de 0,17 %).

**Limites.**
- **Chocs calibrés à la main.** Les chocs sont des ordres de grandeur, et leurs corrélations ne sont pas estimées (une sécheresse et une flambée de l'énergie peuvent coïncider).
- **Seuils conventionnels.** Les seuils d'alerte reprennent des conventions (Bâle III pour l'écart du crédit) ou des choix raisonnés pour la Tunisie.
- **Dispersion des entreprises.** La loi log-normale représente la diversité des entreprises au sein d'une branche ; elle n'est calée que sur un point, 2024.
- **Règles à paramètres fixes.** Leurs paramètres pourraient être optimisés, par exemple en cherchant la règle qui minimise une perte combinant crises, chômage et dette.

Le simulateur permet de cocher les règles (elles s'appliquent à votre scénario dans tout le simulateur), de lancer 100 à 500 tirages sur votre scénario et de comparer les règles.

---

## 22. Inflation par catégorie de ménages, inégalités et pauvreté par région (`distribution.py`, décembre 2026)

L'IPC de l'INS est un indice de Laspeyres dont les pondérations sont celles de la dépense totale : il est « ploutocratique », les ménages aisés y pèsent davantage. Chaque catégorie de ménages a pourtant son panier. Le bloc `distribution.py`, intégré au modèle (section 20 de `modele.py`, reproduite à l'identique dans `app/moteur.js`), mesure l'inflation propre à 15 catégories (5 quintiles de dépense, urbain et rural, 7 régions, ensemble), en déduit le pouvoir d'achat, l'indice de Gini et la pauvreté par région. C'est un **satellite** : il lit les prix et la consommation du modèle sans rétroagir sur eux.

**Paniers.** La part de l'alimentation de chaque catégorie vient de l'EBCNV 2021 (INS ; UNICEF sur les microdonnées : 35,0 % pour le premier quintile, 26,0 % pour le dernier), ramenée à la pondération de l'IPC (26,2 %). L'alimentation est scindée en produits à **prix encadrés** (pain, semoule, pâtes, huile, sucre, lait : 4,4 % de la consommation en moyenne, 8,3 % pour le premier quintile selon la Banque mondiale) et à prix libres. Les autres groupes suivent des courbes d'Engel (élasticités-dépense de 0,85 pour le logement à 1,4 pour les loisirs et la restauration), recalées pour que la moyenne des quintiles redonne les pondérations de l'IPC.

**Passé.** Les paniers sont appliqués aux indices des 12 groupes publiés par l'INS (décembre 2021 à août 2026 ; ils redonnent l'indice d'ensemble à 0,2 point près). Entre décembre 2021 et décembre 2023, les prix ont monté de **18,6 % pour le premier quintile et 19,1 % pour le dernier** (IPC : 19,0 %) ; le Nord-Ouest, plus alimentaire, a subi 19,6 %. Le gel des prix encadrés a protégé le bas de l'échelle alors que les prix alimentaires libres flambaient. L'UNICEF (2024) trouve la même fourchette entre déciles (18,6 % à 19,5 %), mais 2,3 points de plus pour les ménages dont l'alimentation dépasse 40 % du budget : la moyenne d'un quintile cache ces ménages.

**Avenir.** Les prix des groupes suivent une combinaison fixe des prix à la consommation des 5 branches ; la catégorie « ensemble » est recalée sur l'IPC du modèle, les autres gardent leur écart. Les prix encadrés montent de 2 % par an ; le curseur « Hausse annuelle des prix alimentaires encadrés » simule une levée des subventions. Avec +15 % par an en 2027-2029, l'inflation du premier quintile dépasse celle du dernier de 0,3 à 0,5 point en 2028-2030, et la pauvreté mesurée au panier des plus modestes gagne environ 0,5 point en 2030 (18,7 % contre 17,9 %) ; le gain budgétaire de la réforme n'est pas représenté.

**Pénuries et marché parallèle : inflation officielle et inflation vécue.** Depuis mi-2022, les produits subventionnés (sucre, farine, semoule, riz, huile végétale, lait, café) manquent souvent dans les circuits officiels ; les ménages achètent alors des substituts non subventionnés, importés ou revendus hors circuit, bien plus chers. L'IPC relève le prix officiel et ne voit pas ce surcoût. Le bloc calcule donc aussi une inflation **vécue**, où le prix effectif des produits encadrés vaut p_adm × [(1 − s) + s × m] :

- *s*, part des achats de produits subventionnés faite hors circuit officiel. Aucune statistique ne la mesure ; on retient 5 % fin 2021, 30 % fin 2022, 40 % fin 2023 (pic des pénuries et du rationnement des subventions), 30 % fin 2024, 25 % fin 2025 (hypothèses, cf. `PENURIE_HIST`). Après 2026, *s* monte d'un point par point de prime du marché parallèle et quand les réserves passent sous 4 mois d'importations (manque de devises pour importer) ; curseur « Pénuries » ;
- *m*, prix du substitut rapporté au prix officiel : 2,0 fin 2023 (sucre : 1,4 DT pour les ménages, 2,9 DT pour les professionnels). Dans le passé il suit les prix alimentaires libres ; en projection, le prix mondial des aliments converti au **taux de change parallèle** e × (1 + prime), ce qui relie directement les pénuries à la contrainte extérieure du modèle.

Résultat sur décembre 2021 – décembre 2023 : l'inflation vécue atteint **20,9 % pour les 20 % les plus modestes contre 19,8 % pour les plus aisés** (officielle : 18,6 % contre 19,1 %), et **22,4 %** pour un ménage qui consacre 45 % de son budget à l'alimentation, contre 19,0 % pour l'IPC. L'écart s'inverse : le gel des prix officiels ne protège plus quand les produits manquent. En projection, l'écart reste faible tant que la prime parallèle baisse (référence : les pénuries reculent de 27 % à 18 % en 2031). Avec le double choc, la prime monte à 20-22 %, les pénuries à 45 %, et l'inflation vécue des plus modestes dépasse l'IPC de 1,4 point en 2028 (9,5 % contre 8,1 %) ; la pauvreté vécue atteint 21,6 % en 2029 contre 20,5 % au seuil officiel. Un nouveau curseur fait aussi monter les prix alimentaires mondiaux.

**Gini.** La dépense des quintiles est une combinaison fixe de la consommation par tête des ménages formels (H1) et modestes (H2) du modèle, calée sur les parts de 2021 ; le Gini entre quintiles (32,4) est multiplié par 1,088 pour retrouver le Gini de l'INS (35,3). Dans tous les scénarios, il baisse vers 32-33 en 2031, parce que les revenus des ménages modestes (transferts des émigrés, informel) croissent plus vite dans le modèle : c'est une conséquence de sa structure, à prendre avec prudence.

**Régions.** Dans chaque région la dépense par personne est log-normale, de même moyenne et de même Gini que dans l'enquête ; le seuil effectif est calé sur le taux de pauvreté 2021. Le départ (début 2024) est calé sur le seul taux national 2023 de l'UNICEF (18,4 %). **Validation** : les taux régionaux qui en découlent retrouvent ceux de l'UNICEF à 0,5 point près (Grand Tunis 5,6 contre 5,5 % ; Centre-Ouest 39,8 contre 40,1 % ; Nord-Ouest 24,7 contre 25,2 %). En référence, la pauvreté nationale atteint 18,0 % fin 2031 ; avec le choc, 20,8 % ; le Centre-Ouest reste au-dessus de 37 % dans tous les cas.

| Fin d'année | Gini | Pauvreté | Pauvreté (seuil au panier Q1) | Inflation Q1 | Inflation Q5 |
|---|---|---|---|---|---|
| Référence 2027 | 34,5 | 18,4 % | 18,2 % | 4,8 % | 4,9 % |
| Référence 2031 | 32,9 | 18,0 % | 17,7 % | 5,9 % | 6,0 % |
| Choc 2031 | 32,5 | 20,8 % | 20,5 % | 7,7 % | 7,8 % |
| Double choc 2031 | 32,6 | 20,2 % | 19,8 % | 9,3 % | 9,4 % |
| Réforme des subventions 2030 | 33,2 | 18,5 % | 18,7 % | 6,5 % | 6,0 % |

**Confrontation des sources** (tableau complet dans l'onglet Inégalités et dans `validation_donnees.csv`) : l'INS et la Banque mondiale divergent sur le Gini (35,3 contre 33,7 en 2021) et même sur son sens d'évolution depuis 2015 (baisse pour l'INS, hausse pour la Banque mondiale), à cause d'agrégats de bien-être différents ; la pauvreté nationale (16,6 %) et la pauvreté au seuil international de 3 $ (0,7 %) ne mesurent pas la même chose ; l'INS n'a pas publié de taux de pauvreté depuis 2021, et l'estimation 2023 de l'UNICEF est une microsimulation, non une enquête. Pour l'inflation, il n'existe pas de mesure externe indépendante : le FMI reprend l'IPC de l'INS.

Fichiers : `distribution.py` (données, paniers, pénuries, calage, pas de calcul), `resultats_inegalites.csv` (trajectoires trimestrielles de cinq scénarios, inflation officielle et vécue), `inflation_categories_historique.csv`, `inegalites.png` (figure en quatre panneaux).

## 23. Test sur le passé, 2015-2024 (`retro_2015.py`, décembre 2026)

**Principe.** Le modèle part de la situation de fin 2014 et simule 2015-2024 trimestre par trimestre avec les chocs et les décisions observés : inflation, croissance et taux mondiaux, Brent, indice FAO, recettes touristiques (attentats de 2015, Covid), récoltes de céréales et d'olives, IDE, décisions de taux de la BCT, financement direct du Trésor par la BCT (2,8 Md en 2020, 7 Md en 2024), confinement de 2020, et **taux de change officiel observé** (panier 65 % euro, 35 % dollar). Le modèle de 2024 n'est pas modifié : le module remplace le temps d'une simulation les données de calage de 2024 par celles de 2014 ; deux crochets, inactifs par défaut, ont été ajoutés au modèle (change imposé, confinement), sans effet sur les résultats de 2024 ni sur la concordance Python–JavaScript.

**Données.** 13 données de départ sont tirées de sources publiées (Banque mondiale, FMI, BCT) ; les autres sont reconstituées (proportions de 2024 ramenées au PIB de 2014) et signalées « approx. » dans le module. Les séries à reproduire viennent de la Banque mondiale (croissance, inflation, chômage), du FMI (dette, solde courant), de la BCT (réserves) et de la BCE (change). Huit données clés ont été confrontées à une seconde source (`retro_2015_sources.csv`) : écarts inférieurs à 1 point, sauf la dette de 2020 (87,6 % pour le FMI en février 2021, dette de l'administration centrale sur l'ancien PIB, contre 77,7 % dans le WEO actuel). Les dépenses publiques n'ont pas été imposées, faute de série fiable : elles restent calculées par le modèle. Aucune série officielle de la prime du marché parallèle n'existe.

**Critères** (fixés avec l'utilisateur avant le calcul) : taux de change (passage de contrôle où le modèle le calcule, écart < 15 %) ; retournements bien datés (2015, dépréciation 2016-2018, Covid 2020, reprise 2021, inflation 2022-2023) ; inflation à moins de 2 points chaque année ; dette publique à moins de 5 points fin 2024 avec une trajectoire suivie.

**Test brut** (paramètres de 2024) : les quatre critères échouent. Diagnostic : (1) les financements extérieurs officiels de 2015-2021 (FMI, Banque mondiale, BAD, UE) manquent, les réserves tombent à 70 jours au lieu de 106-133 et la prime parallèle monte à 25-30 % ; (2) la dépréciation passe presque entièrement dans les prix industriels (13 % par an en 2017-2018), d'où une inflation trop forte de 3 à 4,6 points en 2017-2019.

**Recalage** sur 2015-2019 seulement (moindres carrés pondérés sur l'inflation, la dette, le solde courant, la croissance et les réserves ; Nelder-Mead, trois points de départ) : financements officiels 3,1 % du PIB par an en 2015-2021 (supposés taris ensuite), vitesse d'ajustement des prix 0,73 (1,2 dans le modèle de 2024), ancrage des salaires 2 % (6 %), vitesse d'ajustement de la consommation 3,0 (2,0), part du déficit commercial financée à l'extérieur 0,10 (0,25). La perte est divisée par 2,3. Trois paramètres sont en butée de leur fourchette : d'autres mécanismes manquent.

| Série | Recalé 2015-2019 (échantillon) : biais / écart quadratique | Recalé 2020-2024 (hors échantillon) | Brut 2020-2024 |
|---|---|---|---|
| Inflation (pt) | +0,4 / 1,5 | −0,7 / 0,9 | +1,0 / 1,4 |
| Dette publique (pt de PIB) | +2,5 / 3,2 | +2,7 / 4,7 | +1,5 / 4,8 |
| Solde courant (pt de PIB) | +1,5 / 1,8 | −2,7 / 5,0 | −2,4 / 4,5 |
| Croissance (pt) | −0,2 / 2,1 | +0,2 / 5,1 | 0,0 / 5,1 |
| Réserves (jours) | −10 / 18 | −50 / 52 | −67 / 68 |

**Verdict.** Critère d'inflation **réussi** après recalage, y compris hors échantillon (écart maximal 1,7 point, écart quadratique 0,9 point en 2020-2024). Dette publique : écart de 2,1 points fin 2024, mais trajectoire intermédiaire trop haute en 2022-2023 (corrélation des variations 0,42 : **échec**). Retournements : 2015 bien daté, mais récession de 2020 trop faible (−1,8 % contre −9 %), reprise de 2021 absente, inflation de 2022 à 7,6 % au lieu de 8,3 % (**échec**). Taux de change calculé par le modèle : dépréciation trop forte avec les paramètres de 2024 (+28 % fin 2024), trop faible après recalage (−28 % en 2019 et 2022) (**échec**) : la règle de change du modèle ne reproduit pas la glissade de 2016-2019.

**Règle de change estimée (deuxième étape, décembre 2026).** Une régression annuelle sur 2015-2024 ne trouve aucun lien entre la dépréciation du dinar et l'écart d'inflation avec les partenaires (coefficient −0,2, R² nul) ; le solde courant de l'année précédente l'explique un peu (−1,1 point par point de déficit, R² 0,29 sur 10 années). La glissade de 2016-2019 relève d'un choix de politique : la « flexibilité accrue du dinar » du programme du FMI, puis la stabilisation à partir de 2020. Deux termes ont donc été ajoutés à la règle de change du modèle (Python et JavaScript), inactifs par défaut : un **glissement décidé par la BCT** (clé exogène `glissement`) et une **réaction au déficit commercial** au-delà de 10 % du PIB (`ke4`). Recalés en change libre sur 2015-2019 : glissement 11,1 % par an pendant le programme, terme d'inflation (`ke2`) nul, réaction au déficit non identifiable (fixée à 0). Le change calculé reste à moins de 2,4 % de l'observé jusqu'en 2019 (contre −35 % sans la règle) ; après 2020 il se déprécie trop (+19 % fin 2024), parce que les réserves du modèle tombent à 46 jours au lieu de 97-121. Critère de change : **échec** (21 %), mais l'écart est désormais imputable aux réserves et non à la règle. Inflation (écart maximal 1,7 point) **réussie** ; dette : 1,1 point fin 2024, corrélation des variations 0,43 (**échec** de peu).

**Réserves 2022-2024.** Ni les financements officiels ni la compression existante des importations n'expliquent l'écart. Deux causes : (1) le PIB nominal du modèle est trop bas d'environ 25 % en 2022-2024 (ses prix intérieurs suivent moins l'inflation que dans la réalité), ce qui gonfle tous les ratios ; (2) le modèle ne reproduit pas le redressement du solde courant de 2023 (−10 % du PIB contre −2,1 %), obtenu par le rationnement des importations d'énergie et de produits encadrés, c'est-à-dire les pénuries. Une transmission réduite des prix de l'énergie a été testée et écartée (elle aggrave 2022).

**Report dans le modèle de 2024 : aucun.** Seuls deux paramètres recalés sont intérieurs à leur fourchette : la vitesse d'ajustement des prix (0,73 au lieu de 1,2) et le terme d'inflation de la règle de change (0 au lieu de 0,85). Reportés, ils font tomber l'inflation projetée pour 2025 de 4,1 % à 3,1-3,3 %, plus loin de l'inflation observée ; les autres sont en butée. Ils ne sont donc pas reportés ; les nouveaux termes de change restent disponibles, inactifs.

**Ce que le test permet d'affirmer.** Avec le change observé, le modèle reproduit l'inflation et l'ordre de grandeur de la dette sur dix ans ; ses projections d'inflation et de dette conditionnelles à une trajectoire de change sont donc défendables. Le change dépend d'une décision de la BCT plus que d'une règle de marché : il doit être traité comme un scénario de politique. Les projections de réserves et de croissance lors de chocs majeurs ne sont pas encore fiables. Pistes : un rationnement des importations lorsque la couverture passe sous environ 4 mois (pénuries d'énergie et de produits encadrés), et la formation des prix intérieurs qui fixe le PIB nominal.

Fichiers : `retro_2015.py` (module), `retro_2015.csv` (modèle et observé par série et par année, quatre passages), `retro_2015_scores.csv`, `retro_2015_parametres.json`, `retro_2015_sources.csv`, `retro_2015_resultats.json` (repris par l'onglet « Validation » du simulateur), `retro_2015.png`.

## 24. Pénuries, réserves de change et ce que cache l'affichage en jours (décembre 2026)

**Lien pénuries → réserves (nouvelle rétroaction).** Les pénuries de produits encadrés (céréales, sucre, huile, café, achetés par l'OCT et l'ODC) sont désormais reliées au cœur du modèle. La part des achats non trouvée par les ménages, calculée par le bloc distributif (trajectoire observée jusqu'en 2026, puis réaction à la prime du marché parallèle et à la baisse des réserves), n'est pas dépensée : épargne forcée des ménages et importations en moins, donc des devises économisées. La part des produits encadrés dans la dépense alimentaire (15 %, INS 2015) est celle du bloc distributif ; le niveau de pénurie de 2024 (35 %) est déjà contenu dans les données de calage, si bien que seul l'écart à ce niveau modifie les flux. Effet sur les projections : faible (1 à 4 jours de réserves en moins d'ici 2033, à mesure que les pénuries reculent). Les subventions alimentaires ne sont pas modélisées : la dépense publique économisée par les pénuries n'apparaît pas.

**Trois lectures des réserves** (onglet « Contrainte extérieure ») :
- *affichage BCT* : réserves en jours d'importations de l'année, comme la BCT les publie ;
- *sans pénuries* : réserves qu'il resterait si les importations rationnées depuis 2022 (produits encadrés et énergie) avaient été faites, rapportées aux importations correspondantes. Les importations évitées sont estimées à 1,5 dinar par dinar de dépense non faite (coût à l'importation environ 1,85 fois le prix subventionné, 80 % importé : estimation à confirmer) ; les pénuries de 2022-2024 sont cumulées à 0,87 année de consommation encadrée ;
- *nettes du service de la dette* : réserves diminuées du service de la dette extérieure publique de l'année (principal contractuel et intérêts).

| Scénario de référence | 2025 | 2026 | 2027 | 2030 | 2034 |
|---|---|---|---|---|---|
| Affichage BCT (jours) | 120 | 112 | 106 | 112 | 118 |
| Sans pénuries (jours) | 101 | 90 | 82 | 81 | 82 |
| Nettes du service de la dette (jours) | 110 | 65 | 70 | 93 | 101 |

(valeurs en début d'année, après les corrections des sections 25 et 26.) Les pénuries « achètent » environ 20 à 35 jours de réserves ; le service de la dette de 2025-2027 en absorbe 35 à 45.

**Hypothèse d'une falsification des réserves : non retenue.** Le chiffre de 46 jours du test sur le passé n'est pas un calcul : c'est le plancher du modèle (1,5 mois, `cov_min`), où un financement exceptionnel se déclenche. Il résulte des erreurs connues du test (PIB nominal trop bas d'environ 25 %, solde courant 2023 de −9 % du PIB au lieu de −2 %). Des réserves réelles de 46 jours seraient incompatibles avec les remboursements honorés (euro-obligations de 2024 et 2025, FMI) sans accès aux marchés. En revanche, l'affichage en jours flatte la situation : il est en partie payé par les pénuries (dénominateur comprimé) et par des emprunts (Afreximbank).

**Test sur le passé avec le lien pénuries.** Solde courant 2023 : −9,3 % du PIB au lieu de −9,9 % ; le rationnement des produits encadrés n'explique qu'une petite part du redressement de 2023. Un rationnement plus fort de l'énergie et des importations (seuils relevés à 4-5 mois, compression plus rapide) a été testé : il n'améliore guère le solde courant et dégrade la croissance et l'inflation, il n'a donc pas été retenu. Le redressement de 2023 tient surtout aux prix (énergie et céréales en baisse, huile d'olive en hausse) et au niveau du PIB nominal, que le modèle sous-estime : c'est la prochaine correction à faire.

## 25. Inflation de 2025-2026 et marges des entreprises : correction du calage (décembre 2026)

**Constat.** Le modèle donnait une inflation de 3,3 % en 2025 et 3,8 % en 2026 (moyennes annuelles), contre 5,3 % observés en 2025 (INS) et 5,4 à 5,6 % en glissement en septembre-novembre 2026. La décomposition à la Kalecki attribuait l'écart à une baisse continue des marges des entreprises (−1,7 point en 2025, −1,0 en 2026, environ −4 points cumulés sur 2025-2028), alors que les salaires nominaux progressaient de 6 % : le salaire réel montait de 2,5 % par an, ce qui ne correspond pas à ce que vivent les ménages.

**Cause : un défaut d'initialisation.** Les prix s'ajustent avec retard vers leur cible (coût unitaire × (1 + marge), vitesse `beta_p`). En période d'inflation, le prix courant reste donc durablement en dessous de sa cible, d'environ l'inflation des coûts divisée par `beta_p`. Or la marge cible était calée sur la marge observée de 2024, c'est-à-dire sur une marge réalisée : au premier trimestre, les prix étaient supposés déjà à leur cible. Le retard se reconstituait alors en un an, en comprimant les marges, et l'inflation tombait de 7 % à moins de 3 % en quatre trimestres, sans aucune cause économique.

**Correction.** La marge cible est relevée de `pi_lag / beta_p` (divisée par 1 − la part de la parité importation dans le prix cible pour l'agriculture et l'industrie), de sorte que la marge réalisée reste égale à la marge observée en régime. `pi_lag` = 4 %, calé sur l'inflation moyenne de 2025 (5,3 %) ; le test sur le passé retient 1 % (perte minimale sur 2015-2019, la vitesse d'ajustement recalée à 0,73 absorbant déjà une partie de l'effet).

| Scénario de référence | 2025 | 2026 | 2027 | 2030 |
|---|---|---|---|---|
| Inflation, avant / après (%) | 3,3 / 5,3 | 3,8 / 5,4 | 4,1 / 5,3 | 4,7 / 5,2 |
| Contribution des marges, après (pt) | −0,4 | −0,2 | −0,3 | −0,4 |
| Salaire réel du secteur formel, après (%/an) | +1,6 | +1,2 | +1,3 | +1,3 |
| Dette publique, avant / après (% du PIB) | 94,3 / 91,8 | 96,3 / 93,3 | 98,4 / 94,9 | 102,2 / 98,2 |

Croissance et chômage changent peu (+0,1 à +0,4 point de croissance en 2026-2027). La dette baisse en pourcentage du PIB parce que le PIB nominal est plus élevé. Le test sur le passé reste réussi sur l'inflation (écart maximal 1,9 point).

**Limite restante à ce stade : la composition** (alimentation sous-estimée) — traitée à la section 26, qui recale `pi_lag` à 3,13 %.

## 26. Choc d'offre alimentaire intérieure 2025-2026 (décembre 2026)

**Constat.** Les prix alimentaires progressent bien plus vite que les autres : +6,2 % de décembre 2024 à décembre 2025 et +9,0 % sur un an en novembre 2026 (INS ; viandes, volailles, fruits), contre une inflation sous-jacente de 4,8 %. Sans choc, le modèle donnait environ 5 % par an pour l'alimentation.

**Mécanisme ajouté (Python et JavaScript).** Une prime sur le prix cible des produits agricoles (`ALIM_DOM`, en niveau par rapport à 2024 : 4,5 % en 2025, 15,1 % à partir de 2026, maintenue ensuite, sans retour des prix en arrière), accompagnée d'une baisse des volumes agricoles (`vol_alim` = 0,3 : 0,3 % de capacité en moins par point de prime, soit environ 4,5 % en 2026 ; le cheptel, 35 à 40 % de la production agricole, recule). Sans la baisse des volumes, la hausse des prix devenait un gain pour les producteurs : elle relevait la croissance et faisait baisser la pauvreté, ce qui contredit l'expérience des ménages. La prime est calée pour que l'indice « Alimentation » du bloc distributif (produits encadrés et libres) reproduise les deux chiffres de l'INS ; `pi_lag` est recalé à 3,13 % pour garder l'inflation de 2025 à 5,3 %.

| Scénario de référence | 2025 | 2026 | 2027 | 2030 |
|---|---|---|---|---|
| Inflation moyenne (%) | 5,3 | 6,6 | 6,8 | 6,0 |
| Croissance (%), sans / avec choc | 0,6 / 0,4 | 1,9 / 1,6 | 1,4 / 1,8 | 1,2 / 1,3 |
| Pauvreté vécue (%), sans / avec choc | 18,9 / 19,0 | 18,3 / 18,7 | 18,1 / 18,3 | 17,8 / 17,7 |
| Salaire réel du secteur formel (%/an) | +1,5 | +0,1 | +0,6 | +0,9 |

**Écart assumé.** L'inflation totale de 2026 (6,6 % en moyenne) dépasse l'observé (5,4 à 5,6 % sur un an en septembre-novembre) : dans le modèle, la hausse des prix agricoles se transmet aux industries agroalimentaires et aux autres coûts plus fortement que dans l'IPC de l'INS. Le choix a été fait de reproduire l'alimentation, au prix d'un total un peu trop élevé ; le PIB nominal et la dette en % du PIB en tiennent compte.

**Écart d'inflation entre quintiles : vérifié, il est faible dans les prix officiels (décembre 2026).** L'inflation est presque la même pour le premier et le dernier quintile, dans le modèle (8,8 % et 8,7 % en 2026) comme avec les prix observés : en appliquant les paniers de l'enquête EBCNV 2021 (alimentation : 35 % du budget du premier quintile, 26 % du dernier) aux indices de groupe de l'INS, on obtient 4,8 % et 5,0 % de décembre 2024 à décembre 2025, puis 3,7 % et 3,6 % de décembre 2025 à août 2026. Les budgets ne sont donc pas en cause. Trois raisons : (1) les produits encadrés, qui pèsent 8 % du budget du premier quintile contre 3 % du dernier, sont presque gelés (+0,2 % sur un an en novembre 2026, contre +9,7 % pour l'alimentation libre) ; (2) dans l'alimentation libre, ce sont les produits plus consommés par les ménages aisés qui montent le plus (fruits +18,1 %, volailles +14,4 %, bœuf +12,9 %, agneau +11,9 %, contre légumes +10,8 % et huiles −0,8 %) ; (3) les ménages aisés subissent la hausse de l'hébergement (+15,8 %), de l'habillement (+9,1 %), des restaurants et de l'enseignement. L'écart ressenti par les ménages modestes ne vient pas des prix relevés par l'INS mais de la disponibilité : quand le produit encadré manque, il est payé au prix du substitut. C'est ce que mesure l'inflation « vécue » ; elle dépend entièrement de la trajectoire des pénuries (`PENURIE_HIST`, hypothèse faute de statistique), qui reflue de 40 % fin 2023 à 25-30 % en 2025-2026 : une pénurie qui ne refluerait pas creuserait l'écart.

## 27. Emploi des femmes dans le simulateur, et PIB nominal du test sur le passé (décembre 2026)

**Volet hommes-femmes du simulateur.** Le thème « Emploi des femmes et des hommes » reprend le calcul de `restitution.py` (résultats identiques) : chômage des femmes et des hommes, taux d'emploi et d'activité des femmes mesurés par l'enquête et travail non déclaré compris, travailleuses agricoles et domestiques non déclarées. Le curseur « Part réelle des femmes dans le travail agricole » (17 à 60 %, 50 % par défaut) s'applique au scénario personnalisé. Référence 2026 : chômage des femmes 21,0 %, des hommes 15,0 % ; taux d'emploi des femmes 22,3 % (enquête), 30,5 % travail non déclaré compris.

**PIB nominal du test sur le passé : diagnostic.** Le PIB nominal du modèle était trop bas de 15 % dès 2019 et de 24 % en 2022. Le volume n'en explique qu'environ 1,5 point sur 2015-2019 ; le reste vient de l'indice des prix du PIB, qui montait de 22 % dans le modèle sur 2015-2019 contre 33 % dans les données, alors que les prix à la consommation montaient davantage dans le modèle (38 % contre 30 %). Trois causes : (1) les salaires nominaux progressaient de 2 à 5 % par an contre 6 à 7 % observés, la cible d'inflation des salaires ayant été poussée à 2 % par le premier recalage ; (2) la moitié du prix des exportations industrielles suivait les prix intérieurs, si bien que la dépréciation gonflait peu les recettes en dinars, alors que l'industrie exportatrice tunisienne, surtout « offshore », facture en euros ; (3) en 2022, la flambée de l'énergie importée, non répercutée (subventions), faisait baisser l'indice des prix du PIB.

**Corrections.** Le PIB nominal observé (Banque mondiale) entre dans la fonction d'erreur du recalage. La part du prix à l'exportation fixée en devises passe de 0,50 à 0,85 pour l'industrie et de 0,40 à 0,60 pour les services, dans le test et dans le modèle de 2024 (effet négligeable sur les projections : moins de 0,5 % sur le PIB nominal, les réserves et la dette, parce que le dinar y bouge peu). Six paramètres sont recalés sur 2015-2019 (l'indexation des salaires sur l'inflation passée s'ajoute) ; quatre restent en butée (vitesse d'ajustement des prix 0,3, cible des salaires 8 %, consommation 3,0, indexation 0,9) : ils compensent des mécanismes manquants et ne sont pas reportés dans le modèle de 2024. Perte : 112 avant, 68 après.

| Test sur le passé | Avant | Après |
|---|---|---|
| PIB nominal 2019, modèle / observé (Md TND) | 105 / 123 | 113 / 123 |
| PIB nominal 2024, modèle / observé | 137 / 160 | 154 / 160 |
| Écart moyen du PIB nominal, 2020-2024 | −17 % | −12 % |
| Dette publique fin 2024, écart | −2,1 pt | −0,1 pt |
| Inflation, écart maximal | 1,9 pt (réussi) | 2,2 pt en 2017 (échec de peu) |

**Ce qui reste.** L'écart entre prix à la consommation et prix du PIB n'est que réduit ; la reprise de 2021 manque toujours (PIB nominal 2021-2022 trop bas de 11 à 15 %). La prochaine piste est la transmission du change aux prix à la consommation, complète dans le modèle alors que les études sur la Tunisie la situent nettement en dessous.

## 28. Filières encadrées, pénuries et contrebande (décembre 2026)

**Mécanisme (Python et JavaScript, résultats identiques).** Il généralise à toute l'agriculture et l'agroalimentaire encadrés (lait, céréales, sucre, huile, café, produits importés sous contingent) le schéma observé : un prix homologué sous le coût de revient fait reculer la capacité de production et pousse une part de la production hors circuit ; les offices complètent par des importations que les devises limitent ; le manque est la pénurie, qui renchérit l'alimentation libre. Il remplace les deux hypothèses fixées à la main auparavant (trajectoire des pénuries après 2024, choc alimentaire 2025-2026 `ALIM_DOM`, désormais nul).
- *Marge des producteurs* : prix administré à la production (`fe_padm`) contre coût de revient (travail 35 %, aliments et intrants importés 35 % au change officiel et à la prime parallèle, intrants nationaux 30 %) ; marge de 2024 −15 % (lait : 1,340 DT/l pour environ 1,7 DT de coût).
- *Capacité* (`fe_K`, 33 % de la capacité agricole) : recule quand la marge passe sous celle de 2024 au-delà d'une tolérance de 5 points (1 % de capacité par point et par an), se reconstitue deux fois plus lentement, et recule de 1 % par an en tendance.
- *Ventes hors circuit* (`fe_d`, 20 % en 2024) : montent avec l'écart entre prix libre et prix administré à la consommation.
- *Pénurie* = (1 − offre nationale officielle) × (1 − capacité d'importation des offices) ; cette capacité baisse quand la couverture des réserves baisse. 35 % en 2024.
- *Surprix de l'alimentation libre* : 4 % par point de pénurie au-delà de 2024 (calé sur l'alimentation de l'INS).
- *Politique* : prix à la production gelés jusqu'en 2026 (lait inchangé depuis février 2023), puis revalorisés quand la marge se dégrade (règle `fe_kpol`, comportement de 2020-2023) ; dans le test sur le passé, la règle joue dès 2015.
- *Contrebande de carburant* : part de 25 % en 2024 (estimation de la Banque mondiale pour l'Algérie ; 40 % selon un responsable libyen en 2018), qui varie comme le rapport entre le prix à la pompe et celui du carburant passé en fraude converti au taux parallèle. Les variations par rapport à 2024 passent par le marché parallèle des devises (30 % du prix payé aux fournisseurs, 70 % de marge des réseaux) et réduisent les ventes officielles d'énergie, donc importations et subventions. Seuls les carburants des ménages sont suivis : la valeur affichée (0,5 Md TND en 2025) sous-estime le total, transport et entreprises compris.
- *Curseurs* : prix administrés à la production, capacité d'importation des offices, lutte contre les ventes hors circuit, lutte contre la contrebande de carburant. Nouveau thème « Filières encadrées, pénuries et contrebande ».

**Calage.** Vitesse de recul de la capacité et surprix calés sur l'alimentation de l'INS (+6,2 % sur 2025, +9,0 % sur un an fin 2026 ; le modèle donne 5,2 et 9,3 %) ; `pi_lag` recalé à 4,99 % pour garder l'inflation de 2025 à 5,3 %. Deux années seulement : au-delà de 2027, les résultats sont un scénario.

| Scénario de référence | 2025 | 2026 | 2027 | 2028 | 2030 |
|---|---|---|---|---|---|
| Inflation officielle, avant / après (%) | 5,3 / 5,3 | 6,6 / 6,6 | 6,7 / 8,3 | 6,4 / 9,0 | 6,0 / 8,0 |
| Alimentation (IPC), avant / après (%) | 6,2 / 5,2 | 8,9 / 9,3 | 6,7 / 11,5 | 6,0 / 10,3 | 5,5 / 7,5 |
| Inflation vécue du premier quintile (%) | 6,8 / 6,9 | 8,7 / 9,2 | 8,4 / 11,2 | 7,9 / 11,5 | 7,4 / 9,9 |
| PIB réel, écart | −0,5 % | −0,3 % | −0,5 % | −0,1 % | +0,4 % |
| PIB nominal, écart | +0,4 % | +0,6 % | +1,4 % | +3,5 % | +7,8 % |
| Dette publique, avant / après (% du PIB) | 91,9 / 91,9 | 92,9 / 92,6 | 93,7 / 92,6 | 94,6 / 92,3 | 96,0 / 92,3 |

Capacité des filières encadrées : 96 en 2025, 88 en 2026, 77 en 2030 (2024 = 100) ; pénurie : 35 % en 2025, 39 % en 2026, 43 % en 2030. L'effet sur l'inflation est plus fort qu'attendu (1,6 à 2,6 points de plus en 2027-2030) : la pénurie renchérit l'alimentation libre, l'écart avec les prix administrés pousse davantage de production hors circuit, ce qui aggrave la pénurie ; seules les revalorisations des prix à la production freinent la boucle.

**Test sur le passé.** PIB nominal de 2024 retrouvé (162 Md TND contre 160 ; 154 sans le mécanisme), solde courant de 2023 moins mauvais (−9,7 % du PIB contre −11,3 %), flambée de 2022-2023 au-dessus de 8 % désormais datée, change calculé à 17 % au plus (21 % avant). En revanche, l'inflation sort du seuil en 2017, 2018 et 2024 et la dette 2024 s'écarte de 4,6 points (0,1 avant) ; erreur totale 78 contre 69. Bilan mitigé.

## 29. Transmission partielle du change aux prix à la consommation (décembre 2026)

**Mécanisme (Python et JavaScript).** Le prix de vente des produits importés n'est plus égal au coût d'importation (change × prix mondial × droits) : il vise une moyenne géométrique du coût d'importation (poids `erpt_lr`) et d'un prix suivant le marché intérieur, et s'en approche à la vitesse `erpt_v`. L'écart entre prix de vente et coût est la marge des importateurs et distributeurs, comptée dans la valeur ajoutée formelle (donc dans le PIB) ; les parts importées réagissent au prix de vente. Avec `erpt_lr` = 1 et `erpt_v` élevée, on retrouve l'ancien modèle (vérifié).

**Recalage (2015-2019, sept paramètres, PIB nominal dans la perte).** Transmission de long terme 0,87, immédiate (une transmission étalée sur un an dégrade le test). Les autres paramètres restent en butée pour la plupart (vitesse des prix 0,3, cible des salaires 8 %, consommation 3,0, indexation 0,9 ; financements officiels à 0) : ils ne sont pas reportés.

| Test sur le passé | Transmission complète | Transmission 0,87, recalé |
|---|---|---|
| Erreur totale | 77,7 | 69,4 |
| Change calculé, écart maximal | 17 % (échec) | 7 % (réussi) |
| Inflation, années hors seuil | 2017, 2018, 2024 | 2017 (2,3 points) |
| Dette publique fin 2024, écart | −4,6 points | −0,1 point |
| PIB nominal 2024 (observé 160 Md TND) | 162 | 160 |
| Réserves 2022-2024 (observé 97-121 jours) | 47-59 | 72-75 |

**Modèle de 2024.** `erpt_lr` = 0,87 est reporté : effet négligeable sur les projections (moins de 0,1 point d'inflation, 0,4 % de PIB nominal en 2033), parce que le dinar y bouge peu ; il compte dans les scénarios de dépréciation. `pi_lag` reste à 5 %.

## 30. Loyers et coût du logement (décembre 2026)

**Mécanisme (Python et JavaScript, résultats identiques).** Un indice des loyers de marché (relocation) vise le prix de l'immobilier (rendement locatif stable) majoré d'une pression de la demande de location : quand l'encours du crédit logement recule par rapport au PIB, les ménages qui ne peuvent plus acheter louent (`loy_kc` = 0,3 par point de recul). Il s'en approche en un an environ. Les loyers des baux en cours, relevés par l'INS, rattrapent le marché lentement (renégociation tous les trois ans environ). L'inflation du modèle intègre ces loyers relevés avec un poids de 7,5 % de l'IPC (hypothèse : 6 à 9 % sur les 19 % du groupe « Logement » ; part exacte non publiée) ; l'inflation vécue du bloc distributif prend les loyers de marché. L'achat d'un logement n'étant pas une consommation, il reste hors de l'IPC, suivi par deux indicateurs : prix d'un logement en années de salaire, mensualité d'un crédit sur 15 ans rapportée au salaire. Nouveau thème « Logement : prix, loyers et crédit » ; la décomposition de l'inflation (Kalecki) isole la contribution des loyers.

**Données de repère.** 2025 : logements +7 %, loyers +7,5 % (Moboueb) ou +5,25 % ; indice INS des prix du bâti +5,6 % sur un an au 4e trimestre ; encours des crédits logement 13,325 Md TND fin 2025 contre 13,523 Md fin 2024 (première baisse depuis 2011), encore −129 M TND sur les neuf premiers mois de 2026.

| Scénario de référence | 2025 | 2026 | 2027 | 2028 | 2030 |
|---|---|---|---|---|---|
| Loyers de marché (%/an) | 6,5 | 8,2 | 9,7 | 11,6 | 12,7 |
| Loyers des baux en cours (%/an) | 1,6 | 3,4 | 5,2 | 7,1 | 10,3 |
| Inflation officielle (%) | 5,3 | 6,5 | 8,2 | 8,9 | 8,2 |
| Inflation vécue, premier quintile (%) | 7,2 | 9,3 | 11,3 | 11,7 | 10,4 |
| Crédit logement / PIB (2024 = 100) | 96 | 93 | 88 | 82 | 74 |

Effet sur l'inflation officielle : faible à court terme (les baux en cours rattrapent lentement ; `pi_lag` recalé à 6,02 % pour garder 2025 à 5,3 %), +0,6 point vers 2033. Les loyers de marché de 2025 (6,5 %) se situent entre les deux estimations publiées. Le modèle ne distingue pas encore locataires et propriétaires par catégorie de ménages : l'écart d'inflation vécue entre catégories reste faible ; pour un ménage locataire, le loyer pesant 25 à 35 % du budget, l'inflation vécue dépasserait de 1,5 à 2,5 points celle du tableau.

**Test sur le passé.** Avec les loyers, le critère d'inflation est réussi pour la première fois : écart maximal 1,8 point, aucune année hors seuil (2017 l'était). Erreur totale 66,7 (69,4 avant). Critères réussis : change et inflation ; échecs : retournements (récession de 2020, reprise de 2021) et dette (écart 2024 de 0,1 point, mais corrélation des variations 0,49 pour un seuil de 0,5). Voir la section 31 : avec le départ à la mi-2014, la dette passe.

## 31. PIB nominal dans le test sur le passé (décembre 2026)

**Diagnostic.** Comparé aux comptes de la Banque mondiale (WDI, prix courants), l'écart de PIB nominal du test venait presque entièrement de la consommation des ménages : −5 Md TND en 2015, −13 Md en 2019, −21 Md en 2022, alors que l'investissement et les dépenses publiques réunis étaient au bon niveau. Observée, la consommation réelle des ménages progresse de 2,8 % par an de 2014 à 2019 (Banque mondiale, prix constants) et sa part dans le PIB passe de 69 % (2014) à 76 % (2022) et 79,5 % (2024) ; dans le modèle elle stagne en volume et sa part reste vers 67 %. En 2023-2024, la formation brute de capital observée s'effondre (12,3 Md contre 23,3 en 2022), surtout par déstockage, que le modèle ne représente pas : il dépasse alors le PIB observé.

**Corrections retenues.**
- **Départ à la mi-2014.** Les flux de départ sont des moyennes de 2014, donc la situation du milieu de 2014 ; la simulation partait au 1er janvier 2015, ce qui retirait un semestre de croissance nominale (−3 % sur tous les niveaux). Elle part maintenant de la mi-2014, avec les données extérieures de 2014 (IPCH 0,4 %, croissance zone euro 1,4 %, Brent 2013-2014, indice FAO).
- **Effet des récoltes recalé.** L'élasticité de la production agricole à l'indice de récolte (0,35, hypothèse) est recalée avec les autres paramètres : elle tombe à 0. L'indice (céréales et huile de la campagne qui s'achève, base 2014, année de très faible récolte d'olives) date mal les chocs : il donnait +29 % de production agricole en 2020 et une chute en 2021, à rebours de l'observé. Il reste à reconstruire sur la valeur ajoutée agricole de l'INS.
- **Glissement du dinar** borné à 12 % par an : au-delà, le change calculé par le modèle s'écarte de plus de 15 % de l'observé.

**Résultats (neuf paramètres recalés sur 2015-2019).**

| PIB nominal, Md TND | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Observé (WDI) | 89,8 | 102,0 | 123,0 | 131,5 | 139,4 | 149,7 | 159,8 |
| Modèle avant | 87,1 | 95,3 | 112,3 | 117,3 | 119,7 | 137,2 | 159,7 |
| Modèle après | 90,8 | 101,8 | 115,7 | 121,8 | 123,1 | 142,8 | 164,7 |

Écart quadratique du PIB nominal : 10,1 Md → 7,2 Md ; croissance réelle : 4,0 → 2,8 points (corrélation des variations 0,11 → 0,70). Critères : change (9 %), inflation (écart maximal 1,0 point) et dette (écart 2024 −4,8 points, corrélation 0,56) réussis ; retournements toujours en échec (2020 : −4,0 % contre −9,0 % ; 2021 : −0,4 % contre +4,7 % ; inflation 2022 : 7,5 % contre un seuil de 8 %) ; voir la section 32 pour 2020-2021. La transmission du change recalée tombe à 0,5 (borne basse) contre 0,87 auparavant : le modèle de 2024 garde 0,87, ce paramètre étant mal identifié.

**Ce qui manque.** La baisse de l'épargne des ménages observée depuis 2014 (crédit, transferts, salaires publics) : le modèle la fait au contraire monter (consommation/revenu disponible de 0,94 à 0,90). Un essai d'indexation de la consommation prévue sur l'inflation n'y change presque rien (+0,4 % de PIB) ; il n'est pas retenu.

## 32. Confinement de 2020 : arrêt temporaire des exportations (décembre 2026)

La pandémie est un choc exogène : le test ne demande pas au modèle de la prévoir, mais d'en tirer le bon effet une fois le choc donné. Le confinement n'était représenté que par une baisse de la consommation (épargne forcée) et un report d'investissement ; or il a aussi arrêté les usines et suspendu les commandes européennes. Les exportations du modèle ne baissaient que de 1 % en 2020 (exportations industrielles observées : −11,7 % en valeur, INS).

**Mécanisme (Python et JavaScript, résultats identiques).** Une part `arret_x` des exportations industrielles est perdue pendant l'arrêt ; la tendance des exportations n'est pas touchée et reprend dès la levée. Dans le test : 40 % au 2e trimestre 2020, 12 % au 3e, 4 % au 4e, ce qui redonne la baisse observée des exportations industrielles sur l'année (−11 %). La valeur est fixée sur les exportations, pas ajustée sur le PIB. Le levier peut servir pour une crise future de même nature (fermeture des frontières, arrêt de la demande européenne) ; il vaut 0 dans le modèle de 2024.

| | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|
| Croissance observée (%) | 1,6 | −9,0 | 4,7 | 2,8 |
| Modèle sans l'arrêt | 2,3 | −4,0 | −0,4 | 3,0 |
| Modèle avec l'arrêt | 2,3 | −7,5 | 2,8 | 3,5 |

**Effet sur le test.** La récession de 2020 et la reprise de 2021 sont retrouvées. Croissance sur 2015-2024 : écart quadratique 2,8 → 1,9 point, corrélation des variations 0,70 → 0,94. Dette : écart 2024 −4,8 → −3,3 points, corrélation 0,56 → 0,71. Change (10 %), inflation (1,1 point) et dette réussis. Des cinq retournements, un seul manque encore : l'inflation de 2022 (7,6 % contre 8,3 % observé) reste sous le seuil de 8 % retenu pour 2022-2023.

## 33. Scénario « Réformes » : entreprises publiques et investissements (décembre 2026)

Les programmes retenus dans le classeur « Entreprises publiques : programmes retenus » sont réunis dans un scénario,
`reformes`, avec deux variantes : `reformes_prudente` (effets réduits de moitié et décalés de 2 ans) et
`reformes_succes` (effets majorés de 50 %). Le bloc « Effectifs et budget » n'est pas mis à l'échelle (mêmes postes,
mêmes économies), seulement décalé en variante prudente. Les valeurs, année par année, sont dans la table `REFORMES`
de `modele.py` et dans l'onglet « Scénario chiffré » du classeur.

Le modèle compte 5 branches : chaque programme est traduit en leviers de branche.

| Programme | Leviers |
|---|---|
| Phosphate, GCT et STIR | exportations industrielles +5 % (≈ 3 Md TND de phosphate vers 8 Mt, carburant aviation) ; IDE de la société commune (augmentation de capital de 25 %) |
| Énergie et eau (STEG) | +0,55 GW de solaire et d'éolien par an jusqu'en 2031 ; +45 Mm³ par an de dessalement ; dette des sociétés de projet en BOT (0,5 % du PIB par an) |
| Nucléaire et data centers | 2 réacteurs de 300 MW (2035, 2036) ; IDE de construction et des data centers ; exportations de services numériques ; 2,4 TWh vendus aux data centers en 2036 |
| Tourisme : Open Sky et plages | recettes touristiques +8 % ; investissement public de l'ONAS |
| Céréales et terres | capacité agricole +2 % (200 à 375 kt de céréales) |
| Infrastructures et logistique | investissement public de 0,4 % du PIB (rail, axes Ouest) ; IDE des ports et zones en BOT ; exportations industrielles et de services +4 % ; productivité +0,1 point par an |
| Effectifs et budget | économies budgétaires de 0,45 % du PIB par an (effectifs, Tunisair, Office des céréales) après un coût unique des départs en 2027-2028 ; 8 300 départs à la retraite anticipée |

Les ouvertures de capital se font par augmentation de capital : l'argent va aux entreprises pour investir, il entre
donc comme IDE et non comme recette de l'État. L'électricité des data centers est vendue au prix de revient, hors
subvention ; elle est comptée comme une exportation d'électricité, car ces entreprises sont payées en devises.

Résultats 2027-2036 (`resultats_reformes.csv`, `resultats_reformes_contributions.csv`, figure `reformes.png`) :

| | Référence | Prudente | Centrale | Succès |
|---|---|---|---|---|
| Croissance moyenne (%) | 1,52 | 1,91 | 2,27 | 2,55 |
| Chômage 2036 (%) | 15,9 | 14,1 | 13,9 | 13,7 |
| Inflation moyenne (%) | 10,0 | 9,3 | 8,1 | 7,5 |
| Solde courant moyen (% du PIB) | −1,4 | −2,1 | −3,1 | −3,8 |

Dans la variante centrale, le PIB réel de 2036 dépasse la référence de 7,6 % et la dette publique est plus basse de
5,8 points de PIB. Les plus forts apports au PIB de 2036 viennent des infrastructures (+2,4 %), du programme
énergie-eau (+2,0 %), du tourisme (+1,6 %), du phosphate (+1,1 %) et du nucléaire avec les data centers (+1,0 %) ;
la réforme des effectifs coûte 0,5 % de PIB et 0,07 point de chômage. Le déficit courant se creuse, car les
équipements des programmes sont importés : c'est le prix de l'investissement, financé par les IDE et la dette des
sociétés de projet. Le chômage remonte en 2035-2036 quand les chantiers (nucléaire, phosphate) se terminent.

Limites : les montants sont des hypothèses tirées des classeurs, pas des engagements ; le phosphate, les ports et
les data centers ne sont pas isolés dans le modèle ; l'investissement nucléaire est porté par le canal des IDE.

## 34. Sept branches, investissement étranger exportateur, logistique, Libye et ETAP (décembre 2026)

**Deux branches nouvelles.** Le pétrole brut (O) et les mines (M, phosphate de la CPG) sont séparés de l'industrie. Leur
production suit un volume exogène et leur prix est le prix mondial converti en dinars. Le brut est exporté en totalité :
28 800 b/j en 2024, soit 2,6 Md TND ; déclin de 6 % par an en référence, puisque la production est passée de 28 800 b/j
à 25 400 b/j entre 2024 et mi-2026 (ONEM). Le phosphate est vendu au GCT (industrie, coefficient 0,0103) et le reste est
exporté (0,4 Md en 2024). Part de l'ETAP dans les concessions : 50 % ; CPG : 100 % publique. Les exportations et
l'investissement de l'industrie sont diminués d'autant, l'année 2024 est inchangée (PIB 161,4 Md, chômage 17,2 %). En
référence, le déclin du pétrole abaisse un peu la trajectoire : chômage de 16,5 % en 2036 au lieu de 16,0 %.

**Test sur le passé.** La production de brut 2015-2023 vient de l'INS (2 547 kt en 2015, 1 662 kt en 2023) ; celle de
phosphate est approchée. Les paramètres du test ont été recalés sur 2015-2019 (perte 56,9 contre 54,1 à 5 branches) :
trois critères sur quatre réussis (change, retournements, dette : écart fin 2024 de −1,0 point) ; l'inflation dépasse le
seuil de 2 points en 2017 seulement (2,1). Le PIB nominal décroche davantage de 2018 à 2023, car la chute du prix et du
volume du pétrole pèse maintenant directement sur le PIB.

**Quatre mécanismes nouveaux, inactifs dans la référence**, activés par le scénario « Réformes » et réglables dans le
simulateur (groupe de curseurs « Réformes : investissement étranger, logistique, ressources ») :

1. *Investissement étranger exportateur.* Les IDE dépendent de l'attractivité : coût relatif de production en devises
   (compétitivité-prix de l'industrie, élasticité 1,5 : un dinar plus faible attire), prime du marché parallèle et prime
   pays (qui freinent), indice logistique (jusqu'à +60 %). La part de 60 % des IDE en plus qui va à l'industrie
   exportatrice forme des usines nouvelles, en service après 2,5 ans, qui exportent 1,5 fois leur capital. Leur part
   produite localement passe de 44 % à 55 % en dix ans : les entreprises totalement exportatrices font 70 % des
   exportations et importent l'équivalent de 56 % de leurs exportations (Trésor français, 2024). La productivité de
   l'industrie progresse avec leur poids.
2. *Indice logistique* (rail de fret, axes est-ouest, Bizerte, Enfidha), de 0 à 1 entre 2029 et 2035. Il abaisse le
   coût de mise sur le marché de toutes les exportations, jusqu'à 6 %, et toutes les régions en profitent puisque les
   distances au port sont courtes.
3. *Marché libyen par Zarzis* : exportations en plus, de 0,1 Md en 2027 à 1,7 Md en 2036, sur une base de 2,47 Md en
   2025 (CEPEX). 70 % sont des biens, 30 % des services.
4. *Relance de l'ETAP* : déclin du brut ramené de 6 % à 2 % par an, +3 000 b/j de gisements à terre dès 2031, part
   importée du gaz réduite de 12 %.

Les exportations des ports et des axes ne sont plus fixées à la main : elles viennent de ces mécanismes. Le phosphate
agit sur la production de la CPG, qui passe de 3,4 Mt vers 8 Mt en 2031.

Résultats 2027-2036 (ils remplacent ceux de la section 33) :

| | Référence | Prudente | Centrale | Succès |
|---|---|---|---|---|
| Croissance moyenne (%) | 1,35 | 1,90 | 2,40 | 2,85 |
| Chômage 2036 (%) | 16,3 | 13,8 | 13,0 | 11,7 |
| Dette publique 2036 (% du PIB) | 93,6 | 88,9 | 84,2 | 79,4 |
| Solde courant moyen (% du PIB) | −1,6 | −2,4 | −3,4 | −4,3 |
| IDE moyens (% du PIB) | 1,4 | 2,2 | 3,5 | 4,5 |

Dans la variante centrale, le PIB réel de 2036 dépasse la référence de 10,9 %. Les apports au PIB de 2036 sont les
suivants : infrastructures et investissement étranger +3,5 %, énergie-eau +1,4 %, tourisme +0,9 %, nucléaire et data
centers +0,7 %, ETAP +0,6 %, Libye +0,4 %, phosphate +0,3 %, céréales +0,2 %, effectifs −0,5 %. Les usines étrangères
nouvelles exportent 3,4 Md TND en 2036 (5 Md en variante succès). C'est loin de l'automobile marocaine (de 54 à 158 Md de
dirhams d'exportations entre 2015 et 2024) : avec les élasticités retenues, l'attractivité ne monte qu'à 1,6 fois la
référence. Le curseur d'attractivité et l'indice logistique permettent de tester une trajectoire plus ambitieuse.

## 35. Programme d'ensemble, liste de scénarios réduite et curseurs fiscaux (décembre 2026)

**Toutes les mesures ensemble.** Les scénarios `reformes`, `reformes_prudente` et `reformes_succes` portent désormais le
programme d'ensemble : les 9 programmes de la section 33, plus 6 blocs pour les mesures décidées ensuite (table
`REFORMES` de `modele.py`) et la fiscalité (`FISCALITE_PROGRAMME`) :

| Bloc | Mesures | Leviers dans le modèle |
|---|---|---|
| `industrie` | ports secs, clusters, foncière industrielle, constructeur national, El Fouladh | exportations industrielles (+8 % de la tendance en 2036), IDE, investissement public (0,2 % du PIB, 2027-2032) |
| `agriculture` | eau (réseaux, rejets), Chaâl, plan Sud, race bovine, dattes, pêche | capacité agricole (+3 %), productivité agricole, investissement public (0,4 % du PIB), prêts concessionnels |
| `finance` | change, STB-BH, BNA, holding hôtelière, fonds souverain | prime de risque (−150 pb), IDE, tourisme (+4 %) |
| `social` | CNRPS, CNSS, CNAM | transferts : apurement CNAM en 2027 (+0,65 % du PIB), puis économies (−0,4 % du PIB en 2036) |
| `etat` | six régions, administration numérique, −35 % d'agents de pure administration | emploi public (−0,9 %/an), productivité des services |
| `capital_humain` | enseignement, fonds de la recherche | investissement public (jusqu'à 0,5 % du PIB), productivité à long terme |
| fiscalité | TVA normale 15 %, IR maximal 30 %, IS maximal 25 %, cotisations à 15 % pour les emplois nouveaux | taux effectifs (ci-dessous) |

Les blocs `effectifs`, `social` et `etat` ne sont pas mis à l'échelle dans les variantes (seulement retardés en variante
prudente) ; la fiscalité s'applique dès 2027 dans les trois variantes. La sortie de l'informel n'est pas forcée : dans
le modèle, baisser la part informelle de façon exogène renchérit le travail au lieu de refléter la baisse du coût de la
formalité (essai : +3,9 points de chômage en 2036).

**Taux légaux et taux effectifs.** Les taux calibrés (`tau_v`, `tau_w`, `tau_c`, `tau_sc`) sont des taux effectifs. Les
curseurs et le programme agissent sur des taux légaux, convertis ainsi (part de la recette concernée, onglet
Fiscalité du classeur) : TVA effective = `tau_v` × (1 + 0,75 × (taux normal / 19 % − 1)) ; IR = `tau_w` × (1 + 0,35 ×
(taux maximal / 36 % − 1)) ; IS = `tau_c` × (1 + 0,45 × (taux maximal / 37 % − 1)) ; cotisations = (`tau_sc` + écart) ×
(1 − part) + taux réduit × part, la part de la masse salariale au taux réduit montant de 3 points par an jusqu'à 15 %.
Les prestations restent calculées sur les cotisations aux taux de 2026 : un taux réduit ne réduit pas les pensions.
Avec les taux de 2026, les taux effectifs sont exactement ceux du calage (référence inchangée).

**Scénarios.** La liste passe de 21 à 6 : référence, programme d'ensemble (centrale, prudente, succès), double choc
monétaire et énergétique, fin du financement direct par la BCT. Les autres restent calculables par `scenario(nom)`.
Dans le simulateur, le groupe de curseurs « Fiscalité (programme d'ensemble) » règle les écarts de TVA, d'IR, d'IS, du
taux global de cotisations et du taux réduit des emplois nouveaux.

**Audit et corrections (12 décembre 2026).** Le nucléaire était compté dans la capacité électrique mais sa production
n'était pas déduite du gaz brûlé : il n'allégeait donc pas la facture énergétique. Corrigé (Python et JavaScript) :
la production nucléaire remplace celle des centrales au gaz. Autres corrections : port de Bizerte (terminal de GNL :
gaz importé moins cher de 5 % dès 2030, `gas_disc` ; avitaillement exporté), marge de raffinage de la STIR dès 2030
(exportations industrielles +0,6 %), prime de prix de 12 % sur les exportations agricoles conditionnées (`pxA_add`),
part locale des achats des usines étrangères +10 points d'ici 2036 (`lam_add`), emploi public −0,5 % par an au lieu
de −0,9 % (redéploiement des agents), simplification administrative traitée comme un gain d'efficacité des
entreprises, une baisse de la prime de risque et plus d'IDE, et effets qui continuent après 2032 (tourisme, capital
humain). Le tableau d'audit (classeur, onglet « Audit ») met côte à côte, pour chaque bloc, le chiffre attendu, sa
traduction dans le modèle et l'apport calculé.

Résultats 2027-2036 (`python programme.py` : `resultats_reformes.csv`, `resultats_reformes_contributions.csv`,
`reformes.png`) :

| | Référence | Prudente | Centrale | Succès |
|---|---|---|---|---|
| Croissance moyenne (%) | 1,35 | 2,16 | 3,09 | 3,71 |
| Chômage 2036 (%) | 16,3 | 12,8 | 10,6 | 10,3 |
| Dette publique 2036 (% du PIB) | 93,6 | 91,7 | 81,6 | 74,1 |
| Solde courant moyen (% du PIB) | −1,6 | −3,4 | −5,0 | −6,2 |
| Inflation moyenne (%) | 10,3 | 10,0 | 8,7 | 8,0 |

Le solde courant se creuse surtout parce que les équipements (centrale nucléaire, usines) sont importés et financés
par des IDE : solde courant plus IDE −0,8 % du PIB en moyenne (référence −0,2 %). En 2036, la centrale nucléaire
réduit les importations de gaz d'environ 5 Md TND. Apport des thèmes à la croissance moyenne (variante centrale) :
logistique, transports et industrie +0,74 point ; énergie et mines +0,52 ; protection sociale et fiscalité +0,34 ;
finance, investissement et tourisme +0,19 ; agriculture, eau et pêche +0,11 ; capital humain et recherche +0,11 ;
État, administration et justice −0,22. Contrôles : écart comptable maximal 1,1e-9 ; parité Python-JavaScript
1,5e-13 (2026) et 5e-14 (2031) ; référence et test sur le passé inchangés.

**Investissement public recyclé et change (12 décembre 2026).** Nouveau bloc `investissement_public` : les
économies de l'administration, des entreprises publiques et des intérêts financent un investissement public relevé
de 2 points de PIB en 2034. Son rendement passe par la productivité (A, I, C, S) : élasticité de la production au
capital public 0,12 (Bom et Ligthart, 2014), capital public de 60 % du PIB, dépréciation 4 % (`RENDEMENT_IG`,
calculé dans `reformes()`). Politique de change du programme (`app_change`) : au-delà de 4 mois de réserves, la BCT
laisse le dinar s'apprécier. Résultats (variante centrale) : croissance moyenne 3,55 %, chômage 2036 8,6 %, dette
2036 81,8 % du PIB, solde courant moyen −5,9 %, inflation moyenne 9,9 %.

**Limites connues.** L'inflation de la référence (8 % en 2026, puis 10-11 %) est trop haute par rapport à
l'observé (5,3 % en 2025, 5,6 % en novembre 2026) : la boucle salaires-prix-change (indexation des salaires,
glissement du dinar sur l'écart d'inflation `ke2`, répercussion sur les prix importés) l'entretient. Le dinar glisse
donc de 50 à 60 % en dix ans, ce qui gonfle la dette en devises. Le chômage (17,1 % contre 15 %) et la dette (92,6 %
contre environ 82 %) de 2026 sont aussi plus hauts que les chiffres officiels, du fait de définitions plus larges.

## 36. Recalibrage du bloc prix-change (décembre 2026)

**Pourquoi.** L'inflation simulée pour 2025-2026 (6,9 % et 8,1 %) dépassait nettement l'observé (5,3 % et 5,6 %), le dinar ne s'appréciait presque jamais, même avec des réserves abondantes, et le taux directeur restait figé vers 7 % quoi qu'il arrive.

**Changements (Python et JavaScript, parité vérifiée en 2026 et en 2031).**
- *Mesure de l'inflation corrigée.* Le glissement annuel comparait l'indice à celui de cinq trimestres plus tôt (`hist[0]`), au lieu de quatre (`hist[1]`). Il surestimait l'inflation d'environ un quart. Cette mesure entre dans les salaires, le prix du foncier et la répartition : la correction change donc aussi la dynamique réelle.
- *Ancre salariale* `pi_T` : 6 % → 4,5 % (le test rétrospectif, recalé, donne environ 5 %).
- *Règle de taux de la BCT* (à partir du deuxième trimestre 2026) : taux visé = taux réel neutre 2 % + cible 5 % + 0,5 × (inflation − 5 %), avec un plancher de 3 % ; le taux s'en rapproche de moitié par an. La réaction est partielle, comme celle observée (8 % pour 9,3 % d'inflation en 2023). Avant 2026, les taux historiques restent imposés. L'écart du curseur « taux directeur » s'ajoute au taux visé.
- *Change* : le dinar s'apprécie au-delà de 4,5 mois d'importations de réserves (au lieu de 6), avec un coefficient de 0,15 (au lieu de 0,10).
- *Programme* : l'appréciation administrée ajoutée au bloc « investissement public » est retirée ; elle vient désormais de la règle de change.

**Test 2015-2024 (paramètres recalés, `retro_2015_parametres.json`).** Le glissement du change est fixé à sa valeur antérieure (0,1169), car laissé libre il dégradait le critère de change. Résultat : perte 47,2 (contre 56,9 avant), 3 critères sur 4 (change, inflation, dette). Le critère « retournements » échoue de justesse : inflation 2022 de 7,9 % pour un seuil de 8 %. Erreur sur l'inflation 2015-2024 : biais −0,26 point et écart type 1,12 point. Avant le recalage, le biais était de +3,35 points et l'écart type de 4,23 points (modèle brut).

**Effets (moyennes 2027-2036 ; chômage et dette en 2036).**

| | Croissance | Chômage | Dette | Solde courant | Inflation |
|---|---|---|---|---|---|
| Référence avant | 1,35 | 16,3 | 93,6 | −1,6 | 10,3 |
| Référence après | 1,22 | 16,8 | 98,9 | −1,4 | 6,3 |
| Programme central avant | 3,55 | 8,6 | 81,8 | −5,9 | 9,9 |
| Programme central après | 3,56 | 8,4 | 86,4 | −5,9 | 6,4 |
| Prudente / succès après | 2,34 / 4,25 | 11,4 / 7,3 | 96,5 / 77,8 | −3,7 / −7,1 | 6,7 / 5,3 |

La croissance et l'emploi changent peu ; l'inflation baisse d'environ 4 points. La dette monte de 4 à 5 points, car moins d'inflation l'érode moins. Le taux directeur est de 8 % en 2028 et descend vers 7 % (référence) ou 6,8 % (programme) en 2036. Le dinar se déprécie encore (indice 2036/2026 ≈ 1,38), mais moins vite que l'écart d'inflation avec l'Europe ne le voudrait.

**Limites.** Le niveau de dette 2026 et le chômage restent à réaligner sur les chiffres officiels. Le solde courant du programme reste déficitaire : l'investissement importe des équipements plus vite que les nouvelles capacités n'exportent, et l'appréciation réelle limite l'excédent.

## 37. Tourisme recalé : recettes × 3 et effet sur la balance courante (décembre 2026)

**Objectif.** Recettes touristiques en devises multipliées par 3 de 2025 à 2036 : de 8,1 à 24,4 Md TND aux prix de change de 2024, soit environ +10,5 % par an. C'est plus que le Maroc après l'Open Sky (41 Md DH en 2005, 59 Md en 2007), car le dinar plus faible rend la Tunisie moins chère. Points de départ : 8,1 Md TND de recettes en 2025 (BCT), 178 000 lits exploités, taux d'occupation 43,6 %.

**Mécanisme.** Nouveau levier `tour_prog` : il multiplie la seule part du tourisme dans les exportations de services (`theta_tour` = 0,42, soit 7,6 Md sur 18,2 Md en 2024). L'ancien levier `tour_add` multipliait tous les services ; il ne sert plus que pour les chocs. L'intensité (`_T_TOUR` = 0,486, soit +49 % par rapport à la référence en 2036) est calée pour atteindre ×3 dans la variante centrale. 30 % du gain (`tour_infra`, à partir de 2030) dépend du bloc « infrastructures » (transports publics, eau) : sans ce bloc, ce gain disparaît, ce qui attribue correctement les contributions. Les hôtels rouverts par la holding sont passés du bloc « finance » au bloc « tourisme », avec environ 15 Md TND d'investissement hôtelier de 2027 à 2035 (investissement public pour la holding, investissement étranger pour les nouveaux lits). Nouvelle sortie `BDP["tourisme"]` et deux indicateurs dans les simulateurs (recettes en dinars courants et en devises).

**Effet du bloc tourisme en 2036 (programme central, avec et sans ce bloc).** Recettes +12,0 Md TND, PIB réel +4,3 %, chômage −1,5 point. Solde des services +10,2 Md, mais importations de biens +11,9 Md (produits industriels −8,0 Md, énergie −1,9 Md) : solde courant −1,9 Md, −0,1 point de PIB ; −0,2 point en moyenne 2027-2036. Sans l'investissement hôtelier, l'effet des seules recettes est de +0,1 point.

**Pourquoi.** Dans le modèle, les ménages dépensent la totalité du revenu supplémentaire : consommation +16,8 Md pour un revenu disponible +16,7 Md. Les entreprises investissent davantage, financées par le crédit (+14,9 Md d'encours). Environ 55 % de la demande finale de produits industriels est importée. L'État encaisse 9,5 Md d'impôts en plus et dépense 5,0 Md de plus : son solde s'améliore de 4,5 Md. C'est la logique de Keen et de Minsky : une hausse des recettes extérieures nourrit un cycle de crédit et d'importations, et non une épargne. La propension marginale à consommer proche de 1 est sans doute forte pour un revenu touristique, et c'est une limite connue du modèle.

**Résultats du programme.** Croissance 3,65 % (centrale), 2,35 % (prudente), 4,39 % (succès) ; chômage 2036 7,9 %, 11,2 %, 6,5 % ; dette 2036 86,0 %, 96,6 %, 77,3 % ; solde courant moyen −6,1 %, −3,8 %, −7,5 %. La référence est inchangée.

## 38. Module régional, fonds de péréquation et onglet Crises jusqu'en 2036 (décembre 2026)

**Pourquoi.** Jusqu'ici, chaque région gardait son niveau de dépense de 2021 et suivait la croissance nationale. Aucune réforme ne pouvait réduire l'écart entre régions.

**Module régional** (`distribution.regions`, `regionsModele` en JavaScript ; satellite sans effet sur les comptes nationaux) :
- *Localisation des branches* (`REG_W`) : parts régionales de la valeur ajoutée de chaque branche (agriculture au Nord-Ouest et au Centre-Ouest, industrie au Sahel, à Tunis et au Nord-Est, pétrole au Sud-Est, phosphate à Gafsa, services à Tunis). Ce sont des hypothèses fondées sur l'emploi par gouvernorat, car l'INS ne publie pas de PIB régional par branche. Seule la croissance réelle est répartie, pas l'inflation.
- *Part locale du revenu* (`REG_LAMBDA`) : 0,8 dans l'agriculture, 0,7 dans le BTP, 0,6 dans les services, 0,5 dans l'industrie, 0,3 dans l'énergie et les mines, 0,1 dans le pétrole (rentes de l'ETAP, de la CPG et de l'État).
- *Localisation des projets du programme* (`REG_K`, bloc `regions`, `reg_loc` de 0,1 en 2027 à 1 en 2034) : les activités nouvelles vont vers les sites des projets (ports secs de Kairouan et de Sidi Bouzid, clusters, Enfidha, Bizerte, Zarzis et la Libye, Chaâl, Plan Sud, pâturages du Centre, tourisme du Sahel et de Jerba, renouvelables du Sud).
- *Déconcentration* (`reg_deconc`, jusqu'à 0,3) : la part régionale de la masse salariale publique (40 % à Tunis) comble 30 % de son écart à la population.
- *Fonds de péréquation* (`pereq`, `PEREQ_PROGRAMME` = 1 % du PIB, 0,5 % en 2027) : prélevé sur chaque région au prorata de son revenu, reversé au prorata de la pauvreté (population × taux de 2021). La somme des transferts est nulle. Les flux nets sont donc plus petits que le fonds : en 2036, 0,9 Md TND pour le Centre-Ouest et 0,2 Md pour le Nord-Ouest ; le Grand Tunis verse 1,1 Md net.
- Curseur « Régions » dans les simulateurs (écart au fonds, de −1 à +4 points de PIB, dès 2027). Le tableau des régions (onglet Inégalités) affiche la dépense par personne (Grand Tunis = 100) et la péréquation nette.

**Résultats 2036 (pauvreté, %)** : Centre-Ouest 39,8 en 2024 → 33,9 en référence, 17,8 avec le programme (19,0 sans péréquation, 22,9 sans le module régional) ; Sud-Est 25,6 → 25,8 / 11,1 ; Nord-Ouest 24,7 → 21,7 / 11,8 ; Sud-Ouest 20,2 → 19,0 / 8,0 ; Grand Tunis 5,6 → 7,1 / 4,8. Dépense par personne du Centre-Ouest : 53 % de celle du Grand Tunis en 2024, 62 % en référence en 2036, 77 % avec le programme. Chaque point de PIB de péréquation en plus fait baisser la pauvreté du Centre-Ouest d'environ 1 point (curseur à +3 : 14,7 %). La croissance nationale ne change pas. En référence, la hausse des prix agricoles et le déclin du pétrole modifient déjà la carte : le Centre-Ouest s'améliore, le Sud-Est stagne.

**Limites.** Populations régionales fixes (pas de migrations internes) ; parts régionales estimées ; calcul sur les 7 régions statistiques de l'INS (Bizerte reste dans le Nord-Est) et non sur les 6 régions du programme.

**Onglet Crises.** Il n'existait que dans la variante 2031 ; il est désormais aussi dans le simulateur principal, jusqu'en 2036 : carte des vulnérabilités, diagrammes de phase, profils de Minsky, simulations aléatoires (probabilités de crise 2027-2029 et 2027-2036) et règles de prévention. En référence, 200 tirages donnent 57 % de probabilité d'au moins une récession sur 2027-2036, et aucune crise de change, bancaire ou souveraine.

## 39. Migrations internes, pression urbaine, productivité et prix (décembre 2026)

**Règle de correspondance entre attractivité et population** (`distribution.regions`, `regionsModele`) : chaque trimestre, la part de population de chaque région varie de `MIG_MU` × part × (attractivité − moyenne). L'attractivité est le log du niveau de vie relatif (dépense par habitant), moins `MIG_THETA` × log de la population relative à 2024 (encombrement). Les migrations sont à somme nulle. `MIG_MU` = 0,018 par an est calé sur la croissance du Grand Tunis (environ +0,1 point de part par an). Le revenu d'une région ne suit qu'à moitié ses nouveaux habitants (`MIG_ETA` = 0,5) : l'arrivée de migrants dilue le revenu par habitant, et leur départ le relève. Les taux de pauvreté nationaux sont agrégés avec les populations du moment.

**Pression urbaine** : moyenne pondérée des log-populations relatives (`REG_CONG` : Grand Tunis 1 ; Centre-Est 0,7 ; Nord-Est 0,5 ; Sud-Est 0,3 ; autres 0,2), diminuée de la capacité ajoutée par le réseau de transport du programme (`cong_cap` = 0,03 × indice logistique). Elle rétroagit sur le modèle central à la période suivante :
- productivité de l'industrie, du BTP et des services × (1 − 0,3 × variation de la pression) (`cong_ka`) ;
- loyers de marché × (1 + pression) (`cong_kl`).

Ce sont des hypothèses : 10 % de population en plus dans les régions encombrées font baisser la productivité de 3 % et monter les loyers de 10 %.

**Résultats 2036.**

| | Référence | Programme |
|---|---|---|
| Part du Grand Tunis (24,4 % en 2024) | 25,4 % | 25,1 % |
| Part du Centre-Ouest (12,9 % en 2024) | 12,1 % | 12,2 % |
| Pression urbaine brute | +1,8 % | +1,3 % |
| Pression urbaine nette du réseau de transport | +1,8 % | −1,7 % |
| Loyers, par rapport à un modèle sans cet effet | +2,2 % | −1,8 % |
| Indice des prix | +0,6 % | −0,2 % |
| PIB | 0 | +0,1 % |

Le programme ralentit la concentration sur Tunis sans l'inverser : il faudrait que le niveau de vie de l'intérieur rejoigne celui de Tunis. Même une péréquation de 4 % du PIB ne fait que ramener la part du Grand Tunis à 24,9 %. Le gain de productivité (environ +0,5 % dans l'industrie, le BTP et les services) se traduit peu en PIB, car la production du modèle suit la demande. Il réduit surtout les coûts et les loyers.

**Test 2015-2024** : inchangé (perte proche de 47, 3 critères sur 4 ; inflation 2022 simulée à 8,0 %).

## 40. Fonds régionaux de développement : capital des entreprises publiques aux régions (décembre 2026)

**Mesure.** La part de l'État dans les pôles productifs (CPG, GCT, STIR, El Fouladh, part de l'ETAP) est transférée à des fonds régionaux de développement. La répartition se fait au prorata de la localisation de la valeur ajoutée (`REG_EP`) : CPG 100 % au Sud-Ouest ; GCT, STIR et El Fouladh 35 % au Nord-Est, 35 % au Sud-Est, 15 % au Centre-Est, 15 % au Sud-Ouest ; ETAP 70 % au Sud-Est, 20 % au Sud-Ouest, 10 % au Centre-Est. Les fonds reçoivent les dividendes publics de ces entreprises (période précédente) et les investissent dans leur région. L'État perd ces recettes : l'investissement public augmente d'autant et le déficit aussi (`FUND`, `fonds_reg`, `fonds_br`).

**Les entreprises de réseau restent à l'État** (ports, Tunisair, Tunisie Télécom, SNCFT, STEG). Au prorata de leur valeur ajoutée, elles reviendraient surtout au Grand Tunis, car il y produit 60 % de leur valeur. Un premier essai montrait que la règle étendue à toutes les entreprises publiques donnait +0,8 Md net au Grand Tunis en 2036 et −0,5 Md au Centre-Ouest.

**Programme** : 100 % dès 2027 (`FONDS_REG_PROGRAMME`). Curseur « Capital public des pôles productifs transféré aux fonds régionaux » dans le groupe « Régions » (écart de −100 à +100 points).

**Effets en 2036 (programme avec et sans les fonds).**
- Investissement des fonds : 0,8 Md TND en 2028, 1,3 Md en 2032, 1,6 Md en 2036.
- Investissement net reçu au-delà de la part nationale : Sud-Ouest +0,40 Md, Sud-Est +0,30 Md ; les autres régions reçoivent un peu moins qu'avec un investissement public national.
- Pauvreté : Sud-Ouest 7,7 → 7,0 % ; Sud-Est 10,6 → 10,4 % ; Centre-Ouest 16,5 → 16,2 % (effet de la croissance nationale).
- Croissance +0,06 point par an, chômage −0,2 point, dette publique inchangée (la croissance compense la perte de dividendes), inflation +0,4 point.

Le Centre-Ouest et le Nord-Ouest n'ont pas de grande entreprise publique productive. Ils ne profitent de la mesure que par la croissance nationale. Une part solidaire, répartie selon la pauvreté comme la péréquation, est une variante possible.

**Programme d'ensemble** : croissance 3,72 % (centrale), 2,38 % (prudente), 4,50 % (succès) ; chômage 2036 7,7 %, 11,2 %, 5,9 % ; dette 2036 86,2 %, 96,8 %, 79,3 %. La productivité du capital public des fonds n'est pas comptée (hypothèse prudente).

## 41. Pôle agroalimentaire céréalier du Nord-Ouest (décembre 2026)

**Mesure** (bloc `pole_agro_no`, thème 3). C'est un pôle centré sur les céréales du Nord-Ouest : blé dur, orge, triticale, maïs et fourrages irrigués. Il fabrique des pâtes et du couscous, des aliments du bétail et des produits laitiers. Les importations de céréales représentaient 2,62 Mt et 2,28 Md TND en 2024 (Office des céréales), et le maïs fait environ 65 % des aliments composés.

**Leviers :**
- capacité agricole +1,5 % en 2035 et productivité agricole +0,1 point par an (rendements, cheptel laitier) ;
- exportations industrielles +0,4 % (pâtes, couscous, produits laitiers vers la Libye et l'Afrique) ;
- investissement public de 0,05 à 0,1 % du PIB par an de 2027 à 2033 (silos, centres de collecte, usines d'aliments, laiteries ; capital détenu par le fonds régional du Nord-Ouest) et partenaires étrangers (`fdi_add` jusqu'à 0,1) ;
- localisation : jusqu'à 15 % de la croissance nouvelle de l'agriculture et 8 % de celle de l'industrie fixés dans le Nord-Ouest (`pole_no_A`, `pole_no_I`, appliqués à la clé régionale).

**Effets en 2036 (programme avec et sans le pôle).**
- Pauvreté du Nord-Ouest : 11,1 % → 10,3 % ; dépense par personne : 91 % → 94 % de celle du Grand Tunis.
- Population du Nord-Ouest : 9,91 % → 9,94 % (moins de départs).
- Croissance : +0,04 point par an (3,72 % → 3,76 %) ; dette : −0,2 point ; inflation inchangée.
- Chômage : à peu près neutre (−0,2 point en moyenne 2036, +0,1 point en fin d'année). Les gains de productivité agricole économisent du travail.
- Solde alimentaire : +0,2 Md TND, mais la balance des biens se dégrade (−0,9 Md) : les revenus en plus achètent des importations.
- Les autres régions perdent un peu de leur part dans la croissance agricole et industrielle (somme nulle).

**Programme d'ensemble** : croissance 3,76 % (centrale), 2,40 % (prudente), 4,56 % (succès) ; chômage 2036 7,8 %, 11,1 %, 5,8 % ; dette 2036 86,0 %, 96,7 %, 77,9 %.

## 42. Reconstruction libyenne : curseur d'intensité, quatre canaux, localisation au Sud-Est (décembre 2026)

**Avant** : le bloc « Zarzis et marché libyen » n'ajoutait que des exportations de biens et services (0,1 à 1,7 Md TND de 2024, de 2027 à 2036), soit +0,07 point de croissance.

**Maintenant** : une intensité (`libye_int`, 1 dans le programme ; fonction `libye`, `libyeModele` en JavaScript) multiplie quatre trajectoires (`lib_x`, `lib_btp`, `lib_rem`, `lib_fdi`) :
- exportations de biens et services : 0,1 à 1,7 Md TND (Zarzis, circuit formel ; 2,47 Md exportés en 2025) ;
- chantiers et ingénierie tunisiens en Libye (BTP, études, supervision), comptés en exportations de services : jusqu'à 0,8 Md en 2036 ;
- transferts des travailleurs tunisiens revenus en Libye : jusqu'à 0,5 Md par an ;
- investissements libyens en Tunisie : jusqu'à +0,1 sur le multiplicateur des IDE.

L'intensité 1 correspond à environ 3 Md TND par an en 2036, soit un peu plus de 1 % des besoins de reconstruction estimés à 135 milliards de dollars sur dix ans (hypothèse basse). Les estimations vont jusqu'à 570 milliards (CEPEX), et les entreprises tunisiennes ont été écartées de la reconstruction de l'Est au profit d'entreprises turques et égyptiennes. D'où un curseur de 0 à 4 (écart −1 à +3).

**Localisation régionale** : exportations et chantiers à 50 % au Sud-Est (Médenine, Zarzis, Ben Guerdane), 20 % au Centre-Est (Sfax), 15 % au Grand Tunis ; transferts selon l'origine des travailleurs (Sud-Est 40 %, Centre-Est 20 %, Centre-Ouest 15 %).

**Effets (programme central, 2036).**

| Intensité | Croissance | Dette | Pauvreté Sud-Est | Dépense Sud-Est (Tunis = 100) |
|---|---|---|---|---|
| 0 (sans Libye) | 3,69 % | 87,2 % | 10,5 % | 96 |
| 1 (programme) | 3,84 % | 85,8 % | 8,1 % | 101 |
| 2 | 3,95 % | 82,7 % | 6,9 % | 106 |
| 3 | 4,04 % | 80,5 % | 6,0 % | 111 |

Le solde courant ne s'améliore pas : les revenus en plus achètent des importations.

## 43. Curseur d'investissement privé imposé (décembre 2026)

**Mécanisme** (`inv_priv`, part du PIB ; 0 = fonction de Keen). Quand il est actif, l'investissement privé désiré de l'industrie, du BTP et des services n'est plus calculé par la fonction de Keen (rentabilité, utilisation des capacités, rationnement du crédit). Il est fixé à la part du PIB choisie, répartie entre les trois branches comme l'investissement désiré, et atteint en environ un an (`inv_priv_b` = 1, au lieu de 0,22). Le crédit bancaire finance ce qui dépasse l'autofinancement, sans rationnement. Le champ ne couvre ni les IDE, ni l'agriculture, ni l'énergie, ni les mines, ni le logement : environ 4,7 % du PIB en 2026, pour un investissement privé total d'environ 10,8 %. Nouvel indicateur `INV_priv`.

**Effets (2036 ; croissance et solde courant en moyenne 2027-2036).**

| Scénario | Imposé | Croissance | Investissement total | Chômage | Dette publique | Dette privée | Solde courant | Inflation |
|---|---|---|---|---|---|---|---|---|
| Référence | modèle (≈ 5 %) | 1,22 | 9,1 | 16,9 | 98,6 | 62 | −1,4 | 6,3 |
| Référence | 12 % | 2,05 | 16,4 | 13,7 | 90,8 | 90 | −5,4 | 10,1 |
| Programme | modèle (≈ 6 %) | 3,83 | 15,8 | 7,1 | 86,2 | 70 | −6,5 | 6,5 |
| Programme | 12 % | 4,23 | 21,6 | 9,3 | 71,9 | 98 | −9,0 | 9,5 |
| Programme | 16 % | 4,44 | 25,5 | 11,2 | 68,1 | 108 | −10,5 | 12,5 |

**Lecture.** Plus d'investissement privé relève la croissance et réduit la dette publique, mais il est financé à crédit et importe des équipements. Au-delà d'environ 10 % du PIB, l'économie surchauffe : l'inflation monte, la BCT relève ses taux, le déficit courant se creuse et la dette des entreprises dépasse 100 % du PIB, ce qui expose à une crise de type Minsky (onglet Crises). Le chômage remonte même, car l'inflation réduit les salaires réels et la consommation. C'est la contrainte de financement extérieur décrite plus haut : investir davantage ne suffit pas sans exportations et épargne en face.

## 44. Consommation à revenu permanent et transformation structurelle (13 décembre 2026)

**1. Consommation des ménages.** Avant, les ménages consommaient une part fixe de leur revenu courant (0,88 pour les salariés, 0,77 pour les autres) ; avec l'effet de richesse, tout revenu nouveau finissait dépensé, et aucun gain extérieur ne pouvait améliorer la balance courante. Désormais (Friedman) : consommation cible = propension moyenne × revenu permanent + propension marginale × (revenu courant − revenu permanent) + effet de richesse.
- Propension marginale au revenu transitoire : 0,6 pour les salariés, 0,4 pour les autres ménages (`cons_mt`).
- Le revenu permanent suit l'inflation et une croissance tendancielle de 1,2 % par an (`cons_g`). Il intègre l'écart restant à 15 % par an (`cons_lp`), soit environ 6 à 7 ans. Seule la croissance au-delà de la tendance est d'abord épargnée.
- Test 2015-2024 : 4 critères sur 4 (contre 3) ; l'inflation 2022 passe à 8,3 % ; perte inchangée (47,2).
- Référence : croissance 1,35 % (contre 1,22), solde courant −1,7 %.

**2. Transformation structurelle** (bloc `transformation`, thème 8). Indice de 0 à 1 : rien avant 2029, puis montée en S jusqu'en 2036 (délai de la recherche, des formations et des grands équipements). Il est multiplié par les conditions présentes : réseau de transport 30 %, énergie (nucléaire 15 %, énergie et Bizerte 15 %), compétences et recherche 40 %. À plein (intensité 1) :
- exportations industrielles +30 % (gamme, qualité, nouvelles branches) (`tr_x`) ;
- exportations de services +15 % (`tr_xs`) ;
- parts importées des biens industriels achetés par les ménages, les entreprises (équipements) et l'État −15 % (intégration locale) (`tr_m`).

Calage : l'intensité 1 se situe entre le Maroc (≈ 0,5) et la Malaisie (≈ 2), selon le jugement que le potentiel de la Tunisie dépasse celui du Maroc sans atteindre celui de la Malaisie, faute d'un pôle voisin comme Singapour. Curseur « Transformation structurelle : intensité » (0 à 2,5). Nouvel indicateur : solde des biens hors énergie.

**Effets (programme central).**

| Intensité | Croissance | Chômage 2036 | Dette 2036 | Solde courant 2031 → 2036 | Biens hors énergie 2036 |
|---|---|---|---|---|---|
| 0 | 3,64 % | 7,4 % | 89,2 % | −6,5 → −5,0 % | −8,6 % |
| 0,5 (Maroc) | 4,13 % | 5,9 % | 81,6 % | −6,3 → −3,9 % | −6,6 % |
| 1 (programme) | 4,60 % | 4,4 % | 73,5 % | −6,1 → −3,1 % | −5,1 % |
| 2 (Malaisie) | 5,37 % | 3,7 % | 59,6 % | −5,6 → −1,0 % | −2,1 % |

La courbe en J apparaît : le déficit courant se creuse jusqu'au début des années 2030 (équipements importés), puis se résorbe à mesure que les nouvelles activités exportent et que la part locale monte.

**Effet extérieur des blocs avec la nouvelle consommation** (2036, en points de PIB) : tourisme +0,13 ; Libye +0,03 ; pôle du Nord-Ouest −0,11. Ces blocs restent surtout des moteurs de croissance et d'emploi ; l'équilibre extérieur vient de la transformation structurelle.

**Programme d'ensemble** : croissance 4,60 % (centrale), 2,72 % (prudente), 5,69 % (succès) ; chômage 2036 4,4 %, 8,8 %, 4,0 % ; dette 2036 73,5 %, 92,6 %, 61,4 % ; solde courant moyen −5,1 %, −3,6 %, −6,0 %.

**Limites.** Le modèle n'a pas de plafond de main-d'œuvre : un chômage de 4 % suppose une offre de travail qualifié suffisante, ce qui demande de retenir les diplômés et de former vite. Les paramètres de la transformation sont des jugements calés sur des expériences étrangères, à tester par une analyse de sensibilité.

## 45. Onglet Réconciliation (décembre 2026)

Nouvel onglet des simulateurs, qui rend visible la cohérence stock-flux du modèle (calcul dans `moteur.js`, champs `BIL`, `NLS`, `VER` de chaque trimestre) :

1. **Matrice des bilans** à la fin de l'année choisie, en Md TND courants : quatorze instruments financiers en lignes, sept secteurs en colonnes (ménages salariés, autres ménages, entreprises, banques, État, BCT, reste du monde), actif +, passif −.
   - Chaque ligne financière vérifie actifs − passifs = 0.
   - Chaque colonne donne le patrimoine financier net du secteur, puis son patrimoine net avec le capital productif et les terrains.
   - Le patrimoine net des banques égale leurs fonds propres, et celui de la BCT sa valeur nette suivie par les flux.
   - La somme des patrimoines financiers nets est nulle, et la richesse nette du pays égale son capital et ses terrains moins sa dette nette envers le reste du monde.
2. **Capacités et besoins de financement** par secteur et par année ; leur somme est nulle.
3. **Contrôles d'identité** par année (écart maximal sur les quatre trimestres) : somme des capacités de financement nulle, PIB par les dépenses = PIB par les revenus, valeur nette de la BCT (stock = flux), épargne = investissement. Les écarts sont de l'ordre de 10⁻¹¹ à 10⁻⁹ Md TND, c'est-à-dire des arrondis de calcul.

Lecture utile : la ligne « Refinancement net de la BCT aux banques » devient négative pour la BCT dans plusieurs scénarios, car le financement du Trésor par la BCT laisse un excédent de liquidité que les banques placent chez elle.

## 46. Onglet Gouvernement (décembre 2026)

Nouvel onglet des simulateurs, qui présente les comptes de l'État du scénario composé (champ `GOV` de chaque trimestre dans `moteur.js` ; flux annuels = moyenne des quatre trimestres).

**Trois histogrammes empilés, au format de la décomposition de l'inflation de Kalecki** (en % du PIB) : un bloc par poste, positifs au-dessus de zéro, négatifs en dessous, et un point noir pour le total de l'année.
1. *Recettes* (9 postes) : TVA, droits de douane, impôt sur le revenu, cotisations sociales, impôt sur les sociétés et les banques, bénéfices de la BCT, dividendes des entreprises et banques publiques, excédent sur les prix de l'énergie, autres recettes.
2. *Dépenses* (8 postes) : salaires de la fonction publique, achats de biens et services, transferts et aides sociales, prestations des caisses sociales, subventions, intérêts de la dette, investissement public (dont eau), recapitalisations et garanties.
3. *Financement du déficit* (6 sources) : BCT, ménages et non-banques, banques, emprunts extérieurs de marché nets, prêts concessionnels, financement exceptionnel ; le point noir est le déficit.

**Tableau de réconciliation** (Md TND), année par année :
- recettes poste par poste, total, écart (= 0) ;
- dépenses poste par poste, total, écart (= 0) ;
- solde budgétaire, financement par source, écart solde + financement (= 0) ;
- dette en début d'année + financement + effet de change et autres (résidu) = dette en fin d'année, puis en % du PIB.

Le résidu de la dette, environ 2 à 4 Md TND par an en référence, est surtout la réévaluation de la dette en devises quand le dinar se déprécie. Le ratio de dette du tableau rapporte la dette de fin d'année au PIB moyen de l'année, d'où un écart de 1 à 2 points avec l'indicateur de dette du tableau croisé.

## 47. Scénarios de choc réactivés : double choc climatique et énergétique, avec ou sans FMI (décembre 2026)

- `choc` : « Double choc climatique et énergétique » : sécheresse de deux ans (pluies −20 % en 2026-2027, puis −0,8 % par an), prix du gaz ×1,7 en 2026-2027 puis ×1,4, inflation alimentaire mondiale +2,5 points par an de 2026 à 2035.
- `choc_fmi` (nouveau) : le même choc, plus un programme avec le FMI et les bailleurs : prêts concessionnels de 1,5 % du PIB par an de 2027 à 2029 et réforme des tarifs de l'énergie (+7 % par an à partir de 2027).
- `double` (monétaire et énergétique) reste disponible.

Les deux scénarios figurent dans les menus des deux simulateurs, avec parité Python-JavaScript.

**Effets par rapport à la référence.**

| | Double choc 2027 | Double choc 2036 | Choc + FMI 2028 | Choc + FMI 2036 |
|---|---|---|---|---|
| PIB réel | −3,9 % | −1,2 % | −2,1 % | −1,9 % |
| Inflation | 11,6 % (réf 7,9) | 8,9 % (réf 6,5) | 11,2 % (réf 8,4 ; 12,4 sans FMI) | 9,3 % |
| Chômage | 18,9 % (réf 16,7) | 16,9 % | 18,3 % | 17,0 % |
| Solde courant | −4,8 % du PIB (−6,2 % en 2026) | | | −2,1 % (−3,3 % sans FMI) |
| Réserves | | | 3,7 mois (3,4 sans FMI) | |
| Dette publique | 98,1 % (réf 92,7) | | | 97,0 % (95,3 % sans FMI) |
| Pauvreté | | 19,6 % (réf 16,3) | | |

Le programme FMI stabilise l'extérieur (réserves, solde courant) et freine l'inflation en 2028-2030. En contrepartie, la hausse continue des tarifs de l'énergie pèse sur l'activité (PIB −1,9 % en 2036 contre −1,2 % sans FMI) et relance l'inflation en fin de période ; les prêts ajoutent 1,7 point de dette. La croissance moyenne 2027-2036 paraît plus élevée qu'en référence (1,53 % contre 1,35 %) uniquement parce qu'elle part d'un point bas.

## Sources des estimations et des comptes publics/privés

- Banque mondiale, World Development Indicators (API) : NE.GDI.FTOT.ZS, NE.GDI.FPRV.ZS, NY.GDP.MKTP.CN, NY.GDP.MKTP.KD.ZG, SL.UEM.TOTL.ZS, FP.CPI.TOTL.ZG, FS.AST.PRVT.GD.ZS, SL.TLF.TOTL.IN, NY.GNS.ICTR.ZS.
- Penn World Table 11.0, part du travail (FRED, LABSHPTNA156NRUG).
- FMI, Tunisie, consultation au titre de l'article IV 2021 (rapport pays 21/44) : entreprises publiques.
- Banque mondiale, Bulletin de conjoncture Tunisie, automne 2025.
- INS, comptes des secteurs institutionnels (rapportés par Managers.tn, « Qui investit en Tunisie ? »).
- BERD, stratégie pays Tunisie 2026-2031.
- INS, notes sur l'enquête emploi (ENPE) T1 et T2 2024 ; RGPH 2024 (taux d'activité et d'emploi par sexe).
- OIT, estimations modélisées 2019 (emploi féminin par secteur, statut dans l'emploi).
- INS, commerce extérieur 2024 ; BCT, rapport annuel 2024 (balance des paiements).
- BCT, billets et monnaies en circulation (fin 2024, fin 2025, août 2026), rapportés par La Presse/AllAfrica et Business News ; statistiques de télécompensation des chèques (S1 2026).
- Ilboursa, « La réforme du chèque en Tunisie a-t-elle détruit le crédit fournisseur ? » (sept. 2026) ; Mondafrique (fév. 2025, estimation de l'association ALERT) ; Ecotous (oct. 2025).
- Ilboursa (avril 2025 et bilan 2025 des deux scandales) ; Universnews ; Olive Oil Times (oct. 2025) ; Entreprises Magazine et WMC (affaire TSI) ; Managers (états financiers 2024 et 2025 de BH Bank) ; Kapitalis/ONAGRI (exportations d'huile d'olive 2024/25).
- BVMT, bilans annuels 2024 et 2025 et indicateurs 2026 (Webmanagercenter, La Presse, L'Économiste maghrébin, Business News, Tunisie Numérique, AllAfrica) ; Trading Economics (TUNINDEX au 2 décembre 2026) ; CEIC (PER 2007-2024) ; Sika Finance (marché primaire 2021-2025).
- Libye : échanges 2025 (Webmanagercenter, août 2026) ; besoins de reconstruction (African Manager ; CEPEX via African Manager) ; exclusion de la reconstruction de l'Est (L'Économiste maghrébin, juillet 2024).
- Office des céréales (via L'Économiste maghrébin, 2026) : importations de céréales 2024 ; Diwan FM via AllAfrica (août 2025) : part du maïs dans les aliments composés.
- BCT, recettes touristiques 2024-2025 (Webdo, L'Économiste maghrébin, janvier 2026) ; ministère du Tourisme, capacité exploitée et taux d'occupation 2025 (Tunisie Numérique) ; Maroc, recettes touristiques 2005-2007 (L'Écho touristique, TourMaG).
- BCT, rapport annuel sur la supervision bancaire 2024 (créances classées : 14,5 % de l'ensemble, 19,9 % pour les entreprises privées), rapporté par La Presse, L'Économiste maghrébin et Webmanagercenter (novembre 2025).

## 48. Autres recettes de l'État, décomposées sur le budget 2025

L'ancien poste « Autres recettes » (environ 11 Md TND en 2027) était un forfait calé sur le déficit 2024. Il est maintenant décomposé selon l'exécution du budget 2025 (ministère des Finances) :

| Poste | Base | Taux | 2025 modèle | 2025 budget |
|---|---|---|---|---|
| Droits de consommation (hors douane) | consommation des ménages | 1,8 % | 2,2 Md | 4,24 Md, dont ≈ 2,04 perçus à l'importation et comptés dans les droits du modèle |
| Autres impôts indirects (enregistrement, timbre, produits pétroliers, taxes diverses) | PIB | 4,06 % | 7,0 Md | 7,08 Md |
| Autres impôts directs | PIB | 0,79 % | 1,4 Md | ≈ 1,38 Md |
| Écart de calage | PIB | −0,55 % (calculé) | −1,0 Md | — |
| Mesures de consolidation | PIB × (dette − 90 %) × 0,30 | — | 0,1 Md | — |

Le poste « Droits de douane » devient « Droits et taxes à l'importation » (5 % des importations : droits de douane 2,28 Md et droits de consommation à l'importation). L'écart de calage est le résidu qui reproduit le déficit 2024 : −0,55 % du PIB, soit le petit solde que le modèle ne sait pas attribuer. Tous ces postes restent prélevés sur les ménages ; les comptes, la parité Python–JavaScript et le test 2015-2024 sont inchangés (perte 47,2 ; écart comptable 1e-9).

## 49. Corrections du tableau de réconciliation (décembre 2026)

Un audit des bilans a fait apparaître quatre incohérences, corrigées dans les deux moteurs (parité vérifiée) :

1. **Consommation des ménages modestes et informels (H2).** Leur consommation était fixée à 43,7 % de la consommation totale alors que leur revenu en représente environ la moitié : ils épargnaient 22 % de leur revenu (7,5 % du PIB par an) et leurs dépôts passaient de 14 à 260 Md en 2036, pendant que ceux des salariés baissaient. Désormais H2 consomme 95 % de son revenu disponible en 2024 (`c_h2`), les salariés le reste de la consommation observée ; la part de H2 dans la consommation devient 53 %. Capacités de financement 2024 : salariés +4,5 % du PIB, H2 +1,3 %.
2. **Logements.** Stock de logements des deux groupes de ménages, accumulé à partir de leur investissement logement (dépréciation 2 %/an, stock initial 1,5 × PIB 2024 au coût de remplacement, réparti comme l'investissement 2024).
3. **Équipements publics.** Stock accumulé à partir de l'investissement public, du dessalement et de l'irrigation (dépréciation 3 %/an, stock initial 0,8 × PIB). Ces deux stocks n'entrent dans aucun comportement : ils complètent les bilans.
4. **Fonds propres des banques.** Le bénéfice net des banques est calé sur 2024 (1 576 MD, BCT) par des commissions payées par les ménages salariés (`fee_b`, 0,76 % des crédits, calé sur une simulation de l'année 2024) ; taux de distribution 48,4 % (2024) ; les dividendes sont réduits à zéro à mesure que le ratio fonds propres / crédits descend de son niveau de 2024 (11 %) vers la cible de 9,5 %. Le test 2015-2024 n'utilise pas ce calage (`benef_b0=None`).

Effets (référence / variante centrale) : croissance 1,56 % / 4,54 % ; chômage 2036 15,1 % / 6,7 % ; dette 2036 91,3 % / 67,9 % ; inflation moyenne 7,5 % / 6,4 %. Test 2015-2024 : 4 critères sur 4, perte 44,8.

Reste à traiter : dans la variante centrale, la marge d'intérêt des banques se comprime après 2032 (écart de taux lié au service de la dette, dépôts plus rapides que les crédits) et le ratio fonds propres / crédits tombe à 6 % en 2036 ; l'excédent de liquidité placé par les banques à la BCT (85 Md en 2036 dans la référence) vient du financement direct de l'État par la BCT (il disparaît dans le scénario sans ce financement).

## 50. Fragilité des banques quand les taux baissent : alerte, sans règle correctrice (décembre 2026)

Une règle par laquelle les banques relèveraient leurs marges quand leurs fonds propres baissent a été essayée puis écartée : elle dégradait le test 2015-2024 (deux critères dépassés), et des banques tunisiennes sous-capitalisées continuent de fonctionner sans relever leurs marges. Le modèle laisse donc la marge se comprimer et rend le risque visible :

- onglet Crises : nouvelle famille d'alertes « Rentabilité des banques (baisse des taux) » : marge entre taux des crédits et taux des dépôts (orange sous 2 points, rouge sous 1 point) et rentabilité des fonds propres (orange sous 5 %, rouge sous 0) ; elle entre dans l'indice de vulnérabilité ;
- indicateurs « Monnaie et banques » : marge, bénéfice net, rentabilité des fonds propres, recapitalisation publique.

Dans la variante centrale, la marge tombe de 2,8 points (2024) à 1,2 point en 2036, la rentabilité devient négative après 2035 et le ratio fonds propres / crédits passe de 11,6 % à 5,9 % : la baisse des taux et l'abondance de dépôts qui accompagnent le programme font naître un risque systémique bancaire, qui appelle des mesures (coussins de fonds propres, plancher de marge, recapitalisation programmée). La variante succès est plus exposée encore (rentabilité −60 % en 2036). Résultats et test 2015-2024 : ceux de la section 49 (4 critères sur 4, perte 44,8).

## 51. Banques et financement de l'État : trois mesures du programme (décembre 2026)

Neuvième thème du programme, dès 2027, dans les trois variantes (`BANQUES_PROGRAMME`, retirables avec `sans=("banques_div",)`, `("banques_recap",)`, `("banques_bct",)`) :

2. **Dividendes plafonnés** à 35 % du bénéfice (règle de la BCT pour l'exercice 2024), en plus de la mise en réserve automatique quand le ratio baisse (section 49). Curseur « Dividendes des banques : plafond ».
3. **Recapitalisation programmée des banques publiques** (STB, BNA, BH : 38 % du secteur) : l'État apporte chaque année la moitié de leur part de l'écart à un ratio fonds propres / crédits de 10 % ; dépense publique comptée avec les garanties aux banques. Curseur « Recapitalisation programmée ». Variante centrale : 3,9 Md de 2032 à 2036.
4. **Fin du financement direct du Trésor par la BCT** : moitié en 2027, rien ensuite ; le Trésor emprunte aux banques et au marché, ce qui absorbe l'excès de liquidité et rémunère les banques au taux des titres. Curseur existant « Financement direct par la BCT ».

Effets (variante centrale, mesure seule / les trois) : croissance 4,54 % → 4,55 / 4,66 / 4,69 / **4,78 %** ; chômage 2036 6,7 % → **5,8 %** ; dette 2036 67,9 % → **65,0 %** ; inflation moyenne 6,4 % → 6,9 % ; ratio fonds propres / crédits 2036 5,9 % → **8,0 %** ; rentabilité des fonds propres −5 % → +5 %. Le plafond des dividendes seul n'apporte presque rien : la mise en réserve automatique coupe déjà les dividendes quand le ratio baisse.

Limite : ces mesures n'agissent pas sur la cause, la compression de la marge entre taux des crédits et des dépôts (1,4 point en 2036). Le ratio reste sous la cible de 9,5 % après 2033 et la variante succès reste exposée (rentabilité −42 % en 2036, ratio 6,3 %) : l'alerte de l'onglet Crises reste allumée. Test 2015-2024 inchangé (mesures après 2027) : 4 critères sur 4, perte 44,8.

## 52. Production et revenu : deux lectures du PIB (onglet Réconciliation)

Deux histogrammes empilés (Md TND courants, moyenne de l'année) et un tableau :

- **Production (P)** : valeur ajoutée de chaque branche au prix de marché, marges commerciales comprises (agriculture et pêche, industrie, énergie, BTP, services marchands avec les banques, pétrole brut et mines), administrations publiques (masse salariale), contrebande et change parallèle, impôts nets sur les produits (TVA perçue et éludée, droits, moins la subvention de l'énergie).
- **Revenu (Y)** : salaires et cotisations du privé formel (banques comprises), salaires publics, revenu mixte de l'informel (valeur ajoutée informelle, TVA éludée, marge de contrebande, prime du change parallèle), excédent brut des entreprises formelles (avant intérêts, impôts et amortissement), impôts nets sur les produits (TVA perçue et droits moins la subvention).

Le tableau vérifie P − Y = 0 et P − PIB (dépenses) = 0 et donne les parts des salaires, de l'informel et de l'excédent des entreprises. Référence : salaires 39,8 % du PIB en 2024 et 36,0 % en 2036, informel 29,0 % puis 30,0 %, excédent des entreprises 25,0 % puis 27,7 %. Sortie `PY` du moteur JavaScript (affichage seulement : pas d'effet sur les résultats).

## 53. Prix agricole plafonné et agriculture au prix des producteurs (décembre 2026)

Constat : dans le double choc climatique et énergétique, la valeur ajoutée agricole était multipliée par 6 de 2026 à 2036 alors que le volume baisse de 21 %. Causes : la prime de pénurie des filières encadrées (jusqu'à +78 %) s'appliquait au prix de toute l'agriculture et s'auto-entretenait ; les marges des importateurs de produits agricoles étaient comptées dans l'agriculture.

Corrections :
1. **Plafond du prix agricole** à 1,5 fois la parité d'importation droits compris (`pA_plaf`) : au-delà, les importations prennent le relais. Le test 2015-2024 reste à 4 critères sur 4 (perte 44,8 ; dette 2024 −3,9 points).
2. **Agriculture au prix des producteurs** (onglet Réconciliation) : la prime de pénurie (prix au-dessus du prix cible hors pénurie) et les marges sur importations agricoles passent à la ligne « Commerce : pénuries, contrebande, change parallèle, importations agricoles ».

Valeur ajoutée agricole 2026 → 2036 : référence 20,3 → 33,2 Md (×1,6, prix ×2,1) ; double choc 20,2 → 43,9 Md (×2,2, prix ×2,8 : baisse réelle) ; programme central ×2,0. La rente de pénurie et de commerce atteint 33 Md en 2036 dans la référence et 58 Md dans le double choc.

Résultats : référence 1,47 % de croissance, chômage 2036 15,6 %, dette 93,3 %, inflation 7,0 % ; programme central 4,75 %, 5,4 %, 68,2 %, 6,3 % ; prudente 2,89 % ; succès 5,78 %.

## 54. Marché du travail : chômage frictionnel et vitesse de formalisation (décembre 2026)

Constat : dans la variante succès, le chômage tombait à 0 % en 2035 puis remontait à 8,2 % en 2036, pendant que l'emploi informel passait de 26 % à 7 % en un an. L'emploi n'était limité que par la demande, et la formalisation n'avait pas de vitesse maximale.

Corrections (Python et JavaScript) :
1. **Chômage frictionnel** `u_min = 4 %` : quand la demande de travail dépasse la population active disponible, l'excès est pris sur l'emploi informel (les travailleurs informels sont attirés par l'emploi formel ; la production informelle se fait avec moins de travailleurs, mieux rémunérés).
2. **Vitesse de formalisation** `sig_vmax` : la part informelle d'une branche baisse d'au plus 2,5 points par an. La rareté de main-d'œuvre peut ajouter une baisse de la part informelle de l'emploi total (3 à 4 points par an au plus dans la variante succès).

Chômage / emploi informel en 2036 : référence 15,6 % / 42,2 % ; centrale 4,0 % / 26,5 % ; succès 4,0 % / 21,2 % ; prudente 7,8 % / 37,5 %. Résultats : centrale 4,74 % de croissance, dette 72,0 %, inflation 6,1 % ; succès 5,89 %, dette 61,5 % ; prudente 2,89 %. Test 2015-2024 inchangé : 4 critères sur 4, perte 44,8.

## 55. Données sur le logement mises à jour (décembre 2026)

Sources : INS (RGPH 2024, Flash Logements, septembre 2025 ; indice des prix de l'immobilier, T4 2025), BCT (crédits aux particuliers, fin 2024, fin 2025 et septembre 2026), Mubawab (bilan 2025).

| Donnée | Valeur | Usage dans le modèle |
|---|---|---|
| Parc de logements 2024 | 4,27 millions (occupés 80,7 %, secondaires ou TRE 0,38 million, vacants 0,42 million) ; 3,29 millions en 2014 | contrôle du stock : 1,5 × PIB ≈ 60 000 TND par logement (coût de remplacement hors terrain) ; 97 600 logements nouveaux par an pour 5,1 Md d'investissement ≈ 52 000 TND par logement neuf |
| Propriétaires / locataires | 75 % / 17,9 % (620 000 ménages) | documentation |
| Crédit à l'acquisition de logements | 13,523 Md fin 2024 ; 13,325 Md fin 2025 (−1,5 %, premier recul depuis 2011) ; 13,2 Md fin septembre 2026 | encours initial `Mort` (au lieu du solde 13,57) ; croissance initiale `mort_g0` = −1,5 % (au lieu de +1 %) |
| Crédit à l'amélioration de l'habitat | 10,95 Md fin 2024 ; 11,27 Md fin 2025 | compté avec le crédit à la consommation (il finance souvent des dépenses courantes) |
| Prix de l'immobilier bâti | +5,6 % sur un an au T4 2025 (terrains +3,9 %) ; Mubawab : prix +7 %, loyers +7,5 % | contrôle : le modèle donne +5,4 % pour le foncier et +6 % pour les loyers de marché en 2025 |

Le crédit à l'habitat du modèle baisse désormais en 2025 (13,52 → 13,29 Md ; observé : 13,33 Md), alors qu'il montait auparavant (13,85 Md fin 2025). Le test 2015-2024 ramène le crédit à l'habitat à l'échelle de 2014 : 4 critères sur 4, perte 44,7. Résultats : référence 1,48 % de croissance, dette 2036 93,1 % ; programme central 4,74 %, chômage 4,0 %, dette 71,9 %.

## 56. Valeur du parc de logements aux prix de marché (décembre 2026)

Remarque de l'utilisateur : les prix réels des logements neufs sont au moins le double ou le triple des ordres de grandeur retenus (52 000 à 60 000 TND par logement, qui étaient des coûts moyens de construction déduits de l'investissement logement des comptes nationaux, pas des prix).

Prix relevés (calcul sur l'ordinateur de l'utilisateur) :
- **Logement social neuf** (SNIT, Sidi Hassine et Ezzahrouni, 2025-2026 ; SPROLS, Mourouj 3, 2026) : 1 940 à 2 740 TND/m², médiane 2 270 ; prix médian 176 000 TND (S+1 de 44 m² à 117 000 TND, S+3 de 97 m² à 221 000 TND).
- **Ancien, annonces Tecnocasa** (revue n° 53, juillet 2024 ; 206 appartements du Grand Tunis, du Cap Bon, du Sahel et de Sfax) : médiane 2 800 TND/m² (quartiles 2 100 et 3 500) ; appartements de 60 à 110 m² : prix médian 230 000 TND ; quartiers populaires et intermédiaires : 1 840 TND/m², prix médian 215 000 TND.

Valeur du parc : 4,27 millions de logements × 100 m² (hypothèse) × 1 840 TND/m² en ville et 800 TND/m² en milieu rural (hypothèse) ≈ 666 Md, soit 3,9 fois le PIB 2024 (fourchette 3,35 à 4,86 selon les prix retenus), dont bâti 65 % et terrain 35 %.

Retenu : `kh0` = 2,55 (bâti, au lieu de 1,5) ; le stock de logements n'entre dans aucun comportement, le test 2015-2024 est inchangé (perte 44,7, 4 critères sur 4). Non retenu : relever aussi la valeur des terrains (`valeur_fonciere` de 0,8 à 1,53) ; elle entre dans l'effet de richesse sur la consommation et dégrade un peu le test (perte 45,4, 4 critères sur 4). Reste à traiter : l'investissement logement des comptes nationaux (environ 5 Md par an, 18 % de la FBCF selon l'OCDE) paraît faible au regard de ces prix et des 97 600 logements nouveaux par an entre 2014 et 2024.

## 57. Réforme foncière (programme, décembre 2026)

Nouveau bloc `fonciere` du programme (thème 10), dès 2027, dans les trois variantes ; curseur « Réforme foncière : part des logements titrés » ; indicateur « Logements titrés (part du parc) ».

Constat : environ 480 000 logements titrés sur 4,27 millions (11 %, Africa Housing Finance Yearbook 2024 et RGPH 2024, chiffre confirmé par l'utilisateur) ; 38 % des logements construits chaque année le sont sans permis ; l'administration ignore les ventes non enregistrées ; le crédit ne finance qu'environ 6 400 logements par an.

Programme : régularisation des constructions sans permis et des actes sous seing privé, immatriculation des lotissements publics, cadastre numérique ; part titrée portée à 53 % en 2036 ; coût 0,05 % du PIB par an de 2027 à 2032.

Effets par point de part titrée en plus (`tit_add`, hypothèses) : nouveaux crédits immobiliers × (1 + 2·tit_add) ; investissement logement des ménages × (1 + 0,3·tit_add) ; pertes sur créances (entreprises et habitat) × (1 − 0,6·tit_add), les garanties devenant réalisables ; marge de crédit − 1,2 point × tit_add ; autres impôts indirects (enregistrement, timbre) × (1 + 0,2·tit_add).

Variante centrale, avec / sans le bloc : crédit à l'habitat 44,9 / 26,6 Md en 2036 ; investissement logement 22,7 / 20,3 Md ; pertes sur créances 3,0 / 3,8 Md ; dette publique 2036 −1,3 point ; croissance +0,01 point. Ensemble du programme : centrale 4,75 %, dette 70,6 % ; prudente 2,91 % ; succès 5,94 %, dette 58,8 %. Référence et test 2015-2024 inchangés (perte 44,7). La réforme ne règle pas la compression de la marge bancaire : ratio fonds propres / crédits 8,4 % en 2036.

## 58. Scénarios « Thérapie de choc à l'argentine » (décembre 2026)

Deux scénarios trimestriels, pour comparer avec l'expérience argentine de 2024-2026 (récession, reprise par le crédit, nouvelle récession) :

- `therapie_choc` : dès 2027, dévaluation de 50 % au 1er trimestre (nouvelle variable `deval`), dépenses publiques −3 % par an (plancher −15 %), investissement public −1 point de PIB, emploi public −1 % par an, consolidation doublée, fin du financement direct par la BCT, prix administrés +15 % en 2027 puis +7 % par an.
- `therapie_choc_credit` : idem, plus relâchement du crédit en 2028-2029 (marges −2 points, crédit à la consommation +50 %, crédit immobilier +30 %, règles prudentielles levées) et hausse des taux de 8 points en 2030-2031.

Résultats (croissance 2027 à 2032) : choc seul 0,7 / 3,3 / 2,0 / −0,4 / −0,1 / 1,2 % ; avec cycle du crédit 0,7 / 6,3 / 1,0 / −3,1 / 1,3 / −0,3 %. Inflation 30 % en 2027 ; salaires réels −12 % la première année et encore 15 à 18 % sous la référence en 2034 ; part des entreprises « Ponzi » de 10 % à 21-24 % après la hausse des taux ; fonds propres des banques vers 5 %. Différences avec l'Argentine : la dévaluation relance vite les exportations tunisiennes (pas de recul du PIB en 2027) ; sans réserves supplémentaires, le dinar continue de se déprécier. Le boom du crédit et la hausse des taux sont imposés, pas produits par le modèle. Référence et test 2015-2024 inchangés.

## 59. Dépôt GitHub et validation automatique

Le dossier est prêt à être publié comme dépôt GitHub privé (voir `GUIDE_GITHUB.md`). Le flux `.github/workflows/validation.yml` lance `pytest` à chaque envoi et le 1er de chaque mois : règles sur les données (`tests/test_donnees.py`), identités comptables des 10 scénarios (`tests/test_identites.py`), parité Python/JavaScript 2036 et 2031 (`tests/test_parite.py`), rétrosimulation 2015-2024 avec les 4 critères et une perte plafonnée à 44,7 (`tests/test_retro.py`). Exécution locale : `pip install -r requirements.txt` puis `pytest -v`. Citation : `CITATION.cff` (Khalil Ben Ammar ; code sous licence GNU AGPL v3 ou ultérieure, textes, données compilées et figures sous CC BY 4.0).

## 60. Chômage des jeunes (15-24 ans)

Indicateur satellite, sans rétroaction sur le modèle (qui ne distingue pas les âges). Le rapport des cotes entre chômage des jeunes et chômage total, u_j/(1−u_j) ÷ u/(1−u), est supposé constant ; il vaut 3,45 (moyenne géométrique de 9 trimestres INS, 2022T3-2025T4, `CHOMAGE_JEUNES_OBS` dans `donnees_tunisie.py`). Sur ces trimestres, la règle reproduit le taux observé à ±1,6 point près. Repères : chômage total 16 % → jeunes 40 % ; 8 % → 23 % ; plancher de 4 % → 12,6 %. Le simulateur l'affiche dans « Activité et emploi » (tableau croisé) et dans le thème « Croissance et emploi » du tableau de bord. Fonction Python : `donnees_tunisie.chomage_jeunes(u)`.

## 61. Impôt sur le revenu séparé (OpenFisca) : testé et rejeté

OpenFisca Tunisie (barème 2026) donne un taux effectif légal d'IR + contribution sociale de solidarité de 13 à 15,5 % sur la masse salariale du modèle (salaire moyen 2,4 SMIG dans le privé, 5,4 SMIG dans le public), contre 20 % appliqués aujourd'hui à toute la masse salariale. Variante testée : 14,2 % sur les salaires et un taux de 14,8 % sur les revenus du capital des ménages H1, calé pour garder l'IR total de 2024 (11,2 Md TND). Résultat de la rétrosimulation : perte 43,7 (contre 44,7), écart de dette 2024 de −3,0 pt (contre −3,9), mais l'écart de change de 2024 passe de 14,96 % à 15,91 % et le critère de change (seuil 15 %) échoue : 3/4. Conformément à la règle du projet, la variante n'est pas retenue. Fichiers : `openfisca_salaries_types_2026.csv`, `openfisca_taux_moyen_masse_salariale.csv`.

## 62. Onglet « Dette privée » (simulateurs 2036 et 2031)

Un onglet dédié rassemble ce que le modèle dit de la dette des entreprises et des ménages :

- encours par emprunteur (entreprises en dinars et en devises, crédit à l'habitat, crédit à la consommation, crédit de substitution aux ménages modestes), en % du PIB ;
- répartition de la dette des entreprises privées entre profils de Minsky (couverte, spéculative, Ponzi) ;
- charge d'intérêts des entreprises privées (en % de leur trésorerie) et des ménages (en % du revenu disponible des salariés) ;
- crédit nouveau net, impulsion du crédit au sens de Keen, écart du crédit à sa tendance, pertes des banques, fonds propres des banques, dette en devises ;
- un tableau annuel en milliards de dinars courants.

Ces indicateurs figurent aussi dans le groupe « Dette privée » de la liste des indicateurs. Le moteur JavaScript expose quatre sorties d'affichage supplémentaires (`dp_int_ent`, `dp_cf_ent`, `dp_int_men`, `dp_yd1`) ; aucune équation n'est modifiée : la parité avec Python, les 18 tests et le rétro-test 2015-2024 sont inchangés.

Décomposition ajoutée au tableau de l'onglet : la variation annuelle du ratio dette privée / PIB est séparée en crédit nouveau net en dinars, effet de la croissance réelle, effet de la hausse des prix (déflateur du PIB) et résidu (dette en devises, change, calendrier). Dans la référence 2025-2036, le ratio passe de 77 % à 70 % du PIB alors que la croissance réelle n'est que de 1,4 % par an : l'inflation retire environ 49 points de PIB en cumul, la croissance réelle environ 11, et le crédit nouveau en ajoute environ 50. La baisse du ratio n'est donc pas un désendettement réel.

## 63. Licence du code : GNU AGPL v3

Le 19 décembre 2026, la licence du code passe de MIT à la **GNU Affero General Public License, version 3 ou toute version ultérieure** (fichier `LICENSE`, texte officiel de la Free Software Foundation). Chacun peut utiliser, étudier, modifier et redistribuer MOSAIC-K, y compris à des fins commerciales ; mais toute version modifiée qui est distribuée, ou proposée à des utilisateurs à distance (simulateur en ligne, service de conseil outillé), doit publier son code source sous la même licence. Les textes, données compilées et figures restent sous CC BY 4.0 (`LICENSE-CC-BY-4.0.md`). L'auteur, seul titulaire des droits, peut accorder d'autres licences au cas par cas. Le dépôt n'ayant jamais été public, aucune copie n'a circulé sous licence MIT. Ce choix rend aussi possible, si besoin, la réutilisation de code d'OpenFisca-Tunisia, lui-même sous AGPL.

## 64. Masse monétaire recalée sur la définition M3 de la BCT

Les dépôts du modèle sont le solde du bilan des banques (crédits + titres publics − refinancement − fonds propres). Ils comprennent des ressources que la BCT ne compte pas dans ses agrégats monétaires (dépôts d'organismes publics, ressources spéciales, emprunts). L'indicateur de masse monétaire dépassait donc le M3 publié : 140,8 Md au départ contre 132,7 Md (BCT, fin 2024), soit 95 % du PIB en fin d'année 2024 contre environ 80 % observés (85,3 % en 2025 selon la Banque mondiale).

Correction : une part fixe des dépôts des ménages aisés, `part_dep1_hors_m3` = 8,2 %, calée au départ pour que M2 égale M3 observé, est exclue de l'agrégat monétaire. Elle reste dans les bilans et rapporte les mêmes intérêts ; dans les contreparties, elle passe dans « autres ». Le rétro-test 2015-2024 est recalé de la même façon sur le M3 de 2014 (FMI, 59,6 Md).

Effets : la masse monétaire de référence passe de 95-114 % du PIB à 90-109 % (2024-2036). Le seul canal touché est la liquidité excédentaire qui alimente la Bourse : écarts sur le PIB réel inférieurs à 0,01 Md, sur l'inflation et le chômage inférieurs à 0,01 point. Rétro-test inchangé à six décimales (perte 44,7438, 4 critères sur 4), parité Python/JavaScript et 18 tests au vert.

Écart restant : environ 10 points de PIB fin 2024 (90 % contre environ 80 %). Il vient de la convention générale du modèle, qui place au début de 2024 des encours observés fin 2024, puis leur ajoute une année de croissance ; il concerne tous les stocks, pas seulement la monnaie.

## 65. Départ au 1er janvier 2024 sur les encours de fin 2023

La simulation commence au début de 2024 mais partait des encours observés fin 2024, auxquels elle ajoutait une année de croissance : chaque stock avait environ un an d'avance (M3 à 90 % du PIB fin 2024 contre 80 % observés, dette intérieure 80,8 Md contre 72,6). Les encours de départ sont désormais ceux de fin 2023 (`donnees_tunisie.DEPART`, `HY_DEPART`) ; les données de fin 2024 restent dans le tableau comme valeurs observées de contrôle, et les flux de calage de 2024 ne changent pas.

| Encours de départ | Fin 2023 | Source |
|---|---|---|
| Dette publique | 126,5 Md, dont 47,2 % intérieure | Ministère des Finances |
| Crédits bancaires / aux ménages / habitat | 115,4 / 28,75 / 13,42 Md | BCT (taux de 2024 : +2,8 %, +2,3 %, +0,8 %) |
| Billets et monnaies | 20,842 Md | BCT, rapport annuel 2023 |
| M3 | 120,6 Md (estimation) | 132,7 Md fin 2024 ÷ 1,10 |
| Réserves | 26,1 Md | BCT (26,4 Md fin 2023 contre 27,3 Md fin 2024) |
| Refinancement BCT | 14,6 Md (moyenne 2023) | BCT |
| Dette du Trésor envers la BCT | 3 Md | 10 Md fin 2024 moins la facilité de 7 Md de 2024 |
| Dette extérieure de l'État | 66,8 Md, dont 9,5 Md échus en 2024 | 66,8 − 62,4 + 5,19 Md de tirages 2024 (BCT) |

Contrôle permanent `app/controle_2024.js` et `tests/test_controle_2024.py` (le test échoue si une modification éloigne la simulation des observations au-delà de la version adoptée) :

| | Observé | Avant | Après |
|---|---|---|---|
| Écart moyen des encours fin 2024 (6 encours) | – | 7,5 % | 3,6 % |
| Inflation 2024 | 7,0 % | 6,4 % | 6,9 % |
| Croissance 2025 | 2,5 % | 0,35 % | 0,60 % |
| Chômage 2025 | 15,2 % | 17,7 % | 17,5 % |
| Inflation 2025 | 5,2 % | 5,2 % | 6,8 % |
| Crédits aux ménages fin 2025 | 30,5 Md | 29,8 Md | 29,3 Md |

Adopté à la demande de l'auteur malgré la dégradation de l'inflation 2025 : le remboursement de 9,5 Md de dette extérieure en 2024 est financé dans le modèle par des emprunts extérieurs et des réserves, ce qui déprécie le dinar ; en réalité les réserves ont augmenté (26,4 → 27,3 Md) grâce à la compression des importations, que le modèle ne reproduit pas (même limite que pour 2023). La dette extérieure de l'État reste 9,7 % au-dessus de l'observé fin 2024 pour la même raison. Rétro-test 2015-2024 inchangé (perte 44,7438, 4 critères sur 4 : il a ses propres encours de départ) ; parité Python/JavaScript ; 23 tests.

Effets en 2036 (référence) : croissance moyenne 1,36 % au lieu de 1,41 % ; dette publique 96 % du PIB au lieu de 95 % ; M3 de 81 % (2024) à 100 % du PIB au lieu de 90 % à 109 % ; chômage 16,0 % au lieu de 15,6 % ; inflation 5,3 % au lieu de 5,7 %. Programme de réformes : croissance moyenne 4,11 % au lieu de 4,12 %, dette publique 72 % au lieu de 71 %. Les chiffres de l'article de travail et de l'analyse de robustesse seront mis à jour à la prochaine révision.

## 66. Deux nouveaux scénarios : « Croissance sobre » et « Catastrophe »

**Croissance sobre (`croissance_sobre`)** — le programme de réformes sans ses paris lointains, sous la contrainte extérieure de Thirlwall : pas de nucléaire ni de pôle libyen, gain d'exportations de la transformation structurelle réduit de moitié, 0,5 GW/an de solaire et d'éolien en plus dès 2027 (`modele.SOBRE`). Croissance moyenne 2025-2036 : 3,4 % (programme complet 4,1 %, référence 1,4 %) ; chômage 2036 5,5 % ; pauvreté 9,6 % ; dette publique 79 % du PIB ; mais déficit courant de 6,6 % du PIB et dette extérieure à 58 % du PIB. Le renouvelable ajouté retire 6 points de dette publique en 2036 (subvention énergétique). Exécuté à moitié avec deux ans de retard : 2,3 % de croissance, dette à 94 %.

**Catastrophe (`triple`)** — à partir de fin 2026 : sécheresse de deux ans et inflation alimentaire mondiale (choc climatique, appliqué par année civile), flambée du gaz (×1,7 puis ×1,4) et des produits pétroliers (+50 %), resserrement monétaire mondial sévère (taux mondiaux +350 pb, prime pays +1 500 pb, IDE divisés par 5, retraits de 60 % des dépôts de la diaspora). Récession en 2026-2027 (−0,9 % et −0,6 %), inflation autour de 20 % de 2028 à 2031, dinar ×5,4 en 2036 (référence ×1,6), réserves à 13-14 Md en 2027-2029, pauvreté à 21 %, fonds propres des banques à 6,4 % des crédits, dette extérieure à 84 % du PIB. La dette publique tombe à 66 % du PIB, mais par l'érosion inflationniste de la dette intérieure, payée par les salariés et les épargnants.

Les deux scénarios figurent dans les deux simulateurs (affichés par défaut dans le tableau croisé) et dans l'article de travail (section 7). Parité Python/JavaScript vérifiée ; 25 tests au vert ; rétro-test et contrôle 2024-2025 inchangés.

## 67. Réponses de politique économique à la catastrophe

Quatre scénarios combinent la catastrophe (`triple`) avec une réponse : `triple_fmi` (financement concessionnel de 1,5 % du PIB par an en 2027-2029 et réforme des tarifs de l'énergie), `triple_austerite` (dépenses −3 %/an, investissement public −1 point, fin du financement BCT), `triple_contracyclique` (transferts liés au chômage financés par la BCT), `triple_sobre` (programme « croissance sobre » maintenu).

| | Sans réponse | FMI | Austérité | Contracyclique | Croissance sobre |
|---|---|---|---|---|---|
| Croissance 2026-2031 (%/an) | 1,9 | 1,9 | 1,5 | 1,9 | 2,7 |
| Inflation moyenne 2027-2031 (%) | 19,5 | 19,0 | 19,1 | 19,5 | 17,6 |
| Chômage maximal (%) | 18,8 | 18,8 | 20,1 | 18,6 | 18,6 |
| Pauvreté moyenne 2026-2031 (%) | 20,2 | 20,0 | 20,5 | 19,9 | 19,2 |
| Solde courant 2027-2031 (% PIB) | −2,2 | −2,1 | −0,5 | −2,5 | −5,9 |
| Réserves minimales (Md TND) | 12,8 | 12,9 | 12,6 | 12,9 | 13,7 |
| Dette publique 2036 (% PIB) | 66 | 66 | 58 | 67 | 86 |
| Dette extérieure 2036 (% PIB) | 84 | 79 | 69 | 85 | 96 |

Aucune réponse par la demande ne casse la spirale inflation-dépréciation (inflation par les coûts : prix importés et change). L'austérité rétablit le compte courant au prix du chômage et de la pauvreté les plus élevés ; le maintien des réformes donne les meilleurs résultats sociaux mais creuse le déficit extérieur (contrainte de Thirlwall). Une réponse efficace devrait agir sur les comptes extérieurs et la transmission des prix (rééchelonnement, financement en devises d'une autre ampleur, priorités d'importation, lissage des prix de l'énergie) : extension possible du modèle. Parité vérifiée ; 29 tests au vert.

## 68. Hydrocarbures en mer

Constat (décembre 2026) : production de liquides ≈ 28 kb/j en 2025 (−5,9 %), gaz importé ≈ 73 % de la consommation ; réserves prouvées ≈ 425 Mbbl de pétrole et ≈ 65-70 Gm3 de gaz ; ressources non découvertes du bassin pélagien plus importantes mais incertaines (USGS, Schenk et al., 2019, partagées avec la Libye, Malte et l'Italie). Le programme de réformes contenait déjà une relance de l'ETAP (+77 % de production de brut en 2036 par rapport à la tendance, 12 % du gaz importé remplacé).

Scénarios ajoutés (`modele.OFFSHORE`, fonction `offshore` ; on retient le plus élevé de la relance de l'ETAP et de la cible offshore) : première production en 2029, montée linéaire jusqu'au plateau, surcroît d'IDE pendant le développement.

| | Référence | `offshore_prudente` (35 kb/j, 25 % du gaz importé, plateau 2033) | `offshore` (45 kb/j, 45 %, 2032) | `offshore_haute` (80 kb/j, 80 %, 2034) | `croissance_sobre` | `sobre_offshore` |
|---|---|---|---|---|---|---|
| Croissance 2025-2036 (%/an) | 1,36 | 1,56 | 1,50 | 1,20 | 3,42 | 3,35 |
| Solde courant 2032-2036 (% PIB) | −3,3 | −2,6 | −1,0 | −1,0 | −6,3 | −4,2 |
| Subvention énergétique 2032-2036 (% PIB) | 3,0 | 2,8 | 1,1 | −1,0 | 1,9 | −0,1 |
| Dette publique 2036 (% PIB) | 94 | 89 | 82 | 81 | 78 | 68 |
| Chômage 2036 (%) | 16,0 | 15,2 | 15,6 | 18,1 | 5,5 | 6,5 |
| Inflation moyenne 2027-2036 (%) | 6,8 | 6,5 | 5,8 | 3,9 | 5,7 | 5,1 |
| Change 2036 (2024 = 1) | 1,63 | 1,59 | 1,50 | 1,21 | 1,49 | 1,42 |

Les hydrocarbures desserrent la contrainte extérieure plus qu'ils ne portent la croissance ; avec des découvertes majeures, syndrome hollandais (appréciation du dinar, perte de compétitivité de l'industrie, de l'agriculture et du tourisme, chômage à 18 %). `triple_offshore` : dans la catastrophe, inflation moyenne 2027-2036 de 18,3 à 14,5 %, dépréciation 2036 de 5,4 à 3,9 fois, mais trop tard pour éviter la crise initiale. Conclusion : traiter la rente comme un coussin de devises et de finances publiques (fonds souverain, stérilisation). Parité vérifiée ; 34 tests au vert ; article de travail, section 7, tableau 10.

## 69. Fonds souverain à la norvégienne

Nouveau stock `FSW` (actifs étrangers de l'État, en devises), cohérent stock-flux : à partir de la première production (2029), toute la rente pétrolière de l'État (dividendes et impôt sur les sociétés de la branche pétrole, excédent éventuel de la péréquation énergétique) est placée à l'étranger (`x["fsw"] = 1`) ; le budget ne reçoit que 3 % de la valeur du fonds par an (`x["fsw_r"]`) ; les revenus du fonds (taux mondial) sont réinvestis. Écritures : `dB` augmente du versement net (l'État emprunte ce que la rente aurait remboursé), sortie de capitaux du même montant dans la balance des paiements (les devises ne gonflent plus les réserves de la BCT), revenu du fonds dans le solde courant et dans la capacité de financement de l'État. Identités vérifiées (somme des capacités de financement nulle). Onglet Gouvernement : ligne « Versements au fonds souverain (−) ». Indicateurs : fonds souverain et dette nette du fonds (% du PIB).

| | `offshore` | `norvege` | `offshore_haute` | `norvege_haute` |
|---|---|---|---|---|
| Croissance 2025-2036 (%/an) | 1,50 | 1,54 | 1,20 | 1,35 |
| Croissance 2031-2036 (%/an) | 1,36 | 1,43 | 0,65 | 0,94 |
| Chômage 2036 (%) | 15,6 | 15,4 | 18,1 | 17,0 |
| Change 2036 (2024 = 1) | 1,50 | 1,54 | 1,21 | 1,34 |
| Fonds souverain 2036 (% PIB) | 0 | 2,3 | 0 | 7,6 |
| Dette publique 2036, brute / nette (% PIB) | 82 / 82 | 83 / 80 | 81 / 81 | 83 / 76 |

Le fonds réduit de moitié environ le syndrome hollandais sans le supprimer : la facture énergétique plus faible gonfle encore les réserves, et le pétrole emploie peu. Les scénarios existants ne changent pas (vérifié). Parité vérifiée ; 36 tests au vert ; article, section 7, tableau 11.

## 70. Intérêts de la dette : facilités de la BCT sans intérêt

Confrontation avec Deep Tunisia (Budget citoyen 2027) et le ministère des Finances : intérêts de la dette publique 6,29 Md (2024), 6,46 Md (2025), 7,21 Md (LF 2026), 7,97 Md (LF 2027). Le modèle donnait 6,95 / 8,17 / 9,42 / 10,80 Md, soit un écart moyen de 26 %.

Correction retenue : les facilités de la BCT au Trésor (7 Md en 2024 et en 2025, 11 Md en 2026) sont sans intérêt (paramètre `i_bcb = 0`), au lieu du taux de la dette intérieure ; le bénéfice de la BCT reversé à l'État baisse d'autant, si bien que le déficit, la dette et toutes les trajectoires sont inchangés. Intérêts simulés : 6,57 / 7,27 / 7,86 / 8,40 Md, écart moyen 7,9 %. Rétro-test inchangé (perte 44,7438), contrôle 2024-2025 inchangé, parité, 36 tests.

Essai rejeté : abaisser la prime de la dette intérieure (`sB0` de +1 % à −1 %) ramène l'écart à 3,9 %, mais dégrade le rétro-test (perte 45,57) ; écarté selon la règle.

Écart restant : le déficit 2025 simulé (12,7 Md) dépasse l'exécution (9,25 Md), et la dette extérieure de l'État (69,9 Md fin 2025) dépasse l'observé (55,5 Md) : le modèle ne reproduit pas le désendettement extérieur de 2025, financé par la BCT et le marché intérieur.

## 71. Dette cachée des entreprises publiques et financement quasi budgétaire

Les chiffres officiels (et ceux de Deep Tunisia qui les reprennent) ne couvrent que la dette directe de l'État. Dette des entreprises publiques : près de 40 % du PIB (30 grandes entreprises, Banque mondiale), dette garantie 14,3 % du PIB à mi-2023, garanties accordées 5,26 Md en 2025, crédits bancaires aux entreprises publiques +15 % (16,6 Md), dette de 39 entreprises envers l'État 10,0 Md fin 2025 ; STEG : 7,36 Md de dette, 6,06 Md de créances impayées (dont 3,5 Md de clients publics) ; de nombreuses entreprises n'ont plus publié de comptes depuis 2023.

1. **Financement quasi budgétaire** (`x["qf"]`, `modele.QF_REF = {2025: 0.55}`) : depuis 2025, 55 % de la subvention énergétique due n'est pas payée par le budget ; la STEG la porte (recettes moindres, emprunt bancaire et extérieur selon sa règle de financement). Calé pour que le déficit simulé de 2025 (10,1 Md) rejoigne l'exécution (9,25 Md) à l'erreur d'intérêts près. La hausse des tarifs administrés reste calculée sur la subvention due (le report hors budget n'évite pas l'écart de coût). Dans les scénarios de réforme, la restructuration de la STEG réintègre ces coûts au budget en deux ans (2027-2028).
2. **Indicateurs** : dette bancaire et extérieure des entreprises publiques (modélisée, part publique de chaque branche) ; dette publique élargie = dette de l'État + dette modélisée des entreprises publiques + autres passifs (caisses sociales, fournisseurs, autres entreprises publiques, État) tenus à 31 % du PIB (`PASSIFS_EP_HORS_MODELE`), soit 40 % du PIB au total en 2024 ; coûts laissés à la STEG hors budget (Md). Mesure brute, sans consolidation des créances internes au secteur public.
3. **Désendettement extérieur 2025-2026** : levier `fx_mult` ajouté (frein aux emprunts extérieurs bruts), laissé à 1 : le freiner ne ramène pas la dette extérieure simulée vers l'observé (55,5 Md fin 2025), parce que l'écart vient surtout de la dépréciation tendancielle du dinar dans le modèle, qui réévalue la dette en devises, alors que le dinar est resté stable en 2024-2025.

| Référence | 2024 | 2025 | 2027 | 2030 | 2036 |
|---|---|---|---|---|---|
| Dette de l'État (% PIB) | 82 | 84 | 83 | 83 | 79 |
| Dette des entreprises publiques modélisée (% PIB) | 9,6 | 10,7 | 13,7 | 20,1 | 34,8 |
| Dette publique élargie (% PIB) | 123 | 125 | 128 | 134 | 145 |
| Coûts laissés à la STEG (Md) | 0 | 2,6 | 3,4 | 4,3 | 6,5 |

Programme de réformes, 2036 : dette de l'État 68 %, entreprises publiques 15,6 %, dette élargie 115 %. Contrôle 2024-2025 : déficit 2025 10,1 Md (avant 12,7 ; observé 9,25), dette 2025 152,7 Md (avant 155,3 ; observé 141,7), intérêts 2024-2027 à 5,7 % de l'observé en moyenne ; croissance 2025 0,5 % (avant 0,6), chômage 17,6 % (avant 17,5), inflation 6,7 % (avant 6,8) : dans les marges du test permanent. Rétro-test inchangé (44,7438) ; parité ; 36 tests.

## 72. Crise de financement liée aux entreprises publiques

Quatre mécanismes testés ; trois retenus.

1. **Prime de risque** (`s_ep = 0,05`) : la prime sur la dette intérieure augmente de 5 pb par point de PIB de dette des entreprises publiques au-delà de son niveau de 2024 (`ep0`).
2. **Plafond bancaire sur la STEG** (grands risques, 25 % des fonds propres, ou sa part de 2024) : **écarté**, il dégradait le rétro-test (perte 44,88 contre 44,74) ; en 2015-2024 les banques ont continué de prêter à la STEG au-delà de la règle. À la place, la moitié du coût non payé par l'État (`qf_ar = 0,5`) devient des impayés de la STEG à son fournisseur de gaz (stock `AR_E`, crédit commercial du reste du monde dans la balance des paiements), l'autre moitié passant par le crédit bancaire. Quand les coûts reviennent au budget (`qf = 0`), les arriérés sont apurés en un an par crédit bancaire.
3. **Coupures de gaz** : au-delà de 1 % du PIB d'impayés, les livraisons de gaz pour l'électricité baissent (jusqu'à 50 % du gaz importé à 3 % du PIB : `ar_lo`, `ar_hi`, `ar_cut`), d'où délestage et perte de capacité des autres branches.
4. **Reprise par l'État** (`ar_bail = 2 %` du PIB d'impayés) : l'État reprend la dette bancaire de la STEG (en obligations) et ses impayés (en dette extérieure), reclassement de passifs comme au Sri Lanka en 2022.

| | Croissance 2025-2036 | Chômage 2036 | Dette de l'État 2036 | Dette des entreprises publiques 2036 | Dette élargie 2036 | Coupure de gaz maximale | Reprises par l'État |
|---|---|---|---|---|---|---|---|
| Référence | 1,24 % | 16,5 % | 97 % | 15 % | 143 % | 24 % | 2028, 2030, 2033, 2036 |
| Réformes | 4,09 % | 4,0 % | 68 % | 15 % | 115 % | 17 % (2027, arriérés hérités) | aucune |
| Croissance sobre | 3,41 % | 5,5 % | 77 % | 19 % | 127 % | 17 % | aucune |
| Grandes découvertes + fonds | 1,31 % | 16,9 % | 90 % | 9 % | 130 % | 24 % | 2028, 2031 |
| Catastrophe | 1,47 % | 16,1 % | 87 % | 25 % | 142 % | 22 % | 2027, 2031, 2034 |

Indicateurs ajoutés : impayés de la STEG (% PIB), livraisons de gaz réduites (%). Rétro-test 44,7436 (4 critères sur 4), contrôle 2024-2025 dans les marges (inflation 2025 6,6 %), parité, 36 tests.

## 73. Change observé 2024-2025 (essai écarté) et mise à jour du working paper

**Essai.** Le change du modèle (panier 65 % euro, 35 % dollar) a été imposé sur 2024 et 2025 à sa valeur observée (indice 1,003 puis 0,989, base fin 2023), par la variable `E_OBS_REF` de `modele.py`, transmise au moteur JavaScript par `exporter_etat.py`. Résultats : écart moyen des encours fin 2024 ramené de 3,6 % à 3,1 %, dette extérieure de l'État fin 2024 de 68,4 à 66,0 Md (observé 62,4), inflation 2025 de 6,6 % à 4,6 % (observé 5,2 %), mais inflation 2024 de 6,9 % à 6,2 % (observé 7,0 %), croissance 2025 de 0,5 % à 0,2 % et chômage 2025 de 17,6 % à 17,9 %. Le contrôle permanent 2024-2025 (`tests/test_controle_2024.py`) échoue : l'essai est écarté et `E_OBS_REF` reste vide. Le mécanisme reste disponible. Le rétrotest 2015-2024 n'est pas touché (perte 44,7436).

**Working paper.** Tous les chiffres ont été recalculés avec le modèle actuel (départ des encours de fin 2023, M3, facilités de la BCT sans intérêt, financement quasi budgétaire de l'énergie, crise de financement des entreprises publiques) :
- référence 2027-2036 : croissance 1,26 %, chômage 2036 16,5 %, dette 97,5 % du PIB, inflation 5,9 % ;
- programme central : 4,70 %, 4,0 %, 69,8 %, 6,0 % ; prudente 2,81 % ; succès 5,91 % ;
- Monte-Carlo (100 tirages, graine 2026) : solvabilité des banques en 2036 sous 10 % dans tous les tirages du programme, au-dessus de 10 % dans tous les tirages de la référence ;
- rétrotest : sorties `retro_2015.csv`, `retro_2015_resultats.json` et `retro_2015_scores.csv` régénérées (4 critères sur 4 ; surestimation de la dette en 2022 de 4,9 points).
Fichiers régénérés : `resultats_reformes.csv`, `resultats_reformes_contributions.csv`, `reformes.png`, `robustesse_tirages.json`.

## 74. Publication de la version 1.0.0

Dépôt rendu public le 21 décembre 2026 et archivé sur Zenodo à chaque version publiée (métadonnées dans `.zenodo.json` et `CITATION.cff`). Les figures du working paper sont dans `figures_article/` ; les 100 tirages de robustesse du papier (graine 2026) dans `robustesse_tirages.json` et `robustesse_tirages.csv`. Les anciennes figures `robustesse_distributions.png` et `robustesse_sensibilites.png`, produites avec une version antérieure du modèle, sont retirées.

**DOI.** La version 1.0.1 (code identique à la 1.0.0) est archivée sur Zenodo : https://doi.org/10.5281/zenodo.25485043. La 1.0.0 avait été publiée sur GitHub avant l'activation de Zenodo et n'y est pas archivée.

## 75. Banques et assurances dans le PIB ; dette privée en % du PIB à côté du diagramme de Keen

**Valeur ajoutée financière.** Les services marchands sont désormais présentés hors banques et assurances. La valeur ajoutée des activités financières est mesurée comme dans les comptes nationaux : produit net bancaire du modèle (marge d'intérêts et commissions, soit salaires bancaires + bénéfice avant impôt + provisions) plus les autres activités financières (assurances, leasing, microfinance), en part du PIB (`fin_autres` = 0,79 %), calée pour que le total fasse 4,11 % du PIB en 2024 (INS, *Comptes de la nation 2020-2024* : activités financières et d'assurances, 6 564,8 MD sur 159 760,6 MD). Elle est retirée des services marchands (optique production) et de l'excédent des entreprises non financières (optique revenu), car les intérêts payés par les entreprises et les ménages rémunèrent en partie un service bancaire (SIFIM). Le PIB total, l'égalité P = Y et tous les calculs du modèle sont inchangés : c'est une lecture plus fine. Le principal des crédits nouveaux n'entre ni dans la production ni dans le revenu ; il passe par les bilans (prêts et dépôts) et ne compte dans le PIB qu'à travers la dépense qu'il finance.

Référence : 4,1 % du PIB en 2024, 3,6 % en 2025, 3,3 % en 2030, 3,2 % en 2036 (la marge d'intérêts croît moins vite que le PIB nominal). Variables `SECT["va_banques"]` et `SECT["va_finance"]` (Python et JavaScript, parité vérifiée), colonne « Banques et assurances » de `restitution_pib_secteurs.csv` et de `pib_secteurs.png`, ligne nouvelle du tableau de bord (Production par secteur) et de l'onglet Réconciliation (P et Y).

**Dette privée.** Dans l'onglet Crises, le diagramme de Keen est conservé et complété par deux courbes : la dette privée en % du PIB au fil du temps (votre scénario, le scénario de comparaison et la référence) et sa répartition entre entreprises (dinars et devises) et ménages (habitat, consommation, crédit de substitution).

Contrôles : rétrotest 2015-2024 inchangé (perte 44,7436, 4 critères sur 4), contrôle 2024-2025 identique, 36 tests réussis.

**Version 1.0.2** (24 décembre 2026) : banques et assurances séparées des services marchands, dette privée en % du PIB à côté du diagramme de Keen (section 75). DOI : https://doi.org/10.5281/zenodo.25610538 (tag GitHub `Version1-0-2`). Les résultats du working paper ont été produits avec la version 1.0.1 (DOI 10.5281/zenodo.25485043), dont les calculs sont identiques.

## 76. Entreprises publiques : retirées de la dette privée, classées dans la dette publique élargie

La dette des entreprises publiques (part `theta_pub` des crédits bancaires et extérieurs aux branches : énergie, mines, une partie des transports, de l'agriculture et des services) n'est plus présentée comme dette privée. Elle figure dans la **dette publique élargie**, avec leurs autres passifs (dettes envers les caisses sociales, les fournisseurs et l'État, estimés à 31 % du PIB, `PASSIFS_EP_HORS_MODELE`).

- Nouveaux champs : `cr_ratio_prive` (Python) et `cr_dette_prive`, `L_EP`, `LFX_EP` (JavaScript), parité vérifiée.
- Simulateur : onglet Dette privée (entreprises privées seulement, crédit nouveau net corrigé de la variation de la dette des entreprises publiques), diagramme de Keen et courbes de dette privée de l'onglet Crises, indicateurs du tableau de bord ; nouvel indicateur « Dette totale des entreprises publiques » et graphique empilé « Dette publique élargie » (État, entreprises publiques : crédits, entreprises publiques : autres passifs) dans l'onglet Dette publique (anciennement Dette extérieure).
- Référence : crédit au secteur privé hors entreprises publiques 63,4 % du PIB fin 2024, 57,5 % fin 2026, 54,9 % en 2030, 54,2 % en 2036 (total, entreprises publiques comprises : 72,7 %, 67,5 %, 64,2 %, 67,5 %).
- Présentation seulement : le ratio total (`cr_ratio`) reste celui des calculs (écart du crédit à sa tendance, crises). Rétrotest inchangé (perte 44,7436), contrôle 2024-2025 identique, 36 tests réussis.

## 77. Dette publique élargie consolidée (dettes internes au secteur public annulées)

L'indicateur de dette publique élargie additionnait les 31 % du PIB d'autres passifs des entreprises publiques, dont une grande partie est due à l'État, à d'autres entreprises publiques et aux caisses sociales : des créances internes au secteur public, comptées deux fois. D'après la BAD (*Perspectives économiques en Afrique du Nord 2021*), sur une dette d'environ 40 % du PIB, environ 20 % est due aux banques et aux fournisseurs, le reste aux caisses sociales, à d'autres entreprises publiques et à l'État. Les 31 % sont donc répartis en `PASSIFS_EP_TIERS` = 10,5 % (fournisseurs : 20 % moins les 9,5 % de crédits bancaires et extérieurs modélisés) et `PASSIFS_EP_INTERNES` = 20,5 %, qui s'annulent en consolidation (règle des statistiques de finances publiques du FMI ; périmètre : État, entreprises publiques, caisses sociales).

Référence, fin 2024 : dette publique élargie consolidée 102 % du PIB (État 82,0, entreprises publiques : crédits 9,5, fournisseurs 10,5), au lieu de 122,5 % ; environ 122 % en 2036. La dette brute totale des entreprises publiques (environ 40 % du PIB, non consolidée) reste un indicateur à part. Non retranchés faute de données : les bons du Trésor détenus par les caisses sociales. Affichage seulement : calculs du modèle, rétrotest (perte 44,7436) et article inchangés.

Le graphique de la dette publique élargie consolidée sépare la dette intérieure et la dette extérieure : État (titres en dinars / emprunts en devises, au prorata des encours `B` et `FXpub`), entreprises publiques (crédits bancaires en dinars / dette en devises et impayés de gaz au fournisseur étranger), fournisseurs (intérieure). Référence : dette intérieure 58,3 % du PIB en 2024 et 73,0 % en 2036, dette extérieure 43,9 % puis 49,1 % ; part extérieure de la dette de l'État 49 % puis 38 %.

## 78. Du PIB au revenu national disponible brut (onglet Réconciliation)

Les transferts des émigrés n'entrent pas dans le PIB, qui ne mesure que la production intérieure : ils rémunèrent un travail fait à l'étranger. L'onglet Réconciliation passe désormais du PIB au revenu national disponible brut : PIB + revenus reçus de l'étranger (intérêts des réserves et du fonds souverain) − revenus versés à l'étranger (intérêts de la dette extérieure, dividendes des investisseurs étrangers) + transferts des émigrés, circuit formel, + transferts des émigrés, circuit informel (champ `PY.rndb` du moteur JavaScript). Référence, 2024 : PIB 165,9 Md TND, revenus reçus 1,1, revenus versés −5,6, transferts formels 8,2, informels 2,4 ; RNDB 172,0 Md, soit 103,7 % du PIB ; transferts 6,4 % du PIB (6,7 % en 2036). Affichage seulement : calculs, parité et rétrotest inchangés.

## 79. Mémoire du risque et défaut souverain sur la dette extérieure

Avant cette version, une crise de marché ne laissait aucune trace : dans le scénario catastrophe, la prime pays montait à 20 % en 2027-2028, l'accès aux marchés se fermait, puis tout revenait aux conditions de 2024 dès 2030, avec une dette extérieure qui montait à 78 % du PIB. Deux mécanismes sont ajoutés (Python et JavaScript, parité vérifiée), actifs dans tous les scénarios :

- **Mémoire du risque** : quand la prime dépasse 12 % (seuil où les marchés se ferment, `rk_crise`), l'excès sur la prime de base ne s'efface qu'avec une demi-vie de 3 ans (`rk_hl`). Les épisodes de 2015-2024, sous ce seuil, ne laissent pas de trace.
- **Défaut sur la dette extérieure** : déclenché quand l'accès aux marchés tombe sous 0,2 et la couverture des réserves sous 2 mois d'importations pendant deux trimestres de suite. La dette commerciale, bilatérale et Afreximbank (hors multilatéraux et FMI, créanciers privilégiés), ainsi que les nouveaux emprunts de marché, sont suspendus 2 ans (intérêts capitalisés, arriérés), puis amortis sur 10 ans après une décote de 37 % (moyenne historique, Cruces et Trebesch, 2013). Exclusion des marchés 3 ans, retour progressif sur 2 ans ; exportations réduites de 6 % la première année, effet qui s'efface en 3 ans (crédit commercial, assurance-crédit). La dette intérieure n'est pas touchée.

Résultats : le défaut se déclenche dans le scénario catastrophe et ses variantes début 2028 (décote d'environ 19,9 Md TND) et dans le choc monétaire sévère en 2029 ; aucun autre scénario. Référence, réformes, rétrotest 2015-2024 (perte 44,7436, 4 critères sur 4, écart de change maximal 15 %) et contrôle 2024-2025 inchangés ; 36 tests réussis. Un premier essai où toute hausse de prime laissait une trace dégradait le critère de change du rétrotest (16 % contre 15 %) : il a été écarté, d'où le seuil de 12 %.

Limites connues, visibles dans le scénario catastrophe : (1) le PIB en volume y croît plus vite que dans la référence, parce que les ménages gardent des parts budgétaires fixes et achètent plus de services devenus relativement bon marché quand les salaires réels s'effondrent ; le revenu intérieur réel et la consommation réelle donnent la bonne lecture ; (2) aucune stabilisation n'est modélisée après le défaut (pas de règle de taux de la BCT ni de programme automatique), si bien que l'inflation reste au-dessus de 20 % ; ce point est traité à la section 80. Les résultats du scénario catastrophe cités dans l'article proviennent de la version 1.0.1 (DOI 10.5281/zenodo.25485043).

Tableau de bord, Finances publiques : prime de risque pays, accès aux marchés extérieurs, défaut sur la dette extérieure.

## 80. Stabilisation après un défaut ; indicateurs de niveau de vie ; essai écarté du panier minimum

**Stabilisation après un défaut** (Python et JavaScript, parité vérifiée) : un an après le défaut, programme avec le FMI et les bailleurs pendant 3 ans (`stab_lag`, `stab_dur`) : financement concessionnel de 1,5 % du PIB par an (`stab_conc`), taux directeur relevé de 3 points (`stab_i`), arrêt du financement direct du Trésor par la BCT. Scénario catastrophe, avec puis sans stabilisation : inflation moyenne 2025-2036 de 17,9 % contre 20,2 % (2027-2036 : 20,0 % contre 22,8 %), salaire réel −56 % contre −62 %, prix de la devise en dinars en 2036 à 6,1 fois son niveau de 2024 contre 8,1 fois (`e` est un indice, 2024 = 1). Les autres scénarios, sans défaut, sont inchangés ; rétrotest (perte 44,7436, 4 critères sur 4), contrôle 2024-2025 et 36 tests inchangés.

**Indicateurs de niveau de vie** : le simulateur affiche désormais, à côté de la croissance du PIB en volume, la croissance du revenu intérieur réel (PIB corrigé des termes de l'échange), celle de la consommation réelle des ménages et le salaire réel moyen du secteur formel (cartes en tête et tableau de bord). Scénario catastrophe, 2025-2036 : PIB en volume +1,72 %/an, mais revenu réel +1,14 %/an, consommation réelle −0,55 %/an et salaire réel −56 %, contre +1,30 %, +1,30 %, +0,91 % et −1 % dans la référence.

**Essai écarté : panier minimum (Stone-Geary)**. Remplacer les parts budgétaires fixes par un panier incompressible (alimentation, énergie, une part des produits industriels et des services) réduirait la hausse des services en volume dans les crises, et améliore la perte du rétrotest (44,35 au lieu de 44,74). Mais il porte l'écart de change de 2024 au-delà du seuil (14,97 % → 15,1 à 16,4 % selon la taille du panier) : le critère de change échoue. Selon la règle du projet (« si le test passe moins bien, ne le faites pas »), le mécanisme n'est pas retenu ; la hausse des services en volume dans le scénario catastrophe reste une limite connue, que les indicateurs de niveau de vie permettent de lire correctement.

**Version 1.0.3** (26 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25654624, tag GitHub `Version1-0-3`) : sections 78 à 80 (du PIB au RNDB, mémoire du risque et défaut souverain, stabilisation après défaut, indicateurs de niveau de vie). Ces changements modifient les résultats des scénarios où un défaut se déclenche (scénario catastrophe et ses variantes, choc monétaire sévère) ; les autres scénarios, le rétrotest 2015-2024 et le contrôle 2024-2025 sont inchangés. Les résultats du working paper restent ceux de la version 1.0.1 (DOI 10.5281/zenodo.25485043). Cette version ajoute un README en anglais (`README.md`) ; ce texte français, d'origine, est désormais `README.fr.md`.

## 81. Simulateurs en anglais (bouton FR / EN)

Un bouton FR / EN, en haut à droite des deux simulateurs, affiche l'interface en anglais : onglets, curseurs, indicateurs, tableaux, graphiques, notes et infobulles. Le français reste la langue d'origine ; l'anglais est une traduction appliquée à l'affichage (dictionnaire `app/i18n_en.json`, environ 1 040 textes, inséré par `app/construire.py`), sans toucher aux calculs. Les nombres suivent la convention anglaise en mode EN. L'onglet Équations et paramètres et le schéma du paradigme restent en français. Le choix de langue est mémorisé dans le navigateur. Correction au passage : les graphiques de l'onglet Validation ne s'affichaient plus depuis que `retro_2015_resultats.json` donne les séries par année (objet au lieu de liste) ; l'interface accepte désormais les deux formes. Calculs, parité Python/JavaScript, rétrotest et contrôle 2024-2025 inchangés ; 36 tests réussis.

**Version 1.0.4** (26 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25657950, tag GitHub `Version1-0-4`) : README en anglais (`README.md`, original français dans `README.fr.md`), simulateurs bilingues (section 81), graphiques de l'onglet Validation réparés. Calculs du modèle inchangés : résultats identiques à la version 1.0.3.

## 82. Crédit nouveau net privé : les reprises de la dette de la STEG par l'État ne sont plus comptées comme du crédit

Le tableau de l'onglet Dette privée calculait le crédit nouveau net aux agents privés en retirant du crédit total la variation de la dette bancaire des entreprises publiques. Quand l'État reprend la dette bancaire de la STEG (section 72), cette dette baisse d'un coup sans aucun remboursement : il s'agit d'un reclassement en dette publique. Le calcul prenait cette baisse pour du crédit privé nouveau, d'où des pics fictifs les années de reprise (double choc monétaire et énergétique : 10,6 % du PIB en 2027 au lieu de 3,1 %, impulsion de +7,9 points au lieu de +0,4 ; même phénomène en 2030 et dans les autres scénarios de choc). Le moteur JavaScript enregistre désormais le montant repris (`L_EP_rep`, affichage seulement) et le tableau l'exclut. Le crédit total du tableau de bord, entreprises publiques comprises, n'était pas touché : dans le double choc, il monte à 7,5 % du PIB en 2027 (impulsion +3,5 points), surtout parce que la STEG emprunte aux banques pour payer le gaz renchéri, les marchés extérieurs étant fermés. C'est un crédit de détresse, qui finance des pertes et des importations, pas une expansion. Calculs, parité, rétrotest, contrôle 2024-2025 et tests inchangés.

## 83. Onglet Épargne (simulateurs)

Nouvel onglet « Épargne » dans les deux simulateurs, pour le scénario composé : épargne par secteur (État, entreprises publiques, banques publiques, ménages salariés, ménages modestes et informels, entreprises privées, banques privées), investissement par secteur, écarts épargne − investissement des secteurs public et privé dont la somme donne le solde courant, courbes comparées à la référence (épargne publique, privée et nationale, taux d'épargne des ménages) et tableau annuel en Md TND avec la ligne d'écart, nulle. Quatre indicateurs s'ajoutent au tableau croisé (épargne publique, privée, nationale, taux d'épargne des ménages). Le moteur JavaScript expose l'épargne de chaque groupe de ménages et leur revenu disponible (affichage seulement). Référence : épargne nationale 13,7 % du PIB en 2024 et 13,7 % en 2036 ; épargne publique de −1,6 % à −1,4 % (pertes croissantes des entreprises publiques, compensées par la baisse du déficit courant de l'État) ; écart épargne − investissement public de −10,5 à −21,1 Md TND, privé de +7,6 à +10,4 Md. Calculs, parité, rétrotest, contrôle 2024-2025 et tests inchangés.

## 84. Onglet Épargne : épargne privée formelle et informelle

L'épargne privée est désormais séparée en formelle et informelle. Dans le modèle, le revenu de la production informelle (valeur ajoutée informelle, TVA éludée, marge de contrebande, prime du change parallèle) va aux ménages modestes et informels (H2), dont le revenu disponible comprend aussi les transferts sociaux et une part des transferts des émigrés ; les entreprises privées ne reçoivent que la valeur ajoutée formelle. D'où : épargne privée formelle = ménages salariés + entreprises privées formelles + banques privées ; épargne privée informelle = ménages modestes et informels, dont l'investissement est le logement, souvent autoconstruit. Les graphiques colorent les trois blocs (bleu public, ocre privé formel, vert privé informel), le graphique épargne − investissement compte désormais trois écarts dont la somme est le solde courant, et le tableau comme le tableau croisé gagnent les lignes d'épargne et d'investissement privés formels et informels. Référence : épargne privée formelle 12,5 % du PIB en 2024 et 12,7 % en 2036, informelle 2,8 % et 2,3 % ; écart épargne − investissement privé formel de +5,0 à +6,5 Md TND, informel de +2,6 à +3,9 Md. Le tableau donne aussi les trois écarts et le solde courant en % du PIB, car les montants en dinars courants doublent avec le PIB nominal : écart public −6,3 % du PIB en 2024 et −5,7 % en 2036, privé formel +3,0 % et +1,8 %, privé informel +1,6 % et +1,1 %, solde courant −1,7 % et −2,9 %. Le creusement du déficit extérieur vient donc de la fonte des excédents privés (l'investissement privé croît plus vite que l'épargne privée), et non du secteur public. Le graphique épargne − investissement et le tableau séparent aussi le privé formel en ménages salariés (épargne − logement), entreprises privées formelles (épargne − investissement) et banques privées : les entreprises sont emprunteuses nettes (−1,9 % du PIB en 2024 dans la référence, −1,9 % en 2026 dans le double choc climatique et énergétique), couvertes par les ménages salariés (+4,2 % et +4,1 %) par l'intermédiaire des banques ; le total privé formel (+3,0 % et +2,8 %) le masquait. Le libellé « entreprises publiques » est désormais traduit dans la vue anglaise. Affichage seulement : calculs, parité, rétrotest, contrôle 2024-2025 et tests inchangés.

## 85. Intrants importés en défaut souverain : la production chute, puis se reconstitue lentement

Avant cette modification, un défaut souverain ne provoquait presque pas de récession : dans le choc monétaire sévère, la pire année restait à +0,4 % malgré 15 % d'inflation et un taux de change presque triplé. Deux défauts l'expliquaient. La demande que les branches nationales ne pouvaient servir était simplement importée, même quand les devises étaient rationnées ; et les entreprises qui n'obtenaient de devises ni officielles ni parallèles importaient malgré tout tous leurs intrants. La demande intérieure s'effondrait (investissement privé −26 %, consommation −8 %), mais les importations absorbaient la baisse et le PIB réel bougeait à peine.

Le modèle mesure désormais chaque trimestre la part des intrants importés que les entreprises n'ont pas pu se procurer (`gap_int`, demande de devises non servie après le marché parallèle). Quand le pays est en défaut, le crédit fournisseur et les crédits documentaires sont coupés et les entreprises ne peuvent plus contourner la pénurie : la production des branches qui utilisent des intrants importés (industrie, construction, services, pétrole, mines) est plafonnée à `1 − kap_int × gap_int` de ce qu'elle aurait été, avec `kap_int` = 0,5, part des intrants importés non substituables à court terme. La demande non servie n'est pas importée : elle réduit au prorata la consommation des ménages, les achats de l'État et les exportations (l'investissement est épargné). La production chute aussitôt mais ne se reconstitue que progressivement, au rythme `rho_int` = 0,5 par an (faillites, fournisseurs perdus, chaînes de production à reconstituer).

La contrainte ne joue qu'en défaut. Appliquée à chaque épisode de rationnement, elle faisait échouer le rétrotest 2015-2024 (critères du change et de la dette), même avec `kap_int` = 0,05 : en 2022-2024, le modèle voit déjà un rationnement du même ordre que dans le choc sévère, et les entreprises tunisiennes l'ont alors contourné sans effondrement de la production. Comme il n'y a pas de défaut en 2015-2024, le rétrotest (4 critères sur 4, perte 44,7436), le contrôle 2024-2025, les scénarios sans défaut, la parité Python/JavaScript et les 36 tests sont inchangés.

| Scénario | Pire année avant | Pire année après | Croissance moyenne 2025-2036, avant → après |
|---|---|---|---|
| Choc monétaire sévère | +0,4 % (2033) | −5,5 % (2029), chômage 21,8 % | 1,57 % → 1,21 % |
| Catastrophe combinée + FMI | −1,0 % (2026) | −4,2 % (2028) | 1,52 % → 1,20 % |
| Catastrophe combinée + austérité | −1,2 % (2027) | −6,4 % (2028) | 1,19 % → 1,07 % |
| Catastrophe combinée + offshore | −1,0 % (2026) | −5,9 % (2028) | 1,61 % → 1,16 % |

La croissance moyenne sur 2025-2036 reste positive dans tous les scénarios : les récessions sont suivies de reprises portées par la dépréciation, les transferts des émigrés et la stabilisation. Les deux paramètres sont des choix, pas des estimations, et doivent être soumis à l'analyse de sensibilité.

## 86. Rétrotest : le prêt d'urgence du FMI d'avril 2020

Le rétrotest ne comptait aucun financement officiel exceptionnel en 2020, alors que le FMI a décaissé 545,2 millions de DTS (745 millions de dollars, 2 159 millions de dinars, environ 1,8 % du PIB) au titre de l'instrument de financement rapide en avril 2020 (communiqué du FMI 20/144). C'est désormais une donnée observée du rétrotest (`retro_2015.py`, financement officiel `conc` en 2020). Les quatre critères passent toujours, et le critère du change s'améliore (écart maximal 13 % au lieu de 15 %, seuil 15 %) ; l'écart de dette en 2024 passe de −3,9 à −3,6 points ; la perte de recalage 2015-2019 (44,7436) est inchangée ; l'erreur hors échantillon 2020-2024, calculée avec les mêmes poids, passe de 200 à 181 (réserves et change meilleurs, inflation, dette et PIB nominal un peu moins bons). Les réserves de fin 2020 passent de 97 à 107 jours d'importation (161 observés). Deux hypothèses testées et écartées en chemin : la fermeture des frontières en 2020-2021 (valise, contrebande et transferts informels coupés) n'ajoute que 1 à 2 jours de réserves, car les ménages du modèle achètent alors par les circuits officiels ce qu'ils achetaient en contrebande ; un financement officiel de 4 % du PIB en 2020 fait échouer le critère des retournements. L'écart restant sur les réserves vient du solde courant de 2023-2024 (−2,3 % et −1,6 % du PIB observés, déficits bien plus lourds dans le modèle), étudié ensuite.

## 87. Erreur du prix du gaz importé corrigée, prix de revient de l'énergie sans retard (option choisie le 28 décembre 2026)

**L'erreur.** Le prix du gaz importé était converti en prix courants par `(1 + pi_w) ** t_rel` : l'inflation mondiale de l'année en cours appliquée à toute la période écoulée depuis le début de la simulation. À inflation mondiale constante (toutes les projections), cela revient au niveau cumulé des prix ; dans le rétrotest, où elle varie, la facture de gaz était gonflée dès que l'inflation montait (2022 : 8,4 % élevé à la puissance 8 ans). Les moteurs utilisent désormais le niveau cumulé des prix mondiaux (`lpw`, somme de `dt × log(1 + pi_w)`). Facture énergétique importée du rétrotest, Md TND, INS entre parenthèses : 2021 : 5,3 (5,2), 2022 : 9,2 (10,6), 2023 : 10,7 (9,7), 2024 : 10,0 (10,8) ; avant : 6,0, 15,5, 13,6, 9,5.

**Prix de revient de l'énergie sans retard.** Le prix de revient de l'énergie, base de la subvention, s'ajustait vers sa cible à la vitesse des prix privés (environ deux ans dans le rétrotest). La STEG et la STIR paient le gaz et les carburants au prix du jour et l'État compense l'écart du jour : le prix de revient suit désormais sa cible sans délai (`p[E] = p_T[E]`). Besoin de subvention énergétique en 2022 : 4,9 Md au lieu de 2,2 (7,6 Md réalisés pour les hydrocarbures et l'électricité ; l'écart restant et la subvention des produits de base, 3,8 Md en 2022, sont l'étape suivante).

**Rétrotest.** Quatre critères remplis (change : écart maximal 10 % ; inflation : 1,7 point, inflation 2022 à 8,0 % contre 8,3 % observés ; dette : écart 2024 −3,9 points, corrélation des variations 0,78 ; retournements remplis). Erreur hors échantillon 2020-2024 (mêmes poids que la perte de recalage) : 129 au lieu de 181. Solde courant 2022 : −7,4 % du PIB (−9,0 % observés) au lieu de −13,1 %. La perte de recalage 2015-2019 passe de 44,74 à 46,48 : l'ancienne valeur avait été obtenue avec l'erreur, qui aidait par hasard l'ajustement de 2017-2019 ; réestimer les paramètres sur 2015-2019 donne 45,71 mais fait échouer le critère des retournements (inflation 2022 à 7,2 %), les paramètres sont donc conservés. Le seuil du test automatique est fixé à 46,48 + 0,05. Ce choix déroge à la règle « ne jamais garder une modification qui dégrade le test », pour une raison explicite : la modification corrige une erreur et rapproche le modèle des données de l'INS et de la BCT sur l'énergie, le solde courant et les réserves.

**Contrôle 2024-2025.** Presque inchangé : écart absolu moyen 3,7 % au lieu de 3,6 %, inflation 2025 6,7 % au lieu de 6,6 % (5,2 % observés), réserves 25,4 Md au lieu de 25,6 (27,0 observés).

**Projections.** La croissance des scénarios bouge à peine (référence 1,25 % par an, réformes 4,07 %), mais le choc monétaire sévère ne déclenche plus de défaut souverain : les réserves tombent à 1,9 mois en 2029 et la dette publique culmine vers 91 % du PIB, sans franchir le seuil de défaut, si bien que la pire année est à +0,5 % au lieu de −5,5 %. La catastrophe combinée fait toujours défaut (avec la réponse FMI : −3,6 % en 2028).

## 88. Pénuries des produits de base : l'enveloppe budgétaire fixe

**Le mécanisme.** La compensation des produits de base (farine, semoule, pâtes, sucre, huile, lait) est une enveloppe votée en dinars. Quand le prix mondial ou le change montent, la même enveloppe achète moins : quantité subventionnée par habitant = enveloppe / (coût mondial en dinars − prix administré). Le modèle rapporte cette quantité à celle d'une année de référence (2024 en projection, où le prix administré couvre 60 % du coût, `fe_couv` ; 2020 dans le rétrotest) et réduit d'autant les approvisionnements du circuit officiel des filières encadrées. Le reste de la demande passe hors circuit, au prix libre, ce qui alimente la prime et l'inflation alimentaire. L'effet joue avec un an de décalage (`fe_lag` = 4 trimestres) : les importations sont commandées sur le budget précédent et les stocks amortissent d'abord le choc. Ce décalage a été fixé avant le test pour cette raison, pas pour le score.

**Données.** Compensation réalisée des produits de base, Md TND : 2020 : 2,4 ; 2021 : 2,2 ; 2022 : 3,771 ; 2023 : 3,805 ; 2024 : 3,601 (ministère des Finances). Avant 2020, les montants sont incomplets : le bloc reste neutre.

**Test indépendant.** Aucun paramètre n'a été ajusté sur la pénurie observée. Part des achats faite hors circuit, observée en décembre / modèle (moyenne annuelle) : 2021 : 5 % / 3 % ; 2022 : 30 % / 26 % ; 2023 : 40 % / 26 % ; 2024 : 30 % / 31 % ; avant le mécanisme, le modèle donnait 3, 7, 10 et 10 %. L'écart de 2023 vient surtout de ce que le prix mondial des denrées monte progressivement dans le modèle au cours de chaque année, alors que l'indice FAO change d'une année à l'autre. Sans décalage, l'erreur hors échantillon baisse (119) mais le modèle donne une pénurie de 22 % en 2021, qui n'a pas eu lieu.

**Rétrotest.** Quatre critères remplis ; perte de recalage 2015-2019 inchangée (46,48) ; erreur hors échantillon 2020-2024 : 128,8 au lieu de 128,9. Inflation 2022 / 2023 / 2024 : 9,5 / 9,2 / 5,8 % (observée 8,3 / 9,3 / 7,2 ; avant : 8,0 / 8,8 / 6,5).

**Projections et contrôle 2024-2025.** Inchangés : aucun scénario ne fixe encore d'enveloppe (`fe_enveloppe`), et le bloc reste alors neutre.

## 89. Billets en circulation : la réforme du chèque calculée par le modèle

**Le mécanisme.** La loi sur le chèque (loi 41-2024, en vigueur le 2 février 2025) a mis fin au chèque post-daté qui servait de crédit. La part de ce crédit qui n'est ni perdue ni remplacée par un autre crédit doit désormais être préfinancée en liquide : le crédit fournisseur que les entreprises conservent (3,1 Md × (1 − `tc_F_net` = 0,5)) et le crédit aux ménages non remplacé (1,5 Md × (1 − `tc_repl` = 0,25)), soit environ 2,7 Md, 1,7 % du PIB de 2024 (`k_cheq`). La demande de billets passe de 14,14 % du PIB à 14,14 % + `k_cheq` dès l'entrée en vigueur de la réforme. Auparavant, les ratios de 2025 (15,9 %) et des années suivantes (16,7 %) étaient calés sur les observations de la BCT ; aucun paramètre n'a été ajusté pour ce mécanisme.

**Test.** Billets et pièces en circulation, Md TND, observé (BCT) / ancienne version calée / mécanisme : fin 2025 : 26,9 / 28,3 / 28,2 ; fin septembre 2026 : 30,0 (21 août) / 31,5 / 30,0. L'excès de fin 2025, commun aux deux versions, vient du point de départ (23,6 Md fin 2024 dans le modèle, 22,6 observés).

**Vérifications.** Contrôle 2024-2025 inchangé (écart absolu moyen 3,7 %) ; rétrotest inchangé (la réforme n'existe pas avant 2025) ; parité des deux moteurs. Le paramètre `tc_F_net` reste une hypothèse centrale : la croissance de 2025 ne permet pas de le caler (0,9 % à 0,2 % de croissance 2025 entre 0 et 1, contre 2,5 % observés ; l'écart vient d'ailleurs).

## 90. Rétrotest : énergie importée indexée sur le gasoil (option choisie le 30 décembre 2026)

**Le constat.** Le rétrotest indexait toute l'énergie importée sur la moyenne du Brent de l'année et de l'année précédente, ce qui convient au gaz algérien (contrats indexés sur le pétrole avec retard) mais pas aux produits raffinés, payés au prix du jour. Or la Tunisie importe surtout du gasoil et de l'essence (3,92 Mt de produits importés en 2024 dont 1,07 Mt de gasoil et 0,90 Mt d'essence, ONEM ; la STIR ne raffine plus qu'environ 1 Mt) ; et en 2022 le gasoil a valu 46 % de plus que le Brent (EIA : 3,51 $/gallon au port de New York, soit 147 $/baril, contre 100,9 $ pour le Brent).

**La modification.** Prix de l'énergie importée = 35 % gaz (Brent moyen de l'année et de la précédente) + 65 % produits raffinés (gasoil de l'année, série annuelle EIA `EER_EPD2DXL0_PF4_RGC_DPG`), en indices 2014 = 1 (`W_PROD = 0,65` dans `retro_2015.py`). La part de 65 % découle des volumes de l'ONEM (produits importés contre gaz algérien acheté) ; elle a été fixée avant le test et n'a pas été ajustée. Les projections et le contrôle 2024-2025 ne changent pas.

**Résultats.** Perte de recalage 2015-2019 : 41,93 au lieu de 46,48, sans réestimation des paramètres ; quatre critères remplis (change : écart maximal 11 % ; inflation : 1,8 point ; dette : écart 2024 −2,6 points au lieu de −4,5, corrélation des variations 0,75). Année 2022 : solde courant −9,1 % du PIB (−9,0 % observé, −6,7 % avant) ; besoin de subvention énergétique 8,0 Md (7,6 Md versés, 5,1 avant) ; importations d'énergie 11,7 Md (INS 10,6). Le seuil du test automatique est abaissé à 41,93 + 0,05.

**Limite.** L'erreur hors échantillon 2020-2024 passe de 128,8 à 144,8. La hausse vient entièrement des réserves exprimées en jours d'importations (78,6 → 94,2) : à réserves égales, des importations d'énergie plus chères couvrent moins de jours, et les réserves du modèle étaient déjà trop basses (75 jours fin 2024, 121 observés). Les autres postes s'améliorent ou bougent peu (dette 9,2 → 8,0 ; croissance 7,2 → 6,2 ; solde courant 15,4 → 15,2 ; inflation 7,5 → 7,8 ; PIB nominal 11,0 → 13,4). Le besoin de subvention de 2023-2024 (4,9 et 3,3 Md) reste sous les montants versés (7,0 et 7,1 Md), qui comprennent probablement des règlements d'arriérés.

**Sorties du rétrotest régénérées.** Le fichier `retro_2015_resultats.json` lu par l'onglet Validation datait du 20 décembre 2026 et ne reflétait pas les sections 86 à 88. Le nouveau script `exporter_retro.py` régénère `retro_2015_resultats.json`, `retro_2015_scores.csv` et `retro_2015.csv` (quatre passages : paramètres par défaut ou recalés, change imposé ou libre).

## 91. Années 2025 et 2026 calées sur les observations ; chocs et réformes à partir de 2027 (30 décembre 2026)

**Principe.** Fin 2026, les années 2025 et 2026 ne relèvent plus de la prospective. Le point de départ du modèle reste fin 2024 (bilans et comptes de calage), mais le scénario de référence reprend pour 2025 et 2026 les données publiées (`CALAGE_2526` dans `modele.py`), et tous les chocs et réformes des scénarios commencent en 2027 : resserrement monétaire et flambée de l'énergie au premier trimestre 2027 (au lieu du quatrième trimestre 2026), sécheresse de 2027-2028, adaptation, boom du crédit, termes de l'échange favorables. L'horizon reste 2036.

**Données reprises pour 2025 et 2026.** Inflation de la zone euro (2,1 % ; ≈ 2,6 %) et demande mondiale (zone euro 1,5 % ; ≈ 1,0 % ; monde 3,2 % ; ≈ 2,9 %) ; taux américain à 10 ans ≈ 4,3 % ; énergie importée (Brent 69,1 $ puis ≈ 96 $ avec la crise du détroit d'Ormuz ; gasoil 2,22 puis ≈ 3,74 $/gallon, EIA ; même pondération 35 % gaz, 65 % produits raffinés que le rétrotest, section 90) ; prix alimentaires mondiaux (FAO 127,2 puis ≈ 130) ; tourisme (BCT) ; change observé (panier) ; tarifs de l'énergie inchangés ; désendettement extérieur de l'État (emprunts extérieurs bruts réduits de 40 % en 2025 et de 55 % en 2026) ; récoltes (pluviométrie calée sur la croissance agricole de l'INS). En 2027, les prix du pétrole brut reviennent au niveau réel de 2024, comme le gaz et les produits raffinés dans la référence.

**Climat.** Le modèle est calé sur 2024, année de sécheresse (≈ 0,5 Mt de céréales contre ≈ 1,45 Mt en 2025). Option retenue le 30 décembre 2026 : à partir de 2027, retour au climat de 2024, avec le déclin climatique de la référence. Le recul de l'agriculture qui en résulte fait de 2027 une année de récession dans la référence (−1,2 %). Une variante où le climat normal serait celui de 2025 reste à tester.

**Contrôle 2024-2026.** Encours de fin 2024 inchangés (écart absolu moyen 3,7 %). 2025 : croissance 2,4 % (2,5 % observé, 0,5 % avant le calage), inflation 4,2 % (5,2 % ; 6,7 % avant), chômage 17,0 % (15,2 % ; 17,6 % avant), crédits aux ménages 29,4 Md (30,5 ; 29,3 avant). 2026, données partielles : croissance 2,0 % (≈ 2,2 %), inflation 5,4 % (≈ 5,4 %), chômage 15,8 % (15,0 %), réserves de fin d'année 24,6 Md (≈ 23,0 ; 30,4 avant), soit 2,9 mois d'importations (87 jours observés). Le contrôle (`app/controle_2024.js`) affiche désormais aussi 2026. Écarts restants : le chômage du modèle est trop haut d'environ 1,5 point dès 2024, et l'inflation de 2025 un peu basse.

**Effet sur les scénarios.** Les réserves de départ de 2027 sont plus basses (2,9 mois au lieu de 3,6) : les chocs portent davantage. Croissance moyenne 2025-2036 et pire année : référence 0,88 % (−1,2 % en 2027) ; programme d'ensemble 3,87 % (+2,0 % en 2027) ; choc énergétique seul 0,86 % (−1,25 %) ; double choc énergétique et monétaire 1,17 % (−1,9 %, deux années de recul) ; choc monétaire sévère 1,01 % (−9,2 % en 2028) ; catastrophe 1,24 % (−8,7 % en 2028).

## 92. Catastrophe : ce que la réponse du FMI peut et ne peut pas faire (essais du 30 décembre 2026)

Essais sur le scénario catastrophe, sans modification du modèle (variations annuelles du PIB en volume, 2027 / 2028 / 2029).

| Réponse | PIB 2027 / 2028 / 2029 | Défaut | Réserves au plus bas |
|---|---|---|---|
| Aucune | −6,7 / −8,7 / +4,6 | T1 2028 | 1,5 mois |
| Programme FMI (1,5 % du PIB par an en 2027-2029, tarifs de l'énergie +7 % par an) | −4,6 / −9,8 / +3,1 | T2 2028 | 1,5 mois |
| Financement seul | −4,6 / −9,8 / +3,1 | T2 2028 | 1,5 mois |
| Hausse des tarifs seule | −6,7 / −8,7 / +4,5 | T1 2028 | 1,5 mois |
| FMI + contrôle de 40 % des importations de biens de consommation non essentiels | −4,0 / −9,3 / +3,4 | T2 2028 | 1,5 mois |
| FMI + gel des retraits de dépôts de la diaspora | −4,4 / −7,0 / −0,3 | T3 2028 | 1,5 mois |
| Financement doublé (3 % du PIB par an) | −4,4 / −7,6 / +4,2 | T2 2028 | 1,8 mois |
| Financement doublé + gel des retraits | −4,3 / −2,4 / −1,9 | T1 2029 | 1,9 mois |

**Lecture.** La hausse des tarifs ne pèse presque pas. Le financement amortit 2027 mais retarde seulement le défaut d'un trimestre : les devises prêtées financent des importations (+3,3 % en 2027 au lieu de +1,4 %) au lieu de reconstituer les réserves, et le défaut arrive avec une dette plus lourde, d'où un 2028 plus dur et une reprise plus lente ; la perte cumulée sur 2027-2029 est la même (≈ −11 %). L'année du défaut, la consommation chute de 14 à 15 % (fin du financement par la BCT, consolidation, inflation de 14 %), tandis que l'investissement et les importations suivent la dépréciation du dinar (−17 % en 2028) et la hausse des taux (de 7,4 % à 13 %). Le contrôle des importations non essentielles aide peu : ces importations pèsent peu dans la fuite de devises, dominée par les retraits de la diaspora, l'arrêt des investissements étrangers et la facture énergétique. Aucune réponse essayée n'évite le défaut ; la meilleure combinaison (financement doublé et gel des retraits) ramène la récession de 2028 de −9,8 % à −2,4 % et repousse le défaut à 2029. Ces variantes ne sont pas des scénarios du simulateur.

## 93. Énergie importée : gaz et produits raffinés séparés ; chômage comparé à taux d'activité constant (31 décembre 2026)

**Gaz et gasoil.** La facture d'énergie importée était un seul poste, dont le volume suivait la production d'électricité au gaz et le prix un indice mélangé (35 % gaz, 65 % gasoil, section 90). Elle est désormais séparée en deux : le gaz (35 % de la valeur en 2024), dont le volume suit les centrales au gaz et le prix `gas_idx` (Brent moyen de l'année et de la précédente) ; les produits raffinés (`w_carb = 0,65`), dont le volume suit la demande d'énergie et le prix `carb_idx` (gasoil de l'année). Conséquence : les renouvelables et le nucléaire ne réduisent plus que la part gaz, et la relance de l'ETAP ne réduit plus les importations de carburants. Calage 2025-2026 : gaz 0,925 et 1,003, produits raffinés 0,936 et 1,545 (même moyenne pondérée qu'avant). Les chocs énergétiques portent sur les deux prix.

**Résultats.** Perte de recalage 2015-2019 : 41,925 (41,931 avant) ; erreur hors échantillon 2020-2024 : 144,4 (144,8). Contrôle : inflation 2025 4,19 % (4,18 ; observé 5,2), inflation 2026 5,46 % (5,44 ; ≈ 5,4), réserves fin 2026 24,56 Md (24,59 ; ≈ 23). Croissance moyenne 2027-2036 de la référence inchangée (0,62 %).

**Chômage.** Le chômage du modèle ne retire pas de la population active ceux qui cessent de chercher un emploi ou qui émigrent sans être comptés. Il se compare donc mieux à un chômage à taux d'activité constant qu'au taux publié par l'INS : en gardant le taux d'activité du T3 2025 (46,1 %) avec l'emploi du T3 2026 (3 569,4 milliers d'occupés), le chômage serait de 17,8 % au lieu de 15,0 %. L'INS publie aussi 17,2 % selon la nouvelle définition internationale (19e CIST, bulletin de septembre 2025). Le modèle donne 17,0 % en 2025 et 15,8 % en 2026. Le contrôle (`app/controle_2024.js`) affiche ces mesures.

**Effets sur les scénarios (2027-2036, croissance moyenne ; facture énergétique en % du PIB en 2036 ; dette publique fin 2036 ; avant → après).** La séparation compte surtout là où le parc électrique change : programme d'ensemble 4,21 → 4,17 %, facture 5,2 → 7,4 %, dette 74,9 → 81,5 %, solde courant moyen −6,7 → −7,3 % ; croissance sobre 3,35 → 3,31 %, facture 4,2 → 6,9 %, dette 83,1 → 91,6 % ; gisements en mer 0,90 → 0,75 %, facture 3,9 → 6,1 %, dette 94,9 → 102,9 % ; référence inchangée (0,62 %, dette 106,0 → 106,1). Avant, chaque gigawatt de solaire ou de nucléaire et chaque mètre cube de gaz national réduisaient aussi, à tort, les importations de carburants : le gain en devises des programmes énergétiques était surestimé de 2 à 2,7 points de PIB par an en 2036. Les résultats du working paper pour le programme (dette 74,9 %) sont à mettre à jour.

## 94. Surestaries : mesure de leur effet sur le prix des importations (31 décembre 2026)

**Le mécanisme.** Quand l'Office des céréales ne peut pas payer, les navires attendent au large et le vendeur facture l'attente (≈ 30 000 dinars par jour et par navire en août 2023, huit navires en attente ; quatre navires bloqués à Sfax fin 2021 ; cinq en mai 2022). Dans le modèle, le surcoût des céréales est proportionnel au manque de l'enveloppe des produits de base (`sur_A_k × (1 − ic)`, section 88) ; celui des produits raffinés à la part de la subvention de l'énergie qui dépasse son plafond (`sur_E_max × min(1, sub_gap / 0,30)`). Valeurs mesurées : `sur_A_k = 0,035` (≈ 1 % de la facture de céréales en 2023), `sur_E_max = 0,02` (2 % au plus pour les carburants).

**La mesure (rétrotest, change imposé).** 2022 : céréales +0,6 % (30 MD), carburants +1,0 % (85 MD), total 115 MD (0,09 % du PIB) ; 2023 : +0,85 % et +1,16 %, 134 MD (0,09 %) ; 2024 : +1,0 % et +0,2 %, 68 MD. En 2027 (scénario probable, section 96), environ 100 MD, presque tous sur les carburants. L'effet macroéconomique est faible : croissance 2027 −0,01 point, inflation +0,04 point.

**Décision.** Le mécanisme dégrade un peu l'erreur hors échantillon 2020-2024 (144,4 → 145,4) : il est donc désactivé par défaut (`sur_A_k = sur_E_max = 0`). Le coût réel des impayés passe moins par les surestaries que par les primes de risque des fournisseurs et les paiements d'avance, que le modèle ne mesure pas séparément.

## 95. Migrants d'Afrique subsaharienne (31 décembre 2026)

**Données.** Il n'existe pas de recensement des migrants en situation irrégulière : 20 000 à 25 000 selon l'OIM (avril 2026), 25 000 à 30 000 selon les ONG (novembre 2026), environ 50 000 dans la région de Sfax début 2025 ; 10 254 rapatriements de janvier à octobre 2026. Trajectoire retenue (millions) : 0,010 jusqu'en 2018 (hypothèse), 0,015 (2019-2020), 0,020 (2021), 0,030 (2022), 0,050 (2023-2024), 0,035 (2025), 0,027 (2026 et après).

**Le mécanisme.** La moitié des migrants travaille dans l'informel (agriculture, bâtiment) ; la moitié de ces emplois est prise sur l'emploi informel tunisien ; leur salaire vaut 40 % du salaire moyen formel ; ils envoient 30 % de leurs gains au pays avec des devises achetées au marché parallèle, qui manquent alors aux importateurs informels. L'enquête emploi, menée auprès des ménages, ne les compte pas dans la population active.

**Effets.** Environ 7 000 emplois informels tunisiens en moins (+0,14 à +0,15 point de chômage en 2025-2027) ; envois de 40 à 50 MD par an ; effet négligeable sur la croissance (−0,01 point en 2027). Intégrer ces migrants éloigne donc encore le chômage du modèle du taux de l'INS. Le module dégrade un peu le rétrotest (41,925 → 41,931 ; hors échantillon 144,4 → 144,5) : désactivé par défaut (`mig_k = 0`), activé par `mig_k = 1`.

## 96. Scénario le plus probable pour 2027 (31 décembre 2026)

**Hypothèses.** Brent à 85 $ en moyenne (EIA, décembre 2026), d'où un gaz à 1,08 et des produits raffinés à 1,32 (indices réels, 2024 = 1) ; demande extérieure ralentie (1,9 %) ; pas de choc monétaire mondial ; climat : la saison 2026-2027 commence sèche (55 mm de pluie au 20 décembre contre 92,5 mm en moyenne ; barrages à 42 %), la variante centrale prend un climat à mi-chemin de 2024 et de 2025.

**Résultats 2027 (croissance, inflation, chômage, solde courant en % du PIB, réserves fin d'année).** Climat 2024 : −1,2 %, 7,3 %, 16,2 %, −3,5 %, 28,6 Md. Climat médian : −0,35 %, 7,3 %, 15,9 %, −3,1 %, 29,0 Md. Climat 2025 : +0,4 %, 7,3 %, 15,6 %, −2,6 %, 29,6 Md. Aucun défaut. Hors agriculture, les branches progressent d'environ 1 à 1,3 % ; c'est le recul des récoltes après deux bonnes années qui fait la différence.

## 97. Taux d'activité endogène : les chômeurs découragés (31 décembre 2026)

**Le mécanisme.** La population active du modèle croît à taux d'activité constant ; une part `part_d` en sort, découragée, quand le chômage reste élevé. Cette part tend vers `part_k × (u lissé − part_u0)` à la vitesse `part_beta`, le chômage étant lissé sur un an. Le chômage au sens de l'INS (`unemp_ins`) se calcule sur la population active ainsi mesurée.

**Calage (rétrotest 2015-2024, taux d'activité de l'INS, enquêtes du deuxième trimestre).** `part_k = 1,6`, `part_beta = 0,25` par an, `part_u0 = 16 %` : la règle explique 81 % des écarts du taux d'activité à sa moyenne 2015-2019 (47,2 %). Taux d'activité modèle / observé : 2021 46,8 / 47,0 ; 2022 46,4 / 46,0 ; 2023 46,3 / 46,3 ; 2024 46,5 / 46,0. Le recul de 2021-2022 est donc un effet de découragement après le chômage de 2020-2021 (18 %).

**Ce que la règle n'explique pas.** En 2025-2026, le modèle prévoit une légère remontée du taux d'activité (46,1 puis 46,2 %), alors qu'il tombe à 44,7 % au deuxième trimestre 2026 : le chômage au sens de l'INS du modèle (17,1 % en 2025, 16,1 % en 2026) s'écarte un peu plus des chiffres publiés (15,3 et 14,9 %) que le chômage du modèle (17,0 et 15,8 %). La chute de 2026 ne vient pas du chômage : émigration non comptée, ou effet de la croissance rapide de la population de 15 ans et plus (+1,7 % en un an) sur le dénominateur. Sur 2015-2024, l'écart du modèle à l'INS vient surtout d'un emploi trop élevé dans le rétrotest en 2023-2024.

**Ce qu'elle apporte.** Quand le chômage baisse, les découragés reviennent : dans le programme d'ensemble, le chômage de 4,0 % en 2036 correspond à 6,2 % au sens de l'INS (taux d'activité remonté à 47,1 %) ; en 2030, 10,1 % et 11,6 %. Dans la référence, 18,2 % et 18,0 % en 2036.

**Décision.** La règle ne modifie pas la dynamique (`part_fb = 0`) : perte de recalage et contrôle inchangés. L'essai où la population active mesurée pèse sur les salaires (`part_fb = 1`) améliore l'erreur hors échantillon (144,4 → 144,3) mais dégrade d'un millième la perte de recalage (41,925 → 41,926) : il n'est pas retenu.

**Version 1.0.5** (26 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25668763, tag GitHub `version1.0.5`) : crédit privé de l'onglet Dette privée corrigé (section 82) et onglet Épargne (section 83). Calculs du modèle inchangés : résultats identiques à la version 1.0.4.

**Version 1.0.6** (27 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25696929, tag GitHub `version1.0.6`) : onglet Épargne complété (section 84) : épargne privée formelle et informelle, écarts épargne − investissement et solde courant en % du PIB, privé formel séparé en ménages salariés, entreprises et banques privées ; fichier de cache orphelin retiré du dépôt. Calculs du modèle inchangés : résultats identiques à la version 1.0.5.

**Version 1.0.7** (31 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25828653, tag GitHub `Version1.0.7`) : intrants importés en défaut souverain (section 85) ; prêt d'urgence du FMI de 2020 dans le rétrotest (section 86) ; erreur du prix du gaz corrigée et prix de revient de l'énergie sans retard (section 87) ; pénuries des produits de base par l'enveloppe budgétaire fixe (section 88) ; billets en circulation calculés à partir de la réforme du chèque (section 89) ; énergie importée indexée sur le gasoil dans le rétrotest et sorties du rétrotest régénérées (section 90) ; années 2025-2026 calées sur les observations, chocs et réformes à partir de 2027, contrôle étendu à 2026 (section 91) ; essais de réponse à la catastrophe (section 92) ; curseur de temps commun aux diagrammes de phase de l'onglet Crises. Ces changements modifient les résultats : perte de recalage 2015-2019 41,93 (46,48 en 1.0.6) ; croissance moyenne 2025-2036 de la référence 0,88 % (1,25 % en 1.0.6), avec une récession en 2027 due au retour au climat de 2024 ; le double choc énergétique et monétaire fait désormais reculer le PIB. Les résultats du working paper restent ceux de la version 1.0.1 (DOI 10.5281/zenodo.25485043).

**Version 1.0.8** (31 décembre 2026 ; DOI : https://doi.org/10.5281/zenodo.25829654, tag GitHub `version1.0.8`) : énergie importée séparée en gaz et produits raffinés, chômage comparé à taux d'activité constant (section 93) ; surestaries mesurées, désactivées par défaut (section 94) ; migrants subsahariens, désactivés par défaut (section 95) ; scénario le plus probable pour 2027 (section 96) ; taux d'activité endogène et chômage au sens de l'INS (section 97). Rétrotest inchangé ou amélioré (perte 2015-2019 41,925 ; hors échantillon 144,4 au lieu de 144,8). Référence inchangée (croissance moyenne 2027-2036 0,62 %, dette 106 % en 2036). Les programmes énergétiques coûtent plus de devises qu'en 1.0.7 : programme d'ensemble 4,17 % de croissance (4,21), dette 81,5 % du PIB en 2036 (74,9), inflation moyenne 5,5 % (5,1) ; chômage de 4,0 % en 2036, soit 6,2 % au sens de l'INS ; Monte-Carlo : dette médiane 80,5 % [74,0 ; 85,1].
