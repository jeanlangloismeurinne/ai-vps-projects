"""Le carnet de faits (module `carnet`, 2026-12-23). Hors ligne ; `negatif_carnet.sh` prouve que chaque section rougit.

  [N1] établir : le chiffre est dans la phrase, la phrase dans le passage ; échelle et unité de durée écrites ; une part dans
       [0, 1] ; un montant sur une période devient un rythme annuel (les dates priment), la valeur publiée reste
  [N2] ranger : le même fait une seule fois ; une ligne inconnue de la société est refusée
  [N3] lire par ligne : ses faits, ceux de toute la société et du monde ; jamais ceux d'une autre ligne seule ; récents d'abord
  [N4] confirmations : même chiffre, même période, autre document ; périmé et rayé sortent à part, jamais effacés
  [N6] la base d'une ligne : des faits d'une même période, somme et retranchements par le code ; un montant étranger « au plus »
       donne une fourchette ; la plus récente vaut ; un fait rayé l'annule
  [N5] une recherche payée ne se refait pas avant son délai
"""
from __future__ import annotations

import asyncio
import copy
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.carnet import coeur as K  # noqa: E402
from app.modules.carnet import contrat as C  # noqa: E402

B = Bilan()
LE, E = "2026-12-23", "FICTIVE"
L1, L2 = ("alpha", "un"), ("alpha", "deux")
VENTES = "Net sales of alpha were $90.0 million for the period."


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def preuve(phrase=VENTES, doc="d1", publie="2026-11-04", passage=None):
    return C.Preuve(document=doc, adresse=f"https://ex.test/{doc}", publie_le=publie, rang="societe", publieur="",
                    phrase=phrase, passage=passage if passage is not None else f"Intro.\n{phrase}\nSuite.")


def rel(**kw):
    return {"quoi": "ventes nettes", "perimetre": "monde, net", "periode": "T3", "debut": "2026-07-01", "fin": "2026-09-30",
            "statut": "realise", "portee": "societe", "lignes": [list(L1)], "unite": "$", "nature": "sur_une_periode", "echelle": "million",
            "jours_couverts": 10, "ecrit": "90.0", **kw}


def et(r=None, p=None, **kw):
    return C.etablir(r or rel(**kw), emetteur=E, preuve=p or preuve(), lignes_connues=(L1, L2), le=LE)


def refus(mot, r=None, p=None, **kw):
    try:
        et(r, p, **kw)
    except C.FaitRefuse as exc:
        return mot in str(exc)
    return False


# [N1]
f1 = et()
chk(lambda: abs(f1.central - 90e6 * 365.25 / 92) < 1 and dict(f1.dimension) == {"$": 1, "an": -1} and "sur 92 jours" in f1.publie
    and f1.publie.startswith("9e+07 $"), "[N1] des ventes sur un trimestre deviennent un rythme annuel, la valeur publiée reste")
chk(lambda: abs(et(jours_couverts=35).central - f1.central) < 1, "[N1] les dates de la période priment sur un nombre de jours déclaré")
chk(lambda: abs(et(debut="", fin="", jours_couverts=35).central - 90e6 * 365.25 / 35) < 1
    and refus("sans dates ni nombre de jours", debut="", fin="", jours_couverts=0), "[N1] sans dates, le nombre de jours ; sans rien, refusé")
chk(lambda: refus("n'est pas écrit dans la phrase", ecrit="91.0"), "[N1] un chiffre absent de la phrase est refusé")
chk(lambda: refus("n'est pas dans le passage", p=preuve(passage="Autre texte.")), "[N1] une phrase absente du passage est refusée")
chk(lambda: et(p=preuve(passage="Net sales of  ALPHA were\n$90.0 million for the period.")).central > 0,
    "[N1] la citation ne dépend ni des espaces ni de la casse")
MAL = "More than 229,000 people are diagnosed each year.1,2"
pop = dict(quoi="cas", unite="unités", nature="a_une_date", debut="", fin="", ecrit="229,000")
chk(lambda: refus("n'écrit pas l'échelle", p=preuve(MAL), echelle="millier", **pop)
    and et(p=preuve(MAL), echelle="unite", **pop).central == 229000, "[N1] « 229,000 people » n'est pas 229 millions")
TAB = "Purchases of equipment 15,234"
chk(lambda: et(p=preuve(TAB), ecrit="15,234").central > 1e9, "[N1] une ligne de tableau tient son échelle de son en-tête")
chk(lambda: et(p=preuve("Capex will reach $1.3 trillion in 2027."), ecrit="1.3", echelle="millier_de_milliards", statut="prevu",
               debut="2027-01-01", fin="2027-12-31").publie.startswith("1.3e+12"), "[N1] un « trillion » a son échelle")
