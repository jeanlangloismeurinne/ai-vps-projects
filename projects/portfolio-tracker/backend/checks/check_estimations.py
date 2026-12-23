"""Les estimations rangées et portées au classeur (`recherche.rangement`, étape 2b). Hors ligne ; `negatif_estimations.sh`.

  [R1] ranger : chaque année avec ses calculs, faits et jugements ; la même deux fois, une seule ligne ; une année absente est nommée
  [R2] relire : la dernière par ligne ; périmée si un fait employé est rayé, si la société a publié, si la ligne a disparu
  [R3] accepter : votre geste seul, par les gestes de M7, annulable ; rien d'une estimation périmée ; déjà en place, dit
"""
from __future__ import annotations

import asyncio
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

B, E, LE, H = Bilan(), J.E, J.LE, J.HYPER
KN = J.classeur()


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def run(co): return asyncio.run(co)


def leve(f, mot):
    try:
        run(f())
    except (R.EstimationRefusee, K.GesteRefuse) as exc:
        return mot in str(exc)
    return False


d, cn = C.depot_des_estimations(), CN.DepotMemoire()
rf = run(CN.noter(cn, J.fait()))


def ranger(t, dep=None): return run(C.ranger_estimation(dep or d, KN, t, emetteur=E, ligne=H, le=LE))
def lire(k=KN, c=None): return run(C.estimations(d, c or cn, k, E))


r1, bis = ranger(J.trajectoire()), ranger(J.trajectoire())
e1 = lire()[0]
chk(lambda: r1 == 1 and bis is None, "[R1] la même estimation ne se range qu'une fois")
chk(lambda: [a["colonne"] for a in e1.contenu["annees"]] == ["A1", "A2", "A3"] and e1.contenu["annees"][0]["deja"]["jusqu_au"] == "2026-10-25"
    and e1.contenu["annees"][1]["calculs"][0]["termes"][1]["appui"] == "part stable" and e1.contenu["faits"] == [J.fait().cle], "[R1] chaque année garde son calcul, ses faits et ses jugements")
r2 = ranger(J.trajectoire(1.1, sans="A3"))
e2 = lire()[0]
chk(lambda: [a["colonne"] for a in e2.contenu["annees"]] == ["A1", "A2"] and e2.contenu["manquent"] == [{"colonne": "A3", "motifs": ["aucun calcul ne tient"]}], "[R1] une année sans estimation est nommée, jamais inventée")
vide = replace(J.trajectoire(), annees=J.trajectoire(sans="A1").annees[:1])
chk(lambda: leve(lambda: C.ranger_estimation(d, KN, vide, emetteur=E, ligne=H, le=LE), "aucune année"), "[R1] une trajectoire vide ne se range pas")
chk(lambda: len(lire()) == 1 and e2.rang == r2 and e2.etat == R.EN_VIGUEUR, "[R2] la dernière estimation d'une ligne est celle qui vaut")

# [R3] d'abord en vigueur
depot = K.DepotMemoire()
rangee = run(KR.ranger(depot, KN, le=LE, carte_rang=1, carte_empreinte="a" * 64, corrections=0))
vue = K.VueClasseur(E, rangee=rangee, a_jour=True)


def accepter(e, auteur="gerant", dep=depot): return C.accepter_estimation(e, classeurs=dep, vue=vue, classeur=rangee.cle, auteur=auteur, le=LE)


def retenu(): return K.retenir(KN, [i.geste for i in K.gestes_en_vigueur(run(K.journal(depot, E)))])[0]


ap = run(K.apercu(depot, vue, classeur=rangee.cle, gestes=C.gestes_d_une_estimation(e2)))
chk(lambda: [s["sort"] for s in ap["sorts_en_cours"]] == [K.APPLIQUE] * 2 and retenu().case(H, R.ESTIME, "A1").origine == K.VIDE, "[R3] l'aperçu montre le classeur rempli, sans rien écrire")
chk(lambda: leve(lambda: accepter(e2, "systeme:claude"), "votre geste") and leve(lambda: accepter(e2, " "), "votre geste"), "[R3] seul un humain accepte")
try:
    gs = run(accepter(e2))
except R.EstimationRefusee as exc:         # un refus rougit ses contrôles, il ne tue pas le script
    print("    (accord refusé :", exc, ")")
    gs = tuple(i for i in K.gestes_en_vigueur(run(K.journal(depot, E))))
chk(lambda: len(gs) == 2 and abs(retenu().case(H, R.ESTIME, "A2").central - 390.5e9) < 1e6 and "estimation n° 2" in retenu().case(H, R.ESTIME, "A2").formule, "[R3] acceptée, elle remplit le classeur et dit d'où elle vient")
chk(lambda: R.ESTIME not in {c.variable for c in retenu().commande if c.ligne == H and set(c.colonnes) <= {"A1", "A2"}}
    and any(c.variable == R.ESTIME and set(c.colonnes) == {"A3", "A4", "A5"} for c in retenu().commande if c.ligne == H), "[R3] le classeur ne commande plus que les années encore vides")
chk(lambda: leve(lambda: accepter(e2), "déjà au classeur"), "[R3] la même estimation acceptée deux fois : dit")
run(K.annuler_geste(depot, E, rang=gs[1].rang, motif="part à revoir avec moi", auteur="gerant", le=LE))
chk(lambda: retenu().case(H, R.ESTIME, "A2").origine == K.VIDE and retenu().case(H, R.ESTIME, "A1").origine == K.SAISI, "[R3] chaque année s'annule séparément")
r3 = ranger(J.trajectoire(1.2))
run(accepter(lire()[0]))
chk(lambda: r3 == 3 and abs(retenu().case(H, R.ESTIME, "A1").central - 264e9) < 1e6, "[R3] une estimation refaite remplace l'ancienne, sur votre accord")

# [R2] la péremption
cr = CN.DepotMemoire()
run(CN.noter(cr, J.fait()))
run(CN.rayer(cr, E, rang=rf, motif="mauvais périmètre", auteur="gerant", le=LE))
ep = lire(c=cr)[0]
chk(lambda: ep.etat == R.PERIMEE and "mauvais périmètre" in ep.motif, "[R2] un fait employé rayé périme l'estimation, avec son motif")
chk(lambda: leve(lambda: accepter(ep), "périmée"), "[R3] une estimation périmée n'entre pas")
i = next(n for n, c in enumerate(KN.cases) if c.ligne == H and c.variable == R.VENTES and c.central is not None)
KP = replace(KN, cases=(*KN.cases[:i], replace(KN.cases[i], central=KN.cases[i].central * 1.01), *KN.cases[i + 1:]))
chk(lambda: "a publié" in lire(KP)[0].motif and lire()[0].motif == "", "[R2] des ventes publiées nouvelles périment l'estimation")
KD = replace(KN, lignes=tuple(x for x in KN.lignes if x.cle != H))
chk(lambda: "plus au classeur" in lire(KD)[0].motif, "[R2] une ligne disparue périme son estimation")
sys.exit(B.summary())
