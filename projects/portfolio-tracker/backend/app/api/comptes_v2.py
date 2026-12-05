"""LES COMPTES D'UN ÉMETTEUR vus de l'écran (M4 C11 : `roadmap/archive/V3-M4-comptes-segments.md`).

  GET  /v2/emetteurs/{emetteur}/comptes           la version des comptes qui fait foi (cases et leur état,
                                                  bouclages, reclassements, titres de participation,
                                                  ventilation, périmètre, manques, demandes), les ratios
                                                  recalculés, l'historique des versions, les corrections
  POST /v2/emetteurs/{emetteur}/comptes/famille   corrige la famille de comptes (famille, motif)

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date
(`extra="forbid"`) : l'auteur est toujours l'utilisateur, la date celle du serveur. La correction
rétablit les comptes depuis ce que la collecte a déjà rangé (gratuit) : rien de payant ne part d'ici.
Une correction refusée (famille inconnue, motif trop court) est un 409 qui dit pourquoi.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.db.database import get_db_session
from app.modules.comptes import contrat as COMPTES
from app.modules.etude import contrat as T   # l'auteur des gestes de l'écran (`UTILISATEUR`, réexporté)
from app.modules.recueil import contrat as R

router = APIRouter(tags=["comptes-v2"])


class CorpsFamille(BaseModel):
    model_config = ConfigDict(extra="forbid")
    famille: str
    motif: str


@router.get("/v2/emetteurs/{emetteur}/comptes")
async def vue_comptes(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await COMPTES.vue_ecran(COMPTES.depot_base(conn), emetteur)


@router.post("/v2/emetteurs/{emetteur}/comptes/famille")
async def corriger_famille(emetteur: str, corps: CorpsFamille) -> dict:
    async with get_db_session() as conn:
        depot = COMPTES.depot_base(conn)
        try:
            async with conn.transaction():
                await COMPTES.corriger_famille(depot, R.depot_base(conn), emetteur, famille=corps.famille,
                                               auteur=T.UTILISATEUR, motif=corps.motif,
                                               le=date.today().isoformat())
        except COMPTES.CorrectionRefusee as e:
            raise HTTPException(status_code=409, detail=str(e))
        return await COMPTES.vue_ecran(depot, emetteur)
