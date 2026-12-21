"""Synthèse fusionnée d'un lot (alias en envoi groupé) : un 2ᵉ e-mail, après le digest habituel.

But : éliminer les doublons entre newsletters et ranger par sujet, SANS réduire le contenu. Le digest
individuel reste envoyé tel quel (période de comparaison) ; la synthèse part ensuite, au mieux.

Partage des rôles (cf. essais du 2026-12-21 sur les lots réels du 18 et du 19/12) :
  - le CODE découpe chaque résumé en faits numérotés [F1]…[Fn] (une ligne/puce = un fait) ;
  - le MODÈLE range ces faits par sujet, fusionne les doublons et dit, pour chaque item, quels faits
    il reprend — il ne renvoie que des données (JSON), jamais du HTML ;
  - le CODE vérifie : tout fait qu'aucun item ne revendique est recopié TEL QUEL dans la section
    « Non repris par la synthèse ». La synthèse ne peut donc pas perdre un fait sans le montrer.
    Aucune exemption (« omis », « sans intérêt ») : en essai, le modèle y avait rangé 15 vraies
    informations. Les sources d'un item sont déduites des faits par le code, pas déclarées.
  - le CODE rend le HTML (échappé) : les cartes ont la même forme chaque jour.

Limite connue : le décompte se fie aux numéros de faits que le modèle déclare ; un fait déclaré mais
non écrit passerait. Le taux de vocabulaire repris (pied de page) en est le contrôle grossier.
"""
from __future__ import annotations

import asyncio
import html as html_mod
import json
import logging
import re
import unicodedata
from dataclasses import dataclass, field

from app import comms_client, deepinfra_client
from app.config import settings

logger = logging.getLogger(__name__)

MIN_SOURCES = 2          # un seul résumé : rien à fusionner, pas de 2ᵉ e-mail
MAX_TOKENS = 16000       # ~22 000 caractères de JSON : la synthèse fait la taille des résumés réunis
LLM_TIMEOUT_S = 300

SYNTHESIS_PROMPT = """Tu reçois les résumés de plusieurs newsletters reçues le même jour, numérotés [M1], [M2]…
Chaque résumé est découpé en faits numérotés [F1], [F2]…
Produis UNE synthèse unique en français qui :
1. Regroupe les informations par SUJET. Un thème décrit un sujet (ex. « Intelligence artificielle », « Budget et finances publiques françaises », « Défense européenne ») et JAMAIS une source : aucun titre de thème ne contient le nom d'une newsletter, d'un média ou d'une organisation émettrice. Les informations d'une même newsletter sont réparties entre les thèmes selon leur sujet.
2. Taille des thèmes : 3 à 8 items par thème. Un sujet plus fourni est scindé en sous-sujets distincts (ex. « Union européenne : budget et institutions », « Union européenne : élargissement et Ukraine »). Pas de thème d'un seul item : rattache-le au thème le plus proche (ex. l'euro numérique et les nouveaux billets vont ensemble).
3. Ordre : du thème le plus important au moins important ; au sein d'un thème, de l'item le plus important au moins important.
4. Les rubriques pratiques sans sujet propre (agenda, invités des matinales, anniversaires, carnet, météo, sorties, « en une ») vont dans un dernier thème intitulé exactement « Agenda et carnet ». Il n'y a pas d'autre thème fourre-tout (ni « Divers », ni « Autres »).
5. Fusionne les doublons : un même sujet traité par plusieurs newsletters devient UN SEUL item.
6. Enrichis l'item fusionné : réunis TOUS les faits complémentaires (chiffres, dates, noms, citations, contexte) apportés par chaque newsletter. Si deux sources divergent sur un chiffre ou un fait, garde les deux et signale l'écart.
7. Ne réduis PAS le contenu : le but est d'éliminer les répétitions et de mieux structurer, pas de raccourcir.
8. N'invente rien : aucun fait, chiffre ou nom absent des résumés.
9. Indique pour chaque item la liste des numéros de faits qu'il reprend. CHAQUE fait doit être repris par au moins un item, sans exception (y compris brèves, communiqués, contexte, agenda).

Réponds UNIQUEMENT par un objet JSON valide, sans texte autour, de la forme :
{"themes": [{"titre": "…", "items": [{"titre": "…", "texte": "…", "faits": [1, 4, 9]}]}]}
Le champ "texte" est en texte brut (pas de HTML ni de Markdown), une ou plusieurs phrases complètes."""


