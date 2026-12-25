"""La chronique EN BASE (migration 087), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu. Rougi par `negatif_chronique_persist.sh`.

  [K0] la migration 087 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu   [K1] relevés et pièces se relisent en base comme en mémoire ; un relevé par genre et par jour
  [K2] ajout seul   [K3] la base refuse un relevé incomplet, ou dont la pièce n'existe pas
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

from app.modules.chronique import contrat as C  # noqa: E402

E = "FICTIVE-CHRONIQUE"
PAGE = {"monnaie": "EUR", "signe": "€", "plan": {"é": E}, "ventes": {}, "tous": [], "developpement": [],
        "valeur": {"possible": True, "bas": 1.5, "central": 2.25, "haut": 3.0, "taux": {"taux": 0.08}, "cours": {"valeur": 2.0, "le": "2026-12-24"}}}
CONS = {"fournisseur": "exemple.example", "lignes": [{"date": "2028-01-31", "revenueAvg": 1.5, "qui": E}]}


class _Annule(Exception):
    pass


async def jouer(d):
    out = [await C.consigner(d, E, le=le, page=PAGE, comparables=None, consensus=CONS) for le in ("2026-12-28", "2026-12-28", "2026-12-25")]
    x = await C.lire(d, E)
    return out, x, [await C.lire_la_piece(d, z["piece"]) for z in x["valeur"] + x["consensus"]], await C.lire_la_piece(d, "0" * 64)


async def refuse(conn, f):
    try:
        async with conn.transaction():
            await f()
            raise _Annule                       # accepté : rien n'en reste pour le cas suivant
    except _Annule:
        return ""
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or str(exc)


async def main():
    conn = await asyncpg.connect(_db_url.replace("postgresql+asyncpg://", "postgresql://"))
    try:
        if not b.check(not await table_absente(conn, "chronique_releves"), "[K0] migration 087 appliquée sur cette base"):
            return
        try:
            async with conn.transaction():
                d = C.depot_base(conn)
                try:
                    async with conn.transaction():
                        en_base = await jouer(d)
                except asyncpg.PostgresError as exc:
                    en_base = str(exc)
                b.check(await jouer(C.DepotMemoire()) == en_base, "[K1] relevés et pièces se relisent en base comme en mémoire")
                p = C.empreinte([E])
                await d.ranger_piece(p, [E])
                await conn.execute("INSERT INTO chronique_releves (emetteur, genre, le, contenu) VALUES ($1, 'cours', '2026-01-02', '{\"valeur\": 1, \"monnaie\": \"EUR\"}') ON CONFLICT DO NOTHING", E)
                for t, q, a in (("chronique_releves", "UPDATE chronique_releves SET emetteur = emetteur WHERE emetteur = $1", E), ("chronique_pieces", "DELETE FROM chronique_pieces WHERE empreinte = $1", p)):
                    dit = await refuse(conn, lambda: conn.execute(q, a))
                    b.check("ajout seul" in dit or "permission denied" in dit, f"[K2] {t} : une ligne rangée ne se réécrit pas")
                V, S = {"central": 2.0, "monnaie": "EUR", "piece": p}, {"fournisseur": "x", "piece": p}
                b.check(await refuse(conn, lambda: d.ranger(E, "valeur", "2026-01-03", V)) == "" and await refuse(conn, lambda: d.ranger(E, "consensus", "2026-01-03", S)) == "", "[K3] un relevé complet passe")
                sans = lambda x, k: {z: v for z, v in x.items() if z != k}  # noqa: E731
                for nom, g, x in (("un genre inconnu", "rumeur", V), ("un cours sans montant", "cours", {"monnaie": "EUR"}), ("un cours sans monnaie", "cours", {"valeur": 1.0}), ("une valeur sans montant", "valeur", sans(V, "central")),
                                  ("une valeur sans ses chiffres", "valeur", sans(V, "piece")), ("un consensus sans fournisseur", "consensus", sans(S, "fournisseur")), ("un consensus sans ses lignes", "consensus", sans(S, "piece"))):
                    b.check(await refuse(conn, lambda: d.ranger(E, g, "2026-01-04", x)) == "chronique_releves_forme", f"[K3] la base refuse {nom}")
                b.check("chronique_releves_piece" in await refuse(conn, lambda: d.ranger(E, "valeur", "2026-01-05", {**V, "piece": "0" * 64})), "[K3] la base refuse une pièce qui n'existe pas")
                raise _Annule
        except _Annule:
            pass
        b.check(await conn.fetchval("SELECT count(*) FROM chronique_releves WHERE emetteur = $1", E) == 0, "[K0] aucun résidu")
    finally:
        await conn.close()


asyncio.run(main())
sys.exit(b.summary())
