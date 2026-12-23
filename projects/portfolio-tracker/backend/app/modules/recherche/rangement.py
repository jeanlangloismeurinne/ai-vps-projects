"""Ranger une estimation, dire si elle vaut encore, la porter au classeur sur votre accord.

*Ce que ferait un vrai fonds* : l'estimation de l'analyste est classée avec son calcul et ses sources ; quand une source tombe ou que la
société publie, elle est à refaire, et cela se voit ; elle n'entre dans le modèle qu'une fois acceptée par le gérant.

Trois états, calculés à la lecture : `en_vigueur` ; `perimee` (un fait employé a été rayé, les ventes publiées ou les années du
classeur ont changé, la ligne a disparu). Entrer au classeur = des gestes « saisir » de M7, un par année, que M7 rejoue et peut refuser.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from typing import Any, Mapping, Protocol, Sequence

from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from .enquete import VENTES

ESTIME = "chiffre_affaires_estime"      # la case du classeur que l'enquête remplit
EN_VIGUEUR, PERIMEE = "en_vigueur", "perimee"


class EstimationRefusee(ValueError):
    """L'estimation ne se range pas, ou ne peut pas entrer au classeur ; le message dit pourquoi."""


@dataclass(frozen=True)
class EstimationRangee:
    rang: int
    emetteur: str
    ligne: tuple[str, str]
    le: str
    contenu: Mapping[str, Any]
    etat: str = EN_VIGUEUR
    motif: str = ""


