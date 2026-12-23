---
id: reprise-cartes-provenance
status: prompt-de-reprise
created: 2026-08-19
updated: 2026-12-23 (M8 lot 4b-4 et sa suite Q11-Q14 construits et mesurés, enquête en plusieurs tours proposée ; M7 clos sous réserve H12) — historique des mises à jour : `git log` de ce fichier
project: portfolio-tracker
role: >
  Prompt de reprise du chantier V3. Ne porte que l'ÉTAT, le PROCHAIN PAS et les pointeurs. Récit →
  `00-REPRISE-ARCHIVE.md` ; règles durables → `CONVENTIONS.md` (index dans `CLAUDE.md`) ; preuve →
  `backend/checks/`. CE FICHIER NE S'EMPILE PAS : garder sous ~8 Ko, sortir le récit à chaque fin de lot.
---

# Prompt de reprise — portfolio-tracker V3

> **Lire d'abord `roadmap/V3/PRINCIPES-FONDATEURS.md`** (arbitrages en termes MÉTIER ; chaque décision
> éclairée par la pratique d'un VRAI fonds ; un raffinement se débraye vers la règle simple ; **tout
> développement vaut pour toutes les entreprises : on corrige la cause, jamais l'exemple**).

## ➜ Prochain pas

**2026-12-22 — M8 « Recherche ciblée » : lots 1 et 2 CONSTRUITS, non déployés (purs + outil de mesure, rien de
branché)** (`roadmap/V3/M8-recherche-ciblee.md` §5). Lot 2 = la lecture du dossier : chemise de documents entiers (même
début de message → cache : **≈ 0,04 $ par société et par passage**), une lecture par ligne, chaque chiffre vérifié par
le code (période datée, échelle, écrit dans la phrase, mot pour mot par M3). `check_recherche` 96/0, négatif 80/80,
suite 8566 (seul rouge connu). Mesure réelle (`tools/mesurer_recherche.sh lire TICKER`, transaction annulée) : NVDA 1/30
trouvées, RVMD 2/33, 0 refus — la commande demande des années futures que la société ne publie pas ; premier « déjà au
dossier » réel : Hyperscale par trimestre (commentaires du CFO) absent du classeur → M4/M7. **Questions du lot 2 RENDUES le 2026-12-22** (M8 § « Arbitrages … (suite) ») : coûts = année 1 + long terme,
pente calculée, calendrier propre sur trois signaux ; écart d'un chiffre seul = consensus d'abord, cabinet décalé vers le
bas ; cache : documents en tête pour toute nouvelle lecture. **Lot 2 bis CONSTRUIT** (contrat/référentiel 1.2.0,
`check_recherche` 115/0, négatif 94/94, suite 8586). **Lot 3 « le dehors » CONSTRUIT et mesuré** (contrat/référentiel
1.3.0, M2 référentiel 1.7.0 ; `check_recherche` 140/0, négatif 116/116, `check_recueil` 85/0, négatif 70/70, suite 8617 ;
M8 §5 « Lot 3 ») : chaîne réelle complète (demandes → collecte M2 → évaluation des sources → M3 → lecture, rang par le
code), **0 trouvée** sur NVDA (5) et RVMD (8) — le dehors publie sur un périmètre plus large que la ligne (capex des
hyperscalers ; Leerink 7,6 Md$ pour 1L+2L réunis) et la presse cite des courtiers nommés, pas un consensus.
**Questions du lot 3 RENDUES le 2026-12-22** (M8 « Arbitrages … (après le lot 3) ») : introuvable → méthode d'approximation ; chiffre réuni → clé de répartition sourcée ; consensus reconstitué (≥ 3 courtiers, < 3 mois) ; coût du dehors détaillé (0,75 $ = tout le banc). **Lot 4 VALIDÉ** (profondeur 2 puis classe de référence ; générique) — **lot 4a CONSTRUIT** (pur : `modelisation.py`, contrat/référentiel 1.4.0, `check_recherche` [L12] ; M8 § « Lot 4a »). **Lot 4b-1 « la proposition » CONSTRUIT et mesuré** (contrat/référentiel 1.5.0, `approche.py`, [L13] ; M8 § « Lot 4b-1 ») : avec renvoi une fois, NVDA 5 modélisations gardées, RVMD 10, ≈ 0,025 $ par société ; trois constats de cause (parts en quotient, flux × prix annuel sans durée, rechanges fausses pour un fonds). **Logique en cinq étapes VALIDÉE le 2026-12-22** (M8 § « Arbitrages … (après le lot 4b-1) » ; guide : https://claude.ai/artifact/RUcKo3RckjaJpr2tzLpEBa) : 0 ce qui se publie (code) → 1 chercher → 2 trajectoire fixée par le stade, ancrée sur l'historique transmis → 3 sous-jacents (bibliothèque puis modèle, champs fixes, lignes directrices, circularité et plafond par le code) → 4 paramètre / classe de référence / rechange (ligne vendue seulement). **Lot 4b-2 CONSTRUIT** (contrat/référentiel 1.6.0, [L14], M8 § « Lot 4b-2 ») : carte de publiabilité (concurrents et clients compris, rangement : faits du concurrent à son nom dans un dossier léger), méthode fixée, historique transmis ; NVDA 3/30 hypothèses chez le modèle, RVMD 6/33. **Lot 4b-3 CONSTRUIT et mesuré** (contrat/référentiel 1.7.0, [L15], M8 § « Lot 4b-3 » ; ≈ 0,27 $) : champs fixes (dont `correspond_a`, la variable du classeur que la grandeur mesure), circularité et plafond de 5 par le code ; circularité tenue sur NVDA (3 parts de la ligne déguisées → 0) ; aucune décomposition sans durée gardée ; **concordance NON atteinte** (NVDA 1/3, RVMD 0-2/5 : durée oubliée, patient en unités ou clients, chemins justes multiples). Q1-Q3 RENDUES le 2026-12-22 → **lot 4b-3bis CONSTRUIT et mesuré** (contrat/référentiel 1.8.0, [L16], M8 § « Lot 4b-3bis » ; ≈ 0,035 $) : durée ajoutée par le code (cas strict), unités symétriques, stabilité = gardée aux deux passages, trace des unités dans les refus ; mesure : NVDA 1/3, RVMD 0/6 — la trace réfute « liste asymétrique » (le patient en unités, son prix par client : 7 refus sur 8) et le plafond de 5 bloque les entonnoirs longs. Q4-Q5 RENDUES → **lot 4b-3ter CONSTRUIT et mesuré** (1.9.0, [L17], M8 § « Lot 4b-3ter ») : un seul compte, durée hors plafond ; RVMD 3 et 4 gardées sur 6 (durée ajoutée 4 fois), stabilité RVMD 2/6, NVDA 1/3 ; cause restante : phrases de recherche de 9-10 mots (7 refus sur 8). Q6 RENDUE → **lot 4b-3quater CONSTRUIT** (contrat 1.10.0, [L18]) : phrase trop longue tolérée, « à raccourcir » ; **ACCEPTATION DE 4b-3 ATTEINTE** : gardées aux deux passages RVMD 5/6, NVDA 2/3 ; à surveiller : 30 phrases à raccourcir sur RVMD. **Plafond de mots propre au genre CONSTRUIT et mesuré** (2026-12-22, M2 contrat 1.3.0 / réf. 1.8.0, M8 contrat 1.11.0 / réf. 1.10.0 ; M8 § « Plafond de mots propre au genre ») : les 8 mots venaient du site (un lien retenu porte tous les mots du sujet) ; le web ouvert n'a plus de plafond, `mots_a_raccourcir` retiré ; RVMD 4/6, NVDA 3/3 gardées aux deux passages (7/9 comme avant), aucun refus par les mots, phrases 6-19 mots ; ≈ 0,13 $. **Lot 4b-4 CONSTRUIT et mesuré le 2026-12-23** (Q7 révisée : toute grandeur se cherche ; Q8-Q10 ; contrat 1.12.0, réf. 1.11.0, **module `ordres`** neuf ; M8 § « Lot 4b-4 CONSTRUIT ») : `check_recherche` 300/0, négatif vert, suite 8780 (seul rouge connu) ; mesure NVDA 0/6, RVMD 3/33 grandeurs trouvées (≈ 1,2 $), aucune hypothèse complète — causes : rang d'un organisme sur sa propre page, sources en suspens, plafond de la chemise du dehors, mots de la durée. **Q11-Q14 validées et CONSTRUITES le 2026-12-23** (contrat 1.13.0, réf. 1.13.0 ; M1 contrat 1.2.0 / réf. 1.4.0 : organismes publics et publications scientifiques admis à l'adresse ; dossier d'abord pour toute grandeur) ; mesure RVMD 10/29 dont 5 justes, NVDA 1/11, aucune hypothèse complète ; deux erreurs d'unité acceptées puis fermées. **PRISE DE RECUL validée, PROTOTYPE mesuré le 2026-12-23** (M8 § « Prototype de l'enquête » ; `tools/prototype_enquete.sh`) : 9 estimations complètes sur 9, NVDA et SpaceX concordent, RVMD non (carnet refait à chaque passage). DeepSeek V4.1-Flash UNIQUEMENT. **CARNET DE FAITS CONSTRUIT le 2026-12-23** (module `carnet`, migrations 076-077 appliquées ; prochaine : 078) : RVMD, SpaceX et NVDA concordent d'un passage à l'autre. **CONTRADICTIONS DU CARNET CONSTRUITES le 2026-12-23** (contrat 1.2.0 ; 5 signalées sur le réel, 5 vraies ; les 8 faits faux rayés le même jour). **MODULE `calcul` CONSTRUIT le 2026-12-23** (calculs types réglés d'abord, formule libre en secours ; RVMD 2,18, NVDA 356, SpaceX 23,8 Md$ sur carnet figé, 0,015 $ les trois). **ENQUÊTE DANS LE MODULE CONSTRUITE le 2026-12-23** (`recherche/releve.py` ; NVDA 355, RVMD 2,05 Md$, ≈ 0,03 à 0,07 $ le passage). **CLASSEUR ADAPTÉ AU MOTEUR le 2026-12-23** (une ligne vendue commande son chiffre d'affaires, A1 à A5 ; trajectoires NVDA et RVMD mesurées). **Prochain : ranger l'estimation (migration 078, à montrer avant) et la porter au classeur (M8 § « (2a) »); un seul passage par société ; Schneider et TotalEnergies SEULEMENT quand le système est construit jusqu'au bout (arbitrage du 2026-12-23)** ; concurrents → 4b-4bis. Modèle : 1017 gardé. Réserve M7 : votre regard
sur l'écran du classeur (H12), puis archivage.