class SynthesisError(Exception):
    """Synthèse impossible (réponse tronquée, JSON invalide, structure inattendue…) : motif nommé."""


# ── Entrée : sources et faits ────────────────────────────────────────────────────────────────

@dataclass
class Source:
    """Un résumé du lot, détaché de l'ORM (la synthèse tourne après la fermeture de la session)."""
    sender: str
    subject: str
    summary_html: str

    @property
    def label(self) -> str:
        return sender_label(self.sender)


# Hébergeurs de newsletters : le domaine ne dit rien de l'émetteur, la partie locale si.
_GENERIC_HOSTS = {"substack.com", "beehiiv.com", "mailchimp.com", "ghost.io", "gmail.com", "mailbox.org", "resend.app"}


def sender_label(addr: str) -> str:
    """Libellé court d'un expéditeur : `info@theinformation.com` → `theinformation`,
    `lamatinaleeuropeenne@substack.com` → `lamatinaleeuropeenne`."""
    a = (addr or "").strip().lower()
    a = a[a.rfind("<") + 1:].rstrip(">") if "<" in a else a
    local, _, domain = a.partition("@")
    if not domain:
        return a or "?"
    if any(domain == h or domain.endswith("." + h) for h in _GENERIC_HOSTS):
        return local
    parts = [p for p in domain.split(".") if p not in {"news", "info", "mail", "email", "newsletter", "e", "m"}]
    return parts[-2] if len(parts) >= 2 else (parts[0] if parts else domain)


_h2t = None


def _to_text(h: str) -> str:
    global _h2t
    if _h2t is None:
        import html2text
        _h2t = html2text.HTML2Text()
        _h2t.body_width = 0
        _h2t.ignore_links = True
        _h2t.ignore_images = True
    return _h2t.handle(h or "").strip()


@dataclass
class Fact:
    num: int        # numéro global [Fn], 1…n
    source: int     # index de la source (0…)
    text: str       # ligne telle qu'elle figure dans le résumé (puce retirée)


def split_facts(sources: list[Source]) -> tuple[str, dict[int, Fact]]:
    """Découpage DÉTERMINISTE : chaque ligne non vide d'un résumé (hors intertitre) = un fait.
    Renvoie le texte à donner au modèle et la table des faits."""
    blocks, facts = [], {}
    for si, src in enumerate(sources):
        lines = [f"[M{si + 1}] {src.label} — « {src.subject} »"]
        for raw in _to_text(src.summary_html).split("\n"):
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                lines.append(line)          # intertitre : contexte, pas un fait
                continue
            text = line.lstrip("*-+• ").strip()
            if not text:
                continue
            n = len(facts) + 1
            facts[n] = Fact(n, si, text)
            lines.append(f"[F{n}] {text}")
        blocks.append("\n".join(lines))
    return "\n\n---\n\n".join(blocks), facts


# ── Sortie du modèle : lecture stricte ───────────────────────────────────────────────────────

@dataclass
class Item:
    title: str
    text: str
    facts: list[int]
    sources: list[int] = field(default_factory=list)   # déduites des faits, par le code


@dataclass
class Theme:
    title: str
    items: list[Item]


