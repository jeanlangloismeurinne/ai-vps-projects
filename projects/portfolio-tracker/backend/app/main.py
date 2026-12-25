import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.db.database import init_pool, close_pool
from app.data_collection.data_cache import init_redis, close_redis
from app.config import settings
from app.nasdaq import job as nasdaq_job
from app.api import positions, calendar, portfolio, watchlist, analysts, trigger, feedback
from app.api import (
    tickers as tickers_v1,
    opportunity,
    thesis_v2,
    monitoring_v2,
    debates,
    admin_v1,
    portfolio_v2,
    calendar_v2,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Portfolio Tracker", version="1.0.0")
scheduler = AsyncIOScheduler(timezone="Europe/Paris")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(positions.router)
app.include_router(calendar.router)
app.include_router(portfolio.router)
app.include_router(watchlist.router)
app.include_router(analysts.router)
app.include_router(trigger.router)
app.include_router(feedback.router)

from app.api import market, dust_runs, portfolio_settings as portfolio_settings_api
app.include_router(market.router)
app.include_router(dust_runs.router)
app.include_router(portfolio_settings_api.router)

# V1 routers
app.include_router(tickers_v1.router)
app.include_router(opportunity.router)
app.include_router(thesis_v2.router)
app.include_router(monitoring_v2.router)
app.include_router(debates.router)
app.include_router(admin_v1.router)
app.include_router(portfolio_v2.router)
app.include_router(calendar_v2.router)

# V2 routers (flow_version='v2', espace disjoint — chaîne d'analyse curator→research→bull/bear→synthèse)
from app.api import analysis_v2, carte_v2, chronique_v2, classeur_v2, comparables_v2, comptes_v2, emetteurs_v2, enquete_v2, etude_v2, filtres_v2, knowledge_v2, parcours_v2, seance_v2, valorisation_v2, nasdaq as nasdaq_api
app.include_router(analysis_v2.router)
app.include_router(knowledge_v2.router)
app.include_router(parcours_v2.router)
app.include_router(valorisation_v2.router)
app.include_router(emetteurs_v2.router)
app.include_router(etude_v2.router)
app.include_router(comptes_v2.router)
app.include_router(filtres_v2.router)
app.include_router(carte_v2.router)
app.include_router(classeur_v2.router)
app.include_router(enquete_v2.router)
app.include_router(comparables_v2.router)
app.include_router(seance_v2.router)
app.include_router(chronique_v2.router)
app.include_router(nasdaq_api.router)


@app.on_event("startup")
async def startup():
    await init_pool(settings.DATABASE_URL)
    await init_redis(settings.REDIS_URL)

    # _daily_check V0 désactivé — remplacé par _daily_check_v1
    scheduler.add_job(
        _daily_check_v1,
        CronTrigger(hour=7, minute=5, timezone="Europe/Paris"),
        id="daily_check_v1", replace_existing=True,
    )
    # Flux V2, disjoint du V1 (migration 030/031) : job SÉPARÉ, 10 minutes plus tard. Les enchaîner
    # dans le même job ferait qu'une exception du routeur V1 empêcherait le V2 de tourner, et
    # réciproquement — or les deux espaces sont censés être indépendants.
    scheduler.add_job(
        _daily_check_v2,
        CronTrigger(hour=7, minute=15, timezone="Europe/Paris"),
        id="daily_check_v2", replace_existing=True,
    )
    # Notes flash (V3 lot 7, arbitrage 2026-09-26 option c) : chaque matin, l'analyste lit les
    # communiqués publiés par les titres suivis — AVANT le routeur V2. La dépense est gardée par
    # `v2_auto_enabled` DANS `lecture_du_matin` (coupé ⟹ recensement gratuit, signalé).
    scheduler.add_job(
        _notes_flash_matin,
        CronTrigger(hour=7, minute=0, timezone="Europe/Paris"),
        id="notes_flash_matin", replace_existing=True,
    )
    scheduler.add_job(
        _weekly_review,
        CronTrigger(day_of_week="mon", hour=8, minute=0, timezone="Europe/Paris"),
        id="weekly_review", replace_existing=True,
    )
    scheduler.add_job(
        _refresh_watchlist_prices,
        CronTrigger(hour=7, minute=30, timezone="Europe/Paris"),
        id="watchlist_price_refresh", replace_existing=True,
    )
    scheduler.add_job(
        _refresh_market_temperature,
        CronTrigger(day_of_week="mon", hour=8, minute=15, timezone="Europe/Paris"),
        id="market_temperature_refresh", replace_existing=True,
    )
    scheduler.add_job(
        _refresh_all_calendars,
        CronTrigger(day_of_week="mon", hour=8, minute=30, timezone="Europe/Paris"),
        id="weekly_calendar_refresh", replace_existing=True,
    )
    scheduler.add_job(
        _weekly_m1_snapshot,
        CronTrigger(day_of_week="mon", hour=8, minute=45, timezone="Europe/Paris"),
        id="weekly_m1_snapshot", replace_existing=True,
    )
    scheduler.add_job(
        _refresh_watchlist_peer_calendars,
        CronTrigger(day_of_week="fri", hour=18, minute=0, timezone="Europe/Paris"),
        id="weekly_watchlist_peer_calendar_refresh", replace_existing=True,
    )
    scheduler.add_job(
        _releve_des_cours,
        CronTrigger(day_of_week="mon-fri", hour=22, minute=40, timezone="Europe/Paris"),
        id="releve_des_cours", replace_existing=True,
    )
    scheduler.add_job(
        _releve_de_la_chronique,
        CronTrigger(day_of_week="mon-fri", hour=22, minute=47, timezone="Europe/Paris"),
        id="releve_de_la_chronique", replace_existing=True,
    )
    scheduler.add_job(
        _veille_des_decisions,
        CronTrigger(day_of_week="mon-fri", hour=22, minute=55, timezone="Europe/Paris"),
        id="veille_des_decisions", replace_existing=True,
    )
    scheduler.add_job(
        _check_price_alerts_v1,
        CronTrigger(minute="*/5", hour="9-17", day_of_week="mon-fri", timezone="Europe/Paris"),
        id="price_alerts_v1", replace_existing=True,
    )
    # Suivi NASDAQ (spec 2026-10-26) : 17h30 à New York, heure d'été gérée par le fuseau — une demi-heure
    # après la clôture. Les jours fériés US relancent le calcul sans effet (même séance de référence).
    scheduler.add_job(
        nasdaq_job.run_daily,
        CronTrigger(day_of_week="mon-fri", hour=17, minute=30, timezone="America/New_York"),
        id="nasdaq_daily", replace_existing=True,
    )
    # Le déclencheur V3 (module `etude`, M3 §2) : toutes les quelques minutes, chaque société que
    # l'utilisateur a mise à l'étude avance (relever, lire, avancer). Rien n'est à l'étude : rien ne se
    # fait. Un passage à la fois (`max_instances`), et un verrou par dossier en base en plus.
    from app.modules.etude import contrat as etude_contrat
    scheduler.add_job(
        _passage_des_etudes,
        IntervalTrigger(minutes=etude_contrat.intervalle_min(), timezone="Europe/Paris"),
        id="passage_des_etudes", replace_existing=True, max_instances=1, coalesce=True,
    )
    # L'enquête (M8) se mène à côté du passage : un travail dure un quart d'heure. Sans effet tant que son interrupteur est coupé.
    scheduler.add_job(
        _travail_de_fond,
        IntervalTrigger(minutes=etude_contrat.intervalle_min(), timezone="Europe/Paris"),
        id="travail_de_fond", replace_existing=True, max_instances=1, coalesce=True,
    )
    scheduler.start()
    logger.info("Portfolio Tracker démarré")


@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown()
    await close_redis()
    await close_pool()


@app.get("/health")
async def health():
    return {"status": "ok"}


async def _daily_check():
    from app.calendar.event_router import EventRouter
    await EventRouter().process_daily_events()


async def _daily_check_v1():
    from app.calendar.event_router_v1 import EventRouterV1
    await EventRouterV1().process_daily_events()


async def _daily_check_v2():
    from app.calendar.event_router_v2 import EventRouterV2
    await EventRouterV2().process_daily_events()


async def _passage_des_etudes():
    """La tâche de fond du module `etude` : construit le monde réel (une connexion, les outils de la
    collecte et l'évaluateur avec les clefs du service) et fait passer chaque dossier à l'étude. Sans
    clef de recherche, rien de payant ne se lance et chaque passage le dit."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.db.database import get_db_session
    from app.modules.etude import contrat as T
    from app.modules.recueil import contrat as R
    outils = (R.outils_reels(clef_moteur=settings.EXA_API_KEY, clef_agregateur=settings.FMP_API_KEY or "")
              if settings.EXA_API_KEY else None)
    evaluateur = (R.evaluateur_reel(outils, clef_modele=settings.DEEPINFRA_API_KEY)
                  if outils is not None and settings.DEEPINFRA_API_KEY else None)
    # Le lecteur des filtres (M5) : le même modèle réel ; sans clef, la lecture attend et le passage le dit.
    lecteur_filtres = (R.modele_reel(outils, clef_modele=settings.DEEPINFRA_API_KEY)
                       if outils is not None and settings.DEEPINFRA_API_KEY else None)
    # Le lecteur de la carte (M6, lot 4b) : le même modèle réel, branché après l'acceptation hors dossier du
    # parcours (2026-12-13, NVDA / RVMD / SpaceX) ; sans clef, la carte attend et le passage le dit.
    lecteur_carte = (R.modele_reel(outils, clef_modele=settings.DEEPINFRA_API_KEY)
                     if outils is not None and settings.DEEPINFRA_API_KEY else None)
    le = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    try:
        async with get_db_session() as conn:
            passages = await T.traiter_les_dossiers(T.monde_en_base(conn, outils=outils, evaluateur=evaluateur,
                                                                       lecteur_filtres=lecteur_filtres,
                                                                       lecteur_carte=lecteur_carte, de_fond=settings.ENQUETE_DE_FOND), le=le)
    except Exception:  # noqa: BLE001 — la tâche suivante repassera ; la panne se lit au journal du service
        logger.exception("passage des études : la tâche a échoué")
        return
    for p in passages:
        if p.issue != T.RIEN_DE_NEUF:
            logger.info("étude %s : %s%s%s", p.dossier, p.issue, f" — arrêt {p.arret}" if p.arret else "",
                        f" — {p.detail}" if p.detail else "")


async def _releve_des_cours():
    """Le dernier cours coté de chaque société à l'étude (M9), une fois par jour de bourse, après la clôture américaine. Gratuit."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.db.database import get_db_session
    from app.modules.etude import contrat as T
    le = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    async with get_db_session() as conn:
        for e in await T.lire_etudes(T.monde_en_base(conn)):
            try:
                async with conn.transaction():
                    manque = await T.relever_le_cours(conn, e.etude.dossier, le=le)
                if manque:
                    logger.info("cours %s : %s", e.etude.dossier, manque)
            except Exception:  # noqa: BLE001 — une société sans cours n'empêche pas les autres
                logger.exception("cours %s : relevé en échec", e.etude.dossier)


async def _releve_de_la_chronique():
    """La chronique de chaque société à l'étude, une fois par jour de bourse, après le relevé des cours : cours, notre valeur, consensus des analystes. Gratuit. Ce qui manque se lit au journal du service."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.api.chronique_v2 import consigner_le_jour
    from app.db.database import get_db_session
    from app.modules.etude import contrat as T
    le = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    async with get_db_session() as conn:
        for e in await T.lire_etudes(T.monde_en_base(conn)):
            try:
                r = await consigner_le_jour(conn, e.etude.dossier, le=le)
                logger.info("chronique %s : %s%s", e.etude.dossier, ", ".join(r["neufs"]) or "rien de neuf", f" — manque {' ; '.join(r['manques'])}" if r["manques"] else "")
            except Exception:  # noqa: BLE001 — une société en panne n'empêche pas les autres
                logger.exception("chronique %s : relevé en échec", e.etude.dossier)


async def _veille_des_decisions():
    """M11 : chaque société sur laquelle vous avez décidé, une fois par jour de bourse, après le relevé des cours : ce qui est arrivé (gratuit), la lecture des documents neufs (plafonnée), puis un message
    s'il y a du neuf. Une société en panne se dit aussi : une surveillance muette ressemblerait à une société sans histoire."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.api.seance_v2 import lire_les_documents, prevenir, veiller
    from app.db.database import get_db_session
    from app.modules.seance import contrat as S
    from app.notifications.envoi import poster
    le = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    async with get_db_session() as conn:
        for e in await S.depot_base(conn).emetteurs():
            try:
                for c in await veiller(conn, e, le=le):
                    if c["niveau"] != S.DIT:
                        logger.info("veille %s : %s — %s", e, c["niveau"], c["dit"])
                await lire_les_documents(conn, e, le=le)
            except Exception as exc:  # noqa: BLE001 — une société en panne n'empêche pas les autres
                logger.exception("veille %s : passage en échec", e)
                await poster(f"⚠️ *{e}* : la surveillance de ce soir a échoué ({type(exc).__name__}). Elle repassera au prochain jour de bourse.")
            try:
                n = await prevenir(conn, e, le=le)
                if n:
                    logger.info("veille %s : %s constat(s) envoyé(s)", e, n)
            except Exception:  # noqa: BLE001 — ce qui n'est pas parti repartira
                logger.exception("veille %s : alerte en échec", e)


async def _travail_de_fond():
    """Un travail d'enquête par société à l'étude (M8), sur sa propre connexion, sans transaction : ce qu'une recherche payée a rendu reste, même si
    le travail est coupé. Sans clefs, rien ne part."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.db.database import get_db_session
    from app.modules.etude import contrat as T
    from app.modules.recueil import contrat as R
    if not (settings.EXA_API_KEY and settings.DEEPINFRA_API_KEY):
        return
    outils = R.outils_reels(clef_moteur=settings.EXA_API_KEY, clef_agregateur=settings.FMP_API_KEY or "")
    le = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    try:
        async with get_db_session() as conn:
            travaux = await T.enqueter(T.monde_en_base(conn, de_fond=settings.ENQUETE_DE_FOND), le=le, faire=T.faire_en_base(conn, outils=outils, clef_modele=settings.DEEPINFRA_API_KEY, le=le))
    except Exception:  # noqa: BLE001 — la tâche suivante repassera ; la panne se lit au journal du service
        logger.exception("enquête de fond : la tâche a échoué")
        return
    for t in travaux:
        logger.info("enquête %s : %s — %s%s (%.4f $)", t["emetteur"], t["nom"], t["issue"], f" : {t['motif']}" if t["motif"] else "", t["modeles_usd"] + t["web_usd"])


async def _notes_flash_matin():
    from app.agents.v2.note_flash import lecture_du_matin
    await lecture_du_matin()


async def _weekly_review():
    from app.portfolio.portfolio_view import PortfolioView
    from app.notifications.slack_notifier import SlackNotifier
    snapshot = await PortfolioView().generate_snapshot()
    await SlackNotifier().send_weekly_digest(snapshot)


async def _refresh_watchlist_prices():
    from app.calendar.watchlist_monitor import WatchlistMonitor
    await WatchlistMonitor().check_prices()


async def _refresh_market_temperature():
    from app.data_collection.m4_macro import get_market_temperature
    from app.db.database import get_db_session
    try:
        data = await get_market_temperature(settings.FRED_API_KEY)
        async with get_db_session() as db:
            await db.execute("""
                INSERT INTO market_indicators
                    (buffett_ratio, buffett_trend, cape_ratio, cape_trend,
                     temperature, cash_target_pct, raw_data_json)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
            """,
                data.get("buffett_ratio_pct"), data.get("buffett_trend"),
                data.get("cape_ratio"), data.get("cape_trend"),
                data.get("temperature"), data.get("cash_target_pct"),
                data.get("raw_data"),
            )
    except Exception as e:
        logger.error(f"Market temperature refresh error: {e}")


async def _refresh_all_calendars():
    from app.calendar.calendar_builder import CalendarBuilder
    try:
        await CalendarBuilder().refresh_all()
    except Exception as e:
        logger.error(f"Calendar refresh_all error: {e}")


async def _weekly_m1_snapshot():
    """Snapshot M1 hebdomadaire pour toutes les positions actives — données historiques."""
    from app.data_collection.data_service import DataService
    from app.db.database import get_db_session
    async with get_db_session() as db:
        positions_rows = await db.fetch("SELECT ticker FROM positions WHERE status = 'active'")
    ds = DataService()
    for row in positions_rows:
        try:
            await ds.refresh_m1(row["ticker"], settings.FMP_API_KEY, context="weekly")
            await asyncio.sleep(2)
        except Exception as e:
            logger.warning(f"Weekly M1 snapshot error for {row['ticker']}: {e}")


async def _refresh_watchlist_peer_calendars():
    from app.data_collection.data_service import DataService
    from app.db.database import get_db_session
    async with get_db_session() as db:
        items = await db.fetch(
            "SELECT ticker, schema_json_draft FROM watchlist WHERE status IN ('watching', 'validated')"
        )
    ds = DataService()
    for item in items:
        try:
            draft = item["schema_json_draft"] or {}
            peers = draft.get("peers", [])
            if not isinstance(peers, list):
                continue
            for peer in peers[:5]:
                peer_ticker = peer if isinstance(peer, str) else peer.get("ticker", "")
                if not peer_ticker:
                    continue
                try:
                    cal = await ds.refresh_calendar(peer_ticker)
                    if cal.get("next_earnings_date"):
                        async with get_db_session() as db2:
                            await db2.execute("""
                                INSERT INTO v0_calendar_events
                                    (ticker, event_type, event_date, source, notes)
                                VALUES ($1, 'earnings', $2, $3, 'watchlist_peer')
                                ON CONFLICT DO NOTHING
                            """, peer_ticker, cal["next_earnings_date"], cal.get("source", "yfinance"))
                    await asyncio.sleep(1)
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Watchlist peer calendar error for {item['ticker']}: {e}")


async def _check_price_alerts_v1():
    """
    Vérifie les price alerts V1 actives et envoie des notifications Slack
    si le cours a dépassé le seuil défini.
    Déclenché toutes les 5 minutes en heures de marché (lun-ven 9h-17h Paris).
    """
    from app.data_collection.data_service import DataService
    from app.notifications.slack_webhook import SlackWebhook

    async with get_db_session() as db:
        alerts = await db.fetch(
            """
            SELECT pa.*, t.name AS ticker_name
            FROM price_alerts pa
            JOIN tickers t ON t.id = pa.ticker_id
            WHERE pa.active = TRUE
            """
        )

    if not alerts:
        return

    ds = DataService()
    webhook = SlackWebhook()

    for alert in alerts:
        ticker_id = alert["ticker_id"]
        alert_price = float(alert["price"])
        direction = alert["direction"]

        try:
            m1 = await ds.get_m1(ticker_id, settings.FMP_API_KEY)
            current_price = m1.get("price")
            if current_price is None:
                continue
            current_price = float(current_price)

            triggered = (
                (direction == "above" and current_price >= alert_price)
                or (direction == "below" and current_price <= alert_price)
            )

            if triggered:
                async with get_db_session() as db:
                    await db.execute(
                        """
                        UPDATE price_alerts
                        SET active=FALSE, triggered_at=NOW()
                        WHERE id=$1
                        """,
                        alert["id"],
                    )
                await webhook.send_price_alert(
                    ticker=ticker_id,
                    current_price=current_price,
                    alert_price=alert_price,
                    direction=direction,
                    label=alert.get("label"),
                )
                logger.info(f"Price alert triggered: {ticker_id} {direction} {alert_price} (current={current_price})")

        except Exception as e:
            logger.warning(f"Price alert check error for {ticker_id}: {e}")
