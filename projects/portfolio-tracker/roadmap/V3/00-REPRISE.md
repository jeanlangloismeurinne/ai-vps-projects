---
id: reprise-cartes-provenance
status: prompt-de-reprise
created: 2026-08-19
updated: 2026-12-26 (chronique du soir en service ; chat et écrans EN CONCEPTION, maquette à valider ; M11 lit les documents neufs et prévient sur Slack ; M8 : trois causes corrigées ; ARRÊT AVANT LE CHAT, à concevoir ensemble) — historique des mises à jour : `git log` de ce fichier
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

## ➜ Prochain pas — la chaîne va du titre à la décision ; vos signatures, puis le chat À CONCEVOIR ENSEMBLE, puis TotalEnergies

| Module | État au 2026-12-25 |
|---|---|
| M0 à M7 | acceptés ou en service (M7 : votre regard sur l'écran du classeur, H12) |
| M8, l'enquête (`M8-recherche-ciblee.md`, § 12 pour Schneider) | construite ; E9 tenu le 2026-12-25 (Schneider menée seule, 0,06 $, déclarée) ; reste E7, votre accord à l'écran. `ENQUETE_DE_FOND=SU` dans `backend/.env` : allumé pour Schneider seule |
| Comparables | en ligne ; listes de NVDA, RVMD et SU **à relire et signer par vous** |
| M9, M10 (`M9-jugements.md`, `M10-valorisation.md`) | construits ; M10 essayé en euros sur Schneider (278 € pour un cours de 236) ; reste votre acceptation |
| Chronique (`app/modules/chronique/`) | en service le 2026-12-25 : chaque soir à 22 h 47, cours, notre valeur avec ses chiffres, consensus ; consensus servi gratuitement pour NVIDIA seule |
| M11, mémo, décision, surveillance (`M11-memo-decision.md`) | construit le 2026-12-25 ; chaque soir de bourse à 22 h 55 : constats, lecture des documents neufs (§ 4 bis), message Slack ; écran `/v2/emetteurs/<société>/memo` ; **aucune décision signée : c'est votre geste** |

L'utilisateur a demandé le 2026-12-25 de **laisser de côté les questions de fond sur les lignes** et de construire de bout en bout.

**À faire, dans l'ordre** :
0. **Chat, agent et écrans : conception en cours avec l'utilisateur (2026-12-25)**, maquette https://claude.ai/artifact/8EvuFZZDTF9bGDvRh3iKb3 : partir du résultat et descendre jusqu'à la phrase du document ; un bloc agent permanent à droite,
   qui se souvient par société ; un accueil fait d'une barre de demande et d'un tableau de bord ; la hausse du cours découpée en rattrapage, faits nouveaux, inexpliqué. Rien à construire avant son accord.
   Deuxième retour (même jour) : plus dense, pas une page par ligne, lisible au téléphone. La maquette est devenue UNE feuille par société : les lignes s'ouvrent sur place, trois repères de crédibilité et la valeur « si faux » sur chacune ;
   « j'y crois / j'en doute » refait la valeur (64 cas calculés par M10). Téléphone : on glisse d'une étape à l'autre, agent en bas à droite, menu à gauche. Le cas « ACIE limitée au budget connu de ses clients » (192 $) n'existe pas dans l'outil.
   Troisième retour (2026-12-26), forme A retenue. Une ligne ouverte montre ses chiffres (2027-2031, 2036, l'infini), son calcul (hypothèses en bleu), sa sensibilité et « Corriger » (choix argumentés ou valeur libre). L'accord est TACITE :
   ne pas corriger vaut accepter ; l'étape 6 est une synthèse. Pas de page « mission » : l'agent rend compte dans la conversation, avec des liens. La maquette recalcule en direct par une copie JavaScript de M10 (écart ≤ 1 $ sur 10 cas).
   Ensuite, sur son idée : une fois la v0 stabilisée, comparer avec des designs repartis de zéro (skill `frontend-design`, présent dans la place de marché locale, pas installé).
   **2026-12-26, soir** : la maquette a six pages. V1 (v0 corrigée de 14 défauts), scénarios, FUSION (les six ajouts de la lecture du marché, parcours jouable), et trois designs indépendants du même parcours, éprouvés puis
   corrigés : A « Le classeur » (recommandé), B « Le mémoire », C « La coupe ». Tout est dans l'artefact, calcul compris (copie JavaScript de M10, six cas de perte identiques au moteur à 0,1 $). Le choix du design revient à l'utilisateur ;
   la fusion se greffe ensuite sur le design choisi. Arbitré : une baisse propre inexpliquée avertit avant la signature, ne bloque pas.
   **Ce que les parcours supposent et que le code n'a pas** (18 fonctions, 4 idées, 3 contradictions avec les règles en place) : `AMELIORATIONS-BACKEND.md`, à arbitrer, rien à construire sans son accord.
1. **Le chat en langage naturel : S'ARRÊTER, l'utilisateur veut y réfléchir avec vous avant toute construction** (2026-12-25). Matière : une remarque traduite en corrections de `recherche.page_de_synthese` (aperçu, valeur et mémo
   compris) ; l'accord et la décision restent un clic.
2. **TotalEnergies à la toute fin**, sans y toucher avant : la seule vraie preuve de stabilité. Schneider s'arrête à M8 (décision du 2026-12-24).
3. Première décision signée : vérifier le lendemain le passage de 22 h 55 (constats, lecture, message). Rien n'a encore tourné sur une vraie décision ; la lecture et le message l'ont fait sur des décisions fictives.

**Fait le 2026-12-25** : le facteur de budget se cumule (NVIDIA Hyperscale 2030-2031 : 546 et 616 Md$ au lieu de 462 ; valeur centrale de 252 à 290 $) ; les trimestres publiés en texte entrent, prouvés par l'addition ; la croissance
annoncée par la direction sert de repère ; la saison n'est plus prise pour la tendance. « Ce qui décide » et « Et si la thèse est fausse » de NVIDIA portent sur les chiffres d'avant : à relancer d'un clic (≈ 0,02 $).

**À vous, non bloquant** : confirmer la marge exigée de 30 % et le refus d'investir tant que vos chiffres n'ont pas votre accord (M11) ; retirer First Solar et Enphase des comparables de NVDA ; l'objection sur sa marge ;
ACIE au-dessus du budget publié de ses clients ; la 2ᵉ ligne de RVMD et sa part de malades servie ; la recherche de RVMD après l'année 5 (68 ou 22 $) ; la part des centres de données chez Schneider (28 %) et sa croissance : 15 % en 2027 contre 19 % pour le reste d'Energy Management, l'inverse de ce que disent les faits
(elle bouge d'un passage à l'autre ; question de fond laissée de côté).

Migrations appliquées jusqu'à **087** ; prochaine : **088**. En réserve : décomposer un coût en parties (option 4), à rouvrir si une société publie une partie de coût chiffrée, à règle propre et qui pèse.

**Consignes fermes de l'utilisateur** : DeepSeek V4.1-Flash UNIQUEMENT ; UN SEUL passage par société en mise au point ; **porter un réglage mot pour mot, jamais le réécrire** ; pas une ligne de plus au
classeur à chaque cas ; exécuter la vision d'après la prise de recul. Direction : reconstruction module par module, l'ancien code est une carrière (`07-avant-comite.md`).

## Reste ouvert (ne s'archive pas)

- **Europe, limites connues (2026-12-24)** : comptes semestriels en texte seulement, hors de la grille ; amortissements et rémunération en actions de Schneider déposés sous des noms propres, donc inconnus et estimés sans historique ;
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

- **Suite de tests** : leviers non faits listés à l'archive (« Suite de tests, leviers non faits »).

- **slidedeck.co : EN SUSPENS, à votre arbitrage** (tiers qui recopie sans auteur les présentations de toutes les
  sociétés ; content.spacex.com admise acte 52, spacex.com et starlink.com admises niveau C actes 53-54).
- **M6, stabilité du classement** : le LIBELLÉ d'un marché ou d'un métier varie d'un relevé à l'autre (la structure tient) ; à traiter avant d'exiger deux passages identiques. Détail à l'archive.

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
- **Alertes de cours de la V1** (`main._check_price_alerts_v1`) : échouent toutes les 5 minutes, `get_db_session` n'y est pas importé ; ancien, vu le 2026-12-25, à réparer ou à retirer.
- NASDAQ : sous-projet indépendant, hors chantier V3 — sa reprise : `backend/app/nasdaq/00-REPRISE-NASDAQ.md`.
  **Réunion avec la V3 demandée le 2026-12-26, proposée, non arbitrée** : `FUSION-FONDAMENTAUX-MARCHE.md`. Son relevé, en panne du 17 au 25/12, est réparé le 26 (dernière liste connue, alerte au 2ᵉ jour).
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
- **Arbitrages** : `CONVENTIONS.md` #129-#158 ; ceux de M8 dans sa spec. État mesuré en octobre : archive, même section.

## Outils (tous dans `backend/tools/`, gratuits sauf mention)

- **M8** (révisent la dernière estimation ; `--neuf` pour repartir de zéro) : `mesurer_enquete.sh TICKER "groupe|ligne" A1,A2,A3,A4,A5 [--conserver] [--ranger] [--sans-web]` ; `mesurer_societe.sh TICKER` ; `mesurer_developpement.sh TICKER` ; `mesurer_partage.sh TICKER "groupe|ligne"` (les lignes non publiées d'une activité déjà estimée, toutes ensemble) ;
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
