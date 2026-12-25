"""Contrat du module « Jugements » (M9) : LES CHIFFRES DE L'ENQUÊTE ÉPROUVÉS ENSEMBLE.

*Ce que ferait un vrai fonds* : l'analyste a chiffré ligne par ligne ; le directeur de la recherche ne rechiffre pas. Il demande ce
qui relie ces chiffres. Lot 1, l'ARGENT : les flux prévus financent-ils le plan, au central et si les ventes déçoivent ? La
dilution retenue est-elle celle que ce plan demande ?

Ce module n'estime rien une seconde fois et n'écrit rien : il rend des `Jugement`, chacun nommant une case du classeur, ce que M8 y a
mis et ce que le plan implique. L'appliquer est une correction de M8, avec son aperçu, et votre accord.
Les calculs sont purs ; seul le cours daté se lit, au recueil de la collecte (M2). Spécification : `roadmap/V3/M9-jugements.md`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "1.9.0"   # 1.9.0 : la date du fait pour et du fait contre (M11) ; 1.8.0 : un débat dit sa ligne, un scénario se rend en corrections (pour M10) ; 1.7.0 : ce qui décide, la thèse et ses débats ; 1.6.0 : la marge face aux comparables, une vraie chute, l'argent sans emploi ; 1.5.0 : la durée jugée sur ce qui est arrivé aux autres (fin du lot 4) ; 1.4.0 : ce que supposent les chiffres après l'année 5 (lot 4, partie gratuite) ; 1.3.0 : si la thèse est fausse (lot 3) ; 1.2.0 : les faits oubliés (lot 2) ; 1.1.0 : le cours daté, et ce que l'écran montre
NOM_DU_MODULE = "jugements"

Trio = tuple[float, float, float]
CHAMPS_DU_TRIO = ("bas", "central", "haut")
CENTRAL, BAS = "central", "bas"
QUESTIONS = {"argent": "l'argent", "duree": "la durée"}
OBJECTION, CONSTAT = "objection", "constat"      # une objection propose de remplacer une case ; un constat la commente


@dataclass(frozen=True)
class Annee:
    """Une année du plan, telle que l'enquête la rend. `ventes` : bas, central, haut. `couts` : poste → (« part » des ventes ou
    « montant », trio) ; `part_a_courir` : la fraction de l'année après le dernier bilan (1 : l'année entière)."""
    id: str
    fin: str
    ventes: Trio
    couts: Mapping[str, tuple[str, Trio]]
    dilution: Trio | None = None
    part_a_courir: float = 1.0


@dataclass(frozen=True)
class Plan:
    """Ce que M8 et le classeur disent de la société. `fonds_de_roulement` : son dernier niveau publié ; `hors_du_plan` : des ventes
    que ces totaux ne comptent pas (produits à venir), nommées."""
    monnaie: str
    annees: tuple[Annee, ...]
    tresorerie: float | None
    tresorerie_le: str = ""
    fonds_de_roulement: float | None = None
    actions: float | None = None
    hors_du_plan: tuple[str, ...] = ()


@dataclass(frozen=True)
class Cours:
    """Le dernier cours connu et sa date, dans la monnaie des comptes."""
    valeur: float
    le: str


@dataclass(frozen=True)
class Chemin:
    """L'argent année par année dans un scénario : flux, trésorerie en fin d'année, et ce qu'il faudrait lever, réserve comprise."""
    scenario: str
    flux: tuple[float, ...]
    tresorerie: tuple[float, ...]
    besoin: float
    annee_du_besoin: str = ""


@dataclass(frozen=True)
class Jugement:
    """Un jugement nomme une case (ligne, variable, années) ; `vu` : ce que M8 y a mis ; `propose` : ce que le plan implique (None : un
    constat) ; `mecanisme` : une phrase ; `changerait` : ce qui ferait changer d'avis."""
    question: str
    nature: str
    ligne: tuple[str, str]
    variable: str
    annees: tuple[str, ...]
    sens: str
    mecanisme: str
    vu: Mapping[str, Trio] = field(default_factory=dict)
    propose: Mapping[str, Trio] | None = None
    condition: str = ""
    changerait: str = ""
    nom: str = ""
    avec: tuple["Jugement", ...] = ()         # les autres cases de la même objection : elles se corrigent ensemble, ou pas