DUR = "Duration 2 years"
d_ = dict(quoi="durée", nature="a_une_date", debut="", fin="", echelle="unite", ecrit="2")
chk(lambda: refus("ne dit pas « mois »", p=preuve(DUR), unite="mois", **d_) and et(p=preuve(DUR), unite="an", **d_).central == 2,
    "[N1] « 2 years » n'est pas 2 mois")
chk(lambda: abs(et(p=preuve("Median 18 months."), unite="mois", **{**d_, "ecrit": "18"}).central - 1.5) < 1e-9,
    "[N1] une durée en mois est ramenée à l'année")
chk(lambda: refus("une année n'est pas une durée", p=preuve("Until the year 2027"), unite="an", **{**d_, "ecrit": "2027"}),
    "[N1] une année n'est pas une durée")
PART = "Growth was 130% while share was 46% of patients."
p_ = dict(quoi="part", nature="a_une_date", debut="", fin="", echelle="pourcent")
chk(lambda: et(p=preuve(PART), unite="part", ecrit="46", **p_).central == 0.46 and refus("entre 0 et 1", p=preuve(PART), unite="part", ecrit="130", **p_)
    and et(p=preuve(PART), unite="croissance", ecrit="130", **p_).central == 1.3, "[N1] une part est entre 0 et 1, une croissance non")
chk(lambda: refus("incompatible", unite="part") and refus("incompatible", echelle="pourcent"), "[N1] l'échelle va avec l'unité")
FOU = "The net price is $28,000 to $32,000 per month."
f_ = et(p=preuve(FOU), quoi="prix net", unite="$/unité/mois", nature="a_une_date", debut="", fin="", echelle="unite", ecrit="",
        ecrit_bas="28,000", ecrit_haut="32,000")
chk(lambda: (f_.bas, f_.central, f_.haut) == (336000, 360000, 384000), "[N1] une fourchette publiée entre avec ses deux bornes, par an")
chk(lambda: refus("après sa publication", fin="2026-12-31"), "[N1] un fait réalisé ne finit pas après sa publication")
chk(lambda: not et(prevoit_ses_ventes=True).prevoit_ses_ventes and et(prevoit_ses_ventes=True, statut="prevu").prevoit_ses_ventes,
    "[N1] seule une prévision en dollars prévoit des ventes")
chk(lambda: refus("périmètre", perimetre=" ") and refus("nature à dire", nature="") and refus("unité hors", unite="€"),
    "[N1] périmètre, nature et unité de la liste exigés")


# [N2] à [N5]
async def carnet():
    d = C.DepotMemoire()
    r1 = await C.noter(d, et())
    bis = await C.noter(d, et(quoi="autre libellé"))
    vieux = et(p=preuve("Net sales of alpha were $70.0 million then.", "d0", "2024-06-01"), ecrit="70.0", debut="2024-01-01", fin="2024-03-31")
    await C.noter(d, vieux)
    await C.noter(d, et(p=preuve("Sales: $90.0 million, the company said.", "d2", "2026-11-05")))
    autre = et(p=preuve("Beta made $5.0 million.", "d3"), ecrit="5.0", lignes=[list(L2)])
    await C.noter(d, autre)
    await C.noter(d, et(p=preuve(MAL, "d4"), echelle="unite", portee="monde", lignes=[], **pop))
    await C.noter(d, et(p=preuve("Net sales of alpha were $80.0 million before.", "d5", "2026-08-05"), ecrit="80.0", debut="2026-04-01",
                        fin="2026-06-30"))
    faux = await C.noter(d, et(p=preuve("Net sales of alpha were $11.0 million in error.", "d6"), ecrit="11.0"))
    await C.rayer(d, E, rang=faux, motif="chiffre d'une autre société", auteur="gerant", le=LE)
    return d, r1, bis, faux

D, R1, BIS, FAUX = asyncio.run(carnet())
lu = asyncio.run(C.lire(D, E, le=LE, ligne=L1))
tout = asyncio.run(C.lire(D, E, le=LE))
chk(lambda: R1 == 1 and BIS is None, "[N2] le même fait relevé deux fois n'est rangé qu'une fois")
chk(lambda: refus("ligne inconnue", lignes=[["alpha", "trois"]]), "[N2] une ligne inconnue de la société est refusée")
chk(lambda: [x.fait.publie.split(" $")[0] for x in lu.faits if x.fait.genre_d_unite == "$"] == ["9e+07", "8e+07"],
    "[N3] les faits de la ligne, le plus récent d'abord ; jamais ceux d'une autre ligne")
chk(lambda: any(x.fait.portee == "monde" for x in lu.faits) and len(tout.faits) == len(lu.faits) + 1,
    "[N3] ce qui éclaire toute la société ou vient du monde est lu pour chaque ligne")
