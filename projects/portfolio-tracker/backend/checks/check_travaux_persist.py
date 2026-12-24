"""Le journal des travaux de l'enquête EN BASE (migration 080), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu.
Rougi par `negatif_travaux_persist.sh`.

  [W0] la migration 080 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu
  [W1] le journal se relit en base comme en mémoire, dépense déclarée comprise
  [W2] ajout seul ; une dépense ne se déclare qu'une fois   [W3] la base refuse une nature inconnue, un échec sans motif, un début qui coûte
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan, table_absente  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
b = Bilan()
_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice")
    sys.exit(b.summary())
import asyncpg  # noqa: E402

from app.modules.recherche import contrat as C  # noqa: E402

E = "FICTIVE-TRAVAUX"
BON = {"emetteur": E, "nature": "ventes", "cible": "a|b", "vu": "v", "issue": "fait", "motif": "", "modeles_usd": .1, "web_usd": .02, "le": "2026-12-24"}


class _Annule(Exception):
    pass


async def jouer(depot):
    a = await depot.ajouter({**BON, "issue": "commence", "modeles_usd": 0.0, "web_usd": 0.0})
    z = await depot.ajouter(BON)
    await depot.declarer([z])
    return z - a, [{k: v for k, v in t.items() if k not in ("rang", "enregistre_le")} for t in await depot.travaux(E)]


async def refuse(conn, f):
    try:
        async with conn.transaction():
            await f()
        return ""
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or str(exc)


async def main():
    conn = await asyncpg.connect(_db_url.replace("postgresql+asyncpg://", "postgresql://"))
    try:
        if not b.check(not await table_absente(conn, "enquete_travaux"), "[W0] migration 080 appliquée sur cette base"):
            return
        try:
            async with conn.transaction():
                d = C.depot_des_travaux(conn)
                b.check(await jouer(C.depot_des_travaux()) == await jouer(d), "[W1] le journal se relit en base comme en mémoire")
                r = (await d.travaux(E))[-1]["rang"]
                b.check("ajout seul" in await refuse(conn, lambda: conn.execute("UPDATE enquete_travaux SET motif = 'x' WHERE rang = $1", r)) or
                        "permission denied" in await refuse(conn, lambda: conn.execute("UPDATE enquete_travaux SET motif = 'x' WHERE rang = $1", r)), "[W2] un travail noté ne se réécrit pas")
                b.check("enquete_declarations_pkey" in await refuse(conn, lambda: d.declarer([r])), "[W2] une dépense ne se déclare qu'une fois")
                for nom, x in (("une nature inconnue", {"nature": "autre"}), ("un échec sans motif", {"issue": "echec"}), ("un début qui coûte", {"issue": "commence"}), ("une dépense négative", {"modeles_usd": -1.0}), ("une date écrite autrement", {"le": "24/12/2026"})):
                    b.check(await refuse(conn, lambda: d.ajouter({**BON, **x})) == "enquete_travaux_forme", f"[W3] la base refuse {nom}")
                raise _Annule
        except _Annule:
            pass
        b.check(await conn.fetchval("SELECT count(*) FROM enquete_travaux WHERE emetteur = $1", E) == 0, "[W0] aucun résidu")
    finally:
        await conn.close()


asyncio.run(main())
sys.exit(b.summary())
