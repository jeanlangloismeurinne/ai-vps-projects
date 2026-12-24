# Comptes et segments — `app/modules/comptes/`

Contrat **2.9.0** (2026-12-24 : `Comptes.monnaie` et les sociétés européennes, voir ci-dessous ; 2.8.0, 2026-12-21 : le nombre d'actions, M7 lot 6 — voir « Les décomptes » ; 2.6.0 : périodes refaites, `roadmap/V3/M4-reouverture-refaits.md`). Module M4 du plan `roadmap/V3/07-avant-comite.md` ; tri, questions tranchées et
acceptation (C1-C12) : `roadmap/archive/V3-M4-comptes-segments.md`. **État : ACCEPTÉ le 2026-12-05** (C1-C12 tenus, passage réel NVDA, RVMD, SpaceX au contrat 2.5.1 ; relecture humaine laissée débrayée ; option C reportée, `roadmap/V3/07-avant-comite.md`).

*Ce que ferait un vrai fonds* : quelqu'un remet les comptes au gabarit maison, chaque case avec son
origine et le bouclage des totaux, puis lit les ratios maison, toujours calculés de la même façon. Une
banque ne passe pas au gabarit d'un industriel : elle a sa grille, ou elle n'est pas traitée.

## Ce qu'il rend

Les **comptes d'un émetteur** (`contrat.Comptes`), par `contrat.etablir_comptes(faits, emetteur=…,
document=…, code_activite=…, correction=…, rapports=…)`, pure (`rapports` : les données détaillées des
rapports rangées par la collecte, genre `donnees_detaillees_du_rapport`, chacun {document, depot,
publie_le, fichiers}) :

- la **famille** de comptes (`Famille`) : déterminée par le système depuis les comptes publiés, signée
  `systeme` et motivée par l'indice mesuré ; le code d'activité du registre la recoupe (un désaccord est
  dit, il ne change rien) ; votre correction l'emporte, avec son auteur et son motif, et la proposition
  du système reste lisible dans le motif ;
- l'**état** : `reconstitues`, `famille_sans_gabarit` (aucune case), `sans_donnees` ;
- les **cases** (ligne × période), chacune avec son état (`depose`, `par_difference`, `par_somme`,
  `calcule`, `compte_zero`, `non_depose`) et ses origines (document de la collecte, concept, période,
  dépôt) ; les **bouclages** (écart publié avec son montant, jamais absorbé) ;
- les **reclassements** appliqués (`Classement`, origine `exception` ou `regle_generale`) ;
- les **titres de participation** relevés (`Participation`), instant par instant : la ligne du bilan de
  la société qui les contient, le montant, la décision (`deja_hors` : dans une ligne que la grille sort
  déjà du capital ; `separe` : tombés dans un solde « autres … », sortis vers la ligne de participations
  de leur côté du bilan ; `range_ailleurs`, `non_localise`, `non_rapproche`, `refuse` : rien n'est
  séparé, c'est dit), le motif et les faits lus (concept, axes, document et dépôt du rapport) ;
- la **ventilation** (`Ventilation`, lot 3 ; `None` pour une famille sans gabarit ou sans compte) : le
  statut (`ventilee`, `secteur_unique`, `sans_ventilation`), les cellules de la série servie (le
  découpage le plus récent ; `publie`, `passage` = addition vérifiée d'anciens membres, `anterieur` =
  publié dans un découpage antérieur, rendu à part), chacune avec le document et le dépôt du rapport ; les
  **découpages** de chaque axe (un seul, ou plusieurs superposés reconnus par les montants, et les membres
  hors découpage) ; les **raccords** par découpage et les emboîtements ; le **périmètre** de chaque série
  (transitions typées, comparable depuis, ce que la série exclut, acquisitions significatives) ; les
  faits non rattachés (listés), les sous-détails (comptés), les conflits de hiérarchie et les refus ;
- ce qui **manque** (`Manque`), nommé, avec le genre de document de la collecte qui le comblerait.

Les **ratios maison** ne sont pas dans l'objet : `contrat.ratios(comptes)` les recalcule à chaque
lecture ; `contrat.empreinte(comptes)` porte les versions du contrat, du gabarit, du référentiel et des
ratios. `contrat.besoins_initiaux()` : ce que M4 demande pour ouvrir un dossier (lu par `etude`).

## Une société européenne (2026-12-24)

*Ce que ferait un vrai fonds* : l'Europe n'a pas de série unique tenue par un registre, mais un rapport annuel balisé par
exercice. L'analyste les met bout à bout, recopie la note sectorielle (elle n'est pas balisée) et pose l'addition.

- `adaptateurs/donnees_structurees.py` lit les deux formats ; `dossier.lire_entrees` réunit la dernière version de CHAQUE dépôt
  (une seule pièce pour le registre américain, une par exercice pour l'Europe). Une fin de période à minuit se lit la veille.
- Le gabarit (2.2.0) porte les concepts du référentiel international APRÈS les concepts américains, dans chaque recette.
- `adaptateurs/notes.py` : un tableau d'une note n'est retenu que si ses cases s'additionnent au chiffre d'affaires déposé, d'une
  seule façon ; aucun mot n'est interprété, sauf les titres des colonnes, recopiés. La nature de la note, balisée, dit l'axe.
- `Comptes.monnaie` : celle du dernier total de l'actif ; une conversion « pour le lecteur » est écartée.
- Garde : `check_europe.py` [U2] [U3] · `negatif_europe.sh`.

**Limites.** Les comptes SEMESTRIELS européens ne sont pas balisés : le dernier bilan est celui du dernier exercice. Seul le chiffre
d'affaires est lu dans les notes, pas le résultat par secteur. Des frais de développement immobilisés ne sont pas retirés du flux
disponible. Des amortissements déposés sous un nom propre à la société restent « non déposés ».

## Les demandes au fil du dossier (lot 4, C8)

*Ce que ferait un vrai fonds* : l'analyste ouvre le dossier sur le dernier rapport annuel ; en remettant les
comptes au gabarit, il voit ce qui lui manque et le demande à la documentation — d'abord les trimestres
depuis la clôture, puis, pour les seuls bilans qui restent sans détail, les rapports annuels antérieurs.

- `contrat.demandes_au_fil(comptes)` (pur, `coeur.demandes_au_fil`) : les règles du référentiel
  (`demandes_au_fil_du_dossier`) lisent les périodes reconstituées et les **manques datés**
  (`Manque.periodes`, contrat 2.3.0). « La clôture » = fin du dernier exercice (sans exercice : la plus
  ancienne période intermédiaire). Trois conditions, vocabulaire du cœur : `periodes_intermediaires`
  (comptes intermédiaires depuis la clôture, pièces des douze derniers mois et du dernier bilan),
  `manque_depuis_la_cloture` (données détaillées des rapports depuis la clôture), `manque_avant_la_cloture`
  (seuls les rapports annuels, depuis le plus ancien bilan manquant — et seulement quand plus rien ne
  manque depuis la clôture). Une (genre, date) une fois, motifs réunis ; règle mal formée refusée.
- `contrat.vue_comptes(recueil_depot, emetteur)` (`dossier.py`) : lit le recueil par son contrat — les
  données structurées les plus récentes (`adaptateurs/donnees_structurees.py`, format et vocabulaires du
  référentiel `entrees`) et chaque rapport détaillé (pièces d'un même dépôt réunies) —, établit les comptes
  et leurs demandes ; une panne rend `erreur`, elle ne lève pas.
- `contrat.pas_comptes(...)` : le pas déclaré au chef de dossier. Il met ses demandes dans l'envoi
  (`recueil.suivre_demandes`, détenteur du suivi : une demande une fois, une demande en échec relancée
  seulement à l'exécution), reste « en cours » tant qu'une attend, signale une demande lancée en route
  (`Resultat.nouveau` : journalisée), puis « fait » ou « indisponible » si un manque reste (la réserve le
  nomme). Ce que M4 a demandé, depuis quand et à quelle date se lit au journal du dossier et aux passages
  notés par `etude` (option C).

## Le classement des comptes et vos corrections (lot 5, décision du 2026-12-05 : versions + corrections)

*Ce que ferait un vrai fonds* : le dossier de comptes établi est classé, daté ; le refaire classe une
version de plus à côté, jamais une réécriture. Votre correction de la famille est une pièce : qui, quand,
pourquoi ; la plus récente l'emporte.

- `contrat.ranger(depot, vue, le=…)` : classe les comptes d'une vue (et leurs demandes) **s'ils diffèrent de
  la dernière version** (empreinte = JSON canonique, `serialisation.en_texte`) ; A → B → A classe trois
  versions, la dernière fait foi. Une vue en panne ou sans comptes n'est pas classée. Appelé par `etude` à
  chaque passage où les comptes sont établis : tant que leur pas n'est pas fait, puis **quand leur méthode
  change** (`contrat.a_retablir` : aucune version classée, ou la dernière établie sous un autre contrat,
  référentiel ou gabarit — `coeur.methode_perimee`, 2.5.0). Une règle corrigée monte donc la version du
  contrat, sinon elle ne touche jamais un dossier terminé (constaté au passage réel NVDA du 2026-12-05).
  **2.7.0 (M4 rouvert, lot C, le relevé du courrier)** : les comptes portent les pièces lues (`Comptes.entrees`,
  `dossier.entrees`, sans lire les contenus) ; `a_retablir(depot, emetteur, recueil_depot)` les refait aussi quand le
  recueil en porte d'autres — un rapport arrivé par le courrier. Garde : `checks/check_courrier.py` [C5].
- `contrat.lire_comptes_classes(depot, emetteur)` : la version qui fait foi, relue à l'IDENTIQUE
  (`serialisation.depuis_dict`, guidée par les types du contrat — un champ ajouté ne touche pas ce fichier) ;
  les ratios se recalculent dessus, ils ne sont jamais classés.
- `contrat.corriger_famille(...)` : refusée (`CorrectionRefusee`) pour une famille inconnue, sans auteur, signée
  du système, ou sans motif (10 caractères) ; acceptée, elle est classée, puis les comptes sont rétablis avec
  elle (gratuit) et classés. `correction_en_vigueur` est passée à `vue_comptes` par le passage.
- `contrat.vue_ecran(depot, emetteur)` : la version qui fait foi, ses ratios recalculés, le gabarit lisible
  (états et libellés des lignes, dans l'ordre), l'historique des versions, les corrections, les familles.
  Route : `app/api/comptes_v2.py` (GET la vue ; POST `famille` : auteur = l'utilisateur, date du serveur).
  Écran : `frontend/components/v2/ComptesEmetteur.js`, sur la page de l'émetteur.
- Dépôts : `DepotMemoire` (contrôles), `depot_base` → `depot_base.py`, seul fichier à nommer les tables
  `comptes_etablissements` et `comptes_corrections` (migration 066, ajout seul gardé par trigger et privilèges).

## Les périodes refaites par la société (réouverture du 2026-12-20, contrat 2.6.0)

*Ce que ferait un vrai fonds* : quand la société reclasse un client ou change sa présentation, elle refait les
périodes passées ; l'analyste prend la dernière version publiée d'une période, jamais un mélange de deux rapports.
`segments.periodes_refaites` (pur), entre le relevé repris et la vue servie : un rapport publie le cumul depuis
l'ouverture ET le trimestre seul ; leur différence, **dans le même rapport**, est le cumul précédent tel que ce rapport
le voit. S'il diffère de la version d'un rapport plus ancien de plus d'1,5 unité d'arrondi (unité lue sur les
montants, plafond au référentiel `periodes_refaites`), la période est refaite : le rapport récent en donne toute la
vue (parents et enfants du même rapport ; un membre à l'arrondi près garde son chiffre publié), les cellules en écart
portent l'origine `refait`, et chaque refait est nommé (`Ventilation.refaits` : membre, période, ancien, nouveau,
rapports). Le trimestre seul ne devient jamais une période de la série. NVDA réel : T1 FY2027 Hyperscale
37 869 → 43 051, ACIE 37 377 → 32 195 ; T1 FY2026 Hyperscale 17 599 → 22 260 (le tableau de raccord de la société).
Gardé par `check_comptes` [RF] et `negatif_comptes.sh`.

## Les décomptes : le nombre d'actions (2.8.0, gabarit 2.1.0, M7 lot 6)

*Ce que ferait un vrai fonds* : il lit le nombre d'actions que la société publie pour chaque période, sans jamais
l'additionner, et ramène l'historique à la base d'aujourd'hui après une division d'action. Trois lignes `decompte: true`
au gabarit (nombre moyen de base, dilué ; actions en circulation), lues par `socle_comptes.lire_decompte` (détenteur
unique, repris derrière le contrat) : la valeur déposée pour la période exacte (douze mois = le trimestre clos à leur
date) ; à période égale, le dépôt le plus récent. Les divisions se **constatent** (`divisions_constatees`) : une même
période déposée deux fois dans un rapport entier, frontière = premier dépôt refait, tous décomptes de l'émetteur
confondus ; un rapport non entier (émission) ou multiple de mille (erreur d'échelle du balisage) n'en est pas une.
Un point d'avant la frontière est multiplié, la case est « calculé » et dit le facteur et sa preuve (NVDA : ×4 en 2021,
×10 en 2024 ; FY2022 2 535 → 25 350 M). Un décompte n'entre dans aucune équation ni aucun calcul (refusé au
chargement). Gardé par `check_socle_comptes` §13, rougi par `negatif_socle_comptes.sh`.

## Comment c'est construit

```
contrat.py                l'objet de sortie et les fonctions de lecture (délèguent au cœur)
coeur.py                  famille, comptes, titres de participation, manques, ratios, empreinte — pur
participations.py         la règle générale des titres de participation (lot 2) — pure
segments.py               ventilation, découpages superposés, périmètre (lot 3) — pur
dossier.py                les comptes établis depuis le recueil, le pas du chef de dossier (lot 4)
rangement.py              le classement des versions, les corrections, la vue de l'écran (lot 5)
serialisation.py          l'objet `Comptes` en JSON et retour, à l'identique (lot 5)
depot_base.py             les tables `comptes_*` (migration 066) — seul fichier à les nommer
adaptateurs/donnees_structurees.py  le format des données structurées → faits (lot 4)
adaptateurs/balisage.py   le format de balisage : rapports → dépôts du relevé repris (instance, libellés,
                          hiérarchie des membres) ; seul fichier qui touche ce format (charte [C7])
