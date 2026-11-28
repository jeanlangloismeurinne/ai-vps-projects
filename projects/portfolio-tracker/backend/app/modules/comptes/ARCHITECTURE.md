# Comptes et segments — `app/modules/comptes/`

Contrat **2.1.0**. Module M4 du plan `roadmap/V3/07-avant-comite.md` ; tri, questions tranchées et
acceptation (C1-C12) : `roadmap/V3/M4-comptes-segments.md`. **État : lots 1 et 2 construits hors ligne le
2026-11-28** (comptes au gabarit, famille de comptes, ratios, exceptions, manques ; règle générale des
titres de participation, C9 bis). Pas encore : la ventilation (C5, C6), le périmètre (C7), les demandes
au fil du dossier (C8), le rangement en base (préfixe `comptes_`, migration 066) et l'écran (C11).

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
- ce qui **manque** (`Manque`), nommé, avec le genre de document de la collecte qui le comblerait.

Les **ratios maison** ne sont pas dans l'objet : `contrat.ratios(comptes)` les recalcule à chaque
lecture ; `contrat.empreinte(comptes)` porte les versions du contrat, du gabarit, du référentiel et des
ratios. `contrat.besoins_initiaux()` : ce que M4 demande pour ouvrir un dossier (lu par `etude`).

## Comment c'est construit

```
contrat.py                l'objet de sortie et les fonctions de lecture (délèguent au cœur)
coeur.py                  famille, comptes, titres de participation, manques, ratios, empreinte — pur
participations.py         la règle générale des titres de participation (lot 2) — pure
rapport_detaille.py       lecteur des données détaillées d'un rapport (faits avec axes, arbres de calcul)
referentiel.json          besoins initiaux, familles, exceptions, titres de participation, format des
                          rapports (espaces de noms), manques
gabarit_generaliste.yaml  le gabarit de la famille généraliste (2.0.0, repris de l'ancien 1.1.0)
```

**La règle des titres de participation** (`participations.py`, en tête le détail) : pour chaque
instant de bilan couvert par un rapport (le plus récent fait foi), les feuilles de l'arbre de calcul
sous le total de l'actif sont les lignes du bilan de la société ; les titres détenus dans chacune se
lisent (a) parce que la ligne EST un concept de titres, (b) par l'axe « emplacement au bilan » (membre
standard du référentiel, ou membre propre que la ligne déclare pour toute sa valeur), (c) par la ligne
déclinée sur un axe d'instrument ; la ligne du gabarit qui lisait cette ligne au premier passage décide
(déjà hors du capital / séparés / rangés ailleurs). Garde : ce qui est séparé vers une ligne ne dépasse
jamais le solde « autres … » qui l'absorbait. Les cases séparées entrent dans une seconde
reconstitution (`socle_comptes.reconstituer(imposees=…)`). Un instant sans rapport : rien n'est séparé
(le côté prudent) et le manque `titres_non_lus` est nommé avec le genre qui le comble.

**Repris derrière le contrat** (au registre, `reprises`) : `app.knowledge.socle_comptes` (la
reconstitution au gabarit, appelée avec le gabarit et les exceptions de CE module, et les périodes
choisies par le module) et `app.knowledge.ratios_maison`. L'ancien gabarit (`socle_comptes.yaml` 1.1.0)
et l'ancien fichier de reclassements par société restent figés pour l'ancien enchaînement et partent
avec lui : ils ne sont plus lus par M4.

Changements à l'ancien code, rétrocompatibles : `socle_comptes.reconstituer` accepte `periodes=` (M4 y
passe le dernier bilan d'une société qui n'a encore aucun exercice, C10) et `imposees=` (les cases des
titres de participation établies par la règle, lot 2).

## Invariant → assert garant

Contrôle : `checks/check_comptes.py` (société fictive + fixtures réelles NVDA, RVMD, MSFT, JPM, et les
données détaillées réelles des rapports annuels NVDA et MSFT, `checks/fixtures/comptes/*_rapport_detaille.json`,
réduites aux faits utiles ; sans base ni réseau). Preuve qu'il rougit : `checks/negatif_comptes.sh`
(54 mutations). Côté collecte, le genre `donnees_detaillees_du_rapport` : `check_recueil.py` [B12].

| Acceptation | Invariant | Assert |
|---|---|---|
| — | ni réseau, ni base, ni modèle dans le module | `[T0]` |
| C1 | aucun concept comptable dans le code (vocabulaire du gabarit et du référentiel, plus un filet de forme) ; une famille ou une ligne de gabarit ajoutée ne touche aucun code | `[C1]` |
| C2 | états et origines des cases ; écart publié avec son montant ; NVDA et RVMD réels : cinq exercices, aucun écart | `[C2]` |
| C4 | ratios hors de l'objet, recalculés à la lecture ; versions dans l'empreinte | `[C4]` |
| C9 | famille lue dans les comptes (banque fictive, JPM réel → bancaire ; NVDA, RVMD, MSFT → généraliste) ; seuil ; recoupement ; correction ; famille sans gabarit = aucune case | `[C9]` |
| C9 bis (exceptions) | exception appliquée à son émetteur seul, refusée sans motif ni pièce ; plus aucun reclassement NVDA | `[X1]` |
| C9 bis (règle) | NVDA réel : 12 886 courants, 22 251 + 4 840 non courants au 25/01/2026, 3 387 au 26/01/2025, 381 non rapprochés nommés, origines (document, dépôt, axes), capital employé −39 977 ; MSFT réel : déjà hors du capital (27 240 placements, 1 616 trésorerie), rien séparé, rien de non rapproché ; formes fictives : ligne propre, emplacement standard, emplacement propre déclaré par sa ligne, placements déclinés par instrument, emplacement inconnu, plus que le solde, ligne lue par une autre ligne, deux concepts au même emplacement (jamais additionnés), total non rapproché, rapport illisible, instant sans rapport, rapport le plus récent ; aucune exception par société vers ces lignes | `[P]` |
| C10 | un trimestre seul : dernier bilan et manque nommé ; aucune donnée : manque et genre qui le comble ; moins de cinq exercices : nommé | `[C10]` |

## Limites — ce que la garde ne voit PAS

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
