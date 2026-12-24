"""L'enquête sur une ligne (`recherche.enquete`) : comptes, base et carnet mis en forme pour le calcul. Hors ligne ; `negatif_enquete.sh`.

  [Q1] le point de départ : dernier trimestre publié ; à défaut la base ; aucune base pour une ligne qui vient de naître
  [Q2] ce que le modèle lit : le publié et ses jours, volume du marché distingué, prévision de tiers et contradiction marquées
  [Q4] l'enquête de bout en bout, jouée : dossier lu deux fois au plus, manque cherché une fois par besoin, faits vérifiés, plafond
  [Q5] l'année entamée : le publié, plus le reste estimé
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
    return N(monnaie="", colonnes=cols, cases=cases, colonnes_publiees=lambda: cols, ligne=lambda x: lg if x == L else None, raccords=[N(colonne="T3", total=total)],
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
CP = asyncio.run(carnet(fait("We see peak sales of $14.5 billion.", "14.5", "d9", quoi="ventes au pic, toutes indications", statut="prevu", debut="", fin="", nature="a_une_date", echelle="milliard",
                              prevoit_ses_ventes=True, qui="Truist")))
chk(lambda: [(b.sens, b.ferme, b.valeur) for b in Q.bornes(classeur([None] * 3), CP, L, "2034", "2034-12-31", au_pic=True)] == [("plafond", True, 14.5e9)]
    and Q.bornes(classeur([None] * 3), CP, L, "2034", "2034-12-31") == (), "[Q3] au pic, une seule ligne ne dépasse pas ce qu'un tiers attend de tout le produit")
CB = asyncio.run(carnet(fait("Customers will spend $700.0 million in 2027.", "700.0", "db", quoi="capex des clients", portee="monde", statut="prevu", debut="2027-01-01", fin="2027-12-31"),
                       fait("One customer will spend $90.0 million in 2027.", "90.0", "dc", quoi="capex d'un client", portee="monde", statut="prevu", debut="2027-01-01", fin="2027-12-31")))
chk(lambda: [(b.sens, b.ferme, round(b.valeur / 1e6)) for b in Q.bornes(classeur([None] * 3), CB, L, "A2", "2028-01-25")] == [("plafond", False, 700)] and Q.bornes(classeur([None] * 3), CB, L, "A3", "2029-01-25") == (),
    "[Q3] une ligne ne vend pas plus que ses clients ne dépensent : le plus gros budget de la date, en signal")
CP2 = asyncio.run(carnet(fait("The cap is $2.4 million in 2027.", "2.4", "dd", quoi="plafond par personne", portee="monde", statut="prevu", debut="2027-01-01", fin="2027-12-31")))
chk(lambda: Q.bornes(classeur([0, 0, 198e6]), CP2, L, "A2", "2028-01-25") == (), "[Q3] un montant sans rapport avec les ventes de la ligne n'est pas le budget de ses clients")
GROS = [N(rang=i, fait=N(dimension=(("an", 1),))) for i in range(95)] + [N(rang=99, fait=N(dimension=(("an", -1), ("unite", 1))))]
chk(lambda: [x.rang for x in Q._a_montrer(GROS, 90)] == [*range(89), 99] and Q._a_montrer(GROS[-3:], 90) == GROS[-3:], "[Q2] un gros carnet montre d'abord ce sur quoi un calcul se pose")
q = Q.question(classeur([1e9] * 3), L, "2028-01-25", raison_sociale="X", le=LE)
chk(lambda: (q.debut, q.fin) == ("2027-01-26", "2028-01-25") and "3.5 trimestres" in q.texte, "[Q1] la question dit sa fenêtre et la distance à couvrir")

# [Q5] L'année entamée : ce qui est publié ne s'estime pas.
K5 = classeur([43.05e9, 48.7e9, 60.14e9], 420e9, 116e9)
DJ = Q.acquis(K5, L, "2027-01-25")
Q5 = Q.reste(Q.question(K5, L, "2027-01-25", raison_sociale="X", le=LE), DJ)
T5 = Q.total((250e9, 272.7e9, 290e9), Q5, DJ)
chk(lambda: abs(DJ[0] - 151.89e9) < 1e6 and DJ[1] == "2026-10-25" and (Q5.debut, Q5.fin) == ("2026-10-26", "2027-01-25"), "[Q5] seuls les jours qui restent s'estiment")
chk(lambda: abs(T5[1] / 1e9 - (151.89 + 272.7 * 92 / 365.25)) < .01 and T5[0] < T5[1] < T5[2], "[Q5] l'année entière = le publié, plus le reste")
chk(lambda: Q.acquis(K5, L, "2028-01-25") is None and Q.total((1, 2, 3), Q5, None) == (1, 2, 3), "[Q5] une année à venir n'a rien d'acquis")
B5 = Q.bornes_du_reste(Q.bornes(K5, VIDE, L, "A2", "2027-01-25"), Q5, DJ)
chk(lambda: abs(B5[0].valeur - (462e9 - 151.89e9) * 365.25 / 92) < 1e6, "[Q5] les bornes portent sur le reste, elles aussi")

# [Q4] Une société jouée : une biotech dont le dossier donne population et prix ; la durée se cherche au dehors.
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402

DOSSIER = ["41,000 new patients per year.", "The net price is $360,000 per year.", "Beta sales were $5.0 million."]
WEB = ["Median time on treatment was 6.2 months.", "About 67,530 new cases of cancer.", "Jack Anders, CFO", "Thank you.", "Gross-to-net was 20% this quarter."]


def rel(doc, phrase, ecrit, quoi, unite, portee, ech="unite", nature="a_une_date"):
    return {"quoi": quoi, "perimetre": "États-Unis", "periode": "", "debut": "", "fin": "", "statut": "realise", "portee": portee, "lignes": ["L1"], "unite": unite, "nature": nature,
            "jours_couverts": 0, "document": doc, "phrase": phrase, "ecrit": ecrit, "echelle": ech}


class Joues:
    def __init__(self, web=True, prix=1e-3, faux=False, trouve=None, conteste=""):
        self.conteste = conteste
        self.appels, self.demandes, self.web, self.prix, self.faux, self.trouve, self.vus = [], [], web, prix, faux, trouve, []

    async def completer(self, *, consigne, message, temperature, max_jetons):
        def dit(nom): self.appels.append(nom)
        if consigne.startswith("Vous relisez les notes"):
            dit("relecture")
            ns = message.split("\n\n")[1:]
            return {"notes": [{"id": n.split("\n")[0], "la_phrase_dit": "autre chose", "verdict": "autre_grandeur" if self.conteste and self.conteste in n else "conforme"} for n in ns]}, self.prix
        if consigne.startswith("Vous êtes documentaliste"):
            dit("mots")
            return {"recherches": [{"id": f"M{n}", "traduction": "durée du traitement", "mots": f"median time on treatment {len(self.appels)} {n}"} for n in (1, 2, 3)]}, self.prix
        if "des GABARITS de calcul" in consigne:
            dit("cases")
            f = {("population" if "malades" in x else "prix" if "prix net" in x else "duree"): x.split(" = ")[0] for x in message.split("CARNET\n")[1].splitlines()
                 if x.startswith("F") and any(m in x for m in ("malades", "prix net", "durée médiane"))}
            return {"gabarits": [{"gabarit": "clients_prix_duree", "utilisable": True, "cases": {k: {"faits": [v], "combinaison": "", "ecart": "identique", "difference": ""} for k, v in f.items()}}]}, self.prix
        if "Partez des REPÈRES CALCULÉS" in consigne:
            dit("juge")
            t = {"appui": "carnet"}
            return {"jugements": {"part_servie": {"bas": .45, "central": .5, "haut": .55, **t}, "part_concernee": {"bas": .4, "central": .46, "haut": .5, **t},
                                  "remise": {"bas": .1, "central": .15, "haut": .2, **t}, "duree": {"bas": .2, "central": .6, "haut": 2.0, **t}}}, self.prix
        if "CES FAITS ONT ÉTÉ REFUSÉS" in message:
            dit("renvoi")
            self.vus.append(message.split("PAR LA VÉRIFICATION")[1])
            return {"faits": []}, self.prix
        dit("web" if "NE RELEVEZ QUE les faits" in message else "dossier")
        if self.appels[-1] == "web" and self.trouve:
            return {"faits": self.trouve}, self.prix
        if self.appels[-1] == "web":
            return {"faits": [rel("D1", WEB[0], "6.2", "durée médiane de traitement", "mois", "monde")]}, self.prix
        fs = [rel("D1", DOSSIER[0], "41,000", "malades", "unités/an", "monde"), rel("D1", DOSSIER[1], "360,000", "prix net", "$/unité/an", "societe")]
        return {"faits": fs + ([rel("D1", DOSSIER[1], "999,000", "prix inventé", "$/unité/an", "societe")] if self.faux else [])}, self.prix

    def _ch(self, e, ls):
        return C.Chemise(documents=(C.DocumentMontre(id="D1", empreinte=e, lecteur="l", genre="g", publie_le="2026-11-04", adresse=f"https://ex.test/{e}", lignes=len(ls), caracteres=9),), omis=(), texte="\n".join(ls))

    async def dossier(self):
        return self._ch("dos", DOSSIER)

    async def au_dehors(self, demandes):
        self.demandes += [d.sujet for d in demandes]
        nomme = lambda d, phrase, cab, jour: ("cabinet_cite", cab, "") if not cab or cab in phrase else f"« {cab} » n'est pas nommé"  # noqa: E731
        return RV.Trouve(self._ch("web", WEB) if self.web else C.Chemise((), (), ""), nomme, .02)

    async def citer(self, x, *, unite, docs, rangeur, periode):
        ls = DOSSIER if docs["D1"].empreinte == "dos" else WEB
        if rangeur is not None and docs["D1"].empreinte == "web":
            q = rangeur(docs["D1"], x["phrase"], x["cabinet"], "")
            if isinstance(q, str):
                return q
        if not any(x["phrase"] in z and x["ecrit"] in z for z in ls):
            return "chiffre absent de la phrase"
        return 0.0, C.Piece(document=docs["D1"].empreinte, extrait=x["phrase"], rang="societe", date="2026-11-04", cabinet="", periode="")

    async def lignes(self, doc):
        return DOSSIER if doc.empreinte == "dos" else WEB


def biotech():
    k = classeur([0, 0, 198e6])
    lg = N(cle=L, nom="Alpha un", parent=None, genre="revenu")
    k.lignes, k.ligne = [lg], lambda x: lg if x == L else None
    return k


def mener(m, d, **kw):
    return asyncio.run(C.enqueter(biotech(), emetteur="X", ligne=L, colonne="2027", raison_sociale="X Inc.", moyens=m, carnet=d, le=LE, **kw))


d1, m1 = CN.DepotMemoire(), Joues()
r1 = mener(m1, d1)
chk(lambda: r1.estimation.trio is not None and abs(r1.estimation.trio[1] / (41000 * .46 * .5 * 6.2 / 12 * 360000 * .85) - 1) < .01, "[Q4] dossier, manque cherché, calcul refait avec le fait trouvé")
chk(lambda: list(r1.recherches) == m1.demandes and m1.demandes and r1.web_usd > 0 and abs(r1.web_usd / .02 % 1) < 1e-9 and abs(r1.modeles_usd - len(m1.appels) * 1e-3) < 1e-9
    and m1.appels.count("dossier") == 1, "[Q4] ce qui manque est cherché ; la dépense comptée appel par appel")
m2_ = Joues()
r2 = mener(m2_, d1)
m3_ = Joues()
r3 = mener(m3_, d1)
chk(lambda: m2_.appels.count("dossier") == 1 and m3_.appels.count("dossier") == 0, "[Q4] le même dossier se lit deux fois au plus")
BES = [n["contenu"]["besoin"] for n in asyncio.run(d1.notes("X")) if n["contenu"].get("besoin")]
chk(lambda: len(BES) == len(set(BES)) == len(m1.demandes + m2_.demandes + m3_.demandes) and "clients_prix_duree.duree" in BES and m3_.demandes == [] and r3.web_usd == 0
    and r3.estimation.trio == r1.estimation.trio, "[Q4] aucun besoin n'est payé deux fois, et le chiffre ne bouge pas")
d4, m4 = CN.DepotMemoire(), Joues(web=False)
r4 = mener(m4, d4)
r5 = mener(Joues(web=False), d4)
chk(lambda: r4.arret == "rien de neuf" and r4.estimation.trio is not None and len(r4.recherches) >= 1 and r5.recherches == () and any("déjà cherché" in x for x in r5.evitees), "[Q4] une recherche vaine se reconnaît à son besoin, même sous d'autres mots")
def r6_():
    return mener(Joues(faux=True), CN.DepotMemoire())
chk(lambda: (r6 := r6_()).faits_nouveaux == 3 and r6.estimation.trio == r1.estimation.trio, "[Q4] un chiffre absent de son document n'entre pas au carnet")
m7_ = Joues(prix=.05)
r7 = mener(m7_, CN.DepotMemoire(), plafond_usd=.12)
chk(lambda: "plafond" in r7.arret and r7.modeles_usd <= .5 and m7_.demandes == [], "[Q4] le plafond arrête l'enquête, sans recherche de plus")
m8_ = Joues()
r8 = mener(m8_, CN.DepotMemoire(), au_dehors=False)
chk(lambda: m8_.demandes == [] and r8.estimation.trio is not None and "coupée" in r8.arret, "[Q4] sans recherche au dehors, l'estimation sort de ce qu'on sait")
COPIE = {**rel("D1", WEB[1], "67,530", "malades", "unités/an", "monde")}
r9 = mener((m9 := Joues(trouve=[COPIE])), (d9 := CN.DepotMemoire()))
chk(lambda: any("libellé recopié" in x for x in m9.vus) and not any("67530" in n["contenu"].get("publie", "") for n in asyncio.run(d9.notes("X"))),
    "[Q4] le libellé d'un fait du carnet recopié sur un autre chiffre est refusé")
AILLEURS = {**COPIE, "perimetre": "monde"}
r13 = mener((m13 := Joues(trouve=[AILLEURS])), CN.DepotMemoire())
chk(lambda: any("libellé recopié" in x for x in m13.vus), "[Q4] ni sous un autre périmètre, quand le chiffre n'a rien à voir")
JUSTE = {**COPIE, "quoi": "nouveaux cancers, toutes formes"}
r10 = mener(Joues(trouve=[JUSTE]), (d10 := CN.DepotMemoire()))
chk(lambda: any("67530" in n["contenu"].get("publie", "") for n in asyncio.run(d10.notes("X"))), "[Q4] le même chiffre, dit pour ce qu'il est, entre")
REM = {**rel("D1", WEB[4], "20", "remise brute à nette", "part", "societe", ech="pourcent"), "publieur": "Jack Anders"}
r11 = mener(Joues(trouve=[REM]), (d11 := CN.DepotMemoire()))
m12 = Joues(trouve=[{**REM, "publieur": "Jane Doe"}])
chk(lambda: mener(m12, CN.DepotMemoire()) and any(n["contenu"].get("preuve", {}).get("phrase") == WEB[4] for n in asyncio.run(d11.notes("X"))) and any("Jane Doe" in x for x in m12.vus),
    "[Q4] celui qui parle est nommé au-dessus de sa phrase ; un nom absent du passage reste refusé")
m14, d14 = Joues(conteste="durée médiane de traitement"), CN.DepotMemoire()
r14 = mener(m14, d14)
QUOIS = [n["contenu"]["quoi"] for n in asyncio.run(d14.notes("X")) if n["genre"] == "fait"]
chk(lambda: "malades" in QUOIS and "durée médiane de traitement" not in QUOIS and any("la phrase dit : « autre chose »" in x for x in m14.vus) and r14.estimation.trio is not None,
    "[Q4] un fait mal nommé est renvoyé avec ce que dit sa phrase, puis n'entre pas ; les autres entrent")
from app.modules.recherche import relecture as RL  # noqa: E402
chk(lambda: RL.ligne_de_tableau("Hyperscale\t60.1\t48.7\t35.1\t23%\t71%") and not RL.ligne_de_tableau("shares of data-center revenue at roughly Microsoft 18%, Meta 13%, Amazon 9%, Google 9%, and Oracle about 5%, about half the data-center book from those five"),
    "[Q4] une ligne de tableau n'est pas une énumération en prose")


class Relu:
    def __init__(self, v): self.v = v
    async def __call__(self, c, m, t): return {"notes": [{"id": "N1", "la_phrase_dit": "x", "verdict": self.v}]}


LU = [x.fait for x in asyncio.run(carnet(fait("Beta\t$60.1 million\t$48.7\t$35.1", "60.1", "dt"))).faits]
PROSE = [x.fait for x in CR.faits][:1]
chk(lambda: list(asyncio.run(RL.relire(Relu("partie_ou_total"), LU)).values())[0][0] == "conforme" and list(asyncio.run(RL.relire(Relu("partie_ou_total"), PROSE)).values())[0][0] == "partie_ou_total"
    and asyncio.run(RL.relire(Relu("peut-être"), PROSE)) == {}, "[Q4] le relecteur ne conteste pas une colonne voisine ; un verdict inconnu ne compte pas")
KT, MT, DT = biotech(), Joues(), CN.DepotMemoire()
TR = asyncio.run(C.trajectoire(KT, emetteur="X", ligne=L, colonnes=("2027", "2028", "2029"), plafond_usd=1.0, raison_sociale="X Inc.", moyens=MT, carnet=DT, le=LE))
BT = [n["contenu"]["besoin"] for n in asyncio.run(DT.notes("X")) if n["contenu"].get("besoin")]
chk(lambda: [e.colonne for e in TR.annees] == ["2027", "2028", "2029"] and len(BT) == len(set(BT)) and all(e.trio for e in TR.annees) and TR.signaux == ()
    and abs(TR.usd - sum(e.modeles_usd + e.web_usd for e in TR.annees)) < 1e-9, "[Q4] une trajectoire : chaque année, sans repayer un besoin")
ET = C.depot_des_estimations()
KE = biotech()
KE.colonnes = [*KE.colonnes, N(id="2027", genre="projection", debut="", fin="2027-12-31")]
TE = asyncio.run(C.trajectoire(KE, emetteur="X", ligne=L, colonnes=("2027",), plafond_usd=1.0, raison_sociale="X Inc.", moyens=Joues(), carnet=DT, le=LE))
asyncio.run(C.ranger_estimation(ET, KE, TE, emetteur="X", ligne=L, le=LE))
XE = asyncio.run(C.estimations(ET, DT, KE, "X"))[0]
CLES = {n["cle"] for n in asyncio.run(DT.notes("X")) if n["genre"] == "fait"}
chk(lambda: len(XE.contenu["faits"]) == 3 and set(XE.contenu["faits"]) <= CLES and XE.etat == "en_vigueur", "[Q4] l'estimation rangée nomme les faits du carnet qu'elle emploie")
MR = Joues()
asyncio.run(C.trajectoire(KT, emetteur="X", ligne=L, colonnes=("2027", "2028", "2029"), plafond_usd=1.0, raison_sociale="X Inc.", moyens=MR, carnet=DT, le=LE))
chk(lambda: MR.appels.count("cases") == 1, "[Q4] le modèle de la ligne se monte une fois, puis se déroule d'année en année")
class Revise(Joues):
    """Le même analyste, d'une autre humeur : il jugerait autrement s'il repartait de zéro. `touche` : les mots du fait neuf qu'il dit concerner la part servie."""
    def __init__(self, touche="", element="servira"):
        super().__init__()
        self.touche, self.element = touche, element

    async def completer(self, *, consigne, message, temperature, max_jetons):
        if "Des FAITS NEUFS sont arrivés" in consigne:
            self.appels.append("touche")
            el = next((x.split(" — ")[0] for x in message.splitlines() if x.startswith("E") and self.element in x), "E0")
            f = next((x.split(" = ")[0] for x in message.split("FAITS NEUFS\n")[1].splitlines() if self.touche and self.touche in x), "F0")
            return {"elements": [{"id": el, "faits": [f]}]}, self.prix
        o, usd = await super().completer(consigne=consigne, message=message, temperature=temperature, max_jetons=max_jetons)
        if "Partez des REPÈRES CALCULÉS" in consigne:
            self.vus.append(message)
            o = {"jugements": {k: {**v, "bas": .15, "central": .2, "haut": .25} if k == "part_servie" else v for k, v in o["jugements"].items()}}
        return o, usd


