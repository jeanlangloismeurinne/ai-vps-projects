---
id: m8-recherche-ciblee
status: SPEC VALIDÉE par l'utilisateur le 2026-12-23 (réécrite après la prise de recul) ; étapes 1 à 5 construites ; reste votre lecture des deux synthèses (E7), puis le passage d'acceptation et le tri
created: 2026-12-22
updated: 2026-12-24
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
| M7 classeur | lignes, colonnes, ventes publiées, **commande**, consensus | des **gestes « saisir »** (bas, central, haut), motivés, annulables | commande adaptée (référentiel 1.6.0) ; gestes construits (`page.signer`) |
| Chef de dossier, étude | la pause de dépense, le passage de fond | son pas `enquete`, après le classeur ; sa dépense | construit, interrupteur `travail_de_fond` coupé |
| M9 jugement | rien | le calcul, les faits, les jugements et les signaux de chaque ligne | à la lecture du contrat |
| M10 valorisation | rien | rien en direct : M10 lit le classeur, rempli | par M7 |
| Écran, pilotage par la parole | vos gestes | la page de synthèse, un aperçu avant tout geste | construit |

**Vérifié le 2026-12-23** : aucun module ne lit encore M8 et aucun de vos gestes n'est rangé au classeur ; le changement de commande ne défait donc rien. Au prochain passage, les
classeurs de NVDA, RVMD et SpaceX se referont sous le référentiel 1.6.0 (gratuit). M7 n'a pas d'autre changement : arbre, raccords, coûts, gestes et écran sont les mêmes.

## 4. Ce que chaque genre de ligne demande

| Genre | Exemple | Comment | État |
|---|---|---|---|
| **Déjà vendue** | NVDA Hyperscale | l'enquête du § 2 ; l'année entamée = le publié + le reste estimé | construit |
| **Déjà vendue, non publiée à cette maille** | Starlink | la base de la ligne d'abord, encadrée par des ventes publiées | construit |
| **Pas encore vendue** | zoldonrasib | un calcul à elle sur l'année du pic : population × filtres nommés (profil, étape, accès) × part × durée × prix net × (1 + reste du monde) ; deux produits pour les mêmes clients se les partagent ; date de lancement et fin d'exclusivité lues au dossier ; probabilité de succès sur une classe de cas comparables | construit, pas accepté |
| **Coûts et société** | R&D, impôt, dilution | l'historique publié, l'exercice en cours et la prévision de la direction, puis deux jugements : l'année 1 et le niveau normal, avec une pente ; **chaque année se juge** là où l'historique est cassé (lancement de RVMD) | construit |
| **Repères** | consensus, prévision de la direction | lus, jamais estimés ; sans consensus publié (RVMD), la médiane des prévisions de courtiers du carnet sert de repère | en partie |
| **Croissance de long terme** | toute ligne vendue | un jugement borné par ligne (au plus 6 %), donné avec les coûts ; les années 6 à 10 y convergent dans M10 | construit |
| **Petites lignes** (au-delà de 90 % des ventes) | Edge de NVDA | le rythme du dernier trimestre publié, marqué comme tel, au niveau publié | construit (sur la page, pas au classeur) |
| **Années lointaines sans budget publié** | ACIE de NVDA, années 4 et 5 | l'année d'avant × une croissance jugée qui s'use, bornée par le budget des clients, signalée | construit |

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

| # | Constat attendu | Où l'on en est (2026-12-24) |
|---|---|---|
| E1 | Chaque ligne vendue du périmètre a cinq années chiffrées, avec leur calcul, ou un motif | tenu : NVDA 2 lignes, RVMD 1 |
| E2 | Chaque fait employé est relu contre sa phrase : aucun faux périmètre | les deux carnets relus : RVMD 15 faits rayés, NVDA 4 sur 188 (aucun employé) ; une seconde lecture automatique garde l'entrée |
| E3 | Un second passage sur le même carnet donne le même chiffre à 15 % près, sans repayer une recherche | tenu : 0 % d'écart sur toutes les lignes, 0 recherche ; un fait neuf qui contredit fait bien bouger le chiffre. Repartir de zéro reste bruité (limite, § 11) |
| E4 | L'année 1 totale face au consensus ; hors fourchette = exception | tenu : NVDA 426 pour 407 / 424 / 433 Md$ ; RVMD signalée au-dessus de ses deux courtiers |
| E5 | Coûts, impôt, dilution, besoin en fonds de roulement : année 1 et niveau normal | tenu |
| E6 | Molécules en développement : pic, lancement, probabilité, chacun avec sa pièce ou sa classe de cas | tenu : cinq produits ; le pic et la probabilité sont des jugements, rarement une phrase |
| E7 | Rien n'entre au classeur sans votre accord ; tout est annulable | contrôles tenus ; **votre premier accord à l'écran reste à donner** |
| E8 | Un fait rayé ou un classeur refait périme l'estimation, qui se refait sans tout repayer | tenu, vu en réel (faits rayés ; classeurs refaits en 1.6.0) |
| E9 | Dépense déclarée au chef de dossier, plafond tenu, rien en pause | contrôles tenus ; **jamais joué en réel : l'interrupteur est coupé** |
| E10 | Les autres modules restent verts ; M8 n'est lu que par ses contrats | tenu |
| E11 | Une société jamais vue | proposé : Schneider jusqu'à M8 après E1 à E10, TotalEnergies à la toute fin ; à confirmer par vous |

