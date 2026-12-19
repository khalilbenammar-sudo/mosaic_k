# Mettre MOSAIC-K sur GitHub : guide pas à pas

Ce dossier est prêt à devenir un dépôt GitHub. Une fois en ligne, GitHub relance seul, à chaque modification et le 1er de chaque mois, les contrôles qui protègent le modèle :

| Contrôle | Fichier | Ce qu'il arrête | Durée |
| --- | --- | --- | --- |
| Règles sur les données | `tests/test_donnees.py` | donnée sans source, valeur aberrante, écart de plus de 25 % avec la source externe, crédit à l'habitat supérieur au crédit aux ménages | quelques secondes |
| Identités comptables | `tests/test_identites.py` | toute fuite comptable, dans chacun des 10 scénarios | environ 15 s |
| Parité Python / JavaScript | `tests/test_parite.py` | un simulateur qui ne reproduit plus exactement le modèle Python (versions 2036 et 2031) | quelques secondes |
| Rétrosimulation 2015-2024 | `tests/test_retro.py` | toute modification qui fait échouer l'un des 4 critères ou fait monter la perte au-dessus de 44,7 | quelques secondes |

Le dernier contrôle applique votre principe : « si le test passe moins bien, ne le faites pas, parce que la réalité ne saurait être changée ».

## Étape 1 : créer le compte et installer GitHub Desktop (10 minutes)

1. Créez un compte sur github.com (gratuit). Choisissez un nom d'utilisateur que vous accepterez de voir cité.
2. Installez GitHub Desktop (desktop.github.com) et connectez-vous avec ce compte. Il évite toute ligne de commande.

## Étape 2 : auteur et licences (déjà faits)

1. `CITATION.cff` : auteur renseigné (Khalil Ben Ammar).
2. Licences en place : GNU AGPL v3 ou ultérieure pour le code (`LICENSE`), CC BY 4.0 pour les textes, données compilées et figures (`LICENSE-CC-BY-4.0.md`).

## Étape 3 : créer le dépôt privé (5 minutes)

1. Dans GitHub Desktop : *File → Add local repository*, choisissez ce dossier, puis acceptez « create a repository ».
2. Cliquez *Publish repository* et **laissez cochée la case « Keep this code private »**. Le dépôt ne sera visible que de vous tant que vous ne déciderez pas de l'ouvrir.

## Étape 4 : vérifier que les contrôles tournent

1. Sur github.com, ouvrez le dépôt, onglet **Actions**.
2. La validation démarre seule après le premier envoi. Une pastille verte signifie que tout passe ; une croix rouge indique quel contrôle a échoué et pourquoi, en français.
3. Le bouton *Run workflow* relance la validation à la main quand vous le souhaitez.

Le compte gratuit inclut 2 000 minutes de calcul par mois pour les dépôts privés ; une validation complète en consomme quelques-unes.

## Étape 5 : le cycle de travail ensuite

1. Vous (ou Claude) modifiez une donnée ou une équation dans ce dossier.
2. Dans GitHub Desktop, écrivez en une phrase ce qui a changé et pourquoi (par exemple : « Crédit à l'habitat 2025, source BCT, rapport annuel »), puis *Commit* et *Push*.
3. GitHub relance les contrôles. Rouge : la modification ne doit pas être gardée telle quelle. L'historique permet de revenir à la version précédente d'un clic.

## Étape 6 : obtenir un DOI avec Zenodo (au moment de publier)

1. Sur zenodo.org, connectez-vous avec votre compte GitHub, puis *GitHub* → activez le dépôt MOSAIC-K. Zenodo ne lit que les dépôts publics : faites cette étape quand vous déciderez de rendre le dépôt public, par exemple avec le document de travail.
2. Sur GitHub, créez une *Release* (par exemple v1.0.0). Zenodo l'archive et lui attribue un DOI citable.

## Ce qui n'est pas envoyé

`.gitignore` écarte les fichiers temporaires, la vidéo du tutoriel (trop lourde pour un dépôt de code ; à publier à part) et les tirages bruts de robustesse (`robustesse_tirages.csv` reste inclus).

## Si un contrôle doit évoluer

Quand une amélioration du modèle fait **baisser** la perte de rétrosimulation, mettez à jour `PERTE_MAX` dans `tests/test_retro.py` avec la nouvelle valeur : le seuil ne doit jamais remonter. Un nouvel écart justifié avec une source externe s'ajoute, avec son explication, à `ECARTS_EXPLIQUES` dans `tests/test_donnees.py`.
