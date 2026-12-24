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

## Lot 3 : la recherche au dehors (`dehors.py`, contrat 1.3.0, référentiel 1.3.0 ; 2026-12-22)

*Ce que ferait un vrai fonds* : une case que le dossier ne remplit pas part chez la documentation avec les mots d'une
recherche ; l'analyste ne reprend un chiffre que s'il est attribué, dans la phrase même, à qui le publie sous sa
responsabilité — jamais l'estimation d'un journaliste.

- **Les demandes** (`demandes_au_dehors`, gratuit) : seulement les fiches « pas au dossier » de la lecture du dossier
  (I6 : une fiche qui porte déjà une recherche au dehors ne repart pas), dont la grandeur est à `dehors.variables`
  (marché, croissance du marché, ventes au pic, année de lancement, consensus ; jamais une part, qui se calcule, ni une
  probabilité, qui s'ancre sur une classe de référence). Les mots : ceux que la lecture du dossier propose
  (`au_dehors`, même appel, sans dépense : elle sait ce que la ligne vend), écartés et nommés si la collecte les
  refuserait ; à défaut, ou interrupteur `sujet_propose` coupé, le nom de la ligne et les termes du référentiel (une
  ligne « #… » : les termes seuls). Une même recherche une fois ; « depuis » = 18 mois avant le jour.
- **La collecte** est celle de M2 (genres `chiffres_de_marche`, `chiffres_sur_la_societe`, à sujet obligatoire, au web
  ouvert seulement) ; les sources inconnues passent à son évaluateur (#145). M8 reçoit le recueil.
- **La chemise** : les documents rapportés, lus par M3, d'une source admise, dans l'ordre des demandes ; non admis, non
  lus, plafond, **déjà au dossier** (même contenu sous un autre genre : I7) — chacun nommé.
- **La lecture** : une par ligne (`dossier.lire_par_ligne`, boucle commune au dossier), documents en tête puis la
  consigne (arbitrage du 2026-12-22 sur le cache) ; l'écart de dates que le code accepte est dit au modèle (une année
  civile vaut pour un exercice clos à moins de 45 jours de son 31 décembre).
- **Le rang d'une source, par le code** (`rangeur`) : un lieu de la fiche (M1) est la société ; la page de relations
  investisseurs d'une autre société, un tiers publié ; tout autre document ne compte que par le cabinet ou le
  fournisseur qu'il cite, nommé dans la phrase citée (sinon refus nommé).
- **La fiche** porte la recherche du dossier, puis celle du dehors (mots, origine, ce qu'elle a rapporté), puis ce que
  la lecture a regardé ; rien rapporté → introuvable sans appel au modèle. `fiches_du_passage` : celles du dehors
  remplacent celles du dossier.

## Lot 4a : approcher ce qu'on ne trouve pas (`modelisation.py`, contrat 1.4.0, référentiel 1.4.0 ; 2026-12-22 ; pur)

*Ce que ferait un vrai fonds* : une grandeur introuvable se reconstruit à partir de grandeurs que quelqu'un publie ;
chaque ingrédient introuvable peut l'être à son tour ; au-delà d'une profondeur, il s'estime sur des cas comparables.
Un chiffre publié pour plusieurs lignes réunies se découpe par une clé sourcée ; sans consensus publié, le fonds
reconstitue le sien ; une méthode qui demande ce que personne ne publie se change. Rien n'est propre à une société :
unités, profondeur, rôles de la clé, seuils sont au référentiel.

- **La modélisation** (`evaluer`, `modeliser`) : une `Modelisation` = un produit d'`Ingredient` (nom observable, unité
  de la liste fermée `modelisation.unites`, sort trouvé / estimé / introuvable / modélisé). Le code compose les
  dimensions jusqu'à celle de la variable (M7, à défaut `dimension_des_variables` ; une variable sans dimension — une
  année, une croissance — ne se modélise pas), applique les facteurs (un mois = 1/12 an), calcule colonne par colonne
  (bas × bas, haut × haut). Chaque ingrédient peut être modélisé à son tour jusqu'à `profondeur_max` étages (2) ;
  au-delà, signalé. Un introuvable est un manque : « à modéliser » avant la profondeur maximale, « classe de référence
  attendue » à la profondeur maximale ; une classe de référence avant est signalée. Un manque → la fiche reste
  introuvable, la modélisation portée ; sinon estimée (méthode `modelisation`), pièces de toutes les feuilles.
  `verifier` rejoue toute modélisation portée (unités, profondeur, valeurs recalculées).
- **La classe de référence** (`classe_de_reference`) : quartiles des cas sourcés (un cas par nom), au moins `cas_min`.
- **La clé de répartition** (`repartir`) : part d'une ligne = produit de ses facteurs ÷ somme ; le premier rôle
  (assiette) est la règle simple, les suivants (intensité) un raffinement débrayable, pris seulement s'il est complet
  et d'une seule source ; une assiette incomplète ou de deux sources → pas de découpage, le chiffre réuni reste un
  repère (nommé). Somme des parts = chiffre réuni.
- **Le consensus reconstitué** (`consensus_reconstitue`) : par colonne, bas / moyenne / haut des prévisions de
  courtiers nommés (la plus récente de chacun, moins de `mois_max` mois, pas après le jour) dès `courtiers_min` ;
  en dessous, repères nommés ; chaque écartée dit pourquoi.
- **La méthode de rechange** (`rechange`) : motivée par un introuvable de la ligne, rejouée par `m7.retenir` (le geste
  « changer de méthode » de M7, détenteur unique), refusée si tous ses moteurs sont déjà introuvables ; rend les
  hypothèses nouvelles qu'elle commande.

## Lot 4b-1 : la proposition par le modèle (`approche.py`, contrat 1.5.0, référentiel 1.5.0 ; 2026-12-22) — rechange retirée au lot 4b-2

*Ce que ferait un vrai fonds* : devant une case vide au bout de la recherche, l'analyste se demande comment quelqu'un
d'autre l'aurait chiffrée — une autre méthode dont les moteurs se publient, ou un produit de grandeurs publiées. Il
propose ; le modélisateur vérifie ; les chiffres viennent ensuite.

- **Les lignes à approcher** (`a_approcher`, gratuit) : les hypothèses commandées restées introuvables (sans
  modélisation portée), par ligne, dans l'ordre de la commande ; avec une dimension → modélisables ; sans (une année,
  une croissance) → à estimer sur une classe de référence (lot 4b-3). Une autre méthode est possible si le geste de
  M7 l'admet (`m7.catalogue_des_methodes`, détenteur unique) **et** qu'un moteur de la méthode en vigueur manque.
