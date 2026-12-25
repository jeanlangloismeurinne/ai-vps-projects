# Module « Calcul d'une estimation » (`calcul`, contrat 1.7.0, référentiel 1.0.0 ; 2026-12-25)

*Ce que ferait un vrai fonds* : l'analyste ne réinvente pas son tableur à chaque ligne. Il a quelques calculs éprouvés ; il
choisit les faits qui les remplissent, juge ce que personne ne publie, et confronte deux chemins quand il le peut.

- **Les calculs types d'abord** (`gabarits.py`) : prolonger les ventes ; clients × prix × durée ; abonnés × prix ; budget des clients ×
  part. Le modèle choisit les faits et donne des jugements (médiane de cinq) ; le code tient les formules, les distances, le point de
  départ, les repères. **Portage mot pour mot du prototype réglé le 2026-12-23** : une consigne ne se change qu'avec sa mesure.
- **Un produit pas encore vendu** (`Question.jeu = AU_PIC`, 1.4.0) a son propre calcul, `clients_par_filtres` : population × profil × étape × accès × part servie × durée × prix net × (1 + reste du
  monde). Chaque filtre a un nom et un état (fait, inclus, à juger) ; « inclus » se prouve par les mots de la population, et « RAS muté » n'inclut pas « KRAS G12D » (`segment`). Chaque chiffre dit sa
  nature : un maximum, un seuil, une hypothèse éclairent un jugement, ils ne remplissent pas une case. Aucune formule libre en secours : sans calcul, on dit ce qui manque. Les quatre calculs types et leurs
  consignes n'ont pas bougé.
- **Une part que la société sert** (« 22 % des éligibles prennent notre produit ») ne restreint jamais la population : elle compterait deux fois (`Grandeur.propre`).
- **Réviser** (`derniere`, `reviser`) : ce qu'aucun fait neuf ne touche est gardé ; voir `recherche/ARCHITECTURE.md`.
- **Une croissance publiée est sur un an**, sauf si elle se dit séquentielle : le code la ramène au trimestre avant de la montrer (2026-12-25 : +8 % sur un an prolongés comme +8 % par trimestre, sur la première société européenne).
- **La saison n'est pas la tendance** (`sans_la_saison`) : des variations trimestrielles de signes opposés cèdent aux croissances publiées sur un an (Schneider, 2026-12-25).
- **Un budget sans année ne sert pas** : il rendrait le même chiffre chaque année. Le budget visé doit suivre le budget récent.
- **Ce qui grandit se juge sur un an, le code cumule** (`CUMULES`, 1.7.0) : le budget des clients, le nombre d'abonnés. Demandé « depuis le chiffre publié », le facteur d'une année était gardé pour la
  suivante, et les ventes s'arrêtaient (NVIDIA Hyperscale : 462 Md$ deux ans de suite). La première année se juge comme avant ; les suivantes portent `deja_retenu` et une évolution d'un an. Un NIVEAU (une
  part, un prix) se garde, lui, d'une année à l'autre. Une correction entraîne les années suivantes (`cumul`).
- **Une année lointaine sans rien de publié** (`suite_de_l_annee`) : l'année d'avant × une croissance qui s'use, signalée.
- **Recalculer** (`recalcul.py`) : un jugement changé par le gérant, sans modèle ; refusé si le calcul rangé ne redonne pas d'abord son chiffre.
- **La formule libre en secours** (`coeur.py`, `atelier.py`), quand aucun calcul type ne tient : le modèle écrit la formule, le code la
  calcule avec ses unités et des briques (`prolonger`, `suivre`, `moyenne`, `net`), un évaluateur cherche la faute, fiche de méthode
  en main ; sa preuve doit se retrouver mot pour mot. Une formule non acceptée ne sort pas.
- **Bornes** : l'appelant les nomme (module `ordres`) ; un chemin contesté sort s'il en reste un qui ne l'est pas.
- **Un seul modèle par ligne** (1.2.0) : `choix` reprend les faits et leurs cases d'une année à l'autre, `precedent` montre les jugements de l'année d'avant.
- **Années lointaines** : pas de rythme trimestriel prolongé au-delà de 8 trimestres ; un budget d'une autre année demande son évolution.
- **Ce qui manque** (`Manque`, 1.1.0) : la case à remplir, triée par ce qu'elle changerait ; jamais les ventes de la ligne (ses comptes) ni une
  croissance à venir ; deux chemins qui concordent : on n'en cherche pas un troisième.
- **Sortie** : `Estimation` (chemins retenus, trio, signaux, motifs, ce qui manque). Pur : le modèle est un appel reçu.

## Mesure (carnet figé, aucune recherche web, un passage par société ; 0,015 $ les trois)

| | Module | Prototype réglé, même jour |
|---|---|---|
| RVMD, pancréas 2ᵉ ligne, 2027 | 1,30 / 2,18 / 3,11 Md$ | 2,18 |
| NVDA Hyperscale, FY2028 | 319 / 356 / 396 Md$ (2 chemins) | 353 |
| SpaceX, services Starlink, 2027 | 21,1 / 23,8 / 26,9 Md$ (2 chemins) | 23,6 à 26,0 |

**Essayé et ramené en secours** : la formule libre comme chemin principal, avec des consignes réécrites (RVMD 0,73 à 0,77 Md$ ou aucune
formule ; NVDA et SpaceX à un seul chemin). RVMD y avait aussi donné 1,30 Md$, proche d'un courtier, par deux fautes qui se compensaient
(aucune part de marché, une remise de 72 % prise à l'envers) : un chiffre stable et plausible ne prouve pas la formule.

## Invariant → assert garant (`check_calcul.py`, `negatif_calcul.sh`)

| Invariant | Assert |
|---|---|
| Unités composées, aucun nombre écrit, fourchette toujours | [K1] |
| Distance, croissance, remise, volume du marché, budget des clients : tenus par le code | [K2] |
| Une faute compte à la majorité, avec une preuve retrouvée ; le silence n'est pas un accord | [K3] |
| Rien ne sort sans accord ; jugements à la médiane ; chemins indépendants | [K4] |
| Ce qui grandit se cumule, l'incertitude aussi | [K9] |
| Des variations trimestrielles de signes opposés cèdent à la mesure sur un an | [K10] |
| Calculs types d'abord ; point de départ imposé ; pas moins de clients que déjà servis | [K5] |

## Limites

- **Quatre calculs types** : un pétrolier, une banque, un avionneur passent par la formule libre, instable sur RVMD.
- La formule libre n'a pas été mesurée sur un cas où aucun calcul type ne s'applique.
- RVMD n'a qu'un chemin ; sa part servie (55 %) porte les trois quarts de l'incertitude.
