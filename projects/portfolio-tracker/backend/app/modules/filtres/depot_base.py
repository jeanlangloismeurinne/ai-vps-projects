"""Le rangement en base des filtres (tables `filtres_*` de la migration 067).

Seul fichier du système à nommer ces tables. Il reçoit une connexion qu'il ne possède pas. Le JSON voyage
en texte : même résultat avec ou sans codec JSON sur la connexion. Tout est en AJOUT SEUL (la base refuse
UPDATE et DELETE) ; l'ordre est celui du `rang` (identité), jamais celui de `now()`.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence


def _texte(ligne: Mapping[str, Any]) -> str:
    return json.dumps(dict(ligne), ensure_ascii=False, allow_nan=False)


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger_lecture(self, ligne: Mapping[str, Any]) -> int:
        return await self._c.fetchval(
            "INSERT INTO filtres_lectures (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb) "
            "RETURNING rang", ligne["emetteur"], ligne["cle"], ligne["le"], _texte(ligne))

    async def lectures_rangees(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, cle, le FROM filtres_lectures WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"]} for l in lignes]

    async def lecture_rangee(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        texte = await self._c.fetchval(
            "SELECT contenu::text FROM filtres_lectures WHERE emetteur = $1 AND rang = $2", emetteur, rang)
        return None if texte is None else json.loads(texte)

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None:
        for r in rangs:
            await self._c.execute(
                "INSERT INTO filtres_declarations (emetteur, lecture) VALUES ($1, $2)", emetteur, int(r))

    async def declarees(self, emetteur: str) -> set[int]:
        lignes = await self._c.fetch("SELECT lecture FROM filtres_declarations WHERE emetteur = $1", emetteur)
        return {l["lecture"] for l in lignes}

    async def ranger_version(self, ligne: Mapping[str, Any]) -> None:
        await self._c.execute(
            "INSERT INTO filtres_versions (emetteur, empreinte, etabli_le, contenu) "
            "VALUES ($1, $2, $3, $4::text::jsonb)",
            ligne["emetteur"], ligne["empreinte"], ligne["etabli_le"], _texte(ligne))

    async def versions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, empreinte, etabli_le FROM filtres_versions WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{"rang": l["rang"], "empreinte": l["empreinte"], "etabli_le": l["etabli_le"]} for l in lignes]

    async def version(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        texte = await self._c.fetchval(
            "SELECT contenu::text FROM filtres_versions WHERE emetteur = $1 AND rang = $2", emetteur, rang)
        return None if texte is None else json.loads(texte)

    async def ajouter_geste(self, ligne: Mapping[str, Any]) -> None:
        await self._c.execute("INSERT INTO filtres_gestes (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                              ligne["emetteur"], _texte(ligne))

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM filtres_gestes WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]
