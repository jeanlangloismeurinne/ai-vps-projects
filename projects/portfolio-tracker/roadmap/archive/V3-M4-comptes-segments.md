---
id: m4-comptes-segments
status: ACCEPTÉ le 2026-12-05 par l'utilisateur (C1-C12 tenus ; relecture humaine des comptes laissée débrayée ; option C reportée) — archivé
created: 2026-11-28
project: portfolio-tracker
role: >
  Le dossier d'ouverture du module M4 « Comptes et segments » : le tri de l'ancien code, puis
  l'acceptation, écrite AVANT la construction (charte, points 6 et 7). Part dans `roadmap/archive/`
  le jour où M4 est accepté.
---

# M4 — Comptes et segments

*Ce que ferait un vrai fonds* : avant tout jugement, quelqu'un **remet les comptes au gabarit maison** —
cinq exercices et les douze derniers mois, compte de résultat, bilan, flux de trésorerie, chaque case
avec son origine (« déposé », « calculé par différence »…) et une vérification que les sous-totaux
retombent sur les totaux publiés. Puis les **ratios maison** (rentabilité du capital, conversion en
trésorerie), toujours calculés de la même façon, quelle que soit la présentation de la société. Puis la
**ventilation** publiée (secteurs, produits, géographie, grands clients) raccordée au chiffre d'affaires,
et le **périmètre** : quand la société change de découpage ou achète une autre société, la série est
rendue comparable ou la rupture est dite. Une banque ne passe pas au gabarit d'un industriel : elle a sa
propre famille de comptes, ou elle n'est pas traitée — jamais des comptes trompeurs. Personne ne juge
ici : tout est calculé.

## 0. Ce que M4 rend

Pour chaque émetteur, **un seul objet** (contrat `comptes`, version 1) :

- **Les comptes reconstitués** au gabarit de la famille de comptes de l'émetteur : exercices, douze
  derniers mois, dernier bilan ; chaque case dit son état (déposée, par différence, par somme, calculée,
  zéro déclaré, non déposée) et son origine (document de M2, concept, période) ; le bouclage de chaque
  total (écart, tolérance).
- **Les ratios maison**, recalculés à la lecture (jamais rangés), version de leurs conventions affichée.
- **La ventilation publiée** par axe, raccordée au total publié ; les faits non rattachés listés.
- **Le périmètre** : les régimes de découpage successifs, les ruptures typées (changement de
  découpage, acquisition significative), la série comparable servie et ce qu'elle exclut.
- **Ce qui manque**, nommé : famille sans gabarit, données structurées absentes, exercice non couvert
  — et la demande de collecte que M4 a faite pour le combler (« au fil du dossier », M3 §2, 1 bis).

M4 ne lit **que des données structurées** dans cette version (question 3) : il n'extrait aucun chiffre
d'un texte.

## 1. Le tri (charte, point 7)

Inventaire du 2026-11-28 (recherche déléguée, relue ; données en base relues en lecture seule). Tout
l'ancien code comptable vit dans `app/knowledge/` et `app/modele_entreprise/`, écrit dans
`knowledge_entries` (`fact_financial`), et sert encore l'ancien enchaînement par trois routes
(`parcours_v2`, `/v2/tickers/{id}/architecture`, deux POST manuels de `knowledge_v2`) et la note
flash du matin. M4 ne le débranche pas : il le remplace pour la suite, et ce qu'il remplace part quand
plus aucun lecteur ne l'appelle.

