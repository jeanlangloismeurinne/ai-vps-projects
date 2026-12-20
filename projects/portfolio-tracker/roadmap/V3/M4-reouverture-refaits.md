---
id: m4-reouverture-refaits
status: CLOS le 2026-12-20 — lots A, B, C, C bis, C ter, C quater déployés et acceptés en réel ; lot D TRANSFÉRÉ à M8 (décision de l'utilisateur, 2026-12-20) ; à archiver avec M7
created: 2026-12-20
project: portfolio-tracker
role: >
  Réouverture ciblée de M4 (comptes, accepté le 2026-12-05) née du passage réel de M7 (lot 4) : une base de
  classeur fausse parce que M4 ignore les périodes que la société a refaites. Part dans `roadmap/archive/`
  quand ses lignes sont tenues.
---

# M4 rouvert — les périodes refaites par la société

*Ce que ferait un vrai fonds* : quand une société change sa présentation ou reclasse un client d'un sous-marché à
l'autre, elle **refait** les périodes passées et le dit. L'analyste prend toujours **la dernière version publiée**
d'une période, jamais un mélange de l'ancienne et de la nouvelle ; un trimestre se lit tel que la société le publie
(trois mois), et quand il faut le déduire, on le déduit **à l'intérieur d'un même rapport**.

## Ce que le passage réel a montré (NVDA, 2026-12-20, gratuit)

- Au 2ᵉ trimestre FY2027, NVDA a reclassé une société d'ACIE vers Hyperscale et refait les périodes passées.
  Le 10-Q de T2 publie le trimestre seul (Hyperscale 48 710, ACIE 40 313) et le cumul du semestre (91 761 /
  72 508) ; M4 écarte le trimestre seul (« jamais un cumul trimestriel isolé », `knowledge/ventilation.py`) et le
  classeur déduit T2 = semestre (10-Q de T2) − T1 (**10-Q de T1, d'avant le refait** : 37 869 / 37 377) → 53 892 /
  35 131, faux de 5 Md$ ; le raccord se dit pourtant « bouclé » (le total ne bouge pas).
- Le refait se prouve dans les pièces déjà collectées : T1 du 10-Q de T1 + T2 seul ≠ semestre ; T1 refait =
  semestre − T2 seul, **dans le même rapport** = 43 051 (la société publie 43 050 au tableau de raccord). Même
  chose sur les comparatifs : T1 FY2026 refait = 46 428 − 24 168 = 22 260 (publié 17 599 au 10-Q de T1).
- Data Center FY2026 (193 737, 10-K) est rangé `anterieur` et ignoré par le classeur ; Edge FY2026 = la somme
  de ses anciens noms (Gaming, ProViz, Automotive, OEM) = 22 201 ; le tout redonne 215 938 au dollar.
- Le 10-Q de T3 (déposé le 2026-12-09) n'est pas dans les comptes (établis le 2026-12-05).
- NVDA publie un **tableau de raccord** (« Revenue by Market Platform », relations investisseurs) avec tous les
  trimestres FY2025-FY2026 refaits.

## Les lots

- **Lot A (M4, gratuit)** — les cumuls refaits : le relevé lit aussi le trimestre seul ; pour chaque rapport, le
  cumul précédent qu'il implique (cumul − trimestre seul, même rapport) ; s'il diffère de ce qu'un rapport plus
  ancien publiait pour cette période, la cellule « refaite » (origine `refait`, formule et pièces) fait foi et le
  refait est **nommé** (ancien, nouveau, rapports). Contrat de M4 2.6.0 : les comptes se rétablissent d'eux-mêmes.
- **Lot B (M7, gratuit)** — l'ancien découpage : pour une colonne où la ligne n'a pas de montant dans le découpage
  retenu, le montant de l'ancien découpage est repris s'il porte **le même membre** que la ligne, ou s'il est **la
  somme des anciens noms** que la carte donne à la ligne ; marqué « ancien découpage » avec ses pièces ; le raccord
  vérifie la somme ; jamais de répartition au prorata.
- **Lot C — le relevé du courrier (arbitrage du 2026-12-20 : relevé AUTOMATIQUE ; la carte ne se refait pas)** —
  constaté : aucun chemin ne faisait entrer un dépôt postérieur à la collecte (une demande, même clé, n'est collectée
  qu'une fois ; des comptes au pas fait ne se refont que si leur méthode change). *Ce que ferait un vrai fonds* :
  l'analyste relève son courrier ; un rapport trimestriel met à jour les chiffres, il ne redessine pas les métiers.
  (1) **M2** : à chaque passage (hors pause de dépense ; dossier terminé compris, registres seuls), le registre dit son dernier rapport périodique (gratuit) ; s'il n'est
  pas rangé, les travaux déjà répondus des genres du courrier (référentiel) sont relancés, même clé, marqués de ce
  dépôt ; une seule relance par dépôt. (2) **M4** : les comptes portent les pièces qu'ils ont lues ; des pièces
  nouvelles les font rétablir même pas fait. (3) **M6** : un document arrivé par le courrier n'entre pas dans la clé de
  relevé (la structure ne change que si les SEGMENTS publiés changent, ce que la clé lit déjà) ; l'écran de la carte le
  nomme. (4) Plus tard (petit lot, migration) : votre bouton « relever la carte avec ces documents ».
- **Lot C bis — le bouton (2026-12-20 ; migration 073, carte contrat 2.5.0)** — *ce que ferait un vrai fonds* : un
  rapport trimestriel ne fait pas redessiner les métiers d'office ; si l'analyste juge qu'il change sa lecture, il la
  refait, sur SA décision, avec ces documents. Votre clic range une demande qui nomme les documents du courrier non
  lus par la carte en vigueur ; ils entrent dans la clé de relevé ; la carte est relevée une fois au passage suivant
  (≈ 0,02 $, même validée, hors pause), puis votre validation est redemandée (vos corrections rejouées, conflits
  nommés — lot 5a). Choix de construction (à votre relecture) : même permission que vos recherches ciblées ; la
  demande est servie par la première carte rangée après elle ; un courrier arrivé APRÈS elle reste dehors.
- **Lot C ter — une relève part de la carte validée (spécification du 2026-12-20, VALIDÉE avec l'option A)** — voir la section
  « Lot C ter » plus bas.
- **Lot C quater — une ligne garde son identité d'une relève à l'autre (spécification du 2026-12-20, VALIDÉE)** —
  voir la section « Lot C quater » plus bas. Déployé avec le lot C ter (une seule relecture des cartes).
- **Lot D — TRANSFÉRÉ à M8 (décision de l'utilisateur, 2026-12-20)** — le tableau de raccord de la société lu comme
  pièce : son seul effet serait de chiffrer Hyperscale et ACIE FY2026, deux cases vides de poids fort sous un parent
  publié, déjà dans la commande de M8 (recherche ciblée par cellule, avec pièce) ; le construire ici ferait deux
  outils pour une même capacité. M8 devra savoir lire ce genre de tableau (NVDA : « Revenue by Market Platform »).

## Lot C ter — une relève part de la carte validée (spécification du 2026-12-20, VALIDÉE avec l'option A)

**Constaté à l'acceptation du lot C bis (NVDA, 2026-12-20 ; `mesures/2026-12-20-m4-lotCbis/NVDA_carte_1387_vs_620.txt`)** :
votre demande (11:45) est servie au passage suivant (carte 1387, 11:50, 0,017 $, sans échec ; le 10-Q de T3 cité 35
fois). Mais la carte est relue **de zéro** : des 14 axes que la carte 620 proposait (vous en aviez **retenu 3** :
Chine, néoclouds, OpenAI/SB Energy), aucun ne revient sous le même nom (9 proposés) ; 2 débats sur 3 changent. Et
l'écran de validation repart d'une feuille blanche. **Corrigé le même jour (essai gratuit sur la validation du
19-12)** : les **lignes changent aussi** — le modèle redécide le découpage à chaque relève : Edge passe de 6
sous-marchés à « en bloc », « ACIE » devient « AI Clouds, Industrial, & Enterprise » (clé de ligne différente).
Résultat : **aucun de vos 3 axes**, et un débat sur 3, ne serait reconductible. Hyperscale et ACIE ne sont pas des
segments publiés au XBRL (seuls Data Center et Edge le sont) : rien n'ancre leur nom.

*Ce que ferait un vrai fonds* : l'analyste qui reçoit le trimestriel **reprend la note approuvée** par son gérant et
n'y touche que ce que le document change ; il dit « voici ce que le T3 ajoute », pas « voici ma nouvelle note ».
Ce que le gérant a retenu reste retenu tant qu'il ne l'abandonne pas lui-même — même règle que vos corrections du
lot 5a (« reprise, déjà acquise ou abandonnée par vous, jamais perdue en silence »).

**Ce qui change (trois parties ; les deux premières sont gratuites) :**

0. **Le découpage validé reconduit (option A, validée le 2026-12-20 ; code, gratuit, économise un appel)** — sur
   une relève après validation, chaque métier de la carte validée qui recouvre les **mêmes segments publiés** (sans
   segment de part et d'autre : le même nom ou un ancien nom, jamais un nom voisin) garde son découpage et ses
   sous-marchés, pièces comprises ; l'étape 3a n'interroge le modèle que pour les autres (aucun appel s'il n'en
   reste pas). Le découpage ne change donc que si la société change sa présentation (segments publiés différents,
   métier nouveau ou renommé) — ou par votre correction. NVDA : les 3 métiers reconduits (Data Center × {Hyperscale,
   ACIE}, Edge × 6 sous-marchés, Hugging Face), les lignes de vos 3 axes existent de nouveau (le débat Chine vise
   aussi la ligne produit Hopper : elle dépend de l'inventaire, relu comme avant).
1. **Reconduction (code, gratuit)** — sur une carte relevée après votre validation, chaque axe et chaque débat de la
   validation en vigueur est **reconduit** : montré en tête, coché d'avance, marqué « retenu le <date> », avec sa
   pièce d'origine. Condition structurelle : toutes ses lignes (clé [nom, marché]) existent sur la carte relevée ;
   sinon il est montré décoché, motif nommé (« ligne X absente de la carte relevée »), à réécrire ou à abandonner.
   Votre validation suivante dit, pour **chaque** axe et débat précédent, s'il est reconduit ou abandonné ; une
   validation qui en oublie un est refusée (motif nommé). Origine nouvelle `reconduit` (pièce reprise de la
   validation précédente). Les débats restent entre 1 et 3 (contrainte de base) : reconduits et proposés
   ensemble. Vaut pour toute relève (courrier, recherche ciblée, clé changée), pas seulement le bouton.
2. **Lecture qui part de la validation (modèle, même dépense ≈ 0,02 $)** — quand une validation existe, les étapes
   « débats » et « axes de suivi » reçoivent ce que vous avez retenu (« déjà retenus par le gérant : ne pas les
   reproposer ») et ne proposent que des **ajouts**. (Écarté à la construction : « un changement d'un retenu » — de
   même nom, il est structurellement indiscernable d'une répétition ; le changement reste votre geste : abandonner
   le retenu, écrire le vôtre.)
   Gardes de code (structure, jamais le sens) : une proposition qui porte le nom (forme comparable) d'un axe
   reconduit est retirée, signal nommé ; un débat dont le point d'arrivée (gestes) est celui d'un débat reconduit,
   idem. Chaque proposition est marquée par le code « document nouveau » si sa pièce vient d'un document que la
   carte validée n'avait pas lu, « déjà lu » sinon (montrée, jamais refusée : un oubli de la première lecture reste
   utile). Une carte antérieure au contrat 2.6.0 ne gardait pas ses documents lus : la marque se lit alors sur le
   courrier arrivé depuis la carte validée (`dossier.documents_non_lus`) ; une validation antérieure retrouve le
   point d'arrivée de ses débats par leur pièce. Sans validation (première carte, RVMD et SpaceX aujourd'hui) : rien
   ne change.

**Hors champ (nommé)** : l'inventaire et le classement se relisent comme aujourd'hui — les libellés de marché
instables (sur 1387, tous les produits Data Center marqués « AI training [hyperscale] », Cosmos et Isaac GR00T
compris) sont le point ouvert « stabilité du classement » de la reprise ; ils ne changent aucune ligne. Deux
constats annexes, à ranger en « Reste ouvert » : la dépense d'une relève hors du pas du chef (0,017 $) n'entre pas
au compte du dossier ; l'arrêt « carte en échec répété » du 2026-12-12 reste affiché alors que la carte est saine.

**Versions** : carte contrat 2.6.0, référentiel 2.8.0 (consignes débats/axes, exemple JSON — #19/#39) ; aucune
migration (la validation est du JSON ; la contrainte 1-3 débats tient).

**Choix de construction à votre relecture** : (a) reconduits **cochés d'avance** (décocher = abandonner) plutôt qu'à
recocher un par un ; (b) une proposition tirée d'un document « déjà lu » est **montrée, marquée**, pas cachée.

| # | Ligne | Comment on le constate |
|---|---|---|
| T1 | Carte relevée après validation : chaque axe/débat validé dont les lignes existent est reconduit, coché, daté, avec sa pièce | contrôle, société fictive ; NVDA : sur 1387 (relevée avant ce lot) 0/3 axes et 2/3 débats reconductibles — à la prochaine relève, avec le découpage reconduit, 3/3 axes (lignes de métier et de sous-marché) ; le débat Chine vise aussi la ligne produit Hopper, qui dépend de l'inventaire |
| T2 | Ligne disparue : montré décoché, motif nommé ; jamais reconduit en silence | contrôle ; négatif |
| T3 | Validation suivante : chaque axe/débat précédent reconduit ou abandonné, sinon refusée (motif) ; origine `reconduit`, pièce reprise | contrôle ; négatif ; `check_carte_persist` |
| T4 | Étapes débats/axes : la validation leur est montrée ; une proposition au nom d'un axe reconduit ou au point d'arrivée d'un débat reconduit est retirée et nommée | contrôle (modèle simulé) ; négatif |
| T5 | Marque « document nouveau » / « déjà lu » posée par le code d'après les documents de la carte validée | contrôle ; négatif |
| T6 | Sans validation : consignes et résultat inchangés | contrôle ; négatif |
| T7 | NVDA réel, deux relevés hors dossier avec la validation du 19-12 (`mesurer_carte`, rien rangé, ≈ 0,04 $) : propositions peu nombreuses, aucune reprise d'un axe retenu, chaque ajout marqué ; lu en texte | réel |
| T8 | Écran : reconduits en tête, marque des propositions, abandon d'un geste | écran |
| T9 | Découpage : un métier validé (mêmes segments, sans segment le même nom) garde découpage et sous-marchés avec leurs pièces, même si le modèle répondrait autrement ; tous reconduits : aucun appel à l'étape 3a ; un métier renommé est seul demandé | contrôle ; négatif |

## Lot C quater — une ligne garde son identité d'une relève à l'autre (spécification du 2026-12-20, VALIDÉE)

**Constaté (mesure gratuite sur les cartes rangées, `mesures/2026-12-20-m4-lotCter/derive_des_cles.txt`)** : la clé
d'un produit est [nom, ce qu'il traite + le moment], deux champs que l'étape de classement redécide à chaque relève.
De la carte 620 à la 1387, **46 clés sur 50 changent** ; sur les 17 paires de cartes successives des trois titres,
185 clés disparaissent. Exemple : Hopper, sans marché sur 620 (`['hopper','']`), « AI training » sur 1387
(`['hopper','ai training']`) — or Hopper n'est pas une ligne propre (Data Center est découpé par sous-marchés) : son
libellé de marché ne fait aucune ligne du modèle, il change pourtant son identité. Conséquence : votre débat
« Chine » (qui nomme Hopper) n'est pas reconductible, et une correction (lot 5a) sur un tel produit tombe en conflit.
Même dérive sur le nom d'un métier (SpaceX : « Super Intelligence (“SI”) » / « SI »).

*Ce que ferait un vrai fonds* : l'analyste suit **le même produit** d'une note à l'autre, quel que soit le libellé
qu'il lui donne ce trimestre ; il ne prend un produit pour un autre que si le doute est réel, et il le dit.

**Ce qui change (code seul, gratuit ; aucune migration, référentiel inchangé — donc aucune relecture des cartes)** :

1. **Une ligne retrouvée** (`Carte.retrouver`, détenteur unique) : une clé d'une carte précédente absente de la
   carte relevée est cherchée par son **produit** — d'abord le même nom, à défaut un de ses autres noms. Si le
   produit est une **ligne propre** (sur l'une ou l'autre carte : une indication, un marché qui fait une ligne), les
   libellés doivent rester compatibles (les mots de l'un contenus dans l'autre : « AI » / « AI coding »,
   « industrial » / « industrial AI ») ; sinon (produit dans son métier, en plateforme) le libellé n'est qu'une
   description. **Un seul candidat** : la ligne est retrouvée, l'ancienne et la nouvelle clé nommées. **Plusieurs** :
   ambiguë, les candidats nommés, jamais devinée. **Aucun** : absente, comme aujourd'hui.
2. **Où elle sert** : (a) la reconduction de vos axes et débats (lot C ter) : une ligne retrouvée laisse l'axe ou le
   débat reconductible, coché, avec la mention « ligne retrouvée : ancienne → nouvelle » ; reconduit, il porte les
   nouvelles clés ; (b) le rejeu de vos corrections (lot 5a) : la ligne d'une correction (et sa ligne d'arrivée) est
   retrouvée avant d'être appliquée, le sort le dit ; ambiguë ou absente : conflit nommé, comme aujourd'hui.
3. **Le nom d'un métier reconduit** (suite de l'option A) : un métier dont le découpage est reconduit garde le nom
   validé ; le nom que le modèle lui donne cette fois devient un ancien nom (les produits s'y rattachent encore).

**Mesuré à blanc, règle appliquée aux 17 paires** : 132 des 185 clés retrouvées, 9 ambiguës (ex. RVMD
`daraxonrasib` sans marché → trois indications ; NVDA `dgx` → deux DGX), 44 sans équivalent — dont, sur NVDA
620 → 1387, les lignes de sous-marché qu'apporte déjà l'option A, et des produits renommés (GB200 NVL72, IGX).

**Hors champ (nommé)** : un produit renommé sans autre nom commun (« DGX Vera Rubin NVL72 » / « Vera Rubin NVL72 »)
reste absent — le rapprocher par ressemblance de noms serait deviner ; exiger « deux passages identiques » reste
hors de portée (l'inventaire lui-même varie). Vos gestes sur le **classeur** (M7, lot 3 : méthode, hypothèses)
désignent eux aussi une ligne par sa clé et tomberaient en conflit de la même façon — aucun n'existe en production
(0 au 2026-12-20) : à brancher sur `Carte.retrouver` au premier besoin (la carte de référence d'un geste = la carte en
vigueur à sa date), pas avant.

**Versions** : carte contrat 2.7.0 (`Carte.retrouver`, mention « retrouvée » dans la reconduction et les sorts) ;
référentiel inchangé (2.8.0 du lot C ter).

| # | Ligne | Comment on le constate |
|---|---|---|
| Q1 | Même nom, marché changé, produit hors ligne propre : retrouvé (Hopper `''` → `ai training`) | contrôle, société fictive ; négatif |
| Q2 | Ligne propre : libellés compatibles retrouvés (« asthma » / « asthma moderate ») ; incompatibles (« NSCLC 1L » / « PDAC 2L ») jamais | contrôle ; négatif |
| Q3 | Par un autre nom, à défaut du même nom ; le même nom prime | contrôle ; négatif |
| Q4 | Plusieurs candidats : ambiguë, candidats nommés, jamais choisie | contrôle ; négatif |
| Q5 | Reconduction : axe/débat dont une ligne est retrouvée reconductible, mention ancienne → nouvelle ; reconduit avec les nouvelles clés | contrôle ; négatif |
| Q6 | Rejeu des corrections : ligne retrouvée appliquée, le sort le dit ; ambiguë : conflit nommé | contrôle ; négatif |
| Q7 | Métier reconduit : nom validé gardé, nom relu en ancien nom, ses produits rattachés | contrôle ; négatif |
| Q8 | Réel, à blanc : validation NVDA du 19-12 contre la prochaine carte relevée (après déploiement) — vos 3 axes et 3 débats reconductibles, sinon motif nommé | réel |

## Acceptation (écrite avant la construction)

| # | Ligne | Comment on le constate |
|---|---|---|
| R1 | Un trimestre seul publié est lu ; il ne devient jamais une colonne à lui seul, il sert à prouver le refait | contrôle, société fictive |
| R2 | Cumul refait = cumul − trimestre seul **du même rapport** ; jamais un mélange de deux rapports | contrôle ; négatif |
| R3 | Le refait ne s'applique que s'il diffère de la version antérieure ; il est nommé (membre, période, ancien, nouveau, rapports) ; aucun refait sans écart | contrôle ; NVDA réel : Hyperscale/ACIE T1 FY27 et T1 FY26 refaits, Data Center inchangé |
| R4 | NVDA réel : T2 FY27 Hyperscale 48 710, ACIE 40 313 au classeur ; raccords bouclés | `montrer_classeur` |
| R5 | Ancien découpage repris seulement par même membre ou somme des anciens noms de la carte, marqué ; NVDA FY2026 : Data Center 193 737, Edge 22 201, raccord bouclé ; aucune case publiée dans la commande de M8 | contrôle ; réel |
| R6 | Rien ne change pour une société sans refait (RVMD : comptes identiques hormis la version) | réel |
| C1 | Le dernier rapport périodique du registre non rangé → les travaux répondus des genres du courrier relancés (même clé, marqués du dépôt) ; déjà rangé → rien ; registre injoignable → dit, rien relancé | contrôle, société fictive ; négatif |
| C2 | Une seule relance par dépôt : un dépôt qui ne se range pas ne relance pas en boucle | contrôle ; négatif |
| C3 | En pause de dépense, sans numéro au registre, sans travail répondu : rien ; dossier TERMINÉ : le courrier est relevé, seuls ses travaux sont collectés, par les seuls registres (gratuit) | contrôle ; négatif |
| C4 | Ce que le courrier apporte est rangé avec la marque du dépôt ; rien n'est retéléchargé | contrôle |
| C5 | Les comptes portent leurs pièces ; des pièces nouvelles les rétablissent, pas fait compris ; mêmes pièces : rien | contrôle ; négatif |
| C6 | Un document arrivé par le courrier ne change pas la clé de relevé de la carte ; un segment publié nouveau la change | contrôle ; négatif |
| C7 | L'écran de la carte nomme les documents arrivés par le courrier depuis la carte retenue | contrôle ; écran |
| L1 | Votre demande nomme les documents du courrier non lus ; refusée, rien rangé, si la carte a été refaite, s'il n'y a rien, ou déjà demandé | `check_courrier` ; négatif |
| L2 | Au passage suivant, hors pause, la carte VALIDÉE est relevée une fois avec eux ; sa dépense déclarée, le pas repasse, la validation est redemandée | contrôle ; négatif |
| L3 | Une relève par demande ; la demande servie ne relève plus rien, même si la clé change ensuite pour une autre cause | contrôle ; négatif |
| L4 | En pause : rien, la demande attend | contrôle ; négatif |
| L5 | Un courrier arrivé après la demande reste hors de la clé | contrôle ; négatif |
| L6 | L'écran : bouton sous les documents non lus, documents demandés retirés de la liste, sort de la demande ; base en ajout seul (073) | contrôle ; `check_carte_persist` [B8] ; écran |
| C8 | NVDA réel : 10-Q de T3 rangé, classeur avec la colonne T3 raccordée au chiffre d'affaires publié, carte validée inchangée (même rang) ; RVMD, SpaceX : carte non relevée | réel |

## État

- **Lots A et B DÉPLOYÉS le 2026-12-20** (commit 0d05816). Vérifié en production au passage suivant : comptes
  NVDA rang 1574 (contrat 2.6.0, 7 refaits nommés : Hyperscale et ACIE aux T1 FY2027 et FY2026, plus trois
  amortissements par secteur), classeur NVDA rang 745 (référentiel 1.2.0) : FY2026, T1 et T2 **bouclés** ; T1
  43 051 / 32 195, T2 48 710 / 40 313 ; Data Center FY2026 193 737 (ancien découpage, marqué), Edge 22 201 par
  différence (`mesures/2026-12-20-m7-lot4/NVDA_classeur_range_745_apres_M4_260.txt`). R1-R5 tenus ; R6 : RVMD
  classeur identique (comptes reclassés sous 2.6.0, rang 1575, sans refait).
- Contrôles : `check_comptes` [RF] 137/0, `negatif_comptes.sh` 89/89 ; `check_classeur` 72/0, `negatif_classeur.sh`
  35/35 ; suite 8734 (seul rouge connu).
- Écarté au lot B : sommer les anciens noms de la carte (NVDA Edge : un secteur, Graphics, mêlé aux marchés, OEM
  oublié — somme fausse de 619 M$). Signal pour M6 : les anciens noms d'un métier mêlent les axes.
- **Lot C DÉPLOYÉ le 2026-12-20** (commits e8aa706, b3ac79c ; recueil 1.2.0, référentiel 1.5.0 ; comptes 2.7.1 ; aucune
  migration). Passage réel : courrier NVDA relevé (10-Q de T3, dépôt 0001045810-26-000101, 5 travaux relancés, 3 10-Q
  rangés) ; RVMD et SpaceX : rien (dernier rapport déjà rangé) ; cartes NVDA 620, RVMD 621, SpaceX 622 **inchangées** ;
  comptes rétablis (NVDA 1670) ; classeur NVDA rang 1065 : T1 43 051 / 32 195, T2 48 710 / 40 313, **T3 60 136 / 47 474**
  (= trimestre seul publié au 10-Q), quatre colonnes bouclées, T3 sur 115 844
  (`mesures/2026-12-20-m4-lotC/NVDA_classeur_range_1065_comptes_271.txt`). C1-C8 tenus.
- **Défaut trouvé au passage réel, corrigé (comptes 2.7.1)** : le 10-Q de T3, sans période commune avec celui de T1,
  rejoignait le PREMIER régime compatible (celui d'avant le refait) et ramenait Hyperscale T1 à 37 869
  (`mesures/…/NVDA_classeur_range_958_courrier_T3.txt`) ; un dépôt rejoint désormais le régime compatible le PLUS
  RÉCENT (`perimetre.etablir_regimes`). Garde : `check_comptes` [RF] (fictif à trois rapports + NVDA réel avec la
  fixture du 10-Q de T3), mutation au négatif.
- Contrôles : `check_courrier` 34/0, `negatif_courrier.sh` 22/22 ; `check_comptes` 139/0, négatif 91/91 ; négatifs
  recueil 66/66, comptes_classement 28/28, carte_dossier 100/100, étude 33/33, périmètre 32/32 ; suite 8770 (seul rouge
  connu).
- **Lot C bis (le bouton) CONSTRUIT le 2026-12-20** (carte contrat 2.5.0, migration 073 `profits_releves` APPLIQUÉE,
  ajout seul) : `check_courrier` 51/0 + négatif 33/33 (L1-L6) ; `check_carte_persist` 157/0 + négatif 7/7 et 57/0
  ([B8]) ; suite 8813 (seul rouge connu). Acceptation réelle à votre main : sur NVDA (10-Q de T3 non lu par la carte
  620), cliquer, laisser passer la tâche de fond, revalider.
- **Lots C ter et C quater CONSTRUITS le 2026-12-20, déployés ensemble** : `check_carte_reconduction` 31/0 + négatif
  35/35 (T1-T9) ; `check_carte_identite` 17/0 + négatif 20/20 (Q1-Q7) ; négatifs carte 156/156, carte_dossier 100/100,
  classeur_gestes 42/42 ; suite 8861 (seul rouge connu). T7 réel : `mesures/2026-12-20-m4-lotCter/`. **Déployés (2a8dc68) ;
  Q8 tenu au passage réel** : NVDA carte 1468, 3/3 axes et 3/3 débats reconductibles (Hopper retrouvé), découpage
  reconduit ; RVMD 1469 et SpaceX 1470 relues (méthode 2.8.0).
- **M4 CLOS le 2026-12-20** : lot D transféré à M8 (Hyperscale / ACIE FY2026 restent des cases à chercher par M8).
  Suite nommée : vos gestes sur le classeur à brancher sur `Carte.retrouver` (voir « Lot C quater », hors champ).
