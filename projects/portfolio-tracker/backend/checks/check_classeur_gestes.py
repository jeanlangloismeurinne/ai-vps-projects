"""Vos gestes sur le classeur (module M7, lot 3 : H9 seconde moitié, H10, H12 — `roadmap/V3/M7-modele-entreprise.md`)
— hors ligne : aucune base, aucun réseau, aucun modèle, aucune dépense. Fixtures : NVDA et RVMD copiés de la base le
2026-12-19 (`checks/fixtures/classeur/`), renommés `FICTIVE-GESTES-…`. Rougi par `negatif_classeur_gestes.sh`.

  [J1] un geste reçu est lu ou refusé, motif nommé : genre inconnu, champ inconnu, ligne qui n'est pas une clé, motif
       trop court (borne du référentiel), méthode absente, hypothèse absente, saisie non ordonnée ou non numérique
  [J2] changer de méthode : la ligne garde l'historique de ses méthodes (la nouvelle en vigueur, origine « geste »,
       motif dit) ; ses hypothèses vides sont celles de la nouvelle méthode, la commande de M8 aussi ; même méthode :
       déjà acquis ; ligne absente, ligne somme de ses sous-lignes, méthode inconnue ou d'un autre genre : conflit
       nommé ; une ligne de coûts change entre ses méthodes ; le classeur établi n'est jamais modifié
  [J3] saisir : une hypothèse vide reçoit bas, central, haut, origine « saisi », motif dans la formule ; elle sort de
       la commande ; une part à estimer se saisit ; un chiffre publié ne se saisit jamais (conflit) ; les mêmes valeurs :
       déjà acquis ; des parts saisies qui contredisent le montant publié : signalé ; une saisie survit à un changement de
       méthode qui garde sa variable
  [J4] hors commande : l'hypothèse sort de la commande et reste vide ; deux fois : déjà acquis ; hypothèse inconnue :
       conflit ; un conflit est nommé dans les signaux du classeur retenu ; le classeur retenu passe `defauts`
  [J5] le journal (mémoire) : refusé sans classeur, sur un classeur refait depuis, sans qualification, sans effet, en
       conflit — rien d'écrit ; rangé sinon ; l'annulation est inscrite (rien d'effacé), refusée sur un rang inconnu ou
       déjà annulé ; l'aperçu n'écrit rien et sépare vos gestes rangés de ceux en cours ; l'écran montre le classeur
       retenu, le journal avec le sort de chaque geste, les méthodes et variables du référentiel
  [J6] le rejeu sur un classeur refait : vos gestes repris un par un ; celui qui ne s'applique plus est un conflit
       nommé, les autres restent appliqués
  [J7] (arbitrage du 2026-12-19) lecture humaine de la carte COUPÉE : la carte relevée suffit, mais vos corrections de
       la dernière validation (même sur une carte plus ancienne) sont rejouées : celle qui s'applique est gardée,
       celle qui ne s'applique plus est nommée en réserve ; ALLUMÉE : le classeur attend votre validation de la carte
       refaite ; la lecture de l'écran n'écrit rien
  [J8] la route : la forme servie, 422 sur un auteur, 409 qui dit pourquoi, geste rangé puis annulé ; elle n'importe des
       modules que leurs `contrat` (`ast`)
  [J9] l'écran (`ClasseurEmetteur.js`) appelle les routes du classeur et la page de l'émetteur le monte
"""
from __future__ import annotations

import ast
import asyncio
import copy
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.api import classeur_v2 as A  # noqa: E402
from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.classeur import coeur as KC  # noqa: E402 — `defauts` : ce que le contrat refuse
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402

FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
JOUR = "2026-12-19"
VAR = "chiffre_affaires_de_la_ligne"
b = Bilan()