| Ce que l'ancien système contient | Où | Décision |
|---|---|---|
| La reconstitution des comptes au gabarit (fonction pure, `companyfacts` → cinq exercices, douze mois, bilan, états des cases, bouclage, tolérance en un seul endroit) | `knowledge/socle_comptes.py` + gabarit `socle_comptes.yaml` 1.1.0 | **Repris derrière le contrat** (au registre, `reprises`) : déjà pur, sans base ni réseau, sans nom de société dans le code, éprouvé (`check_socle_comptes`, négatif, fixtures réelles NVDA, RVMD, MSFT, JPM). Le gabarit devient le référentiel de M4. Il part dans le module quand l'ancien enchaînement ne l'appelle plus (22 importeurs). |
| Les reclassements propres à un émetteur (trois concepts, NVDA et RVMD, rangés par numéro SEC) | `knowledge/socle_comptes_emetteurs.yaml` | **Tranché le 2026-11-28** (question 2) : les deux reclassements NVDA (titres de participation) sont **remplacés par une règle générale** et supprimés ; celui de RVMD (financement contre redevances futures) **reste une exception** motivée, rangée par l'identité maison, affichée à l'écran. |
| Les ratios maison (capital employé, résultat d'exploitation après impôt, rentabilité du capital, conversion sur trois ans, capital par point de croissance, pente des rendements), recalculés à chaque lecture | `knowledge/ratios_maison.py` | **Repris tel quel derrière le contrat** : pur, conventions écrites en tête, version entrée dans l'empreinte. |
| Les quatre ratios de l'ancien flux (rentabilité, conversion, intensité des investissements, levier) écrits en base | `knowledge/financials_feed.py` (POST manuel `knowledge_v2`) | **Laissé, puis supprimé** : chemin parallèle et plus ancien que les ratios maison ; deux définitions d'un même ratio, c'est une de trop. Supprimé avec sa route à l'acceptation de M4 si plus aucun lecteur (à vérifier par grep à ce moment). |
| Le catalogue de 33 postes US-GAAP écrit dans le code, le choix du concept le plus frais, l'écriture des faits bruts | `knowledge/edgar_feed.py` | **Laissé** : remplacé par le gabarit de M4 (en donnée) et par la collecte de M2 (le document `companyfacts` est déjà rangé brut pour les trois dossiers). Sa résolution symbole → numéro SEC sert la note flash : elle reste à l'ancien code (M2 a la sienne, B10). |
| Le client du registre et les lecteurs purs de `companyfacts` (points annuels, instantanés, point pour une période) | `knowledge/edgar_facts.py` | **Lecteurs purs repris derrière le contrat** (le gabarit s'en sert) ; **client réseau laissé** : M4 ne va jamais au registre, il demande à M2. |
| Les douze mois glissants (identité annuel − cumul N−1 + cumul N) et la série d'un concept | `knowledge/appariement_feed.py` (`douze_mois_glissants`, `serie_du_concept`) | **Repris derrière le contrat** (déjà importés par la reconstitution). |
| L'appariement par formule avec une carte rédigée par un modèle, et sa fiche | `appariement_feed.executer_appariement`, `appariement_cartes` (migration 042) | **Laissé** : non vivant (seulement par `bouclage`, outils et contrôles) ; une formule propre à une ligne du modèle appartient à M7-M8, trié à leur ouverture. |
| La publication de la reconstitution comme document dans `knowledge_entries` | `knowledge/socle_feed.py` | **Laissé** : remplacé par les tables de M4 (préfixe `comptes_`) ; l'ancien enchaînement continue de lire sa table. |
| La ventilation publiée (relevé par axe × ligne × membre × période, raccordé au total ; axes en donnée ; seuil d'acquisition significative) et le lecteur XBRL pur | `knowledge/ventilation.py`, `ventilation_xbrl.py`, `ventilation_publiee.yaml`, `contracts/ventilation_schema.py` | **Repris derrière le contrat**. Deux noms d'axe écrits dans le code (`ventilation.py:639,642`) passent au référentiel (charte 5). |
| La récupération des fichiers XBRL d'un dépôt (index, instance, étiquettes) et la publication de la ventilation | `knowledge/ventilation_feed.py` | **Laissé** : remplacé par une demande à M2. **M2 n'a aujourd'hui aucun genre pour l'instance XBRL détaillée d'un rapport** (`companyfacts` n'a pas les dimensions) : M4 déclare le besoin, un genre s'ajoute au référentiel de M2 et à son adaptateur — donnée, pas code (B1 de M2). |
| La famille de comptes déduite de l'archétype du titre (rentable, pré-revenus → industrielle ; financière → bancaire, sans gabarit, refusée) | `ventilation_feed._famille_du_titre`, `frameworks/modele_entreprise.yaml` | **Repris en idée, autrement** (question 1, tranchée le 2026-11-28) : la famille n'est plus déduite de l'archétype ni déclarée à la main ; le système la **détermine depuis les comptes publiés** (seuils en référentiel, code d'activité du registre en recoupement), l'inscrit sur la fiche, signée et motivée ; l'utilisateur corrige par une révision qui l'emporte. Une famille sans gabarit est une indisponibilité nommée, comme aujourd'hui. |
| Les changements de découpage et de périmètre (régimes, transitions typées, série cohérente, acquisition significative ; règles par libellé ou symbole interdites) | `knowledge/perimetre.py` | **Repris derrière le contrat** (déjà cité en exemple au registre). |
| L'assemblage pour l'architecte, les règles de structure du modèle, unités des formules | `modele_entreprise/*` | **Laissé** : trié à l'ouverture de M6-M7. |

Préfixe des tables : `comptes_` (0 table ni identifiant de ce préfixe dans `app/` et `tools/` le 2026-11-28, hors `socle_comptes` et une clé sans rapport dans `traducteur.py`) ; migration 066.

**Données réelles en base (2026-11-28)** — `companyfacts` rangé par M2 : NVDA 627 concepts US-GAAP,
exercices 2022-2027 ; RVMD 281, 2021-2026 ; **SpaceX 182, un seul trimestre (10-Q 2026), aucun
exercice** : ses comptes annuels n'existent que dans les tableaux du prospectus, sans données
structurées. C'est le cas qui pose la question 3.

## 2. Les demandes au fil du dossier (suite de B13, `07-avant-comite.md` § « À l'ouverture de M4 »)

M4 sait ce qui lui manque à partir de ce qu'il a reçu, sans modèle : les douze derniers mois exigent les
comptes intermédiaires depuis la clôture ; cinq exercices exigent les rapports antérieurs si les données
structurées ne les couvrent pas ; la ventilation exige l'instance détaillée du dernier rapport. Chaque
manque devient une **demande en cours de dossier** (M3 §2, 1 bis : collecte suivie par le chef de
dossier ; ce qui en dépend l'attend, le reste avance ; une même demande n'est collectée qu'une fois).
Ce que M4 demande, et quand, est journalisé : c'est la matière du point de décision de l'**option C**
(élargir le besoin initial) à la clôture de M4.

## 3. L'acceptation (charte, point 6) — écrite avant la construction

« Société fictive » : sans base, sans réseau, sans dépense ; « base » : base jetable ; « réel » : VPS.
Tout est gratuit (données SEC, code).

| # | Acceptation | Preuve |
|---|---|---|
| C1 | **Le cœur ne nomme aucun concept comptable, formulaire, axe, société ni place** : gabarits, axes et familles sont des référentiels ; ajouter une ligne au gabarit ou une famille ne touche aucun fichier de code. | garde des accès [C7] étendue aux concepts et axes ; société fictive |
| C2 | **Les comptes de NVDA et de RVMD bouclent avec les totaux publiés** : cinq exercices (ou ce qui existe), douze derniers mois, dernier bilan ; chaque total retombe dans la tolérance ou l'écart est affiché ; chaque case dit son état et son origine (document de M2, concept, période). | société fictive ; **réel** NVDA, RVMD |
| C3 | **Contrôle par l'ancien système** : pour NVDA et RVMD, chaque case de la reconstitution de M4 est comparée à celle de l'ancien code sur le même `companyfacts` ; 0 écart inexpliqué. | **réel**, outil gratuit, lecture seule |
| C4 | **Les ratios maison** se recalculent à la lecture, jamais rangés ; changer de convention change la version et l'empreinte. | société fictive |
| C5 | **La ventilation** de NVDA et de RVMD : chaque axe publié est relevé et raccordé au chiffre d'affaires publié, ou l'écart est dit ; les faits non rattachés sont listés, jamais perdus. | société fictive ; **réel** NVDA, RVMD (instance détaillée demandée à M2, C8) |
| C6 | **Deux découpages superposés** (un secteur opérationnel et une ventilation par produit, comme Apple ou Microsoft) sont rendus séparément, jamais additionnés. | société fictive (dette reprise de l'ancien plan) |
| C7 | **Le périmètre** : un changement de découpage et une acquisition significative sont typés ; la série comparable servie dit ce qu'elle exclut ; aucune règle par libellé ou par symbole. | société fictive ; réel NVDA (fixture `perimetre/nvda_reel.json`) |
| C8 | **Les demandes au fil du dossier** (§2) : pour NVDA et RVMD, M4 demande les comptes intermédiaires depuis la clôture et l'instance détaillée du rapport ; la collecte est suivie par le chef de dossier ; les fiches de l'ancien système qui citent les dépôts ainsi collectés sont retrouvées par `controle_ancien_systeme.sh` sans `--en-memoire`, chaque écart expliqué (ligne de base du 2026-11-22 : 41 fiches non demandées). Ce que M4 a demandé et quand est journalisé (option C). | société fictive ; base ; **réel** |
| C9 | **La famille de comptes est déterminée par le système** depuis les comptes publiés (seuils en référentiel ; code d'activité du registre en recoupement), inscrite sur la fiche avec son motif ; votre correction l'emporte. Une famille sans gabarit (une banque) : indisponibilité nommée « famille sans gabarit », jamais des comptes industriels ; une société sans signe particulier suit le gabarit généraliste. | société fictive ; fixture réelle JPM (→ bancaire) ; **réel** NVDA, RVMD, SpaceX (→ généraliste) |
| C9 bis | **Les titres de participation sortent du capital employé par une règle générale** : où que la société les range, ils en sortent, sauf s'ils sont déjà compris dans une ligne de placements (lu dans l'arbre de calcul de l'instance détaillée du rapport) ; aucun reclassement par société pour eux. Les exceptions qui restent (RVMD) portent un motif et une pièce, sont refusées sans eux, et s'affichent. | société fictive ; **réel** : NVDA 12 886 courants, 22 251 + 4 840 non courants au 25/01/2026 (corrigé le 2026-11-28 par la lecture du rapport : les 4 840 de titres cotés rangés dans les autres actifs non courants échappaient à l'ancien reclassement) ; MSFT aucun double comptage |
| C10 | **Une société sans données structurées suffisantes** (SpaceX : un trimestre, pas d'exercice) traverse sans plantage : ce qui existe est reconstitué, ce qui manque est nommé avec sa raison (selon la question 3). | société fictive ; **réel** SpaceX |
| C11 | **L'écran** montre, par émetteur, les comptes (états des cases, bouclage), les ratios, la ventilation, le périmètre, ce qui manque et les demandes faites. | réel |
| C12 | **Rien d'autre ne casse** : suite complète, seul rouge connu inchangé ; l'ancien enchaînement tourne tel quel. | réel |

## 4. Questions pour l'utilisateur

1. **Tranchée le 2026-11-28** (recommandation révisée après la question de l'utilisateur « faut-il déclarer une famille ou laisser le système définir la bonne structure ? ») : la structure publiée est lue telle quelle ; la GRILLE d'analyse (famille) est choisie par le système depuis les comptes eux-mêmes, inscrite et motivée sur la fiche, corrigeable — rien à déclarer. Énoncé initial :
   **Où se déclare la famille de comptes d'un émetteur ?** L'ancien code la déduisait de l'archétype du
   titre (une notion de l'ancien enchaînement). *Ce que ferait un vrai fonds* : la société est rangée
   dans un secteur à son entrée, depuis la classification officielle, et c'est ce secteur qui choisit
   l'analyste et ses gabarits.
   - (a, recommandé) Sur la fiche de l'émetteur (M1, sa spécialité) : le système la propose depuis le
     code d'activité du registre (une table de correspondance en donnée), signée et motivée, vous
     corrigez par une révision qui l'emporte (même logique que l'identité, #147). Sans code, la famille
     généraliste.
   - (b) Vous la choisissez à la main à chaque entrée.
2. **Tranchée le 2026-11-28** : règle générale pour les titres de participation (les deux reclassements NVDA disparaissent : écrits le 2026-10-04/11 avec le gabarit, #115-#116, pas des rustines, mais remplaçables — ils n'existaient que pour éviter un double comptage chez Microsoft, que l'arbre de calcul de l'instance détaillée permet d'éviter en général) ; RVMD reste une exception (même concept, autre économie : seul le contrat le dit), et la ligne du gabarit devient générique, « autres financements portant intérêt ». Enjeu mesuré le 2026-11-28 : rendement du capital employé NVDA 165 % avec, ~128 % sans (exercice clos le 25/01/2026). Énoncé initial :
   **Les reclassements propres à un émetteur** (aujourd'hui trois concepts, NVDA et RVMD : par exemple
   des redevances à payer de RVMD). *Ce que ferait un vrai fonds* : l'analyste note les particularités de
   présentation d'une société, avec leur raison ; c'est une donnée du dossier, pas une règle générale.
   - (a, recommandé) Gardés en donnée de M4, rangés par l'identité maison, chacun avec son motif et la
     case qu'il déplace ; affichés à l'écran ; une règle générale les remplace dès qu'elle existe
     (principe 4 : on corrige la cause d'abord — on cherche la règle avant d'écrire l'exception).
   - (b) Interdits : seule une règle générale, ou la case reste « non déposée ».
3. **Tranchée le 2026-11-28 : (a)** (« ok pour ta recommandation 3A »). Le lot de ressaisie, s'il vient avant M6, porte la ligne « pièces réelles à l'écran » de M3.
   **Les comptes qui n'existent qu'en texte** (SpaceX : le prospectus ; plus tard les sociétés de l'UE
   hors ESEF, le non coté). *Ce que ferait un vrai fonds* : un assistant ressaisit les états financiers
   du prospectus dans le gabarit, chaque chiffre pointé sur sa page.
   - (a, recommandé) M4 version 1 : données structurées seulement ; SpaceX reçoit son trimestre et
     « comptes annuels : aucune donnée structurée, prospectus à ressaisir » nommé. La ressaisie depuis la
     lecture de M3 (chaque chiffre cité à sa ligne, donc une pièce de M3) devient un lot à part, après
     NVDA et RVMD — débrayable vers la règle simple.
   - (b) La ressaisie dans M4 dès maintenant (SpaceX complet, mais un modèle ou un relevé de tableaux
     à écrire et à éprouver avant d'avoir passé NVDA et RVMD).

## 5. Construction, lot par lot

| Lot | Contenu | Acceptation | État |
|---|---|---|---|
| 1 | Contrat 2.0.0, famille de comptes déterminée par le système, comptes au gabarit généraliste 2.0.0 (reconstitution reprise), exceptions (RVMD), ratios recalculés à la lecture, manques nommés avec leur genre | C1, C2 (fictive + fixtures NVDA/RVMD), C4, C9 (hors réel), exceptions de C9 bis, C10 (fictive) | **construit hors ligne le 2026-11-28** : `check_comptes.py` 56 ok, `negatif_comptes.sh` 29/29 |
| 2 | Règle générale des titres de participation, lue dans l'arbre de calcul de l'instance détaillée du rapport ; le genre de document correspondant ajouté au référentiel de M2 | C9 bis | **construit hors ligne le 2026-11-28** : contrat 2.1.0, `check_comptes.py` 83 ok, `negatif_comptes.sh` 54/54 ; M2 genre `donnees_detaillees_du_rapport`, `check_recueil.py` 68 ok, `negatif_recueil.sh` 49/49 |
| 3 | Ventilation et périmètre repris derrière le contrat ; deux découpages superposés | C5, C6, C7 | **construit hors ligne le 2026-11-29** : contrat 2.2.0, `check_comptes.py` 114 ok, `negatif_comptes.sh` 77/77 ; M2 : libellés et hiérarchie des membres ajoutés au genre `donnees_detaillees_du_rapport`, `check_recueil.py` 68 ok, `negatif_recueil.sh` 50/50 ; charte : `negatif_charte_modules.sh` 28/28 + 8 cas permis |
| 4 | Demandes au fil du dossier, journal des demandes (option C), pas du chef de dossier | C8 (fictive ; base et réel au lot 5) | **construit hors ligne le 2026-12-05** : contrat 2.3.0, `check_comptes_dossier.py` 33 ok, `negatif_comptes_dossier.sh` 28/28 ; M2 : genre `donnees_detaillees_des_rapports_annuels` + `suivre_demandes` ; chef de dossier : demande lancée en route journalisée, dossier terminé repris quand le parcours s'allonge ; `etude` : pas des comptes au parcours, comptes établis au passage |
| 5 | Rangement en base (migration 066, préfixe `comptes_`), écran, passage réel NVDA, RVMD, SpaceX, contrôle par l'ancien système | C2 réel, C3, C10 réel, C11, C12 | **construit hors ligne et sur base jetable le 2026-12-05** (décision du jour : versions + corrections) : contrat 2.4.0, `check_comptes_classement.py` 39 ok, `negatif_comptes_classement.sh` 25/25 ; `check_comptes_persist.py` 57 ok sur base jetable (rôle applicatif), `negatif_comptes_persist.sh` code 4/4 + migration 13/13 ; route `comptes_v2.py`, écran `ComptesEmetteur.js` (compile). **Passage réel le 2026-12-05** (déployé, contrat 2.5.1) : C2, C3, C8, C9 bis, C10, C12 tenus en réel (détail ci-dessous). **C11 tenu le 2026-12-05** (lecture de l'utilisateur : « ça me convient sur le fond ») ; option C **reportée** (déclencheur nommé, `07-avant-comite.md`) ; ergonomie de l'écran : chantier « parcours d'investissement » (plan 07) |

**Constaté en construisant le lot 1 (2026-11-28)** — à reprendre au lot 2 :
- L'arbre de calcul du rapport annuel NVIDIA clos le 25/01/2026 (`nvda-20260125_cal.xml`, gratuit) montre
  une présentation CHANGÉE par rapport aux 10-Q où l'ancien reclassement avait été écrit : les titres non
  courants ont une ligne propre au bilan (`EquitySecuritiesFVNINoncurrent`, absent de la fixture
  d'octobre) ; les titres cotés courants sont fondus avec les placements dans une ligne propre à la
  société (`nvda_MarketableSecuritiesAndEquitySecuritiesFVNI`), absente des données structurées. La
  règle générale doit donc lire l'arbre (bilan ET annexes), pas seulement le nom des concepts ; sans
  arbre, le côté prudent est de ne rien séparer (capital employé plus grand, rendement plus bas), et
  c'est ce que fait le lot 1.
- Le code d'activité du registre n'est porté ni par la fiche (M1) ni par la collecte (M2) : le
  recoupement de la famille est prêt dans le cœur, il attend sa donnée (à ajouter à l'identité complétée
  depuis le registre, #147, au lot 5).
- La fixture JPM de l'ancien système était restreinte aux concepts de l'ancien gabarit (sans dépôts de
  clientèle) : une fixture tronquée fait d'une banque une société « généraliste ». Nouvelle fixture
  `checks/fixtures/comptes/JPM_famille.json` (dépôts relevés sur le réel le 2026-11-28).

**Constaté en construisant le lot 2 (2026-11-28)** :
- L'emplacement des titres ne se lit pas dans l'arbre de calcul seul : NVIDIA le dit par l'axe
  « emplacement au bilan » (titres cotés fondus aux placements, et 4 840 M$ dans les autres actifs non
  courants), Microsoft par la ligne de placements déclinée par instrument (27 240 M$ dans les placements,
  1 616 M$ dans la trésorerie). La règle lit les trois formes (ligne propre, emplacement, instrument).
- Effet NVDA au 25/01/2026 : capital employé 123 474 → 83 497 M$ (−39 977).
- 381 M$ de titres cotés NVDA au 26/01/2025 sont déclarés sans emplacement : nommés « à vérifier »,
  non séparés.
- Le paquet zippé du registre n'a pas l'instance extraite, et Microsoft range ses arbres de calcul dans
  son schéma (pas de fichier de calcul) : la collecte prend l'instance + fichier de calcul + schéma,
  lus dans l'index du dépôt.
- Un rapport annuel ne couvre que deux bilans : les rapports antérieurs sont à demander au fil du
  dossier (lot 4, C8) ; d'ici là, un ratio sur trois exercices n'est pas homogène (dit dans le manque).

**Constaté en construisant le lot 3 (2026-11-29)** :
- **La règle des découpages superposés vaut au-delà d'Apple** : NVDA réel PRIVÉ de son fichier de
  hiérarchie publie à plat « Data Center », « Compute », « Networking » (puis « Hyperscale », « AI Clouds… »)
  — la somme dépasse le total, comme chez Apple. Les montants seuls rebâtissent les deux découpages
  (« Data Center » = « Compute » + « Networking », chacun raccordé à 215 938 M$). Même cause (le premier
  niveau ne dit pas ce qui s'emboîte), même remède ; la hiérarchie déclarée, quand elle existe, reste
  prioritaire (NVDA avec sa hiérarchie : rien de superposé).
- Seule la ligne du chiffre d'affaires décide des découpages : le résultat sectoriel NVDA dépasse le
  résultat publié de 8 910 M$ (coûts non affectés) — c'est dit, ce n'est ni un découpage ni un manque.
- La collecte (M2) rangeait l'instance et les arbres de calcul, pas les libellés ni la hiérarchie des
  membres : ajoutés au genre (donnée, pas code). Un rapport déjà rangé n'est pas relu (aucun en base).
- La charte [C7] refusait le nom du lecteur repris (`ventilation_xbrl`) dans le registre et dans le cœur :
  la lecture du format vit dans `adaptateurs/balisage.py`, et la garde exempte du registre les seuls
  chemins de reprise déclarés (exactement), gardés par [C4] — prouvé par deux cas du test négatif.
- Le référentiel de ventilation de l'ancien système (`ventilation_publiee.yaml`) a désormais une copie
  dans M4 : tant que l'ancien enchaînement vit, un correctif se fait des deux côtés (dit dans les deux).

**Constaté en construisant le lot 4 (2026-12-05)** :
- **Ce que M4 demande, dans l'ordre** (règles en donnée, `referentiel.json` § `demandes_au_fil_du_dossier`) :
  vague 1, dès que le dernier rapport annuel et les données structurées sont là — les comptes intermédiaires
  et les données détaillées des rapports **depuis la clôture** (NVDA : depuis le 25/01/2026 ; une société
  sans exercice, comme SpaceX : depuis son dernier bilan) ; vague 2, une fois les bilans d'après la clôture
  lus — les **seuls rapports annuels** depuis le plus ancien bilan encore sans détail (fictif : depuis le
  31/12/2020, cinq rapports annuels). Un genre de plus à la collecte (donnée) évite de reprendre chaque
  trimestre de cinq ans. Sur la société fictive : vague 1 au 2ᵉ passage, vague 2 au 3ᵉ, comptes faits au 4ᵉ.
- **Option C, première lecture** (fictive, NVDA et RVMD par la règle) : la vague 1 est la même à chaque
  dossier qui a un exercice — c'est exactement le cas où l'option C (l'ajouter au besoin initial) épargne un
  aller-retour. À trancher à la clôture de M4 sur les passages réels du lot 5.
- La fixture « données structurées » du contrôle de l'étude n'était pas du JSON valide : invisible tant que
  personne ne lisait le document ; M4 l'a refusée (panne nommée). Remplacée par la forme réelle.
- Le chef de dossier n'écrivait rien quand un pas suivi restait « en cours » (bon pour la collecte, muet
  pour une 2ᵉ vague de demandes) : `Resultat.nouveau` le dit. Un dossier terminé reprend désormais pour les
  pas nouveaux d'un parcours allongé (les trois dossiers réels repartiront donc pour les comptes au lot 5).
- La relecture humaine des comptes est débrayée tant qu'ils ne sont pas à l'écran (une relecture de ce
  qu'on ne voit pas n'en est pas une) ; à rétablir avec l'écran si vous voulez les valider.
- Le registre ne liste que les dépôts « récents » d'une société : remonter à cinq ans de rapports annuels
  pour une société très active est à vérifier au passage réel (lot 5).

**Décidé et construit au lot 5 (2026-12-05)** :
- **Ce qui se range** (décision de l'utilisateur, « versions + corrections ») : chaque établissement des
  comptes qui diffère du précédent est classé (ajout seul ; la dernière version fait foi ; les ratios ne sont
  jamais rangés, ils se recalculent sur la version relue) ; vos corrections de famille sont classées, la plus
  récente l'emporte, et une correction rétablit et classe aussitôt les comptes (gratuit). Les demandes faites
  ne sont pas dupliquées : elles sont déjà au journal du dossier (option C).
- La version classée se relit **égale** à l'objet établi (NVDA avec trois rapports : 204 Ko) : la forme suit
  les types du contrat, aucune liste de champs à tenir à jour.
- Le test négatif a trouvé du code mort (une branche de relecture jamais atteinte) et deux gardes trop lâches
  (une version « la première fait foi » invisible dans un scénario A → B → A ; une vue « en panne » sans
  comptes) : corrigés avant livraison.


**Passage réel (2026-12-05, contrat 2.5.1, déployé)** — les trois dossiers sont repartis seuls au déploiement :
- **C8 réel** : vague 1 (comptes intermédiaires + données détaillées des rapports depuis la clôture) lancée
  au 1ᵉʳ passage, collectée au 2ᵉ ; vague 2 (rapports annuels, NVDA depuis le 31/01/2021, RVMD depuis le
  31/12/2020) au 3ᵉ ; parcours terminés au 4ᵉ (SpaceX au 3ᵉ, sans vague 2). Coût déclaré : 0 $. Le registre a
  bien rendu cinq ans de rapports annuels (8 rapports NVDA). `controle_ancien_systeme.sh` (sans
  `--en-memoire`) : 57 fiches, 24 retrouvées, 2 écarts expliqués, **0 inexpliqué** ; dépôts non recollectés
  41 → 29, tous hors du périmètre des comptes (8-K, convocations, formulaires 4, commentaires du directeur
  financier, pages de visualisation, texte HTML d'un rapport dont M4 ne demande que les données structurées).
- **C2 réel** : bouclages NVDA 26/26, RVMD 20/20, SpaceX 2/2 ; chaque case dit son état et son origine.
  **C10 réel** : SpaceX traverse (un bilan, « sans exercice » nommé, 653 M de titres « à vérifier »).
- **C3** : outil neuf `tools/controle_comptes_ancien.sh` (le même document de données structurées passé à
  l'ancienne reconstitution, case par case ; chaque écart expliqué PAR LES MONTANTS : sur une ligne de titres
  par ce que M4 en dit, ailleurs comme contrepartie exacte d'un écart de titres du même bilan) : 736 cases
  identiques, 16 écarts expliqués, **0 inexpliqué** ; 43 + 14 cases d'un seul côté (lignes renommées entre
  gabarits, mêmes montants ; SpaceX sans exercice pour l'ancien code). Négatif
  `tools/negatif_controle_comptes_ancien.sh` 7/7 (une mutation sans sujet dans les données compte FAIL).
- **C9 bis réel** : NVDA retombe sur l'acceptation (12 886 courants, 22 251 + 4 840 non courants au
  25/01/2026 ; 3 387 au 26/01/2025, 381 nommés ; capital employé −39 977) — **après deux corrections**
  ci-dessous. **C12** : suite 7 423 assertions, seul rouge connu.
- **Trouvé au passage réel, corrigé** : ① « le rapport le plus récent fait foi » lisait le bilan de fin
  d'exercice dans le trimestriel d'août, qui ne le reprend qu'en comparatif, sans l'emplacement de 22 251 M de
  titres (capital employé surévalué de 27 Md$) ; « celui que le bilan clôt » ne suffit pas non plus (le
  rapport annuel 2025 laisse 3 387 M sans emplacement que le suivant situe ; celui de 2023 ne dit rien de
  288 M que le suivant nomme — trouvé par C3). Règle 2.5.1 : fait foi le rapport qui **situe** le plus de
  titres, puis qui en **mentionne** le plus, puis que le bilan clôt, puis le plus récent (`check_comptes`
  128, négatif 83/83). ② Les comptes d'un dossier dont le pas est fait n'étaient **jamais refaits** : une
  règle corrigée ne touchait pas NVDA. Désormais refaits quand leur méthode change (contrat, référentiel,
  gabarit : `a_retablir`) — une règle corrigée monte la version du contrat (`check_comptes_classement` 40,
  négatif 28/28). Les demandes que ferait une telle réfection ne relancent pas un dossier terminé.
- **Option C, matière** : la vague 1 a été identique pour les trois dossiers et a coûté un passage
  d'attente chacun ; la vague 2 n'a concerné que les sociétés à cinq ans d'historique.

**Lecture de l'écran et décisions (2026-12-05)** :
- **C11 tenu** : l'utilisateur a lu la page des trois émetteurs — « ça me convient sur le fond ». La forme
  (rendre le parcours agréable) n'est pas une acceptation de M4 : elle relève du chantier « parcours
  d'investissement » (`07-avant-comite.md`).
- **Option C reportée, pas tranchée** (utilisateur : « reporter à plus tard en roadmap si on se rend compte
  que c'est à traiter ») : la règle de M4 (vague 1 demandée au 1ᵉʳ passage) reste la seule voie ; enjeu
  mesuré : un passage d'attente par dossier, 0 $. Déclencheur de réouverture : `07-avant-comite.md`.

**Acceptation (2026-12-05)** : **M4 accepté** par l'utilisateur (« ok pour M4 »). **Relecture humaine des
comptes laissée débrayée** (utilisateur : « continuons à M5 sans arrêt de validation humain ») —
`etude/referentiel.json`, `lecture_humaine.comptes: false` ; la règle simple de la charte (lecture humaine
tant que le taux d'erreur n'est pas mesuré) est ici remplacée par les contrôles en réel C2 (bouclages) et
C3 (ancien système, 0 inexpliqué). **Suppression de l'ancien code remplacé** (charte : le jour de
l'acceptation) : rien à supprimer ce jour — tout ce que M4 remplace a encore un lecteur dans l'ancien
enchaînement (constaté par grep : `financials_feed` est lu par la route POST de `knowledge_v2`,
`tools/rejeu_producteurs.py` et ses contrôles ; `socle_comptes_emetteurs.yaml` par `socle_comptes.py`,
22 importeurs). Il part avec l'ancien enchaînement.
