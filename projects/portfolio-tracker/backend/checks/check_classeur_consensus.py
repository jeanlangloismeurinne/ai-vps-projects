"""M7 lot 7 — le consensus des analystes dans le classeur (arbitrage du 2026-12-21 ; `roadmap/V3/M7-modele-entreprise.md`
§8). Hors ligne : aucune base, aucun réseau, aucune dépense ; `negatif_classeur_consensus.sh` prouve que chaque section
vire au rouge.

  [K1] NVDA réel (fixtures) + le consensus relevé le 2026-12-21 : les deux années du repère reçoivent « prévu par un
       tiers », bas / central / haut = plus basse / moyenne / plus haute, avec sa pièce (document, adresse, nombre
       d'analystes, jour du relevé) et une formule qui les dit
  [K2] sans consensus, ou avec une indisponibilité nommée par M2 : case vide qui DIT pourquoi (jamais muette)
  [K3] un document d'un adaptateur que le référentiel ne sait pas lire (un article, 7b) : vide, « chiffre à relever »
  [K4] une année reçoit l'exercice dont la clôture est proche de la sienne (≤ l'écart du référentiel), jamais un
       exercice voisin ; aucun proche : vide, la date nommée
  [K5] dans le doute, rien : une entrée à la fourchette inversée, un champ absent, un nombre non fini sont écartés ;
       un document illisible : vide, dit
  [K6] la clé : le document du consensus y entre (un autre consensus = un autre classeur) ; sans consensus, la clé
       d'avant le lot 7 est inchangée ; la clé du classeur établi = la clé à venir
  [K7] le contrat refuse une prévision d'un tiers à la fourchette inversée ou sans pièce ; il accepte la bien formée
  [K8] au dossier : le consensus lu dans la collecte (document admis) ; non admis, indisponible, pas encore collecté :
       le manque nommé
  [K9] le pas du consensus : demande à la collecte, puis « fait » quand le document est rangé, « indisponible » (réserve
       nommée) quand rien n'a répondu ; aucune dépense ; il ne dépend que de la collecte

Le consensus simulé copie la réponse RÉELLE de l'agrégateur pour NVDA, relevée le 2026-12-21.
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.classeur import coeur as KC  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
JOUR = "2026-12-21"
GENRE = "consensus_des_analystes"
REPERE = ("#societe", "reperes")
ADRESSE = "https://financialmodelingprep.com/stable/analyst-estimates?symbol=NVDA&period=annual&limit=10"
# La réponse réelle (NVDA, 2026-12-21), réduite aux exercices utiles et aux champs lus + deux autres.
REEL = [
    {"symbol": "NVDA", "date": "2029-01-25", "revenueLow": 486399066316, "revenueHigh": 1191807270000,
     "revenueAvg": 929186000000, "epsAvg": 21.78988, "numAnalystsRevenue": 42, "numAnalystsEps": 30},
    {"symbol": "NVDA", "date": "2028-01-25", "revenueLow": 661469604588, "revenueHigh": 769579839798,
     "revenueAvg": 727201700000, "epsAvg": 16.43396, "numAnalystsRevenue": 44, "numAnalystsEps": 30},
    {"symbol": "NVDA", "date": "2027-01-25", "revenueLow": 406888000000, "revenueHigh": 433285000000,
     "revenueAvg": 423628355000, "epsAvg": 9.63789, "numAnalystsRevenue": 43, "numAnalystsEps": 30},
    {"symbol": "NVDA", "date": "2026-01-25", "revenueLow": 210600000000, "revenueHigh": 215300000000,
     "revenueAvg": 213700000000, "epsAvg": 4.69388, "numAnalystsRevenue": 34, "numAnalystsEps": 30},
]

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def lu(donnees, *, adaptateur="agregateur", empreinte="c" * 64) -> K.ConsensusLu:
    contenu = donnees if isinstance(donnees, bytes) else json.dumps(donnees).encode()
    return K.ConsensusLu(adaptateur=adaptateur, adresse=ADRESSE, empreinte=empreinte, collecte_le=JOUR,
                         mention="consensus compilé par Financial Modeling Prep, non daté par lui", contenu=contenu)


cj = json.loads((FIXTURES / "carte_NVDA.json").read_text(encoding="utf-8"))
kj = json.loads((FIXTURES / "comptes_NVDA_actions.json").read_text(encoding="utf-8"))
CARTE = KS.depuis_dict(m6.Carte, cj["carte"], tolerant=True)
COMPTES = CS.depuis_dict(kj["comptes"])


def etablir(consensus=None):
    try:
        return K.etablir(CARTE, (), COMPTES, consensus=consensus)
    except Exception as exc:  # noqa: BLE001
        print(f"  (exception : {exc!r})")
        return None


def cases(k):
    return [] if k is None else sorted((c for c in k.cases if c.ligne == REPERE and c.variable == GENRE),
                                       key=lambda c: c.colonne)


def fin(k, col):
    return next((c.fin for c in k.colonnes if c.id == col), "") if k is not None else ""


# ── [K1] ───────────────────────────────────────────────────────────────────────────────────────────
k = etablir(lu(REEL))
cs = cases(k)
check([c.colonne for c in cs] == ["A1", "A2"], "[K1] NVDA : deux années de repère", str([c.colonne for c in cs]))
a1 = cs[0] if cs else None
a2 = cs[1] if len(cs) > 1 else None
check(a1 is not None and a1.origine == K.PREVU_PAR_UN_TIERS and (a1.bas, a1.central, a1.haut)
      == (406888000000.0, 423628355000.0, 433285000000.0) and fin(k, "A1") == "2027-01-25",
      "[K1] NVDA année 1 (clôture 2027-01-25) : 406,9 / 423,6 / 433,3 Md$", str(a1))
check(a2 is not None and a2.origine == K.PREVU_PAR_UN_TIERS and a2.central == 727201700000.0
      and a2.bas == 661469604588.0 and a2.haut == 769579839798.0, "[K1] NVDA année 2 : 661,5 / 727,2 / 769,6 Md$", str(a2))
p = a1.pieces[0] if a1 is not None and a1.pieces else {}
check(p.get("document") == "c" * 64 and p.get("adresse") == ADRESSE and p.get("analystes") == 43
      and p.get("releve_le") == JOUR and p.get("exercice_clos_le") == "2027-01-25",
      "[K1] la pièce : document, adresse, 43 analystes, jour du relevé, exercice", str(p))
check(a1 is not None and "43 analyste" in a1.formule and JOUR in a1.formule and "plus basse" in a1.formule,
      "[K1] la formule dit le nombre d'analystes, la fourchette et le jour", a1.formule if a1 else "")
check(k is not None and not KC.defauts(k), "[K1] le classeur avec consensus est conforme au contrat",
      str(KC.defauts(k)) if k else "")

# ── [K2] ───────────────────────────────────────────────────────────────────────────────────────────
for quoi, entree, attendu in (("sans consensus", None, "pas encore collecté"),
                              ("hors de l'offre gratuite", K.ConsensusLu(manque="hors_offre — RVMD hors de l'offre"),
                               "hors_offre")):
    cs = cases(etablir(entree))
    check(len(cs) == 2 and all(c.origine == K.VIDE and attendu in c.formule and c.central is None for c in cs),
          f"[K2] {quoi} : vide, la raison dite", str(cs[:1]))

# ── [K3] ───────────────────────────────────────────────────────────────────────────────────────────
cs = cases(etablir(lu(b"<html>article</html>", adaptateur="web")))
check(len(cs) == 2 and all(c.origine == K.VIDE and "chiffre à relever" in c.formule for c in cs),
      "[K3] un article (adaptateur non lu par le code) : vide, « chiffre à relever »", str(cs[:1]))

# ── [K4] ───────────────────────────────────────────────────────────────────────────────────────────
decale = [dict(e, date=e["date"].replace("-01-25", "-04-30")) for e in REEL]   # 95 jours : au-delà de l'écart
cs = cases(etablir(lu(decale)))
check(len(cs) == 2 and all(c.origine == K.VIDE and "2027-01-25" in cs[0].formule for c in cs),
      "[K4] aucun exercice proche : vide, la date de clôture nommée", str(cs[:1]))
proche = [dict(e, date=e["date"].replace("-01-25", "-01-31")) for e in REEL]   # 6 jours : le même exercice
cs = cases(etablir(lu(proche)))
check(len(cs) == 2 and cs[0].origine == K.PREVU_PAR_UN_TIERS and cs[0].central == 423628355000.0,
      "[K4] une clôture à quelques jours près : le même exercice", str(cs[:1]))
seul_a2 = [e for e in REEL if e["date"] != "2027-01-25"]
cs = cases(etablir(lu(seul_a2)))
check(len(cs) == 2 and cs[0].origine == K.VIDE and cs[1].central == 727201700000.0,
      "[K4] l'exercice de l'année 1 absent : jamais l'exercice voisin à sa place", str(cs[:1]))

# ── [K5] ───────────────────────────────────────────────────────────────────────────────────────────
abime = [dict(REEL[2], revenueLow=500e9), dict(REEL[1], revenueAvg=None)] + REEL[:1]
cs = cases(etablir(lu(abime)))
check(len(cs) == 2 and all(c.origine == K.VIDE for c in cs),
      "[K5] fourchette inversée ou moyenne absente : l'entrée est écartée", str(cs[:1]))
cs = cases(etablir(lu(b"{pas du json")))
check(len(cs) == 2 and all(c.origine == K.VIDE and "illisible" in c.formule for c in cs),
      "[K5] document illisible : vide, dit", str(cs[:1]))

# ── [K6] ───────────────────────────────────────────────────────────────────────────────────────────
c0 = K.cle(CARTE, (), COMPTES)
c1 = K.cle(CARTE, (), COMPTES, consensus=lu(REEL))
c2 = K.cle(CARTE, (), COMPTES, consensus=lu(REEL, empreinte="d" * 64))
check(len({c0, c1, c2}) == 3, "[K6] le document du consensus entre dans la clé (un autre consensus, un autre classeur)")
ref = K.referentiel()
ancienne = KC.cle(KC.empreinte_de_la_carte(CARTE, ()), KC.empreinte_des_comptes(COMPTES), "", str(ref["version"]),
                  K.VERSION_CONTRAT)
import hashlib  # noqa: E402
attendue = hashlib.sha256(json.dumps([K.VERSION_CONTRAT, str(ref["version"]), KC.empreinte_de_la_carte(CARTE, ()),
                                      KC.empreinte_des_comptes(COMPTES), ""], ensure_ascii=False).encode()).hexdigest()
check(c0 == ancienne == attendue, "[K6] sans consensus : la clé d'avant le lot 7, inchangée")
c3 = K.cle(CARTE, (), COMPTES, consensus=K.ConsensusLu(manque="hors_offre — RVMD hors de l'offre (statut 402)"))
c4 = K.cle(CARTE, (), COMPTES, consensus=K.ConsensusLu(manque="pas encore collecté"))
check(c3 not in (c0, c1) and c4 == c0,
      "[K6] une réponse sans document (hors offre) refait le classeur établi avant elle ; pas encore collecté : la clé d'avant")
check(k is not None and KC.cle_du(k) == c1 and k.consensus == "c" * 64,
      "[K6] la clé du classeur établi est la clé à venir (le consensus porté par le classeur)")

# ── [K7] ───────────────────────────────────────────────────────────────────────────────────────────
i = None if k is None else next((j for j, c in enumerate(k.cases) if c.origine == K.PREVU_PAR_UN_TIERS), None)
if i is not None:
    muer = lambda **ch: dataclasses.replace(k, cases=k.cases[:i] + (dataclasses.replace(k.cases[i], **ch),)  # noqa: E731
                                            + k.cases[i + 1:])
    check(any("fourchette" in d or "ordonnées" in d for d in KC.defauts(muer(bas=1e15))),
          "[K7] une prévision d'un tiers à la fourchette inversée est refusée")
    check(any("sans pièce" in d for d in KC.defauts(muer(pieces=()))), "[K7] une prévision d'un tiers sans pièce est refusée")
else:
    check(False, "[K7] une prévision d'un tiers à la fourchette inversée est refusée")
    check(False, "[K7] une prévision d'un tiers sans pièce est refusée")


# ── [K8] et [K9] : la collecte simulée ─────────────────────────────────────────────────────────────

class Transport:
    def __init__(self, pages):
        self.pages = pages

    async def lire(self, a):
        return self.pages.get(a.split("&apikey=")[0], AD.Lu(404))


class Outils:
    def __init__(self, transport):
        self.transport, self.moteur, self.adaptateurs = transport, None, AD.tous(clef_agregateur="clef")


async def monde(statut=200, admettre=True):
    ed, rd = E.DepotMemoire(), R.DepotMemoire()
    await E.etablir_fiche(ed, "NVDA", raison_sociale="NVIDIA CORP", auteur=E.UTILISATEUR, motif="contrôle", le=JOUR,
                          cotations=[("NASDAQ", "NVDA")])
    if admettre:
        await E.admettre_source(ed, source="financialmodelingprep.com", portee=E.PORTEE_GENERALE,
                                natures=["interpretation"], niveau="B", auteur=E.UTILISATEUR,
                                motif="agrégateur du consensus choisi par l'utilisateur", le=JOUR)
    page = AD.Lu(200, json.dumps(REEL).encode(), "application/json") if statut == 200 else AD.Lu(statut, b"Premium")
    return ed, rd, Outils(Transport({ADRESSE: page}))


async def jouer_le_pas(ed, rd, outils):
    """Le pas exécuté (demande lancée), la collecte faite, puis le pas suivi."""
    pas = K.pas_consensus("consensus", "NVDA", await R.vue_travaux(rd, "NVDA"), envoi := R.Envoi(),
                          apres=("collecte",))
    r1 = pas.executer(CD.Contexte("NVDA"))
    await R.ranger_envoi(rd, envoi)
    await R.traiter_les_travaux(depot=rd, emetteurs_depot=ed, outils=outils, le=JOUR, emetteur="NVDA")
    pas2 = K.pas_consensus("consensus", "NVDA", await R.vue_travaux(rd, "NVDA"), R.Envoi(), apres=("collecte",))
    return pas, r1, envoi, pas2.suivre(CD.Contexte("NVDA"))


def run(coro):
    try:
        return asyncio.run(coro)
    except Exception as exc:  # noqa: BLE001
        print(f"  (scénario planté : {type(exc).__name__}: {exc})")
        return None


async def k8():
    out = {}
    ed, rd, o = await monde()
    out["vide"] = await K.consensus_du_recueil(rd, "NVDA")
    await R.collecter(R.Demande(GENRE, "NVDA"), depot=rd, emetteurs_depot=ed, outils=o, le=JOUR)
    out["admis"] = await K.consensus_du_recueil(rd, "NVDA")
    ed, rd, o = await monde(admettre=False)
    await R.collecter(R.Demande(GENRE, "NVDA"), depot=rd, emetteurs_depot=ed, outils=o, le=JOUR)
    out["non_admis"] = await K.consensus_du_recueil(rd, "NVDA")
    ed, rd, o = await monde(statut=402)
    await R.collecter(R.Demande(GENRE, "NVDA"), depot=rd, emetteurs_depot=ed, outils=o, le=JOUR)
    out["hors_offre"] = await K.consensus_du_recueil(rd, "NVDA")
    return out


o = run(k8()) or {}
v = o.get("admis")
check(v is not None and v.adaptateur == "agregateur" and v.adresse == ADRESSE and json.loads(v.contenu) == REEL
      and len(v.empreinte) == 64 and v.collecte_le == JOUR and not v.manque,
      "[K8] le consensus admis, lu dans la collecte (document, adresse, jour)", str(v)[:200])
check(o.get("vide") is not None and o["vide"].manque == "pas encore collecté" and not o["vide"].empreinte,
      "[K8] pas encore collecté : dit")
check(o.get("non_admis") is not None and "non admise" in o["non_admis"].manque and not o["non_admis"].empreinte,
      "[K8] source non admise : pas lue, dit")
check(o.get("hors_offre") is not None and o["hors_offre"].manque.startswith("hors_offre")
      and not o["hors_offre"].empreinte, "[K8] hors de l'offre : la raison de la collecte reprise")
kk = etablir(v) if v is not None else None
check(cases(kk) and cases(kk)[0].central == 423628355000.0, "[K8] de la collecte au classeur : l'année 1 lue")


async def k9():
    ed, rd, o = await monde()
    ok = await jouer_le_pas(ed, rd, o)
    ed, rd, o = await monde(statut=402)
    ko = await jouer_le_pas(ed, rd, o)
    return ok, ko


r = run(k9())
(pas, r1, envoi, r2), (_, _, _, r3) = r if r else ((None,) * 4, (None,) * 4)
check(pas is not None and pas.apres == ("collecte",) and pas.module == K.NOM_DU_MODULE,
      "[K9] le pas ne dépend que de la collecte")
check(r1 is not None and r1.issue == CD.EN_COURS and [d.genre for d in envoi.a_lancer] == [GENRE],
      "[K9] exécuté : le consensus demandé à la collecte", str(r1))
check(r2 is not None and r2.issue == CD.FAIT, "[K9] le document rangé : le pas est fait", str(r2))
check(r3 is not None and r3.issue == CD.INDISPONIBLE and "hors_offre" in r3.motif,
      "[K9] rien n'a répondu : indisponible, la raison nommée (réserve, pas un arrêt)", str(r3))
check(all(x is not None and x.depense.total_usd == 0 for x in (r1, r2, r3)), "[K9] aucune dépense")



# ── Au parcours et au passage (module `etude`) ─────────────────────────────────────────────────────
from types import SimpleNamespace  # noqa: E402

from app.modules.connaissance import contrat as KN  # noqa: E402
from app.modules.etude import coeur as ET  # noqa: E402

try:
    tous = ET.parcours("NVDA", fiche=None, demandes=[R.Demande("derniers_comptes_annuels", "NVDA")], vue_recueil=R.VueTravaux({}), vue_lecture=KN.VueLecture(),
                       envoi=R.Envoi())
except Exception as exc:  # noqa: BLE001
    print(f"  (exception : {exc!r})")
    tous = []
pc = [x for x in tous if x.nom == ET.referentiel()["pas"].get("consensus")]
check(len(pc) == 1 and pc[0].apres == (ET.referentiel()["pas"]["collecte"],),
      "[K9] au parcours : le pas du consensus après la collecte", str([x.nom for x in tous]))


async def passage():
    ed, rd, o = await monde()
    await R.collecter(R.Demande(GENRE, "NVDA"), depot=rd, emetteurs_depot=ed, outils=o, le=JOUR)
    return await ET._entrees_du_classeur(SimpleNamespace(emetteurs=ed, recueil=rd), "NVDA")


e = run(passage()) or {}
c = e.get("consensus")
check(c is not None and c.adresse == ADRESSE and c.empreinte, "[K8] au passage : le consensus de la collecte donné au classeur")

sys.exit(b.summary())