chk(lambda: [p.document for p in next(x for x in lu.faits if x.fait.genre_d_unite == "$").confirmations] in (["d2"], ["d1"]), "[N4] le même chiffre dans un autre document le confirme")
chk(lambda: len(lu.perimes) == 1 and lu.perimes[0].fait.preuve.document == "d0", "[N4] un fait trop vieux est rendu à part, périmé")
chk(lambda: [(x.rang, m) for x, m in lu.rayes] == [(FAUX, "chiffre d'une autre société")]
    and all(x.rang != FAUX for x in lu.faits), "[N4] un fait rayé sort des lectures, avec son motif, sans être effacé")


def leve(co, mot):
    try:
        asyncio.run(co)
    except C.FaitRefuse as exc:
        return mot in str(exc)
    return False


chk(lambda: leve(C.rayer(D, E, rang=FAUX, motif=" ", auteur="g", le=LE), "motif")
    and leve(C.rayer(D, E, rang=999, motif="motif valable", auteur="g", le=LE), "aucun fait"), "[N4] rayer exige un motif et un fait existant")


async def cherche():
    await C.noter_recherche(D, E, mots="median duration therapy", cherchait="durée", documents=3, faits=0, le="2026-12-01")
    return [await C.deja_cherche(D, E, m, le=j) for m, j in (("Therapy median  DURATION", LE), ("median duration", LE),
                                                              ("median duration therapy", "2027-03-01"))]
Q = asyncio.run(cherche())
chk(lambda: Q[0]["documents"] == 3 and Q[1] is None and Q[2] is None, "[N5] la même recherche est reconnue, d'autres mots ou trop tard non")

async def bases():
    d = C.DepotMemoire()
    fs = {}
    for nom, e, deb, fin, kw in (("seg", "90.0", "2026-07-01", "2026-09-30", {}), ("prod", "10.0", "2026-07-01", "2026-09-30", {}),
                                 ("vieux", "70.0", "2026-04-01", "2026-06-30", {}), ("prevu", "95.0", "2026-10-01", "2026-12-31", {"statut": "prevu"})):
        f = et(p=preuve(f"{nom} sales: ${e} million.", nom), ecrit=e, debut=deb, fin=fin, quoi=nom, **kw)
        fs[nom] = (f, await C.noter(d, f))
    lu_ = await C.lire(d, E, le=LE, ligne=L1)
    k = {n: f.cle for n, (f, _) in fs.items()}

    def b(contient, ote=(), motif="segment moins produits publiés"):
        try:
            return C.etablir_base(lu_, ligne=L1, contient=[k[x] for x in contient], retranche=[(k[x], t) for x, t in ote], motif=motif, auteur="systeme", le=LE)
        except C.FaitRefuse as exc:
            return str(exc)
    b1, b2, b0 = b(["seg"], [("prod", False)]), b(["seg"], [("prod", True)]), b(["vieux"])
    await C.noter_base(d, b1)
    await C.noter_base(d, b0)
    v1 = await C.base_de(d, E, L1)
    autre_ = await C.base_de(d, E, L2)
    await C.rayer(d, E, rang=fs["prod"][1], motif="mauvais tableau", auteur="g", le=LE)
    return b1, b2, v1, autre_, await C.base_de(d, E, L1), b0, [b(["seg", "vieux"]), b(["prevu"]), b(["seg", "seg"]), b(["prod"], [("seg", True)]), b(["seg"], motif="x")]

b1, b2, v1, ba, v2, b0, mauvais = asyncio.run(bases())
SEG, PRO = 90e6 * 365.25 / 92, 10e6 * 365.25 / 92
chk(lambda: abs(b1.haut - SEG) < 1 and abs(b1.bas - (SEG - PRO)) < 1 and b1.bas < b1.central < b1.haut, "[N6] un montant étranger « au plus » donne une fourchette")
chk(lambda: abs(b2.bas - (SEG - PRO)) < 1 and b2.bas == b2.haut, "[N6] un montant étranger en entier est retranché")
chk(lambda: v1 == b1 and ba is None, "[N6] la base en vigueur est celle de la période la plus récente, pour cette ligne seule")
chk(lambda: v2 == b0, "[N6] un fait rayé annule la base qui s'appuyait sur lui")
chk(lambda: ["périodes différentes" in mauvais[0], "vente réalisée" in mauvais[1], "une seule fois" in mauvais[2], "nulle ou négative" in mauvais[3],
             "motif" in mauvais[4]] == [True] * 5, "[N6] refusés : périodes mêlées, prévision, fait en double, base négative, sans motif")
for quoi, chg in (("une durée sans mot", lambda r: r["mots_de_duree"].pop("mois")), ("une échelle sans mot", lambda r: r["mots_d_echelle"].pop("million")),
                  ("un âge nul", lambda r: r.__setitem__("age_max_mois", 0))):
    x = copy.deepcopy(C.referentiel())
    chg(x)

    def refuse(x=x):
        try:
            K.valider(x)
            return False
        except ValueError:
            return True
    chk(refuse, f"[N1] référentiel refusé : {quoi}")
sys.exit(B.summary())
