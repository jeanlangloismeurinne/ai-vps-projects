# Architecture cible — le schéma des blocs

> **Réécrit le 2026-11-13** après les arbitrages de l'évaluation d'architecture
> (`EVALUATION-ARCHITECTURE-2026-11-13.md`). Règles durables : `principe-directeur.md` (la constitution).
> Ordre et acceptation des modules : `07-avant-comite.md`.
>
> **L'architecture RÉALISÉE n'est pas décrite en prose** : elle est prouvée par la suite
> `backend/checks/` (`bash checks/run_all.sh` ; dernier total : `backend/checks/LIGNE_DE_BASE.md`, écrit
> par le lanceur — seule source du chiffre). Chaque module a son `ARCHITECTURE.md` qui mappe
> *invariant → assert garant*. Cette organisation est elle-même gardée par `check_architecture.py`
> (+ `negatif_architecture.sh`) : ajouter un module = sa ligne dans un des deux registres ci-dessous
> **et** son `ARCHITECTURE.md`.

## Les blocs

```mermaid
flowchart TB
  subgraph REF["Référentiels du fonds (données, versionnées)"]
    R1["M1 Fiche de l'émetteur<br/>et sources admises"]
    R2["Méthode : questions, variables,<br/>familles de comptes, kits de spécialité,<br/>paramètres du fonds"]
  end
  CHEF["M0 Chef de dossier (automate, sans modèle)<br/>état du dossier → pas suivant<br/>arrêt aux actes humains · pause tous les 1 $"]
  A["M2 Collecte de sources<br/>adaptateurs : dépôts réglementaires · site · web<br/>(prévu : documents fournis)"]
  B["M3 Base de connaissance<br/>pièces datées, citées, immuables"]
  C["M4 Comptes et segments<br/>calculé"]
  D["M5 Filtres<br/>alerte au gérant"]
  E["M6 Carte des sources de profit<br/>+ débats de la thèse"]
  F["M7 Modèle de l'entreprise<br/>squelette par le code"]
  G["M8 Enquête<br/>par ligne, par poids"]
  H["M9 Jugements<br/>effets sur les hypothèses"]
  I["M10 Valorisation<br/>calculée"]
  J["M11 Mémo et comité<br/>décision au procès-verbal"]
  K["Suivi (après le premier comité)"]
  L["Construction de portefeuille (prévu)"]
  Q["Mesure de la qualité<br/>étalons · relecteur · deux passages"]

  R1 --> A --> B
  R2 --> C & E & F & H
  B --> C --> D --> E --> F
  F -- "cellules vides" --> G --> B
  F --> H --> F
  F --> I --> J --> L
  J --> K -- "rouvre cellules et lignes" --> F
  CHEF -.-> A & E & G & H & J
  Q -.-> E & G & H
```

| # | Bloc | Reçoit | Rend (contrat de sortie) | Tenu au fonds par |
|---|---|---|---|---|
| M0 | Chef de dossier | L'état du dossier, les pas déclarés | Pas suivant, ou acte humain attendu, nommé ; dépense comptée | Analyste responsable |
| M1 | Fiche de l'émetteur et sources | Vos corrections | Fiche (identité maison, références externes facultatives, où la société publie, spécialité) ; registre des sources admises, daté et motivé | Direction de la recherche |
| M2 | Collecte de sources | Une demande (quoi, pour qui, depuis quand) | Documents bruts avec leur origine, ou « source indisponible » nommée | Documentation |
| M3 | Base de connaissance | Documents | Pièces datées, à extraits vérifiés, jamais modifiées | Documentation |
| M4 | Comptes et segments | Pièces comptables | Comptes reconstitués, ratios maison, ventilation, périmètre — par famille de comptes | Personne : calculé |
| M5 | Filtres | Comptes, quelques pièces | Alertes motivées ; continuer ou arrêter reste au gérant | Gérant |
| M6 | Carte des sources de profit | Collecte dédiée | Inventaire élément × marché, classé, contrôlé ; débats de la thèse proposés | Directeur de la recherche (valide) |
| M7 | Modèle de l'entreprise | Carte, segments, catalogue | Classeur : lignes, moteurs, cellules avec origine ; cellules vides | Modélisateur |
| M8 | L'enquête | Une ligne du classeur, son poids, le dossier | Le chiffre d'affaires de cinq ans, son calcul, ses faits, ses jugements | Analyste |
| M9 | Jugements | Classeur rempli, pièces | Pour chaque jugement : l'hypothèse déplacée, le sens, la pièce | Analyste |
| M10 | Valorisation | Classeur, cours daté | Valeur centrale, fourchette, ce que le prix suppose, marge de sécurité | Personne : calculé |
| M11 | Mémo et comité | Classeur, jugements, valorisation | **Décision du comité** au procès-verbal | Comité |
| — | Mesure de la qualité (à partir de M6) | Sorties de M6, M8, M9 ; étalons | Taux d'erreur par bloc ; écart entre deux passages | Directeur de la recherche |

