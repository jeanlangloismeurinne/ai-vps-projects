"""Le classement en base des comptes (tables `comptes_*` de la migration 066).

Seul fichier du système à nommer ces deux tables. Il reçoit une connexion qu'il ne possède pas. Le JSON
voyage en texte : même résultat avec ou sans codec JSON sur la connexion. Établissements et corrections
sont en AJOUT SEUL (la base refuse UPDATE et DELETE) ; l'ordre est celui du `rang` (identité), jamais
celui de `now()`, qui est le même pour toute une transaction.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence


class DepotBase:
    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ranger_etablissement(self, ligne: Mapping[str, Any]) -> None:
        l = dict(ligne)
        await self._c.execute(
            "INSERT INTO comptes_etablissements (emetteur, empreinte, etabli_le, contenu) "
            "VALUES ($1, $2, $3, $4::text::jsonb)",
            l["emetteur"], l["empreinte"], l["etabli_le"], json.dumps(l, ensure_ascii=False, allow_nan=False))

    async def etablissements(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, empreinte, etabli_le FROM comptes_etablissements WHERE emetteur = $1 ORDER BY rang",
            emetteur)
        return [{"rang": l["rang"], "empreinte": l["empreinte"], "etabli_le": l["etabli_le"]} for l in lignes]

    async def etablissement(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        texte = await self._c.fetchval(
            "SELECT contenu::text FROM comptes_etablissements WHERE emetteur = $1 AND rang = $2", emetteur, rang)
        return None if texte is None else json.loads(texte)

    async def ajouter_correction(self, ligne: Mapping[str, Any]) -> None:
        l = dict(ligne)
        await self._c.execute(
            "INSERT INTO comptes_corrections (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
            l["emetteur"], json.dumps(l, ensure_ascii=False))

    async def corrections(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT contenu::text AS contenu FROM comptes_corrections WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [json.loads(l["contenu"]) for l in lignes]