async def copie(d, *plus):
    c = CN.DepotMemoire()
    for n in await d.notes("X"):
        await c.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
    for f in plus:
        await CN.noter(c, f)
    return c


def reviser(m, carnet_, der):
    return asyncio.run(C.trajectoire(KE, emetteur="X", ligne=L, colonnes=("2027",), plafond_usd=1.0, raison_sociale="X Inc.", moyens=m, carnet=carnet_, le=LE, derniere=der, au_dehors=False))


def part(t): return next(g.central for g in t.annees[0].estimation.retenus[0].termes if g.id == "part_servie")


DER = asyncio.run(C.derniere_estimation(ET, "X", L))
T22 = fait("Only 22% of eligible patients are treated.", "22", "t1", quoi="part des éligibles traités", unite="part", nature="a_une_date", echelle="pourcent", portee="societe", debut="", fin="")
MV = Revise()
TV = reviser(MV, DT, DER)
chk(lambda: DER["modele"] and DER["vus"] and not {"cases", "juge", "touche"} & set(MV.appels) and TV.annees[0].trio == TE.annees[0].trio, "[Q4] rien de neuf : la même estimation, sans un appel au modèle")
MT_ = Revise(touche="éligibles traités")
TT = reviser(MT_, asyncio.run(copie(DT, T22)), DER)
chk(lambda: part(TT) == .2 and part(TE) == .5 and "cases" not in MT_.appels and any("rouvert" in x and "éligibles traités" in x for x in TT.annees[0].estimation.motifs)
    and not any("dernière estimation" in x or "0.5" in x.split("JUGEMENTS À DONNER")[1].split("AUTRES FAITS")[0] for x in MT_.vus), "[Q4] un fait neuf qui touche un jugement le rouvre, jugé à neuf, et on dit lequel")
