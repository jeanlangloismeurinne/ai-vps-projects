"""Les cours de change d'une société qui ne compte pas en dollars (lus par la collecte, jamais supposés).

*Ce que ferait un vrai fonds* : une étude de marché en dollars sert aussi pour une société européenne ; l'analyste garde le chiffre publié et le
convertit au cours moyen de la période dont il parle, celui de la banque centrale, écrit à côté.
"""
from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from app.modules.carnet import contrat as CN
from app.modules.recueil import contrat as m2

from .coeur import referentiel


def lire(contenu: bytes, monnaie: str, source: str = "") -> CN.Cours | None:
    """Les cours mensuels d'une pièce (tant d'unités de chaque monnaie pour UNE unité de la monnaie de référence) → ce que vaut une unité de chaque
    monnaie dans celle des comptes. None si la pièce ne porte pas la monnaie des comptes."""
    par_mois: dict[str, dict[str, float]] = {}
    for x in csv.DictReader(io.StringIO(contenu.decode("utf-8", "replace"))):
        try:
            v = float(x["OBS_VALUE"])
            code, reference, mois = x["CURRENCY"], x["CURRENCY_DENOM"], x["TIME_PERIOD"][:7]
        except (KeyError, TypeError, ValueError):
            continue
        if v > 0:
            par_mois.setdefault(mois, {reference: 1.0})[code] = v
    valeurs = {(code, mois): vs[monnaie] / v for mois, vs in par_mois.items() if monnaie in vs for code, v in vs.items() if code != monnaie}
    return CN.Cours(monnaie, valeurs, source) if valeurs else None


async def cours(recueil: Any, emetteurs: Any, outils: Any, *, emetteur: str, monnaie: str, le: str) -> CN.Cours | None:
    r = referentiel()["change"]

    async def dernier() -> Any:
        ds = [d for rep in (await m2.lire_recueil(recueil, emetteur)).reponses for d in rep.documents if d.genre == r["genre"]]
        return max(ds, key=lambda d: d.collecte_le, default=None)
    d = await dernier()
    if d is None or (date.fromisoformat(le) - date.fromisoformat(d.collecte_le[:10])).days > int(r["valable_jours"]):
        await m2.collecter(m2.Demande(genre=r["genre"], emetteur=emetteur), depot=recueil, emetteurs_depot=emetteurs, outils=outils, le=le)
        d = await dernier() or d
    return lire(await m2.lire_contenu(recueil, d.empreinte), monnaie, d.provenance.registre) if d is not None else None
