---
id: m4-reouverture-refaits
status: OUVERT le 2026-12-20 (arbitrage de l'utilisateur : corriger à la source, dans M4) — acceptation écrite avant la construction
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
- **Lot C** — NVDA recollecté (10-Q de T3) ; passage réel lu en texte.
- **Lot D (plus tard, payant)** — le tableau de raccord de la société lu comme pièce (document, pas données
  structurées) ; à cadrer après A-C.

## Acceptation (écrite avant la construction)

| # | Ligne | Comment on le constate |
|---|---|---|
| R1 | Un trimestre seul publié est lu ; il ne devient jamais une colonne à lui seul, il sert à prouver le refait | contrôle, société fictive |
| R2 | Cumul refait = cumul − trimestre seul **du même rapport** ; jamais un mélange de deux rapports | contrôle ; négatif |
| R3 | Le refait ne s'applique que s'il diffère de la version antérieure ; il est nommé (membre, période, ancien, nouveau, rapports) ; aucun refait sans écart | contrôle ; NVDA réel : Hyperscale/ACIE T1 FY27 et T1 FY26 refaits, Data Center inchangé |
| R4 | NVDA réel : T2 FY27 Hyperscale 48 710, ACIE 40 313 au classeur ; raccords bouclés | `montrer_classeur` |
| R5 | Ancien découpage repris seulement par même membre ou somme des anciens noms de la carte, marqué ; NVDA FY2026 : Data Center 193 737, Edge 22 201, raccord bouclé ; aucune case publiée dans la commande de M8 | contrôle ; réel |
| R6 | Rien ne change pour une société sans refait (RVMD : comptes identiques hormis la version) | réel |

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
- **Reste** : lot C (10-Q de T3 NVDA, déposé le 2026-12-09, pas collecté), lot D (tableau de raccord : Hyperscale /
  ACIE FY2026 restent des parts à estimer en attendant).
