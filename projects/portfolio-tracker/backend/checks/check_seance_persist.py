"""La séance EN BASE (migration 086), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu. Rougi par `negatif_seance_persist.sh`.

  [W0] la migration 086 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu   [W1] décisions et constats se relisent en base comme en mémoire
  [W2] ajout seul ; deux signatures ne remplacent pas la même décision ; un constat une seule fois   [W3] la base refuse une décision ou un constat incomplets
"""
from __future__ import annotations

import asyncio
import json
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

from app.modules.seance import contrat as C  # noqa: E402

E = "FICTIVE-SEANCE"
DEC = {"decision": "attendre", "conviction": "moyenne", "motif": "é : essai de signature", "auteur": "u", "le": "2026-12-25", "revue_le": "2027-03-15", "prix_max": 12.5, "empreinte": "abc", "photo": {"empreinte": "abc", "these": "à voir"},
       "points": [], "reserves": ["une réserve"]}
CON = {"genre": "prix", "niveau": "a_lire", "le": "2026-12-26", "dit": "é"}


class _Annule(Exception):
    pass


async def jouer(d):
    """Deux décisions, la seconde remplace la première ; un constat, deux fois. Les rangs de la base ne partent pas de 1 : on les ramène."""
    a = await d.decider(E, 0, DEC)
    b2 = await d.decider(E, a, {**DEC, "decision": "ecarter", "revue_le": ""})
    n = [await d.constater(a, "prix:x", CON), await d.constater(a, "prix:x", CON), await d.constater(b2, "prix:x", CON)]
    sans_rang = lambda xs: [{k: v for k, v in x.items() if k not in ("rang", "decision_rang", "remplace")} for x in xs]  # noqa: E731
    ds = list(await d.decisions(E))
    return n, sans_rang(ds), [x["remplace"] == y for x, y in zip(ds, (0, a))], [(c["cle"], c["dit"], c["decision"] == a) for c in await d.constats(a)], E in await d.emetteurs()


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
        if not b.check(not await table_absente(conn, "seance_decisions"), "[W0] migration 086 appliquée sur cette base"):
            return
        try:
            async with conn.transaction():
                d = C.depot_base(conn)
                try:
                    async with conn.transaction():
                        en_base = await jouer(d)
                except asyncpg.PostgresError as exc:
                    en_base = str(exc)
                    await conn.execute("INSERT INTO seance_decisions (emetteur, remplace, contenu) VALUES ($1, 0, $2::text::jsonb)", E, json.dumps(DEC))      # la suite se joue quand même
                b.check(await jouer(C.DepotMemoire()) == en_base, "[W1] décisions et constats se relisent en base comme en mémoire")
                rang = (await d.decisions(E))[-1]["rang"]
                for t, q, a in (("seance_decisions", "UPDATE seance_decisions SET emetteur = emetteur WHERE emetteur = $1", E), ("seance_constats", "DELETE FROM seance_constats WHERE decision = $1", rang)):
                    dit = await refuse(conn, lambda: conn.execute(q, a))
                    b.check("ajout seul" in dit or "permission denied" in dit, f"[W2] {t} : une ligne rangée ne se réécrit pas")
                try:
                    async with conn.transaction():
                        await d.decider(E, 0, DEC)
                    refusee = False
                except C.DecisionRefusee:
                    refusee = True
                except asyncpg.PostgresError:      # refusée par la base, mais sans la raison en clair
                    refusee = False
                b.check(refusee, "[W2] deux signatures ne remplacent pas la même décision")
                sans = lambda x, k: {z: v for z, v in x.items() if z != k}  # noqa: E731
                for nom, x in (("une décision inconnue", {**DEC, "decision": "acheter"}), ("une décision absente", sans(DEC, "decision")), ("une conviction absente", sans(DEC, "conviction")), ("un motif trop court", {**DEC, "motif": "ok"}),
                               ("une décision sans auteur", sans(DEC, "auteur")), ("une revue passée", {**DEC, "revue_le": "2026-12-25"}), ("une revue absente", sans(DEC, "revue_le")), ("un achat sans prix maximal", {**DEC, "decision": "investir", "prix_max": None}),
                               ("une photo absente", sans(DEC, "photo")), ("la photo d'un autre mémo", {**DEC, "photo": {"empreinte": "autre"}}), ("une date écrite autrement", {**DEC, "le": "25/12/2026"})):
                    b.check(await refuse(conn, lambda: d.decider(E, rang, x)) == "seance_decisions_forme", f"[W3] la base refuse {nom}")
                for nom, x in (("un constat sans niveau", sans(CON, "niveau")), ("un niveau inconnu", {**CON, "niveau": "grave"}), ("un constat sans genre", sans(CON, "genre")), ("votre lecture sans auteur", {**CON, "genre": "vous"})):
                    b.check(await refuse(conn, lambda: d.constater(rang, "k", x)) == "seance_constats_forme", f"[W3] la base refuse {nom}")
                raise _Annule
        except _Annule:
            pass
        b.check(await conn.fetchval("SELECT count(*) FROM seance_decisions WHERE emetteur = $1", E) == 0, "[W0] aucun résidu")
    finally:
        await conn.close()


asyncio.run(main())
sys.exit(b.summary())
