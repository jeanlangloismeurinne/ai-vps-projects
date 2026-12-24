"""Le dernier cours connu d'une société : lu dans la pièce rangée par la collecte, daté, dans la monnaie des comptes (ou rien, et pourquoi)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from app.modules.recueil import contrat as m2

from . import contrat as C


def lire(contenu: bytes, monnaie: str) -> tuple[C.Cours | None, str]:
    try:
        x = json.loads(contenu)["chart"]["result"][0]["meta"]
        valeur, le, sienne = float(x["regularMarketPrice"]), datetime.fromtimestamp(int(x["regularMarketTime"]), timezone.utc).date().isoformat(), str(x["currency"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None, "le cours rangé est illisible"
    sous = C.referentiel()["cours"]["sous_unites"].get(sienne)
    if sous:
        sienne, valeur = sous[0], valeur * float(sous[1])
    if sienne != (monnaie or "USD"):
        return None, f"le titre cote en {sienne}, les comptes sont en {monnaie or 'USD'} : cours non rapproché"
    return (C.Cours(valeur, le), "") if valeur > 0 else (None, "cours nul")


async def connu(recueil: Any, emetteur: str, monnaie: str) -> tuple[C.Cours | None, str]:
    genre = C.referentiel()["cours"]["genre"]
    ds = [d for rep in (await m2.lire_recueil(recueil, emetteur)).reponses for d in rep.documents if d.genre == genre]
    if not ds:
        return None, "aucun cours relevé"
    lus = [lire(await m2.lire_contenu(recueil, d.empreinte), monnaie) for d in ds[-3:]]      # le même contenu peut être cité par plusieurs relevés
    bons = [x for x in lus if x[0] is not None]
    return max(bons, key=lambda z: z[0].le) if bons else lus[-1]


async def relever(emetteur: str, *, recueil: Any, emetteurs: Any, outils: Any, le: str) -> str:
    rep = await m2.collecter(m2.Demande(genre=C.referentiel()["cours"]["genre"], emetteur=emetteur), depot=recueil, emetteurs_depot=emetteurs, outils=outils, le=le)
    return "" if rep.documents else rep.indisponibilite.detail