def ck(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def refuse(fn, *a, **kw) -> str:
    """Le motif du refus (`GesteRefuse`), ou « » si rien n'est refusé."""
    try:
        r = fn(*a, **kw)
        if asyncio.iscoroutine(r):
            asyncio.run(r)
    except K.GesteRefuse as e:
        return str(e) or "refusé"
    return ""


async def arefuse(coro) -> str:
    """`refuse` dans une coroutine : le motif du refus, ou « »."""
    try:
        await coro
    except K.GesteRefuse as e:
        return str(e) or "refusé"
    return ""


def fixture(t: str):
    emetteur = f"FICTIVE-GESTES-{t}"
    cj = json.loads((FIXTURES / f"carte_{t}.json").read_text(encoding="utf-8"))
    kj = json.loads((FIXTURES / f"comptes_{t}.json").read_text(encoding="utf-8"))
    cj["emetteur"] = cj["carte"]["emetteur"] = kj["comptes"]["emetteur"] = emetteur
    if cj.get("relecture") is not None:
        cj["relecture"]["emetteur"] = emetteur
    return cj, CS.depuis_dict(kj["comptes"]), emetteur


cjN, comptesN, EN = fixture("NVDA")
carteN = KS.depuis_dict(m6.Carte, cjN["carte"], tolerant=True)
# Les gestes s'éprouvent sur une méthode à plusieurs moteurs (marché × part), qui n'est plus celle de départ depuis le 2026-12-23.
RM = copy.deepcopy(K.referentiel())
RM["methode_de_depart"]["generique"]["vendu"] = "marche_et_part"
kN = K.etablir(carteN, (), comptesN, referentiel_=RM)
kN_copie = copy.deepcopy(kN)
cjR, comptesR, ER = fixture("RVMD")
kR = K.etablir(KS.depuis_dict(m6.Carte, cjR["carte"], tolerant=True), (), comptesR)

HYPER, ACIE, DC, EDGE = ("data center", "hyperscale"), ("data center", "acie"), ("data center", ""), ("edge computing", "")
COUT = ("#couts", "cout_des_ventes")
PROJ = [c.id for c in kN.colonnes if c.genre == K.PROJECTION]
PUB = [c.id for c in kN.colonnes_publiees()]


def G(**d):
    return K.Geste(**{"motif": "motif suffisamment long", **d})


def L(d):
    from app.modules.classeur import gestes as GS
    return GS.lire_geste(d)


def commande_de(k, cle):
    return {c.variable for c in k.commande if c.ligne == cle}


ck(kN.etat == K.ETABLI and kN.ligne(HYPER) and kN.ligne(DC) and kN.ligne(COUT), "[J2] NVDA réel : le classeur s'établit",
   str([x.cle for x in kN.lignes]))

# ── [J1] ───────────────────────────────────────────────────────────────────────────────────────────
base = {"genre": K.SAISIR, "ligne": list(HYPER), "variable": "part_de_marche", "colonne": PROJ[0], "bas": 0.1,
        "central": 0.2, "haut": 0.3, "motif": "part estimée sur les rapports de marché"}
ck(not refuse(L, base), "[J1] un geste bien formé est lu", refuse(L, base))
for nom, changement in (("genre inconnu", {"genre": "effacer"}), ("champ inconnu", {"auteur": "x"}),
                        ("ligne qui n'est pas une clé", {"ligne": "hyperscale"}), ("motif trop court", {"motif": "court"}),
                        ("hypothèse absente", {"variable": ""}), ("saisie non ordonnée", {"bas": 0.5}),
                        ("saisie non numérique", {"central": "0,2"}), ("saisie non finie", {"haut": math.inf}),
                        ("saisie booléenne", {"bas": True})):
    ck(refuse(L, {**base, **changement}), f"[J1] refusé : {nom}")
ck(refuse(L, {"genre": K.CHANGER_METHODE, "ligne": list(HYPER), "motif": "motif suffisamment long"}),
   "[J1] refusé : changer de méthode sans méthode visée")
n_min = K.referentiel()["gestes"]["motif_min"]
ck(str(n_min) in refuse(L, {**base, "motif": "x"}), "[J1] la borne du motif vient du référentiel")

# ── [J2] ───────────────────────────────────────────────────────────────────────────────────────────
r, s = K.retenir(kN, [G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="accord_a_conclure")])
h = r.ligne(HYPER)
ck(s and s[0].sort == K.APPLIQUE and h.methode.id == "accord_a_conclure" and len(h.methodes) == 2
   and h.methodes[0].id == "marche_et_part" and h.methode.origine == "geste" and h.methode.motif == "motif suffisamment long",
   "[J2] changer de méthode : la nouvelle en vigueur, l'ancienne gardée, origine et motif dits",
   f"{s} {h.methodes if h else None}")
hyp = {c.variable for c in r.cases if c.ligne == HYPER and c.colonne in PROJ + [""]}
ck(hyp == set(h.methode.moteurs) | set(h.methode.convergence),
   "[J2] les hypothèses de la ligne sont celles de la nouvelle méthode", str(hyp))
