# Le classeur — `app/modules/classeur/` (M7)

Contrat **1.3.0**, référentiel **1.3.0** (lot 5, 2026-12-21). Dossier d'ouverture, tri, acceptation H1-H13 et arbitrages du 2026-12-19 :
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

## Lot 5 (2026-12-21) : le bas du classeur, les repères, les approximations, le calage, la triangulation

Arbitrages du 2026-12-21 : `roadmap/V3/M7-modele-entreprise.md` §6. Migration **074** (le genre de ligne « societe »).

- **Lignes de la société** (`coeur._couts`, section `couts` du référentiel) : chaque ligne est un ratio des comptes de
  M4 — `numerateur` (termes, « -x » se soustrait), `denominateur` (défaut : chiffre d'affaires), `instant` (postes de
  bilan à la clôture de l'exercice), `methode`, `genre`. Ajoutées : amortissements, rémunération en actions, **impôt**
  (taux du résultat avant impôt ; montant, motivé, quand ce résultat est négatif), **besoin en fonds de roulement**
  (stocks + créances − fournisseurs, genre `societe`). « Compté zéro » par M4 vaut zéro (`valeur_des_comptes`).
  `Ligne.montant_de_base` porte le montant du dernier exercice (poids dans la commande).
- **Situation financière** (`coeur._situation`, genre `societe`, méthodes fixes — un geste ne les change pas) :
  trésorerie nette au dernier bilan, dans la colonne de sa date ; **mois de survie** si le flux de trésorerie
  disponible du dernier exercice est négatif ; émissions nettes d'actions ; nombre d'actions (vide, nommé : M4 ne le
  relève pas) et dilution nette à venir ; flux de trésorerie disponible des comptes ; **repères de l'année 1**
  (prévision de la direction, consensus des analystes sur `reperes.annees_du_consensus` années), poids 1.
- **Approximations** : méthodes-produits au référentiel (`produit`, `approximation`) ; `approximation.dimension` et
  `defauts_des_produits` vérifient à la lecture du référentiel que les dimensions des moteurs (`variables.*.dimension`)
  se composent jusqu'à celle du chiffre d'affaires. **Approximation de départ** (`coeur.approximer`) : une ligne qui
  vend sans AUCUN chiffre publié à sa maille prend `methode_de_depart.approximation_de_depart`, sauf kit ; sans la clé,
  débrayée. Choisir une autre forme = le geste `changer_methode`.
- **Calage** (`approximation.caler`, exporté `contrat.caler`) : lien implicite colonne par colonne, tendance par
  moindres carrés, dispersion des résidus → `stable` / `erratique` / `faible` ; fourchette du lien suivant (tendance
  ± plus grand résidu) ; prédiction de la dernière colonne depuis les autres. Seuils : section `calage`.
  **Prévu contre réalisé** (`decomposer_ecart`) : parts exactes par moteur (logarithmes). Pas encore appelés par le
  dossier : M8 les nourrira (grandeurs observables trouvées).
- **Triangulation** : `Commande.trianguler` si le poids atteint `triangulation.poids_min` (provisoire ; M10 reclassera
  par sensibilité de la valeur).
- Écran : section « Lignes de la société », marque « à trianguler » dans la commande, « changer de méthode » masqué sur
  une méthode fixe.
- Gardé par `checks/check_classeur_approximations.py` [P1]-[P9], rougi par `checks/negatif_classeur_approximations.sh` ;
  `check_classeur_persist` [B0] exige la migration 074.

## Lot 6 (2026-12-21) : le nombre d'actions (référentiel 1.4.0)

*Ce que ferait un vrai fonds* : la valeur par action divise par le nombre d'actions dilué le plus récent ; la dilution à
venir se juge sur la dilution passée. `coeur._nombre_d_actions` lit les comptes de M4 (contrat 2.8.0, lignes
« décompte ») : **le plus grand** du dilué moyen du dernier trimestre et des actions en circulation au dernier bilan,
si ce bilan est à la même date ou plus récent (une société en perte ne compte pas ses options dans le dilué) ; l'autre
chiffre, ou le bilan écarté, est nommé dans la formule ; case hors colonne (grandeur sans période). La **dilution
passée** (`dilution_nette` aux colonnes d'exercice) : dilué moyen d'un exercice ÷ le précédent − 1 ; à venir, la case
reste à remplir (commande de M8). Les noms des lignes de M4 sont au référentiel (`situation_financiere`). Réel :
NVDA 24 186 M (dilution −0,6 %, −1,2 %), RVMD 216,3 M (+48 %, +13 %). Gardé par `check_classeur_approximations`
[P3] lot 6, rougi par `negatif_classeur_approximations.sh`.

## Lot 7 (2026-12-21) : le consensus des analystes (contrat 1.4.0, référentiel 1.5.0, migration 075)

*Ce que ferait un vrai fonds* : il confronte son année 1 au consensus d'un fournisseur, daté, avec le nombre
d'analystes et la fourchette. Arbitrage de l'utilisateur : un agrégateur gratuit d'abord, la presse ensuite, jamais une
offre payante (`roadmap/V3/M7-modele-entreprise.md` §8). Le pas `consensus` (`dossier.pas_consensus`, après la
collecte, personne ne l'attend) demande le genre `consensus_des_analystes` à M2 ; `dossier.consensus_du_recueil` lit
la dernière réponse (document **admis** seulement ; sinon le manque nommé) ; `coeur.cases_du_consensus` lit le document
par le code selon les champs de son adaptateur au référentiel (`reperes.lecture_du_consensus`) : une année reçoit
l'exercice dont la clôture tombe à moins de `ecart_de_cloture_jours`, jamais un voisin ; origine
`prevu_par_un_tiers` (bas ≤ moyenne ≤ haut, pièce : document, adresse, analystes, jour du relevé). L'empreinte du
document entre dans la clé (`Classeur.consensus`) : un consensus relevé de nouveau (courrier) refait le classeur ;
sans consensus, la clé d'avant le lot 7 est inchangée. Un article de presse (7b) : case vide, « chiffre à relever ».
Gardé par `checks/check_classeur_consensus.py` [K1]-[K9], rougi par `checks/negatif_classeur_consensus.sh` ; la
migration 075 par `check_classeur_persist` [B0] [B3], rougie par `negatif_classeur_persist.sh`.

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

## Une ligne vendue commande son chiffre d'affaires (référentiel 1.6.0, 2026-12-23)

Arbitrage de l'utilisateur : méthode de départ `estimation_de_la_ligne` (moteur `chiffre_affaires_estime`, une case par année détaillée, puis la croissance de long terme),
remplie par l'enquête de M8 (`recherche.trajectoire`). `marche_et_part` et les approximations restent au catalogue, par le geste « changer de méthode » ;
`approximation_de_depart` est coupé. Contrôles : `check_classeur.py` [H7], `check_classeur_approximations.py` [P2].

## La dette entière, et le coût qui naît avec la vente (référentiel 1.7.0, 2026-12-24)

- `tresorerie_nette` déduit aussi `autres_financements_portant_interet` : la même dette que les filtres (contrôle « ligne pour ligne »). RVMD : 3 164 → 2 591 M$.
- `suit_les_ventes` (coût des ventes) : quand les ventes publiées sont nulles ou négligeables, la ligne reste une PART des ventes, sans historique montré. En montant, avec un passé
  « nul », le jugement répondait zéro une fois sur deux à la veille d'un lancement. Aucune case vide n'est créée pour les exercices clos : elle serait commandée.
Contrôles : `check_classeur_approximations.py` [P3].

## Une charge jamais déposée est inconnue, pas nulle (1.6.0, 2026-12-25)

M4 compte zéro une ligne absente DANS SES ÉQUATIONS, où le reste la porte. Le classeur la lisait comme un zéro mesuré : les amortissements d'un groupe européen, déposés sous un nom propre, étaient prévus à 0 %.
Une charge qu'aucun exercice ne porte n'a plus d'historique : elle est à estimer, et le classeur le dit. Déposée une seule fois, ses autres zéros valent. Garde : `check_classeur_approximations.py` [P4].
