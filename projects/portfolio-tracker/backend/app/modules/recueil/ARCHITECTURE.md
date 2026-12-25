# Collecte de sources — `app/modules/recueil/`

Contrat **1.3.0** (2026-12-22 : `sujet_mots_max(genre)` — le plafond de mots d'un sujet est propre au genre : 8 pour la liste des produits, cherchée sur le site où un lien retenu porte tous les mots du sujet ; aucun pour les chiffres cherchés au web ouvert ; gardé par [B14]. 1.1.0, 2026-12-12 : `Demande.sujet`, la recherche ciblée demandée par la carte, M6 lot 4). Module M2 du plan `roadmap/V3/07-avant-comite.md`. **État : ACCEPTÉ le 2026-11-28.** Prouvé
hors ligne sur société fictive (`checks/check_recueil.py`, `check_recueil_evaluateur.py`), en base
(`check_recueil_persist.py`, migration 064 appliquée en production le 2026-11-22), puis en réel sur
NVDA, RVMD et SpaceX le 2026-11-22 (déclencheur et écran : module `etude`). L'évaluation réelle d'une
source inconnue (B6) est reportée à M6, premier module qui demande du web ; l'évaluateur n'a été
essayé en réel qu'EN MÉMOIRE (`tools/essai_evaluateur.sh`). Acceptation et tri de l'ancien code :
`roadmap/archive/V3-M2-collecte-sources.md`.

*Ce que ferait un vrai fonds* : la documentation reçoit une demande de l'analyste, rend les documents
eux-mêmes avec leur provenance, ou répond « ça n'existe pas » en disant pourquoi ; elle ne lit pas
les documents pour lui.

## Ce qu'il rend

Le **recueil d'un émetteur** (`contrat.Recueil`), lu par une seule fonction : `contrat.lire_recueil`.
Pour chaque demande (un **genre** de document au référentiel, un émetteur, une date de départ ou une
adresse), la dernière **réponse** : des documents bruts — chacun avec sa provenance (adaptateur,
adresse, registre, numéro, partie, date de publication, date des faits, document amendé, mention) et
la qualification que M1 donnait à son adresse au jour de la collecte — ou une **indisponibilité**
nommée (raison au référentiel, chaque source essayée avec ce qu'elle a dit). Le contenu brut se lit
par `contrat.lire_contenu(empreinte)`.

## Comment c'est construit

```
contrat.py        objets, dépôt (interface + mémoire + base), lecture, gestes, pas du chef de dossier
coeur.py          l'ordre des sources, l'identité, le rangement, les deux pas (aucun formulaire)
depot_base.py     le rangement en base (tables recueil_*, migration 064) — seul fichier à les nommer
referentiel.json  genres de document, ordre des familles, raisons d'indisponibilité
adaptateurs/
  __init__.py     l'interface d'un adaptateur (Appel, Trouvaille, Identification), la reprise unique
  registre_sec.*  dépôts de la SEC : le SEUL endroit où s'écrivent formulaires et adresses du registre
  site.*          les pages de l'émetteur, aux lieux de sa fiche (jamais devinés)
  web.*           un moteur de recherche INJECTÉ ; domaines de la fiche d'abord (#133)
  exa.*           le moteur réel : chercher, et le texte des pages qui refusent la lecture directe
  deepinfra.*     le modèle réel : un objet JSON et ce qu'il a coûté ; reprises sur « occupé » ; niveau
                  de service « flex » (−20 %) et prix des jetons servis par le cache au référentiel
  apercus.*       un aperçu d'article payant est un signal (#149) : UNE recherche par son titre rend la
                  pièce d'origine ou la reprise sous licence, reconnue par le code (aucun modèle)
  transport.py    le seul fichier qui touche le réseau (lire, envoyer en JSON ; bibliothèque standard)
evaluateur.py     l'évaluateur réel des sources inconnues (rôle distinct du collecteur)
evaluateur.json   son modèle, sa consigne, ses recherches de publications — jamais dans le code
```

**L'évaluateur réel** (#145) : pour une source (un domaine), il lit autant de publications que la
grille de M1 en exige (`emetteurs.grille_d_evaluation`) — celles rencontrées d'abord, puis les
recherches du référentiel limitées au domaine (pages datées d'abord : une recherche sur un site rend
aussi ses pages de rubrique) ; une page refusée en direct est relue par le moteur (seulement ce qui
manque, plus une). Le modèle répond à chaque question pour chaque publication et choisit un critère
écrit ; **le niveau et les natures sont ceux du critère**, pas ceux du modèle. Hors forme, trop peu de
publications, modèle occupé : `EvaluationImpossible` nommée, avec ce qui a été payé (le cœur le
cumule sur la source ; deux essais manqués = échec nommé). **Un aperçu n'est pas une publication**
(arbitrage du 2026-11-18) : le modèle dit d'abord si chaque texte est complet ; un aperçu d'article
payant ne compte pas, et s'il en manque, `EvaluationImpossible` les désigne. Notre propre coupe
(`caracteres_par_publication`) est annoncée en tête et en fin du texte pour ne pas passer pour un
aperçu. Un texte relu par le moteur qui s'arrête en cours de phrase (`apercus.interrompu`, hors plafond
demandé au moteur) est suivi AVANT le modèle (M2 §8) : sa reprise le remplace ; sans reprise, le
modèle le juge, et s'il le déclare aperçu, la recherche n'est pas repayée. Modèle : DeepSeek-V4.1-Flash (référentiel 1.1.0 ; mesures et raison du choix dans
`evaluateur.json`, `_modele`).

- **Ordre d'autorité** : registre officiel, site de l'émetteur, web. On s'arrête à la première
  famille qui rend un document ; les sources essayées avant restent dans la réponse (`essais`).
- **Identité** (#147) : avant de chercher, chaque registre dit ce qu'il sait de l'émetteur ; trouvé,
  `emetteurs.completer_identite` (signé `systeme:documentation`) révise la fiche — jamais les lieux ;
  un champ que vous avez corrigé n'est plus réécrit ; un homonyme → acte attendu, jamais tranché.
- **Prospectus** (#148) : au référentiel du registre, « derniers comptes annuels » a un repli
  (`a_defaut`) et sa mention.
- **Brut, une fois** : un document est identifié par l'empreinte de son contenu ; rangé, il ne se
  réécrit pas ; une collecte interrompue ne retélécharge pas ce qui est rangé (`deja`).
- **Sources inconnues** (#145) : un document non admis est gardé et marqué ; sa source est notée à
  évaluer ; `evaluer_les_sources_rencontrees` la présente à l'évaluateur (injecté) et range son
  jugement chez M1. Les pages de relations investisseurs d'autres sociétés rencontrées sont admises
  au fil de l'eau (`emetteurs.admettre_pages_investisseurs`).
- **Deux pas au chef de dossier** (#146) : `pas_collecte` (toujours après la fiche) lance les
  demandes et rend « en cours » jusqu'à ce que toutes aient répondu ; `pas_evaluation` suit le
  jugement des sources inconnues sans retenir personne, et déclare ce que l'évaluateur a coûté. Les
  pas n'écrivent rien : ce qu'ils décident part dans un `Envoi` que l'appelant range dans la même
  transaction que l'état du dossier.
- **Les demandes au fil du dossier** (M3 §2, 1 bis ; construit avec M4 lot 4, 2026-12-05) : un module
  consommateur qui demande en travaillant suit ses demandes par `suivre_demandes` (détenteur unique :
  une demande jamais lancée l'est, une même clé n'est collectée qu'une fois, une demande en échec n'est
  relancée qu'à l'exécution de son pas ; la dépense se déclare par le même `_declarer` que `pas_collecte`).
  Le module fait l'issue de SON pas. Genre ajouté en donnée (référentiel 1.2.0, `registre_sec.json` 1.2.0) :
  `donnees_detaillees_des_rapports_annuels` (les seuls rapports annuels, pour remonter aux exercices
  antérieurs sans reprendre chaque trimestre). Preuve : `check_comptes_dossier.py` [P] [B].

**Ce que M6 a ajouté (lot 3b, 2026-12-12 ; référentiel 1.3.0, `site.json`/`web.json` 1.1.0 ; conv. #150)** : le genre
`liste_des_programmes_ou_produits` (étendue « dernier ») ; un **PDF se garde brut** quand l'adaptateur le lit (site,
web), lu ensuite par M3 — un contenu annoncé PDF qui n'en est pas un est illisible, nommé (`[B13]`) ; une page d'un
**lieu de la fiche qui refuse la lecture** n'est pas un aperçu : son texte est demandé au moteur **en entier**
(`caracteres_texte_entier`), seulement si les originaux ne suffisent pas, rangé en texte brut avec sa mention
(`[X6]`, `exa.contenus(caracteres=…)`). Mesuré le 2026-12-12 : les PDF de NVDA et RVMD se téléchargent en direct.

**Le relevé du courrier (M4 rouvert, lot C, 2026-12-20 ; contrat 1.2.0, référentiel 1.5.0, section `courrier`)** :
*ce que ferait un vrai fonds* — l'analyste relève son courrier ; un rapport périodique publié depuis la collecte met
ses pièces à jour. `relever_le_courrier`, appelé par l'étude à chaque passage hors pause AVANT la tâche de fond : le
premier registre qui sait un genre `declencheurs` dit son dernier dépôt ORIGINAL de ces genres (une lecture de la liste
des dépôts, gratuite ; `adaptateurs.Dernier`, méthode facultative `dernier_depot`) ; s'il n'est pas rangé, les travaux
DÉJÀ RÉPONDUS du dossier dont le genre est dans `genres` sont relancés, **même clé**, marqués du dépôt (`courrier`) —
une fois par dépôt (relancé sans se ranger : `non_range_apres_relance`, dit dans le passage, jamais en boucle).
La tâche de fond porte la marque sur la réponse (`courrier`) ; une relance qui ne rend rien **ne remplace pas** la
réponse qui portait les pièces (`lire_recueil`). `documents_du_courrier` : les documents arrivés ainsi (la carte ne
les compte pas dans sa clé de relevé et les nomme à l'écran). Garde : `checks/check_courrier.py` [C1]-[C7] (société
fictive), `checks/negatif_courrier.sh` (18 mutations).

**L'agrégateur et le consensus des analystes (M7 lot 7, 2026-12-21 ; référentiel 1.6.0, `agregateur.json` 1.0.0)** :
*ce que ferait un vrai fonds* — le consensus se prend chez un fournisseur, daté, avec la fourchette et le nombre
d'analystes. Genre `consensus_des_analystes` (interprétation, le plus récent) ; famille `agregateur` entre le site et
le web ; `adaptateurs/agregateur.py` (Financial Modeling Prep, clef gratuite donnée par l'appelant — `outils_reels(…,
clef_agregateur=…)` — jamais écrite dans l'adresse rangée ni dans un motif) : réponse rangée brute, date des faits = jour
de la collecte (le fournisseur ne date pas) ; hors de l'offre gratuite (402) = raison `hors_offre`, rien de payé ;
symbole = la cotation qui porte le nom du dossier, à défaut la première de la fiche, suffixe de la place au
référentiel. Le consensus est au courrier (relevé de nouveau à chaque rapport périodique) ; le courrier d'un dossier
terminé consulte les `familles_sans_depense` (registre, agrégateur). La presse (7b) n'est pas encore sue du web. Garde :
`checks/check_recueil_agregateur.py` [G1]-[G8], `checks/negatif_recueil_agregateur.sh` (19 mutations).

**Les chiffres publiés au dehors (M8 lot 3, 2026-12-22 ; référentiel 1.7.0, `web.json` 1.3.0)** : genres
`chiffres_de_marche` (requête = le sujet) et `chiffres_sur_la_societe` (requête = raison sociale + sujet), marqués
`sujet_obligatoire` (une demande sans sujet est refusée) et cherchés au **web ouvert seulement** (`web_ouvert_seulement` :
ce que d'autres publient ne se cherche pas d'abord chez la société, dont M8 a déjà lu le dossier). Garde : `[B15]` de
`check_recueil.py`, 4 mutations de `negatif_recueil.sh`.

## Invariant → assert garant

Contrôle : `checks/check_recueil.py` (société fictive) ; test négatif : `checks/negatif_recueil.sh`
(43 mutations, toutes détectées sur leur assert le 2026-11-16 ; les mutations de la règle « votre
correction tient » visent son détenteur, `emetteurs/regles.py`). Garde des accès : `[C7]` de
`check_charte_modules.py`, étendue le 2026-11-16 aux formulaires, registres et places.

**Le rangement en base** (tables `recueil_*`, migration 064) : contrôle `checks/check_recueil_persist.py`
(59 vérifications le 2026-11-16, prouvé sur une base PostgreSQL 16 locale/jetable — PAS ENCORE
appliqué en production) ; test négatif `checks/negatif_recueil_persist.sh` (7 mutations du code
de `depot_base.py` + 9 de la migration 064, toutes détectées le 2026-11-16).

| Ligne | Invariant | Assert |
|---|---|---|
| R0 | 064 appliquée ici, sinon échec nommé (jamais un saut) | [R0] |
| R1 | les mêmes gestes jouées sur `DepotMemoire` et sur le dépôt base rendent le même `lire_recueil` et la même `vue_ecran`, comparés en entier | [R1] |
| R2 | documents, contenus, réponses : la base refuse UPDATE et DELETE (ajout seul) | [R2] |
| R3 | le même document rangé deux fois : une seule ligne, contenu identique octet pour octet (binaire compris) | [R3] |
| R4 | une collecte interrompue puis reprise ne recollecte pas ce qui est déjà rangé | [R4] |
| R5 | une source rencontrée deux fois : adresses fusionnées (dédupliquées, anciennes d'abord), état gardé ; `marquer_source` fusionne | [R5] |
| R6 | même résultat avec et sans le codec JSON du service | [R6] |

| Ligne | Invariant | Assert |
|---|---|---|
| — | Seul le transport touche le réseau ; aucun modèle importé | [B0] |
| B1 | Le cœur ne nomme aucun formulaire (lus dans les référentiels des adaptateurs) ; un registre de plus = un adaptateur injecté | [B1] |
| B2 | Sans numéro, non cotée, sans fiche : document ou indisponibilité nommée, jamais une exception ; sans fiche, l'acte | [B2] |
| B3 | Prospectus à défaut de rapport annuel, dit dans l'origine ; jamais un trimestre ; le rapport annuel dès qu'il existe | [B3] |
| B4 | Brut, une fois ; un amendement cite ce qu'il amende ; pas de second téléchargement | [B4] |
| B5 | Provenance complète et qualification de M1 ; non admis = marqué ; seules les pièces nommées | [B5] |
| B6 | Source inconnue à l'évaluateur, sans attendre ; admise au seuil, en suspens dessous ; plantage compté, deux fois = échec nommé | [B6] |
| B7 | Pages de relations investisseurs d'une autre société admises ; jamais celles de l'émetteur | [B7] |
| B8 | Travail suivi ; on avance à côté ; une réponse par demande à la reprise ; échec relancé une fois puis arrêt | [B8] |
| B9 | Web et évaluateur déclarés au chef de dossier, une fois ; registre et site à 0 | [B9] |
| B10 | Fiche complétée depuis le registre ; votre correction tient ; lieux intouchés ; homonyme = acte | [B10] |
| B11 | PDF, page vide, registre en erreur deux fois : indisponible nommé ; une seule seconde tentative | [B11] |

**Le moteur, le modèle et l'évaluateur réels** : contrôle `checks/check_recueil_evaluateur.py`
(101 vérifications le 2026-11-21, transport simulé dont les réponses copient la forme réelle relevée
les 18 et 19 novembre ; fixture d'aperçu Reuters et de ses reprises copiée du réel :
`checks/fixtures/recueil/apercu_reuters.json`) ; test négatif `checks/negatif_recueil_evaluateur.sh`
(80 mutations, toutes détectées le 2026-11-21).

| Ligne | Invariant | Assert |
|---|---|---|
| X1-X2 | La demande à Exa porte requête, nombre, domaines, catégorie ; dépense = celle déclarée, sinon repli > 0 | [X1] [X2] |
| X3 | Exa qui refuse ou se tait : `MoteurInjoignable` ; le web en fait « injoignable » nommant le moteur | [X3] |
| X4 | Texte des pages rendu sous l'adresse demandée ; dépense comptée | [X4] |
| M1-M3 | Objet JSON + dépense déclarée (sinon jetons × prix, sinon repli) ; « occupé » repris selon le référentiel ; coupé ou non JSON = échec avec sa dépense | [M1] [M2] [M3] |
| V1-V2 | Publications de la source seule, rencontrées d'abord ; recherche seulement s'il en manque ; relecture par le moteur bornée ; trop peu = échec sans appel au modèle | [V1] [V2] |
| V3-V5 | Grille et critères de M1 tels qu'écrits ; le critère fixe niveau et natures ; réponse hors forme = échec, jamais transmise | [V3] [V4] [V5] |
| V6 | Bout en bout : admise / en suspens ; dépense = recherche + pages + modèle ; essais manqués payés et comptés | [V6] |
| V7 | Modèle et consigne au référentiel, pas dans le code | [V7] |
| V8 | Un aperçu ne compte pas : « texte complet » motivé exigé ; incomplète = échec nommé qui la désigne, avec la dépense ; notre coupe est dite au modèle | [V8] |
| V5bis | Le modèle désigne une publication par son NUMÉRO (entier, montré comme tel dans le format), jamais en recopiant son adresse : mesuré le 2026-11-19, une adresse recopiée avec une coquille a fait rejeter une réponse payée | [V5] |
| X5 | Exa : domaines écartés et texte des résultats seulement sur demande | [X5] |
| P1 | Un aperçu (accès refusé) n'est jamais rangé, ni tel quel ni par le texte du moteur | [P1] |
| P2 | UNE recherche par son titre hors du domaine de l'agence ; une pièce sur un lieu de la fiche est rangée (« signalée par »), lue en direct ou, refusée, par le texte de la recherche ; elle passe devant la reprise | [P2] |
| P3 | Reprise reconnue : nomme l'agence, phrase entière commune (≥ 8 mots), plus longue ; rangée sous l'adresse de l'agence, lue chez le diffuseur | [P3] |
| P4 | Le diffuseur n'est jamais une source rencontrée | [P4] |
| P5 | Rien de reconnu ou sans titre : indisponibilité « apercu » nommée ; suivi payé et compté ; au plus `suivis_max_par_demande` | [P5] |
| P6 | Évaluateur : aperçus remplacés par leurs reprises, un seul second jugement, publications inchangées d'abord ; recherches arrêtées au premier manque | [P6] |
| P8 | Texte du moteur interrompu en cours de phrase (pas au plafond demandé) : suivi avant le modèle, remplacé par sa reprise (un seul jugement) ; sans reprise, jugé comme avant ; déclaré aperçu ensuite : échec nommé sans recherche repayée ; une reprise jugée incomplète n'est pas resuivie | [P8] |
| P7 | DeepInfra : niveau de service, prix en cache, partie fixe du message en tête (cache d'une source à l'autre) ; aucun modèle dans le suivi | [P7] |

## Ce qui n'existe pas encore (dit, pas caché)

- **Une source payante inconnue n'est évaluée que si ses aperçus ont des reprises reconnues** (étage 2,
  #149) ; sinon échec nommé, arbitrage à l'écran. L'étage « abonnement » n'est pas construit. Un aperçu
  qui finit sur une phrase entière et que le modèle juge complet n'est pas suivi (le texte coupé en
  cours de phrase, lui, l'est depuis le 2026-11-21, M2 §8).
- Le modèle rend parfois une réponse hors forme (2 sur ~20 appels mesurés) : échec nommé, la
  relance du cœur la rejoue.
- **Le déclencheur** qui appelle le chef de dossier, la tâche de fond (`traiter_les_travaux`,
  `evaluer_les_sources_rencontrees`) et range l'`Envoi` : à construire.
- **L'écran** (B12) : `vue_ecran` est écrite, aucune route ni page.
- **La migration 064 n'est pas appliquée en production** : écrite, prouvée en local/jetable
  uniquement (motif #17 — jamais auto-appliquée) ; l'appliquer est un pas distinct.
- Le registre ne lit que les dépôts « récents » de la SEC (le millier le plus récent) : un dépôt plus
  ancien n'est pas vu. Une page du site ne dit pas sa date : `publie_le` reste vide, jamais devinée,
  et un genre « depuis une date » trouvé sur le site n'est pas filtré par date.
- Une source rencontrée par deux dossiers est évaluée une fois ; sa dépense est déclarée au dossier
  qui l'a rencontrée le premier.
- Les documents fournis à la main et les autres régulateurs : un adaptateur de plus (B1), pas construits.

## Feuille de route du module (raffinements possibles, non engagés)

Chaque module tient sa propre feuille de route : ce qu'on pourrait y ajouter plus tard, sans que le
plan général (`roadmap/V3/07-avant-comite.md`) ait à le porter. Une ligne n'est pas une promesse ;
elle s'ouvre sur décision de l'utilisateur.

- **Relecture de la collecte « en cas de doute seulement »** (proposée le 2026-11-22). Aujourd'hui la
  relecture est débrayée (`etude/referentiel.json`, `lecture_humaine.recueil = false`, après NVDA :
  une validation sans rien à juger). Raffinement : ne s'arrêter pour vous que si un document vient
  d'ailleurs que le registre officiel de l'émetteur, si une demande est déclarée introuvable, ou si le
  document rendu n'est pas du type attendu (cas SpaceX du 2026-11-16 : un prospectus 424B4 rendu pour
  « derniers comptes annuels »). Règle générale, jamais par société ; débrayable vers « toujours
  relire » / « jamais relire » (principe 3). Avant de l'écrire : relever ce que la fiche d'un document
  porte déjà (adaptateur, partie/formulaire, qualification) pour fonder le doute sur des champs qui
  existent.

## Deux registres de plus (2026-12-24, référentiel 1.9.0)

- **Dépôt européen des comptes** (`adaptateurs/registre_esef.py`) : l'identité au registre mondial des entités (la raison sociale, à la
  forme sociale près ; jamais une société déjà au registre américain ; un homonyme n'est pas tranché), puis un dépôt par exercice.
  Gratuit ; une demande toutes les 2,5 s, sinon refus (429).
- **Banque centrale européenne** (`adaptateurs/banque_centrale.py`, genre `cours_de_change`) : cours mensuels moyens, gratuits. Demandés
  par M8 pour une société qui ne compte pas en dollars.
- Garde : `check_europe.py` [U1] [U4] · `negatif_europe.sh`.

## La veille d'une société décidée (M11, 2026-12-25)

- `depots_depuis` : au registre, les dépôts depuis une date ; sans registre, `publications`, les liens de ses pages de relations investisseurs (mots au référentiel, `veille`), sans date : l'appelant reconnaît les nouveaux.
- `ouvrir_un_document` : un document listé, ouvert avec ses pièces jointes lisibles, **sans le ranger** : le ranger rouvrirait ce qui dépend du recueil. Gratuit.
- Garde : `check_courrier.py` [C8] [C9] · `negatif_courrier.sh`.
