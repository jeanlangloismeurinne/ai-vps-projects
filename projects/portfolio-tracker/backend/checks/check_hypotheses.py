"""Les coûts, la société et le long terme (`recherche.societe`, étape 3). Hors ligne, sur les classeurs réels ; `negatif_hypotheses.sh`.

  [S1] ce qui se juge : les lignes commandées, leur historique ; deux périodes et une pente, ou chaque année là où l'historique est cassé
  [S2] retenir : médiane, majorité exigée, bornes ; la pente tenue par le code
  [S3] l'échelle d'un tableau est lue au-dessus de la ligne citée
  [S4] ranger, périmer (fait rayé, historique changé, ventes refaites), accepter par les gestes de M7
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import rangement as R  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402
from app.modules.recherche import societe as SO  # noqa: E402

B, E, LE = Bilan(), J.E, J.LE


def run(co): return asyncio.run(co)


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


KN, KR_ = J.classeur(), J.classeur("RVMD")
DN, DR = {d.ligne: d for d in SO.demandes(KN)}, {d.ligne: d for d in SO.demandes(KR_)}
IMP, RD, SGA, DIL = ("#couts", "impot"), ("#couts", "recherche_developpement"), ("#couts", "frais_commerciaux_administratifs"), ("#societe", "actions")
chk(lambda: DN[IMP].periodes == ("A1", "normal") and DN[IMP].pente and len(DN[IMP].historique) >= 3 and abs(DN[IMP].historique[-1][1] - .1512) < 1e-3, "[S1] un ratio régulier : l'année 1, le niveau normal, et trois ans d'historique")
chk(lambda: DR[RD].periodes == ("A1", "A2", "A3", "A4", "A5", "long_terme") and not DR[RD].pente, "[S1] un coût en montant se juge année par année")
chk(lambda: DN[J.HYPER].moteur == "" and DN[J.HYPER].periodes == ("long_terme",), "[S1] une ligne vendue n'y donne que sa croissance de long terme")
cassee = replace(KN, cases=tuple(replace(c, central=c.central * 3) if c.ligne == IMP and c.variable == "taux_d_impot" and c.colonne == "FY2026-01-25" else c for c in KN.cases))
chk(lambda: next(d for d in SO.demandes(cassee) if d.ligne == IMP).periodes == ("A1", "A2", "A3", "A4", "A5", "normal"), "[S1] un historique cassé : chaque année se juge, pas de pente")
M = SO.message(tuple(DR.values()), raison="X", le=LE, colonnes={"A1": "2026-12-31"}, ventes="v", faits="")
chk(lambda: "PARTIE de la recherche et développement" in M and "entre -0.05 et 0.06" in M, "[S1] la plateforme est dite comprise dans la R&D, les bornes du long terme sont dites")


def rep(ds, x, sans=()):
    def t(c): return {"bas": c * .9 if c >= 0 else c * 1.1, "central": c, "haut": c * 1.1 if c >= 0 else c * .9}
    return {"hypotheses": [{"id": d.id, "appui": "la direction prévoit", "periodes": {p: t(x(d, p)) for p in d.periodes if p not in sans}} for d in ds]}


def val(d, p, k=1.0): return .02 if p == "long_terme" else -.01 * k if d.moteur == "dilution_nette" else .2 * k if p == "normal" else .1 * k


ds = SO.demandes(KN)
js, mq = SO.retenir(KN, ds, [rep(ds, lambda d, p, k=k: val(d, p, k)) for k in (.8, .9, 1.0, 1.1, 1.5)])
JI = next(j for j in js if j.demande.ligne == IMP)
chk(lambda: mq == () and JI.valeurs["taux_d_impot"]["A1"][1] == .1 and JI.valeurs["part_normative"][""][1] == .2, "[S2] la médiane des cinq réponses, l'arrivée à sa place au classeur")
chk(lambda: JI.calculees == ("A2", "A3", "A4", "A5") and abs(JI.valeurs["taux_d_impot"]["A5"][1] - (.1 + .1 * 4 / 9)) < 1e-9, "[S2] la pente va de l'année 1 au niveau normal, atteint en année 10")
_, m2 = SO.retenir(KN, ds, [rep(ds, lambda d, p: .9 if p == "long_terme" else val(d, p))] * 5)
chk(lambda: any("Hyperscale" in x and "long_terme" in x for x in m2), "[S2] une croissance éternelle de 90 % est refusée, et nommée")
_, m3 = SO.retenir(KN, ds, [rep(ds, val), rep(ds, val), None, {"hypotheses": "x"}, {}])
chk(lambda: len(m3) == len(ds), "[S2] deux réponses sur cinq ne font pas une majorité")

TAB = ["CONSOLIDATED STATEMENTS", "(in thousands, except per share)", "Three months", "Research and development 417,087 262,506"]
chk(lambda: RV.echelle_du_tableau(TAB, "Research and development 417,087 262,506", 80) == "millier" and RV.echelle_du_tableau(TAB, "Research and development 417,087 262,506", 1) == ""
    and RV.echelle_du_tableau(["$ in millions", "x", "(in billions)", "Cost 3"], "Cost 3", 80) == "milliard", "[S3] l'échelle est celle écrite au plus près au-dessus")


class Lit:
    def __init__(self, ech): self.ech, self.vus = ech, []

    async def completer(self, *, consigne, message, temperature, max_jetons):
        if consigne == SO.CONSIGNE:
            return rep(SO.demandes(KR_), lambda d, p: .02 if p == "long_terme" else .05 if d.moteur in ("dilution_nette", "part_du_chiffre_affaires") or p == "normal" else 1e9), .001
        if "REFUSÉS" in message:
            self.vus.append(message.split("PAR LA VÉRIFICATION")[1])
            return {"faits": []}, .001
        if consigne.startswith("Vous relisez les notes"):
            return {"notes": []}, 0.0
        i = next(x.split(" = ")[0] for x in message.split("parmi ")[1].split(" — toutes")[0].split("; ") if "recherche et dév" in x)
        return {"faits": [{"quoi": "R&D du trimestre", "perimetre": "société", "debut": "2026-07-01", "fin": "2026-09-30", "statut": "realise", "portee": "societe", "lignes": [i], "unite": "$",
                           "nature": "sur_une_periode", "document": "D1", "phrase": TAB[3], "ecrit": "417,087", "echelle": self.ech}]}, .001

    async def dossier(self):
        return C.Chemise(documents=(C.DocumentMontre(id="D1", empreinte="dos", lecteur="l", genre="g", publie_le="2026-11-04", adresse="https://ex.test/d", lignes=4, caracteres=9),), omis=(), texte="\n".join(TAB))

    async def citer(self, x, **kw): return 0.0, C.Piece(document="dos", extrait=x["phrase"], rang="societe", date="2026-11-04", cabinet="", periode="")
    async def lignes(self, doc): return TAB


cn, faux, bon = CN.DepotMemoire(), Lit("million"), Lit("millier")
sf = run(C.juger_la_societe(KR_, emetteur=E, raison_sociale="X", moyens=faux, carnet=cn, le=LE))
chk(lambda: any("écrit en « millier »" in x for x in faux.vus) and not [n for n in run(cn.notes(E)) if n["genre"] == "fait"], "[S3] un montant lu mille fois trop grand est refusé, l'échelle dite")
cn = CN.DepotMemoire()
s1 = run(C.juger_la_societe(KR_, emetteur=E, raison_sociale="X", moyens=bon, carnet=cn, le=LE))
chk(lambda: "4.17087e+08" in s1.faits and len(s1.cles) == 1 and s1.manques == (), "[S3] à la bonne échelle, le fait est noté et montré à ceux qui jugent")

d = C.depot_des_hypotheses()
n1, bis = (run(C.ranger_hypotheses(d, KR_, s1, emetteur=E, le=LE)) for _ in range(2))
def lire(k=KR_, c=None, est=()): return run(C.hypotheses(d, c or cn, k, E, est))
h1 = lire()
chk(lambda: n1 == 1 and bis is None and h1.etat == R.EN_VIGUEUR and any(h["variable"] == "montant_annuel" and h["appui"] == "la direction prévoit" for h in h1.contenu["hypotheses"]), "[S4] rangé une fois, chaque hypothèse avec son appui")
depot = K.DepotMemoire()
rg = run(KR.ranger(depot, KR_, le=LE, carte_rang=1, carte_empreinte="a" * 64, corrections=0))
vue = K.VueClasseur(E, rangee=rg, a_jour=True)
try:
    gs = run(C.accepter_estimation(h1, classeurs=depot, vue=vue, classeur=rg.cle, auteur="gerant", le=LE))
except Exception as exc:  # noqa: BLE001 — un accord qui échoue rougit son contrôle, il ne tue pas le script
    print("    (accord impossible :", type(exc).__name__, exc, ")")
    gs = ()
kr = K.retenir(KR_, [i.geste for i in K.gestes_en_vigueur(run(K.journal(depot, E)))])[0]
chk(lambda: len(gs) == sum(len(h["valeurs"]) for h in h1.contenu["hypotheses"]) and kr.case(RD, "montant_annuel", "A3").central == 1e9 and kr.case(RD, "croissance_de_long_terme", "").central == .02
    and not [c for c in kr.commande if c.ligne == RD], "[S4] acceptées, elles remplissent le classeur, qui ne les commande plus")
cr = CN.DepotMemoire()
for n in run(cn.notes(E)):
    run(cr.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")}))
run(CN.rayer(cr, E, rang=next(n["rang"] for n in run(cr.notes(E)) if n["genre"] == "fait"), motif="mauvais trimestre", auteur="gerant", le=LE))
chk(lambda: "mauvais trimestre" in lire(c=cr).motif, "[S4] un fait montré puis rayé périme le jugement")
KH = replace(KR_, cases=tuple(replace(c, central=c.central * 1.1) if c.ligne == RD and c.central else c for c in KR_.cases))
chk(lambda: "historique" in lire(KH).motif, "[S4] un historique publié nouveau périme le jugement")
chk(lambda: "de nouveau" in lire(est=(R.EstimationRangee(9, E, J.HYPER, LE, {}),)).motif, "[S4] des ventes estimées de nouveau périment le jugement")

# [S5] Une estimation se révise : ce qu'aucun fait neuf ne touche garde sa réponse, sans modèle.
class Revoit:
    def __init__(self, touche=()): self.appels, self.touche = [], touche

    async def __call__(self, consigne, message, t):
        self.appels.append("touche" if "FAITS NEUFS" in message else "juge")
        if self.appels[-1] == "touche":
            return {"elements": [{"id": x.split(" — ")[0], "faits": ["F2"]} for x in message.splitlines() if x.startswith("H") and any(z in x for z in self.touche)]}
        self.message = message
        return rep(ds, lambda d, p: val(d, p, 1.4))


async def jouer(m, faits, **kw):
    return await SO.juger(m, KN, raison="X", le=LE, ventes="v", faits=faits, derniere=DERN, **kw)


HYP = C.depot_des_hypotheses()
run(C.ranger_hypotheses(HYP, KN, RV.Societe(js, (), (), "", "", .0, ("f1",), (), {}), emetteur=E, le=LE))
DERN = run(C.derniers_jugements(HYP, E))


def taux(r): return next(j for j in r[0] if j.demande.ligne == IMP).valeurs["taux_d_impot"]["A1"][1]


a0, a1, a2, a3 = Revoit(), Revoit(("impôt",)), Revoit(), Revoit()
r0, r1, r2, r3 = run(jouer(a0, {"f1": "vu"})), run(jouer(a1, {"f1": "vu", "f2": "le taux passera à 21 %"})), run(jouer(a2, {"f1": "vu", "f2": "un procès"})), run(jouer(a3, {"f1": "vu"}, ventes_changees=True))
chk(lambda: a0.appels == [] and [(j.demande.id, dict(j.valeurs)) for j in r0[0]] == [(j.demande.id, dict(j.valeurs)) for j in js], "[S5] rien de neuf : les mêmes réponses, sans un appel")
chk(lambda: abs(taux(r1) - .14) < 1e-9 and len(r1[0]) == len(ds) and "impôt" in a1.message.split("HYPOTHÈSES À DONNER")[1] and "recherche et dév" not in a1.message.split("HYPOTHÈSES À DONNER")[1], "[S5] un fait neuf sur l'impôt ne rouvre que l'impôt")
chk(lambda: taux(r2) == .1 and set(a2.appels) == {"touche"}, "[S5] un fait neuf sans rapport ne rouvre rien")
chk(lambda: abs(taux(r3) - .14) < 1e-9 and "touche" not in a3.appels, "[S5] des ventes prévues qui ont bougé rouvrent tout")
sys.exit(B.summary())