rd, _ = K.retenir(kN, [G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="lancement_et_pic")])
hd = rd.ligne(HYPER).methode
hyp_d = {c.variable for c in rd.cases if c.ligne == HYPER and c.colonne in PROJ + [""]}
ck(hyp_d == set(hd.moteurs) | set(hd.convergence),
   "[J2] les hypothèses de la ligne sont celles de la nouvelle méthode (moteurs disjoints : rien de l'ancienne ne reste)",
   str(hyp_d))
ck("probabilite_de_conclusion" in commande_de(r, HYPER) and "taille_du_marche" in commande_de(r, HYPER),
   "[J2] la commande de M8 suit la nouvelle méthode", str(commande_de(r, HYPER)))
ck({(c.variable, c.colonne, c.origine) for c in r.cases if c.ligne == HYPER and c.colonne in PUB}
   == {(c.variable, c.colonne, c.origine) for c in kN.cases if c.ligne == HYPER and c.colonne in PUB},
   "[J2] les cases publiées de la ligne ne bougent pas")
ck(kN == kN_copie, "[J2] le classeur établi n'est jamais modifié par le rejeu")
_, s = K.retenir(kN, [G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="marche_et_part")])
ck(s[0].sort == K.DEJA_ACQUIS, "[J2] la même méthode : déjà acquis", str(s))
for nom, g in (("ligne absente", G(genre=K.CHANGER_METHODE, ligne=("x", "y"), methode="accord_a_conclure")),
               ("ligne somme de ses sous-lignes", G(genre=K.CHANGER_METHODE, ligne=DC, methode="accord_a_conclure")),
               ("méthode inconnue", G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="au_jugé")),
               ("méthode de coût sur une ligne de revenu", G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="montant_annuel")),
               ("somme des sous-lignes demandée par un geste", G(genre=K.CHANGER_METHODE, ligne=HYPER,
                                                                 methode="somme_des_sous_lignes"))):
    try:
        rr, s = K.retenir(kN, [g])
    except Exception as exc:  # noqa: BLE001 — un geste accepté à tort peut planter plus loin : l'assert rougit
        rr, s = kN, (K.Sort(1, "plantage", repr(exc)),)
    ck(s[0].sort == K.CONFLIT and s[0].motif and any(s[0].motif in x for x in rr.signaux),
       f"[J2] conflit nommé (et dans les signaux) : {nom}", str(s))
r, s = K.retenir(kN, [G(genre=K.CHANGER_METHODE, ligne=COUT, methode="montant_annuel")])
ck(s[0].sort == K.APPLIQUE and r.ligne(COUT).methode.id == "montant_annuel"
   and "montant_annuel" in commande_de(r, COUT) and "part_du_chiffre_affaires" not in commande_de(r, COUT),
   "[J2] une ligne de coûts change entre ses méthodes (part ↔ montant)", f"{s} {commande_de(r, COUT)}")

# ── [J3] ───────────────────────────────────────────────────────────────────────────────────────────
g_part = G(genre=K.SAISIR, ligne=HYPER, variable="part_de_marche", colonne=PROJ[0], bas=0.1, central=0.2, haut=0.3)
r, s = K.retenir(kN, [g_part])
c = r.case(HYPER, "part_de_marche", PROJ[0])
ck(s[0].sort == K.APPLIQUE and c and c.origine == K.SAISI and (c.bas, c.central, c.haut) == (0.1, 0.2, 0.3)
   and "motif suffisamment long" in c.formule, "[J3] saisir : trois valeurs, origine « saisi », motif dit", str(c))
avant = next(x for x in kN.commande if x.ligne == HYPER and x.variable == "part_de_marche")
apres = next((x for x in r.commande if x.ligne == HYPER and x.variable == "part_de_marche"), None)
ck(apres is not None and PROJ[0] in avant.colonnes and PROJ[0] not in apres.colonnes,
   "[J3] la case saisie sort de la commande de M8 (les autres années y restent)", f"{avant} → {apres}")
