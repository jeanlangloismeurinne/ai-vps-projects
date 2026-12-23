"""Une trajectoire jouée sur le classeur réel de NVDA (fixture), partagée par les contrôles hors ligne et en base des estimations."""
from __future__ import annotations

import json
from pathlib import Path

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.carte import contrat as m6
from app.modules.classeur import contrat as K
from app.modules.carte import serialisation as KS
from app.modules.comptes import serialisation as CS
from app.modules.recherche import releve as RV

E, LE, HYPER = "FICTIVE-ESTIMATION", "2026-12-23", ("data center", "hyperscale")
FIX = Path(__file__).resolve().parent / "fixtures" / "classeur"
FLUX = (("$", 1), ("an", -1))


def classeur(t: str = "NVDA") -> K.Classeur:
    cj = json.loads((FIX / f"carte_{t}.json").read_text(encoding="utf-8"))
    kj = json.loads((FIX / f"comptes_{t}.json").read_text(encoding="utf-8"))
    cj["carte"]["emetteur"] = kj["comptes"]["emetteur"] = E
    return K.etablir(KS.depuis_dict(m6.Carte, cj["carte"], tolerant=True), (), CS.depuis_dict(kj["comptes"]))


def fait() -> CN.Fait:
    p = "Capex will reach $800 billion in 2026."
    return CN.etablir({"quoi": "budget des clients", "perimetre": "cinq clients", "debut": "2026-01-01", "fin": "2026-12-31", "statut": "prevu", "portee": "monde", "lignes": [],
                       "unite": "$", "nature": "sur_une_periode", "echelle": "milliard", "ecrit": "800"}, emetteur=E, lignes_connues=(HYPER,), le=LE,
                      preuve=CN.Preuve("d1", "https://ex.test/d1", "2026-11-19", "cabinet_cite", "X", p, p))


def trajectoire(facteur: float = 1.0, sans: str = "") -> RV.Trajectoire:
    f = fait()
    out = []
    for col, c in (("A1", 220e9), ("A2", 355e9), ("A3", 474e9)):
        c *= facteur
        t = (CA.Grandeur("depense_recente", f.quoi, 8e11, 8e11, 8e11, FLUX, origine="F1", cles=(f.cle,)),
             CA.Grandeur("evolution_de_la_part", "part du budget", .85, 1, 1.15, (), unite="ratio", genre=CA.JUGEMENT, origine="part stable"))
        x = CA.Calcul("depense_des_clients", "budget × part", "", c * .9, c, c * 1.1, t, (("evolution_de_la_part", 1.0), ("depense_recente", 0.0)), ("part actuelle : 26 %",))
        ok = col != sans
        e = CA.Estimation((x,) if ok else (), (c * .9, c, c * 1.1) if ok else None, (), () if ok else ("aucun calcul ne tient",), (), 1)
        out.append(RV.Enquete(E, HYPER, col, CA.Question("q", FLUX, "2026-01-26", "2027-01-25"), e, e.trio, (152e9, "2026-10-25") if col == "A1" and ok else None, (), 0, (), (), (), (), "fin", .001, 0.0))
    return RV.Trajectoire(tuple(out), ("A1 → A2 : à regarder",))
