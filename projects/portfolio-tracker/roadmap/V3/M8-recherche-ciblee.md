---
id: m8-recherche-ciblee
status: OUVERT le 2026-12-22 ; lot 1 CONSTRUIT le même jour (forme de validation confirmée : « Ok ») — tri, mesure gratuite et acceptation écrits AVANT la construction ; questions §4 tranchées le 2026-12-22 (1, 3, 4 validées, 1 élargie ; 2 corrigée : pilotage senior — forme proposée à confirmer)
created: 2026-12-22
project: portfolio-tracker
role: >
  Le dossier d'ouverture du module M8 « Recherche ciblée » : ce que M8 rend, le tri de l'ancien code, ce que les
  vrais classeurs commandent, puis l'acceptation, écrite AVANT la construction (charte, points 6 et 7). Part dans
  `roadmap/archive/` le jour où M8 est accepté.
---

# M8 — Recherche ciblée

*Ce que ferait un vrai fonds* : le modélisateur remet à l'analyste **la liste des cases vides du classeur, triée par
poids** (M7, « la commande »). L'analyste part de la plus lourde. Pour chacune, il **cherche d'abord dans ce que le
dossier contient déjà** (rapports, présentations, comptes rendus d'appels), puis **au dehors** (concurrents, clients,
presse citant un cabinet d'études), jamais dans un service payant qu'on n'a pas. Il rend **trois chiffres** (bas,
central, haut) avec **la pièce** de chacun, ou la **méthode** qui les a produits (fourchette publiée, dispersion
observée, classe de référence, récit chiffré). Quand une donnée reste introuvable **après des recherches qu'il sait
nommer**, il ne l'invente pas : il **propose une autre méthode** pour la ligne. Le modélisateur vérifie que les unités
se composent et que l'arbre retombe sur le passé publié (calage) ; l'analyste responsable **valide**. Son année 1
totale est confrontée au **consensus** des analystes : un écart se justifie.

## 0. Ce que M8 rend

Pour chaque émetteur, **un seul objet versionné** (contrat `recherche`, version 1) qui répond à la commande du
classeur rangé, case par case :

- **Une fiche par hypothèse commandée** (ligne × variable × colonnes, comme `Commande` de M7) :
  - `trouvee` : bas / central / haut, **chacun avec sa pièce** (extrait vérifié mot pour mot par M3, détenteur
    unique) ; le code dérive la fourchette quand la source n'en donne qu'une (méthode nommée) ;
  - `estimee` : trois valeurs produites par une **méthode du catalogue** (classe de référence, dispersion observée,
    récit chiffré), chaque ingrédient avec sa pièce ;
  - `introuvable` : **les recherches faites, nommées** (dans le dossier, puis au dehors) et, si la ligne le permet,
    **une méthode de rechange proposée** (geste « changer de méthode » de M7, motivé par ce qui manque) ;
  - `deja_au_dossier` : la pièce existait avant la recherche → **défaut de rangement renvoyé à M3**, jamais un
    changement de méthode (ligne d'acceptation écrite au M7 §4, reprise en I7).
- **Le chiffre se lit, le code calcule** : le modèle nomme la grandeur observable et cite ; le code vérifie les
  dimensions (`approximation.py` de M7), les bornes (`controles.py` repris par M7), bas ≤ central ≤ haut, le calage
  de l'arbre sur les colonnes publiées, la somme des sœurs = parent publié.
- **Le repère extérieur** : l'année 1 totale qui résulte des hypothèses, face au consensus (et à la prévision de la
  direction) ; un écart hors fourchette est un signal nommé à justifier, jamais corrigé par le code.
- **La dépense**, comptée par pas et plafonnée par société (chef de dossier, pause tous les 1 $).

M8 **ne valorise pas** (M10), **ne juge pas** (M9) ; il ne remplit le classeur que par les **gestes typés** de M7
(« saisir une hypothèse bas/central/haut », « changer de méthode »), avec aperçu, que vous confirmez — le modèle
n'écrit jamais (`ARCHITECTURE-CIBLE.md` § « Cible transverse »).

**Repris de M7** : le lot **7b** (le consensus d'un article de presse citant LSEG / FactSet, pour RVMD et SpaceX) — la
lecture d'un chiffre dans un article est exactement le geste de M8 ; les cases **Hyperscale / ACIE FY2026** (lot D de
M4, transféré le 2026-12-20).

## 1. Le tri (charte, point 7)

Inventaire du 2026-12-22 (code relu en lecture seule). L'ancien flux (`app/agents/v2/`, ≈ 16 300 lignes) répondait à
des **questions de méthodologie** (« le capital employé rapporte-t-il plus que son coût ? »), pas à des **cases d'un
classeur** ; il en reste des mécanismes éprouvés.

| Ce que l'ancien système contient | Où | Décision |
|---|---|---|
| « Tout chiffre renvoie à une pièce » : chaque nombre retrouvé dans une pièce citée ou un calcul montré et refait | `agents/v2/recoupement.py` | **Repris derrière le contrat** (pur, testé, fixture copiée du réel) : appliqué à chaque fiche. |
| Plan de collecte persisté avant la collecte (« mauvais plan ou mauvaise collecte ? » sinon indécidable) ; collecte aveugle à la question | `traducteur.py`, `collecteur.py`, `collecte_executor.py`, `collecte_persist.py` | **Repris en idée** : la recherche d'une case est d'abord **nommée et rangée** (où chercher, quelle grandeur), puis exécutée par M2 ; c'est ce qui rend « introuvable » démontrable. Le code est laissé. |
| Assemblage du corpus remis au modèle (une chemise par point, la pièce en vigueur, plafond qui ne coupe jamais une pièce en vigueur) | `dossier.py` | **Repris en idée** pour la chemise d'une case ; laissé. |
| Manager aux 4 contrôles déterministes (complétude, fondation, honnêteté, non-substitution) ; renvoi → mandat | `manager.py`, `manager_persist.py`, `bouclage.py` | **Repris en idée** (le contrôle « non-substitution » = une valeur ne remplace pas une autre grandeur) ; le bouclage est remplacé par le chef de dossier. Laissé. |
| Boucle d'outils, télémétrie de coût exacte (un abandon est facturé comme un succès) | `runner.py` | **Repris tel quel** s'il est déjà la boucle commune des lectures V3 (à vérifier au lot 1). |
| Recherche ciblée « il manque X » (M6 lot 5b-2) : M2 range la demande, la tâche de fond la lance | `modules/carte`, `modules/recueil` | **Réutilisé** : même chemin pour une case (pas de chemin parallèle). |
| Agrégateur du consensus (M7 lot 7a) | `modules/recueil/agregateur.py` | **Réutilisé** ; 7b ajoute la famille « presse » au web. |
| Boucle de décision V2 (bull/bear, comité, sortie, suivi), note flash, classement | `debate.py`, `decision.py`, `comite.py`… | **Hors M8** : triés à l'ouverture de M9 et M11. |

## 2. Ce que les vrais classeurs commandent (mesuré le 2026-12-22, gratuit, lecture seule)

Classeurs rangés les plus récents : NVDA 2480, RVMD 2595, SpaceX 2596.

| | NVDA | RVMD | SpaceX |
|---|---|---|---|
| Hypothèses commandées | **69** (255 cases vides) | **49** (102 cases) | 9 (« pas de base ») |
| Dont « à chiffrer par deux méthodes » | 14 | 8 | 0 |
| Sans poids (ligne qui ne vend pas encore) | 6 | **27** | 9 |
| Touchées par un débat de la carte | 10 | 5 | 2 |
| En tête | prévision de la direction ; Hyperscale (51,9 %) puis ACIE (41,0 %) : chiffre d'affaires, croissance de long terme, marché, part | consensus (7b) ; prévision ; daraxonrasib × PDAC 2L+ (100 %) ; R&D (74,5 %), frais commerciaux (14,7 %) | croissance de long terme seulement |

Constats :
- **Le volume** : ≈ 70 hypothèses pour une grande société, ≈ 50 pour une biotech à une molécule vendue. À ≈ 0,01-0,02 $
  la lecture (ordre des lectures de M6), un passage complet coûte quelques dizaines de cents — mais la recherche au
  dehors en multiplie le nombre. D'où la question 1.