class Depot(Protocol):
    """Le rangement des estimations (table `enquete_estimations`, migration 078) : ajout seul ; la même deux fois rend None."""

    async def ranger(self, note: Mapping[str, Any]) -> int | None: ...

    async def estimations(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._l: list[dict[str, Any]] = []

    async def ranger(self, note: Mapping[str, Any]) -> int | None:
        n = json.loads(json.dumps(dict(note), allow_nan=False))
        if any((x["emetteur"], x["cle"]) == (n["emetteur"], n["cle"]) for x in self._l):
            return None
        self._l.append({"rang": len(self._l) + 1, **n})
        return len(self._l)

    async def estimations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(x) for x in self._l if x["emetteur"] == emetteur]


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger(self, note: Mapping[str, Any]) -> int | None:
        return await self._c.fetchval(
            "INSERT INTO enquete_estimations (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb) "
            "ON CONFLICT (emetteur, cle) DO NOTHING RETURNING rang",
            note["emetteur"], note["cle"], note["le"], json.dumps(note["contenu"], ensure_ascii=False, allow_nan=False))

    async def estimations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        ls = await self._c.fetch("SELECT rang, emetteur, cle, le, contenu::text AS contenu FROM enquete_estimations WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{**dict(x), "contenu": json.loads(x["contenu"])} for x in ls]


def _empreinte(x: Any) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def ventes_vues(k: m7.Classeur, ligne: tuple[str, str]) -> str:
    """L'empreinte de ce que l'estimation a vu du classeur : les ventes publiées de la ligne et les années à remplir."""
    pub = {c.id: (c.debut, c.fin) for c in k.colonnes_publiees()}
    return _empreinte([sorted([*pub[x.colonne], x.central] for x in k.cases if tuple(x.ligne) == tuple(ligne) and x.variable == VENTES and x.colonne in pub and x.central is not None),
                       sorted([c.id, c.fin] for c in k.colonnes if c.genre == m7.PROJECTION)])


async def ranger(depot: Depot, k: m7.Classeur, trajectoire: Any, *, emetteur: str, ligne: tuple[str, str], le: str) -> int | None:
    """Range la trajectoire d'une ligne ; None si la même est déjà rangée. Une année sans estimation est nommée, pas inventée."""
    annees, manquent = [], []
    for e in trajectoire.annees:
        if e.trio is None or e.estimation is None:
            manquent.append({"colonne": e.colonne, "motifs": list(e.estimation.motifs if e.estimation else ()) or [e.arret]})
            continue
        annees.append({"colonne": e.colonne, "fin": e.question.fin, "bas": e.trio[0], "central": e.trio[1], "haut": e.trio[2],
                       "deja": {"montant": e.deja[0], "jusqu_au": e.deja[1]} if e.deja else None,
                       "calculs": [{"nom": c.nom, "formule": c.formule, "bas": c.bas, "central": c.central, "haut": c.haut, "lectures": list(c.lectures),
                                    "termes": [{"id": g.id, "quoi": g.quoi, "bas": g.bas, "central": g.central, "haut": g.haut, "genre": g.genre, "unite": g.unite,
                                                "appui": g.origine, "poids": dict(c.poids).get(g.id, 0.0), "faits": list(g.cles)} for g in c.termes]} for c in e.estimation.retenus],
                       "signaux": list(e.signaux)})
    if not annees:
        raise EstimationRefusee(f"{' × '.join(x for x in ligne if x)} : aucune année estimée, rien à ranger")
    fond = {"emetteur": emetteur, "ligne": list(ligne), "ventes_vues": ventes_vues(k, ligne), "annees": annees, "manquent": manquent, "signaux": list(trajectoire.signaux),
            "faits": sorted({f for a in annees for c in a["calculs"] for t in c["termes"] for f in t["faits"]})}
    return await depot.ranger({"emetteur": emetteur, "cle": _empreinte(fond), "le": le, "contenu": {**fond, "usd": trajectoire.usd}})


def _perime(x: Mapping[str, Any], k: m7.Classeur, rayes: Mapping[str, str]) -> str:
    ligne = tuple(x["ligne"])
    if k.ligne(ligne) is None:
        return "la ligne n'est plus au classeur"
    touches = [rayes[f] for f in x["faits"] if f in rayes]
    if touches:
        return f"un fait employé a été rayé : {touches[0]}"
    if ventes_vues(k, ligne) != x["ventes_vues"]:
        return "la société a publié ou le classeur a changé d'années : l'estimation est à refaire"
    return ""


async def lire(depot: Depot, carnet: CN.Depot, k: m7.Classeur, emetteur: str) -> tuple[EstimationRangee, ...]:
    """La dernière estimation de chaque ligne, avec son état ; une ligne dont la dernière est périmée ne remonte pas l'avant-dernière."""
    rayes = {n["cle"]: str(n["contenu"].get("motif")) for n in await carnet.notes(emetteur) if n["genre"] == CN.RATURE}
    derniere: dict[tuple[str, str], EstimationRangee] = {}
    for n in await depot.estimations(emetteur):
        x = n["contenu"]
        ligne = (str(x["ligne"][0]), str(x["ligne"][1]))
        derniere[ligne] = EstimationRangee(int(n["rang"]), emetteur, ligne, n["le"], x)
    out = []
    for e in derniere.values():
        motif = _perime(e.contenu, k, rayes)
        out.append(replace(e, etat=PERIMEE if motif else EN_VIGUEUR, motif=motif))
    return tuple(out)


def gestes(e: EstimationRangee) -> list[dict[str, Any]]:
    """Les gestes « saisir » de M7 que votre accord jouerait, une année chacun : à montrer en aperçu (`classeur.apercu`) avant."""
    if e.etat != EN_VIGUEUR:
        raise EstimationRefusee(f"l'estimation n° {e.rang} est périmée : {e.motif}")
    noms = {a["colonne"]: " et ".join(c["nom"].replace("_", " ") for c in a["calculs"]) for a in e.contenu["annees"]}
    return [{"genre": m7.SAISIR, "ligne": list(e.ligne), "variable": ESTIME, "colonne": a["colonne"], "bas": a["bas"], "central": a["central"], "haut": a["haut"],
             "motif": f"estimation n° {e.rang} de l'enquête, acceptée : {noms[a['colonne']]}"} for a in e.contenu["annees"]]


async def accepter(e: EstimationRangee, *, classeurs: m7.Depot, vue: m7.VueClasseur, classeur: str, auteur: str, le: str) -> tuple[m7.GesteRange, ...]:
    """VOTRE accord : chaque année entre au classeur par le geste de M7. À appeler dans une transaction : un refus de M7 annule tout."""
    if not str(auteur or "").strip() or str(auteur).startswith("systeme"):
        raise EstimationRefusee("accepter une estimation est votre geste : un auteur humain est exigé")
    if vue.rangee is not None:              # la même estimation déjà en place : dit une fois, sans rejouer cinq refus
        retenu, _ = m7.retenir(vue.rangee.classeur, [i.geste for i in m7.gestes_en_vigueur(await m7.journal(classeurs, e.emetteur))])
        a_faire = [g for g in gestes(e) if (c := retenu.case(e.ligne, ESTIME, g["colonne"])) is None or (c.bas, c.central, c.haut) != (g["bas"], g["central"], g["haut"])]
        if not a_faire:
            raise EstimationRefusee(f"l'estimation n° {e.rang} est déjà au classeur")
    else:
        a_faire = gestes(e)
    return tuple([await m7.ranger_geste(classeurs, vue, classeur=classeur, geste=g, qualification=m7.QUALIFICATIONS[0], auteur=auteur, le=le) for g in a_faire])
