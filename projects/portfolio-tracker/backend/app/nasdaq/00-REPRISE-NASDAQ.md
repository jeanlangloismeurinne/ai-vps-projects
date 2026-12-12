# Reprise — sous-projet NASDAQ

**Sous-projet indépendant, sorti du chantier V3 le 2026-11-13** (arbitrage de l'utilisateur). Il ne lit
ni n'écrit rien du reste du système. Ce qu'il fait et ce qui le garde : `ARCHITECTURE.md` (même dossier),
`check_nasdaq_proba.py`, `check_nasdaq_valeur.py` (+ `negatif_nasdaq_valeur.sh`).

## État (2026-12-12)

- Phase 2 (croissance supposée par le prix) : DÉPLOYÉE le 2026-12-12 (commit 668231d), vérifiée en conteneur et sur l'API : 93 titres, 43 calculés, 1 alerte (Walmart ×4,1 : suppose +17 %/an, livré +2 %), 36 refus nommés (20 bénéfices en recul, 11 historique court, 5 bénéfices négatifs), 14 sans données de valeur (déjà sans plancher).
- Migrations `nasdaq_01`, `nasdaq_02`, `nasdaq_03_valeur` appliquées en production.
- « Valeur du temps passé » livrée : plancher indexé, décomposition de la hausse, PER à terme ; depuis le 2026-12-12
  servie par le parcours de décision (fiche « Décision », page comparative `/nasdaq/valeur`). Maquette d'arbitrage :
  https://claude.ai/artifact/X9dAau3SQUAFSUBrJghf56.

## Parcours de décision — roadmap (proposée et validée en phase 1 le 2026-12-12)

But : un chemin de pensée du nom d'une entreprise à « acheter / attendre / revoir la thèse », outil simple.
- **Phase 1 — LIVRÉE le 2026-12-12** : recherche unifiée Nasdaq + CAC 40, fiche unique ouverte sur « Décision »
  (règle + trois questions, graphiques en tiroirs), cartes = position de valeur, probabilité de nouveau plus haut
  déplacée dans « Élan du cours », vocabulaire (« caduc » → « non fiable », « ancienneté » → « mois effacés »),
  version téléphone. Détail : `ARCHITECTURE.md` § Parcours de décision.
- **Phase 0 — mesure FAITE le 2026-12-12** (scratchpad `jv/jv.py`, 61 titres, 5 480 mois-titres 2017-2026) :
  JV = moyenne 3 ans × (1+g)^10 × M ÷ (1+r)^10, g = croissance réelle livrée (plus longue durée), M = médiane propre
  bornée 12-30, r = 5 % réel (A) ou S&P 10 ans glissants (B, médiane 10,9 %). Critère : 36 mois contre la médiane du mois.
  Résultat : le milieu de la grille (0,7-1,5) ne départage RIEN (−2 à 0 %) ; quintile bas +18 % (A) mais porté par
  2022-2026 et par les hyper-croissances extrapolées (Nvidia, Micron g = 60-165 %/an → R ≈ 0,02) : plafonner g à 15 %
  l'annule (+0 %). Seul le haut tient dans toutes les variantes : R > 2,5 → −9 % à 36 mois (18 titres). Tests négatifs
  passés (permutation 0/20 ; g futur double l'écart). R > 1 équivaut à « croissance exigée > livrée » (piste D du
  plafond) : la JV est la même information en dollars, pas un verdict d'achat.
- **Phase 2 — CODÉE le 2026-12-12 (arbitrage : pas de juste valeur ni de verdict)** : `valeur.growth_gap` →
  `summary.growth` = croissance réelle que le prix suppose (10 ans, 5 % réel exigé, revente au multiple médian
  passé borné 12-30) face à celle livrée depuis le premier mois exploitable ; alerte orange « à vérifier, pas un
  signal de vente » si ((1+supposée)/(1+livrée))^10 > 2,5. Refusée si le mois courant est dégradé (bénéfices en
  recul), à la différence de la mesure (Cisco, TXN, Qualcomm refusés aujourd'hui). Question ③ de la fiche.
  Check 61 ok, 48 mutations. Prochain pas : phase 3, ou arbitrages (2)-(5) ci-dessous ; l'arbitrage (1) est tranché (pas de juste valeur).
- **Phase 3 — décider et suivre** : journal des décisions (`nasdaq_decisions`), alertes (seuil franchi, bénéfices en recul).
- **Arbitrages attendus de l'utilisateur** : (1) définition de la juste valeur et rendement exigé (référence ou
  inflation + 5 %) ; (2) la vente ne se déclenche que par des bénéfices en recul, jamais par « cher » ; (3) garder ou
  retirer la probabilité de nouveau plus haut ; (4) journal des décisions oui/non ; (5) seuils d'affichage du
  cycle (1,5 / 0,8).

## Reste à faire

- Bénéfice publié ou ajusté : arbitré le 2026-11-23, PUBLIÉ ; le retraitement (plus-values sur participations
  d'Alphabet et d'Amazon en 2026…) est en roadmap avec ses raisons dans `00-REPRISE-CAC40.md`.
- Titres sans plancher (18) : règle gardée, raison distinguée (récent / bénéfices en recul), codée le 2026-11-28, DÉPLOYÉE le 2026-11-28.
- Émetteurs étrangers (20-F) : bénéfice annuel seulement, l'état retarde jusqu'à un an (ASML).
- Le consensus à terme n'a d'historique qu'à partir du 2026-11-22 (photo hebdomadaire).
- Extension au CAC 40 : version 1 livrée le 2026-11-22 (`00-REPRISE-CAC40.md`, même dossier).
