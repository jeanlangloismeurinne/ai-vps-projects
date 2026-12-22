---
id: m7-modele-entreprise
status: CLOS le 2026-12-22 sous réserve de H12 (votre regard sur l'écran NVDA/RVMD, non bloquant) ; 7b transféré à M8 (`M8-recherche-ciblee.md`) ; archivé après H12. OUVERT le 2026-12-19 — lot 1 construit le même jour ; tri, mesure gratuite et acceptation écrits AVANT la construction ; questions §4 tranchées le même jour (1, 3, 4 validées ; 2 corrigée : méthode ligne à ligne, changée par M8 faute de données, trois valeurs)
created: 2026-12-19
project: portfolio-tracker
role: >
  Le dossier d'ouverture du module M7 « Modèle de l'entreprise » : le tri de l'ancien code, ce que les vrais
  dossiers montrent, puis l'acceptation, écrite AVANT la construction (charte, points 6 et 7). Part dans
  `roadmap/archive/` le jour où M7 est accepté.
---

# M7 — Modèle de l'entreprise

*Ce que ferait un vrai fonds* : une fois la carte des sources de profit relue, l'analyste ouvre **le classeur** :
une ligne par source de profit, et sous chacune **les quelques moteurs** qui la font bouger (pour un métier vendu :
le marché, la part prise, la marge ; pour un médicament en développement : la date de lancement, la probabilité de
succès, les ventes au pic). Il **cale la première colonne sur les comptes publiés** — la somme des lignes doit
redonner le chiffre d'affaires publié, faute de quoi le classeur ment dès le départ — puis il liste **les cases
vides**, chacune avec son poids, que la recherche (M8) ira remplir, en commençant par les plus lourdes et celles
dont dépendent les débats. Il ne remplit **rien** au jugé : M7 construit le squelette, M8 le remplit.

## 0. Ce que M7 rend

Pour chaque émetteur, **un seul objet** (contrat `classeur`, version 1), construit **par le code, sans modèle de
langage** (dépense nulle) à partir de deux contrats de sortie seulement : la **carte retenue** de M6 (relevée +
vos corrections) et les **comptes** de M4.

- **Des lignes**, une par ligne de la carte (métier, sous-marché, produit × marché), dans l'arbre de la carte ; les
  éléments « dans son métier » ne font pas de ligne, ils sont rappelés sous leur métier ; les plateformes font
  **une** ligne par métier (sans chiffre d'affaires, elles portent une dépense) ; ce que la carte écarte est listé
  avec son motif, jamais compté.
- **Une période de base** (question 1) et, pour chaque ligne, sa **case de base** :
  - `publie` : la ligne correspond à un membre publié (NVDA Hyperscale, ACIE) — montant et pièce de M4 ;
  - `seule_vendue` : une seule ligne vendue sous un total publié (RVMD : daraxonrasib × PDAC 2L+ porte les ventes
    de produits) — calculé par le code, dit ;
  - `part_a_estimer` : plusieurs lignes sous un total publié sans détail (NVDA Edge : PCs, consoles, …) — **case
    vide**, contrainte : la somme des sœurs redonne le parent publié ;
  - `pas_encore_vendu` : zéro, par statut (en développement, en construction).
- **Les moteurs de chaque ligne**, choisis **par le code** selon le statut de la ligne dans un gabarit du
  référentiel (repris du catalogue d'octobre, §1) ; un kit de spécialité peut les affiner, sans kit le gabarit
  généraliste s'applique (question 2). Chaque moteur = des **cases** (ligne × variable × année), chacune avec sa
  valeur, son **origine** (`publie`, `calcule`, `vide`) et sa pièce.
- **L'agrégé au format des comptes de M4** (même gabarit, mêmes lignes) : historique de M4 et projection côte à
  côte ; les coûts au niveau de la société (question 4).
- **Les axes de suivi** de la carte (Chine, neoclouds…) : une case chacun, marquée **hors somme**, rattachée aux
  lignes qu'ils informent (principe de la relecture G7 : ils informent les hypothèses, jamais le découpage).
- **La liste des cases vides**, chacune avec son **poids** (part de la ligne dans la base, ou ventes au pic à
  dire d'M8) et les **débats** de la carte qui la touchent : c'est la commande de M8.
- **Les raccords** : base = chiffre d'affaires publié (au dollar, ou écart nommé) ; somme des sœurs = parent publié.

M7 **ne chiffre aucune hypothèse** (c'est M8) et **ne valorise pas** (M10).

**Pilotage en langage naturel** (`ARCHITECTURE-CIBLE.md` § « Cible transverse ») : toute modification du classeur
passe par un **geste typé** de l'API avec son aperçu (changer le moteur d'une ligne, fixer une case à la main avec
motif, marquer une case hors périmètre…), que l'écran et, plus tard, le chat appelleront de la même façon.

## 1. Le tri (charte, point 7)

Inventaire du 2026-12-19 (code et base relus en lecture seule). L'ancien classeur (`app/modele_entreprise/`,
B1, octobre) faisait **dessiner** la structure par un agent, l'« architecte ». En V3, la structure vient de la carte
validée : M7 n'a plus besoin d'architecte.

| Ce que l'ancien système contient | Où | Décision |
|---|---|---|
| Catalogue de variables (22 fiches : définition maison, unité, période, contrôle) et patrons `rentable`, `pre_revenus`, `financiere` | `frameworks/modele_entreprise.yaml` | **Repris derrière le contrat** : les fiches passent au référentiel de M7, les patrons deviennent les gabarits de moteurs par statut. |
| Contrôles déterministes (`positif`, `proportion`, `probabilite`, `annee`…) ; dimensions et unités (`dimensions.py`) | `modele_entreprise/controles.py`, `dimensions.py` | **Repris tels quels** (purs, déjà testés), appelés depuis M7. |
| Ids de période du classeur (`FY####`) | `modele_entreprise/periodes.py` | **Repris** si la question 1 garde l'exercice ; sinon réécrit pour la période de base. |
| Scénarios (`appliquer_scenario`, pur, jamais branché) | `modele_entreprise/scenarios.py` | **Laissé pour M10** (valorisation). |
| L'architecte (agent), sa porte, sa matière, ses contrôles de structure [S1]-[S12], la signature de l'architecture | `architecte.py`, `porte.py`, `matiere.py`, `structure.py`, `faits_publies.py`, `signature.py` ; migrations 061-062 | **Laissé** : la carte validée remplace l'architecture proposée ; les idées utiles (somme des sœurs = parent publié, découpage estimé marqué) sont reprises dans le contrat. Supprimé à l'acceptation de M7, avec l'inventaire que M6 remplace (G14). |
| Spécification métier B1 (deux mailles, classeur vivant, cases avec origine) | `roadmap/V3/09-modele-entreprise.md` | **Reprise en idée** (§0) ; archivée à l'acceptation. |

## 2. Ce que les vrais dossiers montrent déjà (mesuré le 2026-12-19, gratuit)

Cartes les plus récentes (NVDA rang 620, RVMD 621, SpaceX 622) et comptes classés (NVDA 71, RVMD 72, SpaceX 73),
lus en lecture seule.

- **NVDA** : la carte suit le **nouveau découpage** (Data Center → Hyperscale, ACIE ; Edge Computing en six
  sous-marchés ; Hugging Face en construction). M4 le relève, mais **seulement par cumuls trimestriels** de
  l'exercice en cours (H1 FY27 : Data Center 164,3 Md$ = Hyperscale 91,8 + ACIE 72,5 ; Edge 13,6) ; les douze
  derniers mois et les exercices ne sont publiés que dans l'**ancien découpage** (Compute & Networking 275,4 /
  Graphics 27,6 ; total 302,97 Md$). → la période de base est une vraie question (Q1). Hyperscale et ACIE sont
  **publiés** ; les six sous-marchés d'Edge ne le sont pas (parts à estimer).
- **RVMD** : ventes de produits 197,6 M$ sur douze mois (zéro un an plus tôt) ; une seule ligne vendue
  (daraxonrasib × PDAC 2L+) → elle porte tout, sans hypothèse. Cinq lignes en développement (Phase 3) à zéro ; douze
  éléments rangés « plateforme » (molécules précoces, doublets) → une ligne plateforme qui porte une dépense.
- **SpaceX** : M4 n'a **aucun compte de résultat** (manque nommé : « comptes publiés en texte à ressaisir », société
  récemment introduite) — seul un bilan au 2026-09-30. Le raccord de base est impossible tant que M4 ne relit pas le
  prospectus (#148). SpaceX reste le troisième cas, hors acceptation, comme en M6.

## 3. L'acceptation (charte, point 6) — écrite avant la construction

Passée sur **NVDA et RVMD**, sans kit de spécialité ; SpaceX en troisième cas (le manque de M4 doit y être **nommé**,
jamais comblé au jugé).

| # | Ligne d'acceptation | Comment on le constate |
|---|---|---|
| H1 | Un seul objet versionné, lu par une seule fonction ; tables au préfixe `chiffrage_` ; M7 ne lit de M6 et M4 que leurs contrats de sortie | `check_charte_modules` vert ; il rougit sur un accès interdit |
| H2 | Une société fictive (un segment publié avec sous-marchés publiés, un autre avec sous-marchés non publiés, une seule ligne vendue sous un total, un produit en développement, une plateforme, un axe de suivi, un changement de découpage) traverse M7 sans dépense | `check_classeur` ; `negatif_classeur.sh` |
| H3 | **Base = chiffre d'affaires publié** : la somme des lignes de la période de base égale le total publié de M4, ou l'écart est nommé avec son montant | réel NVDA, RVMD ; SpaceX : « pas de base » nommé |
| H4 | **Sœurs = parent** : sous un parent publié, la somme des sœurs est contrainte au parent ; une part non publiée est une case vide, jamais répartie au prorata par le code | contrôle ; NVDA Edge |
| H5 | Une ligne de carte = une ligne du classeur ; rien n'est compté deux fois ; ce que la carte écarte est listé avec son motif | contrôle contre la carte retenue |
| H6 | Chaque case a une origine (`publie` avec pièce de M4, `calcule` avec sa formule, `vide`) ; aucune valeur sans origine | contrôle |
| H7 | Les moteurs d'une ligne viennent du gabarit du référentiel selon son statut (kit s'il existe) ; ajouter un statut ou un moteur ne touche aucun fichier de code | contrôle ; cas fictif |
| H8 | **La commande de M8** : chaque case vide a son poids et les débats qui la touchent ; triée par poids | écran ; réel |
| H9 | Le classeur se **reconstruit** quand la carte retenue ou les comptes changent (clé = leurs empreintes), et vos gestes sur le classeur sont rejoués (même mécanique que les corrections de la carte, lot 5a de M6) | contrôle ; réel après une correction de carte |
| H10 | Gestes typés avec aperçu sans écriture, exposés par l'API (principe de pilotage en langage naturel) | `check_classeur_api` |
| H11 | M7 déclare son pas au chef de dossier, après la validation de la carte ; dépense nulle | contrôle du chef |
| H12 | L'écran montre le classeur (lignes, moteurs, base et raccords, cases vides triées, axes hors somme) | écran sur NVDA et RVMD |
| H13 | Le tri est soldé : l'architecte et ses dépendances (et l'inventaire remplacé par M6) sont supprimés le jour de l'acceptation | suite verte après suppression |

