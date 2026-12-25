"""M9 lot 1, l'argent : le plan se finance-t-il, et la dilution retenue est-elle la sienne ? Hors ligne ; `negatif_jugements.sh`.

  [J1] les flux : ce qui ne sort pas de caisse est rajouté, un impôt ne se paie que sur un bénéfice, l'année entamée compte pour ce qui reste
  [J2] le besoin : une réserve d'avance ; au bas, les dépenses en montant ne baissent pas avec les ventes
  [J3] l'objection : elle nomme sa case, ce que l'enquête y a mis et ce que le plan demande ; un petit écart ne se dit pas ; un racheteur non plus
  [J15] ce qui décide : débats choisis par le code, le fait pour et le fait contre par l'accord des réponses, relus avec nos chiffres du jour
  [J14] une vraie chute, telle que le métier en a connu ; sans ventes établies, la molécule et tous ses usages
  [J13] l'argent que le plan entasse sans emploi : dit au-delà d'un cinquième de la valeur en bourse, jamais proposé
  [J4] ce qui empêche de conclure est nommé ; aucune valeur inventée
  [J6] le cours : daté, dans la monnaie des comptes, sinon rien et pourquoi ; relevé par la collecte
  [J7] ce que l'écran reçoit : une objection porte les corrections de M8 qui la soldent, et l'aperçu le montre
  [J8] les faits oubliés : quatre réponses sur cinq, hors de ce que la case a vu — ce fait, ou le même chiffre d'une autre source
  [J9] le journal : un passage à la fois, sous plafond, un échec noté ; un lien se solde quand la case a vu le fait
  [J5] le plan lu de l'enquête, sur le classeur réel de NVDA
  [J11] la durée : ce que les chiffres supposent après l'année 5, dit seulement quand la fourchette ne contient aucune usure
  [J12] la marge face au métier et à l'usure des marges exceptionnelles : la règle, sa fourchette, ce qu'elle ne sait pas ; appliquée, elle se solde
  [J10] si la thèse est fausse : une cause appuyée sur un fait, l'accord des réponses, chaque jugement au bout de SA fourchette, l'effet refait par M8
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

# [J13] l'argent sans emploi : capital 1 000 ; (200 − 40 − 20 − 10) × 0,8 − 5 + 12 = 111 par an, 333 en trois ans ; rachats bruts (10 + 20) × 3 = 90
tas = J.argent(plan(ventes=((100., 200., 300.),) * 3, rd=20., dil=(-.03, -.02, -.01), fr0=20.), COURS).jugements
chk(lambda: [(x.nature, x.sens, x.propose) for x in tas] == [(J.CONSTAT, "de l'argent sans emploi", None)] and "fait 24 % de la valeur en bourse" in tas[0].mecanisme, "[J13] l'argent que rien n'emploie se dit, rachats retenus déduits, sans rien proposer")
chk(lambda: not J.argent(plan(rd=20., caisse=900., dil=(-.03, -.02, -.01)), COURS).jugements, "[J13] la caisse d'aujourd'hui ne compte pas, seulement ce que le plan ajoute")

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
from dataclasses import asdict, replace  # noqa: E402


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

# ── [J10] ──
from app.modules.jugements import scenarios as SC  # noqa: E402


def jug(genre, ligne, jugement, vals, nom="n", quoi="q", rang=1, **kw):
    return {"genre": genre, "rang": rang, "ligne": ligne, "jugement": jugement, "nom": nom, "quoi": quoi, "unite": "part",
            "valeurs": {c_: dict(zip(("bas", "central", "haut"), t_)) for c_, t_ in vals.items()}, "effet": 1., "corrigeable": True, **kw}


VENDU = jug("ventes", ["a", "b"], "clients.part", {"A1": (.1, .2, .3), "A2": (.2, .3, .4)}, nom="ventes de A")
COUT = jug("societe", ["#couts", "cout_des_ventes"], "part_du_chiffre_affaires", {"A1": (.2, .25, .35)}, nom="coût des ventes", normal={"bas": .3, "central": .4, "haut": .5})
CHANCE_ = jug("developpement", ["c", "d"], "probabilite_de_succes", {"": (.4, .6, .8)}, nom="produit C")
PRIX_C = jug("developpement", ["c", "d"], "clients.prix", {"": (1., 2., 3.)}, nom="produit C")
FIXE = jug("ventes", ["z", ""], "x.y", {"A1": (1., 2., 3.)}, nom="ligne figée", corrigeable=False)


def page_(ventes_=100., resultat_=30., espere=6.):
    return {"tous": [VENDU, COUT, CHANCE_, PRIX_C, FIXE], "ventes": {"total": {"A1": {"bas": 1., "central": ventes_, "haut": 200.}}, "colonnes": [{"id": "A1", "fin": "2027-12-31"}]},
            "resultat": [{"colonne": "A1", "resultat": resultat_}], "developpement": [{"espere": espere}, {}], "plan": None}


CAUSE = {"cause": "le premier client de A bâtit sa propre usine, J1 en souffre", "faits": ["F1"], "signe": "un permis de construire publié"}


def scen(touches, causes=(CAUSE,)):
    """`touches` : une liste de (cause, jugement, sens) par réponse."""
    vus = []

    async def appel(consigne, message, t):
        vus.append((consigne, message))
        if consigne == SC.CAUSES:
            return {"causes": list(causes)}
        n_ = sum(c_ == SC.TOUCHES for c_, _ in vus) - 1
        return {"causes": [{"cause": s_, "touches": [{"jugement": j_, "sens": x_, "mecanisme": "parce que"}]} for s_, j_, x_ in touches[n_ % len(touches)]]}
    return asyncio.run(SC.chercher(appel, page_(), MAT, raison="X")), vus


sc, vs_ = scen([[("S1", "J1", "baisse"), ("S1", "J2", "hausse")]])
chk(lambda: [(t_["ligne"], t_["sens"]) for t_ in sc[0]["touches"]] == [(["a", "b"], "baisse"), (["#couts", "cout_des_ventes"], "hausse")] and sc[0]["faits"] == ["k1"] and "« ventes de A »" in sc[0]["cause"], "[J10] une cause, son fait, ce qu'elle touche ; aucun numéro de liste à l'écran")
chk(lambda: "ligne figée" not in vs_[0][1] and "J4" in vs_[0][1] and "J5" not in vs_[0][1] and "0.25" not in vs_[1][1], "[J10] une liste fermée de jugements corrigeables, sans leurs valeurs")
chk(lambda: scen([[("S1", "J1", "baisse")]], causes=({**CAUSE, "faits": ["F99"]}, {**CAUSE, "signe": ""}))[0] == [], "[J10] une cause sans fait de la liste, ou sans signe à guetter, ne sort pas")
un = [("S1", "J1", "baisse")]
chk(lambda: scen([un, un, un, [], []])[0] == [] and len(scen([un, un, un, un, []])[0]) == 1 and scen([[*un, ("S1", "J1", "hausse")]])[0] == [], "[J10] quatre réponses sur cinq ; un jugement dit à la hausse et à la baisse ne compte pas")
nul, bas_ = [("S1", "J3", "nul"), ("S1", "J4", "baisse")], [("S1", "J3", "baisse"), ("S1", "J4", "baisse")]


def sens_de(x):
    return [t_["sens"] for t_ in scen(x)[0][0]["touches"]]


chk(lambda: sens_de([nul]) == ["nul"], "[J10] un essai raté annule le produit : ni prix, ni date")
chk(lambda: sens_de([nul, nul, bas_, bas_, bas_]) == ["baisse", "baisse"] and scen([[("S1", "J1", "nul")]])[0] == [], "[J10] un échec dit par trop peu n'est qu'une baisse ; des ventes ne s'annulent pas ainsi")
cs_ = SC.corrections(sc[0], page_())
chk(lambda: [(x["jugement"], x["annees"], x["bas"], x["central"], x["haut"]) for x in cs_] == [("clients.part", ["A1"], .1, .1, .1), ("clients.part", ["A2"], .2, .2, .2), ("part_normative", [], .5, .5, .5),
    ("part_du_chiffre_affaires", ["A1"], .35, .35, .35)] and all(CO.lire(x) for x in cs_), "[J10] chaque jugement fixé au bout de SA fourchette, année par année, en corrections de M8")
chk(lambda: SC.corrections(scen([nul])[0][0], page_())[0]["haut"] == 0. and SC.corrections(scen([[("S1", "J3", "acquis")]])[0][0], page_())[0]["bas"] == 1., "[J10] raté : zéro ; réussi : un")
chk(lambda: SC.corrections(sc[0], {**page_(), "tous": [VENDU]}) is None, "[J10] un jugement disparu : pas de scénario inventé")


def relu(pages, contenu=None, mat=MAT):
    p_ = [{"rang": 1, "emetteur": "X", "nature": "scenarios", "vu": PS.vu_du_scenario(page_(), MAT), "issue": "fait", "motif": "", "usd": .01, "contenu": contenu or sc, "commence_a": 1000., "le": "2026-12-24"}]
    jeux_ = []

    async def refaire(jeux):
        jeux_.append(jeux)
        return pages[:len(jeux)]
    return asyncio.run(PS.etat_des_scenarios(p_, page_(), mat, refaire, maintenant=1001.)), jeux_, p_


def effet():
    es, jx, _ = relu([page_(80., 10., 2.)])
    x = es["scenarios"][0]
    return es["a_jour"] and (x["perte"], x["perte_a_venir"], x["resultat"]) == (20., 4., {"A1": [30., 10.]}) and x["touches"][0]["valeurs"]["A2"] == [.3, .2] and len(jx[0][0]) == 4


chk(effet, "[J10] l'effet vient de la page refaite par M8 ; les ventes à venir comptées à part")
chk(lambda: relu([page_(120., 50., 6.)])[0]["scenarios"] == [], "[J10] une cause qui rapporte n'est pas une thèse fausse")
chk(lambda: relu([None])[0]["a_refaire"] == 1, "[J10] une page que M8 refuse se dit à refaire")
large = {**sc[0], "touches": sc[0]["touches"][:1]}
chk(lambda: len(relu([page_(80., 10.), page_(90., 20.)], [sc[0], large])[0]["scenarios"]) == 1, "[J10] une cause déjà comprise dans un scénario plus coûteux laisse sa place")
chk(lambda: relu([page_(80., 10.)], mat={**MAT, "faits": MAT["faits"][1:]})[0]["scenarios"] == [], "[J10] le fait rayé, la cause tombe")
chk(lambda: PS.etat([{**relu([None])[2][0], "issue": "echec", "motif": "x"}], MAT, maintenant=1001.)["echec"] == "", "[J10] l'échec d'un passage de scénarios ne se lit pas comme celui des faits")

# ── [J11] ──
from app.modules.jugements import duree as DU  # noqa: E402

P3 = ("cout_des_ventes", "recherche_developpement", "frais_commerciaux_administratifs")


def loin(normal=((.26, .28, .30), (.06, .08, .10), (.01, .02, .03)), passe=(("2024-01-28", (.27, .14, .05)), ("2025-01-26", (.25, .10, .03))), fins=()):
    return {"monnaie": "$", "annees": [{"id": "A1", "ventes": [900e9, 1000e9, 1100e9], "couts": {}}], "ligne_principale": ["a", "b"], "noms": dict(zip(P3, ("coût des ventes", "recherche", "frais"))), "normal": dict(zip(P3, map(list, normal))),
            "passe": [{"fin": f, "parts": dict(zip(P3, x))} for f, x in passe], "sans_fin": list(fins)}


du, tu = DU.duree(loin())
chk(lambda: len(du) == 1 and tu == [] and du[0].nature == J.CONSTAT and du[0].ligne == ("#couts", P3[1]) and "62 %" in du[0].mecanisme and "57 % au bas" in du[0].mecanisme and "54 %" in du[0].mecanisme and "2024-01" in du[0].mecanisme
    and "80 Md$" in du[0].mecanisme and "« recherche »" in du[0].mecanisme, "[J11] même le bas de la marge de long terme dépasse une année publiée : dit, avec l'année, le coût d'y revenir et la ligne en cause")
chk(lambda: DU.duree(loin(normal=((.26, .28, .33), (.06, .08, .11), (.01, .02, .03))))[0] == [], "[J11] une fourchette qui contient déjà l'usure : rien à dire")
chk(lambda: DU.duree(loin(normal=((.26, .28, .30),)))[0] == [] and "recherche, frais" in DU.duree(loin(normal=((.26, .28, .30),)))[1][0] and "aucun exercice" in DU.duree(loin(passe=()))[1][0], "[J11] des coûts en montant, ou aucun passé : non conclu, et pourquoi")
sf = DU.duree(loin(fins=[{"ligne": ["a", "b"], "nom": "A × B", "croissance": .02, "fin": 2043.0}]))[0]
chk(lambda: sf[-1].ligne == ("a", "b") and "2043" in sf[-1].mecanisme and sf[-1].propose is None, "[J11] un produit vendu sans fin, quand le même en a une ailleurs")
chk(lambda: any(x["question"] == "duree" and x["corrections"] == [] for x in J.eprouver({"plan": {**brut, **loin(), "annees": brut["annees"]}}, COURS)["jugements"]), "[J11] à l'écran avec le reste, sans correction proposée")
pd_ = replace(d, ventes=(R.EstimationRangee(1, "X", ("m", "u"), "2026-12-24", {}),), societe=R.HypothesesRangees(1, "X", "", {"hypotheses": [{"ligne": ["m", "u"], "variable": "croissance_de_long_terme", "valeurs": [{"colonne": "", "bas": 0., "central": .02, "haut": .05}]},
              {"ligne": ["#couts", P3[0]], "variable": "part_normative", "valeurs": [{"colonne": "", "bas": .2, "central": .3, "haut": .4}]}]}),
              developpement=R.HypothesesRangees(2, "X", "", {"hypotheses": [{"ligne": [z, "v"], "variable": "fin_d_exclusivite", "valeurs": [{"colonne": "", "bas": 2041., "central": f_, "haut": 2045.}]} for z, f_ in (("m", 2043.), ("autre", 2050.))]}))
ad = P._au_dela(pd_, P._valeurs(pd_.societe))
chk(lambda: [(x["ligne"], x["fin"]) for x in ad["sans_fin"]] == [(["m", "u"], 2043.0)] and ad["normal"] == {P3[0]: [.2, .3, .4]} and len(ad["passe"]) == 3 and abs(ad["passe"][0]["parts"][P3[1]] - .1424) < 1e-3, "[J11] lu de l'enquête : le même produit seulement, le niveau normal, trois exercices publiés de NVDA")

# ── [J12] ──
from app.modules.comparables import contrat as Q  # noqa: E402
from app.modules.jugements import noir as NO  # noqa: E402

LISTE = {"le": "2026-12-24", "relue_le": "", "retenues": ["1"], "societes": [], "soi": "", "industrie": "", "industrie_dite": ""}
METIER, USURE = Q.Metier(.2, 9, 9, False, "Puces", ("RIVALE", 2017, .45)), Q.Usure(.5, 150, 10, (-.08, .06), 14, .3)


def plein(normal=((.26, .28, .30), (.06, .08, .10), (.01, .02, .03)), v5=1000e9):
    c_ = dict(zip(P3, (["part", [.26, .28, .3]], ["part", [.06, .08, .1]], ["part", [.01, .02, .03]])))
    return {**loin(normal), "annees": [{"id": f"A{i + 1}", "ventes": [.9 * x, x, 1.1 * x], "couts": c_} for i, x in enumerate((400e9, 600e9, 800e9, 900e9, v5))]}


def avec_table(f, m=METIER, u=USURE, c=(9, 0, ("G7", 2015, 1.7))):
    vraies = Q.metier, Q.usure, Q.croissances, Q.chute
    Q.metier, Q.usure, Q.croissances, Q.chute = (lambda _: m), (lambda: u), (lambda v_, n_, m_: None if m_ < 1.7 else c), (lambda _: None)
    try:
        return f()
    finally:
        Q.metier, Q.usure, Q.croissances, Q.chute = vraies


ob = avec_table(lambda: DU.duree(plein(), LISTE)[0])
chk(lambda: ob[0].nature == J.OBJECTION and ob[0].ligne == ("#couts", P3[0]) and [x.ligne[1] for x in ob[0].avec] == list(P3[1:]) and "9 comparables est de 20 %" in ob[0].mecanisme and "41 %" in ob[0].mecanisme, "[J12] au-dessus du métier et de l'usure : une objection sur les trois lignes ensemble")
prop = [x.propose[""] for x in (ob[0], *ob[0].avec)]
# juste : 20 + 0,5 × (62 − 20) = 41 ; bas 33 ; haut 47
chk(lambda: all(abs(1 - sum(t_[i] for t_ in prop) - x) < 1e-9 for i, x in ((0, .47), (1, .41), (2, .33))) and all(t_[0] <= t_[1] <= t_[2] for t_ in prop), "[J12] le central à la règle, le bas et le haut à sa dispersion")
chk(lambda: "Rivale, 45 % en 2017" in ob[0].mecanisme and "prolongé, pas observé" in ob[0].mecanisme and "prolongé" not in avec_table(lambda: DU.duree(plein(), LISTE)[0], m=Q.Metier(.2, 9, 9, False, "P", ("R", 2017, .7)))[0].mecanisme, "[J12] aucun comparable parti d'aussi haut : c'est dit")
chk(lambda: "pas encore relue" in ob[0].mecanisme and "pas encore relue" not in avec_table(lambda: DU.duree(plein(), {**LISTE, "relue_le": "2026-12-25"})[0])[0].mecanisme, "[J12] une liste que vous n'avez pas relue le dit")
chk(lambda: not [x for x in avec_table(lambda: DU.duree(plein(tuple(tuple(t_) for t_ in prop)), LISTE)[0]) if x.nature == J.OBJECTION], "[J12] appliquée, elle est soldée")
sage = avec_table(lambda: DU.duree(plein(), LISTE)[0], m=Q.Metier(.6, 9, 9, False, "P", ("R", 2017, .7)))
chk(lambda: not [x for x in sage if x.nature == J.OBJECTION and x.propose[""][1] != .28] and not [x for x in avec_table(lambda: DU.duree(plein(), LISTE)[0], m=Q.Metier(.63, 9, 9, False, "P", ("R", 2017, .7))) if x.nature == J.OBJECTION], "[J12] un central dans la fourchette n'est pas touché ; une marge sous celle du métier non plus")
chk(lambda: any("pas relevée" in x for x in avec_table(lambda: DU.duree(plein(), {**LISTE, "le": "", "retenues": []})[1])) and any("moins de huit" in x for x in avec_table(lambda: DU.duree(plein(), LISTE)[1], m=None))
    and any(x.sens == "un avantage que rien n'use" for x in avec_table(lambda: DU.duree(plein(), LISTE)[0], m=None)), "[J12] sans liste, ou trop courte : rien n'est proposé, c'est dit, et le passé de la société parle seul")
chk(lambda: any("sans précédent" in x.sens and "× 1.7" in x.mecanisme and x.ligne == ("a", "b") for x in ob) and not any("sans précédent" in x.sens for x in avec_table(lambda: DU.duree(plein(v5=600e9), LISTE)[0]))
    and not any("sans précédent" in x.sens for x in avec_table(lambda: DU.duree({**plein(), "monnaie": "€"}, LISTE)[0])), "[J12] une croissance qu'aucune n'a faite se dit ; une croissance déjà vue, ou une autre monnaie que la table, non")
paye = avec_table(lambda: J.eprouver({"plan": {**brut, **plein(), "annees": [{**y_, **{"ventes": x_["ventes"]}, "couts": {**y_["couts"], **x_["couts"]}} for y_, x_ in zip(brut["annees"], plein()["annees"])]}}, COURS, comparables=LISTE))
obj = next((x for x in paye["jugements"] if x["question"] == "duree" and x["nature"] == "objection"), {"corrections": [], "avec": []})
chk(lambda: [(x["ligne"][1], x["jugement"], x["annees"]) for x in obj["corrections"]] == [(p_, "part_normative", []) for p_ in P3] and all(CO.lire(x) for x in obj["corrections"]) and len(obj["avec"]) == 2, "[J12] ses trois corrections partent ensemble, lisibles par M8")
vrai_ = {(x.ligne, x.variable) for x in k.cases} | {(x.ligne, x.variable) for x in k.commande}
chk(lambda: all((tuple(x["ligne"]), x["variable"]) in vrai_ for x in paye["jugements"] if x["ligne"][0].startswith("#")), "[J12] chaque jugement nomme une case du classeur réel")

# ── [J14] ──
CH = Q.Chute((.8, .6, .7), (6, 5, 4), (("Rivale", 2018, -.5), ("Autre", 2009, -.4)), 40, 18, "Puces")
trois = {"passe": [1, 2, 3]}
n4 = plan(ventes=((90., 100., 110.),) + ((150., 200., 250.),) * 4, rd=20., impot=("part", (0., 0., 0.)), fr=("part", (0., 0., 0.)), fr0=0.)
no = NO.noir(n4, trois, CH)
chk(lambda: no["genre"] == "chute" and no["a_partir_de"] == "A2" and [round(x["ventes"][1], 6) for x in no["annees"]] == [100., 80., 60., 70., 70.], "[J14] les ventes suivent la chute du métier, depuis l'année d'avant, puis se tiennent")
# coûts figés à l'année 1 : 20 + 20 + 10 = 50 ; résultat 30, 10, 20, 20 ; central : 200 − 40 − 20 − 10 = 130
chk(lambda: [round(x["resultat"][1], 6) for x in no["annees"]] == [50., 30., 10., 20., 20.] and abs(no["perte"] - (4 * 130 - 80)) < 1e-6, "[J14] les dépenses restent celles de l'année d'avant")
# caisse : 500 + (50 + 7) + (30 + 7) + (10 + 7) + (20 + 7) × 2
chk(lambda: abs(no["annees"][-1]["caisse"][1] - 665) < 1e-6 and no["a_lever"][1] == 0 and (no["societes"], no["tombees"], no["retenues"]) == (40, 18, 2) and no["cas"][0]["nom"] == "Rivale" and abs(no["recul"] + .4) < 1e-9, "[J14] ce qu'il reste en caisse, et d'où vient cette chute")
dv = [{"ligne": ["mol", "u1"], "espere": 6.}, {"ligne": ["mol", "u2"], "espere": 3.}, {"ligne": ["autre", "u1"], "espere": 1.}]
sans = NO.noir(n4, {"passe": []}, CH, dv)
chk(lambda: (sans["genre"], sans["produit"], sans["usages"], sans["perte_a_venir"]) == ("produit", "mol", 2, 9.) and abs(sans["part"] - .9) < 1e-9, "[J14] sans ventes établies : la molécule tombe avec tous ses usages, jamais une chute de ventes")
chk(lambda: all(x["genre"] == "" and x["pourquoi"] for x in (NO.noir(n4, trois, None), NO.noir(n4, {"passe": []}, CH), NO.noir(n4, {"passe": []}, CH, [{"ligne": [z, "u"], "espere": 1.} for z in "abc"]), NO.noir(plan(caisse=None), trois, CH))), "[J14] ce qui ne se dit pas dit pourquoi")

# ── [J15] ──
from app.modules.jugements import debats as DB_  # noqa: E402


def jg(nom, effet, jugement="x", genre="ventes"):
    return {"genre": genre, "ligne": [nom, ""], "nom": nom, "jugement": jugement, "quoi": f"quoi {jugement}", "unite": "part", "valeurs": {"A1": {"bas": .1, "central": .2, "haut": .3}}, "effet": effet, "rang": 1}


PG = {"tous": [jg("a", 50., "x"), jg("a", 60., "y"), jg("b", 40.), jg("c", 30.), jg("d", 20.)]}
chk(lambda: [(j["nom"], j["jugement"]) for j in DB_.choisir(PG)] == [("a", "y"), ("b", "x"), ("c", "x")] and [j["nom"] for j in DB_.choisir({"tous": [jg("a", 60.), jg("b", 5.)]})] == ["a"] and DB_.choisir({"tous": []}) == [], "[J15] les débats : les lignes qui pèsent le plus, une fois chacune, trois au plus, jamais une poussière")
cts = [{**jg(n_, e_), "ligne": ["#couts", n_], "valeurs": {"": {"bas": .0, "central": c_, "haut": 1.}}} for n_, e_, c_ in (("recherche", 26.64, .08), ("coût des ventes", 26.63, .28), ("frais", 9., .9))]
chk(lambda: [j["nom"] for j in DB_.choisir({"tous": [jg("a", 60.), *cts]})] == ["a", "coût des ventes"] and DB_.choisir({"tous": cts})[0]["autres"][0].startswith("recherche"), "[J15] les coûts ne font qu'un débat, la marge, porté par le plus gros d'entre eux")
FA = {"faits": [f_("k1", 1.), f_("k2", 2.), f_("k3", 3.), f_("k4", 4., aux=True)]}


def rep(*ds, these="Les clients achètent parce que cela dure."):
    return {"these": these, "debats": [dict(zip(("debat", "question", "pour", "contre", "parce_que", "signe"), x)) for x in ds]}


def lance(reps, fa=FA, pg=PG):
    file = list(reps)

    async def ap(_c, m_, _t):
        lance.vu = m_
        return file.pop(0)
    return asyncio.run(DB_.chercher(ap, pg, fa, raison="X"))


D1 = ("D1", "La demande tient-elle ?", "F1", "F2", "parce que deux", "un signe")
AU = ("D1", "Une autre question ici ?", "F1", "F3", "parce que trois", "autre signe")
db = lance([rep(AU), rep(D1), rep(D1), rep(D1), rep(AU)])[0]
chk(lambda: (db["debats"][0]["pour"], db["debats"][0]["contre"], db["debats"][0]["question"], db["debats"][0]["parce_que"]) == ("k1", "k2", "La demande tient-elle ?", "parce que deux") and db["these"].startswith("Les clients") and len(db["debats"]) == 1, "[J15] le fait que trois réponses désignent, avec la phrase de l'une d'elles")
chk(lambda: (lambda x: (x["pour"], x["contre"], x["parce_que"]))(lance([rep(AU), rep(D1), rep(D1), rep(AU), None])[0]["debats"][0]) == ("k1", "", ""), "[J15] deux voix ne suffisent pas : aucun fait contre, et aucune phrase sur lui")
chk(lambda: lance([rep(("D1", "La demande tient-elle ?", "F1", "F1", "x", "s"), ("D9", "Hors de la liste ?", "F1", "F2", "x", "s"))] * 5)[0]["debats"][0] | {"cle": 0} == {"cle": 0, "question": "La demande tient-elle ?", "signe": "s", "parce_que": "", "pour": "", "contre": ""}, "[J15] le même fait des deux côtés n'en est aucun ; un débat inventé est écarté")
chk(lambda: "F4" not in lance.vu and "0.2 (entre 0.1 et 0.3)" in lance.vu and lance([], fa={"faits": []}) == [], "[J15] les faits des comptes n'y sont pas ; sans fait, rien ne part")
th, rl = DB_.relire([db], {"tous": [{**jg("a", 70., "y"), "valeurs": {"A1": {"bas": .4, "central": .5, "haut": .6}}}, jg("b", 40.)]}, {"faits": FA["faits"][:1]})
chk(lambda: rl[0]["valeurs"]["A1"]["central"] == .5 and rl[0]["pour"]["rang"] == 1 and rl[0]["pour"]["publie_le"] == "2026-11-20" and rl[0]["contre"] is None and rl[0]["parce_que"] == "" and rl[1]["question"] == "" and th, "[J15] relu avec nos chiffres d'aujourd'hui ; un fait rayé disparaît, un débat neuf attend ses faits")
jr = J.depot_des_passages()


class Mo:
    async def completer(self, **_):
        return rep(D1), N(total_usd=.001)


asyncio.run(J.chercher_les_debats(jr, "X", PG, {**MAT, **FA}, Mo(), raison="X", le="2026-12-24"))
ed = asyncio.run(J.debats(jr, "X", PG, {**MAT, **FA}))
chk(lambda: ed["a_jour"] and ed["possible"] and ed["debats"][0]["contre"]["rang"] == 2 and not asyncio.run(J.debats(jr, "X", PG, {**MAT, "faits": FA["faits"][:2]}))["a_jour"] and asyncio.run(J.debats(jr, "X", PG, None)) == {"possible": False}
    and asyncio.run(J.oublis(jr, "X", {**MAT, **FA}))["le"] == "", "[J15] au journal, à jour tant que les débats et les faits sont les mêmes, sans se mêler aux autres passages")

mt = P.matiere(d)
chk(lambda: any(c_["groupe"] == "societe" and c_["ligne"] == ["#couts", "cout_des_ventes"] for c_ in mt["cases"]) and set(mt) == {"monnaie", "cases", "vus", "faits"}, "[J5] les cases estimées et ce que chacune avait vu, lus de l'enquête")
sys.exit(B.summary())
