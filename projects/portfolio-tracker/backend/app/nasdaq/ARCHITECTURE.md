# nasdaq — suivi NASDAQ (spec du 2026-10-26)

Module indépendant du reste du portfolio-tracker (tables `nasdaq_*`, migration `nasdaq_01_suivi.sql`,
page `/nasdaq`). Aucune dépendance vers les agents, la KB ou les tickers V1/V2.

| Fichier | Rôle |
|---|---|
| `universe.py` | univers = `nasdaqlisted.txt` (hors ETF/test) + screener Nasdaq (capitalisation) ; filtre warrants/droits/préférentielles ; une ligne par entreprise (la plus liquide) |
| `indicators.py` | fonctions pures : ancienneté du cours (première date où le cours a touché le niveau du jour), multiple 10 ans, nettoyage des aberrations ; `series_tail` = les mêmes indicateurs à chacune des ~260 dernières séances (vectorisé, même définition) |
| `alertes.py` | phase 3 : alerte « bénéfices en recul » → Slack pour la liste suivie, une par épisode (`nasdaq_alerts`), lancée en fin de job |
| `job.py` | job quotidien (17h30 New York, lun-ven) : cours yfinance ajustés `period=max` par lots → `nasdaq_prices` → instantané `nasdaq_indicators` ; dégradé ⟹ aucun instantané écrit, la veille reste servie + avertissement |
| `../api/nasdaq.py` | `GET /nasdaq/snapshot`, `/status`, `/history/{ticker}`, `/series`, `/series/{ticker}?range=1y|5y|max` (fiche), `/watchlist` (GET, PUT/DELETE `/{t}`), `/search?q=`, `/proba/{ticker}?years=`, `/proba-calib`, `POST /nasdaq/run` |

Décisions prises à la place des « points à confirmer » (§9) : alerte active tant que ≥ 12 mois ; ATL = alerte,
badge « ATL », bulle posée à la valeur maximale de l'axe X ; capitalisation minimale par défaut 1 Md$.
Idempotence : un instantané est clé par la dernière séance US couverte ; relancer le même jour le remplace.

Seuil d'analyse : `MIN_MARKET_CAP_USD` (job.py, 50 Md$) — seules les entreprises au-dessus sont téléchargées et calculées ; capitalisation inconnue = exclue. Le filtre de la page ne peut que relever ce seuil.

