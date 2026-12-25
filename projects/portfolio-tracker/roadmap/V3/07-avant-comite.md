---
id: plan-avant-comite
status: plan-d-action-2026-11-13 — CONFIRMÉ par l'utilisateur le 2026-11-13 (ordre M0-M11, kit de spécialité, contradicteur après le premier comité)
created: 2026-10-16
updated: 2026-11-13 (réécrit après les arbitrages de l'évaluation d'architecture : reconstruction module par module)
project: portfolio-tracker
role: >
  LE plan d'action jusqu'au premier passage de NVDA en comité. Une seule version : ce fichier.
  Il remplace le plan du 2026-10-21 (tâches A1-F2 et leur journal), archivé tel quel dans
  `roadmap/archive/V3-07-avant-comite-plan-2026-10-21.md`. Les arbitrages qui le fondent :
  `EVALUATION-ARCHITECTURE-2026-11-13.md`, section « Arbitrages rendus ».
---

# Avant le comité — plan d'action

## Cible et méthode

**Cible inchangée** : premier passage de NVDA en comité, dossier complet, décision au procès-verbal.
RVMD reste le témoin (carte et squelette), sans viser son comité.

**Méthode changée** (arbitrage du 2026-11-13) : on ne finit plus l'ancien enchaînement, on **reconstruit
module par module sur une base propre**. Un module marche — seul, sur NVDA et sur RVMD — avant qu'on
ouvre le suivant. Le code existant est une carrière : on y reprend ce qui tient dans le contrat du
module, on laisse le reste, et ce qu'un module remplace est supprimé le jour où ce module est accepté.

*Ce que ferait un vrai fonds* : on ne recrute pas le modélisateur avant que la documentation sache
fournir un rapport annuel fiable ; chaque poste est rodé avant qu'un autre s'appuie sur lui.

## La charte d'un module (vaut pour tous)

1. Il **possède ses tables** ; personne d'autre ne les lit.
2. Il rend **un seul objet de sortie**, versionné, lu par une seule fonction. Un contrôle refuse tout
   autre accès (et vire au rouge quand on le casse).
3. Il se livre **avec son écran** : on voit ce qu'il produit.
4. Il se teste **seul**, sur une société fictive et des modèles simulés, sans dépense.
5. Rien de propre à une société, à un pays ou à une place de cotation n'est écrit dans son code :
   c'est une donnée des référentiels (principe 4 ; entreprises de l'UE et non coté à venir).
6. Son **acceptation est écrite avant** sa construction, et passée sur NVDA **et** RVMD.
7. Il s'ouvre par un **tri** de l'ancien code et des données déjà en base : repris tel quel / repris
   derrière le contrat / laissé. Les pièces déjà collectées se gardent si elles satisfont le contrat ;
   les réponses des anciens chapitres ne sont pas reprises (elles servent de contrôle, gratuitement).
8. Il déclare son pas au chef de dossier et **compte ce qu'il dépense** (modèles ET recherches web).

Tant que le taux d'erreur d'un module n'est pas mesuré, sa sortie est **lue par un humain** avant que le
suivant s'en serve (interrupteur par module, levé un à un — principe 3 : la lecture humaine est la
règle simple, l'automatisation son raffinement).

## Les modules, dans l'ordre

