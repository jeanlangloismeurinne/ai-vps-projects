"""Adaptateur du format des données comptables structurées que range la collecte (M4, lot 4) : le
document brut → les faits que lit la reconstitution (concept → points déposés, chacun avec son unité).
Pur.

Le format (un objet `facts`, par vocabulaire de concepts, chaque concept avec ses séries par unité) vit
ici, comme le veut la charte des modules [C7] ; les vocabulaires lus sont une donnée du référentiel
(`entrees.taxonomies`). C'est la même mise à plat que l'ancien système (`edgar_facts`,
`tools/montrer_socle.py`) : l'unité entre dans chaque point.

Second format (2026-12-24, première société européenne) : le rapport annuel balisé d'UN exercice, en liste
de faits chacun avec ses dimensions (`documentInfo` et `facts`). Il ne dit ni sa date de dépôt ni son
identifiant : la collecte les a notés, l'appelant les donne. Un exercice par document : `reunir` les met
bout à bout, et la reconstitution tranche entre un chiffre et son comparatif retraité comme elle le fait
pour une série du registre américain.
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from typing import Any, Mapping, Sequence


class DonneesIllisibles(ValueError):
    """Le document n'est pas des données structurées lisibles : il se dit, il ne devient pas « aucun fait »."""


# Le format d'un rapport annuel balisé : ce que la reconstitution lit comme « dépôt annuel, exercice entier ».
_ANNUEL = {"form": "20-F", "fp": "FY"}
_AXES_COMMUNS = {"concept", "entity", "period", "unit", "language"}
_MONNAIE = re.compile(r"^iso4217:([A-Z]{3})(?:/(?:xbrli:)?(shares))?$")


def est_un_rapport_balise(brut: Any) -> bool:
    return isinstance(brut, dict) and "documentInfo" in brut and isinstance(brut.get("facts"), dict)


def annuel_balise(contenu: bytes) -> bool:
    """Ce document est-il un rapport annuel balisé (et non la série unique d'un registre) ?"""
    try:
        return est_un_rapport_balise(json.loads(contenu))
    except (ValueError, UnicodeDecodeError):
        return False


def _jour(instant: str, *, fin: bool) -> str:
    """Une date du format : minuit au DÉBUT du jour dit. Une fin de période et un solde se lisent donc la
    veille (« 2026-01-01T00:00:00 » est la clôture du 31 décembre 2025)."""
    d = date.fromisoformat(instant[:10])
    return (d - timedelta(days=1) if fin and "T00:00:00" in instant else d).isoformat()


def bornes(periode: str) -> tuple[str | None, str]:
    """(début ou None pour un solde, fin), fins comprises."""
    if "/" in periode:
        debut, fin = periode.split("/", 1)
        return _jour(debut, fin=False), _jour(fin, fin=True)
    return None, _jour(periode, fin=True)


def unite(brute: str) -> str:
    m = _MONNAIE.match(brute)
    if m:
        return f"{m.group(1)}/shares" if m.group(2) else m.group(1)
    return brute.split(":", 1)[-1]


def _faits_du_rapport(brut: Mapping[str, Any], taxonomies: Sequence[str], publie_le: str, depot: str
                      ) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for f in brut["facts"].values():
        dims = f.get("dimensions") or {}
        tax, _, concept = str(dims.get("concept") or "").partition(":")
        if tax not in taxonomies or "unit" not in dims or set(dims) - _AXES_COMMUNS:
            continue          # un fait ventilé (capitaux propres par composante…) n'est pas un total
        try:
            val = float(f["value"])
            debut, fin = bornes(str(dims["period"]))
        except (KeyError, TypeError, ValueError):
            continue
        point = {"end": fin, "val": val, "unit": unite(str(dims["unit"])), "filed": publie_le, "accn": depot,
                 "fy": int(fin[:4]), **_ANNUEL}
        if debut is not None:
            point["start"] = debut
        if point not in out.setdefault(concept, []):
            out[concept].append(point)
    return out


def reunir(series: Sequence[Mapping[str, list[dict[str, Any]]]]) -> dict[str, list[dict[str, Any]]]:
    """Les faits de plusieurs documents, bout à bout."""
    out: dict[str, list[dict[str, Any]]] = {}
    for s in series:
        for concept, points in s.items():
            out.setdefault(concept, []).extend(points)
    return out


def faits(contenu: bytes, taxonomies: Sequence[str], *, publie_le: str = "", depot: str = ""
          ) -> dict[str, list[dict[str, Any]]]:
    """Les faits d'un document de données structurées. Lève `DonneesIllisibles` si le document n'est pas
    lisible ou ne porte aucun des vocabulaires attendus : un document vide de concepts est un défaut de
    collecte, pas une société muette."""
    try:
        brut = json.loads(contenu)
    except (ValueError, UnicodeDecodeError) as exc:
        raise DonneesIllisibles(f"document non lisible : {exc}") from exc
    if est_un_rapport_balise(brut):
        lus = _faits_du_rapport(brut, taxonomies, publie_le, depot)
        if not lus:
            raise DonneesIllisibles(f"aucun concept des vocabulaires {list(taxonomies)} dans le rapport balisé")
        return lus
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
