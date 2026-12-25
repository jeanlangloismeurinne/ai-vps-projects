"""Essai : juger les coûts et la société. Lecture du dossier (faits de coûts notés au carnet, en mémoire sauf --conserver), puis cinq réponses.

    bash tools/mesurer_societe.sh NVDA [--conserver] [--ranger] [--sans-lecture] [--faits=35:cout_des_ventes,43:actions] [--depuis=127]
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


async def main(emetteur: str, conserver: bool, lire: bool, ranger: bool) -> None:
    import _mesures as T
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.carnet import contrat as CN
    from app.modules.connaissance import contrat as M3
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import contrat as M8
    from app.modules.recherche import societe as SO
    from app.modules.recueil import contrat as R
    le = date.today().isoformat()
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        memoire = CN.DepotMemoire()
        async with get_db_session() as conn:
            for n in await CN.depot_base(conn).notes(emetteur):
                await memoire.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
        avant = len(await memoire.notes(emetteur))
        aussi = {}                      # M9, lot 2 : --faits=35:cout_des_ventes,43:actions — des faits rangés ailleurs, et la ligne qui ne les avait pas vus
        voulus = dict(x.split(":") for a in sys.argv if a.startswith("--faits=") for x in a[8:].split(","))
        async with get_db_session() as conn:
            for n in await CN.depot_base(conn).notes(emetteur):
                if str(n["rang"]) in voulus and n["genre"] == CN.FAIT:
                    li = voulus[str(n["rang"])]
                    aussi[n["cle"]] = [("#societe" if li in ("actions", "tresorerie") else "#couts", li)]
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    k, _ = await T._classeur(conn, emetteur)
                    est = await M8.estimations(M8.depot_des_estimations(conn), memoire, k, emetteur)
                    moyens = M8.moyens_reels(emetteur=emetteur, connaissance=M3.depot_base(conn), recueil=R.depot_base(conn), emetteurs=E.depot_base(conn), outils=R.outils_reels(clef_moteur=""), evaluateur=None,
                                             modele=R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), le=le)
                    hyp = M8.depot_des_hypotheses(conn)
                    derniere = None if "--neuf" in sys.argv else await M8.derniers_jugements(hyp, emetteur)
                    for a in sys.argv:       # --depuis=127 : repartir d'une estimation antérieure, quand la dernière a vu des faits qui n'avaient pas à y être
                        if a.startswith("--depuis="):
                            derniere = next(x["contenu"] for x in await hyp.estimations(emetteur) if x["rang"] == int(a[9:]) and x["contenu"]["genre"] == "societe")
                    e = await M8.juger_la_societe(k, emetteur=emetteur, raison_sociale=(await E.lire_fiche(E.depot_base(conn), emetteur)).raison_sociale, moyens=moyens, carnet=memoire, le=le,
                                                  estimations=est, lire_le_dossier=lire, aussi=aussi,
                                                  derniere=derniere)
                    raise T._Annule
            except T._Annule:
                pass
        notes = await memoire.notes(emetteur)
        if conserver:
            async with get_db_session() as conn, conn.transaction():
                for n in notes[avant:]:
                    await CN.depot_base(conn).ranger(n)
        if ranger:
            async with get_db_session() as conn, conn.transaction():
                print("hypothèses rangées : n°", await M8.ranger_hypotheses(M8.depot_des_hypotheses(conn), k, e, emetteur=emetteur, le=le))
        print(f"## {emetteur} : {len(notes) - avant} notes neuves ; {e.usd:.4f} $\n--- ventes\n{e.ventes}\n--- faits\n{e.faits}\n--- jugé")
        for j in e.jugees:
            d = j.demande
            print(f"{d.nom} [{d.moteur or d.horizon}] ({j.voix} voix{', pente ' + '/'.join(j.calculees) if j.calculees else ''})  historique " + ", ".join(SO._n(x, d.moteur) if d.moteur else f"{x / 1e9:.1f} Md$" for _, x in d.historique[-3:]))
            for v, cs in j.valeurs.items():
                print("     ", v, " | ".join(f"{c or 'arrivée'} " + "/".join(SO._n(x, v) for x in t) for c, t in cs.items()))
            print("      appui :", j.appui[:260])
        for x in (*e.manques, *e.refus):
            print("  !", x[:240])
    finally:
        await close_pool()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    asyncio.run(main(a[0], "--conserver" in sys.argv, "--sans-lecture" not in sys.argv, "--ranger" in sys.argv))