| # | Module | Rend | Acceptation (résumé) | Dépense |
|---|---|---|---|---|
| M0 ✅ | **Fondations** (accepté hors ligne le 2026-11-13, voir journal) | Documents de cadre à jour (une constitution, un schéma des blocs, une seule ligne de base de la suite) ; documents inutiles supprimés ou archivés ; charte et garde des accès entre modules ; squelette du chef de dossier (état → pas suivant, pause tous les 1 $) ; NASDAQ sorti du chantier | Aucun document ne décrit un mécanisme supprimé ; le contrôle d'accès rougit sur un accès interdit ; le chef de dossier conduit une société fictive à travers des modules simulés et s'arrête à 1 $ | 0 |
| M1 ✅ | **Fiche de l'émetteur et sources** (accepté sur le VPS le 2026-11-16, sauf les gestes d'écriture à l'écran, laissés à l'utilisateur : `M1-fiche-emetteur.md`) | Identité maison (numéro SEC facultatif), où la société publie, sa spécialité ; registre des sources : le système évalue et admet, chaque admission datée et motivée, vous suivez et corrigez | Ajouter un titre ne modifie aucun fichier de code ; une société sans numéro SEC a une fiche valide ; une source révoquée signale les pièces qui s'y appuient | 0 |
| M2 ✅ | **Collecte de sources** (accepté le 2026-11-28 ; l'évaluation réelle d'une source, B6, est reportée à M6 : `roadmap/archive/V3-M2-collecte-sources.md`) | À une demande (quoi, pour qui, depuis quand) : des documents bruts avec leur origine, ou « source indisponible » nommée. Adaptateurs : dépôts SEC, site de l'émetteur, web. Prévus, interface écrite : documents fournis, autre régulateur. **Arbitrés le 2026-11-14** : une source inconnue rencontrée part à l'évaluateur de sources (la porte de M1 est construite : #145) ; la collecte est un travail suivi par le chef de dossier, et le dossier avance à côté (#146) | Le cœur ne nomme aucun formulaire ; la société fictive sans numéro SEC traverse sans plantage | faible |
| M3 ✅ | **Base de connaissance** (acceptée le 2026-11-28 ; pièces réelles à l'écran reportées au premier module qui cite : `roadmap/archive/V3-M3-base-connaissance.md`) | Pièces datées, à extraits vérifiés, jamais modifiées | Chaque pièce se cite par sa ligne ; rien n'y entre sans origine | 0 |
| M4 ✅ | **Comptes et segments** (accepté le 2026-12-05, sans relecture humaine ; option C reportée : `roadmap/archive/V3-M4-comptes-segments.md`) | Comptes reconstitués, ratios maison, ventilation, périmètre, par famille de comptes | Les comptes de NVDA et RVMD bouclent avec les totaux publiés ; deux découpages superposés (Apple, cas fictif) sont séparés ; **ses demandes au fil du dossier sont collectées et contrôlées par l'ancien système** (suite de B13, ci-dessous) | 0 |
| M5 ✅ | **Filtres** (accepté le 2026-12-12 : `roadmap/archive/V3-M5-filtres.md`) | Alertes motivées au gérant (dette, autonomie, clauses, qui décide, hors compétence) ; jamais d'arrêt automatique | Sur RVMD l'autonomie de trésorerie est signalée avec sa pièce | faible |
| M6 | **Carte des sources de profit** (ouvert le 2026-12-12 : `M6-carte-sources-profit.md`) | Inventaire élément × marché, classé, contrôlé contre les listes de l'émetteur ; débats de la thèse proposés, que vous complétez et validez en un lot | Chaque élément listé par l'émetteur est dans la carte **à chaque passage** ; deux passages donnent la même carte ; le relecteur retrouve les erreurs connues (étalons) | **première mesure payante** |
| M7 | **Modèle de l'entreprise** (ouvert le 2026-12-19 : `M7-modele-entreprise.md`) | Classeur : une ligne par source de profit, ses moteurs, cellules avec origine ; liste des cellules vides. Squelette construit par le code | Le total des lignes de la première année égale le chiffre d'affaires publié | 0 |
| M8 | **L'enquête** (ex « recherche ciblée ») | Pour chaque ligne du classeur : le chiffre d'affaires de cinq ans avec son calcul, ses faits et ses jugements ; les coûts et leur niveau normal ; effort selon le poids et les débats | Aucune cellule de poids sans pièce ; petites lignes sur leur tendance tant que leur somme reste sous 10 % | payant |
| M9 | **Jugements** (spécifié le 2026-12-24 : `M9-jugements.md`) | Pour chaque jugement : l'hypothèse qu'il déplace, le sens, la pièce | Chaque jugement nomme une cellule du classeur | payant |
| M10 | **Valorisation** | Valeur centrale, fourchette, ce que le prix suppose, marge de sécurité au cours daté | Changer une hypothèse recalcule sans appel de modèle | 0 |
| M11 | **Mémo et comité** (construit le 2026-12-25 : `M11-memo-decision.md`) | Mémo organisé autour de la thèse et des débats ; **décision du comité** au procès-verbal : décision, conviction, fourchette signée, marge de sécurité, conditions, indicateurs de suivi, date de revue | La décision NVDA se lit sans ouvrir aucune table de l'ancien système ; le comité ne voit que les exceptions | 0 |

Deux fonctions **transverses** grandissent avec les modules :

- **Chef de dossier** (automate sans modèle de langage, squelette en M0) : chaque module accepté lui
  ajoute un pas. Il avance seul jusqu'à « prêt pour le comité », ne s'arrête que pour un acte qui vous
  revient, et **fait une pause tous les 1 $ consommés sur un dossier, avec une estimation du coût
  restant jusqu'au comité**. On ne plafonne pas la qualité : on mesure le coût, et vous décidez.
- **Mesure de la qualité** (à partir de M6, premier module qui produit du sens) : dossiers étalons que
  vous relisez une fois (carte + une douzaine de réponses, NVDA et RVMD) ; relecteur indépendant (ne
  voit que la réponse et ses pièces) ; deux passages comparés. Le relecteur signale, il ne bloque pas.

**Spécialité** (ajout issu de la vérification « comme un fonds », confirmé le 2026-11-13) : un fonds a des
analystes par secteur, chacun avec ses sources, ses indicateurs et ses gabarits de modèle. Ici, UN
analyste générique reçoit un **kit de spécialité** tenu en donnée dans les référentiels (sources du
secteur, famille de comptes, moteurs types, questions propres, étalons). Ajouter un secteur — ou l'UE,
ou le non coté — ajoute un kit et un adaptateur, sans toucher aux modules. **Une entreprise sans kit
suit le parcours généraliste, qui doit rester assez souple pour bien l'analyser** : le kit affine, il
n'est jamais une condition d'entrée (acceptation de chaque module : il passe aussi SANS kit).

## Après le premier comité (prévu, non construit)

Sélection des titres : **c'est vous qui dites quoi analyser** ; un module de sélection pourra venir
plus tard · suivi d'une position (ce qu'un fait nouveau rouvre) · construction de portefeuille (lit la décision du
comité et elle seule) · contradicteur avant comité (défend la thèse inverse — confirmé : après le
premier comité) · sélection de titres à l'entrée (le sous-projet NASDAQ pourra en devenir une partie) · scénarios et probabilités (préalable au
comité de RVMD) · famille de comptes bancaire, puis **des grilles pour de nombreux secteurs** une fois le fonctionnement validé de bout en bout (orientation du 2026-12-06 : un système le plus autonome possible ; un secteur sans grille est « hors compétence », M5) · émetteurs de l'UE · non coté (documents fournis et/ou
web : les deux cas arriveront) · MSFT de zéro, banc de dix entreprises.

