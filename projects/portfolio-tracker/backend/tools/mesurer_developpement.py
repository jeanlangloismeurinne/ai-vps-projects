"""Essai : les lignes pas encore vendues (calendrier, probabilité, ventes au pic).

    bash tools/mesurer_developpement.sh RVMD ["daraxonrasib|pdac 1l"] [--conserver] [--ranger] [--sans-web] [--plafond=0.4] [--sans=49]

`--sans` : faits de la base écartés de la copie de travail (la base ne change pas).
"""
from __future__ import annotations

import asyncio
import os
import pickle
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


async def main(emetteur: str, seulement: list[tuple[str, str]], conserver: bool, web: bool, plafond: float, ranger: bool, sans: set[int]) -> None:
    import mesurer_enquete as ME
    import mesurer_recherche as T
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.carnet import contrat as CN
    from app.modules.chef_de_dossier.contrat import Depense
    from app.modules.connaissance import contrat as M3
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    le = date.today().isoformat()
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    reel = R.evaluateur_reel(outils, clef_modele=os.environ["DEEPINFRA_API_KEY"])

    async def evaluateur(source: str, adresses: list[str]) -> Any:
        garde = Path("/cache") / f"{E.grille_d_evaluation()['version']}_{source}.pickle"
        if garde.exists():
            return pickle.loads(garde.read_bytes()), Depense()
        e, d = await reel(source, adresses)
        garde.write_bytes(pickle.dumps(e))
        return e, d
    try:
        memoire = CN.DepotMemoire()
        async with get_db_session() as conn:
            anciennes = [n for n in await CN.depot_base(conn).notes(emetteur) if n["rang"] not in sans]
            for n in anciennes:
                await memoire.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
        numeros = {i: str(n["rang"]) for i, n in enumerate(anciennes, 1)}
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    k, _ = await T._classeur(conn, emetteur)
                    m1 = E.depot_base(conn)
                    moyens = M8.moyens_reels(emetteur=emetteur, connaissance=M3.depot_base(conn), recueil=R.depot_base(conn), emetteurs=m1, outils=outils, evaluateur=evaluateur,
                                             modele=R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), le=le)
                    x = await M8.developper(k, emetteur=emetteur, raison_sociale=(await E.lire_fiche(m1, emetteur)).raison_sociale, moyens=moyens, carnet=memoire, le=le, plafond_usd=plafond,
                                            seulement=seulement, au_dehors=web,
                                            derniere=None if "--neuf" in sys.argv else await M8.derniers_jugements(M8.depot_des_hypotheses(conn), emetteur, "developpement"))
                    raise T._Annule
            except T._Annule:
                pass
        notes = await memoire.notes(emetteur)
        if conserver:
            async with get_db_session() as conn, conn.transaction():
                for n in notes[len(anciennes):]:
                    await CN.depot_base(conn).ranger(n)
        if ranger:
            async with get_db_session() as conn, conn.transaction():
                print("rangé : n°", await M8.ranger_developpement(M8.depot_des_hypotheses(conn), k, x, emetteur=emetteur, le=le))
        print(f"TAUX DE BASE\n{x.taux_de_base or 'aucun'}\n")
        for c in x.calendriers:
            print(f"## {c.nom}")
            for v, t in c.valeurs.items():
                print(f"   {v} = {t[0]:g} / {t[1]:g} / {t[2]:g} — {c.appuis[v][:230]}" + (f"\n        preuve {c.preuves[v][0]} « {c.preuves[v][1][:200]} »" if v in c.preuves else "\n        (aucune phrase vérifiée)"))
            if c.ligne in x.pics:
                ME.montrer(x.pics[c.ligne], numeros)
        for m in x.manques:
            print("  !", m)
        print(f"\ndépense {x.usd:.4f} $ ; notes neuves {len(notes) - len(anciennes)}{' (rangées)' if conserver else ''}")
        for n in notes[len(anciennes):]:
            if n["genre"] == "fait":
                f = n["contenu"]
                print(f"  FAIT {f['quoi'][:110]} | {f['perimetre'][:110]} | {f['publie']} | « {' '.join(f['preuve']['phrase'].split())[:200]} »")
    finally:
        await close_pool()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict(x[2:].partition("=")[::2] for x in sys.argv[1:] if x.startswith("--"))
    asyncio.run(main(a[0], [tuple(x.split("|", 1)) for x in a[1:]], "conserver" in o, "sans-web" not in o, float(o.get("plafond", 0.4)), "ranger" in o, {int(x) for x in o.get("sans", "").split(",") if x}))
