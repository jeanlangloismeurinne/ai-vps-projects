"""Phase 3 du parcours de décision (arbitrée le 2026-12-19) : alerte « bénéfices en recul » → relire la thèse.

Seule une baisse des bénéfices déclenche l'alerte, jamais « cher » (arbitrage du 2026-12-12). La définition est
`valeur.recent_drop` (détenteur unique de la formule) ; ce module ne décide que QUI est prévenu et QUAND :
- message Slack pour les titres de la liste suivie seulement (`nasdaq_watchlist`, Nasdaq et CAC 40) ; le badge à
  l'écran vient du résumé, pour tous les titres, sans ce module ;
- une alerte par ÉPISODE : une ligne ouverte dans `nasdaq_alerts` tant que le recul dure ; fermée au retour au sain,
  ce qui réarme l'alerte. Le job quotidien recalcule chaque jour le même mois : sans cette ligne, il renverrait
  le message chaque jour ;
- un message non parti (Slack absent ou en erreur) n'ouvre pas de ligne : il repart au job suivant.
Ce n'est pas un signal de vente : mesuré le 2026-12-19, le cours ne fait ensuite ni mieux ni moins bien que les autres.
"""
from __future__ import annotations

import logging

from app.db.database import get_db_session
from app.nasdaq import valeur

logger = logging.getLogger(__name__)

KIND = "recul"
SITE = "https://portfolio.jlmvpscode.duckdns.org/nasdaq"


def decide(states: dict[str, dict], open_: set[str]) -> tuple[list[str], list[str]]:
    """states : ticker → `recent_drop` des titres suivis lisibles ; open_ : titres à alerte ouverte.
    → (à prévenir, à fermer). Un titre sans données ce jour-là (absent de states) garde son alerte ouverte."""
    send = sorted(t for t, r in states.items() if r.get("on") and t not in open_)
    close = sorted(t for t in open_ if t in states and not states[t].get("on"))
    return send, close


def message(ticker: str, name: str | None, r: dict) -> str:
    """Texte du message Slack (mrkdwn)."""
    who = f"{name} ({ticker})" if name else ticker
    how = ("est passé en perte" if r.get("loss")
           else f"a reculé de {abs(r['drop']) * 100:.0f} %".replace(".", ","))
    peak = f" depuis son plus haut de {r['peak']}" if r.get("peak") else ""
    return (f"📉 *Bénéfices en recul — {who}*\n"
            f"Le bénéfice des 12 derniers mois (inflation retirée) {how}{peak}.\n"
            f"À faire : relire la thèse. Ce n'est pas un signal de vente : mesuré, le cours ne fait ensuite "
            f"ni mieux ni moins bien que les autres titres.\n<{SITE}?t={ticker}|Ouvrir la fiche>")


async def _post(text: str) -> bool:
    from app.config import settings
    if not settings.SLACK_BOT_TOKEN or not settings.SLACK_PORTFOLIO_CHANNEL_ID:
        logger.warning("alerte nasdaq non envoyée : Slack non configuré")
        return False
    from slack_sdk.web.async_client import AsyncWebClient
    try:
        await AsyncWebClient(token=settings.SLACK_BOT_TOKEN).chat_postMessage(
            channel=settings.SLACK_PORTFOLIO_CHANNEL_ID, text=text)
        return True
    except Exception as e:  # noqa: BLE001 — le message repartira au job suivant
        logger.error(f"alerte nasdaq : Slack en erreur ({e})")
        return False


async def run(post=None) -> dict:
    """Appelé en fin de job quotidien, après le rafraîchissement du Nasdaq et du CAC 40."""
    post = post or _post
    async with get_db_session() as conn:
        tickers = [r["ticker"] for r in await conn.fetch("SELECT ticker FROM nasdaq_watchlist")]
        open_ = {r["ticker"] for r in await conn.fetch(
            "SELECT ticker FROM nasdaq_alerts WHERE kind = $1 AND closed_at IS NULL", KIND)}
    if not tickers:
        return {"sent": [], "closed": []}
    macros, series, _, _ = await valeur.load(tickers)
    states, names = {}, {}
    for t in tickers:
        payload = series.get(t)
        macro = macros.get(valeur.market_of(payload))
        d = valeur.assemble(t, payload, macro) if valeur.usable(payload) and macro else None
        if d:
            states[t] = valeur.recent_drop(d["e"], d["cpi"], d["m"])
            names[t] = (payload or {}).get("name")
    send, close = decide(states, open_)
    sent = []
    for t in send:
        r = states[t]
        if await post(message(t, names.get(t), r)):
            async with get_db_session() as conn:
                await conn.execute(
                    """INSERT INTO nasdaq_alerts (ticker, kind, since, drop_pct) VALUES ($1, $2, $3, $4)
                       ON CONFLICT DO NOTHING""", t, KIND, r.get("since"), r.get("drop"))
            sent.append(t)
    if close:
        async with get_db_session() as conn:
            await conn.execute("UPDATE nasdaq_alerts SET closed_at = now() WHERE kind = $1 AND closed_at IS NULL "
                               "AND ticker = ANY($2::text[])", KIND, close)
    logger.info(f"alertes nasdaq : {len(sent)} envoyées {sent}, {len(close)} fermées {close}")
    return {"sent": sent, "closed": close}