## Le parcours d'investissement à l'écran (orientation du 2026-12-05)

Chaque module garde son **écran de vérification** (charte, point 3) : fonctionnel, sans soin d'ergonomie —
c'est l'outil d'acceptation, pas le produit. Le **parcours d'investissement** (enchaîner les écrans pour
qu'un utilisateur passe agréablement du titre au comité) est un chantier à part, construit **quand le
backend sera pleinement fonctionnel**, pour ne rien jeter si un contrat de module change (utilisateur,
2026-12-05, après lecture de l'écran M4). Garde-fou : le parcours se décrit **sur papier** (quelles
questions l'utilisateur se pose, dans quel ordre, ce qu'il doit voir pour décider) avant M11, pour que les
contrats des modules exposent ce dont il aura besoin — l'écrire ne coûte rien et ne jette rien. **À trancher à
ce moment** (M5, question 2, 2026-12-06) : le dossier attend-il un « go » du gérant avant la première dépense
quand un filtre alerte ? Pendant la construction : non, les alertes s'affichent seulement.

## Ce qui ne change pas

La liste « Ce qui est fermé » de la reprise ; DeepInfra comme fournisseur unique (le modèle de chaque
rôle devient une donnée, et un changement de modèle rejoue les étalons) ; aucune mesure payante avant
M6 — la carte se mesurera quand sa collecte sera enregistrée sous le nouveau contrat, pour ne jamais
avoir à refaire une recherche complète.

## À l'ouverture de M4 (reporté de M2 et M3 le 2026-11-22)

**Suite de B13 — ligne d'acceptation de M4** (arbitrage du 2026-11-22, options A + B) : quand M4, en
travaillant sur NVDA et RVMD, demande ce qui lui manque (comptes intermédiaires depuis la clôture,
annonces importantes, exercices antérieurs), sa demande devient une collecte suivie par le chef de
dossier (M3 §2, 1 bis), et les fiches de l'ancien système qui citent les dépôts ainsi collectés sont
retrouvées par `tools/controle_ancien_systeme.sh` **sans `--en-memoire`** ; chaque écart listé et
expliqué. Ligne de base du 2026-11-22 : 41 fiches sur des dépôts non demandés (NVDA 21, RVMD 20 : 10-Q,
8-K, procurations, commentaire du directeur financier, formulaires 4). Une fiche qui cite un dépôt que
M4 n'a pas eu besoin de demander (exemple : un 10-K RVMD de 2021) reste « non demandé » : c'est un écart
expliqué, pas un manque — c'est M4 qui dit jusqu'où remonter, pas l'ancien système.

**Option C — REPORTÉE le 2026-12-05** (utilisateur : à rouvrir si l'on constate qu'elle est à traiter).
**Matière** (passage réel M4, 2026-12-05) : la vague 1 (intermédiaires + données détaillées depuis la
clôture) a été identique pour NVDA, RVMD et SpaceX et a coûté un passage d'attente à chacun, 0 $ ; la
vague 2 ne concerne que les sociétés à cinq ans d'historique. Recommandation déposée si on la rouvre :
vague 1 seule au besoin initial (donnée), vague 2 à la demande, règle de M4 gardée en filet. **Déclencheur
de réouverture** : l'attente d'un passage devient sensible (plusieurs dossiers ouverts à la fois, ou un
passage qui n'est plus quasi immédiat), ou un module en aval (M5, M6) a besoin des douze derniers mois dès
le premier passage. Énoncé d'origine ci-dessous.

**Option C gardée en réserve — changer l'amont de la collecte.** Un vrai fonds n'initie pas un
dossier sur le seul rapport annuel : il y ajoute d'emblée les trimestres publiés depuis la clôture (les
« douze derniers mois ») et les annonces importantes. L'arbitrage du 2026-11-21 (initialiser = le
dernier rapport annuel, le reste demandé au fil du dossier) est retenu. **Si, en construisant M4, on
constate que sa première demande est presque toujours la même** (les trimestriels depuis la clôture,
dès le premier passage), il sera plus efficace d'élargir le besoin initial déclaré dans
`referentiel.json` du module `comptes` plutôt que de payer un aller-retour par dossier. C'est une
modification de donnée, pas de code (M3 §2, point 1) : le chef de dossier, la collecte et la lecture
ne changent pas. Point de décision : à la clôture de M4, regarder sur NVDA, RVMD et SpaceX ce que M4 a
demandé et quand ; décision à l'utilisateur. Le tri des « annonces importantes » (lesquelles des 8-K)
reste un jugement : s'il entre dans le besoin initial, il se fait par catégorie déclarée au registre,
jamais par un modèle.