rapport_detaille.py       lecteur des données détaillées d'un rapport (faits avec axes, arbres de calcul) ;
                          `separer` reconnaît l'instance (détenteur unique, lu aussi par l'adaptateur)
referentiel.json          besoins initiaux, familles, exceptions, titres de participation, format des
                          rapports (espaces de noms), ventilation (axes), découpages superposés, manques
gabarit_generaliste.yaml  le gabarit de la famille généraliste (2.0.0, repris de l'ancien 1.1.0)
```

**La règle des titres de participation** (`participations.py`, en tête le détail) : pour chaque
instant de bilan couvert par un rapport (fait foi celui qui SITUE le plus de titres, puis qui en
MENTIONNE le plus, puis que le bilan clôt, puis le plus récent — 2.5.1, passage réel NVDA du 2026-12-05 :
un rapport postérieur ne reprend un bilan qu'en comparatif, avec moins de détail, et un rapport muet ne
fait pas taire un montant nommé ailleurs), les feuilles de l'arbre de calcul
sous le total de l'actif sont les lignes du bilan de la société ; les titres détenus dans chacune se
lisent (a) parce que la ligne EST un concept de titres, (b) par l'axe « emplacement au bilan » (membre
standard du référentiel, ou membre propre que la ligne déclare pour toute sa valeur), (c) par la ligne
déclinée sur un axe d'instrument ; la ligne du gabarit qui lisait cette ligne au premier passage décide
(déjà hors du capital / séparés / rangés ailleurs). Garde : ce qui est séparé vers une ligne ne dépasse
jamais le solde « autres … » qui l'absorbait. Les cases séparées entrent dans une seconde
reconstitution (`socle_comptes.reconstituer(imposees=…)`). Un instant sans rapport : rien n'est séparé
(le côté prudent) et le manque `titres_non_lus` est nommé avec le genre qui le comble.

**La ventilation** (`segments.py`, en tête le détail) : le relevé et la vue servie de l'ancien système,
appelés avec le gabarit de la famille, la section `ventilation` du référentiel et les comptes reconstitués
(périodes, totaux) ; puis, axe par axe, les **découpages** : sur la ligne qui doit retomber (le chiffre
d'affaires), si le premier niveau dépasse le total publié, chaque ensemble d'au moins deux membres qui y
retombe à TOUTES les périodes où ses membres sont publiés est un découpage (recherche bornée par
`max_membres`) ; chacun est raccordé à part, un membre d'aucun découpage est « hors découpage ».
L'invariant du chiffre d'affaires rompu sur un tel axe est expliqué par ses découpages ; sinon il reste un
refus, et un chiffre d'affaires qui ne retombe pas est le manque `ventilation_non_raccordee`.

**Repris derrière le contrat** (au registre, `reprises`) : `app.knowledge.socle_comptes` (la
reconstitution au gabarit, appelée avec le gabarit et les exceptions de CE module, et les périodes
choisies par le module) et `app.knowledge.ratios_maison` ; au lot 3, `app.knowledge.ventilation` (le
relevé, avec le référentiel de CE module), `app.knowledge.ventilation_xbrl` (lecteurs purs, appelés par
l'adaptateur seulement), `app.knowledge.perimetre` (vue servie, transitions, signal d'acquisition) et
`app.contracts.ventilation_schema` (validation de la section `ventilation`). L'ancien référentiel
`ventilation_publiee.yaml` 1.0.0 reste figé pour l'ancien enchaînement : M4 a sa copie, à corriger des
deux côtés tant que l'ancien enchaînement vit. L'ancien gabarit (`socle_comptes.yaml` 1.1.0)
et l'ancien fichier de reclassements par société restent figés pour l'ancien enchaînement et partent
avec lui : ils ne sont plus lus par M4.

Changements à l'ancien code, rétrocompatibles : `socle_comptes.reconstituer` accepte `periodes=` (M4 y
passe le dernier bilan d'une société qui n'a encore aucun exercice, C10) et `imposees=` (les cases des
titres de participation établies par la règle, lot 2).

## Invariant → assert garant

Contrôle : `checks/check_comptes.py` (société fictive + fixtures réelles NVDA, RVMD, MSFT, JPM, et les
données détaillées réelles des rapports annuels NVDA et MSFT, `checks/fixtures/comptes/*_rapport_detaille.json`,
réduites aux faits utiles ; sans base ni réseau). Preuve qu'il rougit : `checks/negatif_comptes.sh`
(77 mutations). Côté collecte, le genre `donnees_detaillees_du_rapport` : `check_recueil.py` [B12].

| Acceptation | Invariant | Assert |
|---|---|---|
| — | ni réseau, ni base, ni modèle dans le module | `[T0]` |
| C1 | aucun concept comptable dans le code (vocabulaire du gabarit et du référentiel, plus un filet de forme) ; une famille ou une ligne de gabarit ajoutée ne touche aucun code | `[C1]` |
| C2 | états et origines des cases ; écart publié avec son montant ; NVDA et RVMD réels : cinq exercices, aucun écart | `[C2]` |
| C4 | ratios hors de l'objet, recalculés à la lecture ; versions dans l'empreinte | `[C4]` |
| C9 | famille lue dans les comptes (banque fictive, JPM réel → bancaire ; NVDA, RVMD, MSFT → généraliste) ; seuil ; recoupement ; correction ; famille sans gabarit = aucune case | `[C9]` |
| C9 bis (exceptions) | exception appliquée à son émetteur seul, refusée sans motif ni pièce ; plus aucun reclassement NVDA | `[X1]` |
| C9 bis (règle) | le rapport qui situe le plus, puis qui mentionne le plus, puis que le bilan clôt, puis le plus récent (2.5.1 ; quatre formes fictives, dont le rapport muet) ; NVDA réel : 12 886 courants, 22 251 + 4 840 non courants au 25/01/2026, 3 387 au 26/01/2025, 381 non rapprochés nommés, origines (document, dépôt, axes), capital employé −39 977 ; MSFT réel : déjà hors du capital (27 240 placements, 1 616 trésorerie), rien séparé, rien de non rapproché ; formes fictives : ligne propre, emplacement standard, emplacement propre déclaré par sa ligne, placements déclinés par instrument, emplacement inconnu, plus que le solde, ligne lue par une autre ligne, deux concepts au même emplacement (jamais additionnés), total non rapproché, rapport illisible, instant sans rapport, rapport le plus récent ; aucune exception par société vers ces lignes | `[P]` |
| C10 | un trimestre seul : dernier bilan et manque nommé ; aucune donnée : manque et genre qui le comble ; moins de cinq exercices : nommé | `[C10]` |
| C5 | NVDA réel : quatre axes, chaque axe raccordé à 215 938 (et 302 970 sur douze mois) ; chaque cellule dit son rapport ; faits non rattachés listés, sous-détails comptés ; le résultat sectoriel qui dépasse (−8 910) est dit sans être un manque ; RVMD réel : secteur unique ; aucun rapport, rapport illisible, chiffre d'affaires non raccordé : manques nommés | `[V]` |
| C6 | deux découpages superposés fictifs (Produits / Services et le détail) : reconnus, reliés (« Produits = A + B + C »), raccordés à part, jamais additionnés ; membre transversal hors découpage ; ensemble qui ne retombe qu'à une période écarté ; trop de membres : nommé ; NVDA réel sans fichier de hiérarchie : les montants rebâtissent « Data Center » / « Compute + Networking » ; avec sa hiérarchie : rien de superposé | `[D]` |
| C8 | la règle (fictive, NVDA et RVMD réels) ; le pas conduit par le chef (lancées et journalisées, suivies sans bruit, une de plus en route journalisée, une fois chacune, échec relancé une fois, panne nommée, dossier terminé repris quand le parcours s'allonge, pause jamais levée) ; bout en bout par `etude` : vague depuis la clôture, puis remontée aux rapports annuels, dossier terminé sans bilan non lu — `checks/check_comptes_dossier.py` (33), `checks/negatif_comptes_dossier.sh` (28 mutations) | `[F]` `[N]` `[P]` `[B]` |
| lot 5 | la forme classée relue égale (NVDA, RVMD, MSFT, JPM réels ; NaN refusé) ; une version par changement, A → B → A ; ratios jamais classés ; corrections refusées/acceptées, la plus récente l'emporte ; vue de l'écran et gabarit lisible ; passage qui classe et applique la correction ; pas fait, méthode changée : refaits une fois ; route (422, 409, auteur, imports) — `checks/check_comptes_classement.py` (40), `negatif_comptes_classement.sh` (28) ; en base : mêmes gestes en mémoire et en base, ajout seul, contraintes, codec JSON, passage — `checks/check_comptes_persist.py` (57 sur base jetable), `negatif_comptes_persist.sh` (code 4, migration 13) | `[S]` `[V]` `[F]` `[E]` `[B]` `[A]` ; `[B0]`-`[B5]` |
| C7 | NVDA réel : activités (addition vérifiée Edge Computing 2024 = 13 397, découpage antérieur à part), zones (rupture, comparable depuis le 28/01/2024, exclusions dites) ; fictif : regroupement typé et rebâti, rupture jamais comblée, acquisition significative au seuil du référentiel | `[R]` |

## Limites — ce que la garde ne voit PAS

- **Les demandes au fil du dossier** sont éprouvées sur une collecte simulée : le passage réel (combien de
  dépôts « récents » le registre liste, la taille des rapports détaillés dans la durée d'un passage) est au
  lot 5. Une pièce de contenu identique dans deux dépôts n'est rangée qu'une fois (empreinte du contenu),
  sous le premier : ses rapports réunis par dépôt la perdraient pour le second (les fichiers réels portent
  leur date, constaté sur NVDA et MSFT ; non éprouvé au-delà). Si la vague depuis la clôture ne rend pas le
  dernier bilan, M4 ne remonte pas aux rapports annuels (le manque reste nommé) : le côté prudent.
- Un dossier « fait » ne redemande rien quand un nouveau trimestre paraît : la mise à jour d'un dossier
  vivant n'est pas construite.

- **Découpages superposés** : reconnus sur le chiffre d'affaires seulement ; un axe superposé ET redécoupé
  la même année n'est pas éprouvé (le périmètre traite alors tous les membres de premier niveau comme un
  seul découpage). Deux ensembles qui retombent par coïncidence à TOUTES leurs périodes passeraient pour
  des découpages (rare sur plusieurs exercices ; plausible sur une seule période publiée). Aucune société
  réelle à découpages superposés n'est en fixture (Apple, Microsoft : formes fictives, principe 4) ; la
  preuve réelle est NVDA privé de sa hiérarchie.
- **La ventilation réelle** est éprouvée sur les fixtures d'octobre (NVDA : trois rapports ; RVMD : un) ;
  la collecte réelle des rapports détaillés est aux lots 4-5. Un rapport rangé par la collecte AVANT le
  lot 3 n'a ni libellés ni hiérarchie (la collecte ne relit pas un dépôt déjà rangé) : sans hiérarchie, la
  règle des découpages prend le relais par les montants (voir NVDA ci-dessus), les libellés sont les noms
  bruts. Aucun n'est en base au 2026-11-29.

- **La fixture JPM** est l'ancienne fixture (restreinte aux concepts de l'ancien gabarit) plus les dépôts
  de clientèle relevés le 2026-11-28 : elle prouve la famille, pas des comptes bancaires.
- **Les titres de participation** ne sont séparés qu'aux instants couverts par un rapport détaillé
  collecté ; un rapport annuel couvre deux bilans. Tant que les rapports antérieurs ne sont pas demandés
  (lot 4, C8), un ratio sur trois exercices mêle des bilans séparés et non séparés : c'est dit dans le
  manque `titres_non_lus`, pas corrigé.
- **Le rapprochement** (`non_rapproche`) est un signal, pas une preuve : un total de titres sans
  emplacement est « expliqué » s'il égale un relevé, leur somme, ceux de son concept, ou tient dans une
  ligne de placements déjà hors du capital — des titres de même montant qu'un relevé sans en être
  passeraient. Il ne change aucun chiffre.
- **Deux concepts de titres au même emplacement** : le plus grand est retenu, jamais leur somme (ils
  désignent souvent les mêmes titres) — des titres distincts déclarés ainsi seraient sous-séparés (côté
  prudent).
- **Les fixtures des rapports** sont réduites aux faits utiles : le lecteur est éprouvé sur la forme
  réelle des fichiers, pas sur leur taille (11 Mo pour Microsoft) — le passage réel est au lot 5.
- **L'indice de famille** se lit au dernier bilan seulement ; un concept non déposé compte zéro (une
  société non financière ne dépose pas de dépôts de clientèle) — une fixture tronquée ferait donc une
  banque « généraliste ».
