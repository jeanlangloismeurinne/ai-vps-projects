"""Les passages de M9 : chercher les faits oubliés, rejuger les cases qui ne les avaient pas vus (lot 2).

*Ce que ferait un vrai fonds* : le directeur de la recherche pose la pièce sur le bureau de l'analyste concerné, qui refait son chiffre ; la note d'avant reste.

Un passage dure une minute ou deux et coûte environ un centime : il se mène dans sa tâche, sans transaction ouverte (#153) ; son début et sa fin sont notés,
une coupure se voit. Un plafond par société borne la dépense. Un lien est SOLDÉ quand la case a vu le fait, ou quand le fait a été rayé : cela se lit, rien ne
s'efface.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict
from datetime import date
from typing import Any, Awaitable, Callable, Mapping, Protocol, Sequence

from . import contrat as C

LIENS, REJUGER, SCENARIOS, DEBATS = "liens", "rejuger", "scenarios", "debats"
COMMENCE, FAIT, ECHEC = "commence", "fait", "echec"


class PassageRefuse(ValueError):
    """Le passage ne part pas ; le message dit pourquoi."""


class Depot(Protocol):
    async def ajouter(self, x: Mapping[str, Any]) -> int: ...

    async def passages(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._l: list[dict[str, Any]] = []

    async def ajouter(self, x: Mapping[str, Any]) -> int:
        self._l.append({"rang": len(self._l) + 1, **json.loads(json.dumps(dict(x), allow_nan=False))})
        return len(self._l)

    async def passages(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(x) for x in self._l if x["emetteur"] == emetteur]


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ajouter(self, x: Mapping[str, Any]) -> int:
        return await self._c.fetchval(
            "INSERT INTO jugements_passages (emetteur, nature, vu, issue, motif, usd, contenu, commence_a, le) VALUES ($1, $2, $3, $4, $5, $6, $7::text::jsonb, $8, $9) RETURNING rang",
            x["emetteur"], x["nature"], x["vu"], x["issue"], x["motif"], float(x["usd"]), json.dumps(x["contenu"], ensure_ascii=False, allow_nan=False), float(x["commence_a"]), x["le"])

    async def passages(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        ls = await self._c.fetch("SELECT rang, emetteur, nature, vu, issue, motif, usd, contenu::text AS contenu, commence_a, le FROM jugements_passages WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{**dict(x), "contenu": json.loads(x["contenu"])} for x in ls]


def _vu(matiere: Mapping[str, Any]) -> str:
    """Ce qu'une recherche a regardé : les cases, les faits en vigueur, et ce que chaque passage avait sous les yeux."""
    return hashlib.sha256(json.dumps([matiere["cases"], sorted(f["cle"] for f in matiere["faits"]), matiere["vus"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _en_cours(ps: Sequence[Mapping[str, Any]], maintenant: float) -> str:
    """La nature du passage commencé et pas fini ; un début trop vieux est une coupure, pas un travail."""
    if ps and ps[-1]["issue"] == COMMENCE and maintenant - ps[-1]["commence_a"] < 60 * float(C.referentiel()["liens"]["coupure_min"]):
        return str(ps[-1]["nature"])
    return ""


def etat(ps: Sequence[Mapping[str, Any]], matiere: Mapping[str, Any] | None, *, maintenant: float) -> dict[str, Any]:
    """Ce que l'écran montre : les liens de la dernière recherche encore ouverts, si elle est à jour, ce qui tourne, et le dernier échec."""
    faits = {f["cle"]: f for f in matiere["faits"]} if matiere else {}
    groupe = {(tuple(c["ligne"]), c["variable"]): c["groupe"] for c in matiere["cases"]} if matiere else {}
    dernier = next((p for p in reversed(ps) if p["nature"] == LIENS and p["issue"] == FAIT), None)
    ouverts, soldes, ecartes = [], 0, []
    for x in dernier["contenu"] if dernier else ():
        g, f = groupe.get((tuple(x["case"]), x["variable"])), faits.get(x["fait"])
        if f is None or g is None or x["fait"] in set(matiere["vus"].get(g, ())):  # type: ignore[index]
            soldes += 1
            continue
        (ecartes if x.get("ecarte") else ouverts).append({**x, "dit": f["quoi"], "publie": f["publie"], "rang": f["rang"], "phrase": f["phrase"], "adresse": f["adresse"], "rejugeable": g == "societe"})
    fin = next((p for p in reversed(ps) if p["nature"] in (LIENS, REJUGER)), None)
    return {"possible": bool(matiere and matiere["cases"]), "liens": ouverts, "ecartes": ecartes, "soldes": soldes, "le": dernier["le"] if dernier else "", "a_jour": bool(dernier and matiere and dernier["vu"] == _vu(matiere)),
            "en_cours": _en_cours(ps, maintenant), "echec": fin["motif"] if fin and fin["issue"] == ECHEC else "", "usd": round(sum(p["usd"] for p in ps), 4),
            "montres": int(C.referentiel()["liens"]["montres"])}


def aussi(liens: Sequence[Mapping[str, Any]]) -> dict[str, list[tuple[str, str]]]:
    """Fait → les lignes de coût ou de société à rejuger avec lui, comme M8 les attend."""
    out: dict[str, list[tuple[str, str]]] = {}
    for x in liens:
        if x["rejugeable"]:
            out.setdefault(x["fait"], []).append((x["case"][0], x["case"][1]))
    return out


async def mener(depot: Depot, emetteur: str, nature: str, matiere: Mapping[str, Any], travail: Callable[[], Awaitable[tuple[list[Any], float]]], *, le: str,
                horloge: Callable[[], float] = time.time, vu: str = "") -> Mapping[str, Any]:
    """Un passage, noté au début et à la fin. `travail` rend (contenu, dépense). Refusé si un autre tourne ou si le plafond de la société est atteint ; un travail qui
    tombe est noté en échec, avec son motif et ce qu'il a coûté s'il le dit."""
    r = C.referentiel()["liens"]
    ps = await depot.passages(emetteur)
    if _en_cours(ps, horloge()):
        raise PassageRefuse("un passage est déjà en cours sur cette société")
    recent = sum(p["usd"] for p in ps if (date.fromisoformat(le) - date.fromisoformat(p["le"])).days < int(r["plafond_jours"]))
    if recent >= float(r["plafond_usd"]):
        raise PassageRefuse(f"plafond atteint : {recent:.2f} $ en {r['plafond_jours']} jours pour cette société")
    ligne = {"emetteur": emetteur, "nature": nature, "vu": vu or _vu(matiere), "commence_a": horloge(), "le": le}
    await depot.ajouter({**ligne, "issue": COMMENCE, "motif": "", "usd": 0.0, "contenu": []})
    try:
        contenu, usd = await travail()
        fin = {**ligne, "issue": FAIT, "motif": "", "usd": usd, "contenu": contenu}
    except Exception as exc:  # noqa: BLE001 — un travail tombé se note : jamais un silence
        fin = {**ligne, "issue": ECHEC, "motif": f"{type(exc).__name__} : {exc}"[:400], "usd": float(getattr(exc, "usd", 0.0) or 0.0), "contenu": []}
    await depot.ajouter(fin)
    return fin


def _appel(modele: Any, depense: list[float]) -> Any:
    r = C.referentiel()["liens"]

    async def appel(consigne: str, message: str, t: float) -> Any:
        o, d = await modele.completer(modele=r["modele"], consigne=consigne, message=message, temperature=t, max_jetons=int(r["max_jetons"]))
        depense[0] += d.total_usd
        return o
    return appel


def vu_du_scenario(page: Mapping[str, Any], matiere: Mapping[str, Any]) -> str:
    """Ce qu'une recherche de scénarios a regardé : les jugements de la liste et les faits en vigueur ; un chiffre qui bouge se relit sans payer."""
    from .scenarios import postes
    return hashlib.sha256(json.dumps([[j["genre"], *j["ligne"], j["jugement"]] for j in sorted(postes(page).values(), key=lambda j: (j["genre"], *j["ligne"], j["jugement"]))]
                                     + [sorted(f["cle"] for f in matiere["faits"])], ensure_ascii=False).encode()).hexdigest()


async def chercher_les_scenarios(depot: Depot, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    from . import scenarios
    depense = [0.0]

    async def travail() -> tuple[list[Any], float]:
        try:
            return await scenarios.chercher(_appel(modele, depense), page, matiere, raison=raison), depense[0]
        except Exception as exc:
            exc.usd = depense[0]                # type: ignore[attr-defined]
            raise
    return await mener(depot, emetteur, SCENARIOS, matiere, travail, le=le, vu=vu_du_scenario(page, matiere))


async def etat_des_scenarios(ps: Sequence[Mapping[str, Any]], page: Mapping[str, Any], matiere: Mapping[str, Any] | None, refaire: Callable[[list[Any]], Awaitable[list[Any]]], *, maintenant: float) -> dict[str, Any]:
    """Le dernier passage relu : chaque scénario chiffré par M8 sur les estimations d'aujourd'hui. Un fait rayé emporte la cause qu'il était seul à appuyer ; un
    jugement disparu, ou une correction que M8 refuse : le scénario est à refaire, et c'est dit."""
    from . import scenarios
    faits = {f["cle"]: f for f in matiere["faits"]} if matiere else {}
    dernier = next((p for p in reversed(ps) if p["nature"] == SCENARIOS and p["issue"] == FAIT), None)
    vivants = [x for x in (dernier["contenu"] if dernier else ()) if any(f in faits for f in x["faits"])]
    jeux = [(x, scenarios.corrections(x, page)) for x in vivants]
    bons = [(x, cs) for x, cs in jeux if cs]
    pages = await refaire([cs for _, cs in bons]) if bons else []
    ens = C.eprouver(page, None)
    chiffres = [{**scenarios.chiffrer(x, page, p, ens, C.eprouver(p, None)),
                 "faits": [{z: faits[f][z] for z in ("rang", "quoi", "publie", "phrase", "adresse")} for f in x["faits"] if f in faits]} for (x, _), p in zip(bons, pages) if p is not None]
    fin = next((p for p in reversed(ps) if p["nature"] == SCENARIOS), None)
    return {"possible": bool(matiere and scenarios.postes(page) and page["ventes"]["total"]), "scenarios": scenarios.ranger(chiffres), "a_refaire": len(vivants) - len(chiffres), "le": dernier["le"] if dernier else "",
            "a_jour": bool(dernier and matiere and dernier["vu"] == vu_du_scenario(page, matiere)), "en_cours": _en_cours(ps, maintenant), "echec": fin["motif"] if fin and fin["issue"] == ECHEC else ""}


def vu_des_debats(page: Mapping[str, Any], matiere: Mapping[str, Any]) -> str:
    """Les débats choisis et les faits en vigueur : un chiffre qui bouge sans changer les débats se relit sans payer."""
    from .debats import _cle, choisir
    return hashlib.sha256(json.dumps([[_cle(j) for j in choisir(page)], sorted(f["cle"] for f in matiere["faits"])], ensure_ascii=False).encode()).hexdigest()


async def chercher_les_debats(depot: Depot, emetteur: str, page: Mapping[str, Any], matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    from . import debats
    depense = [0.0]

    async def travail() -> tuple[list[Any], float]:
        try:
            return await debats.chercher(_appel(modele, depense), page, matiere, raison=raison), depense[0]
        except Exception as exc:
            exc.usd = depense[0]                # type: ignore[attr-defined]
            raise
    return await mener(depot, emetteur, DEBATS, matiere, travail, le=le, vu=vu_des_debats(page, matiere))


def etat_des_debats(ps: Sequence[Mapping[str, Any]], page: Mapping[str, Any], matiere: Mapping[str, Any] | None, *, maintenant: float) -> dict[str, Any]:
    from . import debats
    if not matiere:
        return {"possible": False}
    dernier = next((p for p in reversed(ps) if p["nature"] == DEBATS and p["issue"] == FAIT), None)
    fin = next((p for p in reversed(ps) if p["nature"] == DEBATS), None)
    these, ds = debats.relire(dernier["contenu"] if dernier else (), page, matiere)
    return {"possible": bool(ds), "these": these, "debats": ds, "le": dernier["le"] if dernier else "", "a_jour": bool(dernier and dernier["vu"] == vu_des_debats(page, matiere)),
            "en_cours": _en_cours(ps, maintenant), "echec": fin["motif"] if fin and fin["issue"] == ECHEC else ""}


async def chercher(depot: Depot, emetteur: str, matiere: Mapping[str, Any], modele: Any, *, raison: str, le: str) -> Mapping[str, Any]:
    from . import liens
    depense = [0.0]

    async def travail() -> tuple[list[Any], float]:
        try:
            trouves = await liens.relier(_appel(modele, depense), matiere, raison=raison)
        except Exception as exc:
            exc.usd = depense[0]                # type: ignore[attr-defined]
            raise
        return [asdict(x) for x in trouves], depense[0]
    return await mener(depot, emetteur, LIENS, matiere, travail, le=le)