## 4. Questions pour l'utilisateur

1. **La période de base** (la première colonne, calée sur les comptes).
   - (a) *recommandé* — **les douze derniers mois publiés** (NVDA 302,97 Md$ ; RVMD 197,6 M$) ; quand le découpage
     retenu n'existe que sur une période plus courte (NVDA : six mois), les lignes prennent **la part publiée de
     cette période**, calculée par le code et marquée comme telle. Le plus récent, et rien d'estimé au jugé.
   - (b) le dernier exercice annuel (NVDA FY26 : 215,9 Md$) : plus propre comptablement, mais en retard de deux
     trimestres pour une société qui croît de 60 % — et le nouveau découpage n'y existe pas.
   - (c) le dernier trimestre multiplié par quatre : le plus frais, mais saisonnier et non publié tel quel.
2. **Qui choisit les moteurs d'une ligne.**
   - (a) *recommandé* — **le code**, par statut (vendu : marché, croissance, part, marge ; en développement :
     lancement, probabilité de succès, ventes au pic, exclusivité, coût restant ; plateforme : dépense), affiné par
     un kit s'il existe ; vous (ou plus tard le chat) changez un moteur par un geste.
   - (b) un modèle propose les moteurs ligne par ligne (payant, instable, à relire à chaque fois).
3. **L'horizon de projection.**
   - (a) *recommandé* — **cinq ans** pour toute ligne, **prolongé jusqu'au pic** pour une ligne en développement
     (paramètre du référentiel) ; la valeur au-delà relève de M10.
   - (b) dix ans pour tout le monde.
