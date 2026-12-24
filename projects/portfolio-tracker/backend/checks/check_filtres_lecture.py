"""Contrôle du module « Filtres » (M5), lot 2 — la lecture des textes, sans base, sans réseau, sans dépense :
le modèle est SIMULÉ (il répond ce qu'un lecteur répondrait, ou se trompe exprès). Acceptation :
`roadmap/archive/V3-M5-filtres.md` §3. Rougi par `negatif_filtres_lecture.sh`.

  [L1]  passages candidats : les mots de l'expression dans l'ordre, à peu de mots d'écart (des qualificatifs
        s'intercalent : « expects full year 2026 GAAP operating expenses ») ; forme nominale « guidance » ; la même
        phrase dans deux dépôts gardée dans le plus récent (#111), lignes voisines montrées, plafond de
        passages ; aucun document / aucun passage → « sans passage », sans appel au modèle
  [L2]  vérification : passage inconnu, nature hors liste, phrase absente du passage, citation refusée par
        M3, montant non écrit dans la phrase ou illisible → constat refusé et nommé, les autres gardés
        (#128) ; le montant est relevé par le code ; un échec du modèle est nommé, sa dépense comptée
  [F1]  le niveau vient de la nature, au référentiel : changer le niveau d'une nature change le filtre ;
        niveau inconnu, montant hors de l'autonomie, sujet vers un filtre inconnu → refusés
  [F2]  un doute sur la continuité de l'activité remonte en alerte, même sans comptes de douze mois
  [F3]  fictif : la prévision de la direction, citée mot pour mot, l'emporte quand elle est plus prudente
        (#105), avec sa pièce (document, lignes) ; une prévision donnée à la main ET une lecture : refusé
  [F5]  clauses et qui décide : examinés avec leur pièce ; sans constat qui tranche → « non examiné »,
        jamais « rien » ; « rien » seulement sur une phrase qui le dit
  [F11] la dépense de la lecture est portée par les filtres ; le modèle et la date entrent dans l'empreinte
  [R]   lectures RÉELLES (copiées de la production le 2026-12-06) : les phrases décisives sont parmi les
        passages montrés (RVMD : « does not include any financial covenants » du 10-Q le plus récent ;
        SpaceX : ratio de levier, plus de 50 % des droits de vote, « controlled company ») ; citées par M3 sur le
        vrai texte (une phrase coupée en lignes de prospectus comprise) ; RVMD : aucune prévision chiffrée de
        dépenses dans les rapports, mais dans ses annonces de résultats (« operating expense guidance », ajoutées le
        2026-12-11) : lue, elle l'emporte ; taille des questions
        bornée (coût estimé sous 0,10 $ par dossier)

La société fictive et ses documents sont fictifs.
"""
from __future__ import annotations

import asyncio
import copy
import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.filtres import contrat as F  # noqa: E402
from app.modules.filtres import lecture as LEC  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "filtres"
FIXTURES = BACKEND / "checks" / "fixtures"
EMETTEUR = "FICTIVE-FILTRES"
LE = "2026-12-06"
COUT = 0.004

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def ref():
    return json.loads((MODULE / "referentiel.json").read_text(encoding="utf-8"))


def run(coro):
    try:
        return asyncio.run(coro), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        return None, exc


def etab(comptes, **k):
    """Les filtres, ou None si l'établissement lève (l'assert attendu rougit, le contrôle atteint son bilan)."""
    try:
        return F.etablir_filtres(comptes, **k)
    except Exception as exc:  # noqa: BLE001
        print(f"  (exception : {exc!r})")
        return None


def filtre(r, fid):
    return r.filtre(fid) if r is not None else F.Filtre(fid, "", "indetermine")


# ── Le modèle simulé ─────────────────────────────────────────────────────────────────────────────────

def passages_du_message(message: str) -> dict[str, str]:
    """{id: texte} des passages tels que le message les montre."""
    morceaux = re.split(r"^\[(P\d+)\] \([^\n]*\)\n", message, flags=re.M)
    return {morceaux[i]: morceaux[i + 1].strip() for i in range(1, len(morceaux) - 1, 2)}


