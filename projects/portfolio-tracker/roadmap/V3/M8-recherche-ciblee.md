---
id: m8-recherche-ciblee
status: SPEC VALIDÉE par l'utilisateur le 2026-12-23 (réécrite après la prise de recul) ; étapes 1 à 4 construites (la 4 pas acceptée), le reste à construire
created: 2026-12-22
updated: 2026-12-23
project: portfolio-tracker
role: >
  La spécification du module M8 tel qu'il fonctionne désormais : ce qu'il rend, l'ordre de travail, ce qu'il échange avec les autres
  modules, l'acceptation, ce qui reste à construire. Remplace la note des lots 1 à 4b, archivée avec son récit :
  `roadmap/archive/V3-M8-recherche-ciblee-lots-1-4b.md`. Le détail du code est dans les `ARCHITECTURE.md` des modules.
---

# M8 — L'enquête : chiffrer le classeur

*Ce que ferait un vrai fonds* : l'analyste lit le dossier et prend des notes. Puis, pour chaque source de revenus, il se demande quel
calcul ses notes permettent : prolonger les ventes, compter des clients, partir du budget des clients. Il pose ce calcul une fois, le déroule sur
cinq ans, n'envoie chercher que ce qui changerait le chiffre, confronte le total au consensus, et remet au gérant les quelques jugements qui font la valeur.

## 1. Ce qui a changé, et pourquoi

| Avant (lots 1 à 4b) | Maintenant |
|---|---|
| On découpe une case, puis on cherche chaque morceau seul | On lit et on note d'abord ; les faits décident du calcul |
| Le classeur commande un marché, une croissance, une part | Il commande le **chiffre d'affaires** de la ligne, année par année |
| L'acceptation mesurait la forme (unités, stabilité) | Elle porte sur le **produit** : un chiffre défendable, lu avec son calcul |
| Neuf étapes, aucune estimation complète | NVDA et RVMD chiffrées sur cinq ans, ≈ 0,01 $ par ligne une fois le carnet fait |

## 2. L'ordre de travail

```mermaid
flowchart TD
  D["Dossier de la société (M3)"] --> N["1. Lire et noter<br/>carnet de faits, chaque chiffre avec sa phrase"]
  N --> B["2. Point de départ de la ligne<br/>dernières ventes publiées, ou base encadrée"]
  B --> C["3. Monter le modèle de la ligne<br/>un ou deux calculs types, selon les faits"]
  C --> J["4. Juger ce que personne ne publie<br/>médiane de cinq réponses"]
  J --> M{"5. Un fait manquant<br/>changerait-il le chiffre ?"}
  M -- "oui, jamais cherché" --> W["Chercher au dehors (M2), lire, noter"]
  W --> C
  M -- non --> A["6. Dérouler sur cinq ans<br/>même modèle, jugements de l'année d'avant"]
  A --> R["7. Confronter : consensus, prévisions de tiers,<br/>ventes déjà faites"]
  R --> V["8. Votre validation<br/>cinq moteurs, exceptions, sondage"]
  V --> K["Classeur (M7), par ses gestes"]
```

**Qui fait quoi.** Le modèle (DeepSeek V4.1-Flash seul) lit, choisit les faits qui remplissent un calcul, traduit un manque en mots du métier et donne des jugements
bornés. Le code tient les formules, les durées, les unités, les citations, les comparaisons et la dépense. Vous tranchez les jugements qui font la valeur.

## 3. Ce que M8 échange avec les autres modules

