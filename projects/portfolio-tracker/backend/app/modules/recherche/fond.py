"""Le travail de fond de l'enquête : une société dont le classeur est prêt se chiffre sans qu'on le demande, un travail à la fois.

*Ce que ferait un vrai fonds* : l'analyste ne chiffre pas pendant la réunion du matin. Le chef de dossier passe toutes les cinq minutes ; l'enquête
d'une ligne prend un quart d'heure : elle se mène à côté, et le chef en lit l'avancement et la dépense à son passage. Une recherche vaine ne se
recommence pas le lendemain ; un travail deux fois interrompu attend qu'on regarde pourquoi.

L'ordre : chaque ligne vendue, puis les coûts (jugés sur ces ventes), puis les produits à venir. Rien n'entre au classeur par ici.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Awaitable, Callable, Mapping, Protocol, Sequence

from app.modules.chef_de_dossier import contrat as CD
from app.modules.classeur import contrat as m7

from . import coeur, page as P, partage as PA, rangement as R
from .developpement import lignes as en_developpement

VENTES, SOCIETE, DEVELOPPEMENT = "ventes", "societe", "developpement"
COMMENCE, FAIT, ECHEC = "commence", "fait", "echec"


class Depot(Protocol):
    """Le journal des travaux (migration 080) : ajout seul."""

    async def ajouter(self, travail: Mapping[str, Any]) -> int: ...

    async def travaux(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def declarer(self, rangs: Sequence[int]) -> None: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._l: list[dict[str, Any]] = []
        self._d: set[int] = set()

    async def ajouter(self, travail: Mapping[str, Any]) -> int:
        self._l.append({"rang": len(self._l) + 1, **travail})
        return len(self._l)

    async def travaux(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{**x, "declare": x["rang"] in self._d} for x in self._l if x["emetteur"] == emetteur]

    async def declarer(self, rangs: Sequence[int]) -> None:
        if self._d & set(rangs):
            raise ValueError("dépense déjà déclarée")
        self._d |= set(rangs)


class DepotBase:
    CHAMPS = ("emetteur", "nature", "cible", "vu", "issue", "motif", "modeles_usd", "web_usd", "le")

    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ajouter(self, travail: Mapping[str, Any]) -> int:
        return await self._c.fetchval(f"INSERT INTO enquete_travaux ({', '.join(self.CHAMPS)}) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9) RETURNING rang", *(travail[x] for x in self.CHAMPS))

    async def travaux(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(x) for x in await self._c.fetch(f"SELECT t.rang, {', '.join('t.' + x for x in self.CHAMPS)}, d.travail IS NOT NULL AS declare FROM enquete_travaux t "
                                                     "LEFT JOIN enquete_declarations d ON d.travail = t.rang WHERE t.emetteur = $1 ORDER BY t.rang", emetteur)]

    async def declarer(self, rangs: Sequence[int]) -> None:
        for r in rangs:
            await self._c.execute("INSERT INTO enquete_declarations (travail) VALUES ($1)", r)


@dataclass(frozen=True)
class Tache:
    nature: str
    ligne: tuple[str, str]
    nom: str
    vu: str                                          # ce sur quoi elle porterait : une tâche vaine ne se reprend que si cela change

    @property
    def cible(self) -> str:
        return "|".join(self.ligne)


def _perimetre(d: P.Dossier) -> dict[tuple[str, str], m7.Ligne]:
    dans = {tuple(c.ligne) for c in coeur.perimetre(d.k).dans}
    dev = {x.cle for x in en_developpement(d.k)}
    return {x.cle: x for x in P._lignes_de_revenu(d) if x.cle in dans and x.cle not in dev and x.methode.moteurs and d.k.case(x.cle, R.ESTIME, P._annees(d.k)[0].id) is not None}


def manquent(d: P.Dossier) -> tuple[Tache, ...]:
    """Tout ce qui n'est pas chiffré, ou ne l'est plus, dans l'ordre où cela se chiffre."""
    if not P._annees(d.k):
        return ()
    en_vigueur = {e.ligne for e in d.ventes if e.etat == R.EN_VIGUEUR}
    out: list[Tache] = []
    for li, x in _perimetre(d).items():
        g = PA.groupe(d.k, li)
        if li in en_vigueur or g is not None and any(t.ligne in g.parts for t in out):      # un partage chiffre toutes les parts d'un coup
            continue
        if g is None:
            out.append(Tache(VENTES, li, x.nom, R.ventes_vues(d.k, li)))
            continue
        # Une part d'une activité publiée : l'activité d'abord, ses lignes publiées ensuite, puis le partage.
        parent = next((e for e in d.ventes if e.ligne == g.parent), None)
        if g.parent not in en_vigueur:
            out.append(Tache(VENTES, g.parent, PA._nom(d.k, g.parent), R.ventes_vues(d.k, g.parent)))
        out.append(Tache(VENTES, li, f"partage de {PA._nom(d.k, g.parent)}", R._empreinte([[R.ventes_vues(d.k, p) for p in g.parts], g.montant, parent.rang if parent else 0])))
    out.sort(key=lambda t: PA.groupe(d.k, t.ligne) is not None)
    if d.societe is None or d.societe.etat != R.EN_VIGUEUR:
        out.append(Tache(SOCIETE, ("", ""), "coûts et société", R._empreinte([R._vu(d.k), sorted(e.rang for e in d.ventes)])))
    if en_developpement(d.k) and (d.developpement is None or d.developpement.etat != R.EN_VIGUEUR):
        out.append(Tache(DEVELOPPEMENT, ("", ""), "produits à venir", R._vu(d.k, R.DEVELOPPEMENT)))
    return tuple(out)


