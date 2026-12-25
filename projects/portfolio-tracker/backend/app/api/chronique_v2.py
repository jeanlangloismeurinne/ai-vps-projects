"""LA CHRONIQUE d'un émetteur (module `chronique`).

  GET /v2/emetteurs/{emetteur}/chronique     le cours, notre valeur et le consensus, jour après jour (rien d'écrit, rien de payant)

`consigner_le_jour` assemble le relevé du soir ; la tâche planifiée l'appelle, aucune route ne l'expose. Aucune règle ici : tout passe par les `contrat` des modules.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.api.enquete_v2 import page_du_dossier
from app.config import settings
from app.db.database import get_db_session
from app.modules.chronique import contrat as H
from app.modules.etude import contrat as T

router = APIRouter(tags=["chronique-v2"])


async def consigner_le_jour(conn: Any, emetteur: str, *, le: str) -> dict[str, Any]:
    vue = await page_du_dossier(conn, emetteur)
    page = vue.get("page")
    consensus, manque = await T.consensus_du_jour(conn, emetteur, clef_agregateur=settings.FMP_API_KEY or "", le=le)
    comparables = await T.comparables_du_dossier(conn, emetteur) if page else None
    async with conn.transaction():
        return await H.consigner(H.depot_base(conn), emetteur, le=le, page=page, comparables=comparables, sans_page=str(vue.get("attente") or ""), consensus=consensus, sans_consensus=manque)


@router.get("/v2/emetteurs/{emetteur}/chronique")
async def chronique(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return {"emetteur": emetteur, **await H.lire(H.depot_base(conn), emetteur)}