4. **Où vivent les coûts.**
   - (a) *recommandé* — au niveau de la **société** (marge brute, R&D, frais commerciaux, impôt, investissements,
     besoin en fonds de roulement, en ratios des comptes de M4), avec une marge par segment **quand elle est
     publiée** ; la R&D d'un programme en développement en case propre.
   - (b) une marge par ligne partout (beaucoup de cases vides, presque toutes au jugé).

### Arbitrages du 2026-12-19 — propositions 1, 3 et 4 VALIDÉES ; 2 CORRIGÉE par l'utilisateur

**Les moteurs se décident ligne à ligne (correction de l'utilisateur, remplace la proposition 2).** *Comme un vrai
fonds* : l'analyste part d'une méthode type (le kit, ou le gabarit générique) ; s'il ne trouve pas les données
qu'elle demande, **il n'invente pas** : il change de méthode pour la ligne, la plus juste possible avec ce qu'on
trouve (publications de la société, données de marché sur internet), et **chiffre sa sensibilité (bas, central,
haut)**. Conséquences :
- **M7** donne à chaque ligne une **méthode de départ** (kit ou gabarit générique selon le statut) : une méthode =
  ses moteurs et la formule qui les combine. La méthode est **propre à la ligne**, versionnée, avec son historique.
- **M8** cherche les données de la méthode ; quand une donnée reste introuvable (recherches faites, nommées), il
  **propose une autre méthode pour cette ligne** : geste typé « changer de méthode », motivé par ce qui manque,
  chaque ingrédient avec sa pièce. Vous confirmez (règle simple ; l'autonomie viendra quand le taux d'erreur sera
  mesuré, comme pour la carte).
- **Toute hypothèse porte trois valeurs** (bas, central, haut) ; l'écart dit l'incertitude de la méthode (méthodes de
  fourchette du catalogue d'octobre : fourchette publiée, dispersion observée, classe de référence, récit chiffré).
  Le calcul des scénarios est M10.
- Ce que l'on rouvre en connaissance de cause : la « capacité 5, barreau 4 » (l'agent propose une méthode
  d'approximation) avait été fermée en septembre parce que l'ancien système **ne retrouvait pas** les ingrédients
  qu'il avait pourtant en base (« défaut de rangement »), avec cette condition de réouverture : « seulement si, le
  rangement fait, une approximation reste bloquée faute de méthode ». Le rangement est fait (M3) et M8 a sa recherche
  propre : la condition est remplie. Rouvert par l'utilisateur le 2026-12-19.
  ⚠️ **Réserve (2026-12-19, acceptée par l'utilisateur)** : « remplie » est un raisonnement, pas un constat — M8
  n'existe pas, aucun cas bloqué après rangement n'a été observé. La condition de septembre se mesure donc dans
  l'acceptation de M8 (ligne ci-dessous), sans quoi la réouverture reste une hypothèse.

**Ligne d'acceptation de M8, écrite dès maintenant (le tri avant le changement de méthode)** : sur NVDA et RVMD,
compter les cases vides que M8 ne remplit pas après ses recherches nommées ; pour chacune, vérifier si la pièce
était **déjà au dossier**. Pièce présente → défaut de rangement, renvoyé à M3, **jamais** un changement de méthode.
Le geste « changer de méthode » ne sert qu'aux cas qui survivent à ce tri ; leur nombre est publié avec
l'acceptation. Aucun survivant → le geste reste construit, mais la mesure dit qu'il ne compense rien (c'est la
réfutation de septembre rejouée honnêtement).

Acceptation ajustée : **H7** devient « la méthode de départ d'une ligne vient du kit ou du gabarit générique selon son
statut ; une méthode est un objet de la ligne, qu'un geste typé change avec motif, l'ancienne restant lisible » ;
**H6** ajoute « toute case d'hypothèse a trois valeurs, ou est vide ».

### Réponses de l'utilisateur (2026-12-19) et propositions en retour

1. **Colonnes** (utilisateur) : le dernier exercice déclaré, puis **chaque trimestre publié depuis**, puis la
   projection. *Proposé* : chaque colonne publiée est raccordée à son propre total (H3 par colonne). **Changement de
   structure de publication** : la carte (nos lignes, décidées par l'économie) reste la référence ; le découpage
   publié est un **pont** daté. Pour chaque colonne : découpage publié qui retombe sur nos lignes (égal ou somme) →
   cases `publie` ; ancien découpage qui ne retombe pas → total raccordé, lignes `part_a_estimer`, le pont affiché
   (« Compute & Networking 193,5 = Data Center + une part d'Edge ») ; **l'historique retraité par la société** passe
   avant l'ancien (M4 le distingue déjà : `publie` / `passage` / `anterieur`). Un nouveau découpage publié est une
   nouvelle liste pour la carte (M6 relève de nouveau) ; si la carte change ses lignes (scission, fusion), un geste
   du classeur reporte les hypothèses de l'ancienne ligne comme point de départ « à revoir » — rien n'est perdu.
2. **Diversité des entreprises** (question de l'utilisateur) : le code ne connaît aucun secteur ; il lit une table
   du référentiel (famille de comptes × statut de la ligne → moteurs). Sans kit : moteurs génériques valables
   partout (marché × part, croissance, marge). Le **kit de spécialité** d'un secteur remplace ces moteurs par ceux du
   métier (biotech : probabilité par phase, ventes au pic, fin d'exclusivité ; semi-conducteurs : unités × prix ;
   logiciel : clients × revenu par client × rétention ; banque : encours × marge). Nouveau secteur = un kit
   (donnée), qu'un modèle peut **proposer une fois** et que vous validez, puis réutilisé pour toutes les sociétés du
   secteur — jamais un choix de modèle société par société.
3. **Horizon** (question de l'utilisateur : celui d'un fonds de long terme) : *proposé* **dix ans en deux étages**
   — années 1 à 5 détaillées ligne par ligne ; années 6 à 10 en **convergence** vers un état normatif (croissance
   vers un taux de long terme, marges vers une marge normative ; deux ou trois hypothèses par ligne) ; une ligne de
   médicament va jusqu'à sa fin d'exclusivité. Au-delà : valeur terminale (M10). Paramètres du référentiel.
4. **Coûts** (utilisateur) : au niveau société, **plus des axes de suivi des coûts** sur le modèle de la carte :
   quand la société publie un paramètre de coût significatif (seuil 10 %, comme #140), il est suivi et informe la
   projection de la ligne de coût (NVDA : engagements d'approvisionnement 390 Md$, coût de la mémoire — déjà relevé
   par la carte comme axe « chaîne d'approvisionnement »). *Proposé* : M7 rattache aux lignes de coûts les axes de
   la carte dont l'angle est un coût ; l'étape « axes » de M6 reçoit l'angle « coût » explicitement (petite
   retouche du référentiel de M6).

## 5. Construction, lot par lot (proposé, ajusté après les réponses)

**Lot 1 CONSTRUIT le 2026-12-19** (contrat 1.0.0, référentiel 1.0.0 ; détail : `app/modules/classeur/ARCHITECTURE.md`) —
pur, sans dépense, pas encore branché au dossier. `check_classeur` 56/0 (société fictive + NVDA, RVMD, SpaceX copiés de
la base), `negatif_classeur.sh` 31/31 ; suite 8393 (seul rouge connu). Carte (M6) : une fonction pure de plus,
`membre_du_nom` (règle de noms, sigle compris), sans changement de l'objet. Lu en texte sur les vrais dossiers
(`tools/montrer_classeur.py`) :
- **NVDA** : exercice 2026 en « reste à répartir » (215,9 Md$, ancien découpage) avec le pont Compute & Networking
  193,5 / Graphics 22,5 ; trimestres 1 et 2 de l'exercice 2027 bouclés (81,6 et 96,2 Md$ ; le 2ᵉ par différence de
  cumuls) ; Hyperscale et ACIE publiés (ACIE relié par son sigle) ; six sous-marchés d'Edge à estimer sous Edge ;
  Hugging Face à zéro ; coûts en part (coût des ventes 28,9 %, R&D 8,6 %).
- **RVMD** : exercice 2025 à zéro, neuf mois 2026 bouclés (197,6 M$) portés seuls par daraxonrasib × PDAC 2L+ ; cinq
  lignes en développement et une ligne de plateformes à zéro ; coûts en **montant annuel** (R&D 987 M$ en 2025 : une
  part du chiffre d'affaires n'a pas de sens), la R&D deuxième de la commande de M8.
- **SpaceX** : « pas de base », le manque de M4 nommé (comptes publiés en texte à ressaisir).
Constats ouverts : une ligne qui ne vend pas encore n'a pas de poids dans la commande tant que ses ventes au pic sont
vides (RVMD : ses lignes en Phase 3 passent après les coûts) — à revoir avec M8 ; l'angle « coût » des axes de suivi
reste à donner à M6.


1. **Contrat et cœur** (pur) : `Classeur`, lignes depuis la carte retenue, période de base, cases de base et
   raccords (H3-H6), gabarits de moteurs au référentiel (H7), cas fictif (H2), `check_classeur` + négatif.
2. **Dans le dossier** : tables `chiffrage_*` (préfixe décidé le 2026-12-19 : `classeur_` percute une fonction de la 061), rangement par empreintes, pas du chef de dossier (H9, H11). **CONSTRUIT le 2026-12-19, non déployé** : migration 071 (une table, `chiffrage_classeurs`, ajout seul) éprouvée sur base jetable, non appliquée à la production ; `check_classeur_persist`, `negatif_classeur_persist.sh`, `check_chef_de_dossier` [D14] ; détail : `app/modules/classeur/ARCHITECTURE.md`. Reste de H9 (vos gestes rejoués sur le classeur) : lot 3, avec la table de gestes.
3. **Écran et gestes** : route de lecture, gestes typés avec aperçu (H10), écran (H8, H12). **CONSTRUIT le 2026-12-19**
   (contrat 1.2.0, référentiel 1.1.0, migration 072 `chiffrage_gestes` appliquée à la production ; détail :
   `app/modules/classeur/ARCHITECTURE.md`). Règles retenues, sur le modèle des corrections de la carte (lot 5a de M6) :
   - *Ce que ferait un vrai fonds* : le classeur établi par l'analyste reste tel quel ; le directeur de la recherche y
     porte ses décisions, motivées, datées, qualifiées (propre au dossier / cause de méthode) ; quand le classeur est
     refait, elles sont reprises une par une, et celle qui ne s'applique plus lui revient, nommée.
   - Trois gestes : **changer la méthode** d'une ligne (catalogue du référentiel ; l'ancienne reste lisible) ;
     **saisir une hypothèse** (bas, central, haut, avec motif) — **un chiffre publié par la société ne se saisit jamais
     à la main** ; des parts saisies qui contredisent le montant publié sont signalées ; **sortir une hypothèse de la
     commande de M8** (elle reste vide). Une annulation s'inscrit, rien ne s'efface.
   - Chaque geste se voit **en aperçu** (rejoué par le serveur, rien d'écrit) avant d'être confirmé ; un geste sans
     effet ou en conflit est refusé, motif dit.
   - **Arbitrage du 2026-12-19 (variante validée par l'utilisateur)** : lecture humaine de la carte coupée → le
     classeur part de la carte relevée, mais les corrections de votre dernière validation sont rejouées même si elle
     portait sur une carte plus ancienne ; celles qui ne s'appliquent plus sont nommées en réserve du classeur (la règle
     d'abord proposée — corrections abandonnées — est écartée). Sans effet aujourd'hui : l'interrupteur est allumé.
   Contrôles : `check_classeur_gestes` 74/0, négatif 42/42 ; `check_classeur_gestes_persist` 54/0 (production,
   transaction annulée), négatif 2 + 20/0 ; suite 8712 (seul rouge connu : `check_signature_modele_persist`).
   Reste ouvert : report des hypothèses d'une ligne que la carte scinde ou fond (aujourd'hui un conflit nommé).
   **Risque identique au lot C quater de M4 (noté le 2026-12-20, à traiter plus tard)** : vos gestes sur le classeur
   désignent leur ligne par sa clé de carte ; après une relève qui reclasse un produit (libellé de marché redécidé),
   ils tomberaient en conflit « ligne disparue » alors que le produit est toujours là. Remède : les réancrer par
   `Carte.retrouver` (carte de référence = la carte en vigueur à la date du geste). 0 geste en production à ce jour.
4. **Passage réel** NVDA, RVMD (SpaceX en troisième cas), lu en texte ; tri soldé (H13).
   **Passage réel du 2026-12-20 — constats (gratuit ; textes : `mesures/2026-12-20-m7-lot4/`)** :
   - **NVDA** : classeur rangé en production (rang 214, carte 620, aucune correction) **identique ligne à ligne** à
     celui que le code établit sur les mêmes entrées (`tools/montrer_classeur.py --range`).
   - **RVMD, SpaceX : pas de classeur rangé** — la route dit « carte pas encore validée par vous » : la lecture humaine
     de la carte est ALLUMÉE en production, le classeur attend votre validation (cartes 621 et 622 relevées, pas
     validées). Lus en texte hors rangement : RVMD base bouclée (197,6 M$ sur neuf mois, portés par daraxonrasib ×
     PDAC 2L+) ; SpaceX « pas de base », le manque de M4 nommé (H3 tenu dans les deux cas).
   - **DÉFAUT (H3, H8) — un chiffre publié part à la recherche** : NVDA exercice 2026, le classeur laisse 215,9 Md$
     en « reste à répartir » et met **Data Center FY2026 en tête de la commande de M8 (poids 92,5 %)** ; or le 10-K
     le publie : 193 737 M$, même membre `nvda:DataCenterMember` que la série neuve. M4 le range avec l'origine
     `anterieur` (publié dans l'ancien découpage) et `_Publie` ne lit que `publie` et `passage`. Recoupement :
     Data Center 193 737 + Gaming 16 042 + ProViz 3 191 + Automotive 2 349 + OEM 619 = **215 938, au dollar** —
     les quatre derniers sont les anciens noms d'Edge sur la carte (Edge FY2026 = 22 201 M$), et « automotive »
     est aussi un sous-marché d'Edge. À arbitrer (cause, pas l'exemple : toute société qui change de découpage).
   - Tri H13 inventorié (rien supprimé) : `app/modele_entreprise/` (≈ 3 800 lignes) ; route `modele_entreprise_v2` ;
     schémas `contracts/{modele_entreprise,architecture_signature,inventaire}_schema.py` ; `knowledge/ventilation_feed.py`
     lit encore `modele_entreprise.referentiel` ; contrôles `check_{architecte,architecture_persist,inventaire,
     modele_entreprise,modele_entreprise_persist,perimetre}` et leurs négatifs ; outils `architecte.py`,
     `inventaire.py`, `montrer_architecture.py`. Le classeur n'importe rien de l'ancien paquet.
   - **Le raccord de la société existe** (question de l'utilisateur, 2026-12-20 ; vérifié sur les pièces) : NVDA publie
     le tableau « Revenue by Market Platform » (relations investisseurs, PDF trimestriel) avec **tous les trimestres
     FY2025-FY2026 refaits dans le nouveau découpage**, et les 10-Q donnent les comparatifs refaits. FY2026 refait :
     Hyperscale 123 781, ACIE 69 956 (Σ = Data Center 193 737), Edge 22 201 — au dollar avec l'ancien découpage.
   - **DÉFAUT plus grave — trimestre par différence de cumuls à travers une reclassification** : au 2ᵉ trimestre
     FY2027, NVDA a reclassé une société d'ACIE vers Hyperscale et refait les périodes passées. Le classeur prend
     le T1 du 10-Q de T1 (Hyperscale 37 869, ACIE 37 377) et le T2 par différence (53 892 / 35 131) ; les chiffres
     refaits sont **T1 43 050 / 32 196, T2 48 710 / 40 313**. Deux cases « publiées » fausses de 5 Md$, raccord
     pourtant « bouclé » (le total, lui, ne bouge pas). Le 10-Q de T2 publie directement le trimestre (trois mois) :
     M4 ne garde que les cumuls. Garde générale possible : comparatifs de l'an passé incohérents entre deux dépôts
     (H1 FY26 46 428 − T1 FY26 17 599 = 28 829 ≠ T2 FY26 publié 24 168) → refait intervenu, différence interdite.
   - **Corpus en retard** : le 10-Q du 3ᵉ trimestre FY2027 (déposé le 2026-12-09, chiffre d'affaires 115 844 M$)
     n'est pas dans les comptes (établis le 2026-12-05).
   - **Arbitrage du 2026-12-20 : corriger À LA SOURCE, dans M4** (lot ciblé, M4 rouvert) : (1) le trimestre publié
     tel quel plutôt qu'une différence de cumuls ; (2) différence interdite quand les comparatifs montrent un refait,
     motif nommé ; (3) le tableau de raccord de la société lu quand il existe ; (4) à défaut, l'ancien découpage pour
     le même membre ou les anciens noms, marqué comme tel ; puis NVDA recollecté (10-Q du T3). Le classeur suit.
   **Reprise du lot 4 après M4 (2026-12-20, cartes validées par l'utilisateur à 21:02-21:12 UTC)** — gratuit ;
   textes : `mesures/2026-12-20-m7-lot4/*_range_159[678]*` :
   - **NVDA** (classeur 1596, carte 1468) : les quatre raccords bouclent — FY2026 215 938, T1 81 615, T2 96 222,
     T3 115 844 (10-Q de T3 lu). Data Center FY2026 **publié** 193 737 (ancien découpage, même membre) ; Hyperscale /
     ACIE refaits T1 43 051 / 32 195, T2 48 710 / 40 313 (les deux défauts du lot 4 corrigés) ; Edge FY2026
     22 201 par différence ; six sous-marchés d'Edge et Hyperscale/ACIE FY2026 en parts à estimer (transférés à M8).
     Commande : 53 cases, Hyperscale (51,9 %) puis ACIE (41,0 %) en tête.
   - **RVMD** (1597, carte 1469) : base bouclée (197,6 M$ sur neuf mois, daraxonrasib × PDAC 2L+) ; la ligne
     produit « daraxonrasib » écartée avec son motif (déjà portée par ses lignes par marché, H5).
   - **SpaceX** (1598, carte 1470) : « pas de base », manques de M4 nommés (H3).
   - Écran : la route `GET /v2/emetteurs/{e}/classeur` rend les trois (200).
   - **Tri H13 SOLDÉ le 2026-12-20** : supprimés `modele_entreprise/{architecte,porte,matiere,structure,faits_publies,
     signature,registre,inventaire,dimensions,periodes}.py`, la route `modele_entreprise_v2`, les schémas
     `architecture_signature` et `inventaire`, les contrôles `check_{architecte,architecture_persist,inventaire,
     modele_entreprise_persist}` et leurs négatifs, les fixtures `checks/fixtures/architecte/`, les outils
     `architecte`, `inventaire`, `montrer_architecture` (≈ 6 700 lignes de code, contrôles et outils, plus 6 800 lignes de fixtures). **Gardés, avec leur raison** :
     `referentiel.py` + `controles.py` + `modele_entreprise_schema.py` (lus par `knowledge/ventilation_feed`),
     `scenarios.py` (laissé pour M10, §1), l'explorateur (décision « Laissé » de M6). Tables 061-062 laissées en base
     (registres append-only, plus écrits). Dernier état lisible dans git au commit `9f5856d`. Suite : 8309
     assertions, seul rouge connu `check_signature_modele_persist` ; `check_architecture` 318/0.

## 6. Lot 5 — le bas du classeur et les approximations (PROPOSÉ le 2026-12-21, à valider)

**Arbitrage du 2026-12-21 (utilisateur : « Ok pour avancer comme proposé »)** : (a) le bas du classeur — impôt et
besoin en fonds de roulement (validés le 19-12 mais absents du référentiel 1.2.0 : oubli), amortissements,
rémunération en actions et nombre d'actions, trésorerie et financement (mois de survie, levée), flux de trésorerie
disponible ; (b) prévision de la direction et consensus comme repères de l'année 1 ; (c) des méthodes en **arbre**
avec un catalogue générique d'approximations, la grandeur introuvable reconstruite depuis des grandeurs
observables ; l'approximation est une **méthode de départ** quand la grandeur visée est réputée introuvable (le
chiffre d'un cabinet, s'il existe, sert de recoupement), pas seulement un repli de M8.

### Le même problème que la carte (remarque de l'utilisateur)

Carte et arbre résolvent le même problème : **découper** (la société en sources de profit / un chiffre en grandeurs
observables), **fixer une méthode**, **se confronter au réel**, **faire évoluer la méthode**. Ce que M6 a appris, et
sa transposition :

| M6 a appris | Transposé à l'arbre |
|---|---|
| **Plancher publié d'abord** : les segments des comptes sont repris par le code si le modèle les oublie | Une ligne dont la société publie le chiffre n'a pas d'arbre pour son passé ; une feuille publiée (série d'un tiers) passe avant toute hypothèse |
| **Le modèle lit, le code décide** : classement en champs fixes, « la structure décide » | Le modèle (M8) ne propose qu'une **forme du catalogue** et nomme la grandeur observable de chaque case, pièce citée ; le code vérifie que les unités se composent jusqu'à la grandeur visée ($/an), que chaque feuille est publiée (pièce) ou une hypothèse à trois valeurs, et calcule |
| **Identité sans la précision** (« KRAS G12D » / « RAS G12D » faisaient deux cartes) ; instabilité des libellés d'un passage à l'autre | Un nœud s'identifie par sa forme et son rôle dans la forme (population, pénétration, valeur unitaire), jamais par son libellé ; stabilité mesurée sur deux passages avant de l'exiger |
| **Confrontation au réel** : contrôle contre les listes de la société, relecteur mesuré par erreurs injectées | Le réel est ici **chiffré** : l'arbre est rejoué sur les colonnes publiées de sa ligne (**calage**) ; écart au-delà d'un seuil → arbre refusé ou nommé, quelle que soit son élégance. Une erreur injectée (une feuille ×10) doit faire rougir le calage |
| **Débats avec point d'arrivée en gestes** | Deux arbres possibles pour une ligne = un débat ; les deux sont chiffrés, l'écart **donne la fourchette** (triangulation) |
| **Axes de suivi** : suivis et chiffrés pour informer les hypothèses, jamais dans le découpage | Une feuille publiée d'un arbre **est** un axe de suivi (investissements des grands clouds, véhicules vendus) : l'axe cesse d'être une note et entre dans le calcul ; un axe validé de la carte est proposé comme feuille |
| **Corrections qualifiées** (propre au dossier / cause de méthode) ; le journal mesure l'autonomie | Même journal sur les arbres ; une correction « cause de méthode » fait évoluer le **catalogue de formes** (donnée), jamais un cas particulier dans le code |
| **Une relève part de la validation** (C ter : sinon la carte se relisait de zéro et vos choix se perdaient) ; `Carte.retrouver` | Un arbre validé est reconduit quand le classeur est refait ; ses gestes réancrés par `Carte.retrouver` (la dette du lot 3, à solder ici) |
| **Kit = donnée** proposée une fois par secteur, sans kit le générique | Formes génériques au référentiel ; un kit ajoute des formes de métier (unités × prix pour les semi-conducteurs) sans toucher au code |
| **Frontière gratuite d'abord** ; un seul modèle Flash ; mesure N× à entrée identique | Catalogue, composition des unités, calage, triangulation : tout le code, gratuit, éprouvé sur cas fictif et NVDA/RVMD avant toute lecture payante |

**Ce qui diffère** : la carte se confronte à des documents (texte, jugement), l'arbre à des chiffres (écart mesuré) —
la confrontation est plus dure et plus automatique, ce qui doit permettre l'autonomie plus tôt que pour la carte.

### Partage M7 / M8 (proposé)

- **M7 (ce lot, gratuit, sans modèle)** : le catalogue de formes au référentiel ; l'objet « arbre » d'une ligne
  (forme, feuilles, origine de chaque feuille) et son calcul ; le **calage** sur les colonnes publiées ; la
  triangulation de deux arbres ; les lignes du bas ; les repères de l'année 1 (cases à remplir) ; gestes « choisir
  une forme », « nommer la grandeur d'une feuille ». Méthode de départ d'une ligne : la forme générique de son statut ;
  ses feuilles sont des cases vides de la commande de M8, **sans grandeur nommée**.
- **M8 (lecture payante)** : pour chaque feuille, nommer la grandeur observable et la trouver (pièce) ; proposer un
  arbre de rechange par le geste « changer de méthode » ; le tri rangement/méthode de §4 tient.

Formes génériques proposées : population × pénétration × valeur unitaire ; base installée × renouvellement × prix ;
dépense des clients × part captée ; clients × revenu par client ; volumes × prix ; carnet de commandes × rythme
d'écoulement ; (existantes) marché × part, lancement et pic, accord à conclure, dépense de plateforme.

### Questions pour l'utilisateur

1. **Seuil du calage** : un arbre est accepté s'il retrouve le chiffre publié de sa ligne à ± X % sur les colonnes
   publiées (*proposé* : ± 15 % sur la moyenne, sens des variations respecté) ; une ligne sans historique publié
   (pas encore vendue, part à estimer) n'a pas de calage, et le classeur le dit.
2. **Triangulation** : deux arbres par ligne pour les lignes lourdes seulement (*proposé* : poids ≥ 10 % de la base,
   seuil des axes de coût #140), un seul ailleurs.
3. **Consensus** : source à collecter par M2 (genre neuf) ; si aucune source admise ne le donne gratuitement, la
   case reste vide et nommée (*proposé* : pas de source payante).

### Réponses du 2026-12-21 et propositions en retour

1. **Calage** (question de l'utilisateur : comment ferait un fonds ?). Un fonds ne fixe pas un seuil d'écart : avec
   une hypothèse libre (le taux qui relie la grandeur observable à la ligne), on retrouve toujours le passé — un calage
   en niveau est une tautologie. Il fait trois choses : (a) il calcule le **lien implicite** sur chaque colonne
   publiée (ventes de la ligne ÷ grandeur observable) et regarde s'il est **stable** ou évolue de façon explicable ;
   sa dispersion **donne la fourchette** bas / haut du lien ; un lien erratique (aucune relation) fait rejeter
   l'approximation ; (b) **hors échantillon** : caler sur les colonnes anciennes, prédire la plus récente ;
   (c) **au fil des publications** : à chaque nouveau trimestre, prévu contre réalisé, l'écart **décomposé par
   feuille** (quelle grandeur s'est trompée) — c'est ce qui décide un changement de méthode. *Proposé* : les trois,
   par le code ; peu de colonnes publiées (NVDA : nouveau découpage sur 3 trimestres) → calage dit « faible », et le
   pont vers l'ancien découpage allonge l'historique quand il retombe sur la ligne. Le suivi prévu / réalisé se branche
   sur la reconstruction du classeur à l'arrivée de nouveaux comptes (H9).
2. **Triangulation** (utilisateur) : aussi pour les hypothèses qui pèsent sur la **valeur**, au-delà du compte de
   résultat (marge normative, intensité des investissements et du besoin en fonds de roulement, dilution, durée de
   l'avantage, probabilité de succès…). *Proposé* : le critère est la **sensibilité de la valeur** (une hypothèse
   triangulée si l'écart bas / haut déplace la valeur de plus de X %), classement en « tornade » comme un fonds ; la
   valeur est M10 → en attendant, M7 range provisoirement par poids (chiffre d'affaires, coûts), et M10 reclasse la
   commande de M8 par sensibilité dès qu'il existe. Le taux d'actualisation et la croissance terminale sont M10.
3. **Consensus** : collecté par M2 (genre neuf), source gratuite admise ; sinon case vide et nommée. VALIDÉ.

**Validé par l'utilisateur le 2026-12-21 (« Ok je valide »)** : calage en trois vérifications, triangulation par poids en
attendant M10, consensus collecté par M2.

### Lot 5 CONSTRUIT le 2026-12-21 (contrat 1.3.0, référentiel 1.3.0, migration 074)

Détail : `app/modules/classeur/ARCHITECTURE.md` « Lot 5 ». Gratuit, sans modèle.
- Bas du classeur : amortissements, rémunération en actions, impôt (taux du résultat avant impôt, montant si ce
  résultat est négatif), besoin en fonds de roulement ; trésorerie nette, mois de survie, émissions nettes d'actions,
  nombre d'actions (vide, nommé : M4 ne le relève pas — à ajouter aux comptes ou à M8), dilution, flux de trésorerie
  disponible ; repères de l'année 1 (prévision, consensus) en tête de la commande.
- Approximations : six formes au référentiel, dimensions vérifiées à la lecture ; approximation de départ pour une
  ligne sans aucun chiffre publié à sa maille (NVDA : les six sous-marchés d'Edge ; Hyperscale et ACIE non) ; calage et
  prévu / réalisé construits et éprouvés, **pas encore nourris** (M8 trouvera les grandeurs observables).
- Lu sur les vrais dossiers (fixtures) : NVDA impôt 15,1 %, besoin en fonds de roulement 23,2 %, trésorerie nette
  23,2 Md$ au 2026-07-26, rachats nets 39,4 Md$ ; RVMD 48 mois de survie, impôt en montant.
- Contrôles : `check_classeur_approximations` 49/0, négatif 34/34 ; `check_classeur` 74/0 (négatif 35/35),
  `check_classeur_gestes` 75/0 (négatif 44/44) ; écran rendu hors navigateur sur NVDA et RVMD.
- Reste : la collecte du consensus par M2 (genre neuf) ; le nombre d'actions dans les comptes de M4.

## 7. Lot 6 — le nombre d'actions (PROPOSÉ le 2026-12-21, à valider)

*Ce que ferait un vrai fonds* : la valeur par action divise la valeur des fonds propres par le nombre d'actions
**dilué le plus récent** ; la dilution à venir se juge sur la dilution passée (rachats d'une société rentable,
augmentations de capital d'une société qui consomme sa trésorerie).

**Mesuré le 2026-12-21 (gratuit, données structurées rangées en production)** — les deux sociétés déposent les trois
concepts : actions en circulation au bilan, nombre moyen de base, nombre moyen dilué.

| | dernier trimestre, dilué moyen | en circulation au dernier bilan | exercices, dilué moyen |
|---|---|---|---|
| NVDA | 24 186 M (T3 au 2026-10-25) | 24 304 M au 2026-01-25 seulement (pas déposé aux trimestres) | 25 070 → 24 940 → 24 804 → 24 514 (rachats) |
| RVMD | 214,9 M (T3 au 2026-09-30) = de base (perte : les options ne diluent pas) | 216,3 M au 2026-09-30 | 72,8 → 80,6 → 113,1 → 167,7 → 190,1 (augmentations de capital) |

Deux pièges constatés :
- **un nombre moyen ne s'additionne pas** : la ligne de gabarit ordinaire passerait par « exercice + cumul en cours −
  cumul comparable » pour les douze mois glissants, et par différence de cumuls pour un trimestre — faux pour un
  décompte ;
- **division d'action** : NVDA FY2024 porte 2 494 M (déposé avant la division par 10 de juin 2024) ET 24 940 M
  (refait après). La version la plus récemment déposée fait foi (même règle que les périodes refaites du lot A de M4).

**Proposé** :
1. **M4 (comptes)** : un genre de ligne « décompte » au gabarit (données, pas de code par concept) : la valeur
   DÉPOSÉE pour la période exacte, jamais une somme ni une différence ; à période égale, le dépôt le plus récent
   (division d'action) ; douze mois glissants = le dernier trimestre déposé, nommé tel. Trois lignes : actions en
   circulation (instant), nombre moyen de base, nombre moyen dilué. Contrat 2.8.0 → comptes refaits au passage suivant
   (gratuit).
2. **M7 (classeur)** : case « nombre d'actions » = **le plus grand** du dilué moyen du dernier trimestre et des actions
   en circulation au dernier bilan, si celui-ci est à la même date ou plus récent (prudent : une action de plus
   réduit la valeur par action ; NVDA 24 186 M, RVMD 216,3 M) ; l'autre chiffre montré à côté. Dilution nette
   **passée** calculée par exercice (dilué moyen d'un exercice ÷ précédent − 1 : NVDA ≈ −1,2 %/an, RVMD +13 % à
   +48 %/an) et montrée comme repère de l'hypothèse « dilution nette » à venir, qui reste à remplir (M8 ou vous).

**Validé par l'utilisateur le 2026-12-21** : base = le plus grand des deux ; relevé dans M4 (genre « décompte »).

## 8. Lot 7 — le consensus des analystes (arbitré le 2026-12-21)

*Ce que ferait un vrai fonds* : il prend le consensus d'un fournisseur (Bloomberg, FactSet), **daté**, avec le nombre
d'analystes et la fourchette (plus basse, plus haute) ; il le relève de nouveau après chaque publication de résultats
(les analystes révisent) et confronte sa propre année 1 à ce chiffre ; l'écart se justifie.

**Mesuré le 2026-12-21 (gratuit)** : l'agrégateur dont on a la clé gratuite (Financial Modeling Prep) rend le consensus
annuel de quelques très grandes sociétés : NVDA 43 analystes, exercice clos le 2027-01-25 : 423,6 Md$ (406,9 – 433,3),
cinq exercices à l'avance ; MSFT et AMD aussi ; RVMD, ASML, Safran, MongoDB, Krystal : « offre payante » (402).
Yahoo écarté : sa bibliothèque se présente comme un navigateur (exclu). La presse (Reuters…) cite le consensus LSEG /
FactSet avant chaque publication, pour toute société suivie, mais surtout le prochain trimestre ou l'exercice en
cours, et il faut une lecture payante.

**Arbitrage de l'utilisateur (2026-12-21, « Les deux »)** : l'agrégateur d'abord quand il couvre la société ; sinon un
article de presse citant LSEG / FactSet ; sinon case vide et nommée. Pas d'offre payante.

**Découpage** :
- **7a (gratuit, sans modèle)** : M2 — genre `consensus_des_analystes` (nature « interprétation », le plus récent),
  famille « agrégateur » entre le site et le web, adaptateur de l'agrégateur (la clé ne s'écrit jamais dans l'adresse
  rangée ; « hors de l'offre gratuite » est une raison nommée), relevé de nouveau au courrier (chaque nouveau rapport
  périodique) ; la source admise pour la nature « interprétation » (choix de l'utilisateur). Un pas `consensus` au
  parcours (le dossier n'attend pas : un repère manquant est une réserve). M7 — le classeur lit le document par le
  code (champs de l'agrégateur au référentiel), une case « prévue par un tiers » (bas ≤ moyenne ≤ haut, pièce
  obligatoire) par année du consensus ; le document entre dans la clé (nouveau consensus → classeur refait).
- **7b (la presse)** : le web sait le genre (requêtes au référentiel, domaines de presse admis) ; le chiffre d'un
  article est relevé par une lecture (M8, avec les autres feuilles à trouver) — d'ici là, la case dit « article rangé,
  chiffre à relever ».

### Lot 7a CONSTRUIT le 2026-12-21 (M2 référentiel 1.6.0 ; classeur contrat 1.4.0, référentiel 1.5.0 ; migration 075)

Détail : `app/modules/recueil/ARCHITECTURE.md` (agrégateur) et `app/modules/classeur/ARCHITECTURE.md` « Lot 7 ».
- M2 : genre `consensus_des_analystes`, famille `agregateur` (après le site, avant le web), adaptateur
  `agregateur.py` (clef donnée par le service, jamais rangée ; `hors_offre` nommé) ; consensus au courrier, et le
  courrier d'un dossier terminé consulte les familles sans dépense (registre, agrégateur).
- M1 : `financialmodelingprep.com` admise pour l'interprétation, niveau B, signée par l'utilisateur (rang 56 du journal,
  `app/db/seeds/emetteurs_agregateur_2026-12-21.json`).
- Classeur : pas `consensus` (après la collecte, personne ne l'attend) ; cases « prévu par les analystes » (bas ≤
  moyenne ≤ haut, pièce : document, analystes, jour du relevé) ; le document entre dans la clé.
- Mesure réelle gratuite (en mémoire, rien rangé) : NVDA année 1 (clôture 2027-01-25) 406,9 / 423,6 / 433,3 Md$,
  43 analystes ; année 2 661,5 / 727,2 / 769,6 Md$, 44 analystes ; RVMD et SpaceX « hors de l'offre gratuite »,
  cases vides qui le disent.
- Contrôles : `check_recueil_agregateur` 24/0 + négatif 19/19 ; `check_classeur_consensus` 31/0 + négatif 23/23 ;
  `check_classeur_persist` (075) ; suite 8461, seul rouge connu.
- **Déployé le 2026-12-21** (commit 15f13b6, backend et écran) ; vérifié en production au passage de 21:27 UTC :
  trois demandes répondues, classeur NVDA rang 2480 aux chiffres attendus (2 cases « prévu par les analystes »).
  Défaut trouvé : les classeurs RVMD et SpaceX établis avant la réponse disaient « pas encore collecté » pour toujours
  (un manque n'entrait pas dans la clé) → la raison du manque entre dans la clé (`manque:hors_offre`), [K6] et sa
  mutation ; suite 8462.
- **2026-12-22 : 7b TRANSFÉRÉ à M8** (décision de l'utilisateur : relever un chiffre dans un article est le geste de M8 ;
  ligne d'acceptation I10 de `M8-recherche-ciblee.md`). M7 clos sous réserve de H12.
- (Rappel) **7b** (la presse, pour RVMD et SpaceX) — le web doit savoir le genre, et le chiffre d'un article se relève
  par une lecture (M8) ; d'ici là, RVMD et SpaceX n'ont pas de consensus.
