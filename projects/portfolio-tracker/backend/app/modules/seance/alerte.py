"""Vous prévenir de ce que la surveillance a constaté : quoi envoyer, une seule fois, et comment le dire (pur ; l'envoi est à l'appelant). Voir `contrat.py`."""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from . import contrat as C

LIGNES_MAX, SIGNES_MAX = 10, 420


def documents_lus(constats: Sequence[Mapping[str, Any]]) -> set[str]:
    return {c["document"] for c in constats if c["genre"] == "lecture"}


def a_envoyer(constats: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Ce qui vous revient et ne vous a pas été dit : revues d'abord. Un document que l'outil a lu en entier ne s'annonce pas, seulement ce qu'il apporte."""
    dits = {r for c in constats if c["genre"] == "envoi" for r in c["constats"]}
    lus, vus = {c["constat"] for c in constats if c["genre"] == "lu"}, documents_lus(constats)
    xs = [c for c in constats if c["niveau"] in (C.A_LIRE, C.REVUE) and c["genre"] != "vous" and c["rang"] not in dits | lus and not (c["genre"] == "depot" and c["cle"] in vus)]
    return sorted(xs, key=lambda c: (c["niveau"] != C.REVUE, c["genre"] != "lu_dans", c["rang"]))


def _sur(x: Any) -> str:
    """Le texte d'un document ne commande rien à la messagerie."""
    t = " ".join(str(x).split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return t if len(t) <= SIGNES_MAX else t[:SIGNES_MAX - 1] + "…"


def message(xs: Sequence[Mapping[str, Any]], *, raison_sociale: str, decision: Mapping[str, Any], pannes: Sequence[str], adresse: str) -> str:
    revue = any(c["niveau"] == C.REVUE for c in xs)
    out = [f"{'🔴' if revue else '📄'} *{_sur(raison_sociale)} — {'décision à revoir' if revue else 'à lire'}*", f"Votre décision : {C.DECISIONS[decision['decision']].lower()}, le {decision['le']}."]
    for c in xs[:LIGNES_MAX]:
        lien = f" (<{str(c['adresse']).replace('|', '%7C').replace('>', '%3E')}|document>)" if str(c.get("adresse") or "").startswith("https://") else ""
        out.append(f"• {'*Revue* : ' if c['niveau'] == C.REVUE else ''}{_sur(c['dit'])}{lien}" + (f"\n   « {_sur(c['phrase'])} »" if c.get("phrase") else ""))
    if len(xs) > LIGNES_MAX:
        out.append(f"… et {len(xs) - LIGNES_MAX} autre(s) constat(s) sur la page.")
    out += [f"⚠️ {_sur(p)}" for p in pannes]
    return "\n".join([*out, f"<{adresse}|Ouvrir le mémo>"])


async def prevenir(depot: C.Depot, emetteur: str, poster: Any, *, raison_sociale: str, adresse: str, le: str) -> int:
    """Un message par société et par soir, seulement s'il y a du neuf. Un envoi manqué ne s'inscrit pas : il repart le lendemain. Rend le nombre de constats annoncés."""
    ds = await depot.decisions(emetteur)
    if not ds or ds[-1]["decision"] not in C.SUIVIES:
        return 0
    cs = await depot.constats(ds[-1]["rang"])
    xs = a_envoyer(cs)
    passages = [c for c in cs if c["genre"] == "passage"]
    pannes = passages[-1]["pannes"] if passages else []
    # Une panne qui commence se dit, même un soir sans nouvelle : une surveillance muette ressemble à une société sans histoire.
    neuves = [p for p in pannes if p not in (passages[-2]["pannes"] if len(passages) > 1 else [])] if not any(c["genre"] == "envoi" and c["le"] == le for c in cs) else []
    if not xs and not neuves:
        return 0
    if not await poster(message(xs, raison_sociale=raison_sociale, decision=ds[-1], pannes=neuves, adresse=adresse)):
        return 0
    await depot.constater(ds[-1]["rang"], f"envoi:{le}:{max((c['rang'] for c in cs), default=0)}", {"genre": "envoi", "niveau": C.DIT, "constats": [c["rang"] for c in xs], "dit": f"{len(xs)} constat(s) envoyé(s) sur Slack", "le": le})
    return len(xs)
