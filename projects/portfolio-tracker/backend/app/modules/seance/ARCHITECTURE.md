# Séance — `app/modules/seance/`

Contrat **1.1.0**, référentiel **1.1.0** (2026-12-25, M11). Le mémo d'une société, votre décision au procès-verbal avec la photo de ce que vous avez lu, et ce que la surveillance constate ensuite. Seule la
lecture des documents neufs appelle un modèle, sous un plafond par société et par soir. Écran : `/v2/emetteurs/<société>/memo`. Méthode, déroulé et limites : `roadmap/V3/M11-memo-decision.md`.

*Ce que ferait un vrai fonds* : deux pages, conclusion d'abord ; une décision motivée au procès-verbal ; puis un compte rendu à chaque publication, contre les chiffres du jour de la décision.

- `memo.py` : la projection de la page de synthèse (M8, M9, M10). N'écrit aucune phrase de fond ; `empreinte` : ce qu'on signe, au chiffre et au mot près.
- `decision.py` : `examiner` (refus, réserves, prix maximal, sans rien écrire) et `decider` (la photo figée).
- `suivi.py` : `publies` (ce que le classeur porte de publié), `proposer` et `verifier` (les signes à guetter), `attendu` (ce que notre fourchette laisse encore à faire), `veiller` (le passage du jour), `repondre`, `lire`.
- `lecture.py` : les documents publiés depuis la décision, lus pour vos signes et vos débats. Relever (deux lectures, chaque phrase retrouvée mot pour mot, celles du rapport précédent écartées), puis juger (cinq avis,
  la majorité). `lecture.actif` au référentiel débraye. Un document s'inscrit d'un bloc, `lecture:` en dernier ; trois échecs et il vous revient.
- `alerte.py` : un message Slack par société et par soir, chaque constat une fois (`envoi:` porte les rangs annoncés) ; un envoi raté repart. L'envoi lui-même est à `app/notifications/envoi.py`.
- Tables `seance_decisions` et `seance_constats` (migration 086) : ajout seul ; « en vigueur » se calcule à la lecture.
- L'assemblage est dans `api/seance_v2.py` ; `main._veille_des_decisions` le rejoue chaque soir de bourse à 22 h 55, après le relevé des cours. Les dépôts viennent de `recueil.depots_depuis` : listés,
  jamais collectés ; sans registre, les publications neuves de la page de la société. Puis la lecture, hors de toute transaction (#153), puis le message.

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

| On cherche vos signes et vos débats ; ce qui rassure ne dérange pas | [V1] [V3] (`check_seance_lecture.py`, `negatif_seance_lecture.sh`) |
| Une phrase inventée, ou recopiée du rapport d'avant, ne passe pas | [V2] |
| Un modèle muet n'est pas « rien à signaler » | [V4] |
| Un document se lit une fois, en entier, sous un plafond | [V5] |
| Une publication est neuve si elle n'était pas en ligne au premier passage | [V6] |
| Une alerte par constat ; un envoi raté repart ; une panne qui commence se dit | [V7] |
| Le modèle ne rouvre jamais une décision | [V8] |

En base : `check_seance_persist.py` (`negatif_seance_persist.sh`). Les dépôts listés : `check_courrier.py` [C8].
