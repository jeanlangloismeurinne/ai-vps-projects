"""LES FILTRES D'UN ÉMETTEUR vus de l'écran (M5 F10 : `roadmap/archive/V3-M5-filtres.md`).

  GET  /v2/emetteurs/{emetteur}/filtres         la version des filtres qui fait foi (les cinq filtres, leur
                                                niveau, leur mesure, leurs motifs, leurs pièces), l'historique
                                                des versions classées, vos gestes et celui en vigueur
  POST /v2/emetteurs/{emetteur}/filtres/geste   votre geste : continuer ou arrêter le dossier (geste, motif)

Aucune règle ici : tout passe par le `contrat` du module. Le corps n'accepte NI auteur NI date
(`extra="forbid"`) : l'auteur est toujours l'utilisateur, la date celle du serveur. Le geste est rangé avec
la version des filtres que vous avez vue ; rien de payant ne part d'ici. Un geste refusé (geste inconnu,
motif trop court, aucun filtre établi) est un 409 qui dit pourquoi.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.db.database import get_db_session
from app.modules.etude import contrat as T   # l'auteur des gestes de l'écran (`UTILISATEUR`, réexporté)
from app.modules.filtres import contrat as FILTRES

router = APIRouter(tags=["filtres-v2"])


class CorpsGeste(BaseModel):
    model_config = ConfigDict(extra="forbid")
    geste: str
    motif: str


@router.get("/v2/emetteurs/{emetteur}/filtres")
async def vue_filtres(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await FILTRES.vue_ecran(FILTRES.depot_base(conn), emetteur)


@router.post("/v2/emetteurs/{emetteur}/filtres/geste")
async def poser_geste(emetteur: str, corps: CorpsGeste) -> dict:
    async with get_db_session() as conn:
        depot = FILTRES.depot_base(conn)
        try:
            async with conn.transaction():
                await FILTRES.enregistrer_geste(depot, emetteur, geste=corps.geste, auteur=T.UTILISATEUR,
                                                motif=corps.motif, le=date.today().isoformat())
        except FILTRES.GesteRefuse as e:
            raise HTTPException(status_code=409, detail=str(e))
        return await FILTRES.vue_ecran(depot, emetteur)
