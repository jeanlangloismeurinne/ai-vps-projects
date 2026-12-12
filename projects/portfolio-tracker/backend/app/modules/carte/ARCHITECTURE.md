# `app/modules/carte/` — la carte des sources de profit (M6)

Dossier d'ouverture, tri, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.

## Ce qui existe (lots 1, 2 et 3a, 2026-12-12, hors ligne)

- `contrat.py` (1.2.0) — l'objet `Carte` (éléments × marchés avec leur traitement, listes de l'émetteur avec leur
  couverture, éléments comptés non nommés, débats, refus, signaux, dépense, empreinte) ; `relever` ;
  `segments_publies` ; `relire`, `mesurer_relecteur`, `message_relecture` ; `comparer` ; le dossier (lot 3) :
  `CarteRangee`, `Validation`, `DebatValide`, `VueCarte`, `EnvoiCarte`, `Depot`/`DepotMemoire`/`depot_base`,
  `etablir_au_dossier`, `pas_carte`, `ranger_envoi`, `carte_en_vigueur`, `valider`, `validation_en_vigueur`,
  `vue_ecran`. Seul fichier importable.
- `coeur.py` — paramètres (`referentiel.json` 1.3.0, validés à la lecture), forme comparable d'un nom, segments
  publiés relevés dans la ventilation de M4 (un par axe × membre), contrôle d'exhaustivité (`couvrir`), comparaison
  de deux passages (`comparer` : lignes propres identiques, clé ET segments ; le reste listé en variations).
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
- **Un seul modèle** pour les quatre lectures (relevé ×2, classement, relecteur) : le meilleur DeepSeek Flash
  (V4.1-Flash-1017), arbitrage du 2026-12-12 — gardé par `check_carte` [G11].

## La carte dans le dossier (lot 3a, 2026-12-12)

- `dossier.py` — **relevée une fois** : la clé (`cle_de_releve`) = documents lus par M3 + segments publiés lus dans
  les comptes de M4 + la méthode (référentiel hors notes et hors section `dossier`). Relevée seulement si l'appelant
  le permet (étude : filtres faits, hors pause, pas de la carte pas fait ou `relire_dossier_termine`) ; le
  **relecteur relit dans la même étape** ; la carte est rangée avec sa relecture et sa dépense, réussie ou non.
  Sans modèle : elle attend (rien de rangé) — sauf sans passage (aucun appel, carte vide rangée et dite). Après un
  échec (de la carte OU du relecteur), relevée de nouveau tant que le pas n'a pas échoué deux fois.
  **Le pas** (`pas_carte`) déclare la dépense une fois (rejeu compris), rend l'échec une fois par passage, puis
  « fait », ou « indisponible » avec ce qui reste (liste non couverte, ligne non classée, rien à relever).
- `rangement.py` — cartes rangées (empreinte = JSON canonique de la carte et de sa relecture) ; **votre
  validation** (G7) : signée (jamais « systeme »), motivée (`dossier.motif_min`), sur la carte EN VIGUEUR désignée
  par son empreinte (une carte refaite entre-temps fait refuser), une carte lue seulement ; entre `debats_min` et
  `classement.debats_max` débats, chacun nommant au moins une ligne de la carte (nom et marché ramenés à la forme
  comparable) ; un débat proposé (`propose`: son rang) garde sa pièce, le vôtre n'en a pas. La plus récente est en
  vigueur ; `vue_ecran` dit si elle porte sur la carte en vigueur.
- `serialisation.py` — carte, relecture, validation en JSON et retour à l'identique (même forme que celle des
  filtres ; les deux modules ne s'importent pas).
- `depot_base.py` — seul fichier à nommer les tables `profits_*` (migration 068, **appliquée le 2026-12-12**) :
  `profits_cartes`, `profits_declarations` (une carte déclarée une fois, par l'unicité), `profits_validations` ;
  ajout seul (triggers + privilèges, garde [068/K1]).
- Chez l'étude : le pas `carte` (après les filtres), l'interrupteur `lecture_humaine.carte` = **true** (question
  3 → a ; cible : le couper quand les étalons le justifient), `etude.valider_carte` (validation + acte, une
  transaction). Chez le chef de dossier : un pas rouvert redemande votre relecture.

## Ce qui n'existe PAS encore

- **Lot 3b** : demande de documents à M2 (présentation aux investisseurs, page des programmes ou des produits du
  site de l'émetteur) et B6 (une source inconnue part à l'évaluateur).
- **Lot 3c** : l'écran (carte, relecture, débats, validation ; lignes surlignées dans le document, valeur de la
  source — K12/K14) et la route d'API de la validation.
- **Lot 4** : le modèle réel donné au déclencheur (`lecteur_carte` dans `app/main.py`) ; passage réel NVDA, RVMD.
  **Ne pas déployer ce code avant** : sans `lecteur_carte`, les trois vrais dossiers (terminés) reprendraient pour le
  pas nouveau et noteraient « carte : aucun modèle » à chaque passage.

## Gardé par

- `checks/check_carte.py` (sans base, modèle simulé) + `checks/negatif_carte.sh` — lots 1 et 2.
- `checks/check_carte_dossier.py` + `checks/negatif_carte_dossier.sh` — lot 3a (sans base, déclencheur compris).
- `checks/check_carte_persist.py` + `checks/negatif_carte_persist.sh` — en base (transaction annulée ; négatif sur
  base jetable, code et migration mutés).
- Société fictive et modèle simulé partagés : `checks/_carte_fictive.py`.
- `checks/check_charte_modules.py` (accès, préfixe `profits_`).
