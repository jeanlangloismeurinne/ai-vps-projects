"""La page de synthèse, vos corrections et votre accord (`recherche.page`, `recherche.correction`, étape 5). Hors ligne, classeur réel de NVDA ; `negatif_page.sh`.

  [P1] l'année qui vient : estimé, consensus, direction ; partiel tant qu'une ligne manque ; petite ligne par sa tendance
  [P2] les jugements : du plus au moins lourd, en dollars de résultat par an ; cinq, puis un sondage tiré des autres
  [P3] les exceptions, et elles seules : ce qui manque, ce qui est périmé, ce que l'estimation signale
  [P4] corriger : le chiffre se refait, l'aperçu n'écrit rien, une correction impossible est refusée
  [P5] signer : un humain, sur la page qu'il a vue ; corrections rangées à son nom ; tout entre au classeur, une fois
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
from app.modules.calcul import contrat as CA  # noqa: E402
from app.modules.calcul import gabarits as G  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import page as P  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402
from app.modules.recherche import societe as S  # noqa: E402

B, E, LE = Bilan(), J.E, J.LE
ACIE = ("data center", "acie")


def run(co): return asyncio.run(co)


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
    except Exception as exc:  # noqa: BLE001
        return mot in str(exc)
    return False


KN, F = J.classeur(), J.fait()
COLS = [c for c in KN.colonnes if c.genre == K.PROJECTION][:5]


def calcul(ventes, part):
    o, j = {"depense_visee": (1.6e12,) * 3, "depense_recente": (8e11,) * 3, "ventes_recentes": (ventes,) * 3}, {"evolution_de_la_part": part}
    b, c, h, w, t = G.calculer("depense_des_clients", o, j)
    return CA.Calcul("depense_des_clients", "budget × part", "", b, c, h, tuple(CA.Grandeur(i, f"libellé {i}", *t[i], (), genre=CA.JUGEMENT if i in j else CA.FAIT, unite="ratio" if i in j else "",
                                                                                               cles=(F.cle,) if i == "depense_recente" else ()) for i, _ in w), tuple(w), ())


def traj(ligne, ventes, part=(.85, 1.0, 1.15), signaux=()):
    out = []
    for c in COLS:
        x = calcul(ventes, part)
        t = (x.bas, x.central, x.haut)
        out.append(RV.Enquete(E, ligne, c.id, CA.Question("q", J.FLUX, "", c.fin), CA.Estimation((x,), t, (), (), (), 1), t, None, (), 0, (), (), (), (), "", 0.0, 0.0))
    return RV.Trajectoire(tuple(out), tuple(signaux))


def rep(ds):
    v = {"cout_des_ventes": .28, "recherche_developpement": .07, "frais_commerciaux_administratifs": .02, "impot": .17}
    return {"hypotheses": [{"id": d.id, "appui": "histo", "periodes": {p: ({"bas": .01, "central": .02, "haut": .03} if p == "long_terme" else (lambda x: {"bas": x * .9, "central": x, "haut": x * 1.1})(v.get(d.ligne[1], .03))) for p in d.periodes}} for d in ds]}


def monde(acie=True, societe=True, part=(.85, 1.0, 1.15), signaux=("A3 → A4 : à regarder",)):
    ds = P.Depots(C.depot_des_estimations(), C.depot_des_hypotheses(), CN.DepotMemoire(), K.DepotMemoire())
    rf = run(CN.noter(ds.carnet, F))
    run(C.ranger_estimation(ds.estimations, KN, traj(J.HYPER, 1e11, part, signaux), emetteur=E, ligne=J.HYPER, le=LE))
    if acie:
        run(C.ranger_estimation(ds.estimations, KN, traj(ACIE, 8e10), emetteur=E, ligne=ACIE, le=LE))
    if societe:
        dem = S.demandes(KN)
        es = run(C.estimations(ds.estimations, ds.carnet, KN, E))
        run(C.ranger_hypotheses(ds.hypotheses, KN, RV.Societe(S.retenir(KN, dem, [rep(dem)] * 5)[0], (), (), "", "", .0, (), tuple(e.rang for e in es)), emetteur=E, le=LE))
    rg = run(KR.ranger(ds.classeurs, KN, le=LE, carte_rang=1, carte_empreinte="a" * 64, corrections=0))
    return ds, K.VueClasseur(E, rangee=rg, a_jour=True), rf


def page(ds, v, **kw): return run(C.page_de_synthese(ds, v, le=LE, **kw))


def essaie(f):
    """Une étape qui échoue laisse les suivantes rougir, elle n'arrête pas le bilan."""
    try:
        return run(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (étape impossible : {type(exc).__name__} {exc})")
        return None


DS, V, RF = monde()
p = page(DS, V)["page"]
lignes = {x["nom"]: x for x in p["ventes"]["lignes"]}
chk(lambda: p["annee"]["colonne"] == "A1" and abs(p["annee"]["estime"]["central"] - sum(x["annees"]["A1"]["central"] for x in lignes.values())) < 1 and p["annee"]["couverture"] > .9, "[P1] l'année qui vient est la somme des lignes estimées")
petite = next((x for x in lignes.values() if x["etat"] == "tendance"), None)
chk(lambda: petite and petite["annees"]["A2"]["bas"] <= petite["annees"]["A2"]["central"] <= petite["annees"]["A2"]["haut"] and not p["ventes"]["manquent"], "[P1] une petite ligne garde son rythme, au niveau où la société la publie, et se dit telle")
d2, v2, _ = monde(acie=False)
p2 = page(d2, v2)["page"]
chk(lambda: p2["annee"]["verdict"].startswith("partiel") and [x["nom"] for x in p2["ventes"]["manquent"]] == ["ACIE"] and p2["resultat"] == [], "[P1] une grosse ligne non estimée : partiel, jamais zéro en silence, ni marge")
chk(lambda: len(p["resultat"]) == 5 and abs(p["resultat"][0]["marge"] - .63) < 1e-9, "[P1] la marge que laissent les coûts jugés")

r_ = {"ligne": ("#societe", "reperes")}
def avec_consensus(b, c, h):
    k = K.Classeur(**{**KN.__dict__, "cases": tuple(x for x in KN.cases if not (x.variable == "consensus_des_analystes" and x.colonne == "A1")) + (K.Case(r_["ligne"], "consensus_des_analystes", "A1", K.PREVU_PAR_UN_TIERS, b, c, h, ({"document": "d"},), "moyenne de 40"),)})
    return P.annee_qui_vient(P.Dossier(k, k, D0.ventes, D0.societe, None, D0.carnet), P.ventes(P.Dossier(k, k, D0.ventes, D0.societe, None, D0.carnet)))


D0 = run(P.ouvrir(DS, V, le=LE))
T0 = p["annee"]["estime"]["central"]
chk(lambda: avec_consensus(T0 * .9, T0, T0 * 1.1)["verdict"] == "dans la fourchette" and avec_consensus(T0 * 1.1, T0 * 1.2, T0 * 1.3)["hors"] and "au-dessous" in avec_consensus(T0 * 1.1, T0 * 1.2, T0 * 1.3)["verdict"], "[P1] hors de la fourchette du consensus : dit")


def prev(phrase, ecrit, debut, fin, rang, qui="", lignes_=(), le_="2026-11-19"):
    return CN.etablir({"quoi": "prévision", "perimetre": "x", "debut": debut, "fin": fin, "statut": "prevu", "portee": "societe", "lignes": [list(x) for x in lignes_], "unite": "$", "nature": "sur_une_periode", "echelle": "milliard",
                       "ecrit": ecrit, "prevoit_ses_ventes": True}, emetteur=E, lignes_connues=(J.HYPER, ACIE), le=LE, preuve=CN.Preuve("d", "https://ex.test/d", le_, rang, qui, phrase, phrase))


async def carnet(*fs):
    c = CN.DepotMemoire()
    for f in fs:
        await CN.noter(c, f)
    return await CN.lire(c, E, le=LE)


FIN = COLS[0].fin
_tot = P._total_publie(KN, FIN)
from datetime import date, timedelta  # noqa: E402
reste = (date.fromisoformat(_tot[1]) + timedelta(days=1)).isoformat()
apres = (date.fromisoformat(_tot[1]) + timedelta(days=20)).isoformat()
C1 = run(carnet(prev("Revenue is expected to be $130.0 billion.", "130.0", reste, FIN, "societe", le_=apres), prev("Broker sees $400 billion.", "400", (date.fromisoformat(FIN) - timedelta(days=364)).isoformat(), FIN, "cabinet_cite", "Banque", (J.HYPER,), "2025-01-05")))
dd = P.Dossier(KN, KN, D0.ventes, D0.societe, None, C1)
chk(lambda: abs(P.previsions(dd, COLS[0], None)[0]["central"] / (_tot[0] + 130e9) - 1) < .01 and P.previsions(dd, COLS[0], J.HYPER) == [], "[P1] la prévision du dernier trimestre s'ajoute au publié ; une prévision d'avant les dernières ventes ne vaut plus")

js = p["tous"]
chk(lambda: len(p["jugements"]) == 5 and [x["effet"] for x in js] == sorted((x["effet"] for x in js), reverse=True) and p["jugements"][0]["nom"] == "Hyperscale" and len(p["sondage"]) == 3
    and not any(x in p["jugements"] for x in p["sondage"]) and page(DS, V)["page"]["sondage"] == p["sondage"], "[P2] cinq jugements, les plus lourds ; le sondage tire dans les autres, et ne change pas d'un regard à l'autre")
h0 = next(x for x in js if x["jugement"] == "depense_des_clients.evolution_de_la_part" and x["nom"] == "Hyperscale")
chk(lambda: abs(h0["effet"] - 2e11 * .3 * .63) < 1e6, "[P2] l'effet : ce que la fourchette déplace dans les ventes, à la marge que laissent les coûts")
am, cv = next(x for x in js if x["nom"].startswith("amortis")), next(x for x in js if x["nom"].startswith("coût des ventes"))
chk(lambda: cv["normal"] and cv["effet"] > 20 * am["effet"] * (.28 / .03) / 10 and len([x for x in js if x["nom"] == cv["nom"]]) == 1, "[P2] un amortissement ne pèse que par l'impôt ; le niveau normal se lit avec sa ligne")

chk(lambda: [x["quoi"] for x in p["exceptions"] if x["ou"] == "Hyperscale"] == [f"exercice {COLS[2].fin[:7]} → exercice {COLS[3].fin[:7]} : à regarder"] and P.en_clair("clients_prix_duree : A100", KN) == "clients × part × durée × prix : A100" and any(x["ou"] == "ACIE" for x in p2["exceptions"]), "[P3] ce que l'estimation signale, ce qui manque")
d3, v3, rf3 = monde()
run(CN.rayer(d3.carnet, E, rang=rf3, motif="mauvaise étiquette", auteur="gerant", le=LE))
p3 = page(d3, v3)["page"]
chk(lambda: any("mauvaise étiquette" in x["quoi"] for x in p3["exceptions"]) and p3["a_accepter"] == 0 and p3["annee"]["estime"]["central"] < T0 / 2, "[P3] un fait rayé : à refaire, et plus rien à signer")

COR = {"genre": "ventes", "rang": h0["rang"], "ligne": h0["ligne"], "jugement": h0["jugement"], "annees": [], "bas": .4, "central": .5, "haut": .6, "motif": "les clients construiront leurs puces"}
a4 = essaie(lambda: C.page_de_synthese(DS, V, le=LE, cle=p["cle"], corrections=[COR])) or {"page": p, "avant": p}
x4 = next(x for x in a4["page"]["ventes"]["lignes"] if x["nom"] == "Hyperscale")
chk(lambda: abs(x4["annees"]["A1"]["central"] / lignes["Hyperscale"]["annees"]["A1"]["central"] - .5) < 1e-9 and a4["avant"]["annee"]["estime"]["central"] == T0 and page(DS, V)["page"]["cle"] == p["cle"], "[P4] un jugement divisé par deux, les ventes aussi ; l'aperçu n'écrit rien")
x5 = next(x for x in page(DS, V, cle=p["cle"], corrections=[{**COR, "annees": ["A2"]}])["page"]["ventes"]["lignes"] if x["nom"] == "Hyperscale")
chk(lambda: x5["annees"]["A1"] == lignes["Hyperscale"]["annees"]["A1"] and x5["annees"]["A2"] != lignes["Hyperscale"]["annees"]["A2"], "[P4] une seule année se corrige aussi")
CC = {"genre": "societe", "rang": cv["rang"], "ligne": cv["ligne"], "jugement": "part_normative", "annees": [], "bas": .4, "central": .5, "haut": .6, "motif": "la concurrence prendra la marge"}
v6 = next(x for x in page(DS, V, cle=p["cle"], corrections=[CC])["page"]["tous"] if x["nom"] == cv["nom"])["valeurs"]
chk(lambda: v6["A1"] == cv["valeurs"]["A1"] and v6["A2"]["central"] > cv["valeurs"]["A2"]["central"] and v6["A5"]["central"] > v6["A2"]["central"], "[P4] le niveau normal corrigé entraîne la pente, pas la première année")
for nom, mot, c in (("sans motif", "pourquoi", {**COR, "motif": "x"}), ("désordre", "trois nombres", {**COR, "bas": 2}), ("d'une autre estimation", "rechargez", {**COR, "rang": 99}), ("d'un fait", "pas un jugement", {**COR, "jugement": "depense_des_clients.depense_visee"}),
                    ("hors bornes", "hors de", {**CC, "haut": 9.0}), ("d'une année absente", "cette année", {**COR, "annees": ["2050"]})):
    chk(lambda: refus(mot, lambda: C.page_de_synthese(DS, V, le=LE, cle=p["cle"], corrections=[c])), f"[P4] refusée : {nom}")


def suivie(facteur=1.0):
    """Deux années : la première calculée, la seconde prolongée depuis elle."""
    from app.modules.recherche import correction as CO, rangement as R_
    c1 = calcul(1e11, (.85, 1.0, 1.15))
    a1 = {"colonne": "A1", "fin": "x", "bas": c1.bas, "central": c1.central, "haut": c1.haut, "deja": None, "calculs": R_._calculs([c1]), "signaux": []}
    b, c, h, w, t = G.calculer("suite_de_l_annee", {"ventes_annee_avant": (c1.bas, c1.central, c1.haut)}, {"croissance_annuelle": (.05, .1, .15)})
    x = CA.Calcul("suite_de_l_annee", "", "", b, c, h, tuple(CA.Grandeur(i, i, *t[i], (), genre=CA.JUGEMENT if i.startswith("cr") else CA.FAIT, unite="croissance" if i.startswith("cr") else "") for i, _ in w), tuple(w), ())
    e = R_.EstimationRangee(1, E, J.HYPER, LE, {"annees": [a1, {**a1, "colonne": "A2", "bas": b, "central": c, "haut": h, "calculs": R_._calculs([x])}]})
    return [a["central"] for a in CO.corriger_ventes(e, [CO.lire({**COR, "rang": 1, "ligne": list(J.HYPER), "bas": .4 * facteur, "central": .5 * facteur, "haut": .6 * facteur})]).contenu["annees"]]


chk(lambda: abs(suivie()[1] / suivie()[0] - 1.1) < 1e-9 and abs(suivie()[1] - 1.1e11) < 1, "[P4] une année prolongée suit la correction de celle d'avant")
def cumulee():
    """Trois années d'un budget qui se cumule : la première corrigée, les deux autres suivent ; rien de corrigé, rien ne bouge."""
    from app.modules.recherche import correction as CO, rangement as R_
    fait = {"depense_visee": (1.3e12,) * 3, "depense_recente": (8e11,) * 3, "ventes_recentes": (2e11,) * 3}
    part, un_an, deja, ans = {"evolution_de_la_part": (.9, 1.0, 1.1)}, (1.05, 1.1, 1.2), None, []
    for i in range(3):
        j = part | ({"passage_depense_visee": (1.2, 1.35, 1.5)} if deja is None else {"evolution_du_budget_sur_un_an": un_an})
        b, c, h, w, t = G.calculer("depense_des_clients", fait | ({} if deja is None else {CA.DEJA: deja}), j)
        x = R_._calculs([CA.Calcul("depense_des_clients", "", "", b, c, h, tuple(CA.Grandeur(k, k, *t[k], (), genre=CA.JUGEMENT if k in j else CA.FAIT, unite="ratio") for k, _ in w), tuple(w), ())])
        deja = CA.cumul(x[0])
        ans.append({"colonne": f"A{i + 1}", "fin": "x", "bas": b, "central": c, "haut": h, "deja": None, "calculs": x, "signaux": []})
    e = R_.EstimationRangee(1, E, J.HYPER, LE, {"annees": ans})
    dit = lambda y, jug, t: CO.corriger_ventes(e, [CO.lire({**COR, "rang": 1, "ligne": list(J.HYPER), "jugement": f"depense_des_clients.{jug}", "annees": [y], "bas": t[0], "central": t[1], "haut": t[2]})]).contenu["annees"]  # noqa: E731
    a, b = dit("A1", "passage_depense_visee", (2.4, 2.7, 3.0)), dit("A3", "evolution_du_budget_sur_un_an", (1.05, 1.1, 1.2))
    return [y["central"] / x["central"] for x, y in zip(ans, a)], b[1] == ans[1]


chk(lambda: all(abs(x - 2) < 1e-9 for x in cumulee()[0]) and cumulee()[1], "[P4] le budget d'une année corrigé entraîne toutes les suivantes, jamais les précédentes")
chk(lambda: refus("rechargez", lambda: C.page_de_synthese(DS, V, le=LE, cle="autre", corrections=[COR])), "[P4] refusée : sur une page qui a changé")


def signe(ds, v, cle, cs=(), auteur="gerant"): return C.donner_accord(ds, v, cle=cle, corrections=cs, auteur=auteur, le=LE)


chk(lambda: refus("humain", lambda: signe(DS, V, p["cle"], auteur="systeme:x")) and refus("relisez", lambda: signe(DS, V, "autre")) and not run(K.journal(DS.classeurs, E)), "[P5] ni le système, ni une page que vous n'avez pas vue")
n5 = essaie(lambda: signe(DS, V, p["cle"], [COR]))
q = page(DS, V)["page"]
kr = K.retenir(KN, [i.geste for i in K.gestes_en_vigueur(run(K.journal(DS.classeurs, E)))])[0]
cas = kr.case(J.HYPER, "chiffre_affaires_estime", "A1")
chk(lambda: n5 == p["a_accepter"] and q["a_accepter"] == 0 and abs(cas.central - 1e11) < 1 and "corrigée par vous" in cas.formule and "leurs puces" in cas.formule, "[P5] tout entre, corrigé, et le journal dit ce que vous avez changé et pourquoi")
chk(lambda: len(run(DS.estimations.estimations(E))) == 3 and not any("à refaire" in x["quoi"] for x in q["exceptions"]) and q["annee"]["estime"]["central"] == a4["page"]["annee"]["estime"]["central"], "[P5] votre version est rangée à côté de celle de l'analyste ; les coûts ne sont pas périmés par elle")
chk(lambda: refus("rien à porter", lambda: signe(DS, V, q["cle"])), "[P5] signer deux fois ne fait rien deux fois")
r2 = next(x for x in q["tous"] if x["jugement"] == h0["jugement"] and x["nom"] == "Hyperscale")
essaie(lambda: signe(DS, V, q["cle"], [{**CC, "rang": q["accord"][-1]["rang"]}]))
k2 = K.retenir(KN, [i.geste for i in K.gestes_en_vigueur(run(K.journal(DS.classeurs, E)))])[0]
chk(lambda: k2.case(("#couts", "cout_des_ventes"), "part_normative", "").central == .5 and abs(k2.case(J.HYPER, "chiffre_affaires_estime", "A1").central - 1e11) < 1 and r2["valeurs"]["A1"]["central"] == .5, "[P5] une seconde correction part de la première, sans la défaire")
sys.exit(B.summary())