Suivi dans le temps : `/series` reconstitue, depuis les cours déjà stockés (rien de nouveau en base), l'ancienneté et le multiple de chaque titre à chaque séance récente ; il est mis en cache par instantané. Le front en tire le **saut** = ancienneté du jour − ancienneté d'il y a N séances − temps écoulé (mois ; 0 pour un titre stable), la traînée du graphique (position d'il y a 1 sem./1 mois/3 mois), le classement « plus fortes hausses » et la fiche par titre (`TickerSheet.js`). Les filtres de capitalisation de la page sont des filtres d'affichage ; l'analyse reste bornée par `MIN_MARKET_CAP_USD`.

**Quand le site du Nasdaq ne répond pas** (constaté du 17 au 25/12/2026 : sept passages perdus en silence) : `job._univers` reprend la dernière liste venue
du site (dernier passage publié SANS avertissement, lu dans `nasdaq_indicators`), le passage se publie avec un avertissement daté, montré par l'explorateur.
`alertes.surveiller_le_releve` prévient sur Slack au deuxième jour de suite en échec ou sur une vieille liste, une fois par panne (`nasdaq_alerts`, titre `*`, sorte
`releve`), et referme au premier passage sain. Garde : `check_nasdaq_releve.py`.

## Probabilité de nouveau plus haut à 12 mois (`proba.py`)

Régression logistique unique (IRLS numpy, ridge 1) sur six variables connues à la date : distance au plus haut, temps depuis ce plus haut, momentum 6 et 12 mois, volatilité 12 mois, ancienneté de cotation. Une observation par mois et par titre, résultat = nouveau plus haut dans les 252 séances suivantes.

- **Passé seul** : le modèle de l'année Y n'apprend que des observations dont `day_end` (date où le résultat est connu) ≤ 1ᵉʳ janvier de Y (assert dans `fit_all`) ; avant le premier modèle viable, pas de courbe. Gardé par `checks/check_nasdaq_proba.py` (p(t) identique sur la série tronquée en t ; test négatif avec une variable qui regarde l'avenir). Fuite connue et négligeable : `clean_series` juge une pointe isolée avec la séance suivante.
- **Résultat par point** (`outcomes`) : 1 atteint / 0 manqué (fenêtre complète) / null en cours ; vert, rouge, gris côté front.
- **Tables** (`nasdaq_02_watchlist_proba.sql`, à appliquer à la main) : `nasdaq_watchlist`, `nasdaq_proba_model` (un modèle par année), `nasdaq_proba_calib` (AUC, fiabilité, taux de réussite par seuil, hors échantillon).
- **Cycle** : `ensure_models()` en fin de `run_daily` réapprend si aucun modèle n'existe pour l'année en cours (échec isolé : ne fait pas échouer le job).
- **Front** : `ProbaPanel.js` vit dans l'onglet « Élan du cours » de la fiche (voir § Parcours de décision) ; `pages/nasdaq/explorer.js` (« Découvrir le Nasdaq » : graphiques, segmentation capitalisation par défaut) ; `SlidePanes.js` fait glisser la page vers la fiche (`?t=` en routage superficiel, le retour navigateur referme la fiche) ; `ProbaChart.js`, `WatchButton.js`.

## Valeur du temps passé (`valeur.py`, 2026-11-22)

Question : d'où vient la hausse du cours (inflation, croissance réelle des bénéfices, multiple, dividendes), et à combien de fois son « plancher » le titre se paie-t-il. Détenteur UNIQUE des formules (docstring du module) ; les écrans ne font que dessiner.

- **Données** (rafraîchies en fin de `run_daily`, échec isolé) : BPA dilué déposé à la SEC (`companyfacts`, première publication, T4 = exercice − 9 mois, divisions d'actions ajustées valeur par valeur à SA date de dépôt), cours BRUTS mensuels yfinance (`auto_adjust=False` : un cours ajusté des dividendes abaisse le passé et fabrique des percées), inflation CPI (décalée d'un mois de publication), S&P 500 dividendes réinvestis, consensus +1 an (photo hebdomadaire `nasdaq_forward`). Contrôle croisé : bénéfice des 12 derniers mois comparé à celui de Yahoo (`EPS_CHECK`) → note « incohérent » (certificats de dépôt, devise, élément exceptionnel).
- **Tables** (`nasdaq_03_valeur.sql`, appliquée le 2026-11-22) : `nasdaq_valeur_series` (une ligne par titre, payload mensuel), `nasdaq_macro`, `nasdaq_forward`.
- **Choix mesurés** (mémoire `project_nasdaq_valeur_temps_passe`) : plancher = moyenne 3 ans × multiple des pires jours (5ᵉ centile des multiples des 10 ans précédents × 0,8, bande = marge 0,7-0,9 ; remplace ×12/15/20 le 2026-11-23, percé 2 % des mois sur 76 titres) ; CAC 40 au même multiple propre (table des bénéfices 2010-2020 relevée à la main, `table_2010/`, le ×8 provisoire est retiré) ; « meilleur état des 10 ans » seulement en ligne fantôme ; décomposition et PER sur les 12 derniers mois ; bénéfice PUBLIÉ (arbitré le 2026-11-23 ; le retraitement est en roadmap, `00-REPRISE-CAC40.md`).
- **API** : `/nasdaq/valeur/summary?period=3y|5y|10y|2010`, `/nasdaq/valeur/{t}`, `/nasdaq/valeur-status`, `POST /nasdaq/valeur/run`.
- **Front** : onglet « Décision » de la fiche (`ValeurPanel.js`, voir § Parcours de décision), page comparative `pages/nasdaq/valeur.js` (« Comparer : d'où vient la hausse »).
- **Garde** : `checks/check_nasdaq_valeur.py` (fixture réelle Nvidia : deux divisions, dont une au milieu d'un exercice) + `negatif_nasdaq_valeur.sh` (48 mutations).

## Valeur du temps passé — CAC 40 (`europe.py`, 2026-11-22)

Sous-projet `00-REPRISE-CAC40.md`. `europe.py` ne porte que des SOURCES ; les formules restent dans `valeur.py`.
- **Univers** : `CAC40` (composition datée, relevée le 2026-11-22 ; prochaine revue Euronext le 10/12/2026) + `EXTRA` (Mersen, Puma), chacun avec ISIN et LEI (GLEIF par l'ISIN ; ArcelorMittal : LEI de la mère).
- **Bénéfice** : BPA dilué ANNUEL, connu 4 mois après la clôture. ESEF d'abord (`filings.xbrl.org` par LEI ; concept dilué → de base → « activités poursuivies » ; fin de période xBRL-JSON EXCLUSIVE), chiffre du plus ancien dépôt qui le porte, divisions ajustées selon la publication du DÉPÔT source (un comparatif est déjà retraité) ; Yahoo `income_stmt` comble (déjà retraité des divisions). Erreur d'échelle (facteur ≥ 10 entre deux chiffres d'un exercice : TotalEnergies 2022 ÷ 100, Capgemini 2022) → le chiffre qui le répète.  Erreur répétée sans chiffre sain (Crédit Agricole 2019-2020, en millions) : un BPA ≥ 100 × la médiane de la série tombe. Écart > 5 % → note. Cache ESEF dans le payload (`esef.ids`) : rien n'est retéléchargé tant que la liste des dépôts ne change pas ; un index injoignable garde le cache et le dit.
- **Contrôle croisé** : ESEF contre Yahoo sur le dernier exercice COMMUN (`EPS_CHECK`), pas contre le bénéfice 12 mois de Yahoo (le semestre suivant y entre). Sans exercice commun : `ok = None`, affiché.
- **Macro** : inflation France (FRED `CP0000FRM086NEST`, +1 mois), S&P 500 dividendes réinvestis ÷ EURUSD, et la référence nationale `home` = CAC 40 dividendes réinvestis (`HOME_INDEX` = fonds Amundi `CAC.PA` en cours ajustés : Yahoo n'a pas le Gross Return) → `nasdaq_macro` série `valeur_cac40`. `home` est facultatif : absent (Nasdaq), aucun facteur ni courbe. Pas de migration.
- **Marchés** (`valeur.MARKETS`) : macro, devise, libellés, périodes (CAC 40 : 3 et 5 ans ; 10 ans → « historique insuffisant »). `select()` filtre par `payload.market` (absent = Nasdaq) : la page Nasdaq et ses badges ne voient pas le CAC 40.
- **API** : `?market=nasdaq|cac40` sur `/nasdaq/valeur/summary`, `/valeur-status`, `POST /valeur/run` ; `/nasdaq/valeur/{t}` déduit le marché de la ligne. Rafraîchi chaque jour après le Nasdaq (`job.py`, échec isolé).
- **Front** : choix Nasdaq | CAC 40 sur `pages/nasdaq/valeur.js` (`?m=cac40`), détail = `ValeurPanel` seul ; libellés venus de l'API.
- **Garde** : `checks/check_cac40_valeur.py` (fixture réelle : Air Liquide, Bouygues, LVMH, TotalEnergies, Capgemini, Kering) + `negatif_cac40_valeur.sh` (27 mutations).

## Parcours de décision (phase 1, 2026-12-12)

Du nom d'une entreprise à une décision, sans calcul nouveau : l'écran met en mots les champs de `valeur.summary`.
- **Accueil** `pages/nasdaq/index.js` (« Valeur et décision ») : recherche par nom ou symbole sur le Nasdaq publié ET le
  CAC 40 (`/nasdaq/search` renvoie `market`), puis « Ma liste » : une carte = règle cours/plancher (`Ruler` compact),
  prix payé, état des bénéfices, position dans le cycle. La probabilité de nouveau plus haut a quitté la carte.
  La liste suivie accepte un titre du CAC 40 (`PUT /watchlist/{t}` : publié au Nasdaq OU présent dans `nasdaq_valeur_series`).
- **Fiche unique** `TickerSheet.js` pour les deux marchés : onglet « Décision » par défaut (`ValeurPanel.js`) ;
  « Élan du cours » (mois effacés, chutes brutales, probabilité de nouveau plus haut) seulement pour un titre de
  l'instantané Nasdaq (`row`), ouvert par `?v=elan`.
- **Décision** (`ValeurPanel.js`) : règle (plancher, fourchette, ×2, ×3, cours) puis trois questions — ① les
  bénéfices tiennent-ils (`earnings` + `cycle`), ② que payez-vous (`paid`), ③ que suppose le prix (PER 12 mois,
  PER à terme, rapport au multiple des pires jours ; repère central = `growth_gap`, phase 2 ci-dessous). Graphiques existants en
  tiroirs repliés (cours face au plancher, d'où vient la hausse avec le choix de période, analystes).
- **Repère central, phase 2** (`valeur.growth_gap`, mesure du 2026-12-12 : un repère, jamais un verdict). Au dernier mois :
  croissance supposée = `((cours ÷ moyenne 3 ans) ÷ M × (1 + GROWTH_R)^GROWTH_YEARS)^(1/GROWTH_YEARS) − 1`, où M = médiane des
  multiples passés du titre bornée à `EXIT_BOUNDS` ; croissance livrée = croissance réelle annuelle de la moyenne 3 ans du
  premier mois exploitable à aujourd'hui ; `ratio = ((1+supposée)/(1+livrée))^GROWTH_YEARS` (cours ÷ juste valeur), `alert` si
  `ratio > GROWTH_ALERT`. Constantes : `GROWTH_R = 0,05`, `GROWTH_YEARS = 10`, `EXIT_BOUNDS = (12, 30)`, `GROWTH_MIN_MONTHS = 60`,
  `GROWTH_MIN_MULTS = 36`, `GROWTH_ALERT = 2,5`. Refus dits en français (moins de 5 ans, bénéfices négatifs, bénéfices en recul
  au dernier mois). Seul ratio > 2,5 a un suivi défavorable (−9 % à 3 ans). Porté par `summary["growth"]`, affiché en ③
  (`Growth` dans `ValeurPanel.js`) : une phrase grise, plus une ligne orange si alerte. Garde : `check_nasdaq_valeur.py`
  (valeurs posées à la main sur série construite, refus, fixture Nvidia) + 11 mutations de `negatif_nasdaq_valeur.sh`.
- **Scénario de repli** (`valeur.bust_floor`, arbitré le 2026-12-12 : un repère, jamais un verdict), branches cycliques
  seulement (`CYCLICAL_INDUSTRIES`). Retournements passés TERMINÉS du titre : BPA 12 mois réel tombé d'au moins
  `BUST_MIN_DROP` = 15 % sous son pic, revenu au pic, creux suivi d'au moins `BUST_LAG` = 6 mois connus. Multiple de repli =
  plus bas du cours du mois du pic au creux + 6 mois ÷ BPA du pic. Plancher de repli = BPA 12 mois actuel × médiane des
  multiples (fourchette : plus bas / plus haut) ; `socle` = BPA actuel × (1 − chute médiane). Refus dits (branche inconnue,
  hors branche cyclique, BPA ≤ 0, aucun retournement terminé). Porté par `summary["bust"]`, affiché en ② (`bust()` de
  `ValeurPanel.js`) + une ligne du schéma. Pourquoi cette forme : mesure du 2026-12-12 (`00-REPRISE-NASDAQ.md`) — aucune
  correction du cycle (socle, tendance) ne prédit mieux que l'existant ; on affiche donc un scénario historique, pas un
  signal. Hors échantillon, titres cycliques : plancher percé dans les 3 ans 17 % des mois. Garde : `check_nasdaq_valeur.py`
  (16 asserts sur séries construites) + 12 mutations.
- **Droite des creux** (`valeur.lows_trend`, demande du 2026-12-13 : éclairage de l'élan, JAMAIS un plancher). Sur les
  `LOWS_WINDOW` = 120 derniers mois de cours brut consécutifs (≥ `LOWS_MIN` = 60) : creux = plus bas des 3 mois de part et
  d'autre (avec ce recul) ; parmi les droites en log qui relient deux creux distants d'au moins 12 mois et montent, celle qui
  passe à ± `LOWS_TOL` = 8 % du plus de creux (à égalité : la moins souvent percée). `pace` = (1 + pente) ÷ (1 + croissance
  nominale de la moyenne 3 ans du BPA, depuis le premier mois de la fenêtre où elle est connue, ≥ 5 ans) ; « plus vite »
  > `LOWS_FAST` = 1,10, « moins vite » < `LOWS_SLOW` = 0,97 (quintiles extrêmes de la mesure). Porté par
  `summary["lows"]`, affiché par `LowsPanel.js` dans l'onglet « Élan du cours » (phrase + cours mensuel et droite, mise en
  garde). Pourquoi pas un plancher : mesure du 2026-12-13 (`00-REPRISE-NASDAQ.md`). Garde : `check_nasdaq_valeur.py`
  (19 asserts sur séries construites) + 19 mutations.
- **Position dans le cycle** (`valeur.cycle_position`, seuils remesurés le 2026-12-12 : `00-REPRISE-NASDAQ.md`) : x = BPA
  12 mois ÷ moyenne réelle des 10 derniers exercices ; `zone` creux (< `CYCLE_LOW` = 0,6), pic (> `CYCLE_HIGH` = 3), sinon
  normal ; `cyclical` = branche Yahoo (`industry`, stockée dans la série par `_yahoo_sync` / `_yahoo_eu_sync` à chaque
  rafraîchissement) ∈ `CYCLICAL_INDUSTRIES` (liste fixée a priori), None si branche inconnue. Le texte (`cycle()` de
  `ValeurPanel.js`) : creux = PER 12 mois trompeur, pas un signal d'achat ; pic cyclique = probable haut de cycle (orange) ;
  pic hors cyclique = croissance probablement durable, renvoi à ③. Gardé par `check_nasdaq_valeur.py` (bornes 0,59/0,61/2,99/3,01,
  branche, transmission série → résumé) + 9 mutations.
- **Alerte « bénéfices en recul » — phase 3** (`valeur.recent_drop` + `alertes.py`, arbitrée le 2026-12-19 : seule une
  baisse des bénéfices déclenche « relire la thèse », jamais « cher » ; pas de journal). Recul récent = bénéfice 12 mois,
  inflation retirée, < `RECENT_BELOW` = 0,9 × son plus haut des `RECENT_WINDOW` = 12 derniers mois (mois courant compris,
  12 mois connus exigés) ; `since` = début de l'épisode, `peak`, `loss` (passé en perte : pas de pourcentage). Choisi
  contre l'état de ① (moyenne 3 ans) par la mesure du 2026-12-19 (scratchpad `p3/p3.py`, 78 titres, 2012-2026) : arrive à
  −19 % de recul médian au lieu de −35 %, épisodes de ≤ 2 mois 7 % au lieu de 24 %, voit META 2022 que ① rate ; aucune des
  deux ne prédit le cours (−1 à −2 % contre la médiane du mois) : un « relire la thèse », pas une vente. Porté par
  `summary["recent"]` → badge sur la carte de « Ma liste », encadré rouge en ① de la fiche (tout titre), ligne du schéma.
  Message Slack (`SLACK_PORTFOLIO_CHANNEL_ID`, #portfolio-management) pour les titres de `nasdaq_watchlist` seulement :
  `alertes.run()` en fin de `run_daily` (après les deux marchés, échec isolé) ; une ligne ouverte par épisode dans
  `nasdaq_alerts` (`nasdaq_04_alertes.sql`, index unique partiel), fermée au retour au sain (réarme) ; un message non parti
  n'ouvre pas de ligne (repart au job suivant) ; un titre sans données ce jour garde son alerte ouverte. Un titre ajouté
  à la liste alors qu'il est déjà en recul est signalé au job suivant. Garde : `check_nasdaq_valeur.py` (13 asserts dont
  `alertes.run` sur base simulée) + 14 mutations.
- **Schéma du raisonnement** (`Reasoning` de `ValeurPanel.js`, tiroir « Comment l'outil raisonne ») : les trois questions,
  tous leurs cas, le cadre bleu sur le chemin du titre. Seuils de calcul lus dans `thresholds()` (renvoyé par `read_one`,
  détenteur unique `valeur.py`) ; seuils de couleur du prix payé = `PAID_OK`/`PAID_WARN` (2 / 3, affichage seul, non gardés
  par un check), aussi utilisés par `ratioColor` et `paid()`.
