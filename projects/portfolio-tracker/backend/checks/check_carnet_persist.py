"""Le carnet de faits EN BASE (table de la migration 076), contre une VRAIE base où elle est appliquée ; une transaction
annulée, zéro résidu. Rougi par `negatif_carnet_persist.sh`.

  [P0] la migration 076 est appliquée ici (sinon échec NOMMÉ) ; aucun résidu
  [P1] les mêmes notes rendent la même lecture en mémoire et en base, avec ou sans codec JSON sur la connexion
  [P2] ajout seul : UPDATE et DELETE refusés
  [P3] la base refuse ce que le contrat refuse, chaque refus nommé par sa contrainte, champ absent compris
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

from app.modules.carnet import contrat as C  # noqa: E402

E, LE, L = "FICTIVE-CARNET", "2026-12-23", ("alpha", "un")
PH = "Net sales were $90.0 million."


def fait(phrase=PH, doc="d1", ecrit="90.0"):
    return C.etablir({"quoi": "ventes", "perimetre": "net", "debut": "2026-07-01", "fin": "2026-09-30", "statut": "realise",
                      "portee": "societe", "lignes": [list(L)], "unite": "$", "nature": "sur_une_periode", "echelle": "million", "ecrit": ecrit},
                     emetteur=E, lignes_connues=(L,), le=LE,
                     preuve=C.Preuve(doc, f"https://ex.test/{doc}", "2026-11-04", "societe", "", phrase, phrase))


async def jouer(depot):
    a = await C.noter(depot, fait())
    bis = await C.noter(depot, fait())
    await C.noter(depot, fait("Sales reached $90.0 million, it said.", "d2"))
    x = await C.noter(depot, fait("Sales of $11.0 million.", "d3", "11.0"))
    await C.rayer(depot, E, rang=x, motif="erreur de société", auteur="gerant", le=LE)
    await C.noter_recherche(depot, E, mots="alpha sales", cherchait="ventes", documents=2, faits=1, le=LE)
    lu = await C.lire(depot, E, le=LE, ligne=L)
    base = C.etablir_base(lu, ligne=L, contient=[lu.faits[0].fait.cle], retranche=[], motif="segment entier", auteur="systeme", le=LE)
    await C.noter_base(depot, base)
    return (await C.base_de(depot, E, L) == base, (a is not None, bis, [(z.fait, z.confirmations) for z in lu.faits], [(z.fait, m) for z, m in lu.rayes],
            await C.deja_cherche(depot, E, "sales ALPHA", le=LE), [n["genre"] for n in await depot.notes(E)]))


class _Annule(Exception):
    pass


async def refuse(conn, sql, *a):
    try:
        async with conn.transaction():
            await conn.execute(sql, *a)
        return ""
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or str(exc)


async def passe(codec: bool):
    et = " (codec JSON)" if codec else ""
    conn = await asyncpg.connect(_db_url.replace("postgresql+asyncpg://", "postgresql://"))
    try:
        if codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        absente = await table_absente(conn, "carnet_notes")
        if not b.check(not absente, f"[P0]{et} migrations 076 et 077 appliquées sur cette base" + (" — tables absentes : carnet_notes" if absente else "")):
            return
        n0 = await conn.fetchval(f"SELECT count(*) FROM carnet_notes WHERE {RS.condition('carnet_notes')}", RS.FICTIF)
        try:
            async with conn.transaction():
                mem = await jouer(C.DepotMemoire())
                try:
                    async with conn.transaction():
                        base = await jouer(C.depot_base(conn))
                except Exception as exc:  # noqa: BLE001 — un dépôt qui lève est un échec nommé, jamais la mort du script
                    base = f"levée : {type(exc).__name__} {exc}"[:200]
                b.check(mem == base and mem[0] and mem[1][0] and mem[1][1] is None and len(mem[1][2]) == 1 and len(mem[1][2][0][1]) == 1
                        and len(mem[1][3]) == 1 and mem[1][4]["documents"] == 2, f"[P1]{et} les mêmes notes rendent la même lecture en base et en mémoire")
                if not codec and not isinstance(base, str):
                    u = await refuse(conn, "UPDATE carnet_notes SET le = '2026-01-01' WHERE emetteur = $1", E)
                    s = await refuse(conn, "DELETE FROM carnet_notes WHERE emetteur = $1", E)
                    pose = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgname = 'carnet_notes_immuable' AND NOT tgisinternal")
                    b.check(u and s and pose == 1, "[P2] le carnet est en ajout seul : UPDATE et DELETE refusés")
                    bon = json.loads(await conn.fetchval("SELECT contenu::text FROM carnet_notes WHERE emetteur = $1 AND genre = 'fait' LIMIT 1", E))

                    async def essai(genre, contenu, le=LE, emetteur=E):
                        c = {**contenu, "cle": "k-essai"} if genre == "fait" and "cle" in contenu else contenu
                        return await refuse(conn, "INSERT INTO carnet_notes (emetteur, genre, cle, le, contenu) VALUES ($1,$2,'k-essai',$3,$4::text::jsonb)",
                                            emetteur, genre, le, json.dumps(c))

                    def sans(chemin):
                        c = copy.deepcopy(bon)
                        x = c
                        for z in chemin[:-1]:
                            x = x[z]
                        x.pop(chemin[-1])
                        return c
                    cas = [("genre inconnu", "carnet_notes_forme", ("note", {})), ("date mal formée", "carnet_notes_forme", ("recherche", {"mots": "x", "documents": 1, "faits": 0}, "hier")),
                           ("fait sans périmètre", "carnet_notes_fait", ("fait", sans(["perimetre"]))), ("fait sans phrase", "carnet_notes_fait", ("fait", sans(["preuve", "phrase"]))),
                           ("fait sans statut", "carnet_notes_fait", ("fait", sans(["statut"]))), ("fourchette à l'envers", "carnet_notes_fait", ("fait", {**bon, "bas": bon["haut"] * 2})),
                           ("fait d'un autre émetteur", "carnet_notes_fait", ("fait", {**bon, "emetteur": "AUTRE"})), ("rature sans motif", "carnet_notes_rature", ("rature", {"auteur": "g"})),
                           ("base sans fait", "carnet_notes_base", ("base", {"ligne": ["a", "b"], "contient": [], "retranche": [], "bas": 1, "central": 1, "haut": 1,
                                                                             "debut": "2026-01-01", "fin": "2026-03-31", "motif": "m", "auteur": "s"})),
                           ("recherche sans mots", "carnet_notes_recherche", ("recherche", {"documents": 1, "faits": 0}))]
                    for nom, attendu, args in cas:
                        rendu = await essai(*args)
                        b.check(rendu == attendu, f"[P3] refusé par la base : {nom}" + ("" if rendu == attendu else f" — rendu {rendu[:120]!r}"))
                    b.check(await essai("fait", bon) == "", "[P3] le fait juste, lui, entre")
                raise _Annule
        except _Annule:
            pass
        n1 = await conn.fetchval(f"SELECT count(*) FROM carnet_notes WHERE {RS.condition('carnet_notes')}", RS.FICTIF)
        b.check(n0 == n1 == 0, f"[P0]{et} aucun résidu")
    finally:
        await conn.close()


async def main():
    await passe(False)
    await passe(True)

asyncio.run(main())
sys.exit(b.summary())
