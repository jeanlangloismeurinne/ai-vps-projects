"""Le journal des passages de M9 EN BASE (migrations 081, 082 et 085), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu.
Rougi par `negatif_jugements_persist.sh`.

  [W0] la migration 081 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu   [W1] le journal se relit en base comme en mémoire
  [W2] ajout seul   [W3] la base refuse une nature inconnue, un échec sans motif, un début qui coûte, un contenu qui n'est pas une liste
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

from app.modules.jugements import contrat as C  # noqa: E402

E = "FICTIVE-JUGEMENTS"
BON = {"emetteur": E, "nature": "liens", "vu": "v", "issue": "fait", "motif": "", "usd": .01, "contenu": [{"fait": "é à ü"}], "commence_a": 1000.5, "le": "2026-12-24"}


class _Annule(Exception):
    pass


async def jouer(depot):
    a = await depot.ajouter({**BON, "issue": "commence", "usd": 0.0, "contenu": []})
    z = await depot.ajouter(BON)
    return z - a, [{k: v for k, v in t.items() if k != "rang"} for t in await depot.passages(E)]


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
        if not b.check(not await table_absente(conn, "jugements_passages"), "[W0] migration 081 appliquée sur cette base"):
            return
        try:
            async with conn.transaction():
                d = C.depot_des_passages(conn)
                b.check(await jouer(C.depot_des_passages()) == await jouer(d), "[W1] le journal se relit en base comme en mémoire")
                r = (await d.passages(E))[-1]["rang"]
                dit = await refuse(conn, lambda: conn.execute("UPDATE jugements_passages SET motif = 'x' WHERE rang = $1", r))
                b.check("ajout seul" in dit or "permission denied" in dit, "[W2] un passage noté ne se réécrit pas")
                b.check(await refuse(conn, lambda: d.ajouter({**BON, "nature": "scenarios"})) == "", "[W1] un passage de scénarios se range (migration 082)")
                b.check(await refuse(conn, lambda: d.ajouter({**BON, "nature": "debats"})) == "", "[W1] un passage de débats se range (migration 085)")
                for nom, x in (("une nature inconnue", {"nature": "autre"}), ("un échec sans motif", {"issue": "echec"}), ("un début qui coûte", {"issue": "commence"}), ("une dépense négative", {"usd": -1.0}),
                               ("un contenu qui n'est pas une liste", {"contenu": {}}), ("une date écrite autrement", {"le": "24/12/2026"})):
                    b.check(await refuse(conn, lambda: d.ajouter({**BON, **x})) == "jugements_passages_forme", f"[W3] la base refuse {nom}")
                raise _Annule
        except _Annule:
            pass
        b.check(await conn.fetchval("SELECT count(*) FROM jugements_passages WHERE emetteur = $1", E) == 0, "[W0] aucun résidu")
    finally:
        await conn.close()


asyncio.run(main())
sys.exit(b.summary())
