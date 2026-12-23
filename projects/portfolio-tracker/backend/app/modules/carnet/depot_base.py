"""Le rangement en base du carnet (table `carnet_notes`, migration 076). Seul fichier du système à nommer cette table. Il
reçoit une connexion qu'il ne possède pas ; le JSON voyage en texte ; tout est en ajout seul (la base refuse UPDATE et DELETE)."""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger(self, note: Mapping[str, Any]) -> int | None:
        return await self._c.fetchval(
            "INSERT INTO carnet_notes (emetteur, genre, cle, le, contenu) VALUES ($1, $2, $3, $4, $5::text::jsonb) "
            "ON CONFLICT (emetteur, genre, cle) DO NOTHING RETURNING rang",
            note["emetteur"], note["genre"], note["cle"], note["le"],
            json.dumps(note["contenu"], ensure_ascii=False, allow_nan=False))

    async def notes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, emetteur, genre, cle, le, contenu::text AS contenu FROM carnet_notes WHERE emetteur = $1 ORDER BY rang",
            emetteur)
        return [{**dict(l), "contenu": json.loads(l["contenu"])} for l in lignes]
