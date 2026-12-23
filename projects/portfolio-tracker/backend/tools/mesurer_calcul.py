"""Mesurer le module `calcul` sur un carnet FIGÉ : aucune recherche web, aucune écriture (lecture seule en base).

    bash tools/mesurer_calcul.sh NVDA "data center|hyperscale" A2 [--passages=3] [--rayer=192,193] [--plafond=0.3]

`--rayer` : faits écartés dans la COPIE en mémoire du carnet, pour ce passage seulement (la base ne change pas).
`--sec` : montrer ce que le modèle lirait, sans l'appeler.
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

MODELE = "deepseek-ai/DeepSeek-V4.1-Flash-1017"


async def main(emetteur: str, ligne: tuple[str, str], col: str, passages: int, rayer: list[int], plafond: float, sec: bool) -> None:
    import asyncpg

    import mesurer_recherche as T
    from app.modules.calcul import contrat as CA
    from app.modules.carnet import contrat as CN
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import enquete as Q
    from app.modules.recueil import contrat as R
    le = date.today().isoformat()
    conn = await asyncpg.connect(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        async with conn.transaction(readonly=True):
            k, rang = await T._classeur(conn, emetteur)
            notes = await CN.depot_base(conn).notes(emetteur)
            fiche = await E.lire_fiche(E.depot_base(conn), emetteur)
    finally:
        await conn.close()
    memoire = CN.DepotMemoire()
    for n in notes:
        await memoire.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
    corr = {n["rang"]: i for i, n in enumerate(notes, 1)}
    for x in rayer:
        await CN.rayer(memoire, emetteur, rang=corr[x], motif="écarté pour cette mesure", auteur="mesure", le=le)
    lu, base = await CN.lire(memoire, emetteur, le=le, ligne=ligne), await CN.base_de(memoire, emetteur, ligne)
    fin = next((c.fin for c in k.colonnes if c.id == col), None) or f"{int(col)}-12-31"
    q = Q.question(k, ligne, fin, raison_sociale=fiche.raison_sociale, le=le)
    deja = Q.acquis(k, ligne, fin)
    q = Q.reste(q, deja) if deja else q
    faits, bornes = Q.grandeurs(k, lu, base, ligne, le=le), Q.bornes_du_reste(Q.bornes(k, lu, ligne, col, fin), q, deja)
    unites = CN.referentiel()["unites"]
    print(f"{emetteur} {ligne} {col} — classeur {rang}, {len(notes)} notes, {len(faits)} faits, {len(lu.contradictions)} contradictions, base : {base is not None}\n{q}\nbornes : {bornes}")
    from app.modules.calcul import atelier as AT
    print("\n".join(AT._ligne(g)[:330] for g in faits))
    if sec:
        return
    modele = T._Plafonne(R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), plafond)

    async def appel(consigne: str, message: str, temperature: float) -> Any:
        try:
            return (await modele.completer(modele=MODELE, consigne=consigne, message=message, temperature=temperature, max_jetons=16000))[0]
        except Exception as exc:  # noqa: BLE001 — un appel en échec est une réponse absente, nommée ; le plafond arrête tout
            if "plafond" in str(exc):
                raise
            print("   appel en échec :", str(exc)[:200])
            return None
    bilan = []
    for p in range(1, passages + 1):
        e = await CA.estimer(appel, q, faits, unites, bornes=bornes)
        print(f"\n######## PASSAGE {p} — {e.tours} tour(s)")
        for m in e.motifs:
            print("  motif :", m[:700])
        for c in e.retenus:
            print(f"  ▶ {c.nom} : {AT._md(c.bas)} / {AT._md(c.central)} / {AT._md(c.haut)}\n      {c.formule}\n      {c.raisonnement[:400]}")
            for g in c.termes:
                print(f"      {100 * dict(c.poids)[g.id]:3.0f} % {AT._ligne(g)[:300]}")
            print("     ", " ; ".join(c.lectures))
        print("  signaux :", e.signaux or "aucun", "\n  à chercher :", e.a_chercher)
        bilan.append(" / ".join(AT._md(v) for v in Q.total(e.trio, q, deja)) if e.trio else "AUCUNE")
        print("  ⇒", bilan[-1])
    print(f"\n## Bilan {emetteur} : " + " | ".join(bilan) + f" ; dépense {modele.total:.4f} $ en {modele.appels} appels, web 0 $")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict(x[2:].partition("=")[::2] for x in sys.argv[1:] if x.startswith("--"))
    g, _, d = a[1].partition("|")
    asyncio.run(main(a[0], (g, d), a[2], int(o.get("passages", 3)), [int(x) for x in o.get("rayer", "").split(",") if x], float(o.get("plafond", 0.3)), "sec" in o))
