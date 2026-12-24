"""Essai de M9, lot 2 : les faits importants jamais montrés à la case qu'ils touchent. Lecture seule ; ≈ 0,02 $.

    bash tools/mesurer_liens.sh NVDA
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main(em: str) -> None:
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.emetteurs import contrat as E
    from app.modules.etude import contrat as T
    from app.modules.jugements import contrat as M9
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as c:
        ma = await M8.matiere_a_eprouver(M8.depots_de_la_page(c), await T.classeur_du_dossier(T.monde_en_base(c), em), le=date.today().isoformat())
        raison = (await E.lire_fiche(E.depot_base(c), em)).raison_sociale
    await close_pool()
    m, usd, r = R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), 0.0, M9.referentiel()["liens"]

    async def appel(consigne: str, message: str, t: float) -> Any:
        nonlocal usd
        o, d = await m.completer(modele=r["modele"], consigne=consigne, message=message, temperature=t, max_jetons=int(r["max_jetons"]))
        usd += d.total_usd
        return o
    par = {f["cle"]: f for f in ma["faits"]}
    ls = await M9.relier(appel, ma, raison=raison)
    print(f"{em} : {len(ma['faits'])} faits, {len(ma['cases'])} cases, {len(ls)} liens, {usd:.4f} $")
    for x in ls:
        f = par[x.fait]
        print(f"- {x.poids} {x.accord:.0%} {x.nature}{" ÉCARTÉ" if x.ecarte else ""} | {x.nom[:60]} | {x.sens} | n° {f['rang']} {f['quoi'][:90]} : {f['publie'][:40]} (+{len(x.semblables)}) | {x.mecanisme[:260]}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