## 9. Le tri du code de M8 — FAIT le 2026-12-24

Retirés : les fiches et leurs vérifications, la lecture case par case, les décompositions, la recherche morceau par morceau, la clé de répartition, le consensus reconstitué, et leurs outils
(`prototype_enquete`, `mesurer_recherche`, `mesurer_dossier_m8`, `mesurer_calcul`). Tout se relit à l'étiquette git `savepoint/m8-avant-tri`. Contrat et référentiel passés en 2.0.0.

## 10. Ce qui reste à construire

1. ~~L'enquête dans le module~~ — fait le 2026-12-23. 2a. ~~Le classeur commande un chiffre d'affaires, cinq ans~~ — fait le 2026-12-23.
2. **2b — Ranger et porter au classeur** : CONSTRUIT le 2026-12-23 (`recherche/rangement.py`, contrat 1.15.0) ; **migration 078 APPLIQUÉE** ; estimations de NVDA
   Hyperscale et RVMD PDAC 2ᵉ ligne rangées, en attente de votre accord. Péremption : fait rayé, ventes publiées nouvelles, ligne disparue. Votre accord joue un geste « saisir » de M7 par année ; un humain seul accepte.
3. **Coûts, société, croissance de long terme** : CONSTRUIT le 2026-12-23 (`recherche/societe.py`, contrat 1.16.0) ; **migration 079 APPLIQUÉE** ; hypothèses de NVDA (n° 17)
   et RVMD (n° 18) rangées, en attente de votre accord. Une lecture du dossier (exercice en cours, prévisions de la direction), puis toutes les hypothèses jugées ensemble, médiane de cinq. Essai (`tools/mesurer_societe.sh`,
   ≈ 0,03 $ NVDA, 0,007 $ RVMD) : NVDA impôt 17 % (direction : 16 à 18), coût des ventes 28,5 % ; RVMD R&D 1,60 + frais commerciaux 0,52 = 2,12 Md$ (direction : 2,1 à 2,2).
4. **Lignes pas encore vendues** : CONSTRUIT le 2026-12-23, **refait le 2026-12-24** après une relecture indépendante (cas RVMD : 101 % des malades servis par deux produits jugés seuls ; une mutation comptée
   deux fois ; un prix seuil pris pour un prix payé). Trois remèdes généraux : filtres nommés, chiffre qui dit sa nature, marché partagé une fois. Mesures : `mesures/2026-12-24-m8-synthese/`.
