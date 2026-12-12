# `app/modules/carte/` — la carte des sources de profit (M6)

Dossier d'ouverture, tri, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.

## Ce qui existe (lots 1, 2, 3a, 3b et 3c, 2026-12-12)

- `contrat.py` (1.3.0) — l'objet `Carte` (éléments × marchés avec leur traitement, listes de l'émetteur avec leur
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

## Ce que la carte demande à la collecte (lot 3b, 2026-12-12 ; contrat 1.3.0, référentiel 1.4.0)

- `dossier.demandes` du référentiel : la **présentation aux investisseurs** depuis la clôture des derniers comptes
  (rien demandé « depuis » sans clôture connue) et la **liste des programmes ou des produits** (genre neuf de M2) ;
  chaque demande validée contre les genres de la collecte (étendue, motif, un genre une fois).
- `etablir_au_dossier` reçoit `vue_recueil` et `vue_lecture` : la carte n'est relevée qu'une fois ses demandes
  **réglées** (ni en cours, ni en échec : un échec attend sa relance) ET chaque document collecté **mis en lecture**
  — sinon relevée sans eux, puis de nouveau à leur arrivée (payée deux fois).
- `pas_carte` lance ses demandes (dans l'`Envoi` de M2 que l'appelant range), les suit par `R.suivre_demandes`
  (détenteur unique : la dépense web déclarée une fois), relance un échec à son exécution, rend l'acte que la
  collecte attend de vous, et nomme un document introuvable en réserve (« indisponible », le dossier continue).
- Chez l'étude : le suivi de l'évaluation des sources inconnues (`pas_evaluation`) passe **après la carte** (le web
  y rencontre des sources que la collecte initiale n'avait pas vues : sinon leur jugement ne serait jamais déclaré).
- Les PDF (présentations, tableaux de programmes) : gardés bruts par M2, lus par M3 (lecteur 1.3.0), conv. #150.

## Ce que la carte montre au modèle (lot 4, 2026-12-12 ; contrat 1.5.0, référentiel 1.6.0)

- Constat gratuit avant la première dépense (outil `tools/mesurer_carte.sh a-blanc`) : les 40 passages trouvés par
  expressions venaient tous des rapports annuels et trimestriels ; la présentation de NVDA (185 lignes) n'en donnait
  aucun, même sans plafond — les expressions sont le vocabulaire des rapports, pas celui des diapositives.
- `releve.montres` : d'abord les documents des genres que la carte DEMANDE (`coeur.genres_entiers`, tirés de
  `dossier.demandes`, seule liste) montrés **en entier** par M3 (`K.documents_en_entier`, plafonds
  `lecture.documents_entiers`) ; un document trop long ne garde que ses lignes d'au moins `mots_min_si_long` mots
  (règle de forme : menus, listes de pays) et la carte le signale ; au-delà du plafond d'ensemble, nommé. Puis les
  passages par expressions dans les AUTRES documents. Identifiants renumérotés P1….
- Un document dont la source n'est pas admise par la fiche (M1 `qualifier`, via `K.documents_non_admis`) n'est
  montré nulle part, et la carte le nomme ; sans fiche, rien n'est écarté et la carte le signale. L'étude passe la
  fiche ; la clé de relevé porte les documents écartés (une admission après coup fait relever la carte) et les
  genres lus en entier.
- Gardé par `check_carte` [L4] et ses mutations dans `negatif_carte.sh`.

## La recherche ciblée (lot 4, 2026-12-12 ; contrat 1.6.0, référentiel 1.9.0 ; M2 contrat 1.1.0)

*Ce que ferait un vrai fonds* : l'analyste ne demande pas « une liste de produits » au hasard ; il cherche les produits
de chaque métier que la société publie, puis va chercher ce qu'il n'a pas su placer.

- Chaque demande du référentiel dit comment son document est montré (`lecture`) : `entier` (la présentation),
  `lignes_longues` (une page de produits ne garde JAMAIS ses lignes courtes, quelle que soit sa taille : menus,
  listes de pays). Mesuré sur NVDA : les pages DSX et IGX, lues en entier, fournissaient 20 lignes sur 39.
- La demande `par_metier` (un seul genre, qui doit admettre un sujet au référentiel de M2) devient une demande
  CIBLÉE par métier publié (`dossier.metiers` : membres des axes `axes_des_metiers` de M4, noms distincts, au plus
  `metiers_max`) ; avec moins de deux métiers (une biotech), la demande générique reste. NVDA : quatre (deux axes
  publiés) ; RVMD, SpaceX : la demande générique.
