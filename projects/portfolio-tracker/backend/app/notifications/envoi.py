"""Un message Slack, et la réponse à une seule question : est-il parti ? L'appelant qui range « prévenu » ne le fait que sur vrai."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


async def poster(texte: str) -> bool:
    from app.config import settings
    if not settings.SLACK_BOT_TOKEN or not settings.SLACK_PORTFOLIO_CHANNEL_ID:
        logger.warning("message Slack non envoyé : Slack non configuré")
        return False
    from slack_sdk.web.async_client import AsyncWebClient
    try:
        await AsyncWebClient(token=settings.SLACK_BOT_TOKEN).chat_postMessage(channel=settings.SLACK_PORTFOLIO_CHANNEL_ID, text=texte, unfurl_links=False, unfurl_media=False)
        return True
    except Exception as e:  # noqa: BLE001 — l'appelant repassera ; la panne se lit au journal du service
        logger.error("message Slack en erreur (%s)", e)
        return False
