"""LA CARTE DES SOURCES DE PROFIT d'un émetteur vue de l'écran (M6 lot 3c : G7, G10 —
`roadmap/V3/M6-carte-sources-profit.md`).

  GET  /v2/emetteurs/{emetteur}/carte              la carte en vigueur (éléments × marchés, listes et leur
                                                   couverture, non nommés, refus, signaux), sa relecture, les
                                                   débats proposés, l'historique, les validations et celle en
                                                   vigueur ; pour chaque pièce : ses lignes surlignées dans le
                                                   document, sa page, ce que vaut sa source aujourd'hui
  POST /v2/emetteurs/{emetteur}/carte/validation   votre validation de la carte vue (son empreinte) et des
                                                   débats retenus, en un lot (carte, motif, debats)
  POST /v2/emetteurs/{emetteur}/carte/apercu       le tableau après vos corrections en cours (rien d'écrit)
  POST /v2/emetteurs/{emetteur}/carte/chat         lot 5b-1 : une question au chat de la relecture — SEULE route
                                                   payante d'ici, sur votre clic, sous le plafond du référentiel
  POST /v2/emetteurs/{emetteur}/carte/recherche    lot 5b-2 : « il manque X » — votre recherche ciblée, rangée
                                                   (gratuite ici : la tâche de fond la lance, puis relève la carte)
  POST /v2/emetteurs/{emetteur}/carte/releve       M4 rouvert, lot C bis : « relever la carte avec ces documents » du
                                                   courrier — votre demande, rangée (gratuite ici : la tâche de fond
                                                   relève la carte au passage suivant, puis redemande votre validation)

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date
(`extra="forbid"`) : l'auteur est toujours l'utilisateur, la date celle du serveur. La validation passe par le
déclencheur (`valider_carte`) : rangée chez la carte et, si le dossier attend votre relecture, l'acte enregistré,
ensemble ou pas du tout. Rien de payant ne part d'ici, sauf le chat (votre question, plafonnée ; refusée avant
l'appel au modèle si elle ne peut aboutir) et le conseil de découpage, à votre demande. Un geste refusé (carte refaite depuis, débat hors de la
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
from app.modules.comptes import contrat as COMPTES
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
    abandons_axes: list[int] = []          # lot C ter : axes de la validation précédente abandonnés (leur rang)
    abandons_debats: list[int] = []        # lot C ter : débats de la validation précédente abandonnés (leur rang)


async def _vue(monde: Any, emetteur: str) -> dict:
    from app.modules.recueil import contrat as R
    c = await K.lire_connaissance(monde.connaissance, recueil_depot=monde.recueil, emetteurs_depot=monde.emetteurs,
                                  emetteur=emetteur)
    vue = await CARTE.vue_ecran(monde.cartes, emetteur, connaissance=c, connaissance_depot=monde.connaissance,
                                vue_recueil=await R.vue_travaux(monde.recueil, emetteur), recueil_depot=monde.recueil)
    e = await COMPTES.lire_comptes_classes(monde.comptes, emetteur)
    vue["conseil"] = await CARTE.conseil_de_decoupage(monde.cartes, emetteur, None if e is None else e.comptes)
    return vue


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
                                  axes=corps.axes, gestes=corps.gestes, abandons=corps.abandons,
                                  abandons_axes=corps.abandons_axes, abandons_debats=corps.abandons_debats)
        except T.GesteRefuse as e:
            raise HTTPException(status_code=409, detail=str(e))
        except CD.EcritureConcurrente:
            raise HTTPException(status_code=409, detail="Le dossier a avancé pendant votre geste : "
                                                        "rechargez la page et refaites-le.")
        return await _vue(monde, emetteur)


class CorpsChat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str
    question: str
    gestes: list[dict[str, Any]] = []      # vos corrections en cours : le chat voit le tableau que vous voyez
    ligne: list[str] | None = None         # la clé de la ligne interrogée (« Pourquoi ? »), ou rien


def _modele_du_chat() -> Any:
    """Le modèle réel (DeepInfra), le même que celui des lectures de la tâche de fond ; sans clef : None (le chat
    le dit, sans appel)."""
    from app.config import settings
    from app.modules.recueil import contrat as R
    if not settings.DEEPINFRA_API_KEY:
        return None
    return R.modele_reel(R.outils_reels(clef_moteur=settings.EXA_API_KEY or ""), clef_modele=settings.DEEPINFRA_API_KEY)


@router.post("/v2/emetteurs/{emetteur}/carte/chat")
async def chat(emetteur: str, corps: CorpsChat) -> dict:
    """Lot 5b-1 : la réponse vérifiée par le code (citations retrouvées ou non, corrections proposées rejouées sur
    vos corrections en cours), sa dépense et le budget restant. Seule la dépense est rangée."""
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        pieces = (await _vue(monde, emetteur))["pieces"] or {}
        try:
            return await CARTE.demander_au_chat(monde.cartes, emetteur, carte=corps.carte, gestes=corps.gestes,
                                                ligne=corps.ligne, question=corps.question, pieces=pieces,
                                                modele=_modele_du_chat(), le=date.today().isoformat())
        except CARTE.QuestionRefusee as e:
            raise HTTPException(409, str(e)) from None   # refusée avant tout appel au modèle


class CorpsDecoupages(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str


@router.post("/v2/emetteurs/{emetteur}/carte/decoupages")
async def decoupages(emetteur: str, corps: CorpsDecoupages) -> dict:
    """« Faut-il chiffrer cette ligne à part ? » : une lecture des documents d'un an (≈ 0,002 $), rangée ; la vue rend le
    conseil. Aucun geste n'est appliqué."""
    modele = _modele_du_chat()
    if modele is None:
        raise HTTPException(409, "aucune clef de modèle : rien de payant ne part")
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        try:
            await T.relever_les_decoupages(monde, emetteur, carte=corps.carte, modele=modele, le=date.today().isoformat())
        except CARTE.ValidationRefusee as e:
            raise HTTPException(409, str(e)) from None
        return await _vue(monde, emetteur)


