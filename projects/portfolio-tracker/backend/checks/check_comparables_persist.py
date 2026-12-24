"""La liste des comparables EN BASE (migration 084), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu. Rougi par `negatif_comparables_persist.sh`.

  [W0] la migration 084 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu   [W1] la liste se relit en base comme en mémoire
  [W2] ajout seul   [W3] la base refuse un genre inconnu, un relevé sans sa dépense, une relecture sans auteur, une date écrite autrement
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

from app.modules.comparables import contrat as C  # noqa: E402

E = "FICTIVE-COMPARABLES"
RELEVE = {"genre": "releve", "emetteur": E, "le": "2026-12-24", "a": 1000.5, "usd": .002, "societes": [{"nom": "é à ü"}]}
RELU = {"genre": "relecture", "emetteur": E, "le": "2026-12-25", "auteur": "u", "retirer": [{"nom": "A", "motif": "non"}], "ajouter": []}


class _Annule(Exception):
    pass


async def jouer(depot):
    await depot.ajouter(RELEVE)
    await depot.ajouter(RELU)
    return list(await depot.lignes(E))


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
        if not b.check(not await table_absente(conn, "comparables_listes"), "[W0] migration 084 appliquée sur cette base"):
            return
        try:
            async with conn.transaction():
                d = C.depot_base(conn)
                b.check(await jouer(C.DepotMemoire()) == await jouer(d), "[W1] la liste se relit en base comme en mémoire")
                dit = await refuse(conn, lambda: conn.execute("UPDATE comparables_listes SET emetteur = emetteur WHERE emetteur = $1", E))
                b.check("ajout seul" in dit or "permission denied" in dit, "[W2] une ligne rangée ne se réécrit pas")
                sans = lambda x, k: {z: v for z, v in x.items() if z != k}  # noqa: E731
                for nom, x in (("un genre inconnu", {**RELEVE, "genre": "autre"}), ("un relevé sans sa dépense", sans(RELEVE, "usd")), ("une dépense écrite en toutes lettres", {**RELEVE, "usd": "0.1"}), ("une dépense négative", {**RELEVE, "usd": -1}), ("une relecture sans auteur", sans(RELU, "auteur")),
                               ("un retrait qui n'est pas une liste", {**RELU, "retirer": {}}), ("une date écrite autrement", {**RELU, "le": "24/12/2026"})):
                    b.check(await refuse(conn, lambda: d.ajouter(x)) == "comparables_listes_forme", f"[W3] la base refuse {nom}")
                raise _Annule
        except _Annule:
            pass
        b.check(await conn.fetchval("SELECT count(*) FROM comparables_listes WHERE emetteur = $1", E) == 0, "[W0] aucun résidu")
    finally:
        await conn.close()


asyncio.run(main())
sys.exit(b.summary())