_, s = K.retenir(kN, [g_part, g_part])
ck(s[1].sort == K.DEJA_ACQUIS, "[J3] les mêmes valeurs : déjà acquis", str(s))
pub = next(c for c in kN.cases if c.ligne == HYPER and c.origine == K.PUBLIE)
rr, s = K.retenir(kN, [G(genre=K.SAISIR, ligne=HYPER, variable=pub.variable, colonne=pub.colonne, bas=1, central=1, haut=1)])
ck(s[0].sort == K.CONFLIT and "publi" in s[0].motif and rr.case(HYPER, pub.variable, pub.colonne) == pub,
   "[J3] un chiffre publié ne se saisit jamais à la main (conflit, la case reste publiée)", str(s))
ct = next((x for x in kN.contraintes if x.montant and len(x.parts) >= 2), None)
ck(ct is not None, "[J3] NVDA réel : une contrainte de parts à estimer existe (Edge)")
if ct is not None:
    p0 = ct.parts[0]
    gp = G(genre=K.SAISIR, ligne=p0, variable=VAR, colonne=ct.colonne, bas=ct.montant, central=ct.montant * 1.5,
           haut=ct.montant * 2)
    rr, s = K.retenir(kN, [gp])
    ck(s[0].sort == K.APPLIQUE and rr.case(p0, VAR, ct.colonne).origine == K.SAISI,
       "[J3] une part à estimer se saisit", str(s))
    ck(any("dépassent" in x for x in rr.signaux), "[J3] des parts saisies au-delà du montant publié : signalé",
       str(rr.signaux[-3:]))
    parts = [G(genre=K.SAISIR, ligne=p, variable=VAR, colonne=ct.colonne, bas=1.0, central=1.0, haut=1.0)
             for p in ct.parts]
    rr, _ = K.retenir(kN, parts)
    ck(any("le montant publié est" in x for x in rr.signaux), "[J3] toutes les parts saisies sans égaler le montant : signalé")
    juste = ct.montant / len(ct.parts)
    rr, _ = K.retenir(kN, [G(genre=K.SAISIR, ligne=p, variable=VAR, colonne=ct.colonne, bas=juste, central=juste,
                             haut=juste) for p in ct.parts])
    ck(not any("vos parts saisies" in x for x in rr.signaux), "[J3] des parts qui égalent le montant : rien à signaler")
g_taille = G(genre=K.SAISIR, ligne=HYPER, variable="taille_du_marche", colonne=PROJ[0], bas=1e9, central=2e9, haut=3e9)
r, s = K.retenir(kN, [g_taille, G(genre=K.CHANGER_METHODE, ligne=HYPER, methode="accord_a_conclure")])
c = r.case(HYPER, "taille_du_marche", PROJ[0])
ck(c is not None and c.origine == K.SAISI and c.central == 2e9,
   "[J3] une saisie survit au changement de méthode qui garde sa variable", str(c))

# ── [J4] ───────────────────────────────────────────────────────────────────────────────────────────
gh = G(genre=K.HORS_COMMANDE, ligne=HYPER, variable="croissance_du_marche")
r, s = K.retenir(kN, [gh])
ck(s[0].sort == K.APPLIQUE and "croissance_du_marche" not in commande_de(r, HYPER)
   and all(c.origine == K.VIDE for c in r.cases if c.ligne == HYPER and c.variable == "croissance_du_marche"),
   "[J4] hors commande : l'hypothèse sort de la commande et reste vide", str(s))
_, s = K.retenir(kN, [gh, gh])
ck(s[1].sort == K.DEJA_ACQUIS, "[J4] deux fois : déjà acquis", str(s))
rr, s = K.retenir(kN, [G(genre=K.HORS_COMMANDE, ligne=HYPER, variable="ventes_au_pic")])
ck(s[0].sort == K.CONFLIT and any("votre geste 1" in x for x in rr.signaux),
   "[J4] une hypothèse que la ligne n'a pas : conflit nommé dans les signaux", str(s))
tout, _ = K.retenir(kN, [g_part, gh, G(genre=K.CHANGER_METHODE, ligne=COUT, methode="montant_annuel")])
ck(KC.defauts(tout) == [], "[J4] le classeur retenu passe `defauts`", str(KC.defauts(tout)[:3]))
mauvaise = K.Case(HYPER, "part_de_marche", PROJ[0], K.SAISI, 0.3, 0.2, 0.1, (), formule="saisi : x")
ck(KC.defauts(__import__("dataclasses").replace(kN, cases=kN.cases + (mauvaise,))),
   "[J4] `defauts` refuse une saisie non ordonnée")
