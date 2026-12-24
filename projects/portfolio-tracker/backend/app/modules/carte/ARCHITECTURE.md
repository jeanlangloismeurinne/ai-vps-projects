# `app/modules/carte/` — la carte des sources de profit (M6)

Dossier d'ouverture, tri, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.

## Ce qui existe (lots 1 à 4b ; contrat 2.0.0, référentiel 2.0.0, 2026-12-13)

**Lot 5b-2 (2026-12-19, contrat 2.4.0, référentiel 2.7.0, migration 070 — « il manque X »)** :
- `chat._manque` : le modèle peut nommer ce qui manque (champ `manque`) ; proposé en recherche ciblée seulement si c'est
  un sujet pour la collecte, que la carte ne le range nulle part (`rangement.ou_est`, même règle que `coeur.couvrir`)
  et qu'aucune pièce montrée ne le nomme ; sinon `recherche_ecartee` (motif), sans renvoi ;
- `rangement.demander_une_recherche` (exporté par `contrat`, route `POST …/carte/recherche`, gratuite) : refus AVANT de
  ranger (`RechercheRefusee`) — carte refaite, pas un sujet, déjà rangé par la carte, **nommé par les documents du
  dossier** (`K.chercher` : le relevé l'a manqué, cause de méthode), déjà cherché par M2, déjà demandé, au-delà de
  `chat.recherches_max` entre deux validations ; rangée (table `profits_recherches`) avec le genre ciblé
  (`dossier.genre_cible`), l'empreinte ET le rang de la carte vue, les validations vues ;
- `dossier.toutes_les_demandes(…, recherches=)` : chaque recherche est une demande de la carte à M2 (sujet = X) ; une
  recherche pas encore lancée rouvre le pas (`VueCarte.a_demander`) même carte validée, si `recherches_permises` (étude :
  hors pause, filtres faits — seconde couche : le chef tient la pause) ; le pas rouvert, la carte se relève à l'arrivée
  des documents par la règle ordinaire (clé changée), une fois ;
- `rangement.recherches_a_l_ecran` (`vue_ecran(…, vue_recueil=)["recherches"]`) : état de la collecte (pas encore
  lancée, lancée, répondue, indisponible) et, sur la première carte rangée APRÈS celle vue (par le rang), où elle range
  le sujet ; écran : bouton « Chercher X » dans `ChatCarte.js`, liste « Vos recherches ciblées » dans `CarteEmetteur.js` ;
- gardé par `check_carte_chat` [H7-H9], `check_carte_dossier` [X], `check_carte_persist` [B7] et leurs négatifs.

**Lot 5b-1 (2026-12-19, contrat 2.3.0, référentiel 2.6.0, migration 069 — le chat de la relecture ; spécification
validée le même jour)** :
- `chat.py` : `repondre` — le modèle (section `chat` du référentiel, Flash) reçoit le tableau TEL QUE VOUS LE VOYEZ (vos
  corrections en cours rejouées, listées), l'inventaire hors lignes, les pièces de la carte P1, P2… (celles de la
  ligne interrogée d'abord, avec les lignes du document autour, prises dans `pieces` de la vue de l'écran) ;
  `_lire` vérifie chaque citation (pièce montrée, extrait d'au moins `extrait_mots_min` mots retrouvé mot pour mot
  dans le texte montré) et renvoie UNE fois une réponse fautive, puis la rend citations marquées ; chaque correction
  proposée (vocabulaire `GESTES`, identifiants L…) est rejouée APRÈS vos corrections en cours : montrée seulement si
  elle s'applique et change quelque chose (avec avant / après), sinon écartée avec son motif (sans renvoi) ;
- `rangement.demander_au_chat` (exporté par `contrat`) : refus AVANT l'appel (`QuestionRefusee` : carte refaite,
  question vide ou trop longue, ligne absente, correction en cours en conflit, modèle absent, plafond atteint) ;
  range la dépense de chaque question (`Depot.ajouter_question`, table `profits_chat`) — jamais son texte (la base
  le refuse) ; `budget_du_chat` : dépense depuis votre dernière validation (une question se range avec le nombre de
  validations vues) et plafond (`chat.plafond_usd`, 0,50 $), servi à l'écran (`vue_ecran()["chat"]`) ;
