"""LA CARTE DES SOURCES DE PROFIT d'un émetteur vue de l'écran (M6 lot 3c : G7, G10 —
`roadmap/V3/M6-carte-sources-profit.md`).

  GET  /v2/emetteurs/{emetteur}/carte              la carte en vigueur (éléments × marchés, listes et leur
                                                   couverture, non nommés, refus, signaux), sa relecture, les
                                                   débats proposés, l'historique, les validations et celle en
                                                   vigueur ; pour chaque pièce : ses lignes surlignées dans le
                                                   document, sa page, ce que vaut sa source aujourd'hui
  POST /v2/emetteurs/{emetteur}/carte/validation   votre validation de la carte vue (son empreinte) et des
                                                   débats retenus, en un lot (carte, motif, debats)

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date
(`extra="forbid"`) : l'auteur est toujours l'utilisateur, la date celle du serveur. La validation passe par le
déclencheur (`valider_carte`) : rangée chez la carte et, si le dossier attend votre relecture, l'acte enregistré,
ensemble ou pas du tout. Rien de payant ne part d'ici. Un geste refusé (carte refaite depuis, débat hors de la
carte, motif trop court, société pas à l'étude) est un 409 qui dit pourquoi.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.db.database import get_db_session
from app.modules.carte import contrat as CARTE
from app.modules.chef_de_dossier import contrat as CD
from app.modules.connaissance import contrat as K
from app.modules.etude import contrat as T

router = APIRouter(tags=["carte-v2"])


class CorpsValidation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str
    motif: str
    debats: list[dict[str, Any]]
    axes: list[dict[str, Any]] = []
    gestes: list[dict[str, Any]] = []      # lot 5a : vos corrections au tableau, qualifiées
    abandons: list[int] = []               # lot 5a : corrections précédentes abandonnées (leur rang)


async def _vue(monde: Any, emetteur: str) -> dict:
    c = await K.lire_connaissance(monde.connaissance, recueil_depot=monde.recueil, emetteurs_depot=monde.emetteurs,
                                  emetteur=emetteur)
    return await CARTE.vue_ecran(monde.cartes, emetteur, connaissance=c, connaissance_depot=monde.connaissance)


@router.get("/v2/emetteurs/{emetteur}/carte")
async def vue_carte(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await _vue(T.monde_en_base(conn), emetteur)


class CorpsApercu(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str
    gestes: list[dict[str, Any]] = []


@router.post("/v2/emetteurs/{emetteur}/carte/apercu")
async def apercu(emetteur: str, corps: CorpsApercu) -> dict:
    """Lot 5a : le tableau après vos corrections en cours, rejouées par le serveur. Rien d'écrit."""
    async with get_db_session() as conn:
        try:
            return await CARTE.apercu(T.monde_en_base(conn).cartes, emetteur, carte=corps.carte, gestes=corps.gestes)
        except CARTE.ValidationRefusee as e:
            raise HTTPException(409, detail=str(e)) from None   # aperçu : la carte refaite depuis


@router.post("/v2/emetteurs/{emetteur}/carte/validation")
async def valider(emetteur: str, corps: CorpsValidation) -> dict:
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        try:
            await T.valider_carte(monde, emetteur, carte=corps.carte, auteur=T.UTILISATEUR, motif=corps.motif,
                                  le=date.today().isoformat(), debats=corps.debats,
                                  axes=corps.axes, gestes=corps.gestes, abandons=corps.abandons)
        except T.GesteRefuse as e:
            raise HTTPException(status_code=409, detail=str(e))
        except CD.EcritureConcurrente:
            raise HTTPException(status_code=409, detail="Le dossier a avancé pendant votre geste : "
                                                        "rechargez la page et refaites-le.")
        return await _vue(monde, emetteur)
