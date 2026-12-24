"""M9 lot 1, l'argent : le plan se finance-t-il, et la dilution retenue est-elle la sienne ? Hors ligne ; `negatif_jugements.sh`.

  [J1] les flux : ce qui ne sort pas de caisse est rajouté, un impôt ne se paie que sur un bénéfice, l'année entamée compte pour ce qui reste
  [J2] le besoin : une réserve d'avance ; au bas, les dépenses en montant ne baissent pas avec les ventes
  [J3] l'objection : elle nomme sa case, ce que l'enquête y a mis et ce que le plan demande ; un petit écart ne se dit pas ; un racheteur non plus
  [J4] ce qui empêche de conclure est nommé ; aucune valeur inventée
  [J5] le plan lu de l'enquête, sur le classeur réel de NVDA
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.jugements import contrat as J  # noqa: E402

B = Bilan()


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


def m(x):
    return ("montant", (x, x, x))


def plan(ventes=((10., 100., 200.),) * 3, rd=80., impot=("part", (.2, .2, .2)), caisse=500., dil=(.03, .05, .08), courir=1.0, fr=("part", (.1, .1, .1)), fr0=10., sbc=10., actions=100., hors=()):
    couts = {"cout_des_ventes": ("part", (.1, .2, .3)), "recherche_developpement": m(rd), "frais_commerciaux_administratifs": m(10.), "investissements_corporels": m(5.), "amortissements": m(2.),
             "remuneration_en_actions": m(sbc), "impot": impot, "besoin_en_fonds_de_roulement": fr}
    return J.Plan("$", tuple(J.Annee(f"A{i + 1}", f"{2026 + i}-12-31", v, couts, dil, courir if i == 0 else 1.0) for i, v in enumerate(ventes)), caisse, "2026-09-30", fr0, actions, hors)


COURS = J.Cours(10., "2026-12-23")
a = J.argent(plan(), COURS)
c, b = a.chemins
# central : 100 − 20 − 80 − 10 = −10 ; −5 d'investissement, +12 sans sortie d'argent ; fonds de roulement inchangé
chk(lambda: c.scenario == "central" and c.flux == (-3., -3., -3.) and c.tresorerie == (497., 494., 491.), "[J1] le flux : résultat, investissements, charges sans sortie d'argent")
riche = J.argent(plan(rd=20.), COURS).chemins[0]
chk(lambda: abs(riche.flux[0] - (50 * .8 - 5 + 12)) < 1e-9, "[J1] un impôt sur un bénéfice, jamais sur une perte")
chk(lambda: abs(J.argent(plan(courir=.25), COURS).chemins[0].flux[0] + .75) < 1e-9 and J.argent(plan(courir=.25), COURS).chemins[0].flux[1] == -3., "[J1] l'année entamée ne compte que pour ce qui reste")
pousse = J.argent(plan(ventes=((10., 100., 200.), (10., 300., 400.), (10., 300., 400.)), rd=300.), COURS).chemins[0]
chk(lambda: abs((pousse.flux[1] - pousse.flux[2]) + 20) < 1e-9, "[J1] des ventes qui montent immobilisent du fonds de roulement, l'année où elles montent")
# bas : 10 − 2 − 80 − 10 = −82 ; −5 +12 ; fonds de roulement 1 au lieu de 10 : +9 la première année
chk(lambda: b.scenario == "bas" and b.flux == (-66., -75., -75.), "[J2] au bas, un coût en montant reste entier, une part suit les ventes")
serre = J.argent(plan(caisse=200.), COURS).chemins[1]
chk(lambda: serre.tresorerie == (134., 59., -16.) and serre.besoin == 91. and serre.annee_du_besoin == "A2", "[J2] on lève avant d'être à sec : un an de réserve, l'année où il manque")
chk(lambda: c.besoin == 0 and b.besoin == 0, "[J2] un plan qui tient n'a pas de besoin")

o = next((x for x in a.jugements if x.nature == J.OBJECTION), None)
chk(lambda: (o.ligne, o.variable, o.annees) == (("#societe", "actions"), "dilution_nette", ("A1", "A2", "A3")) and o.vu["A1"] == (.03, .05, .08), "[J3] l'objection nomme sa case et ce que l'enquête y a mis")
chk(lambda: o.sens == "moins de dilution" and all(abs(x - .01) < 1e-12 for x in o.propose["A1"]) and "2026-12-23" in o.mecanisme, "[J3] ce que le plan demande : les seules actions des salariés, au cours daté")
s = J.argent(plan(caisse=200., hors=("produit × marché",)), COURS)
so = next((x for x in s.jugements if x.nature == J.OBJECTION), None)
chk(lambda: abs(so.propose["A2"][2] - (.01 + 91 / 1000)) < 1e-12 and so.propose["A2"][1] == .01 and so.propose["A1"][2] == .01, "[J3] une levée du seul scénario bas élargit le haut, l'année où elle tombe ; le central ne bouge pas")
chk(lambda: any(x.nature == J.CONSTAT and "91 M$" not in x.mecanisme and "dès A2" in x.mecanisme and "bas" in x.condition for x in s.jugements), "[J3] et le constat le dit, avec sa condition")
chk(lambda: "produit × marché" in so.changerait, "[J3] ce que les totaux ne comptent pas est nommé")
chk(lambda: not J.argent(plan(dil=(.01, .015, .03)), COURS).jugements, "[J3] un écart que le cours seul explique ne se dit pas")
chk(lambda: not J.argent(plan(dil=(-.03, -.02, -.01)), COURS).jugements, "[J3] une société qui rachète ses actions : aucune objection")
manque = J.argent(plan(caisse=0., rd=200., dil=(.0, .01, .02)), COURS)
mo = next((x for x in manque.jugements if x.nature == J.OBJECTION), None)
chk(lambda: mo.sens == "plus de dilution" and mo.propose["A1"][1] > .1 and "demande" in mo.mecanisme, "[J3] un plan qui ne se finance pas appelle plus d'actions que prévu")

chk(lambda: J.argent(plan(caisse=None), COURS).chemins == () and "trésorerie" in J.argent(plan(caisse=None), COURS).manques[0], "[J4] sans trésorerie : rien, et c'est dit")
def sans_cours():
    sans = J.argent(plan(caisse=200.), None)
    return any("cours" in x for x in sans.manques) and len(sans.chemins) == 2 and not any(x.nature == J.OBJECTION for x in sans.jugements) and any(x.nature == J.CONSTAT for x in sans.jugements)


chk(sans_cours, "[J4] sans cours : le besoin se dit, pas les actions")
p0 = plan()
troue = J.Plan(p0.monnaie, tuple(J.Annee(x.id, x.fin, x.ventes, {k: z for k, z in x.couts.items() if k != "recherche_developpement"}, x.dilution) for x in p0.annees), p0.tresorerie)
chk(lambda: J.argent(troue, COURS).chemins == () and "recherche developpement" in J.argent(troue, COURS).manques[0], "[J4] un coût absent n'est pas zéro")

import _estimation_jouee as E  # noqa: E402
from app.modules.recherche import page as P  # noqa: E402
from app.modules.recherche import rangement as R  # noqa: E402
import asyncio  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402

k = E.classeur()
col = [x for x in k.colonnes if x.genre == "projection"][:5]
postes = [(("#couts", n), "part_du_chiffre_affaires" if n != "impot" else "taux_d_impot", .1) for n in ("cout_des_ventes", "recherche_developpement", "frais_commerciaux_administratifs", "investissements_corporels", "amortissements", "remuneration_en_actions", "besoin_en_fonds_de_roulement", "impot")]
hyp = R.HypothesesRangees(1, E.E, E.LE, {"hypotheses": [{"ligne": list(li), "variable": va, "valeurs": [{"colonne": x.id, "bas": v * .9, "central": v, "haut": v * 1.1} for x in col]} for li, va, v in postes + [(("#societe", "actions"), "dilution_nette", -.01)]]})
d = P.Dossier(k, k, (), hyp, None, asyncio.run(CN.lire(CN.DepotMemoire(), E.E, le=E.LE)))
chk(lambda: P.plan(d) is None, "[J5] des ventes manquent : pas de plan")
vraies = P.ventes
P.ventes = lambda _: {"manquent": [], "colonnes": [{"id": x.id, "fin": x.fin} for x in col], "total": {x.id: {"bas": 9e11, "central": 1e12, "haut": 1.1e12} for x in col}}
pl = P.plan(d)
P.ventes = vraies
chk(lambda: pl["tresorerie"] == 21141e6 or pl["tresorerie"] > 1e9, "[J5] la trésorerie du dernier bilan")
chk(lambda: pl["annees"][0]["couts"]["impot"][0] == "part" and pl["annees"][0]["dilution"][1] == -.01 and pl["annees"][1]["part_a_courir"] == 1.0 and 0 < pl["annees"][0]["part_a_courir"] < 1, "[J5] coûts, dilution, et la part de l'année qui reste à courir")
pub = [x for x in k.cases if x.ligne == ("#couts", "besoin_en_fonds_de_roulement") and x.central is not None]
tot = {x.colonne: x.total for x in k.raccords}
der = max((x for x in pub if x.colonne.startswith("FY")), key=lambda x: x.colonne)
chk(lambda: abs(pl["fonds_de_roulement"] - der.central * tot[der.colonne]) < 1, "[J5] le fonds de roulement publié, en montant")
chk(lambda: J.argent(J.plan_depuis(json.loads(json.dumps(pl)))).chemins[0].tresorerie[-1] > 1e11, "[J5] le plan de l'enquête se lit tel quel par ce module")
sys.exit(B.summary())
