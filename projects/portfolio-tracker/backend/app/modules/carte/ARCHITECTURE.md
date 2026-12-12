# `app/modules/carte/` — la carte des sources de profit (M6)

Dossier d'ouverture, tri, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.

## Ce qui existe (lots 1 et 2, 2026-12-12, hors ligne)

- `contrat.py` (1.1.0) — l'objet `Carte` (éléments × marchés avec leur traitement, listes de l'émetteur avec leur
  couverture, éléments comptés non nommés, débats, refus, signaux, dépense, empreinte) ; `relever` ;
  `segments_publies` ; `relire`, `mesurer_relecteur`, `message_relecture` ; `comparer`. Seul fichier importable.
- `coeur.py` — paramètres (`referentiel.json`, validés à la lecture), forme comparable d'un nom, segments publiés
  relevés dans la ventilation de M4 (un par axe × membre), contrôle d'exhaustivité (`couvrir`), comparaison de deux
  passages (`comparer` : lignes propres identiques, clé ET segments ; le reste listé en variations).
- `releve.py` — repris de l'inventaire d'octobre (`modele_entreprise/inventaire.py`) derrière le contrat :
  passages par `connaissance.passages_en_contexte` (M3, détenteur unique, partagé avec M5) ; deux lectures
  distinctes (énumérations de la société, puis éléments × marchés) ; vérifications ; citation par M3 ; fusion des
  doublons ; puis le classement. Un échec du classement garde le relevé payé, non classé, et le nomme.
- `classement.py` — troisième lecture (modèle du classement) : ligne propre / rattachée / hors modèle, motif,
  découpage produit ou client, débats. Les règles (question 1 → a) sont dans la consigne ; le code garde la
  structure (rattachement unique vers une ligne propre retenue, un seul découpage par segment, débats cités par
  M3 et plafonnés). Une ligne au classement refusé reste NON CLASSÉE, signalée — jamais devinée.
- `relecture.py` — le relecteur indépendant (ne voit que la carte et ses pièces) et sa mesure : trois erreurs
  injectées dans une copie (oubli, marché inventé, double compte), rappel contre `relecture.rappel_min`.

## Ce qui n'existe PAS encore

Lot 3 : migration 068 (tables `profits_`), pas au chef de dossier, arrêt de relecture (interrupteur), geste de
validation des débats, demande de documents à M2 (B6), écran (surlignage, valeur de la source). Lot 4 : réel.

## Gardé par

- `checks/check_carte.py` (sans base, modèle simulé) + `checks/negatif_carte.sh`.
- `checks/check_charte_modules.py` (accès, préfixe `profits_`).
