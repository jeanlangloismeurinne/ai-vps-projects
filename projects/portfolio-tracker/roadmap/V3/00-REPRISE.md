---
id: reprise-cartes-provenance
status: prompt-de-reprise
created: 2026-08-19
updated: 2026-12-24 (M8 : étape 4 refaite, étape 5 construite) — historique des mises à jour : `git log` de ce fichier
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

## ➜ Prochain pas — Schneider jusqu'à M8, puis M9

**Lire `M8-recherche-ciblee.md`** (§ 10 : résultats du jour). Ancienne note des lots 1 à 4b : `roadmap/archive/V3-M8-recherche-ciblee-lots-1-4b.md`.

| Étape | État |
|---|---|
| 1 à 3. Enquête, cinq ans, coûts et société | construites |
| 4. Produits à venir | refaite le 2026-12-24 (filtres nommés, nature des chiffres, marché partagé) |
| 5. Page de synthèse, corrections, accord ; travail de fond | construites ; `travail_de_fond` **coupé** (référentiel de l'étude) |
| 6. Acceptation | E1 à E6, E8, E10 tenus ; E7 et E9 attendent un geste (voir ci-dessous) |
| 7. Tri de l'ancien code | fait (contrat 2.0.0 ; l'ancien se relit à l'étiquette git `savepoint/m8-avant-tri`) |

**À faire, dans l'ordre** (ordre des sociétés CONFIRMÉ par l'utilisateur le 2026-12-24 ; sa relecture des synthèses ne bloque rien) :
1. **Schneider jusqu'à M8 seulement** (fiche `SU`) — **sa carte attend votre validation** (écran, « Carte des sources de profit »). Comptes, ventilation, filtres et carte faits ; en mémoire, son
   classeur se construit en euros et boucle (40 152 M€). ⚠️ Les deux conseils donnés le 2026-12-24 (fondre le refroidissement, tenir l'automatisme en
   bloc) étaient incomplets : le rapport annuel 2025 publie l'exposition par marché final, en part des commandes (Data Center & Networks 30 %, Buildings 29 %, Industry 27 %, Infrastructure 14 %), et la carte ne l'a pas
   vue : elle découpe la Gestion de l'énergie par modèle économique (produits, systèmes, logiciels et services), qui vaut pour tout le groupe. À construire : pour chaque activité, montrer les découpages publiés avec leur poids et leur
   croissance, et dire lequel change la prévision (part publiée, croissance différente du reste, poids suffisant). Ensuite : classeur, puis
   `mesurer_enquete.sh SU …` (premier passage payant). La voie européenne : #154, #155, `check_europe.py`.
