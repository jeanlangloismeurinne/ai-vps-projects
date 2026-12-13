---
id: reprise-cartes-provenance
status: prompt-de-reprise
created: 2026-08-19
updated: 2026-12-12 (M6 lot 4 en cours : recherche ciblée construite et déployée ; décision A/B/C à rendre) — historique des mises à jour : `git log` de ce fichier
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

**M6 « Carte des sources de profit » OUVERT le 2026-12-12** (`roadmap/V3/M6-carte-sources-profit.md` ; détail du
construit : `app/modules/carte/ARCHITECTURE.md` ; récit des lots 1 à 4 : archive, « 2026-12-12 — M6 lots 1 à 4 »).
Lots 1, 2, 3a, 3b, 3c construits et en production. **Lot 4 en cours** (mesure payante à la main, HORS tâche de fond :
`tools/mesurer_carte.sh a-blanc|credit|passage|reproduire|montrer` ; `lecteur_carte` PAS branché dans `app/main.py`).
Construit au lot 4 : documents demandés montrés en entier, dans l'ordre des demandes, seuls ceux qui répondent aux
demandes EN COURS ; source non admise montrée nulle part ; noms d'un même élément fusionnés ; recherche ciblée (M2
contrat 1.1.0, `Demande.sujet` : une demande par métier publié, puis les manques de la première carte, une fois) ;
une carte non relue suit la méthode en vigueur ; plafond de 40 fiches (référentiel carte 1.12.0).
**En production : commit 3d096d4** (référentiel 1.9.0) ; le dépôt est plus loin (1.12.0) — sans effet tant que la
carte n'a pas de modèle en production. **Dépense du lot 4 : ≈ 0,06 $** (modèles ≈ 0,045 $, web 0,014 $).
**État des dossiers** : NVDA arrêté en « échec répété » (deux relevés coupés à 8 000 puis 16 000 jetons : plus de 120
fiches au grain du produit) ; RVMD arrêté pour votre relecture d'une carte de la méthode 1.8.0 ; NE PAS valider.
**Mesure qui décide la suite (NVDA, `reproduire`, 0,0078 $)** : avec le plafond, 41 lignes, mais toujours au grain du
produit et dominées par la page réseau ; ni Gaming ni lignes de métier ; presque tout non classé. Les pages de
produits, même ciblées par métier, noient la lecture d'une grande société.
**Banc A/B/C du 2026-12-13** (≈ 0,06 $, hors dossier : `mesures/2026-12-13-banc-carte-ABC/LISEZMOI.md`) : sur NVDA, actuel 80 lignes dont 75 non classées ; B échoue (réponse coupée) ; A 31 lignes toutes classées mais produits et métiers mêlés ; C 6 lignes au grain métier (ACIE perdu ; heurte la garde du double découpage) ; RVMD : A/B sans effet, C nuit. NVDA a changé ses métiers au T3 (Data Center Hyperscale/ACIE + Edge Computing) : le 10-K est périmé sur ce point.
**Second banc (nouvelle approche : arbre unique, métiers du code, correction, saturation ; ≈ 0,033 $)** : arbre du modèle juste sur Data Center et RVMD (passage 2), mais classement existant destructeur, trous (métier sans ligne), métier « Space » de SpaceX absent des comptes, RVMD instable d'une lecture à l'autre. Constats et suites : même LISEZMOI.
**Troisième banc (parcours en 4 étapes arbitré par l'utilisateur ; ≈ 0,070 $)** : étape 1 (métiers) juste et stable ; étape 2 faux candidat NVDA (définitions des métiers à montrer) ; étapes 3a et 4 à recalibrer (critères vérifiables par le code). Total des bancs du 2026-12-13 ≈ 0,165 $.
**Bancs v2/v3 du parcours (≈ 0,085 $)** : NVDA et SpaceX justes en v2 (sous-marchés publiés = lignes) ; l'étape 4 (« ligne propre ») reste invérifiable par le code et instable ; RVMD cassé en v3 (métier nommé d'après le produit). Piste : la structure décide les lignes, le modèle ne propose que des débats. Total du 2026-12-13 ≈ 0,25 $.

**Banc v4 RVMD (≈ 0,017 $)** : « la structure décide » corrige le métier et la fusion des molécules, mais 22 / 14 lignes pour ≈ 7 : indications recopiées mot pour mot non regroupées, collaborations prises pour des accords. Piste : étape de regroupement (libellé court + contrôle d'exhaustivité par le code).

**Banc v5 RVMD (regroupement, 3 passages, ≈ 0,027 $)** : 9 / 8 / 11 lignes ; le passage 2 est la carte attendue (moins elironrasib) ; reste instable par le libellé libre des marchés. Piste : classement en champs fixes, groupé par le code. Total du 2026-12-13 ≈ 0,29 $.

**Banc v6 RVMD (classement en champs fixes, ≈ 0,026 $)** : passage 3 = 7 lignes justes sur 8 attendues (référence : essais de phase 3 nommés dans les documents), 0 fausse ligne ; manque elironrasib 1L. Reste à vérifier l'absence de régression sur NVDA et SpaceX. Total du 2026-12-13 ≈ 0,32 $.

**Non-régression v6/v6b (≈ 0,037 $)** : NVDA inchangé ; SpaceX juste après correction de la définition de l'accord (achat d'actifs ≠ accord) ; RVMD 7/8, 0 fausse ligne sur deux passages. Total du 2026-12-13 ≈ 0,36 $. Banc de référence : `mesures/2026-12-13-banc-carte-ABC/parcours6.py`.

**DÉCIDÉ le 2026-12-13 : parcours v6 retenu** (l'option A/B/C ci-dessous est dépassée) ; content.spacex.com
ADMISE (acte n° 52) ; spacex.com et starlink.com ADMISES niveau C (actes 53-54, validation de l'utilisateur, `app/db/seeds/emetteurs_admissions_2026-12-13_spacex.json`) ; slidedeck.co reste en suspens (tiers, recopie sans auteur les présentations de toutes les sociétés : à arbitrer par l'utilisateur).
**Prochain pas : lot 4b** = intégration du parcours v6 dans le module (plan, preuves, acceptation :
`M6-carte-sources-profit.md` §5 lot 4b).
~~Ancienne décision~~ — (A) une société qui publie plusieurs métiers ne lit pas ses pages de
produits en entier (rapport annuel + présentation ; pages par expressions seulement) ; (B) garder la recherche ciblée
mais vers la page de présentation du métier (choix du lien déjà construit pour les prochaines collectes) ; (C)
changer la FORME de la réponse : métier → marchés → gammes (#68). Recommandé : A, puis C si le grain reste produit.
Puis rejouer NVDA (geste « relancer »), RVMD, SpaceX (sources SpaceX arbitrées).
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
