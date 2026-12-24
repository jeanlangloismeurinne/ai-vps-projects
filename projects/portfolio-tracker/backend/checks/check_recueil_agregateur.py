"""M2 — l'agrégateur de données de marché et le genre « consensus des analystes » (M7 lot 7, arbitrage du 2026-12-21 :
l'agrégateur gratuit d'abord, la presse ensuite, jamais une offre payante ; `roadmap/V3/M7-modele-entreprise.md` §8).
Sociétés FICTIVES, aucun réseau, aucune base, aucune dépense ; `negatif_recueil_agregateur.sh` prouve que chaque
section vire au rouge.

  [G1] le genre est au référentiel (interprétation, le plus récent) ; l'agrégateur ne sait que lui ; sa famille vient
       après le site et avant le web ; la clef vient de l'appelant (`outils_reels`)
  [G2] couverte : la réponse du fournisseur rangée BRUTE, avec sa provenance (partie, date des faits = jour de la
       collecte, mention « non daté par lui ») ; la clef sert à lire mais ne s'écrit NULLE PART dans ce qui est rangé
  [G3] hors de l'offre gratuite (402) : raison « hors_offre » nommée, rien de rangé, la clef absente du motif
  [G4] dans le doute, indisponible : liste vide = rien publié ; erreur rendue en 200 (un objet) = illisible ;
       clef refusée = injoignable
  [G5] le symbole vient de la fiche : sans clef, non cotée, place inconnue → non applicable, nommé ; parmi les
       places connues, la cotation qui porte le nom du dossier (RVMD, pas RVMDW), à défaut la première de la fiche
  [G6] le courrier d'un dossier terminé consulte les familles sans dépense : l'agrégateur oui, ni le site ni le web
  [G7] ce que M1 dit de l'adresse : le fournisseur admis pour l'interprétation → admis ; sinon marqué non admis et
       noté à évaluer
  [G8] le courrier relève de nouveau le consensus (genre au courrier) : les analystes révisent après chaque publication

La réponse simulée copie la FORME de la réponse réelle (champs relevés le 2026-12-21 sur NVDA).
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil import coeur as RC  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402
from app.modules.recueil.adaptateurs import agregateur as AG  # noqa: E402

JOUR = "2026-12-21"
CLEF = "clef-secrete-de-controle"
GENRE = "consensus_des_analystes"
REF = json.loads((BACKEND / "app/modules/recueil/adaptateurs/agregateur.json").read_text(encoding="utf-8"))
MODELE = REF["genres"][GENRE]["adresse"]


def adresse(sym: str) -> str:
    return MODELE.format(symbole=sym, nombre=REF["genres"][GENRE]["nombre"])


def avec_clef(sym: str) -> str:
    return f"{adresse(sym)}&{REF['parametre_de_la_clef']}={CLEF}"


ESTIMATIONS = [   # forme réelle (NVDA, 2026-12-21), chiffres inventés
    {"symbol": "FICT", "date": "2028-01-31", "revenueLow": 90e9, "revenueHigh": 130e9, "revenueAvg": 110e9,
     "ebitdaLow": 1, "ebitdaHigh": 2, "ebitdaAvg": 1.5, "ebitLow": 1, "ebitHigh": 2, "ebitAvg": 1.5,
     "netIncomeLow": 1, "netIncomeHigh": 2, "netIncomeAvg": 1.5, "sgaExpenseLow": 1, "sgaExpenseHigh": 2,
     "sgaExpenseAvg": 1.5, "epsAvg": 3.1, "epsHigh": 3.5, "epsLow": 2.6, "numAnalystsRevenue": 21,
     "numAnalystsEps": 18},
    {"symbol": "FICT", "date": "2027-01-31", "revenueLow": 70e9, "revenueHigh": 80e9, "revenueAvg": 76e9,
     "ebitdaLow": 1, "ebitdaHigh": 2, "ebitdaAvg": 1.5, "ebitLow": 1, "ebitHigh": 2, "ebitAvg": 1.5,
     "netIncomeLow": 1, "netIncomeHigh": 2, "netIncomeAvg": 1.5, "sgaExpenseLow": 1, "sgaExpenseHigh": 2,
     "sgaExpenseAvg": 1.5, "epsAvg": 2.0, "epsHigh": 2.2, "epsLow": 1.8, "numAnalystsRevenue": 40,
     "numAnalystsEps": 38},
]


def js(obj, statut=200) -> AD.Lu:
    return AD.Lu(statut, json.dumps(obj).encode(), "application/json")


class Transport:
    def __init__(self, pages):
        self.pages, self.lues = pages, []

    async def lire(self, a):
        self.lues.append(a)
        return self.pages.get(a, AD.Lu(404))


class Outils:
    def __init__(self, transport, adaptateurs):
        self.transport, self.moteur, self.adaptateurs = transport, None, adaptateurs


PAGES = {
    avec_clef("FICT"): js(ESTIMATIONS),
    avec_clef("PAYE"): AD.Lu(402, b"Premium Query Parameter: 'Special Endpoint'", "text/plain"),
    avec_clef("VIDE"): js([]),
    avec_clef("ERRE"): js({"Error Message": "Limit Reach"}),
    avec_clef("REFU"): AD.Lu(401, b"Invalid API KEY", "text/plain"),
    avec_clef("FPAR.PA"): js(ESTIMATIONS),
}


async def fiches(ed):
    for em, cot in (("FICTIVE-COUVERTE", [("NASDAQ", "FICT"), ("NASDAQ", "FICTW")]),
                    ("FICT", [("NASDAQ", "AAAW"), ("NASDAQ", "FICT")]),
                    ("FICTIVE-PAYANTE", [("NASDAQ", "PAYE")]), ("FICTIVE-VIDE", [("NYSE", "VIDE")]),
                    ("FICTIVE-ERREUR", [("NASDAQ", "ERRE")]), ("FICTIVE-REFUS", [("NASDAQ", "REFU")]),
                    ("FICTIVE-PRIVEE", []), ("FICTIVE-ETRANGERE", [("Bourse Fictive", "BFX")]),
                    ("FICTIVE-PARIS", [("Bourse Fictive", "BFX"), ("Euronext Paris", "FPAR")])):
        await E.etablir_fiche(ed, em, raison_sociale=em.title(), auteur=E.UTILISATEUR, motif="contrôle", le=JOUR,
                              cotations=cot)


async def collecter(em: str, *, clef: str = CLEF, admettre: bool = False):
    ed, rd = E.DepotMemoire(), R.DepotMemoire()
    await fiches(ed)
    if admettre:
        await E.admettre_source(ed, source="financialmodelingprep.com", portee=E.PORTEE_GENERALE,
                                natures=["interpretation"], niveau="B", auteur=E.UTILISATEUR,
                                motif="agrégateur du consensus choisi par l'utilisateur", le=JOUR)
    t = Transport(PAGES)
    rep = await R.collecter(R.Demande(GENRE, em), depot=rd, emetteurs_depot=ed,
                            outils=Outils(t, AD.tous(clef_agregateur=clef)), le=JOUR)
    return rep, rd, t


def run(coro):
    try:
        return asyncio.run(coro)
    except Exception as exc:  # noqa: BLE001 — un scénario qui plante rougit ses asserts, il ne tue pas le bilan
        print(f"  (scénario planté : {type(exc).__name__}: {exc})")
        return None


def raison(rep) -> str:
    return "" if rep is None or rep.indisponibilite is None else rep.indisponibilite.raison


def main() -> int:
    b = Bilan()

    # ── [G1] ───────────────────────────────────────────────────────────────────────────────
    ref = RC.referentiel()
    g = ref["genres"].get(GENRE, {})
    b.check(g.get("nature") == "interpretation" and g.get("etendue") == "dernier",
            "[G1] le genre « consensus des analystes » : interprétation, le plus récent")
    ag = AG.Agregateur(CLEF)
    b.check(ag.sait(GENRE) and not any(ag.sait(x) for x in ref["genres"] if x != GENRE),
            "[G1] l'agrégateur ne sait que le consensus")
    suivis = [a.famille for a in RC._adaptateurs(Outils(Transport({}), AD.tous(clef_agregateur=CLEF)))]
    b.check(list(dict.fromkeys(suivis)) == [AD.REGISTRE, AD.SITE, AD.AGREGATEUR, AD.WEB] and suivis.count(AD.SITE) == suivis.count(AD.WEB) == 1,
            "[G1] la famille de l'agrégateur vient après le site et avant le web")
    o = R.outils_reels(clef_moteur="x", clef_agregateur=CLEF)
    b.check(any(getattr(a, "_clef", None) == CLEF for a in o.adaptateurs if a.famille == AD.AGREGATEUR),
            "[G1] la clef de l'agrégateur vient de l'appelant (outils réels)")

    # ── [G2] ───────────────────────────────────────────────────────────────────────────────
    r = run(collecter("FICTIVE-COUVERTE"))
    rep, rd, t = r if r else (None, None, None)
    docs = list(rep.documents) if rep else []
    d = docs[0] if docs else None
    b.check(len(docs) == 1, "[G2] couverte : un document rangé")
    b.check(d is not None and d.provenance.adresse == adresse("FICT") and d.provenance.partie == "estimations_annuelles"
            and d.provenance.adaptateur == "agregateur", "[G2] provenance : adresse sans clef, partie, adaptateur")
    b.check(d is not None and d.provenance.faits_au == JOUR and "non daté" in d.provenance.mention,
            "[G2] le fournisseur ne date pas : date des faits = jour de la collecte, dit dans la mention")
    contenu = run(R.lire_contenu(rd, d.empreinte)) if d is not None else None
    b.check(contenu is not None and json.loads(contenu) == ESTIMATIONS, "[G2] la réponse du fournisseur rangée brute")
    b.check(t is not None and avec_clef("FICT") in t.lues, "[G2] la clef sert à lire")
    if rd is not None:
        tout = json.dumps([rd.__dict__.get(k) for k in rd.__dict__ if k != "_contenus"], default=str, ensure_ascii=False)
        tout += json.dumps(RC._vers_dict(rep) if rep else {}, default=str, ensure_ascii=False)
    else:
        tout = CLEF
    b.check(CLEF not in tout, "[G2] la clef ne s'écrit nulle part dans ce qui est rangé")

    # ── [G3] ───────────────────────────────────────────────────────────────────────────────
    r = run(collecter("FICTIVE-PAYANTE"))
    rep = r[0] if r else None
    b.check(raison(rep) == "hors_offre" and rep is not None and not rep.documents,
            "[G3] hors de l'offre gratuite : « hors_offre », rien de rangé")
    b.check(rep is not None and CLEF not in json.dumps(RC._vers_dict(rep), default=str),
            "[G3] la clef absente du motif")

    # ── [G4] ───────────────────────────────────────────────────────────────────────────────
    for em, attendu, quoi in (("FICTIVE-VIDE", "rien_publie", "liste vide = rien publié"),
                              ("FICTIVE-ERREUR", "illisible", "erreur rendue en 200 = illisible"),
                              ("FICTIVE-REFUS", "injoignable", "clef refusée = injoignable")):
        r = run(collecter(em))
        b.check(r is not None and raison(r[0]) == attendu and not r[0].documents, f"[G4] {quoi}",
                ) or print(f"    → {raison(r[0]) if r else '—'}")

    # ── [G5] ───────────────────────────────────────────────────────────────────────────────
    r = run(collecter("FICTIVE-COUVERTE", clef=""))
    b.check(r is not None and raison(r[0]) == "non_applicable" and "clef" in r[0].indisponibilite.detail,
            "[G5] sans clef : non applicable, nommé")
    r = run(collecter("FICTIVE-PRIVEE"))
    b.check(r is not None and raison(r[0]) == "non_applicable" and "non cotée" in r[0].indisponibilite.detail,
            "[G5] non cotée : non applicable, nommé")
    r = run(collecter("FICTIVE-ETRANGERE"))
    b.check(r is not None and raison(r[0]) == "non_applicable" and "Bourse Fictive" in r[0].indisponibilite.detail,
            "[G5] place inconnue : non applicable, la place nommée")
    r = run(collecter("FICTIVE-PARIS"))
    b.check(r is not None and len(r[0].documents) == 1 and r[0].documents[0].provenance.adresse == adresse("FPAR.PA"),
            "[G5] la première cotation à une place connue, avec le suffixe de la place")
    r = run(collecter("FICT"))
    b.check(r is not None and len(r[0].documents) == 1 and adresse("AAAW") not in " ".join(r[2].lues),
            "[G5] la cotation qui porte le nom du dossier d'abord (pas un bon de souscription classé avant)")

    # ── [G6] ───────────────────────────────────────────────────────────────────────────────
    s = RC._SeulementLesRegistres(Outils(Transport({}), AD.tous(clef_agregateur=CLEF)))
    familles = {a.famille for a in s.adaptateurs}
    b.check(AD.AGREGATEUR in familles and AD.REGISTRE in familles and not familles & {AD.SITE, AD.WEB},
            "[G6] courrier d'un dossier terminé : registre et agrégateur, ni site ni web")

    # ── [G7] ───────────────────────────────────────────────────────────────────────────────
    r = run(collecter("FICTIVE-COUVERTE", admettre=True))
    q = r[0].documents[0].qualification if r and r[0].documents else None
    b.check(q is not None and q.admise, "[G7] le fournisseur admis pour l'interprétation : document admis")
    r = run(collecter("FICTIVE-COUVERTE"))
    q = r[0].documents[0].qualification if r and r[0].documents else None
    notees = run(r[1].sources_rencontrees()) if r else None
    b.check(q is not None and not q.admise and any(x["source"] == "financialmodelingprep.com" for x in (notees or [])),
            "[G7] non admis : marqué non admis, noté à évaluer")

    # ── [G8] ───────────────────────────────────────────────────────────────────────────────
    b.check(GENRE in ref["courrier"]["genres"], "[G8] le consensus se relève de nouveau au courrier")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