@dataclass(frozen=True)
class Argent:
    chemins: tuple[Chemin, ...]
    jugements: tuple[Jugement, ...]
    manques: tuple[str, ...]                 # ce qui empêche de conclure, nommé
    version_contrat: str = VERSION_CONTRAT


@lru_cache(maxsize=1)
def _texte_du_referentiel() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    return json.loads(_texte_du_referentiel())


def argent(plan: Plan, cours: Cours | None = None) -> Argent:
    """Les flux du plan, au central et si les ventes sont au bas ; ce qu'il faudrait lever ; la dilution que cela demande. Sans
    trésorerie, sans coûts ou sans cours, ce qui ne peut pas se dire est nommé."""
    from . import argent as A
    return A.argent(plan, cours)


def plan_depuis(brut: Mapping[str, Any]) -> Plan:
    """Le plan rendu par M8 (`recherche.contrat.plan_chiffre`), en objet de ce module."""
    return Plan(brut["monnaie"], tuple(Annee(a["id"], a["fin"], tuple(a["ventes"]), {k: (u, tuple(t)) for k, (u, t) in a["couts"].items()},
                                             tuple(a["dilution"]) if a["dilution"] else None, float(a["part_a_courir"])) for a in brut["annees"]),
                brut["tresorerie"], brut["tresorerie_le"], brut["fonds_de_roulement"], brut["actions"], tuple(brut["hors_du_plan"]))


