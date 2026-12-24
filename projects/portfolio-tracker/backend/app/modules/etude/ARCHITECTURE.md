# Étude — `app/modules/etude/` (le déclencheur du chef de dossier)

Contrat **1.2.0** (vue d'écran). Construit avec M3 (`roadmap/archive/V3-M3-base-connaissance.md` §2, « Le déclencheur » ;
acceptation K10, K11). **État (2026-11-21) : construit et prouvé hors ligne sur société fictive
; rangement en base (migration 065) prouvé sur base jetable, tâche planifiée câblée (`app/main.py`,
toutes les `intervalle_min` minutes) et exécutée sur base jetable — 064/065 PAS ENCORE APPLIQUÉES en
production. Écran construit le 2026-11-21 (`app/api/etude_v2.py`, section « Étude de la société » de la
page de l'émetteur) et prouvé hors ligne. À construire : les lignes « réel ».**

*Ce que ferait un vrai fonds* : c'est le gérant qui dit quoi analyser ; une fois un titre mis à
l'étude, l'analyste fait avancer son dossier sans qu'on le relance — il relève le courrier, lit ce qui
est arrivé, avance ce qui peut l'être — et ne revient vers le gérant que pour une décision. Il ne
dépense rien sur un dossier que le gérant a mis en pause.

## Ce qu'il rend

Les **sociétés mises à l'étude** (`contrat.EtudeLue`), lues par une seule fonction :
`contrat.lire_etudes(monde)` — l'étude (par qui, quand, pourquoi), le dernier passage qui a fait
quelque chose, l'état du dossier en clair.

## Un passage (`contrat.passer`, `contrat.traiter_les_dossiers`)

1. Non mis à l'étude → rien (`non_etudie`). Un autre passage tient le dossier → rien (`deja_en_cours`).
2. **Relever** (payant) — sauf dossier en pause de dépense ou terminé : les collectes lancées pour CE
   dossier (M2), le jugement des sources inconnues rencontrées pour CE dossier (M2 → M1).
3. **Lire** (gratuit, même en pause) : les documents arrivés sont mis en lecture (M3).
4. **Avancer et ranger dans UNE transaction** : l'état du dossier (chef de dossier) et ce que ses pas
   ont décidé (demandes à lancer, dépense déclarée) ensemble ou pas du tout.

Une panne en 2 ou 3 se dit dans le passage (`Passage.detail`) et n'empêche pas la 4. Seuls les
passages qui ont fait quelque chose sont notés. **Un passage qui dépasse sa durée** (référentiel,
`passage.delai_par_dossier_s`) est arrêté et noté `interrompu` (contrat 1.1.0) : ce qui était en
transaction est annulé, le verrou rendu, les autres dossiers passent, le suivant reprend — un blocage
ne reste jamais muet.

**La tâche planifiée** (`app/main.py`, `_passage_des_etudes`) construit le monde par
`contrat.monde_en_base` (tous les dépôts sur une connexion, les outils et l'évaluateur avec les clefs du
service ; sans clef de recherche, rien de payant et le passage le dit). Une seule instance à la fois.

**Le parcours** (`coeur.parcours`) : fiche → collecte des besoins → suivi de l'évaluation des sources
(après la collecte) → mise en lecture (après la collecte) → comptes (M4, après la collecte ; lot 4,
2026-12-05). Chaque module accepté y ajoutera son pas. **Les comptes s'établissent au passage** (étape 3 bis,
gratuite, même en pause) tant que leur pas n'est pas fait : `comptes.vue_comptes` lit le recueil, et ce que
les comptes demandent au fil du dossier part dans l'envoi rangé avec l'état (étape 4). Depuis le lot 5 de M4
(2026-12-05), le passage lit la correction de famille en vigueur (`comptes.correction_en_vigueur`) avant
d'établir, et **classe** les comptes établis (`comptes.ranger`, dans sa propre transaction ; une version de
plus seulement s'ils ont changé) — `Monde.comptes`, `monde_en_base` le construit. Les comptes ne sont pas
relus (`lecture_humaine.comptes` = false) : ils sont désormais à l'écran ; rétablir la relecture est votre
décision au passage réel.