def parse(raw: str, facts: dict[int, Fact]) -> list[Theme]:
    """JSON du modèle → thèmes. Toute forme inattendue lève `SynthesisError` (pas de devinette).
    Les numéros de faits inconnus sont ignorés ; les sources d'un item viennent de ses faits."""
    s = (raw or "").strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s).strip()
    try:
        data = json.loads(s)
    except json.JSONDecodeError as exc:
        raise SynthesisError(f"réponse du modèle non lisible (JSON invalide : {exc.msg})") from exc
    if not isinstance(data, dict) or not isinstance(data.get("themes"), list) or not data["themes"]:
        raise SynthesisError("réponse du modèle sans liste de thèmes")
    themes = []
    for th in data["themes"]:
        if not isinstance(th, dict) or not isinstance(th.get("items"), list):
            raise SynthesisError("thème mal formé dans la réponse du modèle")
        items = []
        for it in th["items"]:
            if not isinstance(it, dict) or not str(it.get("texte") or "").strip():
                raise SynthesisError("item mal formé dans la réponse du modèle")
            nums = []
            for f in it.get("faits") or []:
                try:
                    n = int(f)
                except (TypeError, ValueError):
                    continue
                if n in facts and n not in nums:
                    nums.append(n)
            items.append(Item(
                title=str(it.get("titre") or "").strip(),
                text=str(it["texte"]).strip(),
                facts=nums,
                sources=sorted({facts[n].source for n in nums}),
            ))
        if items:
            themes.append(Theme(str(th.get("titre") or "").strip() or "Sans titre", items))
    if not themes:
        raise SynthesisError("réponse du modèle sans aucun item")
    return themes


# ── Contrôle : couverture des faits (code, pas modèle) ───────────────────────────────────────

def _words(s: str) -> set[str]:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return set(re.findall(r"[a-z0-9][a-z0-9'’-]{3,}", s))


@dataclass
class Coverage:
    total: int
    kept: int
    lost: list[Fact]
    vocab: float        # part du vocabulaire des résumés retrouvée dans la synthèse (contrôle grossier)
    merged: int         # items issus d'au moins 2 sources


def coverage(themes: list[Theme], facts: dict[int, Fact]) -> Coverage:
    used = {n for th in themes for it in th.items for n in it.facts}
    lost = [facts[n] for n in sorted(facts) if n not in used]
    src_w = _words("\n".join(f.text for f in facts.values()))
    syn_w = _words("\n".join(f"{th.title} {it.title} {it.text}" for th in themes for it in th.items))
    vocab = len(src_w & syn_w) / len(src_w) if src_w else 1.0
    merged = sum(1 for th in themes for it in th.items if len(it.sources) >= 2)
    return Coverage(total=len(facts), kept=len(facts) - len(lost), lost=lost, vocab=vocab, merged=merged)


# ── Rendu (code) ─────────────────────────────────────────────────────────────────────────────

def _esc(v: str) -> str:
    return html_mod.escape(v or "", quote=True)


def stats_line(cov: Coverage, n_items: int) -> str:
    return (f"{cov.kept}/{cov.total} faits repris · {len(cov.lost)} non repris (recopiés en fin d'e-mail) · "
            f"{cov.merged} item(s) fusionné(s) sur {n_items} · {cov.vocab:.0%} du vocabulaire des résumés repris")


def subject(alias_local: str, n_sources: int, today: str) -> str:
    return f"🧩 Synthèse {alias_local}@ — {n_sources} newsletter(s) — {today}"


_WRAP = """<!DOCTYPE html>
<html lang="fr">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title></head>
<body style="margin:0;padding:0;background-color:#eef1f5;font-family:Helvetica,Arial,sans-serif;-webkit-text-size-adjust:100%;">
  <div style="max-width:640px;margin:0 auto;padding:0;">
    <div style="background:#1f3a2e;color:#ffffff;padding:18px 16px;">
      <h1 style="margin:0;font-size:20px;line-height:1.3;">🧩 {title}</h1>
      <p style="margin:8px 0 0;font-size:13px;opacity:.85;">{date} — synthèse de {count} newsletter(s), sans doublons, par sujet</p>
      <p style="margin:6px 0 0;font-size:12px;opacity:.75;">{stats}</p>
    </div>
    <div style="background:#ffffff;padding:8px 16px 16px;">
{body}
    </div>
    <p style="text-align:center;color:#9ca3af;font-size:11px;margin:16px 0 0;">
      Newsletter Summary · synthèse expérimentale, envoyée en plus du résumé habituel
    </p>
  </div>
</body>
</html>"""


