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

## Lot 2 : la lecture du dossier (`dossier.py`, contrat 1.1.0, référentiel 1.1.0 ; 2026-12-22)

- **La chemise** (`chemise`, gratuite) : les documents lus par M3 (`documents_en_entier`, sans plafond par document),
  d'une source admise par la fiche (M1), ordonnés — le plus récent de chaque genre d'abord, puis les autres —, montrés
  ENTIERS, lignes numérotées (`L12: …`), sous `dossier.caracteres_max` ; un document qui ne tient pas est omis, nommé.
- **Une lecture par ligne du classeur** (`lire`), toutes avec le même début de message (la chemise) : le fournisseur
  le sert depuis son cache (mesuré : 0,029 $ la première lecture de NVDA, 0,001 $ les suivantes). Plafond : avant
  chaque lecture, dépense faite + dernière lecture ≤ plafond, sinon les hypothèses restantes sont « non lues », nommées.
- **Le code vérifie chaque chiffre** : document montré ; période (fin, durée en mois) accordée à la colonne
  (`periode_accordee`) ; échelle de la liste fermée et accordée à l'unité ; chiffre écrit dans la phrase ; phrase
  citée mot pour mot par M3 (`citer`, détenteur unique — elle RANGE une pièce : un outil de mesure lit dans une
  transaction annulée) ; valeur = chiffre × échelle, calculée par le code. Fourchette publiée reprise ; fourchette
  seule → milieu ; « plus ou moins » publié appliqué ; chiffre seul → écart du référentiel selon le rang, nommé.
- Sorts du lot 2 : `trouvee`, ou `introuvable` AU DOSSIER avec les recherches nommées (lieu `dossier`) ; le dehors
  (lot 3) et « déjà au dossier » (I7) viennent ensuite.

## Lot 2 bis : arbitrages du 2026-12-22 après le lot 2 (contrat 1.2.0, référentiel 1.2.0 ; gratuit)

- **La pente des coûts** (`coeur.pente`, appliquée en tête de `synthese`) : une ligne de coût dont la méthode figure
  à `pente.methodes` (part du chiffre d'affaires, taux d'impôt) reçoit ses années détaillées manquantes en pente
  régulière de son année 1 jusqu'à son niveau de long terme, atteint à la dernière année de convergence (`horizon`
  de M7) ; bas, central et haut chacun sur sa pente ; méthode nommée ; pièces des deux bouts. Une année rendue par
  la source n'est jamais remplacée (signal (a) : un plan pluriannuel publié prime) ; sans long terme, pas de pente.
- **Calendrier propre** (`coeur.calendrier_propre`) : (b) cassure dans l'historique publié de la ligne au classeur
  (plus haut ≥ `pente.cassure` × plus bas), (c) débat de la carte sur la ligne → pas de pente, exception nommée à la
  synthèse ; les années manquantes restent à chercher (lots 3-4).
- **L'écart d'un chiffre seul** (`dossier.ecart_d_un_chiffre_seul`) : bas et haut par rang (cabinet décalé vers le
  bas, − 35 % / + 15 %) ; pour une grandeur de chiffre d'affaires (`dossier.ecart_par_consensus`), l'écart de la
  fourchette du consensus de la même colonne au classeur ; liste vide = règle simple.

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
| L10 | Lot 2 bis : pente des coûts (année 1 → long terme, années publiées gardées, pièces), calendrier propre (débat, cassure) en exception, écart d'un chiffre seul (consensus, rang asymétrique), débrayable | `[L10] …` |
| L9 | Lot 2 : chemise (ordre, entiers, omis nommés, même début), une lecture par ligne, chaque chiffre vérifié (période, échelle, écrit, mot pour mot), fourchettes, refus nommés, échec compté, plafond | `[L9] …` |

## Limites (ce que la garde ne voit pas)

- **La citation mot pour mot** n'est pas vérifiée par `verifier` (qui exige un extrait non vide) : elle l'est à la
  lecture (lot 2) par M3, détenteur unique.
- **La période déclarée par le modèle** (fin, durée) est confrontée à la colonne, mais c'est une déclaration : mesuré
  le 2026-12-22, « 2026 (remaining three months) » rendu « 12 mois » (RVMD). La garde attrape un trimestre déclaré
  comme tel, pas un trimestre déclaré annuel.
- **Le sens** : une pièce peut citer un autre marché que celui de la ligne ; seule la forme est gardée. La rupture et
  le repère attrapent l'ordre de grandeur, pas une erreur de 20 %.
- **Le produit des bornes** (bas × bas) élargit la fourchette d'une ligne calculée ; dit dans le repère.
- **La tendance passée** du hors périmètre n'est pas encore calculée (listée seulement).