**Les besoins** (M3 §2) : chaque module consommateur les déclare dans son référentiel et les rend par
son contrat ; `coeur.rassembler` en fait les demandes (le même genre une fois ; genre inconnu, champ
inconnu, date « depuis » qui ne va pas : refusés avec le module qui l'a déclaré). Aujourd'hui un seul
consommateur : `comptes` (le dernier annuel et ses données structurées). Un consommateur de plus = une
ligne dans `coeur.besoins_des_consommateurs` et son entrée au registre ; ni la collecte, ni la
lecture, ni le chef de dossier, ni le rassemblement ne changent.

**La relecture humaine** (arbitrage du 2026-11-21) : en donnée dans `referentiel.json`
(`lecture_humaine`) ; un interrupteur propre à un pas (« module:pas ») prime sur celui du module. Le
dossier s'arrête une fois, après la collecte ; rétablir une relecture = basculer une valeur.

**Relecture d'un dossier terminé (M5 lot 4, 2026-12-11)** : interrupteur `relire_dossier_termine` au
référentiel. Allumé (la règle de production, arbitrage de l'utilisateur), la lecture des filtres est permise sur
un pas déjà fait ; elle ne se refait que si la clé de lecture a changé (méthode ou documents), et une lecture
dont le chef ne connaît pas la dépense rouvre le pas (`CD.rouvrir`) pour qu'elle soit déclarée. Coupé en phase de
développement : on l'allume le temps d'un passage quand un contrôle d'acceptation exige la relecture.
Garde : `check_filtres_dossier.py` [L], `negatif_filtres_dossier.sh`.

**La carte des sources de profit (M6 lot 3, 2026-12-12, référentiel 1.5.0)** : pas `carte` APRÈS les comptes, la
lecture ET les filtres (le gérant voit le tri avant la dépense). Étape 3 quater : `carte.etablir_au_dossier`, relevé
permis hors pause de dépense, une fois le pas des filtres fait, tant que le pas de la carte ne l'est pas (ou
`relire_dossier_termine` allumé) ; `Monde.cartes` (rangement, `monde_en_base` le construit) et `Monde.lecteur_carte`
(le modèle ; absent, la carte attend et la panne est dite). Une carte relevée de nouveau sur un pas fait rouvre le
pas (et redemande votre relecture). **La relecture de la carte est la seule allumée** (`lecture_humaine.carte` =
true, question 3 → a) : le dossier s'arrête sur l'acte `lecture:carte` ; **`contrat.valider_carte`** range votre
validation (carte vue + débats) chez la carte et enregistre l'acte, dans une transaction. Une carte non lue (aucun
passage, échec) ne se valide pas : l'acte se donne alors par `enregistrer_acte`. Garde : `check_carte_dossier.py`
[B] [L] [K], `negatif_carte_dossier.sh` ; en base : `check_carte_persist.py` [B5].

## Comment c'est construit

```
contrat.py        objets, dépôt (interface + mémoire), Monde (ce qui est injecté), lecture, gestes
coeur.py          besoins, parcours, passage, gestes, lecture
referentiel.json  relecture humaine, noms des pas, durée d'un passage et intervalle de la tâche
depot_base.py     le rangement en base (`etude_etudes`, `etude_passages`, migration 065, ajout seul) et le
                  verrou par dossier : `pg_try_advisory_lock` de SESSION (tient entre connexions, relâché
                  par la base si la connexion meurt ; la même connexion ne le reprend pas)
```

Le `Monde` injecte les dépôts des modules, le rangement de l'état des dossiers, les outils de
collecte, l'évaluateur et la transaction : en mémoire pour les contrôles, une même connexion pour la
tâche planifiée.

## Invariant → assert garant

