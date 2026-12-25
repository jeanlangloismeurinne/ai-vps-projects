"""Le travail de fond de l'enquête (`recherche.fond`, étape 5) et son pas au chef de dossier. Hors ligne ; `negatif_fond.sh`.

  [F1] l'ordre : les lignes vendues, puis les coûts, puis les produits à venir ; une chose à la fois ; plus rien quand tout est chiffré
  [F2] ce qui ne se recommence pas : un travail vain, deux fois coupé, au-delà du plafond ; sauf si ce qu'il regarde a changé
  [F3] une panne est notée ; la dépense se déclare une fois ; le pas dit où l'on en est
  [F4] l'étude : l'interrupteur, votre pause et votre arrêt ; rien ne part sans eux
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
import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402
from app.modules.etude import coeur as TC  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import fond as F  # noqa: E402
from app.modules.recherche import page as P  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402
from app.modules.recherche import societe as S  # noqa: E402

B, E, LE = Bilan(), J.E, J.LE


def run(co): return asyncio.run(co)


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def monde(t="NVDA"):
    k = J.classeur(t)
    ds = P.Depots(C.depot_des_estimations(), C.depot_des_hypotheses(), CN.DepotMemoire(), K.DepotMemoire())
    rg = run(KR.ranger(ds.classeurs, k, le=LE, carte_rang=1, carte_empreinte="a" * 64, corrections=0))
    return k, ds, K.VueClasseur(E, rangee=rg, a_jour=True), C.depot_des_travaux()


def rep(ds):
    return {"hypotheses": [{"id": d.id, "appui": "histo", "periodes": {p: {"bas": .01, "central": .02, "haut": .03} for p in d.periodes}} for d in ds]}


def joue(k, ds, issues=None, usd=.05):
    """Fait chaque travail pour de bon (il range), sans modèle ; `issues` : nature → échec à rendre."""
    vus = []

    async def faire(x, d, plafond):
        vus.append((x.nature, x.ligne, round(plafond, 3)))
        if issues and x.nature in issues:
            if issues[x.nature] == "panne":
                raise RuntimeError("réseau")
            return F.ECHEC, issues[x.nature], usd, 0.0
        if x.nature == F.VENTES:
            t = J.trajectoire()
            await C.ranger_estimation(ds.estimations, k, RV.Trajectoire(t.annees, ()), emetteur=E, ligne=x.ligne, le=LE)
        elif x.nature == F.SOCIETE:
            dem = S.demandes(k)
            await C.ranger_hypotheses(ds.hypotheses, k, RV.Societe(S.retenir(k, dem, [rep(dem)] * 5)[0], (), (), "", "", .0, (), tuple(e.rang for e in d.ventes)), emetteur=E, le=LE)
        return F.FAIT, "", usd, usd
    return faire, vus


def tout(t="NVDA", n=12, le=LE, **kw):
    k, ds, v, tr = monde(t)
    f, vus = joue(k, ds, **kw)
    rendus = [run(C.travailler(tr, ds, v, f, le=le)) for _ in range(n)]
    return vus, [r for r in rendus if r], (k, ds, v, tr, f)


vus, rendus, M = tout()
chk(lambda: [x[0] for x in vus] == ["ventes", "ventes", "societe"] and {x[1] for x in vus[:2]} == {J.HYPER, ("data center", "acie")}, "[F1] chaque ligne vendue du périmètre, puis les coûts, puis plus rien")
chk(lambda: [x["issue"] for x in run(M[3].travaux(E))] == ["commence", "fait"] * 3, "[F1] le début et la fin de chaque travail sont notés")
kr, dr, vr, tr_ = monde("RVMD")
chk(lambda: [x.nature for x in F.manquent(run(P.ouvrir(dr, vr, le=LE)))][-2:] == ["societe", "developpement"], "[F1] une société qui développe finit par ses produits à venir")

v2, r2, m2 = tout(issues={"ventes": "aucun calcul ne tient"})
chk(lambda: [x[0] for x in v2] == ["ventes", "ventes", "societe"], "[F2] un travail vain ne se recommence pas, et n'empêche pas les suivants")
ligne_ = F.Tache("ventes", ("a", "b"), "A", "vu1")
def note(issue, le=LE, vu="vu1", usd=0.0): return {"nature": "ventes", "cible": "a|b", "vu": vu, "issue": issue, "motif": "m", "modeles_usd": usd, "web_usd": 0.0, "le": le}
def suit(*ts): return F.planifier([ligne_], ts, le=LE).suivante is not None
chk(lambda: suit() and not suit(note("commence"), note("echec")) and suit(note("echec", vu="vu0")) and suit(note("echec", le="2026-10-01")), "[F2] sauf si ce qu'il regarde a changé, ou un mois plus tard")
chk(lambda: suit(note("commence")) and not suit(note("commence"), note("commence")) and suit(note("commence"), note("fait"), note("commence")), "[F2] deux fois coupé : on regarde avant de recommencer")
chk(lambda: not suit(note("fait", vu="autre", usd=1.0)) and suit(note("fait", vu="autre", usd=.9)) and "plafond" in F.planifier([ligne_], [note("fait", vu="autre", usd=1.0)], le=LE).motifs[0], "[F2] le plafond de la société arrête tout, et le dit")
chk(lambda: vus[0][2] == .6 and tout(usd=.25)[0][1][2] == .5, "[F2] un travail ne reçoit que ce qui reste sous le plafond")

v3, r3, m3 = tout(issues={"ventes": "panne"})
chk(lambda: r3[0]["issue"] == "echec" and "réseau" in r3[0]["motif"], "[F3] une panne est notée avec sa cause")
vue = run(C.vue_au_dossier(M[3], M[1], M[2], le=LE))
env = C.envoi_enquete()
pas = C.pas_enquete("enquete", vue, env)
a, b = pas.executer(None), pas.executer(None)
run(C.ranger_envoi(M[3], env))
chk(lambda: a.issue == CD.FAIT and abs(a.depense.total_usd - .3) < 1e-9 and b.depense.total_usd == 0 and run(C.vue_au_dossier(M[3], M[1], M[2], le=LE)).a_declarer == (), "[F3] la dépense se déclare une fois, même si le pas est rejoué")
k0, d0, v0, t0 = monde()
p0 = C.pas_enquete("enquete", run(C.vue_au_dossier(t0, d0, v0, le=LE)), C.envoi_enquete()).executer(None)
p2 = C.pas_enquete("enquete", run(C.vue_au_dossier(m2[3], m2[1], m2[2], le=LE)), C.envoi_enquete()).executer(None)
chk(lambda: p0.issue == CD.EN_COURS and "coûts et société" in p0.motif and p2.issue == CD.INDISPONIBLE and "aucun calcul ne tient" in p2.motif, "[F3] en cours : ce qui reste ; bloqué : pourquoi, et le dossier continue")

# [F4]
def etude(allume=True, arret=None, gerant=False, de_fond=()):
    k, ds, v, tr = monde()
    f, vus_ = joue(k, ds)

    async def une(): return [{"dossier": E}]
    async def etat(m, d): return N(arret=None if arret is None else N(motif=arret))
    async def classeur(m, d): return v
    async def arrete(dep, d): return N(auteur="vous") if gerant else None
    async def pour(d): return f
    garde = (TC.referentiel, TC._peek, TC.classeur_du_dossier, TC.FILTRES.arrete)
    ref = {**TC.referentiel(), "travail_de_fond": allume}
    TC.referentiel, TC._peek, TC.classeur_du_dossier, TC.FILTRES.arrete = (lambda: ref), etat, classeur, arrete
    try:
        run(TC.enqueter(N(travaux=tr, pages=ds, etude=N(etudes=une), filtres=1, de_fond=frozenset(de_fond)), le=LE, faire=pour))
    finally:
        TC.referentiel, TC._peek, TC.classeur_du_dossier, TC.FILTRES.arrete = garde
    return len(vus_)


chk(lambda: etude() == 1 and etude(arret=CD.ARRET_PARCOURS_TERMINE) == 1, "[F4] allumé : un travail par passage de fond, même sur un dossier terminé")
chk(lambda: etude(allume=False) == 0 and TC.referentiel()["travail_de_fond"] is False, "[F4] coupé, rien ne part ; il est coupé aujourd'hui")
chk(lambda: etude(allume=False, de_fond=(E,)) == 1 and etude(allume=False, de_fond=("AUTRE",)) == 0, "[F4] allumé pour une seule société, il ne part que pour elle")
chk(lambda: etude(arret=CD.ARRET_PAUSE_DEPENSE) == 0 and etude(gerant=True) == 0, "[F4] votre pause et votre arrêt retiennent la dépense")
sys.exit(B.summary())
