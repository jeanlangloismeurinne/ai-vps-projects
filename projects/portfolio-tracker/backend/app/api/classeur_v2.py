"""LE CLASSEUR d'un émetteur vu de l'écran (M7 lot 3 : H8, H10, H12 — `roadmap/V3/M7-modele-entreprise.md`).

  GET  /v2/emetteurs/{emetteur}/classeur              le classeur retenu (établi + vos gestes rejoués), ce qui
                                                      l'attend, le journal de vos gestes avec leur sort, les
                                                      méthodes et variables du référentiel
  POST /v2/emetteurs/{emetteur}/classeur/apercu       le classeur après vos gestes en cours (rien d'écrit)
  POST /v2/emetteurs/{emetteur}/classeur/gestes       un de vos gestes, qualifié, rangé s'il s'applique
  POST /v2/emetteurs/{emetteur}/classeur/annulation   l'annulation motivée d'un de vos gestes (rien n'est effacé)

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date
(`extra="forbid"`) : l'auteur est toujours l'utilisateur, la date celle du serveur. Rien de payant : le classeur ne
coûte rien. Un geste refusé (classeur refait depuis, motif trop court, sans effet, en conflit) est un 409 qui dit
pourquoi. Ces gestes typés sont ceux que le futur pilotage en langage naturel appellera de la même façon.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.db.database import get_db_session
from app.modules.classeur import contrat as CLASSEUR
from app.modules.etude import contrat as T

router = APIRouter(tags=["classeur-v2"])


async def _vue(monde: Any, emetteur: str) -> dict:
    return await CLASSEUR.vue_ecran(monde.classeurs, await T.classeur_du_dossier(monde, emetteur))


@router.get("/v2/emetteurs/{emetteur}/classeur")
async def vue_classeur(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await _vue(T.monde_en_base(conn), emetteur)


class CorpsApercu(BaseModel):
    model_config = ConfigDict(extra="forbid")
    classeur: str
    gestes: list[dict[str, Any]] = []


@router.post("/v2/emetteurs/{emetteur}/classeur/apercu")
async def apercu(emetteur: str, corps: CorpsApercu) -> dict:
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        try:
            return await CLASSEUR.apercu(monde.classeurs, await T.classeur_du_dossier(monde, emetteur),
                                         classeur=corps.classeur, gestes=corps.gestes)
        except CLASSEUR.GesteRefuse as e:
            raise HTTPException(409, detail=str(e)) from None


class CorpsGeste(BaseModel):
    model_config = ConfigDict(extra="forbid")
    classeur: str
    geste: dict[str, Any]
    qualification: str


@router.post("/v2/emetteurs/{emetteur}/classeur/gestes")
async def geste(emetteur: str, corps: CorpsGeste) -> dict:
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        try:
            async with conn.transaction():
                await CLASSEUR.ranger_geste(monde.classeurs, await T.classeur_du_dossier(monde, emetteur),
                                            classeur=corps.classeur, geste=corps.geste,
                                            qualification=corps.qualification, auteur=T.UTILISATEUR,
                                            le=date.today().isoformat())
        except CLASSEUR.GesteRefuse as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(monde, emetteur)


class CorpsAnnulation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rang: int
    motif: str


@router.post("/v2/emetteurs/{emetteur}/classeur/annulation")
async def annulation(emetteur: str, corps: CorpsAnnulation) -> dict:
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        try:
            async with conn.transaction():
                await CLASSEUR.annuler_geste(monde.classeurs, emetteur, rang=corps.rang, motif=corps.motif,
                                             auteur=T.UTILISATEUR, le=date.today().isoformat())
        except CLASSEUR.GesteRefuse as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(monde, emetteur)
