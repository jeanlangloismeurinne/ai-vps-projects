# `recherche` (M8) — la recherche ciblée

Dossier : `roadmap/V3/M8-recherche-ciblee.md` (ce que M8 rend, tri, acceptation I1-I14, arbitrages du 2026-12-22).
Contrat : `contrat.py` (seul fichier importable du dehors). Référentiel : `referentiel.json` (seuils, bornes, effectifs ;
changer un seuil ne touche aucun fichier de code). Tables (à venir) : préfixe `enquete_`.

## Ce que le module fait (lot 1, pur : aucune base, aucun réseau, aucun modèle)

- **Le périmètre d'un passage** (`perimetre`, arbitrage n° 1) : les lignes de revenu par poids décroissant jusqu'à
  90 % du chiffre d'affaires de base ; une part non publiée (`au_plus`) compte par son parent, une seule fois, et un
  groupe retenu l'est en entier ; toute hypothèse touchée par un débat ; toujours les lignes de coûts et de la société
  et les plateformes (dépense). Le reste est « hors » (tendance passée, lot à venir).
- **La passe légère** (arbitrage n° 3) : une ligne sans poids ne cherche d'abord que sa taille selon sa méthode
  (`passe_legere.par_methode`) ; relevée (`pics`), elle reçoit un poids provisoire = taille ÷ max(CA annuel de base,
  plus grosse taille) et entre au-dessus de `part_min`. Une ligne qui vend sans poids (pas de base) attend, nommée.
- **Les vérifications** (`verifier`) : le code signale, il ne corrige jamais — hors commande, fourchette, bornes par
  unité, colonnes commandées, pièce et extrait, cabinet nommé et daté, méthode d'une estimation, recherches nommées,
  le dossier avant le dehors, deux méthodes qui divergent, rupture avec le passé publié (année 1 au-delà de 3 × ou
  sous ÷ 3 du dernier exercice et du dernier trimestre × 4).
- **Le repère extérieur** : l'année 1 des lignes calculables (fiche du chiffre d'affaires, sinon produit des moteurs
  de la méthode, bornes extrêmes) face au consensus, à défaut à la prévision de la direction ; partiel sous 90 % de
  couverture, jamais tranché.
- **La synthèse** (`synthese`, LA fonction de lecture ; arbitrage n° 2, pilotage senior) : entrée seule si vérifiée
  sans signal ; exception sinon (estimée, introuvable, déjà au dossier comprises) ; refus nommés ; cinq moteurs les
  plus lourds hors repères ; sondage de trois entrées seules hors moteurs, tiré par empreinte (graine du passage,
  indépendant de l'ordre).

## Invariant → assert garant

Contrôle : `checks/check_recherche.py` (hors ligne). Preuve qu'il rougit : `checks/negatif_recherche.sh`.

| # | Invariant | Assert (libellé stable) |
|---|---|---|
| L1 | Référentiel validé à la lecture | `[L1] refusé : …` |
| L2 | Périmètre par poids, groupes entiers, débats, coûts/société/plateformes toujours | `[L2] …` |
| L3 | Passe légère par méthode, poids provisoire | `[L3] …` |
| L4 | Vérifications structurelles d'une fiche (I3, I5, I6) | `[L4] …` |
| L5 | Erreur injectée : rupture, divergence (I4) | `[L5] …` |
| L6 | Repère extérieur (I9) | `[L6] …` |
| L7 | Synthèse : entrées seules, exceptions, refus, moteurs, sondage | `[L7] …` |
| L8 | Le réel (classeurs NVDA 2480, RVMD 2595 copiés de la production) | `[L8] …` |

## Limites (ce que la garde ne voit pas)

- **La citation mot pour mot** n'est pas vérifiée ici (lot 2) : `verifier` exige un extrait non vide ; la vérification
  contre le document est celle de M3, détenteur unique.
- **Le sens** : une pièce peut citer un autre marché que celui de la ligne ; seule la forme est gardée. La rupture et
  le repère attrapent l'ordre de grandeur, pas une erreur de 20 %.
- **Le produit des bornes** (bas × bas) élargit la fourchette d'une ligne calculée ; dit dans le repère.
- **La tendance passée** du hors périmètre n'est pas encore calculée (listée seulement).