def render_html(themes: list[Theme], cov: Coverage, sources: list[Source], title: str, today: str) -> str:
    out = []
    for th in themes:
        out.append(f'<h2 style="font-size:17px;color:#1f3a2e;margin:22px 0 8px;border-bottom:1px solid #e5e7eb;'
                   f'padding-bottom:4px;">{_esc(th.title)}</h2>')
        for it in th.items:
            src = " · ".join(sources[s].label for s in it.sources)
            badge = (' <span style="background:#e6efe0;color:#2d5a1e;font-size:11px;padding:1px 6px;'
                     'border-radius:8px;">fusion</span>') if len(it.sources) >= 2 else ""
            head = f'<strong>{_esc(it.title)}</strong>{badge}<br>' if it.title else ""
            out.append(f'<p style="margin:0 0 4px;font-size:14px;color:#111827;line-height:1.45;">{head}{_esc(it.text)}</p>'
                       f'<p style="margin:0 0 14px;font-size:11px;color:#6b7280;">Sources : {_esc(src) or "—"}</p>')
    if cov.lost:
        out.append(f'<h2 style="font-size:17px;color:#92400e;margin:26px 0 8px;border-bottom:1px solid #fcd34d;'
                   f'padding-bottom:4px;">Non repris par la synthèse ({len(cov.lost)})</h2>'
                   f'<p style="margin:0 0 8px;font-size:12px;color:#6b7280;">Faits des résumés qu\'aucun item ne reprend, '
                   f'recopiés tels quels.</p><ul style="margin:0;padding-left:18px;">')
        for f in cov.lost:
            out.append(f'<li style="font-size:13px;color:#374151;margin:0 0 6px;">{_esc(f.text)} '
                       f'<span style="color:#6b7280;font-size:11px;">— {_esc(sources[f.source].label)}</span></li>')
        out.append("</ul>")
    out.append('<h2 style="font-size:14px;color:#6b7280;margin:26px 0 6px;">Newsletters du lot</h2><ul style="margin:0;padding-left:18px;">')
    for s in sources:
        out.append(f'<li style="font-size:12px;color:#6b7280;">{_esc(s.label)} — {_esc(s.subject or "(sans objet)")}</li>')
    out.append("</ul>")
    return _WRAP.format(title=_esc(title), date=_esc(today), count=len(sources),
                        stats=_esc(stats_line(cov, sum(len(t.items) for t in themes))), body="\n".join(out))


def render_text(themes: list[Theme], cov: Coverage, sources: list[Source], title: str, today: str) -> str:
    lines = [f"{title} — {today}", stats_line(cov, sum(len(t.items) for t in themes)), ""]
    for th in themes:
        lines += ["═" * 40, th.title.upper(), ""]
        for it in th.items:
            src = " · ".join(sources[s].label for s in it.sources)
            lines.append(f"■ {it.title}" if it.title else "■")
            lines += [it.text, f"  Sources : {src or '—'}", ""]
    if cov.lost:
        lines += ["═" * 40, f"NON REPRIS PAR LA SYNTHÈSE ({len(cov.lost)})", ""]
        lines += [f"- {f.text} — {sources[f.source].label}" for f in cov.lost]
        lines.append("")
    lines += ["Newsletters du lot :"] + [f"- {s.label} — {s.subject or '(sans objet)'}" for s in sources]
    return "\n".join(lines)


