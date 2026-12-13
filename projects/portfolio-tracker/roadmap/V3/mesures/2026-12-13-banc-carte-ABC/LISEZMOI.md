# Banc A/B/C de la carte (M6 lot 4) — 2026-12-13

Hors dossier : transaction annulée, rien rangé ni déclaré. Une seule lecture par variante (sauf A+C, deux).
Dépense totale ≈ 0,06 $ (DeepSeek V4.1-Flash-1017). Lancement : `docker run … python -I variante.py TICKER VARIANTE PLAFOND`
(code du dépôt monté sur /app, ce dossier sur /scratch).

Variantes : `actuel` (référentiel 1.12.0) · `A` (pages produits retirées de la lecture en entier, elles ne passent plus
que par les expressions) · `A_annuel` (A + section « Item 1. Business » du 10-K en entier) · `B` (approché : seules les
pages d'accueil de métier déjà collectées — networking/, data-center/products/, geforce/graphics-cards/) · `C` (forme
métier → marchés → gammes, aplatie par le banc en lignes métier × marché ; gammes imprimées à part) · `A_C`.

| NVDA | lignes | non classées | lignes propres | coût |
|---|---|---|---|---|
| actuel | 80 | 75 | 3 | 0,013 $ |
| B | échec (réponse coupée à 16 000 jetons) | – | – | 0,0095 $ |
| A | 31 | 0 | 13 (produits ET métiers mêlés : double compte) | 0,005 $ |
| A_annuel | 43 | 24 | 6 | 0,008 $ |
| C | 6 | 0 | 3 (Data Center×Hyperscale, Edge Computing, Hugging Face ; ACIE perdu) | 0,004 $ |
| A_C (×2, identiques) | 6 | 2 (garde « segment découpé deux fois ») | 1 | 0,001-0,003 $ |

RVMD : A et B sans effet (un seul métier publié → demande générique). `actuel` = 18 lignes, 5 propres (RASONQUE PDAC
États-Unis, UE, Japon, NSCLC ; zoldonrasib CRC), proche du juste. `C` = molécules rangées en « gammes » d'un métier
« RAS(ON) Inhibitors » : refusées (nom absent des passages) — en partie artefact de l'aplatissement du banc, mais la
forme en arbre range mal une biotech.

Constat hors A/B/C : NVDA a changé sa présentation au T3 FY27 (8-K : Data Center découpé Hyperscale / ACIE ; Edge
Computing = PC, consoles, stations de travail, AI-RAN, robotique, automobile). Les « quatre marchés » du 10-K sont
périmés ; le montrer en entier (A_annuel) mélange les deux structures. Les comptes de M4 portent déjà la structure
récente (axe « activites » : Data Center, Edge Computing).

## Second banc — la nouvelle approche (`nouvelle.py`, même jour, ≈ 0,033 $)

Forme unique en arbre (niveau 1 = métiers des comptes de M4 fournis par le code : axe « activites », sinon « secteurs »,
sinon la société), profondeur fixée par la règle de finesse (Q1 → a) ; documents de synthèse d'abord (ouverture de la
section Activité du document annuel, 25 000 car., en dernier) ; boucle de correction d'un tour ; puis classement
existant ; puis tour de saturation avec les pages produits (le modèle ne rend que ce qui manque). Deux passages par société.

| | arbre du modèle | après le classement existant | saturation (pages produits) |
|---|---|---|---|
| NVDA 1 | Data Center → Hyperscale ■, ACIE ■, générations ·, Chine ■×3 ; Edge → RTX Spark ■, Alpamayo ■ ; Hugging Face ■ | 16 lignes sur 23 non classées (garde du double découpage : client ET Chine) | 28 ajouts, 11 « lignes propres » (produits avec phrase marketing) |
| NVDA 2 | idem Data Center ; Edge Computing SANS aucune ligne (trou) | idem, 16 non classées | 37 ajouts, 19 « lignes propres » |
| RVMD 1 | RASONQUE × 5 indications, pumitamig ; zoldonrasib, elironrasib et précliniques ABSENTS | 7 noms de liste non couverts | 0 ajout (pages de 298 car.) |
| RVMD 2 | complet : RASONQUE, zoldonrasib × 4 (phase 3), elironrasib, précliniques hors modèle, pumitamig rattaché | 0 nom non couvert | 0 ajout |
| SpaceX 1-2 | Connectivity (Starlink ·, Starlink Mobile ■), SI (Grok, Cursor, X, infra) ; métier « Space » ABSENT (pas dans les comptes classés) | « Space » non couvert (liste du document) | 0 ajout |

