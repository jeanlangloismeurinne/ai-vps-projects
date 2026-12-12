---
id: m5-filtres
status: ACCEPTÉ le 2026-12-12 par l'utilisateur (F1-F12 tenus ; seuils de la dette et niveaux des natures lues confirmés tels que construits ; interrupteur relire_dossier_termine coupé en développement, à allumer en production) — archivé
created: 2026-12-06
project: portfolio-tracker
role: >
  Le dossier d'ouverture du module M5 « Filtres » : le tri de l'ancien code, puis l'acceptation, écrite
  AVANT la construction (charte, points 6 et 7). Part dans `roadmap/archive/` le jour où M5 est accepté.
---

# M5 — Filtres

*Ce que ferait un vrai fonds* : avant de mettre un analyste des semaines sur un dossier, le gérant passe
une **demi-heure de tri** : la société peut-elle tenir sans lever d'argent ? doit-elle plus qu'elle ne peut
rembourser ? ses prêteurs lui lient-ils les mains ? qui décide vraiment, et le conseil peut-il dire non ?
est-ce un métier que nous savons juger ? Chaque réponse inquiétante est **notée avec sa pièce** (la ligne du
bilan, la phrase du rapport) et remontée au gérant, qui décide de continuer ou d'arrêter. Le tri ne tue
jamais un dossier tout seul : un fonds concentré a souvent ses meilleures idées là où un filtre automatique
aurait dit non (arbitrage du 2026-11-13, `EVALUATION-ARCHITECTURE-2026-11-13.md`).

## 0. Ce que M5 rend

Pour chaque émetteur, **un seul objet** (contrat `filtres`, version 1) :

- **Cinq filtres**, chacun avec : son **niveau** (`rien_a_signaler`, `a_surveiller`, `alerte`), ou
  `non_examine` avec sa raison (manque nommé, famille sans grille, lecture non faite) ; sa **mesure**
  (le chiffre et son calcul) ; ses **pièces** (cases des comptes de M4 avec leur origine, et — selon la
  question 1 — les lignes de document citées par M3) ; son **motif** en une phrase de gérant.
  1. **Autonomie** — combien de mois la société tient sans lever d'argent.
  2. **Dette** — ce qu'elle doit, ce qui tombe dans l'année, avec quoi en face.
  3. **Clauses des prêteurs** — des engagements qui contraignent l'exploitation.
  4. **Qui décide** — actionnaire de contrôle, actions à droits de vote multiples, conseil.
  5. **Hors compétence** — un métier que le fonds ne sait pas juger.
- **Le geste du gérant** : « continuer » ou « arrêter », daté, motivé, jamais pris par le système
  (question 2 pour le moment où il est demandé).
- Les **seuils** sont des paramètres du fonds (référentiel), versionnés ; l'empreinte de l'objet porte
  leur version : changer un seuil se voit.

M5 **ne juge pas la société** : il dit ce qui mérite l'attention du gérant avant la dépense. Il ne bloque
rien ; il ne note rien ; il n'additionne pas les filtres en un score.

## 1. Le tri (charte, point 7)

Inventaire du 2026-12-06 (code et base relus en lecture seule). Rien dans l'ancien code n'est un « filtre »
au sens de M5 : l'ancien système posait ces questions dans ses **chapitres** (cadre « qualité financière »
et « direction »), répondus par un modèle, et avait une **porte de complétude** (« prêt à analyser »).

