"""Adaptateur du format des données comptables structurées que range la collecte (M4, lot 4) : le
document brut → les faits que lit la reconstitution (concept → points déposés, chacun avec son unité).
Pur.

Le format (un objet `facts`, par vocabulaire de concepts, chaque concept avec ses séries par unité) vit
ici, comme le veut la charte des modules [C7] ; les vocabulaires lus sont une donnée du référentiel
(`entrees.taxonomies`). C'est la même mise à plat que l'ancien système (`edgar_facts`,
`tools/montrer_socle.py`) : l'unité entre dans chaque point.
"""
from __future__ import annotations

import json
from typing import Any, Sequence


class DonneesIllisibles(ValueError):
    """Le document n'est pas des données structurées lisibles : il se dit, il ne devient pas « aucun fait »."""


def faits(contenu: bytes, taxonomies: Sequence[str]) -> dict[str, list[dict[str, Any]]]:
    """Les faits d'un document de données structurées. Lève `DonneesIllisibles` si le document n'est pas
    lisible ou ne porte aucun des vocabulaires attendus : un document vide de concepts est un défaut de
    collecte, pas une société muette."""
    try:
        brut = json.loads(contenu)
    except (ValueError, UnicodeDecodeError) as exc:
        raise DonneesIllisibles(f"document non lisible : {exc}") from exc
    vocabulaires = (brut.get("facts") or {}) if isinstance(brut, dict) else {}
    out: dict[str, list[dict[str, Any]]] = {}
    for tax in taxonomies:
        for concept, corps in (vocabulaires.get(tax) or {}).items():
            points = [{**p, "unit": unite} for unite, serie in ((corps or {}).get("units") or {}).items()
                      for p in serie or []]
            out.setdefault(concept, []).extend(points)
    if not out:
        raise DonneesIllisibles(f"aucun concept des vocabulaires {list(taxonomies)} dans le document")
    return out
