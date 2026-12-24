"""Redemander UN document à la collecte (M2) : quand une source était en panne, ou qu'un adaptateur a été corrigé.

Écrit au recueil (ajout seul) comme le ferait un passage ; aucun modèle ; le moteur de recherche n'est pas donné, donc rien de payant.
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncpg  # noqa: E402

from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402


async def main(emetteur: str, genre: str, depuis: str = "") -> int:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"].replace("+asyncpg", ""))
    try:
        outils = R.outils_reels(clef_moteur="")
        outils = R.OutilsReels(outils.transport, None, tuple(a for a in outils.adaptateurs if a.famille in ("registre", "site")))
        async with conn.transaction():
            rep = await R.collecter(R.Demande(genre=genre, emetteur=emetteur, depuis=depuis), depot=R.depot_base(conn), emetteurs_depot=E.depot_base(conn), outils=outils, le=date.today().isoformat())
        for d in rep.documents:
            print(d.genre, d.provenance.adaptateur, d.provenance.adresse, d.taille)
        for e in rep.essais:
            print("  essai", *e)
        return 0 if rep.documents else 1
    finally:
        await conn.close()


sys.exit(asyncio.run(main(*sys.argv[1:4])))
