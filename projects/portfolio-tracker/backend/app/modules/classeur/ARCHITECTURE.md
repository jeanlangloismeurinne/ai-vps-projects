# Le classeur — `app/modules/classeur/` (M7)

Contrat **1.2.0**, référentiel **1.1.0**. Dossier d'ouverture, tri, acceptation H1-H13 et arbitrages du 2026-12-19 :
`roadmap/V3/M7-modele-entreprise.md`. **État : lots 1 et 2 en production le 2026-12-19** (contrat et cœur purs ; rangement par empreintes, pas du chef de
dossier, migration 071) ; **lot 3 construit le même jour** (vos gestes rejoués à la lecture, route, écran ; migration 072
appliquée à la production).

*Ce que ferait un vrai fonds* : la carte relue, l'analyste ouvre le classeur — une ligne par source de profit, sous
chacune la méthode qui la chiffrera ; la première colonne calée sur les comptes publiés, puis chaque trimestre publié
depuis ; la liste des cases vides, chacune avec son poids, que la recherche (M8) ira remplir. Il ne remplit rien au
jugé ; quand une donnée manque, M8 change de méthode pour la ligne (jamais d'invention), avec bas, central, haut.

## Ce qui existe (lot 1)

- `contrat.etablir(carte, gestes, comptes, specialite=…)` — pure, sans dépense. Lit la carte de M6 et vos corrections
  (`Carte.rejouer`) et les comptes de M4, par leurs contrats seulement.
- **Colonnes** (`coeur.colonnes_publiees`) : le dernier exercice avec un chiffre d'affaires publié ; puis chaque cumul
  publié depuis (raccords « total » de la ventilation) : un cumul de trois mois est un trimestre, deux cumuls
  successifs donnent le trimestre qui les sépare (`difference_de_cumuls`), un cumul indécomposable reste une
  `periode`. Projection : `horizon` du référentiel (cinq ans détaillés, cinq de convergence).
- **Lignes** (`coeur._lignes`) : l'arbre de la carte retenue ; une ligne de plateformes par métier qui en a ; une
  ligne avec sous-lignes = leur somme ; les éléments « dans son métier » rappelés ; les écartés listés. Une ligne
  créée par une correction (scindée) prend le statut de sa ligne d'origine, sinon de sa parente (signalé).
- **Membres publiés** (`coeur.relier`) : un métier porte ses segments (carte) ; un sous-marché est relié à un enfant
  publié du membre de son métier par la règle de noms de la carte (`m6.membre_du_nom` : même forme, ou sigle du
  libellé — « ACIE » ; ambigu : jamais tranché). La règle de noms reste détenue par la carte.
- **Cases de base** (`coeur._cases_de_base`), colonne par colonne, de haut en bas : publié (avec pièce), seule ligne
  qui vend sous un total = différence (`par_difference`), statut qui ne vend pas = zéro (`pas_encore_vendu`),
  plusieurs lignes qui vendent sans détail = `part_a_estimer` (vide) + `Contrainte` (somme = parent ou reste) —
  jamais réparties au prorata. `Raccord` par colonne ; `Pont` quand le découpage retenu n'est pas publié dans la
  colonne (les autres découpages publiés montrés).
- **Méthodes** : `methode_de_depart` au référentiel par statut ; un kit de spécialité la remplace statut par statut.
  Une méthode est un objet de la ligne (`Ligne.methodes`, historique, la dernière en vigueur).
- **Coûts** (`coeur._couts`) : au niveau de la société, lignes du référentiel ; méthode de départ part du chiffre
  d'affaires, ou montant annuel au-delà de `part_au_plus` (société qui vend peu ou rien), motif dit.
- **Hypothèses** : une case vide par moteur (par année détaillée pour un moteur annuel) et par variable de
  convergence ; **commande** de M8 triée par poids (part de la dernière colonne publiée ; une part à estimer pèse
  au plus son parent ; ce qui ne vend pas encore : poids inconnu ; un coût : son montant sur le plus grand du
  chiffre d'affaires et du total des coûts), débats de la carte attachés.
- **Suivis** : les axes de suivi de la carte, hors somme, avec les lignes qu'ils informent.

## Ce qui existe (lot 2 : le classeur dans le dossier — H9, H11)

- **Clé de rangement** (`contrat.cle`, `coeur.cle`) : l'empreinte de la **carte retenue** (relevée + corrections de votre
  validation, lues par le contrat de M6 : `carte_en_vigueur`, `validation_en_vigueur`) + celle des **comptes** (contrat de
  M4) + la spécialité + les versions du contrat et du référentiel du classeur. Calculée SANS établir le classeur ; même
  clé : rien n'est refait ni rangé ; une composante change : un nouveau classeur est rangé À CÔTÉ, l'ancien reste lisible
  (`classeurs_ranges`). Le classeur « en vigueur » est celui dont la clé est celle des entrées d'aujourd'hui
  (`classeur_en_vigueur`), pas le dernier rangé : des entrées remises comme avant retrouvent leur classeur.
- **Rangement** (`rangement.py`, `depot_base.py`, `DepotMemoire`) : une table, `chiffrage_classeurs` (migration 071,
  ajout seul, une clé par émetteur) ; le classeur est rangé tel qu'établi (`serialisation.py`) avec la carte vue chez M6
  (rang, empreinte) et le nombre de corrections rejouées, relu à l'identique. `coeur.defauts` : ce que le contrat refuse
  (H6, états) — refusé avant la base (`ClasseurRefuse`) ET par les CHECK de la migration (un champ absent est refusé :
  COALESCE). `depot_base.py` est le seul fichier à nommer la table.
- **Au dossier** (`dossier.py`) : `etablir_au_dossier` — gratuit ; attend (dit pourquoi) sans comptes, sans carte lue
  (`sans_carte` : rien à chiffrer), sans votre validation de LA carte en vigueur ; `validation_requise` faux (lecture
  humaine de la carte coupée — arbitrage du 2026-12-19) : la carte relevée suffit, mais les corrections de votre
  dernière validation sont rejouées même si elle portait sur une carte plus ancienne ; celles qui ne s'appliquent plus
  sont nommées dans les signaux du classeur (réserve), jamais abandonnées en silence (`_entrees`, détenteur unique). `pas_classeur` : pas du chef de dossier APRÈS
  le pas de la carte (dont votre validation est la lecture humaine), dépense nulle ; fait (bilan), indisponible (comptes
  sans base : le manque de M4 nommé ; carte jamais lue), en cours, échec nommé. Le déclencheur (`etude`, étape 3
  quinquies) l'établit à chaque passage (même en pause : gratuit) et rouvre le pas déjà fait quand une clé neuve est
  rangée (carte revalidée, comptes changés) ; la carte refaite le rouvre par dépendance et redemande votre validation.

## Ce qui existe (lot 3 : vos gestes, la route, l'écran — H9 seconde moitié, H10, H12)

- **Gestes typés** (`contrat.Geste`, `gestes.py`) : `changer_methode` (une méthode du catalogue du référentiel pour le
  genre de la ligne ; jamais sur une ligne somme de ses sous-lignes), `saisir` (bas ≤ central ≤ haut sur une hypothèse
  vide ou une part à estimer — origine `saisi`, motif dans la formule ; un chiffre publié ou calculé ne se saisit
  jamais), `hors_commande` (l'hypothèse sort de la commande de M8, reste vide). Chacun motivé (`gestes.motif_min`) et
  qualifié comme les corrections de la carte.
- **Le classeur retenu** (`contrat.retenir`, pure) = le classeur rangé + vos gestes en vigueur, rejoués un par un
  (appliqué, déjà acquis, conflit nommé dans les signaux) ; la commande de M8 recalculée (`coeur.commande`), les parts
  saisies confrontées au montant publié (signalé). Le classeur rangé n'est jamais réécrit : supprimer `gestes.py` rend
  le classeur établi (principe 3). Rejoué sur chaque classeur refait.
- **Le journal** (`chiffrage_gestes`, migration 072, ajout seul) : un geste, ou l'annulation motivée d'un geste
  antérieur. `ranger_geste` refuse (motif nommé, rien d'écrit) un geste mal formé, sans qualification, sans effet, en
  conflit, ou posé sur un classeur refait depuis celui que vous avez vu ; `apercu` n'écrit rien.
- **La lecture de l'écran** (`vue_au_dossier`, `etude.classeur_du_dossier`) : mêmes entrées et même clé que le passage,
  sans rien ranger ; `vue_ecran` sert le classeur retenu, le journal avec le sort de chaque geste, les méthodes et
  variables du référentiel. Route : `app/api/classeur_v2.py` ; écran : `frontend/components/v2/ClasseurEmetteur.js`.

## Réouverture du 2026-12-20 (référentiel 1.2.0)

- Une période refaite par la société (origine `refait` chez M4 2.6.0) est lue comme un chiffre publié ; sa case le dit
  (formule et pièce).
- **L'ancien découpage pour le même membre** : quand le découpage retenu n'a rien à une période (NVDA exercice 2026),
  le chiffre que M4 range `anterieur` sous le MÊME membre que la ligne est repris, marqué « ancien découpage » ; la
  ligne restante tombe par différence (Edge 2026 = 22 201). Les anciens noms de la carte ne sont PAS sommés : sur
  NVDA ils mêlent un secteur (Graphics) et des marchés et oublient OEM (619 M$) — leur somme serait fausse.

## Ce qui n'existe PAS encore

Le report des hypothèses d'une ligne scindée ou fondue par la carte (aujourd'hui : conflit nommé, à reprendre à la main) ;
axes de suivi des coûts (l'étape « axes » de M6 doit recevoir l'angle « coût ») ; ventes au pic comme poids d'une ligne
qui ne vend pas encore (M8). Passage réel NVDA, RVMD et tri soldé : lot 4.

## Gardé par

`checks/check_classeur.py` (société fictive + NVDA, RVMD, SpaceX copiés de la base le 2026-12-19,
`checks/fixtures/classeur/`) ; `checks/negatif_classeur.sh` ; lot 2 : `checks/check_classeur_persist.py` (base jetable, transaction annulée) et
`checks/negatif_classeur_persist.sh` (mutations du code ET de la migration), `check_chef_de_dossier` [D14] ; lot 3 :
`checks/check_classeur_gestes.py` (pur, mémoire, variante de la lecture coupée, route, écran) et
`checks/negatif_classeur_gestes.sh` ; `checks/check_classeur_gestes_persist.py` (base, transaction annulée) et
`checks/negatif_classeur_gestes_persist.sh` (mutations du dépôt ET de la migration 072). Affichage en texte, gratuit :
`tools/montrer_classeur.py carte.json comptes.json`.