ck(K.retenir(kN, []) == (kN, ()), "[J4] sans geste, le classeur retenu est le classeur établi")

# ── [J5] le journal en mémoire ─────────────────────────────────────────────────────────────────────


async def journal_memoire():
    from app.modules.classeur import rangement as KR
    depot = K.DepotMemoire()
    rangee = await KR.ranger(depot, kN, le=JOUR, carte_rang=1, carte_empreinte="a" * 64, corrections=0)
    vue = K.VueClasseur(EN, rangee=rangee, a_jour=True)
    sans = K.VueClasseur(EN, attente="carte pas encore validée par vous")
    d_part = {"genre": K.SAISIR, "ligne": list(HYPER), "variable": "part_de_marche", "colonne": PROJ[0], "bas": 0.1,
              "central": 0.2, "haut": 0.3, "motif": "part estimée sur les rapports de marché"}
    q = K.QUALIFICATIONS[0]

    async def range(v=vue, cle=rangee.cle, geste=d_part, qualification=q):
        return await K.ranger_geste(depot, v, classeur=cle, geste=geste, qualification=qualification, auteur="gerant",
                                    le=JOUR)
    motifs = {}
    for nom, kw in (("sans classeur", {"v": sans}), ("classeur refait depuis", {"cle": "b" * 64}),
                    ("sans qualification", {"qualification": ""}),
                    ("en conflit", {"geste": {**d_part, "ligne": ["x", "y"]}})):
        try:
            await range(**kw)
            motifs[nom] = ""
        except K.GesteRefuse as e:
            motifs[nom] = str(e)
    ck(all(motifs.values()) and "refait" in motifs["classeur refait depuis"] and "pas encore validée" in motifs["sans classeur"],
       "[J5] refusé, motif nommé : sans classeur, classeur refait, sans qualification, en conflit", str(motifs))
    ck(await depot.gestes(EN) == [], "[J5] un geste refusé n'écrit rien")
    try:
        g1 = await range()
    except K.GesteRefuse as e:   # une mutation a laissé passer un refus plus haut : le geste est déjà rangé
        ck(False, f"[J5] rangé — {e}")
        return depot, rangee
    try:
        await range()
        deux = ""
    except K.GesteRefuse as e:
        deux = str(e)
    ck(g1.rang == 1 and "sans effet" in deux, "[J5] rangé ; le même geste ensuite : refusé, sans effet", deux)
    d_hors = {"genre": K.HORS_COMMANDE, "ligne": list(HYPER), "variable": "croissance_du_marche",
              "motif": "croissance lue dans la convergence"}
    g2 = await range(geste=d_hors, qualification=K.QUALIFICATIONS[1])
    ap = await K.apercu(depot, vue, classeur=rangee.cle, gestes=[{**d_part, "variable": "taille_du_marche", "bas": 1,
                                                                  "central": 2, "haut": 3}])
    ck(len(await depot.gestes(EN)) == 2 and len(ap["sorts_en_vigueur"]) == 2 and len(ap["sorts_en_cours"]) == 1
       and ap["sorts_en_cours"][0]["sort"] == K.APPLIQUE and ap["sorts_en_cours"][0]["rang"] == 1
       and ap["classeur"]["emetteur"] == EN,
       "[J5] l'aperçu n'écrit rien et sépare vos gestes rangés de ceux en cours", str(ap.get("sorts_en_cours")))
    ck(await arefuse(K.apercu(depot, vue, classeur="b" * 64, gestes=[])), "[J5] aperçu sur un classeur refait : refusé")
    for nom, kw in (("rang inconnu", {"rang": 99}), ("motif trop court", {"rang": 1, "motif": "non"})):
        ck(await arefuse(K.annuler_geste(depot, EN, auteur="gerant", le=JOUR, **{"motif": "plus d'actualité", **kw})),
           f"[J5] annulation refusée : {nom}")
    a = await K.annuler_geste(depot, EN, rang=g1.rang, motif="part de marché revue", auteur="gerant", le=JOUR)
    ck(await arefuse(K.annuler_geste(depot, EN, rang=g1.rang, motif="plus d'actualité", auteur="gerant", le=JOUR)),
       "[J5] annulation refusée : geste déjà annulé")
    j = await K.journal(depot, EN)
    ck(len(j) == 3 and a.annule == g1.rang and [i.rang for i in K.gestes_en_vigueur(j)] == [g2.rang],
       "[J5] l'annulation est inscrite, rien n'est effacé ; le geste annulé n'est plus en vigueur", str(j))
    e = await K.vue_ecran(depot, vue)
    jr = {x["rang"]: x for x in e["journal"]}
    ck(e["cle"] == rangee.cle and e["classeur"]["emetteur"] == EN and (jr[g2.rang]["sort"] or {}).get("sort") == K.APPLIQUE
       and jr[g1.rang]["en_vigueur"] is False and jr[g1.rang]["annule_par"] == a.rang
       and "croissance_du_marche" not in {c["variable"] for c in e["classeur"]["commande"] if tuple(c["ligne"]) == HYPER},
       "[J5] l'écran : classeur retenu, journal avec le sort et l'annulation de chaque geste", str(e["journal"]))
    _rf = K.referentiel()
    ck({m["id"] for m in e["referentiel"]["methodes"][K.REVENU]}
       == {k for k in _rf["methodes"] if not k.startswith("_") and k != "somme_des_sous_lignes"}
       and "somme_des_sous_lignes" not in {m["id"] for m in e["referentiel"]["methodes"][K.REVENU]}
       and {m["id"] for m in e["referentiel"]["methodes"][K.COUT]} == set(_rf["methodes_des_couts"])
       and {m["id"] for m in e["referentiel"]["methodes"][K.SOCIETE]} == set(_rf["methodes_des_couts"])
       and e["referentiel"]["motif_min"] == n_min and e["referentiel"]["variables"][VAR]["libelle"],
       "[J5] l'écran reçoit les méthodes (sans la somme des sous-lignes), les variables et la borne du motif",
       str(e["referentiel"]["methodes"]))
    e0 = await K.vue_ecran(depot, sans)
    ck(e0["classeur"] is None and e0["attente"] and len(e0["journal"]) == 3,
       "[J5] sans classeur : l'attente est dite, le journal reste lisible")
    return depot, rangee

