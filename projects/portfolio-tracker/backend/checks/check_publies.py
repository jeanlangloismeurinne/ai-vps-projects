"""Les trimestres publiés en texte, et la croissance que la direction prévoit (`recherche.publies`, `recherche.page.croissance_prevue`). Hors ligne, classeur réel de NVDA sans son troisième trimestre ;
chiffres et phrases copiés du réel (NVDA, 2026-11-17 ; Schneider, 2026-10-16). `negatif_publies.sh`.

  [U1] une période entre quand ses activités s'additionnent au total de la société, dans un même document
  [U2] sans cette preuve, rien n'entre : le classeur rendu est le même objet
  [U3] une région, un autre poste, tombent juste aussi : ils n'entrent pas
  [U4] un cumul que ses trimestres composent ne se compte pas deux fois ; seul, il entre
  [U5] ce qui suit s'en sert : l'année entamée, le point de départ, le total vendu
  [U6] la croissance annoncée par la direction devient des ventes ; jamais celle d'un résultat, jamais une annonce dépassée
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.recherche import enquete as Q  # noqa: E402
from app.modules.recherche import page as P  # noqa: E402
from app.modules.recherche import publies as PU  # noqa: E402

B, KN = Bilan(), J.classeur()
DC, EDGE, T3, T4 = ("data center", ""), ("edge computing", ""), ("2026-07-27", "2026-10-25"), ("2026-10-26", "2027-01-24")


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def fait(ligne, md, periode=T3, doc="d1", quoi="ventes", **kw):
    p = f"{quoi} {md} billion"
    return CN.etablir({"quoi": quoi, "perimetre": "total", "debut": periode[0], "fin": periode[1], "statut": "realise", "portee": "societe", "lignes": [list(ligne)] if ligne else [], "unite": "$",
                       "nature": "sur_une_periode", "echelle": "milliard", "ecrit": str(md), **kw}, emetteur=J.E, lignes_connues=(DC, EDGE, J.HYPER), le="2027-02-21",
                      preuve=CN.Preuve(doc, f"https://ex.test/{doc}", "2027-02-20", kw.get("rang", "societe"), "", p, p))


def carnet(*fs): return N(faits=[N(rang=i, fait=f) for i, f in enumerate(fs, 1)])
def complete(*fs): return PU.completer(KN, carnet(*fs))
def neuves(k): return [(c.debut, c.fin, c.genre) for c in k.colonnes if c not in KN.colonnes]


VRAI = (fait(DC, 107.6), fait(EDGE, 8.2), fait(None, 115.8))
k = complete(*VRAI)
chk(lambda: neuves(k) == [(*T3, "trimestre")] and abs(k.case(DC, Q.VENTES, "→".join(T3)).central - 107.6e9) < 1 and k.raccords[-1].total == 115.8e9, "[U1] le trimestre prouvé entre, avec ses ventes et son total")
chk(lambda: [c.fin for c in k.colonnes if c.genre != K.PROJECTION] == sorted(c.fin for c in k.colonnes if c.genre != K.PROJECTION) and k.colonnes[-1].genre == K.PROJECTION, "[U1] à sa place, avant les années à venir")
for nom, fs in (("sans total", VRAI[:2]), ("sans une des activités", (fait(DC, 115.8), VRAI[2])), ("qui ne tombe pas juste", (fait(DC, 106.6), *VRAI[1:])), ("dont le total est dans un autre document", (*VRAI[:2], fait(None, 115.8, doc="d2"))),
                ("dite par un tiers", tuple(fait(li, x, rang="cabinet_cite") for li, x in ((DC, 107.6), (EDGE, 8.2), (None, 115.8)))), ("prévue", tuple(fait(li, x, statut="prevu") for li, x in ((DC, 107.6), (EDGE, 8.2), (None, 115.8)))),
                ("déjà aux comptes", tuple(fait(li, x, ("2026-04-27", "2026-07-26")) for li, x in ((DC, 89.0), (EDGE, 7.2), (None, 96.2))))):
    chk(lambda fs=fs: complete(*fs) is KN, f"[U2] n'entre pas : une période {nom}")
REGION = (fait(DC, 80.2, quoi="ventes, Amérique"), fait(EDGE, 6.1, quoi="ventes, Amérique"), fait(None, 86.3, quoi="ventes, Amérique"))
chk(lambda: complete(*REGION, *VRAI).case(DC, Q.VENTES, "→".join(T3)).central > 107e9 and complete(*VRAI, *REGION).raccords[-1].total == 115.8e9, "[U3] la région s'additionne aussi : c'est la plus grande somme qui compte")
chk(lambda: complete(fait(DC, 20.2), fait(EDGE, 3.1), fait(None, 23.3)) is KN, "[U3] la région seule n'entre pas : elle ne pèse pas ce que pèse la société")
CUMUL = tuple(fait(li, x, (T3[0], T4[1])) for li, x in ((DC, 227.6), (EDGE, 16.2), (None, 243.8)))
SUITE = tuple(fait(li, x, T4) for li, x in ((DC, 120), (EDGE, 8), (None, 128)))
chk(lambda: neuves(complete(*VRAI, *SUITE, *CUMUL)) == [(*T3, "trimestre"), (*T4, "trimestre")], "[U4] les deux trimestres, sans leur cumul")
chk(lambda: neuves(complete(*CUMUL)) == [(T3[0], T4[1], "periode")], "[U4] le cumul seul entre comme période")
chk(lambda: Q.acquis(KN, DC, "2027-01-25")[1] == "2026-07-26" and Q.acquis(k, DC, "2027-01-25") == (75246e6 + 89023e6 + 107.6e9, "2026-10-25"), "[U5] l'année entamée va jusqu'au dernier trimestre publié en texte")
chk(lambda: [g.fin for g in Q.grandeurs(k, N(faits=(), contradictions=()), None, DC, le=J.LE) if g.depart] == [T3[1]], "[U5] il est le point de départ de l'estimation")
chk(lambda: P._total_publie(k, "2027-01-25")[1] == T3[1], "[U5] et le total vendu par la société le compte")

# [U6] Schneider, 2026 : le dernier exercice publié est celui de NVDA (215,9), la phrase est celle du communiqué.
COL = next(c for c in KN.colonnes if c.genre == K.PROJECTION)


def prevoit(bas, haut, phrase, le, quoi="Prévision de croissance", rang=1, debut="2026-01-26", fin="2027-01-25"):
    return N(rang=rang, fait=N(statut=CN.PREVU, portee=CN.SOCIETE, lignes=(), genre_d_unite="croissance", debut=debut, fin=fin, bas=bas, central=(bas + haut) / 2, haut=haut, quoi=quoi, prevoit_ses_ventes=False, dimension=(),
                               preuve=N(rang="societe", phrase=phrase, publie_le=le)))


def direction(*xs): return P.croissance_prevue(N(k=KN, carnet=N(faits=xs)), COL)


OCT, FEV = prevoit(.12, .14, "Revenue growth of +12% to +14% organic", "2026-10-16", rang=3), prevoit(.07, .10, "Revenue growth of +7% to +10% organic", "", rang=9)
EBITA = prevoit(.18, .21, "2026 Adjusted EBITA growth of between +18% and +21% organic.", "2026-10-16", rang=4)
chk(lambda: abs(direction(OCT)[0]["central"] / 215.938e9 - 1.13) < 1e-9 and "organique" in direction(OCT)[0]["quoi"] and "change et périmètre non compris" in direction(OCT)[0]["quoi"], "[U6] « +12 % à +14 % organic » devient des ventes, et dit ce qu'il laisse dehors")
chk(lambda: [x["fait"] for x in direction(FEV, OCT, FEV)] == [3], "[U6] la dernière annonce remplace les précédentes")
chk(lambda: direction(EBITA) == [] and direction(prevoit(.18, .21, "Growth of +18% to +21% in revenue and Adjusted EBITA", "2026-10-16")) == [], "[U6] la croissance d'un résultat n'est pas celle des ventes")
A2 = [c for c in KN.colonnes if c.genre == K.PROJECTION][1]
chk(lambda: P.croissance_prevue(N(k=KN, carnet=N(faits=[OCT, prevoit(.1, .1, "Revenue growth of 10%", "2026-10-16", debut="2027-01-26", fin="2028-01-25")])), A2) == [], "[U6] elle ne vaut que pour son année, et part du dernier exercice publié")


def verdict(central, phrase):
    d = N(k=KN, carnet=N(faits=[prevoit(.12, .14, phrase, "2026-10-16")]), retenu=KN)
    garde = K.Classeur.case
    K.Classeur.case = lambda self, li, v, c: None if v == Q.referentiel()["repere"]["consensus"] else garde(self, li, v, c)      # NVIDIA a un consensus : on l'ôte
    try:
        return P.annee_qui_vient(d, {"total": {"A1": {"bas": central, "central": central, "haut": central}}, "lignes": [], "manquent": [], "couverture": 1.0})
    finally:
        K.Classeur.case = garde
chk(lambda: verdict(244e9, "Revenue growth of 12% to 14%")["verdict"] == "dans la fourchette" and verdict(100e9, "Revenue growth of 12% to 14%")["hors"], "[U6] sans consensus, la direction est le repère de l'année")
chk(lambda: not verdict(100e9, "Revenue growth of 12% to 14% organic")["hors"] and "le change et le périmètre" in verdict(100e9, "Revenue growth of 12% to 14% organic")["verdict"], "[U6] une prévision organique ne met pas « hors des prévisions »")
sys.exit(B.summary())