5. **La page de synthèse, vos corrections, votre accord** : CONSTRUIT le 2026-12-24 (`recherche/page.py`, `correction.py`, contrat 1.18.0 ; écran « Synthèse de l'enquête » sur la page de la société).
   **Le travail de fond** : CONSTRUIT (`fond.py`, **migration 080 APPLIQUÉE**), interrupteur `travail_de_fond` coupé.
6. ~~Tri du code~~ — fait. Restent E7 et E9 (§ 8), puis une société jamais vue.

**Où en sont les deux synthèses (2026-12-24, rien n'est accepté, 0 geste au classeur)**

| | NVDA (exercice clos janvier 2027) | RVMD (2026) |
|---|---|---|
| Année 1 | 409 / **426** / 446 Md$ | 413 / **638** / 927 M$ |
| Face aux autres | consensus 407 / 424 / 433 ; direction 424 | courtiers 485 et 638 M$ |
| Lignes | Hyperscale n° 149, ACIE n° 150, Edge par sa tendance | pancréas 2ᵉ ligne n° 148 |
| Coûts et société | n° 128, marge d'exploitation 62 à 63 % | n° 127 |
| Produits à venir (ventes au pic si approuvé, chance) | — | n° 129 : pancréas 1ʳᵉ ligne 5,2 Md$ (60 %), adjuvant 3,0 (52 %), poumon 1,7 (60 %), zoldonrasib pancréas 0,63 (55 %) et côlon 0,22 (45 %) |

Dépense de la journée : ≈ 1,1 $ (ACIE 0,38 ; quatre passages du pipeline de RVMD 0,50 ; le reste en essais et recherches ciblées).

## 11. Points ouverts

- **RVMD** : la part de malades servie reste le premier jugement, sans fait pour l'appuyer ; plate dès la deuxième année. La 2ᵉ ligne n'est pas diminuée du passage du produit en 1ʳᵉ ligne : c'est dit, chiffré,
  et à trancher par vous (ou par M10, qui connaît les probabilités).
- **NVDA** : la baisse de l'année 4 d'Hyperscale est un jugement ; ACIE dépasse dès l'année 2 le seul budget publié de ses clients (néoclouds, 189 Md$ par an) : à trancher.
- **Le bruit d'un premier jugement** : remontée de zéro sur le même carnet, la 1ʳᵉ ligne du pancréas a donné 3,7, puis 4,2, puis 5,2 Md$. Une révision ne le montre plus ; la fourchette (3,3 à 7,3) le contient à peine.
- **Cases Hyperscale et ACIE de l'exercice 2026** (transférées de M4) : le tableau de raccord publié se lit comme un fait du carnet ; à porter avec l'étape 3.
- **SpaceX** n'a pas de base au classeur (comptes à ressaisir) : ses estimations se rangent, mais n'ont pas de case où entrer.
- **Dollars seulement** au carnet : à lever avant Schneider et TotalEnergies.
- **Fait n° 49 de RVMD : rayé le 2026-12-24** (arbitrage que vous avez délégué) avec dix autres aux libellés faux ; les vrais chiffres (55 000 malades, 41 000 traités en 1ʳᵉ ligne, 19 000 en 2ᵉ), dits par la
  direction le 26 août 2026, sont au carnet (n° 1244 à 1246, 1249). Ces quatre-là ont été relevés à la main sur la transcription : leur document n'est pas rangé dans M3.
- **Libellés** : la cause principale des erreurs qui restent. Dix faits mal étiquetés trouvés à la relecture ce jour ; chaque passage se relit (E2).
- **Preuves du calendrier** : une phrase réelle, mais pas toujours du bon produit (le brevet de RASONQUE cité pour zoldonrasib).
- **Verrou** : un outil de mesure tient une transaction ouverte pendant tout son passage et bloque les écritures des autres (constaté le 2026-12-24) ; un seul à la fois, et jamais pendant la suite.
- **Lenteur** : cinq lignes en développement prennent 25 à 45 minutes ; lancer en arrière-plan.

## 12. Schneider, première société européenne (2026-12-25)

Carte validée par l'utilisateur le 2026-12-24. Dépense : ≈ 0,60 $ (dont 0,46 pour les passages rejetés). Rien n'est accepté.

| Md€ | 2025 publié | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|---|
| Gestion de l'énergie (activité publiée) | 33,1 | 39,1 | 45,4 | 49,5 | 52,9 | 56,6 |
| · Centres de données et réseaux | non publié | 11,7 | 13,8 | 15,8 | 17,7 | 19,6 |
| · Le reste (déduit) | non publié | 27,4 | 31,5 | 33,7 | 35,3 | 37,0 |
| Automatismes industriels | 7,0 | 7,5 | 7,9 | 8,4 | 8,9 | 9,4 |

**Ce que la première européenne a révélé, corrigé à la cause pour toutes** : une croissance sur un an prolongée comme trimestrielle ; des lignes sœurs non publiées estimées chacune seule ; un budget sans année
rejoué chaque année ; un fait décisif (30 % des commandes) caché par le tri des faits ; une charge jamais déposée lue à zéro ; un document sans date.

**Corrigé le 2026-12-25** : le facteur de budget se cumule (NVIDIA Hyperscale : 353, 485, puis 546 et 616 Md$ au lieu de 462 deux fois) ; les trois trimestres 2026 de Schneider entrent, prouvés par l'addition ; sa prévision
« +12 % à +14 % organique » donne 45,0 à 45,8 Md€ et sert de repère. Le paragraphe qui suit dit l'état d'avant.

**Reste** : la part des centres de données (29 % de l'activité, entre 24 et 34) n'est appuyée que par une part des commandes ; les ventes trimestrielles de Schneider sont au carnet mais pas au classeur, donc l'année 2026
part de l'exercice 2025 ; le plateau d'Hyperscale chez NVIDIA (462 Md$ deux ans de suite) vient d'un facteur gardé d'une année sur l'autre au lieu de se cumuler : à corriger seul, car cela changera NVIDIA.