depot_j, rangee_j = asyncio.run(journal_memoire())

# ── [J6] le rejeu sur un classeur refait ───────────────────────────────────────────────────────────
cj2 = copy.deepcopy(cjN["carte"])
for m in cj2["metiers"]:
    if m["nom"] == "Data Center":
        m["sous_marches"] = [x for x in m["sous_marches"] if x["nom"] != "ACIE"]
carte_sans_acie = KS.depuis_dict(m6.Carte, cj2, tolerant=True)
k2 = K.etablir(carte_sans_acie, (), comptesN, referentiel_=RM)
gestes6 = [G(genre=K.SAISIR, ligne=ACIE, variable="part_de_marche", colonne=PROJ[0], bas=0.1, central=0.2, haut=0.3),
           g_part]
ck(kN.ligne(ACIE) is not None and k2.ligne(ACIE) is None, "[J6] le classeur refait n'a plus la ligne ACIE")
r6, s6 = K.retenir(k2, gestes6)
ck([x.sort for x in s6] == [K.CONFLIT, K.APPLIQUE] and any("votre geste 1" in x for x in r6.signaux)
   and r6.case(HYPER, "part_de_marche", PROJ[0]).origine == K.SAISI,
   "[J6] repris un par un : le geste sur la ligne disparue est un conflit nommé, l'autre reste appliqué", str(s6))

# ── [J7] votre variante : lecture humaine de la carte coupée ───────────────────────────────────────