| Ce que l'ancien système contient | Où | Décision |
|---|---|---|
| Les questions « combien de temps sans le marché ? » (`qf_7`), « combien doit-elle ? » (`qf_4`), « les clauses contraignent-elles ? » (`qf_8`), « qui décide vraiment ? » (`ma_6`) : énoncé, ingrédients, chiffres clés, trois niveaux (`autonomie_longue / limitee / critique`) | `frameworks/frameworks.yaml` | **Repris en idée** : les cinq filtres en sont l'héritage. Les **règles de calcul** de `qf_7` sont reprises dans le référentiel de M5 : trésorerie mobilisable = trésorerie + placements ; consommation constatée = − flux disponible sur douze mois ; **la plus prudente** du constaté et de la prévision de la direction (#105, arbitrage du 2026-09-30) ; « sans objet » pour une banque. Les questions elles-mêmes restent à l'ancien enchaînement. |
| Les réponses rédigées par un modèle sur NVDA et RVMD (`qf_4`, `qf_7`, `qf_8`, `ma_6`, octobre 2026) | table `framework_answers` | **Contrôle gratuit, non repris** (charte 7) : chaque filtre de M5 est comparé à la réponse de l'ancien chapitre ; un désaccord est expliqué (voir F8). |
| L'analyste des chapitres, ses gardes et la mise en forme des chiffres | `agents/v2/analyste.py` et suivants | **Laissé** : M5 v1 calcule ; ce qui doit être lu passe par M3 (question 1). |
| La porte de complétude « prêt à analyser » (couvertures, plancher de fiabilité, verdict) | `contracts/readiness_report_schema.py`, `api/analysis_v2.py` | **Laissé** : ce n'est pas un filtre d'investissement mais une complétude d'information — dans la nouvelle architecture, ce rôle est tenu par les **manques nommés** de M4 et par le chef de dossier. |
| Le « score de préparation » de la liste de suivi (écart au cours d'entrée) | `api/watchlist.py`, `calendar/watchlist_monitor.py` | **Laissé** : il relève de la sélection et du portefeuille (« après le premier comité »). |
| Les types d'événement `financement` et `gouvernance` qui rouvrent ces questions | catalogue d'événements 1.7.0 | **Laissé pour M11 (suivi)** ; noté : un fait nouveau de ce type devra rouvrir le filtre correspondant. |
| La simulation d'un pas « filtres » au chef de dossier (dépense 0,05 $) | `checks/check_chef_de_dossier.py` | Déjà prévu en M0 ; le vrai pas le remplace. |

**Ce que M5 lit (par leur contrat, rien d'autre)** : les comptes classés de M4 (`contrat.lire_comptes_classes`
+ `contrat.ratios`) ; la fiche de M1 (spécialité) ; selon la question 1, la connaissance de M3 (lignes des
documents, recherche par les mots). Préfixe des tables : `filtres_` (aucun usage hors la simulation du chef
de dossier) ; migration 067.

## 2. Ce que les vrais dossiers montrent déjà (mesuré le 2026-12-06, gratuit)

Comptes classés de M4 (contrat 2.5.1), lus par la route de l'écran :

| | RVMD (bilan au 30/09/2026) | NVDA (bilan au 26/07/2026) |
|---|---|---|
| Trésorerie + placements | 616 + 3 035 = **3 651 M$** | 22 443 + 34 143 = **56 586 M$** |
| Flux disponible, douze mois | **− 1 441 M$** (FY2024 − 568, FY2025 − 914 : **la consommation accélère**) | **+ 127 006 M$** |
| Autonomie sur le constaté | **≈ 30 mois** | sans objet (la société génère du cash) |
| Autonomie sur la prévision de la direction (ancien chapitre, juin 2026 : dépenses 2,1-2,2 Md$) | **≈ 20 mois** | — |
| Recours au marché sur douze mois | **1 651 M$ d'actions émises** | 789 M$ (plans salariés) |
| Dette financière | 488 M$ (convertibles) + 572 M$ (financement Royalty Pharma, exception de M4) + 151 M$ de baux | 33 366 M$, dont 1 000 M$ à moins d'un an |

Les anciens chapitres disaient : RVMD « autonomie longue » (calculée sur 2,2 Md$ de dépenses → ~21 mois,
pourtant classée « longue »), NVDA « autonomie longue » ; clauses : **aucun covenant financier** chez l'un
comme chez l'autre ; qui décide : NVDA « contre-pouvoir limité » (président-directeur général, pas de vote
cumulatif), RVMD « contre-pouvoir effectif ».