class Simule:
    """Répond, pour chaque sujet (reconnu à sa question), les constats d'une table : (aiguille, nature,
    montant) — l'aiguille est cherchée dans les passages montrés, et rendue comme phrase. `brut` : une
    réponse imposée (pour les erreurs). `echec` : lève."""

    def __init__(self, table=None, brut=None, echec=None):
        self.table, self.brut, self.echec, self.appels = table or {}, brut or {}, echec, []

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        sujet = next((s for s, q in QUESTIONS.items() if q in message), None)
        self.appels.append((sujet, message))
        if self.echec is not None:
            raise self.echec
        if sujet in self.brut:
            return self.brut[sujet], Depense(modeles_usd=COUT)
        constats = []
        for aiguille, nature, montant in self.table.get(sujet, ()):
            for pid, texte in passages_du_message(message).items():
                if K.normaliser(aiguille) in K.normaliser(texte):
                    constats.append({"passage": pid, "nature": nature, "phrase": aiguille,
                                     "montant": montant or "", "periode": ""})
                    break
        return {"constats": constats}, Depense(modeles_usd=COUT)


class EchecAvecDepense(RuntimeError):
    def __init__(self, motif):
        super().__init__(motif)
        self.depense = Depense(modeles_usd=0.002)


QUESTIONS = {sid: s["question"] for sid, s in ref()["lecture"]["sujets"].items()}


# ── La société fictive : ses documents ───────────────────────────────────────────────────────────────

def lecture_m3(empreinte, genre, publie_le, lignes, emetteur=EMETTEUR):
    return ({"empreinte": empreinte, "emetteur": emetteur, "genre": genre, "lecteur": REF_M3_LECTEUR,
             "statut": "lue", "nb_lignes": len(lignes), "raison": "", "detail": "", "adresse": f"https://ex.test/{empreinte}",
             "publie_le": publie_le, "faits_au": publie_le, "lue_le": LE}, lignes)


REF_M3_LECTEUR = json.loads((BACKEND / "app/modules/connaissance/referentiel.json").read_text())["lecteur"]["version"]

ANCIEN = ["Rapport annuel fictif.",
          "The Credit Agreement requires us to maintain a minimum liquidity of $50 million at all times.",
          "Rien d'autre."]
RECENT = [
    "Rapport trimestriel fictif.",                                                          # 1
    "Our results of operations are described below.",                                       # 2
    "We expect operating expenses for fiscal 2027 to be between $1.8 billion and $2.4 billion.",  # 3
    "Liquidity and capital resources.",                                                     # 4
    "The Credit Agreement requires us to maintain a minimum liquidity of $50 million at all times.",  # 5
    "The Notes contain covenants that limit our ability to pay dividends or incur additional debt.",  # 6
    "Our founder holds approximately 64% of the combined voting power of our outstanding stock.",  # 7
    "Ratio of debt to equity; liquidity in the market for our minimum lot sizes.",         # 8 (mots épars)
    "Notre conseil compte neuf membres.",                                                   # 9
]


async def depot_fictif(*docs):
    d = K.DepotMemoire()
    for lec, lignes in docs:
        await d.ranger_lecture(lec, lignes)
    return d


TABLE = {
    "prevision": [("We expect operating expenses for fiscal 2027 to be between $1.8 billion and $2.4 billion.",
                   "depenses_annuelles_prevues", "$2.4 billion")],
    "clauses": [("The Credit Agreement requires us to maintain a minimum liquidity of $50 million at all times.",
                 "ratio_ou_tresorerie_a_respecter", None),
                ("The Notes contain covenants that limit our ability to pay dividends or incur additional debt.",
                 "restrictions_usuelles", None)],
    "qui_decide": [("Our founder holds approximately 64% of the combined voting power of our outstanding stock.",
                    "actionnaire_de_controle", None)],
}


from _filtres_fictive import fictive  # noqa: E402

COMPTES = fictive()                        # 2 000 M$ de liquidités, 600 M$ consommés sur douze mois
COMPTES_SANS_FLUX = fictive(sans_flux=True)

# ── [L1] passages candidats ──────────────────────────────────────────────────────────────────────────

