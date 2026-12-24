"""Essai de M9, lot 3 : si la thèse est fausse, quelle cause, quels jugements, quel effet. Lecture seule ; ≈ 0,01 $.

    bash tools/mesurer_scenarios.sh RVMD
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main(em: str) -> None:
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.emetteurs import contrat as E
    from app.modules.etude import contrat as T
    from app.modules.jugements import contrat as M9
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    le = date.today().isoformat()
    async with get_db_session() as c:
        ds, vue = M8.depots_de_la_page(c), await T.classeur_du_dossier(T.monde_en_base(c), em)
        page, matiere = (await M8.page_de_synthese(ds, vue, le=le))["page"], await M8.matiere_a_eprouver(ds, vue, le=le)
        raison = (await E.lire_fiche(E.depot_base(c), em)).raison_sociale
    journal = M9.depot_des_passages()               # en mémoire : rien n'entre au journal réel
    fin = await M9.chercher_les_scenarios(journal, em, page, matiere, R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), raison=raison, le=le)
    async with get_db_session() as c:
        s = await M9.scenarios(journal, em, page, matiere, lambda jeux: M8.pages_corrigees(M8.depots_de_la_page(c), vue, jeux, le=le))
    await close_pool()
    print(f"## {em} : {fin['issue']} {fin['motif']} {fin['usd']:.4f} $ ; {len(fin['contenu'])} causes tenues, {len(s['scenarios'])} montrées, {s['a_refaire']} à refaire")
    for x in s["scenarios"]:
        print(f"\n- {x['cause']}\n  signe : {x['signe']}\n  faits : " + " ; ".join(f"n° {f['rang']} {f['quoi'][:80]} : {f['publie'][:30]}" for f in x["faits"]))
        print(f"  perte {x['perte'] / 1e9:.2f} Md/an, à venir {x['perte_a_venir'] / 1e9:.2f} ; espérance {x['espere'][0] / 1e9:.2f} → {x['espere'][1] / 1e9:.2f} ; caisse {x['caisse']} ; à lever {x['a_lever']}")
        print("  résultat " + " | ".join(f"{c} {a / 1e9:.2f}→{b / 1e9:.2f}" for c, (a, b) in x["resultat"].items()))
        for t in x["touches"]:
            print(f"    {t['sens']} {t['accord']:.0%} {t['nom'][:45]} — {t['quoi'][:70]} : {list(t['valeurs'].values())[-1]} | {t['mecanisme'][:150]}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
