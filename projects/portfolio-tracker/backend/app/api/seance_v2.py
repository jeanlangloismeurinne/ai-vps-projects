"""LA SÉANCE d'un émetteur vue de l'écran (M11 — `roadmap/V3/M11-memo-decision.md`).

  GET  /v2/emetteurs/{emetteur}/seance            le mémo d'aujourd'hui, les signes proposés, votre décision en vigueur et son suivi
  POST /v2/emetteurs/{emetteur}/seance/examiner   ce que donnerait cette signature (rien d'écrit)
  POST /v2/emetteurs/{emetteur}/seance/decision   votre signature, au procès-verbal, avec la photo du mémo lu
  POST /v2/emetteurs/{emetteur}/seance/reponse    votre lecture d'un signe ou d'un constat
  POST /v2/emetteurs/{emetteur}/seance/veille     le passage du jour, tout de suite (gratuit)
  GET  /v2/seances                                toutes vos décisions en vigueur, celles à revoir d'abord

Aucune règle ici : tout passe par les `contrat` des modules. Le corps n'accepte NI auteur NI date. Ces appels ne dépensent rien ; seule la lecture du soir (`lire_les_documents`, tâche planifiée) appelle un modèle. Une signature impossible : 409, avec toutes ses raisons.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from app.api.enquete_v2 import page_du_dossier
from app.config import settings
from app.db.database import get_db_session
from app.modules.etude import contrat as T
from app.modules.filtres import contrat as F
from app.modules.recherche import contrat as M8
from app.modules.recueil import contrat as R
from app.modules.seance import contrat as S
from app.notifications.envoi import poster

router = APIRouter(tags=["seance-v2"])
SITE = "https://portfolio.jlmvpscode.duckdns.org"


async def _publies(conn: Any, emetteur: str) -> tuple[Any, list[dict[str, Any]]]:
    vue = await T.classeur_du_dossier(T.monde_en_base(conn), emetteur)
    # Les trimestres publiés en texte comptent aussi : sans eux, une société européenne ne se surveillerait qu'une fois l'an.
    return vue, S.publies(await M8.classeur_complete(M8.depots_de_la_page(conn).carnet, vue.rangee.classeur, emetteur, le=date.today().isoformat()) if vue.rangee else None)


async def _memo(conn: Any, emetteur: str) -> tuple[dict | None, str]:
    """Le mémo, ou pourquoi il n'y en a pas encore."""
    lu = await page_du_dossier(conn, emetteur)
    if not lu.get("page"):
        return None, lu.get("attente") or lu.get("erreur") or "l'enquête n'a encore rien rendu"
    version = await F.lire_filtres_classes(F.depot_base(conn), emetteur)
    etat = (await T.vue_ecran(T.monde_en_base(conn), emetteur))["etat"]["arret"]
    fini = etat is None or etat["motif"] == "parcours_termine"
    return S.memo(lu["page"], raison_sociale=await T.raison_sociale_du_dossier(conn, emetteur), publies_=(await _publies(conn, emetteur))[1],
                  filtres=[{"libelle": f.libelle, "niveau": f.niveau, "motifs": list(f.motifs)} for f in version.filtres.filtres] if version else [],
                  arret="" if fini else etat.get("libelle") or etat.get("detail") or etat["motif"].replace("_", " ")), ""


async def _vue(conn: Any, emetteur: str) -> dict:
    memo, attente = await _memo(conn, emetteur)
    return {"emetteur": emetteur, "attente": attente, "memo": memo, "propose": S.points_proposes(memo) if memo else [], "suivi": await S.lire(S.depot_base(conn), emetteur, le=date.today().isoformat()),
            "regles": S.referentiel(), "decisions_dites": S.DECISIONS, "sortes_dites": S.SORTES, "lectures_dites": S.LECTURES}


@router.get("/v2/emetteurs/{emetteur}/seance")
async def vue(emetteur: str) -> dict:
    async with get_db_session() as conn:
        return await _vue(conn, emetteur)


class Saisie(BaseModel):
    model_config = ConfigDict(extra="forbid")
    empreinte: str
    decision: str = ""
    conviction: str = ""
    motif: str = ""
    marge_exigee: float | None = None
    motif_marge: str = ""
    revue_le: str = ""
    conditions: list[str] = []
    reponses: list[dict[str, str]] = []
    points: list[dict[str, Any]] = []


async def _exiger(conn: Any, emetteur: str) -> dict:
    memo, attente = await _memo(conn, emetteur)
    if memo is None:
        raise HTTPException(409, detail=f"Pas encore de mémo : {attente}")
    return memo


@router.post("/v2/emetteurs/{emetteur}/seance/examiner")
async def examiner(emetteur: str, corps: Saisie) -> dict:
    async with get_db_session() as conn:
        ds = await S.depot_base(conn).decisions(emetteur)
        return S.examiner(await _exiger(conn, emetteur), corps.model_dump(), ds[-1] if ds else None, le=date.today().isoformat())


