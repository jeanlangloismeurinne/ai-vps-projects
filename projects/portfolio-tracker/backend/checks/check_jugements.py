"""M9 lot 1, l'argent : le plan se finance-t-il, et la dilution retenue est-elle la sienne ? Hors ligne ; `negatif_jugements.sh`.

  [J1] les flux : ce qui ne sort pas de caisse est rajouté, un impôt ne se paie que sur un bénéfice, l'année entamée compte pour ce qui reste
  [J2] le besoin : une réserve d'avance ; au bas, les dépenses en montant ne baissent pas avec les ventes
  [J3] l'objection : elle nomme sa case, ce que l'enquête y a mis et ce que le plan demande ; un petit écart ne se dit pas ; un racheteur non plus
  [J4] ce qui empêche de conclure est nommé ; aucune valeur inventée
  [J6] le cours : daté, dans la monnaie des comptes, sinon rien et pourquoi ; relevé par la collecte
  [J7] ce que l'écran reçoit : une objection porte les corrections de M8 qui la soldent, et l'aperçu le montre
  [J8] les faits oubliés : quatre réponses sur cinq, hors de ce que la case a vu — ce fait, ou le même chiffre d'une autre source
  [J9] le journal : un passage à la fois, sous plafond, un échec noté ; un lien se solde quand la case a vu le fait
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
chk(lambda: any(x.nature == J.CONSTAT and "91 M$" not in x.mecanisme and "dès 2027-12" in x.mecanisme and "bas" in x.condition for x in s.jugements), "[J3] et le constat le dit, avec sa condition")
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
hyp = R.HypothesesRangees(1, E.E, E.LE, {"faits": ["z"], "hypotheses": [{"nom": li[1], "ligne": list(li), "variable": va, "valeurs": [{"colonne": x.id, "bas": v * .9, "central": v, "haut": v * 1.1} for x in col]} for li, va, v in postes + [(("#societe", "actions"), "dilution_nette", -.01)]]})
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

# ── [J6] ──
from types import SimpleNamespace as N  # noqa: E402
from app.modules.jugements import bourse  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil.adaptateurs.bourse import Bourse  # noqa: E402


def yahoo(prix=183.29, monnaie="USD", quand=1798059600):
    return json.dumps({"chart": {"result": [{"meta": {"currency": monnaie, "symbol": "RVMD", "regularMarketTime": quand, "regularMarketPrice": prix}}], "error": None}}).encode()


chk(lambda: bourse.lire(yahoo(), "USD") == (J.Cours(183.29, "2026-12-23"), "") and bourse.lire(yahoo(), "")[0] is not None, "[J6] le cours et sa séance")
chk(lambda: bourse.lire(yahoo(monnaie="EUR"), "USD")[0] is None and "EUR" in bourse.lire(yahoo(monnaie="EUR"), "USD")[1], "[J6] un cours dans une autre monnaie n'est pas rapproché, et c'est dit")
chk(lambda: bourse.lire(yahoo(2450., "GBp"), "GBP")[0].valeur == 24.5, "[J6] une place qui cote en centièmes")
chk(lambda: bourse.lire(b"{}", "USD") == (None, "le cours rangé est illisible"), "[J6] une réponse illisible n'est pas un cours")


class Reseau:
    def __init__(self, lu):
        self.lu, self.vues = lu, []

    async def lire(self, adresse):
        self.vues.append(adresse)
        return self.lu


def relever(lu, *cotations):
    r = Reseau(lu)
    t = asyncio.run(Bourse().chercher(AD.Appel(N(genre="cours_de_bourse", emetteur="SU"), N(cotations=[N(place=p, symbole=x) for p, x in cotations]), {}, r, None, None, "2026-12-24")))
    return t, r


chk(lambda: "SU.PA" in relever(AD.Lu(200, yahoo()), ("Euronext Paris", "SU"))[1].vues[0] and len(relever(AD.Lu(200, yahoo()), ("NASDAQ", "RVMD"))[0].trouves) == 1, "[J6] le symbole de SA place")
chk(lambda: relever(AD.Lu(200, yahoo()))[0].raison == "non_applicable" and relever(AD.Lu(200, b'{"chart": {"result": [{"meta": {}}]}}'), ("NYSE", "X"))[0].raison == "illisible", "[J6] non cotée : non applicable ; une réponse sans cours n'est pas rangée")

# ── [J7] ──
brut = {"monnaie": "$", "rang": 127, "annees": [{"id": x.id, "fin": x.fin, "ventes": list(x.ventes), "couts": {k_: [u, list(t)] for k_, (u, t) in x.couts.items()}, "dilution": list(x.dilution), "part_a_courir": 1.0} for x in p0.annees],
        "tresorerie": 500., "tresorerie_le": "2026-09-30", "fonds_de_roulement": 10., "actions": 100., "hors_du_plan": []}
e = J.eprouver({"plan": brut}, COURS)
cor = e["jugements"][0]["corrections"]
chk(lambda: [(x["genre"], x["rang"], x["jugement"], x["annees"]) for x in cor] == [("societe", 127, "dilution_nette", [a_]) for a_ in ("A1", "A2", "A3")] and all(len(x["motif"]) >= 10 for x in cor), "[J7] une objection porte ses corrections, une par année, motivées")
from app.modules.recherche import correction as CO  # noqa: E402
hs = R.HypothesesRangees(127, "X", "2026-12-24", {"hypotheses": [{"ligne": ["#societe", "actions"], "variable": "dilution_nette", "appui": "", "calculees": [], "valeurs": [{"colonne": a_, "bas": .03, "central": .05, "haut": .08} for a_ in ("A1", "A2", "A3")]}]})


def soldee():
    corrige = CO.corriger_hypotheses(hs, k, [CO.lire(json.loads(json.dumps(x))) for x in cor])
    apres = {v_["colonne"]: [v_["bas"], v_["central"], v_["haut"]] for v_ in corrige.contenu["hypotheses"][0]["valeurs"]}
    return J.eprouver({"plan": {**brut, "annees": [{**x, "dilution": apres[x["id"]]} for x in brut["annees"]]}}, COURS)["jugements"] == []


chk(soldee, "[J7] acceptées telles quelles par M8, elles soldent l'objection")
chk(lambda: J.eprouver({"plan": None}, COURS) is None and any("aucun cours relevé" in x for x in J.eprouver({"plan": brut}, None, "aucun cours relevé")["manques"]), "[J7] sans plan : rien ; sans cours : la raison est à l'écran")

# ── [J8] ──
from app.modules.jugements import liens as L  # noqa: E402
from app.modules.jugements import passages as PS  # noqa: E402


def f_(cle, valeur, mesure=("$", 1), fin="2026-10-25", quoi="q", aux=False):
    return {"cle": cle, "rang": int(cle[1:]), "quoi": quoi, "perimetre": "p", "publie": f"{valeur:g} $", "periode": "x", "prevu": False, "valeur": valeur, "aux_comptes": aux, "debut": "", "fin": fin,
            "mesure": [list(mesure)], "phrase": "la phrase", "publie_le": "2026-11-20", "adresse": "https://ex.test"}


MAT = {"monnaie": "$", "cases": [{"groupe": "ventes:a|b", "ligne": ["a", "b"], "variable": "ventes", "nom": "ventes de A"}, {"groupe": "societe", "ligne": ["#couts", "cout_des_ventes"], "variable": "part", "nom": "coût des ventes"}],
       "faits": [f_("k1", 390.), f_("k2", 7.), f_("k3", 390.5, fin=""), f_("k4", 12., aux=True), f_("k5", 5.)], "vus": {"ventes:a|b": ["k1", "k5"], "societe": ["k5"]}}
MECA = "un engagement d'achat oblige la société à payer"


def lien(f, c, sens="hausse", poids="notable", m=MECA, nature="exploitation"):
    return {"fait": f, "case": c, "sens": sens, "poids": poids, "mecanisme": m, "nature": nature}


def relier(*reponses, mat=MAT):
    vus = []

    async def appel(consigne, message, t):
        vus.append(message)
        return {"liens": reponses[(len(vus) - 1) % len(reponses)]}
    return asyncio.run(J.relier(appel, mat, raison="X")), vus


tous, vus_ = relier([lien("F1", "C2")])
chk(lambda: [(x.fait, x.case, x.accord) for x in tous] == [("k1", ("#couts", "cout_des_ventes"), 1.0)] and len(vus_) == 5, "[J8] un fait vu par les ventes, jamais par les coûts : relié")
chk(lambda: "12 $" not in vus_[0] and "5 $" not in vus_[0].replace("390.5 $", "") and "coût des ventes" in vus_[0], "[J8] ni un réalisé déjà aux comptes, ni un fait que tous ont vu ne se relisent")
chk(lambda: relier([lien("F1", "C1")])[0] == [], "[J8] la case qui avait ce fait sous les yeux : rien à dire")
chk(lambda: relier([lien("F3", "C1")])[0] == [] and len(relier([lien("F3", "C2")])[0]) == 1, "[J8] le même chiffre venu d'une autre source n'est pas neuf pour qui l'a vu")
chk(lambda: relier([lien("F1", "C2")], [lien("F1", "C2")], [lien("F1", "C2")], [], [])[0] == [] and len(relier(*[[lien("F1", "C2")]] * 4, [])[0]) == 1, "[J8] trois réponses sur cinq : indécis ; quatre : dit")
chk(lambda: relier([lien("F1", "C2", poids="mineur"), lien("F1", "C2", m="lié"), lien("F9", "C2"), lien("F2", "C7"), lien("F2", "C2", sens="stable"), "x"])[0] == [], "[J8] mineur, sans mécanisme, ou hors des listes : écarté")
double = relier([lien("F1", "C2"), lien("F3", "C2", sens="baisse")])[0]
chk(lambda: len(double) == 1 and len(double[0].semblables) == 1 and double[0].sens == L.INDECIS, "[J8] le même chiffre lu à la hausse et à la baisse : une fois, sens à préciser")

pret = relier([lien("F1", "C2", nature="financement"), lien("F2", "C1", nature="financement")])[0]
chk(lambda: len(pret) == 2 and all("dette" in x.ecarte for x in pret) and relier([lien("F1", "C2")])[0][0].ecarte == "", "[J8] ce qu'on rend à un prêteur n'est ni un coût des ventes ni une baisse des ventes ; un engagement d'achat reste un coût")
chk(lambda: relier([lien("F1", "C2", nature="?")])[0] == [] and relier(*[[lien("F1", "C2", nature="financement")]] * 2, [lien("F1", "C2")])[0][0].nature == "financement", "[J8] la nature se dit dans une liste fermée, à la majorité")

# ── [J9] ──
from dataclasses import asdict  # noqa: E402


def journal(travaux, le="2026-12-24", t0=1000.0):
    d, out = J.depot_des_passages(), []

    async def m():
        for nature, trav, h in travaux:
            try:
                out.append(await PS.mener(d, "X", nature, MAT, trav, le=le, horloge=lambda h=h: t0 + h))
            except PS.PassageRefuse as exc:
                out.append(str(exc))
        return await d.passages("X")
    return asyncio.run(m()), out


async def bon():
    return [asdict(tous[0])], .01


async def cher():
    return [], .31


async def rate():
    raise RuntimeError("modèle muet")
ps, _ = journal([("liens", bon, 0)])
et = PS.etat(ps, MAT, maintenant=1001.)
chk(lambda: [p["issue"] for p in ps] == ["commence", "fait"] and et["a_jour"] and et["en_cours"] == "" and et["liens"][0]["dit"] == "q" and et["liens"][0]["rejugeable"] and et["usd"] == .01, "[J9] début et fin notés ; le lien se lit avec sa phrase")
chk(lambda: PS.aussi(et["liens"]) == {"k1": [("#couts", "cout_des_ventes")]}, "[J9] ce que M8 doit rejuger, et avec quel fait")
vu_ = {**MAT, "vus": {**MAT["vus"], "societe": ["k5", "k1"]}}
chk(lambda: (PS.etat(ps, vu_, maintenant=1001.)["liens"], PS.etat(ps, vu_, maintenant=1001.)["soldes"], PS.etat(ps, vu_, maintenant=1001.)["a_jour"]) == ([], 1, False), "[J9] la case a vu le fait : soldé")
chk(lambda: PS.etat(ps, {**MAT, "faits": MAT["faits"][1:]}, maintenant=1001.)["liens"] == [], "[J9] un fait rayé emporte son lien")
debut = [{**ps[0]}]
chk(lambda: PS.etat(debut, MAT, maintenant=1060.)["en_cours"] == "liens" and PS.etat(debut, MAT, maintenant=1000. + 21 * 60)["en_cours"] == "", "[J9] un passage coupé ne bloque pas pour toujours")


def deux_a_la_fois():
    d = J.depot_des_passages()

    async def m():
        await d.ajouter({**{k_: v_ for k_, v_ in ps[0].items() if k_ != "rang"}})
        try:
            await PS.mener(d, "X", "liens", MAT, bon, le="2026-12-24", horloge=lambda: 1010.)
        except PS.PassageRefuse as exc:
            return "déjà en cours" in str(exc)
        return False
    return asyncio.run(m())


chk(deux_a_la_fois, "[J9] un passage à la fois")
chk(lambda: "plafond" in journal([("liens", cher, 0), ("liens", bon, 5)])[1][1], "[J9] au plafond de la société, rien ne part")
async def prete():
    return [asdict(pret[0])], .01
epr = PS.etat(journal([("liens", prete, 0)])[0], MAT, maintenant=1001.)
chk(lambda: epr["liens"] == [] and len(epr["ecartes"]) == 1 and PS.aussi(epr["liens"]) == {}, "[J9] un financement ne se porte pas à la ligne et ne la fait pas rejuger ; il reste lisible")
pe, oe = journal([("liens", rate, 0)])
chk(lambda: pe[-1]["issue"] == "echec" and "modèle muet" in PS.etat(pe, MAT, maintenant=1001.)["echec"], "[J9] un échec se note et se lit")
mt = P.matiere(d)
chk(lambda: any(c_["groupe"] == "societe" and c_["ligne"] == ["#couts", "cout_des_ventes"] for c_ in mt["cases"]) and set(mt) == {"monnaie", "cases", "vus", "faits"}, "[J5] les cases estimées et ce que chacune avait vu, lus de l'enquête")
sys.exit(B.summary())