- Après le relevé, chaque nom publié NON COUVERT de la PREMIÈRE carte lue sous la version de la méthode en vigueur
  devient une demande ciblée (`demandes_des_manques`, au plus `manques_max`), lancée dans le même pas. Lire les manques
  sur la première carte et non la dernière fait qu'un manque n'est demandé qu'UNE fois : le relevé suivant (ses
  documents arrivés, la clé change) ne rajoute rien.
- M2 (`Demande.sujet`, contrat 1.1.0) : sur le site, seuls les liens qui portent TOUS les mots du sujet sont lus ; sur
  le web, la requête `requete_sujet` nomme le sujet ; la clé d'une demande sans sujet est inchangée.
- Gardé par `check_carte_dossier` [M], `check_carte` [L4], `check_recueil` [B14] et leurs mutations.
- **Une carte que vous n'avez pas encore relue suit la méthode et les documents en vigueur** (le dossier est arrêté
  pour votre relecture de la carte) : elle se refait quand sa clé a changé, même interrupteur
  `relire_dossier_termine` coupé — seulement si une carte est déjà rangée et que sa clé a changé, jamais pour
  réessayer un échec (`releve_si_perimee`). Une carte relue n'est pas touchée. Et quand la carte doit demander de
  nouveaux documents (`VueCarte.a_demander`), l'étude rouvre son pas : seul ce pas lance les demandes, sans quoi la
  carte attendrait des documents que personne ne demande (trou constaté le 2026-12-12 sur NVDA, arrêté pour
  relecture : la méthode 1.9.0 ne pouvait pas l'atteindre). Gardé par `check_carte_dossier` [N].

## Ce qui n'existe PAS encore

- **Lot 3c** : l'écran (carte, relecture, débats, validation ; lignes surlignées dans le document, valeur de la
  source — K12/K14) et la route d'API de la validation.
- **Lot 4, suite** : le passage réel NVDA, RVMD se fait à la main (`tools/mesurer_carte.sh passage TICKER`,
  plafonné), HORS de la tâche de fond ; `lecteur_carte` n'entre dans `app/main.py` qu'après la relecture des
  cartes (sinon le prochain déploiement relèverait tous les dossiers d'un coup).
  **Ne pas déployer ce code avant** : sans `lecteur_carte`, les trois vrais dossiers (terminés) reprendraient pour le
  pas nouveau et noteraient « carte : aucun modèle » à chaque passage.

## L'écran (lot 3c, 2026-12-12 ; contrat 1.4.0, référentiel 1.5.0)

- `ecran.py` : `pieces_de` (toutes les pièces que l'écran montre), `page_de`, `pieces_a_l_ecran` — par pièce M3 :
  les lignes autour (`ecran.lignes_autour`), les siennes surlignées (au plus `ecran.lignes_citees_max`, coupure
  dite), lues dans la lecture SOUS LAQUELLE elle a été citée ; la page si cette lecture est la courante (sinon
  dit pourquoi) ; `valeur` (M3, au jour de la lecture). Pièce inconnue ou lecture disparue : `manque` nommé.
- `vue_ecran(depot, e, connaissance=, connaissance_depot=)` (les deux ou aucun) : + `pieces`, `regles_validation`
  (bornes du référentiel), `carte.cles` (clé de chaque élément, ce que désignent relecteur et débats).
- Route `app/api/carte_v2.py` ; écran `frontend/components/v2/CarteEmetteur.js`. `ecran` et `version` hors de la
  clé de relevé (`dossier._SECTIONS_SANS_EFFET`).

## Gardé par

- `checks/check_carte.py` (sans base, modèle simulé) + `checks/negatif_carte.sh` — lots 1 et 2.
- `checks/check_carte_api.py` + `checks/negatif_carte_api.sh` — lot 3c (route et vue des pièces, hors ligne).
- `checks/check_carte_dossier.py` + `checks/negatif_carte_dossier.sh` — lots 3a et 3b (sans base, déclencheur
  compris ; [Q] : les demandes, le vrai PDF des programmes de RVMD de bout en bout, une source inconnue jugée et
  déclarée).
- `checks/check_carte_persist.py` + `checks/negatif_carte_persist.sh` — en base (transaction annulée ; négatif sur
  base jetable, code et migration mutés).
- Société fictive et modèle simulé partagés : `checks/_carte_fictive.py`.
- `checks/check_charte_modules.py` (accès, préfixe `profits_`).