Boucle de correction : NVDA 3 nœuds refusés → 0 après un tour (les deux passages) ; RVMD, SpaceX : rien à corriger.
Constats : (1) l'arbre du modèle est meilleur que le classement qui le suit ; (2) un métier sans ligne laisse un trou
(Edge NVDA 2, Starlink SpaceX) → une ligne « reste du métier » systématique ; (3) les métiers du code sont un plancher,
pas un plafond (SpaceX « Space ») ; (4) la saturation par les pages produits ne s'arrête jamais en noms (NVDA) mais
n'ajoute aucune ligne utile ; (5) deux lectures des mêmes documents divergent (RVMD) : l'union des deux et le contrôle
contre les listes ont rattrapé l'oubli. Défaut de collecte vu : le 10-Q de SpaceX rangé au genre « liste des programmes ».

## Troisième banc — le parcours en quatre étapes (`parcours.py`, arbitrages de l'utilisateur, ≈ 0,070 $)

1 métiers (synthèse, le plus récent fait foi, plancher des comptes) · 2 pages produits : métier manquant ? (candidat
cartographié jusqu'au bout, à valider) · 3a niveau produit envisageable ? 3b inventaire (détaillé ou gammes, 2 lectures,
union) · 4 décision par élément sur critère prouvé dans un document financier. Deux parcours par société.

- **Étape 1 : la meilleure de tous les bancs.** NVDA : Data Center (ancien nom Compute & Networking), Edge Computing
  (anciens Graphics, Gaming…), Hugging Face en construction — identique sur deux parcours. SpaceX : « Space » trouvé
  (absent des comptes classés), plus « Starlink Mobile » en construction (discutable : dans Connectivity). RVMD : un métier.
- **Étape 2 :** NVDA, les deux fois, un faux candidat « GeForce / Gaming » (le modèle ne voyait que les NOMS des métiers,
  pas leur définition : Edge Computing contient PC et consoles). Le test « cité dans un document financier » ne départage
  pas (l'ancien 10-K le cite).
- **Étape 3a : mal calibrée dans les deux sens.** NVDA Data Center « détaillé » (sous-marchés par client confondus avec
  des produits) ; RVMD « gammes » (une biotech doit être détaillée).
- **Étape 3b :** inventaire NVDA instable (61 et 71 écarts sur ~105 entre les deux lectures) ; RVMD 0-3, SpaceX 6-8.
- **Étape 4 : critères trop lâches.** NVDA : 11 à 14 lignes propres dans Data Center (Blackwell Ultra, Rubin, AI
  Enterprise, NVLink Fusion…), 7-8 dans Edge (DLSS 5, Halos…) ; « stade_avance » pris pour « lancé », « chiffres_publies »
  pour « cité comme moteur de croissance » ; Hyperscale et ACIE absents comme lignes. RVMD : RMC-5127 (phase 1/2) « stade
  avancé » au 1er parcours, puis RASONQUE seul au 2nd. SpaceX : bon (Starlink service / kits, chiffrés séparément ;
  accords de spectre ; Space en bloc).
- Défauts du banc : éléments de SpaceX « SI » non rattachés au métier « Super Intelligence (SI) » (comparaison de noms).

## Quatrième et cinquième bancs — parcours v2 puis v3 (≈ 0,085 $)

`parcours2.py` (corrections validées : définitions des métiers à l'étape 2, étape 3a = choix du découpage
produits / sous-marchés publiés / bloc, critères de l'étape 4 vérifiés par le code, produit chiffré dans un métier
découpé par sous-marchés → débat, rattachement par alias). `parcours3.py` ajoute : fusion des noms d'un même produit,
une entrée par produit × marché, métier et sous-marchés retirés de l'inventaire, gammes listées pour les métiers en bloc.

| | v2 | v3 |
|---|---|---|
| NVDA | **carte juste et stable** : Data Center × {Hyperscale, ACIE}, Edge en bloc, Hugging Face en construction ; 0 ligne propre de produit ; débats Hyperscale (artefact), Hugging Face | mêmes lignes, stables ; débats justes (Vera Rubin ~20 Md$, Hopper Chine, Groq) ; inventaire redevenu gros (45–60 références) et instable (14–21 écarts), sans effet sur les lignes |
| SpaceX | **juste et stable** : Space en bloc, Connectivity × {service Starlink, kits}, SI par produits ; 0 ligne propre (montants agrégés refusés par la garde) | instable : 2 puis 5 lignes propres en SI ; la garde « chiffres publiés » laisse passer Grok avec le montant de Cursor dans la même phrase ; « clients grand public et entreprises » accepté comme marché distinct |
| RVMD | métier « RAS(ON) Inhibitors » détaillé, 32 entrées (marque / générique / code non fusionnés), **0 ligne propre** (modèle trop prudent) | **cassé** : l'étape 1 nomme le métier d'après le produit (« RASONQUE® (daraxonrasib) »), la règle « métier pas un élément » retire alors 24 entrées sur 26 |

Leçon : les étapes 1 à 3a sont justes quand l'étape 1 l'est ; l'étape 4 (jugement « ligne propre ») n'est pas
vérifiable par le code (une garde voit la structure de la phrase, pas à quoi le montant se rapporte) et bascule d'un
passage à l'autre. Piste : la structure décide (métier détaillé → chaque produit × marché vendu ou en phase 2+ est une
ligne, décidé par le code depuis l'inventaire ; métier en bloc ou par sous-marchés → aucun produit en ligne, le
modèle ne propose que des débats).

