# Chronique — `app/modules/chronique/`

Contrat **1.0.0** (2026-12-25). Jour après jour : le cours, notre valeur avec les chiffres qui l'ont donnée, le consensus des analystes. Sans modèle, sans dépense, ajout seul.

*Ce que ferait un vrai fonds* : garder chaque soir la valorisation du jour et les prévisions du marché, pour savoir dire plus tard ce qui explique un cours : le marché nous a rejoints, nos chiffres ont changé, ou rien de connu.

- Tables `chronique_releves` (un par société, genre et jour) et `chronique_pieces` (le volumineux, une fois par contenu) : migration 087.
- La pièce d'une valeur porte ce que la valorisation LIT de la page de synthèse, et les comparables du jour : la valeur se refait au chiffre près.
- L'assemblage est dans `api/chronique_v2.py` ; `main._releve_de_la_chronique` le rejoue chaque soir de bourse à 22 h 47, après le relevé des cours (22 h 40), avant la surveillance (22 h 55).
- **Le consensus ne passe PAS par la collecte** (`recueil.consensus_du_jour` le lit sans le ranger) : rangé au dossier, il changerait chaque jour la clé du classeur et rouvrirait ce qui en dépend.

| Invariant | Garde (`check_chronique.py`, `negatif_chronique.sh`) |
|---|---|
| Trois relevés, le cours au jour de sa cotation ; rejouer n'ajoute que ce qui manquait | [H1] |
| La valeur d'un jour se refait depuis sa pièce, au chiffre près | [H2] |
| Des chiffres inchangés ne se recopient pas | [H3] |
| Un relevé manqué se nomme et ne s'invente pas | [H4] |
| Le consensus se lit sans rien ranger au dossier ; sa clef ne sort pas | [H5] |

En base : `check_chronique_persist.py` (`negatif_chronique_persist.sh`).

**Limites.** Le consensus n'est servi gratuitement que pour quelques très grandes sociétés : pour les autres, le manque est nommé au journal du service. Une valeur dépend aussi des règles de la valorisation : la version
de son contrat est gardée avec elle ; une règle changée se verra comme un écart à la relecture.
