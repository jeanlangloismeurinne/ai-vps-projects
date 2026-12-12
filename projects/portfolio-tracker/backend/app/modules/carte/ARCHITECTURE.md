# `app/modules/carte/` — la carte des sources de profit (M6)

Dossier d'ouverture, tri, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.

## Ce qui existe (lot 1, 2026-12-12, hors ligne)

- `contrat.py` — l'objet `Carte` (éléments × marchés, listes de l'émetteur avec leur couverture, éléments
  comptés non nommés, refus, signaux, dépense, empreinte) ; `relever` ; `segments_publies`. Seul fichier importable.
- `coeur.py` — paramètres (`referentiel.json`, validés à la lecture), forme comparable d'un nom, segments publiés
  relevés dans la ventilation de M4 (un par axe × membre), contrôle d'exhaustivité (`couvrir`).
- `releve.py` — repris de l'inventaire d'octobre (`modele_entreprise/inventaire.py`) derrière le contrat :
  passages par `connaissance.passages_en_contexte` (M3, détenteur unique depuis le 2026-12-12, partagé avec M5) ;
  deux lectures distinctes (énumérations de la société, puis éléments × marchés) ; vérifications ; citation par
  M3 ; fusion des doublons.

## Ce qui n'existe PAS encore

Lot 2 : classement (ligne propre, rattachée, hors modèle — règles de la question 1), débats proposés, relecteur
indépendant, deux passages comparés. Lot 3 : migration 068 (tables `profits_`), pas au chef de dossier, arrêt de
relecture (interrupteur), demande de documents à M2 (B6), écran (surlignage, valeur de la source). Lot 4 : réel.

## Gardé par

- `checks/check_carte.py` (sans base, modèle simulé) + `checks/negatif_carte.sh`.
- `checks/check_charte_modules.py` (accès, préfixe `profits_`).