class CorpsRecherche(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str
    sujet: str


@router.post("/v2/emetteurs/{emetteur}/carte/recherche")
async def recherche(emetteur: str, corps: CorpsRecherche) -> dict:
    """Lot 5b-2 : « il manque X ». Votre recherche ciblée est rangée (rien n'est cherché ici) ; la tâche de fond la
    lance au passage suivant, et la carte est relevée une fois ses documents lus. Refusée (409, motif nommé) si la
    carte a été refaite, si la carte ou les documents du dossier nomment déjà X, si la collecte l'a déjà cherché,
    ou au-delà du plafond de recherches entre deux validations."""
    from app.modules.recueil import contrat as R
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        if await monde.etude.etude(emetteur) is None:
            raise HTTPException(409, f"{emetteur} n'est pas à l'étude : aucune tâche de fond ne lancerait la recherche")
        try:
            return await CARTE.demander_une_recherche(monde.cartes, emetteur, carte=corps.carte, sujet=corps.sujet,
                                                      connaissance=monde.connaissance,
                                                      vue_recueil=await R.vue_travaux(monde.recueil, emetteur),
                                                      le=date.today().isoformat())
        except CARTE.RechercheRefusee as e:
            raise HTTPException(409, str(e)) from None


class CorpsReleve(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carte: str


@router.post("/v2/emetteurs/{emetteur}/carte/releve")
async def releve(emetteur: str, corps: CorpsReleve) -> dict:
    """M4 rouvert, lot C bis : « relever la carte avec ces documents ». Votre demande nomme les documents arrivés par
    le relevé du courrier depuis la carte vue ; elle est rangée (rien n'est relevé ici) ; la tâche de fond relève la
    carte au passage suivant, hors pause (≈ 0,02 $), puis redemande votre validation. Refusée (409, motif nommé) si
    la carte a été refaite ou s'il n'y a aucun document du courrier à lire."""
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        if await monde.etude.etude(emetteur) is None:
            raise HTTPException(409, f"{emetteur} n'est pas à l'étude : aucune tâche de fond ne relèverait la carte")
        try:
            return await CARTE.demander_releve_courrier(monde.cartes, emetteur, carte=corps.carte,
                                                        recueil_depot=monde.recueil, le=date.today().isoformat())
        except CARTE.ReleveRefuse as e:
            raise HTTPException(409, str(e)) from None