2. E9 : allumer `travail_de_fond` sur une société, vérifier la dépense déclarée au dossier.
3. **M9** : spécifié dans `M9-jugements.md` (il n'estime rien une seconde fois : il éprouve ensemble les chiffres de M8 ; lots 1 « Argent » et 2 « Faits oubliés » construits, sous la synthèse de l'enquête ; lot 3 « Et si la thèse est fausse ? » construit ; les redevances sont une dette, pas une case de plus (§ 7) ; lot 4, la durée : partie gratuite faite, suite : les cas comparables (l'ancien intitulé du lot 3 était « liens et scénario contraire »)). Il lira M8 par `contrat.py` seulement. Puis M10, M11.
4. TotalEnergies à la toute fin, sans y toucher avant : la seule vraie preuve de stabilité.
5. Non bloquant, à vous (E7) : lire « Synthèse de l'enquête » de NVDA et RVMD. À trancher : ACIE dépasse le budget publié de ses clients dès l'année 2 ; la 2ᵉ ligne de RVMD n'est pas diminuée
   du passage du produit en 1ʳᵉ ligne ; la part de malades servie n'a aucun fait pour elle.

**À la fin de l'outil (rappelé par l'utilisateur le 2026-12-24)** : comprendre et modifier les jugements en langage naturel, par des remarques dans un chat. Les gestes sont prêts : le chat traduira une remarque en
corrections de `recherche.page_de_synthese` (aperçu), et l'accord restera un clic (`donner_accord`).

**Quinze faits de RVMD et quatre de NVDA rayés le 2026-12-24** (libellés faux, dont le n° 49), par arbitrage délégué ; motifs au carnet. Migrations appliquées jusqu'à **082** ; prochaine : **083**.

**Consignes fermes de l'utilisateur** : DeepSeek V4.1-Flash UNIQUEMENT ; UN SEUL passage par société en mise au point ; **porter un réglage mot pour mot, jamais le réécrire** ;
exécuter la vision d'après la prise de recul (ne pas repartir des cases marché × part).

## Les autres modules

M0 à M6 acceptés ou en service, M7 clos sous réserve de votre regard sur l'écran du classeur (H12). Récit de M5 à M7 : archive, « 2026-12-23 — sorti de la reprise : M5 à M7 ».
- **M6** : acceptation légère du chat par vous sur NVDA, quand vous le souhaitez ; RVMD et SpaceX à valider avec au moins une correction. ⚠️ Le dossier NVDA était arrêté au pas « carte » le
  2026-12-19 : vérifier son état à l'écran avant d'attendre un passage de fond.
- **Direction** : reconstruction module par module, l'ancien code est une carrière (`07-avant-comite.md`, `EVALUATION-ARCHITECTURE-2026-11-13.md`). Chaque module expose des gestes typés avec aperçu.

## Reste ouvert (ne s'archive pas)

- **Europe, limites connues (2026-12-24)** : comptes semestriels en texte seulement, hors de la grille ; amortissements et rémunération en actions de Schneider déposés sous des noms propres, donc « non déposés » ;
  seul le chiffre d'affaires est lu dans les notes, pas le résultat par secteur ; consensus hors de l'offre gratuite ; le dépôt européen est lent (≈ 3 min pour six exercices) et coupe sur les fichiers de 54 Mo :
  le rapport annuel lu est le PDF anglais du site, rangé sous le genre « convocation » (un même fichier ne porte qu'un genre). `tools/recollecter.sh SU derniers_comptes_annuels` pour réessayer, sans frais.
- **M6** : un métier « candidat » relevé des pages produits n'est pas confronté aux secteurs publiés quand ceux-ci couvrent déjà 100 % des ventes. À corriger à la cause si votre validation le confirme.
- **Dossiers NVDA (13/12) et SpaceX (20/12) arrêtés sur « échec répété »** (lecture coupée à 16 000 jetons ; évaluation de linkedin.com) : antérieurs, à relancer.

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

## Où on en est

- **Suite** : `JOBS=2 QUIET=1 bash backend/checks/run_all.sh` (≈ 4 min) ; un seul rouge connu, `check_signature_modele_persist` (données de l'ancien enchaînement) ; chiffre du dernier passage :
  `backend/checks/LIGNE_DE_BASE.md`. Les négatifs se lancent DEPUIS `backend/`. Un contrôle isolé demande `--env-file checks/env.checks` et `PYTHONPATH=/app`, sinon il rougit à tort.
- **Arbitrages** : `CONVENTIONS.md` #129-#155 ; ceux de M8 dans sa spec. État mesuré en octobre : archive, même section.

## Outils (tous dans `backend/tools/`, gratuits sauf mention)

- **M8** (révisent la dernière estimation ; `--neuf` pour repartir de zéro) : `mesurer_enquete.sh TICKER "groupe|ligne" A1,A2,A3,A4,A5 [--conserver] [--ranger] [--sans-web]` ; `mesurer_societe.sh TICKER` ; `mesurer_developpement.sh TICKER` ;
  `mesurer_relecture.sh TICKER` (la seconde lecture sur un carnet, ≈ 0,01 $). **Un seul à la fois, jamais pendant la suite : ils tiennent une transaction (#153).** Tous dans une transaction annulée ; `--conserver` range les notes du carnet, `--ranger` les estimations.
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
