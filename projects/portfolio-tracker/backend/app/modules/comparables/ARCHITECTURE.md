# Comparables — `app/modules/comparables/`

Contrat **1.1.0** (2026-12-24, demandé par l'utilisateur). À qui cette société se compare-t-elle ? Une liste par société, lue par M9 (marge, chute), et par M10 (marge, usure, marge avant recherche ; pas de multiples boursiers). Table
`comparables_listes` (migration 084, ajout seul). Écran : « Sociétés comparables », au-dessus de la synthèse de l'enquête.

*Ce que ferait un vrai fonds* : l'analyste tient sa liste une fois, et chaque question y prend ceux qui lui parlent. Les rivaux disent où se situe le métier et de combien ses ventes chutent ;
ils ne disent pas à quelle vitesse une marge exceptionnelle s'use, faute d'en avoir jamais eu une : l'échantillon large ne sert plus qu'à cela.

- `liste.py` : le modèle relève les noms que la société ÉCRIT (derniers comptes annuels, document de convocation), rôle et phrase à l'appui ; le code vérifie la citation, rattache le nom à un
  déposant (jamais deviné entre deux) et dit pourquoi un nom reste hors du calcul. Votre relecture (retraits, ajouts, motifs) l'emporte et survit à un nouveau relevé.
- `mesures.py` : pur. `avant_recherche` (ce que laisse un produit réussi : la marge avant recherche, quart le meilleur), `metier` (marge médiane ; moins de huit suivies, le code d'industrie complète), `usure` (ce qu'une société de recherche garde de son écart dix ans après), `chute` (le quart
  le plus touché), `croissances` (l'échelle).
- `societes_cotees.json` : tout déposant à la SEC au-dessus d'un milliard de ventes, 2009 à 2025, avec son industrie et ses autres noms ; à refaire une fois l'an (`tools/relever_societes_cotees.sh`,
  avril), la dernière année restant exclue tant qu'elle est incomplète. Un résultat d'exploitation jamais déposé est remplacé par celui d'avant impôt et intérêts.

| Invariant | Garde (`check_comparables.py`, `negatif_comparables.sh`) |
|---|---|
| Un nom se retrouve mot pour mot dans sa phrase et son passage | [Q1] |
| Un nom que deux sociétés portent n'est jamais rattaché | [Q2] |
| Client qui fabrique pour lui-même, salaires seuls, absent de la table : hors du calcul, et pourquoi | [Q3] |
| Une voix par société, cinq ans et huit sociétés au moins | [Q4] |
| L'usure ne se lit que sur des sociétés de recherche | [Q5] |
| Une branche cédée n'est pas une chute | [Q6] |
| Plafond de dépense ; relecture avec motifs, conservée | [Q7] |
| La table réelle : une société, un numéro | [Q8] |
| En base : ajout seul, formes refusées | `check_comparables_persist.py` · `negatif_comparables_persist.sh` |

**Limites.** La table ne contient que des déposants à la SEC : la plupart des rivaux européens et asiatiques en sont absents, et c'est dit nom par nom. Elle commence en 2009 : ni 2001 ni 2008. Une
société hors des États-Unis prend le code d'industrie le plus fréquent de sa liste.
