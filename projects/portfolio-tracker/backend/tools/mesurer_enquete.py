"""Mener l'enquête du module `recherche` sur une ligne, contre le réel.

    bash tools/mesurer_enquete.sh RVMD "daraxonrasib|pdac 2l" A2      une année ; A1,A2,A3,A4,A5 : la trajectoire
        [--conserver] [--sans-web] [--plafond=0.4]

Tout se fait dans une transaction ANNULÉE. `--conserver` : les notes neuves du carnet (faits, recherches payées) sont rangées en base.
`--ranger` : la trajectoire est rangée aux estimations (migration 078). Rien n'entre au classeur : c'est votre accord.
"""
from __future__ import annotations

import asyncio
import os
import pickle
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def md(x: float) -> str:
    return f"{x / 1e9:,.2f} Md" if abs(x) >= 1e9 else f"{x / 1e6:,.1f} M" if abs(x) >= 1e6 else f"{x:,.4g}"


async def main(emetteur: str, ligne: tuple[str, str], col: str, conserver: bool, web: bool, plafond: float | None, ranger: bool) -> None:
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

    async def evaluateur(source: str, adresses: list[str]) -> Any:      # une évaluation payée se garde d'une mesure à l'autre
        garde = Path("/cache") / f"{E.grille_d_evaluation()['version']}_{source}.pickle"
        if garde.exists():
            return pickle.loads(garde.read_bytes()), Depense()
        e, d = await reel(source, adresses)
        garde.write_bytes(pickle.dumps(e))
        return e, d
    try:
        memoire = CN.DepotMemoire()
        async with get_db_session() as conn:
            for n in await CN.depot_base(conn).notes(emetteur):
                await memoire.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
        avant = len(await memoire.notes(emetteur))
        async with get_db_session() as conn:                       # les numéros imprimés sont ceux de la base, pas de la copie
            numeros = {i: str(n["rang"]) for i, n in enumerate(await CN.depot_base(conn).notes(emetteur), 1)}
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    k, rang = await T._classeur(conn, emetteur)
                    m1 = E.depot_base(conn)
                    moyens = M8.moyens_reels(emetteur=emetteur, connaissance=M3.depot_base(conn), recueil=R.depot_base(conn), emetteurs=m1, outils=outils, evaluateur=evaluateur,
                                             modele=R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), le=le)
                    tr = await M8.trajectoire(k, emetteur=emetteur, ligne=ligne, colonnes=col.split(","), raison_sociale=(await E.lire_fiche(m1, emetteur)).raison_sociale,
                                          moyens=moyens, carnet=memoire, le=le, plafond_usd=plafond or 0.4, au_dehors=web,
                                          derniere=None if "--neuf" in sys.argv else await M8.derniere_estimation(M8.depot_des_estimations(conn), emetteur, ligne))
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
                n = await M8.ranger_estimation(M8.depot_des_estimations(conn), k, tr, emetteur=emetteur, ligne=ligne, le=le)
            print(f"estimation rangée : n° {n}" if n else "estimation déjà rangée à l'identique")
        for e in tr.annees:
            montrer(e, numeros)
        print(f"\n## {emetteur} {ligne} — classeur {rang}, carnet {avant} → {len(notes)} notes{' (rangées)' if conserver else ' (non rangées)'}")
        for e in tr.annees:
            print(f"  {e.colonne:5} " + (" / ".join(md(v) for v in e.trio) if e.trio else "AUCUNE") + "   " + ", ".join(c.nom for c in e.estimation.retenus if e.estimation))
        print("  signaux :", tr.signaux or "aucun", f"; dépense {tr.usd:.4f} $")
    finally:
        await close_pool()


def montrer(e: Any, numeros: dict[int, str]) -> None:
        print(f"## {e.emetteur} {e.ligne} {e.colonne}\n{e.question.texte}")
        x = e.estimation
        for c in x.retenus if x else ():
            print(f"  ▶ {c.nom} : {md(c.bas)} / {md(c.central)} / {md(c.haut)}   [{c.formule}]")
            for g in c.termes:
                print(f"      {100 * dict(c.poids)[g.id]:3.0f} % {g.id} = {md(g.bas)} / {md(g.central)} / {md(g.haut)} — {g.quoi[:110]} — {g.origine[:200]}")
        for nom, v in (("motif", x.motifs if x else ()), ("signal", e.signaux), ("recherche", e.recherches), ("évitée", e.evitees), ("refus", e.refus), ("contradiction", e.contradictions),
                       ("à chercher", tuple(f"{z.besoin} : {z.quoi[:120]}" for z in x.a_chercher) if x else ())):
            for z in v:
                print(f"  {nom} : " + re.sub(r"n° (\d+)", lambda m: f"n° {numeros.get(int(m[1]), 'neuf')}", z)[:300])
        print("  ⇒ " + (" / ".join(md(v) for v in e.trio) if e.trio else "AUCUNE ESTIMATION") + f" ; arrêt : {e.arret} ; {e.faits_nouveaux} faits neufs ; modèle {e.modeles_usd:.4f} $, "
              f"web et sources {e.web_usd:.4f} $")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict(x[2:].partition("=")[::2] for x in sys.argv[1:] if x.startswith("--"))
    g, _, d = a[1].partition("|")
    asyncio.run(main(a[0], (g, d), a[2], "conserver" in o, "sans-web" not in o, float(o["plafond"]) if "plafond" in o else None, "ranger" in o))