@dataclass(frozen=True)
class Plan:
    """`suivante` : ce qui se fait maintenant ; None avec `restent` : rien ne peut avancer, `motifs` dit pourquoi."""
    suivante: Tache | None
    restent: tuple[Tache, ...]
    motifs: tuple[str, ...]


def planifier(taches: Sequence[Tache], travaux: Sequence[Mapping[str, Any]], *, le: str) -> Plan:
    r = coeur.referentiel()["fond"]
    recents = [t for t in travaux if (date.fromisoformat(le) - date.fromisoformat(t["le"])).days < int(r["jours"])]
    depense = sum(t["modeles_usd"] + t["web_usd"] for t in recents)
    plafond = float(coeur.referentiel()["perimetre"]["plafond_dollars_par_passage"])
    motifs, suivante = [], None
    for x in taches:
        siens = [t for t in recents if (t["nature"], t["cible"], t["vu"]) == (x.nature, x.cible, x.vu)]
        vains = [t for t in siens if t["issue"] == ECHEC]
        coupes = sum(t["issue"] == COMMENCE for t in siens) - sum(t["issue"] != COMMENCE for t in siens)
        if vains:
            motifs.append(f"{x.nom} : déjà tenté le {vains[-1]['le']}, sans succès — {vains[-1]['motif']}")
        elif coupes >= int(r["interruptions_max"]):
            motifs.append(f"{x.nom} : interrompu {coupes} fois sans rien rendre ; à regarder avant de recommencer")
        elif x.nature == SOCIETE and any(z.nature == VENTES for z in taches) and suivante is not None:
            continue                                    # les coûts se jugent sur des ventes chiffrées
        elif depense >= plafond:
            motifs.append(f"{x.nom} : plafond de {plafond:.2f} $ atteint en {r['jours']} jours")
        elif suivante is None:
            suivante = x
    return Plan(suivante, tuple(taches), tuple(motifs))


# (tâche, dossier, plafond) → (issue, motif, modèles, web) ; range elle-même ce qu'elle a chiffré.
Faire = Callable[[Tache, P.Dossier, float], Awaitable[tuple[str, str, float, float]]]


async def travailler(depot: Depot, ds: P.Depots, vue_classeur: m7.VueClasseur, faire: Faire, *, le: str) -> Mapping[str, Any] | None:
    """UN travail, le prochain ; None s'il n'y a rien à faire. Son début et sa fin sont notés : une coupure se voit."""
    d = await P.ouvrir(ds, vue_classeur, le=le)
    if d is None:
        return None
    em = vue_classeur.emetteur
    passes = await depot.travaux(em)
    x = planifier(manquent(d), passes, le=le).suivante
    if x is None:
        return None
    note = {"emetteur": em, "nature": x.nature, "cible": x.cible, "vu": x.vu, "le": le}
    await depot.ajouter({**note, "issue": COMMENCE, "motif": "", "modeles_usd": 0.0, "web_usd": 0.0})
    r = coeur.referentiel()
    reste = float(r["perimetre"]["plafond_dollars_par_passage"]) - sum(t["modeles_usd"] + t["web_usd"] for t in passes if (date.fromisoformat(le) - date.fromisoformat(t["le"])).days < int(r["fond"]["jours"]))
    try:
        issue, motif, modeles, web = await faire(x, d, min(reste, float(r["fond"]["plafond_d_un_travail"])))
    except Exception as exc:  # noqa: BLE001 — un travail en panne est noté en échec ; il ne se relance pas seul
        issue, motif, modeles, web = ECHEC, f"panne : {type(exc).__name__}: {exc}"[:500], 0.0, 0.0
    fin = {**note, "issue": issue, "motif": motif, "modeles_usd": modeles, "web_usd": web}
    return {"rang": await depot.ajouter(fin), "nom": x.nom, **fin}


