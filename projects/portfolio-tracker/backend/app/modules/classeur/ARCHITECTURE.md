# Le classeur — `app/modules/classeur/` (M7)

Contrat **1.0.0**, référentiel **1.0.0**. Dossier d'ouverture, tri, acceptation H1-H13 et arbitrages du 2026-12-19 :
`roadmap/V3/M7-modele-entreprise.md`. **État : lot 1 construit hors ligne le 2026-12-19** (contrat et cœur, purs).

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

## Ce qui n'existe PAS encore

Tables `chiffrage_*`, rangement, pas du chef de dossier (lot 2) ; gestes typés avec aperçu (changer de méthode, fixer
une case avec motif) et écran (lot 3) ; axes de suivi des coûts (l'étape « axes » de M6 doit recevoir l'angle
« coût ») ; ventes au pic comme poids d'une ligne qui ne vend pas encore (M8).

## Gardé par

`checks/check_classeur.py` (société fictive + NVDA, RVMD, SpaceX copiés de la base le 2026-12-19,
`checks/fixtures/classeur/`) ; `checks/negatif_classeur.sh`. Affichage en texte, gratuit :
`tools/montrer_classeur.py carte.json comptes.json`.