## Sixième banc — v4 « la structure décide », RVMD seul, deux passages (≈ 0,017 $)

`parcours4.py` : lignes décidées par le code d'après le découpage (métier par produits : vendu, phase 2+, dépôt ou
autorisation, accord signé → ligne ; reste → plateforme ; métier en bloc ou par sous-marchés : aucun produit en
ligne) ; le modèle ne propose que les débats ; l'étape 1 n'accepte plus un métier nommé d'après un produit.

Corrigé : métier « RAS(ON) Inhibitors » retrouvé (2/2), molécules fusionnées (8–10 produits), aucune perte
d'entrées, débats pertinents (US/Europe, revenu agrégé). Insatisfaisant : **22 et 14 lignes** pour ≈ 7 attendues.
Trois causes, identiques sur les deux passages :
1. **Une même indication sous plusieurs formulations** (« 2L PDAC », « second line (2L) PDAC », « metastatic
   pancreatic adenocarcinoma who have received at least one prior systemic therapy ») → plusieurs lignes. Cause de
   fond : le marché est recopié mot pour mot, donc dans la formulation de chaque phrase ; la consigne « la plus
   courte » ne suffit pas. Le produit autorisé apparaît ainsi deux fois (vendu, puis « en développement, autorisation »).
2. **Statut « accord signé non conclu » appliqué aux collaborations cliniques** (BMS, Summit…, pumitamig
   d'un partenaire) → fausses lignes.
3. **Marque et nom générique pas toujours fusionnés** (RASONQUE séparé de daraxonrasib au 2ᵉ passage) quand le
   modèle omet `autres_noms`.
Piste : une étape de regroupement : le modèle range les entrées vérifiées en produits (avec leurs autres noms) et en
indications au libellé court standard ; le code vérifie que chaque entrée est rangée une fois et une seule, et la
phrase vérifiée mot pour mot reste la preuve. Statut « accord » réservé aux acquisitions et cessions signées.

## Septième banc — v5 étape de regroupement, RVMD, trois passages (≈ 0,027 $)

`parcours5.py` : étape 3c (le modèle range les entrées vérifiées en produits et en marchés au libellé court ; le code
vérifie que chaque entrée est rangée une fois et une seule, renvoie les anomalies au tour de correction) ; statut d'un
groupe = le plus avancé de ses entrées ; « accord » restreint par la consigne ; passage 3 : « Phase 2 dose » ne vaut
plus phase 2, et étape 3d (le code cherche une phrase produit + deux mots du marché + stade avancé).

| Passage | Lignes | Juste | Faux |
|---|---|---|---|
| 1 | 9 | daraxonrasib (marque et code fusionnés) × PDAC 2L+ vendu, PDAC 1L, PDAC résécable, NSCLC ; zoldonrasib × CRC, NSCLC, PDAC 1L | doublon du produit autorisé (entrée oubliée, contrôle sans tour de correction) ; RMC-5127 « phase 2 » (en fait « dose de phase 2 » = phase 1) |
| 2 | 8 | idem sans le doublon : **la carte qu'un fonds dresserait**, moins elironrasib | RMC-5127 ; elironrasib (phase 3 RASolve 307 lancée) en plateforme |
| 3 | 11 | RMC-5127 corrigé ; une phase 3 de zoldonrasib retrouvée par le code (3d) | une même indication sous deux libellés (« PDAC après traitement » vendu / « PDAC deuxième ligne » phase 3 ; « PDAC » nu) ; pumitamig (molécule d'un partenaire) en « accord signé » ; elironrasib toujours absent |

Le regroupement fonctionne (marque / générique / code fusionnés 3/3, contrôle d'exhaustivité 0 anomalie après
correction) mais le **libellé libre** du marché varie d'un passage à l'autre (langue, granularité), et l'inventaire
reste instable (8 à 25 écarts entre ses deux lectures). Piste : remplacer le libellé libre par un **classement de
chaque entrée dans des champs fixes** (quoi : maladie / usage / type de client ; précision : biomarqueur,
sous-population ; moment : ligne de traitement ou stade du client ; où : région si la société la distingue) ; le code
groupe par champs égaux. Statut « accord » vérifié par le code (acquisition, fusion, licence, « expected to close »
dans la phrase).

## Huitième banc — v6 classement en champs fixes, RVMD, trois passages (≈ 0,026 $)

`parcours6.py` : chaque entrée classée par le modèle en champs fixes (produit, quoi, précision, moment, où) ; le code
groupe (ligne = produit × quoi × moment × où, la précision est un paramètre de la ligne) ; une entrée moins précise se
fond dans le seul groupe compatible ; statut « accord » vérifié par le code sur la phrase (pumitamig écarté 2/2) ;
recherche de stade par le code (3d) resserrée au passage 3 : une seule phrase, « registrational » doit nommer un essai.

**Référence tirée des documents (sans modèle)** : essais de phase 3 nommés — RASolute 302 (daraxonrasib, PDAC 2L+,
autorisé), 303 (daraxonrasib, PDAC 1L), 304 (daraxonrasib, adjuvant), 305 (zoldonrasib, PDAC 1L G12D), 309
(doublet daraxonrasib + zoldonrasib, PDAC 1L G12D), RASolve 301 (daraxonrasib, NSCLC 2L+), 307 (elironrasib, NSCLC
1L G12C), 308 (zoldonrasib, NSCLC 1L G12D), RASonate 312 (zoldonrasib, CRC 1L G12D).

| Passage | Lignes attendues trouvées (sur 8, doublet à part) | Fausses lignes | Cause des fausses lignes |
|---|---|---|---|
| 1 | 7 | 4 | précisions différentes pour un même essai ; recherche 3d trop large (MTAP) |
| 2 | 8 | 3 | fenêtre de deux phrases mêlant deux essais ; « registrational strategy » pris pour un stade ; libellé vide |
| 3 | **7** | **0** | — ; manque elironrasib × NSCLC 1L (le nom du produit est dans la phrase suivant celle de l'essai) |

Le doublet (RASolute 309) n'apparaît dans aucun passage : question de modélisation (ligne propre ou part de zoldonrasib
PDAC 1L), à traiter en débat.

## Neuvième banc — v6 sur NVDA et SpaceX (non-régression), puis v6b (≈ 0,037 $)

- **NVDA (v6, 1 passage)** : aucune régression — Data Center × {Hyperscale, ACIE}, Edge en bloc, Hugging Face en
  construction, aucune ligne de produit ; débats : Chine à part, revenu incertain de Hugging Face, garanties du campus
  SB Energy / OpenAI. Les références ne sont pas regroupées en gammes (51 produits), sans effet sur les lignes.
- **SpaceX (v6, 2 passages)** : Space en bloc, Connectivity × {service, kits}, SI × {Grok, X, Cursor, infrastructure}
  ; **une fausse ligne, sur les deux passages** : l'achat de licences de spectre à EchoStar classé « accord signé »
  (et rangé sous SI). Cause : la définition de l'accord ne distinguait pas l'achat d'un actif (intrant d'un métier) de
  l'achat d'une activité qui a ses propres ventes.
- **v6b** (accord = acquisition d'une activité avec ses ventes, cession ou licence accordée contre paiement ; un achat
  d'actifs est rangé sous le métier qu'il sert, en plateforme) : **SpaceX** sans fausse ligne, le spectre devient un
  débat sous Starlink Mobile ; **RVMD** identique au passage 3 de v6 (7 lignes justes sur 8, 0 fausse) — deux passages
  concordants de la version finale.

Reste connu : elironrasib × NSCLC 1L manquant (RVMD) ; doublet RASolute 309 non relevé ; le contrôle contre les listes
signale à tort « Super Intelligence » (métier nommé « SI ») et les codes RMC-6291 / RMC-9805 (autres noms non transmis
au contrôle) ; métier « Starlink Mobile » en construction discutable (pourrait relever de Connectivity).
