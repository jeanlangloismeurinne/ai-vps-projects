"""Le calcul d'une estimation (module `calcul`, 2026-12-23). Hors ligne ; `negatif_calcul.sh` prouve que chaque section rougit.

  [K1] le calculateur : unités composées, aucun nombre écrit, fourchette et poids
  [K2] les briques : la distance d'une prolongation est tenue par le code ; une croissance n'existe que là ; point de départ
       imposé ; un lancement n'est pas un rythme ; la prévision d'un tiers n'entre pas
  [K3] l'évaluateur : majorité, preuve retrouvée mot pour mot, le silence n'est pas un accord
  [K4] l'atelier : corrige puis accepte ; rien ne sort sans accord ; jugements à la médiane, sans montrer ceux de l'analyste ;
       bornes ; chemins indépendants, conciliés ou signalés
  [K5] les calculs types ; [K6] celui d'un produit pas encore vendu ; [K7] un jugement corrigé par le gérant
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
from app.modules.calcul import coeur as K  # noqa: E402
from app.modules.calcul import contrat as C  # noqa: E402
from app.modules.ordres import contrat as O  # noqa: E402

B = Bilan()
FLUX, UN = (("$", 1), ("an", -1)), ()
# Forme de `carnet.referentiel()["unites"]`.
UNITES = {"part": {"dimension": {}, "facteur": 1}, "ratio": {"dimension": {}, "facteur": 1}, "croissance": {"dimension": {}, "facteur": 1},
          "an": {"dimension": {"an": 1}, "facteur": 1}, "mois": {"dimension": {"an": 1}, "facteur": 1 / 12}}
Q = C.Question("Chiffre d'affaires de la ligne serveurs, douze mois clos le 2028-01-25", FLUX, "2027-01-26", "2028-01-25")


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def g(i, v, dim, quoi="", **kw):
    b, h = kw.pop("bas", v), kw.pop("haut", v)
    return C.Grandeur(i, quoi or f"grandeur {i}", b, v, h, tuple(sorted(dim)), **kw)


F = {x.id: x for x in (
    g("F1", 241e9, FLUX, "ventes de la ligne, dernier trimestre", debut="2026-07-27", fin="2026-10-25", depart=True),
    g("F2", 195e9, FLUX, "ventes de la ligne, trimestre précédent", debut="2026-04-27", fin="2026-07-26"),
    g("F3", 0.235, UN, "croissance observée", unite="croissance"),
    g("F4", 56000, (("an", -1), ("unite", 1), ("marche", 1)), "nouveaux malades porteurs de la mutation, par an"),
    g("F5", 360000, (("$", 1), ("an", -1), ("unite", -1)), "prix net"),
    g("F6", 0.25, UN, "remise moyenne", unite="part"),
    g("F7", 370e9, FLUX, "prévision d'une banque", genre=C.PREVISION),
    g("F8", 2e9, FLUX, "ventes de lancement", debut="2026-08-26", fin="2026-09-30"),
    g("F9", 13.6e6, (("unite", 1),), "abonnés"), g("F10", 19e6, (("unite", 1),), "abonnés fin d'année"))}
J = {x.id: x for x in (g("J1", 0.11, UN, unite="croissance", bas=0.05, haut=0.15, genre=C.JUGEMENT),
                       g("J2", 0.5, (("marche", -1),), unite="part_servie", bas=0.3, haut=0.6, genre=C.JUGEMENT),
                       g("J6", 0.25, UN, unite="remise", bas=0.15, haut=0.35, genre=C.JUGEMENT), g("J7", 1.1, UN, unite="ratio", bas=1.0, haut=1.2, genre=C.JUGEMENT),
                       g("J8", 0.5, UN, unite="part", bas=0.3, haut=0.6, genre=C.JUGEMENT), g("J3", 0.5, (("an", 1),), unite="an", bas=0.4, haut=0.7, genre=C.JUGEMENT))}


def calc(f, **kw):
    return C.calculer("x", f, {**F, **J, **kw}, Q)


def refus(mot, f, **kw):
    try:
        calc(f, **kw)
    except C.FormuleRefusee as exc:
        return mot in str(exc)
    return False


# [K1]
chk(lambda: abs(calc("F4 * J2 * J3 * F5").central - 56000 * .5 * .5 * 360000) < 1, "[K1] malades × part × durée × prix donne des ventes par an")
chk(lambda: refus("on attend « $/an »", "F4 * J2 * F5") and refus("on attend", "F9 * J3 * F5"), "[K1] une durée oubliée, ou mise sur un parc, ne compose pas")
chk(lambda: refus("écrit en dur", "F1 * 3") and refus("ni un fait", "F1 * F99") and refus("addition", "F1 + F9"), "[K1] nombre écrit, terme inconnu, unités mêlées refusés")
chk(lambda: refus("permis", "F1 ** J2") and refus("brique inconnue", "abs(F1, J2)") and refus("illisible", "F1 *"), "[K1] ni puissance, ni fonction, ni formule illisible")
chk(lambda: refus("aucun fait", "J7 * J4", J4=g("J4", 5e9, FLUX, genre=C.JUGEMENT)), "[K1] une formule sans fait n'est pas une estimation")
chk(lambda: refus("nul ou négatif", "F1 * (J8 - J5)", J5=g("J5", 0.35, UN, unite="part", bas=0.3, haut=0.4, genre=C.JUGEMENT)), "[K1] une borne qui annule le résultat refuse")
c1 = calc("F4 * J2 * J3 * F5")
chk(lambda: c1.bas < c1.central < c1.haut and c1.bas > c1.central * .6 * .8 and [k for k, _ in c1.poids[:2]] == ["J2", "J3"] and abs(sum(p for _, p in c1.poids) - 1) < 1e-9,
    "[K1] la fourchette compose les écarts en racine des carrés, chaque terme avec son poids")

# [K2]
chk(lambda: abs(calc("prolonger(F1, J1)").central / (241e9 * 1.11 ** (320 / 91.3125)) - 1) < 1e-9 and "3.5 trimestres" in calc("prolonger(F1, J1)").lectures[0],
    "[K2] la distance va du milieu au milieu : 3,5 trimestres, jamais 7")
chk(lambda: refus("que dans prolonger", "F1 * (1 + J1)") and refus("que dans prolonger", "F1 * (1 + F3)"), "[K2] une croissance n'existe que dans prolonger")
chk(lambda: refus("jugement d'unité", "prolonger(F1, F3)") and refus("jugement d'unité", "prolonger(F1, J2)"), "[K2] une croissance passée n'est pas celle à venir")
chk(lambda: refus("point de départ de la ligne, F1", "prolonger(F2, J1)"), "[K2] on part de la dernière période publiée")
chk(lambda: refus("période datée", "prolonger(F9, J1) * F5 / F9"), "[K2] on ne prolonge qu'un rythme daté")
chk(lambda: refus("pas antérieur", "prolonger(F1, J1)", F1=g("F1", 1e9, FLUX, debut="2027-06-01", fin="2028-01-25", depart=True)), "[K2] on ne prolonge pas depuis l'avenir")
chk(lambda: refus("36 jours", "F8 * J7"), "[K2] un lancement n'est pas le rythme d'une année")
chk(lambda: refus("réponse d'un tiers", "F7 * J7"), "[K2] la prévision d'un tiers n'entre pas dans une formule")
chk(lambda: refus("TOUT le marché", "F4 * J3 * F5") and refus("TOUT le marché", "F4 * J8 * J3 * F5") and refus("déjà", "F1 * J2"),
    "[K2] un volume du marché n'est pas ce que la société vend : sa part servie, une seule fois")
M = {"M1": g("M1", 8e11, (*FLUX, ("marche", 1)), debut="2026-01-01", fin="2026-12-31"), "M2": g("M2", 13e11, (*FLUX, ("marche", 1)), debut="2027-01-01", fin="2027-12-31"),
     "V1": g("V1", 216e9, FLUX, debut="2026-01-01", fin="2026-12-31")}
chk(lambda: abs(calc("suivre(M2, M1, V1, J7)", **M).central - 216e9 * 13 / 8 * 1.1) < 1 and "27 %" in calc("suivre(M2, M1, V1, J7)", **M).lectures[0],
    "[K2] suivre le budget des clients, à part comparée sur la même période")
chk(lambda: refus("même période ; portent sur celle du budget : V1", "suivre(M2, M1, F1, J7)", **M) and refus("ne couvre pas", "suivre(M1, M1, V1, J7)", **M) and refus("à la main", "M2 * V1 / M1 * J7", **M)
    and refus("« ratio »", "suivre(M2, M1, V1, J8)", **M) and refus("deux budgets", "suivre(V1, M1, V1, J7)", **M), "[K2] suivre refuse un trimestre face à une année, et la division à la main")
chk(lambda: abs(calc("moyenne(F9, F10) * net(F5, J6) * J7").central - 16.3e6 * 270000 * 1.1) < 10 and refus("que dans net", "F1 * J6") and refus("net :", "F9 * net(F5, J8)"),
    "[K2] une remise a un seul sens, dans net seulement")
chk(lambda: refus("aucun jugement", "F9 * F5"), "[K2] une fenêtre à venir exige un jugement et sa fourchette")
chk(lambda: abs(calc("moyenne(F9, F10) * net(F5, F6) * J7").central - 16.3e6 * 270000 * 1.1) < 10 and refus("moyenne de", "moyenne(F9, F1)") and refus("net :", "net(F9, F6) * F5 * J7"),
    "[K2] parc moyen et prix net")
r0 = C.referentiel()
for quoi, chg in (("avis pair", lambda r: r.__setitem__("avis", 2)), ("fiche vide", lambda r: r.__setitem__("fiche_de_methode", [])), ("aucun tour", lambda r: r.__setitem__("tours_max", 0))):
    x = copy.deepcopy(r0)
    chg(x)

    def refuse(x=x):
        try:
            K.valider(x)
            return False
        except ValueError:
            return True
    chk(refuse, f"[K1] référentiel refusé : {quoi}")


# [K3] et [K4] : un modèle joué, par consigne.
class Joue:
    def __init__(self, analyste, directeur, juge=None, g=None, gj=None):
        self.g, self.gj, self.types = g, gj, 0            # calculs types : cases, jugements
        self.a, self.d, self.j, self.vus = list(analyste), list(directeur), list(juge or []), []

    async def __call__(self, consigne, message, temperature):
        if "des GABARITS de calcul" in consigne or "Partez des REPÈRES CALCULÉS" in consigne:
            self.types += 1
            return (self.g if "des GABARITS" in consigne else self.gj)
        self.vus.append((consigne[:40], message))
        if "Un analyste propose" in consigne:
            return self.d.pop(0) if self.d else {"juste": True, "faute": "", "preuve": ""}
        if "il lui manque les JUGEMENTS" in consigne:
            return self.j.pop(0) if self.j else None
        return self.a.pop(0) if self.a else None


OUI, NON = {"juste": True}, {"juste": False, "faute": "le filtre est déjà dans la base", "preuve": "porteurs de la  mutation"}
SANS = {"juste": False, "faute": "je n'aime pas", "preuve": "mots qui n'existent nulle part"}


def avis(*xs):
    return asyncio.run(C.evaluer(Joue([], xs), Q, c1))


chk(lambda: avis(NON, NON, OUI).accepte is False and "déjà dans la base" in avis(NON, NON, OUI).fautes[0], "[K3] une faute prouvée par la majorité refuse")
chk(lambda: avis(NON, OUI, OUI).accepte is True, "[K3] une voix seule ne refuse pas")
chk(lambda: avis(SANS, SANS, SANS).accepte is True and len(avis(SANS, SANS, SANS).ecartees) == 3, "[K3] une faute dont la preuve n'existe pas ne compte pas")
chk(lambda: avis(OUI, None, None).accepte is False and avis({"juste": "oui"}, None, None).accepte is False, "[K3] le silence n'est pas un accord")


def ch(formule, js=(), nom="prolonger"):
    return {"nom": nom, "raisonnement": "On part du dernier rythme.", "formule": formule, "jugements": list(js)}


def jg(i="J1", u="croissance", b=.05, c=.11, h=.15, **kw):
    return {"id": i, "quoi": "croissance par trimestre de la ligne", "unite": u, "bas": b, "central": c, "haut": h, "appui": "les trimestres publiés", **kw}


def ja(b, c, h, i="J1"):
    return {"jugements": {i: {"bas": b, "central": c, "haut": h}}}


JS = [ja(.04, .08, .12), ja(.05, .09, .13), ja(.05, .10, .14), ja(.02, .06, .11), ja(.1, .2, .3)]
FS = [F[k] for k in ("F1", "F2", "F4", "F5", "F7")]


def est(a, d=(), j=(), bornes=(), faits=FS):
    m = Joue(a, d, j)
    return asyncio.run(C.estimer(m, Q, faits, UNITES, bornes=bornes)), m


e1, m1 = est([{"chemins": [ch("prolonger(F1, J1)", [jg()])], "a_chercher": [{"quoi": "durée de traitement", "unite": "an"}]}], j=JS)
chk(lambda: abs(e1.trio[1] / (241e9 * 1.09 ** (320 / 91.3125)) - 1) < 1e-9 and "médiane de 5" in e1.retenus[0].termes[1].origine and e1.tours == 1, "[K4] un jugement est la médiane de cinq réponses")
chk(lambda: [(z.besoin, z.quoi, z.unite) for z in e1.a_chercher] == [("", "durée de traitement", "an")], "[K4] ce qui manque est rendu")
chk(lambda: all("+11.0 %" not in msg for c, msg in m1.vus if "Vous êtes analyste dans un fonds. Un calcul" in c + " " or "JUGEMENTS À DONNER" in msg), "[K4] la valeur de l'analyste n'est pas montrée à ceux qui jugent")
e2, m2 = est([{"chemins": [ch("F1 * (1 + J1)", [jg()])]}, {"chemins": [ch("prolonger(F1, J1)", [jg()])]}], j=JS)
chk(lambda: e2.tours == 2 and e2.trio is not None and "que dans prolonger" in m2.vus[1][1], "[K4] un refus du code revient à l'analyste, qui corrige")
FAUTE = {"juste": False, "faute": "mauvaise base", "preuve": "ventes de la ligne"}
e3, m3 = est([{"chemins": [ch("prolonger(F1, J1)", [jg()])]}] * 4, d=[FAUTE] * 12, j=JS)
chk(lambda: e3.trio is None and e3.retenus == () and e3.tours == 4 and len([x for x in e3.motifs if "mauvaise base" in x]) == 12, "[K4] une formule jamais acceptée ne sort pas, les motifs restent")
chk(lambda: "mauvaise base" in m3.vus[4][1], "[K4] la faute relevée revient à l'analyste")
chk(lambda: est([None] * 4)[0].trio is None and any("aucun chemin rendu" in x for x in est([None] * 4)[0].motifs), "[K4] un modèle muet ne rend rien, nommé")
chk(lambda: "PAS encaissée" in m1.vus[0][1] or any("PAS encaissée" in x for x in [__import__("app.modules.calcul.atelier", fromlist=["x"]).definition("remise")]),
    "[K4] une unité propre est définie là où elle se juge")
chk(lambda: "absents de la formule" in " ".join(est([{"chemins": [ch("prolonger(F1, J1)", [jg(), jg("J9")])]}])[0].motifs)
    and "bas < central" in " ".join(est([{"chemins": [ch("prolonger(F1, J1)", [jg(b=.2)])]}])[0].motifs)
    and "entre 0 et 1" in " ".join(est([{"chemins": [ch("F1 * J1", [jg(u="part", h=1.4)])]}])[0].motifs), "[K4] un jugement sans usage, sans fourchette ou hors bornes est refusé")
chk(lambda: est([{"chemins": [ch("prolonger(F1, J1)", [jg()])]}], j=JS, bornes=[O.Borne("consensus", 1e9, O.PLAFOND, ferme=True)])[0].trio is None,
    "[K4] une borne ferme franchie ne sort pas")
e4, _ = est([{"chemins": [ch("prolonger(F1, J1)", [jg()])]}], j=[ja(.1, .05, .2)] * 5)
chk(lambda: e4.trio is not None and any("valeur de l'analyste gardée" in x for x in e4.retenus[0].lectures), "[K4] des jugements invalides ne comptent pas, et cela se lit")
DEUX = {"chemins": [ch("prolonger(F1, J1)", [jg()]), ch("F4 * J2 * J3 * F5", [jg("J2", "part_servie", .3, .5, .6), jg("J3", "an", .4, .5, .7)], "demande")]}
e5, _ = est([DEUX])
chk(lambda: len(e5.retenus) == 2 and min(c.central for c in e5.retenus) < e5.trio[1] < max(c.central for c in e5.retenus) and any("à trancher" in s for s in e5.signaux),
    "[K4] deux chemins indépendants se concilient, un grand écart se signale")
e8, m8 = est([{"chemins": [DEUX["chemins"][0], ch("F4 * J2 * F5", [jg("J2", "part_servie", .3, .5, .6)], "demande")]}, DEUX])
chk(lambda: len(e8.retenus) == 2 and e8.tours == 2 and "vos termes" in m8.vus[4][1], "[K4] un second chemin refusé a droit à une correction, chaque terme avec son unité")
e9, _ = est([{"chemins": [DEUX["chemins"][0], ch("F4 * F5", [], "demande")]}, None])
chk(lambda: len(e9.retenus) == 1 and e9.tours == 2, "[K4] une correction manquée ne perd pas le chemin déjà accepté")
e6, _ = est([{"chemins": [ch("prolonger(F1, J1)", [jg()]), ch("F1 * J2", [jg("J2", "ratio", 1, 1.2, 1.4)], "second")]}])
chk(lambda: len(e6.retenus) == 1 and any("faits communs" in x for x in e6.motifs), "[K4] un second chemin bâti sur le même fait n'en est pas un")
SERVI = g("F20", 5000 * 365.25 / 36, (("an", -1), ("unite", 1)), "patients servis depuis l'approbation", debut="2026-08-26", fin="2026-09-30")
DEM = ch("F4 * J2 * J3 * F5", [jg("J2", "part_servie", .3, .5, .6), jg("J3", "an", .4, .5, .7)], "demande")
def dem(c): return {"jugements": {"J2": {"bas": .01, "central": c, "haut": .9}, "J3": {"bas": .4, "central": .5, "haut": .7}}}
e7, m7 = est([{"chemins": [DEM]}], j=[dem(.05)] * 10, faits=[F["F4"], F["F5"], SERVI])
chk(lambda: any("5,000 en 36 jours, soit 9 %" in m for _, m in m7.vus) and any("déjà servis en 36 jours" in x for x in e7.signaux)
    and est([{"chemins": [DEM]}], j=[dem(.05)] * 5 + [dem(.5)] * 5, faits=[F["F4"], F["F5"], SERVI])[0].signaux == ()
    and not est([{"chemins": [DEM]}], j=[dem(.5)] * 5, faits=[F["F4"], F["F5"], SERVI])[0].signaux, "[K4] ce qui est déjà servi est mis sous les yeux ; l'incohérence est renvoyée une fois, puis signalée")

# [K5] Les calculs types d'abord ; la formule libre en secours. Chiffres du carnet réel (RVMD, NVDA, 2026-12-23).
def cas(**kw): return {k: {"faits": v, "combinaison": "fourchette", "ecart": "identique", "difference": ""} for k, v in kw.items()}
def types(gabs, jug, faits, bornes=(), analyste=()):
    m = Joue(analyste, [], [], {"gabarits": gabs}, {"jugements": jug})
    return asyncio.run(C.estimer(m, Q, faits, UNITES, bornes=bornes)), m
def tr(b, c, h): return {"bas": b, "central": c, "haut": h, "appui": "carnet"}


N1 = g("F1", 241e9, FLUX, "ventes", debut="2026-07-27", fin="2026-10-25", depart=True, source=C.COMPTES)
N0 = g("F2", 195e9, FLUX, "ventes", debut="2026-04-27", fin="2026-07-26", source=C.COMPTES)
PROL = {"gabarit": "prolonger_les_ventes", "utilisable": True, "cases": cas(ventes_recentes=["F2"], croissances_observees=["F3"])}
t1, mt = types([PROL], {"croissance_par_trimestre": tr(.08, .13, .2)}, [N1, N0, F["F3"]])
chk(lambda: 360e9 < t1.trio[1] < 380e9 and mt.vus == [] and mt.types == 6, "[K5] un calcul type qui tient suffit : la formule libre n'est pas appelée")
chk(lambda: abs(dict((x.id, x.central) for x in t1.retenus[0].termes)["ventes_recentes"] - 241e9) < 1, "[K5] le point de départ est imposé par le code, pas choisi")
MED = [g("F1", 41000, (("an", -1), ("unite", 1), ("marche", 1)), "malades par an"), g("F2", .46, UN, "2e ligne", unite="part"), g("F3", 477600, (("$", 1), ("an", -1), ("unite", -1)), "prix affiché"),
       g("F4", 6.2 / 12, (("an", 1),), "durée"), g("F5", 5000 * 365.25 / 36, (("an", -1), ("unite", 1)), "patients ; publié : 5,000 unités sur 36 jours, ramené à l'année par le code", debut="2026-08-26", fin="2026-09-30")]
CPD = {"gabarit": "clients_prix_duree", "utilisable": True, "cases": cas(population=["F1"], part_concernee=["F2"], prix=["F3"], duree=["F4"], clients_deja_servis=["F5"])}
t2, _ = types([CPD], {"part_servie": tr(.35, .55, .75), "remise": tr(.05, .15, .3)}, MED)
chk(lambda: abs(t2.trio[1] / 2.18e9 - 1) < .01 and [z.besoin for z in t2.a_chercher] == ["clients_prix_duree.part_servie", "clients_prix_duree.remise"], "[K5] clients × part servie × durée × prix net : le cas réglé rend 2,18 Md$ ; une case qu'un fait remplirait se cherche")
t3, m3_ = types([CPD], {"part_servie": tr(.1, .2, .3), "remise": tr(.05, .15, .3)}, MED)
chk(lambda: t3.trio is None and any("déjà servis en 36 jours" in x for x in t3.motifs) and len(m3_.vus) > 0, "[K5] moins de clients en un an que déjà servis : refusé, puis formule libre")
t4, _ = types([PROL], {"croissance_par_trimestre": tr(.08, .13, .2)}, [N1, N0, F["F3"]], bornes=[O.Borne("consensus", 1e9, O.PLAFOND, ferme=True)])
chk(lambda: t4.trio is None and any("formule libre" in x for x in t4.motifs), "[K5] un calcul type au-dessus du plafond ne sort pas")
t7, _ = types([PROL, {"gabarit": "clients_prix_duree", "utilisable": False, "manque": [{"case": "duree", "chercher": "x"}, {"case": "prix", "chercher": "prix net"}]},
              {"gabarit": "depense_des_clients", "utilisable": False, "manque": [{"case": "ventes_recentes", "chercher": "ventes 2027"}]}], {"croissance_par_trimestre": tr(.08, .13, .2)}, [N1, N0, F["F3"]])
chk(lambda: [z.besoin for z in t7.a_chercher] == ["clients_prix_duree.prix"], "[K5] on ne cherche ni les ventes de la ligne, que ses comptes disent, ni une croissance à venir")
DEP = {"gabarit": "depense_des_clients", "utilisable": True, "cases": cas(depense_visee=["M2"], depense_recente=["M1"])}
ABO = {"gabarit": "abonnes_prix", "utilisable": False, "manque": [{"case": "base_de_clients", "chercher": "nombre de clients"}]}
JD = {"croissance_par_trimestre": tr(.08, .13, .2), "evolution_de_la_part": tr(.85, 1, 1.15)}
BUD = [g("M1", 8e11, FLUX, "budget 2026", debut="2026-01-01", fin="2026-12-31"), g("M2", 13e11, FLUX, "budget 2027", debut="2027-01-01", fin="2027-12-31")]
t8, _ = types([PROL, DEP, ABO], JD, [N1, N0, F["F3"], *BUD])
t9, _ = types([PROL, ABO], JD, [N1, N0, F["F3"]])
chk(lambda: len(t8.retenus) == 2 and t8.a_chercher == () and [z.besoin for z in t9.a_chercher] == ["abonnes_prix.base_de_clients"], "[K5] deux chemins qui concordent suffisent : on n'en cherche pas un troisième")
def loin(fin, cas_, jug, faits):
    q = C.Question("ligne", FLUX, f"{fin - 1}-01-26", f"{fin}-01-25")
    m = Joue([], [], [], {"gabarits": cas_}, {"jugements": jug})
    return asyncio.run(C.estimer(m, q, faits, UNITES))
BUDS = [N1, N0, F["F3"], *BUD]
l1 = loin(2031, [PROL], JD, BUDS)
chk(lambda: l1.trio is None and any("ne se prolonge plus" in x for x in l1.motifs) and loin(2028, [PROL], JD, BUDS).trio is not None, "[K5] un rythme trimestriel ne se prolonge pas au-delà de deux ans")
chk(lambda: any("aucun gabarit retenu" in x for x in loin(2028, [], JD, BUDS).motifs), "[K5] aucun calcul proposé : renvoyé, au moins un doit servir")
QL = C.Question("ligne", FLUX, "2030-01-26", "2031-01-25")
def trop_loin():
    try:
        C.calculer("x", "prolonger(F1, J1)", {**F, **J}, QL)
    except C.FormuleRefusee as exc:
        return "si loin" in str(exc)
chk(trop_loin, "[K2] la formule libre non plus ne prolonge pas au-delà de deux ans")
l2 = loin(2031, [DEP], {**JD, "passage_depense_visee": tr(1.2, 1.5, 1.8)}, BUDS)
l3 = loin(2028, [DEP], JD, BUDS)
chk(lambda: abs(l2.trio[1] / l3.trio[1] - 1.5) < 1e-6 and any("celui de 2030" in x.quoi for x in l2.a_chercher), "[K5] un budget d'une autre année demande son évolution, et se cherche")
# [K10] La saison n'est pas la tendance (Schneider, Energy Management, 2026-12-25).
def saison(choisis, *autres, suites=(.179, -.009)):
    fs = [N1, N0, *(g(f"S{i}", x, UN, "croissance d'un trimestre sur l'autre", unite="croissance", source=C.COMPTES) for i, x in enumerate(suites, 1)), *autres]
    e, m = types([{**PROL, "cases": cas(ventes_recentes=["N1"], croissances_observees=choisis)}], {"croissance_par_trimestre": tr(.02, .04, .06)}, fs)
    return e, " ".join(z for c in e.retenus for z in c.lectures)
YOY = g("Y1", .188, UN, "croissance organique d'Energy Management au T3 2026", unite="croissance")
chk(lambda: "SUR UN AN" in saison(["S1", "S2", "Y1"], YOY)[1] and "d'un trimestre sur l'autre : " not in saison(["S1", "S2", "Y1"], YOY)[1], "[K10] des variations trimestrielles de signes opposés cèdent à la croissance sur un an")
chk(lambda: any("c'est la saison" in x for x in saison(["S1", "S2"], YOY)[0].motifs), "[K10] non choisie, elle est redemandée")
chk(lambda: saison(["S1", "S2"])[0].trio is not None and saison(["S1", "S2"], g("Y2", .1, UN, "croissance du groupe (PRÉVU)", unite="croissance"))[0].trio is not None, "[K10] sans croissance publiée sur un an, on garde ce qu'on a")
chk(lambda: "observées d'un trimestre sur l'autre" in saison(["S1", "S2", "Y1"], YOY, suites=(.13, .23))[1], "[K10] toujours en hausse : rien ne change")
# [K9] Ce qui grandit se juge sur un an, le code cumule (NVDA Hyperscale, 2026-12-25 : × 1,35 « de 2027 à 2028 » gardé pour 2029 et 2030, deux ans de ventes à l'arrêt).
def annees(cas_, faits, jug, fins=(2029, 2030, 2031)):
    prec, out, choix, recus = None, [], (), []
    for fin in fins:
        m = Joue([], [], [], {"gabarits": cas_}, {"jugements": jug})
        async def ap(c, msg, t, m=m):
            recus.append(msg)
            return await m(c, msg, t)
        e = asyncio.run(C.estimer(ap, C.Question("ligne", FLUX, f"{fin - 1}-01-26", f"{fin}-01-25"), faits, UNITES, choix=choix, precedent=prec))
        choix, prec = e.choix or choix, {**(prec or {}), **e.juges}
        out.append(e)
    return out, recus
JC = {**JD, "passage_depense_visee": tr(1.2, 1.35, 1.5), "evolution_du_budget_sur_un_an": tr(1.0, 1.1, 1.2)}
c9, r9 = annees([DEP], BUDS, JC)
chk(lambda: all(abs(b.trio[1] / a.trio[1] - 1.1) < 1e-6 for a, b in zip(c9, c9[1:])), "[K9] un budget en hausse de 10 % par an fait des ventes en hausse de 10 % par an, sans plateau")
chk(lambda: abs(c9[0].trio[1] / l3.trio[1] - 1.35) < 1e-6 and "depense_des_clients.passage_depense_visee" in c9[0].juges, "[K9] la première année après le budget publié se juge comme avant")
chk(lambda: c9[2].trio[2] / c9[2].trio[1] > 1.005 * c9[1].trio[2] / c9[1].trio[1], "[K9] l'incertitude s'accumule avec les années")
chk(lambda: any("retenu ensuite" in x and "en 2028" in x and "en 2029" in x for x in r9) and not any("d'avant : passage_depense" in x or "d'avant : evolution_du_budget" in x for x in r9), "[K9] le chemin déjà retenu est montré ; un facteur de croissance n'est jamais à « garder »")
ABC = [g("F1", 1e7, (("unite", 1),), "abonnés", debut="2026-10-01", fin="2026-12-01"), g("F2", 1000, (("$", 1), ("an", -1), ("unite", -1)), "prix par abonné et par an")]
ABG = {"gabarit": "abonnes_prix", "utilisable": True, "cases": cas(base_de_clients=["F1"], prix=["F2"])}
b9, _ = annees([ABG], ABC, {"evolution_de_la_base": tr(1.1, 1.3, 1.5), "evolution_de_la_base_sur_un_an": tr(1.05, 1.2, 1.3), "evolution_du_prix": tr(.9, 1, 1.1)}, (2028, 2029, 2030))
chk(lambda: abs(b9[0].trio[1] - 1.3e10) < 1 and all(abs(b.trio[1] / a.trio[1] - 1.2) < 1e-6 for a, b in zip(b9, b9[1:])), "[K9] même cause, même remède : un parc d'abonnés se cumule aussi")
def range_(e):
    c = e.retenus[0]
    return {"nom": c.nom, "formule": c.formule, "bas": c.bas, "central": c.central, "haut": c.haut, "termes": [{"id": x.id, "quoi": x.quoi, "bas": x.bas, "central": x.central, "haut": x.haut, "genre": x.genre, "unite": x.unite} for x in c.termes]}
def entraine():
    a, b = range_(c9[0]), range_(c9[1])
    return C.cumul(a)[1] == 1.35 and abs(C.recalculer(b, {C.DEJA: C.cumul(C.recalculer(a, {"passage_depense_visee": (1.5, 2.7, 3.0)}))})["central"] / b["central"] - 2) < 1e-9
chk(entraine, "[K9] corrigée, une année entraîne la suivante")
l4 = loin(2028, [{**DEP, "cases": cas(depense_visee=["M1"], depense_recente=["M1"])}], JD, BUDS)
SANS = loin(2028, [DEP], JD, [N1, N0, F["F3"], BUD[0], g("M2", 13e11, FLUX, "budget du dernier exercice")])
chk(lambda: any("on ne sait pas de quelle année est le budget visé" in x for x in SANS.motifs) and l3.trio is not None, "[K5] un budget sans année ne sert pas : il rendrait le même chiffre chaque année")
chk(lambda: any("doit suivre le budget récent" in x for x in l4.motifs), "[K5] deux budgets de la même année ne disent aucune évolution")
def suite(prec=None, choix=None, faits=(N0, F["F3"], N1)):
    m = Joue([], [], [], None, {"jugements": {"croissance_par_trimestre": tr(.08, .13, .2), "evolution_de_la_part": tr(.8, .9, 1.1)}})
    m.recus = []
    vrai = m.__call__
    async def ap(c, msg, t):
        m.recus.append(msg)
        return await vrai(c, msg, t)
    return asyncio.run(C.estimer(ap, Q, list(faits), UNITES, choix=choix, precedent=prec)), m
FN = g("F9", 1.0, UN, "fait neuf", unite="part")
R1 = [C.Grandeur(**{**x.__dict__, "id": f"F{i}"}) for i, x in enumerate((FN, N1, N0, F["F3"], *BUD), 1)]       # le carnet s'est enrichi : tous les numéros bougent
s8, ms8 = suite({"depense_des_clients.evolution_de_la_part": (.9, 1.234, 1.3)}, t8.choix, R1)
chk(lambda: {c.nom for c in s8.retenus} == {"prolonger_les_ventes", "depense_des_clients"} and not any("GABARITS" in x for x in ms8.recus), "[K5] le modèle d'une ligne se reprend sans être rediscuté, même si les faits changent de numéro")
chk(lambda: any("1.23 / 1.3" in x for x in ms8.recus) and s8.juges["depense_des_clients.evolution_de_la_part"][1] == .9, "[K5] le jugement de l'année d'avant est montré, celui de l'année est rendu")
# Copié du réel (RVMD, 2026-12-23) : le nombre et la part viennent de la même phrase, qui dit que l'un EST l'autre.
PHR = "approximately 56,000 patients with PDAC, representing more than 90% of PDAC diagnoses"
VOL = g("F1", 56000, (("an", -1), ("unite", 1), ("marche", 1)), "malades RAS mutants", origine=f"societe 2026 « {PHR} »")
PRT = g("F2", .9, UN, "part des diagnostics", unite="part", origine=f"societe 2026 « {PHR} »")
CPR = {"gabarit": "clients_prix_duree", "utilisable": True, "cases": cas(population=["F1"], part_concernee=["F2"], prix=["F3"], duree=["F4"])}
JP = {"part_servie": tr(.35, .55, .75), "remise": tr(.05, .15, .3)}
a1, _ = types([CPR], JP, [VOL, PRT, *MED[2:4]])
a2, _ = types([CPR], JP, [VOL, C.Grandeur(**{**PRT.__dict__, "origine": "societe « Of these patients, 90% are treated »"}), *MED[2:4]])
chk(lambda: a1.trio is None and any("compte la restriction deux fois" in x for x in a1.motifs) and a2.trio is not None, "[K5] « représentant plus de 90 % » : la part décrit le nombre, elle ne le réduit pas")
chk(lambda: refus("deux fois", "F1 * F2 * J2 * J3 * F5", F1=VOL, F2=PRT), "[K2] la formule libre non plus ne compte pas deux fois la même restriction")
SOM = {**CPR, "cases": {**CPR["cases"], "part_concernee": {"faits": ["F2", "F5"], "combinaison": "somme", "ecart": "identique", "difference": ""}}}
a3, _ = types([SOM], JP, [MED[0], C.Grandeur(**{**PRT.__dict__, "origine": ""}), *MED[2:4], g("F5", .2, UN, "résécables", unite="part")])
chk(lambda: a3.trio is None and any("ne dépasse pas 100 %" in x for x in a3.motifs), "[K5] deux parts ne s'additionnent pas au-delà de 100 %")
def filtres(comb):
    return types([{**CPR, "cases": {**CPR["cases"], "part_concernee": {"faits": ["F2", "F5"], "combinaison": comb, "ecart": "identique", "difference": ""}}}], JP,
                 [MED[0], g("F2", .9, UN, "mutés", unite="part"), *MED[2:4], g("F5", .2, UN, "opérables", unite="part")])[0]
chk(lambda: filtres("fourchette").trio is None and any("SUCCESSIFS" in x for x in filtres("fourchette").motifs)
    and abs(next(x.central for x in filtres("produit").retenus[0].termes if x.id == "part_concernee") - .18) < 1e-9, "[K5] deux filtres successifs se multiplient ; leur milieu n'a pas de sens")
t5, _ = types([{"gabarit": "prolonger_les_ventes", "utilisable": True, "cases": cas(ventes_recentes=["F1"], croissances_observees=["F7"])}], {}, [N1, F["F7"]])
t6, _ = types([{"gabarit": "prolonger_les_ventes", "utilisable": True, "cases": cas(ventes_recentes=["F1"], croissances_observees=["F9"])}], {"croissance_par_trimestre": tr(.08, .13, .2)}, [N1, F["F9"]])
chk(lambda: t5.trio is None and any("prévision des ventes" in x for x in t5.motifs) and t6.trio is None and any("il faut « croissance »" in x for x in t6.motifs),
    "[K5] une case refuse la prévision d'un tiers ou une autre unité")
def lues(quoi, v=.08, **kw):
    r = types([PROL], {"croissance_par_trimestre": tr(.01, .02, .03)}, [N1, N0, g("F3", v, UN, quoi, unite="croissance", debut="2026-07-01", fin="2026-09-30", **kw)])[0].retenus
    return r[0].lectures if r else ("",)
AN = lues("Croissance organique du chiffre d'affaires au T3")
chk(lambda: "SUR UN AN" in AN[0] and "+1.9 %" in AN[0] and "SUR UN AN" in lues("croissance annuelle", origine="« up 21% from the previous quarter and up 110% from a year ago »")[0], "[K5] une croissance publiée sans autre mention est sur un an : le code la ramène au trimestre")
chk(lambda: all("SUR UN AN" not in x[0] and "+8 %" in x[0] for x in (lues("croissance séquentielle"), lues("croissance", origine="« up 8% from the previous quarter »"), lues("croissance", source=C.COMPTES))), "[K5] dite séquentielle, ou calculée par le code, elle se lit telle quelle")
MUET = [MED[0], g("F2", .46, UN, "reçoivent une 2e ligne — États-Unis, base non dite", unite="part"), *MED[2:4]]
def base_muette(faits):
    return types([{**CPR, "cases": cas(population=["F1"], part_concernee=["F2"], prix=["F3"], duree=["F4"])}], {**JP, "part_concernee": tr(.3, .34, .4)}, faits)[0]
chk(lambda: {x.id: (x.central, x.genre) for x in base_muette(MUET).retenus[0].termes}["part_concernee"] == (.34, C.JUGEMENT) and {x.id: x.genre for x in base_muette([*MED[:4]]).retenus[0].termes}["part_concernee"] == C.FAIT,
    "[K5] « 46 % » dont on ne sait pas de qui : une indication, pas un multiplicateur")
def servie(propre): return base_muette([MED[0], g("F2", .22, UN, "part des éligibles traités par notre produit", unite="part", propre=propre), *MED[2:4]])
chk(lambda: servie(True).trio is None and any("ce que la société sert" in x for x in servie(True).motifs) and servie(False).trio is not None, "[K5] la part que la société sert ne restreint pas la population : elle compterait deux fois")

# [K6] Un produit pas encore vendu : chaque restriction a son nom et ne sert qu'une fois (cas de RVMD, 2026-12-24).
QP = C.Question("Ventes au pic, supposé approuvé", FLUX, "2034-01-01", "2034-12-31", C.AU_PIC)
POUMON = "approximately 60,000 patients with NSCLC, representing approximately 30% of NSCLC diagnoses"
FP = [g("F1", 60000, (("an", -1), ("unite", 1), ("marche", 1)), "malades RAS mutés", origine=f"« {POUMON} »"), g("F2", .3, UN, "part RAS", unite="part", origine=f"« {POUMON} »"),
      g("F3", .5, UN, "reçoivent une 2e ligne", unite="part"), g("F4", 477600, (("$", 1), ("an", -1), ("unite", -1)), "prix affiché"), g("F5", .6, (("an", 1),), "durée médiane"),
      g("F6", 2, (("an", 1),), "durée maximale de traitement"), g("F7", 168720, (("$", 1), ("an", -1), ("unite", -1)), "Threshold price at $150,000/QALY")]


def pic(cases=None, terr="États-Unis", jug=None, seg=""):
    def c(fs, **z): return {"faits": fs, "combinaison": "", "nature": "observe", "ecart": "identique", "difference": "", **z}
    cs = {"population": c(["F1"]), "profil": {"etat": "inclus", "mots": "malades RAS mutés", "faits": []}, "etape": c(["F3"], etat="fait"), "acces": {"etat": "a_juger", "faits": []}, "prix": c(["F4"]), "duree": c(["F5"]), **(cases or {})}
    m = Joue((), [], [], {"gabarits": [{"gabarit": "clients_par_filtres", "utilisable": True, "territoire": terr, "cases": cs}]},
             {"jugements": {"profil": tr(.2, .3, .4), "etape": tr(.3, .5, .6), "acces": tr(.6, .8, .9), "part_servie": tr(.3, .5, .6), "remise": tr(.1, .2, .3), "duree": tr(.4, .6, .8), "reste_du_monde": tr(0, .4, .8), "passage_prix": tr(.9, 1, 1.1), **(jug or {})}})
    return asyncio.run(C.estimer(m, C.Question(QP.texte, FLUX, QP.debut, QP.fin, QP.jeu, seg), FP, UNITES)), m, c


_, _, CC = pic()
def ids(e): return {t.id: t.central for t in e.retenus[0].termes}
p1, mp, _ = pic()
chk(lambda: abs(p1.trio[1] / (60000 * .5 * .8 * .5 * 477600 * .8 * .6 * 1.4) - 1) < 1e-9 and "profil" not in ids(p1), "[K6] population × filtres nommés × part servie × durée × prix net, et le reste du monde")
p2, _, _ = pic({"profil": CC(["F2"], etat="fait")})
chk(lambda: p2.trio == p1.trio, "[K6] « représentant 30 % des cas » : déjà compris, ni multiplié ni rejugé")
p3, _, _ = pic({"profil": CC(["F3"], etat="fait")})
chk(lambda: p3.trio is None and any("ne se compte qu'une fois" in x for x in p3.motifs), "[K6] un même fait ne sert pas deux filtres")
p4, _, _ = pic({"duree": CC(["F6"])})
chk(lambda: ids(p4)["duree"] == .6 and p4.trio is not None, "[K6] une durée maximale éclaire le jugement, elle n'est pas la durée")
p5, _, _ = pic({"prix": CC(["F7"])})
chk(lambda: p5.trio is None and any("observé" in x for x in p5.motifs), "[K6] un prix seuil n'est pas un prix payé")
p6, _, _ = pic({"etape": CC(["F3"], etat="fait", nature="suppose")})
chk(lambda: any("à votre jugement" in x for x in p6.retenus[0].lectures) and [x.genre for x in p6.retenus[0].termes if x.id == "etape"] == [C.JUGEMENT], "[K6] un chiffre supposé ne remplit pas un filtre")
chk(lambda: "reste_du_monde" not in ids(pic(terr="monde")[0]) and pic(terr="")[0].trio is None, "[K6] le territoire se dit ; une population mondiale n'a pas de reste du monde")
chk(lambda: pic({"etape": {"faits": []}})[0].trio is None, "[K6] un filtre dont l'état n'est pas dit est renvoyé")
chk(lambda: "profil" in ids(pic(seg="KRAS G12D")[0]) and "profil" not in ids(pic(seg="RAS G12 / KRAS mutés")[0]), "[K6] une famille de mutations n'est pas la mutation visée : ce filtre-là reste à juger")
chk(lambda: any("se prouve" in x for x in pic({"profil": {"etat": "inclus", "mots": "tous stades", "faits": []}})[0].motifs), "[K6] « déjà inclus » se prouve par les mots de la population")
chk(lambda: "malades RAS mutés" in next(x.quoi for x in p1.retenus[0].termes if x.id == "acces") and "profil, etape" in next(x.quoi for x in p1.retenus[0].termes if x.id == "acces"), "[K6] celui qui juge un filtre sait de quoi son pourcentage est la part")

# [K7] Un jugement corrigé par vous : le chiffre se refait sans modèle.
def range_(c): return {"nom": c.nom, "bas": c.bas, "central": c.central, "haut": c.haut, "termes": [{"id": x.id, "quoi": x.quoi, "genre": x.genre, "unite": x.unite, "bas": x.bas, "central": x.central, "haut": x.haut} for x in c.termes]}
def non(mot, *a):
    try:
        C.recalculer(*a)
    except C.FormuleRefusee as exc:
        return mot in str(exc)
    return False


R1, RP, R2 = (range_(e.retenus[0]) if e.retenus else {"nom": "absent"} for e in (p1, t1, t2))
chk(lambda: abs(C.recalculer(R1, {"part_servie": (.2, .25, .3)})["central"] / R1["central"] - .5) < 1e-9 and abs(C.recalculer(R2, {"part_servie": (.35, .55, .75)})["central"] / R2["central"] - 1) < 1e-9, "[K7] la part servie divisée par deux, les ventes aussi")
chk(lambda: 1.0 < C.recalculer(RP, {"croissance_par_trimestre": (.08, .15, .2)})["central"] / RP["central"] < 1.15 and C.recalculer(RP, {})["bas"] == RP["bas"], "[K7] une croissance corrigée se compose sur la même distance")
chk(lambda: non("pas un jugement", R2, {"population": (1, 2, 3)}) and non("de 0 à 1", R2, {"part_servie": (.5, .9, 1.2)}) and non("formule libre", {**R2, "nom": "x"}, {}) and non("ne redonne pas", {**R2, "central": 1e9}, {}), "[K7] ni un fait, ni une part impossible, ni un calcul qui ne redonne pas son chiffre")

# [K8] Une année lointaine que rien de publié ne porte : l'année d'avant et une croissance qui s'use (ACIE de NVDA, 2026-12-24 : 390 Md$, puis rien, puis 89).
def lointaine(avant, bornes=()):
    m = Joue((), [], [], {"gabarits": [PROL]}, {"jugements": {"croissance_par_trimestre": tr(.05, .1, .15), "croissance_annuelle": tr(.05, .15, .25)}})
    m.recus = []

    async def ecoute(consigne, msg, t):
        m.recus.append(msg)
        return await m(consigne, msg, t)
    return asyncio.run(C.estimer(ecoute, C.Question("la ligne dans quatre ans", FLUX, "2029-01-26", "2030-01-25"), [N1, N0, F["F3"]], UNITES, avant=avant, bornes=bornes)), m


AV = ((2e11, 2.2e11, 2.4e11), (2.5e11, 3e11, 3.6e11))
s8_, m8_ = lointaine(AV)
chk(lambda: abs(s8_.trio[1] / 3.45e11 - 1) < 1e-9 and s8_.a_chercher == () and any("prolongée" in x for x in s8_.signaux) and s8_.trio[0] < 2.9e11, "[K8] l'année d'avant × une croissance jugée, sa fourchette comprise, et c'est dit")
chk(lambda: any("+36 %" in x and "économie mondiale" in x for x in m8_.recus), "[K8] ceux qui jugent voient le ralentissement et où il mène")
chk(lambda: lointaine(())[0].trio is None, "[K8] sans année d'avant, rien n'est inventé")
R8 = range_(s8_.retenus[0]) if s8_.retenus else {"nom": "absent"}
chk(lambda: abs(C.recalculer(R8, {"ventes_annee_avant": (1.25e11, 1.5e11, 1.8e11)})["central"] / R8["central"] - .5) < 1e-9, "[K8] l'année d'avant corrigée, celle-ci suit")
sys.exit(B.summary())