- **Une proposition par ligne** (`approcher`) : même début de message que la lecture du dossier (la chemise, servie
  depuis le cache), puis la ligne (méthode, connu, introuvables et ce qui a été cherché, catalogue de rechange,
  unités de la liste fermée, plafond de mots de la collecte) ; consigne et modèle au référentiel (`approche`) ;
  plafond de dépense comme la lecture. Aucun chiffre n'est demandé.
- **Le code vérifie** : une rechange par `modelisation.rechange` (rejeu de M7) ; une modélisation par
  `modelisation.evaluer` — ingrédients au sort `a_chercher` (nom, unité, définition, mots), unités composées jusqu'à
  l'unité visée ; un ingrédient qui est la grandeur visée, des mots que la collecte refuserait : refusés, nommés.
  Gardée, la fiche reste **introuvable** et porte sa modélisation (motif : « à chercher ») ; « aucune » avec motif →
  sans voie.
- **À venir** : lot 4b-2 — la recherche des ingrédients par les lots 2-3 (puis modélisation d'un ingrédient
  introuvable, profondeur 2) ; lot 4b-3 — classe de référence (cas comparables cherchés), chiffre réuni déclaré par
  la lecture et sa clé ; passage réel NVDA / RVMD.

## Lot 4b-2 : l'étape 0 et la méthode fixée (`approche.py`, contrat 1.6.0, référentiel 1.6.0 ; 2026-12-22 ; gratuit)

*Ce que ferait un vrai fonds* : avant de chercher, l'analyste sait ce qu'il fera d'une case vide — une part de coût
part des derniers mois publiés, une probabilité de succès s'ancre sur des cas comparables, un consensus se lit ou
manque ; seule une grandeur qu'on peut reconstruire part en décomposition. La méthode de la ligne suit son stade
(M7) : la proposition ne la change pas. Guide : M8 § « Arbitrages … (après le lot 4b-1) » et « (suite) ».