def render_error(reason: str, sources: list[Source], title: str, today: str) -> tuple[str, str]:
    txt = (f"{title} — {today}\n\n⚠ Synthèse indisponible — {reason}\n\n"
           f"Le résumé habituel des {len(sources)} newsletter(s) a été envoyé normalement ; rien n'est perdu.")
    body = (f'<p style="font-size:14px;color:#92400e;">⚠ Synthèse indisponible — {_esc(reason)}</p>'
            f'<p style="font-size:13px;color:#374151;">Le résumé habituel des {len(sources)} newsletter(s) a été '
            f'envoyé normalement ; rien n\'est perdu.</p>')
    html = _WRAP.format(title=_esc(title), date=_esc(today), count=len(sources), stats="", body=body)
    return txt, html


# ── Appel au modèle et envoi ─────────────────────────────────────────────────────────────────

async def build(sources: list[Source]) -> tuple[list[Theme], Coverage]:
    user, facts = split_facts(sources)
    if not facts:
        raise SynthesisError("aucun fait à synthétiser (résumés vides)")
    content, finish = await deepinfra_client.chat_meta(
        [{"role": "system", "content": SYNTHESIS_PROMPT}, {"role": "user", "content": user}],
        model=settings.DEEPINFRA_MODEL, temperature=0, max_tokens=MAX_TOKENS, timeout=LLM_TIMEOUT_S,
    )
    if finish == "length":
        # Une synthèse coupée perdrait la fin en silence (et son JSON serait de toute façon invalide).
        raise SynthesisError(f"réponse du modèle tronquée (plafond de {MAX_TOKENS} jetons atteint)")
    themes = parse(content, facts)
    return themes, coverage(themes, facts)


async def send(alias_local: str, to, sources: list[Source], today: str) -> str:
    """Construit et envoie la synthèse d'un lot. Renvoie « sent » ou « error-sent » ; lève si même
    l'e-mail d'erreur ne part pas (journalisé par l'appelant)."""
    title = f"Synthèse {alias_local}@"
    gw = comms_client.get_client()
    try:
        themes, cov = await build(sources)
    except Exception as exc:
        reason = str(exc) if isinstance(exc, SynthesisError) else f"erreur interne ({type(exc).__name__})"
        logger.warning("Synthèse %s : %s", alias_local, reason, exc_info=not isinstance(exc, SynthesisError))
        txt, html = render_error(reason, sources, title, today)
        await gw.send_email(to=to, subject=subject(alias_local, len(sources), today) + " — indisponible",
                            body=txt, html=html)
        return "error-sent"
    await gw.send_email(to=to, subject=subject(alias_local, len(sources), today),
                        body=render_text(themes, cov, sources, title, today),
                        html=render_html(themes, cov, sources, title, today))
    logger.info("Synthèse %s envoyée : %s", alias_local, stats_line(cov, sum(len(t.items) for t in themes)))
    return "sent"


# Tâches en cours : la synthèse tourne HORS du run borné du digest (RUN_TIMEOUT_S), pour qu'un appel
# long au modèle ne coupe jamais le traitement des alias suivants. Références gardées (sinon le GC
# peut ramasser une tâche en vol).
_TASKS: set[asyncio.Task] = set()
TASK_TIMEOUT_S = 900


async def _guarded(alias_local: str, to, sources: list[Source], today: str) -> None:
    try:
        await asyncio.wait_for(send(alias_local, to, sources, today), timeout=TASK_TIMEOUT_S)
    except asyncio.TimeoutError:
        logger.error("Synthèse %s abandonnée après %ds (le résumé habituel est parti).", alias_local, TASK_TIMEOUT_S)
    except Exception:
        logger.exception("Synthèse %s : envoi impossible (le résumé habituel est parti).", alias_local)


def schedule(alias_local: str, to, sources: list[Source], today: str) -> asyncio.Task | None:
    """Lance la synthèse en arrière-plan si elle a lieu d'être. Ne lève jamais."""
    if not settings.SYNTHESIS_ENABLED or len(sources) < MIN_SOURCES:
        return None
    task = asyncio.get_running_loop().create_task(_guarded(alias_local, to, sources, today))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return task


async def drain() -> None:
    """Attend les synthèses en cours (checks ; arrêt propre)."""
    while _TASKS:
        await asyncio.gather(*list(_TASKS), return_exceptions=True)
