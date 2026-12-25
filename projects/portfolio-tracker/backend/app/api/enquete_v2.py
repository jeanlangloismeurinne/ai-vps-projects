"""LA SYNTHÈSE DE L'ENQUÊTE d'un émetteur vue de l'écran (M8 étape 5 — `roadmap/V3/M8-recherche-ciblee.md` § 6).

  GET  /v2/emetteurs/{emetteur}/enquete          ce que vous relisez : l'année qui vient, les cinq jugements qui pèsent le plus, les
                                                 exceptions, un sondage de trois autres, les produits à venir
  POST /v2/emetteurs/{emetteur}/enquete/apercu   la même page, vos corrections appliquées, et la page d'avant (rien d'écrit)
  POST /v2/emetteurs/{emetteur}/enquete/cours    relève le dernier cours coté (gratuit), puis la page
  POST /v2/emetteurs/{emetteur}/enquete/eprouver/{liens|rejuger|scenarios|debats}   M9, payant (≈ 0,01 $), en tâche : la page se relit ensuite
  POST /v2/emetteurs/{emetteur}/enquete/accord   votre accord pour la société : corrections rangées, chiffres portés au classeur

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date. Seul `eprouver` dépense. Une page
qui a changé, une correction impossible : 409, avec la raison.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.config import settings
from app.db.database import get_db_session
from app.modules.classeur import contrat as CLASSEUR
from app.modules.etude import contrat as T
from app.modules.jugements import contrat as M9
from app.modules.recherche import contrat as M8
from app.modules.recueil import contrat as R
from app.modules.valorisation import contrat as M10

logger = logging.getLogger(__name__)
router = APIRouter(tags=["enquete-v2"])


async def page_du_dossier(conn: Any, emetteur: str, **kw: Any) -> dict:
    vue = await M8.page_de_synthese(M8.depots_de_la_page(conn), await T.classeur_du_dossier(T.monde_en_base(conn), emetteur), le=date.today().isoformat(), **kw)
    if vue.get("page"):
        # M9 : les mêmes chiffres éprouvés ensemble, vos corrections comprises.
        depots, classeur, passages, le = M8.depots_de_la_page(conn), await T.classeur_du_dossier(T.monde_en_base(conn), emetteur), M9.depot_des_passages(conn), date.today().isoformat()
        matiere = await M8.matiere_a_eprouver(depots, classeur, le=le)
        vue["page"]["oublis"] = await M9.oublis(passages, emetteur, matiere)
        vue["page"]["debats"] = await M9.debats(passages, emetteur, vue["page"], matiere)
        if not kw:                      # un aperçu garde les scénarios de la page qu'il corrige
            vue["page"]["scenarios"] = await M9.scenarios(passages, emetteur, vue["page"], matiere, lambda jeux: M8.pages_corrigees(depots, classeur, jeux, le=le))
        cours_, sans_cours = await M9.cours_connu(R.depot_base(conn), emetteur, vue["page"]["monnaie"])
        comparables = await T.comparables_du_dossier(conn, emetteur)
        vue["page"]["ensemble"] = M9.eprouver(vue["page"], cours_, sans_cours, comparables=comparables)
        await _valeur(vue, {"valeur": cours_.valeur, "le": cours_.le} if cours_ else None, comparables, kw.get("corrections") or [], lambda jeux: M8.pages_corrigees(depots, classeur, jeux, le=le))
    return vue


async def _valeur(vue: dict, cours_: dict | None, comparables: Any, corrections: list, refaire: Any) -> None:
    """M10 : ce que valent ces chiffres. Une objection de M9 que vous n'avez pas tranchée, et chaque scénario, sont la même page corrigée en conséquence."""
    page = vue["page"]
    quoi, jeux = [], []
    for j in (page["ensemble"] or {}).get("jugements", ()):
        if j["nature"] == M9.OBJECTION and j["corrections"]:
            quoi.append({"genre": "objection", "dit": f"l'objection sur {M9.QUESTIONS.get(j['question'], j['question'])}", "cases": [c["ligne"] for c in j["corrections"]]})
            jeux.append(j["corrections"])
    for s in (page.get("scenarios") or {}).get("scenarios", ()):
        if cs := M9.corrections_du_scenario(s, page):
            quoi.append({"genre": "scenario", "dit": s["cause"]})
            jeux.append(cs)
    pages = await refaire([[*corrections, *x] for x in jeux]) if jeux else []
    page["valeur"] = M10.valoriser(page, cours_, comparables, variantes=list(zip(quoi, pages)))
    if vue.get("avant"):
        page["valeur"]["avant"] = M10.valeur_seule(vue["avant"], cours_, comparables)


@router.get("/v2/emetteurs/{emetteur}/enquete")
async def vue_enquete(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await page_du_dossier(conn, emetteur)


class Corps(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cle: str
    corrections: list[dict[str, Any]] = []


@router.post("/v2/emetteurs/{emetteur}/enquete/apercu")
async def apercu(emetteur: str, corps: Corps) -> dict:
    async with get_db_session() as conn:
        try:
            return await page_du_dossier(conn, emetteur, cle=corps.cle, corrections=corps.corrections)
        except M8.accord_refuse() as e:
            raise HTTPException(409, detail=str(e)) from None


@router.post("/v2/emetteurs/{emetteur}/enquete/cours")
async def cours(emetteur: str) -> dict:
    async with get_db_session() as conn:
        async with conn.transaction():
            manque = await T.relever_le_cours(conn, emetteur, le=date.today().isoformat())
        if manque:
            raise HTTPException(409, detail=f"Aucun cours relevé : {manque}")
        return await page_du_dossier(conn, emetteur)


_TACHES: set[asyncio.Task] = set()


async def _eprouver(emetteur: str, nature: str) -> None:
    """Le passage payant, dans sa tâche et sur sa connexion : il dure plus longtemps qu'une page n'attend. Son début, sa fin et son échec sont au journal."""
    async with get_db_session() as conn:
        try:
            await T.eprouver_l_enquete(conn, emetteur, nature, clef_modele=settings.DEEPINFRA_API_KEY, le=date.today().isoformat())
        except M9.passage_refuse() as e:
            logger.info("jugements %s : %s", emetteur, e)
        except Exception:  # noqa: BLE001 — la tâche n'a personne à qui lever
            logger.exception("jugements %s : passage en échec", emetteur)


@router.post("/v2/emetteurs/{emetteur}/enquete/eprouver/{nature}")
async def eprouver(emetteur: str, nature: Literal["liens", "rejuger", "scenarios", "debats"]) -> dict:
    if not settings.DEEPINFRA_API_KEY:
        raise HTTPException(409, detail="Aucune clef de modèle : rien de payant ne part.")
    t = asyncio.create_task(_eprouver(emetteur, nature))
    _TACHES.add(t)
    t.add_done_callback(_TACHES.discard)
    return {"lance": nature}


@router.post("/v2/emetteurs/{emetteur}/enquete/accord")
async def accord(emetteur: str, corps: Corps) -> dict:
    async with get_db_session() as conn:
        try:
            async with conn.transaction():
                n = await M8.donner_accord(M8.depots_de_la_page(conn), await T.classeur_du_dossier(T.monde_en_base(conn), emetteur), cle=corps.cle, corrections=corps.corrections,
                                           auteur=T.UTILISATEUR, le=date.today().isoformat())
        except (M8.accord_refuse(), CLASSEUR.GesteRefuse) as e:
            raise HTTPException(409, detail=str(e)) from None
        return {**await page_du_dossier(conn, emetteur), "entres": n}
