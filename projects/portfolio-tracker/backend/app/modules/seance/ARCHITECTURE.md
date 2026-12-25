# Séance — `app/modules/seance/`

Contrat **1.0.0**, référentiel **1.0.0** (2026-12-25, M11). Le mémo d'une société, votre décision au procès-verbal avec la photo de ce que vous avez lu, et ce que la surveillance constate ensuite. Aucun
modèle de langage, aucune dépense. Écran : `/v2/emetteurs/<société>/memo`. Méthode, déroulé et limites : `roadmap/V3/M11-memo-decision.md`.

*Ce que ferait un vrai fonds* : deux pages, conclusion d'abord ; une décision motivée au procès-verbal ; puis un compte rendu à chaque publication, contre les chiffres du jour de la décision.

- `memo.py` : la projection de la page de synthèse (M8, M9, M10). N'écrit aucune phrase de fond ; `empreinte` : ce qu'on signe, au chiffre et au mot près.
- `decision.py` : `examiner` (refus, réserves, prix maximal, sans rien écrire) et `decider` (la photo figée).
- `suivi.py` : `publies` (ce que le classeur porte de publié), `proposer` et `verifier` (les signes à guetter), `attendu` (ce que notre fourchette laisse encore à faire), `veiller` (le passage du jour), `repondre`, `lire`.
- Tables `seance_decisions` et `seance_constats` (migration 086) : ajout seul ; « en vigueur » se calcule à la lecture.
- L'assemblage est dans `api/seance_v2.py` ; `main._veille_des_decisions` le rejoue chaque soir de bourse à 22 h 55, après le relevé des cours. Les dépôts viennent de `recueil.depots_depuis` : listés, jamais collectés.

| Invariant | Garde (`check_seance.py`, `negatif_seance.sh`) |
|---|---|
| Le mémo projette, et dit ce qui manque ; une société nue a le sien | [S1] |
| On n'investit pas sur un brouillon ni au-dessus du prix maximal | [S2] |
| On ne signe que ce qu'on a lu | [S3] |
| Toute autre décision se signe, réserves écrites | [S4] |
| Une décision en remplace une autre, une seule fois ; la photo ne bouge plus | [S5] |
| Le publié se compare à la photo, même quand nos estimations sont périmées | [S6] |
| Franchi dans la fourchette : à lire ; hors d'elle : revue ; illisible n'est pas zéro | [S7] |
| Le silence se dit | [S8] |
| Une alerte par franchissement, jamais deux fois la même | [S9] |
| Chiffres refaits, fait rayé, dépôt nouveau, date de revue | [S10] |
| Votre lecture ; une revue ne se solde que par une décision | [S11] |
| Une ligne jamais publiée se guette par l'activité publiée qui la contient | [S13] |
| Deux cas réels contre un déroulé fait à la main avant le code | [S12] |

En base : `check_seance_persist.py` (`negatif_seance_persist.sh`). Les dépôts listés : `check_courrier.py` [C8].