## À l'ouverture de M6 (reporté de M2 le 2026-11-28)

**B6 de M2 — ligne d'acceptation de M6** (arbitrage de l'utilisateur, 2026-11-28) : M6 est le premier
module qui demande du web. Quand sa collecte rencontre une source inconnue, celle-ci part à
l'évaluateur (rôle distinct de celui qui collecte) ; constat réel : **au moins une évaluation rangée au
journal des sources** (trois publications complètes lues ou échec nommé, note sur la grille, admise au
seuil ou en suspens dessous, motif), dépense déclarée au chef de dossier, et la collecte a rendu ses
autres documents sans attendre le verdict. Acquis avant : société fictive (`check_recueil_evaluateur`),
essais réels en mémoire sans écriture au journal (Reuters admise, MarketBeat en suspens ; reprise sous
licence reconnue chez marketscreener.com) — `roadmap/archive/V3-M2-collecte-sources.md` §5, §7, §8.

**K12 et K14 de M3 — pièces réelles à l'écran, À FAIRE** (arbitrage de l'utilisateur, 2026-11-28 : M3
accepté sans elles, « bien noter qu'il faut le faire plus tard ») : le premier module qui cite une pièce
(M6 ici, ou le lot de ressaisie des comptes en texte de M4, question 3a, s'il vient avant — la ligne
part alors dans son dossier) prouve sur un vrai dossier que l'écran de l'étude montre ses pièces :
extrait, lignes surlignées dans le document, période, ce que vaut la source aujourd'hui. 0 pièce en
production au 2026-11-28. **En partie soldé par M5 (accepté le 2026-12-12)** : l'écran des filtres montre
l'extrait cité mot pour mot, ses lignes, sa date et la période, sur NVDA, RVMD, SpaceX ; **restent** les lignes
surlignées DANS le document et ce que vaut la source aujourd'hui — ligne d'acceptation de M6.