async def variante():
    cartes = m6.DepotMemoire()
    await cartes.ranger_carte(cjN)
    r = await m6.carte_en_vigueur(cartes, EN)
    arbre = r.carte.arbre()
    a_hyper = next(x for x in arbre if x.cle == HYPER)
    a_acie = next(x for x in arbre if x.cle == ACIE)
    q = m6.PROPRE_AU_DOSSIER
    gestes = [{"genre": m6.RENOMMER, "ligne": list(a_hyper.cle), "noms": ["Hyperscale Cloud"], "qualification": q},
              {"genre": m6.RENOMMER, "ligne": list(a_acie.cle), "noms": ["ACIE renommé"], "qualification": q}]
    await m6.valider(cartes, EN, carte=r.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR,
                     debats=[{"question": "Cette ligne se chiffre-t-elle comme la carte la range ?",
                              "lignes": [list(arbre[0].cle)]}], gestes=gestes)
    refaite = {**cjN, "carte": cj2, "cle": "d" * 64, "empreinte": "f" * 64}
    await cartes.ranger_carte(refaite)
    classeurs = K.DepotMemoire()

    async def vue(**kw):
        return await K.etablir_au_dossier(classeurs, carte_depot=cartes, comptes=comptesN, emetteur=EN, le=JOUR, **kw)
    allumee = await vue(validation_requise=True)
    ck(allumee.rangee is None and "valider de nouveau" in allumee.attente,
       "[J7] lecture de la carte allumée : le classeur attend votre validation de la carte refaite", allumee.attente)
    lu = await K.vue_au_dossier(classeurs, carte_depot=cartes, comptes=comptesN, emetteur=EN, validation_requise=False)
    ck(lu.rangee is None and "prochain passage" in lu.attente and await classeurs.classeurs(EN) == [],
       "[J7] la lecture de l'écran n'écrit rien : pas encore établi, elle le dit", lu.attente)
    coupee = await vue(validation_requise=False)
    k = getattr(coupee.rangee, "classeur", None)
    noms = [x.nom for x in getattr(k, "lignes", ())]
    ck(coupee.rangee is not None and coupee.rangee.corrections == 2 and "Hyperscale Cloud" in noms
       and "ACIE renommé" not in noms, "[J7] coupée : la carte relevée suffit, la correction qui s'applique est gardée",
       f"{coupee.attente} {coupee.erreur} {noms}")
    ck(any("correction 2 de la carte en conflit" in x for x in getattr(k, "signaux", ())),
       "[J7] coupée : la correction qui ne s'applique plus est nommée en réserve du classeur",
       str(getattr(k, "signaux", ())))
    lu = await K.vue_au_dossier(classeurs, carte_depot=cartes, comptes=comptesN, emetteur=EN, validation_requise=False)
    ck(lu.rangee is not None and lu.rangee.cle == coupee.rangee.cle, "[J7] la lecture de l'écran retrouve le classeur établi")

asyncio.run(variante())

# ── [J8] la route ──────────────────────────────────────────────────────────────────────────────────


class _Tr:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


class _Conn:
    def transaction(self):
        return _Tr()


class _Ctx:
    async def __aenter__(self):
        return _Conn()

    async def __aexit__(self, *a):
        return False


class _Monde:
    def __init__(self, depot):
        self.classeurs = depot


depot_api = K.DepotMemoire()
asyncio.run(depot_api.ranger_classeur({**asyncio.run(depot_j.classeur(EN, 1))}))
vue_api = K.VueClasseur(EN, rangee=rangee_j, a_jour=True)


async def _classeur_du_dossier(_monde, _e):
    return vue_api

A.get_db_session = lambda: _Ctx()
A.T.monde_en_base = lambda _conn, **_kw: _Monde(depot_api)
A.T.classeur_du_dossier = _classeur_du_dossier
app = FastAPI()
app.include_router(A.router)
cl = TestClient(app)
u = f"/v2/emetteurs/{EN}/classeur"
v = cl.get(u).json()
ck(v["cle"] == rangee_j.cle and v["classeur"]["lignes"] and v["journal"] == [] and v["referentiel"]["qualifications"],
   "[J8] GET : le classeur retenu, le journal, le référentiel de l'écran", str(list(v)))
geste = {"genre": K.HORS_COMMANDE, "ligne": list(HYPER), "variable": "croissance_du_marche",
         "motif": "croissance lue dans la convergence"}
rep = cl.post(u + "/gestes", json={"classeur": rangee_j.cle, "geste": geste, "qualification": K.QUALIFICATIONS[0],
                                   "auteur": "x"})
ck(rep.status_code == 422, "[J8] un corps qui porte un auteur : 422", str(rep.status_code))
rep = cl.post(u + "/gestes", json={"classeur": "b" * 64, "geste": geste, "qualification": K.QUALIFICATIONS[0]})
ck(rep.status_code == 409 and "refait" in rep.json()["detail"] and asyncio.run(depot_api.gestes(EN)) == [],
   "[J8] classeur refait depuis : 409 qui le dit, rien de rangé", rep.text)
rep = cl.post(u + "/apercu", json={"classeur": rangee_j.cle, "gestes": [geste]})
ck(rep.status_code == 200 and rep.json()["sorts_en_cours"][0]["sort"] == K.APPLIQUE
   and asyncio.run(depot_api.gestes(EN)) == [], "[J8] aperçu : le sort du geste, rien de rangé", rep.text[:200])