async def _l1():
    d = await depot_fictif(lecture_m3("doc-ancien", "derniers_comptes_annuels", "2026-02-25", ANCIEN),
                           lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04", RECENT))
    r = ref()
    s = r["lecture"]["sujets"]["clauses"]
    passages, docs = await LEC.candidats(d, emetteur=EMETTEUR, sujet=s, lecture=r["lecture"])
    return d, passages, docs


res, exc = run(_l1())
d0, P, ndocs = res if res else (None, [], 0)
textes = "\n".join(p["texte"] for p in P)
check(any("minimum liquidity" in p["texte"] and p["empreinte"] == "doc-recent" for p in P)
      and not any(p["empreinte"] == "doc-ancien" for p in P),
      "[L1] la même phrase dans deux dépôts : gardée dans le plus récent (#111)", repr(exc) if exc else str(P)[:300])
ids_lignes = {(p["empreinte"], i) for p in P for i in range(p["debut"], p["fin"] + 1)}
check(("doc-recent", 5) in ids_lignes and any(p["debut"] < 5 < p["fin"] for p in P),
      "[L1] le passage est montré avec ses lignes voisines")
check(ndocs == 2, "[L1] le nombre de documents lus est dit", str(ndocs))


async def _l1_epars():
    d = await depot_fictif(lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04", RECENT))
    r = ref()
    s = copy.deepcopy(r["lecture"]["sujets"]["clauses"])
    s["expressions"] = ["minimum ratio"]          # « ratio » et « minimum » figurent épars à la ligne 8
    r["lecture"]["lignes_voisines"] = 0
    return await LEC.candidats(d, emetteur=EMETTEUR, sujet=s, lecture=r["lecture"])


res, exc = run(_l1_epars())
check(res is not None and res[0] == [], "[L1] mots épars dans une ligne : pas un passage (les mots dans le désordre)",
      repr(exc) if exc else str(res)[:200])

async def _l1_court():
    d = await depot_fictif(lecture_m3("doc-c", "comptes_intermediaires", "2026-11-04",
                                      ["The class of shares held by common stock holders is described below."]))
    r = ref()
    s = copy.deepcopy(r["lecture"]["sujets"]["qui_decide"])
    s["expressions"] = ["class b common stock"]
    return await LEC.candidats(d, emetteur=EMETTEUR, sujet=s, lecture=r["lecture"])


res, exc = run(_l1_court())
check(res is not None and res[0] == [], "[L1] un mot court de l'expression (« b ») ne vaut que pour lui-même",
      repr(exc) if exc else str(res)[:200])

# Une prévision s'écrit avec des qualificatifs entre les mots (période, base comptable) ou sous sa forme
# nominale (« guidance ») : constaté au passage réel du lot 4, la prévision de RVMD était en base et pas lue.
QUALIFIEE = [
    "Outlook.",                                                                                         # 1
    "The Company expects full year 2027 GAAP operating expenses to be between $1.1 and $1.2 billion.",   # 2
    "The Company is reiterating full-year 2027 GAAP operating expense guidance of $1.1 billion to $1.2 billion.",  # 3
    "We expect that, over the next several years, our research programs and the related operating expenses will grow.",  # 4
]


async def _l1_qualifiee():
    d = await depot_fictif(lecture_m3("doc-q", "annonces_importantes", "2026-11-04", QUALIFIEE))
    r = ref()
    r["lecture"]["lignes_voisines"] = 0            # une fenêtre par ligne : on lit quelles lignes sont trouvées
    return await LEC.candidats(d, emetteur=EMETTEUR, sujet=r["lecture"]["sujets"]["prevision"], lecture=r["lecture"])


res, exc = run(_l1_qualifiee())
trouvees = {p["debut"] for p in res[0]} if res else set()
check(2 in trouvees, "[L1] des qualificatifs entre les mots de l'expression (période, base comptable) : passage trouvé",
      repr(exc) if exc else str(sorted(trouvees)))
check(3 in trouvees, "[L1] la prévision sous sa forme nominale (« guidance ») : passage trouvé",
      repr(exc) if exc else str(sorted(trouvees)))
check(res is not None and 4 not in trouvees, "[L1] les mots de l'expression trop éloignés : pas un passage",
      repr(exc) if exc else str(sorted(trouvees)))


async def _l1_plafond():
    d = await depot_fictif(lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04",
                                      [f"Covenant {i}: the Notes contain covenants that limit item {i}." for i in range(40)]))
    r = ref()
    r["lecture"]["lignes_voisines"] = 0            # une fenêtre par ligne : seul le plafond limite
    return await LEC.candidats(d, emetteur=EMETTEUR, sujet=r["lecture"]["sujets"]["clauses"], lecture=r["lecture"])


res, exc = run(_l1_plafond())
check(res is not None and len(res[0]) == ref()["lecture"]["passages_max"],
      "[L1] le nombre de passages montrés est plafonné", repr(exc) if exc else str(len(res[0]) if res else None))


async def _l1_vides():
    m = Simule(TABLE)
    vide = await F.lire_textes(K.DepotMemoire(), emetteur=EMETTEUR, modele=m, le=LE)
    d = await depot_fictif(lecture_m3("doc-x", "comptes_intermediaires", "2026-11-04", ["Rien sur le sujet.", "Ni ici."]))
    sans = await F.lire_textes(d, emetteur=EMETTEUR, modele=m, le=LE)
    return vide, sans, m


res, exc = run(_l1_vides())
if res:
    vide, sans, m = res
    check(all(s.statut == F.SANS_PASSAGE and "aucun document lu" in s.raison for s in vide.sujets),
          "[L1] aucun document lu : sans passage, raison dite")
    check(all(s.statut == F.SANS_PASSAGE and "1 document(s) lu(s)" in s.raison for s in sans.sujets),
          "[L1] documents sans le sujet : sans passage, raison dite")
    check(not m.appels and vide.depense.total_usd == 0, "[L1] sans passage : aucun appel au modèle, aucune dépense")
    f = F.etablir_filtres(COMPTES, lectures=sans)
    check(f.filtre("clauses").niveau == F.NON_EXAMINE and "aucun passage" in f.filtre("clauses").raison,
          "[F5] fictif : aucun passage → clauses non examinées, avec la raison")
else:
    check(False, "[L1] aucun document lu : sans passage, raison dite", repr(exc))

# ── La lecture complète, fictive ─────────────────────────────────────────────────────────────────────

async def _lire(modele, r=None, docs=None):
    d = await depot_fictif(*(docs or [lecture_m3("doc-ancien", "derniers_comptes_annuels", "2026-02-25", ANCIEN),
                                      lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04", RECENT)]))
    lu = await F.lire_textes(d, emetteur=EMETTEUR, modele=modele, le=LE, referentiel_=r)
    return lu, d


res, exc = run(_lire(Simule(TABLE)))
LU, D = res if res else (None, None)
check(LU is not None and all(s.statut == F.LUE for s in LU.sujets), "[L2] fictif : les trois sujets lus", repr(exc))
FI = etab(COMPTES, lectures=LU) if LU else None

# [F3] la prévision citée
if FI:
    a = FI.filtre("autonomie")
    cit = [p for p in a.pieces if p.genre == "citation"]
    check(a.mesure["consommation_prevue"] == 2.4e9 and a.mesure["source_retenue"] == "prévue par la direction"
          and abs(a.mesure["mois"] - 2000 / 2400 * 12) < 0.01,
          "[F3] fictif : la prévision lue (borne haute, 2,4 Md$) l'emporte sur le constaté (#105)", str(a.mesure)[:300])
    check(cit and cit[0].origines[0]["document"] == "doc-recent" and cit[0].origines[0]["lignes"] == "3-3"
          and "between $1.8 billion and $2.4 billion" in cit[0].libelle and cit[0].valeur == 2.4e9,
          "[F3] fictif : la prévision a sa pièce — le texte du document, son document et sa ligne", str(cit)[:300])
    check(a.niveau == F.ALERTE, "[F3] fictif : 10 mois sur la prévision → alerte", a.niveau)
    c = FI.filtre("clauses")
    check(c.niveau == F.A_SURVEILLER and any("minimum liquidity" in m for m in c.motifs)
          and {p.genre for p in c.pieces} == {"citation"} and len(c.pieces) == 2,
          "[F5] fictif : un niveau de trésorerie à respecter → à surveiller, citation en motif ; la restriction usuelle en pièce",
          f"{c.niveau} {c.motifs}")
    q = FI.filtre("qui_decide")
    check(q.niveau == F.A_SURVEILLER and q.pieces and q.pieces[0].origines[0]["lignes"] == "7-7",
          "[F5] fictif : un actionnaire de contrôle → à surveiller, avec sa pièce", f"{q.niveau}")
    check(FI.depense.modeles_usd == round(3 * COUT, 6) and LU.depense.modeles_usd == round(3 * COUT, 6),
          "[F11] fictif : la dépense des trois lectures est portée par les filtres", str(FI.depense))
    e = F.empreinte(FI)
    check(LU.modele in e and LE in e and e != F.empreinte(F.etablir_filtres(COMPTES)),
          "[F11] le modèle et la date de la lecture entrent dans l'empreinte")
    pieces_m3 = run(D.pieces(EMETTEUR))[0] if D else []
    check(len(pieces_m3 or []) == 4 and all(p["auteur"] == ref()["lecture"]["auteur"] for p in pieces_m3),
          "[L2] fictif : chaque constat est une pièce rangée par M3, au nom des filtres", str(len(pieces_m3 or [])))
else:
    check(False, "[F3] fictif : la prévision lue (borne haute, 2,4 Md$) l'emporte sur le constaté (#105)")

if LU:
    try:
        F.etablir_filtres(COMPTES, lectures=LU, prevision=F.Prevision(1.0, "x", F.Piece("citation", "x")))
        ok = False
    except ValueError:
        ok = True
    check(ok, "[F3] une prévision donnée à la main ET une lecture : refusé")

ANCIENNE = "We expect operating expenses for fiscal 2026 to be approximately $1.0 billion."
async def _deux():
    m = Simule({"prevision": [(ANCIENNE, "depenses_annuelles_prevues", "$1.0 billion"),
                              (RECENT[2], "depenses_annuelles_prevues", "$2.4 billion")]})
    return await _lire(m, docs=[lecture_m3("doc-ancien", "derniers_comptes_annuels", "2026-02-25", ["Outlook.", ANCIENNE]),
                                lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04", RECENT)])


res, exc = run(_deux())
a = filtre(etab(COMPTES, lectures=res[0]), "autonomie") if res else None
check(a is not None and a.mesure and a.mesure.get("consommation_prevue") == 2.4e9,
      "[F3] fictif : deux prévisions lues — celle du document le plus récent (#111)",
      repr(exc) if exc else str(a.mesure.get("consommation_prevue") if a and a.mesure else None))

# Depuis le lot 4, la lecture ne garde que la prévision du document le plus récent ; à date égale (deux montants
# dans le même document), `_prevision_lue` retient la plus forte (#105).
BASSE = "We expect cash burn for fiscal 2027 of approximately $1.0 billion."


async def _meme_document():
    m = Simule({"prevision": [(BASSE, "depenses_annuelles_prevues", "$1.0 billion"),
                              (RECENT[2], "depenses_annuelles_prevues", "$2.4 billion")]})
    return await _lire(m, docs=[lecture_m3("doc-recent", "comptes_intermediaires", "2026-11-04", RECENT + [BASSE])])


res, exc = run(_meme_document())
a = filtre(etab(COMPTES, lectures=res[0]), "autonomie") if res else None
check(a is not None and a.mesure and a.mesure.get("consommation_prevue") == 2.4e9,
      "[F3] fictif : deux prévisions dans le même document — la plus forte (#105)",
      repr(exc) if exc else str(a.mesure.get("consommation_prevue") if a and a.mesure else None))

# ── [F5] sans constat qui tranche ; « rien » sur une phrase qui le dit ───────────────────────────────

DOCS_RIEN = [lecture_m3("doc-r", "comptes_intermediaires", "2026-11-04", [
    "The Notes contain covenants that limit our ability to pay dividends or incur additional debt.",
    "The Loan Agreement contains customary covenants but does not include any financial covenants."])]
res, exc = run(_lire(Simule({"clauses": [
    ("The Notes contain covenants that limit our ability to pay dividends or incur additional debt.",
     "restrictions_usuelles", None)]}), docs=DOCS_RIEN))
if res:
    c = filtre(etab(COMPTES, lectures=res[0]), "clauses")
    check(c.niveau == F.NON_EXAMINE and "aucun ne tranche" in c.raison and c.pieces,
          "[F5] fictif : une restriction usuelle seule ne tranche pas — non examiné, la pièce montrée", f"{c.niveau} {c.raison}")
else:
    check(False, "[F5] fictif : une restriction usuelle seule ne tranche pas — non examiné, la pièce montrée", repr(exc))
res, exc = run(_lire(Simule({"clauses": [
    ("The Loan Agreement contains customary covenants but does not include any financial covenants.",
     "aucun_engagement_financier", None)]}), docs=DOCS_RIEN))
if res:
    c = filtre(etab(COMPTES, lectures=res[0]), "clauses")
    check(c.niveau == F.RIEN_A_SIGNALER and c.pieces and "does not include any financial covenants" in c.motifs[0],
          "[F5] fictif : « rien » sur une phrase qui le dit, citée", f"{c.niveau}")
res, exc = run(_lire(Simule({"clauses": []}), docs=DOCS_RIEN))
if res:
    c = filtre(etab(COMPTES, lectures=res[0]), "clauses")
    check(c.niveau == F.NON_EXAMINE and not c.pieces, "[F5] fictif : le modèle ne trouve rien → non examiné, jamais « rien »",
          c.niveau)

# ── [L2] constats refusés, les autres gardés ─────────────────────────────────────────────────────────

BRUT = {"clauses": {"constats": [
    {"passage": "P99", "nature": "ratio_ou_tresorerie_a_respecter", "phrase": "x"},
    {"passage": "P1", "nature": "covenant_inventé", "phrase": RECENT[4]},
    {"passage": "P1", "nature": "ratio_ou_tresorerie_a_respecter",
     "phrase": "The Credit Agreement requires a minimum liquidity of $50 million."},      # paraphrase
    {"passage": "P1", "nature": "ratio_ou_tresorerie_a_respecter", "phrase": "minimum"},  # court, ambigu → M3 refuse
    "pas un objet",
    {"passage": "P1", "nature": "ratio_ou_tresorerie_a_respecter", "phrase": RECENT[4]},
]}, "prevision": {"constats": [
    {"passage": "P1", "nature": "depenses_annuelles_prevues", "phrase": RECENT[2], "montant": "$3.0 billion"},
    {"passage": "P1", "nature": "depenses_annuelles_prevues", "phrase": RECENT[2], "montant": "between"},
    {"passage": "P1", "nature": "depenses_annuelles_prevues", "phrase": RECENT[2], "montant": ""},
]}, "qui_decide": {"pas_de_liste": True}}
res, exc = run(_lire(Simule(brut=BRUT)))
if res:
    lu = res[0]
    cl, pr, qd = lu.sujet("clauses"), lu.sujet("prevision"), lu.sujet("qui_decide")
    ref_txt = " | ".join(cl.refuses)
    check("passage inconnu" in ref_txt, "[L2] passage inconnu : refusé, nommé", ref_txt[:300])
    check("nature hors de la liste" in ref_txt, "[L2] nature hors de la liste : refusée, nommée")
    check(ref_txt.count("n'est pas dans le passage") >= 1, "[L2] phrase paraphrasée : refusée (pas dans le passage montré)")
    check("citation refusée par la base de connaissance" in ref_txt, "[L2] citation refusée par M3 : refusée, nommée")
    check("pas un objet" in ref_txt, "[L2] constat qui n'est pas un objet : refusé")
    check(len(cl.constats) == 1 and cl.constats[0].nature == "ratio_ou_tresorerie_a_respecter",
          "[L2] les constats fautifs ne font pas tomber le bon (#128)", str(len(cl.constats)))
    check(not pr.constats and len(pr.refuses) == 3 and "n'est pas écrit dans la phrase" in pr.refuses[0]
          and "illisible" in pr.refuses[1],
          "[L2] montant non écrit dans la phrase, illisible ou absent : refusé — le modèle ne donne jamais un chiffre",
          str(pr.refuses)[:300])
    check(qd.statut == F.LUE and not qd.constats and "liste" in qd.refuses[0],
          "[L2] réponse sans liste de constats : nommée")
    f = etab(COMPTES, lectures=lu) or F.Filtres("", (), "", "", "")
    check(f.filtre("clauses").mesure["constats_refuses"] == list(cl.refuses),
          "[L2] les refus sont montrés dans la mesure du filtre")
else:
    check(False, "[L2] passage inconnu : refusé, nommé", repr(exc))

check(LEC.montant("$2.2 billion", ref()["unites_de_montant"]) == 2.2e9
      and LEC.montant("2,200 million", ref()["unites_de_montant"]) == 2.2e9
      and LEC.montant("$850,000", ref()["unites_de_montant"]) == 850000
      and LEC.montant("$1.8 billion to $2.4 billion", ref()["unites_de_montant"]) is None
      and LEC.montant("2.2 bananas", ref()["unites_de_montant"]) is None,
      "[L2] montant relevé par le code : unités du référentiel ; deux nombres ou unité inconnue → illisible")

res, exc = run(_lire(Simule(echec=EchecAvecDepense("réponse coupée à 3000 jetons"))))
if res:
    lu = res[0]
    check(all(s.statut == F.EN_ECHEC and "réponse coupée" in s.raison for s in lu.sujets)
          and lu.depense.modeles_usd == round(3 * 0.002, 6),
          "[L2] échec du modèle : nommé, sa dépense comptée", str(lu.depense))
    f = etab(COMPTES, lectures=lu) or F.Filtres("", (), "", "", "")
    check(f.filtre("qui_decide").niveau == F.NON_EXAMINE and "lecture en échec" in f.filtre("qui_decide").raison
          and f.filtre("autonomie").mesure["source_retenue"] == "constatée",
          "[L2] échec du modèle : non examiné avec la raison ; l'autonomie reste mesurée sur les comptes")
else:
    check(False, "[L2] échec du modèle : nommé, sa dépense comptée", repr(exc))

# ── [F1] le niveau vient du référentiel ──────────────────────────────────────────────────────────────

r2 = ref()
r2["lecture"]["sujets"]["clauses"]["natures"]["ratio_ou_tresorerie_a_respecter"]["niveau"] = "alerte"
res, exc = run(_lire(Simule(TABLE), r=r2))
if res:
    check(filtre(etab(COMPTES, lectures=res[0], referentiel_=r2), "clauses").niveau == F.ALERTE,
          "[F1] changer le niveau d'une nature au référentiel change le filtre")
else:
    check(False, "[F1] changer le niveau d'une nature au référentiel change le filtre", repr(exc))
check(r2["version"] == ref()["version"], "[F1] (la version du référentiel est celle du fichier)")
for nom, mut in [
    ("niveau inconnu", lambda r: r["lecture"]["sujets"]["clauses"]["natures"]["restrictions_usuelles"].__setitem__("niveau", "grave")),
    ("montant hors de l'autonomie", lambda r: r["lecture"]["sujets"]["clauses"]["natures"]["restrictions_usuelles"].__setitem__("montant", True)),
    ("filtre inconnu", lambda r: r["lecture"]["sujets"]["clauses"].__setitem__("filtre", "liquidite")),
]:
    r3 = ref()
    mut(r3)
    try:
        F.etablir_filtres(COMPTES, referentiel_=r3)
        ok = False
    except F.ReferentielInvalide:
        ok = True
    check(ok, f"[F1] paramètres de lecture incohérents refusés : {nom}")

# ── [F2] le doute sur la continuité ──────────────────────────────────────────────────────────────────

DOUTE = "These conditions raise substantial doubt about the Company's ability to continue as a going concern."
for nom, comptes in (("avec comptes", COMPTES), ("sans comptes de douze mois", COMPTES_SANS_FLUX)):
    res, exc = run(_lire(Simule({"prevision": [(DOUTE, "doute_sur_la_continuite", None)]}),
                         docs=[lecture_m3("doc-d", "comptes_intermediaires", "2026-11-04", ["Liquidity.", DOUTE])]))
    a = filtre(etab(comptes, lectures=res[0]), "autonomie") if res else None
    check(a is not None and a.niveau == F.ALERTE and any("going concern" in m for m in a.motifs)
          and any(p.genre == "citation" for p in a.pieces),
          f"[F2] fictif, {nom} : un doute sur la continuité de l'activité → alerte, cité", repr(exc) if exc else (a.niveau if a else ""))

# ── [F3] une déclaration répétée de rapport en rapport : la plus récente fait foi ─────────────────────

HORIZON_A = "We believe that our existing cash will enable us to fund our planned operations for at least 12 months following the date of this Annual Report."
HORIZON_T = "We believe that our existing cash will enable us to fund our planned operations for at least 12 months following the date of this Quarterly Report."


async def _repetee():
    m = Simule({"prevision": [(HORIZON_A, "horizon_de_financement_annonce", None),
                              (HORIZON_T, "horizon_de_financement_annonce", None)]})
    return await _lire(m, docs=[lecture_m3("doc-annuel", "derniers_comptes_annuels", "2026-02-25", ["Liquidity.", HORIZON_A]),
                                lecture_m3("doc-trim", "comptes_intermediaires", "2026-11-04", ["Liquidity.", HORIZON_T])])


res, exc = run(_repetee())
a = filtre(etab(COMPTES, lectures=res[0]), "autonomie") if res else None
annonces = (a.mesure or {}).get("annonces_de_la_direction", []) if a else []
docs_cites = {p.origines[0]["document"] for p in (a.pieces if a else ()) if p.genre == "citation"}
check(annonces == [HORIZON_T] and docs_cites == {"doc-trim"},
      "[F3] la même déclaration dans deux rapports (le nom du rapport change) : seule la plus récente est citée",
      repr(exc) if exc else f"{annonces} {docs_cites}")

# ── [R] les lectures réelles ─────────────────────────────────────────────────────────────────────────

REELLES = json.load(gzip.open(FIXTURES / "filtres" / "lectures_reelles.json.gz", "rt", encoding="utf-8"))["lectures"]
EXPECT = {
    "RVMD": {
        "clauses": [("The Loan Agreement contains customary affirmative and negative covenants on the part of the "
                     "Company but does not include any financial covenants.", "aucun_engagement_financier", None)],
        "prevision": [("We believe that our existing cash, cash equivalents and marketable securities will enable us "
                       "to fund our planned operations for at least 12 months",
                       "horizon_de_financement_annonce", None),
                      ("Revolution Medicines is reiterating full-year 2026 GAAP operating expense guidance of $2.1 "
                       "billion to $2.2 billion", "depenses_annuelles_prevues", "$2.2 billion")],
    },
    "SpaceX": {
        "clauses": [("The sole financial maintenance covenant requires the Company to maintain a Consolidated "
                     "Leverage Ratio", "ratio_ou_tresorerie_a_respecter", None)],
        "qui_decide": [("beneficially owns more than 50% of the voting power of our common stock, Mr. Musk will control the voting power",
                        "actionnaire_de_controle", None),
                       ("We will be a controlled company as of the completion of this offering under Nasdaq and "
                        "Nasdaq Texas listing rules.", "dispense_de_gouvernance", None)],
    },
}


# Les lectures réelles ont été copiées de la production sous le lecteur 1.2.0. Le lecteur 1.3.0 (M6 lot 3b) n'a
# changé que la lecture des PDF : les lignes d'un document HTML ou texte sont les mêmes. Elles valent donc lecture
# courante ; une copie faite sous une autre version échoue ici, nommée, au lieu de passer pour courante.
# Le lecteur 1.4.0 ne change que les lignes qui portent un caractère d'usage privé : la copie n'en porte aucun, vérifié ici.
MEMES_LIGNES_HTML = {"1.2.0", "1.3.0"} | ({"1.4.0"} if not any("\ue000" <= c <= "\uf8ff" for x in REELLES for c in json.dumps(x, ensure_ascii=False)) else set())


async def _reel(em):
    d = K.DepotMemoire()
    for x in REELLES:
        if x["lecture"]["lecteur"] not in MEMES_LIGNES_HTML or REF_M3_LECTEUR not in MEMES_LIGNES_HTML:
            raise RuntimeError(f"lecture réelle du lecteur {x['lecture']['lecteur']} : à recopier sous {REF_M3_LECTEUR}")
        await d.ranger_lecture({**x["lecture"], "lecteur": REF_M3_LECTEUR}, x["lignes"])
    m = Simule(EXPECT.get(em, {}))
    lu = await F.lire_textes(d, emetteur=em, modele=m, le=LE)
    return lu, m


RC = {n: CS.depuis_dict(json.loads((FIXTURES / "filtres" / f"{n}_comptes.json").read_text(encoding="utf-8"))["comptes"])
      for n in ("NVDA", "RVMD", "SpaceX")}
for em in ("NVDA", "RVMD", "SpaceX"):
    res, exc = run(_reel(em))
    if not res:
        check(False, f"[R] {em} : lecture des textes réels", repr(exc))
        continue
    lu, m = res
    for sujet, attendus in EXPECT.get(em, {}).items():
        msg = next((mm for s, mm in m.appels if s == sujet), "")
        for aiguille, nature, _ in attendus:
            check(K.normaliser(aiguille) in K.normaliser(msg), f"[R] {em} {sujet} : la phrase décisive est montrée au modèle",
                  aiguille[:80])
            check(any(c.nature == nature and K.normaliser(aiguille) in K.normaliser(c.piece.libelle)
                      for c in lu.sujet(sujet).constats),
                  f"[R] {em} {sujet} : citée par M3 sur le vrai texte ({nature})", str(lu.sujet(sujet).refuses)[:300])
    tailles = [len(mm) for _, mm in m.appels]
    check(sum(tailles) <= 60000, f"[R] {em} : questions bornées ({sum(tailles)} caractères pour {len(tailles)} lecture(s))",
          str(tailles))
    f = etab(RC[em], lectures=lu)
    if f is None:
        check(False, f"[R] {em} : filtres établis")
        continue
    if em == "RVMD":
        c = f.filtre("clauses")
        check(c.niveau == F.RIEN_A_SIGNALER and c.pieces[0].origines[0]["publie_le"] == "2026-11-04",
              "[R] RVMD : clauses — rien à signaler, sur la phrase du 10-Q le plus récent (#111)",
              f"{c.niveau} {c.pieces[0].origines[0] if c.pieces else ''}")
        a = f.filtre("autonomie")
        check(a.niveau == F.A_SURVEILLER and a.mesure["source_retenue"] == "prévue par la direction"
              and a.mesure["consommation_prevue"] == 2.2e9 and 19 < a.mesure["mois"] < 21,
              "[R] RVMD : la prévision de l'annonce du 2026-11-04 (« operating expense guidance », borne haute 2,2 Md$) "
              "l'emporte sur le constaté — ~20 mois, à surveiller (#105)", str(a.mesure)[:300])
    if em == "SpaceX":
        check(f.filtre("clauses").niveau == F.A_SURVEILLER and f.filtre("qui_decide").niveau == F.A_SURVEILLER,
              "[R] SpaceX : ratio de levier à respecter et actionnaire de contrôle — à surveiller, cités")
        piece = next((c.piece for c in lu.sujet("qui_decide").constats if "more than 50% of the voting power" in c.piece.libelle), None)
        check(piece is not None and piece.origines[0]["lignes"] != "", "[R] SpaceX : la citation des droits de vote porte ses lignes")
    if em == "NVDA":
        check(f.filtre("qui_decide").niveau == F.NON_EXAMINE and f.filtre("clauses").niveau == F.NON_EXAMINE,
              "[R] NVDA : le simulé ne tranche rien — non examinés, jamais « rien »",
              f"{f.filtre('qui_decide').niveau} {f.filtre('clauses').niveau}")

sys.exit(b.summary())