def eprouver(page: Mapping[str, Any], cours: Cours | None, sans_cours: str = "", comparables: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    """Ce que l'écran montre sous la synthèse de M8 (sa `page`, vos corrections comprises) : les deux chemins, les jugements, et pour une objection
    les corrections de M8 qu'elle propose, prêtes pour l'aperçu. `comparables` : la liste du module « Comparables ». None tant que le plan n'est pas chiffré."""
    plan = page.get("plan")
    if not plan:
        return None
    from app.modules.comparables import contrat as Q

    from .duree import duree
    from .noir import noir
    a = argent(plan_depuis(plan), cours)
    apres, tus = duree(plan, comparables)
    js = []
    for j in (*a.jugements, *apres):
        d = {k: getattr(j, k) for k in ("question", "nature", "variable", "sens", "mecanisme", "condition", "changerait", "nom")}
        js.append({**d, "ligne": list(j.ligne), "annees": list(j.annees), "vu": {k: list(v) for k, v in j.vu.items()}, "propose": {k: list(v) for k, v in j.propose.items()} if j.propose else None,
                   "avec": [{"ligne": list(x.ligne), "nom": x.nom, "vu": {k: list(v) for k, v in x.vu.items()}, "propose": {k: list(v) for k, v in (x.propose or {}).items()}} for x in j.avec],
                   "corrections": [{"genre": "societe", "rang": plan["rang"], "ligne": list(x.ligne), "jugement": x.variable, "annees": [k] if k else [], "bas": v[0], "central": v[1], "haut": v[2],
                                    "motif": f"M9, {QUESTIONS.get(j.question, j.question)} : {j.mecanisme}"[:600]} for x in (j, *j.avec) for k, v in (x.propose or {}).items()]})
    return {"version_contrat": VERSION_CONTRAT, "annees": [{"id": x["id"], "fin": x["fin"]} for x in plan["annees"]], "tresorerie": plan["tresorerie"], "tresorerie_le": plan["tresorerie_le"],
            "chemins": [{"scenario": c.scenario, "flux": list(c.flux), "tresorerie": list(c.tresorerie), "besoin": c.besoin, "annee_du_besoin": c.annee_du_besoin} for c in a.chemins],
            "jugements": js, "noir": noir(plan_depuis(plan), plan, Q.chute(comparables) if comparables else None, page.get("developpement")), "manques": [f"{m} ({sans_cours})" if sans_cours and "cours" in m else m for m in a.manques] + tus, "cours": {"valeur": cours.valeur, "le": cours.le} if cours else None}


async def relier(appel: Any, matiere: Mapping[str, Any], *, raison: str) -> list[Any]:
    """Les faits importants jamais montrés à la case qu'ils touchent (`liens.Lien`), depuis ce que M8 rend (`recherche.contrat.matiere_a_eprouver`). Payant."""
    from . import liens
    return await liens.relier(appel, matiere, raison=raison)


def depot_des_passages(connexion: Any = None) -> Any:
    """Le journal des passages (table `jugements_passages`, migration 081) ; en mémoire sans connexion."""
    from . import passages
    return passages.DepotBase(connexion) if connexion is not None else passages.DepotMemoire()


async def oublis(depot: Any, emetteur: str, matiere: Mapping[str, Any] | None) -> dict[str, Any]:
    """Les faits jamais montrés à la case qu'ils touchent, encore ouverts, et où en est la recherche. Rien de payant."""
    import time

    from . import passages
    return passages.etat(await depot.passages(emetteur), matiere, maintenant=time.time())


async def chercher_les_oublis(depot: Any, emetteur: str, matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    """La recherche, notée au journal ; ≈ 0,01 $. Hors de toute transaction."""
    from . import passages
    return await passages.chercher(depot, emetteur, matiere, modele, raison=raison, le=le)


async def chercher_les_scenarios(depot: Any, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    """Si la thèse est fausse : les causes possibles et les jugements de M8 (sa `page`) que chacune touche ; notées au journal, ≈ 0,01 $. Hors transaction."""
    from . import passages
    return await passages.chercher_les_scenarios(depot, emetteur, page, matiere, modele, raison=raison, le=le)


async def scenarios(depot: Any, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any] | None, refaire: Any) -> dict[str, Any]:
    """Les scénarios du dernier passage, chiffrés sur les estimations D'AUJOURD'HUI. `refaire(jeux de corrections)` : M8 rend une page par jeu, ou None."""
    import time

    from . import passages
    return await passages.etat_des_scenarios(await depot.passages(emetteur), page, matiere, refaire, maintenant=time.time())


async def chercher_les_debats(depot: Any, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    """La thèse en une phrase, et pour chaque débat choisi par le code le fait pour et le fait contre ; notés au journal, ≈ 0,01 $. Hors transaction."""
    from . import passages
    return await passages.chercher_les_debats(depot, emetteur, page, matiere, modele, raison=raison, le=le)


async def debats(depot: Any, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any] | None) -> dict[str, Any]:
    """Ce qui décide, avec nos chiffres d'aujourd'hui. Rien de payant."""
    import time

    from . import passages
    return passages.etat_des_debats(await depot.passages(emetteur), page, matiere, maintenant=time.time())


def corrections_du_scenario(scenario: Mapping[str, Any], page: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """Un scénario montré, en corrections de M8 : pour qui veut dire ce que la société vaudrait alors (M10). None si un jugement touché n'existe plus."""
    from . import scenarios as S
    return S.corrections(scenario, page)


async def rejuger(depot: Any, emetteur: str, matiere: Mapping[str, Any], faire: Any, *, le: str) -> Mapping[str, Any]:
    """Les cases de coût et de société rejugées avec les faits qu'elles n'avaient pas vus. `faire(aussi)` : M8 refait et range, rend (contenu, dépense)."""
    from . import passages
    ouverts = (await oublis(depot, emetteur, matiere))["liens"]
    aussi = passages.aussi(ouverts)
    if not aussi:
        raise passages.PassageRefuse("aucune case de coût ou de société à rejuger")

    async def travail() -> Any:
        return await faire(aussi)
    return await passages.mener(depot, emetteur, passages.REJUGER, matiere, travail, le=le)


def passage_refuse() -> type[Exception]:
    from . import passages
    return passages.PassageRefuse


async def cours_connu(recueil_depot: Any, emetteur: str, monnaie: str) -> tuple[Cours | None, str]:
    """Le dernier cours relevé par la collecte et sa date, dans la monnaie des comptes ; ou rien, et pourquoi."""
    from . import bourse
    return await bourse.connu(recueil_depot, emetteur, monnaie)


async def relever_le_cours(emetteur: str, *, recueil: Any, emetteurs: Any, outils: Any, le: str) -> str:
    """Demande le cours du jour à la collecte (gratuit). Rend vide, ou ce qui a manqué."""
    from . import bourse
    return await bourse.relever(emetteur, recueil=recueil, emetteurs=emetteurs, outils=outils, le=le)


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "Annee", "Plan", "Cours", "Chemin", "Jugement", "Argent", "argent", "plan_depuis", "referentiel", "eprouver", "cours_connu", "relever_le_cours", "relier", "depot_des_passages", "oublis", "chercher_les_oublis", "chercher_les_debats", "debats", "chercher_les_scenarios", "scenarios", "rejuger", "passage_refuse")