**M6 « Carte des sources de profit » OUVERT le 2026-12-12** (`roadmap/V3/M6-carte-sources-profit.md` ; détail du
construit : `app/modules/carte/ARCHITECTURE.md` ; récit des lots 1 à 4 : archive, « 2026-12-12 — M6 lots 1 à 4 »).
Lots 1 à 4 en production (récit : archive, « 2026-12-12 — M6 lots 1 à 4 » et « 2026-12-13 — M6 lot 4 (fin),
bancs du parcours »). **Lot 4b CONSTRUIT le 2026-12-13** : le parcours v6b intégré au module (`parcours.py`, contrat et
référentiel **2.0.0** ; `classement.py` retiré) — métiers, découpage, inventaire en deux lectures, classement en champs
fixes, stade par le code, la structure décide les lignes, débats ; contrôle contre les listes avec les autres noms.
Corrigé en route : un nom écrit n'est couvert par un MÉTIER que s'il est son nom ou une partie de son nom, en mots
entiers (« Sigma Therapeutics » n'est pas « Therapeutics ») ; la clé d'un élément ne porte plus la précision
(RVMD : « KRAS G12D » / « RAS G12D » d'un passage à l'autre faisaient deux cartes différentes).
**Acceptation hors dossier** (`tools/mesurer_carte.sh deux TICKER`, rien rangé ; ≈ 0,056 $ ; sorties :
`mesures/2026-12-13-lot4b-acceptation/`) : RVMD 7/8 lignes, 0 fausse, deux passages identiques ; NVDA Data Center ×
{Hyperscale, ACIE}, Edge en bloc, aucune ligne de produit, identiques (Hugging Face : métier « en construction », comme
au banc, pas « candidat ») ; SpaceX Space en bloc, Connectivity × {services, kits} ; **une fausse ligne au 2ᵉ passage :
« xAI × AI »** (la société absorbée qui EST le métier SI, comptée une seconde fois) — à arbitrer, voir « Reste ouvert ».
**Déployé le 2026-12-13 (commit e2f22f6, backend + écran)**, `lecteur_carte` branché dans la tâche de fond. Relevés
au dossier le même soir (0,021 $ avec relecteur ; textes : `mesures/2026-12-13-lot4b-acceptation/dossier_*.txt`) :
NVDA 485 (lignes conformes), RVMD 486 (7 lignes conformes), SpaceX 487 (**« xAI × AI » encore là : 2 passages sur 3**).
**Lot 4b bis (arbitrages du 2026-12-13 rendus : « OK avec les propositions »)**, référentiel **2.1.0** (détail :
`M6-carte-sources-profit.md` §5 lot 4b bis ; mesures : `mesures/2026-12-13-lot4b-bis/`, ≈ 0,10 $) : (1) xAI — la
société absorbée est un champ à part de l'étape 1, rangée par le code comme ancien nom du métier sauf si la phrase
du métier la nomme (alors un produit) : SpaceX 4 relevés sur 4 sans ligne xAI, Cursor gardé 4/4 (une première
forme, « anciens noms » seuls, perdait Cursor) ; (2) relecteur recalé (dates, anciens noms, règle donnée, gardes
de code) : sur les cartes rangées NVDA 40 → 5 remarques, RVMD 0, SpaceX 1 (xAI, juste) ; la mesure par erreurs
injectées était fausse (marché changé sans la clé ; oubli sur un non-ligne) — corrigée ; (3) Hugging Face « en
construction » retenu, plan corrigé ; anciens marchés (Gaming, ProViz, Automotive) désormais anciens noms d'Edge :
NVDA 2 relevés identiques. Un article en tête d'un sous-marché ne change plus sa ligne.
**Déployé le 2026-12-13 (commit 1b33bf3)** ; relevés au dossier sous 2.1.0 le même soir (≈ 0,022 $ ; textes :
`mesures/2026-12-13-lot4b-bis/dossier_*.txt`) : NVDA rang 548 (lignes conformes, relecteur 0 remarque ; Mellanox
rangée société absorbée de Data Center — sans effet sur les lignes) ; RVMD 549 (8 lignes, relecteur 0 — mais
daraxonrasib × PDAC 2L+ porte « EU » : l'approbation FDA et l'avis CHMP fondus en une ligne libellée EU, à corriger
à votre relecture) ; SpaceX 550 (structure juste, xAI rangée ancien nom, Cursor gardé ; relecteur : 4 « marché non
soutenu » sur Cursor, X, SI infrastructure, Grok — trop littéral encore, à lire).
**Relecture G7 rendue le 2026-12-15** (compte rendu : `M6-carte-sources-profit.md` § « Relecture G7 ») : principe
neuf des **axes de suivi** (Chine, neoclouds : suivis et chiffrés pour informer les hypothèses des lignes, jamais
dans le découpage ; souples, non exhaustifs) ; Hugging Face et débats RVMD jugés bons ; écran déployé (commit 0e6bd17 :
sections repliables, débats lisibles, maquette du tableau de lignes au glisser-déposer, sans enregistrement).
**Lot 4c livré le 2026-12-18** (arbitrages du jour : axes de suivi SANS plafond, arbitrés par l'utilisateur ; neoclouds
→ ACIE ; partage de valeur = débat qui peut donner un axe) : contrat 2.1.0, référentiel 2.2.1 — la zone n'est plus
l'identité d'une ligne ; débats avec point d'arrivée en gestes appliqués par le code (avant / après à l'écran ; geste
sans effet refusé) ; étape « axes de suivi » ; validation des axes. Relevés NVDA 585, RVMD 583, SpaceX 584
(`mesures/2026-12-18-lot4c/`). Détail et constats : `M6-carte-sources-profit.md` « Arbitrages du 2026-12-18 ».
**2026-12-19 (arbitrages rendus, référentiel 2.4.0)** : axes triés à l'écran (transverses / moteurs d'une seule ligne) ;
geste « suivre » ; le découpage choisi par la société (tous les découpages des comptes montrés, un seul retenu par le
code, un métier peut être une zone) ; **maquette du tableau VALIDÉE**. Détail : `M6-carte-sources-profit.md`
« Arbitrages du 2026-12-19 ».
Écran du 2026-12-19 déployé avec le lot 5a (voir ci-dessous).
**Spécification du lot 5 VALIDÉE le 2026-12-19** (`M6-carte-sources-profit.md` « Spécification du lot 5 ») : 5a
d'abord (corrections enregistrées dans la validation, chacune qualifiée propre au dossier / cause de méthode, carte
retenue = relevée + corrections, rejouées sur une carte relevée de nouveau, conflit tranché par l'utilisateur, mesure)
— gratuit ; 5b ensuite (chat). **Lot 5a CONSTRUIT le 2026-12-19** (contrat 2.2.0, référentiel 2.5.0 : gestes `retirer`,
`rattacher` ; corrections qualifiées dans la validation ; rejeu et conflits ; route d'aperçu ; écran réel du tableau) —
négatifs carte 156/156, dossier 95/95, écran 28/28 ; suite 8173 (seul rouge connu). **Déployé le 2026-12-19 (commit
a911037, backend ET écran — l'écran du 2026-12-19 part avec)** après avoir vidé le cache npm (disque : 1,4 → 9,6 Go
libres). Vérifié en production : carte NVDA rang 620, 11 lignes, aperçu d'une correction rejoué par le serveur.
**Acceptation de 5a** : NVDA validée par l'utilisateur le 2026-12-19 (rang 461) mais sans correction ; RVMD et
SpaceX à faire plus tard par lui, avec au moins une correction (rejeu et conflit pas encore éprouvés à l'écran).
**Lot 5b (le chat) : spécification VALIDÉE le 2026-12-19** (« Ok continue » : relever de nouveau après « il manque »,
conversation non gardée, plafond 0,50 $ par société entre deux validations ; saisie qui suit le dernier message).
**Lot 5b-1 CONSTRUIT et DÉPLOYÉ le 2026-12-19** (contrat 2.3.0, référentiel 2.6.0, migration 069 `profits_chat`
appliquée) : « pourquoi ? » par ligne et questions libres, citations vérifiées mot pour mot (renvoi une fois),
corrections proposées rejouées puis confirmées et qualifiées par vous → journal de 5a. Détail :
`M6-carte-sources-profit.md` « Lot 5b-1 CONSTRUIT » et `app/modules/carte/ARCHITECTURE.md`. Maquette :
https://claude.ai/artifact/ARpoPzjUYTHpiiMKBrNden.
**Écran (2026-12-19, commit a6130b3)** : le chat était introuvable (deux sections repliées) — la section « Lignes de la
carte et chat de l'analyste » s'ouvre désormais d'elle-même. **Lot 5b-2 CONSTRUIT et DÉPLOYÉ le 2026-12-19** (« il
manque X » ; contrat 2.4.0, référentiel 2.7.0, migration 070 `profits_recherches` APPLIQUÉE ; détail :
`M6-carte-sources-profit.md` « Lot 5b-2 CONSTRUIT ») : le chat propose une recherche ciblée seulement si ni la carte ni
les pièces ne nomment X ; votre clic la range (refusée si les documents du dossier la nomment déjà : cause de méthode) ;
la tâche de fond la lance (pas rouvert, même carte validée), la carte est relevée une fois ses documents lus ; « Vos
recherches ciblées » sous le chat dit où la carte range X. Négatifs : chat 50/50, dossier [X] 7/7 (deux gardes
déléguées constatées : la clé de relevé, la pause du chef), persist 6/6 + 46/0 ; suite 8327 (seul rouge connu).
Vérifié en production : refus « déjà rangé » sans écriture (table vide).
**Orientation du 2026-12-19** : le chat de M6 est un prototype du futur pilotage de tout l'outil en langage naturel (construit à la fin, après M11) — **ne pas le déboguer à fond** ; en revanche chaque module expose dès maintenant ses actions en gestes typés avec aperçu (`ARCHITECTURE-CIBLE.md` § « Cible transverse »).
**M7 — état au 2026-12-20 soir : lot 4 repris après M4 et TRI H13 SOLDÉ** (`M7-modele-entreprise.md` §5 lot 4) : cartes NVDA 1468, RVMD 1469, SpaceX 1470 validées par l'utilisateur ; classeurs 1596-1598 rangés (NVDA 4 raccords bouclés dont T3, Data Center FY2026 publié, Hyperscale/ACIE refaits ; RVMD bouclé ; SpaceX « pas de base » nommé) ; ancien architecte supprimé (≈ 6 700 lignes + fixtures), suite 8309, seul rouge connu. **Reste pour accepter M7** : votre regard sur l'écran du classeur NVDA et RVMD (H12), puis archivage du dossier M7 ; ensuite M8. **2026-12-21 : écran du classeur NOIR corrigé** (commit c36a509 : le référentiel passait par la prop réservée `ref`, retirée par React 18 → plantage au rendu ; rendu rejoué hors navigateur sur NVDA, RVMD, SpaceX ; garde [J10], négatif 44/44, suite 8311). L'écran est désormais regardable pour H12. **2026-12-21 : M7 lot 5 DÉPLOYÉ et VÉRIFIÉ en production** (commit c47a160, migration 074 ; récit : archive, « 2026-12-21 — M7 lot 5 ») : classeurs refaits sous le référentiel 1.3.0 — NVDA 23 lignes dont 5 de la société, 6 approximations, 14 hypothèses à trianguler ; RVMD 48 mois de survie. **2026-12-21 : M7 lot 6 « nombre d'actions » DÉPLOYÉ** (commit 540f704, `M7-modele-entreprise.md` §7, validé « le plus grand » + « dans M4 ») : M4 contrat 2.8.0 / gabarit 2.1.0, lignes « décompte » jamais additionnées, divisions d'actions constatées dans les dépôts (NVDA ×4 2021, ×10 2024 — sans cela FY2022 sortait à 2 535 M) ; classeur référentiel 1.4.0 : NVDA 24 186 M, RVMD 216,3 M, dilution passée par exercice ; **vérifié en production** (comptes 1973-1975 sous 2.8.0, classeurs NVDA 2132, RVMD 2133 aux chiffres attendus ; SpaceX sans nombre d'actions, case vide nommée). **2026-12-21 : M7 lot 7a « consensus des analystes » DÉPLOYÉ et VÉRIFIÉ** (commits 15f13b6 + correctif de clé ; classeur NVDA 2480) (arbitrage « Les deux » : agrégateur gratuit d'abord, presse ensuite, jamais payant ; `M7-modele-entreprise.md` §8 ; migration 075 APPLIQUÉE ; source admise rang 56) : NVDA année 1 406,9 / 423,6 / 433,3 Md$ (43 analystes), RVMD et SpaceX hors de l'offre gratuite (case vide nommée). **Reste de M7** : 7b (la presse pour RVMD/SpaceX, chiffre relevé par M8) ; votre regard sur l'écran (H12), puis archivage de M7 et M8. ⚠️ La clef FMP est toujours dans l'historique public du dépôt (à régénérer). Dette notée : `_negatif.sh` ne vérifie pas que le check est VERT sur le code intact (une garde toujours rouge passe toutes ses mutations — constaté sur [J10] avant correction).
**M7 « Modèle de l'entreprise » OUVERT le 2026-12-19** (`roadmap/V3/M7-modele-entreprise.md`) : tri, mesure gratuite, acceptation H1-H13 ; **questions tranchées le 2026-12-19** (colonnes exercice + trimestres avec pont de découpage ; méthode ligne à ligne, changée par M8 faute de données, trois valeurs bas/central/haut ; dix ans en deux étages ; coûts société + axes de suivi des coûts) — **lot 1 CONSTRUIT le 2026-12-19** (contrat et cœur purs, `check_classeur` 56/0, négatif 31/31, suite 8393 ; lu en texte sur NVDA, RVMD, SpaceX : `M7-modele-entreprise.md` §5) ; **lot 2 DÉPLOYÉ le 2026-12-19** (construit par Sonnet, rejoué par Opus : migration 071 `chiffrage_classeurs` appliquée, ajout seul ; contrat 1.1.0 ; pas `classeur` après la carte, rouvert quand la clé change ; `check_classeur_persist` 175/0 en production, négatif 22 + 46/0, chef de dossier 124/0 et négatif 37/0) ; **lot 3 CONSTRUIT le 2026-12-19** (vos gestes sur le classeur — changer de méthode, saisir une hypothèse bas/central/haut, sortir de la commande de M8, annuler — en aperçu puis rangés, rejoués à la lecture sur chaque classeur refait ; un chiffre publié ne se saisit jamais ; route `classeur_v2`, écran `ClasseurEmetteur` ; contrat 1.2.0, référentiel 1.1.0, migration 072 `chiffrage_gestes` APPLIQUÉE ; `check_classeur_gestes` 74/0 + négatif 42/42, `check_classeur_gestes_persist` 54/0 + négatif 22/0 ; suite 8712, seul rouge connu) ; **arbitrage du 2026-12-19** : lecture de la carte coupée → carte relevée + corrections de la dernière validation rejouées, celles en conflit nommées en réserve (variante de l'utilisateur). **Lot 4 (passage réel) COMMENCÉ le 2026-12-20** (`M7-modele-entreprise.md` §5 lot 4) : NVDA rangé = établi ; RVMD et SpaceX attendent VOTRE validation de leur carte (lecture humaine allumée) ; défaut trouvé : base NVDA fausse (un T2 par différence de cumuls à travers une reclassification ACIE → Hyperscale, et Data Center FY2026 publié envoyé à M8). **Arbitrage : corriger à la source → M4 ROUVERT** (`M4-reouverture-refaits.md`) : lots A (périodes refaites, M4 2.6.0) et B (ancien découpage même membre, classeur référentiel 1.2.0) DÉPLOYÉS le 2026-12-20 (commit 0d05816). **Lot C — le relevé du courrier — DÉPLOYÉ le 2026-12-20** (arbitrage : relevé AUTOMATIQUE, la carte ne se refait pas ; commits e8aa706, b3ac79c ; recueil 1.2.0, comptes 2.7.1, aucune migration) : à chaque passage hors pause (dossier terminé compris, registres seuls), un rapport périodique publié depuis la collecte fait relancer les travaux des genres du courrier ; les comptes portent leurs pièces et se rétablissent ; la carte ne compte pas ces documents dans sa clé et les nomme à l'écran. NVDA réel : 10-Q de T3 rangé, classeur rang 1065 avec T3 60 136 / 47 474 bouclé sur 115 844, cartes inchangées ; défaut trouvé au passage et corrigé (un rapport récent rejoignait le régime d'avant le refait). Détail : `M4-reouverture-refaits.md` « État ». **Lot C bis — le bouton « relever la carte avec ces documents » — CONSTRUIT le 2026-12-20** (carte contrat 2.5.0, migration 073 `profits_releves` APPLIQUÉE ; votre demande nomme les documents du courrier non lus, la carte est relevée une fois même validée, hors pause, puis revalidée ; détail : `M4-reouverture-refaits.md` « Lot C bis ») — **DÉPLOYÉ le 2026-12-20** ; acceptation NVDA : demande servie (carte 1387, 0,017 $) MAIS carte relue de zéro — découpage redécidé (Edge en bloc, ACIE renommé : 0 de vos 3 axes reconductibles), axes et débats reproposés, validation à refaire à blanc → **lot C ter « une relève part de la carte validée » VALIDÉ avec l'option A et CONSTRUIT le 2026-12-20** (carte contrat 2.6.0, référentiel 2.8.0, sans migration ; `M4-reouverture-refaits.md` « Lot C ter ») : découpage des métiers validés reconduit (mêmes segments publiés ou même nom ; 3a n'interroge le modèle que pour les autres), axes/débats validés montrés à reconduire (cochés d'avance) ou abandonner, lecture qui ne propose que des ajouts marqués « document nouveau »/« déjà lu » ; `check_carte_reconduction` 31/0 + négatif 35/35 ; T7 réel fait (deux relevés NVDA hors dossier, 0,03 $ : découpage reconduit, aucun retenu reproposé ; `mesures/2026-12-20-m4-lotCter/`). **Lot C quater « une ligne garde son identité d'une relève à l'autre » VALIDÉ et CONSTRUIT le 2026-12-20** (contrat 2.7.0, sans migration ni référentiel ; mesure à blanc : 132 des 185 clés disparues retrouvées, 9 ambiguës nommées) : `Carte.retrouver` (même produit, même nom ou autre nom ; libellés compatibles si ligne propre) sert à la reconduction, au rejeu de vos corrections (écran et classeur) ; un métier reconduit garde son nom validé ; `check_carte_identite` 17/0 + négatif 20/20 ; suite 8861 (seul rouge connu). **C ter + C quater DÉPLOYÉS ensemble le 2026-12-20 (commit 2a8dc68)** — passage réel de 20:10 UTC : NVDA relevée depuis votre validation du 19-12 (carte **1468**, 0,017 $) : découpage reconduit, **Q8 tenu — 3 axes et 3 débats sur 3 reconductibles** (le débat Chine par une ligne retrouvée : Hopper `['hopper','']` → `['hopper','ai training']`), 0 correction en conflit, 2 débats et 5 axes proposés, tous « document nouveau » ; RVMD (**1469**) et SpaceX (**1470**) relues sous la méthode 2.8.0 (cartes non validées, 0,028 $). **À VOTRE MAIN : valider NVDA 1468** (reconduits cochés d'avance), puis RVMD 1469 et SpaceX 1470. Suite directe nommée : vos gestes sur le classeur (0 en production) à brancher sur `Carte.retrouver` au premier besoin. **M4 CLOS le 2026-12-20** (lot D transféré à M8 par décision de l'utilisateur : Hyperscale / ACIE FY2026 sont des cases de la commande de M8). **Reprise de M7 au lot 4** (consigne de l'utilisateur, 2026-12-20 : M7 avant M8) : nouveau passage NVDA (classeur sur comptes et carte corrigés), RVMD et SpaceX après VOTRE validation de leur carte, puis tri H13 (inventaire fait). **Optimisation de la suite FAITE le 2026-12-19, entre le lot 3 et le lot 4** : suite 7 min 12 → 3 min 03 (`JOBS=2`), bilans identiques script par script (8713, seul rouge `check_signature_modele_persist`) ; `normaliser()` de M3 mémoïsé (textes courts seulement) et parse YAML de `check_frameworks_definitions` mis en cache ; `JOBS`/`QUIET` dans `run_all.sh` et `_negatif.sh` (cf. `backend/checks/README.md`). Le développement reprend au lot 4. Acceptation de M8 : tri rangement/méthode avant tout changement de méthode (réserve sur la réouverture du barreau 4, `M7-modele-entreprise.md`). Prochaine migration : 078 (076-077 = carnet, appliquées le 2026-12-23). L'utilisateur relit RVMD en parallèle (acceptation 5a avec correction).
**Prochain pas** : (1) acceptation LÉGÈRE de 5b par l'utilisateur sur NVDA, quand il le souhaite (non bloquante) : une question « pourquoi » aux citations retrouvées,
une correction proposée confirmée, un « il manque » joué jusqu'au relevé — **le dossier NVDA est arrêté depuis le
2026-12-12 (pas « carte » en échec répété sous la méthode 1.11.0)** : relancer le pas à l'écran de l'étude avant
d'attendre une recherche (la relance relève la carte sous 2.7.0, ≈ 0,02 $) ; (2) la mesure agrégée sur le portefeuille.