def faire_reel(ds: P.Depots, *, emetteur: str, raison_sociale: str, moyens: Any, le: str) -> Faire:
    """Mener vraiment chaque nature de travail, et ranger ce qu'il rend."""
    from . import releve

    async def faire(x: Tache, d: P.Dossier, plafond: float) -> tuple[str, str, float, float]:
        kw = {"emetteur": emetteur, "raison_sociale": raison_sociale, "moyens": moyens, "carnet": ds.carnet, "le": le}
        if x.nature == VENTES and (g := PA.groupe(d.k, x.ligne)) is not None:
            en_vigueur = {e.ligne: e.contenu for e in d.ventes if e.etat == R.EN_VIGUEUR}
            if g.parent not in en_vigueur:
                return ECHEC, "l'activité publiée n'est pas encore estimée", 0.0, 0.0
            try:
                parts, m, w = await PA.partager(d.k, parent=en_vigueur[g.parent], publies=en_vigueur, ligne=x.ligne, plafond_usd=plafond, **kw)
            except R.EstimationRefusee as exc:
                return ECHEC, str(exc), 0.0, 0.0
            await PA.ranger(ds.estimations, parts, emetteur=emetteur, le=le, usd=m + w)
            return FAIT, "", m, w
        if x.nature == VENTES:
            t = await releve.trajectoire(d.k, ligne=x.ligne, colonnes=[c.id for c in P._annees(d.k)], plafond_usd=plafond,
                                         derniere=await R.derniere_estimation(ds.estimations, emetteur, x.ligne), **kw)
            m, w = sum(e.modeles_usd for e in t.annees), sum(e.web_usd for e in t.annees)
            try:
                await R.ranger(ds.estimations, d.k, t, emetteur=emetteur, ligne=x.ligne, le=le)
            except R.EstimationRefusee as exc:
                return ECHEC, str(exc), m, w
            return FAIT, "", m, w
        if x.nature == SOCIETE:
            s = await releve.juger_la_societe(d.k, estimations=d.ventes, derniere=await R.derniers_jugements(ds.hypotheses, emetteur, R.SOCIETE), **kw)
            try:
                await R.ranger_hypotheses(ds.hypotheses, d.k, s, emetteur=emetteur, le=le)
            except R.EstimationRefusee as exc:
                return ECHEC, str(exc), s.usd, 0.0
            return FAIT, "", s.usd, 0.0
        v = await releve.developper(d.k, plafond_usd=plafond, derniere=await R.derniers_jugements(ds.hypotheses, emetteur, R.DEVELOPPEMENT), **kw)
        w = sum(e.web_usd for e in v.pics.values())
        try:
            await R.ranger_developpement(ds.hypotheses, d.k, v, emetteur=emetteur, le=le)
        except R.EstimationRefusee as exc:
            return ECHEC, str(exc), max(0.0, v.usd - w), w
        return FAIT, "", max(0.0, v.usd - w), w
    return faire


# ── Ce que le chef de dossier en lit ────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class VueEnquete:
    plan: Plan
    a_declarer: tuple[tuple[int, CD.Depense], ...] = ()


@dataclass
class EnvoiEnquete:
    """Ce que le pas a déclaré, rangé avec l'état du dossier ; un rejeu dans le même passage ne déclare rien deux fois."""
    declarees: list[int] = field(default_factory=list)


async def vue_au_dossier(depot: Depot, ds: P.Depots, vue_classeur: m7.VueClasseur, *, le: str) -> VueEnquete | None:
    d = await P.ouvrir(ds, vue_classeur, le=le)
    if d is None:
        return None
    ts = await depot.travaux(vue_classeur.emetteur)
    return VueEnquete(planifier(manquent(d), ts, le=le), tuple((t["rang"], CD.Depense(modeles_usd=t["modeles_usd"], web_usd=t["web_usd"])) for t in ts if not t["declare"] and t["modeles_usd"] + t["web_usd"] > 0))


def pas_enquete(nom: str, vue: VueEnquete | None, envoi: EnvoiEnquete, *, apres: tuple[str, ...] = ()) -> CD.Pas:
    """Le pas de l'enquête : il ne travaille pas, il lit où en est le travail de fond et en déclare la dépense. Votre accord n'arrête pas le dossier :
    il se donne sur la page de synthèse, quand vous voulez."""

    def avancer(ctx: Any) -> CD.Resultat:
        if vue is None:
            return CD.Resultat(CD.EN_COURS, motif="enquête : le classeur n'est pas encore établi")
        neuves = [(r, x) for r, x in vue.a_declarer if r not in envoi.declarees]
        envoi.declarees.extend(r for r, _ in neuves)
        depense = CD.Depense(sum(x.modeles_usd for _, x in neuves), sum(x.web_usd for _, x in neuves))
        p = vue.plan
        if p.suivante is not None:
            return CD.Resultat(CD.EN_COURS, depense=depense, motif=f"enquête : {p.suivante.nom} en cours ou à venir ; reste {', '.join(x.nom for x in p.restent)}")
        if p.restent:
            return CD.Resultat(CD.INDISPONIBLE, depense=depense, motif="enquête incomplète : " + " ; ".join(p.motifs))
        return CD.Resultat(CD.FAIT, depense=depense, motif="enquête : ventes, coûts et produits à venir chiffrés ; votre accord se donne sur la synthèse")

    return CD.Pas(nom=nom, module=coeur.C.NOM_DU_MODULE, apres=tuple(apres), executer=avancer, suivre=avancer)
