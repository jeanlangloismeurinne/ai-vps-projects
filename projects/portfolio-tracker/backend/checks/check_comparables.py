"""`app/modules/comparables/` — à qui la société se compare, et ce que cela dit (hors ligne).

  [Q1] les noms : la phrase est dans son passage, le nom dans la phrase, un rôle connu ; un nom deux fois dans le même rôle n'en fait qu'un
  [Q2] le rattachement : autres noms, formes juridiques, début de nom porté par un seul ; jamais deviné entre deux
  [Q3] le sort de chacun : soi-même, celui qui fait pour son propre usage, les salaires seuls, l'absent de la table, vos retraits et ajouts
  [Q4] le métier : une voix par société, cinq ans au moins ; moins de huit, l'industrie complète ; toujours trop peu, rien
  [Q5] l'usure : ce qu'une société de recherche garde de son écart, dix ans après ; la dispersion de celles parties de haut
  [Q6] la chute : trois ans au plus, jamais une branche cédée, le quart le plus touché, chaque point porté par assez de sociétés
  [Q7] relever et relire : plafond, refus en clair, le document le plus récent, la relecture survit à un nouveau relevé
  [Q8] la table réelle : une société, un numéro ; les marges manquantes ; les industries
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
from app.modules.comparables import contrat as C  # noqa: E402
from app.modules.comparables import liste as L  # noqa: E402
from app.modules.comparables import mesures as M  # noqa: E402

B = Bilan()


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


VRAIE = M.table


def poser(t):
    M.table = (lambda: t) if t is not None else VRAIE
    for f in (M._derniere, M.usure, M.croissances, L._index):
        f.cache_clear()


def soc(nom, ans, sic="3674", aussi=(), titres=()):
    return {"nom": nom, "aussi": list(aussi), "titres": list(titres), "sic": sic, "ans": {str(a): list(x) for a, x in ans.items()}}


def plat(v=2000, m=.2, rd=.1, de=2015, a=2020):
    return {y: (v, m, rd, 0) for y in range(de, a + 1)}


FICHE = N(raison_sociale="MAISON CORP", references=(N(registre="sec_cik", valeur="0001"),))
SS = {"1": soc("MAISON CORP", plat(m=.6)), "2": soc("ADVANCED MICRO DEVICES, INC.", plat(m=.1), aussi=("AMD INC",), titres=("AMD",)), "3": soc("Broadcom Inc.", plat(m=.4), aussi=("Avago Technologies LTD",)),
      "4": soc("QUALCOMM INC/DE", plat(m=.3)), "5": soc("AMAZON.COM, INC.", plat(m=.05), "5961"), "6": soc("General Foods Corp", plat(), "2000"), "7": soc("General Motors Co", plat(), "3711"), "8": soc("Hewlett Packard Enterprise Company", plat(m=.08), "3570"),
      "9": soc("Bord", {2026: (2000, .1, .1, 0)}, "9999")}
poser({"societes": SS, "metiers": {"3674": "Semiconductors"}})

# ── [Q1] ──
PS = [{"id": "P1", "genre": "derniers_comptes_annuels", "le": "2026-02-01", "adresse": "https://x/10k", "texte": "Our competitors include suppliers of GPUs such as AMD, Broadcom,\nand Qualcomm Incorporated, or Amazon for its internal needs."},
      {"id": "P2", "genre": "document_de_convocation", "le": "2026-05-01", "adresse": "https://x/def", "texte": "Peer group\tBroadcom\tGeneral Foods\tSiemens"}]
dit = lambda *xs: L.lire_noms({"societes": [dict(zip(("nom", "role", "passage", "phrase", "pour_soi"), x)) for x in xs]}, PS)  # noqa: E731
bons = dit(("AMD", "rival", "P1", "GPUs such as AMD, Broadcom, and Qualcomm Incorporated", False), ("AMD, Inc.", "rival", "P1", "AMD", False), ("Intel", "rival", "P1", "GPUs such as AMD", False), ("Broadcom", "rival", "P2", "GPUs such as AMD, Broadcom", False),
           ("Broadcom", "client", "P1", "AMD, Broadcom", False), ("Broadcom", "rival", "P1", "AMD, Broadcom", False), ("Broadcom", "remuneration", "P2", "Peer group Broadcom", False), ("AMD", "rival", "P1", "such as AMD, Broadcom", False))
chk(lambda: [(x["nom"], x["role"]) for x in bons] == [("AMD", "rival"), ("Broadcom", "rival"), ("Broadcom", "remuneration")] and [x["adresse"] for x in bons[:2]] == ["https://x/10k"] * 2, "[Q1] chaque nom retrouvé mot pour mot, dans SA phrase et SON passage ; un doublon n'en fait qu'un")
chk(lambda: L.lire_noms(None, PS) == [] and L.lire_noms({"societes": "x"}, PS) == [], "[Q1] une réponse sans forme : rien, sans casser")
chk(lambda: L.fenetres(["Competition", "suppliers such as Advanced Micro, Broadcom, Intel, and others", "x"] + ["rien"] * 20 + ["We operate in France, Germany, Italy, Spain"]) == [(0, 3)], "[Q1] une liste de noms près du mot concurrence ; une liste de pays, non")

# ── [Q2] ──
chk(lambda: [L.rattacher(x) for x in ("AMD", "Advanced Micro Devices", "Avago Technologies", "Qualcomm Incorporated", "Hewlett Packard Enterprise", "Amazon")] == ["2", "2", "3", "4", "8", "5"], "[Q2] sigle coté, autre nom, forme juridique, début de nom")
chk(lambda: L.rattacher("General") == "" and L.rattacher("Siemens") == "" and L.rattacher("") == "", "[Q2] un nom que deux sociétés portent, ou inconnu : jamais deviné")

# ── [Q3] ──
R = {"genre": "releve", "emetteur": "X", "le": "2026-12-24", "a": 0., "usd": .001, "societes": [
    {"nom": n, "role": r, "pour_soi": s, "phrase": f"… {n} …", "adresse": "https://x", "le": "2026-02-01"} for n, r, s in
    (("AMD", "rival", False), ("Broadcom", "rival", False), ("Avago Technologies", "panel", False), ("Amazon", "rival", True), ("General Foods", "remuneration", False), ("Siemens", "rival", False), ("Maison Corp", "rival", False), ("Hewlett Packard Enterprise", "panel", False))]}
e = L.etat([R], FICHE)
sort = {y["nom"]: y["hors"] for y in e["societes"]}
chk(lambda: e["retenues"] == ["2", "3", "8"] and "Maison Corp" not in sort and e["soi"] == "1" and e["industrie"] == "3674" and e["industrie_dite"] == "Semiconductors", "[Q3] retenues : celles du métier, dans la table ; jamais la société elle-même")
chk(lambda: "propre usage" in sort["Amazon"] and "salaires" in sort["General Foods"] and "pas dans la table" in sort["Siemens"] and next(y for y in e["societes"] if y["nom"] == "Broadcom")["roles"] == ["rival", "panel"], "[Q3] chacune des autres dit pourquoi ; deux noms d'une même société n'en font qu'une")
V = {"genre": "relecture", "emetteur": "X", "le": "2026-12-25", "auteur": "u", "retirer": [{"nom": "HPE Hewlett Packard Enterprise", "motif": "serveurs"}, {"nom": "Hewlett Packard Enterprise", "motif": "serveurs"}], "ajouter": [{"nom": "Qualcomm", "motif": "puces"}, {"nom": "Amazon", "motif": "je la veux"}]}
v = L.etat([R, V], FICHE)
chk(lambda: sorted(v["retenues"]) == ["2", "3", "4", "5"] and v["relue_le"] == "2026-12-25" and "retiré par vous : serveurs" == {y["nom"]: y["hors"] for y in v["societes"]}["Hewlett Packard Enterprise"], "[Q3] vos retraits et vos ajouts l'emportent, motif gardé")
chk(lambda: L.etat([R, {**V, "retirer": [{"nom": "Qualcomm", "motif": "x"}], "ajouter": []}], FICHE)["otees"] == ["4", "5"], "[Q3] un retrait vaut aussi pour une société que la liste ne nomme pas : elle ne revient pas par l'industrie")
chk(lambda: sorted(L.etat([R, V, {**R, "le": "2026-12-26"}], FICHE)["retenues"]) == ["2", "3", "4", "5"], "[Q7] votre relecture survit à un nouveau relevé")
etranger = N(raison_sociale="Etrangère SE", references=(N(registre="lei", valeur="X"),))
chk(lambda: L.etat([R], etranger)["industrie"] in ("3674",) and L.etat([], etranger)["industrie"] == "" and L.etat([], etranger)["le"] == "" and L.etat([{**R, "societes": R["societes"][-1:]}], etranger)["industrie"] == "", "[Q3] une société hors des États-Unis prend l'industrie que deux au moins de sa liste partagent")

# ── [Q4] ──
def etat(retenues=(), industrie="3674", soi="1", hors=()):
    return {"retenues": list(retenues), "industrie": industrie, "industrie_dite": "Semiconductors", "soi": soi, "societes": [], "otees": list(hors)}


ind = {f"i{k}": soc(f"Puce {k}", plat(m=.1 * k)) for k in range(1, 8)}
def avec(**plus):
    return {"metiers": {}, "societes": {"1": soc("Maison", plat(m=.6)), **ind, **plus, "bord": soc("Bord", {2026: (2000, .1, .1, 0)}, "9999")}}


poser(avec(a=soc("Nommée", {**plat(m=.8), 2017: (2000, .95, .1, 0)}, "9998"), i4=soc("Puce 4", {**plat(m=.4), 2016: (2000, .9, .1, 0)})))
m1 = M.metier(etat(["a"]))
chk(lambda: (m1.societes, m1.nommees, m1.complete) == (8, 1, True) and abs(m1.marge - .45) < 1e-9 and m1.meilleure == ("Nommée", 2017, .95), "[Q4] l'industrie complète la liste, une voix par société, et c'est dit")
chk(lambda: M.metier(etat(["a"], hors=["i1"])) is None and M.metier(etat(["a"], industrie="")) is None, "[Q4] ce que vous retirez ne revient pas par l'industrie ; sept sociétés, rien")
poser(avec(a=soc("Nommée", plat(m=.8), "9998"), solaire=soc("Panneaux", plat(m=.0, rd=.01))))
chk(lambda: M.metier(etat(["a"])).societes == 8, "[Q4] un code d'industrie mêle des métiers : qui ne vit pas de recherche ne complète pas une liste qui en vit")
poser(avec(a=soc("Courte", plat(de=2018, m=.8), "9998")))
chk(lambda: M.metier(etat(["a"])) is None, "[Q4] trois années ne font pas une société suivie")
poser(avec(**{f"n{k}": soc(f"Nom {k}", plat(m=.5), "9998") for k in range(8)}))
chk(lambda: (lambda z: (z.societes, z.complete, z.marge))(M.metier(etat([f"n{k}" for k in range(8)]))) == (8, False, .5), "[Q4] huit nommées suffisent : l'industrie ne dilue pas")

# ── [Q5] ──
poser({"metiers": {}, "societes": {f"s{k}": soc(f"S{k}", plat(m=.05 * k, rd=.05)) for k in range(1, 10)} | {"bord": soc("Bord", {2026: (2000, .1, .1, 0)}, "9999")}})
ar = M.avant_recherche(etat([f"s{k}" for k in range(1, 10)]))
chk(lambda: all(abs(x - y) < 1e-9 for x, y in zip(ar, (.30, .40, .50))) and M.avant_recherche(etat([f"s{k}" for k in range(1, 6)], industrie="")) is None, "[Q4] la marge avant recherche : médiane, quart le meilleur et autant au-dessus ; trop peu de sociétés, rien")


def dix(d, a, rd=.1):
    return {2010: (2000, d, rd, 0), 2020: (2000, a, rd, 0)}


# normale 10 %, garde la moitié ; vingt petites sur la droite, douze parties de haut autour d'elle
droite = {f"p{k}": soc(f"P{k}", dix(.01 * k, .05 + .005 * k), "1") for k in range(25)}
hautes = {f"h{k}": soc(f"H{k}", dix(.5, .30 + e_), "1") for k, e_ in enumerate((-.10, -.10, -.05, -.05, 0, 0, .05, .05, .10, .10))}
poser(avec(**droite, **hautes))
u = M.usure()
chk(lambda: abs(u.garde - .5) < 1e-6 and u.societes == 35 and u.parties_de_haut == 10 and abs(u.dispersion[0] + .05) < 1e-6 and abs(u.dispersion[1] - .05) < 1e-6, "[Q5] ce qu'une société garde de son écart, et la dispersion de celles parties de haut")
poser(avec(**droite, **hautes, **{f"f{k}": soc(f"F{k}", dix(.6, .6, rd=0.), "1") for k in range(9)}))
chk(lambda: M.usure().societes == 35, "[Q5] une foncière n'entre pas dans l'usure de la recherche")
poser(avec(**hautes))
chk(lambda: M.usure() is None, "[Q5] trop peu de sociétés : rien")

# ── [Q6] ──
def trajet(*vs, cede=()):
    return {2010 + i: (x, .2, .1, int(i in cede)) for i, x in enumerate(vs)}


tomb = {f"t{k}": soc(f"T{k}", trajet(1000, 950 - 100 * k, 950 - 120 * k, 900, 950)) for k in range(1, 6)}
poser({"metiers": {}, "societes": {"1": soc("Maison", plat(m=.6)), **ind, **tomb, "x": soc("Cédante", trajet(1000, 200, 200, 200, 200, cede=(1,))), "lente": soc("Lente", trajet(1000, 950, 905, 870, 845)), "bord": soc("B", {2026: (2000, .1, .1, 0)}, "9")}})
q = M.chute(etat())
chk(lambda: [x[0] for x in q.cas] == ["T5", "T4", "T3", "T2", "T1"], "[Q6] la pire d'abord")
chk(lambda: "Cédante" not in [x[0] for x in q.cas] and "Lente" not in [x[0] for x in q.cas], "[Q6] une branche cédée n'est pas une chute ; un recul étalé sur plus de trois ans non plus")
chk(lambda: q is not None and abs(q.trajectoire[0] - .65) < 1e-9 and abs(q.trajectoire[1] - .59) < 1e-9 and len(q.trajectoire) == 4 and q.appuis == (5,) * 4, "[Q6] la médiane du quart le plus touché, année par année")
chk(lambda: M.chute(etat(hors=["t5"])) is None, "[Q6] quatre chutes : trop peu, rien n'est dit")
geants = {**{f"G{i}": soc(f"G{i}", {2015: (200000, .1, .1, 0), 2019: (int(200000 * (1 + .1 * i)), .1, .1, 0)}) for i in range(8)}, "Petite": soc("Petite", {2015: (2000, .1, .1, 0), 2019: (90000, .1, .1, 0)}), "bord": soc("B", {2026: (1500, .1, .1, 0)})}
poser({"metiers": {}, "societes": geants})
chk(lambda: M.croissances(300e9, 4, 2.) == (8, 0, ("G7", 2015, 1.7)) and M.croissances(300e9, 4, 1.45)[1] == 3 and M.croissances(900e9, 4, 2.) is None, "[Q6] la croissance de celles qui partaient d'aussi grand ; une petite ne compte pas")

# ── [Q7] ──
poser({"societes": SS, "metiers": {}})


class Kn:
    def __init__(self, lues):
        self.lues = lues


from app.modules.connaissance import contrat as K  # noqa: E402

vrais = K.lectures_lues, K.lire_lignes


async def lectures(d, _e):
    return {(k, "1"): m for k, (m, _) in d.lues.items()}


async def lignes(d, k, _l):
    return d.lues[k][1]


K.lectures_lues, K.lire_lignes = lectures, lignes
VIEUX = ({"genre": "derniers_comptes_annuels", "publie_le": "2025-02-01", "adresse": "https://x/vieux"}, ["Our competitors include Vieille Corp, Autre Corp, and Tierce Corp"])
NEUF = ({"genre": "derniers_comptes_annuels", "publie_le": "2026-02-01", "adresse": "https://x/neuf"}, ["Our competitors include AMD, Broadcom, and Qualcomm Incorporated"])
AUTRE = ({"genre": "annonces_importantes", "publie_le": "2026-03-01", "adresse": "https://x/8k"}, ["We compete with Alpha Corp, Beta Corp, and Gamma Corp"])


class Modele:
    vu = ""

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.vu = message
        return {"societes": [{"nom": "AMD", "role": "rival", "passage": "P1", "phrase": "competitors include AMD, Broadcom", "pour_soi": False}]}, N(total_usd=.03)


dep, mo, kn = C.DepotMemoire(), Modele(), Kn({"v": VIEUX, "n": NEUF, "a": AUTRE})
relever = lambda k_=kn: asyncio.run(C.relever(dep, "X", connaissance=k_, fiche=FICHE, modele=mo, le="2026-12-24"))  # noqa: E731


def refuse(f):
    try:
        f()
        return ""
    except C.ListeRefusee as exc:
        return str(exc)


refuse(relever)
chk(lambda: "Vieille" not in mo.vu and "Alpha" not in mo.vu and "Qualcomm" in mo.vu and asyncio.run(C.lire(dep, "X", FICHE))["retenues"] == ["2"], "[Q7] le document le plus récent de chaque genre, et lui seul")
refuse(relever)
chk(lambda: "plafond" in refuse(relever), "[Q7] au plafond du mois, rien ne part")
MUET = ({"genre": "derniers_comptes_annuels", "publie_le": "2026-06-01", "adresse": "https://x/muet"}, ["Rien sur les autres."])
SANS_DATE = ({"genre": "derniers_comptes_annuels", "publie_le": "", "adresse": "https://x/sansdate"}, ["Annual report", "March 25, 2026", "Our competitors include AMD, Broadcom, and Intel Corp"])
ps_ = asyncio.run(L.passages(Kn({"v": VIEUX, "m": MUET, "s": SANS_DATE}), "X", "2026-12-24"))
chk(lambda: [(p["adresse"], p["le"]) for p in ps_] == [("https://x/sansdate", "2026-03-25")], "[Q7] un document qui ne nomme personne laisse la place ; sans date du site, celle qu'il écrit")
dep = C.DepotMemoire()
chk(lambda: "ajoutez-les" in refuse(lambda: relever(Kn({"a": AUTRE}))) and asyncio.run(dep.lignes("X")) == [], "[Q7] rien à lire : refusé en clair, sans dépense")
chk(lambda: "motif" in refuse(lambda: asyncio.run(C.relire(dep, "X", retirer=[{"nom": "AMD", "motif": ""}], ajouter=[], auteur="u", le="2026-12-24"))), "[Q7] un retrait sans motif est refusé")
K.lectures_lues, K.lire_lignes = vrais

# ── [Q8] ──
poser(None)
t = M.table()
par_nom = lambda x: [s for s in t["societes"].values() if x in s["nom"].lower() or any(x in a.lower() for a in s["aussi"])]  # noqa: E731
chk(lambda: len(t["societes"]) > 2500 and "sec" in t["source"].lower() and sum(1 for s in t["societes"].values() if s["sic"]) > .95 * len(t["societes"]), "[Q8] toutes les sociétés, datées, sourcées, avec leur industrie")
chk(lambda: L.rattacher("Broadcom") == L.rattacher("Avago Technologies") != "" and L.rattacher("Marvell") != "" and len({L.rattacher("AMD"), L.rattacher("Advanced Micro Devices")}) == 1, "[Q8] une société, un numéro")
chk(lambda: not any("\u00a0" in s["nom"] for s in t["societes"].values()), "[Q8] des noms propres à lire")
chk(lambda: all(any(x[1] is not None for x in t["societes"][L.rattacher(n)]["ans"].values()) for n in ("Eli Lilly", "Pfizer", "Merck & Co")), "[Q8] une marge pour qui ne dépose pas de résultat d'exploitation")
chk(lambda: M.usure().societes > 100 and .3 < M.usure().garde < .9, "[Q8] l'usure se lit sur plus de cent sociétés")

sys.exit(B.summary())
