# Reprise — sous-projet NASDAQ

**Sous-projet indépendant, sorti du chantier V3 le 2026-11-13** (arbitrage de l'utilisateur). Il ne lit
ni n'écrit rien du reste du système. Ce qu'il fait et ce qui le garde : `ARCHITECTURE.md` (même dossier),
`check_nasdaq_proba.py`, `check_nasdaq_valeur.py` (+ `negatif_nasdaq_valeur.sh`).

## État (2026-12-26)

- **Relevé réparé le 2026-12-26** : `api.nasdaq.com` ne répond plus au serveur depuis le 17/12 (délai dépassé ; `nasdaqtrader.com` répond). Le relevé tourne sur la
  dernière liste connue, le dit et prévient (`ARCHITECTURE.md`). Reste ouvert : une autre source de capitalisations si le site ne revient pas ; on ne se déguise pas en navigateur.

- Seuils du cycle (creux 0,6 / pic 3 / branche cyclique) et schéma du raisonnement dans la fiche : voir « Parcours de décision ».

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
  Check 61 ok, 48 mutations.
- **Phase 3 — LIVRÉE le 2026-12-19** (backend et frontend déployés, commit ccd9697 ; le badge est parti avec le build
  du frontend du lot 5a de M6, vérifié en conteneur le 2026-12-19) : alerte « bénéfices en recul ». Arbitrages du 2026-12-19 après mesure (`p3/p3.py`, 78 titres 2012-2026) :
  définition RAPIDE (bénéfice 12 mois réel < 0,9 × son plus haut des 12 mois : −19 % de recul médian à l'alerte contre
  −35 % pour l'état de ①, 7 % d'épisodes ≤ 2 mois contre 24 %, voit META 2022) ; Slack pour la liste suivie, badge
  partout (carte, fiche). Mesuré : ni l'une ni l'autre ne prédit le cours → « relire la thèse », pas une vente (l'utilisateur
  le voyait comme un indicateur de sortie : corrigé). En production le 2026-12-19 : 16 titres Nasdaq et 9 CAC 40 en recul
  récent, aucun de la liste suivie ; `alertes.run()` exécuté à blanc (rien envoyé), bot Slack membre du canal.
  Détail : `ARCHITECTURE.md` § Alerte. Check 123 ok, 102 mutations. Migration `nasdaq_04_alertes` appliquée.
- **Arbitrages du 2026-12-12 (2ᵉ tour)** : (1) pas de juste valeur affichée ; (2) seule une baisse des bénéfices
  déclenche « revoir la thèse », jamais « cher » : l'écart supposée/livrée > 2,5 reste un repère orange dans la fiche,
  sans alerte ; (3) la probabilité de nouveau plus haut reste dans « Élan du cours », hors décision ; (4) PAS de journal
  des décisions : la phase 3 se réduit aux alertes « bénéfices en recul » ; (5) seuils du cycle : remesurés puis
  livrés (ci-dessous).
- **Seuils du cycle — LIVRÉS le 2026-12-12** (arbitrage (5) : « remesurer d'abord », puis accord sur la proposition) :
  creux < 0,6, pic > 3, branche cyclique (Yahoo `industry`, liste a priori) ; plus de seuil 1,5 / 0,8. Mesures (scratchpad
  `cyc/cyc.py` à `cyc6.py`, 61 titres, 4 901 mois-titres 2019-2026 seulement) : médiane de x = 1,5 (l'ancien orange
  s'allumait sur la moitié des mois) ; 1,5-3 → +5 à +14 % à 36 mois contre la médiane du mois ; > 3 → −12 %, et dans une
  branche cyclique le bénéfice recule ≥ 25 % en 3 ans dans 72 % des cas (4 titres : AMD, FANG, MPWR, NVDA ; même résultat
  avec la liste par branche qu'avec la liste à la main) ; < 0,6 → bénéfice ×2,7 en 3 ans mais cours neutre (PER 12 mois
  ×2,1 son habituel : le marché anticipe). ⚠️ Faux départ écarté : « PER moyenne 3 ans sous son habituel » semblait
  départager le creux (+11 % / −18 %) ; c'était un regard vers l'avenir (médiane sur toute l'histoire du titre) ; avec la
  seule médiane passée, −14 % / −11 % = bruit (`cyc5.py`). Tous les mois du creux sont déjà « bénéfices en recul ».
  Schéma du raisonnement dans la fiche (tiroir « Comment l'outil raisonne »), chemin du titre entouré.
  Check 71 ok, 57 mutations.

- **Scénario de repli — LIVRÉ le 2026-12-12** (question de l'utilisateur sur Nvidia : la moyenne plate sur 10 ans prend la
  croissance de fond pour du cycle ; il faudrait un socle hors cycle qui tienne compte de l'extension du marché).
  Mesure d'abord (scratchpad `socle/socle.py`, 61 titres, 4 794 mois-titres 2019-2026) : (A) cours ÷ socle (BPA × (1 − chute
  habituelle)) ne trie pas mieux que le PER brut ; (T) BPA ÷ tendance robuste : être au-dessus de sa tendance annonce
  plutôt MIEUX (+4,5 % à 36 mois, c'est de l'élan) ; parmi les « pic » (x > 3, 14 titres), ceux très au-dessus de leur
  tendance ont continué (NVDA, CDNS, MPWR), les autres ont reculé — trop peu de cas pour une règle. Plancher à multiple
  élevé (> 25) percé : +38 % à 36 mois mais un seul épisode (AMZN, NFLX, AMD en 2022) ; plafonner le multiple à 15 aggrave
  (on retient INTC, EBAY, CMCSA). Conclusion : rien ne bat l'existant, le cas qui compte (premier retournement de l'ère
  IA) n'est pas dans les données. Arbitrage : afficher un scénario de repli historique, sans toucher aux calculs —
  `valeur.bust_floor` (voir `ARCHITECTURE.md`). Pourquoi le multiple des pires jours peut être élevé : il rapporte le
  cours à la moyenne 3 ans, en retard sur un bénéfice qui croît de 50 %/an (NVDA : 14 jusqu'en 2023, 28 aujourd'hui).
  Check 87 ok, 69 mutations.
- **Droite des creux — LIVRÉE le 2026-12-13** (idée de l'utilisateur : l'exponentielle qui passe par le plus de creux du
  cours comme plancher à croissance plancher). Mesure d'abord (scratchpad `expo/`, 76 titres, 11 881 mois-titres 2012-2026,
  droite tracée sur le seul passé) : ce n'est PAS un plancher — percée de plus de 8 % dans les 24 mois suivants dans 53 % des
  cas (Amazon 2022-2024 : 90-100 % des mois dessous ; Nvidia : droite 29× sous le cours). Sous la droite n'est pas une
  entrée (−1 à −6 % à 36 mois contre la médiane du mois) ; loin au-dessus (> 1,47×) : +12 % (élan). Pente des creux ÷
  croissance du BPA : > 1,10 → −10 %, < 0,97 → +8 % (permutation 0/50, mais départs 2022-2023 seulement, ~27 titres) =
  la question ③ lue par les cours. Arbitrage : l'afficher dans « Élan du cours » en vision complémentaire (couvre aussi
  les titres où ③ est refusée). `valeur.lows_trend`, `LowsPanel.js`. Check 106 ok, 88 mutations.
- Branches Yahoo : absentes de TOUTES les séries jusqu'au rafraîchissement du 2026-12-12 au soir (relancé à la main) ;
  76 titres sur 93 en ont une, 17 restent sans branche (non investigué). CAC 40 pas encore rafraîchi.

## Reste à faire

- Le parcours de décision (phases 0-3) est terminé ; aucune phase suivante n'est inscrite.

- Bénéfice publié ou ajusté : arbitré le 2026-11-23, PUBLIÉ ; le retraitement (plus-values sur participations
  d'Alphabet et d'Amazon en 2026…) est en roadmap avec ses raisons dans `00-REPRISE-CAC40.md`.
- Titres sans plancher (18) : règle gardée, raison distinguée (récent / bénéfices en recul), codée le 2026-11-28, DÉPLOYÉE le 2026-11-28.
- Émetteurs étrangers (20-F) : bénéfice annuel seulement, l'état retarde jusqu'à un an (ASML).
- Le consensus à terme n'a d'historique qu'à partir du 2026-11-22 (photo hebdomadaire).
- Extension au CAC 40 : version 1 livrée le 2026-11-22 (`00-REPRISE-CAC40.md`, même dossier).