Deux règles tiennent le schéma (constitution §3) : **un bloc ne lit d'un autre que son contrat de
sortie** ; **le non coté et l'UE n'ajoutent que des adaptateurs, un kit de spécialité et une famille de
comptes**.

## Cible transverse — piloter l'outil en langage naturel (orientation du 2026-12-19)

L'utilisateur voudra de plus en plus agir **en langage naturel sur ce qu'il a sous les yeux**. Le chat de la
carte (M6 lot 5b) en est le micro-prototype : le modèle **propose** (explique, cite, suggère), un **geste typé**
confirmé par l'utilisateur **modifie**, le **code applique** et journalise. Le système complet (chat unique ou un
chat par module : **non tranché**) se construit **à la fin**, car il revient à piloter tout le backend.
Ce qu'il exige DÈS MAINTENANT de chaque module, pour ne pas avoir à le reconstruire :

1. **Toute action de l'écran est un geste typé exposé par l'API** (nom, paramètres, motif d'impossibilité
   nommé), jamais une logique enfouie dans le frontend : le chat appellera les mêmes gestes que les boutons.
2. **Aperçu sans écriture** de chaque geste (le « avant / après » de M6) : le chat montre avant que l'on confirme.
3. **Lecture de l'état en clair** : chaque module sait dire ce qu'il montre (objet versionné + pièces), pour que
   le modèle réponde « pourquoi ? » sur des citations vérifiées, comme dans M6.
4. **Le modèle n'écrit jamais** : il ne fait que proposer des gestes ; la confirmation reste humaine, la dépense
   plafonnée et comptée par le chef de dossier.

Le chat de M6 n'est donc **pas à déboguer à fond** : il sert d'exemple ; l'effort va aux gestes et aux aperçus
de chaque module.

## Registre 1 — modules reconstruits (`backend/app/modules/`)