M8 réunit quatre modules : `recherche` (l'orchestration), `carnet` (les faits), `calcul` (les estimations), `ordres` (les ordres de grandeur). Chacun ne se lit que par son `contrat.py`.

| Module | Ce que M8 lui prend | Ce que M8 lui rend | État |
|---|---|---|---|
| M1 fiche | raison sociale, lieux de la société, rang d'une source | rien | branché |
| M2 collecte | recherche web, évaluation des sources inconnues, modèle | demandes de recherche | branché |
| M3 connaissance | documents lus, citation vérifiée mot pour mot | une pièce par fait cité | branché |
| M4 comptes | jamais en direct : par les cases publiées du classeur | rien | inchangé |
| M7 classeur | lignes, colonnes, ventes publiées, **commande**, consensus | des **gestes « saisir »** (bas, central, haut), motivés, annulables | commande adaptée (référentiel 1.6.0) ; gestes à construire |
| Chef de dossier, étude | la pause de dépense, le passage de fond | son pas `enquete`, après le classeur ; sa dépense | à construire |
| M9 jugement | rien | le calcul, les faits, les jugements et les signaux de chaque ligne | à la lecture du contrat |
| M10 valorisation | rien | rien en direct : M10 lit le classeur, rempli | par M7 |
| Écran, pilotage par la parole | vos gestes | la page de synthèse, un aperçu avant tout geste | à construire |

**Vérifié le 2026-12-23** : aucun module ne lit encore M8 et aucun de vos gestes n'est rangé au classeur ; le changement de commande ne défait donc rien. Au prochain passage, les
classeurs de NVDA, RVMD et SpaceX se referont sous le référentiel 1.6.0 (gratuit). M7 n'a pas d'autre changement : arbre, raccords, coûts, gestes et écran sont les mêmes.

## 4. Ce que chaque genre de ligne demande

| Genre | Exemple | Comment | État |
|---|---|---|---|
| **Déjà vendue** | NVDA Hyperscale | l'enquête du § 2 ; l'année entamée = le publié + le reste estimé | construit |
| **Déjà vendue, non publiée à cette maille** | Starlink | la base de la ligne d'abord, encadrée par des ventes publiées | construit |
| **Pas encore vendue** | zoldonrasib | même enquête sur l'année du pic (malades × part × durée × prix) ; date de lancement et fin d'exclusivité lues au dossier ; probabilité de succès sur une classe de cas comparables | construit, pas accepté |
| **Coûts et société** | R&D, impôt, dilution | l'historique publié, l'exercice en cours et la prévision de la direction, puis deux jugements : l'année 1 et le niveau normal, avec une pente ; **chaque année se juge** là où l'historique est cassé (lancement de RVMD) | construit |
| **Repères** | consensus, prévision de la direction | lus, jamais estimés ; sans consensus publié (RVMD), la médiane des prévisions de courtiers du carnet sert de repère | en partie |
| **Croissance de long terme** | toute ligne vendue | un jugement borné par ligne (au plus 6 %), donné avec les coûts ; les années 6 à 10 y convergent dans M10 | construit |
| **Petites lignes** (au-delà de 90 % des ventes) | Edge de NVDA | tendance passée, marquée comme telle | à construire |

**Périmètre d'un passage, mesuré** : NVDA, deux lignes vendues (93 % des ventes), dix lignes de coûts et de société ; RVMD, une ligne vendue, cinq molécules, neuf lignes de coûts et de société.

## 5. Les règles tenues par le code

Chacune vient d'une faute constatée ; le contrôle qui la garde est dans l'`ARCHITECTURE.md` du module.
- **Un fait** : le chiffre est dans la phrase, la phrase dans le document ; un libellé recopié sur un autre chiffre est refusé ; deux faits incompatibles se signalent seuls.
- **Le calcul** : on part de la dernière période publiée ; un lancement n'est pas un rythme annuel ; un rythme trimestriel ne se prolonge pas au-delà de deux ans ; un budget d'une
  autre année demande son évolution ; pas moins de clients en un an que déjà servis ; la prévision d'un tiers recoupe, elle n'entre pas.
- **Un modèle par ligne**, monté une fois, puis déroulé.
- **La recherche** : aucun besoin payé deux fois en 30 jours ; on ne cherche ni ce que les comptes disent, ni une vente à venir ; deux calculs qui concordent suffisent.
- **La formule libre** n'est qu'un secours, quand aucun calcul type ne tient ; instable, elle est toujours une exception soumise à votre regard.
- **Dépense** : plafond par passage, 1 $ par société (arbitrage du 2026-12-22) ; rien de payant sur un dossier en pause.

## 6. Votre validation

Principe confirmé le 2026-12-22 : pilotage senior. La page de synthèse d'une société montre l'année 1 face au consensus et à la direction ; **les cinq jugements qui pèsent le plus**, avec bas,
central, haut et leur appui ; les exceptions seulement ; un sondage de trois autres hypothèses. **Une estimation n'entre au classeur qu'après votre accord**, en un geste par
société ; vous corrigez un jugement, le code recalcule et montre l'aperçu. Un chiffre lu tel quel, avec sa pièce et sans signal, entre seul.

## 7. Ce qui est rangé

- **Le carnet** (`carnet_notes`) : faits, ratures, recherches payées, bases. Existe.
- **Les estimations** (`enquete_estimations`, migration 078, appliquée le 2026-12-23) : une ligne par trajectoire — société, ligne, classeur vu, modèle de la ligne, cinq années (trio, calculs,
  faits employés, jugements), signaux, dépense. Ajout seul ; une estimation dont un fait est rayé est périmée et le dit.
- **Vos décisions** : les gestes du classeur (`chiffrage_gestes`), inchangés ; chaque saisie nomme l'estimation dont elle vient.

## 8. L'acceptation (réécrite ; NVDA et RVMD, SpaceX en troisième cas)

| # | Ligne | Constat |
|---|---|---|
| E1 | Chaque ligne vendue du périmètre a cinq années chiffrées, avec leur calcul, ou un motif | réel |
| E2 | Chaque fait employé est relu contre sa phrase : aucun faux périmètre | relecture, taux publié |
| E3 | Un second passage sur le même carnet donne le même chiffre à 15 % près, sans repayer une recherche | réel, une fois, à la fin |
| E4 | L'année 1 totale face au consensus ; hors fourchette = exception | NVDA (406,9 / 423,6 / 433,3 Md$) |
| E5 | Coûts, impôt, dilution, besoin en fonds de roulement : année 1 et niveau normal, avec leur historique | réel |
| E6 | Molécules en développement : pic, lancement, probabilité, chacun avec sa pièce ou sa classe de cas | RVMD |
| E7 | Rien n'entre au classeur sans votre accord, sauf un chiffre lu sans signal ; tout est annulable | contrôle, écran |
| E8 | Un fait rayé ou un classeur refait périme l'estimation, qui se refait sans tout repayer | contrôle |
| E9 | Dépense déclarée au chef de dossier, plafond tenu, rien en pause | contrôle |
| E10 | Les autres modules restent verts ; M8 n'est lu que par ses contrats | suite, charte |
| E11 | Une société jamais vue (Schneider, TotalEnergies) — **seulement après E1 à E10** (arbitrage du 2026-12-23) | réel |

## 9. Le tri du code de M8

| Reste | Part (code et contrôles), une fois l'étape 4 faite |
|---|---|
| `enquete`, `releve`, `consignes_enquete` ; `carnet`, `calcul`, `ordres` | `approche` (proposition de décompositions), `grandeurs` (recherche morceau par morceau), `modelisation` sauf la classe de cas comparables |
| de `dossier` et `dehors` : chemise, citation, rang des sources | leurs lectures case par case, la carte de publiabilité, le consensus reconstitué, la clé de répartition |
| de `coeur` : périmètre, repère de l'année 1, pente des coûts, synthèse | les fiches « trouvée / introuvable » et leurs vérifications, remplacées par l'estimation |

Aucun retrait avant que ce qui le remplace soit accepté ; `prototype_enquete` et `mesurer_recherche` partent avec.

## 10. Ce qui reste à construire

1. ~~L'enquête dans le module~~ — fait le 2026-12-23. 2a. ~~Le classeur commande un chiffre d'affaires, cinq ans~~ — fait le 2026-12-23.
2. **2b — Ranger et porter au classeur** : CONSTRUIT le 2026-12-23 (`recherche/rangement.py`, contrat 1.15.0) ; **migration 078 APPLIQUÉE** ; estimations de NVDA
   Hyperscale et RVMD PDAC 2ᵉ ligne rangées, en attente de votre accord. Péremption : fait rayé, ventes publiées nouvelles, ligne disparue. Votre accord joue un geste « saisir » de M7 par année ; un humain seul accepte.
3. **Coûts, société, croissance de long terme** : CONSTRUIT le 2026-12-23 (`recherche/societe.py`, contrat 1.16.0) ; **migration 079 APPLIQUÉE** ; hypothèses de NVDA (n° 17)
   et RVMD (n° 18) rangées, en attente de votre accord. Une lecture du dossier (exercice en cours, prévisions de la direction), puis toutes les hypothèses jugées ensemble, médiane de cinq. Essai (`tools/mesurer_societe.sh`,
   ≈ 0,03 $ NVDA, 0,007 $ RVMD) : NVDA impôt 17 % (direction : 16 à 18), coût des ventes 28,5 % ; RVMD R&D 1,60 + frais commerciaux 0,52 = 2,12 Md$ (direction : 2,1 à 2,2).
4. **Lignes pas encore vendues** : CONSTRUIT le 2026-12-23 (`recherche/developpement.py`, contrat 1.17.0, rangé dans `enquete_hypotheses`), **PAS ACCEPTÉ**. Une lecture pour le calendrier et la
   probabilité de toutes les lignes, puis les ventes au pic, supposé approuvé. RVMD (`mesures/2026-12-23-m8-developpement/`, 0,28 $, 25 à 45 min) : daraxonrasib pancréas 1ʳᵉ ligne 6,1 Md$ en 2034
   (probabilité 0,70) ; adjuvant 4,3 Md$ (0,55, corrigé après le passage) ; poumon 2ᵉ ligne 2,5 Md$ (0,65) ; zoldonrasib pancréas 0,7 Md$ (0,60), côlon 0,3 Md$ (0,50, sur un fait faux depuis rayé).
   **Reste** : un passage propre (le rangement n° 36 est périmé), sa lecture ligne à ligne, puis votre accord.
5. **La page de synthèse** et vos gestes ; le pas de M8 dans le passage de fond.
6. **Passage d'acceptation** NVDA et RVMD, tri du code, puis société jamais vue.

## 11. Points ouverts

- **RVMD** : la part de malades servie (55 %) porte 85 % de l'incertitude et reste plate cinq ans, faute de fait. **NVDA** : la baisse de l'année 5 est un jugement.
- **Cases Hyperscale et ACIE de l'exercice 2026** (transférées de M4) : le tableau de raccord publié se lit comme un fait du carnet ; à porter avec l'étape 3.
- **SpaceX** n'a pas de base au classeur (comptes à ressaisir) : ses estimations se rangent, mais n'ont pas de case où entrer.
- **Dollars seulement** au carnet : à lever avant Schneider et TotalEnergies.
- **Fait faux au carnet, à trancher par vous** : RVMD n° 49, « 41 000 *nouveaux* malades métastatiques ». Le schéma de la société dit 55 000 nouveaux, dont 74 % traités en 1ʳᵉ ligne = 41 000,
  dont 46 % en 2ᵉ ligne = 19 000. La 2ᵉ ligne est juste (41 000 × 46 %), mais la 1ʳᵉ compterait les 74 % deux fois. Le rayer périme l'estimation n° 16 (à refaire, ≈ 0,01 $).
- **Libellés** : la cause principale des erreurs qui restent. Dix faits mal étiquetés trouvés à la relecture ce jour ; chaque passage se relit (E2).
- **Preuves du calendrier** : une phrase réelle, mais pas toujours du bon produit (le brevet de RASONQUE cité pour zoldonrasib).
- **Lenteur** : cinq lignes en développement prennent 25 à 45 minutes ; lancer en arrière-plan.