## Dettes reprises de l'ancien plan

Elles sont rattachées au module qui les soldera, au moment de son tri : question 3 de l'arbre mal posée
et recouvrement clients × produit (M6) ; deux découpages superposés (M4) ; cours au moment des rachats,
chiffre relevé sans garde, datation d'une note de synthèse (M8-M9) ; passage au standard des anciennes
réponses : **sans objet** (elles ne sont pas reprises). Détail : plan archivé, sections C et « Dettes ».

## Journal

| Date | Module | Action | Preuve |
|---|---|---|---|
| 2026-11-13 | — | Arbitrages de l'évaluation consignés (26 commentaires du doc) ; plan réécrit par modules ; ancien plan archivé | `EVALUATION-ARCHITECTURE-2026-11-13.md` § Arbitrages rendus |
| 2026-11-13 | — | Confirmations de l'utilisateur (ordre M0-M11, kit de spécialité avec parcours généraliste sans kit, contradicteur après le comité, sélection des titres par l'utilisateur) | commentaires du doc, 21 h 04 ; `EVALUATION-…md` § Arbitrages rendus |
| 2026-11-13 | M0 | Chef de dossier : société fictive conduite de « titre entré » à la fin, arrêt aux deux actes déclarés, pause à 1 $ avec coût restant | `check_chef_de_dossier.py` 68/0 ; `negatif_chef_de_dossier.sh` 14/14 (hôte) |
| 2026-11-13 | M0 | Charte et garde des accès entre modules (`app/modules/registre.py`) | `check_charte_modules.py` 16/0 ; `negatif_charte_modules.sh` 27 mutations détectées, 7 cas permis verts (hôte) |
| 2026-11-13 | M0 | Documents de cadre : constitution réécrite, schéma des blocs, 12 documents archivés, ligne de base unique, NASDAQ sorti | `check_architecture.py` vert (hôte) |
| 2026-11-13 | M1 | Tri de l'ancien code et acceptation écrite AVANT la construction (15 lignes) | `M1-fiche-emetteur.md`, commit `599ac31` |
| 2026-11-13 | M1 | Module construit : fiche, journal des sources (admettre, révoquer), qualification, signalement des pièces, pas au chef de dossier ; écran ; migration 063 ; reprise des données de l'ancien code | `check_emetteurs.py` 99/0, `negatif_emetteurs.sh` 27/27 (hôte) ; `check_emetteurs_persist.py` 48/0 et `negatif_emetteurs_persist.sh` 6/6 + 14/14 (PostgreSQL 16 local) ; `check_emetteurs_api.py` 37/0 ; `check_emetteurs_reprise.py` 11/0 |
| 2026-11-14 | M0 | Pas en cours et parallélisme : ce qui ne dépend pas d'une collecte avance, ce qui en dépend l'attend ; l'arrêt énumère toutes les attentes (contrat 1.1.0, #146) | `check_chef_de_dossier.py` 100/0, `negatif_chef_de_dossier.sh` 25/25 (hôte) |
| 2026-11-14 | M1 | Sources inconnues : note calculée sur la grille de l'évaluateur, admise au seuil, en suspens dessous, arbitrage à l'écran (contrat 1.1.0, migration 063 complétée, #145) | `check_emetteurs.py` 136/0, `negatif_emetteurs.sh` 49/49 (hôte) ; `check_emetteurs_persist.py` 58/0, `negatif_emetteurs_persist.sh` 7/7 + 16/16 (PostgreSQL 16 local) |
| 2026-11-13 | M0 | Rangement en base de l'état d'un dossier (table `chef_etats`, refus de deux écritures concurrentes) | `check_emetteurs_persist.py` [B5]-[B6] (local) |
| 2026-11-16 | M0, M1 | Sur le VPS : suite de référence et négatifs (chef de dossier 25/25, charte 27/27, architecture 6/6 — première exécution —, émetteurs 49/49, API 8/8) ; migration 063 appliquée ; reprise relue (MSFT : deuxième lieu `microsoft.com/en-us/investor`) et importée, 8 pages investisseurs admises | `check_emetteurs_persist.py` 58/0 sur la vraie base, `negatif_emetteurs_persist.sh` 7/7 + 16/16 |
| 2026-11-16 | M1 | A14 : 0 écart de niveau entre l'ancien code et la fiche (NVDA 161 couples, RVMD 168, MSFT 23) ; comparateur éprouvé (fiche MSFT sur pièces NVDA : 5 écarts) | `tools/emetteurs.sh comparer` (retiré à A15 avec son témoin) |
| 2026-11-16 | M1 | A13 : déployé ; API et écrans vérifiés en production ; motif des actes sur sa propre ligne | captures `/v2/emetteurs`, `/v2/emetteurs/RVMD` ; gestes d'écriture laissés à l'utilisateur (registre indélébile) |
| 2026-11-16 | M1 | A15 : l'ancien code lit la fiche (`knowledge/fiche_emetteur.py`, seul lecteur) ; listes de domaines de `websearch`, `source_registry` et le contrôle provisoire de reprise supprimés ; 0 écart de `source_type` sur 4 815 comparaisons réelles avant bascule ; sans fiche, rien n'est admis | `check_fiche_lue.py` 180/0, `negatif_fiche_lue.sh` 9/9 ; `negatif_search_worker.sh` 51/51, `negatif_garde_guichet.sh` 9/9 ; suite 6 625, rouge unique `check_signature_modele_persist` (données de l'ancien enchaînement, hors M1) |
| 2026-11-16 | M1 | Premier geste d'écriture joué en production par l'utilisateur : fiche SpaceX établie à l'écran (révision 1, minimale) | `emetteurs_fiches` id 110 |
| 2026-11-16 | M2 | Ouvert : tri de l'ancien code et acceptation écrite AVANT la construction (B1-B14) ; SpaceX (introduite en juin 2026, aucun rapport annuel) proposée comme troisième cas | `roadmap/archive/V3-M2-collecte-sources.md` |
| 2026-11-16 | M2 | Construit hors ligne : module `recueil` (B1-B11 sur société fictive, 63/0, négatif 43/43) ; passage à blanc réel SpaceX (identité complétée, prospectus rendu) ; restent base, évaluateur et moteur réels, déclencheur, écran, lignes « réel » | `roadmap/archive/V3-M2-collecte-sources.md` §5 |
| 2026-11-21 | M3 | Déclencheur (`etude`) et besoins (`comptes`) construits hors ligne : mettre à l'étude, passage (relever, lire, avancer et ranger ensemble), rien de payant en pause, un seul arrêt (validation de la collecte) ; le chef de dossier expose ses gestes par son contrat et accepte un interrupteur de relecture par pas | `check_etude.py` 39/0, `negatif_etude.sh` 31/31 ; chef 108/0 et 27/27 (hôte) |
| 2026-11-22 | M2, M4 | B13 reformulée (besoin initial seul : annuel + données structurées), constatée sur les dossiers réels ; la suite (intermédiaires, annonces) devient une ligne d'acceptation de M4 ; option C (élargir le besoin initial) gardée en réserve, décidée à la clôture de M4 | `controle_ancien_systeme.sh` sans `--en-memoire` : 14 fiches → 12 retrouvées, 2 expliquées, 0 inexpliquée ; § « À l'ouverture de M4 » |
| 2026-11-28 | M2, M6 | **M2 accepté** par l'utilisateur ; B6 réelle (évaluation d'une source rencontrée par une vraie collecte web, payante) reportée à M6, premier module qui demande du web | lignes « réel » B3, B10, B12, B13, B14 du 2026-11-22 (commit `cbef274`) ; § « À l'ouverture de M6 » |
| 2026-11-28 | M3 | **M3 accepté** par l'utilisateur ; l'affichage de pièces réelles à l'écran (K12, K14) reporté au premier module qui cite — à faire plus tard | relecture 1.2.0 des 6 documents constatée en production ; 0 pièce ; § « À l'ouverture de M6 » |
| 2026-11-28 | M4 | Ouvert : tri de l'ancien code comptable et acceptation écrite AVANT la construction (C1-C12) ; trois questions tranchées le même jour : famille déterminée par le système depuis les comptes publiés ; règle générale pour les titres de participation (seule l'exception RVMD reste) ; données structurées seulement (SpaceX : son trimestre, le manque nommé) | `M4-comptes-segments.md` |
| 2026-12-05 | M4 | Lot 5 passé en réel (contrat 2.5.1) ; **C11 tenu** (lecture de l'écran par l'utilisateur, fond validé) ; option C reportée avec déclencheur ; ergonomie renvoyée au chantier « parcours d'investissement », après le backend | `roadmap/archive/V3-M4-comptes-segments.md` § « Lecture de l'écran et décisions » |
| 2026-12-05 | M4 | **M4 accepté** par l'utilisateur ; relecture humaine des comptes laissée débrayée (M5 s'ouvre sans arrêt de validation) ; rien de l'ancien code à supprimer ce jour (tout a encore un lecteur dans l'ancien enchaînement) | `roadmap/archive/V3-M4-comptes-segments.md` § « Acceptation » |
| 2026-12-06 | M5 | Ouvert : tri (rien de l'ancien code n'est un filtre ; règles de `qf_7` reprises en idée, anciennes réponses `qf_4/qf_7/qf_8/ma_6` en contrôle gratuit) et acceptation écrite AVANT la construction (F1-F12) ; mesure réelle : RVMD ~30 mois sur le constaté, ~20 sur la prévision de la direction ; quatre questions tranchées le même jour (1a lecture par un modèle dès M5 — K12/K14 soldés en M5 ; 2b pas d'attente pendant la construction, à rouvrir au parcours ; 3a seuils 12/24 mois + accélération 30 % ; 4a famille sans grille + exclusions) | `roadmap/archive/V3-M5-filtres.md` |
| 2026-12-12 | M5 | **M5 accepté** par l'utilisateur (F1-F12) ; seuils de la dette et niveaux des natures lues confirmés tels que construits ; interrupteur `relire_dossier_termine` à allumer en production ; rien de l'ancien code à supprimer | `roadmap/archive/V3-M5-filtres.md` § « Acceptation » |

**Réserve sur M1** (2026-11-16) : les gestes d'écriture de l'écran (admettre, révoquer, corriger une
fiche) n'ont pas été joués en production — le registre est indélébile ; ils sont prouvés par
`check_emetteurs_api.py` et attendent une vraie décision de l'utilisateur.

**Réserve sur M0** : levée le 2026-11-16 (suite et négatifs rejoués sur le VPS).
| 2026-12-12 | M6 | Ouvert : tri (inventaire d'octobre repris derrière le contrat, entrée M3 ; arbre en cinq questions repris en idée, question 3 corrigée sur élément × marché ; architecte laissé pour M7 ; `me_7` et inventaires du 24/10 en contrôle gratuit) et acceptation écrite AVANT la construction (G1-G14, dont B6 et K12/K14 restants) ; mesure gratuite : listes de l'émetteur présentes aux rapports annuels, faits récents seulement aux communiqués ; quatre questions posées | `M6-carte-sources-profit.md` |
| 2026-12-12 | M6 | Questions tranchées par l'utilisateur : 1a (une ligne par marché à estimer), 2a (lignes propres identiques d'un passage à l'autre), 3a (arrêt de relecture en interrupteur ; cible : autonomie sans arrêt), 4a (présentation aux investisseurs + page des programmes ; première mesure ≤ 1 $) | `M6-carte-sources-profit.md` § Réponses |
| 2026-12-12 | M6 | Lot 1 construit hors ligne : relevé de la carte (deux lectures distinctes, citations M3, fusion des doublons, au plus un segment par axe), exhaustivité contre segments publiés et énumérations ; recherche par proximité remontée chez M3 (contrat 1.1.0), lue par M5 par contrat ; une casse de M5 vue par la seule suite complète (fonction déplacée lue par `filtres/dossier.py`) corrigée | `check_carte` 35/0, `negatif_carte` 27/27, `negatif_filtres_lecture` 31/31 ; suite 7 764, seul rouge connu |
| 2026-12-19 | M7 | Ouvert : tri (catalogue de variables et contrôles d'octobre repris derrière le contrat ; architecte laissé, la carte validée le remplace) ; mesure gratuite (NVDA : nouveau découpage publié seulement sur six mois ; RVMD : une seule ligne vendue porte 197,6 M$ ; SpaceX : aucun compte de résultat en M4) ; acceptation H1-H13 écrite avant la construction ; quatre questions posées | `M7-modele-entreprise.md` |
