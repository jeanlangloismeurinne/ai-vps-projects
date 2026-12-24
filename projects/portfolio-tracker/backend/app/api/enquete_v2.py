"""LA SYNTHÈSE DE L'ENQUÊTE d'un émetteur vue de l'écran (M8 étape 5 — `roadmap/V3/M8-recherche-ciblee.md` § 6).

  GET  /v2/emetteurs/{emetteur}/enquete          ce que vous relisez : l'année qui vient, les cinq jugements qui pèsent le plus, les
                                                 exceptions, un sondage de trois autres, les produits à venir
  POST /v2/emetteurs/{emetteur}/enquete/apercu   la même page, vos corrections appliquées, et la page d'avant (rien d'écrit)
  POST /v2/emetteurs/{emetteur}/enquete/cours    relève le dernier cours coté (gratuit), puis la page
  POST /v2/emetteurs/{emetteur}/enquete/accord   votre accord pour la société : corrections rangées, chiffres portés au classeur

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date. Rien de payant ne part d'ici. Une page
qui a changé, une correction impossible : 409, avec la raison.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.db.database import get_db_session
from app.modules.classeur import contrat as CLASSEUR
from app.modules.etude import contrat as T
from app.modules.jugements import contrat as M9
from app.modules.recherche import contrat as M8
from app.modules.recueil import contrat as R

router = APIRouter(tags=["enquete-v2"])


async def _page(conn: Any, emetteur: str, **kw: Any) -> dict:
    vue = await M8.page_de_synthese(M8.depots_de_la_page(conn), await T.classeur_du_dossier(T.monde_en_base(conn), emetteur), le=date.today().isoformat(), **kw)
    if vue.get("page"):
        # M9 : les mêmes chiffres éprouvés ensemble, vos corrections comprises.
        vue["page"]["ensemble"] = M9.eprouver(vue["page"], *await M9.cours_connu(R.depot_base(conn), emetteur, vue["page"]["monnaie"]))
    return vue


@router.get("/v2/emetteurs/{emetteur}/enquete")
async def vue_enquete(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await _page(conn, emetteur)


class Corps(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cle: str
    corrections: list[dict[str, Any]] = []


@router.post("/v2/emetteurs/{emetteur}/enquete/apercu")
async def apercu(emetteur: str, corps: Corps) -> dict:
    async with get_db_session() as conn:
        try:
            return await _page(conn, emetteur, cle=corps.cle, corrections=corps.corrections)
        except M8.accord_refuse() as e:
            raise HTTPException(409, detail=str(e)) from None


@router.post("/v2/emetteurs/{emetteur}/enquete/cours")
async def cours(emetteur: str) -> dict:
    async with get_db_session() as conn:
        async with conn.transaction():
            manque = await T.relever_le_cours(conn, emetteur, le=date.today().isoformat())
        if manque:
            raise HTTPException(409, detail=f"Aucun cours relevé : {manque}")
        return await _page(conn, emetteur)


@router.post("/v2/emetteurs/{emetteur}/enquete/accord")
async def accord(emetteur: str, corps: Corps) -> dict:
    async with get_db_session() as conn:
        try:
            async with conn.transaction():
                n = await M8.donner_accord(M8.depots_de_la_page(conn), await T.classeur_du_dossier(T.monde_en_base(conn), emetteur), cle=corps.cle, corrections=corps.corrections,
                                           auteur=T.UTILISATEUR, le=date.today().isoformat())
        except (M8.accord_refuse(), CLASSEUR.GesteRefuse) as e:
            raise HTTPException(409, detail=str(e)) from None
        return {**await _page(conn, emetteur), "entres": n}
