"""LA CHRONIQUE d'un émetteur : jour après jour, son cours, notre valeur avec les chiffres qui l'ont donnée, et le consensus des analystes.

*Ce que ferait un vrai fonds* : il garde chaque soir la valorisation du jour et l'état des prévisions du marché. Le jour où le cours s'envole, il sait dire ce qui a bougé depuis la décision : le marché, nos chiffres, ou ni l'un ni l'autre.
Le consensus d'hier et notre valeur d'hier ne se rachètent pas : ce qui n'est pas gardé le jour même est perdu.

Ajout seul, un relevé par genre et par jour. Ce qui est volumineux (nos chiffres, la réponse du fournisseur) est une PIÈCE rangée une fois et désignée par son empreinte : des chiffres inchangés ne se recopient pas.
Un relevé manqué ne s'invente pas : il est rendu à l'appelant, et le trou se voit à la lecture. Sans modèle, sans réseau, sans dépense : tout est donné par l'appelant."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Protocol, Sequence

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "chronique"

COURS, VALEUR, CONSENSUS = "cours", "valeur", "consensus"
GENRES = (COURS, VALEUR, CONSENSUS)

# Ce que la valorisation lit d'une page de synthèse, et rien d'autre : de quoi refaire la valeur du jour, au chiffre près, des mois plus tard.
_DE_LA_PAGE = ("monnaie", "signe", "plan", "ventes", "tous", "developpement")
# Ce que la valeur du jour dit d'elle-même ; ses détails se recalculent depuis la pièce.
_DE_LA_VALEUR = ("bas", "central", "haut", "taux", "cours", "suppose", "rendement_au_cours", "croissance_finale", "marge_du_metier", "version_contrat")


class Depot(Protocol):
    async def ranger_piece(self, empreinte: str, contenu: Any) -> None: ...
    async def ranger(self, emetteur: str, genre: str, le: str, contenu: Mapping[str, Any]) -> bool: ...
    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...
    async def piece(self, empreinte: str) -> Any: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._pieces: dict[str, str] = {}
        self._releves: dict[tuple[str, str, str], str] = {}

    async def ranger_piece(self, empreinte: str, contenu: Any) -> None:
        self._pieces.setdefault(empreinte, json.dumps(contenu))

    async def ranger(self, emetteur: str, genre: str, le: str, contenu: Mapping[str, Any]) -> bool:
        neuf = (emetteur, genre, le) not in self._releves
        self._releves.setdefault((emetteur, genre, le), json.dumps(contenu))
        return neuf

    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"genre": g, "le": le, **json.loads(c)} for (e, g, le), c in sorted(self._releves.items(), key=lambda x: (x[0][2], x[0][1])) if e == emetteur]

    async def piece(self, empreinte: str) -> Any:
        return json.loads(self._pieces[empreinte]) if empreinte in self._pieces else None


class DepotBase:
    """Tables `chronique_pieces` et `chronique_releves` (migration 087), ajout seul."""

    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger_piece(self, empreinte: str, contenu: Any) -> None:
        await self._c.execute("INSERT INTO chronique_pieces (empreinte, contenu) VALUES ($1, $2::text::jsonb) ON CONFLICT (empreinte) DO NOTHING", empreinte, json.dumps(contenu, ensure_ascii=False))

    async def ranger(self, emetteur: str, genre: str, le: str, contenu: Mapping[str, Any]) -> bool:
        return await self._c.fetchval("INSERT INTO chronique_releves (emetteur, genre, le, contenu) VALUES ($1, $2, $3::text::date, $4::text::jsonb) ON CONFLICT (emetteur, genre, le) DO NOTHING RETURNING rang",
                                      emetteur, genre, le, json.dumps(contenu, ensure_ascii=False)) is not None

    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"genre": l["genre"], "le": l["le"], **json.loads(l["contenu"])}
                for l in await self._c.fetch("SELECT genre, le::text AS le, contenu::text AS contenu FROM chronique_releves WHERE emetteur = $1 ORDER BY chronique_releves.le, genre", emetteur)]

    async def piece(self, empreinte: str) -> Any:
        x = await self._c.fetchval("SELECT contenu::text FROM chronique_pieces WHERE empreinte = $1", empreinte)
        return None if x is None else json.loads(x)


def depot_base(connexion: Any) -> Depot:
    return DepotBase(connexion)


def empreinte(contenu: Any) -> str:
    return hashlib.sha256(json.dumps(contenu, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def _en_piece(depot: Depot, contenu: Any) -> str:
    contenu = json.loads(json.dumps(contenu))          # ce qui sera relu, pas ce qui est en mémoire
    e = empreinte(contenu)
    await depot.ranger_piece(e, contenu)
    return e


async def consigner(depot: Depot, emetteur: str, *, le: str, page: Mapping[str, Any] | None, comparables: Any, sans_page: str = "", consensus: Mapping[str, Any] | None = None, sans_consensus: str = "") -> dict[str, Any]:
    """Les relevés du jour. `page` : la page de synthèse, sa valeur comprise ; `consensus` : {fournisseur, lignes} tel que le fournisseur l'a rendu. Rend {neufs, manques} : chaque genre qui n'a pas pu être relevé, et pourquoi.
    Le cours se range au jour de sa COTATION : un jour férié n'en fabrique pas un nouveau. Rejouer le même jour n'ajoute rien, sauf ce qui manquait."""
    neufs, manques = [], []
    valeur = (page or {}).get("valeur") or {}
    cours = valeur.get("cours")
    if cours:
        if await depot.ranger(emetteur, COURS, cours["le"], {"valeur": cours["valeur"], "monnaie": page["monnaie"]}):
            neufs.append(COURS)
    else:
        manques.append(f"{COURS} : aucun cours connu")
    if valeur.get("possible"):
        p = await _en_piece(depot, {"page": {k: page.get(k) for k in _DE_LA_PAGE}, "comparables": comparables})
        if await depot.ranger(emetteur, VALEUR, le, {**{k: valeur.get(k) for k in _DE_LA_VALEUR}, "monnaie": page["monnaie"], "piece": p}):
            neufs.append(VALEUR)
    else:
        manques.append(f"{VALEUR} : {valeur.get('pourquoi') or sans_page or 'pas encore de synthèse'}")
    if consensus and consensus.get("lignes"):
        p = await _en_piece(depot, consensus["lignes"])
        if await depot.ranger(emetteur, CONSENSUS, le, {"fournisseur": consensus["fournisseur"], "piece": p}):
            neufs.append(CONSENSUS)
    else:
        manques.append(f"{CONSENSUS} : {sans_consensus or 'rien rendu'}")
    return {"neufs": neufs, "manques": manques}


async def lire(depot: Depot, emetteur: str) -> dict[str, list[Mapping[str, Any]]]:
    """Les relevés par genre, du plus ancien au plus récent. Un jour absent est un jour sans relevé."""
    out: dict[str, list[Mapping[str, Any]]] = {g: [] for g in GENRES}
    for r in await depot.releves(emetteur):
        out[r["genre"]].append({k: v for k, v in r.items() if k != "genre"})
    return out


async def lire_la_piece(depot: Depot, empreinte_: str) -> Any:
    """Nos chiffres d'un jour (de quoi refaire la valeur), ou les prévisions du fournisseur telles que reçues ; None si elle n'existe pas."""
    return await depot.piece(empreinte_)


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "COURS", "VALEUR", "CONSENSUS", "GENRES", "Depot", "DepotMemoire", "DepotBase", "depot_base", "empreinte", "consigner", "lire", "lire_la_piece")