- **Carte de publiabilité** (`publiabilite` au référentiel, validée à la lecture) : `a_defaut` donne la suite d'un
  introuvable parmi `SORTS_A_DEFAUT` (historique, comparables, decomposer, repere, hors_recherche) ; une grandeur
  absente se décompose ; sans dimension, elle s'estime sur des comparables (motif nommé) ; un repère reste un repère,
  carte coupée comprise ; `actif` false : règle simple (tout se décompose). `concurrents_et_clients` : déclaré, lu au
  lot 4b-4. Dehors : la dépense des clients rejoint `dehors.variables`.
- **`suites`** (contrat, gratuit) : chaque introuvable qui ne se décompose pas, sa suite et son motif ; rendues aussi
  dans `Approche.suites`. **`a_approcher`** ne garde que les hypothèses à décomposer.
- **Méthode fixée** : la consigne ne propose plus de rechange ; une rechange rendue est refusée, nommée (le geste
  pur `modelisation.rechange` reste pour le lot 4b-5 : ligne vendue seulement, après l'échec de la décomposition).
- **Historique transmis** : `dossier.deja_publie` (détenteur unique, lecture du dossier ET proposition), colonnes
  les plus récentes d'abord — l'ancienne liste gardait les 12 premières cases dans l'ordre du classeur, donc les plus
  anciennes. La question de la proposition porte `deja_publie_pour_la_ligne` et `deja_trouve_pendant_ce_passage`.
- **Mesure gratuite** : `tools/mesurer_recherche.sh suites TICKER` (toute hypothèse du périmètre tenue pour
  introuvable ; trajectoire et historique transmis par ligne ; suite de chaque hypothèse).

## Lot 4b-3 : l'étape 3 réécrite (`approche.py`, contrat 1.7.0, référentiel 1.7.0 ; 2026-12-22)

*Ce que ferait un vrai fonds* : une case à reconstruire se décompose en grandeurs qu'un AUTRE publie sous sa
responsabilité, en partant large (une population, une dépense mesurée) puis en filtrant jusqu'au périmètre de la
ligne ; on note pour chacune qui la publie. Le modélisateur refuse ce qui tourne en rond. Guide : M8 § « Arbitrages
… (après le lot 4b-1) », étape 3.

- **Champs fixes** : chaque grandeur proposée porte `nom`, `unite` (liste fermée), `perimetre`, `publieur`,
  `genre_du_publieur` (liste fermée `approche.publieurs`), `correspond_a` (la variable du classeur qu'elle mesure,
  liste fermée de M7, ou « aucune »), `au_dehors` ; un champ vide : refusée, nommée. `Ingredient.definition`
  devient `perimetre` (+ `publieur`, `genre_du_publieur`, `correspond_a`) : rien n'était rangé.
- **Lignes directrices génériques** dans la consigne, sans exemple sectoriel : partir large puis filtrer ; même
  périmètre ; publieur nommé ; flux annuel × prix annuel exige une durée ; valeur encaissée nette ; se classer dans
  le vocabulaire du classeur (la part que prend la ligne = `part_de_marche`, la part qui adopte l'offre =
  `taux_de_penetration`) ; pas de circularité ; nombre de grandeurs. Le code n'en vérifie que le structurel.
- **Circularité (code, par la forme)** : une grandeur classée par `correspond_a` sur une hypothèse commandée pour la
  ligne (ou sur la grandeur visée), ou dont le nom est le libellé d'une telle hypothèse
  (`_hypotheses_de_la_ligne`, aussi transmis dans la question) ; un genre de publieur marqué circulaire au
  référentiel (« société étudiée »). Une pénétration pour des ventes au pic reste admise (ce n'est pas une
  hypothèse de la ligne ; elle s'ancrera sur des comparables). Écarté à la mesure : un booléen
  « propre à la société » déclaré par le modèle (0 refus sur trois parts de la ligne déguisées — un modèle ne
  s'accuse pas ; se classer dans une liste fermée, si). Le code boursier n'est pas cherché dans les noms (« A »,
  « ON » feraient de faux refus).
- **Plafond** : `modelisation.ingredients_max` (5) dans `_evaluer`, donc rejoué par `verifier` ; une part chiffrée
  (unité sans dimension) hors de [0, 1] est signalée (sert au lot 4b-4).
- **Stabilité** : `concordance(premier, second)` (contrat, pur) compare deux passages hypothèse par hypothèse ; la
  forme = les unités triées (ce que le code vérifie), les noms libres seulement montrés. Mesure, pas garde.
- **Mesure** : `tools/mesurer_recherche.sh approcher TICKER --sans-lecture [--deux] [--a-sec]` — toute hypothèse du
  périmètre tenue pour introuvable, sans lecture du dossier ; `--a-sec` imprime la question, 0 $.

## Lot 4b-3bis : la durée complétée, les unités symétriques, la stabilité par « gardée aux deux » (contrat 1.8.0, référentiel 1.8.0 ; 2026-12-22)

Arbitrages Q1-Q3 du 2026-12-22 (M8 § « Lot 4b-3bis »).
- **Q3 — la durée par le code** (`modelisation.completer_duree`, appelée par `approche.modelisation_proposee` avant
  l'évaluation) : les présents = les arrivées par an × la durée de présence. Cas strict seulement ; hors de lui, la
  décomposition passe telle quelle et les unités la refusent (l'indice « il manque un facteur en … » demeure).
  L'ingrédient ajouté porte `complete_par_le_code`, « à chercher », sans mots (formulés à la recherche, 4b-4) ;
  l'exemption de mots ne vaut que pour une unité de durée, sinon signal (rejoué par `verifier`).
- **Q2 — unités symétriques** : chaque compte (`unite`, `client`) a stock, flux et prix par chose, par an, par mois ;
  les deux comptes restent distincts. **Mesure : insuffisant** — le modèle compte le patient en « unités/an » et
  paie « par client » (7 refus sur 8 avec la trace) : voir M8.
- **Q1 — stabilité** : `GARDEE_AUX_DEUX` (même forme ou autre forme) ; la forme reste un repère de lecture.
- **Trace** : un refus d'unités liste les unités proposées (`[a × b × c]`) — la cause se lit au lieu de se déduire.

- **Lot 4b-3ter (Q4, Q5 ; contrat et référentiel 1.9.0)** : `client` fondu dans `unite` (les libellés « clients »,
  « $/client/an »… restent, même dimension) ; le plafond compte les grandeurs PROPOSÉES, la durée ajoutée n'y entre
  pas (une seule par fiche, sinon signal). Perdue : la garde « clients × prix par appareil » (aucune erreur avérée
  attrapée ; l'ordre de grandeur se contrôle au lot 4b-4).

- **Lot 4b-3quater (Q6 ; contrat 1.10.0)** : une phrase de recherche au-delà du plafond de mots de la collecte ne
  fait plus tomber la décomposition ; l'ingrédient porte `mots_a_raccourcir` (le motif), la recherche (4b-4) la
  raccourcit. Une phrase sans mot ou sans lettre reste refusée.

- **Plafond de mots propre au genre (contrat 1.11.0, référentiel 1.10.0 ; M2 contrat 1.3.0, 2026-12-22)** : le
  plafond de 8 mots venait du site (un lien retenu porte tous les mots du sujet) et ne vaut plus que pour la liste des
  produits. Une recherche au web ouvert (chiffres de marché, chiffres sur la société) n'a pas de plafond : la phrase
  proposée est gardée telle quelle, `mots_a_raccourcir` est retiré, et les deux consignes (lecture du dossier,
  proposition) ne nomment plus de nombre de mots. `approche.genre_au_dehors` dit où une grandeur proposée se cherche.

## Lot 4b-4 : chercher les grandeurs (`grandeurs.py`, contrat 1.12.0, référentiel 1.11.0 ; 2026-12-23)

*Ce que ferait un vrai fonds* : la décomposition validée devient une liste de courses ; chaque grandeur se cherche
chez qui la publie ; un chiffre ne se garde qu'avec sa phrase et son auteur ; le produit se pose contre ce qu'on sait
déjà. Arbitrages Q7-Q10 du 2026-12-23 (M8 § « Lot 4b-4 »).

- **Toute grandeur se cherche** (Q7 révisée) : « se publie-t-elle ? » est une mesure (`GrandeurLue.sort`), pas une
  carte déclarée. `courses_des_grandeurs` : une course par phrase distincte (une grandeur commune à deux lignes une fois).
- **La durée ajoutée par le code** (Q8) : celle pendant laquelle une unité paie ; mots formés par le code (nom de la
  ligne + `grandeurs.duree.termes`), lue d'abord au dossier (le fournisseur publie la durée d'usage), puis au dehors.
- **Une lecture par décomposition**, documents en tête (cache) ; la réponse rend par grandeur ses **sources** (cabinet,
  unité écrite, valeurs datées et citées). Le code vérifie chaque chiffre avec `dossier._citation` (détenteur unique :
  mot pour mot par M3, chiffre écrit, échelle accordée à l'unité) ; la période par `periode_accordee` ; le rang par
  `dehors.rangeur` (au dossier : la société, sauf un cabinet nommé dans la phrase) ; l'unité écrite de la liste fermée
  et de même dimension (le code convertit : mois → an, $/client/mois → $/client/an) ; une part dans [0, 1].
- **Plusieurs sources** (Q9) : bas la plus basse, haut la plus haute, central la mieux rangée (`grandeurs.rang_prefere`,
  à rang égal la plus récente) ; une seule : `dossier.ecart_d_un_chiffre_seul` de son rang. Une part sans période est
  reconduite à toutes les colonnes (dit dans la méthode ; `sans_periode.parts_reconduites`, débrayable) ; un montant
  sans colonne est refusé quand la commande en a.
- **Le calcul** : `modelisation.modeliser`, rejoué par le code. **Changé par Q9** : une colonne qu'un ingrédient ne
  couvre pas reste vide, nommée (`Evaluation.trous`, dans le motif de la fiche) — avant, toute la modélisation tombait ;
  aucune colonne couverte reste un manque.
- **Le contrôle des ordres de grandeur** (Q10) : module `ordres` (détenteur unique), bornes déclarées au référentiel
  (`grandeurs.bornes` : marché ≥ ventes de la ligne, ventes au pic ≤ marché), lues à la même colonne (fermeté gardée)
  ou, à défaut, la plus récente connue (souple). Une colonne refusée perd sa valeur ; plus aucune : introuvable, motif.
- **Introuvable** : une grandeur sans rien de retenu porte ses recherches (dossier, course au dehors et ce qu'elle a
  rendu). Sa modélisation un étage plus bas (Q7, « à défaut ») est le lot **4b-4b**.
- **Mesure** : `tools/mesurer_recherche.sh grandeurs TICKER [--evaluer] [--a-sec]` (transaction annulée).
- **Limites** : une erreur d'échelle vers le haut n'est vue que s'il existe un plafond ou un repère ; la devise n'est pas
  vérifiée (un chiffre en euros lu en $ passe) ; « même périmètre » n'est jugé que par la lecture (`perimetre_lu` est
  demandé, pas vérifié).

## Lot 4b-4 suite : Q11-Q14 (contrat 1.13.0, référentiel 1.13.0 ; 2026-12-23) — prime sur la section précédente

- **Dossier d'abord pour toute grandeur** (`lire_au_dossier`, I6) ; seules les absentes ont une course au dehors.
- **Une chemise du dehors par décomposition** (Q13) : `LectureDesGrandeurs.chemises`.
- **Rang d'un organisme sur sa propre page** (Q11) : `dehors.rang_par_critere`, par `emetteurs.critere_de`.
- **Mots de la durée** (Q14) : `duree_au_dehors` de la proposition ; à défaut, nom de la ligne + termes.
- **L'échelle et l'unité de durée s'écrivent dans la phrase** (`dossier.echelle_non_ecrite`, `grandeurs.mots_de_duree`) ; une
  ligne de tableau (sans point final) n'est pas contrôlée.
- **Limites** : un prix brut rendu pour un prix net passe ; une fourchette publiée ne se rend pas ; un document lu pour une
  décomposition n'est pas vu par les autres.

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
| L11 | Lot 3 : I6 (seules les « pas au dossier », grandeurs publiables), mots proposés puis ceux du code (interrupteur), demandes acceptées par M2, chemise (ordre, non admis, déjà au dossier I7, non lu), documents en tête, rang par le code (société, tiers publié, cabinet nommé dans la phrase), I5 (dossier puis dehors nommés, rien rapporté sans lecture), fusion du passage | `[L11] …` |
| L12 | Lot 4a : modélisation (unités composées, facteurs, profondeur bornée, manques, classe de référence à la profondeur maximale, variable sans dimension, rejouée par `verifier`), classe de référence, clé de répartition (somme, raffinement complet et d'une source, repère), consensus reconstitué, rechange par M7 | `[L12] …` |
| L13 | Lot 4b-1 (carte coupée) : lignes à approcher (introuvables qui ont une dimension ; sans dimension : suite « comparables »), unité visée de la liste fermée, une proposition par ligne chemise en tête, historique publié dans la question (le plus récent d'abord, détenteur unique), modélisation gardée introuvable à ingrédients « à chercher », refus nommés (unités, grandeur visée, mots refusés par la collecte, hypothèse inventée, méthode de rechange proposée), repère jamais reconstruit, sans voie, échec compté, plafond | `[L13] …` |
| L14 | Lot 4b-2 : la carte de publiabilité — seules les grandeurs à décomposer partent chez le modèle ; historique, comparables, repère, hors recherche lus au référentiel ; absente = décomposer ; sans dimension = comparables nommé ; suites rendues avec la proposition ; consigne sans rechange ; dépense des clients au dehors ; carte invalide refusée | `[L14] …`, `[L1] refusé : publiabilite…` |
| L15 | Lot 4b-3 : champs fixes remplis (périmètre, publieur, genre, correspondance), genre et correspondance dans leurs listes fermées, circularité (classée sur une hypothèse de la ligne, libellé d'une hypothèse, genre circulaire ; pénétration admise pour des ventes au pic), flux × prix annuel sans durée refusé par les unités, plafond de 5 rejoué par `verifier`, part chiffrée dans [0, 1], question (hypothèses de la ligne, genres admis, bornes), consigne générique sans exemple, concordance de deux passages | `[L15] …`, `[L1] refusé : ingredients_max…`, `[L1] refusé : approche.publieurs…` |
| L16 | Lot 4b-3bis : unités symétriques (`clients/an`, `$/client`, `$/client/mois`) sans fusion des deux comptes ; la durée complétée par le code dans le seul cas strict (manque exactement an¹, un seul flux d'un compte de `populations`, aucune durée déjà là, place sous le plafond, proposition sans autre refus), insérée après le flux, nommée d'après lui ; exemption de mots réservée à une durée (pas de porte dérobée), rejouée par `verifier` ; un refus d'unités montre les unités proposées ; stabilité = gardée aux deux passages (`GARDEE_AUX_DEUX`) | `[L16] …`, `[L1] refusé : modelisation.populations…`, `[L1] refusé : duree_completee…` |
| L17 | Lot 4b-3ter : un seul compte (`client` fondu dans `unite`, libellés gardés) — un patient en unités × un prix par client se compose, la durée complétée ; la durée ajoutée hors plafond (le plafond compte les grandeurs proposées), une seule par fiche, rejouée par `verifier` | `[L17] …` |
| L18 | Une phrase de recherche suit la règle du genre où elle se cherche (`approche.genre_au_dehors`) : au web ouvert, aucun plafond — gardée telle quelle ; un genre du site (8 mots) la refuse ; sans lettre ou vide, toujours refusée | `[L18] …` |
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
- **Lot 3, ce que la garde ne voit pas** : le rang « cabinet » se reconnaît au nom écrit dans la phrase ; une société
  citée par la presse (« Microsoft prévoit… ») passe pour un cabinet (écart − 35 % / + 15 %, prudent). Le même périmètre
  (marché de la ligne et non un voisin) est jugé par la lecture, pas par le code. Le moteur ne rend pas deux fois les
  mêmes pages (mesuré : NVDA, deux passages, deux jeux de sources différents).

## L'enquête sur une ligne (`enquete.py`, 2026-12-23 ; pur)

`question`, `grandeurs`, `bornes` : les comptes du classeur, la base et le carnet mis en forme pour le module `calcul` (même contexte que le
prototype réglé). Point de départ = dernier trimestre publié, à défaut la base, jamais pour une ligne qui vient de naître ; volume du marché,
prévision de tiers et faits contredits marqués. Contrôle : `check_enquete.py` [Q1]-[Q3], `negatif_enquete.sh`.

### L'enquête de bout en bout (`releve.py`, `consignes_enquete.py`, contrat 1.14.0 ; `enqueter`)

Dossier (deux lectures au plus par version du dossier) → base de la ligne → calcul → ce qui manque, cherché au dehors (trois par tour, deux tours) →
calcul. Consignes copiées du prototype réglé. Le dehors passe par `Moyens` (réel : `MoyensReels`, sur la connexion de l'appelant).
- **Aucun besoin n'est payé deux fois** en 30 jours, même sous d'autres mots ; plafond par passage au référentiel.
- **Un libellé du carnet recopié sur un autre chiffre est refusé** (constaté : 4 faits sur 9 au premier passage réel).
- **Celui qui parle se cherche dans le passage**, pas dans la seule phrase : une transcription le nomme au-dessus.
- Contrôle : `check_enquete.py` [Q4]. Outil : `tools/mesurer_enquete.sh TICKER "groupe|ligne" COLONNE [--conserver] [--sans-web]`.
- **Limites** : un fait refusé pour sa forme est perdu jusqu'à la prochaine recherche de ce besoin ; un libellé faux mais original n'est pas vu.
- **`trajectoire`** : les années détaillées d'une ligne, même carnet, même modèle, plafond commun ; l'année entamée = le publié + le reste estimé ; une baisse ou plus d'un
  doublement d'une année sur l'autre se signale.

### Ranger, périmer, accepter (`rangement.py`, contrat 1.15.0, migration 078)

- **`ranger_estimation`** : la trajectoire d'une ligne avec ses calculs, ses jugements et la clé des faits du carnet employés ; la même deux fois : une ligne.
- **`estimations`** : la dernière de chaque ligne ; `perimee`, calculé à la lecture : fait employé rayé, ventes publiées ou années du classeur changées, ligne disparue.
- **`gestes_d_une_estimation`** (aperçu) et **`accepter_estimation`** (votre accord) : un geste « saisir » de M7 par année, dans la transaction de l'appelant ; auteur
  humain exigé ; un refus de M7 annule tout. M8 n'écrit aucune table d'un autre module.
- Contrôles : `check_estimations.py` [R1]-[R3], `check_estimations_persist.py` [P0]-[P3] ; négatifs du même nom.

### Les coûts, la société et le long terme (`societe.py`, contrat 1.16.0, migration 079)

- **`demandes`** : les lignes de coût et de société commandées, avec tout leur historique, et la croissance de long terme de chaque ligne vendue. Ratio régulier : année 1 et niveau
  normal, pente par le code ; montant, ou historique cassé (le plus haut au moins 2 fois le plus bas) : chaque année se juge.
- **`juger_la_societe`** : une lecture du dossier par version (prévisions de la direction, exercice en cours), puis TOUTES les hypothèses jugées ensemble, avec les ventes estimées
  sous les yeux ; médiane de cinq, majorité exigée, bornes au référentiel.
- **L'échelle d'un tableau se lit dans son en-tête**, au-dessus de la ligne citée, par le code (constaté : des milliers lus en millions, RVMD, deux fois).
- **Corrigé** : `calendrier_propre` ne regardait que l'exercice du classeur ; la cassure d'un historique ne pouvait jamais se voir.
- Rangement, péremption (fait rayé, historique nouveau, ventes réestimées) et accord : comme les estimations. Contrôles : `check_hypotheses.py`, `check_hypotheses_persist.py`.

### Les lignes pas encore vendues (`developpement.py`, contrat 1.17.0)

- **Quatre questions séparées** : lancement, pic, fin d'exclusivité, probabilité (une lecture du dossier pour toutes les lignes, médiane de cinq, dates cohérentes, phrase vérifiée
  dans le document) ; puis les ventes au pic par la même enquête, **supposé approuvé**, à l'année du pic. La probabilité ne se mélange jamais aux ventes.
- **Le taux de base** (part des essais de phase 3 qui aboutissent) se cherche une fois par société et reste au carnet ; le jugement part de lui.
- **Un chiffre isolé parmi d'autres chiffres isolés** (graphique dont le PDF mêle les étiquettes) est refusé : son libellé ne se décide pas (constaté sur NVDA et RVMD).
- **Unités** : un accent, un pluriel ou « pourcent » à sa place se lisent ; « 55,000 patients » est écrit en entier.
- Rangé dans `enquete_hypotheses` sous le genre `developpement`. Contrôle : `check_developpement.py` [D1]-[D4]. Outil : `tools/mesurer_developpement.sh`.
- **Limite** : la preuve est une phrase réelle du document, mais le code ne vérifie pas qu'elle parle du bon produit (constaté : le brevet de RASONQUE cité pour zoldonrasib).

### Les lignes d'un même marché (`developpement.py`, contrat 1.18.0, 2026-12-24)

- **Ventes au pic par filtres** (module `calcul`, jeu `AU_PIC`) : voir son `ARCHITECTURE.md`. Le prix d'un produit pas encore vendu part de celui que la société
  pratique sur ses lignes vendues (`_Passage.lu`), son écart dit.
- **Deux produits pour les mêmes clients se les partagent** : même case de marché à la carte → une répartition jugée ensemble, concurrents compris, qui fait 1 (médiane des réponses valides) ;
  sans majorité, le signal dit que ces ventes ne s'additionnent pas. Constaté sur RVMD : 101 % des malades servis par deux produits jugés seuls.
- **Un client servi plus tôt manque ensuite** : les couples (avant, après) sont relevés à la majorité et signalés avec la probabilité et l'année ; rien n'est retiré en silence.
- **Le taux de base ne se périme pas** avec sa source (une statistique sur quinze ans d'essais) : il est montré avec ses dates.
- **Titre emprunté** : un fait qui reprend mot pour mot le titre d'un fait du carnet pour un chiffre éloigné de plus d'un quart est renvoyé, même sous un autre périmètre.

### La page de synthèse, vos corrections, votre accord (`page.py`, `correction.py`, API `enquete_v2.py`)

- **`page.vue`**, pure : l'année qui vient (estimé, consensus ou courtiers, direction), les ventes et la marge par année, tous les jugements classés, les exceptions, le sondage, les produits à venir.
- **Un seul effet pour comparer** : les dollars de résultat par an que la fourchette d'un jugement déplace. Une vente y pèse par la marge que laissent les coûts proportionnels ; un amortissement par l'impôt ;
  un besoin en fonds de roulement par ce dont il grandit ; un produit à venir par sa probabilité. C'est un classement, pas une valorisation (M10).
- **Petites lignes** (hors du périmètre de l'enquête) : le rythme du dernier trimestre publié, au niveau où la société le publie ; marquées, jamais portées au classeur.
- **Prévisions d'autrui** : la prévision du dernier trimestre s'ajoute au publié ; une prévision antérieure aux dernières ventes publiées ne compte plus.
- **Corriger** refait le calcul rangé (`calcul.recalculer`) ; il faut d'abord qu'il redonne son chiffre. Une correction du niveau normal entraîne la pente.
- **Signer** : sur la page que vous avez vue (`cle`), par un humain ; vos corrections se rangent comme une estimation de plus, à votre nom, puis tout entre par les gestes de M7. Rien d'autre n'écrit au classeur.
- Contrôle : `check_page.py` [P1]-[P5].

### Le travail de fond (`fond.py`, migration 080)

- Un travail (une ligne vendue, les coûts, les produits à venir) à la fois, **à côté** du passage de l'étude, sans transaction : il dure un quart d'heure et un verrou tenu si longtemps bloque les autres
  (constaté le 2026-12-24 avec les outils de mesure, qui en tiennent une).
- Le journal `enquete_travaux` note le début et la fin : un travail vain ne se reprend pas avant 30 jours, sauf si ce qu'il regarde change ; deux coupures l'arrêtent ; le plafond de la société aussi.
- Le pas `enquete` du chef de dossier lit l'avancement et déclare la dépense une fois. **Interrupteur `travail_de_fond` de l'étude : coupé** jusqu'à l'acceptation de M8.
- Contrôles : `check_fond.py` [F1]-[F4], `check_travaux_persist.py` [W0]-[W3].
