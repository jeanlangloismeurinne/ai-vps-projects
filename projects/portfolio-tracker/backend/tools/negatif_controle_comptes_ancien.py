"""TEST NÉGATIF de `controle_comptes_ancien.py` (M4 C3). LECTURE SEULE.

Relit les vrais comptes classés et le vrai document, puis fait varier les ENTRÉES du contrôle (jamais la
base) : chaque mutation doit produire au moins un écart INEXPLIQUÉ, pour la bonne raison (la case visée).
Le témoin (aucune mutation) doit rester à 0 écart inexpliqué — sinon les mutations ne prouvent rien.

    bash tools/negatif_controle_comptes_ancien.sh
"""
from __future__ import annotations

import asyncio
import copy
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncpg  # noqa: E402

import controle_comptes_ancien as T  # noqa: E402


def _ecarts(comptes, socle):
    return [(cle, txt) for s, cle, txt in T.comparer(comptes, socle) if s == T.ECART]


def _case(comptes, ligne, per):
    return next(c for c in comptes["cases"] if c["ligne"] == ligne and c["periode"] == per)


async def main() -> int:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"].replace("+asyncpg", ""))
    try:
        async with conn.transaction(readonly=True):
            vue = await T.M4.vue_ecran(T.M4.depot_base(conn), "NVDA")
            comptes = vue["etablissement"]["comptes"]
            faits, cik = T._faits(await T.R.lire_contenu(T.R.depot_base(conn), comptes["document"]))
    finally:
        await conn.close()
    g = T.SC.charger_gabarit()
    socle = T.SC.reconstituer(faits, g, reclassements=T.SC.charger_reclassements(cik, g))
    ok = fail = 0

    def attendre(nom, comptes_mut, socle_mut, vise, rouge=True):
        nonlocal ok, fail
        e = _ecarts(comptes_mut, socle_mut)
        bon = (bool(e) and (vise is None or any(c == vise for c, _ in e))) if rouge else not e
        print(f"{'ok  ' if bon else 'FAIL'} {nom} — {len(e)} écart(s) inexpliqué(s)"
              + (f", dont {e[0][0]}" if e else ""))
        ok, fail = ok + bon, fail + (not bon)

    attendre("témoin : les vraies entrées ne font aucun écart inexpliqué", comptes, socle, None, rouge=False)

    m = copy.deepcopy(comptes)
    _case(m, "chiffre_affaires", "FY2026-01-25")["valeur"] += 1e6
    attendre("chiffre d'affaires décalé d'1 M$ (aucune explication ne s'applique)", m, socle,
             ("chiffre_affaires", "FY2026-01-25"))

    m = copy.deepcopy(comptes)
    _case(m, "autres_actifs_courants", "B2026-01-25")["valeur"] += 1e6
    attendre("autres actifs courants décalés d’1 M$ : l’écart n’est la contrepartie d’aucun titre", m, socle,
             ("autres_actifs_courants", "B2026-01-25"))

    titres = T._titres(comptes, socle)
    print("   bilans où les titres diffèrent :", {k: (v["non_lu"], sorted(v["separes_par_rapport"]),
                                                     round(v["non_rapproches"] / 1e6)) for k, v in titres.items()})
    m = copy.deepcopy(comptes)
    m["manques"] = [x for x in m["manques"] if x.get("objet") != "titres_non_lus"]
    m["participations"] = []
    attendre("ni manque ni relevé de titres : les écarts de titres ne sont plus excusés", m, socle, None)

    nr = next((k for k, v in titres.items() if v["non_rapproches"] and not v["non_lu"]), None)
    m = copy.deepcopy(comptes)
    for x in m["participations"]:
        if nr and "B" + x["instant"] == nr and x["decision"] != "separe":
            x["montant"] = 1.0
    attendre(f"montants non rapprochés réduits à 1 au bilan {nr} : ils n'excusent plus l'écart", m, socle,
             ("sans sujet", "") if nr is None else next((l, nr) for l in titres[nr]["ecarts"]))

    # Sans sujet dans les données (aucun bilan de ce genre), la mutation ne prouve rien : FAIL, jamais un saut.
    sp = next(((k, l) for k, v in titres.items() for l in sorted(v["separes_par_rapport"]) if l in v["ecarts"]),
              None)
    m = copy.deepcopy(comptes)
    for x in m["participations"]:
        if sp and "B" + x["instant"] == sp[0] and x["decision"] == "separe":
            x["vers"] = "ailleurs"
    attendre(f"séparation par le rapport effacée ({sp}) : la ligne de titres n'est plus excusée", m, socle,
             (sp[1], sp[0]) if sp else ("sans sujet", ""))

    m = copy.deepcopy(comptes)
    _case(m, "tresorerie", "B2026-01-25")["etat"] = "compte_zero"
    _case(m, "tresorerie", "B2026-01-25")["valeur"] = None
    attendre("trésorerie lue comme « comptée zéro » (zéro ≠ valeur déposée)", m, socle,
             ("tresorerie", "B2026-01-25"))

    print(f"BILAN négatif C3 : {ok} ok, {fail} FAIL")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
