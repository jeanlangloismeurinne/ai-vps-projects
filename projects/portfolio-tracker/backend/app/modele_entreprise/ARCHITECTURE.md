# `app/modele_entreprise/` — ce qui reste de l'ancien classeur (B1, octobre)

Le classeur de l'entreprise est désormais le module M7 (`app/modules/classeur/`, voir son `ARCHITECTURE.md`) : la
structure vient de la carte validée (M6), plus d'un agent « architecte ». **Tri H13 de M7, soldé le 2026-12-20**
(`roadmap/V3/M7-modele-entreprise.md` §1 et §5 lot 4) : l'architecte, sa porte, sa matière, ses contrôles de structure,
les faits publiés, la signature et le registre de l'architecture, l'inventaire (remplacé par M6), les périodes et les
dimensions ont été supprimés, avec la route `modele_entreprise_v2`, les schémas `architecture_signature_schema` et
`inventaire_schema`, leurs contrôles, négatifs, fixtures et outils. Leur dernier état se relit dans git au commit
`9f5856d`. Les tables des migrations 061-062 restent en base (registres append-only, plus écrits).

## Ce qui reste, et pourquoi

- `referentiel.py` — charge et valide `app/frameworks/modele_entreprise.yaml` (`load_referentiel`) et son pont
  ([R1]-[R7] contre `frameworks.yaml` et le socle des comptes). **Lecteur encore vivant** :
  `knowledge/ventilation_feed._famille_du_titre` (la famille de comptes d'un titre par son archétype).
- `controles.py` — les six contrôles déterministes nommés par le référentiel (`positif`, `positif_ou_nul`,
  `proportion`, `probabilite`, `annee`, `part_calculee`), appelés par `referentiel.py`.
- `scenarios.py` — `appliquer_scenario`, fonction PURE jamais branchée, **laissée pour M10** (valorisation),
  décision du §1 de M7. Ne pas la croire branchée.
- Le contrat `app/contracts/modele_entreprise_schema.py` reste : `referentiel.py`, `controles.py` et `scenarios.py`
  le lisent.

## Gardé par

- `checks/check_modele_entreprise.py` (sans base) — référentiel, contrat, pont, contrôles, `appliquer_scenario`.
  + `checks/negatif_modele_entreprise.sh`.
- `checks/negatif_061.sh`, `checks/negatif_062.sh` — les migrations elles-mêmes, sur une copie.

## Pourquoi un paquet à part de `app/valorisation/`

Le référentiel (`modele_entreprise.yaml`) a sa propre version, indépendante de `schema_version` de
`frameworks.yaml` (corriger une fiche de variable ne doit invalider aucune réponse).
