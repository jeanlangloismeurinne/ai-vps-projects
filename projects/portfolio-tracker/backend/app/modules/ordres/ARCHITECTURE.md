# Module « Ordres de grandeur » (`ordres`, contrat 1.0.0, référentiel 1.0.0 ; 2026-12-23)

*Ce que ferait un vrai fonds* : un chiffre reconstruit se pose contre ce qu'on sait déjà avant d'être cru — un marché
plus petit que les ventes d'un de ses acteurs est faux ; des ventes au pic plus grandes que leur marché aussi ; un
écart de plus de trois fois avec un chiffre publié au même périmètre se regarde.

Arbitrage de l'utilisateur (2026-12-23, M8 Q10) : le contrôle des ordres de grandeur est un **module**, détenteur
unique de la règle, réutilisable au-delà de M8.

- **Pur** : ni base, ni réseau, ni modèle, ni table ; ne lit aucun autre module.
- **Ne connaît aucune grandeur** : l'appelant nomme ses bornes (`Borne` : nom lisible, valeur, sens, ferme ou non).
- **`controler(nom, bas, central, haut, bornes)` → `Verdict`** : `refus` (valeur non finie ou négative, fourchette
  inversée, borne ferme franchie par TOUTE la fourchette), `signaux` (borne franchie par le central seul, borne
  souple, repère à plus de `facteur_d_ecart_au_repere` fois, borne sans valeur), `rapports` (central ÷ borne).
- **Sens** : `plancher` (ne peut être plus petit), `plafond` (ne peut être plus grand), `repere` (même périmètre :
  écart borné dans les deux sens, jamais un refus — deux chiffres justes diffèrent par leur périmètre exact).

## Invariant → assert garant

| Invariant | Assert |
|---|---|
| Un plancher ferme franchi par toute la fourchette refuse ; par le central seul, signale | `check_recherche` [L19] |
| Un plafond ferme : symétrique | [L19] |
| Un repère à plus de f fois signale, jamais ne refuse | [L19] |
| Une borne sans valeur est nommée et ignorée ; une valeur non finie, négative ou une fourchette inversée refuse | [L19] |

## Limites

- Une erreur d'échelle **vers le haut** (× 1 000) n'est vue que si l'appelant a un plafond ou un repère : sans
  borne au-dessus, le module ne peut rien dire.
- Le module ne choisit pas les bornes : une borne mal choisie par l'appelant (périmètre différent présenté comme
  « même périmètre ») fabrique un faux signal ; le nom de la borne est montré pour que cela se lise.
