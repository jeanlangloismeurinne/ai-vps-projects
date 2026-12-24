# Jugements (M9) — `app/modules/jugements/`

Contrat **1.1.0** (2026-12-24, lot 1 : l'argent). Spécification et lots : `roadmap/V3/M9-jugements.md`. **Pas encore accepté**, sans pas au chef de dossier ;
montré sous la synthèse de l'enquête (« Les chiffres tiennent-ils ensemble ? »).

*Ce que ferait un vrai fonds* : le directeur de la recherche ne rechiffre pas ; il demande si les chiffres de l'analyste tiennent ENSEMBLE.

`contrat.argent(plan, cours)` : pur. Deux chemins de trésorerie (central ; ventes au bas), le besoin réserve comprise, et des `Jugement` : une
**objection** nomme une case, ce que l'enquête y a mis et ce que le plan implique ; un **constat** la commente. Rien n'est appliqué ici : une objection
s'accepte par la correction de M8, avec son aperçu. Le plan vient de `recherche.contrat.plan_chiffre`, lu par `plan_depuis`.

| Invariant | Garde |
|---|---|
| Flux de trésorerie, impôt sur bénéfice seulement, année entamée | `check_jugements.py` [J1] |
| Besoin avec réserve ; au bas, un montant ne baisse pas | [J2] |
| L'objection nomme sa case ; petit écart et rachats : rien | [J3] |
| Ce qui manque est nommé, jamais supposé nul | [J4] |
| Le plan se lit de l'enquête | [J5] |
| Le cours est daté, dans la monnaie des comptes, ou absent et pourquoi | [J6] |
| Une objection porte les corrections de M8 qui la soldent | [J7] |

Test négatif : `negatif_jugements.sh`.

**Limites.** Les ventes « au bas » supposent toutes les lignes basses la même année. Les produits à venir ne sont pas dans les totaux : leur vente
allégerait le besoin des dernières années (dit dans l'objection). Le cours (genre `cours_de_bourse` de M2, gratuit) se relève chaque
soir de bourse et à la demande ; M10 le lira ici.
