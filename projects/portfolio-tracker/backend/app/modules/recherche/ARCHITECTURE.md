# `recherche` (M8) — l'enquête : chiffrer le classeur

Dossier : `roadmap/V3/M8-recherche-ciblee.md`. Contrat : `contrat.py` (2.0.0, seul fichier importable du dehors). Référentiel : `referentiel.json` (2.0.0). Tables :
préfixe `enquete_` (078 à 080). Les lots 1 à 4b (fiches, lecture case par case, décompositions, clé de répartition) ont été retirés le 2026-12-24 ; ils se relisent à l'étiquette
git `savepoint/m8-avant-tri`.

| Fichier | Ce qu'il tient | Gardé par |
|---|---|---|
| `coeur.py` | référentiel, périmètre d'un passage, ligne de coût sans pente | `check_recherche` [L1]-[L3] |
| `dossier.py`, `dehors.py` | les documents montrés, la citation d'un chiffre, qui en répond | `check_recherche` [L9], [L11] |
| `releve.py`, `enquete.py`, `consignes_enquete.py` | l'enquête d'une ligne, de bout en bout | `check_enquete` |
| `partage.py` | les lignes non publiées d'une activité publiée, chiffrées ensemble | `check_partage.py` |
| `relecture.py` | la seconde lecture de chaque fait | `check_enquete` [Q4] |
| `societe.py` | coûts, impôt, dilution, long terme | `check_hypotheses` |
| `developpement.py` | les produits à venir | `check_developpement` |
| `rangement.py` | ranger, périmer, porter au classeur | `check_estimations`, `check_hypotheses`, `*_persist` |
| `page.py`, `correction.py` | la synthèse, vos corrections, votre accord | `check_page` |
| `publies.py` | les trimestres publiés en texte seulement, prouvés par l'addition | `check_publies` |
| `fond.py` | le travail de fond et son pas | `check_fond`, `check_travaux_persist` |

## Une activité publiée, des lignes qui ne le sont pas (`partage.py`, 2026-12-25)

- L'activité se prévoit comme toute ligne publiée ; son dernier exercice se partage UNE fois (part de chaque ligne, puis sa croissance) ; une ligne, choisie par le modèle à la majorité, se **déduit**.
  Le code tient les sommes : au central, les lignes font exactement l'activité, chaque année. Cinq réponses, médianes ; ≈ 0,002 $.
- Au total de la société, l'activité se compte une fois, avec sa propre fourchette ; ses lignes entrent au classeur, pas elle. Corriger une ligne déplace celle qui se déduit, pas le total.
- **Mesuré** (Schneider, trois passages) : centres de données 9,4 puis 9,5 Md€ en 2026 à consigne égale ; 11,7 une fois la croissance de l'activité montrée. Estimées seules, les deux lignes donnaient 7,8 et
  10,9 puis 39 Md€, pour une activité publiée à 33.
- **Limite** : la part de départ n'est appuyée que par une part des commandes ; c'est le premier jugement à relire.

## La seconde lecture (`relecture.py`, 2026-12-24)

- Le code vérifie qu'un chiffre est écrit dans sa phrase ; il ne voit pas qu'il est mal nommé. Un second regard ne reçoit que la phrase, le nombre et l'étiquette ; il dit d'abord ce que le nombre
  compte, puis se prononce sur une liste fermée. Contesté : renvoyé une fois avec ce que dit la phrase, puis refusé. Une réponse absente laisse passer.