| Module | Rôle | Contrôle | `ARCHITECTURE.md` |
|---|---|---|---|
| (charte) | Registre des modules et garde des accès entre eux | `check_charte_modules.py` | `app/modules/ARCHITECTURE.md` |
| `chef_de_dossier` (M0) | État du dossier → pas suivant ; rangé en base (migration 063) | `check_chef_de_dossier.py`, `check_emetteurs_persist.py` [B5]-[B6] | `app/modules/chef_de_dossier/ARCHITECTURE.md` |
| `emetteurs` (M1, accepté le 2026-11-16 sauf les gestes d'écriture à l'écran) | Fiche de l'émetteur, journal des sources admises et révoquées ; l'ancien code la lit par `knowledge/fiche_emetteur.py` | `check_emetteurs.py`, `check_emetteurs_persist.py`, `check_emetteurs_api.py`, `check_fiche_lue.py` | `app/modules/emetteurs/ARCHITECTURE.md` |
| `recueil` (M2, construit hors ligne le 2026-11-16, pas encore accepté) | Recueil d'un émetteur : documents bruts avec leur origine ou indisponibilité nommée ; adaptateurs registre SEC, site, web | `check_recueil.py` | `app/modules/recueil/ARCHITECTURE.md` |
| `connaissance` (M3, en construction depuis le 2026-11-21) | Base de connaissance d'un émetteur : chaque document collecté mis en lecture (lignes numérotées), pièces à extraits vérifiés mot pour mot, valeur de la source relue au jour de la lecture ; détenteur unique de la vérification d'un extrait | `check_connaissance.py` | `app/modules/connaissance/ARCHITECTURE.md` |
| `comptes` (M4, lot 1 construit hors ligne le 2026-11-28) | Les comptes d'un émetteur au gabarit de sa famille de comptes (déterminée par le système, corrigeable) : cases avec état et origine, bouclages, exceptions, manques nommés ; ratios maison recalculés à la lecture ; ses besoins initiaux de documents | `check_comptes.py`, `check_etude.py` | `app/modules/comptes/ARCHITECTURE.md` |
| `filtres` (M5, lot 1 construit hors ligne le 2026-12-06) | Les filtres d'un émetteur remontés au gérant avant la dépense (autonomie, dette, clauses, qui décide, hors compétence), chacun avec niveau, mesure, motifs et pièces ; jamais un arrêt | `check_filtres.py` | `app/modules/filtres/ARCHITECTURE.md` |
| `carte` (M6, lot 1 construit hors ligne le 2026-12-12) | La carte des sources de profit d'un émetteur : chaque élément × marché cité mot pour mot, rattaché aux segments publiés, et le contrôle qu'aucun élément des listes de la société n'est oublié | `check_carte.py` | `app/modules/carte/ARCHITECTURE.md` |
| `classeur` (M7, lot 1 construit hors ligne le 2026-12-19) | Le classeur d'un émetteur : une ligne par source de profit de la carte retenue, sa méthode de départ, les colonnes publiées raccordées au chiffre d'affaires publié, parts à estimer sous contrainte, coûts de la société, hypothèses à remplir avec leur poids | `check_classeur.py` | `app/modules/classeur/ARCHITECTURE.md` |
| `recherche` (M8, spec réécrite le 2026-12-23) | L'enquête d'une ligne : lire et noter, calculer, chercher ce qui manque, dérouler cinq ans ; périmètre d'un passage, année 1 face au consensus, synthèse (les lectures case par case des lots 1 à 4b partiront au tri) | `check_enquete.py`, `check_recherche.py` | `app/modules/recherche/ARCHITECTURE.md` |
| `calcul` (2026-12-23) | Une estimation calculée depuis des faits : quatre calculs types tenus par le code, formule libre évaluée en secours ; chemins, fourchette, signaux, manques | `check_calcul.py`, `check_enquete.py` | `app/modules/calcul/ARCHITECTURE.md` |
| `carnet` (2026-12-23) | Le carnet de faits d'une société, conservé et lu par ligne : chiffres avec preuve, confirmations, ratures, recherches payées | `check_carnet.py`, `check_carnet_persist.py` | `app/modules/carnet/ARCHITECTURE.md` |
| `comparables` (2026-12-24) | À qui la société se compare : les noms qu'elle écrit, rattachés à un déposant et relus par vous ; marge du métier, usure, chute des ventes | `check_comparables.py`, `check_comparables_persist.py` | `app/modules/comparables/ARCHITECTURE.md` |
| `jugements` (2026-12-24, M9 lot 1) | Les chiffres de l'enquête éprouvés ensemble : le plan se finance-t-il, la dilution retenue est-elle la sienne ? Pur, n'écrit rien | `check_jugements.py` | `app/modules/jugements/ARCHITECTURE.md` |
| `valorisation` (2026-12-24, M10) | La valeur d'une action d'après l'enquête, sa fourchette, ce que le cours suppose ligne par ligne ; pur, sans modèle | `check_valorisation.py` | `app/modules/valorisation/ARCHITECTURE.md` |
| `seance` (2026-12-25, M11) | Le mémo (projection de M8, M9, M10), votre décision au procès-verbal avec sa photo, et la surveillance contre cette photo ; sans modèle ni dépense | `check_seance.py`, `check_seance_persist.py` | `app/modules/seance/ARCHITECTURE.md` |
| `chronique` (2026-12-25) | Jour après jour : le cours, notre valeur avec ses chiffres, le consensus des analystes ; ajout seul, sans modèle ni dépense | `check_chronique.py`, `check_chronique_persist.py` | `app/modules/chronique/ARCHITECTURE.md` |
| `ordres` (2026-12-23, M8 lot 4b-4) | Le contrôle des ordres de grandeur : une estimation posée contre des planchers, plafonds et repères de même périmètre nommés par l'appelant (refus, signaux, rapports) ; pur, sans grandeur propre | `check_recherche.py` [L19] | `app/modules/ordres/ARCHITECTURE.md` |
| `etude` (déclencheur, construit hors ligne le 2026-11-21) | Les sociétés mises à l'étude et le passage de leurs dossiers : relever, lire, avancer, ranger ensemble ; rien de payant en pause | `check_etude.py` | `app/modules/etude/ARCHITECTURE.md` |

## Registre 2 — ancien code (la carrière)

Reste en place et vert tant que le module qui le remplace n'est pas accepté ; trié à l'ouverture de ce
module (repris tel quel / repris derrière le contrat / laissé), supprimé à son acceptation.

| Paquet | Ce que c'est | Trié à l'ouverture de | `ARCHITECTURE.md` |
|---|---|---|---|
| `app/knowledge/` | Base de connaissance, producteurs déterministes, recherche, registre des sources | M1 (sources), M2, M3, M4 | `app/knowledge/ARCHITECTURE.md` |
| `app/frameworks/` | Référentiel des questions (`frameworks.yaml`) | M6, M9 | `app/frameworks/ARCHITECTURE.md` |
| `app/agents/v2/` | L'ancien flux : traducteur, collecteur, analyste, manager, comité | M2, M8, M9, M11 | `app/agents/v2/ARCHITECTURE.md` |
| `app/contracts/` | Contrats des sorties d'agents | au fil des modules | `app/contracts/ARCHITECTURE.md` |
| `app/api/` | Surface backend → frontend | au fil des écrans | `app/api/ARCHITECTURE.md` |
| `app/valorisation/` | Atelier de valorisation, bac à calcul | M10 | `app/valorisation/ARCHITECTURE.md` |
| `app/modele_entreprise/` | Ancien classeur : catalogue, inventaire, architecte | M6, M7 | `app/modele_entreprise/ARCHITECTURE.md` |
| `app/data_collection/` | Service de marché V0/V1 | M10 (cours daté) | `app/data_collection/ARCHITECTURE.md` |
| `app/nasdaq/` | **Sous-projet indépendant, hors chantier** (reprise : `backend/app/nasdaq/00-REPRISE-NASDAQ.md`) | — | `app/nasdaq/ARCHITECTURE.md` |
