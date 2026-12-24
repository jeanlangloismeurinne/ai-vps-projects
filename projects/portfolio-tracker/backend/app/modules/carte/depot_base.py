"""Le rangement en base de la carte (tables `profits_*` des migrations 068, 069, 070, 073 et 083).

Seul fichier du système à nommer ces tables. Il reçoit une connexion qu'il ne possède pas. Le JSON voyage en
texte : même résultat avec ou sans codec JSON sur la connexion. Tout est en AJOUT SEUL (la base refuse UPDATE et
DELETE) ; l'ordre est celui du `rang` (identité), jamais celui de `now()`.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence


def _texte(ligne: Mapping[str, Any]) -> str:
    return json.dumps(dict(ligne), ensure_ascii=False, allow_nan=False)


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger_carte(self, ligne: Mapping[str, Any]) -> int:
        return await self._c.fetchval(
            "INSERT INTO profits_cartes (emetteur, cle, le, empreinte, contenu) "
            "VALUES ($1, $2, $3, $4, $5::text::jsonb) RETURNING rang",
            ligne["emetteur"], ligne["cle"], ligne["le"], ligne["empreinte"], _texte(ligne))

    async def cartes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, cle, le, empreinte FROM profits_cartes WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"], "empreinte": l["empreinte"]} for l in lignes]

    async def carte(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        texte = await self._c.fetchval(
            "SELECT contenu::text FROM profits_cartes WHERE emetteur = $1 AND rang = $2", emetteur, rang)
        return None if texte is None else json.loads(texte)

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None:
        for r in rangs:
            await self._c.execute(
                "INSERT INTO profits_declarations (emetteur, carte) VALUES ($1, $2)", emetteur, int(r))

    async def declarees(self, emetteur: str) -> set[int]:
        lignes = await self._c.fetch("SELECT carte FROM profits_declarations WHERE emetteur = $1", emetteur)
        return {l["carte"] for l in lignes}

    async def ajouter_validation(self, ligne: Mapping[str, Any]) -> None:
        await self._c.execute("INSERT INTO profits_validations (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def validations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM profits_validations WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]

    async def ajouter_question(self, ligne: Mapping[str, Any]) -> None:
        """Migration 069 (lot 5b-1) : la dépense d'une question au chat, jamais son texte."""
        await self._c.execute("INSERT INTO profits_chat (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def questions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM profits_chat WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]

    async def ajouter_recherche(self, ligne: Mapping[str, Any]) -> None:
        """Migration 070 (lot 5b-2) : une recherche ciblée que vous avez demandée (« il manque X »)."""
        await self._c.execute("INSERT INTO profits_recherches (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def recherches(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM profits_recherches WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]

    async def ajouter_releve(self, ligne: Mapping[str, Any]) -> None:
        """Migration 073 (M4 rouvert, lot C bis) : votre demande de relever la carte avec les documents du courrier."""
        await self._c.execute("INSERT INTO profits_releves (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM profits_releves WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]

    async def ajouter_decoupages(self, ligne: Mapping[str, Any]) -> None:
        """Migration 083 : les découpages publiés par la société, relevés à votre demande."""
        await self._c.execute("INSERT INTO profits_decoupages (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def decoupages(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM profits_decoupages WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]
