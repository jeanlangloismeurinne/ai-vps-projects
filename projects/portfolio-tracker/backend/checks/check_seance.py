"""M11, la séance : le mémo, votre décision, ce qu'on surveille. Hors ligne ; rougi par `negatif_seance.sh`.

  [S1] le mémo projette sans rien écrire ; ce qui manque est dit ; une société nue a le sien
  [S2] on n'investit pas sur un brouillon : chiffres sans accord, objection sans réponse, cours vieux ou absent, au-dessus du prix maximal
  [S3] on ne signe que ce qu'on a lu : au chiffre et au mot près
  [S4] les autres décisions se signent, réserves écrites ; ce que toute décision exige
  [S5] une décision en remplace une autre, une seule fois ; la photo ne bouge plus
  [S6] ce qui est publié se compare à la photo, même quand nos estimations sont périmées ; un trimestre au reste à faire
  [S7] un signe franchi dans la fourchette est à lire ; hors d'elle, une revue ; illisible n'est pas zéro
  [S8] le silence se dit : échéance passée, registre en panne, cours muet
  [S9] une alerte par franchissement ; jamais deux fois la même
  [S10] nos chiffres refaits, un fait rayé, un dépôt nouveau, la revue
  [S11] votre lecture ; la revue ne se solde que par une décision
  [S13] une ligne jamais publiée se guette par l'activité publiée qui la contient
  [S12] deux cas réels, contre un déroulé à la main (arbitrage du 2026-12-25)
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.seance import contrat as S  # noqa: E402

B, LE = Bilan(), "2026-12-25"
CA, PART = "chiffre_affaires_de_la_ligne", "part_du_chiffre_affaires"


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


def proche(a, b):
    return abs(a - b) <= 1e-6 * max(1.0, abs(b))


def reel(t):
    return json.loads((Path(__file__).parent / "fixtures" / f"seance_{t}.json").read_text(encoding="utf-8"))


NV, RV = reel("nvda"), reel("rvmd")
memo = lambda x, **kw: S.memo(x["page"], raison_sociale="Fictive", publies_=x["publies"], **kw)  # noqa: E731
M, R = memo(NV), memo(RV)


def signer(m, d=S.ATTENDRE, **kw):
    return {"empreinte": m["empreinte"], "decision": d, "conviction": "moyenne", "motif": "essai de signature", "revue_le": "2027-03-15", "points": S.points_proposes(m), "reponses": [], "conditions": [], **kw}


ex = lambda m, d=S.ATTENDRE, avant=None, le=LE, **kw: S.examiner(m, signer(m, d, **kw), avant, le=le)  # noqa: E731
dit = lambda xs, mot: any(mot in x for x in xs)  # noqa: E731

# Une page prête à signer : tout accepté, aucune objection chiffrée.
PRETE = copy.deepcopy(NV)
PRETE["page"]["a_accepter"], PRETE["page"]["valeur"]["objections"] = 0, []
P = memo(PRETE)


def change(f, base=PRETE, **kw):
    x = copy.deepcopy(base)
    f(x["page"])
    return memo(x, **kw)


# ── [S1] ──
chk(lambda: M["these"] == NV["page"]["debats"]["these"] and [d["question"] for d in M["debats"]] == [d["question"] for d in NV["page"]["debats"]["debats"]] and M["valeur"]["central"] == NV["page"]["valeur"]["central"],
    "[S1] la thèse, les débats et la valeur sont ceux de la page, mot pour mot")
chk(lambda: M["debats"][1]["seul"]["il_faudrait"] == NV["page"]["valeur"]["debats"][1]["il_faudrait"] and M["debats"][2]["seul"]["genre"] == "marge", "[S1] chaque débat porte ce que le cours supposerait de lui seul")
chk(lambda: [(g["ou"], len(g["quoi"])) for g in M["exceptions"]] == [("Hyperscale", 1), ("ACIE", 6)], "[S1] les exceptions d'une même ligne ne font qu'un sujet")
chk(lambda: M["pertes"]["scenarios"][1]["valeur"] == NV["page"]["valeur"]["scenarios"][1]["valeur"] and M["pertes"]["objections"][0]["valeur"], "[S1] ce qui fait perdre porte sa valeur par action")
nue = {"page": {**{k: copy.deepcopy(NV["page"][k]) for k in ("cle", "signe", "monnaie", "annee")}, "ventes": {"colonnes": [], "lignes": []}, "resultat": [], "tous": [], "exceptions": [], "accord": [], "a_accepter": 0,
                "ensemble": None, "valeur": {"possible": False, "pourquoi": "rien d'estimé"}}, "publies": []}
N = memo(nue)
chk(lambda: N["debats"] == [] and S.points_proposes(N) == [] and N["non_examine"] and N["valeur"]["pourquoi"] == "rien d'estimé", "[S1] une société sans débat ni valeur a son mémo, avec ses manques")
chk(lambda: dit(ex(change(lambda p: p["debats"].update(a_jour=False)), S.INVESTIR)["reserves"], "ce qui décide") and dit(memo({**PRETE, "page": {**PRETE["page"], "debats": {**PRETE["page"]["debats"], "a_jour": False, "le": ""}}})["perimes"], "pas encore cherché"), "[S1] un passage fait sur des chiffres d'avant se dit")
chk(lambda: ex(N)["refus"] == [] and dit(ex(N)["reserves"], "pas de valeur : rien d'estimé") and dit(ex(N)["reserves"], "aucun signe") and dit(ex(N, S.INVESTIR)["refus"], "pas de valeur"), "[S1] sans valeur, on attend, on n'investit pas")

# ── [S2] ──
chk(lambda: ex(P, S.INVESTIR)["refus"] == [] and proche(ex(P, S.INVESTIR)["prix_max"], P["valeur"]["central"] * .7), "[S2] tout accepté, cours sous le prix maximal : la signature passe")
chk(lambda: dit(ex(change(lambda p: p.update(a_accepter=1)), S.INVESTIR)["refus"], "1 chiffres n'ont pas"), "[S2] un seul chiffre sans votre accord : on n'investit pas")
chk(lambda: dit(ex(P, S.INVESTIR, le="2027-01-01")["refus"], "8 jours") and ex(P, S.INVESTIR, le="2026-12-31")["refus"] == [], "[S2] un cours de huit jours : on n'investit pas")
chk(lambda: dit(ex(change(lambda p: (p["valeur"].pop("cours"), p["ensemble"].pop("cours"))), S.INVESTIR)["refus"], "aucun cours"), "[S2] sans cours : on n'investit pas")
chk(lambda: dit(ex(change(lambda p: p["valeur"]["cours"].update(valeur=180.)), S.INVESTIR)["refus"], "c'est « attendre »") and ex(change(lambda p: p["valeur"]["cours"].update(valeur=180.)))["refus"] == [],
    "[S2] au-dessus du prix maximal : on attend")
OBJ = change(lambda p: p["valeur"].update(objections=copy.deepcopy(NV["page"]["valeur"]["objections"])))
o = OBJ["pertes"]["objections"][0]
chk(lambda: dit(ex(OBJ, S.INVESTIR)["refus"], "sans réponse") and dit(ex(OBJ, S.INVESTIR, reponses=[{"objection": o["dit"], "reponse": "repoussee", "motif": "non"}])["refus"], "sans réponse"), "[S2] une objection chiffrée demande votre réponse, motivée si vous la repoussez")
chk(lambda: proche(ex(OBJ, reponses=[{"objection": o["dit"], "reponse": "retenue"}])["prix_max"], o["valeur"] * .7)
    and proche(ex(OBJ, reponses=[{"objection": o["dit"], "reponse": "repoussee", "motif": "ses clients dépendent de ses logiciels"}])["prix_max"], OBJ["valeur"]["central"] * .7), "[S2] retenue, elle abaisse le prix maximal ; repoussée, non")
chk(lambda: dit(ex(P, marge_exigee=.1)["refus"], "marge exigée différente de 30 %") and ex(P, marge_exigee=.1, motif_marge="société sans dette et rentable")["refus"] == [] and dit(ex(P, marge_exigee=.95, motif_marge="société sans dette")["refus"], "entre 0 et 90"),
    "[S2] une autre marge exigée se motive")

# ── [S3] ──
chk(lambda: M["empreinte"] == memo(NV)["empreinte"] and len({M["empreinte"], P["empreinte"], change(lambda p: p["valeur"]["cours"].update(valeur=141.84))["empreinte"],
                                                          change(lambda p: p["debats"]["debats"][0].update(signe="Un autre signe."))["empreinte"], memo(PRETE, arret="arrêté")["empreinte"]}) == 5, "[S3] le seul cours, un seul mot : ce n'est plus le même mémo")
chk(lambda: dit(S.examiner(P, signer(P) | {"empreinte": M["empreinte"]}, None, le=LE)["refus"], "a changé"), "[S3] un mémo changé depuis sa lecture ne se signe pas")

# ── [S4] ──
chk(lambda: ex(M)["refus"] == [] and dit(ex(M)["reserves"], "65 chiffres") and dit(ex(M)["reserves"], "sans réponse") and dit(ex(M)["reserves"], "2 faits que"), "[S4] attendre se signe, avec ses réserves écrites")
chk(lambda: dit(ex(memo(NV, arret="carte en échec"))["reserves"], "carte en échec") and dit(ex(R)["reserves"], "au-dessus de toutes les prévisions") and dit(ex(R)["reserves"], "très loin du cours"), "[S4] l'arrêt du dossier, l'année hors norme et les alertes de la valeur sont des réserves")
for quoi, kw, mot in (("sans motif", {"motif": "non"}, "motif"), ("sans conviction", {"conviction": ""}, "conviction"), ("sans revue", {"revue_le": ""}, "revue"), ("revue passée", {"revue_le": LE}, "revue"),
                      ("revue lointaine", {"revue_le": "2028-06-01"}, "revue"), ("revue mal écrite", {"revue_le": "mars"}, "revue")):
    chk(lambda kw=kw, mot=mot: dit(ex(P, **kw)["refus"], mot), f"[S4] refusé : {quoi}")
chk(lambda: dit(ex(P, "acheter")["refus"], "dites votre décision"), "[S4] refusé : une décision hors de la liste")
chk(lambda: ex(P, S.ECARTER, revue_le="", points=[])["refus"] == [], "[S4] écarter se passe de date et de signes")
chk(lambda: dit(ex(P, S.SORTIR)["refus"], "on ne sort que") and dit(ex(P, S.SORTIR, {"decision": S.ATTENDRE})["refus"], "on ne sort que") and ex(P, S.SORTIR, {"decision": S.INVESTIR})["refus"] == [], "[S4] on ne sort que d'une société où l'on a investi")
un = lambda **kw: [{"phrase": "ACIE recule au prochain trimestre", "sorte": S.CHIFFRE, "ligne": ["data center", "acie"], "variable": CA, "periode": "trimestre", "lecture": "niveau", "sens": S.SOUS, "seuil": 5e10, **kw}]  # noqa: E731
chk(lambda: ex(P, points=un())["refus"] == [] and all(dit(ex(P, points=un(**k))["refus"], "signe 1") for k in ({"seuil": None}, {"seuil": True}, {"ligne": ["x", ""]}, {"lecture": "autre"}, {"sens": ""}, {"phrase": "court"}, {"sorte": "x"}, {"attendu_le": "2026-12-01"})),
    "[S4] un signe chiffré a sa ligne, sa lecture, son sens, son seuil et sa date")
chk(lambda: dit(ex(P, points=un() * 6)["refus"], "au plus 5"), "[S4] pas plus de cinq signes")
chk(lambda: dit(ex(P, points=un(lecture="variation_sequentielle", seuil=.2))["reserves"], "déjà vrai") and not dit(ex(P, points=un(lecture="variation_sequentielle", seuil=.1))["reserves"], "déjà vrai")
    and not dit(ex(P)["reserves"], "déjà vrai"), "[S4] un signe déjà donné le jour de la décision se dit ; un montant à dépasser n'en est pas un")


# ── La surveillance ──
async def jouer(m, saisie, *etats, d=None):
    """Décide, puis un passage par état (le jour, l'état) ; rend le dépôt et les constats neufs de chaque passage."""
    d = d or S.DepotMemoire()
    await S.decider(d, "X", m, saisie, auteur="u", le=LE)
    return d, [await S.veiller(d, "X", e, le=j) for j, e in etats]


def etat(m=P, publies=(), **kw):
    return {"cours": {"valeur": 141., "le": "2026-12-25"}, "publies": list(publies), "valeur": m["valeur"].get("central"), "rangs": m["chiffres"]["estimations"], "faits_valides": None,
            "depots": {"registre": "r", "depots": [], "panne": ""}, **kw}


run = asyncio.run
lire = lambda d, le=LE: run(S.lire(d, "X", le=le))  # noqa: E731
par = lambda cs, genre: [c for c in cs if c["genre"] == genre]  # noqa: E731
ferme = lambda m, *es, **kw: run(jouer(m, signer(m, **kw), *es))[1]  # noqa: E731
annuel = lambda ligne, v, var=CA: {"ligne": ligne, "nom": "x", "variable": var, "debut": "2026-01-26", "fin": "2027-01-31", "genre": "exercice", "valeur": v}  # noqa: E731
HY, AC, CV = ["data center", "hyperscale"], ["data center", "acie"], ["#couts", "cout_des_ventes"]
DEJA = {tuple(x): sum(p["valeur"] for p in NV["publies"] if p["ligne"] == x and p["genre"] == "trimestre") for x in (HY, AC)}

# ── [S5] ──
d5, _ = run(jouer(P, signer(P)))
chk(lambda: lire(d5)["etat"] == "en_vigueur" and lire(d5)["decision"]["photo"]["empreinte"] == P["empreinte"] and lire(d5)["decision"]["auteur"] == "u", "[S5] la décision garde la photo entière du mémo signé")


async def deux():
    d = S.DepotMemoire()
    await S.decider(d, "X", P, signer(P), auteur="u", le=LE)
    n = await S.decider(d, "X", P, signer(P, S.ECARTER), auteur="u", le=LE)
    v = await S.lire(d, "X", le=LE)
    try:
        await d.decider("X", 1, {})
        return False
    except S.DecisionRefusee:
        return n == 2 and v["etat"] == "close" and [a["rang"] for a in v["avant"]] == [1] and await S.veiller(d, "X", etat(), le="2027-06-01") == []
chk(lambda: run(deux()), "[S5] la dernière remplace la précédente, une seule fois ; une société écartée ne se surveille plus")
vivant = memo(PRETE)
d5b, _ = run(jouer(vivant, signer(vivant)))
vivant["valeur"]["central"] = 1.
chk(lambda: run(d5b.decisions("X"))[0]["photo"]["valeur"]["central"] == P["valeur"]["central"], "[S5] la photo ne suit pas les chiffres refaits ensuite")

# ── [S6] ── L'exercice de NVIDIA se clôt ; nos estimations n'ont plus cours (valeur None).
perime = {"valeur": None, "rangs": []}
c6 = ferme(P, ("2027-03-02", etat(publies=[annuel(HY, DEJA[tuple(HY)] + 60e9), annuel(AC, DEJA[tuple(AC)] + 40e9)], cours={"valeur": 141., "le": "2027-03-01"}, **perime)))[0]
pub = {c["ligne"][1]: c for c in par(c6, "publie")}
chk(lambda: pub["hyperscale"]["niveau"] == S.DIT and pub["acie"]["niveau"] == S.REVUE and "sous" in pub["acie"]["dit"], "[S6] une année close hors de la fourchette d'un débat demande une revue ; dedans, elle est dite")
chk(lambda: len(par(c6, "valeur")) == 1 and par(c6, "valeur")[0]["niveau"] == S.A_LIRE and "périmées" in par(c6, "valeur")[0]["dit"], "[S6] nos estimations périmées se disent, et la surveillance continue contre la photo")
pts = {c["ligne"][1]: c for c in par(c6, "point")}
chk(lambda: proche(pts["acie"]["observe"], 40e9) and pts["acie"]["fin"] == "2027-01-31" and pts["acie"]["franchi"] and not pts["hyperscale"]["franchi"], "[S6] le dernier trimestre, que personne ne publie, se tire par différence")
t1 = {"ligne": AC, "nom": "x", "variable": CA, "debut": "2027-02-01", "fin": "2027-05-02", "genre": "trimestre", "valeur": 45e9}
c6b = ferme(P, ("2027-06-02", etat(publies=[annuel(AC, DEJA[tuple(AC)] + 54e9), t1])))[0]
t = next(c for c in par(c6b, "publie") if c["fin"] == "2027-05-02")
bas2 = next(x for x in P["lignes"] if x["ligne"] == AC)["annees"]["A2"]["bas"]
chk(lambda: proche(t["bas"], bas2 / 4) and t["niveau"] == S.A_LIRE, "[S6] un trimestre se compare au quart de ce qui reste à faire ; tant que l'année peut se rattraper, il est à lire")
c6c = ferme(P, ("2027-09-02", etat(publies=[{**t1, "debut": "2027-05-03", "fin": "2027-08-01"}])))[0]
chk(lambda: par(c6c, "publie")[0]["bas"] is None and par(c6c, "publie")[0]["niveau"] == S.DIT, "[S6] un trimestre manque avant : aucune comparaison inventée")
chk(lambda: par(ferme(P, (LE, etat(publies=NV["publies"])))[0], "publie") == [] and par(ferme(P, (LE, etat(publies=NV["publies"])))[0], "point") == [], "[S6] ce qui était publié le jour de la décision n'est pas une nouvelle")
edge = ["edge computing", ""]
c6e = ferme(P, ("2027-03-02", etat(publies=[annuel(edge, 1e9)])))[0]
chk(lambda: par(c6e, "publie")[0]["niveau"] == S.A_LIRE, "[S6] hors fourchette sur une ligne qui n'est pas un débat : à lire, pas une revue")

# ── [S7] ──
dans = ferme(P, ("2027-03-02", etat(publies=[annuel(HY, DEJA[tuple(HY)] + 58e9)])), points=[{**S.points_proposes(P)[0], "seuil": 60.1e9}])[0]
chk(lambda: par(dans, "point")[0]["franchi"] and par(dans, "point")[0]["niveau"] == S.A_LIRE, "[S7] un seuil franchi dans notre fourchette : à lire")
chk(lambda: pts["acie"]["niveau"] == S.REVUE and pts["hyperscale"]["niveau"] == S.DIT, "[S7] franchi hors de la fourchette : revue")
cout = ferme(P, ("2027-03-02", etat(publies=[annuel(CV, .31, PART)])))[0]
chk(lambda: par(cout, "point")[0]["niveau"] == S.REVUE and par(cout, "point")[0]["franchi"] and par(ferme(P, ("2027-03-02", etat(publies=[annuel(CV, .29, PART)])))[0], "point")[0]["niveau"] == S.DIT, "[S7] un coût se lit dans l'autre sens")
an = ferme(P, ("2027-03-02", etat(publies=[annuel(HY, DEJA[tuple(HY)] + 58e9)])), points=[{**S.points_proposes(P)[0], "lecture": "sur_un_an", "seuil": .1}])[0]
seq = ferme(P, ("2027-03-02", etat(publies=[annuel(HY, DEJA[tuple(HY)] + 58e9)])), points=[{**S.points_proposes(P)[0], "lecture": "variation_sequentielle", "seuil": 0.}])[0]
chk(lambda: par(an, "point") == [] and proche(par(seq, "point")[0]["mesure"], 58e9 / 60.136e9 - 1), "[S7] sans le trimestre d'il y a un an, la variation est illisible ; celle du trimestre d'avant se lit")

# ── [S8] ──
c8 = ferme(P, ("2027-03-16", etat(cours={"valeur": 141., "le": "2027-03-16"})))[0]
chk(lambda: len(par(c8, "muet")) == 5 and all(c["niveau"] == S.A_LIRE for c in par(c8, "muet")), "[S8] une échéance passée sans rien lire se dit : jamais « rien à signaler »")
chk(lambda: par(ferme(P, ("2027-03-15", etat()))[0], "muet") == [], "[S8] l'échéance n'est pas passée le jour même")
panne = run(jouer(P, signer(P), (LE, etat(depots={"registre": "r", "depots": [], "panne": "réponse 503"}, cours=None))))[0]
chk(lambda: dit(lire(panne)["passage"]["pannes"], "503") and dit(lire(panne)["passage"]["pannes"], "aucun cours"), "[S8] un registre ou un cours muet est une panne dite, pas une absence de nouvelle")
sans = run(jouer(P, signer(P), (LE, etat(depots={"registre": "", "depots": [], "panne": ""}))))[0]
chk(lambda: dit(lire(sans)["passage"]["pannes"], "aucun registre") and lire(run(jouer(P, signer(P), (LE, etat())))[0])["passage"]["pannes"] == [], "[S8] une société qu'aucun registre ne suit le dit")

# ── [S9] ──
c = lambda v, j: (j, etat(cours={"valeur": v, "le": j}))  # noqa: E731
CHER = change(lambda p: p["valeur"]["cours"].update(valeur=200.))
c9 = ferme(CHER, c(200., "2026-12-28"), c(170., "2026-12-29"), c(169., "2026-12-30"), c(190., "2026-12-31"), c(171., "2027-01-04"))
chk(lambda: [[(x["etat"], x["niveau"]) for x in par(n, "prix")] for n in c9] == [[], [("au_prix", S.REVUE)], [], [("entre", S.DIT)], [("au_prix", S.REVUE)]], "[S9] le cours passe sous le prix fixé : une alerte par franchissement, pas une par jour")
BAS = change(lambda p: p["valeur"]["scenarios"][0].update(valeur=120.))
c9b = ferme(BAS, c(141., "2026-12-28"), c(90., "2026-12-29"), c(400., "2026-12-30"), d=S.INVESTIR)
chk(lambda: [[x["etat"] for x in par(n, "prix")] for n in c9b] == [[], ["sous_le_pire"], ["au_dessus_du_haut"]], "[S9] investi : sous le pire scénario ou au-dessus de notre haut, une revue")
ref = ("2027-03-02", etat(publies=[annuel(AC, DEJA[tuple(AC)] + 40e9)]))
chk(lambda: (x := ferme(P, ref, ref))[0] != [] and x[1] == [], "[S9] le même constat ne s'inscrit pas deux fois")

# ── [S10] ──
refait = [{"genre": "ventes", "rang": 999}]
v = P["valeur"]["central"]
chk(lambda: [par(ferme(P, (LE, etat(valeur=v * k, rangs=r)))[0], "valeur")[0]["niveau"] for k, r in ((.89, P["chiffres"]["estimations"]), (.95, refait))] == [S.REVUE, S.A_LIRE]
    and par(ferme(P, (LE, etat(valeur=v * .95)))[0], "valeur") == [], "[S10] notre valeur a bougé d'un dixième : revue ; une estimation refaite sans effet : à lire")
pour, contre = P["debats"][0]["pour"]["rang"], P["debats"][0]["contre"]["rang"]
tous = {f["rang"] for x in P["debats"] for f in (x["pour"], x["contre"]) if f}
c10 = par(ferme(P, (LE, etat(faits_valides=sorted(tous - {pour, contre}))))[0], "raye")
chk(lambda: [x["niveau"] for x in c10] == [S.REVUE, S.A_LIRE] and par(ferme(P, (LE, etat(faits_valides=sorted(tous))))[0], "raye") == [], "[S10] un fait rayé qui appuyait la décision demande une revue")
dep = {"registre": "r", "panne": "", "depots": [{"identifiant": "a-1", "depose_le": "2026-12-28", "formulaire": "Annonce", "adresse": "https://ex.test/a"}]}
chk(lambda: [x["niveau"] for x in par(ferme(P, ("2026-12-28", etat(depots=dep)))[0], "depot")] == [S.A_LIRE], "[S10] un dépôt nouveau est à lire, avec son adresse")
chk(lambda: par(ferme(P, ("2027-03-15", etat()))[0], "revue")[0]["niveau"] == S.REVUE and lire(d5, "2027-03-15")["etat"] == "a_revoir" and lire(d5, "2027-03-14")["etat"] == "en_vigueur", "[S10] la date de revue passée se voit, même si aucun passage n'a tourné")


# ── [S11] ──
async def reponses():
    d, n = await jouer(P, signer(P), ("2026-12-28", etat(depots=dep)))
    rep = lambda **k: S.repondre(d, "X", **{"point": 0, "constat": 0, "reponse": "", "motif": "", "auteur": "u", "le": "2026-12-29", **k})  # noqa: E731
    refus = 0
    k = (await S.lire(d, "X", le=LE))["a_lire"][0]["rang"]
    for x in ({"point": 4, "reponse": "constate", "motif": "non"}, {"point": 9, "reponse": "constate", "motif": "lu dans la presse"}, {"point": 4, "reponse": "peut-être", "motif": "lu dans la presse"}, {"constat": 999, "reponse": "lu"}):
        try:
            await rep(**x)
        except S.DecisionRefusee:
            refus += 1
    await rep(constat=k, reponse="lu")
    a = await S.lire(d, "X", le=LE)
    await rep(point=4, reponse="constate", motif="lu dans les résultats d'un fournisseur")
    b = await S.lire(d, "X", le=LE)
    await rep(point=4, reponse="pas_constate", motif="démenti depuis par le fournisseur")
    e = await S.lire(d, "X", le=LE)
    await S.decider(d, "X", P, signer(P), auteur="u", le="2026-12-30")
    f = await S.lire(d, "X", le="2026-12-30")
    muets = [x["point"] for x in par(await S.veiller(d, "X", etat(), le="2027-03-16"), "muet")]
    return refus, a["a_lire"], a["etat"], b["etat"], b["points"][3]["dernier"]["auteur"], e["etat"], f["etat"], f["revues"], len(muets)
try:
    R11 = run(reponses())
except Exception:  # noqa: BLE001 — un déroulé qui casse est un rouge de chaque assert, pas un contrôle mort
    R11 = [None] * 9
chk(lambda: R11[0] == 4, "[S11] une lecture dit quel signe, et où vous l'avez lu")
chk(lambda: R11[1] == [] and R11[2] == "en_vigueur", "[S11] ce que vous avez lu ne reste pas à lire")
chk(lambda: R11[3] == "a_revoir" and R11[4] == "u" and R11[5] == "a_revoir" and R11[6] == "en_vigueur" and R11[7] == [] and R11[8] == 5, "[S11] un signe que vous constatez demande une revue ; seule une nouvelle décision la solde, et la surveillance repart")

# ── [S13] ── Une activité publiée, deux lignes qui ne le sont pas : Data Center devient l'activité, Hyperscale n'a plus de ventes à elle.
MUET = copy.deepcopy(PRETE)
MUET["page"]["ventes"]["parents"] = [{"ligne": ["data center", ""], "nom": "Data Center", "lignes": [HY, AC], "annees": {i: {z: sum(x["annees"][i][z] for x in MUET["page"]["ventes"]["lignes"] if x["ligne"] in (HY, AC)) for z in ("bas", "central", "haut")} for i in ("A1", "A2", "A3", "A4", "A5")}}]
MUET["publies"] = [p for p in MUET["publies"] if p["ligne"] not in (HY, AC)]
U = memo(MUET)
DC = ["data center", ""]
dc = sum(p["valeur"] for p in MUET["publies"] if p["ligne"] == DC and p["genre"] == "trimestre")
chk(lambda: [p.get("ligne") for p in S.points_proposes(U)].count(DC) == 1 and S.points_proposes(U)[0]["ligne"] == DC and S.points_proposes(U)[0]["nom"] == "Data Center" and ex(U)["refus"] == [], "[S13] une ligne jamais publiée se guette par l'activité publiée qui la contient")
chk(lambda: par(ferme(U, ("2027-03-02", etat(U, publies=[annuel(DC, dc + 80e9)])))[0], "publie")[0]["niveau"] == S.REVUE, "[S13] cette activité close hors de sa fourchette demande une revue")

# ── [S12] ── Déroulé à la main par le sous-agent, avant que ce code existe.
s12 = S.points_proposes(M)
chk(lambda: [round(p["seuil"] / 1e9, 1) for p in s12[:2]] == [56.2, 52.8] and proche(s12[2]["seuil"], .3) and s12[2]["sens"] == S.AU_DESSUS and [p["sorte"] for p in s12] == [S.CHIFFRE] * 3 + [S.DEHORS] * 2, "[S12] NVIDIA : 56,2 et 52,8 Md$, 30 % de coût, deux signes chez des tiers")
chk(lambda: round(ex(M)["prix_max"]) == 176 and round(ex(M, reponses=[{"objection": M["pertes"]["objections"][0]["dit"], "reponse": "retenue"}])["prix_max"], 1) == 142.6 and len(ex(M, S.INVESTIR)["refus"]) == 2, "[S12] NVIDIA : prix maximal 176 $, 142,6 si l'objection est retenue ; investir refusé deux fois")
chk(lambda: round(ex(R)["prix_max"]) == 48 and dit(ex(R, S.INVESTIR)["refus"], "attendre") and [p["sorte"] for p in S.points_proposes(R)[:3]] == [S.DOCUMENT, S.CHIFFRE, S.DOCUMENT] and round(S.points_proposes(R)[1]["seuil"] / 1e6) == 216,
    "[S12] Revolution Medicines : prix maximal 48 $, on attend ; des signes cliniques, et 216 M$ au dernier trimestre")

sys.exit(B.summary())
