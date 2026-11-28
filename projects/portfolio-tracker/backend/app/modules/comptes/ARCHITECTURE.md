# Comptes et segments — `app/modules/comptes/`

Contrat **2.0.0**. Module M4 du plan `roadmap/V3/07-avant-comite.md` ; tri, questions tranchées et
acceptation (C1-C12) : `roadmap/V3/M4-comptes-segments.md`. **État : lot 1 construit hors ligne le
2026-11-28** (comptes au gabarit, famille de comptes, ratios, exceptions, manques). Pas encore : la
règle générale des titres de participation (C9 bis), la ventilation (C5, C6), le périmètre (C7), les
demandes au fil du dossier (C8), le rangement en base (préfixe `comptes_`, migration 066) et l'écran (C11).

*Ce que ferait un vrai fonds* : quelqu'un remet les comptes au gabarit maison, chaque case avec son
origine et le bouclage des totaux, puis lit les ratios maison, toujours calculés de la même façon. Une
banque ne passe pas au gabarit d'un industriel : elle a sa grille, ou elle n'est pas traitée.

## Ce qu'il rend

Les **comptes d'un émetteur** (`contrat.Comptes`), par `contrat.etablir_comptes(faits, emetteur=…,
document=…, code_activite=…, correction=…)`, pure :

- la **famille** de comptes (`Famille`) : déterminée par le système depuis les comptes publiés, signée
  `systeme` et motivée par l'indice mesuré ; le code d'activité du registre la recoupe (un désaccord est
  dit, il ne change rien) ; votre correction l'emporte, avec son auteur et son motif, et la proposition
  du système reste lisible dans le motif ;
- l'**état** : `reconstitues`, `famille_sans_gabarit` (aucune case), `sans_donnees` ;
- les **cases** (ligne × période), chacune avec son état (`depose`, `par_difference`, `par_somme`,
  `calcule`, `compte_zero`, `non_depose`) et ses origines (document de la collecte, concept, période,
  dépôt) ; les **bouclages** (écart publié avec son montant, jamais absorbé) ;
- les **reclassements** appliqués (`Classement`, origine `exception` dans ce lot) ;
- ce qui **manque** (`Manque`), nommé, avec le genre de document de la collecte qui le comblerait.

Les **ratios maison** ne sont pas dans l'objet : `contrat.ratios(comptes)` les recalcule à chaque
lecture ; `contrat.empreinte(comptes)` porte les versions du contrat, du gabarit, du référentiel et des
ratios. `contrat.besoins_initiaux()` : ce que M4 demande pour ouvrir un dossier (lu par `etude`).

## Comment c'est construit

```
contrat.py                l'objet de sortie et les fonctions de lecture (délèguent au cœur)
coeur.py                  famille, comptes, manques, ratios, empreinte — pur
referentiel.json          besoins initiaux, familles (indices, seuils, codes d'activité), exceptions, manques
gabarit_generaliste.yaml  le gabarit de la famille généraliste (2.0.0, repris de l'ancien 1.1.0)
```

**Repris derrière le contrat** (au registre, `reprises`) : `app.knowledge.socle_comptes` (la
reconstitution au gabarit, appelée avec le gabarit et les exceptions de CE module, et les périodes
choisies par le module) et `app.knowledge.ratios_maison`. L'ancien gabarit (`socle_comptes.yaml` 1.1.0)
et l'ancien fichier de reclassements par société restent figés pour l'ancien enchaînement et partent
avec lui : ils ne sont plus lus par M4.

Seul changement à l'ancien code : `socle_comptes.reconstituer` accepte `periodes=` (rétrocompatible) —
M4 y passe le dernier bilan d'une société qui n'a encore aucun exercice (C10).

## Invariant → assert garant

Contrôle : `checks/check_comptes.py` (société fictive + fixtures réelles NVDA, RVMD, MSFT, JPM ; sans
base ni réseau). Preuve qu'il rougit : `checks/negatif_comptes.sh` (29 mutations).

| Acceptation | Invariant | Assert |
|---|---|---|
| — | ni réseau, ni base, ni modèle dans le module | `[T0]` |
| C1 | aucun concept comptable dans le code (vocabulaire du gabarit et du référentiel, plus un filet de forme) ; une famille ou une ligne de gabarit ajoutée ne touche aucun code | `[C1]` |
| C2 | états et origines des cases ; écart publié avec son montant ; NVDA et RVMD réels : cinq exercices, aucun écart | `[C2]` |
| C4 | ratios hors de l'objet, recalculés à la lecture ; versions dans l'empreinte | `[C4]` |
| C9 | famille lue dans les comptes (banque fictive, JPM réel → bancaire ; NVDA, RVMD, MSFT → généraliste) ; seuil ; recoupement ; correction ; famille sans gabarit = aucune case | `[C9]` |
| C9 bis (exceptions) | exception appliquée à son émetteur seul, refusée sans motif ni pièce ; plus aucun reclassement NVDA | `[X1]` |
| C10 | un trimestre seul : dernier bilan et manque nommé ; aucune donnée : manque et genre qui le comble ; moins de cinq exercices : nommé | `[C10]` |

## Limites — ce que la garde ne voit PAS

- **La fixture JPM** est l'ancienne fixture (restreinte aux concepts de l'ancien gabarit) plus les dépôts
  de clientèle relevés le 2026-11-28 : elle prouve la famille, pas des comptes bancaires.
- **Les titres de participation** : sans la règle générale (lot suivant), aucune participation n'est
  séparée du capital employé (le côté prudent : capital plus grand, rendement plus bas). Constaté le
  2026-11-28 sur l'arbre de calcul du rapport annuel NVIDIA clos le 25/01/2026 : la présentation a
  changé (ligne propre pour les titres non courants ; les titres cotés fondus avec les placements dans
  une ligne propre à la société, absente des données structurées) — la règle se construit sur cet arbre.
- **L'indice de famille** se lit au dernier bilan seulement ; un concept non déposé compte zéro (une
  société non financière ne dépose pas de dépôts de clientèle) — une fixture tronquée ferait donc une
  banque « généraliste ».
