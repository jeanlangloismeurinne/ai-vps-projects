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

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from .enquete import VENTES

ESTIME = "chiffre_affaires_estime"      # la case du classeur que l'enquête remplit
TABLES = ("enquete_estimations", "enquete_hypotheses")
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
    def __init__(self, table: str = "enquete_estimations") -> None:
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
    def __init__(self, connexion: Any, table: str = "enquete_estimations") -> None:
        if table not in TABLES:
            raise ValueError(f"table inconnue : {table}")
        self._c, self._t = connexion, table

    async def ranger(self, note: Mapping[str, Any]) -> int | None:
        return await self._c.fetchval(
            f"INSERT INTO {self._t} (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb) "
            "ON CONFLICT (emetteur, cle) DO NOTHING RETURNING rang",
            note["emetteur"], note["cle"], note["le"], json.dumps(note["contenu"], ensure_ascii=False, allow_nan=False))

    async def estimations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        ls = await self._c.fetch(f"SELECT rang, emetteur, cle, le, contenu::text AS contenu FROM {self._t} WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{**dict(x), "contenu": json.loads(x["contenu"])} for x in ls]


def _empreinte(x: Any) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def ventes_vues(k: m7.Classeur, ligne: tuple[str, str]) -> str:
    """L'empreinte de ce que l'estimation a vu du classeur : les ventes publiées de la ligne et les années à remplir."""
    pub = {c.id: (c.debut, c.fin) for c in k.colonnes_publiees()}
    return _empreinte([sorted([*pub[x.colonne], x.central] for x in k.cases if tuple(x.ligne) == tuple(ligne) and x.variable == VENTES and x.colonne in pub and x.central is not None),
                       sorted([c.id, c.fin] for c in k.colonnes if c.genre == m7.PROJECTION)])


def _calculs(retenus: Sequence[Any]) -> list[dict[str, Any]]:
    """Chaque calcul retenu, avec ses termes : de quoi le relire, et le refaire si l'un de ses jugements est corrigé."""
    return [{"nom": c.nom, "formule": c.formule, "bas": c.bas, "central": c.central, "haut": c.haut, "lectures": list(c.lectures),
             "termes": [{"id": g.id, "quoi": g.quoi, "bas": g.bas, "central": g.central, "haut": g.haut, "genre": g.genre, "unite": g.unite,
                         "appui": g.origine, "poids": dict(c.poids).get(g.id, 0.0), "faits": list(g.cles)} for g in c.termes]} for c in retenus]


def derniere_de(calculs: Sequence[Mapping[str, Any]], vus: Sequence[str], seuls: Mapping[str, Sequence[float]] | None = None) -> CA.Derniere:
    """Ce qu'une estimation rangée avait retenu, et sous quels faits ; une part jugée face à un autre produit ne vaut pas pour le produit seul (`seuls` : ce
    qu'on avait jugé avant le partage)."""
    ts = {f"{c['nom']}.{t['id']}": t for c in calculs for t in c["termes"] if t["genre"] == CA.JUGEMENT and not str(t.get("appui") or "").startswith("jugée avec")}
    js = {k: (float(t["bas"]), float(t["central"]), float(t["haut"])) for k, t in ts.items()} | {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in (seuls or {}).items()}
    return CA.Derniere(js, frozenset(vus), {k: str(t.get("appui") or "") for k, t in ts.items()})


async def ranger(depot: Depot, k: m7.Classeur, trajectoire: Any, *, emetteur: str, ligne: tuple[str, str], le: str) -> int | None:
    """Range la trajectoire d'une ligne ; None si la même est déjà rangée. Une année sans estimation est nommée, pas inventée."""
    annees, manquent = [], []
    for e in trajectoire.annees:
        if e.trio is None or e.estimation is None:
            manquent.append({"colonne": e.colonne, "motifs": list(e.estimation.motifs if e.estimation else ()) or [e.arret]})
            continue
        annees.append({"colonne": e.colonne, "fin": e.question.fin, "bas": e.trio[0], "central": e.trio[1], "haut": e.trio[2],
                       "deja": {"montant": e.deja[0], "jusqu_au": e.deja[1]} if e.deja else None,
                       "calculs": _calculs(e.estimation.retenus),
                       "signaux": list(e.signaux)})
    if not annees:
        raise EstimationRefusee(f"{' × '.join(x for x in ligne if x)} : aucune année estimée, rien à ranger")
    fond = {"emetteur": emetteur, "ligne": list(ligne), "ventes_vues": ventes_vues(k, ligne), "annees": annees, "manquent": manquent, "signaux": list(trajectoire.signaux),
            "modele": next((list(e.estimation.choix) for e in trajectoire.annees if e.estimation is not None and e.estimation.choix), []),
            "vus": sorted({v for e in trajectoire.annees for v in e.vus}),
            "faits": sorted({f for a in annees for c in a["calculs"] for t in c["termes"] for f in t["faits"]})}
    return await depot.ranger({"emetteur": emetteur, "cle": _empreinte(fond), "le": le, "contenu": {**fond, "usd": trajectoire.usd}})


@dataclass(frozen=True)
class HypothesesRangees:
    """Le dernier jugement d'ensemble d'une société : coûts, impôt, dilution, long terme."""
    rang: int
    emetteur: str
    le: str
    contenu: Mapping[str, Any]
    etat: str = EN_VIGUEUR
    motif: str = ""


SOCIETE, DEVELOPPEMENT = "societe", "developpement"


def _vu(k: m7.Classeur, genre: str = SOCIETE) -> str:
    """L'empreinte de ce que le jugement a vu : les lignes demandées, leurs périodes et leur historique publié ; pour les lignes en
    développement, elles-mêmes et leur statut."""
    from . import developpement, societe
    if genre == DEVELOPPEMENT:
        return _empreinte([[list(x.cle), x.nom, x.statut] for x in developpement.lignes(k)])
    return _empreinte([[list(d.ligne), d.moteur, d.horizon, list(d.periodes), [list(x) for x in d.historique]] for d in societe.demandes(k)]
                      + [[c.id, c.fin] for c in k.colonnes if c.genre == m7.PROJECTION])


async def ranger_hypotheses(depot: Depot, k: m7.Classeur, s: Any, *, emetteur: str, le: str) -> int | None:
    """Range le jugement d'ensemble (`releve.Societe`) ; None si le même est déjà rangé."""
    if not s.jugees:
        raise EstimationRefusee("aucune hypothèse jugée, rien à ranger")
    hs = [{"ligne": list(j.demande.ligne), "nom": j.demande.nom, "variable": v, "appui": j.appui or "sans appui rendu", "voix": j.voix,
           "calculees": list(j.calculees) if v == j.demande.moteur else [],
           "valeurs": [{"colonne": c, "bas": t[0], "central": t[1], "haut": t[2]} for c, t in cs.items()]} for j in s.jugees for v, cs in j.valeurs.items()]
    fond = {"emetteur": emetteur, "genre": SOCIETE, "vu": _vu(k), "hypotheses": hs, "manques": list(s.manques), "faits": sorted(s.cles), "estimations": sorted(s.estimations),
            "ventes_prevues": dict(s.ventes_prevues), "exercices": {c.id: c.fin for c in k.colonnes if c.genre == m7.PROJECTION}}
    return await depot.ranger({"emetteur": emetteur, "cle": _empreinte(fond), "le": le, "contenu": {**fond, "usd": s.usd}})


async def ranger_developpement(depot: Depot, k: m7.Classeur, d: Any, *, emetteur: str, le: str) -> int | None:
    """Range le calendrier, la probabilité et les ventes au pic des lignes en développement (`releve.Developpement`)."""
    from .developpement import PIC
    hs: list[dict[str, Any]] = []
    faits: set[str] = set()
    for c in d.calendriers:
        for v, t in c.valeurs.items():
            hs.append({"ligne": list(c.ligne), "nom": c.nom, "variable": v, "appui": c.appuis.get(v) or "sans appui rendu", "preuve": list(c.preuves.get(v, ())), "calculees": [],
                       "valeurs": [{"colonne": "", "bas": t[0], "central": t[1], "haut": t[2]}]})
        e = d.pics.get(c.ligne)
        if e is not None and e.trio is not None:
            faits |= {f for x in e.estimation.retenus for g in x.termes for f in g.cles}
            hs.append({"ligne": list(c.ligne), "nom": c.nom, "variable": PIC, "appui": f"supposé approuvé, année {e.colonne} : " + " ; ".join(
                f"{x.formule} (" + ", ".join(f"{g.id} {g.central:g}" for g in x.termes) + ")" for x in e.estimation.retenus), "calculees": [], "annee": e.colonne, "calculs": _calculs(e.estimation.retenus), "modele": list(e.estimation.choix), "vus": sorted(e.vus), "seuls": {x: list(v) for x, v in e.estimation.juges.items()},
                "signaux": list(e.signaux),
                "valeurs": [{"colonne": "", "bas": e.trio[0], "central": e.trio[1], "haut": e.trio[2]}]})
    if not hs:
        raise EstimationRefusee("aucune ligne en développement jugée, rien à ranger")
    fond = {"emetteur": emetteur, "genre": DEVELOPPEMENT, "vu": _vu(k, DEVELOPPEMENT), "hypotheses": hs, "manques": list(d.manques), "faits": sorted(faits), "estimations": [], "signaux": list(d.signaux), "documents": d.documents}
    return await depot.ranger({"emetteur": emetteur, "cle": _empreinte(fond), "le": le, "contenu": {**fond, "taux_de_base": d.taux_de_base, "usd": d.usd}})


async def derniere_estimation(depot: Depot, emetteur: str, ligne: tuple[str, str]) -> Mapping[str, Any] | None:
    """Le contenu de la dernière estimation rangée d'une ligne, même périmée : le point de départ de sa révision."""
    ns = [n for n in await depot.estimations(emetteur) if tuple(n["contenu"].get("ligne") or ()) == tuple(ligne)]
    return ns[-1]["contenu"] if ns else None


async def derniers_jugements(depot: Depot, emetteur: str, genre: str) -> Mapping[str, Any] | None:
    ns = [n for n in await depot.estimations(emetteur) if n["contenu"].get("genre", SOCIETE) == genre]
    return ns[-1]["contenu"] if ns else None


async def lire_hypotheses(depot: Depot, carnet: CN.Depot, k: m7.Classeur, emetteur: str, estimations: Sequence[EstimationRangee] = (), genre: str = SOCIETE) -> HypothesesRangees | None:
    """Le dernier jugement et son état : périmé si un fait montré est rayé, si l'historique publié a changé, ou si les ventes ont été estimées de nouveau."""
    ns = [n for n in await depot.estimations(emetteur) if n["contenu"].get("genre", SOCIETE) == genre]      # les premières, sans genre, sont de société
    if not ns:
        return None
    n = ns[-1]
    x = n["contenu"]
    rayes = {r["cle"]: str(r["contenu"].get("motif")) for r in await carnet.notes(emetteur) if r["genre"] == CN.RATURE}
    touches = [rayes[f] for f in x["faits"] if f in rayes]
    motif = (f"un fait montré a été rayé : {touches[0]}" if touches else "l'historique publié ou le classeur a changé" if x["vu"] != _vu(k, genre)
             else "les ventes ont été estimées de nouveau" if genre == SOCIETE and estimations and sorted(e.rang for e in estimations if e.etat == EN_VIGUEUR) != x["estimations"] else "")
    return HypothesesRangees(int(n["rang"]), emetteur, n["le"], x, PERIMEE if motif else EN_VIGUEUR, motif)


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
    from . import partage
    tous = {e.ligne: e for e in out}
    return tuple(replace(e, etat=PERIMEE, motif=m) if e.etat == EN_VIGUEUR and (m := partage.perime(e, tous, k)) else e for e in out)


async def reprendre(depot: Depot, e: "EstimationRangee | HypothesesRangees", *, auteur: str, le: str, estimations: Sequence[int] | None = None) -> int:
    """L'estimation telle que VOUS l'avez corrigée, rangée à la suite, à votre nom ; celle de l'analyste reste."""
    fond = {**e.contenu, "corrige": {"rang": e.rang, "auteur": auteur}, "usd": 0.0, **({} if estimations is None else {"estimations": list(estimations)})}
    rang = await depot.ranger({"emetteur": e.emetteur, "cle": _empreinte(fond), "le": le, "contenu": fond})
    if rang is None:
        raise EstimationRefusee("cette correction est déjà rangée : rechargez la page")
    return rang


def _corrige(x: Mapping[str, Any]) -> str:
    """Vos corrections, dites dans le motif de la saisie : le journal garde ce que vous avez changé, et pourquoi."""
    return "".join(f", corrigée par vous ({c})" for c in x.get("corrections") or ())


def gestes(e: "EstimationRangee | HypothesesRangees") -> list[dict[str, Any]]:
    """Les gestes « saisir » de M7 que votre accord jouerait, une année chacun : à montrer en aperçu (`classeur.apercu`) avant."""
    if e.etat != EN_VIGUEUR:
        raise EstimationRefusee(f"n° {e.rang} périmée : {e.motif}")
    if isinstance(e, HypothesesRangees):
        return [{"genre": m7.SAISIR, "ligne": list(h["ligne"]), "variable": h["variable"], "colonne": v["colonne"], "bas": v["bas"], "central": v["central"], "haut": v["haut"],
                 "motif": f"hypothèses n° {e.rang} de l'enquête, acceptées{_corrige(h)} : {h['appui'][:160]}"} for h in e.contenu["hypotheses"] for v in h["valeurs"]]
    noms = {a["colonne"]: " et ".join(c["nom"].replace("_", " ") for c in a["calculs"]) for a in e.contenu["annees"]}
    return [{"genre": m7.SAISIR, "ligne": list(e.ligne), "variable": ESTIME, "colonne": a["colonne"], "bas": a["bas"], "central": a["central"], "haut": a["haut"],
             "motif": f"estimation n° {e.rang} de l'enquête, acceptée{_corrige(a)} : {noms[a['colonne']]}"} for a in e.contenu["annees"]]


async def accepter(e: "EstimationRangee | HypothesesRangees", *, classeurs: m7.Depot, vue: m7.VueClasseur, classeur: str, auteur: str, le: str) -> tuple[m7.GesteRange, ...]:
    """VOTRE accord : chaque année entre au classeur par le geste de M7. À appeler dans une transaction : un refus de M7 annule tout."""
    if not str(auteur or "").strip() or str(auteur).startswith("systeme"):
        raise EstimationRefusee("accepter une estimation est votre geste : un auteur humain est exigé")
    if vue.rangee is not None:              # la même estimation déjà en place : dit une fois, sans rejouer cinq refus
        retenu, _ = m7.retenir(vue.rangee.classeur, [i.geste for i in m7.gestes_en_vigueur(await m7.journal(classeurs, e.emetteur))])
        a_faire = [g for g in gestes(e) if (c := retenu.case(tuple(g["ligne"]), g["variable"], g["colonne"])) is None or (c.bas, c.central, c.haut) != (g["bas"], g["central"], g["haut"])]
        if not a_faire:
            raise EstimationRefusee(f"n° {e.rang} : déjà au classeur")
    else:
        a_faire = gestes(e)
    return tuple([await m7.ranger_geste(classeurs, vue, classeur=classeur, geste=g, qualification=m7.QUALIFICATIONS[0], auteur=auteur, le=le) for g in a_faire])
