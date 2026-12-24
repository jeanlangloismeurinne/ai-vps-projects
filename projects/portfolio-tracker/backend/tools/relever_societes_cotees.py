"""Refaire la table des sociétés cotées (module « Comparables ») : ventes, marge d'exploitation et recherche de toutes les sociétés déposant à la SEC, année par année, avec
leur code d'industrie et leurs anciens noms. Public et gratuit (≈ 170 lectures de tables et une par société, ≈ 10 min, une fois l'an, après les rapports annuels).

    bash tools/relever_societes_cotees.sh

Trois défauts de la première table, constatés le 2026-12-24 : une société sous plusieurs numéros (Broadcom, quatre fois) ; une branche cédée prise pour une chute des ventes
(Hewlett Packard Enterprise, −48 %) ; pas de marge pour qui ne dépose pas de résultat d'exploitation (Lilly, Merck, Pfizer).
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
AVANT_IMPOT = ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments")
INTERETS = ("InterestExpense", "InterestExpenseNonoperating")
CEDE = ("DisposalGroupIncludingDiscontinuedOperationRevenue", "IncomeLossFromDiscontinuedOperationsNetOfTax", "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity")
PREMIERE, SEUIL = 2009, 1e9


def reunir(brut: dict[int, dict[int, list]]) -> dict[int, list[int]]:
    """Les numéros d'une même société : les mêmes ventes ET le même résultat, au dollar près, une même année. Rend numéro retenu (le plus récent) → tous ses numéros."""
    chef: dict[int, int] = {k: k for k in brut}

    def tete(k: int) -> int:
        while chef[k] != k:
            k = chef[k]
        return k
    vus: dict[tuple, int] = {}
    for k, y in brut.items():
        for an, (v, o, *_) in y.items():
            if o is None:
                continue
            autre = vus.setdefault((an, v, o), k)
            if tete(autre) != tete(k):
                chef[tete(k)] = tete(autre)
    groupes: dict[int, list[int]] = {}
    for k in brut:
        groupes.setdefault(tete(k), []).append(k)
    return {max(ks, key=lambda k: (max(brut[k]), len(brut[k]), -k)): ks for ks in groupes.values()}


async def main(sortie: str) -> None:
    from app.modules.recueil.adaptateurs.transport import TransportReel
    t, noms = TransportReel(), {}
    brut: dict[int, dict[int, list]] = {}

    async def lire(concept: str, an: int) -> dict[int, float]:
        for essai in range(3):
            r = await t.lire(f"https://data.sec.gov/api/xbrl/frames/us-gaap/{concept}/USD/CY{an}.json")
            if r.statut in (200, 404):
                break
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
        v, o, rd, ai, i, cede = [await ensemble(c, an) for c in (VENTES, RESULTAT, RECHERCHE, AVANT_IMPOT, INTERETS, CEDE)]
        for k, x in v.items():
            if x >= SEUIL:
                approche = ai[k] + max(i.get(k, 0.0), 0.0) if k in ai else None
                brut.setdefault(k, {})[an] = [x, o.get(k), max(rd.get(k, 0.0), 0.0), approche, int(bool(cede.get(k)))]
        print(an, sum(an in y for y in brut.values()), flush=True)
    for y in brut.values():                    # le résultat d'exploitation, ou, s'il n'est JAMAIS déposé, celui d'avant impôt et intérêts : jamais un mélange des deux
        if all(x[1] is None for x in y.values()):
            for x in y.values():
                x[1] = x[3]
    groupes = reunir(brut)
    print(len(brut), "numéros,", len(groupes), "sociétés", flush=True)

    async def fiche(k: int) -> tuple[int, dict]:
        for essai in range(3):
            r = await t.lire(f"https://data.sec.gov/submissions/CIK{k:010d}.json")
            if r.statut == 200:
                d = json.loads(r.contenu)
                return k, {"sic": str(d.get("sic") or ""), "metier": str(d.get("sicDescription") or ""), "noms": [d.get("name") or ""] + [x["name"] for x in d.get("formerNames") or ()], "titres": d.get("tickers") or []}
        raise SystemExit(f"fiche {k} : réponse {r.statut} — la table serait trouée, rien n'est écrit")
    fiches: dict[int, dict] = {}
    tous = list(brut)
    for n in range(0, len(tous), 40):
        fiches |= dict(await asyncio.gather(*(fiche(k) for k in tous[n:n + 40])))
        if n % 400 == 0:
            print("fiches", n, flush=True)
    societes, metiers = {}, {}
    for k, ks in groupes.items():
        y: dict[int, list] = {}
        for j in sorted(ks, key=lambda j: (max(brut[j]), j)):     # la plus récente dit le dernier mot
            y |= brut[j]
        f = fiches[k]
        sic = f["sic"] or next((fiches[j]["sic"] for j in ks if fiches[j]["sic"]), "")
        metiers[sic] = f["metier"] or metiers.get(sic, "")
        autres = sorted({n for j in ks for n in [noms.get(j, ""), *fiches[j]["noms"]] if n} - {noms[k]})
        societes[str(k)] = {"nom": noms[k], "aussi": autres, "titres": f["titres"][:2], "sic": sic,
                            "ans": {str(a): [round(x[0] / 1e6), None if x[1] is None else round(x[1] / x[0], 3), round(x[2] / x[0], 3), x[4]] for a, x in sorted(y.items())}}
    corps = {"source": "SEC, data.sec.gov (us-gaap, exercices complets ; fiches des déposants)", "releve_le": date.today().isoformat(), "seuil_de_ventes_usd": SEUIL,
             "_lignes": "numéro → nom, autres noms, code d'industrie (SIC), année civile → [ventes en M$, marge d'exploitation (null : non déposée), recherche ÷ ventes, 1 si une branche cédée est déclarée]",
             "metiers": metiers, "societes": societes}
    Path(sortie).write_text(json.dumps(corps, ensure_ascii=False, separators=(",", ":")).replace("\u00a0", " ").replace('}},"', '}},\n"') + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
