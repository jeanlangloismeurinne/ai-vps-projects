from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DUST_API_KEY: str
    DUST_WORKSPACE_ID: str = "plm-siege"
    DUST_RESEARCH_AGENT_ID: str
    DUST_PORTFOLIO_AGENT_ID: str
    DUST_MONTHLY_BUDGET_USD: float = 5.0
    DATABASE_URL: str
    # postgresql+asyncpg://admin:PASSWORD@shared-postgres:5432/db_portfolio
    REDIS_URL: str = "redis://shared-redis:6379"
    SLACK_BOT_TOKEN: str
    SLACK_APP_TOKEN: str
    SLACK_PORTFOLIO_CHANNEL_ID: str
    FMP_API_KEY: str
    FRED_API_KEY: str = ""
    BASE_CURRENCY: str = "EUR"
    MAX_SECTOR_CONCENTRATION_PCT: float = 20.0
    PULSE_ESCALATION_THRESHOLD: int = -3

    # V1 — Agents Dust
    DUST_OPPORTUNITY_AGENT_ID: str = ""
    DUST_THESIS_AGENT_ID: str = ""
    DUST_MONITORING_AGENT_ID: str = ""

    # V1 — Slack Webhook (notifications légères sans Socket Mode)
    SLACK_WEBHOOK_URL: str = ""
    SLACK_ALERT_CHANNEL: str = "#portfolio-alerts"

    # V2 — Provider DeepInfra (endpoint OpenAI-compatible, agents flow_version='v2')
    DEEPINFRA_API_KEY: str = ""
    DEEPINFRA_API_BASE: str = "https://api.deepinfra.com/v1/openai"

    # V2 — Embeddings (DÉCISION #4, 3ᵉ révision — migration 027)
    # bge-m3 est MULTILINGUE : le corpus est en français, et bge-base-en-v1.5 (anglais seul)
    # ratait les entrées financières Tier A (hit@3 4/7 contre 7/7). Voir 027_v2_embeddings_1024.sql.
    # EMBEDDING_DIM doit rester synchronisé avec knowledge_entries.embedding vector(N) : le
    # changer seul ferait échouer toute écriture. Changer de modèle = migration + backfill complet.
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DIM: int = 1024

    # V2 — Recherche web du search-worker (décision 2026-08-23 : Exa ; Serper en débordement).
    # Le backend est choisi par SEARCH_PROVIDER et l'exécuteur `web_search` est agnostique — en
    # changer = changer cette valeur + poser la clé, jamais toucher au tools_json ni au prompt.
    # Sans clé, le backend 'none' échoue EXPLICITEMENT : un web_search qui renverrait 0 résultat
    # sans erreur est le mode de panne qui a fait écarter SearXNG (l'agent croit avoir cherché).
    SEARCH_PROVIDER: str = "exa"          # exa | serper | none
    EXA_API_KEY: str = ""
    SERPER_API_KEY: str = ""
    SEARCH_TIMEOUT_S: int = 20
    FETCH_URL_MAX_CHARS: int = 20000      # plafond de texte réinjecté au modèle par fetch_url
    # Budget MUR par ligne web collectée (`collecte_executor.collecter_un`). `SEARCH_TIMEOUT_S` borne
    # chaque OUTIL (search/fetch), mais un search-worker enchaîne jusqu'à `max_iterations` appels
    # MODÈLE à 720 s chacun : une seule ligne peut donc bloquer la collecte >1 h. Ce plafond fait d'un
    # blocage un `echec` MOTIVÉ → mandat (#25) au lieu d'un silence infini — c'est le détenteur unique
    # (#46) de la durée max d'une ligne web, lu à la fois par le chien de garde `asyncio.wait_for` et
    # par le `timeout` passé au worker (borne interne redondante mais utile si le garde disparaît).
    # ⚠️ RECALIBRÉ 180 → 360 s le 2026-10-13 (jalon A1 bis), sur MESURE (`tools/mesurer_ligne_web.sh`,
    # RVMD plan #242) : 180 s n'avait jamais été calibré, il bornait l'infini (#73) et coupait 12 lignes
    # sur 19 en recherche normale. Une ligne saine prend 144 à 246 s (dont ~85 % d'écriture du modèle) ;
    # le pire cas est borné par construction depuis `WEB_TOUR_MAX_TOKENS` (6 tours plafonnés + clôture).
    WEB_LINE_BUDGET_S: int = 360
    # Plafond d'écriture d'un tour de RECHERCHE du search-worker (jalon A1 bis, `runner._tool_loop`),
    # jamais de la clôture. Mesuré le 2026-10-13 : un tour qui appelle des outils écrit ≤ 1 300 jetons ;
    # le tour qui cesse de chercher en écrivait jusqu'à 7 677 (185 s) que la clôture jette.
    WEB_TOUR_MAX_TOKENS: int = 2048

    # Les sociétés à l'étude dont l'enquête (M8) se mène seule, séparées par des virgules ; vide : aucune, sauf si l'interrupteur général `travail_de_fond` est allumé. Dépense plafonnée par société.
    ENQUETE_DE_FOND: str = ""

    class Config:
        env_file = None  # Coolify injecte les variables


settings = Settings()
