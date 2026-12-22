"""Rangement d'un mail entrant : par l'adresse destinataire, ou — pour l'adresse de transfert unique —
par la règle Gmail qui l'a transféré, retrouvée d'après l'expéditeur (et le sujet).

Gmail transfère en gardant l'expéditeur d'origine (constaté en base : `info@theinformation.com`…) ; le
filtre a déjà fait le tri (mots exclus compris) : il ne reste qu'à savoir LAQUELLE des règles a joué.
Si plusieurs correspondent, la plus précise gagne : adresse exacte > domaine le plus long > domaine
parent > sans expéditeur ; à égalité, celle qui porte un sujet ; puis la plus ancienne.
"""
from __future__ import annotations

from sqlalchemy import select

from app import aliases as al
from app.config import settings
from app.models import Alias, GmailRule


def shared_address() -> str:
    return (settings.GMAIL_SHARED_FORWARD or "").strip().lower()


def _rank(rule: GmailRule, sender: str, subject: str) -> tuple | None:
    """Précision de la correspondance (plus grand = plus précis), None si la règle ne couvre pas ce mail."""
    frm = (rule.from_addr or "").lower()
    if frm:
        if not sender:
            return None
        if frm.startswith("@"):
            domain, sdomain = frm[1:], sender.rsplit("@", 1)[-1]
            if not (sdomain == domain or sdomain.endswith("." + domain)):
                return None
            sender_rank = (1, domain.count(".") + 1)
        elif frm == sender:
            sender_rank = (2, 0)
        else:
            return None
    else:
        sender_rank = (0, 0)
    want = (rule.subject_contains or "").strip().lower()
    if want and want not in (subject or "").lower():
        return None
    return (*sender_rank, 1 if want else 0)


def best_rule(rules: list[GmailRule], from_addr: str, subject: str) -> GmailRule | None:
    sender = al.normalize_sender(from_addr)
    scored = [(r, k) for r in rules if (k := _rank(r, sender, subject)) is not None]
    if not scored:
        return None
    # Tri stable : plus précise d'abord, puis la plus ancienne (created_at, id) à précision égale.
    scored.sort(key=lambda rk: (rk[0].created_at.isoformat() if rk[0].created_at else "", rk[0].id))
    return max(scored, key=lambda rk: rk[1])[0]


def _alias_for(aliases: list[Alias], address: str) -> Alias | None:
    local, _, domain = (address or "").lower().partition("@")
    if domain != settings.INBOUND_DOMAIN.lower():
        return None
    return next((a for a in aliases if a.local_part == local), None)


async def resolve(db, aliases: list[Alias], to_addr: str, from_addr: str, subject: str) -> tuple[Alias | None, GmailRule | None]:
    """(alias, règle) — règle non nulle seulement si le mail a été rangé par une règle Gmail."""
    shared = shared_address()
    if shared and shared.partition("@")[0] in al.recipient_local_parts(to_addr):
        rules = list((await db.execute(select(GmailRule).where(
            GmailRule.enabled.is_(True), GmailRule.forward_to == shared))).scalars())
        rule = best_rule(rules, from_addr, subject)
        target = _alias_for(aliases, rule.destination) if rule else None
        if target is not None:
            return target, rule
    return al.match_alias(aliases, to_addr), None