- la section `chat` est sans effet sur la clé de relevé (`dossier._SECTIONS_SANS_EFFET`) ;
- route `POST /v2/emetteurs/{e}/carte/chat` (seule route payante du module, sur votre clic) ; écran `ChatCarte.js`
  à côté du tableau (« pourquoi ? » par ligne ; proposition qualifiée puis confirmée → journal des corrections ; la
  saisie suit le dernier message, le fil défile au-delà de la hauteur de l'écran) ;
- gardé par `checks/check_carte_chat.py` [H1-H7] (+ `checks/negatif_carte_chat.sh`), `check_carte_api` [A7], `check_carte_persist` [B6]
  (+ leurs négatifs, migration 069 mutée comprise).

**Lot 5a (2026-12-19, contrat 2.2.0, référentiel 2.5.0 — vos corrections, spécification validée le même jour)** :
- deux gestes de plus pour vos corrections : `retirer` (une ligne sans sous-lignes sort du tableau ; son élément reste
  à l'inventaire) et `rattacher` (un élément non classé reçoit un métier ; lignes inchangées). Un débat proposé ne
  dit que `GESTES_DES_DEBATS` (consigne inchangée : aucune carte refaite) ; `Carte.arrivee` refuse les autres ;
- le moteur est `contrat.appliquer` (un geste, pur) ; `Carte.rejouer(gestes)` les rejoue un par un et rend le sort de
  chacun (`Sort` : appliqué, déjà acquis — il ne changerait rien —, conflit nommé ; un conflit n'arrête pas les
  suivants). Le tableau a au plus `dossier.tableau_niveaux` niveaux (3 : métier, ligne, sous-ligne) ;
- `Validation.gestes` (`GesteValide` : le geste et sa qualification, propre au dossier / cause de méthode) et
  `Validation.abandons` : rejouées sur la carte vue avant d'être rangées (conflit ou geste sans effet : refusée) ;
  toute correction de la validation précédente est reprise (même geste), déjà acquise, ou abandonnée — sinon la
  validation est refusée en la nommant (arbitrage du 2026-12-19 : jamais perdue en silence). Aucune table neuve ;
- `rangement.retenue` (la carte retenue = relevée + corrections de la validation en vigueur, avec le sort de
  chacune), `rangement.mesure` (corrections par qualification, part des lignes touchées par une cause de méthode ;
  seulement sur la carte validée), `rangement.apercu` (vos corrections en cours rejouées, rien d'écrit — route
  `POST /v2/emetteurs/{e}/carte/apercu` ; l'écran ne recalcule jamais le tableau) ;
- écran : `TableauLignes.js` (réel : glisser-déposer → gestes typés par clé, journal qualifié, bac des non classés,
  inventaire hors lignes) ; `CarteEmetteur.js` (journal repris de la validation en vigueur, conflits à trancher en
  tête, validation envoyant gestes et abandons, mesure affichée).

**Lot 4c (2026-12-18, contrat 2.1.0, référentiel 2.2.0 — relecture G7 de l'utilisateur)** :
- la **zone** n'est plus dans l'identité d'une ligne (`Element.cle` = produit × quoi × moment ; `ou` est un
  paramètre, les zones relevées jointes par « / ») ; la géographie s'exprime dans les métiers et sous-marchés
  publiés, ou dans un axe de suivi ;
- **point d'arrivée d'un débat** : `Debat.arrivee`, des `Geste` typés (`fondre`, `scinder`, `creer`, `deplacer`,
  `renommer`) ; `Carte.arbre()` (le tableau des lignes, niveaux) et `Carte.arrivee(gestes)` (pure : les gestes
  appliqués à une copie ; `GesteImpossible` motif nommé). Un geste qui ne s'applique pas fait refuser le débat au
  tour de correction. L'écran reçoit `arbre` et, par débat, `arrivees` ;
- **axes de suivi** : étape 5 du parcours (`consigne_axes`), `AxeDeSuivi` (angle, nom, paramètre, lignes du modèle
  seulement, effet, pièce citée), **sans plafond** ; leur échec laisse la carte lue. À la validation, `axes` retenus
  (`AxeValide`, proposé avec sa pièce ou le vôtre), sans plafond — l'utilisateur limite leur nombre.

- `contrat.py` (2.0.0) — l'objet `Carte` : ses **métiers** (`Metier` : statut vendu / en construction / candidat,
  origine synthèse / plancher des comptes / pages produits, découpage par produits / par sous-marchés publiés / en
  bloc, sous-marchés, pièce), l'**inventaire** (`Element` : produit × marché visé en champs fixes — quoi, précision,
  moment, où —, statut, stade, métier, autres noms, décision : ligne propre / plateforme / dans son métier / fondu ;
  sans métier = non décidé), les **lignes** qui en découlent (`lignes()` : chaque métier, ses sous-marchés, les
  lignes propres de ses éléments), les listes de l'émetteur avec leur couverture, débats, écarts entre les deux
  lectures, journal des étapes, refus, signaux, dépense, empreinte. La clé d'un élément est produit × marché ×
  moment × lieu, **sans la précision** (mesuré sur RVMD : « KRAS G12D » / « RAS G12D » d'un passage à l'autre).
  Une carte 1.x rangée se relit en tolérant ses champs disparus (`serialisation.depuis_dict(tolerant=True)`) et se
  refait (sa clé de relevé change avec le référentiel). Seul fichier importable.
- `parcours.py` — **le relevé** (lot 4b ; transposition du banc v6b, `roadmap/V3/mesures/2026-12-13-banc-carte-ABC/`),
  sept lectures du même modèle, chacune vérifiée par le code et corrigée une fois : (1) les métiers, le plancher
  des segments des comptes (axes `parcours.axes_plancher`) ajouté par le code s'il n'est repris par aucun ;
  (2) un produit des pages produits sans métier fait un métier candidat ; (3a) le découpage de chaque métier
  (moins de deux sous-marchés écrits → en bloc) ; (3b) l'inventaire, **deux lectures**, leur union, les écarts
  listés ; (3c) le classement en champs fixes, groupé par le code (une entrée moins précise se fond dans le seul
  groupe compatible ; « accord » vérifié sur la phrase) ; (3d) le stade relevé par le code dans une phrase qui
  nomme le produit et son marché ; (4) **la structure décide** chaque élément, puis au plus `debats_max` débats
  proposés par le modèle sur les lignes (L1…) ; enfin le contrôle contre les énumérations de la société, qui reçoit
  les autres noms (codes de développement) de chaque élément.
- `coeur.py` — paramètres (`referentiel.json` 2.0.0, validés à la lecture), forme comparable d'un nom, segments
  publiés, contrôle d'exhaustivité (`couvrir` : un élément couvre un nom qui le contient ou qu'il contient ; un
  MÉTIER ne couvre qu'un nom qui est son nom ou une partie de son nom, en mots entiers — « Sigma Therapeutics »
  n'est pas le métier « Therapeutics » ; un sigle ne couvre que le nom égal), comparaison de deux passages
  (`comparer` : métiers, découpage et lignes identiques ; le reste listé en variations).
- `releve.py` — ce que le parcours montre au modèle (`montres` : synthèse, pages produits en entier, documents non
  admis écartés) et la citation par M3. (`classement.py`, troisième lecture du contrat 1.x, est retiré.)
- `relecture.py` — le relecteur indépendant (ne voit que la carte : métiers et anciens noms, lignes, inventaire et
  décisions, et ses pièces DATÉES ; la règle des décisions lui est donnée, il ne la relève pas) et sa mesure : trois
  erreurs injectées dans une copie, chacune sur une LIGNE (oubli : une ligne propre, à défaut un métier ; marché
  inventé : le marché entier, champs compris, sur une ligne propre ; double compte). Le code refuse un marché non
  soutenu hors d'une ligne propre et un double compte hors des lignes (référentiel 2.1.0, lot 4b bis).
- Société absorbée (lot 4b bis) : l'étape 1 la donne à part (`societes_absorbees`) ; le code la range comme ancien
  nom du métier, sauf si la phrase qui présente le métier la nomme (alors un produit) ; un ancien nom relevé comme
  élément est retiré de l'inventaire. Un article en tête d'un sous-marché est retiré avant la vérification.
- **Un seul modèle** pour toutes les lectures (parcours et relecteur) : DeepSeek V4.1-Flash-1017, arbitrage du
  2026-12-12 — gardé par `check_carte` [G11].

## La carte dans le dossier (lot 3a, 2026-12-12)

- `dossier.py` — **relevée une fois** : la clé (`cle_de_releve`) = documents lus par M3 + segments publiés lus dans
  les comptes de M4 + la méthode (référentiel hors notes et hors section `dossier`). **M4 rouvert, lot C
  (2026-12-20)** : les documents arrivés par le relevé du courrier (`R.documents_du_courrier`) sont HORS de la clé —
  un rapport périodique met les chiffres à jour, il ne redessine pas les métiers ; la structure change si les
  segments publiés changent, ce que la clé lit déjà. L'écran les nomme (`non_lus`, `dossier.documents_non_lus`).
  Garde : `checks/check_courrier.py` [C6] [C7]. **Lot C bis (2026-12-20, contrat 2.5.0, migration 073
  `profits_releves`)** : votre bouton « relever la carte avec ces documents » (`rangement.demander_releve_courrier`,
  route `POST …/carte/releve`, gratuite) range une demande nommant les documents du courrier non lus (refus avant de
  ranger : carte refaite, rien de neuf) ; ces documents entrent dans la clé (`dossier.documents_demandes_a_lire`), et
  la carte sur laquelle vous l'avez demandé (son rang) est relevée UNE fois, même validée, sous la permission de vos
  recherches (hors pause, filtres faits) ; le pas se rouvre par sa dépense, votre validation est redemandée. Un
  courrier arrivé après la demande reste hors de la clé. L'écran dit le sort (`releves`). Garde : `check_courrier`
  [L1-L6], `check_carte_persist` [B8]. **Lot C ter (2026-12-20, contrat 2.6.0, référentiel 2.8.0, sans
  migration)** : une carte relevée après votre validation part de cette validation (`contrat.retenus_de` →
  `C.Retenus`, passé par `dossier` à `parcours.relever`). (1) Le découpage de chaque métier validé est reconduit
  (`parcours.metier_valide` : mêmes segments publiés, sans segment le même nom ou un ancien nom, jamais un nom
  voisin) avec ses sous-marchés et leurs pièces ; seuls les autres métiers vont au modèle à l'étape 3a, aucun appel
  s'il n'en reste pas. (2) Débats et axes : le modèle reçoit ce que vous avez retenu (`consigne_retenus`) et ne
  propose que des ajouts ; un même point d'arrivée de débat ou un même nom d'axe est retiré par le code ; chaque
  proposition est marquée « document nouveau » ou « déjà lu » (`Carte.documents_lus` ; carte antérieure : le
  courrier arrivé depuis). (3) L'écran montre vos axes et débats à reconduire (`rangement.reconduction`, cochés
  d'avance, non reconductibles si leurs lignes ont disparu) ; votre validation suivante reconduit
  (`{"reconduit": rang}`) ou abandonne (`abandons_axes`, `abandons_debats`) chacun, sinon elle est refusée.
  Garde : `checks/check_carte_reconduction.py` [T1-T9], rougi par `negatif_carte_reconduction.sh`. **Lot C quater
  (2026-12-20, contrat 2.7.0, sans migration ni changement de référentiel)** : une ligne garde son identité d'une relève
  à l'autre — `Carte.retrouver` (détenteur unique) cherche le PRODUIT d'une clé de la carte validée absente de la
  carte relevée (même nom, à défaut un autre nom ; libellés compatibles exigés si l'un est une ligne propre) : un
  candidat → retrouvée, mentionnée ; plusieurs → ambiguë, nommée ; une ligne de métier ou de sous-marché n'est
  jamais « retrouvée » (le découpage reconduit la tient). Sert à la reconduction (`lignes_retrouvees`, les
  reconduits portent les nouvelles clés), au rejeu de vos corrections (`Carte.rejouer(…, depuis)`, `reancrer` ;
  l'écran les reprend réancrées, `retenue.gestes`) et au classeur (`gestes_retenus`). Un métier reconduit garde le
  nom validé, le nom relu devient un ancien nom. Garde : `checks/check_carte_identite.py` [Q1-Q7], rougi par
  `negatif_carte_identite.sh`. Relevée seulement si l'appelant
  le permet (étude : filtres faits, hors pause, pas de la carte pas fait ou `relire_dossier_termine`) ; le
  **relecteur relit dans la même étape** ; la carte est rangée avec sa relecture et sa dépense, réussie ou non.
  Sans modèle : elle attend (rien de rangé) — sauf sans passage (aucun appel, carte vide rangée et dite). Après un
  échec (de la carte OU du relecteur), relevée de nouveau tant que le pas n'a pas échoué deux fois.
  **Le pas** (`pas_carte`) déclare la dépense une fois (rejeu compris), rend l'échec une fois par passage, puis
  « fait », ou « indisponible » avec ce qui reste (liste non couverte, élément sans métier, rien à relever).
- `rangement.py` — cartes rangées (empreinte = JSON canonique de la carte et de sa relecture) ; **votre
  validation** (G7) : signée (jamais « systeme »), motivée (`dossier.motif_min`), sur la carte EN VIGUEUR désignée
  par son empreinte (une carte refaite entre-temps fait refuser), une carte lue seulement ; entre `debats_min` et
  `parcours.debats_max` débats, chacun nommant au moins une ligne de la carte (nom et marché ramenés à la forme
  comparable) ; un débat proposé (`propose`: son rang) garde sa pièce, le vôtre n'en a pas. La plus récente est en
  vigueur ; `vue_ecran` dit si elle porte sur la carte en vigueur.
- `serialisation.py` — carte, relecture, validation en JSON et retour à l'identique (même forme que celle des
  filtres ; les deux modules ne s'importent pas).
- `depot_base.py` — seul fichier à nommer les tables `profits_*` (migration 068, **appliquée le 2026-12-12**) :
  `profits_cartes`, `profits_declarations` (une carte déclarée une fois, par l'unicité), `profits_validations` ;
  ajout seul (triggers + privilèges, garde [068/K1]).
- Chez l'étude : le pas `carte` (après les filtres), l'interrupteur `lecture_humaine.carte` = **true** (question
  3 → a ; cible : le couper quand les étalons le justifient), `etude.valider_carte` (validation + acte, une
  transaction). Chez le chef de dossier : un pas rouvert redemande votre relecture.

## Ce que la carte demande à la collecte (lot 3b, 2026-12-12 ; contrat 1.3.0, référentiel 1.4.0)

- `dossier.demandes` du référentiel : la **présentation aux investisseurs** depuis la clôture des derniers comptes
  (rien demandé « depuis » sans clôture connue) et la **liste des programmes ou des produits** (genre neuf de M2) ;
  chaque demande validée contre les genres de la collecte (étendue, motif, un genre une fois).
- `etablir_au_dossier` reçoit `vue_recueil` et `vue_lecture` : la carte n'est relevée qu'une fois ses demandes
  **réglées** (ni en cours, ni en échec : un échec attend sa relance) ET chaque document collecté **mis en lecture**
  — sinon relevée sans eux, puis de nouveau à leur arrivée (payée deux fois).
- `pas_carte` lance ses demandes (dans l'`Envoi` de M2 que l'appelant range), les suit par `R.suivre_demandes`
  (détenteur unique : la dépense web déclarée une fois), relance un échec à son exécution, rend l'acte que la
  collecte attend de vous, et nomme un document introuvable en réserve (« indisponible », le dossier continue).
- Chez l'étude : le suivi de l'évaluation des sources inconnues (`pas_evaluation`) passe **après la carte** (le web
  y rencontre des sources que la collecte initiale n'avait pas vues : sinon leur jugement ne serait jamais déclaré).
- Les PDF (présentations, tableaux de programmes) : gardés bruts par M2, lus par M3 (lecteur 1.3.0), conv. #150.

## Ce que la carte montre au modèle (lot 4, 2026-12-12 ; contrat 1.5.0, référentiel 1.6.0)

- Constat gratuit avant la première dépense (outil `tools/mesurer_carte.sh a-blanc`) : les 40 passages trouvés par
  expressions venaient tous des rapports annuels et trimestriels ; la présentation de NVDA (185 lignes) n'en donnait
  aucun, même sans plafond — les expressions sont le vocabulaire des rapports, pas celui des diapositives.
- `releve.montres` : d'abord les documents des genres que la carte DEMANDE (`coeur.genres_entiers`, tirés de
  `dossier.demandes`, seule liste) montrés **en entier** par M3 (`K.documents_en_entier`, plafonds
  `lecture.documents_entiers`) ; un document trop long ne garde que ses lignes d'au moins `mots_min_si_long` mots
  (règle de forme : menus, listes de pays) et la carte le signale ; au-delà du plafond d'ensemble, nommé. Puis les
  passages par expressions dans les AUTRES documents. Identifiants renumérotés P1….
- Un document dont la source n'est pas admise par la fiche (M1 `qualifier`, via `K.documents_non_admis`) n'est
  montré nulle part, et la carte le nomme ; sans fiche, rien n'est écarté et la carte le signale. L'étude passe la
  fiche ; la clé de relevé porte les documents écartés (une admission après coup fait relever la carte) et les
  genres lus en entier.
- Gardé par `check_carte` [L4] et ses mutations dans `negatif_carte.sh`.

## La recherche ciblée (lot 4, 2026-12-12 ; contrat 1.6.0, référentiel 1.9.0 ; M2 contrat 1.1.0)

*Ce que ferait un vrai fonds* : l'analyste ne demande pas « une liste de produits » au hasard ; il cherche les produits
de chaque métier que la société publie, puis va chercher ce qu'il n'a pas su placer.

- Chaque demande du référentiel dit comment son document est montré (`lecture`) : `entier` (la présentation),
  `lignes_longues` (une page de produits ne garde JAMAIS ses lignes courtes, quelle que soit sa taille : menus,
  listes de pays). Mesuré sur NVDA : les pages DSX et IGX, lues en entier, fournissaient 20 lignes sur 39.
- La demande `par_metier` (un seul genre, qui doit admettre un sujet au référentiel de M2) devient une demande
  CIBLÉE par métier publié (`dossier.metiers` : membres des axes `axes_des_metiers` de M4, noms distincts, au plus
  `metiers_max`) ; avec moins de deux métiers (une biotech), la demande générique reste. NVDA : quatre (deux axes
  publiés) ; RVMD, SpaceX : la demande générique.
- Après le relevé, chaque nom publié NON COUVERT de la PREMIÈRE carte lue sous la version de la méthode en vigueur
  devient une demande ciblée (`demandes_des_manques`, au plus `manques_max`), lancée dans le même pas. Lire les manques
  sur la première carte et non la dernière fait qu'un manque n'est demandé qu'UNE fois : le relevé suivant (ses
  documents arrivés, la clé change) ne rajoute rien.
- M2 (`Demande.sujet`, contrat 1.1.0) : sur le site, seuls les liens qui portent TOUS les mots du sujet sont lus ; sur
  le web, la requête `requete_sujet` nomme le sujet ; la clé d'une demande sans sujet est inchangée.
- Gardé par `check_carte_dossier` [M], `check_carte` [L4], `check_recueil` [B14] et leurs mutations.
- **Une carte que vous n'avez pas encore relue suit la méthode et les documents en vigueur** (le dossier est arrêté
  pour votre relecture de la carte) : elle se refait quand sa clé a changé, même interrupteur
  `relire_dossier_termine` coupé — seulement si une carte est déjà rangée et que sa clé a changé, jamais pour
  réessayer un échec (`releve_si_perimee`). Une carte relue n'est pas touchée. Et quand la carte doit demander de
  nouveaux documents (`VueCarte.a_demander`), l'étude rouvre son pas : seul ce pas lance les demandes, sans quoi la
  carte attendrait des documents que personne ne demande (trou constaté le 2026-12-12 sur NVDA, arrêté pour
  relecture : la méthode 1.9.0 ne pouvait pas l'atteindre). Gardé par `check_carte_dossier` [N].

## Ce qui n'existe PAS encore

- Mesure agrégée sur le portefeuille : à faire. Outil de mesure du
  relecteur seul : `tools/mesurer_carte.sh relire TICKER` (rien rangé).

## L'écran (lot 3c, 2026-12-12 ; contrat 1.4.0, référentiel 1.5.0)

- `ecran.py` : `pieces_de` (toutes les pièces que l'écran montre), `page_de`, `pieces_a_l_ecran` — par pièce M3 :
  les lignes autour (`ecran.lignes_autour`), les siennes surlignées (au plus `ecran.lignes_citees_max`, coupure
  dite), lues dans la lecture SOUS LAQUELLE elle a été citée ; la page si cette lecture est la courante (sinon
  dit pourquoi) ; `valeur` (M3, au jour de la lecture). Pièce inconnue ou lecture disparue : `manque` nommé.
- `vue_ecran(depot, e, connaissance=, connaissance_depot=)` (les deux ou aucun) : + `pieces`, `regles_validation`
  (bornes du référentiel), `carte.cles` (clé de chaque élément, ce que désignent relecteur et débats) ; au lot 4b,
  `carte.lignes` (clé et description de chaque ligne) et `carte.cles_metiers` ; l'écran montre métiers, lignes,
  inventaire et décisions, et un débat désigne une ligne par la clé que sert le serveur.
- Route `app/api/carte_v2.py` ; écran `frontend/components/v2/CarteEmetteur.js`. `ecran` et `version` hors de la
  clé de relevé (`dossier._SECTIONS_SANS_EFFET`).

## Gardé par

- `checks/check_carte.py` (sans base, modèle simulé) + `checks/negatif_carte.sh` — lots 1 et 2.
- `checks/check_carte_api.py` + `checks/negatif_carte_api.sh` — lot 3c (route et vue des pièces, hors ligne).
- `checks/check_carte_dossier.py` + `checks/negatif_carte_dossier.sh` — lots 3a et 3b (sans base, déclencheur
  compris ; [Q] : les demandes, le vrai PDF des programmes de RVMD de bout en bout, une source inconnue jugée et
  déclarée).
- `checks/check_carte_persist.py` + `checks/negatif_carte_persist.sh` — en base (transaction annulée ; négatif sur
  base jetable, code et migration mutés).
- Société fictive et modèle simulé partagés : `checks/_carte_fictive.py`.
- `checks/check_charte_modules.py` (accès, préfixe `profits_`).

## Faut-il chiffrer cette ligne à part ? (contrat 2.8.0, migration 083, 2026-12-24)

`decoupages.py`, réglé par `decoupages.json` (à part du référentiel, dont la version ferait relever les cartes). À votre demande (≈ 0,002 $), le modèle relève dans les documents d'un an les
découpages que la société publie, phrase à l'appui ; le code vérifie chaque citation, puis conseille par activité, à chaque lecture de l'écran et gratuitement :
- **chiffrer à part** : poids publié ≥ 10 % des ventes, et poids × écart de croissance avec l'ensemble ≥ 1 point ; **suivre** : une croissance sans poids, ou un poids que rien ne rattache à cette activité ;
  sinon **fondre**. Un seul axe par activité, celui qui sépare le mieux les croissances ; des ventes publiées en montant l'emportent toujours.
- Une part de tout le groupe se loge dans une activité entre max(0, part + activité − total) et min(part, activité). Une croissance en mots donne un intervalle, jamais un nombre ; « demande » n'est pas « ventes ».
- Le geste `decouper` refait les sous-lignes d'une ligne sans rompre son lien aux ventes publiées (`noms` vide : en bloc). Le chat ne le propose pas encore (`GESTES_DU_CHAT`).

**Limites.** Une activité naissante (légère mais qui double) est conseillée « fondre » ; la marge n'est pas regardée ; une société sans ventes par activité n'a pas de conseil.
Contrôles : `check_decoupages.py`, `check_carte_persist.py` [B9].
