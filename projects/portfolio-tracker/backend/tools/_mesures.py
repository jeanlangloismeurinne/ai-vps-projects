"""Ce que partagent les outils de mesure de l'enquête (M8) : le dernier classeur rangé, et la transaction qu'on annule."""
from __future__ import annotations

from typing import Any

from app.modules.classeur import contrat as K


class _Annule(Exception):
    """Levée exprès : l'outil a lu et calculé, rien ne se range."""


async def _classeur(conn: Any, emetteur: str) -> tuple[K.Classeur, int]:
    rs = await K.classeurs_ranges(K.depot_base(conn), emetteur)
    if not rs:
        raise SystemExit(f"{emetteur} : aucun classeur rangé")
    return rs[-1].classeur, rs[-1].rang
