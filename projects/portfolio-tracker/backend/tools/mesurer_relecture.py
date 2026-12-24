"""Essai de la seconde lecture sur les faits des carnets : les rayés pour mauvaise étiquette doivent être vus, les autres laissés. Lecture seule.

    bash tools/mesurer_relecture.sh RVMD [--rayes-seulement] [--rangs=12,34]
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main(em: str, rayes: bool, rangs: set[int]) -> None:
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.carnet import contrat as CN
    from app.modules.carnet import coeur as CC
    from app.modules.recherche import relecture as RL
    from app.modules.recherche.coeur import referentiel
    from app.modules.recueil import contrat as R
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as c:
        notes = await CN.depot_base(c).notes(em)
    await close_pool()
    rat = {n["cle"]: n["contenu"]["motif"] for n in notes if n["genre"] == CN.RATURE}
    fs = {n["cle"]: (n["rang"], CC._depuis(n["contenu"])) for n in notes if n["genre"] == CN.FAIT and (not rangs or n["rang"] in rangs) and (not rayes or n["cle"] in rat)}
    m, usd = R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), 0.0

    async def appel(consigne: str, message: str, t: float) -> Any:
        nonlocal usd
        o, d = await m.completer(modele=referentiel()["enquete"]["modele"], consigne=consigne, message=message, temperature=t, max_jetons=16000)
        usd += d.total_usd
        return o
    v = await RL.relire(appel, [f for _, f in fs.values()])
    for k, (r, f) in fs.items():
        verdict, dit = v.get(k, ("SANS RÉPONSE", ""))
        if k in rat or verdict != RL.CONFORME:
            print(f"{'RAYÉ ' if k in rat else 'vivant'} {r:>5} {verdict:<18} {f.quoi[:90]} | {f.publie} | dit : {dit[:170]}" + (f" | RATURE : {rat[k][:90]}" if k in rat else ""))
    print(f"{em} : {len(fs)} faits, {sum(k in rat for k in fs)} rayés dont {sum(k in rat and v.get(k, ('',))[0] not in (RL.CONFORME, '') for k in fs)} vus ; "
          f"{sum(k not in rat and v.get(k, ('',))[0] not in (RL.CONFORME, '') for k in fs)} vivants contestés ; {usd:.4f} $")


if __name__ == "__main__":
    o = dict(x[2:].partition("=")[::2] for x in sys.argv[2:] if x.startswith("--"))
    asyncio.run(main(sys.argv[1], "rayes-seulement" in o, {int(x) for x in o.get("rangs", "").split(",") if x}))
