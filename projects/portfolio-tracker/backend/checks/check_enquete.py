"""L'enquête sur une ligne (`recherche.enquete`) : comptes, base et carnet mis en forme pour le calcul. Hors ligne ; `negatif_enquete.sh`.

  [Q1] le point de départ : dernier trimestre publié ; à défaut la base ; aucune base pour une ligne qui vient de naître
  [Q2] ce que le modèle lit : le publié et ses jours, volume du marché distingué, prévision de tiers et contradiction marquées
  [Q3] les bornes : consensus en plafond, consensus × poids de la ligne et médiane des tiers en repères
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.calcul import contrat as CA  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.recherche import enquete as Q  # noqa: E402

B = Bilan()
L, LE = ("alpha", "un"), "2026-12-23"


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


T = [("T1", "2026-01-26", "2026-04-26"), ("T2", "2026-04-27", "2026-07-26"), ("T3", "2026-07-27", "2026-10-25")]


def classeur(ventes, consensus=None, total=None):
    cols = [N(id=i, genre="trimestre", debut=a, fin=b) for i, a, b in T]
    cases = [N(ligne=L, variable=Q.VENTES, colonne=c, central=v) for (c, _, _), v in zip(T, ventes) if v is not None]
    r = Q.referentiel()["repere"]
    if consensus:
        cases.append(N(ligne=tuple(r["ligne"]), variable=r["consensus"], colonne="A2", bas=consensus * .9, central=consensus, haut=consensus * 1.1))
    lg = N(cle=L, nom="Alpha un", parent=None)
    return N(colonnes=cols, cases=cases, colonnes_publiees=lambda: cols, ligne=lambda x: lg if x == L else None, raccords=[N(colonne="T3", total=total)],
             case=lambda li, v, c: next((x for x in cases if (x.ligne, x.variable, x.colonne) == (tuple(li), v, c)), None))


def fait(phrase, ecrit, doc, **kw):
    r = {"quoi": "ventes", "perimetre": "net", "debut": "2026-07-27", "fin": "2026-10-25", "statut": "realise", "portee": "societe", "lignes": [list(L)], "unite": "$",
         "nature": "sur_une_periode", "echelle": "million", "ecrit": ecrit, **kw}
    return CN.etablir(r, emetteur="X", lignes_connues=(L,), le=LE, preuve=CN.Preuve(doc, f"https://ex.test/{doc}", "2026-11-30", "societe", kw.get("qui", ""), phrase, phrase))


async def carnet(*fs):
    d = CN.DepotMemoire()
    for f in fs:
        await CN.noter(d, f)
    return await CN.lire(d, "X", le=LE, ligne=L)


VIDE = asyncio.run(carnet())
BASE = CN.Base("X", L, ("k",), (), 9e8, 1e9, 1.1e9, "2026-07-01", "2026-09-30", "segment moins produits", "systeme", LE)
g1 = Q.grandeurs(classeur([43e9, 48.7e9, 60.1e9]), VIDE, BASE, L, le=LE)
chk(lambda: [(x.fin, x.source) for x in g1 if x.depart] == [("2026-10-25", CA.COMPTES)], "[Q1] on part du dernier trimestre publié, pas de la base")
chk(lambda: [round(x.central, 3) for x in g1 if x.unite == "croissance"] == [.133, .234], "[Q1] les croissances d'un trimestre sur l'autre sont calculées")
chk(lambda: [(x.debut, x.fin, round(x.central / 1e9)) for x in g1 if x.source == CA.CALCULE] == [("2026-01-26", "2026-12-31", 211)], "[Q1] l'année en cours dit la période qu'elle couvre")
g2 = Q.grandeurs(classeur([None, None, None]), VIDE, BASE, L, le=LE)
chk(lambda: [(x.central, x.source) for x in g2] == [(1e9, CA.BASE)] and g2[0].depart, "[Q1] sans ventes publiées, la base est le point de départ")
chk(lambda: Q.grandeurs(classeur([0, 0, 198e6]), VIDE, BASE, L, le=LE) == (), "[Q1] une ligne qui vient de naître n'a ni rythme publié ni base")
FS = (fait("More than 5,000 patients received it.", "5,000", "d1", quoi="patients servis", unite="unités", echelle="unite", debut="2026-08-26", fin="2026-09-30"),
      fait("41,000 patients per year.", "41,000", "d2", quoi="malades", unite="unités/an", nature="a_une_date", echelle="unite", portee="monde", debut="", fin="", lignes=[]),
      fait("We expect $900.0 million in 2027.", "900.0", "d3", quoi="prévision", statut="prevu", debut="2027-01-01", fin="2027-12-31", prevoit_ses_ventes=True, qui="Banque A"),
      fait("Sales $80.0 million.", "80.0", "d4", quoi="ventes totales"), fait("Sales $70.0 million.", "70.0", "d5", quoi="ventes totales"))
CR = asyncio.run(carnet(*FS))
g3 = {x.quoi.split(" — ")[0].replace("[CONTREDIT par un autre fait du carnet] ", "! "): x for x in Q.grandeurs(classeur([None] * 3), CR, None, L, le=LE)}
chk(lambda: "publié : 5,000 unités sur 36 jours" in g3["patients servis"].quoi and dict(g3["patients servis"].dimension) == {"unite": 1, "an": -1}, "[Q2] le publié et ses jours restent sous les yeux")
chk(lambda: dict(g3["malades"].dimension) == {"unite": 1, "an": -1, "marche": 1}, "[Q2] un volume du marché se distingue de ce que la société sert")
chk(lambda: g3["prévision"].genre == CA.PREVISION and g3["malades"].genre == CA.FAIT, "[Q2] la prévision d'un tiers est marquée")
chk(lambda: sum(k.startswith("! ") for k in g3) == 1 and sum("CONTREDIT" in x.quoi for x in Q.grandeurs(classeur([None] * 3), CR, None, L, le=LE)) == 2, "[Q2] deux faits contradictoires sont marqués tous les deux")
b1 = Q.bornes(classeur([43e9, 48.7e9, 60e9], 700e9, 120e9), CR, L, "A2", "2028-01-25")
chk(lambda: [(b.sens, b.ferme, round(b.valeur / 1e9, 1)) for b in b1] == [("plafond", True, 770.0), ("repere", False, 350.0), ("repere", False, .9)], "[Q3] consensus en plafond ferme, poids de la ligne et tiers en repères")
chk(lambda: [b.sens for b in Q.bornes(classeur([1e9] * 3, 700e9, 120e9), CR, L, "A2", "2026-12-31")] == ["plafond", "repere"], "[Q3] la prévision d'une autre année n'est pas un repère")
q = Q.question(classeur([1e9] * 3), L, "2028-01-25", raison_sociale="X", le=LE)
chk(lambda: (q.debut, q.fin) == ("2027-01-26", "2028-01-25") and "3.5 trimestres" in q.texte, "[Q1] la question dit sa fenêtre et la distance à couvrir")
sys.exit(B.summary())