**Ce que ça dit pour l'acceptation** : sur le seul constaté, RVMD tient ~30 mois — avec un seuil d'alerte
à 24 mois, **rien ne serait signalé**. L'alerte RVMD naît de deux choses qu'un gérant regarde : la
**prévision de la direction** (~20 mois, la règle prudente #105), et **l'accélération** de la consommation
(+ 58 % en un an). La première est une phrase dans un document (question 1), la seconde se calcule. C'est
ce qui fixe les questions 1 et 3.

## 3. L'acceptation (charte, point 6) — écrite avant la construction

« Société fictive » : sans base, sans réseau, sans dépense ; « base » : base jetable ; « réel » : VPS.

| # | Acceptation | Preuve |
|---|---|---|
| F1 | **Le cœur ne nomme aucun concept comptable, société, secteur ni place** ; seuils, familles exclues, spécialités hors compétence et mots de recherche sont des paramètres du fonds (référentiel) ; changer un seuil change la version et l'empreinte. | garde des accès [C7] ; société fictive |
| F2 | **Autonomie** : trésorerie mobilisable rapportée à la consommation retenue (la plus prudente du constaté et de la prévision de la direction quand elle existe) ; l'accélération de la consommation est mesurée ; une société qui génère du cash est « rien à signaler » avec sa mesure ; un manque (pas de douze mois, comme SpaceX) donne `non_examine` avec le manque de M4, jamais un chiffre inventé ; une banque : sans objet, avec motif. | société fictive (5 cas) ; **réel** NVDA, RVMD, SpaceX |
| F3 | **Sur RVMD, l'autonomie de trésorerie est signalée avec sa pièce** (ligne d'acceptation du plan 07) : niveau au moins `a_surveiller`, les cases de M4 citées avec leur document et leur période, et — selon la question 1 — la phrase de la direction citée mot pour mot. | **réel** RVMD |
| F4 | **Dette** : dette financière, échéances à moins d'un an, trésorerie en face, dette nette rapportée au flux disponible ; les financements particuliers (exception RVMD de M4) comptés avec leur motif. | société fictive ; **réel** NVDA, RVMD |
| F5 | **Clauses** et **qui décide** : selon la question 1 — soit examinés avec leur pièce citée, soit `non_examine` avec la raison « lecture non faite », jamais « rien à signaler » sans lecture. | société fictive ; **réel** NVDA, RVMD |
| F6 | **Hors compétence** : une société dont la famille de comptes n'a pas de grille (une banque, fixture réelle JPM) ou dont la spécialité figure aux exclusions du fonds est signalée ; une société sans signe particulier ne l'est pas. | société fictive ; fixture JPM ; **réel** NVDA, RVMD, SpaceX |
| F7 | **Jamais d'arrêt automatique** : aucune alerte n'arrête ni ne suspend le dossier (question 2 → b) ; seul le geste du gérant « arrêter » (daté, motivé, auteur) l'arrête. | société fictive (chef de dossier) ; base |
| F8 | **Contrôle par l'ancien système** : chaque filtre NVDA et RVMD comparé à la réponse de l'ancien chapitre ; chaque désaccord expliqué (exemple attendu : RVMD « autonomie longue » ancien vs alerte M5). | **réel**, gratuit, lecture seule |
| F9 | **Un fait nouveau se voit** : de nouveaux comptes classés par M4 refont les filtres (nouvelle version classée, l'ancienne gardée) ; le dernier geste du gérant reste lisible avec la version qu'il a vue. | société fictive ; base |
| F10 | **L'écran** montre par émetteur les cinq filtres, leur niveau, leur mesure, leurs pièces, et le geste du gérant ; selon la question 1, les pièces réelles citées (extrait, lignes, période, ce que vaut la source) — **K12/K14 de M3**. | réel |
| F11 | **La dépense** (s'il y en a, question 1) est déclarée au chef de dossier ; elle reste sous 0,10 $ par dossier sur NVDA, RVMD, SpaceX. | réel |
| F12 | **Rien d'autre ne casse** : suite complète, seul rouge connu inchangé ; l'ancien enchaînement tourne tel quel. | réel |

## 4. Questions pour l'utilisateur

**Tranchées le 2026-12-06** (utilisateur : « ok pour 1a, 2b en phase de construction […], 3a, 4a ») :
- **1 → (a)** : lecture courte par un modèle dès M5 ; M5 devient le premier module qui cite — **K12/K14 de M3
  se soldent ici** (F10).
- **2 → (b) pendant la construction** : aucune attente, les alertes s'affichent. **À rouvrir** quand on
  concevra le parcours d'investissement à l'écran : basculer ou non sur un « go » du gérant avant la première
  dépense (plan 07, § parcours). F7 se lit donc « jamais d'attente » en v1 ; le geste « arrêter » reste.
- **3 → (a)** : alerte sous 12 mois, à surveiller de 12 à 24 mois (consommation la plus prudente), et à
  surveiller dès que la consommation a augmenté de plus de 30 % en un an.
- **4 → (a)** : hors compétence = famille de comptes sans grille, plus les spécialités que vous excluez (liste
  vide au départ). **Orientation** : une fois le fonctionnement validé de bout en bout, construire des grilles
  pour de nombreux secteurs, pour un système le plus autonome possible (plan 07, « après le premier comité »).

Énoncés d'origine :

1. **Les filtres qui se lisent dans un texte** (clauses des prêteurs, qui décide, prévision de dépenses de la
   direction). *Ce que ferait un vrai fonds* : l'analyste ouvre le rapport, trouve le paragraphe « liquidité »,
   la note sur la dette, la circulaire de l'assemblée, et cite la phrase. Le plan dit « aucune dépense avant
   M6 » mais prévoyait une dépense « faible » pour M5.
   - (a, recommandé) **Une lecture courte par un modèle, dès M5** : la recherche par les mots (gratuite) isole
     les quelques passages candidats dans les documents déjà collectés ; un modèle bon marché choisit la phrase
     et la qualifie ; la citation est vérifiée mot pour mot par M3 (rien d'inventé ne passe). Coût estimé :
     quelques centimes par dossier, déclarés au chef de dossier. Débrayable vers (b). Effet : M5 devient le
     **premier module qui cite** — l'affichage des pièces réelles (K12/K14 de M3, « à faire plus tard ») se
     solde ici plutôt qu'en M6.
   - (b) **M5 v1 sans lecture** : autonomie, dette et compétence calculées ; clauses et qui décide « non
     examinés — lecture non faite » ; l'autonomie de RVMD reposerait sur le seul constaté et l'accélération.
     La lecture viendrait avec M6.
2. **Quand le gérant voit-il les alertes ?** *Ce que ferait un vrai fonds* : le tri se fait avant d'engager
   l'analyste ; le gérant dit « on continue » ou « on arrête » avant les frais.
   - (a, recommandé) Le dossier avance seul tant que c'est gratuit ; **avant la première dépense de M6**, s'il y
     a au moins une alerte, il attend votre « continuer » (un clic, motivé) — sans alerte, il ne vous demande
     rien. Ce n'est pas un arrêt automatique : c'est un acte qui vous revient, déjà prévu par le chef de dossier.
   - (b) Jamais d'attente : les alertes s'affichent, vous arrêtez quand vous voulez ; le premier moment où
     vous les verrez sans aller les chercher est le comité.
3. **Les seuils de l'autonomie.** *Ce que ferait un vrai fonds* : sous un an, la levée est imminente et se fera
   à un prix imposé ; entre un et deux ans, elle est probable et pèse sur le cours ; au-delà, la société choisit
   son moment.
   - (a, recommandé) **Alerte sous 12 mois, à surveiller de 12 à 24 mois**, sur la consommation la plus prudente ;
     et **à surveiller aussi** quand la consommation a augmenté de plus de 30 % en un an, quel que soit le
     nombre de mois. RVMD : ~20 mois sur la prévision → à surveiller ; +58 % → à surveiller (deux motifs).
   - (b) Seuils plus larges (alerte sous 18 mois, à surveiller jusqu'à 36) : RVMD serait signalé même sans la
     prévision de la direction, mais plus de sociétés saines le seraient aussi.
   - Plus tard (kit de spécialité biotech) : l'autonomie rapportée au **prochain résultat clinique** — c'est la
     vraie question pour RVMD ; elle demande la carte (M6), donc pas en v1.
4. **« Hors compétence » : qui dit ce que le fonds sait juger ?** *Ce que ferait un vrai fonds* : le cercle de
   compétence est une liste écrite par l'équipe de gestion, courte, et relue chaque année.
   - (a, recommandé) Par défaut : hors compétence = **famille de comptes sans grille** (une banque, un assureur
     aujourd'hui) ; vous pouvez y ajouter des spécialités exclues (une liste de paramètres du fonds, vide au
     départ). NVDA, RVMD, SpaceX : rien à signaler.
   - (b) Une liste fermée de ce que le fonds sait juger ; tout le reste signalé.

## 5. Construction, lot par lot (proposé, ajusté après les réponses)

| Lot | Contenu | Acceptation | État |
|---|---|---|---|
| 1 | Contrat 1.0.0, référentiel (seuils, exclusions), autonomie, dette, hors compétence, calculés sur les comptes de M4 ; société fictive | F1, F2, F4, F6 (hors réel) | **construit hors ligne le 2026-12-06** : `check_filtres.py` 71 ok (fictif + fixtures réelles NVDA, RVMD, SpaceX copiées des versions classées en production, JPM), `negatif_filtres.sh` 31/31 ; charte 34 ok |
| 2 | Lecture des textes (si question 1 a) : passages candidats par la recherche de M3, choix et qualification par un modèle simulé dans les contrôles, citation vérifiée par M3 ; clauses, qui décide, prévision de la direction | F3 (fictif), F5 | **construit hors ligne le 2026-12-06** : `check_filtres_lecture.py` 61 ok (fictif + lectures réelles NVDA, RVMD, SpaceX copiées de la production), `negatif_filtres_lecture.sh` 25/25 ; lot 1 : 73 ok, 30/30 |
| 3 | Pas du chef de dossier, geste du gérant, attente avant la première dépense (selon question 2), versions et rangement en base (migration 067, préfixe `filtres_`) ; **besoins de collecte des filtres** (document de convocation, annonces importantes — constaté au lot 2) | F7, F9 | **3a construit hors ligne le 2026-12-11** (en mémoire : `check_filtres_dossier.py`, `negatif_filtres_dossier.sh`) ; **3b écrit** (migration 067, `depot_base.py`, `check_filtres_persist.py`) — à éprouver sur base jetable, puis appliquer |
| 4 | Écran, passage réel NVDA, RVMD, SpaceX, contrôle par l'ancien système, dépense mesurée | F3, F8, F10, F11, F12 | **fait le 2026-12-11** : 067 appliquée, lecteur réel branché, route + écran F10 déployés, passage réel, F8, F11, écran lu par l'utilisateur ; relecture d'acceptation (paramètres 1.3.0) |

**Constaté en construisant le lot 1 (2026-12-06)** :
- **RVMD réel, sans lecture** : 30 mois sur le constaté, mais **à surveiller** pour l'accélération (+58 % :
  1 441 M$ sur les douze mois au 30/09/2026 contre 914 M$ sur l'exercice 2025). Avec la prévision de la
  direction (2,2 Md$, lot 2) : 20 mois, à surveiller pour deux motifs. NVDA : rien ne remonte. SpaceX :
  autonomie non examinée (aucun exercice en données structurées), aucune dette financière.
- La comparaison « un an avant » exigeait d'abord 9 à 15 mois d'écart : RVMD n'a pas de douze mois finissant un
  an plus tôt, ses douze derniers mois (fin septembre) se comparent à son dernier exercice (fin décembre, 9 mois
  avant à 3 jours près). Fenêtre ramenée à 6-15 mois ; le chevauchement sous-estime la hausse, il ne fabrique
  pas d'alerte.
- **Seuils de la dette : choix par défaut de la construction, non arbitrés** (alerte : la part à un an dépasse
  les liquidités ; à surveiller : endettée en net et consomme, ou dette nette au-delà de 3 ans de flux) — à
  confirmer par l'utilisateur ; ils ne changent rien à NVDA, RVMD, SpaceX (tous en trésorerie nette).
- Le flux disponible est une case **calculée** par M4, sans origine propre : ses pièces sont les cases de son
  équation (flux d'exploitation, investissements corporels), chacune avec son document.

**Constaté en construisant le lot 2 (2026-12-06, gratuit, sur les lectures réelles de M3)** :
- **La prévision de dépenses de RVMD (2,1-2,2 Md$) n'est dans aucun document lu** : ses 10-K et 10-Q disent
  seulement « au moins 12 mois » de financement (montré au gérant comme annonce de la direction, sans effet sur
  le niveau) ; la prévision chiffrée est dans un communiqué de résultats. M2 sait déjà rapporter les
  « annonces importantes » et le « document de convocation » : les filtres les déclareront comme besoins de
  collecte au lot 3. Sans eux, RVMD reste « à surveiller » sur le seul constaté (+58 %).
- **Clauses** : RVMD — « the Loan Agreement … does not include any financial covenants » (10-Q du 04/11/2026,
  la même phrase dans trois dépôts : le plus récent cité) → rien à signaler, avec sa phrase ; SpaceX — un
  ratio de levier maximal à respecter → à surveiller ; NVDA — « covenants, which are non-financial in nature ».
- **Qui décide** : SpaceX — plus de 50 % des droits de vote, « controlled company » → à surveiller ; NVDA et
  RVMD — rien dans les 10-K/10-Q (RVMD : un conseil renouvelé par tiers, une information) : **non examiné**
  tant que le document de convocation n'est pas collecté.
- La recherche de M3 cherche **tous les mots n'importe où** dans la ligne : les filtres exigent l'expression
  d'un seul tenant (remplacé au lot 4 par la proximité, ci-dessous). Le plafond de passages s'applique après la fusion des fenêtres voisines (sinon 6 sur 12).
- **Coût estimé** de la lecture sur les vrais documents : 0,003 à 0,004 $ par dossier (F11 : sous 0,10 $).
- **Niveaux attachés aux natures : choix par défaut de la construction, à confirmer** (manquement à un
  engagement → alerte ; ratio ou trésorerie minimale à respecter → à surveiller ; actionnaire de contrôle,
  droits de vote multiples, dispense des règles d'indépendance → à surveiller ; conseil renouvelé par tiers,
  restrictions usuelles, horizon de financement annoncé → information).

**Constaté en construisant le lot 3 (2026-12-11, gratuit, société fictive et modèle simulé)** :
- **Besoins** : déclarés au fil du pas des filtres (pas dans la collecte initiale, qui reste celle de M4) — la
  dernière convocation, et les annonces importantes **depuis la clôture du dernier exercice selon M4** (fonction
  `cloture()` ajoutée au contrat de M4 : une seule définition). Sans clôture connue, la seule convocation.
- **La lecture se fait une fois, quand les pièces demandées sont arrivées** ; elle est rangée avec sa dépense
  et ne se refait que si les documents lus ou la méthode de lecture changent. Sans modèle donné au passage :
  elle attend, la panne est dite. Le modèle en échec : relu au passage suivant, puis l'arrêt « échec répété »
  (votre relance relit). Seuil lu chez le chef de dossier (`ECHECS_AVANT_ARRET` passé dans son contrat).
- **Défaut trouvé par le contrôle** : l'automate rejoue un pas en échec dans le même passage ; le pas rendait
  alors deux échecs sur une seule lecture et déclarait deux fois sa dépense. Corrigé (une lecture déclarée une
  fois par envoi ; l'échec rendu une fois, la relecture au passage suivant) ; en base, une lecture déclarée
  deux fois est refusée (contrainte d'unicité). **Le même rejeu menace M2** : `_declarer` compare à la vue
  figée du passage — une collecte en échec avec dépense serait déclarée deux fois. Non corrigé (module
  accepté) : à éprouver par un contrôle puis corriger.
- **Geste du gérant** : rangé par M5 avec l'empreinte de la version vue ; « arrêter » → le déclencheur ne passe
  plus sur le dossier (issue `arrete`, rien ne se fait), « continuer » le reprend ; l'écran du dossier dit qui,
  quand, pourquoi. Aucune alerte n'arrête (F7, éprouvé : « qui décide » à surveiller, dossier terminé).
- **Versions (F9)** : établies à chaque passage (gratuit), classées seulement si elles changent ; le geste
  garde la version qu'il a vue, l'écran dit quand elle n'est plus la version en vigueur.

**Constaté au passage réel du lot 4 (2026-12-11, tâche de fond après déploiement, modèle DeepSeek V4.1 Flash)** :
- **Passage réel fait** sur NVDA, RVMD, SpaceX (parcours terminé, deux versions classées chacun). Dépense de
  lecture : NVDA 0,0002 $, RVMD 0,0006 $, SpaceX 0,0010 $ — **F11 tenu** (sous 0,10 $). Geste de l'utilisateur
  sur RVMD : « continuer » (« Startup donc fort cash burn normal ») ; un premier envoi refusé en 409 (motif
  trop court, comportement voulu).
- **F3 tenu** : RVMD autonomie `a_surveiller` (30 mois sur le constaté, consommation +58 %), cases de M4 citées
  avec document et période, phrases de la direction citées mot pour mot. **Défaut d'écran** : la même phrase
  (« fund our planned operations for at least 12 months ») est citée **sept fois**, une par rapport publié — à
  dédoublonner (garder la plus récente, comme #111).
- **SpaceX** : clauses `alerte` (manquement technique à l'engagement de ratio au rachat de xAI, le 2026-02-02,
  conforme au 2026-09-30) ; qui décide `a_surveiller` (actionnaire de contrôle, société contrôlée) ; autonomie
  `non_examine` (manque de M4) ; dette : aucune dette financière.
- **F8, contrôle par l'ancien système** (réponses `qf_4`, `qf_7`, `qf_8`, `ma_6` d'octobre) :

  | Émetteur · filtre | Ancien | M5 | Lecture |
  |---|---|---|---|
  | NVDA autonomie | autonomie longue | rien à signaler (génère du cash) | accord |
  | NVDA dette | trésorerie nette (33,4 Md$ contre 56,6) | trésorerie nette 23 220 M$ | accord, mêmes chiffres |
  | NVDA clauses | aucune contrainte (« l'indenture ne contient aucun covenant financier ») | non examiné (5 passages, aucun ne tranche) | **désaccord expliqué** : aucun des documents lus par M5 ne le dit en toutes lettres ; M5 ne conclut pas d'un silence (F5) — l'ancien lisait aussi les annexes de l'indenture |
  | NVDA qui décide | contre-pouvoir limité (conseil indépendant, une seule classe d'actions) | non examiné (3 passages) | **désaccord expliqué** : rien à signaler au fond ; M5 n'a pas de nature « absence de contrôle » à citer |
  | RVMD autonomie | autonomie longue, **21,5 mois** sur la prévision de la direction (2,2 Md$) | à surveiller, **30 mois** sur le constaté (+58 %) | **désaccord expliqué, défaut de M5** : l'échelle de l'ancien ne connaissait pas le seuil de 24 mois ; mais l'ancien avait la prévision, M5 ne l'a pas trouvée (ci-dessous) |
  | RVMD dette | trésorerie nette 2 902 M$ au 30/06 | trésorerie nette 2 591 M$ au 30/09 | accord (comptes plus récents) |
  | RVMD clauses | aucune contrainte | rien à signaler, même phrase citée | accord |
  | RVMD qui décide | contre-pouvoir effectif | non examiné (conseil renouvelé par tiers lu, niveau information) | accord au fond |

- **Défaut trouvé par F8 — la prévision de dépenses de RVMD est en base mais pas lue** : l'annonce de résultats
  du 2026-11-04 dit « reiterating full-year 2026 GAAP operating expense guidance of $2.1 billion to $2.2
  billion » (et celles du 05/08, 06/05, 25/02 sous d'autres tournures). Les expressions du sujet `prevision`
  (« expect operating expenses »…) ne se trouvent dans aucune : **la recherche par expression d'un seul tenant
  ne voit pas une phrase où des qualificatifs (« full year 2026 GAAP ») s'intercalent, ni la forme nominale
  « guidance »**. Effet : la consommation la plus prudente (F2) n'est pas retenue — 2,2 Md$ donnerait ~20 mois
  au lieu de 30 (même niveau, mesure fausse). Cause à corriger, pas l'exemple : décision à prendre (reprise).
- **Correctif livré le 2026-12-11 (paramètres 1.3.0, commit a1266b9, déployé)** : recherche par proximité (mots
  dans l'ordre, au plus 5 mots intercalés ; un mot de 4 lettres ou plus vaut pour ses flexions, un mot court
  seulement pour lui-même — garde du faux positif « class b common stock ») ; forme nominale « expense
  guidance » ; une déclaration répétée de rapport en rapport (horizon, prévision, doute) citée par le seul
  document le plus récent (`la_plus_recente_fait_foi`). Effet de bord voulu : « events of default » répond à
  « event of default ». Fixture réelle complétée des annonces RVMD du 05/08 et du 04/11 ; `check_filtres_lecture`
  68 ok, négatif 31/31 ; suite 7 712, seul rouge connu.
- **Défaut trouvé au déploiement — un dossier terminé n'est jamais relu** : `etude/coeur.py` ne permet la
  lecture que si le pas des filtres n'est pas fait (`nom_f not in etat_f.faits`). Après le correctif, les trois
  dossiers (parcours terminé) ont reclassé une version **sous les paramètres 1.3.0 mais sur la lecture faite par
  la méthode 1.2.0** (prévision de RVMD toujours absente, sept citations) : l'étiquette ment. Même trou pour de
  nouveaux documents arrivés après la fin du parcours (F9). Contredit l'intention du lot 3 (« la lecture ne se
  refait que si les documents lus ou la méthode changent »). La relance existante ne sert qu'après un échec
  répété. **Décision demandée à l'utilisateur** (reprise).
- **Arbitrage de l'utilisateur (2026-12-11)** : en production, un changement de méthode entraîne relecture ; en
  développement, on ne relit que lorsqu'un contrôle d'acceptation en a besoin. Construit : interrupteur
  `relire_dossier_termine` (référentiel de l'étude 1.4.0, **coupé**), geste `CD.rouvrir` (le pas et ce qui en
  dépend repassent, motif au journal `pas_rouvert`) pour que la dépense de la relecture soit déclarée ; gardes
  `check_filtres_dossier` [L], `check_chef_de_dossier` [D13] ; commit `e775bc6`.
- **Relecture d'acceptation faite en réel** (interrupteur allumé le temps d'un passage, puis recoupé) : RVMD
  autonomie **19,9 mois sur la prévision de la direction (2,2 Md$, annonce du 2026-11-04 citée)**, à surveiller ;
  horizon de financement cité par le seul 10-Q du 2026-11-04 (2 phrases au lieu de 7) ; NVDA et SpaceX : mêmes
  niveaux ; chaque dossier rouvert une fois, chaque relecture déclarée une fois (dépense 0,0002 à 0,0007 $).
  **F8 revu** : RVMD autonomie M5 ~20 mois contre 21,5 à l'ancien, même source (la prévision) — le désaccord
  restant n'est que le nom du niveau (l'échelle de l'ancien ne connaissait pas le seuil de 24 mois). Le geste
  « continuer » de l'utilisateur sur RVMD porte sur la version précédente : l'écran le dit (F9).
- **Reste** : coupé, l'interrupteur laisse une version se reclasser sous des paramètres neufs sur une lecture
  faite par la méthode précédente (dit au référentiel de l'étude) ; à allumer pour de bon en production.

## Acceptation (2026-12-12, utilisateur)

**M5 accepté.** F1-F12 tenus (preuves : « Constaté » ci-dessus, lots 1 à 4 ; suite au commit `e775bc6`, seul rouge
connu `check_signature_modele_persist`). Arbitrages rendus à l'acceptation :
- **Seuils de la dette confirmés tels que construits** (lot 1) : alerte quand la part à un an dépasse les
  liquidités ; à surveiller quand la société est endettée en net et consomme du cash, ou quand la dette nette
  dépasse 3 années de flux disponible. Paramètres 1.3.0 inchangés (seuls les commentaires du référentiel disent
  l'arbitrage).
- **Niveaux attachés aux natures lues confirmés tels que construits** (lot 2).
- Interrupteur `relire_dossier_termine` : coupé en développement, **à allumer en production** (arbitrage du
  2026-12-11) — reporté dans la reprise.

Rien de l'ancien code à supprimer : les questions `qf_4`, `qf_7`, `qf_8`, `ma_6` ont encore leur lecteur dans
l'ancien enchaînement (tri, § 1).
