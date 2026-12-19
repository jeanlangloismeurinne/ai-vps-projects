---
id: m6-carte-sources-profit
status: OUVERT le 2026-12-12 — tri et acceptation écrits AVANT la construction ; questions §4 tranchées le même jour (1a, 2a, 3a avec cible d'autonomie, 4a avec budget 1 $) ; lots 1, 2, 3a, 3b et 3c construits le 2026-12-12 (3a-3b en production par accident à 13:22 ; 3c déployé le même jour, commit 5cb2449)
created: 2026-12-12
project: portfolio-tracker
role: >
  Le dossier d'ouverture du module M6 « Carte des sources de profit » : le tri de l'ancien code, puis
  l'acceptation, écrite AVANT la construction (charte, points 6 et 7). Part dans `roadmap/archive/` le jour
  où M6 est accepté.
---

# M6 — Carte des sources de profit

*Ce que ferait un vrai fonds* : avant de construire le modèle d'une société, l'analyste dresse **la liste de
ce qui rapporte ou rapportera de l'argent** — les métiers qui vendent déjà, les produits en développement, les
accords signés mais non conclus — et pour chacun **le marché qu'il vise**. Il part des listes que la société
publie elle-même (ses segments, son tableau de programmes, sa gamme), vérifie qu'il n'en oublie aucune, et ne
compte rien deux fois. Le directeur de la recherche relit cette carte avant qu'on y mette des chiffres, et l'on
note en face **les deux ou trois débats dont dépend la thèse** (« Rubin garde-t-il l'avance ? », « daraxonrasib
s'étend-il en première ligne ? »). Le modèle (M7) a ensuite une ligne par source de profit, et la recherche
(M8) sait où porter l'effort.

## 0. Ce que M6 rend

Pour chaque émetteur, **un seul objet** (contrat `carte`, version 1) :

- **Des lignes**, chacune = **un élément × un marché** (unité fixée, cause de l'instabilité d'octobre, §2) :
  - le **nom** de l'élément et le **marché visé**, recopiés d'une pièce (ou « marché non nommé ») ;
  - son **statut** : vendu aujourd'hui · en développement · accord signé non conclu · plateforme (recherche
    amont regroupant des éléments non nommés un à un) ;
  - **stade**, dernier et prochain jalon datés, **origine** (interne, acquisition, licence, partenariat) ;
  - son **rattachement** à un segment publié par la société (comptes de M4), un seul ;
  - son **traitement** : ligne propre du futur modèle · rattachée à une autre ligne (génération suivante,
    nouveau client d'un produit vendu) · hors modèle — avec son motif en une phrase ;
  - ses **pièces** : extrait mot pour mot cité par M3, lignes, date, valeur de la source.
- **Le contrôle d'exhaustivité** : chaque élément des **listes de l'émetteur** (segments et marchés publiés,
  tableau de programmes ou gamme du rapport annuel, communiqués postérieurs) avec la ligne qui le couvre,
  ou le motif qui l'écarte. Les segments publiés sont relevés par le code (comptes de M4) ; les énumérations
  écrites (programmes, gamme) par une **lecture distincte** de celle qui dresse la carte, chaque nom vérifié mot
  pour mot dans sa phrase citée (précisé au lot 1, 2026-12-12 : aucun code ne sait reconnaître un nom de
  produit dans un texte sans se caler sur un secteur ; deux lectures séparées évitent de vérifier la carte
  contre sa propre réponse).
- **Les débats de la thèse proposés** (peu nombreux), chacun nommant les lignes qu'il déplace et sa pièce ;
  vous les complétez et validez **en un lot** (geste daté, motivé).
- **La mesure de qualité** : deux passages comparés, relecteur indépendant, écart aux étalons.

M6 **ne chiffre rien** (c'est M7-M8) et ne juge pas la probabilité de succès d'un programme (hors du découpage,
orientation de l'utilisateur) : il dit ce qu'il faudra chiffrer.

## 1. Le tri (charte, point 7)

Inventaire du 2026-12-12 (code et base relus en lecture seule). L'ancien système avait commencé ce travail sous
le nom d'« architecte du classeur » et de chantier « découpage » (B4g, en pause depuis le 24/10, clos sans suite
le 2026-11-13) : il mêlait trois tâches — **relever** les éléments, **les classer**, **construire** le
classeur. M6 reprend les deux premières ; la troisième est M7.

| Ce que l'ancien système contient | Où | Décision |
|---|---|---|
| L'inventaire (maillon 1 de B4g) : une fiche par élément × marché, faits recopiés, vérification littérale du nom, du marché et de l'extrait dans les pièces citées, fusion des doublons, éléments comptés mais non nommés | `modele_entreprise/inventaire.py`, `contracts/inventaire_schema.py`, `check_inventaire.py` | **Repris derrière le contrat** : l'unité et les vérifications passent dans M6 ; l'entrée change — les documents de M3 (recherche par les mots, citation par la ligne) au lieu des anciennes notes de synthèse ; supprimé à l'acceptation de M6. |
| L'arbre en cinq questions (client → accord non conclu → déjà vendu → génération suivante → nouveau marché) et le paragraphe sectoriel | B4g étape 2, prompt de l'architecte | **Repris en idée** comme règles de classement du référentiel de M6, **corrigé** : la question 3 porte sur l'élément × marché (défaut relevé le 24/10). |
| Les gardes de structure de l'architecte utiles à une carte : un programme par ligne propre ([S13]), noms recopiés ([S14]), décompte contre le chiffre publié ([S15]), pas de double compte ([S16]), un seul découpage par segment ([S19]) | `modele_entreprise/structure.py` | **Repris en idée**, réécrits dans M6 sur l'objet carte (le reste de `structure.py` porte sur les cellules du classeur : M7). |
| L'architecte lui-même, sa matière, sa porte, sa signature, le référentiel du classeur, les unités, les scénarios | `modele_entreprise/*` | **Laissé pour le tri de M7**. L'interrupteur `porte_admet_reponses_refusees` disparaîtra avec l'architecte. |
| L'explorateur du dossier (outils d'ouverture de pièces) | `knowledge/explorateur.py` | **Laissé** : M3 offre déjà `chercher` et `citer` par contrat. |
| La ventilation publiée et le périmètre (changements de découpage) | `knowledge/ventilation.py`, `knowledge/perimetre.py` | **Lu par le contrat de M4** (segments classés), jamais importé. |
| La question `me_7` (« que prépare l'entreprise ») et ses réponses NVDA #2292, RVMD #2304 ; les inventaires et rejeux du 24/10 | `frameworks.yaml`, `framework_answers`, `mesures/2026-10-24/` | **Contrôle gratuit, non repris** (charte 7) : chaque élément qu'ils nomment est dans la carte ou l'écart est expliqué (G12). |
| `tools/mesure_gate_capacite4.py` (ne compile pas, relevé le 2026-11-13) | `backend/tools/` | **Supprimé** au premier lot (outil de l'ancien enchaînement, aucun lecteur). |

**Ce que M6 lit (par leur contrat, rien d'autre)** : la fiche de M1 (identité, spécialité) ; les documents de
M2/M3 (`connaissance.chercher`, `citer`, `lire_lignes`) ; les comptes classés de M4 (segments publiés) ; les
filtres de M5 seulement pour l'écran (rien n'en dépend). Il **demande** à M2 les documents qui lui manquent
(présentation aux investisseurs, page des programmes ou des produits du site de l'émetteur) : c'est là que
B6 se joue. Préfixe de tables : `profits_` (mesuré le 2026-12-12 : 0 occurrence dans `app/` et `tools/` ; `carte_` écarté, il percute la « carte » de l'ancienne collecte, `collecte_executor.py`).

Dettes de l'ancien plan rattachées à M6 et traitées ici : question 3 de l'arbre (unité élément × marché) ;
recouvrement clients × produit sous le centre de données de NVDA (question 1) ; RMC-5127 / RM-055 sans marché
visé (règle « plateforme sauf marché chiffrable », question 1).

## 2. Ce que les vrais dossiers montrent déjà (mesuré le 2026-12-12, gratuit)

- **Les documents sont là** : 118 documents collectés sous le nouveau contrat (NVDA 72, RVMD 30, SpaceX 16),
  dont le dernier rapport annuel, les intermédiaires, 6 à 27 communiqués et la convocation pour chacun.
- **Les listes de l'émetteur sont dans le rapport annuel** : RVMD nomme daraxonrasib (77 fois), zoldonrasib,
  elironrasib, RMC-5127, RMC-0708, RMC-8839 ; NVDA ses deux segments (« Compute & Networking », « Graphics ») et
  ses quatre marchés (centre de données, jeu, visualisation professionnelle, automobile) ; SpaceX trois segments
  (« Space, Connectivity, and AI »).
- **Les faits récents ne sont que dans les communiqués** : le rachat de Hugging Face (accord du 2026-09-02),
  l'accord BeOne (2026-08-10), l'IA souveraine (Japon, Corée) n'apparaissent pas au rapport annuel → la carte
  doit lire le plus récent, comme M5 (« la plus récente fait foi »).
- **RM-055** (programme cité en octobre) : 0 occurrence au rapport annuel de RVMD → à chercher dans les
  communiqués ; s'il n'y est pas, c'est un manque nommé, pas une ligne.
- **L'inventaire d'octobre** (Flash, 3 lectures, ~0,01 $ chacune, sur les anciennes notes) : le cœur est stable
  (Rubin, Vera CPU, Hugging Face ; les trois molécules de RVMD), la **périphérie et la finesse des marchés
  fluctuent** (NVDA : 8 puis 16 fiches ; « IA souveraine » tantôt un élément, tantôt un marché ; RVMD : un
  marché tantôt la maladie, tantôt l'essai). Cause : rien ne fixait **à quelle finesse** une ligne s'arrête,
  ni **contre quelle liste** l'exhaustivité se vérifie. Les deux sont l'objet de la question 1 et de G3.

## 3. L'acceptation (charte, point 6) — écrite avant la construction

Passée sur **NVDA et RVMD** (SpaceX en troisième cas, sans viser son comité), et **sans kit de spécialité**.

| # | Ligne d'acceptation | Comment on le constate |
|---|---|---|
| G1 | Un seul objet versionné, lu par une seule fonction ; tables au préfixe `profits_`, que personne d'autre ne nomme | `check_charte_modules` vert ; il rougit sur un accès interdit |
| G2 | Une société fictive (un métier vendu, une génération suivante, deux molécules dans trois indications, une plateforme, un accord non conclu, un segment publié découpé deux fois) traverse M6 avec des modèles simulés, sans dépense | `check_carte` ; `negatif_carte.sh` |
| G3 | **Exhaustivité** : chaque élément des listes de l'émetteur est couvert par une ligne ou écarté avec motif, **à chaque passage** | réel NVDA, RVMD : 0 élément de liste sans couverture, deux passages |
| G4 | **Deux passages donnent la même carte** (au sens arrêté à la question 2) ; les écarts sont listés | réel, deux passages par titre |
| G5 | Chaque ligne a sa pièce : extrait mot pour mot vérifié par M3, lignes, date ; un nom ou un marché non recopié est retiré et signalé, jamais gardé | contrôle sur l'objet ; réel |
| G6 | Rien n'est compté deux fois : une ligne a un seul rattachement ; un segment n'a qu'un découpage (produit OU clients) | contrôle ; cas fictif du double découpage |
| G7 | Les débats de la thèse sont proposés, chacun nomme les lignes qu'il déplace et sa pièce ; vous les complétez et validez en un lot (geste daté, motivé, qui tient) | écran ; geste joué sur NVDA et RVMD |
| G8 | **Mesure de qualité** : vous relisez une fois la carte de NVDA et de RVMD (étalons) ; le relecteur indépendant (ne voit que la carte et ses pièces) retrouve les erreurs injectées (élément oublié, marché inventé, double compte) | étalons rangés ; relecteur sur 3 mutations au moins ; taux d'erreur affiché avec le seuil de levée de l'arrêt (cible : autonomie) |
| G9 | **B6** : quand la demande de documents de M6 rencontre une source inconnue, elle part à l'évaluateur ; au moins une évaluation rangée au journal des sources (trois publications lues ou échec nommé, note, admise ou en suspens, motif) ; la collecte rend ses autres documents sans attendre | journal des sources en production |
| G10 | **K12/K14 restants** : l'écran montre les lignes **surlignées dans le document** et ce que vaut la source aujourd'hui | écran sur un vrai dossier |
| G11 | M6 déclare son pas au chef de dossier, compte ce qu'il dépense (modèles et web), et la pause à 1 $ s'applique | contrôle du chef ; dépense réelle relevée |
| G12 | **Contrôle par l'ancien système** : chaque élément nommé par `me_7` (#2292, #2304) et par les inventaires du 24/10 est dans la carte, ou l'écart est expliqué (périmètre, date, erreur de l'ancien) | outil de comparaison, 0 écart inexpliqué |
| G13 | Vocabulaire standard dans tous les prompts (aucun mot maison) | grep d'interdits sur les consignes |
| G14 | Le tri est soldé : ce que M6 remplace (inventaire) est supprimé le jour de l'acceptation | suite verte après suppression |

## 4. Questions pour l'utilisateur

**Question 1 — Jusqu'où descend une ligne de la carte ?** *(finesse)*

Situation : sur NVDA, le centre de données fait l'essentiel du chiffre d'affaires. On peut le découper par
**produit** (Blackwell, Rubin, réseau, Vera CPU) ou par **client** (grands clouds, IA souveraine, entreprises)
— pas les deux, sinon on compte deux fois. Sur RVMD, une molécule vise plusieurs maladies : une ligne par
molécule × indication ? Et les molécules précoces sans marché nommé (RMC-5127, RMC-0708) ?

*Ce que ferait un vrai fonds* : la ligne s'arrête là où **il faudra une prévision de ventes distincte, avec ses
propres données de marché**. Un analyste semi-conducteurs prévoit le centre de données par produit (les
générations se remplacent) et note les clients comme un débat ; un analyste biotech fait molécule × indication
dès que l'essai est en phase avancée, et met la recherche précoce dans une seule ligne « plateforme ».

- **a (recommandé)** — Une ligne par **marché qu'il faudra estimer** : grand groupe → ses grands métiers, avec les
  générations suivantes rattachées à leur métier ; biotech → molécule × indication à partir de la phase 2,
  plateforme en dessous sauf marché chiffrable ; le découpage par produit OU par client se choisit par segment
  selon ce que la société publie, et l'autre axe devient un débat. *Pour le fonds* : un modèle lisible
  (une dizaine de lignes), stable d'un passage à l'autre.
- **b** — Une ligne par **produit nommé** partout. *Pour le fonds* : plus de détail, mais des lignes que l'on ne
  sait pas chiffrer séparément (Rubin et Blackwell se cannibalisent) et une carte qui fluctue.
- **c** — Une ligne par **segment publié** seulement. *Pour le fonds* : sûr et stable, mais la thèse de RVMD
  (une molécule, trois maladies) disparaît dans un seul chiffre.

**Question 2 — Qu'appelle-t-on « la même carte » d'un passage à l'autre ?**

- **a (recommandé)** — Les **lignes propres** (celles qui auront une prévision) doivent être identiques ; un
  élément rattaché ou hors modèle peut varier, mais chaque variation est listée et lue. *Comme un fonds* : deux
  analystes doivent trouver les mêmes métiers ; qu'un des deux mentionne un petit partenariat de plus ne change
  pas le modèle.
- **b** — Tout doit être identique, rattachements compris. *Risque* : on passera du temps à stabiliser des
  éléments sans poids.

**Question 3 — La carte s'arrête-t-elle pour votre relecture avant le modèle ?**

La charte dit qu'un module qui produit du sens est relu par un humain tant que son taux d'erreur n'est pas mesuré.

- **a (recommandé)** — Oui : le dossier s'arrête une fois, après la carte, pour que vous validiez en un lot la
  carte **et** les débats ; l'arrêt est un interrupteur, levé quand les étalons montrent un taux d'erreur faible.
  *Pour le fonds* : c'est la revue du directeur de la recherche, une fois par dossier.
- **b** — Non : la carte et les débats s'affichent, le dossier continue ; vous corrigez après coup.

**Question 4 — Quels documents M6 va-t-il chercher en plus, et quel budget pour la première mesure ?**

- **a (recommandé)** — La **présentation aux investisseurs** la plus récente et la **page des programmes ou des
  produits** du site de l'émetteur (la source d'origine d'abord, #133) ; le web ailleurs seulement si ces listes
  manquent. Modèle de lecture : le modèle rapide d'octobre (~0,01 $ par lecture) pour relever, un modèle plus
  exigeant pour classer et pour le relecteur. Première mesure : **≤ 2 $** au total pour NVDA + RVMD (deux
  passages chacun), crédit DeepInfra vérifié avant.
- **b** — Rien de plus que ce qui est collecté (rapport annuel, intermédiaires, communiqués). *Pour le fonds* :
  gratuit, mais la page des programmes est souvent la seule liste à jour, et B6 ne se jouerait pas.

### Réponses de l'utilisateur (2026-12-12)

- **Q1 → a** : une ligne par marché qu'il faudra estimer ; grand groupe → grands métiers, générations suivantes
  rattachées ; biotech → molécule × indication dès la phase 2, plateforme en dessous sauf marché chiffrable ;
  un seul découpage par segment (produit OU clients), l'autre axe devient un débat.
- **Q2 → a** : les lignes propres sont identiques d'un passage à l'autre ; rattachés et hors modèle peuvent
  varier, chaque variation listée.
- **Q3 → a, avec une cible** : arrêt pour relecture de la carte et des débats, **interrupteur** ; l'utilisateur
  vise à terme **l'autonomie sans arrêt** — l'interrupteur se coupe quand les étalons le justifient
  (principe 3 : la relecture est la règle simple, l'autonomie son raffinement). Ligne ajoutée à G8 : le taux
  d'erreur mesuré sur les étalons est affiché, avec le seuil qui autoriserait à couper l'arrêt.
- **Q4 → a, budget ramené à 1 $** : présentation aux investisseurs et page des programmes/produits du site de
  l'émetteur (web ailleurs seulement si les listes manquent) ; **première mesure ≤ 1 $** pour NVDA + RVMD
  (deux passages chacun), crédit vérifié avant. Si 1 $ ne suffit pas, on s'arrête et on le dit (pause du
  chef de dossier), on ne dégrade pas la lecture en silence.

## 5. Construction, lot par lot (proposé, ajusté après les réponses)

1. **Squelette** — *construit hors ligne le 2026-12-12* (`app/modules/carte/`, `check_carte.py`,
   `negatif_carte.sh`) ; la recherche par proximité de M5 est remontée chez M3 (`passages_en_contexte`, contrat
   1.1.0), détenteur unique pour M5 et M6, mutations de M5 rebranchées ; un élément se rattache à au plus un
   membre **par axe** publié (NVDA publie segments ET marchés, qui se croisent). Était prévu : registre, contrat `carte` 1.0.0, société fictive, relever (repris de l'inventaire, entrée M3),
   listes de l'émetteur relevées par le code, contrôle d'exhaustivité, `negatif_carte.sh` ; suppression de
   `mesure_gate_capacite4.py`. Gratuit.
2. **Classer** — *construit hors ligne le 2026-12-12* (contrat 1.1.0, référentiel 1.1.0 ; `classement.py`,
   `relecture.py`, `coeur.comparer` ; `check_carte` 73/0, `negatif_carte` 61/61). Précisé à la construction :
   le classement est une **troisième lecture** distincte (modèle du classement, V4-Pro au lot 2 — V4.1-Flash depuis le référentiel 1.2.0, voir ci-dessous), les règles de la
   question 1 dans sa consigne ; le code ne garde que la structure — une ligne au classement refusé reste **non
   classée** et signalée, et une carte non entièrement classée n'est « la même » qu'aucune autre (G4) ; un segment
   découpé par produit ET par client voit le classement de ses lignes propres refusé (G6), jamais tranché par le
   code ; les débats (≤ `debats_max` = 3) sont proposés par la même lecture, cités par M3 ; le relecteur (V4-Pro au lot 2 — V4.1-Flash depuis 1.2.0)
   ne reçoit que la carte et ses pièces, et sa mesure injecte les trois erreurs de G8 dans une copie (une
   nature non injectable sur une carte est nommée : la mesure ne suffit pas alors).
   **Modèle unique, arbitrage de l'utilisateur du 2026-12-12** (référentiel de la carte 1.2.0) : relevé, classement
   et relecteur tournent sur le meilleur DeepSeek Flash du catalogue DeepInfra (**V4.1-Flash-1017**, vérifié au
   catalogue ce jour) pour ménager le budget ; V4-Pro (≈ 6× le prix en entrée) n'est plus utilisé par M6. La
   recommandation de Q4 (« un modèle plus exigeant pour classer et relire ») est ainsi remplacée. L'indépendance
   du relecteur tient à ce qu'il voit, pas à son modèle. Gardé par `check_carte` [G11] (les trois lectures sur un
   même modèle Flash) ; les contrôles « lu par le modèle du classement / du relecteur » changent ce modèle seul
   pour rester discriminants (`check_carte` 75/0, `negatif_carte` 64/64). Si le passage réel du lot 4 montre un
   classement ou une relecture défaillants, la cause se nomme d'abord (consigne, pièces) avant de rouvrir le modèle.
3. **Rangement en base** (migration 068), pas au chef de dossier, geste de validation, demande de documents à
   M2 (B6), écran avec surlignage et valeur de la source (K12/K14). Gratuit. **Découpé en trois** (2026-12-12 : M5
   lot 3 seul faisait ~1 900 lignes sans l'écran) :
   - **3a — construit le 2026-12-12** (contrat 1.2.0, référentiel de la carte 1.3.0, de l'étude 1.5.0) : migration
     068 `profits_cartes`, `profits_declarations`, `profits_validations` (**appliquée le 2026-12-12**, additive) ;
     carte **relevée une fois** (clé : documents lus, segments publiés, méthode), **après le tri des filtres**, hors
     pause, le relecteur dans la même étape, rangée avec sa dépense réussie ou non, **déclarée une fois** au chef de
     dossier ; pas `carte` (« indisponible » avec ce qui reste) ; **arrêt pour votre relecture** = interrupteur
     `lecture_humaine.carte` (true) ; **votre validation** carte + débats en un lot (`etude.valider_carte` : rangée
     et acte enregistré dans une transaction ; sur la carte en vigueur seulement ; 1 à 3 débats, proposés avec leur
     pièce ou les vôtres) ; un pas rouvert redemande sa relecture (chef de dossier). `check_carte_dossier` 36/0,
     `negatif_carte_dossier` 33/33 ; `check_carte_persist` 73/0 sur la vraie base, `negatif_carte_persist` 5/5 +
     22/0 sur base jetable. Précisé à la construction : une carte non lue (aucun passage, échec) ne se valide pas —
     l'acte se donne par le geste générique ; la société fictive de la carte est partagée (`checks/_carte_fictive.py`).
     **Pas déployé** (voir `app/modules/carte/ARCHITECTURE.md` : sans modèle donné au déclencheur, les vrais
     dossiers noteraient une panne à chaque passage).
   - **3b — construit le 2026-12-12** (contrat de la carte 1.3.0, référentiel 1.4.0 ; collecte 1.3.0 ; lecteur de M3
     1.3.0 ; conv. #150). **Constat qui a élargi le lot** (sonde gratuite puis payante, 0,028 $) : les sites
     investisseurs de NVDA et RVMD refusent la lecture directe (403), la page des programmes de RVMD est composée par
     script, et les présentations comme le tableau des programmes sont des **PDF** — que le système ne lisait pas.
     **Arbitrage de l'utilisateur (2026-12-12)** : « lire nous-mêmes » — le PDF gardé brut et lu par M3, page gardée ;
     le moteur trouve l'adresse du fichier, qu'on télécharge en direct (mesuré : ça marche pour les deux) ; une page
     d'un lieu de la fiche qui refuse : texte du moteur, en entier, après les originaux, mention « original non
     obtenu » ; jamais de déguisement en navigateur. Construit : genre `liste_des_programmes_ou_produits` ; la carte
     demande la présentation depuis la clôture et cette liste, n'est relevée qu'une fois ses demandes réglées et
     leurs documents lus ; le pas lance, suit, relance, déclare le web une fois, nomme l'introuvable en réserve ; le
     suivi de l'évaluation des sources (B6) passe après la carte pour que le jugement des sources qu'elle rencontre
     soit déclaré. Preuves : `check_connaissance` 63/0 (négatif 43/43), `check_recueil` 70/0 (53/53),
     `check_recueil_evaluateur` 109/0 (87/87), `check_carte_dossier` 54/0 (50/50), `negatif_etude` 33/33. **G9 en
     réel** : constaté le 2026-12-12 à 13:32, en production par accident (s201.q4cdn.com, hébergeur de la
     présentation de NVDA, évaluée sur 3 publications, note 1,00, admise) — voir `00-REPRISE.md`.
   - **3c — construit le 2026-12-12** (contrat de la carte 1.4.0, référentiel 1.5.0 ; conv. #151). Route
     `GET /v2/emetteurs/{e}/carte` et `POST …/carte/validation` (`app/api/carte_v2.py`, par le geste
     `T.valider_carte` : validation et acte « relire la carte » ensemble) ; écran `CarteEmetteur.js` sur la page de
     l'émetteur. **G10** : chaque pièce (éléments, listes, non nommés, débats proposés et validés) se montre à sa
     place, ses lignes surlignées (lues dans la lecture sous laquelle elle a été citée), sa page dans un PDF, ce
     que vaut sa source aujourd'hui ; une pièce inconnue ou une lecture disparue est nommée. Le réglage de l'écran
     et le numéro de version sortent de la clé de relevé (un affichage ne fait pas repayer une lecture). Au
     passage : les contrôles en base comptent leur résidu sur l'univers du test (`checks/_residu.py`), la
     production écrivant désormais pendant qu'ils tournent. Preuves : `check_carte_api` 23/0 (négatif 24/24),
     `check_residu_persist` 5/0 (7/7), `check_carte_dossier` 55/0 (52/52), `check_carte` 75/0 (64/64).
     **G7 sur NVDA et RVMD** (le geste joué) attend une vraie carte : lot 4.
4. **Passage réel** NVDA, RVMD (puis SpaceX) : crédit vérifié, deux passages, lecture **en texte** de chaque carte
   contre ses pièces avant toute conclusion ; G12 contre l'ancien système ; étalons relus par vous. Payant (≤ 1 $, arbitrage du 2026-12-12).
4b. **Intégration du parcours v6** — *arbitré par l'utilisateur le 2026-12-13* (« retenir la dernière version » ;
   banc de référence `mesures/2026-12-13-banc-carte-ABC/parcours6.py`, constats dans son `LISEZMOI.md`). Remplace
   `releve.py` + `classement.py` par le parcours, derrière le contrat (majeur : **2.0.0**, la forme de la carte change) :
   - **Étapes** (chacune : vérification mot pour mot par le code, un tour de correction) : 1 métiers d'après les
     documents de synthèse, le plus récent faisant foi, segments des comptes en plancher, jamais nommés d'après un
     produit ; 2 métier manquant d'après les pages produits = **candidat** à votre relecture, cartographié jusqu'au
     bout ; 3a découpage de chaque métier (produits / sous-marchés publiés / en bloc) ; 3b inventaire, deux lectures,
     union, écarts listés ; 3c classement de chaque entrée en **champs fixes** (produit, quoi, précision, moment, où),
     le code groupe (ligne = produit × quoi × moment × où ; la précision est un paramètre ; une entrée moins précise
     se fond dans le seul groupe compatible ; noms fusionnés) ; 3d stade relevé par le code (une phrase, produit +
     stade avancé + termes du marché ; « registrational » nomme un essai) ; 4 **la structure décide les lignes**
     (métier par produits : vendu, phase 2+, dépôt/autorisation, accord vérifié par le code → ligne, le reste en
     plateforme ; métier en bloc ou par sous-marchés : aucune ligne de produit) ; le modèle ne propose que les débats
     (≤ 3) ; contrôle contre les énumérations de la société.
   - **Accord** (v6b) : acquisition d'une activité avec ses ventes, cession ou licence accordée contre paiement,
     vérifié sur la phrase ; un achat d'actifs est rangé sous le métier qu'il sert.
   - Repris tels quels : documents montrés (lot 4), recherche ciblée, relecteur (adapté à la forme), clé de relevé,
     dossier, rangement, validation, un seul modèle Flash [G11]. L'écran `CarteEmetteur.js` est adapté au minimum
     (le lot 5 le refait).
   - **Corrigé au passage (gratuit)** : le contrôle contre les listes reçoit les autres noms (faux signaux « SI »,
     RMC-6291 / RMC-9805).
   - **Preuves** : `check_carte` refondu sur la société fictive (une garde par règle de code : vérification mot pour
     mot, rangement une fois et une seule, groupement par champs, accord, stade 3d, structure → lignes, métier jamais
     nommé d'après un produit) ; `negatif_carte` mute chacune ; `run_all` entier (contrat partagé).
   - **Acceptation (réel, ≤ 0,10 $, deux passages par titre)** : RVMD ≥ 7 des 8 lignes de référence (essais de phase
     3 nommés), 0 fausse ligne, deux passages concordants ; NVDA Data Center × {Hyperscale, ACIE}, Edge en bloc,
     Hugging Face métier « en construction » (acquisition signée non conclue — *arbitrage du 2026-12-13 : le
     résultat retenu, le texte corrigé* ; « candidat » est réservé à un métier trouvé dans les pages produits
     seulement), aucune ligne de produit ; SpaceX Space en bloc, Connectivity × {service, kits}, aucune
     fausse ligne. Restes connus admis : elironrasib × NSCLC 1L (nom du produit dans la phrase suivante), doublet
     RASolute 309 (débat) ; « Starlink Mobile » métier candidat laissé à votre relecture.
   - Puis : `lecteur_carte` branché, déploiement, NVDA/RVMD/SpaceX relevés au dossier → votre relecture (G7).
   - **État au 2026-12-13** : construit (`parcours.py`, contrat et référentiel 2.0.0) ; `check_carte` 120/0,
     `check_carte_dossier` 72/0 (dont [W] : `lecteur_carte` branché dans la tâche de fond), `check_carte_api` 23/0,
     `check_carte_persist` 73/0 ; négatifs : voir `00-REPRISE.md`. Acceptation hors dossier (≈ 0,056 $,
     `mesures/2026-12-13-lot4b-acceptation/`) : RVMD et NVDA tenus (Hugging Face « en construction », comme au banc) ;
     SpaceX : une fausse ligne « xAI × AI » au 2ᵉ passage — **arbitré le 2026-12-13 : corriger la cause** (lot 4b
     bis, ci-dessous). Deux corrections de cause en route :
     couverture par un métier en mots entiers et jamais par inclusion du nom du métier ; clé d'un élément sans la
     précision.
   - **Lot 4b bis (arbitré le 2026-12-13, référentiel 2.1.0)** — *ce que ferait un vrai fonds* : la société
     absorbée qui forme un métier (xAI pour SI) est l'ancien nom de ce métier, pas un produit à côté de ses propres
     produits ; et le directeur de la recherche relit la carte selon la règle qu'elle applique. (a) Étape 1 : les
     anciens noms comprennent la société absorbée qui forme le métier, gardés seulement s'ils sont écrits ; étape
     3b : un ancien nom relevé comme élément est retiré (comme un métier ou un sous-marché). (b) Relecteur : il voit
     les anciens noms et la date de chaque phrase (le document le plus récent fait foi), la règle des décisions lui
     est donnée (il ne relève plus une décision qui l'applique ; « classement » conteste une donnée : métier, statut,
     stade), un marché est soutenu par son sens ; le code refuse un marché non soutenu hors d'une ligne propre et un
     double compte hors des lignes ; la mesure par erreurs injectées injecte un marché entier (champs compris) sur
     une ligne propre — elle changeait le libellé sans changer la clé ; l'oubli injecté retire une ligne (ligne
     propre, à défaut un métier), plus un produit d'un métier en bloc. (c) En route : la société absorbée passe dans
     un champ à part (`societes_absorbees`) — la première forme (« anciens noms » seuls) rangeait aussi Cursor, un
     produit vendu, et perdait sa ligne ; le code la refuse si la phrase du métier la nomme. Les anciens noms
     comprennent les anciens marchés ou plateformes (Gaming, ProViz, Automotive pour Edge). Un article en tête d'un
     sous-marché est retiré avant la vérification.
   - **Mesures du lot 4b bis** (`mesures/2026-12-13-lot4b-bis/`, hors dossier, ≈ 0,10 $) : SpaceX 4/4 xAI rangée
     comme ancien nom, Cursor gardé, structure juste ; NVDA 2 relevés identiques ; RVMD 7/8 puis 6/8 (instabilité
     du classement, hors de ce lot) ; relecteur sur les cartes rangées : NVDA 5 remarques (au lieu de 40), RVMD 0,
     SpaceX 1 (xAI). `check_carte` 129/0, `negatif_carte` 123/123, suite 8126 (rouge connu).
5. **Relecture conversationnelle de la carte** — *arbitré par l'utilisateur le 2026-12-13, APRÈS la clôture du
   lot 4* (décision A/B/C rendue, NVDA, RVMD, SpaceX rejoués sur le parcours v6) ; remplace l'écran
   `CarteEmetteur.js` et tient G7/G10 sur de vraies cartes. Principe validé :
   - **Le chat est l'interface, pas la source de vérité** : toute modification de la carte est un **geste typé**
     (déplacer une ligne, fusionner, scinder, renommer, sortir du « non classé », ajouter/compléter un débat), daté,
     motivé, rangé au PV ; le modèle **propose** des gestes, l'utilisateur confirme d'un clic, le code applique.
   - **Glisser-déposer pour la forme** (gratuit, déterministe : ranger, fusionner par dépôt, vider le bac « non
     classé ») ; **chat pour le fond** : « pourquoi cette ligne ? » (réponse citant les pièces de M3), « il manque X »
     (demande ciblée à M2, la ligne revient à confirmer), formulation des débats. Modèle : Flash, comme tout V3.
   - **Journal des corrections = mesure** : il chiffre le taux d'erreur qui lève l'interrupteur
     `lecture_humaine.carte` ; chaque correction est qualifiée « propre au dossier » ou « cause de méthode à
     corriger » (corriger la cause, jamais l'exemple).
   - **Gestes rejoués sur une carte relancée** (G4) : appliqués par-dessus la nouvelle version ; un geste qui ne
     s'applique plus est un conflit nommé, jamais avalé.
   - **Garde-fou** : l'écran n'excuse pas le défaut du modèle ; le grain de la carte se règle au lot 4, pas par
     correction manuelle.
   Avant la spec du lot : maquette cliquable (arbre à gauche, bac « non classé », débats + chat à droite) à valider.
### Relecture G7 de l'utilisateur (2026-12-15) — NVDA 548, RVMD 549, SpaceX 550

- **Axes de suivi (principe neuf, vaut pour toutes les sociétés)** : on modélise selon l'axe que la société choisit
  pour son reporting (métiers / segments) ; un autre axe (géographie — la Chine pour NVDA ; type de client — les
  neoclouds) **n'entre pas dans le découpage ni dans la valorisation**, mais on le suit et on le chiffre au mieux :
  il informe les hypothèses de croissance des lignes principales. Les axes de suivi sont **souples** (pas seulement
  géographiques) et **non exhaustifs** (on ne suit pas tous les types de clients). Remplace, dans la réponse à Q1,
  « l'autre axe devient un débat ». Conséquence à instruire : le champ « où » du classement (3c) ne doit plus créer
  de ligne sur un métier qui ne publie pas par géographie (RVMD « PDAC 2L+ EU » ; NVDA « Hopper × China ») — il
  nourrit un axe de suivi.
- **Hugging Face** : débat jugé bon ; sera vite fondue dans une autre ligne (taille trop faible pour un reporting à
  part).
- **RVMD** : débats jugés bons ; manques difficiles à juger hors expertise biotech.
- **Écran** : chaque section de la page Émetteurs repliable d'un clic, repliée par défaut (fait le 2026-12-15) ;
  débats lisibles sur plusieurs lignes (fait) et **point d'arrivée du mouvement proposé** (pas seulement les lignes
  touchées) — le contrat du débat ne le porte pas encore : à construire.
- **SpaceX** : découpage peu clair à la lecture → **tableau de lignes** réorganisable au glisser-déposer (déplacer,
  modifier, changer de niveau, supprimer). Maquette sans enregistrement livrée le 2026-12-15 dans la carte
  (`TableauLignes.js`, journal des gestes typés affiché) : c'est la maquette cliquable du lot 5, à valider.

### Arbitrages du 2026-12-18 (suite de la relecture G7) — lot 4c, contrat de la carte 2.1.0

- **Axes de suivi** : une rubrique de la carte, à côté des débats. Un axe = l'angle (libre : géographie, type de
  client, partenaire…), son nom, le paramètre suivi, les lignes dont il informe les hypothèses, l'effet sur leur
  prévision (une phrase), le dernier point publié cité mot pour mot. **Aucun plafond** : le modèle propose ceux dont
  la thèse dépend, **l'utilisateur les arbitre** à la validation (retient, écarte, ajoute les siens) et limite
  lui-même leur nombre. Un axe ne crée jamais de ligne et ne s'additionne pas au total. M6 nomme les axes et relève
  le dernier chiffre publié ; le suivi dans le temps et le chiffrage relèvent de M7-M8.
- **La zone géographique ne fait plus une ligne** : le champ « où » du classement devient un paramètre de
  l'élément (comme la précision), hors de l'identité de la ligne. Une société qui publie par géographie l'exprime
  dans ses métiers ou sous-marchés, jamais dans une ligne de produit. RVMD « daraxonrasib × PDAC 2L+ EU » redevient
  « daraxonrasib × PDAC 2L+ » ; NVDA « Hopper × China » perd sa zone ; la Chine vit dans un axe.
- **Débat ≠ axe** : un débat se tranche (« Hugging Face mérite-t-elle une ligne ? »), un axe se suit (« combien pèse
  la Chine ce trimestre ? »). Le partage de valeur avec un partenaire (BeOne, BMS) est un **débat**, qui peut donner
  ensuite un axe de suivi.
- **Point d'arrivée d'un débat (option a)** : le débat porte les gestes qu'il propose, dans le vocabulaire du tableau
  (fondre une ligne dans une autre, la scinder, créer une ligne depuis l'inventaire, la déplacer sous un autre
  parent, la renommer) ; le code les applique à une copie des lignes et montre l'avant et l'après.
- **NVDA** : les neoclouds informent **ACIE** (« AI Clouds, Industrial, and Enterprise »), pas Hyperscale.
- Découpages NVDA et RVMD proposés le 2026-12-15 : acceptés.

- **Livré le 2026-12-18** (commits 79b2030, 00b7f22 et suivant) : contrat 2.1.0, référentiel 2.2.1. `check_carte`
  152/0, `negatif_carte` 142/142, `negatif_carte_dossier` 85/85, suite 8150 (seul rouge : `check_signature_modele_persist`,
  données RVMD de la valorisation, déjà rouge le 2026-12-13). Le code refuse aussi un point d'arrivée qui ne change
  rien aux lignes (même nom, même niveau, même parente). Relevés (`mesures/2026-12-18-lot4c/`, ≈ 0,05 $ en tout) :
  NVDA 585, RVMD 583 (par la tâche de fond), SpaceX 584. **Constats** : la zone ne fait plus de ligne (RVMD
  « daraxonrasib × PDAC 2L+ » unique ; Europe et Japon en axes ; NVDA « Hopper » porte « China » en paramètre) ;
  les points d'arrivée s'appliquent (Hugging Face fondue dans Data Center ; ACIE scindée ; Cursor fondu dans SI).
  Sans plafond, le modèle propose beaucoup d'axes (NVDA 8, SpaceX 12, RVMD 7) dont une partie sont des **moteurs
  d'une seule ligne** (annonceurs de X, abonnés Grok, OEM des PC RTX) ou l'**issue d'un accord** malgré la consigne
  (clôture du spectre 800 MHz) ; les neoclouds informent encore Hyperscale ET ACIE (à corriger à la validation).
  Le vocabulaire des gestes ne sait pas dire « ce débat se suit en axe » (BeOne : le modèle a proposé un geste sans
  effet, désormais refusé).

### Arbitrages du 2026-12-19 — référentiel 2.4.0

- **Axes** : consigne resserrée (un axe concerne au moins deux lignes ou un paramètre non publié ; le moteur d'une
  seule ligne relève de ses hypothèses) — insuffisante seule (SpaceX 587 : 11 axes dont 6 sur la seule ligne SI) ;
  l'écran **trie** : axes qui traversent au moins deux lignes, puis, repliés, les moteurs d'une seule ligne (un vrai
  axe sur une ligne reste possible : neoclouds → ACIE). Aucun filtre par le code.
- **Geste « suivre »** : un débat peut conclure en un axe de suivi, lignes inchangées (SpaceX : partage de la valeur
  avec EchoStar → suivi pour Starlink Mobile).
- **La géographie n'est pas un axe par principe** (mise en garde de l'utilisateur : une société découpée par zones a
  ses produits en axes). Constat : la consigne des métiers disait « activités », et le plancher lisait la ventilation
  par produits avant les secteurs opérationnels. Correction : le modèle voit TOUS les découpages publiés des comptes
  (secteurs opérationnels, ventilation par produits), suit celui des documents les plus récents ; un métier peut
  être une zone ; le code retient le découpage que les métiers reprennent le plus (égalité : `axes_plancher`) et
  refuse, nommé, un segment d'un autre (double compte). L'ordre `axes_plancher` est gardé : mesuré à blanc, chez
  NVDA les secteurs opérationnels portent encore l'ancien découpage (Compute & Networking / Graphics).
- **Maquette du tableau des lignes : VALIDÉE** (tableau à gauche, débats et axes à droite, trois niveaux, un motif
  par validation). Prochain : spécification puis construction du lot 5.

### Spécification du lot 5 — VALIDÉE le 2026-12-19

**Ce que ferait un vrai fonds.** L'analyste produit le découpage ; le gérant le corrige en séance ; le
procès-verbal garde **l'avant, chaque correction et son motif**. Au trimestre suivant, l'analyste refait son
travail sur les nouveaux documents et **réapplique les décisions du comité** ; une décision devenue sans objet
(la ligne a disparu, a été renommée par la société) est **remontée au comité**, jamais oubliée en silence. Le
directeur de la recherche compte les corrections : celles qui tiennent au dossier (un cas particulier) et celles
qui trahissent un défaut de méthode (à corriger pour tout le portefeuille).

**Découpage proposé en deux lots** (le chat seul coûte des appels au modèle ; le reste est gratuit et déterministe) :

- **5a — les corrections enregistrées et rejouées (gratuit).**
  1. *Le vocabulaire* : les gestes du tableau validé sont ceux des débats (fondre, scinder, créer depuis
     l'inventaire, déplacer — qui couvre le changement de niveau —, renommer, suivre) plus **retirer** (la ligne
     sort du tableau ; son élément reste à l'inventaire, décision « dans son métier ») et **rattacher** (un élément
     non classé reçoit un métier). Chacun désigne les lignes par leur clé, jamais par leur position.
  2. *Le rangement* : les gestes font partie de la validation (même lot signé, un motif par validation, comme la
     maquette validée), dans l'ordre joué, chacun **qualifié** « propre au dossier » ou « cause de méthode ». Le
     code les rejoue sur la carte vue avant de ranger (un geste qui ne s'applique pas fait refuser la validation,
     motif nommé). Aucune table neuve : la validation est déjà un document en ajout seul (contrat 2.2.0).
  3. *La carte retenue* = la carte relevée + les gestes de la validation en vigueur. C'est elle que M7 lira ;
     l'écran montre côte à côte ce que le système a proposé et ce qui est retenu.
  4. *Le rejeu sur une carte relevée de nouveau* (G4) : les gestes de la dernière validation sont appliqués, un par
     un, à la nouvelle carte. Un geste qui ne s'applique plus (ligne disparue, déjà fondue, renommée par la société)
     est un **conflit nommé**, montré à la relecture : vous le reprenez ou l'abandonnez — jamais avalé. Un geste
     devenu inutile (la nouvelle carte fait déjà ce qu'il faisait) est dit « déjà acquis » et n'est pas rejoué.
  5. *La mesure* (le journal des corrections) : par carte, le nombre de lignes touchées par un geste « cause de
     méthode », rapporté au nombre de lignes. Elle s'affiche par titre et pour le portefeuille ; c'est elle qui,
     plus tard, justifiera de couper l'arrêt pour relecture (interrupteur de l'étude) — pas ce lot.
  6. *L'écran* : le tableau de la maquette devient réel (enregistrement à la validation) ; le bac des non classés ;
     la file des conflits en tête quand il y en a.
- **5b — le chat (payant, modèle Flash).** « Pourquoi cette ligne ? » : réponse citant les pièces de M3 ; « il
  manque X » : une demande ciblée à la collecte (M2, recherche ciblée du lot 4), et la ligne revient à confirmer ;
  le chat **propose** des gestes du même vocabulaire, que vous confirmez d'un clic, et le code applique. Rien ne
  passe du chat à la carte sans geste confirmé.

**Garde-fous** (déjà arbitrés) : l'écran n'excuse pas le défaut du modèle — une correction « cause de méthode »
ouvre une correction de la méthode, pas une habitude de corriger à la main ; le grain de la carte se règle au
relevé.

**Acceptation proposée** : 5a — sur NVDA, RVMD et SpaceX, une validation avec gestes jouée à l'écran ; la carte
relevée de nouveau (même référentiel) rejoue tous les gestes sans conflit ; une carte fictive où une ligne a disparu
montre le conflit nommé ; la mesure affichée. Contrôles et tests négatifs : `check_carte` (gestes, rejeu, conflits),
`check_carte_persist` (validation avec gestes en base). 5b — une question « pourquoi » et une demande « il manque »
jouées sur un vrai dossier.

**Réponses de l'utilisateur (2026-12-19)** : (1) les corrections d'abord (5a), le chat ensuite (5b) ; (2) chaque
correction est qualifiée d'un clic, « propre au dossier » ou « cause de méthode » ; (3) une correction qui ne
s'applique plus au trimestre suivant est **tranchée par l'utilisateur** (montrée nommée en tête de la relecture,
reprise ou abandonnée), jamais abandonnée d'elle-même.

**Lot 5a CONSTRUIT le 2026-12-19** (contrat 2.2.0, référentiel 2.5.0 ; détail : `app/modules/carte/ARCHITECTURE.md`).
Précisé à la construction : (1) un débat proposé par le modèle ne peut ni retirer ni rattacher (consigne des débats
inchangée — aucune carte n'est refaite par ce lot) ; (2) une correction qui ne change rien est refusée à la
validation, et « déjà acquise » au rejeu (elle n'a pas à être reprise) ; (3) l'ordre des lignes sous une même
parente n'est pas une correction ; (4) le tableau affiché est toujours celui que rend le serveur (route d'aperçu,
rien d'écrit) — l'écran ne recalcule rien. Reste à faire : l'acceptation à l'écran (NVDA, RVMD, SpaceX) après le
déploiement du frontend (bloqué par le disque) ; la mesure agrégée sur le portefeuille.


**Acceptation de 5a à l'écran (2026-12-19)** : NVDA validée par l'utilisateur (validation rang 461, carte 620) —
« ça me convient » — mais **sans aucune correction** : ni le rejeu ni le conflit ne sont éprouvés par elle. RVMD et
SpaceX à faire plus tard par l'utilisateur, avec au moins une correction (RVMD : la ligne « EU » de daraxonrasib).

### Spécification du lot 5b (le chat) — VALIDÉE le 2026-12-19 (proposée et validée le même jour)

Maquette cliquable sur la vraie carte NVDA (rang 620) : https://claude.ai/artifact/ARpoPzjUYTHpiiMKBrNden (rien
d'enregistré, aucun appel au modèle ; les textes de l'analyste y sont écrits à la main, les citations sont les vraies).

**Ce que ferait un vrai fonds.** En séance, le gérant demande à l'analyste « pourquoi cette ligne ? » : l'analyste
répond la pièce sous les yeux, pas de mémoire. « Il manque X » : l'analyste ne l'ajoute pas au tableau sur parole ;
il va chercher le document, refait son travail, et revient. L'analyste peut proposer de déplacer une ligne ; c'est
le gérant qui décide, et le procès-verbal garde la décision, pas la conversation.

**Proposé :**
1. *« Pourquoi ? »* — un clic sur une ligne (ou une question libre) : le modèle (Flash) reçoit la carte, la ligne et
   les pièces qu'elle cite (texte de M3 autour des lignes citées) ; il répond en citant ses pièces par leur clé et
   leurs lignes, **le code retrouve chaque extrait mot pour mot** (#126, #141) ; une réponse dont un extrait ne se
   retrouve pas est renvoyée une fois (#101), puis montrée avec la mention « citation non retrouvée ». Coût estimé :
   ≈ 0,002 $ la question.
2. *« Il manque X »* — si aucune pièce du dossier ne nomme X, le chat le dit et propose une **recherche ciblée**
   (M2, `Demande.sujet` = X, la même que celle du lot 4) que vous lancez d'un clic. Les documents arrivés, **la carte
   est relevée de nouveau** (sa clé a changé) et vos corrections sont rejouées dessus (5a, conflits nommés). La
   réponse revient dans le fil : où le relevé a rangé X. Si X reste hors du tableau et que vous le voulez en ligne,
   le chat propose « créer » (point 3). Pourquoi relever plutôt qu'ajouter : un manque que le relevé ne corrige pas
   avec le document en main est une **cause de méthode** à corriger pour toutes les sociétés, pas une ligne à
   ajouter à la main (garde-fou « l'écran n'excuse pas le défaut du modèle »).
3. *Les corrections proposées* — le chat ne propose que le vocabulaire de 5a (fondre, scinder, créer, déplacer,
   renommer, retirer, rattacher, suivre), désigné par clé ; **le code les rejoue avant de les montrer** (une
   correction impossible ou sans effet n'est pas montrée). Montrée avec l'avant / après rendus par le serveur
   (route d'aperçu de 5a). Vous la **qualifiez** (dossier / méthode) puis confirmez : elle entre au journal de la
   validation en cours, exactement comme un glisser-déposer. Le modèle ne qualifie pas.
4. *Ce qui est gardé* — **pas la conversation** : ce qui compte est rangé ailleurs (corrections dans la validation,
   demandes dans le journal de M2, dépense déclarée comme toute lecture). Le fil vit le temps de la relecture.
5. *Le budget* — un plafond de dépense du chat par carte entre deux validations, au référentiel (proposé : 0,50 $) ;
   au-delà, le chat se tait en le disant.

**Questions à trancher** : (a) relever de nouveau après « il manque » (proposé) ou laisser le chat créer la ligne
sur le document trouvé ; (b) ne pas garder la conversation (proposé) ou la ranger avec la validation ; (c) le
plafond de 0,50 $ par carte.

**Acceptation proposée** : sur NVDA, une question « pourquoi » dont chaque extrait est retrouvé par le code ; un
« il manque » joué jusqu'au relevé (documents demandés, carte relevée, corrections rejouées, réponse dans le fil) ;
une correction proposée par le chat, qualifiée, confirmée, rangée dans une validation. Contrôles et tests négatifs :
citation non retrouvée → renvoyée puis signalée ; correction impossible → jamais montrée ; plafond tenu.

**Arbitrages du 2026-12-19 (« Ok continue »)** : (a) relever de nouveau après « il manque » ; (b) la conversation
n'est pas gardée ; (c) plafond 0,50 $ par société entre deux validations. Et pour l'écran : la zone de saisie
proche du haut au début, qui descend avec la discussion jusqu'à la hauteur de l'écran de l'appareil (le fil défile
au-delà).

**Découpage de la construction** : **5b-1** (le chat : « pourquoi ? », corrections proposées — aucune collecte) puis
**5b-2** (« il manque X » : il faut qu'une recherche demandée depuis l'écran soit lancée par la tâche de fond, et
qu'une carte DÉJÀ VALIDÉE soit relevée de nouveau à l'arrivée des documents — aujourd'hui une carte relue n'est
jamais refaite d'elle-même : `releve_si_perimee`).

**Lot 5b-1 CONSTRUIT le 2026-12-19** (contrat 2.3.0, référentiel 2.6.0, migration 069 `profits_chat` ; détail :
`app/modules/carte/ARCHITECTURE.md`). Précisé à la construction : (1) seule la dépense de chaque question est rangée,
avec sa mesure (renvoyée, citations non retrouvées, propositions montrées / écartées) — la base refuse un texte ;
(2) le plafond repart à chaque validation ; (3) une proposition est rejouée APRÈS vos corrections en cours, et
écartée (motif nommé, sans renvoi) si elle ne s'applique pas ou ne change rien ; (4) la section `chat` du référentiel
ne refait aucune carte. Contrôles : `check_carte_chat` 45/0 (négatif 31/31), `check_carte_api` 28/0 (négatif 31/31),
`check_carte_persist` [B6] (négatif : partie 1 6/6, partie 2 34/34 — deux trous trouvés par lui et fermés : un champ
absent rendait le CHECK NULL, donc accepté ; la dépense web négative n'était pas éprouvée).
**Déployé le 2026-12-19 (commit dc50d0a, backend et écran)** ; essai réel sur NVDA (« pourquoi Hugging Face… ? »,
0,0005 $) : réponse sourcée, 4 citations toutes retrouvées mot pour mot, aucun renvoi ; une proposition
« rattacher Hugging Face à Data Center » écartée à juste titre (rattacher ne vaut que pour un élément de
l'inventaire ; Hugging Face est un métier : le geste juste serait « fondre » ou « deplacer ») — à surveiller à
l'acceptation : si le modèle confond encore les gestes, préciser la consigne (ce que chaque geste peut viser).
**Lot 5b-2 CONSTRUIT le 2026-12-19** (« continue en attendant mes tests » ; contrat 2.4.0, référentiel 2.7.0, migration
070 `profits_recherches`). Précisé à la construction :
(1) *Le chat propose, le code filtre* : le modèle peut nommer ce qui manque (champ `manque`) ; la recherche n'est
proposée que si c'est un sujet pour la collecte (nom court), que la carte ne le range nulle part (même règle que le
contrôle d'exhaustivité) et qu'aucune pièce montrée ne le nomme — sinon écartée, motif nommé, sans renvoi.
(2) *Votre clic* (`POST …/carte/recherche`, gratuit) range la demande ; refusée avant si la carte a été refaite, si la
carte la range déjà, **si les documents du dossier la nomment déjà** (recherche M3 dans tout le dossier : un document ne
manque pas, le relevé l'a manqué — une cause de méthode, garde-fou « l'écran n'excuse pas le défaut du modèle »), si la
collecte l'a déjà cherchée, si elle est déjà demandée, ou au-delà de `chat.recherches_max` (3) entre deux validations.
(3) *La tâche de fond* : la demande entre dans les demandes de la carte (genre de la demande « par métier », sujet = X) ;
le pas de la carte se rouvre et la lance, même carte validée (hors pause de dépense) ; ses documents lus, la carte est
relevée **une fois** (la recherche est rattachée au RANG de la carte vue : une carte relevée à l'identique a la même
empreinte) ; votre relecture est redemandée, vos corrections rejouées (5a, conflits nommés).
(4) *La réponse revient* sous le chat, « Vos recherches ciblées » : état de la collecte, puis où la carte relevée range X
(une ligne ; l'inventaire hors lignes → « créer » au tableau ; nulle part alors qu'un document est arrivé → cause de
méthode probable).
Contrôles : `check_carte_chat` [H7-H9] (négatif 49/49), `check_carte_dossier` [X] (bout en bout par le déclencheur),
`check_carte_persist` [B7].
**À savoir pour l'acceptation sur NVDA** : le dossier NVDA est arrêté depuis le 2026-12-12 (« carte » en échec deux fois
sous la méthode 1.11.0, réponse coupée) ; les cartes rangées depuis l'ont été par l'outil de mesure. La tâche de fond ne
lancera rien tant que vous n'aurez pas relancé le pas (écran de l'étude) — la relance relèvera la carte sous la méthode
en vigueur (≈ 0,02 $), puis votre recherche partira au passage suivant.

6. **Acceptation** puis suppression de l'inventaire de l'ancien code.