MS = Revise()
TS = reviser(MS, asyncio.run(copie(DT, T22)), DER)
chk(lambda: part(TS) == .5 and MS.appels.count("touche") == 3 and "juge" not in MS.appels, "[Q4] un fait neuf sans rapport ne rouvre rien")
MC = Revise(touche="éligibles traités", element="chiffre publié employé")
reviser(MC, asyncio.run(copie(DT, T22)), DER)
chk(lambda: "cases" in MC.appels, "[Q4] un fait neuf qui touche un chiffre employé fait remonter le modèle de la ligne")
DAUTRE = {**DER, "annees": [{**a, "fin": "2020-12-31"} for a in DER["annees"]]}
MA = Revise()
chk(lambda: part(reviser(MA, DT, DAUTRE)) == .2 and "juge" in MA.appels, "[Q4] les jugements d'un autre exercice ne servent pas à celui-ci")
TP = asyncio.run(C.trajectoire(KT, emetteur="X", ligne=L, colonnes=("2027", "2028"), plafond_usd=.004, raison_sociale="X Inc.", moyens=Joues(), carnet=CN.DepotMemoire(), le=LE))
chk(lambda: any("2028" in x and "plafond" in x for x in TP.signaux), "[Q4] une année que le plafond empêche est nommée")
sys.exit(B.summary())
