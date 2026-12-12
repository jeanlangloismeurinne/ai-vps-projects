---
id: reprise-cartes-provenance
status: prompt-de-reprise
created: 2026-08-19
updated: 2026-12-12 (M6 lots 1 à 3c construits, 3a-3b en production, 3c commité non déployé ; prochain : déployer 3c puis lot 4, payant) — historique des mises à jour : `git log` de ce fichier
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

**M6 « Carte des sources de profit » OUVERT le 2026-12-12** : tri de l'ancien code et acceptation G1-G14 écrits
AVANT la construction — `roadmap/V3/M6-carte-sources-profit.md`. Questions du §4 **tranchées le même jour** (1a, 2a ;
3a avec arrêt de relecture en interrupteur, cible : autonomie sans arrêt ; 4a, budget de la première mesure ≤ 1 $).
**Lots 1, 2, 3a, 3b et 3c construits le 2026-12-12** (`app/modules/carte/`, contrat 1.4.0, référentiel 1.5.0) :
relevé, classement, débats, relecteur, `comparer` (lots 1-2) ; la carte dans le dossier, migration **068 `profits_*`
APPLIQUÉE**, arrêt pour votre relecture (interrupteur), validation carte + débats (lot 3a) ; **lot 3b** : la carte
demande à M2 la présentation aux investisseurs (depuis la clôture) et la **liste des programmes ou produits** (genre
neuf), n'est relevée qu'une fois ces demandes réglées et leurs documents lus ; **les PDF se gardent bruts et se lisent
par M3** (lecteur 1.3.0, `pypdf` épinglé ; arbitrage de l'utilisateur « lire nous-mêmes », conv. #150) ; une page
refusée d'un lieu de la fiche = texte du moteur, en entier, après les originaux ; le suivi de l'évaluation des
sources passe après la carte. Détail : `M6-carte-sources-profit.md` §5, `app/modules/carte/ARCHITECTURE.md`.
**EN PRODUCTION PAR ACCIDENT depuis le 2026-12-12 13:22** : un déploiement de la session NASDAQ
(`compose-deploy.sh` construit l'image depuis le répertoire de travail) a embarqué les lots 3a et 3b, alors non
commités. Constaté à 13:40 : les trois dossiers ont demandé pour de vrai la présentation et la liste des programmes
(NVDA, SpaceX répondus ; RVMD en cours), B6 a joué en réel (s201.q4cdn.com évaluée et admise, note 1,00 ; trois
sources SpaceX à évaluer), la carte attend un modèle (« aucun modèle donné », aucune lecture payée) ; dépense ≈ 0,05 $.
Lots 3a-3b commités juste après ; **décision de l'utilisateur (2026-12-12) : on laisse tourner** (comportement
prévu, dépense bornée). **Lot 3c** (même jour, **déployé** au commit 5cb2449 : route `/v2/emetteurs/{e}/carte` à 200 sur NVDA et RVMD, écran présent dans le frontend ; la production est alignée sur le code commité) : l'écran de la carte sur la page de l'émetteur
(`CarteEmetteur.js`, route `app/api/carte_v2.py`) — chaque pièce à sa place, lignes surlignées, page d'un PDF, valeur
de la source ; validation carte + débats par `T.valider_carte` ; conv. #151. Au passage, les contrôles en base
comptent leur résidu sur l'univers du test (`checks/_residu.py`) : la production écrit pendant qu'ils tournent.
**Lot 4 commencé le 2026-12-12 (commit dfc2b67)** — mesure à la main, HORS de la tâche de fond
(`tools/mesurer_carte.sh a-blanc|credit|passage|reproduire|montrer`, plafonné ; `lecteur_carte` PAS branché dans
`app/main.py`, sinon un déploiement relèverait tous les dossiers d'un coup). Avant toute dépense (à blanc) : les
documents demandés n'atteignaient jamais le modèle → montrés EN ENTIER (M3 `documents_en_entier`), source non
admise montrée nulle part (`documents_non_admis`) ; check_carte [L4], negatif 80/80. **Premières cartes payées**
(rangées, dossiers arrêtés pour votre relecture — NE PAS les valider) : NVDA 0,0095 $, RVMD 0,0053 $. Lecture :
- **NVDA inutilisable** : 25 lignes sur 35 viennent de deux pages produits prises au hasard par M2 (DSX, IGX) et
  de leur menu (relevé comme « énumération ») ; relevé au grain produit, pas des métiers (règle 5 seulement au
  classement) ; Data Center découpé par produit ET client → 12 lignes non classées (garde juste, effet massif) ;
  marchés « China » tirés de phrases de restrictions d'export. Gaming, Networking, Pro Viz absents.
- **RVMD proche du juste** : molécules × indications ; défaut = un même produit sous plusieurs noms (marque,
  DCI, code : « zoldonrasib (RMC-9805) », RMC-6236) → doublons et un nom de liste non couvert.
- **Relecteur efficace** : 19 remarques NVDA, 5 RVMD, presque toutes justes.
**Prochain pas : arbitrer avec l'utilisateur** (1) recherche ciblée des documents de la carte (question posée le
2026-12-12 : la carte demande des genres, pas des réponses — NVDA en est la preuve) ; (2) grain des métiers dès le
relevé pour une grande société ; (3) fusion des alias d'un même produit (règle de forme) ; puis rejouer NVDA, RVMD,
puis SpaceX (attend votre arbitrage de content.spacex.com : sa fiche n'a aucun lieu de publication). Dettes vues :
les documents demandés ne sont pas datés par M2 ; trois fichiers NASDAQ non commités d'une autre session ont empêché
le déploiement (la production tourne sur 5cb2449 ; sans effet : pas de modèle pour la carte).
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
- **Suite** `bash backend/checks/run_all.sh` (rouge connu : `check_signature_modele_persist`, données de l'ancien enchaînement) : total, date et commit du dernier passage dans `backend/checks/LIGNE_DE_BASE.md` (écrit par le lanceur — seule source du chiffre, ne pas le recopier ici). Négatifs (2026-10-23, après B4f : explorateur 5/5, architecte 51/51, modèle 71/71, architecture 6/6, périmètre 32/32, ventilation 19/19 — les négatifs se lancent DEPUIS `backend/`).
- **Production** : rebuild de sécurité du 31/10 (`46a663f`) — embarque B4d, #143, B4f, B4g et le maillon 1 (vérifié fichier par fichier le 2026-11-16) ; M1 pas encore déployé. Migration 062 appliquée. Détail des déploiements et porte de l'architecte NVDA : archive, « 2026-11-13 — sortis de la reprise ».
- **Migration 063 APPLIQUÉE le 2026-11-16** (fiches des émetteurs, journal des sources avec évaluations et mises en suspens, état des dossiers) ; **064** (`recueil_*`) et **065** (`connaissance_*`, `etude_*`) APPLIQUÉES le 2026-11-22 ; prochaine : 069 (068 = carte de M6, `profits_*`, appliquée le 2026-12-12 ; 067 = filtres de M5, appliquée le 2026-12-11 ; 066 = classement des comptes, appliquée le 2026-12-05 ; 062 = PV de l'architecture, appliquée le 2026-10-22 ; 061 = registres du classeur : architectures, fourchettes, scénarios, déplacements ; 060 = geste `retablir` au PV ; 059 = classement décidé par le comité ; 058 = geste `reinitialiser` au PV ; 056/057 = prompt search-worker v5/v6). Catalogue d'événements **1.7.0** ; notes flash 1.7.0 : RVMD #730-#739,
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
« capacité 5 barreau 4 » (l'agent propose une méthode d'approximation).

## À lire selon le besoin

`07-avant-comite.md` (LE plan : modules M0-M11) · `M1-fiche-emetteur.md` (tri et acceptation de M1) · `EVALUATION-ARCHITECTURE-2026-11-13.md` (audit, cible en blocs, arbitrages rendus) · `roadmap/archive/V3-05-frameworks-complets.md` (ancien détail) · `03-spec-frameworks.md`
§1/§2/§4 (spec, tableaux des questions) · `06-regle-fraicheur.md` (fraîcheur) · `04-taxonomie-evenements.md`
· `principe-directeur.md` · `doctrine-trois-axes.md` · `METHODE-TEST.md` · `ARCHITECTURE-CIBLE.md` + les
`ARCHITECTURE.md` de module · `00-REPRISE-ARCHIVE.md` quand le *pourquoi* manque.
