# Valorisation — `app/modules/valorisation/`

Contrat **1.0.0**, référentiel **1.0.0** (2026-12-24, M10). Ce que vaut l'action d'après les chiffres de l'enquête (M8, vos corrections comprises), de combien on peut se tromper, et ce que le cours
suppose. Pur : aucun modèle de langage, aucune table, rien d'écrit. Écran : « Ce que vaut l'action d'après nos chiffres », dans la synthèse de l'enquête. Méthode, résultats et limites :
`roadmap/V3/M10-valorisation.md`.

*Ce que ferait un vrai fonds* : il ne cherche pas un prix exact ; il retourne la question. Que faut-il croire pour payer le cours d'aujourd'hui, et que pensons-nous autrement ?

- `flux.py` : `lire` (la page de M8 en matière à valoriser, ou `Impossible` et pourquoi), `ventes`, `valoriser` (des flux à la valeur par action), sous un `Reglage` (tout écart au central).
- `vue.py` : `leviers` (chaque famille poussée seule), `fourchette`, `suppose` (les ventes que le cours paie), `_seul` (chaque débat de M9 à lui seul), `_issues` (ce qui tranche, à part).
- `referentiel.json` : le taux par monnaie, daté et sourcé, à revoir une fois l'an ; les conventions, chacune avec sa raison.
- L'assemblage est dans `api/enquete_v2.py` (`_valeur`) : une objection de M9 et chaque scénario sont la même page de M8, corrigée en conséquence.

L'ancien atelier (`app/valorisation/`) n'est pas lu.

| Invariant | Garde (`check_valorisation.py`, `negatif_valorisation.sh`) |
|---|---|
| La rémunération en actions est un coût ; jamais rajoutée, jamais comptée deux fois | [V1] |
| Valeur d'une activité stable, croissance et coûts des années 6 à 10 | [V2] |
| Après dix ans : la marge du métier dure, l'excédent s'use | [V3] |
| Un produit a une fin ; rien après | [V4] |
| Une levée ne crée jamais de valeur | [V5] |
| Fourchette ni empilée, ni élargie deux fois par une objection | [V6] |
| Ce que le cours suppose redonne le cours | [V7] |
| Ce qui empêche de valoriser est nommé | [V8] |
| Un taux par monnaie, daté | [V9] |
| Deux cas réels contre un calcul indépendant | [V10] |