rep = cl.post(u + "/gestes", json={"classeur": rangee_j.cle, "geste": geste, "qualification": K.QUALIFICATIONS[0]})
j = rep.json().get("journal", [])
ck(rep.status_code == 200 and len(j) == 1 and j[0]["auteur"] == A.T.UTILISATEUR and j[0]["le"] == str(__import__("datetime").date.today()),
   "[J8] geste rangé : signé de l'utilisateur, daté du jour du serveur", rep.text[:200])
rep = cl.post(u + "/annulation", json={"rang": j[0]["rang"] if j else 1, "motif": "court"})
ck(rep.status_code == 409, "[J8] annulation au motif trop court : 409", str(rep.status_code))
rep = cl.post(u + "/annulation", json={"rang": j[0]["rang"] if j else 1, "motif": "remise dans la commande"})
ck(rep.status_code == 200 and len(rep.json()["journal"]) == 2 and rep.json()["journal"][0]["en_vigueur"] is False,
   "[J8] annulation : inscrite, le geste n'est plus en vigueur", rep.text[:200])
arbre = ast.parse((BACKEND / "app" / "api" / "classeur_v2.py").read_text(encoding="utf-8"))
modules = [f"{n.module}.{x.name}" for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom)
           and (n.module or "").startswith("app.modules") for x in n.names]
ck(modules and all(m.endswith(".contrat") for m in modules), "[J8] la route n'importe des modules que leurs `contrat`",
   str(modules))
main = (BACKEND / "app" / "main.py").read_text(encoding="utf-8")
ck("app.include_router(classeur_v2.router)" in main, "[J8] la route est montée par l'application")

# ── [J9] l'écran ───────────────────────────────────────────────────────────────────────────────────
ECRAN = Path("/frontend/components/v2/ClasseurEmetteur.js")
PAGE = Path("/frontend/pages/v2/emetteurs/[emetteur].js")
if ck(ECRAN.exists() and PAGE.exists(), f"[J9] écran présent ({ECRAN}) — montage /frontend manquant ?"):
    t = ECRAN.read_text(encoding="utf-8")
    ck(all(x in t for x in ("/classeur`", "/classeur${chemin}", "poster('/apercu'", "poster('/gestes'",
                            "/classeur/annulation")),
       "[J9] l'écran appelle les quatre routes du classeur")
    ck(all(x in t for x in ("commande", "raccords", "suivis", "journal", "sorts_en_cours")),
       "[J9] l'écran montre la commande, les raccords, les axes hors somme, le journal et l'aperçu")
    ck("<ClasseurEmetteur emetteur={emetteur} />" in PAGE.read_text(encoding="utf-8"), "[J9] la page de l'émetteur monte l'écran du classeur")

# ── [J10] aucun composant ne reçoit une prop nommée `ref` ou `key` ─────────────────────────────────
# React 18 retire `ref` et `key` des props d'un composant fonction : la prop reçue vaut `undefined` et son premier
# usage fait tomber toute la page (écran noir du classeur, 2026-12-21 : `<Base ref={referentiel} />`). Garde de
# STRUCTURE (#68) sur tous les écrans V3 : la déstructuration `function X({ …, ref, … })` et le passage `ref={x}` à
# un composant (majuscule) — un `ref={…}` sur une balise du DOM (minuscule) reste légitime.
import re as _re
RESERVEES = _re.compile(r"function\s+[A-Z]\w*\s*\(\s*\{(?:[^}]*,)?\s*(ref|key)\s*[,}=]")  # la CLÉ ; `x: ref` est permis
PASSAGE = _re.compile(r"<[A-Z]\w*\b[^<>]*\s(ref)=\{")
fautifs = []
for f in sorted(Path("/frontend/components/v2").glob("*.js")) + sorted(Path("/frontend/pages/v2").rglob("*.js")):
    t = f.read_text(encoding="utf-8")
    fautifs += [f"{f.name}: {m.group(0)[:60]}" for m in list(RESERVEES.finditer(t)) + list(PASSAGE.finditer(t))]
ck(not fautifs, "[J10] aucun composant ne reçoit une prop réservée (`ref`, `key`)", " ; ".join(fautifs))

sys.exit(b.summary())
