# Conventions et pièges — portfolio-tracker

> **Note du 2026-11-13** : ces conventions décrivent l'ancien code. Elles ne sont pas réécrites en bloc :
> chacune est triée (reprise, reformulée ou abandonnée) à l'ouverture du module qui remplace le code
> qu'elle gouverne. Les règles des modules reconstruits : `roadmap/V3/principe-directeur.md`.

> Texte intégral des conventions (#1 → la dernière), sorti de `CLAUDE.md` le 2026-10-16 pour alléger
> le contexte chargé à chaque conversation. `CLAUDE.md` n'en garde qu'un index d'une ligne : lire ici
> la convention entière AVANT de toucher au module qu'elle concerne (`grep -n "#NN" CONVENTIONS.md`).


### Généraux (V0 + V1)
1. **asyncpg** : paramètres `$1, $2`… pas `%s`. JSONB auto-décodé — ne pas `json.dumps()` avant INSERT.
2. **Labels Traefik** : explicites dans `docker-compose.yml`. Backend et frontend partagent le
   domaine : `/api` (avec middleware `stripprefix`) l'emporte sur le catch-all frontend, Traefik
   routant sur la règle la plus spécifique. Le backend expose ses routes **sans** le préfixe `/api`.
3. **`env_file` requis** (depuis la migration du 2026-09-03) : `backend/.env` et `frontend/.env`,
   deux fichiers distincts, `chmod 600`, gitignored. C'est l'inverse de la règle Coolify qui
   valait ici jusqu'au 2026-09-03 (« env_file interdit, Coolify injecte »).
4. **`NEXT_PUBLIC_*` est inliné AU BUILD**, pas lu au runtime. `NEXT_PUBLIC_API_URL` et
   `NEXT_PUBLIC_DUST_STREAMING` passent en `args:` du service frontend et en `ARG`/`ENV` dans
   `frontend/Dockerfile` **avant** `npm run build`. Les oublier ne casse rien au démarrage : le
   bundle part avec le défaut `http://localhost:8050` et c'est le navigateur qui échoue.
   Ils sont écrits en clair dans le compose à dessein — `NEXT_PUBLIC_` signifie « expédié au
   navigateur », ce ne sont pas des secrets.
5. **Commit + push AVANT** tout rebuild — `infrastructure/compose-deploy.sh` s'en charge dans le
   bon ordre. Clés : `portfolio-tracker` (les deux services), `portfolio-backend`,
   `portfolio-frontend` (un seul). Pour `-e KEY=VALUE`, viser le service : la stack a deux `.env`.
6. **Traefik + multi-réseaux** : `traefik.docker.network=coolify` sur tout conteneur attaché à
   plusieurs réseaux, sinon gateway timeout intermittent.
7. **yfinance `.calendar`** : retourne un dict, pas un DataFrame — tester `if cal:`, pas `if not cal.empty:`.
8. **DataService** : seul point d'accès données marché — ne pas appeler `collect_quantitative()` directement.

### Spécifiques V1
9. **Vérification sync avant appel Dust** : toute classe agent V1 appelle `_check_sync()` qui lève une exception si `agent_prompts.synced = FALSE`. Ne pas bypasser.
10. **PATCH agent ne change pas synced** : sauf si `prompt_text` est dans le payload. Modifier `dust_agent_id` seul → synced inchangé.
11. **`tickers.id` ≠ symbole yfinance** : depuis la migration 018, `tickers.id` est la PK stable mais peut être `PUB-XXXXXXXX` (ticker coté ajouté sans symbole), `PRIV-XXXXXXXX` (privé), ou directement le symbole (anciens tickers backfillés). **Utiliser `tickers.ticker_symbol`** pour tout appel DataService/yfinance/FMP. Si `ticker_symbol IS NULL`, ignorer DataService.
12. **Handoff opportunity→thesis** : lit le `brief_json` édité en Col 2, pas le JSON brut de l'agent. Construit côté backend dans `POST /tickers/{id}/theses`.
13. **Validation thèse** : `POST /theses/{id}/validate` fait 4 choses atomiquement — `thesis.status='active'`, `tickers.status='portfolio'`, crée `portfolio_positions`, crée `cash_movements` (type='buy'), persiste `calendar_events`.
14. **Tables V0 renommées** : `theses` → `v0_theses`, `calendar_events` → `v0_calendar_events`. Le scheduler V0 (`_daily_check`, `_refresh_watchlist_peer_calendars`) écrit dans `v0_calendar_events`.
15. **Permissions DB** : `ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES/SEQUENCES TO portfolio_user` — actif depuis 2026-05-30. Les nouvelles tables créées par `admin` sont automatiquement accessibles.
16. **Next.js routes imbriquées** : `pages/ticker/[ticker_id]/opportunity/[...slug].js` — `slug[0]` vaut `'new'` (création) ou l'ID numérique du brief.
19. **Cohérence format JSON — règle des 3 points de synchronisation** : tout changement de structure de données (opportunity, thèse, thèse PE/VC) doit être répercuté simultanément sur Prompt Dust / Frontend / Import JSON manuel — en omettre un crée des désynchronisations silencieuses. Détail + garde : `check_analysis_contract.py`, `check_decision_validate.py`, `check_exit_debate.py`, `check_monitoring_v2.py`.
17. **Migrations non auto-appliquées** : `startup()` dans `main.py` n'exécute aucune migration — il appelle uniquement `init_pool()` et `init_redis()`. Toute nouvelle migration doit être appliquée manuellement via `docker cp` (le heredoc `psql << 'EOF'` via `docker exec` échoue silencieusement — pas d'erreur, pas de changement) :
    ```bash
    docker cp /tmp/migration.sql shared-postgres:/tmp/migration.sql
    docker exec shared-postgres psql -U admin -d db_portfolio -f /tmp/migration.sql
    ```
18. **Architecture PE/VC (sociétés non cotées)** : `tickers.company_type = 'private'` est le discriminateur principal. Les agents Python injectent `[company_type: private]\n\n` en tête de message Dust — les prompts Dust détectent ce signal et appliquent toute la logique PE/VC (marqueurs "→ Non coté :"). Tables associées : `private_company_profiles` (stage, valuation, ARR, investors, next event) + colonnes `ownership_pct_at_entry` / `current_ownership_pct` sur `portfolio_positions`. La réponse JSON du monitoring mode 2 inclut un bloc `private_valuation_update` automatiquement parsé et appliqué à `private_company_profiles` par `monitoring_v2.py`. DataService (yfinance/FMP) est ignoré pour les tickers privés.
20. **`pending_manual` dans monitoring_sessions** : statut ajouté en migration 020, distinct de `blocked_sync`. Détail + garde : `check_monitoring_v2.py` §8.
21. ⚠️ **Non couvert par check — vigilance manuelle.** **`hypotheses_reviewed[]` vs `hypothesis_reviews[]`** : `hypothesis_reviews[]` est la sortie brute de l'agent Dust (modes 2/3/4). `monitoring_v2.py` appelle `_normalize_monitoring_result()` qui fusionne ces reviews avec les hypothèses de la thèse pour produire `hypotheses_reviewed[]` — champ enrichi utilisé par la Page 5 (contient `text`, `weight`, `kpi_metric`, `kpi_unit`, `alert_threshold`, `invalidation_threshold`, `status`, `observation`). Toujours lire `hypotheses_reviewed[]` côté frontend, pas `hypothesis_reviews[]`.
22. ⚠️ **Non couvert par check — vigilance manuelle.** **Recherche knowledge (V2)** : `query_knowledge()` est **vectorielle** (`embedding <=> $vec::vector`, bge-m3 1024d). Le chemin texte ILIKE est un **repli strict** — jamais un co-classement. Mesuré sur corpus réel : fusionner les deux (RRF) **dégrade** le résultat (MRR 0.905 → 0.655), le signal lexical français étant trop faible. Ne pas « améliorer » en hybride sans re-mesurer. Les entrées à `embedding IS NULL` sont invisibles au vectoriel : elles sont rattrapées par une passe texte à quota réservé (`_RESCUE_QUOTA`), qui doit tourner **inconditionnellement** — la conditionner au budget restant la rend morte dès que le corpus dépasse `limit`.
23. ⚠️ **Non couvert par check — vigilance manuelle.** **pgvector et `atttypmod`** : la dimension y est stockée **telle quelle**, sans le `+4` (VARHDRSZ) des types natifs. Un `atttypmod - 4` réflexe lit `1020` pour un `vector(1024)`. Dans une migration, cette erreur fait échouer la garde d'idempotence et **efface tout le corpus d'embeddings** au rejeu. Comparer `format_type(atttypid, atttypmod)` à `'vector(N)'`.
24. **search-worker — le modèle ne qualifie jamais sa propre source (V2)** : `source_type` est déterminé par le **domaine** (`classify_source_type`), jamais par la déclaration de l'agent — la sur-qualification gonfle le score, la sous-qualification creuse un **faux trou de couverture**. Détail + garde : `check_search_worker.py`, `check_readiness_recompute.py`, `check_synthesis_feed.py`, `check_exit_debate.py`, `check_monitoring_v2.py`.
25. **Un échec de recherche n'est jamais un résultat vide (V2)** : `web_search` sans clé lève `SearchUnavailable` (503) plutôt qu'un `not_found` fabriqué — un worker sans recherche ne doit jamais ressembler à une recherche qui n'a rien trouvé. Même règle pour `fetch_url` (page vide/SPA). Détail + garde : `check_edgar_feed.py`, `check_financials_feed.py`, `check_valuation_feed.py`, `check_fetch_live.py`.
26. **`fetch_url` a deux chemins, et le domaine décide de ce qui vaut la peine d'être lu (V2)** : récupération directe d'abord, puis repli `SearchBackend.fetch_contents()` si l'échec est **récupérable** (401/403/429/5xx/SPA-vide) ; 404/410 = absence réelle, aucun repli. Champ `via` (`direct` | `search_backend_cache`) sur le retour. Détail + garde : `check_fetch_live.py`, `check_fetch_relevance.py`.
27. **On ne tronque pas un document, on y cherche (V2)** : `fetch_url` récupère la page ENTIÈRE puis `document_search.select_relevant()` n'en rend que les passages pertinents à la question du mandat — pas de taille de troncature défendable a priori, ça dépend du genre du document. Mode toujours déclaré (`whole`|`relevance`|`lexical`|`head`). Détail + garde : `check_provenance.py`.
28. **La provenance est vérifiée, pas déclarée (V2)** : `RetrievalLog` journalise ce que les outils ont réellement rapporté, et `_verify_provenance()` y confronte chaque `source_url` avant scoring — jamais rapportée ou simple lien → rétrogradée `llm_memory`. Corollaire : une entrée = un document (une entry citant plusieurs dépôts sous un seul `source_url` est marquée `requires_human_review`). Détail + garde : `check_synthesis_feed.py`, `check_provenance.py`.
29. **La couverture se LIT dans un index, elle ne se demande pas au modèle (V2, migration 029)** : `curator.recompute_coverage` interroge `knowledge_entries.covers` pour chaque champ requis — le LLM ne produit plus que le narratif, `fondations` est RÉÉCRIT depuis l'index (un véto sur citation laissait passer un faux creux). `champs_requis`/`tier_plancher` : le modèle peut RESSERRER, jamais desserrer. Détail + garde : `check_readiness_recompute.py` §13, `check_synthesis_feed.py` §7.

30. **Le concept XBRL se choisit par FRAÎCHEUR, jamais par convention (V2, `knowledge/edgar_feed.py`)** : un concept us-gaap peut répondre `200` avec un historique arrêté depuis 15 ans sans rien signaler — `select_concept()` retient le point le plus proche de l'ancre du bilan parmi une LISTE de concepts candidats, jamais « le premier qui répond ». Détail + garde : `check_edgar_feed.py`.

31. **Ce qui décrit UN émetteur ne vit jamais dans une constante globale (V2)** : trouvé sur un 2ᵉ ticker (MSFT) — dispenses et gabarits de synthèse rédigés pour NVIDIA s'appliquaient en silence à tout émetteur. Règle : une dispense se clef sur `ticker_id` (défaut = aucune, le champ BLOQUE) ; un descripteur de champ est un gabarit paramétré, jamais un texte nommant un acteur. Détail + garde : `check_readiness_recompute.py` §13, `check_synthesis_feed.py` §7, `check_search_worker.py`.

32. **Un plancher qu'aucun domaine ne peut atteindre est un champ infondable déguisé en lacune (V2)** : abaisser un plancher pour un champ ne sert à rien si aucun `source_type` réel ne l'atteint — le trou se bouche dans la **table de domaines**, pas par une dispense de plus. Détail + garde : `check_provenance.py` §8.

33. **Le site d'un émetteur se reconnaît PAR ÉMETTEUR, et sur deux niveaux (V2)** : application de #31 — `nvidia.com` en dur dans la table globale, Microsoft n'avait rien, donc son IR officiel tombait sous le plancher. Registre `issuer_domains_for(ticker_id)` (défaut vide) à deux niveaux : domaine+chemin IR → `company_ir_official` ; domaine hors IR → `web_search_reputable`. Une règle spécifique ne resserre jamais la règle générique au passage. Détail + garde : `check_search_worker.py` §1bis/§2bis.

34. **Les jugements sont disjoints, les faits du monde sont PARTAGÉS (V2, migration 030)** : un **jugement** (`theses`|`theses_v2`) se duplique sainement par flux ; un **fait du monde** (positions, cash, calendrier) ne se duplique jamais — colonne discriminante + CHECK d'exclusivité **par ligne**. Le partage crée une obligation de filtrage dans les DEUX sens (un LEFT JOIN sans garde peut appeler un agent sur une thèse inexistante). Détail + garde : `check_monitoring_v2.py`.

35. ⚠️ **Non couvert par check — vigilance manuelle.** **`get_db_session()` n'ouvre AUCUNE transaction** : il *acquiert* une connexion du pool et chaque `execute` part en **autocommit**. La validation V1 documentée « 4 écritures atomiques » (convention #13) **ne l'est donc pas** : une panne au milieu laisse une thèse `active` sans position, ou une position sans mouvement de trésorerie. L'atomicité doit être **explicite** — `async with conn.transaction():` — comme le fait `agents/v2/decision.py`. Corollaire : les appels réseau (FX, calendrier) se font **avant** l'ouverture de la transaction. V1 est délibérément laissée telle quelle (hors périmètre, risque de régression) : ne pas lire #13 comme une garantie.

36. **Un contrat de décision ne vaut que par ce que le corps HTTP n'expose PAS (V2, G2)** : `ValidateV2Body` n'accepte que les **acquittements** et les **faits d'exécution** — `verdict`, `position_sizing_pct`, `conditions_entree`, `hypotheses`, `valuation_range` sont **lus en base**, jamais acceptés du client (sinon les garde-fous deviennent décoratifs). Champs dérivés (`risk_matrix_acked`, `valuation_range`) jamais redemandés. Détail + garde : `check_decision_validate.py` §8 (`model_fields`).

37. **Un contrat valide un objet, JAMAIS la cohérence entre deux (V2, lot 8)** : limite structurelle de Pydantic — `Mode2QuarterlyReview` accepte parfaitement une escalade sur une hypothèse `H7` inexistante dans la thèse, contrat satisfait mais anti-churn mort. Un invariant **relationnel** se vérifie en code (`_valider_pont_hypotheses` : référentiel/exhaustivité/citations), jamais dans le schéma. Seuils figés en **lecture seule** — une revue ne peut jamais abaisser le seuil qu'elle vient de franchir. Détail + garde : `check_monitoring_v2.py` §3.

38. **Le rattrapage d'une échéance dépend de ce qu'elle commente, pas d'une règle uniforme (V2)** : dans `EventRouterV2`, seul le **mode 6** se rattrape (`scheduled_date <= today`) ; les modes calendaires restent sur une date **exacte** (rejouer un brief périmé ne sert à rien, une revue annuelle en retard est au contraire plus urgente). À `v2_auto_enabled=FALSE`, session `pending_manual` persistée avec contexte exact, jamais perdue ; un **échec** en revanche ne consomme rien. Détail + garde : `check_monitoring_v2.py` §8.

39. **L'EXEMPLE JSON d'un prompt est une pièce du contrat, et la DB est le 3ᵉ point de synchro (V2, migration 033)** : la règle #19 mord aussi à l'intérieur du prompt — un exemple JSON périmé dans `agent_prompts` fait recopier au modèle un format obsolète, ce qui peut rendre une dérivation en aval **no-op silencieuse**, invisible à tout check hors ligne (les fixtures sont déjà conformes). Tout figeage de contrat Pydantic se répercute le jour même dans l'exemple du prompt et en DB. Détail + garde : `check_fstring_sql.py`.

40. **Une pré-condition d'ÉTAT se refuse avant l'appel, pas dans le pont (V2, lot 9)** : `_verifier_etat` doit refuser AVANT toute dépense de tokens — une condition d'état vivant seulement dans le pont (après l'appel) fait payer un appel modèle complet pour apprendre ce qu'on savait déjà. Un **pont** juge la sortie du modèle (→ 422) ; un **état** dit que la question n'avait pas lieu d'être posée (→ 409), sans ligne `failed`. Détail + garde : `check_exit_debate.py`.

41. **Un abandon est facturé comme un succès — il doit être comptabilisé comme tel (V2, runner)** :
    `run_json_agent` levait un `RuntimeError` nu, donc l'appelant persistait une session `failed`
    chiffrée à **0 token / $0** et jetait le texte fautif, seule pièce permettant de diagnostiquer
    la sortie hors contrat. Un échec gratuit dans les comptes est un échec qu'on ne cherche pas à
    réduire. → `AgentOutputInvalid` (sous-classe de `RuntimeError`, pour ne casser aucun
    `except RuntimeError` existant) porte `raw_content` / `tokens_in` / `tokens_out` / `cost_usd`
    sous **exactement** les noms lus par les `_persister_echec`, et se passe donc en `run=` telle
    quelle. ⚠️ Le trou principal n'était pas la dernière tentative mais la **boucle d'outils** :
    quand la clôture de `run_tool_json_agent` échoue, `add_upstream()` doit reporter le coût des
    tours d'outils déjà payés — mesuré en test négatif à **78 % de la facture** (3 850 tokens réels
    contre 850 comptabilisés). Les types comptent autant que les noms (`int`/`int`/`float` : les
    colonnes sont INTEGER/NUMERIC et `_persister_echec` avale toute `DataError` dans un
    `except Exception`, donc une erreur de binding perdrait la trace **une seconde fois**, en
    silence). Détail + garde : `check_runner_telemetry.py` (§3 somme exacte, §6 noms **et** types,
    §7 report de la boucle) — éprouvé par test négatif.

42. **Un poste de bilan se date à un INSTANT, un flux à un EXERCICE — et un ratio se date par les
    postes qui le composent (V2, `knowledge/financials_feed.py`)** : trouvé sur RVMD, où le socle
    ne lisait que les dépôts annuels et ignorait six mois de trimestriels (trésorerie 383,7 →
    815,4 M$, convertibles 0 → 487,4 M$). Une fois l'ancre de bilan corrigée, `levier` — bâti à
    100 % de postes au 2026-06-30 — sortait toujours étiqueté « FY2025 » en titre, en texte et en
    `fiscal_period` : **tous ses nombres justes, le fait faux**, donc invisible à tout contrôle
    arithmétique et à tout contrat. Un ratio mono-ancre porte l'ancre de ses postes (`AU
    <date>`, `poste_kind='stock'`) ; un ratio **mixte** (ROIC : flux au numérateur, bilan au
    dénominateur) reste licite mais le **DÉCLARE** — `periods_mixed` / `balance_end` /
    `jours_entre_ancres` en structuré **et en toutes lettres dans le contenu**, qui est ce que
    l'agent lit. ⚠️ Ne pas porter la mention sur les ratios mono-ancre : la mettre partout la rend
    invisible là où elle compte. ⚠️ Les libellés `fp` d'EDGAR ne sont **pas** fiables (RVMD tague
    `fp=Q2` sur un point au 2026-03-31) — discriminer sur la présence/absence de `start`, jamais
    sur `fp`. Détail + garde : `check_financials_feed.py` §8, `check_edgar_feed.py` §8/§9.

43. **L'identité d'un fait est ce qu'il MESURE, et cette règle vit à un seul endroit (V2,
    `knowledge/edgar_feed.py`)** : sur un stockage append-only, la clef de supersedage décide de ce
    qui est **retiré**. Elle incluait la période, donc corriger l'ancre du bilan **ajoutait** la
    vérité sans retirer le fait périmé — deux valeurs de capitaux propres actives simultanément.
    Aucun ratio n'était faux (`extract_edgar_facts` prend la plus récente) : c'est le **corpus
    narratif lu par les agents** qui portait deux réponses. Règle : un **flux** s'identifie par
    `(metric, period_end)`, un **poste de bilan** par `metric` **seul** (borné `<= period_end`,
    pour qu'un EDGAR qui reculerait ne supersede jamais un instant plus récent) ; le supersedage
    balaie **TOUTES** les entrées courantes, pas la plus récente. `_current_fact_ids` est le
    **seul** détenteur de cette règle — `financials_feed` l'importe au lieu de la ré-implémenter
    (il l'avait ré-implémentée par tags `{financials,capex,fact}` contre `{financials,capex,edgar}`
    du socle : un mot d'écart, deux `capital_expenditure` courants pour le même exercice, invisible
    sur NVDA dont le seed portait déjà le bon tag). ⚠️ **Corollaire de méthode** : ces défauts ne se
    voient **ni dans le diff, ni dans la suite de checks** — seulement en inspectant l'état
    persisté **après déploiement**. Sur toute écriture qui remplace une vérité antérieure, la
    question n'est pas « la nouvelle valeur est-elle bonne ? » mais « **combien de lignes sont
    actives sur cette clef maintenant ?** ». Détail + garde : `check_edgar_feed.py` §10,
    `check_financials_feed.py` §8.

44. **Un ratio à dénominateur négatif n'est pas un niveau, c'est une perte — et « non calculable »
    n'est pas « absent » (V2, `knowledge/valuation_feed.py`)** : yfinance rend `pe_ntm=-35,95×` et
    `ev_ebitda=-26,23×` sur RVMD, que le feed publiait tels quels dans le corpus narratif. Un P/E
    négatif n'ordonne rien et n'est même pas monotone — une perte plus lourde le rapproche de zéro
    par le bas, donc fait paraître l'émetteur « moins cher ». Même famille que `fcf_conversion_pct`
    calculé sur deux négatifs. `_trier_multiples()` sépare **trois** états, jamais deux confondus :
    **calculé** (dénominateur > 0) · **non calculable** (≤ 0, écarté à `None` **avec son motif**) ·
    **absent** (le fournisseur ne rend rien). Confondre les deux derniers ferait lire une propriété
    de l'émetteur (il perd de l'argent) comme un trou de collecte. ⚠️ Les clefs restent **présentes
    à `None`** (une clef manquante se lirait comme un oubli du producteur), le contenu le dit **en
    toutes lettres** (#42 : c'est le texte que l'agent lit), et `fcf_yield_pct` **traverse le tri
    sans être écarté** — c'est un RENDEMENT, monotone et vrai même négatif ; uniformiser la règle
    supprimerait une information juste. Zéro multiple calculable ne crée pas un faux trou :
    l'entrée est produite et l'annonce (symétrique de #32). Détail + garde :
    `check_valuation_feed.py` §4/§6/§7.

45. **Un libellé qualifie la maille RÉELLEMENT mesurée, et un montant choisit son unité (V2,
    `knowledge/base_rate_corpus.py`)** : `base-rate-anchor` annonçait « small-cap (CA < 1 Md$) »
    pour RVMD, capitalisée 44,8 Md$. La classe est juste — le Base Rate Book raisonne en chiffre
    d'affaires — mais son libellé empruntait le vocabulaire de la capitalisation. Tous les nombres
    justes, le fait faux : famille de #42. Deux règles, aucune ne change la maille du livre :
    (a) le libellé est **composé avec la base effectivement utilisée** (le repli capitalisation
    écrivait « large-cap (CA 10-50 Md$) » sans qu'aucun CA soit connu) ; (b) quand les deux mailles
    **divergent**, l'entry le DÉCLARE — `sales_usd`, `market_cap_usd`,
    `size_bucket_par_capitalisation`, `mailles_divergentes` en structuré **et** un paragraphe ⚠ en
    clair, l'écart étant présenté comme l'information distinctive de l'émetteur, pas comme un
    défaut de classement. ⚠️ Mention portée **uniquement** en cas de divergence — la mettre partout
    la rendrait invisible là où elle compte. ⚠️ **Corollaire de format** : un montant arrondi à zéro
    n'est pas imprécis, il est **faux** — 11,58 M$ de ventes écrits « 0,0 Md$ » se lisent comme
    *aucune vente*, et c'est le chiffre même sur lequel repose la divergence déclarée. `_mds()`
    choisit son unité par ordre de grandeur, **après** l'arrondi (sinon 999 999 $ s'écrit
    « 1000,0 k$ ») ; `None` → « n/d » et un vrai zéro → « 0 $ », qui ne se confond avec aucun
    arrondi. Détail + garde : `check_base_rate_corpus.py` §7 à §10.

46. **Une règle de FORMAT recopiée dans trois producteurs n'est corrigée dans aucun (V2,
    `knowledge/units.py`)** : le correctif #45 (« un montant choisit son unité par ordre de
    grandeur ») avait été écrit dans `base_rate_corpus._mds`, et **seulement là**. `edgar_feed._md`
    et `financials_feed._md` divisaient toujours par `1e9` en dur. Sur RVMD : capex FY2025
    = 15,99 M$ (vérifié contre l'API EDGAR `companyconcept`, CIK 0001628171) publié
    « 0,02 MdUSD » côté socle et « 0,0 Md » côté ratios — un agent y lit *aucun investissement*.
    Pire, `fcf_conversion_pct` publiait « FCF -0,9 Md = cash-flow opérationnel -0,9 Md − capex
    0,0 Md » : une soustraction dont l'arithmétique **paraît juste** précisément parce que ses
    deux termes sont écrasés à la même unité — donc invisible à tout contrôle de cohérence, comme
    #42 et #45. C'est le **corollaire de méthode de #43 appliqué à un format** : la règle vit dans
    `knowledge/units.py`, les trois producteurs l'importent, aucun ne la ré-implémente.
    ⚠️ **Corollaire d'appelant** : une fois l'unité choisie par ordre de grandeur, deux termes
    d'une **même phrase** peuvent légitimement porter des paliers différents (M et Md).
    Factoriser la devise sur le dernier terme — `f"{_md(x)}{cur}"`, ce que faisaient les deux
    modules — laisserait alors deux ordres de grandeur se lire comme un seul : la devise est
    passée **à chaque appel**, et un vrai zéro s'écrit « 0 USD » (sans mantisse ni palier, sinon
    la concaténation produirait « 0USD »). Détail + garde : `check_edgar_feed.py` §11,
    `check_financials_feed.py` §9 — éprouvés par test négatif (4 FAIL chacun).

47. **Un zéro est une VALEUR mesurée, et `if x:` ne sait pas le distinguer d'une absence (V2,
    `knowledge/base_rate_corpus.py`)** : `_latest_revenue_usd()` parcourait les exercices avec
    `if rev:` — un CA légitime de `0.0` était donc sauté comme s'il n'avait pas été déposé, et la
    boucle continuait de reculer dans le temps. Sur RVMD (2023 : 11,58 M$ · 2024 : 0 · 2025 : 0),
    `base-rate-anchor` publiait « pour 11,6 M$ de ventes » — **deux exercices de retard**, dans le
    paragraphe même que #45 venait d'ajouter, et **en contradiction directe** avec l'entry EDGAR
    tier A qui dit 0 : deux réponses actives à une seule question (famille de #43). C'est #44
    transposé au filtre booléen — *calculé / non calculable / absent* sont trois états, et `0.0`
    appartient au premier. Test à faire partout où une valeur financière peut valoir zéro :
    `is not None`, jamais la véracité. ⚠️ **Un flux se date par son exercice** (#42) : la mention
    « (FY2023) » rend la péremption visible **même sans le correctif** — c'est la datation qui
    transforme un chiffre faux et muet en chiffre faux et détectable. ⚠️ **Corollaire de fond** :
    une base de ventes nulle ne retire pas l'ancre de taux de base, elle en **déclare la limite**
    (un CAGR ne se calcule pas depuis zéro — le premier dollar vendu est une croissance infinie) ;
    le zéro est une propriété **mesurée** de l'émetteur, pas un trou de collecte, et la mention
    n'est portée **qu'en cas de base nulle** (la mettre partout la rendrait invisible).
    Détail + garde : `check_base_rate_corpus.py` §11/§12 — éprouvé par test négatif (9 FAIL).
    ⚠️ La fixture du check portait 11,58 M$ en 2025, chiffres **plus favorables que la
    production** : une fixture qui embellit le réel est un check qui ne peut pas voir le défaut.

48. **La COLONNE `source_date` est un porteur de la date au même titre que le texte — et c'est le
    seul sur lequel trient les machines (V2, `knowledge/financials_feed.py`)** : #42 avait daté le
    titre, le `fiscal_period`, le contenu narratif et le `content_structured` du `levier` ; le site
    d'écriture passait quand même `source_date=facts['period_end']`, l'ancre de FLUX, identique
    pour les quatre ratios. La ligne #169 de RVMD **se contredisait elle-même** (`fiscal_period='AU
    2026-06-30'` contre `source_date=2025-12-31`) et le levier paraissait vieux de 239 jours au
    lieu de 58. Les quatre porteurs corrigés sont lus par un **agent** ; celui-ci est lu par
    l'**ancre temporelle**, le **balayage de péremption** et toute requête « la plus récente » —
    corriger l'affichage en laissant l'index faux fabrique une base qui *dit* juste et *se classe*
    faux. Détenteur unique `_spec_source_date(spec, facts)` (#46 transposé aux porteurs d'un même
    fait **à l'intérieur d'une ligne**), jamais un `if` par site de construction. ⚠️ **Trouvé en
    PROD par un outil écrit le même jour pour autre chose** (le balayage) : ni le diff ni les
    assertions hors ligne ne pouvaient le voir, les fixtures portant déjà la bonne date — corollaire
    de méthode du #43. ⚠️ **Le check doit éprouver la valeur REÇUE par `store_knowledge`**, pas le
    helper en isolation : le premier test négatif ne faisait rougir que le grep de source, un proxy
    syntaxique. Détail + garde : `check_financials_feed.py` §10 — éprouvé par test négatif (3 FAIL,
    dont la reproduction exacte du symptôme de prod).

49. **La péremption est une SECONDE horloge, et elle produit un rapport — jamais un `superseded_by`
    (V2, `knowledge/material_events.py` + `knowledge/staleness.py`)** : la porte de complétude (#29)
    compte les champs *couverts* et est structurellement **aveugle à la péremption** — sur RVMD,
    quatre entries tier A actives disaient « aucun produit approuvé pour la vente commerciale »
    après l'approbation FDA du 2026-08-26, aucune fausse (chacune fidèle à sa source et
    correctement datée), toutes périmées ; le gate aurait conclu à un socle prêt. Les dépôts
    **périodiques** (10-K/10-Q) ne datent pas le monde : un 8-K/6-K le fait. Trois règles :
    (a) le seuil est la date de l'**ÉVÉNEMENT** (`reportDate`), pas du dépôt — le monde change quand
    le fait se produit, et sur EDGAR les deux peuvent différer de plusieurs semaines ;
    (b) **trois états jamais confondus** (#25/#44) — `found` / `none` (l'émetteur n'a rien publié) /
    `unavailable` (flux injoignable) : confondre les deux derniers ferait lire une panne réseau
    comme « il ne s'est rien passé », la phrase la plus rassurante produite par la pire raison ; le
    rapport lui-même sort `indeterminable` **en le disant**, et l'absence d'ancre route le prompt
    vers la branche PRUDENTE, jamais vers le silence ;
    (c) le module **n'écrit rien** — décider qu'un fait est remplacé est un jugement sémantique,
    l'automatiser donnerait à une heuristique de dates une voix sur ce que le corpus affirme
    (desserrage refusé en #29). Route `GET /tickers/{id}/knowledge/staleness`, **toujours 200** :
    un 503 ferait disparaître le rapport, ce qui se lit « rien à signaler ». Détail + garde :
    `check_material_events.py` — ⚠️ sa §2bis utilise une fixture **construite** (deux 8-K dont
    l'ordre s'inverse selon la clef de tri) parce que le flux RVMD réel, pourtant copié fidèlement,
    donne le **même gagnant** avec les deux tris : une fixture peut être aveugle en étant *non
    discriminante*, pas seulement en étant plus favorable (#47).

50. **Un champ a TROIS propriétés indépendantes, et le standing est une propriété du COUPLE
    (source × nature) — jamais de la source seule (V2, `agents/v2/common.py: FIELD_PROFILES`)** :
    le `reliability_score` confondait *à quel point je fais confiance à cette source* et *ce fait
    décrit-il encore le monde*. Mesuré : sur un émetteur dont un produit vient d'être approuvé,
    l'information la plus fraîche du corpus est la moins bien classée (tier A moyen 0,931 sur des
    faits antérieurs · tier B+ 0,750 sur l'information du jour) et la porte prononce quand même
    `ready`. Trois causes, toutes structurelles : la porte ne lit que le `tier`, qui « NE change pas
    à la modulation » ; le score est **figé à l'écriture** (les seuls `UPDATE` du code touchent
    `superseded_by` et `embedding`), donc le corpus ne vieillit jamais ; `cross_validated` /
    `has_conflict` sont câblés de bout en bout mais **aucun appelant de production ne les passe**.
    D'où la table `FIELD_PROFILES` — **nature** (stockée : l'autorité qu'elle commande) · **plancher**
    de fiabilité · **actualité bloquante** (calculée à la LECTURE, jamais persistée : la stocker
    reproduirait la cause n°2). ⚠️ **Aucun des 19 champs n'a `evenement` pour nature dominante, et
    c'est le résultat** : un événement ne *fonde* aucun champ, il *périme* les deux autres natures.
    Si la nature suffisait à décider de la péremption, la troisième colonne n'existerait pas.
    ⚠️ Corollaires : **jamais de score composite** (trois nombres recombinés redeviennent un
    scalaire et reproduisent le défaut au premier arrondi — la porte lit un **triplet**) ; **jamais
    de promotion automatique** d'un domaine, pas même par corroboration (N sources recopiant un
    communiqué ne sont pas N sources indépendantes : la corroboration deviendrait un amplificateur
    de rumeur) ; l'actualité se mesure sur la date du **FAIT**, jamais de la publication (#42,
    `material_events` trie sur `reportDate`) ; un `motif` de profil est un **gabarit** qui ne nomme
    aucun émetteur ni juridiction (#31), sans quoi la doctrine casse au premier émetteur non
    américain. ⚠️ Trois champs sont **desserrés** B+ → B (`positionnement.moat_preuves`,
    `positionnement.position_vs_pairs`, `marche.structure_5forces`) : sur un champ
    d'*interprétation*, un dépôt réglementaire est du boilerplate juridique malgré son tier A. Ce
    desserrage **ne prend effet qu'avec le registre nominatif** (capacité 2) — sans lui il n'admet
    personne de nouveau — et tout desserrage tacite fait rougir un assert (`feedback_optional_
    schema_gate`). Détail + garde : `check_field_profiles.py` §1 (un champ retiré est nommé, pas un
    KeyError), §3 (#32 atteignabilité), §5 (desserrage déclaré), §6 (gabarit), §7 (pas de
    composite) — éprouvé par test négatif (5 cas, chacun rouge sur son assert nommé).

51. **La nature d'une ENTRY et la nature dominante d'un CHAMP sont deux vocabulaires, et le second
    ne dérive jamais le premier (V2, migration 034, `agents/v2/common.py: derive_nature`)** :
    `FIELD_PROFILES[…]["nature"]` dit ce qui doit AVOIR AUTORITÉ pour fonder un champ — c'est une
    exigence co-écrite, elle ne décrit aucune donnée. `knowledge_entries.nature` dit ce que
    l'assertion PRÉTEND ÊTRE — c'est un fait sur la ligne. Dériver la seconde de la première aurait
    trois conséquences, toutes fausses : `evenement` deviendrait **inatteignable** (aucun des 19
    champs ne l'a pour nature dominante — c'est le résultat de la capacité 0, pas un oubli) ; une
    donnée se mettrait à dire ce qu'on **attend** d'elle plutôt que ce qu'elle est ; et la
    confrontation des deux, qui est tout le travail de la porte (capacité 4), n'aurait plus lieu
    puisqu'elles coïncideraient par construction. Cas d'école en base : `valorisation.base_rate_anchor`
    est un champ d'**interprétation** (ce qui devrait le fonder est un raisonnement de classe de
    référence) alors que l'entry qui le remplit est une **fréquence empirique**, donc une `mesure` ;
    et deux entries `analysis` couvrent `produits.unit_economics`, champ de nature `mesure`, en
    restant des interprétations. ⚠️ Corollaires : `mesure` est la nature FORTE (elle donne autorité à
    la fiabilité et soustrait le fait à l'horloge matérielle) donc elle ne s'accorde **jamais par
    défaut** — entry_type inconnu, `covers` vide ou **hétérogène** retombent sur `interpretation`
    (#44 : « non qualifiable » n'est pas « mesure au rabais ») ; le `source_type` **l'emporte sur**
    l'entry_type (`llm_memory` / `agent_synthesis` ne mesurent jamais, sinon un `fact_financial`
    restitué de mémoire hériterait de l'autorité d'un dépôt) ; le modèle ne peut que **promouvoir
    vers `evenement`**, seule nature qui SOUMET l'assertion à l'horloge — toute autre proposition
    est écartée **en le disant** (garde symétrique de #29). ⚠️ La règle est un **détenteur unique**
    (#46) appelé par `store_knowledge`, seul passage obligé des 8 producteurs : aucun feed ne la
    ré-implémente, et `store_knowledge` n'accepte **pas** de paramètre `nature` (seulement
    `nature_declaree`, qui est arbitrée). Le motif de dérivation n'est **pas** persisté — la règle
    est une fonction pure de trois colonnes déjà stockées, donc rejouable ; et il n'entre pas dans
    `reliability_note`, car on ne mélange pas deux axes, fût-ce en prose (#50). ⚠️ **Aucune entry
    n'est `evenement` après backfill** et c'est déclaré dans la migration : aucun producteur n'écrit
    encore d'entry adossée à un 8-K/6-K (`material_events` signale et n'écrit rien, #49), donc le
    canal de déclaration n'a **aucun émetteur** aujourd'hui — état volontaire et nommé, à ne pas
    confondre avec le défaut de #50 (`cross_validated` câblé et jamais passé) : ici l'absence de
    déclarant rend la nature 100 % déterministe, donc plus stricte, jamais plus permissive.
    Détail + garde : `check_entry_nature.py` §1 (atteignabilité #32), §2 (les deux vocabulaires),
    §3 (unanimité de `covers`), §4 (la source l'emporte), §5 (resserrer/desserrer), §6 (détenteur
    unique), §7 (l'ÉTAT persisté, pas seulement la règle — #43) — éprouvé par test négatif (5 cas).

52. **Une source est admise pour un COUPLE (source × nature), et l'ordre `nature` PUIS `registre`
    est ce qui rend cette phrase vraie (V2, `knowledge/source_registry.py`)** : application de #50
    à un registre nominatif. Le premier câblage repliait la promotion dans `classify_source_type` —
    `endpts.com` sortait alors `web_search_reputable` **avant** que la nature soit dérivée, donc la
    condition « admise pour l'interprétation » ne s'appliquait plus jamais et la source gagnait du
    standing sur une **mesure**. Règle : `qualify()` dérive la nature depuis le `source_type`
    **générique**, et n'applique le registre **que si** ce source_type vaut encore
    `web_search_generic` (#33 : une règle spécifique ne resserre ni ne démote la générique — un
    `sec.gov` traverse `qualify` intact). Le refus est **dit** (« aucun standing sur `<nature>` »
    ajouté au motif), jamais muet. ⚠️ **Plafond ≠ qualification** : le plafond montré au modèle dans
    les résultats de recherche est une **seconde** fonction (`websearch.source_type_max`), pas une
    modification de `classify_source_type`, qui reste générique. ⚠️ **Deux sites de câblage, et le
    second est celui qui compte** : `store_knowledge` qualifie **avant** de scorer (scorer d'abord
    écrirait une ligne se contredisant elle-même, mode de panne de #48), mais c'est l'appel dans
    `worker.py` **avant le filtre `reliability_min`** qui fait que le registre admet réellement
    quelqu'un — le worker rejette sous plancher avant que `store_knowledge` soit atteint. ⚠️ **Le
    secteur est déclaré en code, pas lu en base, et c'est une MESURE qui l'a décidé** :
    `tickers.sector` est NULL sur les 17 tickers ; un registre clefé dessus n'aurait admis
    personne, silencieusement (#32 transposé à une clef de jointure). ⚠️ **L'admission reste un
    acte humain** — pas de promotion automatique, pas même par corroboration (#50). ⚠️ **Écart
    connu, nommé dans `_DESSERRAGE_NON_CABLE` — RÉSORBÉ le 2026-09-08 par la capacité 4 (#54)** :
    le desserrage B+ → B de #50 vivait dans `FIELD_PROFILES` (doctrine) tandis que la porte lisait
    une seconde table, `FIELD_PLANCHER_OVERRIDES` — une entry B admise par le registre était encore
    **refusée** au gate. La suppression de cette seconde table a fait virer §1bis au vert **de
    lui-même**, sans qu'on touche au check : la liste des écarts est désormais vide. C'est la forme
    d'assert à réutiliser — un écart déclaré dans le check du lot qui l'a créé, et qui se referme
    tout seul le jour du câblage, plutôt qu'un `TODO` que personne ne relit. Détail + garde : `check_source_registry.py` §1 (atteignabilité #32), §1bis (portée
    réelle du desserrage), §2 (**l'assert central du couple**), §3 (hors registre → 0,50), §4
    (jamais de démotion), §5 (portée), §6 (détenteur unique #46), §7 (plafond ≠ qualification), §8
    (métadonnées d'admission), §9 (gabarit, pas d'acteur nommé — #31) — éprouvé par test négatif
    (5 cas). ⚠️ **Pas de section « état persisté »**, et c'est écrit dans la docstring du check : la
    capacité n'écrit rien en base, une section SQL serait verte sur zéro ligne (#47/#49).

53. **L'actualité est une propriété de la RELATION entre un fait et l'ancre du moment — donc elle se
    calcule à la LECTURE, et la stocker serait littéralement la cause n°2 du diagnostic (V2,
    `knowledge/actualite.py`)** : troisième axe de la révision #50, et le seul qui ne soit pas une
    colonne. La fiabilité est une propriété de la **source**, la nature une propriété de
    l'**assertion** (migration 034) : toutes deux sont des faits sur la ligne, elles se stockent.
    L'actualité, non — « ce fait décrit-il encore le monde ? » n'a de réponse que face à une ancre
    matérielle qui bouge. La persister la figerait, et un corpus dont le score est arrêté à
    l'écriture ne vieillit jamais, donc **il ne peut pas signaler qu'il a vieilli**. D'où la forme du
    module : des fonctions **pures**, sans IO, rejouées à chaque lecture. Le test d'acceptation est
    exactement cette phrase rendue exécutable — la même entry, **inchangée en base**, passe de
    `courante` à `perimee` à l'arrivée d'un 8-K postérieur, **sans qu'aucun `UPDATE` soit émis**.
    Trois états jamais confondus (#25/#44) : `courante` (daté à/après l'ancre : il a pu en tenir
    compte) · `perimee` (strictement antérieur — **périmé n'est pas faux**, le fait reste exact à sa
    date) · `indeterminable` (on ne SAIT pas, deux causes cumulables et chacune **nommée** dans le
    motif : pas de `source_date`, ou flux injoignable). ⚠️ `indeterminable` **n'est pas** `courante`
    — les confondre ferait lire une panne réseau « rien n'a changé », la phrase la plus rassurante
    produite par la pire des raisons (#49) ; et `none` (l'émetteur n'a rien publié) reste un état
    **connu**, distinct de la panne. ⚠️ Le seuil est le `reportDate`, jamais le `filingDate` : sur
    EDGAR les deux peuvent différer de semaines, et le cas **discriminant** est un fait daté *entre*
    les deux — seul intervalle où les deux règles divergent, donc le seul qui prouve quoi que ce
    soit. ⚠️ **Détenteur unique (#46)** : la comparaison vivait déjà en clair dans
    `staleness.balayage_peremption` ; `staleness` **traduit** désormais l'axe vers le vocabulaire de
    son rapport (`CLASSE_RAPPORT`, traduction explicite et non devinée) au lieu d'en tenir un
    jumeau. ⚠️ **La capacité 4 n'est pas anticipée** : l'axe ignore `FIELD_PROFILES` et
    `actualite_bloquante` — confronter l'état au profil du champ est le travail de la porte, et le
    faire ici perturberait la ligne de base que son test central doit mesurer **avant** son lot
    (`feedback_ligne_de_base_est_une_mesure`). Un assert le garde activement.
    **F15, trouvé à coût nul et fermé par construction** : tant que la partition vivait dans
    `staleness`, la branche « aucun événement matériel » évaluait **deux prédicats indépendants** et
    rangeait l'entry non datée dans `posterieures` **et** dans `non_datees` — trois classes
    totalisant 4 pour 3 entries actives, et une entry de date **inconnue** comptée parmi les
    fraîches, c'est-à-dire exactement ce que la docstring du module interdisait. Invisible au diff
    comme à la suite de checks ; sorti en **exécutant le producteur déterministe et en lisant sa
    sortie en texte** (`feedback_frontiere_gratuite_avant_depense_modele`). Fermé non par un
    correctif mais par la forme : un état unique par entry, une table de traduction, donc
    exactement une classe. Détail + garde : `check_actualite.py` §1 (atteignabilité #32), **§2
    (l'acceptation)**, §3, §4, §5, §6 (le cas « entre »), §7 (détenteur unique), §8 (jamais
    persisté), **§9 (F15, où le défaut est d'abord REPRODUIT avant d'être montré fermé — #37)**,
    §10 — éprouvé par test négatif (5 cas, chacun rouge sur son assert nommé, script atteignant son
    bilan à chaque fois). ⚠️ Deux enseignements de méthode y sont **câblés**, pas seulement notés :
    les filets `axe()` / `_balayage()` transforment une exception du module en **FAIL nommé**, sans
    quoi le premier cas négatif tuait le script avant son bilan (2ᵉ des trois faux verts) ; et le
    grep de §8/§10 **retire la docstring** du module avant de chercher, faute de quoi chaque
    interdit *énoncé* se lit comme sa propre violation — 4 FAIL sur du code parfaitement conforme à
    la première exécution.

54. **La complétude a TROIS états, parce qu'elle a deux causes d'échec et donc deux remèdes — et un
    état calculé que personne ne lit n'est pas un état (V2, `agents/v2/curator.py`)** : la porte
    consomme le triplet de #50 sans jamais le recombiner en scalaire. `couvert` (des entries au
    plancher, dont au moins une `courante`) · `couvert_perime` (des entries au plancher, aucune
    `courante`) · `non_couvert` (rien au plancher). `champs_perimes` est un **sous-ensemble** de
    `champs_non_fondables` : il s'en **retranche**, il ne s'y ajoute pas, et le contrat interdit
    qu'un champ y figure en même temps que dans `fondations` — pas de fondation de façade. De là
    `GapItem.remede` ∈ {`collecte`, `rafraichissement`} et `cause_non_ready` ∈ {`peremption`,
    `lacune`, `mixte`, `None`}, **dérivée** de la coverage et revérifiée par le validateur : le
    modèle ne raconte pas pourquoi son dossier est bloqué. ⚠️ **C'est le profil qui périme, pas
    l'âge** : seuls les champs `actualite_bloquante: True` basculent, la MÊME entry sous la MÊME
    ancre laissant intact un champ non bloquant — un prix se périme, un `moat` non. ⚠️
    `indeterminable` fait tomber le champ comme `perimee`, mais son motif nomme la **vraie** cause
    (non datable, ou flux injoignable) : les confondre ferait chercher une source plus **récente**
    là où il faut une source **datable** (#53). ⚠️ **Un 8-K de routine ne périme personne** —
    `ancre_substantielle` écarte les dépôts dont tous les items sont formels (9.01), mais garde les
    dépôts **sans item** : « sans item » n'est pas « sans substance » (un 6-K). ⚠️ **Le point de
    lecture fait partie de la capacité** : les trois états ont vécu une journée corrects en Python
    et invisibles à l'écran, `/v2/tickers/[id]/readiness` les rendant tous du même amber « lacune
    déclarée » et les `GapItem` en `JSON.stringify` — un `remede` présent dans un blob JSON n'est
    pas un remède lu (`feedback_controle_au_point_de_lecture`). Et l'écran corrigé **servait encore
    le faux vert** : le `GET /tickers/{id}/curator/readiness` renvoyait la ligne stockée telle
    quelle. Un rapport se persiste, mais son verdict dépend de l'actualité, qui ne se persiste pas
    (#53) — le stock ne pouvait donc pas le porter. **Le GET rejoue donc la moitié déterministe**
    (`_apply_deterministic_overrides`, la fonction de production) sur une `deepcopy` du rapport :
    aucun modèle, **aucune écriture** (persister refigerait ce qu'on mesure, cause n°2 du #50), et
    un bloc `reevaluation` (verdict persisté vs recalculé, cause, statut et libellé de l'ancre) que
    l'écran affiche en distinguant « périmé » de « on n'a pas pu vérifier » (#49). Le coût — un
    appel EDGAR par lecture — est amorti par un cache TTL 1 h au **seul** point de sortie réseau
    (`_submissions`), qui mémorise la **réponse brute** : y mettre un état d'actualité la rendrait
    persistante à l'échelle du TTL, et y mettre un **échec** serait pire — un `{}` mémorisé se parse
    en « aucun événement matériel », donc ancre `none`, donc `ready` rendu une heure durant sur tous
    les émetteurs. La mise en cache est pour cela la **dernière instruction nominale**, et
    `check_material_events.py` §13/§14 le tient par découpe de la source (test négatif 2/2).
    ⚠️ **Le prompt DB n'a PAS eu besoin
    de migration, et c'est une mesure** : la doctrine de péremption vit dans le message de tâche
    (code), et tous les champs concernés sont écrasés par le Python — le vérifier a évité une
    migration 035 de confort (`feedback_decision_figee_a_remesurer`).
    **Une synthèse hérite de l'actualité de ses sources, et la CHAÎNE est fermée aux trois maillons**
    (arbitrage utilisateur du 2026-09-08) : une entry `agent_synthesis` n'a pas de date propre, donc
    `date_effective()` lui donne celle de la **plus ancienne** entry qu'elle cite. Prendre la plus
    récente rajeunirait du contenu périmé — un blanchiment de péremption. La confiance faite à
    l'agent était **conditionnée** à ce que la consigne de fidélité soit réellement dans son prompt :
    elle l'est (`_SYNTHESIS_SYSTEM_PROMPT`, « STRICTEMENT à partir de ce corpus », chaque `claim`
    citant ses `cited_entry_ids`), et elle est en plus **vérifiée en Python** — `validate_grounding`
    rejette la synthèse qui cite hors du corpus citable, le grounding est vérifié et non déclaré
    (#24/#28). Ce prompt vit dans le **code**, pas dans `agent_prompts` : là non plus, pas de
    migration. On ne fait donc pas confiance à l'agent sur parole, on hérite d'une date qu'un
    contrôle exécutable garantit adossée à des entries réelles. Détail + garde :
    `check_readiness_recompute.py` §15-19 (131 assertions, test négatif 6/6) et **l'acceptation sur
    corpus réel** `tools/acceptation_capacite4.py` (`bash tools/acceptation_gate.sh`, 13/0), qui
    rejoue `_apply_deterministic_overrides` — la fonction de production, jamais une seconde porte —
    sur les `report_json` **persistés** : NVDA et MSFT tombent de `ready, 0 gap` à
    `not_ready (peremption)`, 9 champs nommés chacun, **aucun en collecte**. ⚠️ **Ne pas jouer ces
    outils dans `portfolio-backend`** : il porte le code déployé, qui peut être antérieur à la
    capacité vérifiée.
    **Ce que la capacité a révélé en passant, et qui vaut au-delà d'elle** : `curator` tenait une
    seconde table de planchers (`FIELD_PLANCHER_OVERRIDES`) doublant `FIELD_PROFILES`. Deux tables
    **d'accord** restent deux tables (#46) : c'est la seconde qui empêchait le desserrage de #50
    d'atteindre la porte, et surtout qui rendait **circulaire** l'assert de `check_field_profiles.py`
    §5 écrit précisément pour attraper les desserrages tacites — le champ abaissé s'y comparait à sa
    propre valeur abaissée, donc « ne desserre pas ». Sa suppression a fait apparaître un desserrage
    B+ → B non déclaré, invisible depuis trois jours à l'assert censé le voir. La référence d'un
    contrôle ne doit pas pouvoir être bougée par le fichier qu'il contrôle : §5 se compare désormais
    au socle `MVDD_SPEC`. Corollaire mesuré au passage : `_DESSERRAGE_NON_CABLE` de
    `check_source_registry.py` §1bis **a viré au vert de lui-même** le jour du câblage — un écart
    connu qui se referme sans qu'on y touche est le signe qu'il était écrit au bon endroit.

55. **Une règle juste dans le PRODUCTEUR est aveugle pour un LECTEUR tant que son discriminant n'est
    pas dans la ligne (V2, migration 035 — F16)** : #43 dit que l'identité d'un fait est ce qu'il
    mesure, et que la clef dépend du type de poste — `(metric, period_end)` pour un flux, `metric`
    seul pour un bilan. `_current_fact_ids` applique cette règle correctement **parce qu'il tient le
    discriminant de la spec du producteur, qui le connaît**. Un lecteur du corpus, lui, n'a que la
    ligne : `content_structured.poste_kind` était absent de **tout le socle NVDA et MSFT** (écrit
    avant F4), soit **19 des 43 faits financiers courants**. Toute garantie du type « une seule
    vérité chiffrée à un instant donné » y était donc **silencieusement aveugle sur deux émetteurs
    sur trois** — et une garantie aveugle est pire qu'une garantie absente, parce qu'elle rassure.
    C'est le mode de panne de **#48 transposé** : là, la date était juste dans quatre porteurs et
    fausse dans la colonne sur laquelle trient les machines ; ici, la règle est juste dans le code et
    son porteur est absent de la donnée. **Question à poser sur toute règle qui dépend d'un
    discriminant : ce discriminant est-il DANS la ligne, ou seulement dans la tête du producteur ?**
    ⚠️ **Le défaut a été trouvé par un FAUX ROUGE que je fabriquais moi-même** : le premier
    `mesure_conflits_capacite5.py` écrivait `flow = cs.get("poste_kind") == "flow"`, coerçant
    l'**absence** en `stock`, et sortait deux collisions imaginaires sur NVDA (trois exercices de CA
    légitimes lus comme trois réponses à une même question). Un rouge fabriqué coûte aussi cher qu'un
    vert fabriqué — mais celui-ci, en cherchant *pourquoi* il rougissait, a fait apparaître le vrai
    défaut sous lui. L'indécidable est un **troisième état** (#44/#53), compté à part et **nommé**,
    jamais un repli sur l'un des deux autres. ⚠️ Corollaire de jumeau (#46) : `financials_feed`
    tenait un `_STOCK_METRICS_LEGACY = {stockholders_equity, total_assets, cash_and_lt_debt}` recopié
    à la main depuis `POSTES[].flow`. Il était **d'accord** avec son modèle — ce qui ne le rend pas
    moins dangereux : il aurait divergé au premier poste de bilan ajouté à `POSTES`, en silence, en
    datant un stock sur l'ancre de flux (#42). Supprimé ; le repli interroge le détenteur unique.
    Détail + garde : `check_edgar_feed.py` **§12** (le jumeau absent — grep **dépouillé des
    docstrings**, sans quoi il lit son propre interdit dans la docstring qui l'énonce
    (`feedback_grep_interdit_lit_sa_propre_enonciation`) — l'assert **positif** que `POSTES` est bien
    consulté, et le comportement poste par poste) et **§12bis** (l'ÉTAT persisté, qui est l'autre
    moitié du travail : aucun fait illisible, aucune ligne contredisant `POSTES`, aucun poste de
    bilan à deux faits courants). ⚠️ **ABSENT n'est pas CONTRADICTOIRE**, et c'est le test négatif
    qui l'a montré : retirer un `poste_kind` faisait aussi rougir l'assert « contredit POSTES » avec
    un motif `→ None`, qui envoie chercher une divergence producteur/table là où il n'y a qu'un
    backfill à rejouer. Deux causes, deux remèdes, deux asserts (#54 transposé aux garde-fous).
    Éprouvé par test négatif **6/6**, chacun rouge sur un assert nommé, dont : pré-requis
    `CHECK_DB_URL` absent → **exit 1**, jamais un saut de section ; fixture rétrécie 50 → 33 lignes →
    rouge (sans quoi « aucun fait illisible » serait vrai sur zéro ligne) ; et le jumeau réintroduit
    dans le **code** rouge, tandis que le même token laissé dans la seule **docstring** reste vert.
    ⚠️ La fixture du test négatif est une base scratch **copiée du réel** (`COPY` des 84
    `fact_financial` de prod), jamais écrite à la main : elle rend 100 ok / 0 FAIL avant mutation, ce
    qui prouve qu'elle est fidèle **et** discriminante (#47, `feedback_fixture_copiee_du_reel`) — et
    aucune ligne de production n'a été touchée pour la produire.

56. **Un garde-fou écrit en `grep` de token se trompe DANS LES DEUX SENS, et le sens « faux vert »
    est le plus coûteux (V3, lot 1)** : #55 note déjà le faux ROUGE — un grep d'interdit lit sa
    propre énonciation, le token étant dans la docstring qui l'interdit. Le lot 1 a rencontré le
    **symétrique**, plus discret. La garde « `tools/acceptation_frameworks.py` importe bien
    `COLONNES_DENORMALISEES` » était écrite `"COLONNES_DENORMALISEES" in source`. Le test négatif a
    **retiré l'import** : la garde est restée **VERTE**, parce que le nom survit dans le commentaire
    qui l'explique et dans le `_COLONNE_DE` qui l'inverse. Un grep de *présence* est satisfait par la
    prose ; un grep d'*absence* est mis en défaut par elle. **Les deux échouent pour la même raison :
    le texte d'un fichier n'est pas sa structure.** Remèdes, un par sens : pour l'absence,
    **dépouiller** (commentaires + docstrings retirés par `tokenize`, jamais un `split('\"\"\"')` qui
    ne coupe que la docstring de module — la 1ʳᵉ version rougissait sur `etat_actualite`, cité dans
    la docstring de `FondationServie` qui dit précisément que l'axe vit ailleurs), puis asserter
    l'interdit **en positif** (« la prose NOMME le détenteur »). Pour la présence, asserter la
    **structure** : `ast.walk` + `ImportFrom`, qu'aucun commentaire ne peut satisfaire. ⚠️ **Ce
    défaut n'était pas trouvable en lisant le check** — il n'est apparu que parce que la mutation
    « retirer l'import » a été jouée. Un critère qu'aucune mutation n'atteint n'est pas éprouvé,
    **même vert** : c'est aussi pourquoi `negatif_framework_contract.sh` copie les documents figés en
    plus du backend, sans quoi la bijection champ ↔ pixel (§9) n'aurait jamais pu rougir.
    ⚠️ Corollaire sur le test négatif lui-même : un cas négatif doit nommer **la règle** qui a rougi,
    pas se contenter d'un refus. Les premières fixtures de `check_framework_contract` passaient au
    vert en étant rejetées par un `Field required` sur un champ oublié — jamais par l'invariant visé
    (4ᵉ faux vert). D'où `rejete(label, fn, motif)` : un refus prononcé par une **autre** règle est un
    FAIL. Même exigence côté harnais : la mutation `[E]` visait une entry tier C, dont le rang faisait
    rougir le contrôle **[D]** avant que **[E]** ne soit atteint — le contrôle passait pour gardé sans
    avoir jamais tourné. Une fixture qui déclenche deux contrôles ne dit pas lequel discrimine.
    Détail : `checks/check_framework_contract.py` §6/§7/§9 et `checks/negatif_framework_contract.sh`
    (**20 mutations, 20 détectées**, chacune rouge sur son assert nommé et atteignant son bilan).

57. **Re-vocabulariser une rigidité ne la retire pas : elle se déplace avec son nouveau nom (V3,
    audit du 2026-09-10)** — `covers TEXT[]` sur `knowledge_entries` énumérait 19 chemins MVDD ; le
    correctif écrit la veille remplaçait ce vocabulaire par `question_id.ingredient_id`. **Même
    maladie, vocabulaire neuf** : une colonne du corpus qui nomme des concepts appartenant à une
    méthodologie signifie qu'**en changer invalide le corpus**. Le diagnostic « c'est le VOCABULAIRE
    qui est mauvais, pas le mécanisme » était le piège : il rend le remède plausible et laisse le
    défaut en place. Le bon discriminant n'est pas *quels mots* la colonne contient, c'est **de quoi
    la valeur est une propriété** — et la réponse est déjà dans #50/#53 : la couverture est une
    propriété de la **RELATION** entry ↔ question, exactement comme l'actualité est une propriété de
    la relation fait ↔ ancre. Un axe relationnel ne se stocke pas sur l'un des deux termes. D'où
    `question_coverage(framework_id, framework_version, question_id, ingredient_id, entry_id)` :
    l'entry redevient sans vocabulaire, une FK réelle devient possible sur `entry_id`, retirer un
    framework = supprimer ses lignes de lien, et « aucune couverture » cesse d'être un cas
    particulier pour devenir le défaut. ⚠️ **La version n'est pas décorative** : sans elle, réécrire
    l'énoncé d'une question rend rétroactivement « couvertes » des entries collectées pour une autre
    — le mode de panne de `feedback_controle_au_point_de_lecture`. ⚠️ Corollaire de méthode : ce
    défaut a été trouvé en auditant **son propre correctif de la veille** contre un principe énoncé
    à voix haute (« la base accepte n'importe quel framework »). Un principe qu'on n'a pas confronté
    au diff qu'on vient d'écrire ne garde rien.

58. **Ce qu'on collecte se dérive de ce qu'on demande, jamais l'inverse — et l'ordre du COÛT n'est
    pas l'ordre de l'AUTORITÉ (V3, audit du 2026-09-10)** : `edgar_feed.POSTES` est une liste de
    **8** métriques écrites à la main, et le flux gravait `feeds déterministes → frameworks lancés`.
    Mesuré : ces 8 postes servent **4** des **33** ingrédients essentiels des 13 questions, **3** ne
    répondent à aucune, et les **12** ingrédients des questions `mo_*` n'ont aucune source **sans que
    rien ne le dise**. La collecte précédait la question. ⚠️ Le piège en corrigeant : croire que
    `feedback_frontiere_gratuite_avant_depense_modele` (« le déterministe gratuit d'abord ») impose
    cet ordre — **il n'impose que l'ordre du coût**. Un **traducteur** peut passer devant sans rien
    dépenser de plus, parce qu'il ne collecte pas : il **planifie**. D'où la chaîne à deux agents
    (spec §3.6) : traducteur (questions → plan par ticker : métrique, source, **ancre**) puis
    collecteur (une ligne de plan → EDGAR / web / autre). ⚠️ Deux agents et non un, parce qu'une
    question sans réponse doit rester diagnosticable : « mauvais plan ou mauvaise collecte ? » n'a de
    sens que si le **plan est persisté**. ⚠️ Le collecteur **ne connaît pas la question** : c'est ce
    qui rend #57 vrai par construction du flux, et c'est aussi ce qui fait de la couverture un
    **sous-produit déterministe du dispatch** plutôt qu'une prétention de modèle. ⚠️ Un ingrédient
    que nulle source ne produit sort en **mandat nommé**, jamais en rien — trois états, pas deux
    (#44/#54) ; un plan qui **omet** un ingrédient essentiel est refusé.

59. **La valeur inégale d'une même source selon l'émetteur est de l'ACTUALITÉ, pas de la fiabilité
    (V3, 2026-09-10)** — « le 10-K de RVMD vaut moins que celui de MSFT » est vrai et le remède
    naturel est faux : dégrader le tier de la source aurait inscrit une propriété d'**émetteur** dans
    un axe de **source** (#50), et l'aurait figée hors de portée du recalcul (#53). Ce qui diffère
    n'est pas la fiabilité du document, c'est **l'ancre** : RVMD a des actualités récentes qui la
    déplacent, donc le même document est plus **périmé** relativement à elle. Le traducteur **nomme
    l'ancre** par ingrédient ; l'actualité reste calculée à la lecture. ⚠️ Corollaire : ni le
    traducteur ni le curateur n'ont de levier sur `plancher_tier` / `nature_attendue` / `essentiel`.
    `curator.py` autorise aujourd'hui le modèle à **RESSERRER** `champs_requis` / `tier_plancher`
    (commenté « le DERNIER levier du modèle sur le verdict ») — à retirer : un resserrement
    discrétionnaire est **une question posée par le modèle**, pas par le framework.

60. **Un exécuteur AVEUGLE route sur du texte libre, et une métrique qui CONTIENT le nom d'un poste
    peut en être une dérivée (V3, lot 2c — `agents/v2/collecte_executor.py`)** : l'exécuteur réel du
    collecteur ne voit qu'une `LigneAveugle` (métrique, source, ancre — jamais la question, #58). Il
    route sur la `source_pressentie` : dépôt réglementaire (10-K/10-Q/…) **ET** métrique = l'un des 8
    `POSTES` du socle → EDGAR (déterministe, tier A) ; tout le reste → search-worker (web). Le piège
    est la correspondance métrique→poste : mesurée sur le plan RÉEL NVDA, **5 des 6 lignes routées
    EDGAR étaient des dérivées** qui ne faisaient que *contenir* un alias de poste — « Total assets −
    cash − … » (capital employé), « croissance du CA », « maintenance capex », « reconciliation
    GAAP/non-GAAP ». Les lier au nombre brut est la corruption de #43 (« tous les nombres justes, le
    fait faux »). Règle : `poste_pour_metrique` est CONSERVATEUR — des marqueurs de dérivation
    (opérateurs `−`/`/` par substring ; mots `ratio`/`croissance`/`maintenance`/`reconciliation`/… à
    la **frontière de mot**, sinon `ratio` matche « opé**ratio**nnel ») forcent `None`→web. Les deux
    modes d'erreur ne sont pas symétriques : **une manque (niveau brut parti au web) est sûre, un faux
    match EDGAR est une corruption silencieuse** — au moindre doute, `None`. ⚠️ Ce défaut a été trouvé
    **avant toute écriture** en lisant le plan traduit en TEXTE (`--plan-only`, ~$0.0008), exactement
    `feedback_frontiere_gratuite_avant_depense_modele`. ⚠️ **Trois états, jamais un silence (#25)** :
    une collecte qui ne rend rien est un `echec` motivé → mandat `echec_collecte` ; un `entry_type`
    mal deviné fait REJETER l'entry par le worker (mauvais type = autre question) → `echec` → mandat,
    **jamais une donnée hors mandat**. ⚠️ `aiguiller_plan` est laissé **intact** (pur, sync, sans IO,
    #détenteur-unique de la logique d'aiguillage) : l'exécuteur réel pré-exécute chaque ligne aveugle
    DISTINCTE (une passe async, réseau) puis lui injecte un **lookup sync** — toute l'IO vit dans
    `collecte_executor`, la logique éprouvée hors réseau ne bouge pas. ⚠️ Le collecteur **ne juge pas
    la valeur d'une source** (#59) : la requête web part avec `reliability_min=0.40` (permissif) et
    **aucun `field_path`** (qui ré-ancrerait la question) ; la suffisance est jugée plus tard par le
    manager. Détail + garde : `check_collecte_executor.py` (30 assertions, négatif **6/6**, chaque
    mutation rouge sur son assert nommé dont les 5 faux matchs réels).

61. **Un producteur qui collecte « tout » avant la question est un socle data-first ; le rendre
    plan-dérivé en fait un CATALOGUE de recettes, et ça TUE le check-plancher qui le gardait (V3, lot
    2c maillon 5)** : `edgar_feed.POSTES` était une liste de 8 postes que `run_edgar_feed` collectait
    EN BLOC, avant toute question (écart V1). Le maillon 5 le retourne : `POSTES` reste le **détenteur
    unique** des recettes XBRL (flux/bilan, concepts candidats), mais un poste ne se collecte QUE si un
    plan réclame sa métrique — `run_edgar_feed(..., metrics=…)`, câblé par `collecte_executor`
    (`postes_edgar_du_plan` = union des postes des lignes traduites routées EDGAR, via le détenteur
    unique `router_source`+`poste_pour_metrique`, jamais une 2ᵉ liste — #46). L'ancre
    (`stockholders_equity`) est toujours résolue pour dater les autres, mais n'entre au corpus que si
    le plan la réclame. `metrics=None` = tout le catalogue, réservé à l'amorçage MANUEL (endpoint
    `edgar-refresh`, `rejeu_producteurs.py`), hors du chemin nominal. ⚠️ **`check_edgar_feed §12bis`
    (état persisté du socle, dont le plancher `≥ 50 lignes`) est MORT avec ce maillon** : il n'y a plus
    de socle de taille garantie — le recalibrer (46) ou rejouer EDGAR pour le verdir serait le
    gonflage que `feedback_fixture_pollue_le_reel` proscrit. Ses garanties d'IDENTITÉ #43/F16 ne sont
    pas perdues : elles vivent HORS LIGNE, au point d'écriture — §3 (`build_edgar_entries` pose
    toujours `poste_kind`), §10 (supersedage de TOUTES les entrées courantes d'un poste de bilan, sur
    `_FakeConn`), §12 (la règle dans `POSTES`, un seul détenteur). `check_edgar_feed` ne requiert donc
    plus `CHECK_DB_URL`. Le proxy `PLANCHERS[0]` de `rejeu_producteurs.py` (faux vert : il comptait
    `edgar_official` toutes métriques ≈ 68, pas les 8 postes que §12bis lisait = 46) est retiré avec
    §12bis. **Corollaire** : sur toute règle qui dépend d'un discriminant venu du plan, se demander « ce
    producteur collecte-t-il ce que le plan demande, ou tout ce qu'il SAIT faire ? ». Détail + garde :
    `check_edgar_feed.py §3` (build ne bâtit que le sous-ensemble réclamé), `check_collecte_executor.py
    §5bis` (`postes_edgar_du_plan` exclut dérivées/marché/inobtenable et le cas discriminant du routing
    — poste depuis un communiqué → web) — éprouvés par mutation, chacun rouge sur son assert nommé.

62. **Un levier du modèle sur l'exigence est une question posée par le MODÈLE, pas par le framework
    (V3, lot 2c maillon 5, écart V2)** : `curator._exigences` laissait l'agent RESSERRER
    `champs_requis` / `tier_plancher` (« le DERNIER levier du modèle sur le verdict » — union des
    champs, plus strict des planchers). Sous le principe 1 (« c'est le framework qui dicte les
    questions »), même un resserrement est une question que le modèle s'autorise à poser : le
    traducteur dit *où chercher*, jamais *combien de preuve suffit* (spec §3.6/§11). `_exigences(dim)`
    lit désormais `MVDD_SPEC` TELLE QUELLE, ignore la proposition du modèle ; le prompt le dit («
    TELS QUELS … toute valeur que tu proposerais serait ignorée »). Le rapport MONTRE l'exigence du
    cadre appliquée, jamais celle que le modèle aurait souhaitée. ⚠️ Testé au **point de lecture** (le
    rapport après `recompute_coverage`), là où le levier vivait : une dimension où le modèle a inventé
    un champ + baissé le plancher rend exactement `MVDD_SPEC`. Détail + garde :
    `check_readiness_recompute.py §8` — éprouvé par mutation (le modèle regagne le levier → 3 asserts
    rouges, chacun sur son nom).

63. **Une exigence que le modèle ne peut NI VOIR NI SATISFAIRE se refuse AVANT la dépense — sinon le
    pont impute à l'agent un corpus qui ne pouvait pas fonder, et la question meurt en silence (V3,
    lot 3 maillon 1, `agents/v2/analyste.py`)** : #59 interdit au modèle tout levier sur
    `plancher_tier` / `nature_attendue` — donc il ne les voit pas. Mais trois exigences par question
    étaient tenues à **deux moments différents** : le plancher, structurellement (`corpus_citable`
    n'expose rien en dessous) ; `nature_attendue` et l'interaction plancher × règle du cran,
    **seulement dans le pont, après l'appel**. Un modèle qui ne peut ni voir ni deviner une exigence
    ne peut pas la satisfaire : ses réponses sortaient en `refus`, c'est-à-dire en **panne d'agent**,
    statut qui par construction ne produit **aucun mandat de collecte**. C'est l'erreur **symétrique**
    de celle que tout le module interdit — là où l'on protège contre le blanchiment d'une panne de
    modèle en « manque de données », le corpus réel produisait l'inverse : imputer à l'agent un corpus
    muet, ce qui **condamne la question au silence définitif** (pas de mandat ⇒ pas de collecte ⇒ pas
    de réponse au tour suivant). Mesuré contre le vrai modèle : **3 questions sur 14**.
    **Règle** : ce que le pont refusera se calcule AVANT (#40) et se publie au modèle comme un
    **vocabulaire FERMÉ**, de la même forme que ceux qu'il connaît déjà (`statuts_admis` ≡
    `sens_admis`) — dire *ce qui reste ouvert* n'est pas montrer *combien de preuve suffit*, donc #59
    tient toujours. Sortir de ce vocabulaire est une faute d'agent **nommée ici**, jamais laissée au
    pont, qui dirait « rang sous le plancher » là où la cause est « statut non ouvert » : **deux
    causes, deux motifs** (#54). Quand plus rien n'est ouvert, la question sort en `non_fondable`
    **sans aucun appel** — et le nombre d'appels modèle EST la mesure du check.
    ⚠️ **Le calcul APPELLE les détenteurs de règles, il ne les recopie jamais** (#46) — asserté en
    `ast` (un `Call` réel, et aucun tier en dur), jamais en grep : `code_seul` est inutilisable ici,
    il retire TOUTES les chaînes, donc un tier recopié y devient invisible (faux vert), et un grep
    d'interdit rougirait sur la docstring qui l'explique (faux rouge, #56).
    ⚠️ **Le dry-run GRATUIT montre la CAUSE là où le passage payant ne montre que des CAS** : le
    passage réel rendait 3 refus sur 14 ; `--admissibilite` (aucun appel) a montré que `approxime`
    était fermé sur **les 6 questions à plancher `A`**, par arithmétique — le corpus est plafonné au
    plancher et la règle du cran dégrade toujours d'un rang, donc la meilleure reconstruction y vaut
    `A-`, toujours dessous. Tout le bloc `Approximation` était inatteignable. Exécuter le producteur
    déterministe et **lire sa sortie en texte** avant de payer
    (`feedback_frontiere_gratuite_avant_depense_modele`).
    ⚠️ **Une garde que rien ne peut faire rougir est un doublon, pas une garde** : le test négatif a
    montré que désarmer l'ancienne garde « corpus vide » de `contexte_analyste` laissait le check
    VERT — la porte des statuts la **subsume** (sans entry citable, aucune nature n'est portée et le
    cran ne se calcule pas). Deux gardes d'accord restent deux gardes (#46) → détenteur unique
    `aucune_reponse_possible`, lu aux deux sites, l'ancienne retirée. **C'est la mutation qui l'a
    trouvé, pas la relecture.**
    ⚠️ **5ᵉ faux vert, inédit et à ajouter à la liste** : un assert écrit en `all(...)` sur une liste
    **VIDE** est vert sur rien. Exiger la cardinalité (`len(x) == 3`) dans chaque assert qui dépend
    d'une sélection. (Les quatre autres : fixture non discriminante · script mort avant ses asserts ·
    assert à côté du point de lecture · assert écrit depuis sa propre constante.)
    ⚠️ **Corollaire de harnais** : `negatif_analyste.sh` ne convertissait `\n` que dans le
    REMPLAÇANT, pas dans le motif — deux gardes portant la **même ligne** (les deux sites d'appel)
    étaient **inatteignables par mutation**, donc non éprouvées *même vertes* (#56). Motifs
    multi-lignes désormais acceptés : chaque site s'adresse par la ligne qui le précède.
    Détail + garde : `check_analyste.py` **§8** (81 assertions au total),
    `negatif_analyste.sh` **31 mutations / 0 échec**, et l'**acceptation contre le vrai modèle**
    `tools/acceptation_analyste.{py,sh}` (**6/0, zéro refus**, NVDA + RVMD, ~$0.005) — qui ne
    persiste rien et **ne doit jamais tourner dans `portfolio-backend`** (il porte le code déployé).
    ✅ **Doctrine tranchée par l'utilisateur le 2026-09-13** : la fermeture d'`approxime` sur les
    questions à plancher `A` est **voulue, pas un effet de bord à relâcher**. Une question qui exige
    un ancrage tier `A` n'accepte **pas** une reconstruction : l'approximation reste réservée aux
    questions d'interprétation, à plancher plus bas. La règle du cran cesse donc d'être « provisoire,
    à réviser si trop bloquante » — elle est **acquise** dans cet emploi ; ne pas la desserrer pour
    faire passer un cas (#59 : aucun levier de modèle sur `plancher_tier`). Un plancher qui gêne se
    corrige **dans le référentiel de la question**, jamais dans la règle de dérivation.

64. **Une dispense/réponse non clefée par VERSION survit à la question qu'elle répondait (V3, lot 3
    maillon 2, `contracts/framework_answer_schema.py` + migration 040)** : `FrameworkAnswer` portait
    `framework_id` mais pas `framework_version` — un écart symétrique à #57 (une propriété se
    déplace, elle ne disparaît pas de nulle part) : le framework est **versionné** (§2.4 de la spec),
    donc une réponse ou une dispense sans version reste rattachée au libellé de la question même
    après que son wording a changé, exactement comme une entry sans `framework_version` continuerait
    de compter pour une couverture qu'elle ne fonde plus. Fix : `framework_version: str =
    Field(min_length=1)` ajouté au contrat, invariant `[V]` neuf dans
    `valider_pont_framework_answer` (la version de la réponse doit être celle du framework jugé),
    et les deux tables de la migration 040 portent la colonne dans leur clef — `framework_answers`
    (lignée `ticker_id, framework, framework_version, question_id, analyste`, #3.4 : deux analystes
    ne se supersèdent jamais) et `framework_dispenses` (`UNIQUE (ticker_id, framework_id,
    framework_version, question_id)`, idempotente par `ON CONFLICT ... DO UPDATE`). Détenteur unique
    du mapping colonne↔chemin du contrat : `COLONNES_DENORMALISEES` (#46), lu tel quel en écriture
    (`framework_persist.py:_lire_chemin`) et inversé en lecture (`acceptation_frameworks.py`).
    Détail + garde : `check_framework_persist.py` (**13 vérifications OK, 0 échec**),
    `negatif_framework_persist.sh` (**6 mutations correctement détectées, 0 échec**) — les deux
    tournent dans une transaction ROLLBACK contre la base réelle, **aucun résidu**
    (`feedback_fixture_pollue_le_reel`).
    ⚠️ **Le champ ajouté au contrat a rougi DEUX checks qui n'avaient pas tourné entre-temps** —
    `run_all.sh` n'avait pas été rejoué après l'ajout de `framework_version` : (1) `check_framework_
    contract.py` §9 (bijection contrat↔pixels, #8.1) — `framework_version` n'avait aucune annotation
    `⟦…⟧` dans `framework_screen_niveau3.md`, corrigé par une ligne `framework v1.0.0
    ⟦framework_version⟧` distincte du `schema_version` déjà annoté ; (2) `check_frameworks_
    definitions.py` §4 — le pont lit désormais `profil.get("framework_version")` en plus des trois
    clefs de `CLEFS_PROFIL_LUES`, mais cette clef vient de `fichier.schema_version`, pas d'un
    attribut de `Question` (`getattr(q, "framework_version")` lèverait). Scindé en
    `CLEFS_PROFIL_QUESTION` (copiées par `getattr`) et `CLEFS_PROFIL_LUES = CLEFS_PROFIL_QUESTION +
    ("framework_version",)` (toutes les clefs lues par le pont, ce que le check vérifie). Leçon :
    ajouter un champ à un contrat partagé par plusieurs check ne se mesure qu'en rejouant **toute**
    la suite (`run_all.sh`), jamais seulement le check du module qu'on vient de modifier.

65. **Le harnais de test négatif est un DÉTENTEUR UNIQUE, et l'archi est gardée comme le code (V3,
    2026-09-13)** : la boucle de mutation (copie temp, application par python, docker run, classement
    en 4 issues, bilan) vivait recopiée dans 13 `negatif_*.sh` — une méthode recopiée re-diverge (#46).
    Elle vit désormais dans `checks/_negatif.sh` : un `negatif_*.sh` neuf = ses **mutations** +
    `source _negatif.sh` + `run_mutations`. Les garde-fous côté check (dépouillement `tokenize` avant
    un grep d'interdit, import vérifié par **AST** et non par `"X" in source`, `Bilan.require` contre
    l'`all()` sur liste vide) vivent dans `checks/_harness.py`. Enfin l'ORGANISATION elle-même est un
    invariant gardé : `check_architecture.py` tient la bijection registre `ARCHITECTURE-CIBLE.md` ↔
    docs sur disque, l'intégrité des pointeurs de checks, l'absence de **garde orpheline** (tout
    `check_*.py` adossé à une cible), la discipline de `roadmap/` et l'autonomie de `/V3`. Il est pur
    filesystem/AST (net=none), donc aussi utilisable en hook léger. Détail + garde :
    `check_architecture.py` (216 assertions) + `negatif_architecture.sh` (6 mutations/0).

66. **La méthode de test se choisit par DÉCIDABILITÉ, pas par coût — et le décideur reste OUVERT
    (V3)** : un appel modèle ne coûte quasi rien ; le vrai critère est « quelle étape TRANCHE la
    question avec la bonne attribution ». Dry-run déterministe quand une source inspectable peut
    produire/vérifier l'entrée (attribution + stabilité, cf. F15/F16 à 0 $) ; vrai-modèle direct quand
    la question porte sur le modèle (refus/jugement/tool-call) ou qu'aucune source déterministe
    n'existe. ⚠️ Le décideur est une **heuristique documentée** (`roadmap/V3/METHODE-TEST.md`), **jamais
    un classifieur câblé** : un cas qui ne rentre pas dans les catégories se **nomme**, il ne se force
    pas — on ne connaît pas aujourd'hui tous les cas déterministes ou non
    (`feedback_decision_figee_a_remesurer`, `feedback_blocage_classifieur_non_permanent`). Re-mesurer
    après tout correctif.

67. **L'APPARIEMENT question ↔ donnée est une propriété du COUPLE (question × émetteur), il se
    calcule PAR TICKER contre les champs réellement déposés, et il n'entre jamais dans le
    référentiel du framework (V3, lot 3 maillon 4bis — arbitrage utilisateur du 2026-09-14)** :
    « le référentiel du framework doit rester applicable à tout ticker ». Écrire `poste:
    net_income` en face d'un ingrédient graverait une hypothèse **us-gaap** dans un cadre destiné
    aussi à des émetteurs européens ou non cotés — #31 déplacé d'un étage (ce qui décrit UN
    émetteur ne vit jamais dans une constante globale ; ici, ce qui décrit UN RÉFÉRENTIEL COMPTABLE
    ne vit jamais dans le framework). Le geste correct est celui de l'analyste en fonds : prendre
    les questions du cadre, **lister les champs disponibles chez l'émetteur** (`companyfacts`, pas
    `companyconcept` — l'inventaire, pas la vérification d'un nom déjà deviné), puis constituer le
    meilleur appariement **pour ce ticker**.
    ⚠️ **La frontière n'est pas le catalogue écrit à la main.** Mesuré : `edgar_feed.POSTES` compte
    33 recettes (8 avant le 2026-09-14) quand NVDA dépose **627** concepts us-gaap, MSFT **562**,
    RVMD **269**. Comparer une question à 33 noms écrits d'avance, c'est demander à un modèle de
    forcer une correspondance dans un vocabulaire trop petit. `POSTES` garde son rôle (recettes :
    concepts candidats, flux/bilan, choix par fraîcheur #30) et **cesse d'être la frontière** de ce
    qui est appariable.
    ⚠️ **Trois états, jamais deux** (#25/#44/#54) : `exact` (un champ déposé répond
    COMPLÈTEMENT et EXACTEMENT) · `approximation` (une formule sur N champs déposés, **avec ses
    hypothèses écrites**) · `indisponible` (aucun ingrédient — c'est là, et seulement là, que la
    recherche web intervient). L'état du milieu porte l'information : aujourd'hui
    `qf_1.capital_employe` part au web chercher un nombre que personne ne publie, alors que NVDA
    dépose `Assets`, `CashAndCashEquivalentsAtCarryingValue`, `ShortTermInvestments` et
    `LiabilitiesCurrent` — tout ce qu'il faut pour le calculer.
    ⚠️ **Le tier d'un calcul se décide par le DÉTERMINISME, pas par la nature de la formule** —
    un seul discriminant, donc pas de second détenteur (#46). Déterministe (formule fermée, aucun
    paramètre à choisir) sur ingrédients tous tier A → **tier A** : 2+2=4 n'est pas moins sûr que 2
    et 2. Déterministe sur ingrédients mixtes → le tier du **plus faible ingrédient**, sans cran.
    **Non déterministe** (une part, une répartition, une estimation) → **un cran sous le plus
    faible**, ce qui retombe exactement sur la règle acquise le 2026-09-13
    (`project_synthesis_tier_rule`). C'est ce qui sépare `capital_employe` (déterministe) de
    `investissement_de_maintien` (arbitraire assumé). ⚠️ Un ingrédient rapporté par le **web**
    entre par la branche « mixte » : il ne calibre pas une hypothèse, il fournit un **terme
    manquant** du calcul.
    ⚠️ **La carte se recalcule à chaque NOUVEAU DÉPÔT** : une société mûrit et se met à déposer des
    ingrédients qu'elle n'avait pas. Cas réel déjà en main — RVMD ne dépose ni `Revenues`, ni
    `InventoryNet`, ni `AccountsReceivableNetCurrent` (27/33 postes fondés, mesuré) : c'est une
    biotech pré-revenus, **une propriété de l'émetteur, pas un trou de collecte** (#44/#47), et son
    approbation FDA d'août 2026 fera apparaître les trois. Mécanique : persister la carte avec le
    dernier dépôt vu, **revérifier sa validité à la LECTURE** (le motif de #54 — un verdict figé à
    l'écriture ne peut pas signaler qu'il a vieilli).
    ⚠️ **Ce qui a disqualifié le remède par prompt, et qui gouverne la suite** : nommer le poste
    dans le plan a fait passer le dispatch EDGAR de 7 à 34 lignes (~22 fausses), puis un prompt
    durci a rendu **11/11 justes** — et le **même prompt rejoué sur MSFT** est retombé à 15 lignes
    dont 10 fausses. Un jugement de modèle instable entre passages à température 0 disqualifie la
    capacité qu'on allait bâtir dessus (`feedback_jugement_modele_instable_entre_passages`). Ce qui
    garantira l'appariement est une **garde en code** (le modèle propose, le code vérifie —
    #24/#28/#29), pas une formulation. ⚠️ `poste_retenu()` ne vérifie QUE l'appartenance au catalogue
    et le véto de dérivation sur la métrique — **jamais** que le poste nommé correspond à la
    métrique : « clauses restrictives des contrats de dette → `total_liabilities` » passe. C'est
    pourquoi la collecte réelle était bloquée : un faux appariement écrit un nombre exact en face de
    la mauvaise question (#43/#60), et rien en aval ne le rattrape. **Levé en deux temps** : le
    mécanisme le 2026-09-17 (#68), le chemin d'exécution le **2026-09-18** seulement — jusque-là
    aucune carte n'était jamais produite et `poste_retenu()` décidait encore seul (#71).
    Détail : `roadmap/V3/00-REPRISE.md` (maillon 4/4bis), mesureur versionné
    `backend/tools/cartographier_xbrl.{py,sh}`, asserts d'énoncé `check_collecte_executor.py` §3bis
    — qui **déclarent eux-mêmes** ne garder que l'énoncé du prompt, pas le comportement.

68. **Une garde de code vérifie la STRUCTURE et la RELATION, jamais le SENS — et quand le sens
    échappe, c'est la FORME de la réponse qu'on change, pas la garde qu'on muscle (V3, lot 3
    maillon 4bis — livré le 2026-09-17)** : #67 exigeait « une garde en code, pas une formulation ».
    En l'écrivant, la frontière du décidable est devenue nette, et elle se déclare :
    **ce qui se vérifie** — le concept nommé est-il DÉPOSÉ par cet émetteur (`[V]`, contre
    `fetch_company_facts`) ; la formule ne référence-t-elle que des concepts déclarés, et les
    déclare-t-elle tous (`[W]` — un concept vivant seulement dans la formule échappe à `[V]`, un
    concept déclaré et inutilisé pèse sur le tier sans contribuer) ; un `deterministe=True`
    survit-il à un coefficient décimal visible (`[X]`) ; la carte couvre-t-elle exactement les
    lignes `traduit` du plan (`[S]/[T]/[U]`).
    **ce qui NE se vérifie PAS** — apparier « clauses restrictives des contrats de dette » à
    `Liabilities` **passe `[V]`**, puisque tous les émetteurs déposent `Liabilities`. Mesuré, pas
    supposé : `check_appariement.py` §9 exécute ce cas et assert qu'il passe.
    ⚠️ **Le remède n'est donc pas un `if` de plus, c'est la troisième case.** Un `exact` ne peut
    porter qu'UN concept nu — sans formule, sans hypothèse, sans motif. Tout ce qui demande un
    raisonnement est donc *contraint* de sortir en `approximation`, où la formule et les hypothèses
    sont ÉCRITES et où le lecteur peut les contester. Un système à deux états n'a le choix qu'entre
    mentir (`exact` sur un champ voisin) et renoncer (`indisponible`) : c'est la case manquante qui
    fabriquait le faux appariement, pas la faiblesse du contrôle.
    ⚠️ **Corollaire de méthode, et il vaut au-delà de ce maillon** : quand une garantie ne se décide
    pas en code, chercher quelle FORME de réponse rendrait la faute impossible à formuler, avant de
    chercher un contrôle plus fin. Même geste que #53/#59 (un champ absent par construction plutôt
    qu'un `if`), appliqué non plus à un champ mais à un **vocabulaire d'états**.
    ⚠️ **Un `Optional[bool]` a TROIS valeurs utiles, et `if val` n'en voit que deux.** `deterministe`
    se teste `is not None` : un `exact` portant `deterministe=False` traverse un `if val` sans être
    vu — la garde serait aveugle à exactement la moitié des cas qu'elle existe pour attraper. Même
    famille que le 5ᵉ faux vert (`all()` sur liste vide) : une garde satisfaite par le vide.
    ⚠️ **Une contrainte de liste ne contraint pas ses éléments.** `hypotheses=[""]` est une liste NON
    VIDE d'éléments vides : elle satisfait `if not hypotheses`, et « une approximation s'explique »
    devient un test de présence de crochets. Les contraintes portent sur l'élément
    (`Annotated[str, Field(min_length=…)]`), jamais sur le conteneur seul.
    État livré : contrat `app/contracts/appariement_schema.py`, pont `app/agents/v2/apparieur.py`,
    règle de tier `synthesis_feed.derive_tier_calcul` (qui **appelle** `derive_synthesis_reliability`
    pour la branche non déterministe — aucune table de tier recopiée, #46), `check_appariement.py`
    **103/0** + `negatif_appariement.sh` **37 mutations / 0**. ⚠️ **CÂBLÉE le 2026-09-17 — au sens
    où la LECTURE existait, pas où la carte décidait** : la carte est persistable (migration **042**,
    `appariement_cartes` au grain ticker × framework × version) et `executer_plan_reel` la lit une
    fois par exécution pour alimenter `router_source`. Ce que cette ligne a affirmé à tort pendant un
    jour : « la carte est devenue le décideur du routage ». Aucun code de production ne l'ÉCRIVAIT —
    table vide, `lire_carte` toujours `None`, `poste_retenu()` décidait seul. ✅ Producteur livré le
    **2026-09-18** (#71). Résidus d'alors, tous deux levés : **#70** (garde inerte) et **#71**
    (producteur absent).

69. **Le RENDU d'un inventaire est un PRODUCTEUR : ce qu'il omet se lit comme une propriété de
    l'émetteur (V3, lot 3 maillon 4bis étape 2a — 2026-09-17)** : l'apparieur reçoit les 269 à 627
    concepts us-gaap réellement déposés sous forme de **table de texte alignée** (pas de JSON : ~3×
    moins de jetons et relisible en colonnes). La première version n'affichait qu'**un point par
    concept**, le plus récent. Résultat mesuré sur MSFT : **six ingrédients sortis `indisponible`**
    avec pour motif « il n'y a pas de série de plusieurs exercices » — alors que `companyfacts`
    porte la série entière. Le modèle n'a pas menti : il a décrit fidèlement ce que la table lui
    montrait. **L'`indisponible` était FABRIQUÉ PAR NOTRE RENDU**, et il se serait lu en aval comme
    un fait sur l'émetteur (même famille que `feedback_contrat_du_mesureur_ecarte_le_cas`).
    ⚠️ **Le correctif est une colonne de PROFONDEUR**, et chacun de ses trois éléments a été
    nécessaire : `N dates depuis AAAA-MM-JJ` (les **dates distinctes**, jamais les points —
    `companyfacts` républie le même `end` à chaque dépôt qui le reprend en comparatif, donc compter
    les points surestime la profondeur d'un facteur 3 à 4) ; `+A×K` (le **nombre** d'exercices
    annuels, pas un drapeau : « un exercice existe » ne dit pas si « cinq exercices » est servable,
    et c'est cette question-là que le plan pose) ; `1 seule date` **imprimé explicitement**, parce
    que c'est lui qui rend un `indisponible` LÉGITIME au lieu de le laisser deviner.
    Effet mesuré sur RVMD : **6 `approximation` → 10**, **7 `indisponible` → 4**. Coût : +$0.0004
    par ticker, c'est-à-dire rien — « tout montrer » est ici la fois la bonne et la moins chère des
    options.
    ⚠️ **La légende DÉCLARE chaque colonne au modèle** : une colonne qu'il ne sait pas lire est une
    colonne qu'il n'emploie pas. Et la règle de péremption (« un concept dont le dernier point est
    très antérieur à la période courante n'est PLUS ALIMENTÉ ») vit dans cette légende **seule** :
    aucun code ne la garde, `[V]` laisse passer un concept mort puisqu'il est réellement déposé.
    ⚠️ **Un producteur se garde HORS LIGNE comme du code, pas comme une invite.** `check_appariement.py`
    §10 éprouve le rendu sur une fixture **copiée du réel** (formes MSFT/NVDA du 2026-09-17), et ses
    asserts portent sur le **TEXTE RENDU**, pas sur le résumé : c'est le texte qui part au modèle
    (#54 — un contrôle se teste au point de lecture). L'assert central est celui qui aurait vu le
    défaut MSFT. 22 asserts, **22 mutations** dont chacune refabrique une omission de cette famille.
    Détenteur unique respecté (#46) : la profondeur annuelle **appelle** `is_annual_flow`, elle ne
    recopie pas ses bornes — et une mutation le prouve en recopiant `350 <= … <= 370`, valeur
    **juste** sur la fixture, donc invisible à tout assert de valeur. Seul un assert d'ÉNONCÉ la voit.

70. **Une garde nourrie de SA PROPRE VALEUR ne se voit pas — et son signe est un log qui ne peut
    jamais être vrai (V3, lot 3 maillon 4bis étape 2c — 2026-09-17)** : `lire_carte` tranche l'âge
    d'une carte d'appariement en comparant son `dernier_depot_vu` à un `depot_courant` que
    l'**appelant** fournit — c'est la revérification à la lecture de #54. Le premier câblage a
    obtenu ce `depot_courant` en le relisant **dans la table de la carte** et en le repassant à
    `lire_carte`. La comparaison devenait `X < X`, donc toujours fausse ; la branche « périmée »
    était du code mort ; et elle journalisait `depot_vu=X < depot_courant=X` — **un log qui ne peut
    jamais être vrai, donc un log qui se lit comme la PREUVE d'une garde qui fonctionne.**
    ⚠️ **C'est cette lecture-là qui est dangereuse, pas l'absence de garde.** Une garde absente se
    voit ; une garde nourrie de sa propre valeur passe tous ses tests, parce que le test l'appelle
    directement avec une date fraîche — le trou n'existe que sur le chemin de PRODUCTION. Le test de
    la fonction était vert, sa mutation rougissait, et la capacité était malgré tout morte.
    ⚠️ **Signe diagnostique réemployable** : chercher, dans une garde, la branche dont la condition
    ne peut pas être atteinte avec les valeurs que l'appelant réel fournit. Si un `logger` y décrit
    une comparaison entre deux expressions de la **même** origine, la garde est décorative.
    ⚠️ **Remède : une SENTINELLE qui avoue, et un assert STRUCTUREL.** `_SANS_REVERIFICATION`
    (`"0000-00-00 (aucune date de dépôt courante : âge non revérifié ici)"`, plus petite que toute
    date ISO) rend la comparaison fausse *par construction* tout en portant son propre aveu dans son
    nom — là où une date plausible (`1970-01-01`, ou la date stockée) produisait le même effet en se
    lisant comme une mesure. Et parce qu'**aucun test fonctionnel ne bouge** quand la régression
    revient (les trois mutations §9 ne font rougir qu'**un seul** assert chacune, zéro test de
    routage), la garde doit être lue sur l'**AST** : `check_collecte_executor.py` §9 vérifie que
    l'exécuteur appelle bien `lire_carte`, que son `depot_courant` est la sentinelle nommée, et
    qu'il n'émet **aucun `SELECT` sur `appariement_cartes`** — la boucle est coupée à la source, pas
    gardée. L'AST plutôt qu'un grep parce que la prose du code et celle du check énoncent toutes
    deux l'interdit (`feedback_grep_interdit_lit_sa_propre_enonciation`).
    ⚠️ **Le résidu, nommé et chiffré** : l'exécuteur n'avait AUCUN dépôt courant à opposer — il n'a
    pas les `facts` (le socle EDGAR ne les récupère qu'à la première ligne routée vers EDGAR, donc
    *après* la décision de routage) et aucune date de dépôt par ticker n'était persistée. La
    circularité paraissait réelle : il faut EDGAR pour dater la carte, et la carte pour savoir s'il
    faut EDGAR. ✅ **LEVÉ le 2026-09-18 — et la sortie écrite ici était la mauvaise.** « Persister la
    date de dépôt par ticker à l'ingestion EDGAR » aurait recréé #70 un cran plus haut : l'écrivain
    de cette date est soit le producteur de la carte lui-même (`X < X` à nouveau), soit
    `run_edgar_feed`, qui n'interroge que le SOUS-ENSEMBLE des concepts réclamés — une date
    sous-estimée, donc une garde qui ne virerait presque jamais. Le correctif retenu n'introduit
    **aucune règle de décision nouvelle** : l'exécuteur lit l'inventaire `companyfacts` (gratuit) et
    en tire la date par le détenteur unique qui existait déjà, `apparieur.dernier_depot_vu` — un
    `max(filed)` sur TOUT l'inventaire. Voir **#71**, qui remplace ce paragraphe.

71. **Un décideur sans producteur ne décide jamais — et sa garde reste verte parce qu'aucune donnée
    ne l'atteint (V3, lot 3 maillon 4bis étape 2d — 2026-09-18)** : #68 déclarait la carte
    d'appariement « câblée », « devenue le décideur du routage », `poste_retenu()` réduit au repli.
    C'était vrai **du code lu** et faux **du chemin exécuté**. Mesuré en base avant d'écrire une
    ligne : `appariement_cartes` **0 ligne**, `persister_carte()` **0 appelant en production** (les
    checks écrivent en ROLLBACK), `apparier()` **0 appelant** hors d'un outil d'acceptation qui ne
    persiste rien. `lire_carte` renvoyait donc **toujours** `None` et l'exécuteur retombait
    **toujours** sur `poste_retenu()` — celui-là même dont #67 a mesuré que 5 appariements sur 7
    étaient faux.
    ⚠️ **C'est la même famille que #70, un cran plus haut.** #70 : une garde nourrie de sa propre
    valeur. #71 : une garde qu'**aucune donnée n'atteint**. Les deux passent tous leurs tests, et
    dans les deux cas le signe est une branche inatteignable — ici, celle de la carte « périmée ».
    ⚠️ **Signe diagnostique réemployable, et il est gratuit** : pour toute capacité déclarée câblée,
    compter les **lignes en base** et les **appelants en production** de son producteur. Une lecture
    de code ne distingue pas « la carte décide » de « la carte déciderait s'il y en avait une » ;
    `SELECT count(*)` le fait en une seconde (#43 — « combien de lignes sont actives sur cette
    clef ? », transposé d'une clef à une table).
    ⚠️ **Le correctif donne une matière à la garde, il ne muscle pas la garde.** `assurer_carte()`
    lit l'inventaire AVANT le routage (frontière gratuite d'abord, dépense ensuite — #63), en tire
    `dernier_depot_vu(facts)`, et la branche « périmée » déclenche alors une **RECONSTRUCTION** sur
    ce même inventaire, jamais un repli dégradé : une carte périmée est une carte à refaire, et
    l'inventaire qui l'a déclarée périmée est exactement celui qu'il faut pour la refaire.
    **Quatre états nommés** (#25/#44) : `fraiche` (relue, âge revérifié, **zéro appel modèle**) ·
    `reconstruite` (absente ou périmée → `apparier` + `persister_carte`) · `non_reverifiable`
    (inventaire injoignable → carte stockée servie **en le disant** ; seul emploi légitime restant
    de `_SANS_REVERIFICATION`, désormais l'exception) · `aucune` (repli nommé sur `poste_retenu()`).
    ⚠️ **L'interdit de #70 survit sous une forme plus forte, et c'est le point de méthode.** L'ancien
    assert exigeait *un seul* appel à `lire_carte` avec la sentinelle : juste, mais satisfait par
    l'inaction — il restait vert pendant que la table était vide. Le nouveau (`check_collecte_executor.py`
    §9) exige que le chemin nominal oppose une date, que cette date soit **produite par
    `dernier_depot_vu(...)` et par rien d'autre**, et que `apparier`/`persister_carte` soient
    réellement appelés. La mutation qui le démontre remplace `dernier_depot_vu(facts)` par la
    **constante égale à la vraie date** : les **dix** asserts de comportement de §10 restent verts,
    seul l'assert structurel rougit. Une garde de comportement ne peut pas tenir cet interdit-là.
    État livré : `check_collecte_executor.py` **74/0** (était 57), `negatif_collecte_executor.sh`
    **22 mutations / 0** (était 13), suite complète **2583/0**. Aucune migration.
    ⚠️ **Ce que l'acceptation réelle a mesuré, et qu'il ne faut PAS lire comme un gain**
    (`tools/acceptation_carte_executeur.{py,sh}`, RVMD, $0.0015, transaction ROLLBACK) : la carte
    fait passer le routage de **0 à 9 lignes** vers EDGAR — et **0 de ces 9 est exécutable** par
    `_SocleEdgar`, qui ne sait collecter que les 33 RECETTES du catalogue `POSTES`, là où une
    `approximation` est une FORMULE sur des concepts XBRL nus. Les 9 repartent au web par le repli
    nommé de `collecter_un`. **La décision a changé, la collecte pas encore** : c'est le contenu du
    maillon 4, et c'est pourquoi ce nombre est imprimé et non gardé. Le compter comme « 9 lignes
    récupérées du web payant » serait exactement la faute que #71 vient de corriger.

72. **Une formule d'appariement s'EXÉCUTE sur le dépôt DÉJÀ LU — et le chiffre à suivre est la ligne
    COLLECTÉE, jamais la ligne ROUTÉE (V3, lot 3 maillon 4 — 2026-09-18,
    `knowledge/appariement_feed.py` + `contracts/formule_grammaire.py`)** : #71 a fait décider la
    carte (0 → 9 lignes routées EDGAR sur RVMD) et a mesuré que **0 de ces 9 n'était exécutable** —
    `_SocleEdgar` ne sait collecter que les 33 **recettes** du catalogue `POSTES`, là où une
    `approximation` est une **formule sur des concepts XBRL nus**. Les 9 repartaient au web par le
    repli nommé. Le maillon 4 ferme cet écart : évaluer l'expression sur l'inventaire `companyfacts`
    **déjà lu par `assurer_carte`** (aucun appel réseau de plus, la frontière gratuite est déjà
    franchie — #63), écrire l'entry avec sa provenance concept par concept et son tier dérivé, et ne
    laisser au web que les `indisponible` et les **échecs nommés**.
    ⚠️ **L'énoncé du résultat est un piège en soi, et c'est la faute que #71 vient de corriger sous
    une autre forme** : « 9 lignes routées vers EDGAR » n'est pas « 9 lignes collectées ». La mesure
    est prise dans `knowledge_entries` **après** le run (`0 → 6` sur RVMD, 7 écritures dont 1
    supersession, 2 refus nommés), jamais dans un compteur en mémoire ni dans un décompte de
    dispatch. Un gain de décision annoncé comme un gain de collecte est un faux vert de récit.
    ⚠️ **La consigne qui traverse la frontière est AVEUGLE par son TYPE** (#58) :
    `ConsigneAppariement` porte l'expression, les concepts, les hypothèses et `deterministe` — et
    **aucun champ ne peut porter une question** ; un assert exécute la construction et vérifie
    qu'aucune VALEUR ne contient un fragment de vocabulaire de framework. La cécité est une
    propriété du type, pas une discipline d'écriture.
    ⚠️ **Quatre refus NOMMÉS, jamais un nombre fabriqué** (#25/#44/#54) : (1) l'apparieur a déclaré
    un terme manquant (`termes_web`) → le calcul ne s'exécute pas amputé, sinon le résultat porterait
    le tier A des termes **restants**, c'est-à-dire le meilleur des deux au lieu du pire ; (2) les
    ancres ne sont pas communes (`TOLERANCE_ANCRE_J = 20`) — un solde de 2024 ne se soustrait pas à
    un solde de 2026 ; (3) dimensions incohérentes (USD + shares) ; (4) ratio à dénominateur nul,
    qui reste **inexistant** et ne devient jamais un zéro (#44 : « non calculable » ≠ « absent » ≠
    « nul »). Chaque motif est rédigé pour finir dans un **mandat** : il nomme la cause ET
    l'expression.
    ⚠️ **Les deux derniers refus sont DÉLÉGUÉS à `formule_grammaire.py`, donc ils se testent CHEZ
    LEUR DÉTENTEUR** (#46) : muter le producteur pour les éprouver ne dirait rien. `negatif_
    appariement_feed.sh` désarme la grammaire elle-même (`_dimension` → `()`, `if d == 0` → `0.0`),
    et l'écrit en tête de fichier. **Une garde déléguée s'éprouve là où la règle vit**, sinon le
    test négatif mesure le câblage et croit mesurer la règle.
    ⚠️ **Le cadrage décide de l'ancre, et un fait MIXTE prend la PLUS RÉCENTE des deux** (#42) :
    `flux = ancre_bilan is None` (aucun poste de bilan → flux pur, identité `(metric, end)`) ; un
    fait mixte est un `stock` daté de `max(dates)` et le DÉCLARE. Prendre `min` ferait **naître le
    fait vieux** d'un exercice, et l'axe actualité — calculé à la lecture (#53) — travaillerait sur
    une date fausse sans qu'aucun nombre ne soit faux.
    ⚠️ **Un module qui QUALIFIE des calculs de déterministes doit l'être lui-même** : à récence et
    profondeur égales, le choix du concept se départage **alphabétiquement**. Sans ce départage,
    `max()` rend le premier rencontré, donc le fait dépend de l'ordre d'itération d'un dict — aucun
    assert de valeur ne bouge, seul un test de reproductibilité le voit.
    ⚠️ **Le `metric` du fait EST l'expression** (#43), donc une ré-exécution **supersède** au lieu de
    doubler. Vérifié sur données réelles et non sur fixture : `LineOfCreditFacilityMaximumBorrowing
    Capacity` est réclamé par `qf_4` **et** `qf_7`, d'où 7 écritures pour 6 entries actives. Écrire
    le libellé à la place de l'expression rendrait le corpus porteur de deux réponses à une question.
    ⚠️ **Le tier est DÉRIVÉ, jamais écrit ici** : `derive_tier_calcul(ingredients, deterministe=…)`
    (#67) ; un `exact` n'en dérive aucun (il n'a pas d'ingrédient) ; `RELIABILITY_TABLE` est **lue**,
    jamais recopiée (#46 — une troisième table serait verte aujourd'hui et divergente au premier
    ajustement). Mesuré contre le vrai dépôt : **A (0,95)** sur les formules déterministes, **A−
    (0,85)** sur les deux non déterministes — le cran de #67 discrimine sur des données réelles.
    ⚠️ **La règle de lecture des points est passée DÉTENTEUR UNIQUE au passage** : `companyconcept`
    (un concept) et `companyfacts` (tout l'émetteur) ne se lisent pas pareil, mais ce qu'il faut
    FAIRE des points est identique (formes annuelles, dédoublonnage par `end`, 10-K préféré au
    10-K/A). `edgar_facts.points_annuels` / `point_pour_periode` tiennent la **règle**, les
    enveloppes cadrent la **réponse**. Recopiée dans `appariement_feed`, elle aurait re-divergé au
    correctif suivant (`feedback_correctif_regle_jumeaux`) — et **muettement** : le même concept
    aurait rendu deux nombres selon le chemin qui l'a lu.
    **Ce que le harnais a appris, et qui vaut hors de ce maillon :**
    ⚠️ **Une frontière externe oubliée tue le script AVANT son bilan, et une absence de mesure se lit
    comme un vert.** `symbole_de_marche` est la **cinquième** frontière de `check_collecte_executor`
    §10 — elle touche la BASE, pas le réseau, donc elle ne ressemblait pas aux quatre autres. Non
    substituée, elle recevait `conn=None` : `AttributeError`, exit≠0, **aucune ligne de bilan**.
    Compter les frontières = compter tout ce qui sort du process, pas tout ce qui sort par le réseau
    (`feedback_bilan_par_sa_forme`).
    ⚠️ **Un interdit d'ADRESSAGE ne peut pas être tenu par un assert de COMPORTEMENT.** #11 dit que
    le symbole de marché se lit dans `tickers.ticker_symbol` et jamais dans `plan.ticker_id` — mais
    sur RVMD/NVDA/MSFT l'id **EST** le symbole, c'est-à-dire exactement sur les tickers qu'on teste :
    un assert de comportement y resterait vert quoi que fasse le code. Tenu à l'**AST** (l'argument
    passe par un NOM, ce nom est produit par `symbole_de_marche(...)` et par rien d'autre) **et** par
    une fixture délibérément discriminante (`_TICKER_ID = "PUB-4F2A9C10"` ≠ `_SYMBOLE = "NVDA"`) —
    une fixture où les deux coïncident est un check aveugle au vert (`feedback_fixture_copiee_du_reel`).
    ⚠️ **Un `except Exception: pass` dans un cas de test rend sa fixture infalsifiable.** Le
    `_mock_web` de §8 construisait une `WorkerResponse` sans `request_hash`/`worker`/`execution` :
    il levait une `ValidationError` à **chaque** appel depuis le jour de son écriture, avalée par le
    `try/except` des cas. Le défaut n'est apparu que quand une mutation préexistante a **cessé de
    rougir** — le test négatif l'a trouvé, pas la relecture.
    ⚠️ **Une fixture où deux ancres COÏNCIDENT rend le cadrage mixte indistinguable du simple.** La
    mutation « le fait naît vieux » (`min` au lieu de `max`) restait VERTE tant que la clôture du
    flux et la date du bilan étaient le même jour. Corrigée en copiant la forme réelle d'un émetteur
    à exercice calendaire lu au 2ᵉ trimestre : sa dernière clôture annuelle est **antérieure** à son
    dernier bilan. Une fixture peut être aveugle en étant **non discriminante**, pas seulement en
    étant plus favorable (#49).
    ⚠️ **Deux détenteurs voisins ne rendent pas leur tuple dans le même ordre** — `RELIABILITY_TABLE`
    rend `(tier, score)`, `derive_tier_calcul` rend `(score, tier, note)`. Les lire à l'envers
    fabrique un **faux rouge** ; et une sonde d'interdit qui matche une clef légitime (`ingredients`)
    en fabrique un autre. Chercher **pourquoi** ça rougit avant de corriger l'outil
    (`feedback_faux_rouge_se_creuse`).
    **État livré** : `app/knowledge/appariement_feed.py` + `app/contracts/formule_grammaire.py` ;
    `check_appariement_feed.py` **33/0** + `negatif_appariement_feed.sh` **16 mutations / 0** ;
    `check_collecte_executor.py` **74 → 92** (§11 neuf : consigne aveugle, recette du catalogue
    prioritaire sur la formule — #30/#43 —, repli web, échec nommé) + `negatif_collecte_executor.sh`
    **22 → 32 mutations / 0** ; suite complète **2634/0 sur 35 scripts**. Acceptation réelle
    `tools/acceptation_appariement.{py,sh}` : **8 critères OK / 0**, ligne de base **requêtée** et
    non rappelée, web **débranché** (une retombée web y est un échec), transaction ROLLBACK, zéro
    résidu. Aucune migration, rien de déployé.
    ⚠️ **Deux résidus nommés, ni l'un ni l'autre n'étant un défaut** : (a) `symbole_de_marche` n'a
    que **2 appelants** — `valuation_feed`, `base_rate_corpus` et `financials_feed` portent encore
    chacun leur copie de la règle #11 (jumeaux connus, hors périmètre assumé, à réduire quand l'un
    d'eux sera touché) ; (b) les 2 refus de RVMD portent tous deux sur `AssetImpairmentCharges`,
    dont les points sont des **fractions d'exercice** — c'est une propriété du dépôt, que le motif
    nomme, pas un trou de collecte (#44/#47).

73. **Un BLOCAGE réseau est un QUATRIÈME état muet, invisible aux checks ET à l'acceptation ROLLBACK :
    seule une exécution réelle NON surveillée le révèle — on le borne par UNITÉ, sinon il ne devient
    jamais un mandat (V3, lot 3 maillon 4ter, `agents/v2/collecte_executor.py`)** : le maillon 4
    rendait la collecte *exécutable* ; la première collecte réellement **persistée** sur les trois
    émetteurs a figé pendant **>18 min** sur UNE ligne web (RVMD), 0 % CPU, une seule connexion HTTPS
    ouverte. Cause : `SEARCH_TIMEOUT_S` (20 s) borne chaque OUTIL (search/fetch), mais `run_search_worker`
    enchaîne jusqu'à `max_iterations` appels MODÈLE à **720 s** chacun — une ligne pouvait donc bloquer
    toute la collecte plus d'une heure. `collecter_un` traduisait déjà un web qui LÈVE en mandat motivé
    (#25), mais **un blocage ne lève pas** : il n'était attrapé par aucun `except`, c'était un silence
    infini, le mode de panne symétrique de #25. ⚠️ **Ni un check ni une acceptation ROLLBACK ne
    pouvaient le voir** — les checks substituent le worker (jamais de vrai réseau), l'acceptation du
    maillon 4 débranchait le web ; le défaut n'existe que sur le chemin de PRODUCTION non surveillé, ce
    que seul le lot 4ter empruntait. C'est le corollaire de #43/#71 transposé au TEMPS : une capacité
    « exécutable » en test peut ne jamais se TERMINER en vrai. **Remède** : un chien de garde
    `asyncio.wait_for` autour de la ligne web ENTIÈRE dans `collecter_un` — il cap la ligne à
    `settings.WEB_LINE_BUDGET_S` (180 s, **détenteur unique #46** de la durée max d'une ligne web),
    l'ANNULE au dépassement (tous ses appels internes sont `await`, l'annulation les traverse), et
    comme la persistance a lieu APRÈS, une ligne annulée n'écrit rien — elle devient un `echec` qui
    **NOMME le budget** → mandat (#25), jamais une entry partielle. ⚠️ **Le garde borne la ligne SANS
    imposer de signature aux substituts du worker** : la première version passait `timeout=` à
    `run_search_worker`, ce qui rippait dans tous les mocks (`_failing`, `_mock_web`) et cassait §6/§8/§11
    ; le `wait_for` cap déjà la ligne entière, le `timeout=` interne était redondant — un seul détenteur
    du plafond, pas deux. ⚠️ **Le test négatif se borne LUI-MÊME** : `check_collecte_executor.py §6bis`
    substitue un worker qui ne rend jamais, entoure son propre appel d'un `wait_for(5 s)`, et la mutation
    qui RETIRE le garde de prod rend la ligne non bornée → c'est le `wait_for` du CHECK qui lève et
    rougit. Une garde de COMPORTEMENT (« ça a rendu un echec ») ne peut pas tenir cet interdit : sans
    borne, il n'y a jamais de retour à tester (#70 transposé — un interdit d'atteignabilité se tient par
    la forme, pas par le comportement). `negatif_collecte_executor.sh` **33 mutations / 0**.
    ⚠️ **Ce que la mesure a montré et qu'il ne faut PAS lire comme un défaut du garde** : le garde a
    coupé **8 lignes** sur les trois émetteurs (RVMD 1 · NVDA 4 · MSFT 3), chacune → mandat nommé. Le
    web est **lent** (le search-worker épuise souvent ses 6 itérations), donc la SOMME des lignes
    bornées reste grande (MSFT ≈ 1 h) : le garde empêche l'infini, pas la lenteur — un budget GLOBAL de
    run et/ou un parallélisme des lignes web sont un chantier distinct, à ouvrir si le coût de temps
    gêne. Détail + garde : `check_collecte_executor.py §6bis`, `negatif_collecte_executor.sh` (mutation
    « garde par ligne retiré »).

74. **Le TEMPOREL d'une formule d'appariement porte sur le NOM (`Concept[-1]`), jamais sur un concept
    neuf — c'est #57 appliqué à la formule (V3, lot 3 maillon 4bis, `contracts/formule_grammaire.py`)** :
    l'archétype `rentable` sortait `carte=aucune` sur NVDA/MSFT (mesuré le 2026-09-19) parce que la
    question de CROISSANCE `qf_3.croissance_activite_par_exercice` (« progression de l'activité,
    exercice par exercice », essentielle, plancher A) n'a pas de forme sans référence à l'exercice
    antérieur. La grammaire ne savait pas l'exprimer, alors le modèle inventait `Revenues_previous_year`
    — un nom absent du dépôt, donc un refus **[W]** (concept hors déclaration) qui, faute de refus PAR
    ingrédient, coulait la carte entière. RVMD (`pre_revenus`, où qf_3 est `sans_objet`) réussissait
    seul : le discriminant du blocage était **l'archétype, pas la taille d'inventaire**.
    **La grammaire exprime désormais un décalage d'exercice `Concept[k]`** (k entier ≤ 0 : `Concept`
    ou `Concept[0]` = exercice le plus récent, `Concept[-1]` = précédent) — un `ast.Subscript`
    contraint (base = un NOM, indice = un entier littéral ≤ 0), refusé à la FORME dans le contrat
    avant toute évaluation. Deux décisions, chacune contre une tentation plus simple et fausse :
    ⚠️ **L'offset porte sur le NOM, il ne crée pas un nom.** `noms_de_la_formule` PROJETTE l'offset :
    `Revenues[-1]` rend `Revenues`, donc le pont **[V]/[W]** confronte à l'inventaire un concept
    réellement déposé — il n'y a jamais de `Revenues_previous_year` à refuser. C'est exactement #57 :
    la période est une propriété de la RELATION (fait ↔ exercice), pas une syllabe du concept.
    L'évaluateur, lui, lit le grain fin `(concept, offset)` via `references_de_la_formule` — une même
    formule lit `Revenues` à DEUX exercices, il faut donc deux valeurs. Détenteur unique du décalage :
    `_offset_du_subscript`, appelé par l'analyse de forme, le relevé de références, l'évaluation et la
    dimension (#46), sans quoi « ce que le contrat accepte » et « ce que le code lit » divergeraient.
    ⚠️ **L'offset est RELATIF, jamais absolu** (`Concept[-1]`, pas `Concept@FY2024`). Une carte se
    recalcule à chaque nouveau dépôt (#67) : `[-1]` désigne toujours « l'exercice d'avant », là où une
    année en dur pointerait un exercice figé et se périmerait en silence au dépôt suivant. Résolu par
    `_decaler_annees(base, offset)` (même mois/jour, k années en arrière) + `point_pour_periode` :
    un exercice décalé absent est un refus NOMMÉ (l'émetteur manque d'historique), **jamais un repli
    sur le point courant** (qui ferait une croissance de 0 %, fait faux et rassurant, #25/#44).
    ⚠️ **Le fait est daté de l'exercice le plus RÉCENT (offset 0)** : une croissance est affirmable
    « au dernier exercice » ; les exercices antérieurs sont sa PROVENANCE (écrite concept par concept
    AVEC leur `offset`), pas sa date (#42/#48).
    ⚠️ **Un résultat SANS DIMENSION est rendu à chiffres significatifs, jamais par `montant`
    (`appariement_feed.rendre_resultat`)** : une croissance est un flux ÷ un flux, donc sans
    dimension, et `montant` arrondit à l'entier tout ce qui est sous le million (sa mantisse ne vaut
    que pour les paliers M/Md) — une croissance de 0,25 y devenait « 0 » : le nombre structuré juste,
    le CONTENU faux (#42/#45, le contenu est ce que l'agent lit). Défaut introduit par le temporel
    (les ratios dimensionless deviennent courants), donc gardé (`check_appariement_feed §6`).
    ⚠️ **Le prompt ENSEIGNE la notation et NOMME l'invention interdite** — sans la notation, le modèle
    ne peut pas exprimer une croissance et réinvente `Revenues_previous_year`. Ce n'est **pas** le
    « re-durcissement de prompt » disqualifié (`feedback_jugement_modele_instable_entre_passages`) :
    la correction reste EN CODE (grammaire + pont [V]/[W]), le prompt ne fait qu'ENABLER l'expression
    (#24/#28 : le modèle propose, le code vérifie). Une garde d'énoncé le tient (`check_appariement §11`).
    Détail + garde : `check_appariement.py §11` (115/0, le temporel passe le pont, la forme est refusée
    avant l'évaluation), `check_appariement_feed.py §6` (40/0, la croissance s'exécute, le fait est
    daté, le rendu ne ment pas), `negatif_appariement.sh` (40 mutations, dont décalage positif accepté,
    offset perdu, notation non enseignée) et `negatif_appariement_feed.sh` (19 mutations, dont ratio
    arrondi à 0, offset ignoré, repli silencieux sur le point courant). Suite complète **2661/0 sur
    35 scripts**. Aucune migration.
    ⚠️ **MESURÉ contre le vrai modèle et le vrai dépôt** (`tools/acceptation_apparieur.sh`, NVDA/MSFT/
    RVMD, DeepSeek + data.sec.gov, ~$0.05, ne persiste rien) : le modèle EMPLOIE la notation et le
    pont l'accepte. MSFT — `qf_3.croissance_activite_par_exercice` → **`(RevenueFromContractWith
    CustomerExcludingAssessedTax[0] - […][-1]) / […][-1]`**, récupérée du web en `approximation`
    tier A ; RVMD — `qf_7` → `NetCashProvidedByUsedInOperatingActivities[0]+[-1]+[-2]+[-3]`. **La
    grammaire retire le blocage MESURÉ** : là où l'archétype `rentable` sortait `carte=aucune`, la
    croissance s'exprime et la carte est acceptée.
    ⚠️ **ET CE QUE LA MÊME MESURE A RÉVÉLÉ, qui EST le geste suivant (b)** : entre deux passages, la
    carte NVDA est passée de ACCEPTÉE (13/0) à REFUSÉE (8/1) — non sur la croissance, mais sur un
    AUTRE ingrédient (`qf_4.endettement_brut_et_net`, un `[W]` « concept déclaré non employé », une
    bévue de modèle). C'est `feedback_jugement_modele_instable_entre_passages` × le tout-ou-rien :
    une seule bévue sur l'un des 30 ingrédients coule la carte ENTIÈRE. **RESTE OUVERT — le refus PAR
    INGRÉDIENT** (geste (b) du chantier A) : un ingrédient refusé doit sortir en `indisponible`/mandat,
    les 29 autres tenir (#25/#44 transposé du couple à la carte). Refactor gardé, critère net en trois
    lignes (« un `AppariementRefuse` sur un ingrédient sort en mandat/web, les 20+ autres survivent ;
    NVDA/MSFT produisent une carte non vide ; zéro doublon d'identité »), prochain lot. ⚠️ Ne PAS
    re-durcir le prompt : la garde est en code, ce que le geste (a) vient de faire.

75. **Une bévue sur UN ingrédient ne fait plus tomber la carte ENTIÈRE — elle se REPLIE, ingrédient
    par ingrédient (V3, lot 3 maillon 4bis, geste (b) — 2026-09-19, `agents/v2/apparieur.py`)** :
    #74 avait mesuré, entre deux passages de l'acceptation réelle, que la carte NVDA basculait de
    ACCEPTÉE (13/0) à REFUSÉE (8/1) — non sur la croissance (réglée par #74), mais sur un AUTRE
    ingrédient (`qf_4.endettement_brut_et_net`, un `[W]` « concept déclaré non employé »). C'est
    `feedback_jugement_modele_instable_entre_passages` × le tout-ou-rien de `apparier()` : un second
    refus, après le tour de réparation, faisait encore LEVER sur la carte entière — la même
    transposition que #25/#44/#54 (couple → carte) déjà faite ailleurs, restée non faite ici.
    **`_repli_par_ingredient`** couvre exactement les invariants **décidables par couple** — `[S]`
    (hors plan), `[T]` (omis, même après réparation), `[V]`/`[W]`/`[X]` (le pont par ligne) — jamais
    `[U]` (ticker/framework/version), qui est structurellement un problème de la carte ENTIÈRE et
    reste hors de son périmètre. Un couple fautif sort en `indisponible` avec le motif du pont
    **mot pour mot** (mandaté au web plutôt que de faire échouer la carte) ; les couples valides
    traversent SANS modification ; un doublon d'écriture retient la **première** occurrence
    (`retenues` est un dict keyé par couple — il empêche déjà tout doublon dans la sortie, la garde
    décide seulement **qui gagne**, pas *si* un doublon fuit). Après le repli, l'appel défensif à
    `valider_pont_appariement()` qui suit ne devrait plus jamais lever : `[U]` est trivial (les
    champs d'en-tête viennent du `plan`), `[S]`/`[T]` sont garantis par construction, `[V]`/`[W]`/`[X]`
    sont vacuously vrais sur un `indisponible` synthétisé (`concepts=[]`). Mesuré, pas supposé
    (§12 de `check_appariement.py`).
    ⚠️ **`mandats` est DISTINCT de `refus_repares`** : un refus RÉPARÉ est un tour de modèle qui a
    corrigé la carte ENTIÈRE ; un mandat est un INGRÉDIENT que le second tour n'a pas su corriger et
    qui sort seul en `indisponible` pendant que le reste de la carte survit — deux compteurs, deux
    causes, jamais fusionnés (#54).
    Détail + garde : `check_appariement.py` **§12** (128/0 sur la suite du fichier) —
    `negatif_appariement.sh` **45 mutations / 0 échec**, dont une leçon de harnais réutilisable : la
    mutation visant le garde-fou de dédoublonnage attendait d'abord « zéro doublon d'identité »
    (structurellement impossible à violer, `retenues` étant un dict) et rougissait sur un AUTRE
    assert (« traverse le repli SANS modification ») — le vrai rôle de la garde est de décider QUI
    gagne entre deux occurrences du même couple, pas d'empêcher une fuite de doublon dans la liste
    rendue (la structure de données s'en charge déjà). Suite complète **2674/0 sur 35 scripts**.

76. **Un contrôle qui re-vérifie ce que le contrat GARANTIT n'a pas de `ko` atteignable — le manager
    re-vérifie ce que le contrat ne PEUT PAS juger (V3, lot 4, `agents/v2/manager.py`)** : le manager
    est le garant de la SORTIE d'un framework (§3), et ses quatre contrôles (complétude · fondation ·
    honnêteté de l'approximation · non-substitution) sont **déterministes** — aucun jugement
    d'investissement, donc **aucun appel modèle**, toute la décision se joue hors ligne (frontière
    gratuite). Le piège en l'écrivant : la moitié de ces contrôles est **déjà garantie par la
    construction Pydantic** (`FrameworkAnswer._le_statut_porte_exactement_ses_blocs` interdit une
    approximation présentée comme mesure ; `SansObjet` impose un motif) — les re-tester donnerait des
    gardes **qu'aucune mutation ne peut faire rougir**, le 5ᵉ faux vert (#63). La règle : le manager
    ne contrôle QUE ce que le contrat ne peut pas voir, parce qu'un contrat valide un OBJET, jamais la
    cohérence entre trois (#37) — la réponse, **le corpus tel qu'il est MAINTENANT**, et le
    référentiel. D'où quatre `ko` chacun atteignable par un `FrameworkAnswer` VALIDE rendu incohérent
    avec son contexte : ① une question **inapplicable** pour l'archétype répondue autrement que
    `sans_objet` (le défaut T4, entry #190) ; ② une citation hors du corpus **fourni au manager** (une
    entry supersédée depuis l'analyse — le grounding re-vérifié, #28) ; ③ une approximation dont le
    rang **n'est pas dégradé** d'un cran ; ④ un substitut pointant sa **propre** question. ⚠️ **Une
    garde déléguée s'éprouve chez son détenteur** (#46/#72) : le contrôle ④ EST
    `frameworks.motif_substitut_hors_sujet`, extrait du pont (control F) et partagé — le test négatif
    le mute dans `frameworks.py`, pas dans le manager, sinon il mesurerait le câblage et croirait
    mesurer la règle. De même ② appelle `validate_grounding`, ③ appelle `derive_synthesis_reliability`
    (la règle du cran), l'applicabilité vient de `questions_applicables` — aucun détenteur recopié,
    aucune table de tier écrite dans le module (asserté par AST + grep sur le code dépouillé).
    ⚠️ **Le manager ne réécrit ni ne promeut (§3.3), et c'est STRUCTUREL** : le module ne construit
    aucune `Reponse`/`Fondation`, donc il n'a **nulle part** où écrire une correction ou un rang — la
    garantie tient à ce qu'il n'a pas le champ, pas à un `if`. ⚠️ **Ce lot livre l'AGENT, pas la
    donnée** : le manager rend une `Decision` (les 4 contrôles + acquitte/renvoie + la spécification du
    mandat), pas un `ManagerVerdict` complet — ce dernier porte `mandat_de_recherche_id`, un entier
    assigné par la BASE. La persistance et l'acceptation **T8** (un renvoi crée un mandat consommable,
    le re-run change le statut) sont le maillon suivant. ⚠️ **Écart contrat↔table à résoudre en
    migration 043** : le contrat `FrameworkMandate` (manager/comité) est **par question**, sans
    `ingredient_id`, et porte un `mandat` exécutable ; la table `framework_mandates` (039, conçue pour
    les lignes `inobtenable` du traducteur) a `ingredient_id NOT NULL` et pas de colonne `mandat`. Ne
    pas persister le mandat manager sans réconcilier les deux (un `ingredient_id` bidon serait un faux).
    Détail + garde : `check_manager.py` **35/0** (§1 chaque `ko` atteignable, §3 détenteurs par AST,
    §5 garantie structurelle) + `negatif_manager.sh` **7 mutations / 0** (les 4 contrôles + l'Écart B +
    les questions manquantes + une dispense ignorée), suite complète **2709/0 sur 36 scripts**.

77. **Un avis DÉTERMINISTE ne se stocke pas, il se RECALCULE — on ne persiste que son EFFET durable,
    le mandat, et son cycle de vie (V3, lot 4 données, migration 043, `agents/v2/manager_persist.py`)** :
    la couche données du manager avait deux choses candidates au stockage — l'AVIS (4 contrôles +
    acquitté/renvoyé) et le MANDAT qu'un renvoi produit. **Arbitrage utilisateur du 2026-09-21** : on
    ne stocke QUE le mandat. L'avis se recalcule à la lecture en rejouant `reviser_framework` (la
    fonction de production) contre le corpus tel qu'il est MAINTENANT — le manager étant PUR (aucun
    appel modèle), c'est gratuit. C'est exactement la doctrine déjà acquise pour l'actualité (#53) et
    la porte de complétude (#54) : un verdict figé à l'écriture ne peut pas signaler qu'il a vieilli,
    il validerait un dossier dont une source a été supersédée depuis (cause n°2 du #50). Le libellé du
    fichier de reprise (« le verdict rangé sur la réponse ») annonçait un tampon durable ; l'arbitrage
    l'a corrigé. Le `ManagerVerdict` complet (avec `mandat_de_recherche_id`) s'ASSEMBLE néanmoins à la
    lecture (`assemble_verdict`), quand le mandat a son id — mais il n'est jamais écrit.
    ⚠️ **La réconciliation contrat↔table (#76), en une migration ADDITIVE** : la table
    `framework_mandates` (039) est née pour le TRADUCTEUR (par-INGRÉDIENT, `ingredient_id NOT NULL`,
    pas de texte de mandat) ; le contrat `FrameworkMandate` (manager/comité) est par-QUESTION, porte un
    `mandat` exécutable + un `ticker_id`, et un cycle de vie. 043 rend `ingredient_id` NULLABLE, ajoute
    `mandat`/`ticker_id`/`statut_avant`/`statut_apres`/`consomme_at`/`entry_ids_produits`, ouvre
    l'origine à `comite`, et pose DEUX CHECK qui redisent le contrat : `forme` (par origine — un
    `ingredient_id` bidon sur un mandat manager serait un faux, #76) et `trace` (projection EXACTE de
    `_un_etat_porte_exactement_sa_trace` : un `ouvert` n'a pas de suite, un `servi` porte l'avant,
    l'après et l'instant). Les 16 lignes collecteur existantes satisfont les deux — aucune n'est
    rejetée. Éprouvé en négatif : `check_manager_persist.py §5` fait REFUSER par la base chaque forme
    interdite et ACCEPTER `comite`.
    ⚠️ **NOMMAGE** : le contrat appelle le cycle de vie `etat`, la colonne 039 l'appelle `statut` (et
    l'index partiel la lit) ; la persistance mappe `etat`↔`statut` — deux nomenclatures d'accord
    restent deux nomenclatures (#46), comme `framework_answers` garde `rang_degrade`.
    ⚠️ **VERSION** : le contrat `FrameworkMandate` ne porte pas `framework_version` (par-question,
    transient), mais la table l'exige (sans elle un mandat survit à sa question — écart V10, argument
    de #64). Une revue est pour UNE version : `persist_review` la reçoit une fois
    (`fichier.schema_version`) et l'écrit sur chaque mandat. Si un jour un pont re-valide la version
    d'un mandat, le champ devra monter sur le contrat (comme #64 l'a fait pour `FrameworkAnswer`).
    ⚠️ **IDEMPOTENCE PAR QUESTION, différente du collecteur** : un mandat collecteur est un fait
    d'historique DATÉ (deux échecs successifs = deux faits, `collecte_persist` ne dédoublonne pas) ;
    un mandat MANAGER est une requête PERMANENTE par question — re-réviser ne doit pas empiler des
    ouverts identiques. `persist_review` n'insère que si aucun mandat manager/comité OUVERT n'existe
    déjà sur `(ticker, framework, version, question)`.
    Détail + garde : `check_manager_persist.py` **17/0** (contre la vraie base, ROLLBACK, zéro résidu)
    + `negatif_manager_persist.sh` **5 mutations / 0** (idempotence, non-re-consommation, entries
    produites, fuite d'un servi dans `read_open_mandates`, dernier rempart CHECK) + l'**acceptation
    T8** `tools/acceptation_manager.{py,sh}` **6/0** (le défaut canonique #190 : un ROIC fabriqué sur
    RVMD pré-revenus → renvoi ① → mandat consommable → servi → **statut_avant `repondu` ≠ statut_apres
    `sans_objet`** = le re-run change le statut, ≥ 1 cas de bout en bout ; la réponse corrigée est
    acquittée sans rouvrir de mandat). Suite complète **2726/0 sur 37 scripts**.

78. **Tous les nombres justes, le fait FAUX — un `repondu` peut porter un chiffre CALCULÉ qu'aucune
    entry citée ne contient, et les quatre contrôles l'acquittent (V3, PREMIER PASSAGE RÉEL du
    2026-09-21, `tools/executer_chaine.{py,sh}`)** : la chaîne des six agents existait, validée hors
    ligne, et **personne ne l'avait jamais appelée** (#71 — un décideur sans producteur). Le passage
    manuel `RVMD × qualite_financiere × pre_revenus` l'a fait tourner de bout en bout contre le vrai
    modèle et la vraie base : plan #78, carte relue `fraiche` (**0 appel apparieur** — l'état de #71
    tient), corpus 40/57, **7 réponses** (4 `sans_objet`, 2 `repondu`, 1 `approxime`, 0 refus), ids
    469-475, **7 acquittements, 0 mandat manager**, coût traducteur $0,0013. La prédiction de la
    frontière gratuite (`acceptation_analyste.sh --admissibilite` : seules qf_4/qf_6/qf_7 applicables,
    qf_6 ne pouvant être qu'`approxime`) s'est vérifiée **au mot près**.
    ⚠️ **LE DÉFAUT.** `qf_7` (#475) affirmait « la guidance de dépenses opérationnelles **en
    trésorerie** pour FY2026 est de **1,81 à 1,93 MdUSD** ». L'entry citée #312 dit : guidance
    **GAAP** 2,1–2,2 MdUSD, dont 270–290 MUSD de rémunération en actions non-cash. L'analyste a
    **soustrait** (2,1 − 0,29 = 1,81 ; 2,2 − 0,27 = 1,93) et a présenté le résultat comme une
    guidance CITÉE. Balayage du corpus : aucune entry ne porte ces nombres (seul #448 porte 1,93, un
    consensus **EPS** sans rapport). Trois marqueurs auraient dû virer et n'ont pas viré — statut
    (`repondu` au lieu d'`approxime`), nature (`mesure` pour un calcul), rang (**A**, sans cran) — et
    l'appariement bas×haut (guidance basse × SBC haute) est un choix discrétionnaire non déclaré. La
    conclusion (« autonomie longue ») reste vraie dans les deux lectures : c'est **ce qui le rend
    invisible** (#46). Le manager a acquitté **correctement** : #312 EST dans le corpus et EST citée ;
    rien ne compare les nombres du verbatim à ceux de l'entry. **`feedback_garde_structure_pas_sens`
    confirmé sur donnée de production** — les contrôles gardent la STRUCTURE et la RELATION, jamais
    le SENS ; jumeau du défaut canonique #190, famille #42/#45/#47.
    ⚠️ **Le correctif est de FORME, pas de muscle (#68), et il est EN AMONT.** Muscler le contrôle ②
    (« la citation soutient-elle l'assertion ? ») aurait demandé un jugement sémantique —
    c'est-à-dire un appel modèle dans un agent PUR (#76), et une garde dont le faux positif est
    indiscernable. ⚠️ **MAIS L'ENDROIT ÉCRIT ICI D'ABORD ÉTAIT LE MAUVAIS, et c'est l'enseignement
    principal de la convention.** Le garde envisagé — *« un `repondu` ne peut porter aucun nombre
    absent de ses entries citées »* — a été **MESURÉ VERT sur le cas même qui l'a motivé** : 1,81 et
    1,93 figurent bel et bien dans l'entry #312, qui était bel et bien citée. **Une garde écrite pour
    un cas et verte sur ce cas est le pire des décors** : elle aurait été livrée, gardée, et
    parfaitement inutile. C'est `feedback_ligne_de_base_est_une_mesure` appliqué à une SPEC — la
    difficulté qu'un lot prétend fermer se **re-mesure** avant d'écrire la première ligne.
    ⚠️ **Le vrai défaut est AU GUICHET D'ENTRÉE (arbitrage utilisateur du 2026-09-21, option B).**
    L'analyste avait recopié **fidèlement** une pièce qui mentait sur son propre statut : #312 est
    `fact_financial` × `company_ir_official`, donc `mesure`, donc tier A — et sa dernière phrase est
    une soustraction. Un producteur qui CALCULE un chiffre à partir de chiffres déposés lui faisait
    hériter de l'autorité du dépôt. **16 des 161 entries `mesure` courantes étaient dans ce cas**
    (migration **044**), toutes HONNÊTES dans leur prose — elles écrivent leur calcul en toutes
    lettres ; seul le tampon était faux. Livré : `derive_nature` rétrograde en `interpretation` quand
    le `content` **annonce sa propre dérivation**, sur un **vocabulaire fermé de 11 marqueurs**
    (`annonce_une_derivation` rend le marqueur **TROUVÉ, jamais un booléen** — sans lui le motif ne
    peut pas le nommer, et un refus qui ne dit pas sur quoi condamne le producteur à deviner, #63) ;
    `content` transmis depuis **LES DEUX** sites d'appel (`store_knowledge` **et** le
    `_normalise_entry` du search-worker, qui qualifie AVANT le filtre de plancher — une garde écrite
    chez son détenteur et jamais atteinte depuis le chemin d'écriture est un décideur sans
    producteur, #71) ; contrôle **[E0]** neuf dans le pont (`nature_effective` est **DÉRIVÉE**, jamais
    déclarée — le pendant exact de [C] sur l'axe nature) et **[E]** durci, avec `nature_effective_de`
    en **détenteur unique** partagé par le pont et `assembler_answer`, qui la tenait **en ligne** : un
    jumeau qui attendait de diverger (#46). ⚠️ **Le tier n'est PAS touché** : la fiabilité est une
    propriété de la SOURCE, la nature une propriété de l'ASSERTION — le dépôt reste un dépôt, c'est
    la phrase qu'on en a tirée qui n'est pas un relevé (#50) ; une mutation du test négatif garde
    exactement ce non-mélange.
    ⚠️ **`statuts_admissibles` (#63) reste EXACT après le durcissement, vérifié et non supposé** : sur
    une question de nature attendue `mesure` le modèle peut toujours ne citer que des `mesure` ; et
    l'asymétrie tombe **gratuitement** — sur une question d'`interpretation`, un mélange rend
    `interpretation`, donc les chiffres d'appui restent citables. Un durcissement qui fermerait un
    statut sans le publier ferait retomber la question en `refus`, c'est-à-dire en silence.
    ⚠️ **UN VOCABULAIRE FERMÉ NE SE GARDE PAS CONTRE LUI-MÊME (4ᵉ faux vert, forme neuve).** Le
    parcours jeton par jeton de `check_entry_nature §5bis` est **GÉNÉRÉ depuis
    `_MARQUEURS_DE_DERIVATION`** : retirer un jeton du détenteur retire **aussi l'assert qui le
    gardait**, donc la mutation « amputer le vocabulaire » restait VERTE — et l'amputation est
    exactement la régression à craindre (la garde retamponnerait `mesure` en silence). Ce que le
    parcours garde réellement est bien plus étroit : qu'aucun jeton ne soit **inatteignable par
    construction** (une majuscule dans la liste ne matcherait jamais un `content.lower()`). L'ancre
    non circulaire est le **CORPUS RÉEL** — §7bis relit les ids que la migration 044 requalifie
    **DEPUIS le fichier** (#46, jamais une liste recopiée dans le check), les confronte au `content`
    stocké, et exige que la règle les voie toujours. **Question réemployable : cet assert peut-il
    survivre à la suppression de ce qu'il garde ?**
    ⚠️ **RETRAIT.** La ligne #475 a été **physiquement supprimée** (`DELETE`), les six autres
    conservées. La table est append-only (A1, #64) : A1 trace les **corrections d'analyse**, pas la
    pollution. Une donnée fabriquée laissée en base servirait de « corpus réel » à un test
    d'acceptation — exactement ce que `feedback_fixture_pollue_le_reel` proscrit (douze jours déjà
    payés sur ce chantier). Vérifié par recomptage : `framework_answers` = **6**, aucun `qf_7` actif.
    ⚠️ **TROIS AUTRES DIFFICULTÉS, mesurées, non corrigées** : ① **le collecteur est aveugle au corpus
    déjà détenu** — 4 des 7 mandats collecteur sont de FAUX manques (`echeancier_de_la_dette` #281,
    `clauses_de_sauvegarde` #298/#342, `politique_de_capitalisation` #292, `elements_non_recurrents`
    #304/#305, toutes présentes ET citées), ce qui dépense du web et qu'une boucle vivante
    ré-essaierait sans fin ; le correctif doit clefer sur la LIGNE DE PLAN (métrique/source/ancre),
    jamais sur la question — le collecteur est aveugle à la question **par construction** (#58).
    ② **Deux entries courantes sur une même identité** : #280 et #296 assertent toutes deux « dette
    totale RVMD au 2026-06-30 = 487,43 MUSD », `superseded_by IS NULL` toutes deux, `metric` et
    `poste_kind` **NULL** toutes deux → non clefables par un lecteur (#55/F16), donc `_current_fact_ids`
    ne peut en superséder aucune. Elles sont **d'accord** aujourd'hui, ce qui est précisément ce qui
    l'a rendu invisible (#46). Pré-existant, pas produit par ce passage ; backfill à prévoir (lignée 035).
    ③ **Corpus plafonné 40/57**, trié `source_date DESC` : 17 entries invisibles à l'analyste, sans
    rien qui garantisse qu'elles étaient hors sujet. La troncature est DITE, elle n'est pas
    instrumentée.
    ⚠️ **SAIN, et vérifié comme tel** : le chien de garde #73 a coupé exactement une ligne web à 180 s
    (comme mesuré) ; le refus `AssetImpairmentCharges` s'est reproduit **mot pour mot** comme le
    résidu de #72 l'annonçait (fractions d'exercice = propriété du dépôt) ; `long_term_debt_current`
    non fondé est JUSTE (la convertible échoit en 2033) ; et **qf_4 comme qf_6 sont fidèles ligne à
    ligne** — chaque chiffre retrouvé dans son entry.
    ⚠️ **L'invocation est versionnée et elle ÉCRIT EN PROD** : `tools/executer_chaine.sh` (réseau
    `coolify`, dépôt monté en **lecture seule** dans une instance NEUVE de l'image — jamais dans
    `portfolio-backend`, ordre des `--env-file` load-bearing), `"$@"` load-bearing pour atteindre
    `--sans-collecte` (le passage sans dépense). **Pas de ROLLBACK, c'est le but** : un mécanisme
    prouvé en transaction n'a pas tourné. L'outil imprime en clôture l'**INVENTAIRE NOMMÉ** de ses
    écrits, ids compris — c'est la clef de retrait, et c'est ce qui a permis le `DELETE` ci-dessus.
    Il refuse `DATABASE_URL`/`DEEPINFRA_API_KEY` manquantes **avant la première écriture** (#40),
    et se clôt sur : **« LE VERDICT EST À LA LECTURE, pas au code de sortie »** — exit 0 sur une
    sortie fausse, c'est exactement ce qui s'est produit.

79. **Une pièce porte DEUX dates nommées, et `source_date` cesse d'être reçue — quand deux dates sont
    structurellement indiscernables, on change la FORME de la réponse, pas la sévérité de la garde
    (V3, migration 045, `knowledge/datation.py`)** : le corpus confondait la date du **FAIT** et la
    date du **DOCUMENT** dans une colonne unique, `source_date`, que chaque producteur remplissait à
    sa façon. Mesuré sur le dossier réel RVMD × `qualite_financiere` avant d'écrire une ligne
    (`tools/montrer_dossier.sh`, lecture seule) : **6 chemises sur 14** portaient une datation
    hétérogène, et le cas discriminant est #307 — une pièce **datée du papier** (2026-08-05) battait
    #444, qui porte un fait **plus récent**. Tous les nombres justes, l'ORDRE faux, donc invisible à
    tout contrôle arithmétique (famille #42/#45/#48). ⚠️ **La cause écrite dans le fichier de reprise
    était fausse et a été corrigée** (« `edgar_feed` date à `period_end`, le chemin narratif à ce que
    le modèle déclare ») : les deux horloges vivent sur le **même** `source_type` `edgar_official` —
    relire le code avant de calibrer une dette ([[feedback_dette_perimetre_relire_code]]).
    ⚠️ **Le remède n'est pas une garde plus sévère, c'est la troisième case de #68 transposée aux
    dates.** Deux dates sont structurellement **indiscernables** : aucun `if` ne distingue « 30 juin »
    le fait de « 30 juin » le dépôt. Un producteur doit donc être *incapable de formuler* la
    confusion — d'où un constructeur par portée, qui exige ses dates par **nom** :
    `constatee(date_du_fait=…, date_du_document=…)` · `prospective(date_annonce=…, periode_visee=…)` ·
    `indatable(motif=…)`. **Vocabulaire FERMÉ, trois états, aucun défaut** (#25/#44/#54).
    ⚠️ **`source_date` est DÉRIVÉE, jamais reçue** (#46, comme `nature` depuis la 034) : `store_knowledge`
    n'accepte plus `source_date=`, il exige `datation=`. Les lecteurs (`dossier._rang`, `actualite`,
    `compute_reliability`) ne changent pas d'une ligne — c'est ce qui rend le lot additif.
    ⚠️ **TROIS ARBITRAGES DU FONDS** (rendus par l'utilisateur depuis la pratique d'un vrai fonds,
    2026-09-23) : ① on note **les deux** dates, et la mesure retenue est celle du **dernier FAIT**,
    pas du dernier papier reçu — c'est toute la règle de `constatee` ; ② une pièce prospective se
    classe à la date de son **ANNONCE**, la période visée devenant un **attribut** (`periode_visee`)
    et non sa fraîcheur — une guidance du 5 août est une information du 5 août ; ③ une note produite
    par le fonds lui-même est un **document du jour** (`date_du_fait = date_du_document = today` pour
    `synthesis_feed`, le context pack du `curator`, l'ancre de base rate), **à la condition** que
    l'état de la base sur lequel elle se fonde soit écrit à côté. Une synthèse n'hérite **pas** de la
    date de ses ingrédients : la règle de son **tier** (« un cran sous la plus faible entry citée »)
    et celle de sa **date** ne répondent pas à la même question — le tier dit à quel point on peut
    s'y fier, la date dit de quand est cette lecture. ⇢ **Résiduel #80** : la version des
    **frameworks** n'est enregistrée nulle part (mesuré : `grep framework_version` = 0 occurrence
    dans les trois producteurs de notes).
    ⚠️ `indatable` n'a **pas** de date de tri (`NULL`) : `actualite` rend alors `indeterminable` et la
    pièce perd toute élection de fraîcheur. **Perdre faute de date est honnête ; gagner sur la date
    d'une page ne l'est pas.** ⚠️ En base, `portee_temporelle IS NULL` désigne les lignes **antérieures
    à la 045** — un héritage **dénombré** (174 entries courantes), pas un quatrième état.
    **Ce que le test négatif a trouvé, et que la relecture n'aurait pas vu :**
    ⚠️ **Un assert écrit sur le cas COMMODE est aveugle au cas réel.** La mutation « une pièce
    `indatable` se fabrique une date depuis son document » est restée **VERTE** au premier passage :
    §2 n'éprouvait `indatable` que **sans** document, le seul cas où la mutation ne change rien. Or
    §3 autorise explicitement une `indatable` à NOMMER le document d'où elle vient. Assert ajouté sur
    ce cas-là ; c'est lui qui paie le fichier.
    ⚠️ **SIX producteurs recensés à la main, NEUF dans les sources.** `curator.py`,
    `base_rate_corpus.py` (×2) et `synthesis_feed.py` appelaient `store_knowledge` **sans**
    `datation=`, un kw-only sans défaut : trois crashs garantis à l'exécution, **check au vert**.
    C'est [[feedback_adressage_par_nom_exige_lecture]] — un recensement qui ne couvre qu'une partie
    du corpus refait le bug en `verdict=ok`. §5 **DÉCOUVRE** désormais les appelants par AST
    (`os.walk` + `_kwargs_de`) et le census est **bidirectionnel** : non recensés ET recensés
    disparus, deux mutations, deux directions.
    ⚠️ **Une garde qu'aucune mutation ne peut atteindre est morte, même verte** (6ᵉ faux vert) :
    après la découverte, « ce fichier appelle bien `store_knowledge` » est une **tautologie** (le
    fichier est découvert *parce que* l'appel existe). Retirée, son rôle repris par
    `require(…, 9)` + le census.
    ⚠️ **Un refus inattendu doit être un FAIL NOMMÉ, jamais la mort du script** : le helper `date_de(**kw)`
    rend `f"REFUSÉ : {e}"` au lieu de laisser l'exception tuer le script avant son bilan
    ([[feedback_bilan_par_sa_forme]]) — mesuré, une mutation le faisait.
    ⚠️ **Caveat honnête, à ne pas lire comme un gain** : sur `qf_7.tresorerie_disponible`, la règle
    met #307 et #444 **à égalité** au 2026-06-30 ; le tie-break `-id` de `dossier._rang` élit #444,
    qui couvre un fait plus **étroit**. La règle retire l'ordre FAUX ; elle ne fabrique pas un
    meilleur gagnant.
    Détail + garde : `check_datation.py` **98/0** (§6 rejoue les cas RÉELS #307/#309/#296 sur leurs
    valeurs mesurées en base, ancre non circulaire ; §7 lit l'état persisté et dénombre l'héritage au
    lieu de le tolérer en silence), `negatif_datation.sh` **28 mutations / 0 échec** avec
    satisfiabilité mesurée avant toute mutation.
    ⚠️ **RE-COLLECTE EN COURS, pas terminée** — `bash tools/rejeu_producteurs.sh`, coût zéro token
    (appels réseau seulement). Jamais un backfill par modèle : ce serait inventer des dates que
    personne n'a déposées. État MESURÉ le 2026-09-23 par `bash checks/avec_base.sh check_datation`
    §7 : **128 entrées d'héritage** restantes, **110 déjà datées** sous la 045 (départ : 174/0). Le
    rejeu ne couvre que les tickers et les producteurs déterministes qu'il énumère — le solde tombera
    quand son périmètre s'élargira, pas tout seul.

### #81 — le cours coté et sa date : une séance vide n'est pas une séance

**Le défaut, mesuré le 2026-09-23.** La re-collecte de #79 a échoué **6 fois sur 15** :
`InvalidTextRepresentationError … Token "NaN" is invalid`. Ce n'était pas une régression du lot —
`git diff HEAD~1 -- valuation_feed.py` ne montrait que la ligne `datation=constatee(...)`, et les
mêmes producteurs avaient écrit sans erreur le 2026-09-11. **Les données avaient changé, pas le
code.** Le dry-run (`persist=False`) échouait aussi : la panne était donc en AMONT de toute écriture
de connaissance — `data_service.py _db_store_m1`, l'insertion JSONB dans `market_snapshots`.

Mesure exacte, identique sur MSFT, NVDA et RVMD : **4 clefs non finies**, `m1.price.{ytd,1m,3m,6m}
_change_pct = nan`. Puis la cause, en une ligne : le fournisseur rendait **251 séances dont la
DERNIÈRE avait un `Close` vide**. Identique sur les trois titres ⟹ le fournisseur, pas le titre.
Or les quatre variations se terminent **toutes** au dernier cours : un seul jour manquant les
emportait les quatre d'un coup. Les gardes d'alors — `len(hist) < days`, `ytd.empty` — testaient la
**FORME du cadre**, jamais la **VALEUR des cours aux bornes**.

**Pourquoi `NaN` est un quatrième état muet** (#44/#47 en portent trois : calculé / non calculable /
absent). Il a la FORME d'un nombre ; il est **vrai** au sens booléen, donc `if x:` ne le distingue
pas d'une mesure ; tout lecteur le voit comme un chiffre PRÉSENT ; et il s'écrit en JSON comme le
jeton nu `NaN`, que PostgreSQL refuse. Rayon de souffle : il empoisonne **trois** consommateurs à la
fois — Postgres casse l'écriture du cache **après** que l'appel réseau a été payé, Redis le mémorise
4 h, et tout lecteur le prend pour une mesure.

**L'arbitrage du fonds (2026-09-23).** Question posée : quand le dernier cours manque, que fait un
vrai fonds ? Réponse retenue — il **marque au dernier cours coté et NOTE cette date**. Il ne laisse
pas une ligne non valorisée parce que la bande du jour n'est pas arrivée. C'est la règle de #79
transposée au prix : *la mesure est datée du dernier FAIT, pas du jour où on la lit*.

**Trois règles, trois détenteurs uniques (#46)** — `app/data_collection/m1_quantitative.py` :
- `fini(val)` — un non-nombre est une **absence**. `0.0` traverse (c'est une VALEUR mesurée) ; seuls
  `None`, les non-finis et le non-castable retombent sur `None`. Trois producteurs l'appellent.
- `serie_cotee(hist)` — une séance sans cours n'est pas une séance. Les fenêtres 21/63/126 comptent
  donc des séances **réellement cotées**, ce qui est leur sens.
- `_assainir_non_finis()` dans `data_service.py` — le **FILET**, posé sur la porte de la convention
  #8 (`DataService` = point d'accès unique). Il ne fait pas double emploi avec `fini` : celui-ci dit
  qu'un calcul déclare son absence, celui-là qu'aucun champ **futur** ne pourra injecter un
  non-nombre sans qu'on le sache. Les champs écartés sont **NOMMÉS** dans le log (#69).

**Le défaut jumeau, trouvé en mesurant le correctif.** `1y_change_pct` restait `null` après
réparation. Cause : `period="1y"` rend **251** séances et le calcul en exigeait **252**. Cette
colonne **ne pouvait donc jamais se remplir** — et son vide se lisait comme une propriété de
l'émetteur alors qu'il était une propriété du seuil. Remplacée par `_calc_window_change` : la
fenêtre EST d'un an par construction, on prend ses deux bornes cotées plutôt que de compter des
séances. Le `minimum=200` garde ce que le seuil gardait vraiment (une fenêtre tronquée n'est pas
« 1 an »). ⚠️ **Toujours se demander si une garde est FRANCHISSABLE par une donnée réelle** — sinon
c'est le 6ᵉ faux-vert déplacé du test vers la production.

**La cascade dans le dossier (#79).** `.info["regularMarketTime"]` de MSFT valait le **22/09 20:00
UTC** — la clôture de la VEILLE — pendant que `valuation_feed` datait le relevé du jour. Le défaut
de #79 vivait donc encore dans le flux de prix : un relevé simplement **rafraîchi** battait au tri
un fait réellement plus récent. Corrigé : `date_du_fait` = l'horodatage du **marché**, lu dans le
fuseau de la **place** (une clôture asiatique bascule de jour en UTC) ; `date_du_document` =
aujourd'hui. Détenteur unique : `valuation_feed._date_du_fait`.

**Gardes.** `check_cours_cote.py` **82/0** — §3 rejoue la forme MESURÉE en production (251 séances,
la dernière vide) ; §6 prouve le filet par un **couple discriminant** (la charge assainie passe
`json.dumps(allow_nan=False)`, la charge brute le fait échouer — littéralement ce que Postgres
exigeait) ; §7 **découvre par AST** toute fonction lisant une cellule et exige qu'elle passe par
`fini`. `negatif_cours_cote.sh` **30 mutations / 0 échec**, satisfiabilité mesurée d'abord.

**Ce que le test négatif a trouvé et que la relecture n'aurait pas vu** (trois faux verts, tous
dans le check lui-même) :
- deux mutations tuaient le script **avant son bilan** : `logs[0]` sur une liste vide quand le filet
  est désarmé. Un assert se lit par un accès TOLÉRANT, sinon il ne juge rien ;
- `b.check("6" in logs[0], …)` restait **VERT** avec un décompte faux : le chemin
  `m1.financials_3y.2026.fcf` contient déjà un « 6 ». Un décompte se lit **avec son unité**
  (`"6 champ(s)"`), jamais comme un chiffre nu dans une chaîne qui contient d'autres chiffres.

⚠️ **Non traité, noté** : FMP rend **403 Forbidden** sur `analyst-estimates` pour les trois tickers
(clef rejetée) — `eps_estimates` est donc vide en production. Sans rapport avec ce lot.

### #82 — `qualite_info` : une mesure a plusieurs AXES, et un axe ne se fond jamais dans un scalaire

**Ce que la capacité ajoute (V3, lot 6 maillon 1, `agents/v2/qualite_info.py` + contrat
`qualite_info_schema.py`).** `qualite_info` cesse d'être un `float` posé par le modèle (`RiskMatrix`)
pour devenir une **dérivée mécanique** des `framework_answers`, recalculée à la lecture (#53/#54),
**une mesure par (framework, version)**. Aucune migration : la stocker figerait un verdict d'avant le
prochain événement matériel (cause n°2 du #50).

**Les quatre arbitrages du fonds, rendus par l'utilisateur (2026-09-25) — chacun est un jugement de
comité d'investissement, pas un défaut technique :**
- `sans_objet` → **HORS base**. Un fonds qui constate qu'une question n'a pas d'objet (rentabilité du
  capital pour une biotech pré-revenus) ne se pénalise pas : il la sort du dénominateur (et à terme la
  **remplace** — le mécanisme de `substitut` existe déjà dans le contrat). Tout hors objet ⟹ 3ᵉ état
  nommé `aucune_question_applicable`, **jamais un 0** qui se lirait « dossier de mauvaise qualité »
  là où la vérité est « ce cadre ne s'applique pas ici » (#44).
- `repondu` et `approxime` → **même crédit de STATUT**. La moindre qualité d'une approximation est
  DÉJÀ portée par son rang (le cran dégrade A → A−, `project_synthesis_tier_rule`) ; la décoter une
  2ᵉ fois au statut compterait deux fois la même chose (#46).
- le tier → **PUBLIÉ** (`rang_moyen`), **jamais fondu dans le scalaire**. La spec §7 range le rang
  moyen comme ingrédient SÉPARÉ. Le fondre dans `score` recombinerait des axes en un scalaire
  (interdit #50) et compterait deux fois le plancher (qui garantit déjà le tier minimum). Le comité
  lit la solidité des sources À CÔTÉ du score ; `rang_moyen` ne se compare qu'à framework + version
  égaux (écart V9). **L'assert qui aurait vu une fusion** : une réponse PÉRIMÉE contribue 0 au score
  ET compte quand même dans `rang_moyen` (fraîcheur et solidité sont deux axes) — `check_qualite_info §3`.
- `perimee`/`indeterminable` → **crédit 0 pour la décision du jour**, mais la réponse n'est jamais
  supprimée : une information périmée ne fonde pas une décision fraîche (il faut l'actualiser), mais
  l'historique garde sa valeur pour lire les trajectoires. C'est le SCORE qui décote, pas la donnée
  qui disparaît. `indeterminable` reste COMPTÉ à part (#53) : son remède est « rendre datable », pas
  « re-collecter plus récent ». Détenteur unique du crédit d'actualité : `FACTEUR_ACTUALITE` (contrat).

⚠️ **Le point de méthode : la composition de la BASE est garantie par le CONTRAT, pas par la
dérivation — et c'est une force qui se paie au test négatif.** Le validateur `_coherence` recalcule
`base` depuis les compteurs (`sans_objet` exclu, `non_fondable` inclus) et lie `rang_moyen`/`score`/
`etat` entre eux. Toute mutation de la dérivation qui dévierait de cette composition fabrique un
`QualiteInfo` **invalide** → Pydantic LÈVE → « script mort », un autre canal que « rouge sur
l'assert ». Ces garanties (§1①/§1④/§2/présence de `rang_moyen`) ne sont donc **pas mutées** — comme
`negatif_manager.sh` n'attaque pas ses asserts structurels : elles sont tenues par construction, et
le négatif ne mute que les décisions RÉELLES de la dérivation (crédit, actualité, rang, regroupement)
+ la règle chez son détenteur (`FACTEUR_ACTUALITE` dans le contrat, #46).

⚠️ **`rang_moyen` ne convertit jamais un tier en nombre [0,1]** : il moyenne la POSITION dans le
vocabulaire ordonné `Tier` (lu par `get_args`, détenteur unique de l'ordre), puis revient à
l'étiquette. Une table tier → nombre aurait divergé de `RELIABILITY_TABLE` au premier tier ajouté (#46).

**MESURÉ sur la vraie base** (`bash tools/montrer_qualite_info.sh RVMD`, lecture seule, gratuite) :
`defendabilite` **0,00** (5 non fondables → à collecter) · `qualite_financiere` **0,00** (les 2 seules
réponses applicables sont périmées → à rafraîchir, 4 sans objet hors base, rang moyen A− publié). Deux
mesures **vraies et lisibles** : le 0 dit *pourquoi*, et le remède se lit dans la décomposition.
Gardes : `check_qualite_info.py` **26/0** + `negatif_qualite_info.sh` **6 mutations/0** ·
`tools/montrer_qualite_info.sh` (producteur exercé sur données réelles, #71) · suite **3194/0 sur 44
scripts**. ⚠️ **Ce maillon livre la MESURE, pas encore l'ÉCRAN ni l'ACTION** : les 3 niveaux de
drill-down et l'acquitter/renvoyer tracé (A7, migration à venir) sont la suite du lot 6.

### #83 — « peut-on décider ? » : un manque se NOMME avec sa cause, et la cause appartient à celui qui a échoué

**Ce que la capacité ajoute (V3, lot 6 maillon 2, `agents/v2/parcours.py`, contrat `parcours_schema.py`,
migration 047).** Les trois niveaux de drill-down (`GET /v2/tickers/:id/dossier`, `/frameworks/:fid`,
`/frameworks/:fid/q/:qid`), tout recalculé à la lecture, et l'ALERTE en tête de la page d'un titre.

**La logique de fonds (arbitrage du comité n°3, 2026-09-25).** Un analyste qui présente un dossier
incomplet ne dit pas « 5 trous » : il dit, question par question, ce qui manque et pourquoi — parce que
le comité ne réagit pas pareil à « la donnée n'est pas publiée » (on décide sans), « la base était en
panne » (on relance avant de décider) et « ça n'existe pas pour une biotech » (on reformule la
question). D'où trois causes de collecte, **déclarées par l'exécuteur au moment où il échoue**
(`cause_manque_schema`, colonne `framework_mandates.cause`) — jamais relues dans la prose du motif,
ce qui serait un jumeau du producteur. Mesuré à la reprise de l'historique : **12 des 28** échecs de
collecte RVMD étaient des pannes de notre outil (budget 180 s, sortie non conforme), jusque-là
indiscernables de « rien de publié ». Un temps épuisé est `source_indisponible`, jamais
`recherche_epuisee` : l'analyste coupé en route n'a pas conclu.

⚠️ **Détenteur unique de l'assemblage.** `servir_memo` et `servir_qualite_info` recopiaient la même
plomberie et divergeaient déjà (ingrédients chargés ou non) ; ils passent par `charger_etat_dossier`.
L'unification a fait voir un 2ᵉ écart : les deux jugeaient l'actualité contre l'ancre BRUTE, la porte
de complétude contre `ancre_substantielle` — un 8-K de pure forme aurait périmé la note sans périmer
la readiness (et contredit l'arbitrage n°2). ⚠️ Un renvoi recalculé sans mandat ouvert est NOMMÉ
`renvoi_a_emettre`, jamais complété par un id inventé (Écart B). ⚠️ Préséance de la cause affichée :
la panne passe devant « rien de publié », qui passe devant « aucune source » — on montre d'abord ce
qu'on peut encore obtenir.

⚠️ **Le point de lecture est gardé comme du code** : l'écran de niveau 3 porte un `data-champ` par
champ terminal de `FrameworkAnswerServie` (39), et `check_parcours` §7 exige la bijection sur le JSX
**dépouillé de ses commentaires** ; il vérifie aussi que l'alerte précède tout le reste. Le frontend est
monté en `/frontend` par `run_all.sh` et par le harnais (`WITH_FRONT=1`, préfixe `FRONT:`).

**Trois faux verts trouvés par le test négatif, pas par la relecture :** (1) l'ordre des méthodologies
comparé à l'objet même que l'assembleur reçoit — une mutation qui le trie trie aussi la référence ;
l'ordre attendu se relit dans le FICHIER YAML ; (2) `check_collecte_persist` « CHECK origine » était
refusé en réalité par `forme` depuis la 043 (PostgreSQL teste les CHECK par ordre alphabétique) —
`_rejette` exige désormais la **contrainte nommée** ; (3) le harnais remplace la 1ʳᵉ occurrence : une
ligne dupliquée dans deux fonctions se mute là où on ne l'attend pas.

Gardes : `check_parcours.py` **63/0** + `negatif_parcours.sh` **21/0** · `negatif_047.sh` **3/0** ·
`check_collecteur` / `check_collecte_executor` (cause par site d'échec, 9 + 37 mutations) ·
`tools/montrer_parcours.sh RVMD [--json …]` (lecture gratuite des 3 niveaux réels). Suite **3276/0 sur
45**. Déployé `7af7276`/`75fe521`, vérifié dans le conteneur et par capture headless regardée.

### #84 — le procès-verbal du comité : une acceptation se SIGNE, se MOTIVE, et TOMBE d'elle-même

**Ce que la capacité ajoute (V3, lot 6 maillon 3, `agents/v2/comite.py`, contrat `comite_schema.py`,
migration 048).** Les deux gestes du comité (spec §8.2) au niveau 3 du parcours — ACCEPTER une réponse
telle qu'elle est, RENVOYER la question en recherche — chacun inscrit à un procès-verbal (A7).
`POST /v2/tickers/:id/frameworks/:fid/q/:qid/{acquitter,renvoyer}` rend le niveau 3 recalculé.

**La logique de fonds (arbitrages du comité n°1 et n°2, 2026-09-25).** Un comité qui passe outre une
faiblesse écrit qui, quand, sur quelle version du dossier et pourquoi — pour relire la décision six mois
plus tard ; et une acceptation cesse de valoir dès qu'un fait important est publié après elle. D'où :
- un PV **append-only** (ni UPDATE ni DELETE, même au propriétaire) : une décision nouvelle s'AJOUTE, la
  plus récente sur une question est la position du comité ;
- l'acceptation porte sur **une réponse précise** (`answer_id`) : si l'analyse est refaite, le comité n'a
  pas lu la nouvelle → `tombee_reponse_remplacee` ;
- sa validité se **recalcule à la lecture** (`servir_acceptation`, détenteur unique), jamais stockée :
  `en_vigueur` · `tombee_reponse_remplacee` · `tombee_fait_nouveau` (le fait est NOMMÉ) · `non_verifiable`
  (EDGAR illisible ⟹ on ne SAIT pas, #49 — ni en vigueur ni tombée, et ça ne fonde pas une décision) ;
- « publié après » se juge au **jour de dépôt EDGAR, lu à New York** : un dépôt d'un jour postérieur à la
  décision fait tomber ; du jour même, aussi, sauf si c'est le fait que le PV cite comme connu ; d'un jour
  antérieur, jamais (il était public quand le comité a tranché). On parcourt TOUS les dépôts substantiels
  récents — deux faits du même jour ne se départagent pas par l'ordre du flux ;
- même ancre que l'actualité et la porte (`ancre_substantielle`) : un 8-K de pure forme ne fait rien tomber.

**Ce que le comité change dans le dossier.** Une acceptation en vigueur retire la question de l'alerte
« peut-on décider ? », même non fondée ; tombée, elle l'y remet **en disant pourquoi**
(`Manque.acceptation_tombee`). Le niveau 1 dit quand la complétude repose sur le comité (« dont N
acceptée(s) par le comité malgré leur faiblesse ») ; les décomptes comité / contrôle qualité restent
**séparés** (deux acteurs, jamais fondus). ⚠️ `qualite_info` n'est PAS touchée : accepter une réponse
faible ne rend pas l'information meilleure (axes séparés, #50/#82).

**Choix de conception pris « comme un vrai fonds », CONFIRMÉS par l'utilisateur le 2026-09-26 (arbitrages
B-E) :** accepter ARRÊTE la recherche en cours sur la question (mandat `abandonne`, jamais supprimé, id
gardé au PV) ; renvoyer REMPLACE la recherche en cours par la consigne du comité ; un fait publié AVANT le
jour de la décision ne la fait pas tomber même si notre écran ne l'avait pas montré ; le signataire est un
nom saisi librement (pas d'identification des membres) ; renvoyer emprunte `persist_mandate` (origine
`comite`) — le bouclage le consomme comme un renvoi du manager, aucun chemin parallèle (#46).

**Trois faux verts trouvés par le test négatif :** (1) le cas « fuseau de New York » n'était pas
discriminant — décidé à 22 h NY contre un 8-K du lendemain, UTC et NY donnaient le même verdict ; le cas
discriminant est un dépôt du JOUR NY de la décision, qui est « la veille » en UTC ; (2) une mutation de la
position tuait le script avant son bilan (le contrat du niveau 3 levait) — le refus est désormais un FAIL
nommé ; (3) deux mutations de `negatif_parcours.sh` étaient devenues CADUQUES (motif absent) après le
branchement — un harnais qui remplace un motif exact se relit après chaque modification du module muté.
⚠️ **Un PV append-only ne s'éprouve pas en production par une vraie décision** : elle y resterait pour
toujours. Le déploiement a été vérifié par les chemins de REFUS (422 motif blanc · 409 réponse d'une autre
question · 404 question inconnue) et la persistance en ROLLBACK.

Gardes : `check_comite.py` **57/0** + `negatif_comite.sh` **21/0** · `check_comite_persist.py` **22/0**
(vraie base, ROLLBACK, zéro résidu) + `negatif_comite_persist.sh` **6/0** · `negatif_048.sh` **14/0** ·
suite **3355/0 sur 47**. Déployé `8adbbce`, vérifié dans le conteneur et par capture headless regardée.

### #85 — la note de comité reprend ce que le comité a RETENU, et le dit

**Arbitrage A, rendu le 2026-09-26.** Ce que fait un vrai fonds : le mémo de comité reprend ce sur quoi
le comité s'est appuyé pour décider, y compris une information retenue en connaissance de sa faiblesse —
mais marquée comme telle. Une note qui l'omet contredit l'alerte (qui la compte réglée) ; une note qui la
publie sans mention la fait passer pour contrôlée. Les deux sont des faux.

**La règle (`projection_memo._retenue`, contrat `RetenueParLeComite`).** Une réponse NON acquittée par le
contrôle entre dans la note SSI la dernière décision du comité sur la question est une acceptation, EN
VIGUEUR aujourd'hui (recalculée, #84), portant sur CETTE réponse (`answer_id`). Le point porte alors
`retenue_par_comite` = l'acceptation servie + la **faiblesse relue à la revue du jour** (`motif_revue`,
#77 — pas le souvenir du jour de la décision). Une réponse acquittée par le contrôle n'est JAMAIS marquée
« retenue malgré » (le contrat le refuse : ce serait inventer une faiblesse). La rubrique dit combien de
ses points reposent sur le comité ; `reponses_non_acquittees` ne compte plus les retenues.

**Un détenteur unique d'assemblage : `memo_de_l_etat(etat)`.** Cinq sites (endpoint, `servir_memo`,
`montrer_parcours`, deux checks) recopiaient `projeter_memo(… lues=[AnswerLue(…)])` : ajouter le comité
aurait fait cinq endroits où l'oublier. `projeter_memo` exige désormais `comite=` sans valeur par défaut
(`feedback_optional_schema_gate`), et `check_comite` §4bis vérifie qu'aucun module de `app/`/`tools/`
ne l'appelle en dehors de `projection_memo.py`.

**Faux verts trouvés par le test négatif :** une mutation « le comité passe avant le contrôle » tuait le
script avant son bilan (le contrat levait dans l'appel non protégé du §4) — `memo_de` du check nomme
désormais le refus et continue ; quatre mutations de `negatif_memo_projete.sh` étaient CADUQUES après le
refactor (encore : un harnais par motif exact se relit après chaque modification du module muté).
⚠️ Le rendu d'un point retenu n'a **jamais été vu sur une vraie décision** : le PV de prod est vide, et on
n'en fabrique pas une pour le verdir (`feedback_append_only_verif_par_refus`).

Gardes : `check_comite.py` **71/0** + `negatif_comite.sh` **35/0** · `negatif_memo_projete.sh` **25/0** ·
suite **3369/0 sur 47**. Déployé `4316222`, vérifié dans les deux conteneurs et sur le payload réel.

### #86 — un sigle n'est pas une identité : tout agent qui cherche pour un émetteur reçoit sa raison sociale et son CIK

**Le défaut (mesuré le 2026-09-25, plan 103).** Le traducteur ne recevait que « RVMD » ; il a planifié la
défendabilité de Revolution Medicines sur RVU120 / CDK8/19 — les programmes de **Ryvu Therapeutics**. Le
collecteur web, qui demandait « Pour l'entreprise RVMD… », a cherché et PERSISTÉ au dossier RVMD cinq
pièces sur des concurrents de Ryvu (#665-667, #671, #672). L'alerte a tout rendu visible : 5 « recherches
épuisées » sur la mauvaise société.

**Ce que fait un vrai fonds.** Une demande de recherche ne s'adresse jamais sur un sigle : elle nomme la
raison sociale et un identifiant non ambigu (ISIN, CIK). Le même sigle existe sur plusieurs places.

**La règle.** `edgar_feed.identite_de_l_emetteur(conn, ticker_id)` = **détenteur unique** de « qui est ce
titre ? » (`symbole_de_marche` #11 → registre SEC `company_tickers.json` : CIK + `title`). Consommateurs :
- `traducteur.contexte_traducteur(…, emetteur=)` — **requis, sans défaut** ; le contexte porte
  `entreprise: {raison_sociale, symbole, cik_sec}` et la consigne dit « l'entreprise est celle de la
  raison sociale, jamais celle que suggère le sigle ». `traduire()` résout l'identité AVANT la dépense ;
  sans elle, il lève (on ne planifie pas sur un sigle) ;
- `collecte_executor.construire_requete_web(ligne, emetteur=)` — requis ; `collecter_un(…, emetteur=)`
  requis mais NULLABLE : `None` (registre injoignable) ⟹ la ligne web devient un **échec nommé → mandat**,
  le search-worker n'est pas appelé. `executer_plan_reel` résout une fois par plan.
⚠️ Une garde de SENS est impossible (`feedback_garde_structure_pas_sens`) : le modèle peut encore se
tromper de produits en ayant le bon nom. La garde est de FORME (l'identité voyage, requise) ; la preuve
de sens est la LECTURE du plan en texte (`tools/acceptation_traducteur.sh`, cas RVMD × defendabilite,
signal « aucun marqueur Ryvu »). ⚠️ Agent au 4ᵉ ticker : l'analyste et le manager lisent des pièces, pas
un sigle — non touchés.

Gardes : `check_traducteur` **21/0** + `negatif_traducteur.sh` **12/0** (dont 1 mutation caduque depuis
le lot 5, réparée) · `check_collecte_executor` **100/0** + `negatif_collecte_executor.sh` **39/0** ·
`check_bouclage` 27/0 · suite **3377/0 sur 47**. Déployé `e449d3f`. Acceptation réelle (DeepSeek) :
plan RVMD × defendabilite sur les inhibiteurs de RAS, 0 marqueur Ryvu.

⚠️ **Amendement du 2026-09-26 (arbitrage utilisateur) — le CIK n'entre PAS dans le mandat WEB.** Un
numéro de déposant est la clef des sources STRUCTURÉES (EDGAR, où `resolve_cik` s'en sert déjà) ; dans
une recherche de presse ou de site d'émetteur, il ne ramène pas de contenu de qualité — un analyste
nomme la société, il ne cherche pas son numéro. `construire_requete_web` nomme la **raison sociale** et
le symbole, et consigne « formule tes recherches avec la raison sociale, jamais avec le sigle seul ». Le
contexte du TRADUCTEUR garde le CIK (il ne cherche pas, il planifie ; mesuré : aucune ligne du plan 130
ne le recopie). Garde : `check_collecte_executor` §5 (aucun CIK dans le mandat) + mutation (40/0).

### #87 — une pièce d'une autre société sort du dossier, et la trace reste

**Ce que ferait un vrai fonds (arbitrage du 2026-09-26, « c'est normal en phase de debug »).** Un
document classé par erreur dans le dossier d'une valeur n'y reste pas — l'analyste qui le relirait
prendrait la concurrence de Ryvu pour celle de Revolution Medicines — mais il n'est pas détruit : il part
au registre des pièces écartées, avec qui, quand, pourquoi.
**Forme, pas garde** : écarter DÉPLACE la ligne (`pieces_ecartees`, migration 049) au lieu de poser un
drapeau — tous les lecteurs filtrent `superseded_by IS NULL`, un drapeau neuf exigerait que chacun
apprenne à le lire, et un lecteur oublié ferait fuir la pièce. `superseded_by` n'est PAS employé : il dit
« remplacée par une version plus récente du même fait » (#43), ce qui serait faux. La pièce est gardée
en JSONB (pas de jumeau de schéma de `knowledge_entries` à tenir, #46). Écarter est un acte HUMAIN : le
rôle applicatif ne fait que lire le registre.
⚠️ **Une garde redondante avec une clé étrangère est une garde qu'aucune mutation n'atteint** (6ᵉ faux
vert) : la 1ʳᵉ version de `049/K3` comptait les rattachements restants — la mutation « les laisser »
a été refusée par `question_coverage_entry_id_fkey` avant K3. Garde retirée, le test négatif éprouve la
FK nommément.
⚠️ Non écartés, et c'est voulu : les demandes de recherche du plan 103 (mandats 586-595, rédigés sur
Ryvu) — le parcours ne lit que le DERNIER plan par question (plan 130), elles sont de l'historique inerte ;
les anciennes réponses #597/#599-601 — remplacées par la nouvelle analyse (lignée append-only, A1).

### #88 — un jugement fondé sur des faits vérifiés est une réponse directe

**Le défaut (mesuré le 2026-09-26, RVMD × defendabilite, plan 130).** mo_1/3/4/5 (« qu'est-ce qui empêche
un concurrent de capter ce profit ? »…) attendent une assertion de nature `interpretation`. L'analyste a
répondu `repondu` en citant des pièces `mesure` (brevets datés, stade clinique) ; le pont [E] exigeait
l'ÉGALITÉ `nature_effective == nature_attendue` et a refusé les 4 — alors que `statuts_admissibles`
leur avait ouvert `repondu`. Le modèle ne voit pas la nature des pièces (#59) : il ne pouvait ni savoir
ni éviter. Quatre questions sans réponse (#63, erreur symétrique).
**Arbitrage de l'utilisateur (2026-09-26), rendu comme un vrai fonds** : dans un mémo de comité,
l'analyste répond à une question de jugement en citant ses faits ; un jugement appuyé sur des faits
vérifiés vaut autant qu'un jugement qui cite une opinion extérieure, sinon mieux. La nature attendue
`interpretation` décrit l'ASSERTION demandée, pas une exigence sur ses PIÈCES : elle PERMET des opinions
(d'où ses planchers plus bas), elle n'OBLIGE pas à en citer. L'exigence inverse reste entière (#78) : une
question de MESURE ne se satisfait que d'une fondation entièrement mesurée.
**La règle** : `frameworks.nature_satisfait(effective, attendue)` — **détenteur unique**, lu par le pont
[E] ET par `analyste.statuts_admissibles` (qui interroge `nature_effective_de` sur chaque pièce seule
plutôt que de comparer les natures brutes). La porte et le pont divergeaient déjà : c'est le défaut.
⚠️ **Conséquence assumée** : une question de jugement dotée d'une source citable a désormais toujours une
réponse recevable — la branche « corpus citable, aucune réponse recevable » ne s'atteint plus que sur les
questions de mesure (fixture de `check_analyste` §8 refaite en deux passages, un par cause de mort).
**Mesuré contre le vrai modèle** (`executer_chaine.sh RVMD defendabilite pre_revenus --sans-collecte`) :
**0 refus** (4 avant) ; mo_1 `repondu` A, mo_2 `repondu` A, mo_3/mo_4 `approxime` A−, mo_5 `repondu` A,
mo_6 `sans_objet` ; 6 acquittements ; réponses #689-694, relues contre #673/#679/#694/#695/#696 :
**fidèles** (dates de brevets, BTD du 2026-09-14, noms des essais, « 5 à 19 ans » présenté en approximation).
Gardes : `check_framework_contract` (+3 passages [E] sur question de jugement) + négatif **24/0** (dont la
mutation [F] caduque depuis #76, réparée) · `check_analyste` + négatif **32/0** (dont 2 mutations caduques
depuis #78, réparées — l'une désormais chez son détenteur `nature_effective_de`) · suite **3383/0 sur 47**.

### #89 — créer un framework, c'est décider ce qui ROUVRE chacune de ses questions

**Arbitrages du 2026-09-26, rendus comme un vrai fonds.** Le jour d'une publication, l'analyste lit le
communiqué et écrit une note flash : quels points de la thèse sont touchés. Il ne refait pas tout le
dossier à chaque communiqué, et il ne laisse jamais un point touché affiché comme à jour. D'où : un
financement ne rouvre que les questions de financement (qf_4, qf_7) ; des résultats conformes rouvrent
les chiffres et la trajectoire de la barrière, pas son mécanisme (Q1) ; un profit warning rouvre la
défendabilité selon sa CAUSE — « l'entreprise ou le secteur ? », cause non dite = concurrentielle (Q2) ;
dans le doute on rouvre large, le comité referme avec un motif écrit (Q3) ; une première approbation
fait PROPOSER le reclassement de l'entreprise, le comité valide (Q4) ; une position détenue dont un
pilier est rouvert passe sous revue (Q5). Détail : `roadmap/V3/04-taxonomie-evenements.md`.

**La règle.** `frameworks.yaml` porte un catalogue `types_evenement` (portée `questions_declarees` /
`toutes` / `aucune`) et, sur CHAQUE question, `rouverte_par` — **requis, sans défaut** : un défaut vide
rendrait « rien ne la rouvre » indiscernable de « on a oublié », et la question resterait à jour après
n'importe quel communiqué (`feedback_optional_schema_gate`). Le pont refuse un type absent du catalogue
([Q] — une faute de frappe ne rouvrirait jamais rien), un type de portée `aucune` ou `toutes` listé par
une question ([Q]), et une table de forme qui produirait un type hors catalogue ou un `a_qualifier` qui
ne serait pas de portée `toutes` ([R]). Ajouter une méthodologie reste une opération de DONNÉES.

**L'horloge est PAR QUESTION** — c'est le fond de la convention, et il a été trouvé en MESURANT avant
de coder. L'ancre unique (« le dernier fait substantiel ») fabriquait deux erreurs : un financement
périmait la barrière brevetaire de RVMD ; et le correctif naïf — « un financement ne périme pas le
moat », jugé contre ce même dernier fait — aurait rendu À JOUR la défendabilité que l'approbation FDA
de la VEILLE devait rouvrir. Une fausse fraîcheur produite par une règle juste appliquée à la mauvaise
horloge. `evenements.ancre_de_la_question(lookup, rouvrent=types_qui_rouvrent(fichier, qid))` rend le
dernier dépôt d'un type qui rouvre la question ; `frameworks.types_qui_rouvrent` est le **détenteur
unique** de l'union « types déclarés ∪ types de portée totale ». Branché au seul assembleur
(`parcours.charger_etat_dossier` : réponses servies, position du comité — donc note de qualité, note de
comité, alerte) et à l'endpoint de décision du comité (le PV cite le dernier fait qui rouvre la
question). ⚠️ L'historique consulté est désormais COMPLET (`material_anchor_for_ticker`) : avec une
fenêtre de 10 dépôts, un type rare aurait rendu « aucun » là où l'on ne sait pas — sans appel réseau de
plus (le flux est en cache). ⚠️ Un `none` né du filtre porte une phrase (`filtre`) : sans elle le motif
aurait dit « l'émetteur n'a publié aucun 8-K ».

**La FORME n'est pas la SUBSTANCE.** `types_du_depot` ne qualifie que ce que l'item 8-K décide (2.03
financement, 2.01 périmètre, 2.02 résultats…) ; 8.01, 7.01 seul, 1.01 sans obligation ni émission,
un 6-K sans item, un item inconnu sont `a_qualifier` — portée totale tant que la note flash (maillon 2)
ne les a pas lus. 7.01 et 9.01 sont accessoires d'un item décidé. ⚠️ Conséquence assumée : aujourd'hui
un 8.01 anodin rouvre tout. ⚠️ Limite nommée : les événements EXTÉRIEURS à l'émetteur (concurrent,
régulateur sectoriel) sont invisibles — sprint de design à venir, à partir des frameworks d'analyse
concurrentielle.

Gardes : `check_evenements.py` **38/0** (formes RÉELLES RVMD/NVDA/MSFT ; couple discriminant §3 ;
branchement tenu en AST, parce que sur un flux où le dernier fait rouvre tout l'ancre unique donne le
même verdict) + `negatif_evenements.sh` **13/0** ; `check_frameworks_definitions.py` **54/0** (spec
§4.1.1/§4.2.1 confrontée colonne « Rouverte par ») + `negatif_frameworks_definitions.sh` **31/0**.
⚠️ Une promesse écrite avant de coder était fausse (« retirer le 26/08 rend le moat à jour » : le 8-K du
14/04 porte aussi un 8.01) — re-mesurée, remplacée par le couple discriminant.

### #90 — la note flash : on LIT le communiqué que la forme ne qualifie pas, et on cite ce qu'on a lu

**Ce que fait un vrai fonds (arbitrages Q2/Q3 du 2026-09-26, `04-taxonomie-evenements.md`).** Le jour
d'une publication, l'analyste lit le communiqué et écrit une note flash : de quel type d'événement il
s'agit, passage à l'appui. Il ne la réécrit pas — le communiqué ne change pas — mais il la relit quand
la grille de lecture change.

**Le défaut que la capacité ferme (mesuré le 2026-09-26).** Au maillon 1 (#89), tout ce que la forme
ne décide pas est `a_qualifier` et rouvre TOUT : 23 dépôts RVMD, 14 NVDA, 17 MSFT. Sur RVMD, le
communiqué FDA du 26/08 périmait qf_6 (choix comptables) ; lu, il ne rouvre que la défendabilité —
qf_6 redevient à jour, la note de qualité financière passe de 0,00 à 0,50. Chez NVDA, l'accord de
rachat de Hugging Face (8.01 du 02/09) est un changement de PÉRIMÈTRE que la forme ne voit pas (l'item
2.01 ne viendra qu'à la clôture) ; chez MSFT, la présentation des nouveaux segments (7.01) est lue comme
de la routine.

**La règle (`agents/v2/note_flash.py`, contrat `note_flash_schema.py`, migration 050).**
- **Ce qu'on lit** : la soumission EDGAR complète (`<accession>.txt`), dont chaque document porte son
  type SEC — le formulaire et ses communiqués EX-99 seulement (jamais un acte EX-1/4/5/10 ni le XBRL),
  sans l'en-tête XBRL masqué ni la page de garde ; budget borné, troncature DITE et persistée.
- **Ce que le modèle voit** : l'entreprise par sa raison sociale (#86), la forme du dépôt, le texte, et
  le catalogue par identifiant + libellé — JAMAIS la portée ni ce que rouvre un type : il dit ce qui
  s'est passé, pas combien de questions il veut rouvrir (#59, aucun levier sur l'exigence).
- **Ce que le code fixe** : le modèle dit `surprise` + une cause ; le code dérive `surprise_<cause>`,
  cause non dite ⟹ `surprise_concurrence` (Q2 ne dépend pas de la mémoire du modèle, #57). Le pont
  vérifie que chaque type est au catalogue proposé et que chaque passage (et passage de cause) est une
  citation LITTÉRALE (casse, espaces, guillemets typographiques normalisés — rien d'autre). Un refus est
  renvoyé UNE fois au modèle, puis la note est refusée et RIEN n'est écrit : le dépôt reste
  `a_qualifier`, il rouvre tout. Un échec ne devient jamais « ne rouvre rien ».
- **Ce qui change au point de lecture** (`evenements.types_du_depot`) : une note ne remplace QUE la part
  `a_qualifier` — un 8-K « 1.01 + 2.03 + 8.01 » reste un financement quoi que dise la note de son 8.01.
  `ancre_de_la_question(…, qualifications=)` est REQUIS, sans défaut (un lecteur qui l'oublierait
  rouvrirait tout en silence, puisque c'est aussi l'état d'un dépôt non lu) ; son seul producteur est
  `qualifications_de_l_emetteur`, branché aux deux points de lecture (assemblage du dossier, PV du
  comité) — tenu en AST. Le motif d'actualité dit « rouvre au titre de : X (note flash du … : « … ») ».

**La version du CATALOGUE n'est pas celle des méthodologies** (`types_evenement_version` dans
`frameworks.yaml`, champ requis du contrat). Trouvé en LISANT les six premières notes RVMD : deux fautes
de sens, toutes deux dues au vocabulaire — « Publication de résultats conforme aux attentes » se lisait
« résultats cliniques » (#71), et un succès de phase 3 était rangé en « écart aux attentes » (#69), ce
qui rouvrait toute la qualité financière. Le remède est de DONNÉES (libellés : résultats FINANCIERS ;
essai qui atteint son objectif = réglementaire favorable ; une surprise est un écart FINANCIER), pas une
garde : aucun contrôle ne décide qu'un passage justifie un type (`feedback_garde_structure_pas_sens`).
Mais les notes sont immuables, une par `(dépôt, version)` : sous `schema_version`, relire deux 8-K aurait
invalidé toutes les réponses des méthodologies. Séparées, un changement de libellé fait RELIRE les
dépôts (`a_relire`) sans toucher aux réponses ; une note d'une ancienne version compte encore tant
qu'elle n'est pas relue. Relues sous 1.1.0 : 6/6 justes, 0 refus.

⚠️ **(Levé par #91)** ~~Ce qui n'est PAS fait~~ : la note flash ne tournait pas d'elle-même — `tools/rediger_notes_flash.sh
TICKER [--ecrire]` (lecture gratuite par défaut) est le seul appelant. La brancher au flux (chaîne
d'analyse, ou tâche quotidienne sous `v2_auto_enabled`) est le pas suivant. Fenêtre par défaut : 400
jours ; les `a_qualifier` plus anciens restent non lus (ils ne pèsent que s'ils sont postérieurs aux
pièces d'une réponse).

**Faux verts trouvés par le test négatif :** (1) retirer l'en-tête XBRL restait VERT sur un 8-K — le
découpage au premier item le rendait redondant ; un 6-K, qui n'a jamais d'item, est le cas
discriminant (même soumission réelle présentée en 6-K) ; (2) la mutation « dépôt mixte » rougissait sur
l'assert du dépôt entièrement décidé — deux décisions, deux mutations ; (3) une note mal encodée (JSON
en chaîne) était refusée par la base mais tuait le check avant son bilan — écriture sous savepoint,
refus nommé ; (4) un script d'édition sans `assert` sur son motif avait silencieusement raté son
remplacement — c'est le check qui l'a vu.

Gardes : `check_note_flash.py` **50/0** + `negatif_note_flash.sh` **19/0** · `check_note_flash_persist.py`
**16/0** (vraie base, ROLLBACK, CIK fictif) + `negatif_note_flash_persist.sh` **4/0** · `check_evenements.py`
**51/0** (§7) + `negatif_evenements.sh` **19/0** · `negatif_050.sh` **18/0**. Notes réelles : RVMD
#80-#85, NVDA #86-#87, MSFT #88 (#66-#71 : première lecture RVMD sous l'ancien catalogue, conservées).

### #91 — l'analyste lit ses communiqués à DEUX moments : chaque matin, et avant de rouvrir un dossier

**Arbitrage du 2026-09-26 (option c), rendu comme un vrai fonds.** Pour une position détenue, l'analyste
lit le communiqué le matin de sa publication ; et on ne présente jamais un dossier au comité sans avoir lu
ce que l'émetteur a publié depuis. Donc les deux : (a) un passage QUOTIDIEN pour tout titre suivi (job
`notes_flash_matin`, 7 h Paris, avant le routeur V2) ; (b) une lecture au début de chaque PASSAGE DE LA
CHAÎNE (`executer_chaine`, `boucler_renvois` — seulement s'il y a un renvoi, un bouclage sans renvoi ne
rouvre pas le dossier et ne dépense rien, #40).

**La dépense quotidienne est sous le réglage qui encadre toute dépense non supervisée** (`v2_auto_enabled`,
FALSE par défaut, #38). Coupé : aucun appel modèle, aucun téléchargement — les dépôts non lus sont
RECENSÉS et le gérant n'est prévenu que de ceux publiés depuis la veille (l'arriéré connu ne se re-signale
pas chaque matin). Un report, jamais un abandon — même doctrine que `event_router_v2`. Le passage de la
chaîne, lui, est lancé par un humain : sa dépense est décidée par lui.

**Un seul détenteur du geste** : `note_flash.lire_les_depots_en_attente(conn, ticker, ecrire=…)` — quoi lire
(`depots_a_lire`), dans quel ordre (plus récent d'abord), jusqu'où (`LIMITE_PAR_PASSAGE` = 20, l'arriéré au-delà
COMPTÉ `reportes`), que faire d'un échec. L'outil, la chaîne, le bouclage et le matin l'appellent ; aucun ne
recopie la boucle (#46). Chaque note est écrite dans SA transaction ; un refus du pont, une panne inattendue
(nommée avec son étape), une lecture qui dépasse `BORNE_PAR_ETAPE_S` (600 s, `feedback_blocage_est_etat_muet`)
ou un doublon concurrent (la note existante fait foi) est un **refus nommé** — le dépôt reste `a_qualifier`
(il rouvre tout, Q3) et le dépôt SUIVANT est lu. Un titre hors EDGAR (Paris, non coté) est « hors flux », dit,
rien n'est appelé ; un titre en panne n'arrête pas le passage du matin.

**Mesuré sur la vraie base (recensement, 2026-09-26)** : 17 titres suivis, 9 hors flux, RVMD/NVDA/MSFT à jour ;
AMZN 9 et GOOG 9 dépôts à lire ; **AstraZeneca 125 et Novo Nordisk 73** 6-K sur 400 jours — un émetteur
étranger dépose un 6-K presque chaque jour : réglage ouvert, l'arriéré se résorbe en ~7 matins à 20 lectures.

Gardes : `check_note_flash_branchement.py` **34/0** (hors ligne ; §4 prouve que le réglage coupé n'appelle
NI le modèle NI EDGAR ; §6 tient les appelants — le job est lu sur l'AST de `main.py`, un nom resté dans une
définition jamais planifiée satisferait un grep) + `negatif_note_flash_branchement.sh` **15/0**.
⚠️ Trois mutations écrites d'abord sur deux lignes étaient CADUQUES : le harnais `_negatif.sh` ne convertit
`\n` que dans le remplaçant, pas dans le motif — un motif d'une ligne, rendu unique par son commentaire.

### #92 — ajouter un framework : le référentiel, sa table dans la spec, et aucune constante de décompte

**Premier framework écrit après les pilotes** (roadmap 05, capacité 1, 2026-09-28) : « Modèle
économique » (`me_1`…`me_6`, bloc `business_model`), co-écrit question par question avec l'utilisateur.
Ce qu'il a coûté, et qui vaudra pour les trois suivants :
- **Données** : le framework dans `frameworks.yaml` ; sa table en prose dans la spec 03 (§4.3, même
  format que §4.1.1/§4.2.1 — `check_frameworks_definitions` §7 confronte nature, plancher et
  `rouverte_par` question par question, pour tout préfixe `[a-z]{2}_`). Aucun `.py` sous `app/`.
- **`schema_version` ne bouge PAS** : c'est la version du CONTRAT de définition (invariant [M]), et
  elle clefe `framework_answers` — la monter pour un ajout rendrait non courantes toutes les réponses
  des pilotes. Une question existante réécrite, elle, exigerait une version (#64).
- **Trois gardes portaient la constante « 2 frameworks / 13 questions »** : le décompte de
  `check_frameworks_definitions` §1, `check_parcours` §4 (une garde contre la liste vide écrite comme
  une cardinalité exacte) et `check_memo_projete` (« le PREMIER nom par ordre alphabétique figure dans
  la prose » — `business_model` est passé devant `defendabilite`). Réécrites en propriétés : pilotes
  présents, décompte confronté à la SPEC lue indépendamment, « au moins un nom ». Un assert qui dépend
  du nombre de frameworks est écrit depuis sa propre constante (4ᵉ faux vert) et casse à chaque ajout.
- **Aucune question n'est `sans_objet` pour `pre_revenus`** : un modèle économique se décrit avant la
  première vente ; on demande ce qui est VISÉ (arbitrage du 2026-09-28 : l'information attendue se
  cherche, son absence ne bloquera pas — état « attendu » = capacité 7 de la roadmap 05, pas encore
  construit : aujourd'hui une question sans matière s'affiche comme un manque).

### #93 — « Secteur et concurrence », et l'origine d'un événement

**Deuxième framework de la roadmap 05** (capacité 2, 2026-09-28) : `se_1`…`se_6`, bloc `industry`,
co-écrit avec l'utilisateur (spec 03 §4.4). Recoupement `se_3` (rang face aux pairs) / `mo_2` (preuve
d'une barrière) **accepté** par l'utilisateur. Aucune question sans objet pour `pre_revenus`.
- **Arbitrage A du 2026-09-28 — événements extérieurs à l'émetteur.** Un vrai fonds relit la partie
  concurrence d'un dossier quand un CONCURRENT publie (approbation, échec, rapprochement, réforme des
  prix du secteur), sans attendre que l'émetteur en parle. Le catalogue `types_evenement` porte donc
  un champ REQUIS `origine: emetteur | exterieur` et quatre types extérieurs (`concurrent_offensive`,
  `concurrent_revers`, `concurrent_rapprochement`, `regulation_du_secteur`).
- **Règles** : un type extérieur est toujours `questions_declarees` (contrat) ; la table de FORME ne
  produit jamais un type extérieur (pont [R]) ; la note flash ne les voit ni ne les admet
  (`types_proposables` filtre `origine == "emetteur"`, le pont de la note lit la même liste).
- **Ce n'était pas une pure opération de données** (annoncé à l'utilisateur avant) : 3 `.py` sous
  `app/` touchés (contrat, pont, note flash). Les frameworks suivants redeviennent données seules.
- **`types_evenement_version` NON montée** : elle date ce que le LECTEUR d'un dépôt voit, et il ne
  voit que les types `emetteur`, inchangés. La monter aurait marqué « à relire » les 9 notes pour un
  catalogue identique à leurs yeux.
- ⚠️ **Limite nommée : aucun veilleur ne repère ces événements** — en pratique ils ne rouvrent rien
  tant qu'il n'existe pas. `mo_3`/`mo_5` ne les listent pas (réécrire une question existante = #64) :
  à trancher à l'épreuve (capacité 5).

### #94 — « Management et allocation du capital » ; la gouvernance rouvre enfin quelque chose

**Troisième framework de la roadmap 05** (capacité 3, 2026-09-28) : `ma_1`…`ma_6`, bloc `management`,
co-écrit avec l'utilisateur (spec 03 §4.5, grille Thorndike). Retour aux données seules : aucun `.py`
sous `app/` (les checks seulement).
- **`gouvernance`** (item 5.02 : dirigeants, rémunération, conseil) passe de portée `aucune` à
  `questions_declarees` et rouvre `ma_4`/`ma_5`/`ma_6`. Son libellé change (il disait « aucune
  méthodologie ne le porte ») ⟹ **catalogue d'événements 1.2.0** : le lecteur voit ce libellé, les
  9 notes sous 1.1.0 sont relues (règle #90).
- **Arbitrage du 2026-09-28 — une levée de fonds est un acte d'allocation.** Un vrai fonds juge le
  prix auquel la direction émet des actions : `financement` rouvre `ma_1` (usage du capital) et
  `ma_3` (prix des rachats et émissions) en plus de `qf_4`/`qf_7` (arbitrage du 2026-09-26 étendu,
  pas renversé).
- Piège rencontré : une ancre testée sur un flux qui contient un dépôt `a_qualifier` postérieur
  s'ancre à LUI (portée totale) — le test de `ma_4` retire le 8.01 du 26/08 pour isoler la gouvernance.

### #95 — « Valorisation » : les questions en données, le calcul hors du modèle

**Quatrième et dernier framework rédigé** (roadmap 05, capacité 4, 2026-09-28) : `va_1`…`va_6`, bloc
`valuation` (spec 03 §4.6). **6 chapitres sur 6** ont désormais une méthodologie.
- **Un seul modèle, jamais deux chiffres** : les ingrédients disent « repris de qf_x/mo_x/me_x/se_x ».
  Un vrai fonds valorise sur les chiffres normalisés de l'analyse financière ; deux coûts du capital
  dans un dossier font refuser le mémo. Le MÉCANISME de reprise n'existe pas encore (capacité 4 bis) —
  d'ici là, le collecteur chercherait ces ingrédients comme les autres.
- **Option 1** (arbitrage) : va_4-6 dépendent du cours — recalculés à la lecture au dernier cours coté
  daté, jamais figés ; va_1-3 ne bougent que sur un fait nouveau.
- **Le calcul n'est pas fait par le modèle** (arbitrage) : base commune de calculs fermés + modèle
  propre à chaque entreprise, exécutable (RVMD = somme des programmes pondérée ; NVDA = segments).
  Prolonge #72 (le modèle écrit, un code fermé exécute). Conception en 4 bis.
- **Une levée de fonds rouvre la valeur PAR ACTION** : va_1, va_2, va_4, va_6 (pas va_3, pas va_5).
- **Correspondance 1:1 avec le contrat aval** `Valuation` (epv, dcf_scenarios, base_rate_anchor,
  reverse_dcf, relatif, prix/iv_range/marge) — mais une réponse ne porte qu'UN nombre : réponse à
  plusieurs nombres en 4 bis ; raccordement au mémo chiffré en capacité 9.
- `check_memo_projete` §4 (croissance en YAML seul) ne trouvait plus de chapitre libre : il en LIBÈRE
  un en retirant, d'une copie du référentiel réel, le framework qui le revendique.

### #96 — l'atelier de valorisation : l'agent écrit la mécanique, le comité signe le tableau, le bac calcule

**Arbitrage du 2026-09-29 (roadmap 05, ouverture de la capacité 4 bis), rendu comme un vrai fonds.**
À l'initiation, l'analyste construit un modèle PROPRE au dossier (somme des programmes pour une biotech,
segments pour NVDA), le directeur de la recherche le signe, et la mécanique est conservée d'une
révision à l'autre. Réponses de l'utilisateur :
- **Validation** : l'agent PROPOSE la méthodologie, dont la SEGMENTATION du marché ; le comité signe.
  Charge à l'agent de compléter la segmentation quand de nouveaux produits sont lancés.
- **Lisibilité** : mécanique LIBRE (la typologie des entreprises est trop large pour des gabarits
  seuls), MAIS l'agent DÉCRIT la mécanique qu'il utilise et le comité juge un **tableau d'hypothèses
  chiffrées et sourcées**. Exécution dans un « bac à calcul Python très simple » (opérations
  mathématiques).
- **Refonte de la mécanique** : sur changement de stade ou demande du comité. Si une revue
  trimestrielle repère un nouveau produit, le système PEUT l'ajouter au modèle. ⚠️ Choix pris sans
  question (à confirmer) : l'ajout est appliqué et marqué « ajouté, non encore revu » jusqu'à la
  séance suivante du comité — un analyste met son modèle à jour, le comité le revoit ensuite.

**Livré (`app/valorisation/`)** — rien ne l'appelle encore en production :
- `calculs.py` : les **gabarits maison** (valeur sans croissance, actualisation, Gordon, DCF, croissance
  implicite par bissection, valeur pondérée, dilution, par action diluée, marge de sécurité,
  fourchette ordonnée). Chacun REFUSE son hors-domaine (`ErreurCalcul`, motif lisible) : taux ≤
  croissance perpétuelle, probabilité hors [0,1], fourchette croisée. Un nombre faux mais plausible
  est la pire issue d'un modèle de valorisation.
- `bac_a_calcul.py` : **interpréteur d'un sous-ensemble de Python** — `ast.parse` puis parcours de
  l'arbre, JAMAIS `eval`/`exec`. Liste blanche de constructions ; aucun attribut (donc aucun chemin vers
  `__class__`) ; une fonction ne s'appelle que par son nom et n'est pas une valeur ; pas de `while`
  (une boucle infinie n'existe pas, une boucle longue épuise le budget) ; puissance par `math.pow`
  (jamais d'entier géant) ; comparaisons entre scalaires seulement (une structure qui se partage
  elle-même se compare en temps exponentiel sans consommer le budget) ; un appel coûte la taille de
  ses arguments (+ coût propre des gabarits itératifs) ; plafond de `range` AVANT allocation (le
  budget ne voit une liste qu'une fois allouée — `range(10**9)` = 8 Go sur un VPS de 3,8 Go).
  **Frontière de sécurité**, à l'inverse de `formule_grammaire` (#72) : la mécanique vient d'un agent
  qui a lu du web. Contrat : un `ResultatCalcul` ou une `ErreurCalcul` située à sa ligne, JAMAIS une
  autre exception.
- **Le tableau signé est GELÉ** (dictionnaires `_Gele`, listes → tuples) : la mécanique ne réécrit une
  hypothèse ni par son nom, ni par un alias (`x = marges; x["a"] = 0.9`), ni en variable de boucle.
  Le gel a été préféré à la copie : il tient aussi les alias, qu'une copie à l'appel ne voit pas.

⚠️ **Ce que le test négatif a trouvé** : (1) deux gardes qu'aucune mutation n'atteignait (division
par zéro dans `_arith`, refus explicite d'écrire dans un `_Gele`) — RETIRÉES, leur rôle est tenu par
le filet de `executer` et par le `_Gele` lui-même ; (2) le plafond de `range` restait vert sur trois
fixtures successives, chaque fois subsumé par une autre garde (compte des sorties, coût d'appel,
revalidation du résultat) — il ne se distingue que par le MOTIF d'un appel direct, parce que sa
vraie fonction (refuser avant d'allouer) n'est pas observable sans risquer la mémoire du VPS ;
(3) les mutations elles-mêmes ne doivent jamais rendre exécutable un cas qui ferait tomber la machine
(`10 ** 10 ** 10` sans `math.pow`) — la mutation de la puissance passe par la racine d'un négatif.

Gardes : `check_bac_a_calcul.py` **255/0** (valeurs à la main jamais recalculées par le gabarit ; deux
mécaniques fictives forme RVMD/NVDA ; au cours du jour la marge change, la fourchette non ; 57 programmes
hostiles) + `negatif_bac_a_calcul.sh` **26/0**. Suite **3821/0 sur 52**.

### #97 — le modèle d'une entreprise : trois origines pour un chiffre, et une fourchette dont la forme dépend de l'incertitude

**Arbitrages du 2026-09-29 (roadmap 05, capacité 4 bis), rendus comme un vrai fonds.**
- **Un jugement est admis s'il est ANCRÉ** : une hypothèse sans pièce publiée (probabilité qu'une phase 2
  aboutisse, ventes au pic) est étiquetée « jugement », adossée à un **taux de base sourcé** (classe de
  référence + valeur + pièce) avec l'**écart justifié** par écrit. Le comité voit quelles lignes sont des
  faits et lesquelles sont des paris, et de combien on s'écarte de la moyenne. Les deux autres origines :
  `piece` et `reponse_reprise` (une réponse acquittée d'une autre méthodologie — un seul chiffre par
  dossier, #95).
- **La forme de la fourchette dépend de l'entreprise**, choisie par l'agent dans sa méthodologie et signée
  avec elle : **scénarios nommés** pour une incertitude continue (MSFT, NVDA — trois récits, seules les
  hypothèses décisives changent, le central EST le tableau signé) ; **arbre d'événements** pour une
  incertitude binaire (RVMD — chaque événement a pour probabilité une hypothèse du tableau ; bas = tous
  échouent, haut = tous réussissent, central = la valeur pondérée, qui n'est PAS un scénario ; et pour
  chaque événement sa valeur en échec et en succès, les autres à leur probabilité : « que vaut le titre si
  ce programme échoue ? »).
- **Après signature, seuls les chiffres repris bougent seuls** : une hypothèse `reponse_reprise` suit la
  réponse contrôlée qu'elle reprend, datée ; un jugement ou l'ajout d'un produit donne une NOUVELLE VERSION
  proposée — la fourchette signée reste affichée, la proposition attend le comité avec l'écart chiffré.
  (Tranche aussi la question laissée ouverte en #96 : un produit ajouté n'entre pas « non revu » dans la
  fourchette affichée, il attend la signature.) — pas encore construit : lot de la signature.

**Livré** : contrat `contracts/modele_valorisation_schema.py` (cohérence INTERNE : segment déclaré ET
chiffré — un segment qu'aucune hypothèse ne chiffre est un découpage de façade ; clés uniques ; `segments`
réservé ; trois rôles, central sans surcharge, bas/haut avec ; probabilités dans [0, 1], une par
événement) ; pont + évaluation `valorisation/modele.py` : [A] réponse reprise acquittée DE CE TITRE et à
la bonne question, [B] pièces (y compris celle du taux de base) au dossier, [C] la mécanique tourne et
définit `valeur_action`, [D] **chaque ligne du tableau est LUE par la mécanique** (lecture d'AST : noms,
et clés textuelles pour les hypothèses de segment — une ligne signée que le calcul ignore serait crue
décisive par le comité, #68 [W] transposé), [E] fourchette ordonnée. Déterministe, sans modèle. La
SIGNATURE (acte au procès-verbal, migration 051) n'est pas dans le contrat : ce n'est pas une propriété
du modèle proposé.
⚠️ La sortie s'appelle `valeur_action`, pas `valeur_par_action` : c'est le nom d'un gabarit du fonds, que le
bac interdit de réaffecter — la mécanique n'aurait jamais pu la définir.
⚠️ Garde fusionnée au test négatif : « réponse reprise non acquittée » était subsumée par « répond à une
autre question » (`None ≠ qf_1`) ; une seule comparaison, deux motifs, et les asserts du pont lisent le motif.

Gardes : `check_modele_valorisation.py` **51/0** + `negatif_modele_valorisation.sh` **29/0**. Suite
**3872/0 sur 53**.

### #98 — la signature du modèle de valorisation : le comité signe ce qu'il voit, et la signée reste affichée

**Choix pris « comme un vrai fonds » le 2026-09-29 (roadmap 05, capacité 4 bis), à confirmer par
l'utilisateur** (aucune question posée : ils découlent de #84 et #97).
- **Deux registres append-only** (051) : les versions proposées, et le PV — une décision par version,
  signée OU écartée, motif obligatoire dans les deux cas, signataire en nom libre (comme #84).
- **Le PV garde la fourchette signée** : six mois plus tard, « le comité a signé 38-61 $ le 29/09 » se
  relit tel quel, même si les chiffres repris ont bougé.
- **Seule la dernière proposition attend** : une proposition plus récente remplace celle qui attendait
  (l'analyste a révisé avant la séance) ; la remplacée reste archivée, plus décidable.
- **On signe ce qu'on voit** : la signature rejoue le pont contre le dossier DU JOUR ; un modèle qui ne tient
  plus (pièce remplacée, réponse reprise qui ne tient plus) est refusé (409, motif). Un modèle SIGNÉ qui ne
  tient plus est servi « à revoir » avec son motif, et sa fourchette signée RESTE la référence affichée — un
  fonds ne retire pas sa valorisation parce qu'une pièce a été remplacée, il la fait mettre à jour.
- **Écart entre versions** servi ligne à ligne (chiffre avant → après, lignes/segments ajoutés ou retirés,
  origine changée à chiffre égal, mécanique ou forme changée) — ce que le comité relit d'abord.

**Réponse REPRENABLE ≠ réponse acquittée (trouvé en mesurant RVMD).** Le premier chargeur prenait « acquittée
par le contrôle » ; or une réponse acquittée peut être PÉRIMÉE par un fait publié depuis (mo_1…mo_5 après
l'approbation FDA). Reprenable = qui TIENT aujourd'hui (`parcours.reponse_tient`, extrait de
`manque_de_la_question`, détenteur unique désormais partagé) ET porte un chiffre (pas `sans_objet`). Une
réponse seulement retenue par le comité (#85) n'est pas reprenable. Mesuré sur RVMD : 12 acquittées, **1
reprenable** (qf_6) — 6 périmées ou en manque, 5 `sans_objet`, **dont qf_1** : pour une biotech sans chiffre
d'affaires, « le coût du capital de va_1 EST celui de qf_1 » (#95) n'a rien à reprendre. À arbitrer avec la
reprise des réponses (case suivante de la 4 bis).

Endpoints `api/valorisation_v2.py` : `GET /v2/tickers/:id/valorisation`, `POST …/valorisation/v/:n/{signer,ecarter}`
(409 motivé, 404 version ou titre inconnus). Pas de « proposer » exposé : c'est le geste de l'agent, à venir.
⚠️ Test négatif : une mutation (« toute décision compte comme signature ») faisait LEVER le contrat de l'état
servi — le check mourait avant son bilan. `servir_atelier` est appelé via un enveloppeur qui change une
exception en FAIL nommé.

Gardes : `check_signature_modele.py` **46/0** + `negatif_signature_modele.sh` **20/0** ·
`check_signature_modele_persist.py` **25/0** (vraie base, ROLLBACK, zéro résidu) · `negatif_051.sh` **26/0** ·
`negatif_parcours.sh` 21/0 après l'extraction · suite **3943/0 sur 55**.

### #99 — un seul chiffre par dossier : la valorisation reprend, porte le sien si c'est sans objet, sinon attend

**Arbitrage de l'utilisateur, 2026-09-29 (« option c »).** Question posée en termes de fonds : « le taux
d'actualisation est celui de qf_1 — mais pour RVMD, sans chiffre d'affaires, qf_1 est sans objet ; où le
fonds fixe-t-il le taux ? » Réponse : **reprendre la réponse de qf_1 quand elle existe, et seulement quand
la question est sans objet pour ce titre, laisser l'analyste fixer le taux dans le modèle de l'entreprise**
(pièce, ou jugement ancré sur un taux de base sourcé), signé par le comité avec le reste.

**Ce qui l'applique.**
- **En données** : `IngredientRequis.repris_de` (liste de questions) sur les 6 ingrédients de va_1/va_2 dont
  la VALEUR est reprise (va_1 : résultat normalisé ← qf_6/qf_5/se_4, taux ← qf_1, passage par action ← qf_4 ;
  va_2 : coût de la croissance ← qf_3/qf_2, durée et plafond ← mo_4/me_5, dilution ← qf_7). va_4/va_5
  citent « repris de » pour un CALCUL qui s'appuie sur une reprise : pas marqués. Pont du référentiel [S] :
  question existante, pas la sienne, et NOMMÉE dans le libellé (la prose du comité et la donnée du code ne
  divergent pas).
- **La collecte ne les cherche jamais** : `frameworks.ingredients_a_collecter` (détenteur unique) — le
  traducteur ne les voit pas, le pont du plan refuse leur ligne ([P]) et ne les exige plus ([R]).
- **Le modèle** (`modele-1.1.0`) : `Hypothese.reprend` = la question dont la ligne tient la place quand son
  origine n'est pas déjà `reponse_reprise` ; le contrat refuse deux lignes qui reprennent la même question au
  même endroit. Pont **[F]** : la question doit être déclarée reprise par le référentiel ; si elle a une
  réponse qui tient, la ligne DOIT la reprendre (un chiffre propre serait le second) ; si elle est sans objet
  pour ce titre (par son stade, ou par une réponse hors-sujet qui tient), le chiffre propre est admis ;
  sinon le modèle **attend** (la valorisation s'instruit après, arbitrage du 28/09) — il ne comble pas le trou.
- `DossierValorisation` porte désormais `questions_sans_objet` et `reprises_admises`, REQUIS (un dossier
  incomplet ne passe pas en silence). Mesuré sur RVMD : sans objet = qf_1, qf_2, qf_3, qf_5, mo_6 ; reprenable
  = qf_6 seule.

⚠️ **Limite connue** : les réponses au dossier ne portent AUJOURD'HUI aucun nombre (`reponse.valeur` vide sur
les réponses courantes). « Même chiffre que qf_1 » se vérifie donc par la RÉFÉRENCE (la ligne cite la réponse),
pas par la VALEUR — celle-ci attend la case « réponse à plusieurs nombres ». De même, l'analyste qui répondrait
à va_1 verrait des ingrédients essentiels jamais collectés : la réponse aux va_* viendra de l'atelier, pas de la
chaîne de collecte (même case).

Gardes : `check_modele_valorisation.py` **57/0** + négatif **35/0** · `check_frameworks_definitions` **66/0** +
négatif **35/0** · `check_collection_plan_contract` **36/0** + négatif **20/0** · `check_signature_modele_persist`
**27/0** · suite **3961/0 sur 55**.

### #100 — l'encadré de chiffres clés : la valorisation relit des chiffres déclarés, jamais la prose

**Instruit avec l'utilisateur le 2026-09-29 (roadmap 05, capacité 4 bis), comme un vrai fonds** : la note
d'analyste se clôt par un ENCADRÉ au format maison — valeur, unité, période — et c'est lui que relit le
modèle de valorisation. La réponse à UN nombre (`reponse.valeur`/`unite`, jamais rempli : 20/20 à `null`,
mesuré avant de le retirer) est remplacée par `reponse.chiffres_cles`.
- **En données** : `QuestionDefinition.chiffres_cles` (id, libellé, unité, période) — REQUIS, sans défaut ;
  une liste vide est une déclaration (« se_4 ne se chiffre pas »), jamais un oubli. Chiffres validés par
  l'utilisateur : qf_1 (rendement du capital %, coût du capital %, résultat normalisé M$), qf_2, qf_3, qf_4
  (dette brute, trésorerie et placements, dette nette), qf_5, qf_6, qf_7 (trésorerie mobilisable,
  consommation, autonomie), mo_4, me_5 ; toutes les autres questions : `[]`.
- **Trois liens « repris de » corrigés** : résultat normalisé ← qf_1 (ajusté par qf_6 ; se_4 éclaire les
  scénarios sans chiffre) ; nombre d'actions dilué relevé AVEC LE COURS COTÉ (ingrédient à part, jamais
  repris) ; dilution ← qf_4 (instruments) + qf_7 (besoin qui l'appelle). Pont du référentiel [S] durci : on
  ne reprend pas une question qui ne déclare aucun chiffre — l'erreur « se_4 » devient infaisable.
- **Une ligne = trois états** (`ChiffreCle`) : établie (valeur + `date_ou_periode`, ce qu'elle mesure
  réellement, #42) ou non établie (`motif_absence`), jamais un silence ; zéro est une valeur (#47).
- **Pont des réponses [K]** : l'encadré porte EXACTEMENT les chiffres déclarés, dans l'unité déclarée —
  omis, inventé ou converti = refus nommé (une panne d'agent, jamais un manque de données). Un profil sans
  déclaration fait refuser, pas sauter.
- **Pont du modèle [A]** (`modele-1.2.0`, `OrigineReprise.chiffre`) : une ligne reprise porte la MÊME valeur
  et la MÊME unité que la ligne de l'encadré — « même chiffre que qf_1 » se vérifie enfin par la VALEUR (#99
  ne le vérifiait que par la référence). Une réponse d'avant l'encadré n'est pas reprenable : elle se réémet.
- **Héritage lu, jamais avalé** : `Reponse` relit `valeur`/`unite` à `null` (forme exacte de l'historique)
  et REFUSE un nombre à cet ancien format — il n'y en a jamais eu, le taire perdrait un chiffre.
- **Pas de dette** (arbitrage) : les réponses reprenables sans encadré sont RÉÉMISES sur les mêmes pièces ;
  `check_signature_modele_persist` le lit sur l'état réel (rouge sur qf_6 #474 avant la réémission).
- Écran niveau 3 : l'encadré (5 feuilles) remplace « valeur » — bijection contrat ↔ pixels 39 → 42.
⚠️ `framework_version` NON montée (précédent #92/#99) : la monter aurait rendu non courantes toutes les réponses
des pilotes pour un ajout de forme que la réémission solde question par question.

### #101 — l'analyste relève, le code calcule ; un chiffre manquant ne fait pas tomber la question ; une réponse refusée est renvoyée UNE fois

**Le défaut (réémission du 2026-09-29, mesuré sur la sortie BRUTE du modèle).** L'encadré de qf_4/qf_7
demandait au modèle des chiffres CALCULÉS (dette nette, autonomie) sur des questions de mesure à
plancher A, où `approxime` est fermé : il ne pouvait ni calculer (ce serait une reconstruction) ni
s'abstenir. Résultat : qf_4 rendait une dette nette de **−328 M$ — la valeur de l'EXEMPLE du prompt,
recopiée** (vrai : 487,43 − 3 937,969 = −3 450,5) ; qf_7 reprenait la « guidance en trésorerie »
soustraite (#78) et en tirait l'autonomie ; toutes deux citaient une pièce calculée à côté des
relevés → refus [E]. qf_6, faute de chiffrer une ligne, déclarait TOUTE la question sans fondement.

**Trois remèdes, chacun de forme (#68) :**
- **Le calcul appartient au code** (#95, #72). `ChiffreCleDeclare.calcul` = formule de
  `formule_grammaire` sur les chiffres RELEVÉS de la même question (qf_4 `dette_nette`, qf_7
  `autonomie`). Le modèle ne se les voit plus demander (`chiffres_calcules_par_le_systeme`, formule
  en clair) ; `frameworks.completer_encadre` — **détenteur unique**, lu par l'assemblage ET par le pont
  — écarte toute ligne fournie pour eux et écrit le calcul, daté par les périodes de ses termes (#42),
  ou non établi en NOMMANT le terme manquant, ou non calculable sur dénominateur nul (#44). Pont [K bis]
  : un calculé vaut sa formule sur l'encadré. Référentiel [T] : la formule ne lit que des relevés de sa
  question, sans décalage d'exercice, additions de même unité.
- **Un chiffre manquant ne fait pas tomber la question** (arbitrage utilisateur du 2026-09-29) : la
  ligne porte son `motif_absence`, `sans_fondement` reste réservé à la question elle-même. L'exemple
  du prompt ne porte plus AUCUNE valeur recopiable (#39 : l'exemple est une pièce du contrat).
- **Le renvoi unique** (précédent de la note flash, #90) : une réponse refusée (contrat, pont, statut
  hors liste, omission) est renvoyée UNE fois avec son motif — et, pour [E], les pièces citées qui ne
  sont pas des relevés, NOMMÉES (ni tier ni plancher montrés, #59). Une fois, pas davantage ; le coût
  des deux appels est cumulé (#41).

**Mesuré contre le vrai modèle** (RVMD × qualite_financiere, 3 passages, rien écrit) : qf_4 **3/3**
(dette nette juste), qf_6 **3/3** répondue (chiffre non établi motivé), qf_7 **1/3** — le modèle
recite parfois la pièce qu'on vient de lui nommer : instabilité d'agent, laissée en refus, jamais
relancée jusqu'au vert.
Gardes : `check_analyste` **102/0** + négatif **45/0** · `check_framework_contract` **126/0** + négatif
**39/0** · `check_frameworks_definitions` **79/0** + négatif **46/0**.

### #102 — un communiqué de résultats ne périme pas les comptes qu'il publie

**Le défaut (2026-09-30, RVMD).** Toute question de qualité financière est rouverte par `resultats`
(8-K 2.02). Le seuil de péremption était la date de l'ÉVÉNEMENT (05/08), et un fait correctement daté
(#79 : date du dernier fait constaté) porte la CLÔTURE (30/06) : chaque réponse fondée sur les derniers
comptes était donc périmée par le communiqué même qui les publie — pour tout émetteur. qf_6 n'avait paru
à jour que grâce à des pièces d'héritage datées du jour de DÉPÔT ; re-collecter (payant) n'aurait rien
changé. **Arbitrage utilisateur (comme un fonds)** : les comptes d'une période restent la référence
jusqu'aux comptes suivants ; le communiqué de résultats rouvre la question (revue trimestrielle, 22/09)
mais une analyse refaite sur les comptes qu'il publie est à jour.

**La règle.** `MaterialEvent.periode_publiee` (parse du flux EDGAR) = la dernière clôture de 10-Q/10-K/
20-F/40-F ANTÉRIEURE au communiqué, **seulement si ce rapport est déposé avec lui** (au plus 7 jours
avant — même jour chez RVMD/NVDA, la veille chez MSFT, relevé EDGAR du 2026-09-30). Un communiqué publié
AVANT son rapport ne se rattache à rien : le rattacher au trimestre précédent rendrait à jour les comptes
qu'il vient de remplacer. `ancre_de_la_question` pose `date_d_effet` = cette clôture **seulement si le
dépôt ne rouvre la question QU'au titre de `resultats`** (un 2.02 + 8.01 non lu garde sa date) ; l'ancre
est le dépôt au `seuil` le plus TARDIF (un financement du 15/07 périme plus que des résultats du 05/08
clos au 30/06) ; `etat_actualite` compare au `seuil` et le motif dit « la clôture du … publiée par le … ».
Hors du chemin par question (porte V2 `ancre_substantielle`, `staleness`, message du worker) : inchangé.

Gardes : `check_evenements` §8 (**66/0**, flux EDGAR réels) + négatif **26/0** (7 mutations neuves).

### #103 — un fait postérieur aux comptes, LU et chiffré par l'analyste, ne périme plus sa réponse

**Le défaut (2026-09-30, RVMD).** Une réponse se date par sa pièce la plus ANCIENNE (anti-blanchiment,
`actualite.date_effective`). Après les comptes du 30/06, RVMD signe le 27/08 les baux de son siège (8-K
1.01 + 2.03, donc `financement`) : qf_4/qf_7 étaient périmées jusqu'aux comptes de novembre, quoi que
l'analyste lise. **Arbitrage utilisateur (comme un fonds)** : l'analyste lit l'événement postérieur à la
clôture, en écrit l'effet, et sa note — bâtie sur les comptes du 30/06 — est à jour.

**La règle.** `Reponse.faits_posterieurs` = [{`depot` (accession EDGAR), `effet` (≥ 20 car.), pièces}].
Contexte : `faits_posterieurs_du_titre` (parcours, sur `horloge_du_titre` — DÉTENTEUR UNIQUE de l'ancre +
notes flash, partagé avec `charger_etat_dossier`) → `faits_a_lire` = dépôts qui rouvrent la question au
`seuil` > dernière clôture publiée, lisibles (`lisible_par_l_analyste` : jamais un dépôt qui rouvre au
titre des `resultats` — de nouveaux comptes se refont, ils ne se résument pas) ; l'analyste ne voit que
ceux dont une pièce citable PROVIENT du dépôt (`provient_du_depot` : l'accession dans l'adresse EDGAR —
un article sur le dépôt n'est pas le dépôt). Pont **[P]** : pièces de la lecture ⊆ fondation, et au moins
une tirée du dépôt. Lecture : `servir_answer` retire de l'horloge les dépôts lus (`retirer_faits_lus`) ;
la date de la fondation ne bouge PAS ; un fait plus tardif non lu périme toujours ; le motif cite l'effet.
Écran niveau 3 : « faits lus depuis les comptes » (45 feuilles).
`executer_chaine --questions=qf_4` : n'écrit que ces questions, le manager ne compte pas les autres
« sans réponse » (elles ont leur réponse en vigueur).

**Mesuré contre le vrai modèle** (RVMD × qualite_financiere, 3 passages, rien écrit) : qf_4 **3/3** lit
le 8-K dans #296 avec un effet écrit ; qf_6 3/3 répondue (reste périmée : #345 mal daté) ; qf_7 **0/3**
(refus [E], la guidance #312 citée — défaut #101 préexistant, 1/3 alors).
Gardes : `check_evenements` §9 · `check_framework_contract` [P] · `check_analyste` [5 ter] · `check_parcours`
§6/§7 ; négatifs évènements **32/0**, contrat **44/0**, analyste **49/0**, parcours **21/0**. Suite **4065**.

### #104 — une seule définition de la dette nette, et une pièce d'héritage cède devant une pièce datée

**Le défaut (2026-09-30, réponse RVMD qf_4 #963).** La prose disait « dette nette −328 M$ », l'encadré
−3 450,5. L'analyste n'avait rien inventé : le producteur déterministe du levier
(`financials_feed`) calculait « dette LT − trésorerie » **sans les placements à court terme**, et
publiait ce chiffre tier A ; la pièce d'héritage #296 le recopiait. Le référentiel (qf_4) dit
« dette brute − trésorerie ET placements ». Deux définitions sous un même nom (#46 appliqué à un
chiffre). Même défaut ailleurs, **signe inversé** : MSFT publié endetté de 10,1 Md$ (réel : 36,5 Md$
de trésorerie nette), NVDA de 9,9 Md$ (réel : 23,2 Md$ de trésorerie nette — son concept de
placements, `DebtSecuritiesCurrent` depuis fin 2025, n'était pas relevé).

**Ce que fait un vrai fonds** : il ne corrige pas une note incohérente par une consigne de rédaction,
il corrige la définition maison, pour que tout le monde calcule la même chose. Aucune règle « la
prose ne contredit pas l'encadré » : à ne reconsidérer que si la contradiction revient.

**Les règles.**
- Levier : dette brute = dette LT + part à douze mois (absente à côté d'une dette LT déposée = aucune
  échéance) ; dette nette = dette brute − (trésorerie + placements). **Placements non relevés ⟹ dette
  nette NON ÉTABLIE**, nommée, jamais recalculée sur la trésorerie seule ; le gearing reste publié.
- ROIC : capital investi net des mêmes liquidités ; placements non relevés ⟹ publié AVEC la réserve
  « capital investi majoré » ; capital investi **négatif** ⟹ `non_defini` motivé (#44 — le quotient
  changerait de signe avec lui).
- Dossier (`dossier._rang`) : parmi les pièces datées, une pièce qualifiée sous la 045 passe devant
  l'**héritage** (`portee_temporelle IS NULL`), quelle que soit la date de celui-ci — application de
  #79 (« gagner sur la date d'une page n'est pas honnête ») ; sans elle, une re-collecte correctement
  datée ne pouvait jamais remplacer #296, daté par la page d'un 8-K.

Republié en base le 2026-09-30 (déterministe, sans modèle) : levier RVMD #699, NVDA #702, MSFT #706 ;
placements NVDA relevés. Gardes : `check_financials_feed` §11 (**121/0**) + `negatif_financials_feed.sh`
**16/0** ; `check_dossier` §2bis (**28/0**) + `negatif_dossier.sh` **12/0**.

### #105 — l'autonomie se calcule sur la consommation la plus prudente

**Le défaut (qf_7 RVMD, 0/3 réussites).** La question exige des faits constatés (mesure, plancher A),
mais un ingrédient essentiel (« charges à décaisser sur 12 mois ») et le chiffre « consommation
annuelle » (« 12 derniers mois ou guidance ») étaient des PRÉVISIONS : l'analyste citait la guidance
de la direction, le pont [E] la refusait à juste titre. Défaut du référentiel, pas de l'analyste.

**Arbitrage de l'utilisateur (2026-09-30)** : on note le constaté (obligatoire) ET la prévision de la
direction (facultative), et la réponse retient **la plus prudente des deux** — « sinon le comité / les
agents de mémo en aval vont se fonder sur une prévision optimiste, ce qui fausse l'analyse de toute
société en accélération ».

**La règle.** `ChiffreCleDeclare.le_plus_eleve_de` (calculé par le CODE, comme `calcul`, hors de la
grammaire de formules partagée avec l'appariement) et `facultatif` (relevés seulement). Détenteur
unique de la distinction relevé / calculé : `calcule_par_le_systeme`. `completer_encadre` établit les
chiffres retenus avant les formules (l'autonomie lit la consommation RETENUE) ; un terme facultatif
absent est sauté en le disant ; un terme obligatoire absent rend le chiffre retenu non établi (on ne
retient jamais une prévision faute du constaté). Référentiel [T] : termes relevés, même unité, au moins
un obligatoire. qf_7 : `consommation_constatee` · `consommation_prevue` (facultative, borne haute, telle
qu'annoncée, sans retraitement — la soustraction de #78 est ce qui rendait #312 non citable) ·
`consommation_retenue` · `autonomie` ; `charges_fixes_decaissables` passe non essentiel, un ingrédient
`prevision_de_consommation` (non essentiel) est ajouté. `framework_version` non montée (précédent
#92/#99/#100). Gardes : `check_frameworks_definitions` (85/0), `check_framework_contract` (139/0).

### #106 — l'analyste lit les dépôts postérieurs ; le dossier range tous les documents d'un point

**Le défaut (2026-09-30, réponses RVMD #976/#977 nées périmées).** (1) Un fait postérieur aux comptes
n'est montré à l'analyste que si une pièce TIRÉE du dépôt est au dossier (#103). Personne ne lisait un
dépôt que sa forme qualifiait (1.01 + 2.03 = financement ; la note flash ne lit que les `a_qualifier`) ;
la seule pièce du 8-K des baux était l'héritage #296, sorti du dossier dès que #104 a fait passer une
pièce mieux datée devant lui. qf_4 a remplacé #963 (à jour) par #976 (périmée). (2) La collecte ne
rattachait au point que le PREMIER document rapporté : pour `politique_de_capitalisation`, le rapport
annuel 2025 (#716), pas le trimestriel du 30/06 qui la confirme (#717) — qf_6 datée de 2025.

**Comme un vrai fonds** : avant de rédiger, l'analyste lit les dépôts publiés depuis les comptes qui
rouvrent ses questions et les range au dossier ; le dossier classe tous les documents reçus sous le
point qu'ils instruisent, le plus récent fait foi (arbitrage « tout rattacher », 2026-09-30).

**Les règles.**
- `knowledge/lecture_depot.py` : le texte DÉPOSÉ (extraction de la note flash), tel quel, sans modèle ;
  daté par le dépôt (`constatee` : reportDate / filingDate) ; adressé dans le dossier EDGAR du dépôt
  (`provient_du_depot`) ; étiqueté `lecture_du_depot` + accession ; `fact_financial` si un item de la
  section 2 du 8-K (nomenclature SEC), sinon `fact_qualitative`. Lu une fois ; une panne n'écrit rien
  et est rendue nommée (le fait reste non montré, la réponse reste périmée — ce qui est vrai).
- `agents/v2/preparation.preparer_dossier_analyste` : DÉTENTEUR UNIQUE de « dossier + faits postérieurs
  + lectures », partagé par `executer_chaine` et le bouclage. Les lectures sont JOINTES d'office
  (`assembler_dossier(joindre=…)`, comptées dans le plafond avant le hors index).
- `ResultatCollecte.entry_ids_supplementaires` : chaque document retenu par le worker pour une ligne est
  rattaché au point ; `dossier._rang` élit le plus récent.
Gardes : `check_dossier` §10/§11, `check_collecteur` §9 ; négatifs dossier 19/0, collecteur 12/0.

### #107 — la recette qui lit moins que la carte s'efface ; les annexes d'une réponse partent avec elle

**Trois défauts de collecte RVMD (2026-10-03), corrigés en amont avant toute relance.**
- **Recette ou appariement** (`collecte_executor.recette_retenue`, détenteur unique lu par l'exécution
  d'une ligne ET par `postes_edgar_du_plan`). Le traducteur nommait `cash_and_lt_debt` pour
  « trésorerie, équivalents ET titres de placement » ; la recette ne lit que la trésorerie (815 M$),
  la carte d'appariement écrite pour l'ingrédient disait trésorerie + placements (3,9 Md$). L'ordre
  « recette d'abord » (#72) publiait le petit nombre sous le grand libellé, et l'analyste concluait
  `non_fondable` sur un dossier juste. Règle : la carte qui PROLONGE la recette (au moins un concept
  commun ET des concepts que la recette ne lit pas) prend la main. ⚠️ Le « commun » est MESURÉ, pas
  prudent : sur la même carte, « dette à douze mois » est approchée par toute la dette convertible
  (concept DISJOINT de `long_term_debt_current`) — là la carte contredit la recette, qui garde la main
  et conclut « non fondé », juste.
- **Les sœurs** (`dossier.Chemise.soeurs`). Une réponse du chercheur s'écrit en une transaction, ses
  pièces partagent `created_at`. Ce ne sont pas des versions de la pièce élue mais ses ANNEXES :
  MSFT qf_1 = résultat d'exploitation #355 + taux d'impôt #357 ; élire l'un rangeait l'autre en
  « antérieure », non remise — #106 l'introduisait pour toute collecte neuve. **Un fonds archive la
  note précédente, jamais les annexes de la dernière** : la pièce élue part avec ses sœurs, seules les
  collectes précédentes sont antérieures. Sans `created_at` chargé, aucune sœur (jamais `None == None`).
- **Les orphelines d'avant #106** : 76 pièces (RVMD/NVDA/MSFT) écrites par une réponse dont une seule
  pièce était rattachée (dont #717, le 10-Q qui confirme la politique de capitalisation). Rattachées par
  `tools/rattacher_soeurs.sh --ecrire` (77 liens, 2026-10-03), SANS modèle : la preuve est la trace
  (même horodatage), un horodatage qui désignerait deux ingrédients est refusé, une entry du socle ou
  d'un appariement n'est jamais une sœur. Trace de retrait : `tools/retraits/2026-10-03_rattachement_soeurs.txt`.
Gardes : `check_collecte_executor` §12 (fixtures du plan #179 et de la carte réelle) ; `check_dossier`
§12 ; mutations 3/3 et 3/3, `negatif_dossier.sh` 21/0.

### #108 — chaque framework ne lit que ses sujets

**Arbitrage de l'utilisateur (2026-10-03)** : « je ne comprends pas comment des enjeux de concurrence se
retrouvent dans un dossier d'analyse financière ? Chaque framework ne doit traiter que de ses sujets. »
Le dossier complétait ses places libres (plafond 40) par le « hors index » — toute pièce du titre non
rattachée à CE framework — triée par la seule date : la qualité financière de RVMD recevait des études
cliniques de concurrents KRAS et des pièces de valorisation, pendant que le relevé des placements de
l'émetteur restait dehors. Désormais `assembler_dossier` ne remet que les pièces classées sous les
points du framework (élue + sœurs) et les lectures jointes d'office (#106) ; les autres sont
`non_classees`, COMPTÉES et nommées au bilan, jamais remises. Une donnée qui manque se signale par la
collecte du framework (mandat), jamais par des pièces classées ailleurs. Le plafond ne coupe plus rien :
il reste un signal (`plafond_insuffisant`). ⚠️ Retire la règle « hors index joint » d'origine (les
faits EDGAR non liés) : depuis #61 le socle est plan-dérivé, ses faits sont liés par le plan.
Gardes : `check_dossier` §6 réécrit (la règle vaut même avec de la place : sujet, pas budget).

### #109 — un solde déposé au 10-K reste un instant ; un renvoi raté n'emporte pas le passage

**Trouvé en EXÉCUTANT le correctif #107 (2026-10-03).** Dès que l'appariement a pris la main, il a
écrit la trésorerie + placements RVMD au 31/12/2025 (#741 : 2,03 Md$) au lieu du bilan du 30/06/2026
(3,94 Md$), et une dette nette MIXTE (#734 : trésorerie de décembre − dette de juin = −1,54 au lieu de
−3,45 Md$). `serie_du_concept` lisait comme « exercice » tout point `form=10-K, fp=FY` — or un solde du
10-K porte aussi `fp=FY`. Le discriminant est la DURÉE (#42) : seuls les points `est_point_de_flux`
entrent dans `points_annuels` (filtré chez l'appelant : `edgar_feed` s'appuie volontairement sur le
comportement nu pour l'ancre des capitaux propres). ⚠️ La fixture n'avait que des soldes de 10-Q :
plus commode que la prod, donc aveugle (§7 copiée du réel RVMD). La réexécution a supersédé #734/#741
(#744 / #751, une ligne active chacun, vérifié).
**Le renvoi de l'analyste** (#101) levait `AgentOutputInvalid` quand le second tour était hors contrat
(`sans_fondement` portant ses chiffres) : le passage mourait et perdait le premier tour. Les questions
renvoyées sortent désormais en refus NOMMÉS, le coût de l'appel raté est compté (#41).
Gardes : `check_appariement_feed` §7, `check_analyste` §7 bis ; négatifs 20/0 et 50/0.

### #110 — le texte d'un fait apparié dit ce que le système tamponne

Après #109, RVMD qf_7 restait `non_fondable` avec #751 (trésorerie + placements, tier A, `mesure`) au
dossier : son texte disait « Calculé depuis les dépôts SEC », et l'analyste applique — à la lettre — « une
source qui annonce son propre calcul fonde un `approxime` », fermé à plancher A. Trois couches
divergeaient (tampon `mesure`, prose « calculé », consigne). Selon #67 (2+2=4 n'est pas moins sûr que 2
et 2), un agrégat DÉTERMINISTE de lignes déposées vaut relevé : il se présente « Relevé des dépôts SEC :
agrégat DÉTERMINISTE … il vaut relevé » ; seul un calcul NON déterministe s'annonce « Calculé ». Les
hypothèses restent affichées « à contester » (une consigne déterministe peut porter un vrai choix,
indiscernable en code d'une simple correspondance — #68). Gardes : `check_appariement_feed` §8 ; négatif 21/0.

### #111 — chaque affirmation se cite par sa source la plus récente

**Arbitrage de l'utilisateur (2026-10-03)** : « le système doit dater chaque affirmation par sa propre
source. Si une nouvelle source apporte la même information qu'une source précédente, elle est ajoutée à
la base et vient REMPLACER l'ancienne dans la citation — je cite la dernière source disponible
correspondant à mon affirmation. » La règle de datation ne change pas (une réponse est datée par la
moins récente de ses sources citées, anti-blanchiment) : c'est la CITATION qui change.
- **Consigne** de l'analyste (« CHAQUE AFFIRMATION SE CITE PAR SA SOURCE LA PLUS RÉCENTE ») — mesurée
  insuffisante seule : RVMD qf_6 citait encore, 2 passages sur 2, le 10-K de décembre (#750) à côté du
  10-Q de juin (#749) qui dit « politique identique ».
- **Relecture** (`analyste.citations_concurrencees`, forme #68) : « deux pièces portent la même
  information » ne se décide pas en code ; « une pièce PLUS RÉCENTE instruit le MÊME POINT » (même
  chemise du dossier), si. L'analyste reçoit alors UNE remarque de relecteur ; sa réponse relue est
  retenue sauf si elle est refusée — une remarque n'est pas un refus, et garder une source ancienne pour
  ce qu'elle seule établit reste légitime. `repondre(…, chemises=)` est REQUIS, sans défaut.
Mesuré après déploiement : 2/2 passages citent #749 seul ; qf_6 #1080 `repondu` A, À JOUR ; qualité
financière RVMD 0,00 → 0,33 ; `check_signature_modele_persist` vert (première réponse RVMD reprenable).
Gardes : `check_analyste` §5 ter + relecture (117/0) ; `negatif_analyste.sh` 53/0.

### #112 — les douze mois glissants : une PÉRIODE de la référence, lue au dépôt par les durées

**Arbitrage de l'utilisateur (2026-10-03)** : « lorsqu'il y a une publication trimestrielle, il suffit de
prendre les 4 derniers comptes ; hors résultats trimestriels, l'analyse construit une approximation — pas de
règles rigides ». Un fonds juge la piste de trésorerie d'une société qui accélère sur ses douze derniers
mois, pas sur l'exercice clos (RVMD : −1 223 M$ contre −898 M$).
- **Grammaire** (`formule_grammaire`) : `Concept[ttm]` (`DOUZE_MOIS`) — comme le décalage, la période est une
  propriété de la RÉFÉRENCE (#57/#74) ; `noms_de_la_formule` la projette, [V]/[W] inchangés. Une période est
  `int | "ttm"` : tout tri passe par `cle_de_reference` (des types mêlés lèveraient).
- **Producteur** (`appariement_feed.douze_mois_glissants`) : exercice clos + cumul de l'exercice en cours −
  cumul de la même période l'an passé, chaque terme reconnu par sa DURÉE (#42), cumul = le plus LONG à la
  clôture (MSFT dépose aussi le trimestre isolé), affirmation d'origine préférée ; dernier dépôt = 10-K ⟹
  l'exercice. UNE fin pour tous les flux glissants (la plus récente) ; un terme absent = refus NOMMÉ, jamais
  un repli sur l'exercice ni un recul de la fin (ce serait le chiffre optimiste qu'on retire). Douze mois +
  exercice clos dans une formule = refus (deux intervalles) ; un solde de bilan reste admis (autonomie).
  Provenance : les trois lectures, signes et accessions.
- **Recette ou carte** (`recette_retenue`) : une carte qui lit un concept de la recette sur douze mois prend
  la main (période que la recette ne lit pas — #107 étendu du périmètre au temps).
- **Geste d'analyste** `assurer_carte(refaire=True)` / `executer_chaine --refaire-carte` : refaire une carte à
  jour quand la MÉTHODE s'est enrichie ; jamais déclenché par le système.
- ⚠️ **Mesuré, NON résolu** : l'apparieur classe « sur les quatre derniers trimestres » en `exact` 2/2 malgré
  la consigne — la forme (période déclarée par le traducteur) est l'arbitrage en attente (00-REPRISE).
Gardes : `check_appariement_feed` §9 (fixtures copiées des dépôts RVMD/MSFT) + négatif **30/0** ;
`check_appariement` §11 bis + négatif **50/0** ; `check_collecte_executor` §10/§12 + négatif 40/2 (2 préexistants).

### #113 — la demande précise la période ; l'analyste ne voit que ce qu'il peut citer

**Arbitrage de l'utilisateur (2026-10-04)** : « qui décide sur quelle période se lit un chiffre ? — la
demande la précise », comme un gérant écrit « sur douze mois glissants » ou « sur l'exercice clos ».
Mesuré : l'apparieur, seul juge, lisait « flux d'exploitation sur les quatre derniers trimestres » à
l'exercice clos 2/2 malgré la consigne (pièce #774 : bon libellé, mauvais chiffre — écartée au registre).
- **Contrat du plan** : `CollectionPlanItem.periode` ∈ `PERIODES` (`exercice_clos`, `douze_mois_glissants`,
  `dernier_bilan`, `sans_periode`), REQUISE sur `traduit`, interdite sur `inobtenable` ; persistée
  (migration **052**, nullable = plan antérieur) ; traverse la ligne aveugle (propriété de la lecture).
- **Exécution** : `appariement_feed.appliquer_periode` (pur) — `douze_mois_glissants` réécrit chaque flux lu
  à l'exercice courant en `[ttm]` (un `exact` devient l'agrégat déterministe et le DIT), refuse un flux
  décalé ; `exercice_clos` refuse une carte `[ttm]` ; le cadrage vient de `serie_du_concept`. Une recette de
  FLUX s'efface sur une demande douze mois, même sans carte (`recette_retenue`).
- **#113 bis — `analyste.corpus_montre`** : sur une question de MESURE où `approxime` est fermé, une pièce
  qui, citée seule, ne satisfait pas la nature attendue n'est pas montrée (doctrine de `corpus_citable`
  étendue à la nature ; détenteurs `nature_effective_de` / `nature_satisfait`).
- **#113 ter — fondation = citations ∪ pièces des faits postérieurs lus** (`assembler_answer`) : une note
  qui lit le 8-K s'appuie sur lui ; l'oubli devient impossible au lieu d'être refusé par [P] (#68).
Résultat : RVMD qf_7 #1143 `repondu` A/mesure, autonomie 38,7 mois ; qualité financière 0,33 → 0,67.
Gardes : `check_collection_plan_contract` (+ négatif 22/0), `check_appariement_feed` §10 (négatif 35/0),
`check_collecte_executor` §12, `check_analyste` §5/§13 (négatif 56/0), `check_collecteur`, `check_traducteur`,
`check_collecte_persist`, `negatif_052.sh` 6/0. Suite **4219/0**.

### #114 — distinguer les faits et le jugement : qf_4 scindée (tableau de la dette / revue des clauses)

**Arbitrage de l'utilisateur (2026-10-04)** : « il faut scinder en deux questions pour distinguer les faits
et le jugement ». Logique de fonds : la note crédit sépare le **tableau de la dette** (montants, échéances,
trésorerie en face — un relevé) de la **revue des clauses** (lecture du contrat de prêt, conclusion de
l'analyste). Le défaut : qf_4 (question de MESURE) portait l'ingrédient essentiel `clauses_de_sauvegarde`
— une clause est du texte, donc jamais une `mesure` au sens de `derive_nature` (#51) ; depuis #113 bis
l'analyste ne la voyait même plus. qf_4 était infondable pour TOUTE entreprise endettée (RVMD #1050).
- **qf_4** « Combien l'entreprise doit-elle, à quelles échéances, et avec quelle trésorerie en face ? » —
  mesure, A, `sens_admis` neufs (`tresorerie_nette`, `endettement_soutenable`, `endettement_lourd`),
  encadré inchangé (reprise va_1/va_2 intacte).
- **qf_8** « Les engagements envers les prêteurs et porteurs d'obligations contraignent-ils l'exploitation ? »
  — `interpretation` à plancher **A** (la clause se lit dans le contrat DÉPOSÉ, jamais dans un commentaire),
  `chiffres_cles: []`, rouverte par `financement`, `resultats`, `surprise_execution`, `integrite_comptes`.
- Les 13 liens d'index `qf_4.clauses_de_sauvegarde` ont suivi l'ingrédient
  (`tools/retraits/2026-10-04_scission_qf4_qf8.sql`, gardé, rejeu refusé). `framework_version` non montée
  (précédent #100) : la réponse #1050 reste l'historique de qf_4.
- ⚠️ **Constat en chemin (non corrigé, nommé)** : la même lecture de clause est `mesure` ou `interpretation`
  selon l'`entry_type` que le collecteur a choisi (#779/#780 `fact_financial` → mesure ; #712/#713
  `fact_qualitative` → interprétation). Un texte étiqueté `fact_financial` hérite de l'autorité d'un relevé
  — trou latent de #51. Et #779/#780 sont datées au 31/12/2025 pour des obligations émises en avril 2026.
Gardes : `check_frameworks_definitions` §7 (spec ↔ référentiel, rouge tant que qf_8 manquait à la spec),
`check_analyste` §7 (8 questions, qf_8 sans encadré), `check_manager` §2/§4. Suite **4219/0**.

### #115 — le socle des comptes : un modèle des comptes commun, les questions sont la couche de jugement

**Arbitrage de l'utilisateur (2026-10-04)** : « toutes les questions financières devraient s'intégrer à un
P&L reconstitué qui s'interface avec la valorisation » ; puis « réalise le socle commun des comptes avant de
poursuivre de RVMD vers NVDA ». Logique de fonds : l'analyste construit D'ABORD le modèle des comptes
(résultat, bilan, flux, reliés et bouclés, cinq exercices), au format maison commun à toutes les sociétés ;
les questions en sont des lectures, la valorisation la projection. Les correctifs #104-#113 portaient
presque tous sur la cohérence ENTRE questions (deux dettes nettes, deux périodes, un arrondi recopié) :
c'est le symptôme d'un système où chaque question va chercher ses propres chiffres.

- **Le gabarit est une DONNÉE** (`knowledge/socle_comptes.yaml`) : lignes à recettes (concepts us-gaap
  essayés dans l'ordre, PÉRIODE PAR PÉRIODE — NVDA change de concept de placements fin 2025), équations de
  bouclage (`total = Σ composantes + reste`), lignes calculées. Un « solde du bouclage » rend visible ce que
  le gabarit ne nomme pas (la charge Arm de NVDA, 1 353 M$) ; une équation SANS reste est un CONTRÔLE : un
  écart se PUBLIE avec son montant, il ne s'absorbe jamais (l'effet de change MSFT non lu : −196 M$).
  Le libellé d'un solde ne dit jamais « par différence » (marqueur #78) : agrégat déterministe, il vaut
  relevé (#110).
- **Six états d'une cellule, jamais un zéro inventé** : déposé · solde · par somme · calculé · compté zéro
  (le gabarit dit que l'absence vaut zéro DANS LES ÉQUATIONS — la cellule publiée reste vide) · non déposé.
- **Périodes lues par leurs détenteurs** : `points_annuels`/`serie_du_concept` (exercices),
  `douze_mois_glissants` (#112, jamais de repli sur l'exercice), `points_instantanes` (dernier bilan) —
  importés, jamais recopiés (tenu en AST).
- **Conventions maison, pas votes du comité** (arbitrage du 2026-10-04 : « ce n'est pas de niveau comité
  d'arbitrer les choix de reconstitution des comptes ») : le directeur de la recherche les écrit une fois,
  chaque modèle les applique. (1) Tout financement qui porte intérêt est de la DETTE — les obligations
  locatives n'en sont pas. (2) Un reclassement propre à un émetteur (`socle_comptes_emetteurs.yaml`, clé
  CIK) porte la ligne maison, les concepts, un MOTIF et une PIÈCE, sinon il est refusé au chargement :
  le même concept veut dire autre chose ailleurs (`AccruedRoyaltiesCurrentAndNoncurrent` = la dette
  Royalty Pharma chez RVMD, 548,5 M$ au 30/06/2026, des redevances fournisseur chez un industriel).
  (3) Capital employé (pour NVDA, lot suivant — PROPOSÉ le 2026-10-04, appliqué sauf objection de
  l'utilisateur) : un actif dont le revenu est sous le résultat
  d'exploitation SORT (trésorerie, placements, participations) ; les écarts d'acquisition RESTENT ; le
  rendement hors écarts d'acquisition est publié en second chiffre.
- **Une pièce du dossier** (`socle_feed.publier_socle`) : `metric = socle_comptes`, `fact_financial` ×
  `edgar_official` ⟹ tier A, `mesure` ; datée du dernier fait constaté et du dépôt (#79) ; UNE pièce
  courante par titre, versionnée (A1) à chaque dépôt qui change un chiffre, idempotente sinon.
- **Jointe d'office** (`preparation`) aux frameworks qui déclarent `lit_le_socle: true` (champ REQUIS) —
  qualité financière et valorisation ; les autres ne la voient pas (#108).
- **Les chiffres de l'encadré viennent du socle** (arbitrage « repris du socle ») : `ChiffreCleDeclare.socle
  = {formule sur des lignes du gabarit, periode ∈ dernier_bilan|douze_mois|dernier_exercice}`, en M$ ;
  `completer_encadre(…, socle=)` (paramètre REQUIS) les établit avant les calculs ; l'analyste les VOIT avec
  leur valeur (`chiffres_lus_dans_le_socle`) et ne les rend pas ; la pièce entre d'office dans la fondation ;
  le pont [K] les revérifie contre le socle que la réponse CITE (jamais un autre). Sans socle au dossier :
  non établis, motivés — jamais repris des lignes du modèle.
- **Un ingrédient `depuis_le_socle` ne se collecte jamais** (`ingredients_a_collecter`, détenteur unique) :
  le traducteur ne le voit pas, le pont du plan refuse sa ligne en le nommant.
- Référentiel [U] : un chiffre du socle ne nomme que des lignes du gabarit, sans décalage ; chiffre ou
  ingrédient adossé au socle seulement dans un framework qui le lit.
Gardes : `check_socle_comptes.py` (fixtures `companyfacts` RVMD/NVDA/MSFT copiées du réel) +
`negatif_socle_comptes.sh` ; `check_socle_persist.py` (vraie base, ROLLBACK) + `negatif_socle_persist.sh` ;
`check_frameworks_definitions` §6 bis ; `check_analyste` §5 bis ; `check_dossier` §13 ;
`check_collection_plan_contract` §7 bis. Outil de lecture gratuite : `bash tools/montrer_socle.sh RVMD NVDA MSFT`.

### #116 — les ratios maison : définis une fois, lus dans le socle par le code

**Roadmap 05, capacité 4 bis (2026-10-04), prérequis de la qualité financière de NVDA.** Comme un fonds :
le modèle des comptes porte un onglet de RATIOS dont le directeur de la recherche écrit les définitions
une fois ; chaque analyste les lit, aucun ne les recalcule à sa façon (« le calcul n'est pas fait par le
modèle », arbitrage du 2026-09-28). Conventions maison (pas de niveau comité, arbitrage du 2026-10-04),
appliquées sauf objection de l'utilisateur :
- **Gabarit 1.1.0** : `capital_employe` (ligne calculée) = actif − trésorerie − placements −
  participations − droits d'utilisation − fournisseurs − autres passifs courants (loyers à un an exceptés,
  ligne `obligations_locatives_courantes`) ; les écarts d'acquisition RESTENT, `capital_employe_hors_ecarts_d_acquisition`
  à côté. Le bail n'étant pas une dette, le loyer est une charge d'exploitation : le droit d'utilisation sort.
  **Participations** = lignes `recettes_par_emetteur` : NVDA (CIK 1045810) reclasse
  `EquitySecuritiesWithoutReadilyDeterminableFairValueAmount` (47,9 Md$) et `EquitySecuritiesFvNi`
  (cotées, 42,8 Md$, à l'actif courant) ; chez MSFT les mêmes titres sont déjà dans `LongTermInvestments` —
  une recette commune les compterait deux fois. **Bilan d'ouverture** (nature `ouverture`) : le bilan qui
  précède le premier exercice, pour que le capital MOYEN du premier exercice existe.
- **`knowledge/ratios_maison.py`** (pur, recalculé à la lecture, seule `VERSION_RATIOS` est persistée —
  dans l'empreinte, en changer republie la pièce) : taux d'impôt = impôt ÷ résultat avant impôt borné à
  [0 ; 1] (zéro sur une perte) ; résultat d'exploitation après impôt TEL QUE DÉPOSÉ (la normalisation reste
  le jugement de l'analyste, qf_6) ; rendement = ce résultat ÷ capital employé MOYEN (ouverture + clôture) ;
  capital moyen ≤ 0 ⟹ `non défini` (#104) ; conversion = Σ flux d'exploitation ÷ Σ résultat net sur trois
  exercices (rapport des sommes) ; capital par point de croissance = Δ capital employé ÷ croissance du CA en
  points, premier → dernier exercice ; pente = moindres carrés des cinq rendements. Trois issues, jamais un
  zéro.
- **L'encadré** : `ChiffreDuSocle` porte une `formule` (montant, M$, à une `periode`) OU un `ratio`
  (`RATIOS`, unité vérifiée au référentiel [U]) ; qf_1/qf_2/qf_3/qf_5 lisent les leurs ; leurs ingrédients
  calculables (capital employé, taux d'impôt, série cinq ans, variation du capital, décomposition marge ×
  rotation) sont `depuis_le_socle`.
- **#44 dans l'encadré** : un `calcul` dont un dénominateur est NÉGATIF est non calculable, la valeur
  nommée (`denominateurs_de_la_formule`) — l'autonomie de NVDA (« consommation » −127 006 M$ : il génère de
  la trésorerie) sortait sinon en mois négatifs.
Mesuré sur les vrais dépôts (`bash tools/montrer_socle.sh NVDA MSFT RVMD`, gratuit) : NVDA rendement moyen
111,9 %, pente +37,9 pts/an, conversion 87,5 % ; MSFT 41,0 %, pente −6,3 pts/an (le capital croît plus vite
que le résultat), conversion 135,2 %, 4 657 M$ par point ; RVMD : capital moyen négatif en 2024-2025 ⟹ aucun
rendement, motivé. Fixtures régénérées par `tools/fixtures_socle.sh` (0 point changé). ⚠️ Mesuré avant
d'écrire : une capacité « plusieurs recettes par reclassement » a été retirée — le premier concept NVDA
couvre toute la série, le symptôme n'existait pas.
Gardes : `check_ratios_maison.py` + `negatif_ratios_maison.sh` ; `check_socle_comptes` §12 (+4 mutations) ;
`check_frameworks_definitions` [U] (+6 mutations) ; `check_framework_contract` (dénominateur négatif).

### #117 — lire et annoter : un texte postérieur aux comptes ne périme pas une mesure, il s'annote

**Arbitrage de l'utilisateur du 2026-10-12** (« lire et annoter ; NVDA n'est qu'un exemple, le système doit
s'appliquer à toute situation ou entreprise »). Comme un fonds : NVIDIA annonce le rachat de Hugging Face
le 02/09, après ses comptes du 26/07. Le rendement du capital des cinq exercices passés n'en devient ni faux
ni périmé — l'analyste lit l'annonce, écrit qu'elle ne change pas les exercices passés (et ce qu'elle
changera une fois consolidée), et sa note est à jour. Avant : la lecture d'un fait entrait d'office dans la
fondation (#113 ter) ; sur une question de MESURE, un texte la faisait tomber en `interpretation`, [E]
refusait, donc `corpus_montre` cachait le fait — et TOUTE annonce gelait les mesures jusqu'aux comptes
suivants (NVDA : 5 réponses nées périmées, note de qualité 0,00).
- **Détenteur unique `frameworks.piece_fonde_la_reponse(nature_piece, nature_attendue, approximation=)`** :
  une pièce d'un fait lu FONDE si sa nature satisfait la nature attendue (un relevé pour une mesure — les
  baux chiffrés RVMD de #113 ter restent dans la fondation) ou si la réponse est une approximation ; sinon
  elle ANNOTE : prouvée tirée du dépôt ([P]), elle lève la péremption par ce dépôt (`retirer_faits_lus`,
  inchangé), sans faire ni le rang ni la nature du chiffre.
- Lu par **trois sites** : `analyste.contexte_analyste` (`faits_montrables(faits, lisibles, montrees)` joint
  les pièces non montrées avec leur contenu sous `pieces_a_lire_seulement` ; consigne : les citer dans la
  ligne du fait, jamais dans `cited_entry_ids`) ; `analyste.assembler_answer` (seules les pièces qui fondent
  rejoignent la fondation) ; pont **[P]** (seules elles doivent y être ; une pièce lue ABSENTE du dossier est
  refusée — sa provenance ne se prouverait pas).
Mesuré NVDA (`--sans-collecte --questions=qf_1,qf_2,qf_3,qf_4,qf_5,qf_7`, réponses 1209-1214) : 6 `repondu`
A / mesure, chiffres identiques, chaque réponse porte l'effet du rachat ; note 0,00 → **0,62**. Gardes :
`check_analyste` §5 ter (+3) ; `check_framework_contract` [P] (+3) ; négatifs analyste 62/0, contrat 52/0.
⚠️ Faux vert de harnais rencontré : une mutation par motif textuel vise la PREMIÈRE occurrence — `if
inconnues:` existait plus haut dans `frameworks.py`, la mutation y tombait et le check restait vert. Une
garde neuve prend un nom de variable unique dans son fichier.

### #118 — une mesure rouverte chaque trimestre se lit sur douze mois ; un terme négatif rend un calcul « non significatif »

**Le défaut (2026-10-12, NVDA, deux réponses nées ou restées périmées).** Une réponse est datée par sa pièce
la plus ancienne ; les résultats trimestriels rouvrent toute la qualité financière (#102). Une mesure qui se
lit sur l'EXERCICE CLOS cite donc forcément le rapport annuel, et reste périmée de la publication du T1 au
rapport annuel suivant, quoi que relise l'analyste. qf_4 citait la couverture des intérêts de l'exercice
(503,4 fois, pièce #843) ; qf_6 mesurait les retraitements sur l'exercice clos en janvier.
- **qf_4 (opération de données)** : `couverture_des_interets` passe `depuis_le_socle`, et l'encadré lit
  `resultat_exploitation_douze_mois` et `charges_interets_douze_mois` dans le socle ; la couverture est
  calculée par le code (NVDA : 197 579 / 464 = 425,8 fois au 26/07/2026).
- **qf_6 (arbitrages de l'utilisateur, 2026-10-12, comme un fonds qui fait une revue de qualité des
  résultats)** : (1) la mesure porte sur les **douze derniers mois**, refaite à chaque publication ; (2) chaque
  retraitement compte pour sa **taille, sans compensation** : NVDA « 2,6 % » était un solde où +6,4 Md$ de
  rémunérations en actions et ≈ −10 Md$ de plus-values sur participations s'annulaient (≈ 14 % poste par
  poste). L'analyste RELÈVE trois sommes dans les rapprochements publiés (exercice clos, cumul en cours, même
  cumul l'an passé ; zéro pour les deux derniers si le dernier rapport est l'annuel) ; le code en tire les
  douze mois et la part du résultat net des douze mois (lu dans le socle). Convention maison : la somme
  « sans compensation » se fait PAR PÉRIODE (un poste qui change de signe d'une période à l'autre est une
  approximation assumée).
- **`ChiffreCleDeclare.non_significatif_si_negatif`** (liste de termes d'un `calcul`) : prolonge #44 du
  dénominateur aux termes NOMMÉS. Une couverture des intérêts sur une perte d'exploitation (RVMD : −1 627 M$
  sur douze mois, 59 M$ d'intérêts) sort « non significatif », la perte nommée, jamais −27,4 fois. Déclaré par
  chiffre, jamais généralisé : une marge négative, elle, est un niveau. Contrat : seulement sur un chiffre
  calculé, termes présents dans la formule.
- **`facultatif` est MONTRÉ à l'analyste** dans `chiffres_cles_demandes` (+ consigne) : RVMD qf_7 #1234 est
  sortie « sans fondement » faute de la prévision de la direction, un chiffre facultatif que le modèle ne
  savait pas tel. Relancée une fois après le correctif : #1235 `repondu` A (38,4 mois). Un passage n'est pas
  une preuve de stabilité, et c'est la dette bloquante de la production qui l'a rendu possible : la réponse
  moins bonne a remplacé la bonne.
Gardes : `check_framework_contract` (+4) + négatif **56/0** ; `check_analyste` (+2) + négatif ;
`check_frameworks_definitions` (référentiel réel) ; `check_signature_modele_persist` reste ROUGE tant que RVMD
qf_6 #1080 n'est pas réémise au nouvel encadré (garde « pas de dette », #100).

### #119 — `PERIODES` n'a pas de valeur « cumul d'une période intermédiaire », et une collecte deux fois
lancée par erreur double-écrit en prod

**Le défaut (2026-10-12, NVDA qf_6, réponse #1270).** Une fois le crédit DeepInfra rétabli, la réémission
NVDA qf_6 a produit `retraitements_cumul_en_cours = 222 M$ (« cumul S1 FY2027 »)` et
`retraitements_cumul_an_passe = 0 M$` — **vérifié FAUX contre le vrai 8-K** (accession
`0001045810-26-000073`, EX-99.1 `q2fy27pr.htm`, fetch direct `sec.gov`/`data.sec.gov`, hors dépense
modèle) : le tableau réel a cinq colonnes (Three Months : 07-26/04-26/07-27(N-1) ; Six Months :
07-26/07-27(N-1)) et la ligne « Total impact… » vaut 222/247/101/**469**/**263**. 222 est la colonne
TROIS MOIS, pas SIX MOIS (vraie valeur semestrielle 469) ; 0 n'existe NULLE PART dans le tableau (vraie
valeur du comparatif N-1 : 263) — même famille que #78, « tous les nombres justes, le fait faux », les
quatre contrôles du manager gardent la structure, jamais le sens. **Retiré**
(`tools/retraits/2026-10-12_nvda_qf6_cumul_errone.sql`).

**Cause, et choix de l'utilisateur (option A, 2026-10-12)** : `PERIODES` (migration 052) n'avait aucune
valeur pour « cumul semestriel + comparatif N-1, mêmes colonnes » — la demande de collecte (#113, « la
demande précise la période ») ne pouvait donc pas désigner précisément ce que l'encadré qf_6 exige. Le
fetch avait atteint la bonne page (les deux colonnes y sont), mais rien dans la demande ne cadrait sur la
bonne colonne. **Corrigé, migration 053 : `cumul_publie`, cinquième valeur de `PERIODES`** — un cumul TEL
QUE L'ÉMETTEUR LE PUBLIE dans son dépôt intermédiaire, avec son comparatif N-1, JAMAIS recalculé ;
distinct de `douze_mois_glissants`, qui est une fenêtre que LE SYSTÈME reconstruit lui-même depuis des
concepts XBRL de flux (`appariement_feed.appliquer_periode` ne traite pas `cumul_publie` : elle tombe dans
sa branche « inchangé », comme `dernier_bilan`/`sans_periode` — ce n'est pas un oubli, cette valeur ne
concerne QUE les lignes web).

**Second défaut trouvé en traçant la cause jusqu'au bout** : `construire_requete_web` (le point qui
fabrique la requête du search-worker) ne lisait **jamais** `ligne.periode` — même la valeur
`douze_mois_glissants`, qui existait déjà, était silencieusement perdue dès qu'une ligne partait vers le
web plutôt que vers l'appariement EDGAR. Ajouter `cumul_publie` au vocabulaire sans réparer ce câblage
n'aurait rien changé. **Corrigé** : `_PHRASE_PERIODE` (détenteur unique, #46, couverture de `PERIODES`
vérifiée par un `assert` au chargement du module) traduit chaque valeur en une phrase explicite ajoutée à
la requête web ; pour `cumul_publie`, la phrase dit explicitement « ne recalcule RIEN » et nomme le risque
de colonne (trimestre vs cumul). Le prompt du traducteur (`traducteur.py`) enseigne désormais la
cinquième valeur et la distinction `cumul_publie`/`douze_mois_glissants` (reconstruit vs publié) — jamais
un durcissement de formulation sans garantie de code (`feedback_jugement_modele_instable_entre_passages`) :
la garantie est que `_PHRASE_PERIODE` couvre toujours exactement `PERIODES`, pas le choix de mots du
modèle. Vérifié par mutation : retirer `phrase_periode` de la requête fait rougir 6 asserts nommés de
`check_collecte_executor.py §5ter` (89/0, sur une copie, avant de réappliquer le correctif).

⚠️ **Deux mutations de `negatif_collecte_executor.sh` réparées au passage, sans rapport avec #119** :
« ni inventaire ni carte » (le motif portait un `\n` dans le MOTIF, que le harnais ne convertit jamais —
règle de l'en-tête de `_negatif.sh` — donc ne matchait jamais rien ; réduit à une ligne) et « passe devant
la consigne » (indentation du motif obsolète depuis un refactor antérieur, 8 espaces au lieu de 4). Un
troisième échec préexistant, documenté et laissé tel quel : « aucune VALEUR de consigne ne contient un
fragment » (script mort avant son bilan — débogué ailleurs, pas un effet de #119).

**Vérifié contre le vrai modèle** (NVDA qf_6, plan #233, réponse #1289) : le traducteur emploie la 5ᵉ
valeur (`periode="cumul_publie"` posée sur `ecart_publie_ajuste`), et l'analyste rend désormais
`repondu` A **honnête** — « il ne donne que le rapprochement du seul T2 FY2027 … sans le cumul
semestriel » → les chiffres cumulés sortent `non établi`, jamais un trimestre recopié sous l'étiquette
semestrielle comme #1270. Résidu nommé, de moindre sévérité : le search-worker a épuisé ses 6
itérations sans re-extraire la colonne Six Months du tableau réel — il a réutilisé l'entry déjà en
base (Three Months seulement). Ce n'est plus un risque de fabrication (l'analyste le voit et le dit),
c'est une limite de profondeur de collecte, à reprendre séparément si le chiffre exact importe.

**Incident de méthode, à ne pas reproduire.** Un premier essai (`timeout 300 bash … | tail`) a rendu
exit 143 mais le `docker run --rm` sous-jacent a continué seul, détaché ; une relance `nohup … &` lancée
en parallèle a produit DEUX collectes concurrentes (plans #227/#228) écrivant dans la MÊME base en même
temps — chacune a cru réussir. **Toujours vérifier `ps aux` / `docker ps` avant toute relance** d'un
outil qui écrit en prod, et utiliser le `run_in_background` du harnais plutôt qu'un `nohup … &` imbriqué
(qui double le backgrounding et rend le process réel introuvable depuis l'extérieur).

**Constat #118 fermé en code** (`tools/executer_chaine.py`, maillon 1) : `--questions=` restreint
désormais AUSSI la collecte, pas seulement l'analyse — `executer_collecte_framework`/`traduire`
savaient déjà le faire (lot 5, bouclage), seul ce passage ne le branchait pas.

### #120 — le traducteur reçoit l'horloge : la date du jour et la clôture des derniers comptes publiés

**Défaut mesuré (2026-10-13, en cherchant pourquoi qf_8 NVDA #1237 était périmée).** Plan #221 (NVDA ×
qualite_financiere, 2026-10-12) : **19 lignes sur 19** ancrées « clôture du dernier exercice fiscal »,
source « 10-K », six semaines après le dépôt du 10-Q clos le 2026-07-26 — y compris les lignes
`dernier_bilan`. Le traducteur n'avait ni date ni connaissance du dernier dépôt
(`feedback_agent_sans_horloge`). Les chiffres s'en sortaient par le socle (qui lit le dernier dépôt) ;
la revue des clauses (qf_8) non : ses pièces (10-K de janvier, prospectus du 16/06) précèdent la clôture,
et une réponse a l'âge de sa plus ancienne pièce citée (`actualite.date_effective`) — qf_8 naissait
périmée à chaque trimestre que les résultats rouvrent (arbitrage qf_8 du 2026-10-12). Le vrai 10-Q dit
pourtant « As of July 26, 2026, we complied with the required covenants under the outstanding notes ».

**Ce que ferait un vrai fonds** : l'analyste crédit qui met à jour sa revue des clauses après le T2 lit
le 10-Q du T2 (conformité déclarée à la clôture, financements nouveaux), pas le rapport annuel.
Correctif technique, aucun arbitrage métier.

**Correctif** (`traducteur.py`) : `HorlogeDuPlan(date_du_jour, derniere_cloture)` est un paramètre
REQUIS de `contexte_traducteur` (sans défaut, comme `emetteur`) ; `horloge_du_plan` la lit sur
`horloge_du_titre` + `derniere_cloture_publiee` (détenteurs uniques : le plan vise le dépôt contre lequel
la réponse sera jugée). Le contexte porte `calendrier` (clôture `null` + « INCONNUE » dite, jamais
devinée). Consigne : RÈGLE DE FRAÎCHEUR — `source_pressentie` nomme d'abord le rapport périodique qui
couvre cette clôture, `ancre` la clôture DATÉE, y compris pour une clause (`sans_periode`) ; seule
exception `exercice_clos`. Checks : `check_traducteur §7` (10 asserts), négatif 22/0 (9 mutations
neuves + 1 réalignée) ; horloge réelle lue gratuitement : NVDA 2026-07-26, RVMD 2026-06-30, MSFT
2026-06-30 (sa clôture d'exercice — le 10-K, à juste titre).

**Vérifié contre le vrai modèle** (plan #235, `--questions=qf_8`, $0,0004 de traducteur) : les 3 lignes
visent « 10-Q du trimestre clos le 2026-07-26 », ancre « Clôture du 2026-07-26 ». La pièce #905 (10-Q,
Note 9, citation exacte de la conformité au 26/07, vérifiée contre EDGAR) remplace #395 dans
`clauses_de_sauvegarde`. **Mais qf_8 #1296 reste périmée** : les deux autres lignes ont échoué au
collecteur (mandats 2612/2613, voir ci-dessous) ; `marge_avant_declenchement` garde #845 (16/06) en
vigueur, que l'analyste cite légitimement (#111 joue par point).

**Défaut distinct, préexistant, nommé (non corrigé)** : le search-worker omet `portee_temporelle` sur
les longs passages (70-190 k jetons après 6 itérations d'outils) et ne se corrige pas en relance (5 à 8
tentatives) — **15 mandats `echec_collecte` sur ce motif depuis le 2026-09-25**. La règle de datation vit
en suffixe de code (`worker.py`), la consigne en base n'en dit rien. Le contrat refuse à juste titre
(rien de faux n'est écrit), mais la collecte se perd. Résidu de #905 : sa prose attribue au 10-Q la
formule « covenants protecteurs limités » du prospectus (même famille que #848).

### #121 — l'exemple de sortie d'une consigne est un point de contrat : il se valide contre le contrat

**Cause du « défaut distinct » de #120.** Le collecteur ne rendait pas `portee_temporelle` parce que
l'EXEMPLE JSON de sa consigne en base (`agent_prompts`, `search-worker` et `ingestion-agent`, v2) portait
encore `"source_date"`, retiré du contrat par la 045 (#79, 2026-09-23) — et la consigne dit « aucune clef
hors de l'exemple ». La règle de datation, ajoutée en suffixe de code (`worker.py`), était contredite par
l'exemple ; sur les longs passages, le modèle suivait l'exemple (erreur Pydantic exacte des mandats
2612/2613 : `portee_temporelle` manquant + `source_date` interdit). 15 mandats `echec_collecte` perdus du
2026-09-25 au 2026-10-13. Même panne que la 037 (`covers`), un cran plus loin : **le troisième point de
synchro de la règle #19/#39 n'avait aucune garde.**

**Correctif.** (1) Exemples corrigés dans `provenance-cards/prompts/10-ingestion-agent.md` et
`11-search-worker.md` (constatée, deux dates distinctes) + phrase « plus de `source_date` » ; (2) migration
**054** générée par `_gen_054.py` (relit les fichiers committés ; la base était leur miroir exact,
vérifié avant), garde `054/K` éprouvée en négatif sur la base d'avant (lève « 0 sur 2 ») puis appliquée ;
(3) **`check_prompts_exemples.py`** : chaque pièce de l'exemple de sortie est validée par `ProducedEntry`
au FICHIER (§1) et EN BASE (§2, lecture seule, `CHECK_DB_URL`). Négatifs : rouge sur les fichiers d'avant
correction et sur la base d'avant la 054, sur exactement les deux champs du refus de production. Ferme la
classe (tout champ futur retiré du contrat), pas seulement ce cas. Rattaché à `app/knowledge/ARCHITECTURE.md`.

**Vérifié contre le vrai modèle** (plan #237, NVDA `--questions=qf_8`) : aucun échec de validation ;
pièces #907 (marge avant déclenchement : aucun seuil, conformité au 26/07) et #908 (aucun défaut au
26/07), datées au 26/07 ; réponse **#1303** `repondu` A `aucune_contrainte`, cite [907, 905, 847, 865, 866],
**courante**. Qualité financière NVDA **1,00** (8/8 courantes). Relu contre le 10-Q : 33 366 M$, 25,0 Md$
en sept tranches, 1 000 M$ à moins d'un an, phrase de conformité — justes. Résidu nommé : la prose
attribue au 10-Q la date de l'indenture (16/09/2016), « covenants protecteurs limités » et « aucune clause
de changement de contrôle activée », absentes de ce dépôt (reprises du prospectus/10-K) — même famille que
#848 ; sans effet sur la conclusion.

### #122 — l'identité de l'émetteur est une donnée de référence : jamais déduite d'une pièce de son dossier

**Défaut mesuré (2026-10-13, relance de la défendabilité RVMD après l'approbation FDA, plan #238).**
`material_events.resolve_cik_for_ticker` relisait le CIK dans la `source_url` EDGAR la PLUS RÉCENTE du
corpus du titre (« gratuit, sans appel réseau »). La collecte de défendabilité range légitimement sous
RVMD des dépôts de CONCURRENTS (option A, #93) : un communiqué Silexion (CIK 2022416, pièce #917, 30/09)
est devenu la pièce la plus récente, et au maillon 2 toute l'horloge de RVMD a été celle de Silexion —
11 de ses 8-K (dont deux avis de radiation Nasdaq) lus et écrits comme « lectures de dépôts » DE RVMD
(#932-#942), joints d'office comme faits postérieurs de l'émetteur, tandis que l'approbation FDA (26/08)
et les baux (27/08) de RVMD disparaissaient de l'horloge. Silencieux : aucun contrôle ne compare le
CIK lu à celui du symbole. Le maillon 0 du même passage avait encore le bon CIK (avant la collecte).
Jumeau, même défaut : `financials_feed.run_financials_feed` (CIK du capex pris sur la première pièce
financière à adresse EDGAR).

**Ce que ferait un vrai fonds** : l'identité d'un émetteur vient du référentiel (registre de la SEC),
pas des documents rangés dans son dossier — un dossier contient par construction des pièces sur
d'autres sociétés (concurrents, clients, partenaires).

**Correctif** : les deux jumeaux lisent le CIK au registre via `symbole_de_marche` (#11) + `resolve_cik`
(mémoïsé par processus) ; plus aucune lecture du corpus. `None` (privé, sans symbole, registre
injoignable) reste `unavailable`, jamais « aucun événement ». Check : `check_material_events` §#122 (un
dossier RVMD dont la pièce la plus récente est l'URL réelle de #917 doit rendre 1628171), négatif sur le
code d'avant : rend 2022416, 4 FAIL nommés. Mesuré avant correctif : seul RVMD était touché (NVDA, MSFT
justes par chance).

**Retrait** : `tools/retraits/2026-10-13_rvmd_identite_silexion.sql` — réponses #1304-#1309 (restaure
#689-#694) et pièces #932-#942 ; trace JSON/TXT à côté. #917/#920 (pièce de concurrent) conservées.

### #123 — le plan de collecte vise l'horloge de CHAQUE question, pas seulement la dernière clôture

**Défaut mesuré à blanc (2026-10-13, jalon « note d'initiation », modèle économique, aucune écriture).**
NVDA : lignes ancrées au rapport annuel du 26/01 sur des questions (me_2/me_3/me_4) que les comptes du
26/07 rouvrent ; RVMD : « produit non encore commercialisé » lu au rapport annuel 2025, alors que
l'approbation FDA du 26/08 rouvre me_1/me_5. La clôture des derniers comptes (#120) ne suffit pas : une
réponse est jugée contre le dernier fait qui rouvre SA question (#89). Même cause que la défendabilité RVMD
(5/5 périmées).

**Comme un fonds** : l'analyste qui met une section à jour sait ce qui l'a rouverte — de nouveaux comptes
imposent de relire le dernier rapport ; un fait postérieur aux comptes (approbation, rachat) se lit et
s'annote (#117), il n'oblige pas à jeter les pièces des comptes, mais s'il change ce que la section décrit,
on en cherche les conséquences (prix de lancement après une autorisation).

**La règle** (`traducteur.fraicheur_des_questions`, pur, sur l'ancre et les notes de `horloge_du_titre`) :
par question, `depuis` = SEUIL (#102) du dernier dépôt qui la rouvre et que l'analyste ne peut pas
simplement lire (nouveaux comptes, faits antérieurs à la clôture) ; `a_lire` = les faits postérieurs aux
comptes (`faits_a_lire`, détenteur unique) — ils ne fixent JAMAIS la date minimale (1ʳᵉ version mesurée :
20 lignes NVDA ancrées sur le rachat de Hugging Face). Trois états (`fait_important` / `aucun_fait` /
`inconnu`). `HorlogeDuPlan.fraicheur` est requis : une question absente fait refuser le contexte.
**Garde en code** (`lignes_exercice_clos_perimees`) : une ligne `exercice_clos` sur une question dont la
date minimale dépasse la clôture du dernier EXERCICE publié (`derniere_cloture_annuelle_publiee`, lue sur
le flux : `MaterialEvent.periode_publiee_annuelle`, rapport 10-K/20-F/40-F déposé avec le communiqué) est
renvoyée UNE fois au modèle, puis le plan est refusé nommément ; le coût des deux appels est cumulé (#41).
NVDA (clôture = trimestre) refusé, MSFT (30/06 = exercice) admis. La consigne seule ne tenait pas.
**Le modèle économique lit le socle** (`lit_le_socle: true`, `me_3.marge_brute_sur_plusieurs_periodes`
`depuis_le_socle`) : une série pluriannuelle tirée du rapport annuel naissait périmée, la pièce du socle
est datée du dernier dépôt (choix pris comme un fonds — le modèle des comptes sert toute la note).
Gardes : `check_traducteur` §8/§9 (54) + négatif **42/0** ; `check_evenements` (clôture d'exercice, dépôts
MSFT réels) + négatif **34/0** ; `check_frameworks_definitions` [U]. Outil : `tools/acceptation_traducteur.sh
TICKER:framework:archetype …` imprime l'horloge par question et le plan, sans écrire.

### #124 — un budget de temps se calibre sur une mesure, et le temps d'une recherche est dans l'écriture du modèle

**Le défaut (2026-10-13, RVMD × modèle économique, plan #242).** 12 lignes web sur 19 coupées par le chien
de garde de 180 s (#73), donc 12 mandats `source_indisponible` et deux questions `non_fondable` faute de
collecte. Le garde bornait l'infini ; ses 180 s n'avaient jamais été confrontés à une ligne saine.

**Mesuré avant de corriger** (`tools/mesurer_ligne_web.sh <plan> <ligne>…`, sans écriture, requête
rebâtie par les détenteurs de production) : les outils (recherche, lecture de page) pèsent ~15 % du
temps ; le reste est l'ÉCRITURE du modèle (~30-40 jetons/s). Le pire tour : celui où le modèle cesse de
chercher a écrit 7 677 jetons en 185 s de texte libre — que `run_tool_json_agent` JETTE avant de refaire
une clôture JSON. Une ligne saine prend 144 à 251 s.

**Ce que ferait un vrai fonds** : on donne à l'analyste le temps de chercher, pas celui de rédiger un
brouillon qu'on jette ; et on fixe ce temps sur ce que prend une recherche normale, pas au jugé.

**Les règles.**
- `run_tool_json_agent(…, max_tokens_recherche=)` plafonne chaque tour de RECHERCHE, jamais la clôture
  (le JSON contractuel n'est pas coupé). Un tour coupé (`finish_reason == "length"`) clôt la recherche
  SANS exécuter ses appels d'outils (arguments possiblement tronqués). Détenteur unique du plafond :
  `settings.WEB_TOUR_MAX_TOKENS` (2048 ; un tour qui appelle un outil écrit ≤ 1 300 jetons, mesuré).
- `settings.WEB_LINE_BUDGET_S` recalibré 180 → **360 s** (≈ 1,5 × le maximum mesuré) ; le pire cas est
  désormais borné par construction (6 tours plafonnés + clôture).
- Résultat : sur les 18 lignes à collecter du plan, 6 en passage réel (plan #245) + 12 mesurées à blanc,
  **0 coupée** (critère A1 bis : ≤ 2/19). Une ligne (1013) a rendu une sortie hors contrat 1 fois sur 5 :
  instabilité de modèle, mandat nommé relançable, sans rapport avec le budget.
- ⚠️ Non traité : les lignes s'exécutent en SÉRIE (19 × ~3,5 min ≈ 1 h par framework) ; paralléliser
  exige une connexion par ligne (une connexion asyncpg ne se partage pas) — chantier distinct.
Gardes : `check_runner_telemetry` §10 (plafond aux tours de recherche, jamais à la clôture, tour coupé sans
outils, `settings` lu par le worker en AST) + `negatif_runner_telemetry.sh` **5/0**.

### #125 — le rappel : un raffinement d'ordre 1, débrayable (catalogue 1.4.0, principe fondateur n° 3)

**Le défaut (2026-10-14, RVMD, 8-K du 08/10 — tirage de 250 M$ du prêt Royalty Pharma).** La note #498
retenait `financement` (juste) ET `reglementaire_favorable`, en citant « in connection with the FDA's
approval of RASONQUE » — l'approbation du 26/08, déjà notée, RAPPELÉE comme condition du tirage. me_1 RVMD
était périmée à tort. Libellés « annoncé par ce dépôt » + consigne (1.3.0) : **mesurés insuffisants**
(#503 identique) — le modèle ne pouvait pas savoir que le fait était déjà publié.
**Arbitrage de l'utilisateur (2026-10-14)** : distinguer nouveau / rappelé, SANS qu'un fait nouveau puisse
passer pour un rappel, et avec un retour rapide à la règle simple si le module laisse passer des cas
problématiques (principe fondateur n° 3 : ne pas s'épuiser sur un ordre 1 qu'un ordre 0 gère).
**La règle** (`note_flash.py`, contrat `note_flash_schema.py`) :
- le modèle VOIT les notes précédentes de l'émetteur (`precedentes_de`, date + types ANNONCÉS + extrait) et
  peut marquer un élément `rappel_du` ; jamais sur une `surprise` ;
- `verdict_rappel` (détenteur unique) n'ADMET le rappel que si une note d'un dépôt antérieur a annoncé CE
  type à CETTE date ; sinon l'élément compte comme NOUVEAU, motif nommé (dans le doute on rouvre) ;
- les `types` persistés restent ceux de l'ordre 0 ; `relire_note` écarte les rappels admis À LA LECTURE,
  sous l'interrupteur `rappels_ecartes` de `frameworks.yaml` (requis) ; une note faite que de rappels se
  lit `routine`, jamais un ensemble vide ; le résumé DIT le rappel écarté.
- **Mesuré sur le réel** (RVMD #521) : avec l'historique sous les yeux, le modèle a OMIS le passage
  rappelé au lieu de le marquer — résultat juste (financement seul, me_1 de nouveau à jour), mais la
  vérification n'a pas joué, et une omission échappe à tout contrôle. D'où : interrupteur coupé ⟹
  l'historique n'est plus montré. **Retour à l'ordre 0** = `rappels_ecartes: false` (rappels marqués :
  effet immédiat, aucune relecture) + version du catalogue montée + relecture des notes (omissions passées,
  ~0,3 cent pour RVMD/NVDA/MSFT). Risques résiduels nommés : un fait nouveau du même type et de la même date
  qu'un fait noté ; un fait nouveau omis parce que cru déjà publié — ne se voit qu'à la lecture des notes.
Gardes : `check_note_flash` §9 (74/0, fixture du 8-K réel du 08/10) + `negatif_note_flash.sh` **30/0**
(dont 2 mutations caduques réparées, préexistantes). Notes 1.4.0 : RVMD #521-#527, NVDA #528-#529, MSFT #530.

### #126 — une fiche du collecteur ne dit que ce que son document écrit : extraits littéraux vérifiés, lecture à part

**Le défaut (2026-10-14, défendabilité RVMD/NVDA, relue contre EDGAR).** Cinq fiches du collecteur web
disaient PLUS que leur document : une extrapolation (#1028 : « un programme complet représenterait 2 à
4 Md$ » sous l'autorité du 10-Q, tier A), une fausse attribution (#1025 : échéances de brevets du 10-K
prêtées au 10-Q), deux paraphrases inventées (#1087 « demande excédant l'offre », #1086 prix des composants
lus comme une réaction des volumes), une fiche mêlant trois documents (#1069). L'analyste les a recopiées
fidèlement ; les quatre contrôles du manager ne pouvaient pas le voir (#78 : structure, jamais sens). Le
guichet #78 non plus (« représenterait » hors des 11 marqueurs).

**Arbitrage de l'utilisateur (2026-10-15), comme un fonds** : une fiche de lecture qui fait dire au document
ce qu'il ne dit pas est retirée, avec les notes qui s'appuient dessus (`tools/retraits/2026-10-15_
defendabilite_pieces_infideles.sql` : 5 fiches au registre des pièces écartées, 11 réponses retirées) ; et le
directeur de la recherche impose une règle de FORME — l'extrait entre guillemets, vérifiable mot pour mot,
le commentaire de l'assistant à part, sans l'autorité du document. Préféré à une liste de mots suspects (ne
voit ni fausse attribution ni paraphrase) et à un second agent relecteur (jugement instable, #68).

**La règle (`worker.py`, contrat `ProducedEntry`, `knowledge/citation.py`) :**
- `ProducedEntry.extraits` REQUIS, sans défaut : ≥ 1 extrait de ≥ 20 caractères pour toute fiche tirée d'un
  document ; vide seulement pour `llm_memory` (aveu, pas de document) et `agent_synthesis` (`SOURCES_SANS_EXTRAIT`).
- `RetrievalLog.textes` garde le TEXTE que les outils ont mis sous les yeux du modèle, par adresse (texte de
  `fetch_url`, adresse demandée ET finale ; texte d'extrait d'un résultat de recherche — jamais une accroche
  de lien). `_normalise_entry` vérifie chaque extrait contre les textes de SA `source_url`
  (`citation.extrait_introuvable`, détenteur unique de la normalisation — typographie, espaces, casse,
  rien d'autre — partagé avec la note flash #90) ; un seul introuvable ⟹ la fiche ENTIÈRE est refusée,
  motif journalisé, la ligne finit en mandat (#25). Une adresse jamais lue n'est plus rétrogradée en
  `llm_memory` (#28) : elle est refusée. `log` est un paramètre REQUIS des deux fonctions.
- Le texte stocké de la fiche est COMPOSÉ par le code avec les seuls extraits, et son TITRE aussi
  (`titre_de_fiche` : « Extraits — <document> », il nomme, n'affirme rien — trouvé en production le
  2026-10-15 : #1133 titrée « RASolute 302 n'a PAS échoué », que ses extraits ne disaient pas ; l'analyste
  lit le titre) ; le doublon se juge sur le contenu ; ses valeurs structurées
  partent avec la lecture. La prose du collecteur devient une ligne SÉPARÉE (`_lecture_du_collecteur`) :
  `agent_synthesis` (donc `interpretation` au guichet, tier B-), étiquetée `lecture_du_collecteur`, sans
  adresse (elle ne prouve pas qu'un dépôt a été lu, #103), écrite dans la même transaction que sa fiche (donc
  sa SŒUR au dossier, #107) ; elle tombe si elle est sous le plancher du mandat. `max_entries` se compte en
  FICHES (`WorkerExchange`). Une fiche à extraits vérifiés contre UNE adresse ne peut pas mêler deux
  documents : la règle multi-documents ne garde plus que la restitution de mémoire.
- Prompts `search-worker`/`ingestion-agent` : exemple + règle 10 (migration **055**, générée par `_gen_055.py`
  depuis les fichiers ; la base était leur miroir exact, vérifié ; garde `055/K` éprouvée sur la base d'avant).
⚠️ Effet attendu : moins de fiches, des fiches plus sèches (citations en anglais) ; une question de jugement
se fonde sur les extraits (#88), le jugement est celui de l'analyste. Coût d'erreur nommé : un extrait exact
sorti de son contexte (négation, conditionnel dans la phrase voisine) passe — il se voit à la relecture.
Gardes : `check_search_worker` §11 (cas réels du CFO Commentary NVIDIA copiés d'EDGAR) + `negatif_search_worker.sh`
**21/0** ; `check_provenance` §5 réécrit ; `check_prompts_exemples` (rouge sur la base d'avant la 055).
⚠️ Faux vert trouvé par le test négatif : une garde « clef `extraits` absente » était subsumée par « liste
vide » — aucune mutation ne l'atteignait ; fusionnée.

### #127 — le standard de collecte : une note se date par le standard sous lequel elle a été instruite

**Arbitrage de l'utilisateur (2026-10-15)**, après #126 : ~390 fiches du collecteur écrites AVANT les
extraits vérifiés restaient citables, et 21 des 28 réponses fondées en vigueur (RVMD/NVDA) s'appuyaient sur
au moins une — dont #1057, jumelle de la #1025 retirée, citée le soir même par 4 réponses de défendabilité
RVMD. L'utilisateur veut aller vite au bout (note de comité), ne pas chercher des erreurs que la règle
corrige déjà, ne pas réinstruire deux fois, et ne pas laisser des données obsolètes brouiller les prochains
correctifs. **Comme un fonds** : pendant la mise au point de la méthode, on DATE chaque note par le standard
sous lequel elle a été instruite, on la laisse affichée « à refaire au standard courant », et on refait tout
le dossier une fois la méthode figée — ici le premier passage du test A11, qui EST la reconstruction.
Retenu : ni réinstruction ni requalification maintenant (requalifier ferait chuter toutes les notes en
pleine série de correctifs, pour un résultat que la reconstruction produira de toute façon).

**La règle** (`knowledge/standard_collecte.py`, détenteur unique) : une pièce est AU STANDARD si elle est
produite par le code (`content_structured.metric` — aucune fiche du collecteur n'en porte, mesuré sur toute
la base ; impossible depuis #126), une lecture de dépôt (`lecture_du_depot`), une pièce sans document
(`agent_synthesis`, `llm_memory`), ou une fiche à extraits (`PREFIXE_FICHE`, que le worker écrit) ; sinon
elle est au standard ANTÉRIEUR. Recalculée à la LECTURE, jamais stockée (#53) : la marque disparaît quand la
note est refaite. Servie aux trois niveaux (`PieceCitee.au_standard`, `ReponseResumee.standard_anterieur`,
`SyntheseFramework.n_standard_anterieur`, requis sans défaut) et LUE par les trois écrans.
**Règle de conduite** : une réponse marquée « standard antérieur » est provisoire — on ne remonte JAMAIS son
fil pour en tirer une erreur à corriger (ni à la relecture d'un chapitre, ni quand la valorisation en reprend
un chiffre). Les chapitres jamais instruits (secteur, management, valorisation) sont propres d'office : un
framework ne lit que les pièces classées sous ses questions (#108).
Gardes : `check_parcours` §5bis + §7 (point de lecture des écrans) ; `negatif_parcours.sh` **32/0** (dont deux
mutations rendues caduques par ce lot, réparées, et une garde d'écran verte sous mutation — le nom du champ
apparaissait deux fois : le jeton porte désormais la condition).
Mesure réelle (`tools/montrer_parcours.sh`) le 2026-10-15 : RVMD 4/5/5 réponses au standard antérieur
(qualité financière / défendabilité / modèle économique), NVDA 3/·/5.

### #128 — une réponse hors contrat ne fait plus tomber le lot : lecture tolérante du premier tour

**Le défaut (2026-10-15, NVDA × défendabilité, réinstruction sous #126).** L'enveloppe `AnalysteSortie`
valide toutes les réponses d'un coup : une seule réponse fautive (mo_4, `sans_fondement` portant ses
chiffres) faisait LEVER le premier appel — le passage est mort APRÈS la collecte (payée, persistée), sans
aucune réponse écrite. Le renvoi unique (#101) et sa protection (#109) ne couvraient que le SECOND tour.
**La règle** (`analyste._lecture_tolerante`) : sur `AgentOutputInvalid` au premier tour, la sortie brute est
relue question par question ; les réponses conformes sont gardées telles quelles (aucune réparée), chaque
question fautive devient un refus NOMMÉ portant l'erreur du contrat, qui suit le renvoi unique ; sortie
illisible ⟹ chaque question interrogée en refus nommé. Le coût des appels ratés est porté (#41). Comme un
fonds : une note dont un paragraphe est mal rédigé revient à l'analyste pour CE paragraphe, on ne jette
pas les autres. Gardes : `check_analyste` §7 quater (143/0) + `negatif_analyste.sh` **67/0** (dont une
mutation d'abord verte : sans la surcharge, la question revenait quand même — mais « omise », pas « hors
contrat » ; le motif est désormais asserté).

### #129 — la fraîcheur se juge dans la DURÉE DE VIE de ce que chaque pièce fonde ; le communiqué de résultats se LIT

**Le défaut (2026-10-16, A4 management).** Une réponse prenait la date de sa pièce la plus ANCIENNE ; toute
question rouverte par les résultats devait donc être refondée chaque trimestre sur des pièces du trimestre.
Un historique (rachats sur cinq ans, acquisitions passées) vieillissait comme un solde : RVMD ma_1-ma_3
(#1451-#1453) sont nées périmées, le plan NVDA × management a été refusé par la garde #123 (7 lignes
« exercice clos » pour un historique pluriannuel).

**Arbitrages de l'utilisateur (2026-10-16, `roadmap/V3/06-regle-fraicheur.md`), comme un fonds** : la note
d'initiation cite des documents de tous âges, elle est à jour parce qu'elle intègre la dernière publication ;
chaque trimestre l'analyste met à jour ses chiffres et COMPLÈTE l'historique ; ce que le trimestre ne touche
pas ne se rouvre qu'annuellement (ou sur un fait qui le touche) ; la confirmation vaut mise à jour, mais pas
pour un ingrédient qu'on sait devoir compléter.

**La règle.**
- **Référentiel** : chaque ingrédient porte `duree_de_vie` (REQUIS, sans défaut) ∈ `chiffre_courant` ·
  `historique` · `description_annuelle` · `jugement` · `reprise` (⟺ `repris_de`) · `au_cours_du_jour`, et une
  `cadence` (trimestrielle/annuelle) pour les deux premiers seulement ; un ingrédient du socle est un chiffre.
  129 ingrédients classés (§10/§12 du document, à corriger par exception).
- **Lecture** (`knowledge/duree_de_vie.juger_fondation`, pur, appelé par `servir_answer`) : chiffre courant
  et description jugés PIÈCE PAR PIÈCE contre la clôture de leur cadence (anti-blanchiment gardé) ;
  historique jugé par sa pièce la PLUS RÉCENTE (il se complète) ; jugement : seul le fait qui rouvre la
  question le touche (hors part « résultats », qui passe par les cadences) ; pièce non rattachée = chiffre
  courant trimestriel ; exercice inconnu = dernière clôture ; aucune clôture = abstention (ordre 0).
  Contexte produit par `parcours.contexte_durees` (index `question_coverage`), `durees=` REQUIS sans défaut.
- **Interrupteur** `fraicheur_par_duree_de_vie` (frameworks.yaml, principe n° 3) : `false` = ordre 0 exact,
  rien à réécrire.
- **Traducteur** : il voit durée et cadence ; la garde #123 ne refuse plus `exercice_clos` que pour un
  chiffre courant trimestriel.
- **Condition de l'arbitrage 3 — le communiqué de résultats se LIT** (`evenements.a_lire_par_la_note`,
  détenteur unique) : non lu, il rouvre large (`a_qualifier`) ; lu, il garde `resultats` et AJOUTE ce qu'il
  annonce de plus (jamais `routine`) ; un communiqué MIXTE est SCINDÉ sur l'horloge — sa part « résultats » à
  la clôture qu'il publie, ses autres annonces à leur date, lisibles et annotables par l'analyste (#117) ;
  sans scission, un rachat annoncé avec les résultats aurait périmé jusqu'au trimestre suivant une analyse
  refaite sur les comptes publiés.
- **La lecture du communiqué de résultats, fiabilisée (diagnostic §13 de `06-regle-fraicheur.md`, catalogue
  1.5.0).** Mesuré d'abord : une « surprise » sur une prévision publiée comme chaque trimestre (NVDA 5/5, stable
  et FAUX), des faits de la période datés du jour du communiqué, des omissions (le rachat de 80 Md$ NVDA 2/3),
  et un fournisseur non déterministe à température 0 aux quasi-égalités. Remèdes, tous de FORME : (1) le CODE
  relève les phrases à examiner (`phrases_a_examiner`) et le lecteur rend UN verdict par phrase (`examen`) —
  omission impossible, citation exacte par construction ; (2) la date d'un fait se LIT dans la phrase
  (`date_du_passage`), sinon un marqueur d'après-clôture la fixe au communiqué, sinon le fait appartient à la
  période publiée (couvert) — la date déclarée par le lecteur ne décide pas ; (3) un écart n'est ÉTABLI que
  face à une référence citée mot pour mot (ce communiqué ou les `extraits_de_prevision` du communiqué de
  résultats précédent, choisis par le code) visant la MÊME période (`periode_prevue` dans les deux
  citations) — sinon il reste dans la note, motif écrit, sans compter (pas de renvoi : un second tirage
  retirait aussi le reste) ; une révision établie est datée du communiqué ; (4) trois lectures, vote à la
  majorité stricte des types (`voter_lectures`). Résultat mesuré : 5 communiqués RVMD/NVDA × 3 procédures,
  lectures identiques et justes. ⚠️ Résidu : une révision sans cause dite devient « surprise concurrentielle »
  (règle Q2 du 26/09) — discutable pour une hausse de dépenses de lancement (RVMD), à arbitrer.
- **Pas encore construit** : le geste « confirmer » au-delà de #117, le calendrier (publications + jalons
  annoncés + rendez-vous du secteur, §9), la revue trimestrielle légère des jugements d'une position détenue.
  ⚠️ La position du comité (#84) tombe encore sur tout fait qui rouvre la question, résultats compris.
Gardes : `check_duree_de_vie.py` + `negatif_duree_de_vie.sh` (12/0) ; `check_frameworks_definitions` (durée,
cadence, 68/0) ; `check_evenements` §10 (39/0) ; `check_traducteur` (44/0) ; `check_note_flash` §10 (fixtures EDGAR
réelles des communiqués RVMD 06/05 et 05/08, NVDA 25/02 et 20/05 ; 42/0) ; `check_note_flash_branchement` (16/0).
Suite 4631/0.

### #130 — une révision de prévision sans cause dite rouvre les causes PROBABLES du chiffre révisé

**Arbitrage de l'utilisateur (2026-10-16, §14 de `roadmap/V3/06-regle-fraicheur.md`), comme un fonds** : devant
« nous relevons notre prévision de dépenses » sans un mot d'explication, l'analyste ne présume pas une guerre des
prix ; il rouvre les chapitres que les causes PLAUSIBLES de ce chiffre touchent. La règle Q2 du 26/09 (« cause non
dite = concurrence ») visait l'avertissement sur résultats ; appliquée au relèvement de dépenses de RVMD (05/08),
elle rouvrait barrière et secteur et ratait le management. Exclusion validée : un relèvement de dépenses
(commerciales comprises) ne rouvre jamais la concurrence — une défense de parts se verrait au chiffre d'affaires
ou aux marges suivants.

**La règle (catalogue 1.6.0).**
- Cause neuve `allocation` (un choix de la direction d'investir ou d'économiser), type `surprise_allocation`,
  qui rouvre ma_1, ma_5, qf_3, qf_7, me_3, va_1, va_2, va_6.
- **La table est une DONNÉE** (`frameworks.yaml: revisions_de_prevision`, requise) : par chiffre révisable,
  ses `termes` (minuscules) et, par sens, ses causes probables + les types ajoutés (une baisse du chiffre
  d'affaires ou du résultat ajoute `reglementaire_defavorable`). Pont **[V]** : causes que le lecteur peut
  dire ; un type `surprise_<cause>` au catalogue par cause et réciproquement ; types ajoutés = du catalogue,
  de l'émetteur, `questions_declarees`, jamais un `surprise_*`.
- **Le lecteur déclare, le code vérifie et ne fait que resserrer** (`note_flash.causes_de_la_revision`,
  détenteur unique) : `chiffre_revise` doit se LIRE dans la phrase (terme en mot entier, pluriel admis ;
  la phrase nomme d'autres chiffres ⟹ leurs causes s'ajoutent) ; `sens` doit se lire dans les MONTANTS des
  deux prévisions (premier montant après la période visée, milieu de fourchette, même échelle). Absent,
  hors table, introuvable, invérifiable ou contredit ⟹ côté prudent : toute la table, les deux sens.
  L'élément persiste `types_derives`, `causes_probables`, `revision_motif` ; `types_de_l_element` (contrat,
  détenteur unique) lit ces types, et retombe sur la règle Q2 pour un élément écrit avant la table.
- Le modèle voit les chiffres révisables par identifiant et libellé, jamais leurs causes (#59).

**Mesuré (notes 1.6.0 : RVMD #613-#622, NVDA #623-#628, MSFT #629-#633 ; $0,043 ; 0 refus).** RVMD 05/08 et
06/05 : dépenses en hausse, vérifiées (1,75 → 2,15 Md$ ; 1,65 → 1,75 Md$) ⟹ allocation + exécution. Ne rouvre
plus me_1, mo_1-mo_4, mo_6, se_2, se_6 ; rouvre en plus ma_1, ma_5, qf_8. **mo_5 et se_3 restent rouvertes**,
par la cause « exécution » (elles listent `surprise_execution`) — à trancher. NVDA/MSFT : aucune révision
établie (inchangé). Résidu nommé : une PERTE qui se creuse se lit « hausse » dans les montants et « baisse »
du résultat par le modèle (RVMD 25/02) — contradiction ⟹ les deux sens, prudent (et l'écart n'y était pas établi).
Gardes : `check_note_flash` §11 (113/0) + `negatif_note_flash.sh` **54/0** (dont deux mutations rendues
caduques par la réécriture de la dérivation, réparées, et un accès non tolérant qui tuait le script sous
mutation) ; `check_frameworks_definitions` [V] (125/0) + `negatif_frameworks_definitions.sh` **77/0**. Suite **4671/0**.

### #131 — les faits des dirigeants et le jugement sur leur rémunération se séparent ; un dérapage d'exécution ne rouvre pas la concurrence

**Arbitrages de l'utilisateur (2026-10-16), comme un fonds.** (1) La note sur les dirigeants relève d'abord
ce qu'ils ont en jeu (actions détenues, achats et ventes), puis apprécie les critères de leur rémunération
variable, lus dans la circulaire déposée. ma_4 mélangeait les deux en question de MESURE à plancher A : un
critère de rémunération est du texte (`interpretation`, #51), donc jamais citable — ma_4 était infondable
pour TOUTE entreprise (diagnostic A4 NVDA : #1478). Même geste que qf_4/qf_8 (#114) : **ma_4** = l'argent en
jeu (mesure, A) ; **ma_7** neuve = les critères (interprétation, plancher A comme qf_8 : la circulaire est le
document de référence), toutes deux rouvertes par `gouvernance`. Aucun lien d'index à déplacer (0 pièce sur
les critères en base). `framework_version` non montée (précédent #100/#114). (2) Un dérapage d'exécution
(révision de dépenses, #130) dit quelque chose de la direction et du coût, pas de la position
concurrentielle : `surprise_execution` retiré de mo_5 et se_3 — une érosion se verra aux ventes ou aux
marges suivantes, qui rouvrent déjà ces questions. Données seules ; spec 03 §4.2/§4.4/§4.5 alignée.
Gardes : `check_frameworks_definitions` (#94 : gouvernance rouvre ma_4-ma_7) ; suite **4671/0**.

### #132 — un tableau converti en texte garde ses colonnes : une ligne de tableau doit pouvoir se citer

**Le défaut (2026-10-16, diagnostic A4 NVDA).** `html_to_text` collait les cellules d'un tableau
(« Jen-Hsun Huang870,604,104 ») : aucune citation propre d'une ligne de tableau ne passait la vérification
mot pour mot (#126), la fiche ne gardait que la phrase d'en-tête — la détention des dirigeants (#1452)
sortait « sans les montants ». Même conversion pour la note flash (texte des 8-K). Comme un fonds : on
recopie la ligne du tableau telle qu'imprimée, chiffres compris. **La règle** : une cellule (`td`/`th`)
s'ouvre sur une tabulation (la normalisation des citations ramène tout blanc à une espace), un bloc DANS
une cellule (renvoi de note) n'y coupe pas la ligne, et la profondeur de cellule retombe à zéro à chaque
ligne et fin de tableau (HTML à cellules non fermées). Gardes : `check_search_worker` §7bis (ligne réelle de
la circulaire DEF 14A NVIDIA, assert au point de lecture = la vérification de citation) +
`negatif_search_worker.sh` **27/0** (dont une mutation d'abord verte : la fixture ne distinguait pas les
deux remises à zéro — rendue discriminante). Suite **4677/0**.

### #133 — la source d'origine d'abord : le site de l'émetteur, à défaut ailleurs

**Le défaut (2026-10-16, diagnostic A4 NVDA, ma_5).** La prévision de NVIDIA n'a été rapportée que par un
miroir brésilien (C+, sous le plancher B) alors que le communiqué est sur `nvidia.com` et au 8-K : la
question a paru infondable faute d'original. Comme un fonds : l'analyste va chercher le communiqué sur le
site de la société, et ne cite une reprise qu'à défaut, en le disant. **Arbitrage de l'utilisateur
(2026-10-16)** : « idéalement sur le site de l'émetteur, à défaut ailleurs ». **La règle** : détenteur
unique `websearch.web_search(query, n, ticker_id)` — pour un émetteur au site ENREGISTRÉ (`_ISSUER_DOMAINS`,
#33 ; aucun domaine deviné), une recherche restreinte à ses domaines (Exa `includeDomains`, sous-domaines
compris — mesuré : `nvidia.com` rend `investor.` et `nvidianews.` ; Serper : `site:`) PUIS la recherche
ouverte, pages de l'émetteur en tête, sans doublon ; chaque résultat porte `site_emetteur`
(`est_site_emetteur`, détenteur partagé avec `classify_source_type`). Le web ouvert reste interrogé à chaque
fois : le site de l'émetteur n'est pas l'origine d'une taille de marché ni d'un fait sur un concurrent, et
« à défaut » ne se juge pas en code (#68) — c'est la règle 11 du prompt `search-worker` (migration **056**,
version 5) qui dit au modèle de citer la page d'origine quand elle porte le fait. Coût : deux recherches au
lieu d'une pour un émetteur enregistré (~0,007 $ chacune). Gardes : `check_search_worker` §12 +
`negatif_search_worker.sh` **35/0** (8 mutations : appel restreint, appel ouvert, ordre, doublon, domaine
deviné, drapeau, frontière de sous-domaine, câblage du ticker).

### #134 — dans un long document, on cherche par les mots du document : `chercher`

**Le défaut (2026-10-16, NVDA ma_4).** Sur la circulaire DEF 14A (259 k car., 288 passages, 19 rendus),
le tableau de détention des dirigeants ne sortait jamais. Mesuré : rang 126/288 sur le mandat français,
**131 sur sa traduction anglaise fidèle** — la langue n'était PAS la cause (l'hypothèse de l'inventaire
était fausse) —, 59 sur la seule métrique en anglais, **4 sur l'intitulé de la section**. Un mandat long
(identité, consignes, datation) dilue la question, et une ligne de tableau (noms, chiffres) n'a presque
aucun sens propre : seul l'intitulé imprimé au-dessus la rend trouvable. Comme un fonds : l'analyste qui
ouvre une circulaire va à la section dont il connaît le titre. **La règle** : `fetch_url` prend un argument
FACULTATIF du modèle, `chercher` (intitulé de section, titre de tableau, dans la langue du document,
≤ 200 car.) ; `document_search.select_relevant(focus=…)` construit deux classements (mandat, `chercher`)
et leur ALLOUE le budget en alternance — jamais une fusion des scores (#22) ; chaque passage rendu dit son
`origine`. Les passages sont embeddés une fois, les requêtes avec l'instruction de requête. Sans
`chercher`, sortie strictement identique à avant (ordre 0, principe n° 3). Règle 12 du prompt
`search-worker` + `tools_json` (migration **057**, version 6). Rejeu à blanc ligne 1283 : le collecteur a
passé de lui-même l'intitulé, la fiche cite « Jen-Hsun Huang 870,604,104 … 3.58% » (vérifié mot pour mot,
#126), $0,009. `tools/mesurer_ligne_web.py` affiche désormais `chercher` et les fiches avec leurs extraits.
Gardes : `check_provenance` §9-12 + `negatif_provenance.sh` **9/9**. Suite **4712/0**.

### #135 — l'instabilité du collecteur : une fiche fautive s'isole, un « rien trouvé » sans recherche se relance

**Mesuré le 2026-10-16** (historique des plans ≥ 240 + 18 rejeux à blanc, 0,27 $). Trois familles :
(1) **délai dépassé** — presque tous antérieurs au passage 180 → 360 s (#124, 13/10 19:50), deux depuis :
rien à faire ; (2) **hors contrat** — 11 cas du 12 au 16/10, une seule cause : un extrait trop court
(cellule de tableau « Revenue », #126) faisait refuser la réponse ENTIÈRE, toutes ses bonnes fiches avec ;
(3) **« rien trouvé » non reproductible** — la même ligne alterne trouvé / rien / trouvé ; le seul « rien »
rejoué était un passage SANS AUCUNE recherche web (deux `query_knowledge` puis abandon). Un seul « rien »
stable (RVMD coûts unitaires, 3/3) : une vraie absence. Comme un fonds : une fiche mal rédigée revient,
les autres restent au dossier ; un analyste qui n'a pas cherché n'a pas le droit d'écrire « introuvable ».
**La règle** : (a) `runner.lecture_tolerante_liste` (détenteur unique, partagé avec l'analyste #128) —
sur `AgentOutputInvalid`, chaque entry est relue seule contre `ProducedEntry`, les conformes passent
BRUTES par `_apply_deterministic_overrides` (donc par la vérification mot pour mot #126), les fautives sont
écartées et journalisées ; sortie illisible ⟹ l'exception d'origine ; (b) `RetrievalLog.appels` compte
chaque appel d'outil, réussi ou non ; zéro fiche retenue ET zéro `web_search`/`fetch_url` ⟹ UNE relance avec
rappel, le second résultat est final, les deux tours facturés (#41) ; jamais en mode sans web. Gardes :
`check_search_worker` §13 + `negatif_search_worker.sh` **43/0** ; `negatif_analyste.sh` **67/0** (la mutation
« réponses conformes gardées » vise désormais l'assert « ne redemande QUE la question fautive » : l'assert
de bout de parcours était aveugle — une réponse conforme perdue est redemandée et revient). Suite **4722/0**.
*Contrôle du 2026-10-19* (travail délégué, relu et rejoué) : code conforme à la spec (lecture item par item,
conformes repassées par #126, illisible ⟹ exception d'origine, relance unique facturée sur les deux tours) ;
`check_search_worker` 139/0 ; une décision n'avait pas de mutation — « sortie illisible ⟹ l'exception
d'origine » (A3) —, ajoutée : `negatif_search_worker.sh` **45/0**.

### #136 — tout chiffre renvoie à une pièce : renvoyé une fois, le calcul se montre, le reste est signalé

**Mesuré le 2026-10-16** (`tools/recouper_nombres.sh`, gratuit) sur les 50 réponses en vigueur NVDA + RVMD :
**19 chiffres sur 371 sans pièce citée, dans 12 réponses** — 10 calculs non montrés (NVDA me_2 « 92,4 % »,
RVMD qf_4 « trésorerie nette 2 902 M$ »), 8 tirés d'une pièce du dossier non citée (NVDA me_6 « charge Chine
4,5 Md$ », RVMD se_4 « 3,9 Md$ »), 1 année. La première mesure disait 36 : l'outil comptait à tort les chiffres
de l'encadré (produits par le code), les libellés (« FY2025 », « 10-K »), le jour d'une date, et lisait en
anglais les fiches rédigées en français (#1014 porte « 92,4 % »). **Arbitrage** : renvoi puis signalement ;
le calcul se montre. Comme un fonds : le contrôle de la note renvoie à l'analyste tout chiffre sans
référence ; personne ne pose la note de bas de page à sa place — « 70 % » figure dans 4 pièces de NVDA qui
parlent d'autre chose.
**La règle** — `agents/v2/recoupement.py`, **détenteur unique** (sorti de l'outil, qui le lit) : chaque
nombre du texte rédigé (verbatim, effet d'un fait lu, méthode d'approximation ; PAS les hypothèses ni la
sensibilité, déclarées comme telles) doit se retrouver dans une pièce citée (titre + contenu, deux
conventions décimales, arrondi de ses décimales, facteur d'unité), dans l'encadré, ou comme résultat d'un
**calcul montré** (`Reponse.calculs` : libellé, formule de `formule_grammaire` sans décalage, termes valeur +
pièce citée ou encadré ; refait par le code). Garde de STRUCTURE (#68) : le chiffre est dans la pièce, pas
« la pièce dit la même chose ». (a) **L'analyste** (`repondre`, étape 3 quater) : une remarque, UNE fois,
nommant le chiffre et son extrait, jamais la pièce qui le porte ; relue retenue sauf refusée (forme #111).
(b) **Le point de lecture** (`servir_answer`) : `FrameworkAnswerServie.chiffres_sans_piece`, recalculé contre
le dossier du moment (#77), compté aux niveaux 2 et 1 (`n_chiffres_sans_piece`) et affiché aux trois écrans.
⚠️ **Mesuré au déploiement** : le parcours ne chargeait des pièces que la date et le rang — le dossier
affichait 38 chiffres sans pièce sur NVDA qualité financière au lieu de 2. `parcours.corpus_des_regles`
(date, rang, titre, contenu ; une colonne absente LÈVE) + les pièces d'un fait lu chargées. Le check §4
appelait `servir_answer` avec un dossier complet, jamais celui que le parcours lui passe
(`feedback_controle_au_point_de_lecture`). Au passage : trois mutations caduques réparées (parcours
`servir_answer`, contrat « panne de flux », analyste « faits lus ») — celle de parcours, réparée, restait
VERTE tant qu'elle gardait un appel dans une branche morte. Gardes : `check_recoupement` **22/0** (fixture
copiée du réel) + `negatif_recoupement.sh` **16/0** ; `check_analyste` §#136 + négatif **71/0** ;
`check_parcours` §5ter/§6 + négatif **42/0** ; contrat négatif **56/0**. Suite **4760/0**.
**Acceptation contre le vrai modèle** (NVDA me_6, `--questions=me_6 --sans-collecte`, réponse **#1597**) :
0 chiffre sans pièce sur 22 ; la charge Chine de 4,5 Md$ cite enfin sa pièce (#1019), la répartition par pays
la sienne (#1018). ⚠️ **Limite observée, assumée (#68)** : « cinq clients directs : 22 %, 14 %, 13 %, 11 % et
10 % des comptes clients » — juste (note 7 du 10-Q, #980/#1308) mais NON cité, et le contrôle passe parce que
les cinq nombres figurent tous dans #1013, qui parle du chiffre d'affaires d'exercices antérieurs. Même un
contrôle « une phrase, une pièce » ne le verrait pas : le chiffre est dans la pièce, le sens ne l'est pas. Le
sens reste à la lecture (07 §2.11, réponses à relire).

### yfinance rate limiting
Yahoo Finance (Fastly CDN) : ~500 calls/h avec 1s de délai. En cas de 429, le crumb CSRF est corrompu → toutes les requêtes suivantes échouent. Le cache Redis/DB couvre la production normale.
⚠️ La dégradation n'est pas toujours un 429 : elle prend aussi la forme d'une **série complète dont
certaines clôtures sont vides** — cadre plein, valeurs absentes. Cf. **#81**.

---


### #137 — séance d'arbitrages du 2026-10-17 : marchés visés, taux exigé unique, relance bornée, réinitialisation

**Arbitrages rendus en une séance** (dossier : `roadmap/archive/V3-08-seance-arbitrages.md`, cas relevés en base le
jour même). Ce sont des RÈGLES À CONSTRUIRE : rien n'est encore en code au moment où elles sont écrites.
- **Les marchés visés (point 9)** — la question « marché adressable » devient la LISTE des marchés visés :
  statut (métier actuel / extension annoncée / en développement), taille, part prise mesurée sur des ventes
  CONSTATÉES seulement. **L'estimation interne prime** (construite dans le bac à calcul #96, hypothèses
  sourcées) ; une taille publiée n'est qu'un point de comparaison — « on ne sait jamais de façon fiable ce
  qu'elle recouvre ». Un seul tableau signé sert l'analyse ET la valorisation (jamais deux chiffres, #95).
  Comme un fonds : la liste des marchés de la note et la décomposition du chiffre d'affaires du modèle sont
  le même objet ; une extension est une option (scénario haut), pas le plafond. Cas : NVDA me_5 #1370.
- **Le taux exigé (point 10)** — **UN taux pour tout le fonds : 10 %**, décision du comité, datée, revue une
  fois l'an ; la note affiche la sensibilité à ±1 point. Le risque propre d'un titre va dans ses scénarios
  et probabilités, jamais dans une prime de taux (biotech : programmes pondérés par leur probabilité de
  succès — monter aussi le taux compterait le risque deux fois). Logique de fonds : coût d'opportunité
  (taux sans risque ~4 % + prime actions 4-6 points) ; la cohérence entre titres prime sur la précision.
  Les estimations de tiers ne sont qu'un point de comparaison.
  **CONSTRUIT le 2026-10-19** : la décision vit au référentiel, `parametres_du_fonds.taux_exige` (valeur 10 %,
  `decide_le` 2026-10-17, `revoir_avant` 2027-10-17, motif ; contrat `ParametreDuFonds`, requis) ; un chiffre
  clé la reprend par `parametre_du_fonds` — quatrième façon d'être établi par le code, exclusive des trois
  autres, son existence et son unité gardées par le pont du référentiel ([W]). `completer_encadre` la pose,
  datée « décision du fonds du …, à revoir avant le … », et ÉCARTE une ligne fournie par le rédacteur ;
  l'analyste la voit avant de rédiger (`chiffres_fixes_par_le_fonds`) et la consigne lui interdit de comparer
  à un coût du capital de tiers. qf_1 ne COLLECTE plus de coût du capital (ingrédient retiré ; va_1/va_4
  reprennent le chiffre de qf_1). Rattrapage `tools/retraits/2026-10-19_taux_exige_qf1.sql` : 5 liens d'index
  vers des WACC de tiers retirés (pièces intactes), mandats 108/2443 abandonnés ; #1209/#1685 restent en
  vigueur, coût du capital vide, refaites au prochain passage. Non construit : la sensibilité ±1 point (lot de
  la valorisation) et l'alerte d'une décision échue (l'encadré affiche sa date de revue). Preuve :
  `check_frameworks_definitions` §6 ter + négatif, `check_framework_contract` + négatif, `check_analyste` +
  négatif, `check_bouclage` (fixture recalée). ⚠️ Mutations CADUQUES trouvées en chemin, recalées : deux de
  `negatif_analyste.sh` (laissées par #139 ter, `748ef4e` : la porte « aucune réponse possible » réécrite) ;
  `negatif_frameworks_definitions.sh` qf_6 et ma_1 (laissées par #139 : `changement_de_stade` ajouté à
  `rouverte_par`) ; et une collision créée par ce lot — la première occurrence de `par_id[d.id] = ligne` était
  devenue la ligne du fonds, la mutation de la règle de prudence (#105) ne l'atteignait plus. Un harnais à
  1 échec « MOTIF INTROUVABLE » n'est pas un vert : relancer les négatifs du module après tout changement.
- **Le défaut relevé par le comité (point 11)** — il annote ; la réponse reste affichée avec la remarque ;
  l'annotation est remise à l'analyste au premier passage du test (la reconstruction, #127). Piste à
  MESURER avant de construire : une réponse ne peut être « répondue » si le chiffre sur lequel porte la
  question n'est pas établi (NVDA qf_6 #1289 conclut « part faible » sans aucun chiffre).
- **Les acquisitions (point 12)** — ma_2 se juge sur des indices observables : prix payé rapporté aux
  ventes acquises, évolution du segment d'accueil, dépréciations d'écart d'acquisition, cessions ou
  abandons ; jamais sur « ce qu'elle a rapporté », que personne ne publie.
  **CONSTRUIT le 2026-10-19** (données seules) : énoncé « Les acquisitions passées ont-elles été un bon emploi
  du capital, au vu de ce qui s'observe — prix payé, devenir de l'activité acquise, dépréciations et
  abandons ? » ; `resultat_obtenu` remplacé par `devenir_de_l_activite_acquise` (segment d'accueil, ou
  programmes qui en sont issus), essentiel ; `acquisitions_realisees` dit le prix et ce qui a été acquis
  (ventes, programmes, trésorerie) ; `depreciations` couvre cessions et abandons. Nature, plancher B et
  `rouverte_par` inchangés (une acquisition annoncée rouvre déjà tout : `perimetre`). Rattrapage
  `tools/retraits/2026-10-19_reformulation_ma2.sql` : les 11 liens de `resultat_obtenu` suivent leur pièce, lue
  une à une (9 → acquisitions, 2 → devenir : RVMD T2 2026, programmes issus de Warp Drive) ; mandat 2975
  abandonné. `framework_version` non montée (précédent #114/#131) : #1452/#1500 restent l'historique.
- **La fraîcheur (point 15)** — sujet par sujet, seule la pièce la plus RÉCENTE juge si une réponse est à
  jour ; une pièce remplacée par une plus récente sur le même sujet reste citée comme contexte et ne périme
  rien. Cas : NVDA ma_1 #1475 (rachats 18/05 + 28/09, émission du 15/06).
  **CONSTRUIT le 2026-10-18** : le sujet est l'INGRÉDIENT que la pièce fonde (index de couverture) ;
  `duree_de_vie.juger_fondation(par_sujet=…)` juge, pour chaque ingrédient, sa SEULE pièce la plus récente
  (cadence et fait qui rouvre) ; les remplacées sont nommées « citées comme contexte » dans le motif servi au
  comité. L'anti-blanchiment tient ENTRE sujets et pour une pièce non rattachée (son propre sujet : on ne
  devine pas de quoi elle parle) ; une pièce sans date dans un sujet le rend indéterminable ; un historique
  complété n'a pas de « remplacée ». Interrupteur `fraicheur_par_sujet` (référentiel, requis, lu à la lecture —
  principe n° 3 ; coupé = chaque pièce jugée seule). Coût d'erreur nommé : une réponse qui cite la pièce
  récente mais calcule sur l'ancienne du même sujet passe pour à jour — c'est le sens, la fraîcheur ne le
  juge pas ; le recoupement #136 montre d'où vient chaque nombre. Il écarte la règle du 16/10 « un chiffre
  courant se juge pièce par pièce » (désormais l'ordre 0). Mesuré avant livraison sur les 53 réponses fondées
  en vigueur (NVDA 25, RVMD 28, MSFT 0) : **0 changement d'état** ; #1475 (remplacée) perd le motif
  « #1438 précède l'émission » mais reste périmée à bon droit (historiques de l'allocation non complétés des
  deux derniers trimestres). Preuve : `check_duree_de_vie.py` §8 (46) + `negatif_duree_de_vie.sh` (23/0).
- **La relance (point 17)** — l'ajout d'un titre lance l'analyse complète ; ensuite, toute relance ne porte
  QUE sur les questions ouvertes, renvoyées par le comité ou rouvertes par un fait nouveau. Une question
  close (à jour, acceptée, ou recherche arrêtée par le comité) n'est jamais refaite ; si un fait nouveau
  touche une réponse acceptée, l'analyste propose, le comité tranche. **Réinitialisation par l'utilisateur**
  (demandée en séance) : il peut remettre à zéro UNE question ou UN chapitre de son choix, même accepté par
  le comité — acte humain, tracé au procès-verbal comme une décision. Exception nommée : la reconstruction
  du test (#127). Relevé du code au 2026-10-17 : le passage de chapitre refait toutes les questions et le
  registre fait tomber une acceptation dès que l'analyse est refaite — écart à combler.
  **CONSTRUIT le 2026-10-17 (`c2bc1af`, migration 058)** : `parcours.questions_a_relancer` (détenteur unique,
  dérivé de `manque_de_la_question` — ce que le comité voit manquer est exactement ce qui est refait) ;
  `executer_chaine` le calcule APRÈS le maillon 0 (un dépôt non lu rouvrirait tout) et AVANT la collecte, et
  refuse une question close nommée dans `--questions=` ; geste `reinitialiser` (`comite.reinitialiser` /
  `reinitialiser_chapitre`, POST `…/q/{q}/reinitialiser` et `…/frameworks/{f}/reinitialiser`), sans mandat,
  qui arrête la recherche en cours et relève la réponse mise de côté ; `ACTIONS_OUVRANTES` = renvoyer +
  réinitialiser : la question est rouverte (`rouverte_comite`) tant qu'aucune réponse n'est écrite
  STRICTEMENT après (`ReponseLue.cree_le`), et une réponse antérieure ne la ferme plus — cela corrige aussi
  un écart muet : un renvoi du comité sur une réponse qui tenait ne rouvrait rien. La reconstruction du test
  (#127) n'est plus une exception de code : c'est un chapitre remis à zéro, puis relancé. Une remise à zéro
  ne rend PAS applicable une question hors sujet pour l'archétype (cas RVMD mo_6, point 21 — à trancher).
  Preuve : `check_relance.py` + `negatif_relance.sh` (18/0), `check_comite_persist.py` §6 +
  `negatif_comite_persist.sh` (9/0), `negatif_058.sh` (12/0).
- **Les demandes de recherche (point 14, inventaire 07 §3)** — **CONSTRUIT le 2026-10-18 (`8af6f4a`)**. Ce
  que ferait un fonds : une demande de recherche du gérant ou du comité est CLOSE dès que l'analyste livre une
  nouvelle version de la réponse, quelle qu'en soit l'issue ; si elle ne satisfait pas, le contrôle émet une
  demande NEUVE avec son propre motif. Diagnostic : 0 mandat servi en base — seule la boucle des renvois
  servait, jamais la chaîne (chemin réel de toutes les réponses) ; le dossier affichait « repartie en
  recherche : mandat #983 » (motif « sans aucune réponse » du 26/09) sur des questions répondues depuis ; et
  l'idempotence par question faisait absorber un renvoi du jour par ce vieux motif. Construit :
  `framework_persist.persist_answer` (détenteur unique) sert, DANS la même transaction, le mandat
  manager/comité ouvert de la question, quel que soit l'analyste (`statut_avant` = ligne supersédée ou
  `non_fondable`) ; le bouclage ne sert plus lui-même (il lit l'id avant d'écrire, pour sa note). **Un refus
  d'agent n'est jamais une demande de recherche** : `executer_chaine._retirer_refus_des_mandats_manquants`
  (le script imprimait « aucun mandat n'en sort » alors que le manager en ouvrait un). Les constats du
  collecteur (`inobtenable`/`echec_collecte`) restent hors du cycle : ils se lisent PAR COLLECTE (la dernière
  de la question), leur `statut` n'est lu par personne. Rattrapage : `tools/retraits/2026-10-18_mandats_caducs.sql`
  (983-986, 2849 servis ; 2918 RVMD se_3 reste ouvert à bon droit). Preuve : `check_framework_persist.py`
  §6-§7 + `negatif_framework_persist.sh` (8/0), `check_bouclage.py` §7 + `negatif_bouclage.sh` (12/0),
  `check_executer_chaine.py` + `negatif_executer_chaine.sh` (3/0).
- **La ré-analyse qui dégrade une réponse (point 13, inventaire 07 §3)** — **CONSTRUIT le 2026-10-19 (`6760090`,
  migration 060)**. Causes établies d'abord (demande de l'utilisateur : un bug corrigé n'appelle pas la même
  réponse qu'une instabilité du modèle) : aucune instabilité — NVDA ma_1 #1475 était fondée à tort sur une
  pièce dont le titre promettait 5 exercices pour un seul lu ; RVMD qf_6 = bug #100 corrigé par #101.
  Deux arbitrages de l'utilisateur (2026-10-18) : **(i) « le titre des pièces est basé sur ce qu'elle
  contient, jamais sur ce qu'on lui demande »** — relevé des dépôts (`appariement_feed`) titré par ses postes
  lus (libellé du gabarit, `socle_comptes.libelle_du_concept` ; 3 premiers + « et N autres postes ») et ses
  périodes RÉELLEMENT lues ; le paramètre `libelle` (métrique de la ligne de plan) est supprimé ; la Lecture
  du collecteur est titrée par le nom du document (`titre_de_fiche`, détenteur unique), jamais par le titre du
  modèle. Rattrapage `tools/retitrer_pieces.sh` (à blanc par défaut) : 233 pièces en vigueur retitrées le
  2026-10-19 (30 relevés, 203 lectures), embeddings recalculés (`backfill_embeddings`, 234/0). ⚠️ `synthesis_feed`
  écrit encore un titre rédigé par le modèle, mais n'a aucun appelant V3 actif — à traiter s'il revit.
  **(ii) Filet de sécurité, règle légère** — ce que ferait un fonds : un changement de recommandation
  d'analyste est publié, le gérant voit la variation et peut la contester. La dernière analyse fait foi ;
  une réponse courante dont le fondement BAISSE (`repondu` > `approxime` > `non_fondable`, `sans_objet` hors
  comparaison) sur sa précédente immédiate est signalée au comité avec l'ancienne à côté et la raison de
  l'analyste (`revision.baisse_a_lire`, PURE, recalculée à la lecture, éteinte par toute décision du comité
  postérieure à la courante) ; une baisse à lire empêche « dossier complet » au niveau 1 (même forme que #139).
  Geste `comite.retablir` : la précédente immédiate est réécrite comme réponse NEUVE (append-only ; ferme un
  mandat ouvert comme toute réponse, point 14), PV `answer_id` = la copie, `retablie_depuis_id` = la
  précédente ; refusé si la réponse désignée n'est pas la précédente immédiate d'une courante, si ce n'est pas
  une baisse, autre dossier/version, ou contrat antérieur (« réinitialiser plutôt »). Ce n'est PAS une
  acceptation. Mesuré : NVDA ma_1 #1499 ← #1475 seule baisse ; RVMD 0. Preuve : `check_revision.py` +
  `negatif_revision.sh` (8/0), `check_comite_persist` §7 + négatif (14/0), `check_parcours` + négatif (42/0),
  `check_appariement_feed` §11 + négatif (35/35), `check_search_worker` + négatif (44/44), `negatif_060.sh` (15/0).
- **Le périmètre du test (point 20)** — jalon 1 = NVDA + RVMD jusqu'au comité ; puis une financière
  américaine, puis un émetteur étranger ; MSFT en contrôle de reproduction (tech voisine de NVDA). **Tout
  développement reste GÉNÉRIQUE** (aucune règle propre à un titre) pour que l'extension ne coûte rien.
- **RVMD (point 21)** — reclassement « commerciale » proposé au comité au premier trimestre de ventes
  publié (T3 2026, début novembre) ; d'ici là, seul le pouvoir de prix est rouvert (« aucun prix pratiqué »
  est faux depuis l'approbation du 26/08).

### #138 — « pas encore observable » : une attente se justifie, le comité en juge la cause

**Arbitrage du 2026-10-18** (option A, 07 point 21). Une information qui N'EXISTE PAS ENCORE dans le monde
(quelques semaines de ventes de RVMD ne font ni un pouvoir de prix ni une rentabilité du capital) ne se
collecte pas : c'est un troisième remède du manque, **attendre** (`GapItem.remede = "attente"`), à côté de
collecter et rafraîchir. Comme un fonds : l'analyste écrit « non significatif à ce stade, à revoir après
quatre trimestres de ventes », le middle-office ne cherche pas, le gérant lit la raison et l'accepte ou la
conteste.
- **Exigence de l'utilisateur** : la RAISON est obligatoire, pour que l'humain juge la cause et que
  l'attente ne devienne pas le refuge d'une recherche bâclée. Justification en quatre morceaux
  (`AttenteObservation`) : cause (dans le monde, pas dans le dossier), fait déclencheur daté + la pièce du
  dossier qui le prouve, historique requis, date de revue.
- **Le code vérifie les RELATIONS, jamais le sens (#68)** — `analyste.motif_refus_attente` : pièce au
  dossier ; fait déclencheur ≤ aujourd'hui ; pièce PUBLIÉE (`date_du_document`, #79, repli `source_date`)
  au plus tôt le jour du fait ; aujourd'hui < revue ≤ aujourd'hui + 3 ans. Une attente irrecevable est un
  REFUS d'agent (renvoyé une fois, #101), jamais requalifiée par le code. L'analyste reçoit `date_du_jour`.
- **Une attente ne ferme rien d'elle-même** (`parcours.manque_de_la_question`) : nature de manque
  `pas_encore_observable`, à l'alerte avec la justification entière, jusqu'à ce que le COMITÉ l'accepte
  (ferme) ou la renvoie (rouvre en recherche). Fermée à la relance (`questions_a_relancer`) jusqu'à la date
  de revue ; échue, elle redevient « non fondée » à collecter, sans geste. Compteur
  `n_pas_encore_observable` par chapitre : l'abus se voit.
- **Consigne** : test de l'enquêteur — « avec accès à tous les documents du monde, on ne la trouverait pas
  aujourd'hui » ; une information probablement publiée ailleurs reste `sans_fondement`.
- **Mesuré le 2026-10-18 contre le vrai modèle** (sans écriture) : NVDA qualité financière + défendabilité
  → 0 attente (pas d'abus) ; RVMD mo_6 → attente tentée (approbation du 26/08) mais REFUSÉE à bon droit :
  la seule pièce citable, #1057, est une note du collecteur publiée « le 5 août » qui rapporte l'approbation
  du 26 (pièce mal datée). RVMD qf_1/2/3/5 restent « à collecter » : aucun chapitre sauf le modèle
  économique ne range le fait déclencheur (#944 lecture du 8-K d'approbation, #973) — chaque framework ne
  lit que ses sujets (#108). Le fait qui reclasse l'émetteur est un fait de l'ÉMETTEUR, pas d'un chapitre :
  c'est l'étape suivante (règle « une approbation reclasse l'émetteur »).
- Preuve : `check_analyste` §14 (+ `negatif_analyste`, 10 mutations), `check_relance` §5/§6
  (+ `negatif_relance`, 7 mutations), `check_parcours` §7 / `check_framework_contract` §9 (chaque champ a son
  pixel, maquette niveau 3 mise à jour).

### #139 — le changement de stade : le système recommande, le comité reclasse ; la pièce du classement suit tous les chapitres

**Arbitrage du 2026-10-18** (07 point 21, suite de #138). « Le système détecte le changement de stade, mais il
faut voir ce qui mérite d'être rouvert ; le comité valide toujours ensuite, mais il y a une recommandation
claire. » Comme un fonds : le stade de la société est écrit en tête de chaque dossier ; l'analyste propose de
reclasser une biotech « commerciale » à l'autorisation de son premier produit, le directeur de la recherche
décide, date, signe et cite l'événement — et tous les analystes le voient, quel que soit leur chapitre.
- **Mesuré avant** : RVMD porte six notes « réglementaire favorable » en un an (essais, désignations,
  approbation) ; seule celle du 26/08 change la nature de l'entreprise. Le type existant ne la distinguait pas.
- **Catalogue 1.7.0** : type `changement_de_stade` (premier produit autorisé à la vente ou premières ventes,
  ANNONCÉ PAR CE DÉPÔT ; ni produit supplémentaire, ni extension, ni rappel), portée `questions_declarees`,
  champ `reclasse: {pre_revenus: rentable}` (pont [W] : archétypes déclarés, distincts ; contrat : origine
  émetteur seulement).
- **Ce qu'il rouvre** (table validée par l'utilisateur) : ce que rouvre déjà l'approbation (toute la
  défendabilité, me_1, me_5, se_1, se_5, va_2, va_3, va_6) PLUS qf_6, qf_7, me_2, me_3, me_4, me_6, se_2, se_3,
  ma_1, va_1, va_4, va_5. Pas : qf_4/qf_8 (le financement lié arrive par son propre dépôt), se_4/se_6, ma_2-ma_7.
  qf_1/2/3/5 et mo_6 s'ouvrent par le reclassement lui-même.
- **Les pairs** (consigne de l'utilisateur, ingrédient `se_3.pairs_directs`, repris par va_5) : ceux qui
  vendent, ou vendront, sur le même marché ou un marché analogue ; un changement de stade POSE la question des
  pairs sans la trancher — un acteur juste derrière en calendrier reste un pair.
- **La recommandation** (`classement.recommandation_de_classement`, PURE, recalculée à la lecture) : le premier
  dépôt lu sous un type qui `reclasse` l'archétype en vigueur et qu'aucune DÉCISION n'a tranché. ⚠️ Un
  classement d'origine ne tranche rien : RVMD a été classée « sans revenus » le 24/09, APRÈS l'approbation du
  26/08 — une règle « fait postérieur au classement » n'aurait jamais rien recommandé. Une décision ferme les
  faits survenus jusqu'à sa date ; un fait ultérieur du même ordre rouvre. En suspens, elle empêche « dossier
  complet » au niveau 1 (la grille elle-même est à revoir).
- **Le geste** (`classement.decider_classement`, `POST /v2/tickers/{id}/classement`, bloc « Classement de la
  société » du niveau 1) : reclasser OU maintenir, signé, motivé, adossé au dépôt (sa lecture devient la pièce,
  écrite si elle manque). Relations vérifiées : archétype déclaré, dépôt du fil EDGAR de l'émetteur et pas
  dans le futur, décision postérieure au classement en vigueur (une seconde le même jour réécrirait la
  première), lecture obtenue. Effet le jour du geste ; la date du fait reste celle de la pièce (c'est elle
  que l'attente cite, #138).
- **Migration 059** : `ticker_archetypes.piece_id` / `auteur` / `declencheur_accession`, tout ou rien
  (`ticker_archetypes_decision`) ; les trois classements d'origine restent sans.
- **La pièce du classement en vigueur est jointe d'office à TOUS les chapitres** (`preparation`,
  `DossierPrepare.piece_du_classement`) : fait de l'émetteur, pas d'un sujet (#108). Contrairement aux lectures
  des faits postérieurs (#106), elle reste au dossier après la publication des comptes suivants.
- Preuve : `check_classement` (+ `negatif_classement`, 21 mutations), `check_dossier` §14 (+ `negatif_dossier`),
  `negatif_059.sh` (table, sur copie). Spec : colonne « rouverte par » de `03-spec-frameworks.md`.
- **#139 bis — exécuté sur RVMD le 2026-10-18 (reclassée « commerciale » par l'utilisateur, pièce #944).**
  (1) **Le reclassement ne rouvrait rien** : les `sans_objet` de septembre (#919-#922) restaient acquittés.
  Miroir du contrôle ① (`manager._completude`) : seul le code écrit un `sans_objet`, et seulement hors sujet ;
  un `sans_objet` sur une question APPLICABLE vient d'un classement antérieur → `ko`, à instruire.
  (2) **L'outil d'acceptation mesurait un autre dossier** que la chaîne (ni pièce du classement, ni socle, ni
  lectures) : la pièce passe par le détenteur `preparation.piece_du_classement_de` ; ⚠️ le socle et les
  lectures y manquent ENCORE (écart antérieur, nommé — une mesure d'acceptation sur un chapitre qui lit le
  socle n'est pas la chaîne). (3) **L'analyste lit la fiche du classement** (`classement_de_l_emetteur` :
  date, motif, pièce, dépôt). (4) **Mesuré** : qf_4/6/7/8 répondues (#1677-#1680, l'approbation lue comme
  fait postérieur) ; qf_1/2/3/5 : jamais « pas encore observable » sur trois passages — deux fois « à
  collecter » (#1681-#1684), puis « répondu » (#1685-#1688) : qf_1 « détruit de la valeur » et qf_2
  « conversion absente » se défendent (vraies mesures 2021-2025) ; **qf_3 et qf_5 sont fautives** — le
  texte dit « non mesurable » et la réponse porte un sens (« croissance destructrice », « en érosion ») :
  le contrat impose un sens à tout `repondu`, le modèle l'invente quand le chiffre-objet est « non établi »
  (rejoint le point 11 de 07, « répondu sans le chiffre-objet »). Jugement instable entre passages : la
  consigne n'est pas le levier.

### #139 ter — un verdict ne contredit jamais le chiffre qui le porte : « n.s. » se dit, il ne s'invente pas

**Diagnostic du 2026-10-18** (RVMD reclassée, qf_3/qf_5 : texte « non mesurable », verdict « croissance
destructrice » puis « peu capitalistique » à entrée identique). Mesuré : 6 appels à entrée identique → 5
« non fondé », 1 « répondu » à verdict inventé, 0 « pas encore observable » (aléa 0,3). Causes : (1) le
format imposait un verdict directionnel à tout `repondu`, sans case « n.s. », et #101 laisse passer un
chiffre CENTRAL absent ; (2) aucun statut ne décrivait « mesure sans objet pour ce profil » ; (3) la
prémisse « pas encore observable » était en partie fausse : le rendement est non défini parce que le
capital employé est NÉGATIF (biotech riche en trésorerie), pas faute d'historique ; (4) l'aléa amplifie ;
(6) la pente héritait « non établi » d'un rendement « non défini » — le code lui-même envoyait en
collecte une propriété de l'entreprise. Comme un fonds : cellule « n.s. » ⟹ verdict « n.s. ».
- `ratios_maison.issue_du_motif` (détenteur) : « non calculable » / « non défini » = NON SIGNIFICATIF,
  « non établi » (ou inconnu) = MANQUE ; la série du rendement hérite du non défini.
- `QuestionDefinition.sens_lu_sur` : le chiffre (des comptes reconstitués) qui PORTE le verdict — qf_3,
  qf_5 ; le sens `non_significatif` est au vocabulaire ssi déclaré, jamais montré au modèle. qf_1/qf_2 n'en
  déclarent pas (leur verdict tient sur les pertes : « détruit de la valeur », « conversion absente »).
- `analyste.lecture_du_chiffre_du_verdict` / `statuts_ouverts` : non significatif ⟹ le CODE écrit « n.s. »
  (motif + pièce des comptes), sans appel, même assemblage et même pont ; il lit les faits postérieurs qui
  ne touchent pas des comptes clos (`evenements.TYPES_QUI_TOUCHENT_LES_COMPTES_CLOS` : retraitement,
  périmètre, existentiel, non lu — jamais déclarés lus) ; manque ⟹ `repondu`/`approxime` fermés avant
  l'appel, la question reste posée (la porte se juge AVANT la restriction : l'attente reste possible).
- `frameworks.motif_verdict_contredit_son_chiffre` (détenteur) : pont [S bis] à l'écriture, contrôleur ②
  à chaque lecture — #1687/#1688 rouvertes sans geste. Clefs de profil facultatives (`CLEFS_PROFIL_FACULTATIVES`).
- **Exécuté** : RVMD qf_3/qf_5 → « n.s. » (#1712/#1713, 0 $), chapitre qualité financière 8/8 acquitté et à
  jour. Le texte publié des comptes (#876) garde l'ancien motif de la pente jusqu'à sa republication
  (prochain 10-Q) — non forcée : elle remplacerait la pièce citée par tout le chapitre.
- ⚠️ Reste : l'outil d'acceptation ne remet ni les comptes reconstitués ni les lectures de dépôts (écart
  antérieur) — une mesure d'acceptation n'est pas la chaîne sur un chapitre qui lit le socle.
- Preuve : `check_verdict_chiffre` (+ `negatif_verdict_chiffre`, 17 mutations), `check_ratios_maison` §3/§4,
  `check_frameworks_definitions` §4.


### #140 — le classeur de l'entreprise (séance du 2026-10-21, spec `roadmap/V3/09-modele-entreprise.md`)

**Arbitrages rendus, À CONSTRUIRE** (rien en code à la date d'écriture). Logique de fonds : l'analyste bâtit
le classeur propre à l'entreprise avec les briques maison, le directeur de la recherche en valide
l'architecture, puis le classeur se complète au fil de ce qu'on apprend.
- **Un architecte dédié** dessine le classeur de chaque entreprise (blocs, variables par bloc, passage du détail
  à l'agrégé, cellules à remplir et leur auteur), avec en contexte la matière déjà au dossier ; il compose à
  partir d'un **catalogue de variables** commun (définition, unité, période, origines admises, contrôle,
  questions sources) et de **patrons de départ** par archétype, qui ne sont que des suggestions ; une variable
  propre au titre porte la même fiche et est marquée.
- **Porte de l'architecte** : chaque question source applicable a une première réponse instruite (statut
  quelconque) ; échec technique ou question jamais cherchée = porte fermée, manque nommé.
- **Modèle vivant** : après signature de l'architecture, chaque cellule vide devient une demande ciblée
  (variable × bloc × période × unité), relancée même sur une question déjà répondue ; un fait qui change la
  structure donne une nouvelle version, seules les cellules touchées se rouvrent.
- **Deux signatures** (architecture, puis classeur) ; la première est un **interrupteur** (principe n° 3) —
  cible : une seule signature finale.
- **Deux mailles** : le détail peut être plus fin que la publication (recherche ad hoc + hypothèses,
  « découpage estimé », raccord à la ligne publiée parente) ; l'**agrégé est à la maille des comptes
  reconstitués** (#115), historique et projection côte à côte.
- **Scénarios sur inventaire** : les chapitres de jugement inscrivent chaque variable qu'un risque ou une
  option ferait bouger (sens, amplitude, pièce) ; la sensibilité de chaque variable, calculée, sert de contrôle
  de matérialité (jamais présentée comme résultat) ; un agent construit quelques récits de risques réels ; une
  variable au-dessus du **seuil de matérialité du fonds — 10 % de la valeur centrale**, décision du fonds au
  référentiel, revue une fois l'an — figure dans un scénario ou est écartée avec motif ; repli : sensibilité
  des seules variables matérielles.
- **Commentaires du 2026-10-21 sur la page de lecture (spec §12)** :
  (a) **un gabarit des comptes par famille** — mesuré : le gabarit 1.1.0 tient pour NVDA et RVMD (0 cellule
  non déposée), pas pour JPM (74 non déposées ; résultat d'exploitation et capital employé non établis ;
  charges d'intérêts « 0 » en 2024-2025 = zéro TROMPEUR). Familles `industrielle` (rentable, pré-revenus) et
  `bancaire` (produit net, charges, coût du risque, fonds propres tangibles, actifs pondérés) ; assurance
  quand une assurance entre. L'agrégé du classeur = gabarit de la famille du titre ; chaque variable du
  catalogue déclare ses familles. Avant le gabarit bancaire, le socle d'une banque n'entre pas au dossier.
  (b) **fourchettes et scénarios** — chaque variable de l'inventaire porte bas / central / haut, estimés par
  une méthode déclarée dans sa fiche (fourchette publiée › dispersion observée › classe de référence › récit
  chiffré d'un chapitre) ; un scénario = une liste de DÉPLACEMENTS (borne ou valeur dite, motif, pièce) d'un
  sous-ensemble de variables matérielles, jamais une copie du classeur ; le central est un scénario sans
  déplacement ; toute valorisation passe par `evaluer_modele(classeur, scénario)` ; l'arbre de RVMD = des
  scénarios de nature `branche`. **v1 = central seul**, tables et contrats créés dès M1 ; le moteur (M6) après
  le premier comité.
- **Arbitrages du 2026-10-22 (lot M3)** : (a) **horizon de projection = 10 exercices** explicites par défaut,
  puis la valeur terminale de l'atelier (`parametres_du_fonds.horizon_de_projection`, revu une fois l'an) ;
  (b) **une réponse refusée par le contrôle FERME la porte de l'architecte** — il ne construit que sur des
  réponses justes ; en phase de test elle l'ouvre (interrupteur `porte_admet_reponses_refusees: true` dans
  `modele_entreprise.yaml`, ordre 0 = `false`, À BASCULER AVANT LE PREMIER COMITÉ RÉEL), et la porte le dit.
  Logique de fonds : le directeur de la recherche ne fait pas dessiner un classeur sur une réponse qu'il a
  renvoyée, mais un essai à blanc peut avancer pour éprouver la mécanique. Deux interrupteurs du classeur
  (`signature_de_l_architecture`, celui-ci) ne montent pas `version` du référentiel.

### #141 — l'extrait court se cite par sa ligne : unique, il est remplacé par son passage ; ambigu, il tombe

**Le défaut (C1 du plan avant comité ; mesuré le 2026-10-21 en base).** La règle #126 (extrait ≥ 20
caractères) refusait d'office un cours (« $198.89 ») ou un intitulé (« X Director », « Buys 0 $0 ») :
mandats 3029, 3030, 3033 (NVDA ma_3, ma_4, 2026-10-16 14:43-14:49) en `source_indisponible`. ⚠️ Ces trois
échecs PRÉCÈDENT #135 (17:36 le même jour) : depuis, l'extrait court ne fait plus lever toute la réponse,
il fait tomber la seule fiche qui porte la valeur — la question finit « non fondable » au lieu de
« source indisponible ». La mesure du 2026-10-21 (« stable, pas une panne ») datait l'échec sans le
dater contre l'historique des correctifs. Second défaut trouvé sur le réel (10-K NVIDIA
0001045810-26-000021, tableau des rachats) : « $ » et le nombre sont dans deux cellules (« $ 198.89 »),
donc même un extrait LONG citant « $198.89 » était introuvable.

**La règle, comme un fonds** (on cite la ligne du tableau, pas la cellule ; `knowledge/citation.py`,
détenteur unique `etablir_extraits`) : un extrait ≥ 20 caractères se vérifie mot pour mot comme avant ; un
extrait plus court est REMPLACÉ par le passage du document qui le contient — sa ligne ; trop courte, avec
ses deux voisines ; trop longue (> 300), une fenêtre de ±120 caractères coupée sur des blancs — à condition
qu'il soit UNIQUE dans chaque texte lu de cette adresse (plusieurs textes = plusieurs vues du même
document ; on garde le passage du plus long). Plusieurs passages distincts (« Total », « Revenue ») ⟹ fiche
refusée, non discriminant : c'est le cas que #126 visait. Passage encore < 20 caractères ⟹ refusée.
`normaliser` colle un symbole monétaire à son nombre (`$ 198.89` = `$198.89`) — aussi pour la note flash.
La longueur ne se juge plus au contrat `ProducedEntry` (il valide la sortie BRUTE, sans le texte lu).
Le prompt n'est pas modifié (il demande toujours ≥ 20 caractères ; le code est le filet).
Coût d'erreur nommé : un nombre tronqué (« $198.8 ») se retrouve à l'intérieur de « $198.89 » — la fiche
porte alors la ligne exacte du document, l'affirmation du collecteur reste dans sa lecture.
Gardes : `check_search_worker` §11 (fixture copiée du 10-K réel) + `negatif_search_worker.sh` (8 mutations
neuves chez le détenteur, celle du contrat retirée).

### #142 — le découpage d'une ventilation : le plus récent fait foi, son historique est publié ou additionné, jamais réparti (lot P1, 2026-10-22/23)

**Logique de fonds.** Deux métiers : le *teneur des séries* suit chaque émetteur dans le temps, l'*analyste*
construit son modèle sur ces séries. Une valorisation projette le futur : l'historique par activité ne sert
qu'à poser le point de départ de chaque bloc (dernier exercice, douze derniers mois) et à lire un rythme
récent ; les analyses longues (cycle, marges normatives) se font au niveau consolidé, que le découpage
n'affecte pas. Quand l'émetteur change de découpage, c'est LUI qui republie ses comparatifs (ASC 280 /
IFRS 8) ; un analyste ne répartit jamais un ancien historique au prorata — aucun comité ne signerait une
tendance bâtie sur un chiffre fabriqué (arbitrage du 2026-10-23, `roadmap/archive/V3-14-lot-P1-perimetre.md` §7 bis, qui
révise la Q1 du 2026-10-22).

**Règle.**
1. **Détenteur unique** : `app/knowledge/perimetre.py`. Tout bug de périmètre futur (fusion de divisions,
   découpage produits → clients, cession retraitée, même nom au contenu changé) se reproduit D'ABORD par
   un cas FICTIF de `check_perimetre.py`, puis se corrige dans `perimetre.py` — jamais dans un
   consommateur. Aucun autre module ne calcule un premier niveau par période ni ne compare deux dépôts
   ([P32]).
2. **Le relevé est brut, par dépôt** (`ventilation.relever` : identité `(axe, ligne, membre, période,
   accn)`, cumuls de TOUS les membres, dates de chaque flux, totaux des cumuls ; `forme =
   cellules_par_depot.2`). Il ne décide rien du périmètre.
3. **Un seul point d'entrée des lecteurs : `perimetre.vue_servie(structure, socle)`**, calculée à la
   lecture (rendu, matière de l'architecte, [S1]-[S3b], faits publiés, publication). `rendre_ventilation`
   refuse un relevé brut. Une pièce persistée d'une forme antérieure se relève (à blanc) ou se republie,
   jamais servie amputée (`est_structure_courante`).
4. **Deux provenances seulement** dans la série du découpage de référence (celui du dépôt le plus récent,
   #133) : `publie` (par l'émetteur, comparatifs republiés compris ; un membre continu publié par un
   dépôt antérieur est publié) et `passage` = **addition vérifiée** (un nouveau membre = somme exacte
   d'anciens membres sur une période publiée dans les deux découpages, chaîne admise). Une scission est
   vérifiée mais ne reconstitue rien ; une rupture ou un contenu changé (typés par les MONTANTS, jamais
   par les noms) n'est jamais comblé : la série est « comparable depuis » la première période complète,
   l'ancien découpage reste servi à part, tel que publié (`cellules_anterieures`).
5. **Ce qui boucle, garanti par des tests déterministes** : raccords recalculés sur la vue ; invariant de
   l'agrégat sur le chiffre d'affaires (Σ premier niveau = total à `tolerance_bouclage`, sinon ERREUR
   nommée) ; douze mois calculés SUR LA SÉRIE (jamais deux découpages mêlés) ; périodes incomplètes, point
   de départ manquant au dernier exercice et douze mois non établis NOMMÉS (des informations, pas des
   refus).
6. **L'architecte** est libre de suivre le découpage antérieur (09 §1.1) : [S3b] le signale au comité ;
   mêler les deux découpages sur un axe est refusé ([S2] découpage mixte). Sa période de référence est la
   période ANNUELLE de référence du découpage suivi, jamais un cumul ni des douze mois calculés.

**Preuve.** `check_perimetre.py` (98) + `negatif_perimetre.sh` (32/32) ; cas réel NVDA (10-K + 10-Q + 10-Q
jumeau) dans `check_ventilation_publiee.py` [V13]-[V19] + `negatif_ventilation_publiee.sh` (19/19) ;
[S2]/[S3b] dans `check_architecte.py` + `negatif_architecte.sh` (30/30).


### #143 — une ligne propre se décide par le marché qu'il faudra estimer, pas par le nom du produit (arbitrage du 2026-10-23)

**Logique de fonds.** Un analyste ouvre une ligne de son modèle quand elle exige SES PROPRES hypothèses :
une taille de marché, une concurrence, une part de marché, une probabilité de succès qu'il faudra aller
chercher par une collecte ad hoc. Une extension d'indication d'un médicament approuvé (même molécule,
nouvelle maladie ou nouvelle ligne de traitement) est un NOUVEAU MARCHÉ — patients, concurrents, prix,
essai à l'issue incertaine — donc une ligne nouvelle. À l'inverse, la génération suivante d'un produit déjà
vendu, qui remplace l'actuelle auprès des MÊMES clients et face aux MÊMES concurrents, se rattache à
l'activité qui la porte : ses chiffres sortent des hypothèses de cette activité.

**Règle.** Le critère unique d'une ligne propre (programme ou extension) est : **faudra-t-il aller
chercher des données de marché et de concurrence ad hoc pour l'estimer ?** Oui → ligne propre (même
molécule, même marque, même usine) ; non → rattachée à l'activité dont elle prolonge le marché. Cela
remplace la formule « génération suivante → rattachée » du prompt de l'architecte, qui laissait en conflit
deux règles (génération suivante / réussite incertaine) sur les extensions d'indication (RVMD : RASolute
303/304, RASolve 301 — tantôt rattachées, tantôt une ligne, mesuré le 2026-10-23, `mesures/2026-10-23/
banc-modeles/`). Conséquence sur NVDA : Vera Rubin (même marché que Data Center) se rattache ; Vera CPU
(marché des processeurs, TAM annoncé, concurrents propres) appelle une ligne propre.

**Construit (2026-10-23).** Prompt de l'architecte (critère unique, `architecte.py`) et ses jumeaux
(motif de [S14], docstring de `InventaireProgramme`) ; `me_7` : chaque élément dit sa nature (produit vendu
qu'il prolonge ou « aucun », marché déjà servi ou nouveau, ce qui rend sa réussite incertaine) et DEUX
chiffres clés, `nombre_de_programmes` et `nombre_de_programmes_non_nommes` ; [S15] : les deux établis →
décompte EXACT (inventaire = nommés, plateformes = non nommés), refus sinon ; le second absent → l'écart
et toute plateforme sont SIGNALÉS, jamais refusés (un refus adossé au seul total a fait inventer une
plateforme). Modèle de l'architecte : `MODELE_ARCHITECTE` (V4-Pro), dans le même module que son prompt.


### #144 — les sources sont admises et signées par le système ; l'utilisateur révoque, et sa révocation tient (arbitrage du 2026-11-14)

**Logique de fonds.** Dans un fonds, l'analyste se sert des publications officielles des sociétés —
la sienne, mais aussi celles d'un concurrent, d'un client, d'un fournisseur — sans demander de
permission : le communiqué de résultats ou le rapport annuel d'une société est la première main sur
elle. Le responsable de la recherche, lui, peut écarter une source, et sa décision ne se discute pas
avec l'outil.

**Règle.** Toute admission au journal des sources est un acte **du système** (`systeme:<rôle>`), daté,
motivé, citant un critère écrit du référentiel — y compris la reprise de l'ancien code, et les 4
publications de biotechnologie admises le 2026-09-05 sur décision de l'utilisateur. L'utilisateur
**révoque** ; le système ne revient jamais sur un couple (source, portée) où l'utilisateur a statué en
dernier. Les pages de relations investisseurs d'une **autre** société sont admises par le système au
niveau le plus haut, portée générale, sous le critère `relations_investisseurs_d_une_autre_societe`,
reconnues à leur adresse dédiée (premier élément du nom : préfixes du référentiel, au moins trois
éléments) — jamais à un chemin `/investors` d'un site quelconque, qui ne vaut que pour le lieu déclaré
dans la fiche d'un émetteur.

**Construit (2026-11-14, hors ligne).** `emetteurs.admettre_pages_investisseurs` (contrat) ; référentiel
1.1.0 ; `check_emetteurs.py` [A16] + 5 mutations de `negatif_emetteurs.sh` ; [R4] de
`check_emetteurs_reprise.py` (l'écart avec l'ancien code se referme après l'acte du système) ; outil
`tools/emetteurs.sh pages-investisseurs [--a-blanc]`. À brancher sur la collecte en M2.


### #145 — une source inconnue est jugée sur quelques publications : admise au seuil, en suspens dessous (arbitrage du 2026-11-14)

**Logique de fonds.** L'analyste qui veut se servir d'une source nouvelle la présente avec quelques
articles à l'appui ; le responsable de la recherche l'agrée quand la grille est remplie, et tranche
lui-même les cas limites. D'ici là, personne ne s'en sert.

**Règle.** L'évaluateur de sources (`systeme:evaluateur_de_sources`, jamais un rôle qui utilise les
sources) lit quelques publications de la source et répond, pour chacune, oui ou non avec ce qu'il a
constaté, aux questions écrites au référentiel (`evaluation_des_sources` : auteur identifié, date,
origine des chiffres, première main ou source nommée, non promotionnel). Il PROPOSE le critère écrit, les
natures et le niveau ; il NE NOTE PAS : le code calcule la note (part des oui) et décide (#68 : le code
juge la forme, l'évaluateur le sens). Note ≥ seuil (0,80), au moins 3 publications et un critère qui
convient → **admise** par le système. Sinon → **en suspens** (acte `suspendre` du journal) : non admise,
montrée à l'écran avec toutes les réponses ; l'utilisateur l'**admet** ou l'**écarte** (révocation d'une
source en suspens : aucune pièce à signaler), et le système n'y revient plus. Une évaluation mal formée
(publication hors de la source, question sans réponse ou sans constat) est refusée sans rien écrire. Une
source admise ne se remet pas en suspens : on la révoque. Choix par défaut, à confirmer à l'usage : une
source en suspens ne bloque pas le dossier ; admise plus tard, ses pièces remontent d'elles-mêmes (la
qualification se calcule à la lecture, #53).

**Construit (2026-11-14, hors ligne).** `emetteurs.evaluer_source` (contrat 1.1.0, référentiel 1.2.0),
`Fiche.en_suspens`, qualification « en suspens », vue de l'écran et encadré d'arbitrage ; migration 063
(non appliquée) : colonne `evaluation`, acte `suspendre`, contraintes. Preuves : `check_emetteurs.py`
[A17] + 17 mutations ; `check_emetteurs_persist.py` [B1]/[B4] + 1 mutation de code et 2 de migration.
L'évaluateur réel (modèle, choix des publications) arrive avec M2. Seuil, nombre et questions : valeurs
de départ, en donnée, à recaler sur les premières évaluations.


### #146 — un dossier avance sur tout ce qui ne dépend pas d'un travail en cours ; ce qui en dépend l'attend (arbitrage du 2026-11-14)

**Logique de fonds.** L'analyste qui attend des documents avance sur ce qui ne les exige pas ; il
n'écrit pas la partie qui en a besoin avant de les avoir, quitte à attendre.

**Règle.** Un pas du chef de dossier peut lancer un travail qui dure et rendre `en_cours` ; il déclare
`suivre`, rappelé une fois par passage. Tout ce qui ne dépend pas de ce pas avance ; ce qui en dépend
attend, sans limite de temps (arrêt `attente`, sans geste : le passage suivant reprend). Un travail qui
échoue en route est relancé une fois, puis arrête le dossier (le compteur d'échecs ne se remet PAS à
zéro au lancement : défaut trouvé par [D11] le 2026-11-14, il aurait relancé sans fin). Plus
généralement, un acte attendu, une lecture ou un échec répété ne retient que les pas qui en dépendent ;
l'arrêt énumère toutes les attentes, et chaque geste vise l'une d'elles. La pause de dépense reste
globale : pendant une pause, rien ne se fait, pas même suivre un travail.

**Construit (2026-11-14, hors ligne).** Contrat du chef de dossier 1.1.0 (`en_cours`, `suivre`,
`Attente`, `ARRET_ATTENTE`) ; `check_chef_de_dossier.py` [D11]-[D12] (100/0) ; `negatif_chef_de_dossier.sh`
25/25. Où vit le travail long et ce qui rappelle l'automate : avec M2 et le déclencheur.

### #147 — l'identité d'une société cotée est complétée par le système depuis le registre officiel ; l'utilisateur corrige, et sa correction tient (arbitrage du 2026-11-16)

**Logique de fonds.** Dans un fonds, l'identité d'une société cotée (raison sociale, numéro au
registre, place et symbole, pays) est remplie par l'équipe de données depuis la source officielle —
registre du régulateur, fournisseur de référentiel — et non tapée par l'analyste ; l'analyste corrige si
c'est faux. Cas d'origine : SpaceX établie à l'écran avec « SPCX » (le symbole) pour raison sociale ; le
registre de la SEC dit « Space Exploration Technologies Corp », 1181412, Nasdaq SPCX.

**Règle.** Quand un adaptateur de collecte trouve l'émetteur au registre officiel, le système établit
une révision de la fiche, signée `systeme:<rôle>`, le registre et la date de consultation cités au
motif ; il ne remplit que l'identité (raison sociale, références, cotations, pays), **jamais les lieux
de publication** (site, relations investisseurs : déclarés par l'utilisateur ou admis par un critère
écrit). Une correction de l'utilisateur sur un champ l'emporte : le système ne réécrit plus ce champ. Un
homonyme (plusieurs sociétés pour un nom) n'est jamais tranché par le système : indisponibilité nommée,
acte attendu de l'utilisateur.

**Construit (2026-11-16, hors ligne).** `emetteurs.completer_identite` (champs tenus = modifiés par l'utilisateur après une révision du système ; la saisie d'ouverture n'en est pas une) appelé par la collecte M2 avant chaque recherche au registre ; homonyme → indisponibilité « homonyme » + acte attendu, le pas de collecte s'arrête sur l'acte et recollecte quand il est enregistré. Preuve : `check_recueil.py` [B10], `negatif_recueil.sh`. Passage à blanc réel sur SpaceX : identité complétée. Le registre ne remplit pas « isForeignLocation » pour une société domestique : le pays vient de l'État de l'adresse d'affaires (liste en donnée).

### #148 — une société récemment introduite : le prospectus d'introduction tient lieu de derniers comptes annuels (arbitrage du 2026-11-16)

**Logique de fonds.** Jusqu'au premier rapport annuel, le prospectus d'introduction contient les
derniers comptes audités et reste le document de référence ; aucun analyste n'attendrait un an.

**Règle.** La demande « derniers comptes annuels » rend le prospectus d'introduction tant qu'aucun
rapport annuel n'est déposé, et l'origine du document le dit ; jamais un cumul trimestriel présenté
comme une année. Dès qu'un rapport annuel existe, c'est lui. La correspondance (genre de document →
formulaires, par registre) est une donnée du référentiel de l'adaptateur.

**Construit (2026-11-16, hors ligne).** Repli `a_defaut` du genre « derniers comptes annuels » au référentiel de l'adaptateur du registre (424B4, 424B1, 424B3, S-1, F-1, dans cet ordre) avec sa mention ; preuve `check_recueil.py` [B3]. Passage à blanc réel : SpaceX → 424B4 du 2026-06-12. Acceptation réelle à passer (base, écran).

### #149 — un aperçu d'article payant est un signal, pas une pièce : la collecte va chercher la pièce d'origine ou la reprise sous licence (arbitrage du 2026-11-19)

**Logique de fonds.** Un analyste qui ne lit que le chapeau d'une dépêche ne cite aucun chiffre tiré
de ce chapeau : il va chercher le communiqué de la société, ou le texte complet de la dépêche chez
un diffuseur qui la reprend sous licence (même texte, agence créditée).

**Règle.** Une page dont l'accès est refusé n'est jamais rangée, ni telle quelle ni par le texte du
moteur. Son titre sert à UNE recherche hors du domaine de l'agence : un résultat sur un lieu de la
fiche de l'émetteur est rangé comme pièce d'origine (« signalée par » l'aperçu), et il passe devant
une reprise. Une reprise est reconnue par le code, sans modèle et sans liste de diffuseurs : elle
nomme l'agence, contient mot pour mot une phrase entière de l'aperçu (au moins 8 mots) et elle est
plus longue que lui. Elle est rangée sous l'adresse de l'agence (c'est l'agence que M1 qualifie) et
lue chez le diffuseur, qui n'est jamais une source rencontrée. Pour l'évaluateur, une publication
déclarée aperçu est remplacée par sa reprise reconnue, et le modèle rejuge une fois. Sinon l'échec
est nommé. L'étage « abonnement » n'est pas construit. **Complément du 2026-11-21** (accord de
l'utilisateur) : un texte relu par le moteur qui s'arrête en cours de phrase (pas au plafond qu'on
demande au moteur) est un aperçu probable, suivi AVANT le modèle ; sa reprise le remplace, sinon le
modèle juge comme avant et la recherche n'est pas repayée (M2 §8, `[P8]`).

**Construit (2026-11-19, hors ligne + essais réels en mémoire).** `recueil/adaptateurs/apercus.py`
(+ `apercus.json`), branché dans `web.py` et `evaluateur.py` ; preuve `check_recueil_evaluateur.py`
[X5] [P1]-[P7], `negatif_recueil_evaluateur.sh`. Détail et mesures : `roadmap/archive/V3-M2-collecte-sources.md` §7.

### #150 — un PDF se garde brut et se lit par la base de connaissance ; une page d'un lieu de la fiche qui refuse la lecture : son texte par le moteur, en entier, après les originaux (M6 lot 3b, accord de l'utilisateur du 2026-12-12)

**Logique de fonds.** Le documentaliste télécharge la présentation aux investisseurs et le tableau des
programmes, le plus souvent des PDF, et l'analyste les lit en entier, en citant la page. Quand le site de la
société refuse de servir le document, il le cherche chez l'hébergeur du fichier. À défaut, il prend le texte
d'un agrégateur en notant que ce n'est pas l'original. Il ne force jamais un site qui refuse les robots.

**Règle.** La collecte range un PDF brut, octet pour octet, quand l'adaptateur le déclare lisible
(`application/pdf` dans ses formats : site et web). Un contenu annoncé PDF qui n'en est pas un est illisible,
et la raison est nommée. La base de connaissance le lit (lecteur 1.3.0) page après page, une ligne par ligne
de texte extraite, en gardant la première ligne de chaque page (`Lecture.pages`). La bibliothèque et sa
version sont au référentiel (`pypdf` 7.3.1, épinglée aussi dans `requirements.txt`). Une autre version rend la
lecture impossible, nommée : sous un même numéro de lecteur, jamais d'autres lignes (K2). Un PDF chiffré,
abîmé ou sans texte (pages en image) est impossible, nommé. Une page d'un **lieu de la fiche** qui refuse la
lecture directe n'est pas un aperçu d'article payant (#149), car la société ne vend pas ses pages. Son texte
est demandé au moteur **en entier** (`caracteres_texte_entier`), **seulement si les originaux trouvés ne
suffisent pas**, et il est rangé en texte brut avec la mention « original non obtenu ». La collecte se présente
comme un robot, honnêtement : jamais de déguisement en navigateur.

**Mesuré (2026-12-12, sonde à 0,028 $).** Les pages du site investisseurs de NVDA répondent 403. Le moteur
trouve la présentation trimestrielle de NVDA (PDF sur l'hébergeur de son site investisseurs), la présentation
et le tableau des programmes de RVMD (PDF), et tous se téléchargent en direct. La page des programmes de RVMD
est composée par script : lue directement, elle ne porte aucun nom de molécule.

**Construit (2026-12-12, hors ligne).** `connaissance/lecteur.py` (`_lire_pdf`), `recueil/adaptateurs/web.py`
(`_texte_du_moteur`), `exa.contenus(caracteres=…)`, genre `liste_des_programmes_ou_produits` (référentiel de
la collecte 1.3.0). Preuve : `check_connaissance.py` [K3] (PDF réel de RVMD en fixture), `check_recueil.py`
[B13], `check_recueil_evaluateur.py` [X6], et leurs `negatif_*.sh`.

### #151 — l'écran montre une citation à sa place, dans la lecture sous laquelle elle a été citée ; un contrôle en base compte son résidu sur l'univers du test (M6 lot 3c, 2026-12-12)

**Logique de fonds.** Le gérant qui relit la carte ne croit pas une phrase sur parole : il la voit dans le
document, entourée de ses voisines, avec la page à ouvrir, et il sait si la source tient encore.

**Règle (écran).** Une pièce se montre par ses lignes lues dans la lecture SOUS LAQUELLE elle a été citée (son
lecteur), jamais dans la courante : une nouvelle version du lecteur ne déplace pas un surlignage. Sa page ne se dit
que si cette lecture est la courante (M3 ne garde les pages que des courantes) ; sinon l'écran dit pourquoi. Une
pièce inconnue de M3, ou dont la lecture a disparu, est nommée, jamais omise. Les clés des éléments (forme
comparable) sont servies par le serveur : l'écran ne recopie pas la règle de forme. Un réglage d'affichage et un
numéro de version ne changent pas la clé de relevé d'une carte (un affichage ne fait pas repayer une lecture).

**Règle (contrôles en base).** Depuis que la tâche de fond fait avancer de vrais dossiers, la production écrit
PENDANT qu'un contrôle tourne. « Aucun résidu » se compte donc sur l'univers du test : les sociétés `FICTIVE-…`,
les domaines réservés aux essais (RFC 2606) pour les sources, le document pour les lignes et contenus
(`checks/_residu.py`, détenteur unique). Une table inconnue du compte est refusée. Une lecture « la première ligne
de la table » suppose une table vide : elle se filtre sur ce que l'essai a écrit.

**Mesuré (2026-12-12).** La suite complète rougissait sur `check_connaissance_persist` [P0] (`recueil_documents`
passé de 118 à 123 pendant le contrôle : la collecte de NVDA) et `check_recueil_persist` [R5] (une vraie source
rencontrée en tête de table).

**Construit.** `carte/ecran.py`, `app/api/carte_v2.py`, `frontend/components/v2/CarteEmetteur.js`,
`checks/_residu.py`. Preuve : `check_carte_api.py` [A1]-[A6], `check_residu_persist.py` [U1]-[U4], et leurs
`negatif_*.sh`.

### #152 chaque restriction d'une population a son nom, chaque chiffre dit sa nature, un marché se partage une fois (M8, 2026-12-24)

**Règle.** Les ventes d'un produit pas encore vendu se comptent par une population et des filtres NOMMÉS (profil, étape, accès), chacun
« fait », « inclus » (prouvé par les mots de la population) ou « à juger » ; celui qui juge un filtre lit de quoi son pourcentage est la part.
Un maximum, un seuil, une hypothèse d'auteur, un pourcentage dont la base n'est pas dite ne remplissent pas une case : ils éclairent un
jugement. Deux produits de la société pour les mêmes clients se les partagent, concurrents compris, et la somme fait 1.

**Ce que ferait un vrai fonds.** Un seul tableau de flux de clients par marché ; le directeur de la recherche demande « 46 % de qui ? ».

**Mesuré (RVMD).** Deux produits jugés seuls servaient 101 % des malades ; une mutation comptée deux fois ; un prix seuil d'économie de la
santé pris pour un prix payé ; « 46 % reçoivent une 2ᵉ ligne » appliqué à tous les malades au lieu des malades traités (+48 %).

**Construit.** `calcul/gabarits.py` (`PIC`, `preparer_pic`), `recherche/developpement.py` (`partager`, `suites`). Preuve : `check_calcul.py`
[K5]-[K6], `check_developpement.py` [D5].

### #153 un travail long ne tient ni passage ni transaction (M8, 2026-12-24)

**Règle.** Un travail payant de plusieurs minutes se mène dans sa propre tâche, sur sa connexion, SANS transaction ouverte ; son début et sa fin
sont notés (une coupure se voit), sa dépense se déclare au passage du chef de dossier. Une tâche vaine ne se reprend que si ce qu'elle regarde change.

**Mesuré.** Un outil de mesure tenait sa transaction 22 minutes : il a bloqué un second passage payant et un contrôle en base, sans message.
Conséquence pratique : un seul outil de mesure à la fois, jamais pendant la suite.

**Construit.** `recherche/fond.py`, migration 080. Preuve : `check_fond.py`, `check_travaux_persist.py`.

### #154 la monnaie des comptes : une seule dans la grille, dite à chaque frontière, convertie par le code (M2-M8, 2026-12-24)

**Règle.** Une société compte dans UNE monnaie (`Comptes.monnaie`). À l'intérieur, la dimension « $ » veut dire « la monnaie des comptes » ;
aux frontières (consigne, écran), son signe se dit. Un montant publié dans une autre monnaie garde son chiffre et reçoit à côté sa
conversion, au cours moyen de SA période (banque centrale), jamais convertie par le modèle ; sans cours, il est refusé. Un texte de
document n'est jamais retraduit : le module `calcul` écrit « ¤ », remplacé au bord.

**Ce que ferait un vrai fonds.** Une étude de marché en dollars sert aussi pour une société en euros : l'analyste note le chiffre publié, la
conversion et le cours. Une grille ne mélange pas deux monnaies.

**Mesuré.** Les 258 consignes envoyées pour des sociétés en dollars sont identiques, octet pour octet, avant et après.

**Construit.** `comptes/coeur.monnaie_des_comptes`, `carnet/coeur.etablir`, `calcul/contrat.dire`, `recherche/change.py`,
`recueil/adaptateurs/{registre_esef,banque_centrale}.py`. Preuve : `check_europe.py`, `negatif_europe.sh`.

### #155 un tableau en texte se recopie s'il s'additionne, et seulement s'il s'additionne (M4, 2026-12-24)

**Règle.** Un rapport européen ne balise pas l'information par secteur. Une rangée d'un tableau est celle du chiffre d'affaires quand une case
vaut le total DÉPOSÉ et que d'autres s'y additionnent, d'une seule façon. Deux additions possibles, un titre absent : rien n'est retenu.

**Construit.** `comptes/adaptateurs/notes.py`. Preuve : `check_europe.py` [U3].

### #156 ce qui grandit se juge sur un an et le code cumule ; un niveau se garde (M8, 2026-12-25)

**Règle.** Le modèle voit le jugement de l'année d'avant et le garde volontiers. C'est juste pour un NIVEAU (une part de marché, un prix), faux pour ce qui GRANDIT (le budget des clients, un nombre d'abonnés) :
gardé, il s'arrête. On demande alors l'évolution d'UNE année, et le code multiplie. Une évolution annuelle n'est jamais présentée comme « à garder » : elle ferait l'inverse, une croissance qui ne s'use pas.

**Ce que ferait un vrai fonds.** Un analyste écrit un taux de croissance par an dans sa grille, pas un multiple depuis une année de départ.

**Construit.** `calcul/gabarits.py` (`CUMULES`), `recherche/correction.py` (`_suivre`). Preuve : `check_calcul.py` [K9], `check_page.py` [P4].

### #157 une vente lue en texte entre aux publiés si l'addition la prouve (M8, 2026-12-25)

**Règle.** Suite de #155, au carnet : une période n'est publiée que si, dans un même document, chaque activité de premier niveau et un total de la société tombent juste. Une région tombe juste aussi : la plus grande somme de la
période, et au poids du dernier exercice. Rien n'est rangé, tout se recalcule à la lecture.

**Construit.** `recherche/publies.py`. Preuve : `check_publies.py`.

### #158 un modèle qui lit la nouvelle signale, il ne décide pas ; et ce qui était déjà écrit n'est pas une nouvelle (M11, 2026-12-25)

**Règle.** Le modèle relève, le code retrouve la phrase mot pour mot, plusieurs avis la jugent, l'utilisateur confirme. Un rapport périodique recopie ses mises en garde d'un trimestre à l'autre : une phrase du rapport précédent ne
s'annonce pas. Un modèle muet laisse le document à lire ; une alerte partie s'inscrit après l'envoi, jamais avant.

**Ce que ferait un vrai fonds.** L'analyste compare le rapport au précédent et souligne ce qui a changé ; il prévient le gérant, qui décide.

**Construit.** `seance/lecture.py`, `seance/alerte.py`, `notifications/envoi.py`. Preuve : `check_seance_lecture.py`.