- **Mesuré** sur les faits déjà jugés à la main : 15 des 17 mauvaises étiquettes de RVMD vues ; dans les deux carnets, 11 faits en vigueur contestés, dont 7 à raison ; 0,02 $ les deux carnets.
- **Ce qu'elle ne voit pas** : une base de pourcentage qu'aucun texte ne dit, un graphique dont les étiquettes sont mêlées (`chiffre_indecidable` s'en charge), une durée fausse pour un montant juste.
- Une ligne de tableau n'est jamais contestée pour « un autre élément » : c'est presque toujours une autre période.

## Une estimation se révise (2026-12-24)

- Le code compare les faits montrés à ceux de la dernière estimation (`vus`). **Rien de neuf : la même estimation, sans un appel.** Du neuf : le modèle dit quels éléments il oblige à rouvrir (majorité
  de trois) ; ceux-là se rejugent à neuf, sans voir l'ancienne valeur ; les autres sont gardés. Un chiffre employé qui est touché fait remonter le modèle de la ligne.
- **Essayé et rejeté** : montrer l'ancienne valeur en demandant de la garder « sauf si un fait la contredit ». Stable à 0 %, parce que le modèle la gardait toujours, même devant un fait qui la contredisait.
- **Mesuré** (RVMD, 2ᵉ ligne, 2027) : un fait fictif « 22 % des éligibles sont traités » fait passer la part servie de 0,50 à 0,22 et les ventes de 1,59 à 0,76 Md$ ; un fait sans rapport ne bouge rien.
- **Limite** : la stabilité vaut entre deux révisions. Une estimation remontée de zéro reste bruitée (pancréas 1ʳᵉ ligne : 3,7 à 5,2 Md$ sur le même carnet) ; c'est sa fourchette qui le dit.
- Les coûts se rouvrent tous si les ventes prévues bougent de plus d'un dixième ; le calendrier d'un produit à venir, si le dossier a changé.

## L'enquête sur une ligne (`enquete.py`, 2026-12-23 ; pur)

`question`, `grandeurs`, `bornes` : les comptes du classeur, la base et le carnet mis en forme pour le module `calcul` (même contexte que le
prototype réglé). Point de départ = dernier trimestre publié, à défaut la base, jamais pour une ligne qui vient de naître ; volume du marché,
prévision de tiers et faits contredits marqués. Contrôle : `check_enquete.py` [Q1]-[Q3], `negatif_enquete.sh`.

### L'enquête de bout en bout (`releve.py`, `consignes_enquete.py`, contrat 1.14.0 ; `enqueter`)

Dossier (deux lectures au plus par version du dossier) → base de la ligne → calcul → ce qui manque, cherché au dehors (trois par tour, deux tours) →
calcul. Consignes copiées du prototype réglé. Le dehors passe par `Moyens` (réel : `MoyensReels`, sur la connexion de l'appelant).
- **Aucun besoin n'est payé deux fois** en 30 jours, même sous d'autres mots ; plafond par passage au référentiel.
- **Un libellé du carnet recopié sur un autre chiffre est refusé** (constaté : 4 faits sur 9 au premier passage réel).
- **Celui qui parle se cherche dans le passage**, pas dans la seule phrase : une transcription le nomme au-dessus.
- Contrôle : `check_enquete.py` [Q4]. Outil : `tools/mesurer_enquete.sh TICKER "groupe|ligne" COLONNE [--conserver] [--sans-web]`.
- **Limites** : un fait refusé pour sa forme est perdu jusqu'à la prochaine recherche de ce besoin ; un libellé faux mais original n'est pas vu.
- **`trajectoire`** : les années détaillées d'une ligne, même carnet, même modèle, plafond commun ; l'année entamée = le publié + le reste estimé ; une baisse ou plus d'un
  doublement d'une année sur l'autre se signale.

### Ranger, périmer, accepter (`rangement.py`, contrat 1.15.0, migration 078)

- **`ranger_estimation`** : la trajectoire d'une ligne avec ses calculs, ses jugements et la clé des faits du carnet employés ; la même deux fois : une ligne.
- **`estimations`** : la dernière de chaque ligne ; `perimee`, calculé à la lecture : fait employé rayé, ventes publiées ou années du classeur changées, ligne disparue.
- **`gestes_d_une_estimation`** (aperçu) et **`accepter_estimation`** (votre accord) : un geste « saisir » de M7 par année, dans la transaction de l'appelant ; auteur
  humain exigé ; un refus de M7 annule tout. M8 n'écrit aucune table d'un autre module.
- Contrôles : `check_estimations.py` [R1]-[R3], `check_estimations_persist.py` [P0]-[P3] ; négatifs du même nom.

### Les coûts, la société et le long terme (`societe.py`, contrat 1.16.0, migration 079)

- **`demandes`** : les lignes de coût et de société commandées, avec tout leur historique, et la croissance de long terme de chaque ligne vendue. Ratio régulier : année 1 et niveau
  normal, pente par le code ; montant, ou historique cassé (le plus haut au moins 2 fois le plus bas) : chaque année se juge.
- **`juger_la_societe`** : une lecture du dossier par version (prévisions de la direction, exercice en cours), puis TOUTES les hypothèses jugées ensemble, avec les ventes estimées
  sous les yeux ; médiane de cinq, majorité exigée, bornes au référentiel.
- **L'échelle d'un tableau se lit dans son en-tête**, au-dessus de la ligne citée, par le code (constaté : des milliers lus en millions, RVMD, deux fois).
- **Corrigé** : `calendrier_propre` ne regardait que l'exercice du classeur ; la cassure d'un historique ne pouvait jamais se voir.
- Rangement, péremption (fait rayé, historique nouveau, ventes réestimées) et accord : comme les estimations. Contrôles : `check_hypotheses.py`, `check_hypotheses_persist.py`.

### Les lignes pas encore vendues (`developpement.py`, contrat 1.17.0)

- **Quatre questions séparées** : lancement, pic, fin d'exclusivité, probabilité (une lecture du dossier pour toutes les lignes, médiane de cinq, dates cohérentes, phrase vérifiée
  dans le document) ; puis les ventes au pic par la même enquête, **supposé approuvé**, à l'année du pic. La probabilité ne se mélange jamais aux ventes.
- **Le taux de base** (part des essais de phase 3 qui aboutissent) se cherche une fois par société et reste au carnet ; le jugement part de lui.
- **Un chiffre isolé parmi d'autres chiffres isolés** (graphique dont le PDF mêle les étiquettes) est refusé : son libellé ne se décide pas (constaté sur NVDA et RVMD).
- **Unités** : un accent, un pluriel ou « pourcent » à sa place se lisent ; « 55,000 patients » est écrit en entier.
- Rangé dans `enquete_hypotheses` sous le genre `developpement`. Contrôle : `check_developpement.py` [D1]-[D4]. Outil : `tools/mesurer_developpement.sh`.
- **Limite** : la preuve est une phrase réelle du document, mais le code ne vérifie pas qu'elle parle du bon produit (constaté : le brevet de RASONQUE cité pour zoldonrasib).

### Les lignes d'un même marché (`developpement.py`, contrat 1.18.0, 2026-12-24)

- **Ventes au pic par filtres** (module `calcul`, jeu `AU_PIC`) : voir son `ARCHITECTURE.md`. Le prix d'un produit pas encore vendu part de celui que la société
  pratique sur ses lignes vendues (`_Passage.lu`), son écart dit.
- **Deux produits pour les mêmes clients se les partagent** : même case de marché à la carte → une répartition jugée ensemble, concurrents compris, qui fait 1 (médiane des réponses valides) ;
  sans majorité, le signal dit que ces ventes ne s'additionnent pas. Constaté sur RVMD : 101 % des malades servis par deux produits jugés seuls.
- **Un client servi plus tôt manque ensuite** : les couples (avant, après) sont relevés à la majorité et signalés avec la probabilité et l'année ; rien n'est retiré en silence.
- **Le taux de base ne se périme pas** avec sa source (une statistique sur quinze ans d'essais) : il est montré avec ses dates.
- **Titre emprunté** : un fait qui reprend mot pour mot le titre d'un fait du carnet pour un chiffre éloigné de plus d'un quart est renvoyé, même sous un autre périmètre.

### La page de synthèse, vos corrections, votre accord (`page.py`, `correction.py`, API `enquete_v2.py`)

- **`page.vue`**, pure : l'année qui vient (estimé, consensus ou courtiers, direction), les ventes et la marge par année, tous les jugements classés, les exceptions, le sondage, les produits à venir.
- **Un seul effet pour comparer** : les dollars de résultat par an que la fourchette d'un jugement déplace. Une vente y pèse par la marge que laissent les coûts proportionnels ; un amortissement par l'impôt ;
  un besoin en fonds de roulement par ce dont il grandit ; un produit à venir par sa probabilité. C'est un classement, pas une valorisation (M10).
- **Petites lignes** (hors du périmètre de l'enquête) : le rythme du dernier trimestre publié, au niveau où la société le publie ; marquées, jamais portées au classeur.
- **Prévisions d'autrui** : la prévision du dernier trimestre s'ajoute au publié ; une prévision antérieure aux dernières ventes publiées ne compte plus.
- **Corriger** refait le calcul rangé (`calcul.recalculer`) ; il faut d'abord qu'il redonne son chiffre. Une correction du niveau normal entraîne la pente.
- **Signer** : sur la page que vous avez vue (`cle`), par un humain ; vos corrections se rangent comme une estimation de plus, à votre nom, puis tout entre par les gestes de M7. Rien d'autre n'écrit au classeur.
- Contrôle : `check_page.py` [P1]-[P5].

### Ce que la société ne publie qu'en texte (`publies.py`, contrat 2.2.0, 2026-12-25)

- **Une période entre quand elle se prouve** : dans un même document, une vente de chaque activité de premier niveau et un total qui tombent juste. Une région tombe juste aussi : la plus grande somme compte, et
  elle doit peser ce que pèse le dernier exercice. Jamais le libellé. Rien n'est rangé : `page.ouvrir` et `classeur_complete` recalculent à chaque lecture ; un nouveau trimestre périme donc les estimations.
- **La croissance que la direction prévoit** (`page.croissance_prevue`) devient des ventes depuis le dernier exercice publié ; la dernière annonce seule ; « organique » dit ce qu'il laisse dehors (change, périmètre).
  Sans consensus publié, elle sert de repère à l'année en cours.
- Contrôle : `check_publies.py` [U1]-[U6], `negatif_publies.sh`.

### Le travail de fond (`fond.py`, migration 080)

- Un travail (une ligne vendue, les coûts, les produits à venir) à la fois, **à côté** du passage de l'étude, sans transaction : il dure un quart d'heure et un verrou tenu si longtemps bloque les autres
  (constaté le 2026-12-24 avec les outils de mesure, qui en tiennent une).
- Le journal `enquete_travaux` note le début et la fin : un travail vain ne se reprend pas avant 30 jours, sauf si ce qu'il regarde change ; deux coupures l'arrêtent ; le plafond de la société aussi.
- Le pas `enquete` du chef de dossier lit l'avancement et déclare la dépense une fois. **Interrupteur `travail_de_fond` de l'étude : coupé** jusqu'à l'acceptation de M8 ; le réglage
  de service `ENQUETE_DE_FOND` (`backend/.env`, des sociétés séparées par des virgules) l'allume pour quelques-unes.
- Contrôles : `check_fond.py` [F1]-[F4], `check_travaux_persist.py` [W0]-[W3].
