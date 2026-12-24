"""Refaire la table des sociétés cotées (M9, la durée) : ventes, marge d'exploitation et recherche de toutes les sociétés déposant à la SEC, année par année.
Public et gratuit (≈ 100 lectures de data.sec.gov, une fois l'an, après les rapports annuels). Écrit le fichier donné ; le relire (`git diff --stat`) avant de le ranger.

    bash tools/relever_societes_cotees.sh /sortie/societes_cotees.json
"""
from __future__ import annotations

import asyncio
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
VENTES = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet")
RESULTAT, RECHERCHE = ("OperatingIncomeLoss",), ("ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost")
PREMIERE, SEUIL = 2009, 1e9


async def main(sortie: str) -> None:
    from app.modules.recueil.adaptateurs.transport import TransportReel
    t, noms, table = TransportReel(), {}, {}

    async def lire(concept: str, an: int) -> dict[int, float]:
        r = await t.lire(f"https://data.sec.gov/api/xbrl/frames/us-gaap/{concept}/USD/CY{an}.json")
        if r.statut == 404:                    # le concept n'existait pas, ou plus, cette année-là
            return {}
        if r.statut != 200:
            raise SystemExit(f"{concept} {an} : réponse {r.statut} — la table serait trouée, rien n'est écrit")
        out = {}
        for x in json.loads(r.contenu)["data"]:
            noms[x["cik"]] = x["entityName"]
            out[x["cik"]] = max(out.get(x["cik"], float("-inf")), float(x["val"]))
        return out

    async def ensemble(concepts: tuple[str, ...], an: int) -> dict[int, float]:
        out: dict[int, float] = {}
        for c in concepts:                     # plusieurs concepts pour les ventes : le total est le plus grand
            for k, v in (await lire(c, an)).items():
                out[k] = max(out.get(k, float("-inf")), v)
        return out
    for an in range(PREMIERE, date.today().year):
        v, o, rd = await ensemble(VENTES, an), await ensemble(RESULTAT, an), await ensemble(RECHERCHE, an)
        for k, x in v.items():
            if x >= SEUIL:
                table.setdefault(k, {})[an] = [round(x / 1e6), None if k not in o else round(o[k] / x, 3), round(max(rd.get(k, 0.0), 0.0) / x, 3)]
        print(an, sum(an in y for y in table.values()), flush=True)
    corps = {"source": "SEC, data.sec.gov/api/xbrl/frames (us-gaap, exercices complets)", "releve_le": date.today().isoformat(), "seuil_de_ventes_usd": SEUIL,
             "_lignes": "société → année civile → [ventes en M$, marge d'exploitation (null : non déposée), recherche ÷ ventes]", "societes": {noms[k]: {str(a): x for a, x in sorted(y.items())} for k, y in sorted(table.items())}}
    Path(sortie).write_text(json.dumps(corps, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
