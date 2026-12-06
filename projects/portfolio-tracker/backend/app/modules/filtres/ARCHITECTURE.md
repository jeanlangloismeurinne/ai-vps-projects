# Filtres — `app/modules/filtres/`

Contrat **1.0.0**. Module M5 du plan `roadmap/V3/07-avant-comite.md` ; tri, questions tranchées (2026-12-06 :
1a, 2b, 3a, 4a) et acceptation (F1-F12) : `roadmap/V3/M5-filtres.md`. **État : lot 1 construit hors ligne le
2026-12-06** (autonomie, dette, hors compétence) ; lots 2-4 à faire (lecture des textes, pas du chef de
dossier et rangement, écran et passage réel).

*Ce que ferait un vrai fonds* : avant d'engager l'analyste, le gérant passe une demi-heure de tri ; chaque
réponse inquiétante est notée avec sa pièce et lui remonte. Le tri n'arrête jamais un dossier tout seul.

## Ce qu'il rend

Les **filtres d'un émetteur** (`contrat.Filtres`), par `contrat.etablir_filtres(comptes, specialite=…,
prevision=…)`, pure : `comptes` est l'objet `Comptes` de M4 (lu par son contrat), `specialite` celle de la
fiche (M1), `prevision` la prévision de consommation de la direction (lot 2, citée).

- Cinq **filtres** (`Filtre`), dans l'ordre du référentiel : `autonomie`, `dette`, `clauses`, `qui_decide`,
  `competence`. Chacun : un **niveau** (`rien_a_signaler`, `a_surveiller`, `alerte`, `non_examine` avec sa
  raison, `sans_objet` avec son motif), ses **motifs** (une phrase de gérant par raison de signaler), sa
  **mesure** (chiffres nommés, en dollars ou en mois), ses **pièces** (`Piece` : une case de M4 avec son
  origine, la famille de comptes, une citation au lot 2, un paramètre du fonds).
- `Filtres.signales()` : ce qui remonte au gérant (alertes et points à surveiller). **Aucun niveau n'arrête
  ni ne suspend le dossier** (question 2 → b ; à rouvrir au parcours d'investissement).
- `contrat.empreinte(filtres)` : versions du contrat et des paramètres du fonds, version et document des
  comptes lus.

## Les règles (paramètres dans `referentiel.json`, aucun dans le code)

- **Autonomie** : liquidités du dernier bilan (trésorerie + placements) / consommation retenue × 12. Retenue =
  la plus forte du constaté (− flux disponible de la période de douze mois la plus récente) et de la prévision
  de la direction (#105). Alerte sous 12 mois, à surveiller sous 24. À surveiller aussi : hausse de la
  consommation de plus de 30 % contre la période d'un an avant (fin entre 6 et 15 mois plus tôt, la plus proche
  de 12 — les douze derniers mois se comparent au dernier exercice ; le chevauchement sous-estime la hausse),
  ou passage de la génération à la consommation. Un placement non relevé compte pour zéro (autonomie minorée,
  dite) ; une trésorerie non relevée ou pas de douze mois : non examiné, avec les manques de M4 ; une famille
  sans grille : sans objet.
- **Dette** (#104) : brute = part à un an + au-delà + autres financements portant intérêt (convention de M4) ;
  obligations locatives montrées, non comptées ; nette = brute − liquidités, **non établie** si un placement
  n'est pas relevé. Alerte : la part à un an dépasse les liquidités. À surveiller : endettée en net et consomme
  du cash, ou dette nette au-delà de 3 années de flux disponible (choix par défaut du lot 1, à revoir avec le
  gérant), ou capacité de remboursement non mesurable.
- **Hors compétence** : famille de comptes sans grille (M4), ou spécialité exclue par le fonds (liste vide).
- **Clauses, qui décide** : non examinés tant que la lecture (lot 2) n'est pas faite — jamais « rien ».
- Une **case calculée** (le flux disponible) n'a pas d'origine propre : ses pièces sont les cases de son
  équation, lue dans la case elle-même (`Case.equation`, M4).

## Comment c'est construit

```
contrat.py        les objets, les niveaux, `etablir_filtres`, `empreinte` (délèguent au cœur)
coeur.py          les règles — pur ; lit M4 par son contrat, les paramètres dans le référentiel
referentiel.json  les paramètres du fonds : filtres, lignes des comptes lues, seuils, exclusions, version
```

Préfixe des tables : `filtres_` (déclaré ; aucune table avant le lot 3, migration 067).

## Invariant → assert garant

Contrôle : `checks/check_filtres.py` (71 vérifications le 2026-12-06 ; fixtures réelles
`checks/fixtures/filtres/{NVDA,RVMD,SpaceX}_comptes.json` — versions classées en production le 2026-12-06 —
et `checks/fixtures/comptes/JPM_famille.json`). Test négatif : `checks/negatif_filtres.sh` (31 mutations,
toutes détectées le 2026-12-06).

| Ligne | Invariant | Assert |
|---|---|---|
| T0 | Ni réseau, ni base, ni modèle ; M4 lu par son contrat seul | [T0] |
| F1 | Aucune ligne des comptes ni aucun seuil dans le code ; les paramètres décident ; leur version entre dans l'empreinte ; paramètres incohérents refusés | [F1] |
| F2 | Autonomie : sept formes fictives, prévision prudente, placements ou trésorerie non relevés, pas de douze mois, banque ; NVDA génère, RVMD à surveiller (30 mois, +58 %), SpaceX non examiné | [F2] |
| F3 | RVMD : signalée avec ses pièces (cases du dernier rapport, composantes du flux calculé) | [F3] |
| F4 | Dette : cinq formes fictives + autres financements et baux ; NVDA et RVMD en trésorerie nette | [F4] |
| F5 | Clauses et qui décide non lus : non examinés | [F5] |
| F6 | Hors compétence : famille sans grille (fictive, JPM réel), exclusion ; NVDA, RVMD, SpaceX rien | [F6] |