Contrôle : `checks/check_etude.py` (43) ; test négatif : `checks/negatif_etude.sh` (33 mutations).
L'écran (`vue_ecran`, routes `app/api/etude_v2.py`) : `checks/check_etude_api.py` (24) ; test négatif :
`checks/negatif_etude_api.sh` (12 mutations). L'acte qui vous revient se dit en mots de gérant
(`libelles_actes` du référentiel ; une clé absente garde le libellé du chef de dossier) ; l'auteur des
gestes (`UTILISATEUR`) est ré-exporté du contrat de M1, la route n'importe pas le module de la fiche
(garde F6 de `check_fiche_lue`).
En base : `checks/check_connaissance_persist.py` (mêmes gestes en mémoire et en base ; ensemble ou pas
du tout par vrai ROLLBACK ; verrou entre deux connexions ; ordre des études octet par octet) ; test
négatif : `checks/negatif_connaissance_persist.sh`.

| Invariant | Assert |
|---|---|
| Ni réseau, ni base, ni modèle dans le module | [T0] |
| Besoins : chaque genre une fois ; un troisième module ne change que la donnée ; mal formé → refusé avec son module ; besoin réel des comptes | [K11] |
| Mise à l'étude : refusée sans fiche, une seule étude par société | [K10] |
| Non mis à l'étude : n'avance jamais | [K10] |
| Bout en bout sans geste sauf la relecture de la collecte ; dépense déclarée | [K10] [L1] |
| État et demandes lancées : ensemble ou pas du tout ; le refus se dit | [K10] |
| Deux passages simultanés : le second ne fait rien | [K10] |
| Un passage trop long : arrêté, noté, verrou rendu ; les autres dossiers passent | [K10] |
| Rien de payant sur un dossier en pause, ni par le passage d'un autre dossier | [K10] |
| Gestes : refus nommés | [T1] |
| Journal : seuls les passages utiles ; une panne se dit et n'arrête pas | [T2] |

## Ce qui n'existe pas encore (dit, pas caché)

- **L'écran** : ni bouton « mettre à l'étude », ni gestes (acte, pause, relance) à l'écran.
- **Le libellé de l'acte** de relecture est celui, générique, du chef de dossier (« relire la sortie
  du module « recueil » ») : à dire en mots de gérant à l'écran (« valider les documents trouvés ou
  introuvables »).
- ~~Un dossier terminé ne repart pas quand le parcours s'allonge~~ : traité le 2026-12-05 avec M4 (le chef
  de dossier reprend un dossier terminé pour ses seuls pas nouveaux).
- **L'évaluation des sources** se paie dès que la collecte a rencontré une source, avant que son pas
  soit lancé ; sa dépense est déclarée au dossier quand le pas la suit (bornée : une évaluation par
  source).

## Les contrôles en base pendant que la tâche de fond écrit (2026-12-12, conv. #151)

Depuis que le déclencheur fait avancer de vrais dossiers, la production écrit pendant qu'un contrôle en base tourne.
« Aucun résidu » se compte sur l'univers du test (`checks/_residu.py` : sociétés `FICTIVE-…`, domaines d'essai,
documents fictifs), pour les six contrôles `*_persist` des modules reconstruits. Preuve du compte :
`check_residu_persist.py` [U1]-[U4], `negatif_residu_persist.sh`.

## L'enquête (M8), menée à côté du passage (contrat 1.4.0, 2026-12-24)

`contrat.enqueter` : UN travail d'enquête par société à l'étude, hors de votre pause et de votre arrêt, une fois le classeur établi. Il ne vit pas dans le passage (un travail dure un quart d'heure, le
passage s'arrête à dix minutes) : une tâche planifiée à part, sur sa connexion, sans transaction. Le pas `enquete` du parcours en lit l'avancement et déclare la dépense. Interrupteur `travail_de_fond`,
**coupé** : sans lui, ni pas, ni dépense. Contrôle : `check_fond.py` [F4].
