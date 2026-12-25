"""Un parent publié, des lignes qui ne le sont pas (`recherche.partage`). Hors ligne, classeur réel de NVDA : Edge Computing est publié, ses six lignes ne le sont pas ; `negatif_partage.sh`.

  [G1] qui se partage : une ligne sans aucune vente publiée sous une activité publiée ; jamais une ligne publiée, même un trimestre, ni un parent
  [G2] la somme : chaque année, au central, les lignes font exactement leur parent ; la première année part de l'exercice publié
  [G3] une ligne se déduit, choisie à la majorité, jamais estimée ; une réponse fautive ne compte pas ; sans majorité, rien n'est rangé
  [G4] les faits d'une ligne sont montrés avant ceux de son parent, même quand le carnet déborde
  [G5] l'ordre : l'activité d'abord, un seul partage pour toutes ses lignes, les coûts ensuite
  [G6] à la page : l'activité se compte une fois, avec sa fourchette ; ses lignes entrent au classeur, pas elle
  [G7] corriger une ligne déplace celle qui se déduit, pas le total ; corriger l'activité aussi ; la déduite ne se corrige pas
  [G8] ce qui périme : une ligne estimée seule, un parent ou une sœur estimés de nouveau
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import correction as CO  # noqa: E402
from app.modules.recherche import fond as F  # noqa: E402
from app.modules.recherche import page as P  # noqa: E402
from app.modules.recherche import partage as PA  # noqa: E402
from app.modules.recherche import rangement as R  # noqa: E402

B, E, LE = Bilan(), J.E, J.LE
run = asyncio.run


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def refus(mot, f):
    try:
        run(f())
    except R.EstimationRefusee as exc:
        return mot in str(exc)
    return False


proche = lambda a, b: abs(a - b) <= 1e-9 * abs(b)  # noqa: E731
KN = J.classeur()
EDGE, PCS = ("edge computing", ""), ("edge computing", "pcs")
G = PA.groupe(KN, PCS)
COLS = [c for c in KN.colonnes if c.genre == K.PROJECTION][:5]

# ── [G1] ──
chk(lambda: G.parent == EDGE and len(G.parts) == 6 and proche(G.montant, 22.201e9) and G.publies == (), "[G1] une ligne muette sous une activité publiée se partage avec ses sœurs muettes")
chk(lambda: all(PA.groupe(KN, x) is None for x in (("data center", "hyperscale"), ("data center", "acie"), EDGE, ("data center", ""), ("hugging face", ""))), "[G1] ni une ligne publiée depuis un trimestre, ni un parent, ni une ligne sans parent publié")
UNE = replace(KN, cases=tuple(replace(c, central=1e9, bas=1e9, haut=1e9, origine=K.PUBLIE) if c.ligne == PCS and c.colonne == KN.colonnes_publiees()[-1].id and c.variable == "chiffre_affaires_de_la_ligne" else c for c in KN.cases))
chk(lambda: PA.groupe(UNE, PCS) is None and PA.groupe(UNE, G.parts[1]) is None, "[G1] un seul trimestre publié pour une sœur : le groupe ne se partage plus ainsi")

# ── un parent estimé, un modèle joué ──
def annee(c, v, d=.1):
    return {"colonne": c.id, "fin": c.fin, "bas": v * (1 - d), "central": v, "haut": v * (1 + d), "deja": None, "calculs": [], "signaux": []}


PARENT = {"emetteur": E, "ligne": list(EDGE), "ventes_vues": R.ventes_vues(KN, EDGE), "annees": [annee(c, v) for c, v in zip(COLS, (30e9, 33e9, 36e9, 38e9, 40e9))], "manquent": [], "signaux": [], "modele": [], "vus": [], "faits": []}
IDS = {f"E{i}": p for i, p in enumerate(G.parts, 1)}
tr = lambda c, d=.2: {"bas": c * (1 - d), "central": c, "haut": c * (1 + d)}  # noqa: E731


def rep(solde="E6", part=.15, g=.1, faits=("F1",), **kw):
    return {"solde": solde, "enfants": [{"enfant": i, "part_de_depart": tr(part), "croissances": {c.id: tr(g) for c in COLS}, "faits": list(faits), "appui": "appui"} for i in IDS if i != solde], "a_chercher": [], **kw}


class Joue:
    def __init__(self, reponses):
        self.r, self.vus = list(reponses), []

    async def completer(self, *, consigne, message, temperature, max_jetons):
        self.vus.append((consigne, message))
        return self.r[(len(self.vus) - 1) % len(self.r)], .001

    async def dossier(self):
        return C.Chemise((), (), "")


def partage(reponses, carnet=None, k=KN, parent=PARENT, publies=None, **kw):
    m = Joue(reponses)
    return PA.partager(k, emetteur=E, parent=parent, publies=publies or {}, ligne=PCS, raison_sociale="Fictive", moyens=m, carnet=carnet or CN.DepotMemoire(), le=LE, plafond_usd=.3, **kw), m


def faire(reponses, **kw):
    co, m = partage(reponses, **kw)
    return run(co), m


(PARTS, USD, _), M = faire([rep()])
SOLDE = next(x for x in PARTS if x["partage"]["solde"])
v = lambda x, i, z="central": x["annees"][i][z]  # noqa: E731

# ── [G2] ──
chk(lambda: len(PARTS) == 6 and all(proche(sum(v(x, i) for x in PARTS), v(PARENT, i)) for i in range(5)), "[G2] chaque année, les lignes font exactement leur parent")
A = next(x for x in PARTS if x["ligne"] == list(PCS))
chk(lambda: proche(v(A, 0), G.montant * .15 * 1.1) and proche(v(A, 4), G.montant * .15 * 1.1 ** 5) and v(A, 4, "bas") < v(A, 4) < v(A, 4, "haut"), "[G2] une part de l'exercice publié, puis sa croissance, année après année")
chk(lambda: len(M.vus) == 5 and f"{G.montant / 1e9:.2f} Md" in M.vus[0][1] and "A1 +35 %" in M.vus[0][1] and all(PA._nom(KN, p) in M.vus[0][1] for p in G.parts), "[G2] le modèle voit le montant publié, la croissance du parent et toutes ses lignes")
chk(lambda: refus("dépassent leur parent", lambda: partage([rep(part=.19, g=.5)])[0]) and any("déduite, cette ligne baisse" in s for a in next(x for x in faire([rep(part=.12, g=.14)])[0][0] if x["partage"]["solde"])["annees"] for s in a["signaux"]),
    "[G2] des parts qui dépassent le parent sont refusées ; un reste qui baisse quand le parent monte est signalé")

# ── [G3] ──
chk(lambda: SOLDE["ligne"] == list(IDS["E6"]) and all(t["genre"] != "jugement" for a in SOLDE["annees"] for c in a["calculs"] for t in c["termes"]) and v(SOLDE, 0, "haut") > v(SOLDE, 0), "[G3] la ligne déduite ne porte aucun jugement")
chk(lambda: next(x for x in faire([rep(), rep(), rep("E1"), rep(part=.1), rep(part=.12)])[0][0] if x["partage"]["solde"])["ligne"] == list(IDS["E6"])
    and proche(v(next(x for x in faire([rep(), rep(), rep("E1"), rep(part=.1), rep(part=.12)])[0][0] if x["ligne"] == list(PCS)), 0), G.montant * (.12 + .15) / 2 * 1.1), "[G3] la majorité désigne la ligne déduite ; les parts se prennent à la médiane des réponses qui s'accordent")
chk(lambda: refus("pas de majorité", lambda: partage([rep("E1"), rep("E2"), rep("E3"), rep("E1"), rep("E2")])[0]), "[G3] sans majorité, rien")
for quoi, x, mot in (("un solde inconnu", rep("E9"), "le solde"), ("une part au-dessus de un", rep(part=1.1), "de 0 à 1"), ("des parts qui dépassent le tout", rep(part=.21), "dépassent le parent"), ("une croissance hors de mesure", rep(g=4), "hors de toute mesure"),
                     ("un enfant oublié", {**rep(), "enfants": rep()["enfants"][:3]}, "n'a pas sa part"), ("une année oubliée", {**rep(), "enfants": [{**z, "croissances": {}} for z in rep()["enfants"]]}, "manque"), ("rien", None, "le solde")):
    chk(lambda x=x, mot=mot: refus(mot, lambda: partage([x])[0]), f"[G3] refusé : {quoi}")
chk(lambda: refus("n'est pas une part", lambda: PA.partager(KN, emetteur=E, parent=PARENT, publies={}, ligne=EDGE, raison_sociale="F", moyens=None, carnet=CN.DepotMemoire(), le=LE, plafond_usd=.1)), "[G3] refusé : une ligne qui ne se partage pas")


# ── [G4] ──
def note(n, ligne, unite="part", ecrit="30"):
    ph = f"Orders: {ecrit}% for fact number {n}." if unite == "part" else f"Fact number {n}: sales of ${ecrit} billion in the quarter."
    d = {"unite": "part", "echelle": "pourcent", "ecrit": ecrit} if unite == "part" else {"unite": "$", "echelle": "milliard", "ecrit": ecrit, "nature": "sur_une_periode"}
    return CN.etablir({"quoi": f"fait {n}", "perimetre": "groupe", "debut": "2026-01-01", "fin": "2026-03-31", "statut": "realise", "portee": "societe", "lignes": [list(ligne)] if ligne else [], "nature": "a_une_date", **d},
                      emetteur=E, lignes_connues=(PCS, EDGE), le=LE, preuve=CN.Preuve(f"d{n}", f"https://ex.test/{n}", "2026-11-19" if n else "2026-04-01", "societe", "", ph, ph))


async def carnet_plein():
    c = CN.DepotMemoire()
    await CN.noter(c, note(0, PCS))
    for n in range(1, 130):
        await CN.noter(c, note(n, EDGE, "$", str(n)))
    return c
PLEIN = run(carnet_plein())
chk(lambda: "fait 0 " in faire([rep()], carnet=PLEIN)[1].vus[0][1] and 80 < faire([rep()], carnet=PLEIN)[1].vus[0][1].count(" — groupe — ") <= 90, "[G4] le seul fait qui parle de la ligne est montré, même ancien, même quand cent autres débordent")

# ── un dossier rangé ──
async def ranger(*contenus):
    d = C.depot_des_estimations()
    for x in contenus:
        await d.ranger({"emetteur": E, "cle": R._empreinte(x), "le": LE, "contenu": {**x, "usd": 0.0}})
    return d
lus = lambda d, k=KN: run(R.lire(d, CN.DepotMemoire(), k, E))  # noqa: E731
dossier = lambda ventes: P.Dossier(KN, KN, tuple(ventes), None, None, CN.CarnetLu(E, None, (), (), ()))  # noqa: E731
TOUT = lus(run(ranger(PARENT, *PARTS)))
D = dossier(TOUT)
par = lambda d: {e.ligne: e for e in d.ventes}  # noqa: E731

# ── [G5] ──
F._perimetre, vrai = (lambda d: {p: d.k.ligne(p) for p in (*G.parts, ("data center", "hyperscale"))}), F._perimetre
taches = lambda *c: [(t.nature, t.ligne) for t in F.manquent(dossier(lus(run(ranger(*c)))))]  # noqa: E731
chk(lambda: taches() == [(F.VENTES, EDGE), (F.VENTES, ("data center", "hyperscale")), (F.VENTES, G.parts[0]), (F.SOCIETE, ("", ""))], "[G5] la ligne publiée, l'activité, UN partage pour ses six lignes, puis les coûts")
chk(lambda: taches(PARENT) == [(F.VENTES, ("data center", "hyperscale")), (F.VENTES, G.parts[0]), (F.SOCIETE, ("", ""))] and (F.VENTES, G.parts[0]) not in taches(PARENT, *PARTS), "[G5] l'activité faite, il reste le partage ; le partage fait, plus rien d'elle")


async def fond(*c):
    ds = P.Depots(await ranger(*c), C.depot_des_hypotheses(), CN.DepotMemoire(), K.DepotMemoire())
    faire_ = F.faire_reel(ds, emetteur=E, raison_sociale="Fictive", moyens=Joue([rep()]), le=LE)
    r = await faire_(F.Tache(F.VENTES, G.parts[0], "partage", ""), dossier(await R.lire(ds.estimations, CN.DepotMemoire(), KN, E)), .3)
    return r, len(await ds.estimations.estimations(E))
chk(lambda: run(fond(PARENT))[0][0] == F.FAIT and run(fond(PARENT))[1] == 7 and run(fond())[0][0] == F.ECHEC, "[G5] le travail de fond range les six lignes d'un coup ; sans l'activité, il dit pourquoi il ne peut pas")
F._perimetre = vrai

# ── [G6] ──
P.coeur.perimetre, vraie = (lambda k, **kw: N(dans=[N(ligne=x.cle) for x in k.lignes])), P.coeur.perimetre
V = P.ventes(D)
edge = [x for x in V["lignes"] if x["ligne"][0] == "edge computing"]
chk(lambda: len(edge) == 6 and [x["ligne"] for x in V["parents"]] == [list(EDGE)] and all(proche(V["total"][c.id][z], v(PARENT, i, z)) for i, c in enumerate(COLS) for z in ("bas", "central", "haut")),
    "[G6] le total est celui de l'activité, avec sa propre fourchette, compté une fois")
chk(lambda: sorted(e.ligne for _, e in P.en_vigueur(D)) == sorted(G.parts), "[G6] votre accord porte sur les lignes, pas sur l'activité qui les contient")
js = P.jugements(D, V)
chk(lambda: {j["jugement"] for j in js} == {"part_du_parent.part_de_depart", "part_du_parent.croissance_annuelle", "suite_de_l_annee.croissance_annuelle"} and all(j["effet"] == 0 and j["corrigeable"] for j in js), "[G6] déplacer une part ne déplace pas le résultat de la société, et reste corrigeable")

# ── [G7] ──
def corrige(ligne, jugement, t, annees=()):
    return P.corriger(D, [{"genre": "ventes", "rang": par(D)[ligne].rang, "ligne": list(ligne), "jugement": jugement, "annees": list(annees), "bas": t[0], "central": t[1], "haut": t[2], "motif": "notre lecture des commandes"}])
async def _corr(*a):
    return corrige(*a)


D2 = corrige(PCS, "part_du_parent.part_de_depart", (.2, .25, .3))
c2 = lambda d, li, i=0: v(par(d)[li].contenu, i)  # noqa: E731
chk(lambda: proche(c2(D2, PCS), G.montant * .25 * 1.1) and proche(c2(D2, PCS, 4), G.montant * .25 * 1.1 ** 5) and proche(c2(D2, IDS["E6"], 4), c2(D, IDS["E6"], 4) - G.montant * .1 * 1.1 ** 5), "[G7] la part corrigée se prolonge, la ligne déduite lui laisse la place, chaque année")
chk(lambda: all(proche(P.ventes(D2)["total"][c.id]["central"], v(PARENT, i)) for i, c in enumerate(COLS)) and par(D2)[G.parts[1]] is par(D)[G.parts[1]], "[G7] le total ne bouge pas, les autres lignes non plus")
D3 = corrige(EDGE, "chiffre", (39e9, 45e9, 50e9), ("A1",))
chk(lambda: proche(c2(D3, IDS["E6"]), c2(D, IDS["E6"]) + 15e9) and proche(P.ventes(D3)["total"]["A1"]["haut"], 50e9), "[G7] l'activité corrigée, le reste suit et le total aussi")
chk(lambda: CO and refus("se déduit", lambda: _corr(IDS["E6"], "chiffre", (1e9, 2e9, 3e9), ("A1",))) and refus("dépassent leur parent", lambda: _corr(PCS, "part_du_parent.part_de_depart", (.8, .9, .95))), "[G7] la ligne déduite ne se corrige pas ; une part qui ne laisse rien est refusée")


async def signe():
    d = await ranger(PARENT, *PARTS)
    for a, b in zip(D.ventes, D2.ventes):
        if a is not b:
            await R.reprendre(d, b, auteur="vous", le=LE)
    return [(e.ligne, e.etat) for e in await R.lire(d, CN.DepotMemoire(), KN, E)]
chk(lambda: all(s == R.EN_VIGUEUR for _, s in run(signe())), "[G7] votre correction rangée, tout le groupe reste en vigueur")
P.coeur.perimetre = vraie

# ── [G8] ──
seule = {**A, "partage": None}
etats = lambda d: {e.ligne: (e.etat, e.motif) for e in d}  # noqa: E731
chk(lambda: "estimée seule" in etats(lus(run(ranger(PARENT, seule))))[PCS][1], "[G8] une ligne muette estimée seule est à refaire")
NEUF = {**PARENT, "annees": [annee(c, x) for c, x in zip(COLS, (31e9, 34e9, 37e9, 39e9, 41e9))]}
S1 = etats(lus(run(ranger(PARENT, *PARTS, NEUF))))
chk(lambda: "s'en déduit" in S1[IDS["E6"]][1] and S1[PCS][0] == R.EN_VIGUEUR, "[G8] l'activité estimée de nouveau périme la ligne qui s'en déduit")
AUTRE = {**A, "annees": json.loads(json.dumps(A["annees"]))}
AUTRE["annees"][2]["central"] *= 1.2
chk(lambda: "s'en déduit" in etats(lus(run(ranger(PARENT, *PARTS, AUTRE))))[IDS["E6"]][1] and all(e == R.EN_VIGUEUR for e, _ in etats(TOUT).values()), "[G8] une ligne sœur estimée de nouveau aussi ; sinon tout tient")
chk(lambda: "à refaire d'abord" in etats(lus(run(ranger(*PARTS))))[PCS][1], "[G8] sans l'estimation de l'activité, aucune part ne tient")
PUBLIE = replace(KN, contraintes=tuple(replace(c, montant=c.montant * 1.1) if c.parent == EDGE else c for c in KN.contraintes))
chk(lambda: "publie autrement" in etats(lus(run(ranger(PARENT, *PARTS)), PUBLIE))[PCS][1], "[G8] un exercice publié autrement périme le partage")

sys.exit(B.summary())
