"""Les hypothèses de société EN BASE (migration 079), contre une VRAIE base où elle est appliquée ; transaction annulée, zéro résidu.
Rougi par `negatif_hypotheses_persist.sh`.

  [P0] la migration 079 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu
  [P1] ranger et relire rendent la même chose en base et en mémoire, avec ou sans codec JSON
  [P2] ajout seul   [P3] la base refuse une hypothèse sans appui, une fourchette à l'envers, un champ absent
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan, table_absente  # noqa: E402
import _residu as RS  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
b = Bilan()
_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice")
    sys.exit(b.summary())
import asyncpg  # noqa: E402

import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402
from app.modules.recherche import societe as SO  # noqa: E402

T, KN = "enquete_hypotheses", J.classeur()


class _Annule(Exception):
    pass


def societe(k=1.0):
    js, _ = SO.retenir(KN, SO.demandes(KN), [{"hypotheses": [{"id": d.id, "appui": "l'historique", "periodes": {
        p: {"bas": -.02 * k, "central": -.01 * k, "haut": .02} for p in d.periodes}} for d in SO.demandes(KN) if d.moteur in ("dilution_nette", "")]}] * 5)
    return RV.Societe(js, (), (), "v", "f", .01, ("cle-de-fait",), (3,))


async def jouer(depot):
    cn = CN.DepotMemoire()
    a = [await C.ranger_hypotheses(depot, KN, s, emetteur=J.E, le=J.LE) is not None for s in (societe(), societe(), societe(1.1))]
    h = await C.hypotheses(depot, cn, KN, J.E)
    return a, [(h.le, h.contenu, h.etat)]


async def refuse(conn, sql, *a):
    try:
        async with conn.transaction():
            await conn.execute(sql, *a)
        return ""
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or str(exc)


async def passe(codec):
    et = " (codec JSON)" if codec else ""
    conn = await asyncpg.connect(_db_url.replace("postgresql+asyncpg://", "postgresql://"))
    try:
        if codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        if not b.check(not await table_absente(conn, T), f"[P0]{et} migration 079 appliquée sur cette base"):
            return
        n0 = await conn.fetchval(f"SELECT count(*) FROM {T} WHERE {RS.condition(T)}", RS.FICTIF)
        try:
            async with conn.transaction():
                mem = await jouer(C.depot_des_hypotheses())
                try:
                    async with conn.transaction():
                        base = await jouer(C.depot_des_hypotheses(conn))
                except Exception as exc:  # noqa: BLE001
                    base = f"levée : {type(exc).__name__} {exc}"[:200]
                b.check(mem == base and mem[0] == [True, False, True] and abs(min(v["central"] for h in mem[1][0][1]["hypotheses"] for v in h["valeurs"]) + .011) < 1e-12, f"[P1]{et} ranger et relire : la même chose en base et en mémoire")
                if not codec and not isinstance(base, str):
                    u = await refuse(conn, f"UPDATE {T} SET le = '2026-01-01' WHERE emetteur = $1", J.E)
                    s = await refuse(conn, f"DELETE FROM {T} WHERE emetteur = $1", J.E)
                    pose = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgname = 'enquete_hypotheses_immuable' AND NOT tgisinternal")
                    b.check(u and s and pose == 1, "[P2] ajout seul : UPDATE et DELETE refusés")
                    bon = mem[1][0][1]

                    async def essai(chg, le=J.LE):
                        c = copy.deepcopy(bon)
                        chg(c)
                        return await refuse(conn, f"INSERT INTO {T} (emetteur, cle, le, contenu) VALUES ($1, 'k-essai', $2, $3::text::jsonb)", J.E, le, json.dumps(c))
                    F, A = "enquete_hypotheses_forme", "enquete_hypotheses_valeurs"
                    for nom, attendu, chg in (("une fourchette à l'envers", A, lambda c: c["hypotheses"][0]["valeurs"][0].update(bas=9)), ("une valeur sans central", A, lambda c: c["hypotheses"][0]["valeurs"][0].pop("central")),
                                              ("une hypothèse sans appui", A, lambda c: c["hypotheses"][0].update(appui="")), ("une hypothèse sans valeur", A, lambda c: c["hypotheses"][0].update(valeurs=[])),
                                              ("aucune hypothèse", A, lambda c: c.update(hypotheses=[])), ("d'un autre émetteur", F, lambda c: c.update(emetteur="AUTRE")),
                                              ("sans ses faits", F, lambda c: c.pop("faits")), ("sans ce qu'elle a vu", F, lambda c: c.pop("vu"))):
                        r = await essai(chg)
                        b.check(r == attendu, f"[P3] refusée par la base : {nom}" + ("" if r == attendu else f" — rendu {r[:120]!r}"))
                    b.check(await essai(lambda c: None, le="hier") == F, "[P3] refusée par la base : date mal formée")
                    b.check(await essai(lambda c: None) == "", "[P3] la bonne, elle, entre")
                raise _Annule
        except _Annule:
            pass
        n1 = await conn.fetchval(f"SELECT count(*) FROM {T} WHERE {RS.condition(T)}", RS.FICTIF)
        b.check(n0 == n1 == 0, f"[P0]{et} aucun résidu")
    finally:
        await conn.close()


async def main():
    await passe(False)
    await passe(True)


asyncio.run(main())
sys.exit(b.summary())
