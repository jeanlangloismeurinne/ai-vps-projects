"""À QUI CETTE SOCIÉTÉ SE COMPARE-T-ELLE ? vue de l'écran (module « Comparables »).

  GET  /v2/emetteurs/{emetteur}/comparables             la liste d'aujourd'hui, chaque société avec sa phrase et son sort, et ce qu'elle dit du métier
  POST /v2/emetteurs/{emetteur}/comparables/releve      relève les noms que la société écrit (≈ 0,005 $, à votre demande)
  POST /v2/emetteurs/{emetteur}/comparables/relecture   votre relecture : retraits et ajouts, chacun avec son motif

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.config import settings
from app.db.database import get_db_session
from app.modules.comparables import contrat as Q
from app.modules.etude import contrat as T
from app.modules.recueil import contrat as R

router = APIRouter(tags=["comparables-v2"])


async def _vue(conn: Any, emetteur: str) -> dict:
    e = await T.comparables_du_dossier(conn, emetteur)
    m, c = Q.metier(e), Q.chute(e)
    return {**e, "roles_dits": Q.ROLES, "metier": asdict(m) if m else None, "chute": asdict(c) if c else None}


@router.get("/v2/emetteurs/{emetteur}/comparables")
async def vue(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await _vue(conn, emetteur)


@router.post("/v2/emetteurs/{emetteur}/comparables/releve")
async def releve(emetteur: str) -> dict:
    if not settings.DEEPINFRA_API_KEY:
        raise HTTPException(409, detail="Aucune clef de modèle : rien de payant ne part.")
    modele = R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=settings.DEEPINFRA_API_KEY)
    async with get_db_session() as conn:
        try:
            await T.relever_les_comparables(conn, emetteur, modele=modele, le=date.today().isoformat())
        except Q.ListeRefusee as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(conn, emetteur)


class Ligne(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: str
    motif: str


class Relecture(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retirer: list[Ligne] = []
    ajouter: list[Ligne] = []


@router.post("/v2/emetteurs/{emetteur}/comparables/relecture")
async def relecture(emetteur: str, corps: Relecture) -> dict:
    async with get_db_session() as conn:
        try:
            await Q.relire(Q.depot_base(conn), emetteur, retirer=[x.model_dump() for x in corps.retirer], ajouter=[x.model_dump() for x in corps.ajouter], auteur=T.UTILISATEUR, le=date.today().isoformat())
        except Q.ListeRefusee as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(conn, emetteur)
