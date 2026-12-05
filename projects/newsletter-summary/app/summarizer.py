"""Génération du résumé de chaque mail (DeepInfra), le résumé suivant la structure du mail initial."""
from __future__ import annotations

import logging
import re

import html2text

from app import deepinfra_client
from app.config import settings
from app.models import Email

logger = logging.getLogger(__name__)

_html2text = html2text.HTML2Text()
_html2text.ignore_links = False
_html2text.body_width = 0  # pas de césure automatique


_WORD = re.compile(r"\w{4,}")
_URL = re.compile(r"https?://\S+|www\.\S+")   # jetons de suivi des liens = bruit, pas du vocabulaire
# Mesuré sur la base (2026-11-21, re-mesuré URLs exclues le 2026-12-05) : expéditeurs sains ≥ 0,69 ;
# Payload (texte figé sur un vieux numéro) ≤ 0,40.
MIN_TEXT_HTML_OVERLAP = 0.5
# Sens inverse — part du vocabulaire du HTML que la version texte couvre. Mesuré (2026-12-05, 551 mails) :
# sains ≥ 0,53 (noahpinion, vrai billet court) ; general@payloadspace ≤ 0,003 (texte réduit à
# « * ARTICLES * Unsubscribe » : 2 mots tous présents dans le HTML, donc 0,5 au test direct → laissé passer,
# et le modèle, sans matière, a inventé une revue de presse). Un texte tronqué n'est pas « le même mail ».
MIN_HTML_COVERAGE = 0.2
# Matière minimale avant d'appeler le modèle : sans matière, il INVENTE (constaté le 2026-12-05 sur
# « * ARTICLES * Unsubscribe », même avec une consigne explicite de ne rien inventer). Mesuré sur 551 mails :
# plus petit contenu réel = 20 mots distincts (mail transféré à un alias) ; texte tronqué = 2.
MIN_CONTENT_WORDS = 10


def _words(s: str) -> set[str]:
    return set(_WORD.findall(_URL.sub(" ", s.lower())))


def text_html_overlap(text: str, html_as_text: str) -> float:
    """Part du vocabulaire de la version texte retrouvée dans la version HTML."""
    t = _words(text)
    return len(t & _words(html_as_text)) / len(t) if t else 0.0


def html_coverage(text: str, html_as_text: str) -> float:
    """Part du vocabulaire de la version HTML retrouvée dans la version texte."""
    h = _words(html_as_text)
    return len(h & _words(text)) / len(h) if h else 1.0


def _to_plain(email: Email) -> str:
    """Préfère le corps texte, sauf s'il ne raconte pas la même chose que le HTML (ce que le lecteur voit)."""
    text = (email.text_body or "").strip()
    html = _html2text.handle(email.html_body).strip() if (email.html_body or "").strip() else ""
    if text and html and text_html_overlap(text, html) < MIN_TEXT_HTML_OVERLAP:
        logger.warning("Mail %s : version texte sans rapport avec le HTML — résumé du HTML.", email.message_id)
        return html
    if text and html and html_coverage(text, html) < MIN_HTML_COVERAGE:
        logger.warning("Mail %s : version texte tronquée par rapport au HTML — résumé du HTML.", email.message_id)
        return html
    return text or html


async def summarize(email: Email) -> str:
    """Résume le mail via DeepInfra en appliquant SUMMARIZATION_PROMPT.

    Le prompt demande explicitement de suivre la structure du mail d'origine.
    """
    plain = _to_plain(email)
    if not plain:
        logger.warning("Email %s sans contenu texte — résumé vide.", email.message_id)
        return ""

    prompt = settings.SUMMARIZATION_PROMPT.format(email=plain)
    messages = [
        {"role": "system", "content": "Tu rédiges des résumés d'emails concis, fidèles et structurés."},
        {"role": "user", "content": prompt},
    ]
    result = await deepinfra_client.chat(
        messages,
        model=settings.DEEPINFRA_MODEL,
        temperature=0.2,
        max_tokens=1500,
    )
    return result.strip()


async def summarize_html(email: Email, *, prompt: str | None = None, plain: str | None = None) -> str:
    """Résume le mail en un BLOC HTML autonome (styles inline) via DeepInfra.

    Ce bloc est destiné à être inséré tel quel dans l'email HTML assemblé par digest.py.
    `prompt` est le prompt actif (éditable via le Hub) ; s'il est absent, on retombe sur
    le défaut `SUMMARIZE_HTML_PROMPT`. Le message système porte — côté code, donc toujours
    garanties même si le prompt est librement réédité — les exigences « en français » et
    « exclure les publicités ».

    `plain` : texte à résumer À LA PLACE du corps du mail (mail réduit à un lien → contenu de la
    page). Absent = comportement d'origine.
    """
    if plain is None:
        plain = _to_plain(email)
    if not plain:
        logger.warning("Email %s sans contenu texte — résumé HTML vide.", email.message_id)
        return ""
    if len(_words(plain)) < MIN_CONTENT_WORDS:   # garde côté code : le prompt seul ne l'empêche pas
        logger.warning("Email %s : contenu trop maigre (%d mots) — pas de résumé plutôt qu'un résumé inventé.",
                       email.message_id, len(_words(plain)))
        return ""

    template = prompt or settings.SUMMARIZE_HTML_PROMPT
    # Garde : même si un prompt édité retire le marqueur {email}, on injecte toujours le
    # contenu du mail — sinon le résumé n'aurait aucune matière à résumer.
    if "{email}" in template:
        prompt_final = template.format(email=plain)
    else:
        prompt_final = template.rstrip() + "\n\nEMAIL À RÉSUMER :\n" + plain
    system = (
        "Tu rédiges le CORPS HTML d'un résumé d'email, propre, lisible, fidèle, aux styles inline. "
        "Rédige TOUJOURS en français. "
        "600 MOTS MAXIMUM, sois synthétique — un résumé plus court est préférable à un résumé long. "
        "Ne produis QUE le corps du résumé : PAS de <div> d'encadrement/carte, PAS de fond ni de "
        "bordure de carte, et NE répète NI l'expéditeur NI le sujet (l'en-tête et le cadre de la carte "
        "sont ajoutés automatiquement par le code). Commence directement par le contenu (h3/p/ul). "
        "EXCLUS TOUJOURS toute publicité, bandeau promo, offre sponsorisée, encart commercial ou lien "
        "de parrainage : ne garde que le contenu éditorial du mail. "
        "Résume UNIQUEMENT ce que contient l'email fourni : n'invente, ne complète ni ne devine aucune "
        "information. S'il n'a pas de contenu éditorial exploitable, écris une seule phrase qui le dit."
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt_final},
    ]
    result = await deepinfra_client.chat(
        messages,
        model=settings.DEEPINFRA_MODEL,
        temperature=0.2,
        max_tokens=4000,
    )
    return result.strip()
