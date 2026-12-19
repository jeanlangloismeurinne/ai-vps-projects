"""Le rangement en base du classeur (table `chiffrage_classeurs`, migration 071) et le journal de vos gestes
(table `chiffrage_gestes`, migration 072).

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

    async def ranger_classeur(self, ligne: Mapping[str, Any]) -> int:
        return await self._c.fetchval(
            "INSERT INTO chiffrage_classeurs (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb) "
            "RETURNING rang", ligne["emetteur"], ligne["cle"], ligne["le"], _texte(ligne))

    async def classeurs(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, cle, le FROM chiffrage_classeurs WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"]} for l in lignes]

    async def classeur(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        texte = await self._c.fetchval(
            "SELECT contenu::text FROM chiffrage_classeurs WHERE emetteur = $1 AND rang = $2", emetteur, rang)
        return None if texte is None else json.loads(texte)

    # ── Lot 3 : le journal de vos gestes (table `chiffrage_gestes`, migration 072) ──────────────────

    async def ranger_geste(self, ligne: Mapping[str, Any]) -> int:
        return await self._c.fetchval(
            "INSERT INTO chiffrage_gestes (emetteur, le, auteur, contenu) VALUES ($1, $2, $3, $4::text::jsonb) "
            "RETURNING rang", ligne["emetteur"], ligne["le"], ligne["auteur"], _texte(ligne))

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        lignes = await self._c.fetch(
            "SELECT rang, contenu::text AS contenu FROM chiffrage_gestes WHERE emetteur = $1 ORDER BY rang", emetteur)
        return [{"rang": l["rang"], **json.loads(l["contenu"])} for l in lignes]