**Ensuite, lot 5 de M6 (arbitré le 2026-12-13)** : relecture conversationnelle de la carte (glisser-déposer + chat ;
le chat propose, un geste typé confirmé modifie la carte ; journal des corrections = mesure de l'autonomie) —
principe et garde-fous : `M6-carte-sources-profit.md` §5 lot 5 ; maquette cliquable à valider avant la spec.
**Modèle (arbitrage du 2026-12-12)** : TOUTES les lectures V3 sur le meilleur DeepSeek Flash (V4.1-Flash-1017) —
carte 1.2.0 : classement et relecteur sortis de V4-Pro, gardé par `check_carte` [G11] ; à chaque module neuf,
même règle (revérifier au catalogue DeepInfra qu'aucun Flash plus récent n'est sorti).

**M5 « Filtres » ACCEPTÉ le 2026-12-12** (utilisateur) : F1-F12 tenus ; dossier archivé :
`roadmap/archive/V3-M5-filtres.md`.

M1 (2026-11-16), M3 (2026-11-28), M4 (2026-12-05) acceptés : leur état et ce qui en reste ouvert sont dans
l'archive (« 2026-12-12 — sorti de la reprise ») et leurs dossiers `roadmap/archive/V3-M*.md`.

**M0 « Fondations » : ACCEPTÉ** (hors ligne le 2026-11-13, rejoué sur le VPS le 2026-11-16).

**Direction** (arbitrée et CONFIRMÉE le 2026-11-13 ; tableau : `EVALUATION-ARCHITECTURE-2026-11-13.md`
§ « Arbitrages rendus ») : reconstruction module par module sur une base propre, l'ancien code est une
carrière ; ordre M0-M11 accepté ; kit de spécialité accepté (sans kit : parcours généraliste) ;
contradicteur après le premier comité ; c'est l'utilisateur qui dit quoi analyser. **Aucune mesure
payante avant le module M6 (carte).**

## Reste ouvert (ne s'archive pas)

- **M7, vos gestes sur le classeur après une relève de la carte (à traiter plus tard — demandé par l'utilisateur le
  2026-12-20)** : un geste du classeur (méthode, hypothèse, hors commande) désigne sa ligne par sa clé de carte ; quand
  la carte est relevée et qu'un produit est reclassé (même cause que le lot C quater de M4 : Hopper `''` → `ai
  training`), le geste tombe en conflit « ligne disparue ». Remède identifié : réancrer par `Carte.retrouver`, la carte
  de référence d'un geste étant la carte en vigueur à sa date (`classeur/gestes.py`). 0 geste en production au
  2026-12-20.

- **Suite de tests, leviers non faits (audit du 2026-12-19)** : 14 négatifs portent encore leur propre boucle au
  lieu de `_negatif.sh` (#65 ; ils ignorent `JOBS`/`QUIET`, dont `negatif_frameworks_definitions`, 4 min 30) ; un
  conteneur par négatif plutôt que par mutation (~0,8 s × 1 776 mutations) ; XML reparsé (~35 s de
  `check_connaissance_persist`) et comptes désérialisés 169× (17 s de `check_carte_dossier`), à mesurer.
  `negatif_emetteurs_persist` [B1] rouge sur un autre assert (« EcritureConcurrente » sur la fiche RVMD réelle) —
  identique au tag `savepoint/perf-tests-2026-12-19`, donc antérieur : dépend de l'état de la base.

- **slidedeck.co : EN SUSPENS, à votre arbitrage** (tiers qui recopie sans auteur les présentations de toutes les
  sociétés ; content.spacex.com admise acte 52, spacex.com et starlink.com admises niveau C actes 53-54).
- **M6, stabilité du classement (constaté au lot 4b bis)** : deux relevés d'un même titre ne concordent pas
  toujours sur le LIBELLÉ du marché (SpaceX : « AI coding » / « AI », « AI infrastructure » / « cloud services » ;
  RVMD : une région « EU » ajoutée, et 6/8 au lieu de 7/8 sur un passage — zoldonrasib × NSCLC 1L), ni sur le nom
  d'un métier (« SI » / « Super Intelligence (“SI”) »). La structure (métiers, découpage, produits) tient. À
  traiter avant d'exiger « deux passages identiques » (piste : comparer par produit, le marché en variation ; ou
  fixer le nom d'un métier sur le segment publié). Signaux « non couvert » sur NVDA : à relire sous 2.1.0
  (anciens noms d'Edge ajoutés). Débats : doublons sur RVMD.

- **M1** : reste à l'écran — admettre, révoquer, corriger sur de vraies décisions, puis archiver `M1-fiche-emetteur.md`.
- **À FAIRE : lignes surlignées dans le document et valeur de la source à l'écran** (reste de K12/K14 après M5) ;
  **B6 réelle** (évaluation d'une source rencontrée) — M6. Les deux : `07-avant-comite.md` § « À l'ouverture de M6 ».

- L'ancien chantier « découpage » (B4g) est **clos sans suite** : ses acquis (inventaire, arbre, premier niveau
  par les segments) seront triés à l'ouverture de M6-M7. Lots B4d, #143, B4f, B4g en production depuis le
  rebuild du 31/10 (vérifié le 2026-11-16) ; sans importance : remplacés par la reconstruction. Récit : archive, « 2026-11-13 — arbitrages ».
- Dettes de l'ancien plan rattachées à leur module : plan 07, « Dettes reprises ».
- Orientations de l'utilisateur à reprendre en M6 : une ligne par source de cash-flow ; finesse selon la
  maturité ; probabilité de succès hors du découpage ; vocabulaire standard dans tous les prompts ; molécules
  précoces → plateforme sauf marché chiffrable.
- Interrupteur `porte_admet_reponses_refusees` : devient sans objet avec l'ancien architecte (à retirer à son tri).
- NASDAQ : sous-projet indépendant, hors chantier V3 — sa reprise : `backend/app/nasdaq/00-REPRISE-NASDAQ.md`.
- 26 contrôles sans test négatif à leur nom ; deux modèles épinglés dans le code : soldés module par module.
- **Clé de lecture des filtres trop large** (constaté au lot 3b de M6, 2026-12-12) : elle contient TOUS les documents
  lus ; un document arrivé pour un autre module (présentation, PDF des programmes) fait relire les filtres (payant)
  quand `relire_dossier_termine` est allumé, et rouvre la carte par dépendance. Piste : la clé ne porte que les
  genres que les filtres lisent (#108). À trancher avant d'allumer l'interrupteur.
- **Lecteur de M3 passé en 1.3.0** : au déploiement, tous les documents sont relus (gratuit, lignes HTML identiques) ;
  les clés de lecture de M5/M6 changent (sans effet tant que `relire_dossier_termine` est coupé).
- **Rejeu d'un pas en échec dans le même passage** (constaté au lot 3 de M5, 2026-12-11) : l'automate
  rejoue aussitôt un pas en échec ; `recueil._declarer` compare à la vue figée du passage → une collecte en
  échec avec dépense serait **déclarée deux fois**. Non corrigé (M2 accepté) : contrôle rouge d'abord.
- `negatif_comptes_persist.sh` : la mutation « trigger d'ajout seul retiré » ne peut pas rougir (le contrôle
  se connecte en `portfolio_user`, que le privilège seul arrête) — M5 vérifie le trigger posé ; à reporter chez M4.
- **Interrupteur `relire_dossier_termine` (référentiel de l'étude)** : COUPÉ en développement (arbitrage du
  2026-12-11), **à allumer à la mise en production** ; coupé, une version des filtres peut se reclasser sous des
  paramètres neufs sur une lecture faite par la méthode précédente.
- Chef de dossier : rangement en base (migration 063, appliquée le 2026-11-16) ; déclencheur (module
  `etude`) et gestes à l'écran en production depuis le 2026-11-22.

## Où on en est (mesuré le 2026-10-16/17 — RE-REQUÊTER avant de s'en servir)

- **Jalon** (réduit le 2026-10-17 : **NVDA + RVMD** d'abord, puis financière US, puis étranger, MSFT en
  contrôle de reproduction) : note d'initiation (6 chapitres + fourchette), fonctionnement
  ET reproductibilité ; **roadmap active : `07-avant-comite.md`** (modules M0-M11) ; `roadmap/archive/V3-05-frameworks-complets.md` = ancien détail (archivé).
- **Chapitres instruits de l'ancien enchaînement** (NVDA, RVMD, MSFT, mesurés le 2026-10-16/17) : archive, « 2026-11-21 — sorti de la reprise » ; ils ne sont pas repris (charte 7).
- **Suite** `JOBS=2 QUIET=1 bash backend/checks/run_all.sh` (~3 min ; rouge connu : `check_signature_modele_persist`, données de l'ancien enchaînement) : total, date et commit du dernier passage dans `backend/checks/LIGNE_DE_BASE.md` (écrit par le lanceur — seule source du chiffre, ne pas le recopier ici). Négatifs (2026-10-23, après B4f : explorateur 5/5, architecte 51/51, modèle 71/71, architecture 6/6, périmètre 32/32, ventilation 19/19 — les négatifs se lancent DEPUIS `backend/`).
- **Production** : rebuild de sécurité du 31/10 (`46a663f`) — embarque B4d, #143, B4f, B4g et le maillon 1 (vérifié fichier par fichier le 2026-11-16) ; M1 pas encore déployé. Migration 062 appliquée. Détail des déploiements et porte de l'architecte NVDA : archive, « 2026-11-13 — sortis de la reprise ».
- **Migration 063 APPLIQUÉE le 2026-11-16** (fiches des émetteurs, journal des sources avec évaluations et mises en suspens, état des dossiers) ; **064** (`recueil_*`) et **065** (`connaissance_*`, `etude_*`) APPLIQUÉES le 2026-11-22 ; prochaine : 074 (073 = demandes de relevé de la carte, `profits_releves`, appliquée le 2026-12-20 ; 072 = gestes du classeur ; 071 = classeurs ; 070 = recherches ciblées du chat de M6, `profits_recherches`, appliquée le 2026-12-19 ; 069 = dépense du chat de M6, `profits_chat`, appliquée le 2026-12-19 ; 068 = carte de M6, `profits_*`, appliquée le 2026-12-12 ; 067 = filtres de M5, appliquée le 2026-12-11 ; 066 = classement des comptes, appliquée le 2026-12-05 ; 062 = PV de l'architecture, appliquée le 2026-10-22 ; 061 = registres du classeur : architectures, fourchettes, scénarios, déplacements ; 060 = geste `retablir` au PV ; 059 = classement décidé par le comité ; 058 = geste `reinitialiser` au PV ; 056/057 = prompt search-worker v5/v6). Catalogue d'événements **1.7.0** ; notes flash 1.7.0 : RVMD #730-#739,
  NVDA #740-#745, MSFT #746-#750.
- **Réglage `v2_auto_enabled` = FALSE** (le matin ne fait que recenser). Crédit DeepInfra : vérifier par
  un appel minimal avant toute grosse dépense.

## Arbitrages récents

Le détail : `CONVENTIONS.md` #129-#139 ; séance du 2026-10-17 : `roadmap/archive/V3-08-seance-arbitrages.md` ; liste du 2026-10-16
au 2026-10-18 : archive, section « 2026-10-19 — sortis de la reprise (arbitrages récents) ».

## Outils (tous dans `backend/tools/`, gratuits sauf mention)

- `montrer_parcours.sh TICKER` (dossier, manques, notes de qualité) · `montrer_socle.sh TICKER…` (comptes
  reconstitués) · `recouper_nombres.sh TICKER framework` (chaque nombre d'une réponse retrouvé dans ses
  pièces ; même règle que le contrôle #136) · `acceptation_analyste.sh --admissibilite` avec `ACCEPTATION_CAS=TICKER:framework:archetype`
  (ce que le corpus permet, sans appel modèle).
- Payants : `executer_chaine.sh TICKER framework archetype [--questions=…] [--sans-collecte]` (ÉCRIT en
  prod, ~1 h par chapitre, imprime l'inventaire de ses écrits) · `mesurer_ligne_web.sh PLAN LIGNE…`
  (rejoue une ligne de collecte à blanc, ~0,01 $) · `acceptation_traducteur.sh TICKER:framework:archetype`.
- Retraits en base : `tools/retraits/*.sql` (un fichier daté par retrait, avec sa trace).

## Pièges à ne pas re-découvrir

- Producteurs déterministes exécutés et lus **en texte** avant toute dépense ; `LE VERDICT EST À LA
  LECTURE` : relire chaque réponse contre ses pièces (les contrôles gardent la structure, jamais le sens).
- `ps aux` / `docker ps` avant toute relance ; lancer en arrière-plan avec l'outil, jamais `nohup … &`.
- Un check neuf n'est livrable qu'après avoir viré au rouge pour la bonne raison (`negatif_*.sh`) ;
  fixtures copiées du réel ; une garde déléguée se mute chez son détenteur.
- Ne jamais induire les frameworks de la base ; une question se pose en substance économique.

## Ce qui est fermé (ne pas rouvrir)

Grille MVDD / `SYNTHESIS_TARGETS` supprimés · hybridation RRF interdite · tout levier du modèle sur
l'exigence (plancher, nature, champs requis) · dégrader le tier d'une source selon l'émetteur ·
« capacité 5 barreau 4 » (l'agent propose une méthode d'approximation) — **ROUVERT par l'utilisateur le 2026-12-19 pour M7/M8** (condition de réouverture remplie : rangement fait), voir `M7-modele-entreprise.md`.

## À lire selon le besoin

`07-avant-comite.md` (LE plan : modules M0-M11) · `M1-fiche-emetteur.md` (tri et acceptation de M1) · `EVALUATION-ARCHITECTURE-2026-11-13.md` (audit, cible en blocs, arbitrages rendus) · `roadmap/archive/V3-05-frameworks-complets.md` (ancien détail) · `03-spec-frameworks.md`
§1/§2/§4 (spec, tableaux des questions) · `06-regle-fraicheur.md` (fraîcheur) · `04-taxonomie-evenements.md`
· `principe-directeur.md` · `doctrine-trois-axes.md` · `METHODE-TEST.md` · `ARCHITECTURE-CIBLE.md` + les
`ARCHITECTURE.md` de module · `00-REPRISE-ARCHIVE.md` quand le *pourquoi* manque.
