"""M11 : la lecture des documents publiés depuis votre décision, et l'alerte Slack (`seance.lecture`, `seance.alerte`, `seance.suivi`). Hors ligne, modèle joué ; rougi par `negatif_seance_lecture.sh`.

  [V1] on cherche les signes que le code ne lit pas dans les comptes, et chaque débat ; rien d'autre
  [V2] une phrase absente du document, ou déjà écrite dans le rapport d'avant, ne passe pas
  [V3] cinq avis, la majorité ; une question, un sens : un seul constat ; ce qui rassure ne dérange pas
  [V4] un modèle muet n'est pas « rien à signaler » : le document reste à lire, se retente, puis vous revient
  [V5] un document lu ne se relit pas et quitte la liste ; ce qu'il apporte y entre ; le plafond du soir arrête
  [V6] une société sans registre : une publication est neuve si elle n'était pas en ligne au premier passage
  [V7] l'alerte : une fois par constat, revue d'abord ; un envoi raté repart ; une panne qui commence se dit
  [V8] le modèle ne rouvre jamais une décision ; débrayée ou société écartée, la lecture ne part pas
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
from app.modules.seance import alerte as A  # noqa: E402
from app.modules.seance import contrat as S  # noqa: E402
from app.modules.seance import lecture as L  # noqa: E402

B, LE, J1, J2, J3, J4 = Bilan(), "2026-12-25", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"
run = asyncio.run


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


NV = json.loads((Path(__file__).parent / "fixtures" / "seance_nvda.json").read_text(encoding="utf-8"))
M = S.memo(NV["page"], raison_sociale="NVIDIA CORP", publies_=NV["publies"])
SAISIE = {"empreinte": M["empreinte"], "decision": S.ATTENDRE, "conviction": "moyenne", "motif": "essai de lecture", "revue_le": "2027-03-15", "points": S.points_proposes(M), "reponses": [], "conditions": []}
# Copiées du rapport trimestriel de NVIDIA du 2026-12-09.
NEUVE = "Our neocloud partners have experienced, and may continue to experience, delays or changes in planned capital raising."
MEME = "Neoclouds in particular have experienced challenges securing land and power."
VIEILLE = "We have previously experienced and may continue to experience extended lead times of more than 12 months."
BONNE = "Our supply commitments increased from $279 billion last quarter to $390 billion."
DOC = [{"partie": "10-Q", "lignes": ["Table of contents", NEUVE, MEME, VIEILLE, BONNE, "Signatures"]}]


def modele(releves, verdict="donne", muet=(), avis=None):
    """Un modèle joué : `releves` {question: phrases} ; `verdict` par phrase ; `muet` : « releve » ou « avis » ne rendent rien ; `avis` : la suite des verdicts, un par appel."""
    vus = []

    async def appel(consigne, message, temperature):
        vus.append((consigne[:30], message))
        if "PARTIE DU DOCUMENT" in message:
            return (None if "releve" in muet else {"releves": [{"question": q, "phrase": p} for q, ps in releves.items() for p in ps]}), 0.001
        if "avis" in muet:
            return None, 0.001
        n = sum("PHRASES PUBLIÉES" in m for _, m in vus) - 1
        v = avis[n % len(avis)] if avis else verdict
        return {"phrases": [{"id": x.split(" :")[0], "verdict": v(x) if callable(v) else v, "en_clair": "ce que cela change"} for x in message.split("PHRASES PUBLIÉES\n")[1].splitlines()]}, 0.001
    appel.vus = vus
    return appel


def depot(i, **kw): return {"identifiant": i, "depose_le": "2026-12-27", "formulaire": "10-Q", "genre": "comptes_intermediaires", "adresse": f"https://ex.test/{i}", **kw}
def etat(*ds, **kw): return {"cours": {"valeur": 141., "le": J1}, "publies": [], "depots": {"registre": "r", "depots": list(ds), "panne": "", **kw}}


async def monde(*ds, saisie=SAISIE, e=None, le=J1):
    d = S.DepotMemoire()
    await S.decider(d, "X", M, saisie, auteur="u", le=LE)
    await S.veiller(d, "X", e or etat(*ds), le=le)
    return d


async def lit(d, appel, *, le=J1, doc=DOC, panne="", avant=(), ref=None):
    async def ouvrir(x): return (doc, "") if not panne else ([], panne)
    async def precedent(x):
        if isinstance(avant, Exception):
            raise avant
        return avant
    vrai = S.referentiel
    if ref:
        S.referentiel = lambda: {**vrai(), "lecture": {**vrai()["lecture"], **ref}}
    try:
        return await S.lire_les_documents(d, "X", ouvrir=ouvrir, avant=precedent, appel=appel, raison_sociale="NVIDIA CORP", le=le)
    finally:
        S.referentiel = vrai


par = lambda cs, g: [c for c in cs if c["genre"] == g]  # noqa: E731
vue = lambda d, le=J1: run(S.lire(d, "X", le=le))  # noqa: E731
QS = L.questions(run(run(monde()).decisions("X"))[0])
S_ = next(i for i in QS if i.startswith("S"))

# ── [V1] ──
chk(lambda: {q["rang"] for q in QS.values() if q["genre"] == "signe"} == {p["rang"] for p in S.points_proposes(M) and run(run(monde()).decisions("X"))[0]["points"] if p["sorte"] != S.CHIFFRE}
    and sum(q["genre"] == "debat" for q in QS.values()) == len(M["debats"]), "[V1] les signes non chiffrés et les débats, pas les signes que le code lit")
chk(lambda: any("Ce que nous savions déjà" in q["dit"] and "Ce que nous supposons" in q["dit"] for q in QS.values()), "[V1] un débat dit ce que nous supposons et ce que nous savions déjà")

# ── [V2] ──
d2 = run(monde(depot("a")))
c2 = run(lit(d2, modele({S_: [NEUVE, "Neoclouds went bankrupt in December.", VIEILLE]}), avant=["x", VIEILLE.replace("12 months", "12  months"), "y"]))
lec = par(c2, "lecture")[0]
chk(lambda: [c["phrase"] for c in par(c2, "lu_dans")] == [NEUVE] and lec["ecartees"] == 2, "[V2] une phrase que le document ne porte pas mot pour mot est écartée, à chaque lecture")
chk(lambda: lec["deja_ecrites"] == 1, "[V2] une phrase recopiée du rapport précédent n'est pas une nouvelle")
chk(lambda: par(run(lit(run(monde(depot("a"))), modele({S_: [NEUVE]}), avant=RuntimeError("registre muet"))), "lecture") == [], "[V2] sans le rapport précédent, on ne conclut pas : on relira")

# ── [V3] ──
v3 = lambda **kw: par(run(lit(run(monde(depot("a"))), modele({S_: [NEUVE]}, **kw))), "lu_dans")  # noqa: E731
chk(lambda: v3(avis=["donne", "contraire", "donne", "contraire", "sans_effet"]) == [] and v3(avis=["donne", "sans_effet", "donne", "sans_effet", "donne"])[0]["voix"] == 3, "[V3] trois avis sur cinq, pas deux")
deux = par(run(lit(run(monde(depot("a"))), modele({S_: [NEUVE, MEME]}))), "lu_dans")
chk(lambda: len(deux) == 1 and deux[0]["autres"] == [MEME], "[V3] deux phrases sur le même signe font un seul constat")
chk(lambda: v3(verdict="contraire")[0]["niveau"] == S.DIT and v3()[0]["niveau"] == S.A_LIRE and "à confirmer par vous" in v3()[0]["dit"], "[V3] ce qui rassure s'inscrit, ce qui alerte est à lire")
chk(lambda: v3(verdict="contre") == [], "[V3] un verdict hors de la liste de sa question ne compte pas")

# ── [V4] ──
for muet in (("releve",), ("avis",)):
    chk(lambda muet=muet: (cs := run(lit(run(monde(depot("a"))), modele({S_: [NEUVE]}, muet=muet)))) and par(cs, "lecture") == [] and par(cs, "lecture_manquee")[0]["usd"] > 0, f"[V4] {muet[0]} sans réponse : le document n'est pas tenu pour lu, la dépense est inscrite")


async def tenace():
    d, n = await monde(depot("a")), []
    for j in (J1, J2, J3, J4):
        n.append(len(await lit(d, modele({}), le=j, panne="injoignable")))
    return n, [c["genre"] for c in (await S.lire(d, "X", le=J4))["a_lire"]]
chk(lambda: run(tenace()) == ([1, 1, 1, 0], ["depot"]), "[V4] trois essais, puis le document vous revient")

# ── [V5] ──
chk(lambda: [c["genre"] for c in vue(d2)["a_lire"]] == ["lu_dans"] and len(vue(d2)["lectures"]) == 1, "[V5] le document lu quitte la liste, ce qu'il apporte y entre")
encore = modele({S_: [NEUVE]})
chk(lambda: run(lit(d2, encore, le=J2)) == [] and encore.vus == [], "[V5] lu une fois, il ne se paie pas deux fois")
plafond = modele({S_: [NEUVE]})
chk(lambda: len(par(run(lit(run(monde(depot("a"), depot("b"), depot("c"))), plafond, ref={"plafond_usd": 0.01})), "lecture")) == 2, "[V5] le plafond du soir arrête avant d'ouvrir un document de plus ; le reste attend")
long = [{"partie": "10-Q", "lignes": ["x" * 90] * 5 + [NEUVE]}]
morceaux = modele({S_: [NEUVE]})
chk(lambda: par(run(lit(run(monde(depot("a"))), morceaux, doc=long, ref={"caracteres_par_partie": 200})), "lecture")[0]["parties"] == 4 and sum(NEUVE in m for _, m in morceaux.vus if "PARTIE DU" in m) == 2, "[V5] un long document se lit jusqu'au bout, en morceaux")


# ── [V6] ──
def pub(*xs, panne=""): return etat(registre="", publications=[{"identifiant": f"https://ex.test/{x}", "adresse": f"https://ex.test/{x}", "titre": ""} for x in xs], panne=panne)


async def site(premier, second):
    d = await monde(e=premier)
    return par(await S.veiller(d, "X", second, le=J2), "depot"), par(await d.constats(1), "passage")
s1, passages = run(site(pub("release-q3"), pub("release-q3", "release-fy")))
chk(lambda: [c["adresse"] for c in s1] == ["https://ex.test/release-fy"] and "release-fy" in s1[0]["dit"], "[V6] seule la publication apparue depuis est neuve")
chk(lambda: not any("aucun registre" in p for x in passages for p in x["pannes"]), "[V6] une société suivie par son site n'est pas dite « non surveillée »")
chk(lambda: run(site(pub(panne="page en panne"), pub("a", "b")))[0] == [], "[V6] une page en panne le premier soir ne fait pas tout paraître neuf le lendemain")


# ── [V7] ──
async def alerter(d, poste=True, le=J1):
    envoyes = []

    async def poster(t):
        envoyes.append(t)
        return poste
    return await S.prevenir(d, "X", poster, raison_sociale="NVIDIA <CORP>", adresse="https://ex.test/memo", le=le), envoyes


async def soirs():
    d = await monde(depot("a"))
    await lit(d, modele({S_: [NEUVE]}))
    rate = await alerter(d, poste=False)
    bon, encore_ = await alerter(d), await alerter(d)
    await S.veiller(d, "X", etat(depot("a")) | {"cours": {"valeur": 141., "le": "2027-03-16"}}, le="2027-03-16")
    return rate, bon, encore_, await alerter(d, le="2027-03-16")
rate, bon, encore_, lendemain = run(soirs())
chk(lambda: rate[0] == 0 and len(rate[1]) == 1 and bon[0] == 1, "[V7] un envoi raté repart")
chk(lambda: encore_ == (0, []), "[V7] rien ne se dit deux fois")
chk(lambda: NEUVE in bon[1][0] and "déposé le" not in bon[1][0], "[V7] le message porte la phrase citée, pas la liste des documents déjà lus")
chk(lambda: "&lt;CORP&gt;" in bon[1][0], "[V7] un texte venu d'ailleurs ne commande rien à la messagerie")
chk(lambda: lendemain[0] > 0 and "décision à revoir" in lendemain[1][0] and "*Revue*" in lendemain[1][0].splitlines()[2] and NEUVE not in lendemain[1][0], "[V7] la date de revue passe : décision à revoir, en tête, sans redire le reste")


async def panne_():
    d = await monde(e=etat(panne="registre injoignable"))
    a = await alerter(d)
    await S.veiller(d, "X", etat(panne="registre injoignable"), le=J2)
    return a, await alerter(d, le=J2)
p1, p2 = run(panne_())
chk(lambda: p1[0] == 0 and "registre injoignable" in p1[1][0] and p2 == (0, []), "[V7] une panne qui commence se dit, une fois")
ordre = [{"rang": 1, "cle": "a", "genre": "valeur", "niveau": S.A_LIRE}, {"rang": 2, "cle": "b", "genre": "prix", "niveau": S.REVUE}, {"rang": 3, "cle": "c", "genre": "point", "niveau": S.DIT}]
chk(lambda: [c["rang"] for c in A.a_envoyer(ordre)] == [2, 1], "[V7] la revue d'abord ; ce qui est seulement dit ne s'envoie pas")

# ── [V8] ──
chk(lambda: vue(d2)["etat"] == "en_vigueur" and not any(c["niveau"] == S.REVUE for c in c2), "[V8] un signe relevé par le modèle ne rouvre pas la décision : votre confirmation, si")
coupe = modele({S_: [NEUVE]})
chk(lambda: run(lit(run(monde(depot("a"))), coupe, ref={"actif": False})) == [] and coupe.vus == [] and len(vue(run(monde(depot("a"))))["a_lire"]) == 1, "[V8] débrayée, les documents vous restent à lire")
ecartee = copy.deepcopy(SAISIE) | {"decision": S.ECARTER, "points": []}


async def apres():
    d = await monde(depot("a"))
    await S.decider(d, "X", M, ecartee, auteur="u", le=J1)
    await d.constater(2, "depot:z", {"genre": "depot", "niveau": S.A_LIRE, "dit": "déposé", "adresse": "", "depose_le": J1, "depot": depot("z"), "le": J1})
    m = modele({S_: [NEUVE]})
    return await lit(d, m), m.vus, await alerter(d)
chk(lambda: run(apres()) == ([], [], (0, [])), "[V8] une société écartée ne se lit plus et n'alerte plus")
sys.exit(B.summary())
