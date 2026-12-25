"""Partager une activité publiée entre ses lignes qui ne le sont pas, contre le réel.

    bash tools/mesurer_partage.sh SU "energy management|data center & networks" [--conserver] [--ranger] [--sans-web] [--plafond=0.3]

La ligne désigne le groupe : toutes ses parts se chiffrent ensemble. L'activité publiée doit déjà être estimée (`mesurer_enquete.sh SU "energy management|" …`). Dans une transaction ANNULÉE ;
`--conserver` range les notes neuves du carnet, `--ranger` les estimations. Rien n'entre au classeur.
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


async def main(em: str, ligne: tuple[str, str], o: dict[str, str]) -> None:
    import _mesures as T
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.carnet import contrat as CN
    from app.modules.connaissance import contrat as M3
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    le = date.today().isoformat()
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    try:
        memoire = CN.DepotMemoire()
        async with get_db_session() as conn:
            for n in await CN.depot_base(conn).notes(em):
                await memoire.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
        avant = len(await memoire.notes(em))
        parts, m, w = [], 0.0, 0.0
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    k, _ = await T._classeur(conn, em)
                    g = M8.groupe_publie(k, ligne)
                    if g is None:
                        raise SystemExit("cette ligne n'est pas une part d'une activité publiée")
                    m1, dep = E.depot_base(conn), M8.depot_des_estimations(conn)
                    est = {e.ligne: e.contenu for e in await M8.estimations(dep, memoire, k, em) if e.etat == "en_vigueur"}
                    if g.parent not in est:
                        raise SystemExit(f"estimez d'abord l'activité publiée : {'|'.join(g.parent)}")
                    moyens = M8.moyens_reels(emetteur=em, connaissance=M3.depot_base(conn), recueil=R.depot_base(conn), emetteurs=m1, outils=outils, evaluateur=R.evaluateur_reel(outils, clef_modele=os.environ["DEEPINFRA_API_KEY"]),
                                             modele=R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), le=le)
                    parts, m, w = await M8.partager(k, emetteur=em, parent=est[g.parent], publies=est, ligne=ligne, raison_sociale=(await E.lire_fiche(m1, em)).raison_sociale, moyens=moyens, carnet=memoire, le=le,
                                                    plafond_usd=float(o.get("plafond") or 0.3), au_dehors="sans-web" not in o)
                    raise T._Annule
            except T._Annule:
                pass
        notes = await memoire.notes(em)
        if "conserver" in o:
            async with get_db_session() as conn, conn.transaction():
                for n in notes[avant:]:
                    await CN.depot_base(conn).ranger(n)
        if "ranger" in o:
            async with get_db_session() as conn, conn.transaction():
                print("rangées :", await M8.ranger_partage(M8.depot_des_estimations(conn), parts, emetteur=em, le=le, usd=m + w))
        md = lambda t: " / ".join(f"{t[z] / 1e9:.2f}" for z in ("bas", "central", "haut"))  # noqa: E731
        print("PARENT", g.parent, f"{g.montant / 1e9:.2f} à partager, exercice clos le {g.fin} :", " · ".join(md(a) for a in est[g.parent]["annees"]))
        for x in parts:
            print("\n", x["ligne"], "DÉDUITE" if x["partage"]["solde"] else "")
            for a in x["annees"]:
                print(f"   {a['colonne']} {md(a)}  " + " ; ".join(f"{t['id']} {t['bas']:.3g}/{t['central']:.3g}/{t['haut']:.3g}" for t in a["calculs"][0]["termes"]), a["signaux"] or "")
            print("   ", next((t["appui"] for t in x["annees"][0]["calculs"][0]["termes"] if t["genre"] == "jugement"), ""))
        print(f"\ncarnet {avant} → {len(notes)} ; modèle {m:.4f} $, web {w:.4f} $")
    finally:
        await close_pool()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    g_, _, d_ = a[1].partition("|")
    asyncio.run(main(a[0], (g_, d_), dict(x[2:].partition("=")[::2] for x in sys.argv[1:] if x.startswith("--"))))