- **RVMD : 27 hypothèses sans poids** (les cinq programmes en Phase 3 : lancement, probabilité de succès, ventes au
  pic, pic, fin d'exclusivité). Elles passent aujourd'hui **après les coûts**, alors que la valeur d'une biotech est
  dans son portefeuille de molécules (constat ouvert de M7). D'où la question 3.
- **SpaceX** n'a pas de base (comptes en texte à ressaisir, M4) : troisième cas, hors acceptation, comme en M6 et M7.

## 3. L'acceptation (charte, point 6) — écrite avant la construction

Passée sur **NVDA et RVMD**, sans kit de spécialité (RVMD : avec le kit biotech s'il existe à ce moment) ; SpaceX en
troisième cas.

| # | Ligne d'acceptation | Comment on le constate |
|---|---|---|
| I1 | Un seul objet versionné, lu par une seule fonction ; tables au préfixe `recherche_` ; M8 ne lit de M7, M3, M2 que leurs contrats de sortie | `check_charte_modules` vert ; il rougit sur un accès interdit |
| I2 | Une société fictive (une case trouvée au dossier, une trouvée au dehors, une estimée, une introuvable, une déjà au dossier mal rangée, une incohérente en unités) traverse M8 **sans dépense** (lectures simulées) | `check_recherche` ; négatif |
| I3 | **Toute valeur a sa pièce** (extrait vérifié mot pour mot) ou sa méthode et ses ingrédients ; aucun chiffre sans origine | contrôle (`recoupement` repris) ; réel |
| I4 | **Le code vérifie, le modèle lit** : unités qui se composent, bornes, bas ≤ central ≤ haut, calage sur le publié, sœurs = parent ; une erreur injectée (feuille × 10) fait rougir le calage | contrôle ; erreur injectée |
| I5 | **Introuvable = recherches nommées** (dans le dossier, puis au dehors, avec leurs requêtes et ce qu'elles ont rendu) ; jamais une case laissée vide sans dire où l'on a cherché | contrôle ; réel |
| I6 | **Dans le dossier d'abord** : aucune recherche au dehors pour une case tant que la lecture du dossier n'a pas été faite pour elle | contrôle de l'ordre ; dépense par pas |
| I7 | **Le tri avant le changement de méthode** (écrit en M7 §4) : sur NVDA et RVMD, chaque case introuvable est vérifiée « pièce déjà au dossier ? » ; présente → défaut de rangement renvoyé à M3 ; le nombre de survivants qui justifient « changer de méthode » est **publié** avec l'acceptation (zéro survivant : le geste reste, la mesure dit qu'il ne compense rien) | mesure réelle publiée |
| I8 | Le modèle n'écrit jamais : chaque valeur entre au classeur par un geste typé de M7 avec aperçu, confirmé ; vos refus et corrections sont journalisés (mesure de l'autonomie) | contrôle ; écran |
| I9 | **Repère extérieur** : l'année 1 issue des hypothèses face au consensus et à la prévision de la direction ; hors fourchette → signal nommé | contrôle ; NVDA réel (406,9 / 423,6 / 433,3 Md$) |
| I10 | **7b** : RVMD a un consensus relevé d'un article de presse citant LSEG / FactSet (pièce, date, nombre d'analystes s'il est dit), ou « introuvable » nommé | réel |
| I11 | Stabilité : deux passages sur les mêmes pièces donnent les mêmes valeurs centrales sur les cases trouvées (température 0) ; les écarts sont mesurés avant d'être exigés | mesure sur NVDA |
| I12 | Dépense déclarée au chef de dossier, plafonnée par société ; rien de payant en pause | contrôle du chef |
| I13 | L'écran montre la commande et, par case, le sort, les trois valeurs, les pièces et les recherches faites | écran sur NVDA et RVMD |

## 4. Questions pour l'utilisateur

1. **Jusqu'où remplir à chaque passage.** *Un vrai fonds* ne chiffre pas tout avec le même soin : l'analyste passe ses
   heures sur les deux ou trois lignes qui font la valeur et met des repères simples sur le reste.
   - (a) *recommandé* — **par poids, jusqu'à couvrir 90 % du chiffre d'affaires** (et toujours les cases touchées par
     un débat), plafond **1 $ par société et par passage** ; le reste reçoit une valeur de départ simple (la
     tendance passée publiée), marquée comme telle. NVDA : Hyperscale et ACIE seuls font 93 %.
   - (b) toute la commande à chaque passage (≈ 70 hypothèses pour NVDA ; plus cher, beaucoup de soin sur des
     lignes de 1 %).
2. **Qui valide une valeur trouvée.**
   - (a) *recommandé* — comme la carte : M8 propose, **vous validez ligne par ligne** (toutes les hypothèses d'une
     ligne d'un coup, refus et corrections journalisés) ; l'autonomie viendra quand le taux de refus sera mesuré.
   - (b) entrée automatique au classeur quand la pièce est vérifiée et que le code ne signale rien ; vous relisez
     après coup.
3. **L'ordre des molécules en développement** (RVMD : 27 hypothèses sans poids, rangées après les coûts).
   - (a) *recommandé* — **une première passe légère sur les ventes au pic** de toutes les lignes en développement
     (le chiffre que la société, les concurrents ou la presse citent le plus souvent), qui leur donne un poids
     provisoire ; puis la commande est retriée et la passe détaillée suit l'ordre.
   - (b) les placer juste après la première ligne vendue, dans l'ordre de leur phase.
4. **Les sources admises pour un chiffre de marché.** *Un vrai fonds* préfère ce que la société affirme sous sa
   responsabilité, puis ce que d'autres publient sous la leur, puis les cabinets d'études cités, et n'achète pas les
   études s'il n'en a pas l'abonnement.
   - (a) *recommandé* — dans l'ordre : **la société** (dépôts, présentations, appels) ; **concurrents et clients
     publiés** (dépenses d'investissement des hyperscalers pour NVDA) ; **presse ou dépôt citant un cabinet** (le
     chiffre du cabinet repris avec sa source et sa date) ; à défaut **estimation par la méthode**, marquée. Jamais
     une étude payante.
   - (b) les mêmes, mais le chiffre d'un cabinet seulement en recoupement, jamais comme valeur centrale.

### Arbitrages du 2026-12-22

1. **VALIDÉE et élargie** : par poids jusqu'à 90 % du chiffre d'affaires, plus les cases touchées par un débat ;
   « **ne pas oublier les coûts et les paramètres de valorisation** » (utilisateur). Donc, toujours dans le
   périmètre quel que soit leur poids : les lignes de coûts de la société (coût des ventes, R&D, frais commerciaux,
   rémunération en actions) et ce que la valorisation lira du classeur (impôt, besoin en fonds de roulement,
   investissements, amortissements, dilution nette, croissance et marge de long terme, repères de l'année 1).
   Le taux exigé reste une décision du fonds au référentiel (#137), pas une recherche. Plafond 1 $ par société et
   par passage ; le reste reçoit la tendance passée publiée, marquée comme telle.
2. **CORRIGÉE par l'utilisateur** : « beaucoup trop d'hypothèses à valider ; je veux rester à un niveau de
   pilotage senior, pas micro ». *Ce que ferait un vrai fonds* : le directeur de la recherche ne revoit pas chaque
   case du modèle de son analyste ; il revoit **les quelques moteurs qui font la valeur, le pont avec le consensus
   et les exceptions**, signe le modèle, et la qualité est tenue par **des contrôles par sondage**.
   *Forme CONFIRMÉE par l'utilisateur le 2026-12-22 (« Ok »)* :
   - une valeur dont la pièce est vérifiée et que le code ne signale pas **entre seule** au classeur, marquée
     « proposée par la recherche » (le geste typé de M7 est joué par le système, journalisé, annulable) ;
   - **une seule validation par société**, sur une page de synthèse : l'année 1 face au consensus et à la
     prévision de la direction, les **cinq moteurs les plus lourds** avec leurs trois valeurs et leur source, et
     **les exceptions seulement** (hors fourchette du consensus, calage qui échoue, deux méthodes qui divergent,
     estimation sans source directe, méthode de rechange proposée) ;
   - **un sondage** : à chaque passage, trois hypothèses tirées au hasard hors des cinq moteurs, montrées avec leur
     pièce ; vos verdicts mesurent le taux d'erreur de M8 (la mesure de l'autonomie, comme le journal de la carte).
3. **VALIDÉE** : première passe légère sur les ventes au pic des lignes en développement → poids provisoire →
   commande retriée.
4. **VALIDÉE** : la société ; concurrents et clients publiés ; presse ou dépôt citant un cabinet (source et date) ;
   à défaut estimation par la méthode, marquée. Jamais d'étude payante.

Acceptation ajustée : **I8** devient « le modèle n'écrit jamais en dehors des gestes typés de M7 ; une valeur
vérifiée sans signal entre seule, marquée et annulable ; une valeur signalée attend votre validation » ; **I13**
devient « la page de synthèse d'une société : année 1 face au consensus, cinq moteurs, exceptions, sondage » ;
**I14 (neuve)** « le sondage tire ses hypothèses au hasard hors des moteurs montrés, et vos verdicts donnent un taux
d'erreur publié par passage ».

## 5. Construction, lot par lot (proposé, à ajuster après les réponses)

1. **Lot 1 — contrat et cœur purs (gratuit)** : l'objet `recherche`, les quatre sorts, les vérifications du code
   (I3, I4), le repère extérieur (I9), la société fictive (I2) ; mesure gratuite : pour les dix cases les plus
   lourdes de NVDA et RVMD, ce que M3 contient déjà (recherche par mots, sans modèle).
2. **Lot 2 — la lecture du dossier** (payant, plafonné) : chemise d'une case, lecture, citations vérifiées ;
   « déjà au dossier » détecté (I6, I7).
3. **Lot 3 — la recherche au dehors** par le chemin de M2 (« il manque X ») ; la famille presse et **7b**.
4. **Lot 4 — la méthode de rechange et la clé de répartition** (arbitrages 1-2 « après le lot 3 ») : proposition
   motivée par l'introuvable, via le geste de M7 ; un chiffre réuni découpé par une clé sourcée ; consensus
   reconstitué (7b) ; leviers de coût (a)-(c).
5. **Lot 5 — l'écran et vos gestes** (valider, corriger, refuser), aperçu, journal.
6. **Lot 6 — passage réel** NVDA et RVMD, mesures I7, I10, I11 publiées ; tri soldé.

### Lot 1 CONSTRUIT le 2026-12-22 (contrat 1.0.0, référentiel 1.0.0 ; aucune migration, aucune dépense)

Module `app/modules/recherche/` (tables futures au préfixe `enquete_` : `recherche_` percutait 15 chaînes de l'ancien
code), détail : son `ARCHITECTURE.md`. Pur : périmètre d'un passage, passe légère, vérifications d'une fiche,
repère extérieur, synthèse de pilotage (cinq moteurs, exceptions, sondage de trois tiré par empreinte).
- Corrigé en route sur le réel : une **plateforme** (dépense, RVMD « ras on inhibitors ») est toujours chiffrée comme
  les coûts ; la **passe légère dépend de la méthode** (Hugging Face, accord à conclure, n'a pas de ventes au pic :
  son marché et sa part visés) ; une part non publiée est retenue **avec ses sœurs**.
- Périmètre réel (classeurs rangés) : **NVDA 28 hypothèses** (Hyperscale + ACIE = 92,9 %, coûts et société, Hugging
  Face en passe légère ; Edge hors) au lieu de 69 ; **RVMD 29** (daraxonrasib × PDAC 2L+, zoldonrasib × CRC 1L par son
  débat, la plateforme, coûts) + 4 ventes au pic en passe légère ; **SpaceX 2** (débats) + 7 en attente (pas de base).
- Contrôles : `check_recherche` 70/0 (société fictive + classeurs NVDA 2480 et RVMD 2595 copiés de la production),
  `negatif_recherche.sh` 59/59 (vert vérifié sur le code intact avant les mutations) ; charte et architecture vertes ;
  suite 8541, seul rouge connu.
- **Mesure gratuite** (`tools/mesurer_dossier_m8.sh`, recherche par mots de M3, lecture seule ; sorties :
  `mesures/2026-12-22-m8-lot1/`) : la recherche par mots **ne sait pas dire** si une pièce est au dossier. Les
  « pistes » sont surtout du bruit (« hyperscale market opportunity » → la description du nouveau découpage ;
  « analysts » → un facteur de risque ; « expected to be » → la sécurité informatique) ; le compte (NVDA 9/15, RVMD
  13/15) n'est **pas** une mesure de I7. Constats utiles : (1) **aucune ligne du dossier ne chiffre le marché**
  d'Hyperscale, d'ACIE ou du PDAC 2L+ — les hypothèses les plus lourdes viendront du dehors (lot 3) ou d'une
  estimation : le lot 3 est sur le chemin critique ; (2) la **prévision de la direction** de NVDA est probablement
  au dossier (section « Outlook » du communiqué du 2026-11-17) : premier candidat « déjà au dossier » ; (3) les coûts
  ont leur historique chez M4 : leur tendance passée est un point de départ gratuit.
- **Suite** : lot 2 (la lecture du dossier, payante et plafonnée) — c'est elle, et non la recherche par mots, qui
  mesurera I7.

### Lot 2 CONSTRUIT et mesuré le 2026-12-22 (contrat 1.1.0, référentiel 1.1.0 ; aucune migration ; rien de branché)

*Ce que ferait un vrai fonds* : l'analyste ouvre le dossier une fois — le dernier document de chaque genre d'abord —,
la liste des cases en main ; pour chaque case il note le chiffre et la ligne, ou « pas dans le dossier » et où il a
regardé ; le modélisateur ne reprend un chiffre que s'il le retrouve écrit, pour la bonne période, et fait lui-même
la conversion d'échelle. Détail du construit : `app/modules/recherche/ARCHITECTURE.md` § « Lot 2 ».

- **Contrôles** : `check_recherche` 96/0 ([L9] : société fictive, dossier en mémoire, modèle simulé), négatif 80/80
  (vert vérifié sur le code intact) ; charte et architecture vertes ; suite 8566, seul rouge connu.
- **Mesure réelle** (`tools/mesurer_recherche.sh lire TICKER`, transaction annulée, rien rangé ; sorties :
  `mesures/2026-12-22-m8-lot2/`, trois passages par société après deux corrections de consigne) :

| | NVDA | RVMD |
|---|---|---|
| Chemise | 40 documents entiers, 1,58 M car. (≈ 395 000 jetons) ; 1 page produit omise | 23 documents, 1,45 M car. ; 2 rapports trimestriels anciens omis |
| Lectures / coût | 13 / **0,043 $** (1ʳᵉ 0,029 $, puis ≈ 0,001 $ : cache) | 17 / **0,039 $** |
| Trouvées au dossier | 1 / 30 — prévision T4 : 130 Md$ ± 3 % | 2 / 33 — rémunération en actions 2026 : 270-290 M$ ; amortissements (douteux, ci-dessous) |
| Refus du code | 0 | 0 |

- **Corrigé en route (causes, pas exemples)** : (1) la consigne laissait un « plus ou moins » écrit de côté → règle
  explicite ; (2) **tout-ou-rien** : une hypothèse demandée sur cinq ans était écartée faute des années 2 à 5 (NVDA
  impôt 2027 16-18 %, RVMD rémunération en actions 2026) → réponse partielle attendue ; (3) **période** rendue en
  texte libre, un trimestre passé pris pour l'année 1 (RVMD coût des ventes 327 k$) → chaque valeur porte la fin et la
  durée de sa période, confrontées par le code à la colonne ; la question nomme un exercice par l'année où il finit.
- **Limites constatées** : la durée est **déclarée** par le modèle — « 2026 (remaining three months) » déclaré
  12 mois (RVMD), et un échéancier d'amortissement des seuls actifs incorporels pris pour les amortissements totaux
  (le sens échappe à la garde). NVDA impôt 2027 (16-18 %) toujours manqué au 3ᵉ passage alors que la lecture le cite
  dans ses recherches : la stabilité (I11) reste à mesurer.
- **Constat principal** : le dossier d'une société ne contient presque rien de ce que la commande demande, parce que
  la commande demande **des années futures** (A1-A5) et des niveaux de long terme, que la société ne publie pas, sauf
  la prévision de l'année en cours. Les « pas au dossier » sont honnêtes (documents et lignes nommés) : ce n'est pas un
  défaut de lecture. Les coûts relèvent de la **tendance publiée** (M4) et de la prévision de la direction ; les marchés
  du **dehors** (lot 3) ou de l'estimation (lot 4).
- **Premier « déjà au dossier » réel (I7)** : le chiffre d'affaires **Hyperscale par trimestre** de l'exercice 2027
  (37,9 / 48,7 / 60,1 Md$) est écrit dans les commentaires du directeur financier, alors que le classeur ne l'a pas
  (il n'est pas dans les comptes structurés) : défaut de rangement à renvoyer à M4 / M7.

**Question pour l'utilisateur (à poser avant le lot 3)** — *Ce que ferait un vrai fonds* : pour les coûts, l'analyste
ne cherche pas cinq années de chiffres ; il prend l'année 1 dans la prévision de la direction (ou la tendance récente),
fixe un niveau de long terme (« marge normative »), et le modèle fait la transition. Faut-il (a, recommandé) ne
commander à la recherche que l'année 1 et le niveau de long terme des coûts, les années intermédiaires étant calculées
par la convergence du classeur ; ou (b) garder la commande année par année (la recherche les laissera presque toutes
« pas au dossier », puis à l'estimation) ? Et : l'écart posé autour d'un chiffre seul (± 10 % société, ± 25 % cabinet)
vous convient-il comme valeur de départ ?

### Arbitrages du 2026-12-22 (suite, après le lot 2)

1. **Coûts : l'année 1 et le niveau de long terme** (option a). L'année 1 vient de la prévision de la direction ou de
   la tendance récente (M4) ; le niveau de long terme est la part normative ; le code calcule les années 2 à 5 en
   pente régulière (calcul neuf, gratuit). **Réserve de l'utilisateur** : certaines lignes demandent une trajectoire
   propre (les investissements d'un programme de centres de données ne sont pas récurrents) — règle à proposer.
2. **Écart autour d'un chiffre seul** (« que ferait un fonds ? » → proposition acceptée) : ± 10 % (société) et
   ± 25 % (cabinet) restent la règle de départ, débrayable ; **la fourchette du consensus des analystes la remplace**
   quand elle existe (déjà au classeur, M7 lot 7a) ; **un chiffre de cabinet seul est décalé vers le bas**
   (− 35 % / + 15 %, valeur de départ corrigeable). **En attente** : régler l'écart d'une prévision de la direction
   sur la façon dont la société a tenu ses prévisions passées (suppose de conserver les anciennes prévisions).
3. **Coûts à calendrier propre** (réponse à la réserve du point 1, validé) : par défaut, année 1 + long terme ; une
   ligne de coût est chiffrée **année par année** (méthode « montant annuel » du classeur) puis revient au niveau de
   long terme si l'un de trois signaux est présent : (a) le dossier porte un plan pluriannuel pour cette ligne
   (programme annoncé, prévision au-delà de l'année 1) ; (b) cassure dans les 3 exercices d'historique (part du
   chiffre d'affaires doublée ou divisée par deux — calculée par le code, gratuit) ; (c) l'utilisateur ou un débat
   de la carte la signale. Pas de scission entretien / programme dans le classeur tant qu'une société réelle ne la
   demande pas.
4. **Cache** (mesuré le 2026-12-22, gratuit : NVDA chemise 1,58 M car. ; carte ≈ 180 000 car. renvoyés ≈ 7 fois, ses
   documents presque tous dans la chemise ; filtres 16-36 000 car.) : le cache ne sert que le DÉBUT identique d'une
   demande, et chaque module commence par sa consigne → aucun partage aujourd'hui. Gain d'une chemise commune :
   1 à 2 centimes par société, au prix d'une revalidation de la carte et de la suppression des points de
   validation entre modules. Retenu : (1) **toute nouvelle lecture du dossier met les documents en tête, la consigne
   ensuite** (lots 3, 4, M9-M10, dans la séance de la recherche) ; (2) la carte ne sera réordonnée qu'à sa prochaine
   modification, avec mesure ; (3) jamais de fusion des questions en un seul appel.

### Lot 2 bis CONSTRUIT le 2026-12-22 (contrat 1.2.0, référentiel 1.2.0 ; gratuit, rien de branché)

Les arbitrages 1 à 3 ci-dessus dans le code (détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 2 bis ») :
pente des coûts (année 1 → long terme atteint en année 10, années publiées gardées, pièces des deux bouts), calendrier
propre (débat, cassure de l'historique ×2) en exception nommée, écart d'un chiffre seul (consensus pour le chiffre
d'affaires, cabinet − 35 % / + 15 %). La commande à la lecture n'a pas changé : elle accepte déjà une réponse partielle
(souvent l'année 1 seule) ; la pente complète ensuite. `check_recherche` 115/0 ([L10]), négatif 94/94, suite 8586
(seul rouge connu). Constat en route : M7 utilise `part_normative` (« part du chiffre d'affaires à l'horizon ») comme
long terme du **taux d'impôt** — même unité de fraction, mais la définition ne le dit pas : à reprendre à la
prochaine version du classeur.

### Lot 3 CONSTRUIT et mesuré le 2026-12-22 (contrat 1.3.0, référentiel 1.3.0 ; M2 référentiel 1.7.0 ; rien de branché)

*Ce que ferait un vrai fonds* : une case que le dossier ne remplit pas part chez la documentation avec les mots d'une
recherche ; l'analyste ne reprend un chiffre que s'il est attribué, dans la phrase même, à qui le publie sous sa
responsabilité (société, concurrent ou client, cabinet ou fournisseur de données cité) — jamais l'estimation d'un
journaliste. Détail du construit : `app/modules/recherche/ARCHITECTURE.md` § « Lot 3 ».

- **Construit** : M2 — deux genres à sujet obligatoire cherchés au web ouvert (`chiffres_de_marche`,
  `chiffres_sur_la_societe`) ; M8 — les demandes (seules les « pas au dossier » dont la grandeur se publie au dehors :
  I6), les mots proposés par la lecture du dossier dans le même appel (interrupteur, ordre 0 = nom de la ligne +
  termes), la chemise du dehors (source admise par M1 seulement, #145 ; « déjà au dossier » nommé : I7), la lecture
  (documents en tête), le **rang de chaque source décidé par le code**, la fiche qui porte les recherches du dossier
  puis du dehors (I5).
- **Contrôles** : `check_recherche` 140/0 ([L11]), négatif 116/116 ; `check_recueil` 85/0 ([B15]), négatif 70/70 ;
  charte (M8 lit M2 et M1, déclaré) ; suite 8617 (seul rouge connu).
- **Mesure réelle** (`tools/mesurer_recherche.sh dehors TICKER [--evaluer]`, transaction annulée ; sorties :
  `mesures/2026-12-22-m8-lot3/`) :

| | NVDA (2ᵉ passage, avec évaluation) | RVMD (avec évaluation) |
|---|---|---|
| Recherches au dehors | 5 (marchés Hyperscale, ACIE, Hugging Face) | 9 (marché PDAC 2L+, 6 ventes au pic, lancement, consensus 7b) |
| Documents rapportés / sources jugées | 15 / 13 (5 admises) | 26 / 21 (4 admises, 5 non jugeables) |
| Montrés à la lecture | 4 | 6 |
| Coût | collecte 0,083 $ (évaluation non comptée : outil corrigé ensuite), lectures 0,004 $ | collecte 0,15 $ + évaluation 0,197 $, lectures 0,007 $ |
| Trouvées | 0 / 5 | 0 / 8 (1 refus) |

- **Ce que la mesure dit** (les « pas au dehors » sont justes, relus un à un) :
  1. **Le dehors publie sur un autre périmètre que la ligne** : dépenses d'investissement des hyperscalers (JPMorgan
     ≈ 1 400 Md$ en 2027, Morgan Stanley ≈ 1 600 Md$), pas la dépense en accélérateurs ; ventes au pic Leerink
     ≈ 7,6 Md$ pour daraxonrasib 1L **et** 2L du pancréas métastatique réunis, quand le classeur sépare 1L, 2L+,
     adjuvant. La lecture refuse à bon droit (même périmètre) ; ces chiffres sont des **ingrédients** (lot 4) et des
     **repères de groupe** — question 1 ci-dessous.
  2. **Le consensus (7b) n'est pas publié comme tel** pour RVMD : la presse cite des prévisions de courtiers nommés
     (Truist ≈ 989 M$, Evercore 2,8 Md$ pour 2027). Un « consensus des analystes » sans fournisseur nommé a été refusé
     par le code — question 2.
  3. **Les vendeurs d'études** (MarketsandMarkets, Technavio, DelveInsight…) sont jugés faibles par l'évaluateur (notes
     0,20-0,67, en suspens) : ils ne sont jamais montrés. **L'évaluateur n'est pas stable** : finance.yahoo.com admise
     à 0,93 sur NVDA, en suspens à 0,40 sur RVMD le même jour (même cause que « jugement de modèle instable » ; en
     production une source est jugée une fois et gardée).
  4. **Le moteur n'est pas reproductible** : deux passages NVDA, deux jeux de sources (I11 se mesurera sur les valeurs
     trouvées, pas sur les pages).
  5. **Corrigé en route (cause)** : la consigne ne disait pas au modèle l'écart de dates que le code accepte ; il
     écartait une année civile face à un exercice clos fin janvier → la règle du code est dite (lue au référentiel).
- **Coût** : la lecture est négligeable (cache : 0,0003 $ par lecture après la première) ; l'évaluation des sources
  inconnues domine au premier passage d'une société (≈ 0,2 $), puis s'amortit.

**Questions pour l'utilisateur (avant le lot 4)** — rendues le 2026-12-22, ci-dessous.

### Arbitrages du 2026-12-22 (après le lot 3)

1. **Un chiffre introuvable s'approxime par une méthode nouvelle** (consigne de l'utilisateur) : une donnée que ni le
   dossier ni le dehors ne rendent n'est pas laissée vide ; M8 définit une méthode pour l'approcher à partir de
   grandeurs qu'on peut aller chercher (lot 4).
2. **Un chiffre publié pour deux lignes réunies se sépare par une clé de répartition** (consigne de l'utilisateur,
   remplace l'option « repère de groupe » proposée) : Leerink 7,6 Md$ pour daraxonrasib 1L **et** 2L → le fonds
   découpe ce chiffre entre les deux lignes selon une clé, la clé étant elle-même faite de données à aller chercher
   (lot 4). La somme des parts égale le chiffre réuni par construction.
3. **Consensus reconstitué** (option a, acceptée) : à défaut d'un consensus publié, le code calcule bas / moyenne /
   haut des prévisions de courtiers nommés — au moins 3 courtiers distincts, même exercice, publiées depuis moins de
   3 mois — marqué « consensus reconstitué (n courtiers) ». En dessous de 3 : chaque prévision reste un repère nommé.
4. **Coût du dehors** (question de l'utilisateur : « 0,75 € me semble élevé ») — relevé sur les sorties du lot 3 :
   les 0,75 $ couvraient **tout le banc** (trois passages : NVDA deux fois, RVMD une fois, dont la première évaluation
   de ≈ 35 sources inconnues), pas une société. Par société et par passage : lecture du dossier 0,01-0,04 $ ;
   recherche au dehors 0,04-0,15 $ (Exa ≈ 0,007-0,023 $ par recherche, 5 à 9 recherches) ; évaluation des sources
   nouvelles ≈ 0,2 $ **au premier passage seulement** (une source jugée est gardée). Leviers retenus pour le lot 4 :
   (a) **une recherche par produit et grandeur, pas par ligne** (RVMD : 4 recherches « ventes au pic » quasi
   identiques pour daraxonrasib → 1) ; (b) **le dehors ne repart pas à chaque passage** : seulement pour une case
   nouvelle ou dont la valeur a passé sa fraîcheur ; (c) l'évaluation d'une source n'est demandée que pour un
   document que la lecture montrerait. **Révisé par l'utilisateur le 2026-12-22 : aucun levier de coût pour
   l'instant, on avisera plus tard** (les trois leviers restent notés ici, non construits).


### Lot 4 — proposé le 2026-12-22 (à valider avant construction)

*Ce que ferait un vrai fonds* : quand un chiffre manque, l'analyste le reconstruit à partir de grandeurs que
quelqu'un publie (en pharmacie, les ventes au pic se tirent du nombre de patients × part traitée × prix × durée de
traitement ; en matériel, le marché se tire de la dépense des clients × part consacrée) ; quand un chiffre couvre
deux lignes, il le découpe avec une clé qu'il peut sourcer, et il dit laquelle.

Lu sur les sorties du lot 3 (gratuit), les introuvables tombent en trois cas :

| Cas | Exemple réel | Ce que fait le lot 4 |
|---|---|---|
| La **méthode de la ligne** demande ce que personne ne publie | NVDA Hyperscale : pas de « marché des accélérateurs », mais la dépense des hyperscalers est publiée (JPMorgan ≈ 1 400 Md$, Morgan Stanley ≈ 1 600 Md$ en 2027) | proposer une autre méthode du catalogue de M7 dont les moteurs se publient (`depense_des_clients_et_part`), par le geste « changer de méthode » |
| Un **moteur** est introuvable, la méthode est juste | RVMD ventes au pic de chaque indication | approcher le moteur par un produit de grandeurs observables (patients × part traitée × prix annuel × durée), dimensions vérifiées par le code (`approximation.py` de M7, étendu au moteur) |
| Un chiffre **réuni** couvre plusieurs lignes | Leerink 7,6 Md$ pour PDAC 1L + 2L | part de chaque ligne = chiffre réuni × clé ; clé = une grandeur par ligne prise **à la même source** ; la somme des parts égale le chiffre réuni |

- Les ingrédients d'une méthode ou d'une clé deviennent de nouvelles cases de la commande (dossier, puis dehors).
  **Révisé par l'utilisateur le 2026-12-22** : une ligne est approchée par une méthode, et **chacune de ses grandeurs,
  quelle qu'elle soit et autant qu'il en manque, peut à son tour être modélisée** si elle est introuvable — on ne sait
  pas d'avance ce qu'on trouvera. Arrêt (proposé) : une profondeur maximale au référentiel (départ : 2 étages sous la
  ligne) et le plafond par société ; au-delà, la grandeur reçoit une estimation par classe de référence (catalogue
  « estimée » de M8), marquée comme telle.
- Le modèle propose (méthode, ingrédients, mots de recherche, motif tiré de ce qui manque) ; le code vérifie
  (dimensions, catalogue, clé à somme 1, même source) et calcule ; vous validez par l'aperçu de M7.
- **Clé de répartition, ordre 0** : le nombre de patients (ou d'unités) de chaque ligne ; **raffinement débrayable** :
  × durée de traitement (une 2ᵉ ligne se traite moins longtemps qu'une 1ʳᵉ). Clé incomplète → pas de découpage, le
  chiffre réuni reste un repère sur la somme des lignes, nommé.

**Validé par l'utilisateur le 2026-12-22** : profondeur 2, puis classe de référence ; rester générique quelle que soit
l'entreprise.

### Lot 4a CONSTRUIT le 2026-12-22 (contrat 1.4.0, référentiel 1.4.0 ; pur, gratuit, rien de branché)

Détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 4a ». Le code vérifie et calcule ; la proposition par le
modèle est le lot 4b.

- **Construit** (`modelisation.py`) : modélisation récursive (produit d'ingrédients, unités d'une liste fermée
  composées jusqu'à la grandeur, facteurs d'unité, colonne par colonne, profondeur 2 au référentiel, manques nommés,
  rejouée par `verifier`) ; classe de référence (quartiles, au moins 3 cas) ; clé de répartition (assiette, puis
  intensité débrayable, une source par rôle, repère sinon) ; consensus reconstitué ; méthode de rechange rejouée par
  le geste de M7.
- **Contrôles** : `check_recherche` 181/0 ([L12] : 40 nouvelles vérifications), négatif : voir le commit.
- **Mesure gratuite sur les classeurs réels** : NVDA Hyperscale → `depense_des_clients_et_part` accepté par le rejeu
  de M7, il commande `depense_des_clients` et `part_consacree` (A1-A2 détaillées) — la dépense des hyperscalers
  publiée par les banques devient un ingrédient. **Constat pour le lot 4b** : chez RVMD, la 2ᵉ ligne du pancréas est
  vendue (marché × part) quand la 1ʳᵉ est en développement (ventes au pic) ; un chiffre réuni « ventes au pic 1L +
  2L » couvre donc deux lignes qui ne commandent pas la même variable. La clé découpe aujourd'hui une variable
  commandée par toutes ses lignes (refus nommé sinon) ; à trancher au lot 4b : la part d'une ligne vendue devient un
  repère sur son niveau de pic (marché × part à maturité), pas une hypothèse.

### Lot 4b-1 CONSTRUIT et mesuré le 2026-12-22 (contrat 1.5.0, référentiel 1.5.0 ; aucune migration, rien de branché)

Détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 4b-1 ». Le modèle propose comment approcher chaque
introuvable ; le code vérifie ; aucun chiffre n'est demandé (la recherche des ingrédients est le lot 4b-2).

- **Construit** (`approche.py`) : lignes à approcher (introuvables seules ; sans dimension → classe de référence ;
  un repère — consensus, prévision de la direction — ne se reconstruit jamais) ; une proposition par ligne, chemise
  du dossier en tête (cache) ; méthode de rechange rejouée par M7, seulement si un **moteur** manque et que M7 admet
  le geste ; modélisation vérifiée par ses unités (ingrédients au sort `a_chercher`, la fiche reste introuvable et
  porte sa modélisation) ; ingrédient = grandeur visée, mots refusés par la collecte : refusés ; **renvoi une fois**
  avec les refus du code (#136, débrayable `approche.renvoi`).
- **Contrôles** : `check_recherche` [L13] (208/0), négatif : voir le commit ; suite : voir `checks/LIGNE_DE_BASE.md`.
- **Mesure réelle** (`tools/mesurer_recherche.sh approcher TICKER`, transaction annulée, « pas au dossier » tenant
  lieu d'introuvables ; sorties : `mesures/2026-12-22-m8-lot4b1/`) : ≈ 0,025 $ par société pour la proposition (cache :
  0,03 $ le premier appel, puis ≈ 0,001 $). Sans renvoi : NVDA 4 modélisations gardées / 13 refus, RVMD 4 / 13 ; **avec
  renvoi : NVDA 5 / 11, RVMD 10 / 7** (deux indications de RVMD désormais modélisées avec la durée de traitement).
  Justes : Hyperscale = capex des hyperscalers × part consacrée aux accélérateurs × part prise ; ventes au pic =
  nouveaux cas × part mutée × pénétration × durée × prix. Faibles : « nombre de clients × dépense moyenne » pour un
  marché.
- **Constats (causes, pas exemples)** :
  1. **Une part se décompose naturellement en QUOTIENT** (coût ÷ chiffre d'affaires, ventes ÷ marché) : la forme
     « produit seul » les refuse toutes (8 lignes de coûts NVDA, parts de marché). Non changé : la part d'un coût
     vient de l'historique (pente du lot 2 bis) ; une part de marché en quotient serait circulaire.
  2. **Un flux annuel × un prix annuel** (nouveaux cas par an × prix annuel) donne des $/an² : le modèle oublie la
     durée de traitement ; le renvoi en corrige une partie (3 indications sur 5 restent refusées).
  3. **Les méthodes de rechange acceptées par M7 sont souvent fausses pour un fonds** : les lignes en développement
     de RVMD passent de « lancement, pic » à « population × pénétration » (perdent probabilité de succès et
     calendrier) ; tous les coûts de NVDA passent en « montant annuel » (contre l'arbitrage de la pente) ; les coûts
     de RVMD, société sans chiffre d'affaires, en « part du chiffre d'affaires ». **Question posée à l'utilisateur.**
  4. Corrigé en route : le consensus de RVMD était « modélisé » (patients × durée × prix) — un repère ne se
     reconstruit plus.

### Arbitrages du 2026-12-22 (après le lot 4b-1) — la logique en cinq étapes, VALIDÉE

Guide de mise en place complet (schéma, tableaux, lots) : document « M8 — Modélisation d'une case vide : guide de
mise en place » (https://claude.ai/artifact/RUcKo3RckjaJpr2tzLpEBa), validé par l'utilisateur le 2026-12-22.
Analyse du constat 3 : le modèle avait été induit en erreur par la question, pas par son jugement — l'historique
connu du classeur ne lui était pas transmis (seulement les fiches trouvées du passage), le seul critère offert était
« publiable », le catalogue entier des méthodes lui était offert, et les coûts lui étaient présentés comme un échec.

- **Étape 0 — ce qui se publie** (code, gratuit) : carte de publiabilité au référentiel, grandeur × stade × genre →
  se cherche (étape 1) / se tire de l'historique (étape 2) / s'ancre sur des comparables (étape 4). Absente de la
  carte = se cherche ; débrayable (coupée = tout se cherche). Un repère se cherche, ne se reconstruit jamais.
- **Étape 1 — chercher** : lots 2-3 tels quels, seulement ce que l'étape 0 déclare cherchable.
- **Étape 2 — trajectoire fixée par le stade** (code, `methode_de_depart` de M7 détenteur unique), ancrée sur
  l'historique du classeur, **transmis à chaque lecture** par la fonction de la lecture du dossier. Coûts : pente
  depuis la dernière part publiée, jamais de changement de méthode.
- **Étape 3 — sous-jacents des moteurs manquants** : bibliothèque apprise d'abord (ordre 0), proposition du modèle
  ensuite (ordre 1) en **champs fixes** par grandeur (nom, unité de la liste fermée, périmètre, publieur probable,
  mots) ; **lignes directrices génériques** dans la consigne, sans exemple sectoriel (partir large puis filtrer ;
  publieur nommé ; même périmètre que la ligne ; flux annuel × prix annuel exige une durée ; valeur encaissée nette) ;
  le code tient le structurel (unités, **circularité** — aucun ingrédient ne nomme la ligne ou ses hypothèses —,
  **2 à 5 ingrédients** au référentiel, part entre 0 et 1, triangulation M7) ; renvoi une fois ; **une recherche par
  grandeur**, pas par ligne.
- **Étape 4 — encore manquant** : paramètre décomposé (profondeur < 2, retour à 3) ; classe de référence ; changer
  de méthode **pour une ligne vendue seulement**, entre méthodes de vente, aperçu et validation (retour à 2). Une
  ligne en développement ou de coût ne change jamais de méthode ; une rechange n'est motivée que par un moteur.
- **Bibliothèque apprise** : décomposition validée à l'aperçu, rangée par grandeur × spécialité (kits M7), reprise
  sans appel au modèle, reconduite ; amorcée seulement par du validé, jamais par de l'inventé.
- **Chiffre réuni** : découpé seulement si la phrase citée mot pour mot nomme chaque ligne couverte (vérifié par le
  code), sinon repère sur la somme ; part d'une ligne en développement = hypothèse de ventes au pic, part d'une
  ligne vendue = repère sur son pic. Leerink 7,6 Md$ (RVMD PDAC) : périmètre douteux (article sur un essai 2L), à
  trancher sur la phrase d'origine.
- **Lots** (chacun gardé par check + négatif, accepté sur NVDA et RVMD avant le suivant) : **4b-2** étapes 0 et 2,
  retrait de la rechange proposée par le modèle (gratuit ; acceptation : aucune recherche pour une part de coût
  future — 15 évitées sur NVDA —, trajectoires lues en texte conformes au stade) ; **4b-3** étape 3 réécrite
  (≈ 0,10 $ ; deux passages : aucune décomposition circulaire ni sans durée gardée, mêmes grandeurs pour la majorité
  des moteurs) ; **4b-4** recherche des grandeurs, hypothèses estimées (≈ 0,30 $) ; **4b-5** étape 4 et chiffre réuni
  (≈ 0,30 $) ; **4b-6** bibliothèque, aperçu/validation, branchement, déploiement (≈ 0,10 $).
- **Ouverts** : contenu initial de la carte de publiabilité (à valider au lot 4b-2, depuis les mesures des lots 2-3) ;
  phrase d'origine de Leerink (relance du dehors RVMD, 0,10-0,30 $) ; seuils (plafond 5, concordance entre passages) ;
  source et liste fermée de la spécialité d'une société.

### Arbitrages du 2026-12-22 (suite) — contenu de la carte, concurrents et clients, rangement

- **Mesure gratuite (lots 2-3)** : les 15 parts de coûts « pas au dossier » de NVDA (8 parts à l'horizon, 7 parts de
  l'année) ne partent déjà pas au dehors et coûtent ≈ 0,001 $ de lecture ; RVMD a trouvé 2 montants de coûts (la
  prévision de l'année suivante se publie). Le défaut était la SUITE (tout introuvable partait chez le modèle). La
  carte dit donc, par grandeur : dossier (toujours), concurrents et clients, dehors, et **à défaut** :
  historique (étape 2) : part d'un coût, montant annuel, dépense de développement, taux d'impôt, dilution,
  renouvellement, revenu par client, écoulement, chiffre d'affaires de la ligne, part de marché actuelle ;
  comparables (étape 4) : part d'un coût à l'horizon, croissance de long terme, probabilités de succès et de
  conclusion, année du pic, fin d'exclusivité, année de lancement, pénétration, part consacrée ;
  décomposer (étape 3) : taille et croissance du marché, ventes au pic, population, valeur par unité, dépense des
  clients, base installée, prix, volumes, nombre de clients ; repère jamais reconstruit : prévision de la direction,
  consensus ; hors recherche : trésorerie, actions, flux, mois de survie, émissions. Dehors : liste existante +
  **dépense des clients**. Acceptation 4b-2 : aucune grandeur historique / comparables / repère / hors recherche
  envoyée au modèle.
- **Concurrents et clients** = références retraitées par une méthode simple : taille par addition des acteurs, part
  actuelle (ventes ÷ total des acteurs, non circulaire), prix d'un produit concurrent, comparables (coûts de
  concurrents mûrs, montée d'un lancement analogue), dépense publiée des clients. Un chiffre n'entre dans une
  addition qu'à même périmètre, sinon repère. **Acteurs de chaque ligne (lot 4b-4)** : relevés au dossier (section
  « Concurrence »), noms vérifiés dans le texte par le code, identité par le registre, homonyme jamais tranché (#147).
- **Rangement** : les chiffres d'un concurrent sont des faits du monde rangés UNE fois à son nom (#34) — fiche
  émetteur + socle des comptes M4, « dossier léger » sans carte ni questions ni classeur — jamais dans le dossier de
  la société étudiée (#87) ; le retraitement est un jugement rangé dans le classeur de la société étudiée, par
  renvoi. Analyse 360 seulement si elle sert ailleurs (portefeuille, candidat), en partant du dossier léger. Coût :
  US gratuit, Europe par les dépôts ESEF, sinon rapport annuel lu par M3, non coté = presse et repère. De nouveaux
  comptes du concurrent signalent périmés les retraitements qui les citaient. À vérifier : M4 se remplit pour une
  société non suivie sans lancer le dossier.

### Lot 4b-2 CONSTRUIT et mesuré le 2026-12-22 (contrat 1.6.0, référentiel 1.6.0 ; gratuit, aucune migration, rien de branché)

Détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 4b-2 ».
- **Construit** : carte de publiabilité au référentiel (`publiabilite`, validée à la lecture, débrayable) ; `suites`
  (contrat) et `Approche.suites` : la suite de chaque introuvable qui ne se décompose pas ; `a_approcher` ne garde
  que les hypothèses à décomposer ; méthode fixée (consigne sans rechange, rechange rendue = refusée nommée ; le geste
  pur reste pour 4b-5) ; historique transmis par `dossier.deja_publie` (détenteur unique, le plus récent d'abord —
  corrigé : l'ancienne liste gardait les 12 premières cases, donc les plus anciennes) ; dépense des clients au dehors ;
  croissance du marché en « comparables » (un taux ne se décompose pas en produit — la carte disait autre chose que
  le code).
- **Contrôles** : `check_recherche` [L13] carte coupée, [L14] la carte (220/0) ; négatif 197/197 ; suite : voir
  `checks/LIGNE_DE_BASE.md` (seul rouge connu).
- **Acceptation** (`tools/mesurer_recherche.sh suites TICKER`, gratuit, toute hypothèse tenue pour introuvable ;
  sorties : `mesures/2026-12-22-m8-lot4b2/`) : **NVDA 3 hypothèses sur 30 partent chez le modèle** (les tailles de
  marché ; 14 historique, 12 comparables, 1 repère) ; **RVMD 6 sur 33** (une taille de marché, cinq ventes au pic ; 11
  historique, 14 comparables, 2 repères). Aucune part de coût, probabilité, année ou repère envoyé au modèle ;
  trajectoires conformes au stade (vendu → marché × part, en développement → lancement et pic, accord à conclure,
  plateforme, coûts en part ou en montant). Historique transmis : Hyperscale 60,1 / 48,7 / 43,1 Md$ (trimestres, le
  plus récent d'abord), R&D NVDA 8,6 % (FY2026).
- **Limites vues** : pour les coûts, le classeur ne porte que les exercices complets (pas les 9 mois de l'exercice
  en cours de NVDA) ; la part de marché actuelle de Hyperscale est « historique » mais aucun marché publié ne la
  calcule encore (concurrents : lot 4b-4).

### Lot 4b-3 CONSTRUIT et mesuré le 2026-12-22 (contrat 1.7.0, référentiel 1.7.0 ; aucune migration, rien de branché)

Détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 4b-3 ». Étape 3 réécrite : la proposition décompose une
case vide en grandeurs qu'un AUTRE publie ; le code tient le structurel.
- **Construit** : champs fixes par grandeur (nom, unité, périmètre, publieur, genre du publieur — liste fermée —,
  `correspond_a` — la variable du classeur qu'elle mesure, liste fermée de M7 ou « aucune » —, mots) ; lignes
  directrices génériques dans la consigne, sans exemple sectoriel ; **circularité par le code** : refusée, une grandeur
  classée sur une hypothèse commandée pour la ligne (ou sur la grandeur visée), dont le nom en est le libellé, ou d'un
  publieur de genre circulaire (« société étudiée ») ; **plafond de 5 grandeurs** au référentiel, rejoué par
  `verifier` ; part chiffrée hors de [0, 1] signalée (pour 4b-4) ; refus d'unités qui nomme le facteur manquant
  (« il manque un facteur en « an » ou « mois » ») ; `concordance` de deux passages (forme = unités triées).
- **Contrôles** : `check_recherche` [L15] (240/0), négatif 225/225 ; suite 8717 (seul rouge connu).
- **Mesure réelle** (`tools/mesurer_recherche.sh approcher TICKER --sans-lecture --deux`, toute hypothèse du périmètre
  tenue pour introuvable, transaction annulée ; ≈ 0,035 $ le premier passage, 0,005 à 0,035 $ le second ; ≈ 0,27 $
  pour les quatre essais ; sorties : `mesures/2026-12-22-m8-lot4b3/`, essais intermédiaires en sous-dossiers) :
  - **Circularité tenue sur NVDA** : avant `correspond_a`, 3 grandeurs sur ≈ 10 étaient la part de la ligne sous un
    autre nom (« part captée par l'architecture de la ligne », « part de l'accélérateur retenu ») ; après, 0 — les
    parts se classent `part_consacree` (7), `taux_de_penetration` (2), les populations `population_observable`.
    **Écarté** : un booléen « propre à la société » déclaré par le modèle (0 refus sur 3 cas : un modèle ne s'accuse
    pas ; se classer dans une liste fermée, si).
  - **Aucune décomposition sans durée gardée** (le code la refuse par les unités, toujours).
  - **Concordance NON atteinte** (acceptation : mêmes grandeurs pour la majorité des moteurs) : NVDA 1/3 même forme
    (Hyperscale stable : capex des hyperscalers × part serveurs accélérés × part du contenu accéléré ; ACIE et
    Hugging Face changent de forme d'un passage à l'autre, toutes deux justes) ; RVMD 0 à 2 sur 5, gardées 0 à 5 par
    passage.
- **Constats (causes)** :
  1. **RVMD : la durée oubliée reste la cause dominante** des refus (unités en an⁻² : flux annuel de patients × prix
     annuel), malgré la ligne directrice et le renvoi ; l'indice « il manque un facteur en an » n'a pas changé le
     résultat sur un passage (bruit).
  2. **Patient = « unités » ou « clients » selon le passage** : la liste d'unités porte deux dimensions de population
     (`unite`, `client`) ; un patient compté en unités × un prix par client laisse `client⁻¹` (3 refus sur 11).
  3. **Le mot de trop** : 3 refus pour 9 mots de recherche quand la collecte en admet 8.
  4. **Deux décompositions justes mais différentes ne sont pas une instabilité de jugement** (ACIE : capex × parts,
     ou capacité installée × dépense par unité de capacité) : la forme diverge parce que plusieurs chemins existent.
- **Questions pour l'utilisateur** (avant 4b-4) :
  - Q1 — la concordance par la forme : (a) garder « mêmes unités » comme critère et chercher la stabilité (consigne
    qui impose de partir de la population ou de la dépense la plus large, une décomposition par ligne retenue à la
    bibliothèque dès la première validée) ; (b) accepter plusieurs chemins justes et les faire trianguler (M7 sait
    trianguler) — la concordance mesure alors « au moins une décomposition gardée aux deux passages ».
  - Q2 — population : fusionner les dimensions `client` et `unite` (un client est une unité comptée ; perd la garde
    « clients × prix par appareil ») ou garder les deux et dire dans la consigne qu'une personne se compte en
    « clients ».
  - Q3 — durée : ajouter au référentiel une unité de prix « par traitement » (`$/unité`) mise en avant pour un flux
    annuel (flux × prix par traitement, sans durée) — générique, change la forme plutôt que d'exhorter.

### Lot 4b-3bis CONSTRUIT et mesuré le 2026-12-22 (contrat 1.8.0, référentiel 1.8.0 ; aucune migration, rien de branché)

**Arbitrages Q1-Q3 (utilisateur, 2026-12-22, après une analyse des causes sur les quatre essais du lot 4b-3)** :
Q1 → (b) : la stabilité = « gardée aux deux passages », quelle que soit la forme (la forme par les unités se trompait
dans les deux sens : Hyperscale « même forme » avec deux chaînes différentes, Hugging Face « autre forme » pour la
même chaîne plus ou moins fine ; deux chemins justes se triangulent, M7 sait le faire ; la répétabilité viendra de la
bibliothèque, 4b-6). Q2 → compléter la liste d'unités plutôt que fusionner ou exhorter. Q3 → pas de prix « par
traitement » (rarement publié : il faudrait le reconstruire) ; le code ajoute la durée. Le modèle reste
DeepSeek V4.1-Flash-1017 (1214 : même prix au catalogue ; banc éventuel entre deux lots, avant 4b-4).
- **Construit** : unités `clients/an`, `$/client`, `$/client/mois` ; `completer_duree` (cas strict) ; exemption de mots
  réservée à une durée ; trace des unités proposées dans un refus ; `GARDEE_AUX_DEUX` et le bilan « Stabilité » de
  l'outil de mesure. `check_recherche` [L16] 255/0, négatif 242/242.
- **Mesure réelle** (`mesures/2026-12-22-m8-lot4b3bis/`, ≈ 0,035 $) : NVDA gardée aux deux passages **1/3**, RVMD
  **0/6**. La durée n'a été ajoutée **aucune fois**.
- **Cause, lue grâce à la trace (et non plus déduite)** : sur RVMD, **7 refus d'unités sur 8 sont
  « unités/an × parts × $/client/an »** — le patient compté en « unités », son prix « par client », alors que
  « clients/an » existe désormais ; 1 refus est l'inverse (« clients/an × $/unité/mois × mois »). **L'hypothèse
  « liste asymétrique » est réfutée** : la distinction unité/client est elle-même la source, le modèle ne la tient
  pas d'un ingrédient à l'autre. Le résidu mêle donc un compte et une durée : le cas strict de la durée n'est jamais
  atteint. Deuxième cause : **le plafond de 5** — 3 refus « 6 proposés » et 4 des 7 décompositions ci-dessus en ont
  déjà 5 (un entonnoir de pharmacie : incidence × stade × mutation × traitée × part × durée × prix est long par
  nature). Résiduel : 2 phrases de 9 mots (la limite de 8 est dans la question). ACIE : une durée ajoutée par le
  modèle à tort ($/an × an), refusée à juste titre.
- **Questions pour l'utilisateur (Q4, Q5)** — rejeu gratuit des refus tracés de RVMD (sans les 3 refus « 6 proposés », non tracés) : fusion seule → +1 et +2
  gardées ; fusion + plafond 6 → +3 et +4, soit 5/6 et 4/6 gardées par passage (contre 2/6 et 0/6).
  - Q4 — fusionner les comptes `unite` et `client` en un seul (« unités comptées » : une personne, un appareil, une
    entreprise). Perd la garde « clients × prix par unité », qui n'a jamais attrapé une erreur avérée ; le contrôle
    des ordres de grandeur au lot 4b-4 la remplace en partie.
  - Q5 — la durée ajoutée par le code ne compte pas dans le plafond (le plafond borne ce que le modèle propose), ou
    plafond porté à 6.

### Lot 4b-3ter CONSTRUIT et mesuré le 2026-12-22 (contrat 1.9.0, référentiel 1.9.0 ; aucune migration, rien de branché)

**Arbitrages Q4, Q5 (utilisateur, 2026-12-22)** : un seul compte (`client` fondu dans `unite`, libellés gardés) ; la
durée ajoutée par le code hors plafond (une seule par fiche). `check_recherche` [L17] 258/0, négatif 244/244, suite
8735 (seul rouge connu).
- **Mesure réelle** (`mesures/2026-12-22-m8-lot4b3ter/`, ≈ 0,035 $) : RVMD **3 et 4 gardées sur 6** (contre 2 et 0),
  **la durée ajoutée par le code 4 fois sur 7** ; NVDA 1 et 3 sur 3. Stabilité (gardée aux deux passages) : RVMD 2/6,
  NVDA 1/3. **Plus aucun refus d'unités par le compte ni par la durée** ; il en reste un, « $/mois » (unité hors liste).
- **Cause restante, dominante : la phrase de recherche trop longue** — 7 refus sur 8 (RVMD et NVDA) pour 9 ou 10 mots,
  la collecte en admettant 8 (la limite est dans la question). Chaque fois, une seule grandeur fait tomber toute la
  décomposition.
- **Question pour l'utilisateur (Q6)** : une phrase de recherche trop longue ne refuse plus la décomposition ; la
  grandeur garde sa phrase, signalée, et la recherche (4b-4) la reformule — comme les mots de la durée ajoutée. Sans
  ces refus, RVMD et NVDA auraient gardé presque toutes leurs décompositions aux deux passages.

### Lot 4b-3quater CONSTRUIT et mesuré le 2026-12-22 (contrat 1.10.0 ; référentiel inchangé 1.9.0) — ACCEPTATION ATTEINTE

**Arbitrage Q6 (utilisateur, 2026-12-22)** : une phrase trop longue ne refuse plus la décomposition ; à raccourcir en
4b-4 ; « on avisera si ça réduit la qualité ». `check_recherche` [L18] 260/0, négatif 247/247, suite 8737 (seul rouge
connu).
- **Mesure réelle** (`mesures/2026-12-22-m8-lot4b3quater/`, ≈ 0,028 $) : **RVMD gardées aux deux passages 5/6**
  (6 puis 5 gardées par passage, durée ajoutée par le code 6 fois), **NVDA 2/3** (3 puis 2). L'acceptation du lot
  4b-3 (la majorité des moteurs stable, aucune décomposition circulaire ni sans durée gardée) est **atteinte**, au
  critère « gardée aux deux passages » (Q1). Restent 2 refus d'unités justes : un prix écrit « $/an » sans « par
  unité » (RVMD), un « $ × $ » (NVDA ACIE).
- **À surveiller (qualité, 4b-4)** : libéré, le modèle allonge ses phrases — **30 phrases à raccourcir sur RVMD,
  9 sur NVDA** (9 à 13 mots). La reformulation en 4b-4 est donc un passage systématique, pas une exception ; si les
  recherches raccourcies trouvent moins bien, revenir sur Q6 (par exemple : le code garde les 8 premiers mots, ou la
  proposition rend une phrase courte ET une longue).

### Plafond de mots propre au genre — CONSTRUIT et mesuré le 2026-12-22 (M2 contrat 1.3.0 / référentiel 1.8.0 ; M8 contrat 1.11.0 / référentiel 1.10.0 ; aucune migration, rien de branché)

**Arbitrage (utilisateur, 2026-12-22)** : « pourquoi se fixer une contrainte de mots dans la collecte ? ». Relu : le
plafond de 8 mots est né au M6 lot 4 pour la recherche ciblée **sur le site** (un lien retenu porte TOUS les mots du
sujet — un sujet long ne retient rien) ; il était posé sur toute la collecte, et le M8 l'a hérité pour des phrases
envoyées au **web ouvert**, où le moteur lit une phrase entière. Aucune mesure ne l'avait jamais justifié là.
- **Le plafond devient une propriété du genre** : `sujet_mots_max: 8` sur `liste_des_programmes_ou_produits` seule ;
  `chiffres_de_marche` et `chiffres_sur_la_societe` sans plafond. `contrat.sujet_mots_max(genre)` rend None sans
  plafond ; la carte lit celui de son genre cible (inchangé : 8).
- **M8** : `approche.genre_au_dehors` (`chiffres_de_marche`) dit où une grandeur proposée se cherche ; sa phrase suit
  la règle de ce genre. `mots_a_raccourcir` **retiré** (Q6 sans objet) ; les deux consignes ne nomment plus de nombre
  de mots ; `sujet_du_code` ne raccourcit le nom de la ligne que sous un plafond. Une lettre reste exigée partout.
- Checks : recueil [B14] 86/0, recherche [L11] [L13] [L18] 264/0, carte 165/0, carte_chat 69/0 ; négatifs recueil
  72/72, recherche 251/251, carte_chat 51/51 ; suite 8742 (seul rouge connu `check_signature_modele_persist`).
- **Mesure réelle** (`mesures/2026-12-22-m8-plafond-par-genre/`, `approcher TICKER --sans-lecture --deux`, ≈ 0,13 $ :
  le premier passage paie le cache de la consigne modifiée) : gardées aux deux passages **RVMD 4/6** (5/6 avant),
  **NVDA 3/3** (2/3 avant) — 7/9 dans les deux cas, l'acceptation de 4b-3 tient. **Aucun refus par les mots** ; les 4
  refus RVMD sont d'unités (flux × prix annuel sans durée : `unite·an⁻²·$`) et le plafond de 5 ingrédients (6
  proposés), causes déjà connues — l'écart 5/6 → 4/6 est dans la variance entre passages, pas lié à la règle.
- **Phrases** : 6 à 19 mots (RVMD surtout 8-12, NVDA 9-12), descriptives et ciblées (« American Cancer Society
  Cancer Facts and Figures pancreatic cancer estimated new cases United States »). 7 phrases vides sur RVMD : la
  durée ajoutée par le code, dont les mots restent à formuler (4b-4).
- **Lot 4b-4 allégé** : plus de raccourcissement. Reste : formuler les mots de la durée ajoutée, contrôle des ordres
  de grandeur ; et **mesurer si une phrase longue trouve bien** (qualité des résultats du moteur, non mesurée ici).

### Lot 4b-4 — proposé le 2026-12-22 (à valider avant construction)

*Ce que ferait un vrai fonds* : la décomposition validée devient une liste de courses ; l'analyste va chercher chaque
grandeur chez celui qui la publie, garde le chiffre seulement s'il a la phrase et l'auteur, multiplie, puis regarde
si le résultat tient debout (un marché plus petit que les ventes de la ligne est faux). Une grandeur qui est un
jugement sur l'avenir (la part que prendra le produit, le prix d'un médicament pas encore vendu) ne s'achète pas :
elle s'ancre sur des cas comparables.

Lu gratuitement sur les sorties du lot « plafond par genre » : NVDA 3 décompositions / 10 grandeurs, RVMD 6 / ≈ 33
grandeurs ; parmi celles de RVMD, plusieurs ne se publient pas — « part de marché attendue de zoldonrasib »
(`part_de_marche`), « prix annuel de zoldonrasib » (non approuvé) — et 7 durées ajoutées par le code sans mots.

- **(a) Le tri des grandeurs par la carte de l'étape 0** (code, gratuit) : chaque grandeur passe par la carte de
  publiabilité selon son `correspond_a` ; se cherche → part au dehors ; comparables, historique, repère → ne part pas,
  attend sa suite (historique : tiré du classeur ; comparables : lot 4b-5) ; `aucune` → se cherche.
- **(b) Les demandes** : une par phrase distincte (une grandeur commune à deux lignes est cherchée une fois),
  genre `chiffres_de_marche`, collecte M2, évaluation des sources, lecture M3 — la chaîne du lot 3 telle quelle.
  **Durée ajoutée par le code** : mots formés par le code (nom de la ligne + termes de durée au référentiel), cherchée
  d'abord au dossier (une société publie la durée de traitement de ses essais), puis au dehors.
- **(c) La lecture** : une par décomposition (documents en tête : cache), rend par grandeur la valeur, l'unité écrite,
  la période, la phrase, le publieur cité ; le code vérifie (mot pour mot, échelle, période, rang de la source par
  `rangeur`, conversion dans l'unité de la grandeur, part dans [0, 1]).
- **(d) Le calcul** : produit par colonne (`Evaluation` existante : bas = produit des bas, haut = produit des hauts) ;
  une grandeur trouvée chez plusieurs sources : bas = la plus basse, haut = la plus haute, central = la mieux rangée.
  Périodes : une part publiée pour une année se reconduit aux colonnes suivantes (signalée) ; un montant ne vaut que
  pour sa période ou celles d'une prévision publiée ; les autres colonnes restent vides, nommées (trajectoire, 4b-5).
- **(e) Le contrôle des ordres de grandeur** (code) : une estimation de taille de marché plus petite que le chiffre
  d'affaires publié de la ligne (part implicite > 100 %) → refusée, nommée ; écart de plus de ×3 avec un repère de
  même périmètre trouvé au dehors, ou au-dessus d'un repère de périmètre plus large → signal à l'aperçu.
- **(f) La mesure des phrases longues** : par grandeur, documents rapportés / admis / lus / valeur trouvée ; publiée.
- **Hors du lot** : les acteurs de chaque ligne (concurrents, dossiers légers) → lot **4b-4bis** séparé.
- **Acceptation (écrite avant)** — NVDA et RVMD, transaction annulée, ≈ 0,30 $ :
  - A1 aucune grandeur « comparables / historique / repère » envoyée au dehors (contrôle, à sec, 0 $) ;
  - A2 toute valeur de grandeur a sa pièce mot pour mot et son rang ; aucun chiffre sans auteur cité ;
  - A3 erreurs injectées (échelle × 1000, part écrite 35 pour 0,35, marché < ventes de la ligne) → refus nommés ;
  - A4 au moins une estimation complète par société sur une colonne, contrôle passé, lue en texte par l'utilisateur ;
  - A5 taux de grandeurs trouvées publié ; sous un tiers, la longueur des phrases est remise en cause (rejeu raccourci
    des non-trouvées) avant 4b-5.
- **Questions pour l'utilisateur** : Q7 le tri (a) ; Q8 la durée (b) ; Q9 les périodes et plusieurs sources (d) ;
  Q10 refus ou signal (e).

**Réponse de l'utilisateur (2026-12-22)** : concurrents reportés (4b-4bis) — OK. **Q7 révisée** : « il n'est pas
facile de savoir si une grandeur se publie ou non » ; les grandeurs qui ne se publient pas s'approximent par des
méthodes construites par le modèle. Relu : la carte de l'étape 0 ne dit pas *s'il faut chercher*, elle dit *quoi faire
à défaut* — le tri (a) la durcissait sans mesure. Révision proposée :
- **(a) révisé** : toute grandeur d'une décomposition gardée est cherchée (sauf circulaire, déjà refusée au 4b-3) ;
  le « se publie-t-il ? » devient une **mesure** (trouvée / introuvable par grandeur), que la bibliothèque (4b-6)
  apprend — la carte d'une grandeur s'apprend, elle ne se déclare pas.
- **(a') à défaut** : une grandeur introuvable repart chez le modèle, qui construit sa méthode (décomposition un
  étage plus bas, même consigne, mêmes gardes) — profondeur 2 sous la ligne (validé au lot 4), puis classe de
  référence ; une valeur ainsi construite est marquée **estimée par méthode**, jamais confondue avec une publiée.
- **Coût revu** : ≈ 40 recherches au lieu de ≈ 15 (Exa ≈ 0,015 $ chacune), évaluation des sources nouvelles au
  premier passage, lectures, puis les propositions d'un étage plus bas : **≈ 1 $ pour NVDA + RVMD** (au lieu de 0,30 $).
- **A1 remplacé** : chaque grandeur a un sort (trouvée avec pièce / construite par méthode / introuvable nommée) ;
  aucune ne reste sans sort.

**Arbitrages Q8-Q10 (utilisateur, 2026-12-23) — proposition révisée VALIDÉE** :
- **Q8** : oui, avec des règles généralisables. Une durée n'a d'importance que pour ce qui **paie dans la durée**
  (un traitement, un abonnement, un contrat : le stock de payeurs = arrivées × durée) ; un produit **vendu une fois**
  n'en a pas besoin (flux × prix par unité, les unités le disent déjà) ; un produit **acheté pour investir** en a une
  (son renouvellement), mais elle se trouve dans les données du fournisseur. Donc : les mots de la durée sont formés
  par le code depuis la grandeur qu'elle complète (« durée pendant laquelle X paie »), jamais un vocabulaire de
  secteur ; elle se cherche d'abord au dossier de la société (le fournisseur), puis au dehors.
- **Q9** : validée (part reconduite signalée ; montant à sa période ; central = la source la mieux rangée).
- **Q10** : validée, sous la forme d'un **module de contrôle des ordres de grandeur** (un détenteur unique, réutilisable
  au-delà de M8).

### Lot 4b-4 CONSTRUIT et mesuré le 2026-12-23 (contrat 1.12.0, référentiel 1.11.0 ; module `ordres` 1.0.0 ; aucune migration, rien de branché)

Détail : `app/modules/recherche/ARCHITECTURE.md` § « Lot 4b-4 », `app/modules/ordres/ARCHITECTURE.md`.
- **Construit** : `grandeurs.py` (courses par phrase distincte ; durée ajoutée lue au dossier d'abord, mots formés par le
  code ; une lecture par décomposition ; sources vérifiées par le code et combinées ; unité écrite convertie ; part sans
  période reconduite ; bornes déclarées au référentiel) ; **module `ordres`** (plancher, plafond, repère ; pur) ;
  `Evaluation.trous` (Q9 : une colonne non couverte reste vide, nommée — l'assert [L12] d'avant est changé en ce sens).
  `check_recherche` [L19] [L20] 300/0, négatif 286 + 13 rejouées après correction, toutes détectées ; suite 8780 (seul
  rouge connu). Mode de mesure : `tools/mesurer_recherche.sh grandeurs TICKER [--evaluer] [--a-sec]`.
- **Corrigé à la mesure NVDA** (avant RVMD) : une part rendue en « pourcent » comme unité (alias au référentiel,
  `grandeurs.unites_ecrites`) ; une lecture coupée à 8 000 jetons (`grandeurs.max_jetons` 16 000).
- **Mesure réelle** (`mesures/2026-12-23-m8-lot4b4/`, transaction annulée ; NVDA ≈ 0,28 $, RVMD ≈ 0,91 $ dont 0,61 $
  d'évaluation de 68 sources nouvelles, payée une fois) :
  - **NVDA 0/6 grandeurs trouvées** (2 décompositions gardées ; Hyperscale refusée cette fois par ses unités) ;
    **RVMD 3/33** (prix de liste de RASONQUE 39 800 $ / 30 jours → 477 600 $/an, cité par la société ; 67 530
    nouveaux cas de cancer du pancréas, SEER cité) ; **aucune hypothèse complète** (A4 non atteinte), aucun contrôle
    d'ordre de grandeur n'a donc joué en réel.
  - **Les phrases longues trouvent** : la collecte rapporte des documents pertinents pour presque toutes les courses
    (SEER, ACS, ICER, NICE, communiqués de la société, études de marché) — A5 (« sous un tiers, remettre en cause la
    longueur des phrases ») est sous le tiers, **mais la cause n'est pas la phrase**.
- **Causes, lues dans la trace** :
  1. **Le rang d'un organisme sur sa propre page** (RVMD : 8 refus sur 10) : un chiffre de SEER lu sur seer.cancer.gov,
     de l'ACS dans sa revue, ne nomme pas son auteur dans la phrase (« an estimated 67,530 new cases ») ; le code exige
     le cabinet nommé dans la phrase pour tout document qui n'est ni de la société ni une page investisseurs.
  2. **Les sources non admises** : NVDA 21 sources nouvelles évaluées, toutes en suspens sous le seuil 0,80 (SlashData
     0,67, cabinets de niche) → 6 documents lus sur 25 ; RVMD 47 évaluées, dont pmc.ncbi.nlm.nih.gov (articles
     scientifiques) non admis.
  3. **Le plafond de la chemise du dehors** (800 000 caractères, RVMD) : 14 documents omis, une seule chemise pour
     toutes les décompositions (le rapport ICER fait 313 000 caractères).
  4. **La durée** : 0/5 trouvée ; au dossier, les comptes ne la publient pas ; au dehors, « average duration » ne vise
     pas la publication (les essais publient une « durée médiane de traitement »).
  5. NVDA : le dehors publie l'agrégat (marché « neocloud » 25 / 82 / 212 Md$) plutôt que ses facteurs.
- **Questions pour l'utilisateur (Q11-Q14)** : voir la conversation du 2026-12-23 ; la modélisation un étage plus bas
  (« à défaut », 4b-4b) attend leurs réponses.

### Arbitrages Q11-Q14 (utilisateur, 2026-12-23) et lot 4b-4 suite (contrat 1.13.0, référentiel 1.12.0 ; M1 contrat 1.2.0 / réf. 1.4.0 ; rien de branché)

- **Q11 OK** : un organisme sur sa propre page répond de ses chiffres (`dehors.rang_par_critere`, par le critère sous
  lequel M1 a admis la source : organisme public, publication scientifique → tiers publié ; cabinet sur sa page → cabinet
  cité, nommé par son domaine ; presse : toujours par le cabinet nommé dans la phrase).
- **Q12 OK** : organismes publics et publications scientifiques admis d'office, reconnus à l'**adresse** (M1
  `reconnues_a_l_adresse`, comme #144 ; dépôts avant relecture exclus ; votre révocation tient) ; critère écrit
  `publication_scientifique` ajouté, que l'évaluateur peut proposer. Le reste : votre arbitrage.
- **Q13 OK** (« ne pas plafonner la collecte, ne lire que les documents utiles pour la décomposition ») : une chemise du
  dehors par décomposition.
- **Q14 OK** : le code décide quand la durée manque, la proposition donne ses mots (`duree_au_dehors`).
- **Défaut de conception corrigé (I6)** : seules les durées se lisaient au dossier ; or le 10-Q de RVMD publie les
  populations RAS (≈ 56 000 PDAC, 60 000 CBNPC, 75 000 CRC par an). Toute grandeur se lit d'abord au dossier.
- **Rectificatif de la mesure précédente** : refus de rang d'un organisme sur sa page, 7 sur 10 (et non 8) ; l'évaluation
  des sources était repayée à chaque mesure (transaction annulée) — l'outil garde désormais les évaluations sur l'hôte.
- **Question ouverte de l'utilisateur** : recherche en langage naturel sur les documents, ou raisonnement en plusieurs
  étapes ? Lecture de la trace : voir le bilan de la mesure ci-dessous.
- **Mesure réelle** (`mesures/2026-12-23-m8-lot4b4-suite/`, transaction annulée ; ≈ 1,0 $ : RVMD 0,58 $, NVDA 0,46 $,
  dont 0,50 $ d'évaluation de sources, désormais gardée) : **RVMD 10/29** rendues trouvées (3/33 avant), **NVDA 1/11** ;
  **aucune hypothèse complète**, A4 toujours non atteinte.
- **Lues une à une, les 10 de RVMD ne valent pas 10** : 5 justes (nouveaux cas du pancréas × 3, 51 % au stade
  métastatique, prix de la classe) ; **2 fausses par l'unité** (« 229,000 people » → 229 millions ; « 2 years » → 2 mois) ;
  3 au mauvais périmètre (prix de liste rendu pour un prix net). Rien n'en est sorti : aucune décomposition complète.
- **Corrigé après la mesure, non re-mesuré** (référentiel 1.13.0) : dans une phrase, l'échelle doit être écrite
  (`dossier.mots_d_echelle` ; vaut aussi pour les lots 2 et 3) ; l'unité d'une durée aussi (`grandeurs.mots_de_duree`) ;
  « unité » accentué accepté (3 refus). **Reste ouvert** : brut / net, et une fourchette publiée (28 000 – 32 000 $)
  que la lecture des grandeurs ne sait pas rendre.
- **Les 19 introuvables de RVMD, classées à la main sur la trace** : 5 dont la réponse a été LUE ailleurs dans le même
  passage ou se tire de deux chiffres lus ; 6 partielles ou par analogue ; 6 jugements sur l'avenir (parts de marché,
  adoption) ; 2 sans rien. Exemples : « median time on treatment was about six months » (pancréas) lu dans le dossier
  du poumon, introuvable pour le pancréas ; 46 % de patients traités en 2ᵉ ligne lu dans le dossier de l'adjuvant,
  introuvable pour la 2ᵉ ligne ; 75 000 cas RAS = 50 % des cancers colorectaux, au 10-Q, « introuvable » car on
  demandait le total ; prix net 28 000 – 32 000 $ (Jefferies).
- **Conclusion** : la perte n'est plus dans la collecte, elle est dans l'enchaînement en un seul coup — on décompose avant de
  savoir ce qui se publie, on lit une fois, et ce qui est lu pour l'un est perdu pour l'autre.

### Proposition après la mesure (à valider) — l'enquête en plusieurs tours, remplace 4b-4b

1. **Un carnet de faits par société** : toute lecture note chaque chiffre sourcé utile, même d'un autre périmètre (valeur ou
   fourchette, périmètre dit, phrase), vérifié par le code ; partagé entre toutes les décompositions.
2. **Tour suivant** : le modèle reçoit la décomposition, ce qui manque et le carnet ; il révise (remplacer deux facteurs
   par le chiffre publié, scinder une part composée, prendre un analogue nommé) et donne les nouvelles recherches.
3. **Écart de périmètre en liste fermée** (identique, plus large, plus étroit, autre nature — brut / net) : seul
   « identique » entre tel quel ; les autres exigent un facteur de passage.
4. **Arrêt** : complète, ou rien de neuf au tour, ou 3 tours, ou plafond. Les jugements sur l'avenir → comparables (4b-5).
5. **Recherche dans les documents déjà collectés** : un geste de l'enquête, par les mots d'abord (`chercher` de M3, gratuit) ;
   en langage naturel (vecteurs) seulement si la mesure montre que les mots manquent des passages.

### Prise de recul (demandée par l'utilisateur le 2026-12-23) — à valider ; suspend 4b-4b et la proposition ci-dessus

**Constat** : neuf étapes (4b-1 à 4b-4 suite) sans qu'une seule estimation complète sorte. Les acceptations mesuraient la
forme (unités, stabilité), pas le produit. Cause commune : l'ordre des gestes est inversé — le système découpe une case avant
d'avoir lu, puis cherche chaque morceau seul ; un analyste lit, note, puis choisit le chemin que les faits permettent.
- **La règle de circularité écarte les meilleurs faits** : « plus de 5 000 patients ont reçu RASONQUE » au 30 septembre et
  197,6 M$ en cinq semaines (communiqué T3 de RVMD) n'ont jamais été cherchés ; pour NVDA, ses propres ventes Hyperscale
  rapportées à la dépense de ses clients (180,5 / 750 Md$ ≈ 24 %). Est circulaire un résultat qui entre dans son propre
  calcul, pas un fait publié par la société.
- **Essai du maillon incertain** (`mesures/2026-12-23-m8-prise-de-recul/`, 0,0014 $, même modèle) : un carnet de faits
  PRÉPARÉ À LA MAIN, une question, le modèle écrit la formule, le code calcule. RVMD 2ᵉ ligne : même chemin aux deux
  passages, 2,74 Md$ ; prix net pris, prix de liste et poumon écartés, base ambiguë des 46 % signalée. **Fautes** : cinq
  semaines annualisées comme cinq mois ; jugements déclarés mais absents de la formule (aucune fourchette) ; NVDA
  2 640 Md$ à un passage (croissance annuelle composée cinq fois), 411 à l'autre. À fermer par le code : tout jugement déclaré
  est dans la formule, durées typées, plafond (les ventes ne dépassent pas la dépense des clients), deux chemins confrontés.
  L'essai ne prouve rien sur la constitution du carnet.
- **Organisation proposée** : (1) carnet de faits par société, tenu à la lecture ; (2) cadrage : les 3 à 5 chiffres qui
  décident ; (3) chemin de calcul depuis le carnet ; (4) recherche des seuls manques qui font bouger le résultat, 3 tours au
  plus ; (5) recoupement (ventes réelles, prévisions de courtiers, second chemin) ; (6) votre validation des jugements.
- **Prototype avant tout module** : RVMD PDAC 2ᵉ ligne et NVDA Hyperscale de bout en bout, puis une société jamais vue.

### Prototype de l'enquête (validé et mesuré le 2026-12-23) — DeepSeek V4.1-Flash seul (consigne ferme : aucune comparaison de modèles)

`tools/prototype_enquete.{py,sh}` + `tools/prototype_gabarits.py`, hors de tout module, transaction annulée ; `--test` hors ligne.
Question posée : le chiffre d'affaires d'UNE ligne sur une année à venir.
- **Répartition retenue, par la mesure** : le modèle relève les faits, choisit ceux qui remplissent un gabarit, traduit un manque en
  mots du métier, donne des jugements bornés (cinq réponses, médiane par le code). Le code vérifie les citations (un renvoi des
  refusés), ramène tout à l'année, calcule les croissances des comptes, tient QUATRE gabarits généraux (prolonger les ventes ;
  clients × prix × durée ; abonnés × prix ; dépense des clients × part), contrôle, concilie les chemins.
- **Essayé et abandonné** : la formule libre écrite par le modèle (7 trimestres au lieu de 3,5) ; la relecture par le même modèle
  (elle dégrade : NVDA 441 → 642 Md$).
- **Dernier tour, trois passages par société, 9 estimations complètes sur 9, ≈ 0,10 $ le passage** (centraux, $ par an) :
  NVDA Hyperscale 370 / 379 / 308 Md (repère : consensus × poids de la ligne 377) ; SpaceX Starlink 2027, jamais vue avant :
  21,5 / 24,2 / 26,1 Md (aucun repère extérieur) ; RVMD PDAC 2ᵉ ligne 2027 : 1,2 / 3,5 / 2,2 Md — **ne concorde pas**.
- **Cause RVMD** : la durée de traitement et la part traitée en 2ᵉ ligne ne sont trouvées qu'au passage 3 (2,2 Md) ; sans elles le modèle
  se rabat sur la survie médiane. Sur un carnet CUMULÉ de deux passages (prévision d'Evercore, 2,4 Md, retirée) : 2,2 / 2,3 / 2,9 Md.
  Donc le carnet doit être conservé et enrichi d'un passage à l'autre, pas refait.
- **NVDA passage 3** : le cumul de neuf mois pris pour rythme récent → le code doit imposer la période la plus récente.
- **Trou de module constaté** : la liste d'échelles de M8 s'arrête au milliard (« 1.3 trillion » lu 1,3 milliard) — à porter.
- **Rectificatif** : la part de NVIDIA dans le budget de ses grands clients est 25 à 30 % selon la base, et non « ≈ 24 % »
  (le premier calcul mélangeait des trimestres avant et après reclassement).
- Dépense totale du prototype : ≈ 3 $.

### Obtenir une formule JUSTE (question de l'utilisateur, 2026-12-23 ; essais : `mesures/2026-12-23-m8-prise-de-recul/evalue.py`, `boucle.py`)

Objection fondée de l'utilisateur : une sandbox exécute exactement une formule fausse. Mesuré, V4.1-Flash seul :
- **Évaluer une formule** (19 cas d'école de cinq métiers, 11 fautes connues, 3 réponses à la majorité) : consigne générale 10/11 fautes,
  8/8 justes, mais des motifs faux ; **avec une fiche de méthode 11/11 et 8/8** (3 fautes sur 3 hors fiche). Cas et fiche écrits par la
  même main : à confirmer sur des cas réels.
- **Une fiche mal écrite rend l'évaluateur nuisible** : une phrase ambiguë sur « parc et durée » faisait rejeter une formule juste sur le
  vrai carnet RVMD. Réécrite, avec les unités vérifiées par le code sous les yeux, la formule passe.
- **Boucle écrire → évaluer → corriger, formule LIBRE** (carnets figés, 4 passages) : sans rien, RVMD 1,6 à 9,8 Md et NVDA 198 à 715 Md ;
  avec fiche et évaluateur, RVMD 1,1 à 1,7 Md et NVDA 317 à 499 Md. Acceptées par l'évaluateur : 4 sur 8 (RVMD 1,7 et 1,1 ; NVDA 317 et 347).
- **La faute des « 7 trimestres » est vue à chaque fois, mais l'auteur ne peut pas la corriger** : son langage (+ − × ÷) n'écrit pas
  « 3,5 trimestres ». Il lui manque une brique `prolonger(rythme, croissance)` dont le code tient la distance.
- **Conception retenue (à valider)** : fiche de méthode + briques sûres dans le bac à calcul (#96) + évaluateur à preuve citée + contrôles du
  code ; une formule non acceptée ne sort pas. Les calculs types deviennent des briques et des exemples. Les cas d'école deviennent un contrôle de
  non-régression : toute faute trouvée y entre.
- **Carnet (arbitrage proposé)** : rangé par société, étiqueté par ligne, faits du monde partagés (#34). Ordre proposé : carnet ; bac ; LVMH et
  TotalEnergies ; Capgemini et Microsoft.

### Le carnet de faits — CONSTRUIT et mesuré le 2026-12-23 (module `carnet` contrat 1.1.0 ; migrations 076 et 077 APPLIQUÉES ; utilisé par le prototype seul)

Détail : `app/modules/carnet/ARCHITECTURE.md`. Arbitrage : conservé par société, lu par ligne. DeepSeek V4.1-Flash seul.
- **Le carnet a ses propres tables** : la clé d'une carte validée dépend de toutes les lectures rangées d'une société ; y ranger les pages
  du web aurait rouvert les cartes de NVDA, RVMD et SpaceX. Vérifié : aucune écriture dans les autres tables.
- **La base d'une ligne** (077) : le point de départ, encadré par des ventes publiées, établi une fois (majorité de cinq réponses), conservé.
  SpaceX services Starlink : 5 248 M$ (Connectivité) − 771 M$ (produits, « All products revenue is attributable to the Connectivity
  segment ») = 4 477 M$ au T3 2026.
- **Mesure** (centraux, $ par an) : RVMD 2,00 / 2,05 / 2,18 / 2,18 Md puis 2,18 en non-régression (Evercore 2,4 ; Truist ≈ 1,3) ; SpaceX 26,0 /
  23,6 / 24,5 Md ; NVDA 365 puis 353 Md (Barclays 370 ; consensus × poids 377).
- **Fautes trouvées et fermées par le code** : la croissance comptée deux fois dans un « facteur de passage » (NVDA puis SpaceX) → le point de
  départ est fixé par le code ; un parc d'abonnés publié exclut le calcul par les seules arrivées ; le revenu par abonné est calé sur la base ;
  une seule borne pour les prévisions de tiers (médiane) ; pas de base pour une ligne qui vient de naître.
- **Temps** : ≈ 6 min par passage avant, 2,5 à 4 min avec les jugements en parallèle. **Dépense** du chantier carnet : ≈ 1,9 $.
- **Reste ouvert** : deux faits faux entrés au carnet (total de la société noté comme celui d'un segment ; rayés à la main) → deux chiffres
  différents pour la même grandeur et la même période doivent se signaler seuls ; dollars seulement ; RVMD n'a qu'un chemin de calcul ; le carnet n'a pas
  d'écran ; partage des faits du monde entre sociétés.

### Ordre des travaux et coût (utilisateur, 2026-12-23)

**Arbitrage** : l'essai sur des sociétés neuves (Schneider et TotalEnergies) ne se fait qu'une fois le système construit jusqu'au bout sur
les cas existants (NVDA, RVMD, SpaceX). Remplace l'ordre « LVMH et TotalEnergies ; Capgemini et Microsoft » écrit plus haut.
**Pourquoi les passages ont coûté cher** (10 sorties conservées du prototype et du carnet, 27 passages, 2,34 $) : recherche web 61 % (1,44 $),
modèle 21 % (0,50 $), évaluation des sources 17 % (0,40 $) ; ≈ 0,09 $ le passage. Ce n'est pas le prix du passage, c'est leur nombre et leur
répétition : 129 manques cherchés, dont 48 pour la seule ligne RVMD PDAC 2ᵉ ligne, qui reposent une demi-douzaine de questions sous d'autres mots. Le
garde-fou « déjà cherché » compare les mots : il n'a servi aucune fois. Une partie demande des chiffres qui n'existent pas encore (ventes de 2027).
**Leviers proposés (à valider)** : reconnaître le BESOIN (case du gabarit × ligne) et non les mots ; ne pas chercher un réalisé futur ; mettre au
point sur un carnet figé, sans web, et garder un seul passage réel par société pour l'acceptation.

### Les contradictions du carnet — CONSTRUIT le 2026-12-23 (contrat 1.2.0, référentiel 1.1.0 ; gratuit, sans modèle ni migration)

`lire` rend les contradictions (`app/modules/carnet/ARCHITECTURE.md`) ; le prototype les imprime et marque « CONTREDIT PAR » sur le chiffre que
lit le modèle. `check_carnet.py` 48/0 [N7], négatif 54/54. Carnet réel (lecture seule) : **5 signalements, 5 vrais, aucun faux** ; les deux faits
SpaceX rayés à la main (nᵒˢ 300, 301) auraient été signalés seuls. **RAYÉS le 2026-12-23 avec l'accord de l'utilisateur** :
- NVDA nᵒˢ 192, 193 : 47,5 et 16,1 Md$ sont ACIE, pas Hyperscale (titre mal rattaché dans le PDF ; + 195 % publié pour ACIE).
- RVMD n° 421 : 197,6 milliards au lieu de millions ; nᵒˢ 48, 77, 410, 411 : ventes de 36 jours notées sur 92 (le n° 23 est juste) ; la base
  n° 413 s'appuie sur cette erreur (784 M$ par an au lieu de ≈ 2 Md$ ; le prototype ne la lit pas pour une ligne qui vient de naître).
- SpaceX n° 273 : baisse du revenu par abonné notée en hausse (le n° 235 est juste).

### Le calcul d'une estimation — CONSTRUIT le 2026-12-23 (module `calcul` 1.0.0, `recherche/enquete.py`) ; rien de branché

Détail et mesure : `app/modules/calcul/ARCHITECTURE.md`. Les calculs types réglés du prototype sont le chemin principal, portés mot pour mot ; la
formule libre avec fiche de méthode, briques et évaluateur est le secours (**révise** « Obtenir une formule JUSTE », qui en faisait la règle).
Outil : `tools/mesurer_calcul.sh` (carnet figé, lecture seule, sans web ; ≈ 0,005 $ par société, contre ≈ 0,09 $ un passage du prototype).
Consigne de l'utilisateur : **un seul passage par société** tant qu'on met au point ; réutiliser les enseignements acquis, ne pas repartir de zéro.
**Reste pour finir M8** : (2) ranger l'estimation et la porter au classeur par le geste de M7 ; (3) les autres hypothèses de la commande (coûts,
valorisation : lots 2 et 2 bis) dans le même passage ; (4) la page de synthèse et vos gestes ; (5) un passage réel NVDA et RVMD, acceptation I1-I14.

### (1) L'enquête dans le module — CONSTRUIT le 2026-12-23 (`recherche/releve.py`, contrat 1.14.0 ; carnet 1.3.0, calcul 1.1.0 ; aucune migration)

Détail : `app/modules/recherche/ARCHITECTURE.md`. Passages réels, notes rangées au carnet : NVDA 313 / 355 / 403 Md$ (0,029 $) ; RVMD 1,52 / 2,43 / 3,34 Md$ (0,058 $)
puis, après corrections, 1,25 / 2,05 / 2,85 Md$ (0,070 $). SpaceX non repassée par l'enquête.
- **Trouvé en relisant les faits** : 4 des 9 faits du premier passage RVMD portaient un libellé recopié d'un autre fait (nᵒˢ 511, 512, 513, 516, rayés) → refus par le code.
- **La remise de RASONQUE** (20 à 30 % attendus par la direction, bas de fourchette au T3) est lue mais pas encore entrée au carnet : refusée faute de publieur nommé ;
  le jugement (20 %) la rejoint. Le message de refus dit maintenant qui nommer. La part servie (55 %) porte 85 % de l'incertitude.
- Contradiction ouverte, sans effet sur le calcul : taux de réponse 30 % (n° 99) ou 31,6 % (n° 518, comité indépendant de la FDA).

### (2a) Le classeur commande un chiffre d'affaires, le moteur le chiffre pour cinq ans — CONSTRUIT le 2026-12-23

**Arbitrage de l'utilisateur** : le moteur chiffre un chiffre d'affaires futur, c'est ce dont le classeur a besoin ; un analyste ne remplit pas d'abord un marché puis une
part. Écarté : ma proposition de passer les années 3 à 5 par marché × part, qui repartait des cases dessinées avant la prise de recul.
- **Classeur** (référentiel 1.6.0) : méthode `estimation_de_la_ligne`, départ de toute ligne vendue ; elle commande `chiffre_affaires_estime` (A1 à A5) et la croissance
  de long terme. Les autres méthodes restent au catalogue ; `approximation_de_depart` coupé (une ligne non publiée part de sa base).
- **Année entamée** : le publié est compté, seuls les jours restants s'estiment (NVDA A1 : 219 Md$, 52 % du consensus, le poids actuel de la ligne).
- **Années lointaines** : un rythme trimestriel ne se prolonge pas au-delà de 8 trimestres (constaté : NVDA 1 057 Md$ en A5) ; le budget d'une autre année demande son évolution.
- **Un seul modèle par ligne**, monté sur la première année entière puis déroulé, chaque année partant des jugements de la précédente (constaté : RVMD changeait de
  modèle chaque année, 2027 de 2,05 à 1,10 Md$).
- **Passage réel** (centraux, A1 à A5 ; `mesures/2026-12-23-m8-trajectoires/`) : NVDA Hyperscale 219 / 355 / 474 / 521 / 466 Md$ (0,013 $) ; RVMD PDAC 2ᵉ ligne
  0,71 / 2,00 / 2,00 / 2,00 / 2,00 Md$ (0,009 $).
- **À regarder** : la baisse de NVDA en A5 (part jugée à 0,85 de l'actuelle : concurrence) ; le plat de RVMD (aucun fait sur l'évolution de sa part). Ce sont des jugements.
**Reste de (2)** : ranger l'estimation (migration 078, à montrer avant de l'appliquer) et la porter au classeur ; un classeur neuf se rangera sous le référentiel 1.6.0.