@router.post("/v2/emetteurs/{emetteur}/seance/decision")
async def decision(emetteur: str, corps: Saisie) -> dict:
    async with get_db_session() as conn:
        try:
            async with conn.transaction():
                await S.decider(S.depot_base(conn), emetteur, await _exiger(conn, emetteur), corps.model_dump(), auteur=T.UTILISATEUR, le=date.today().isoformat())
        except S.DecisionRefusee as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(conn, emetteur)


class Reponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    point: int = 0
    constat: int = 0
    reponse: str
    motif: str = ""


@router.post("/v2/emetteurs/{emetteur}/seance/reponse")
async def reponse(emetteur: str, corps: Reponse) -> dict:
    async with get_db_session() as conn:
        try:
            await S.repondre(S.depot_base(conn), emetteur, **corps.model_dump(), auteur=T.UTILISATEUR, le=date.today().isoformat())
        except S.DecisionRefusee as e:
            raise HTTPException(409, detail=str(e)) from None
        return await _vue(conn, emetteur)


async def veiller(conn: Any, emetteur: str, *, le: str) -> list[dict]:
    """Le passage du jour d'une société décidée : cours connu, chiffres publiés, notre valeur d'aujourd'hui, dépôts listés. Aucune dépense."""
    depot = S.depot_base(conn)
    ds = await depot.decisions(emetteur)
    if not ds or ds[-1]["decision"] not in S.SUIVIES:
        return []
    page = (await page_du_dossier(conn, emetteur)).get("page")
    classeur, publies = await _publies(conn, emetteur)
    matiere = await M8.matiere_a_eprouver(M8.depots_de_la_page(conn), classeur, le=le)
    etat: dict[str, Any] = {"publies": publies, "depots": await T.depots_du_dossier(conn, emetteur, depuis=ds[-1]["le"]),
                            "faits_valides": [f["rang"] for f in matiere["faits"]] if matiere else None}
    if page:
        etat |= {"cours": page["valeur"].get("cours") or (page["ensemble"] or {}).get("cours"), "valeur": page["valeur"].get("central"), "rangs": page["accord"]}
    async with conn.transaction():
        return await S.veiller(depot, emetteur, etat, le=le)


async def lire_les_documents(conn: Any, emetteur: str, *, le: str) -> list[dict]:
    """La lecture du soir : les documents neufs, par un modèle, sous le plafond du référentiel. Sans transaction ouverte. Sans clef, rien ne part et les documents vous restent à lire."""
    if not settings.DEEPINFRA_API_KEY:
        return []
    r, modele = S.referentiel()["lecture"], R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=settings.DEEPINFRA_API_KEY)

    async def appel(consigne: str, message: str, temperature: float) -> tuple[Any, float]:
        try:
            o, d = await modele.completer(modele=r["modele"], consigne=consigne, message=message, temperature=temperature, max_jetons=int(r["max_jetons"]))
        except Exception as exc:  # noqa: BLE001 — un appel en échec est payé et ne rend rien ; toute autre erreur remonte
            if getattr(exc, "depense", None) is None:
                raise
            return None, exc.depense.total_usd
        return o, d.total_usd
    return await S.lire_les_documents(S.depot_base(conn), emetteur, ouvrir=lambda depot: T.ouvrir_un_depot(conn, emetteur, depot), avant=lambda depot: T.rapport_precedent(conn, emetteur, depot), appel=appel,
                                      raison_sociale=await T.raison_sociale_du_dossier(conn, emetteur), le=le)


async def prevenir(conn: Any, emetteur: str, *, le: str) -> int:
    return await S.prevenir(S.depot_base(conn), emetteur, poster, raison_sociale=await T.raison_sociale_du_dossier(conn, emetteur), adresse=f"{SITE}/v2/emetteurs/{emetteur}/memo", le=le)


@router.post("/v2/emetteurs/{emetteur}/seance/veille")
async def veille(emetteur: str) -> dict:
    async with get_db_session() as conn:
        await veiller(conn, emetteur, le=date.today().isoformat())
        return await _vue(conn, emetteur)


@router.get("/v2/seances")
async def seances() -> dict:
    async with get_db_session() as conn:
        depot, le, out = S.depot_base(conn), date.today().isoformat(), []
        for e in await depot.emetteurs():
            s = await S.lire(depot, e, le=le)
            out.append({"emetteur": e, "etat": s["etat"], "revues": [c["dit"] for c in s["revues"]], "a_lire": len(s["a_lire"]),
                        **{k: s["decision"][k] for k in ("decision", "conviction", "le", "revue_le", "prix_max")}})
        return {"seances": sorted(out, key=lambda x: (x["etat"] != "a_revoir", x["emetteur"])), "decisions_dites": S.DECISIONS}
