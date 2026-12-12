"""Contrôle du module « Carte des sources de profit » (M6), lot 1 — le relevé, sans base, sans réseau, sans dépense :
le modèle est SIMULÉ (il répond ce qu'un lecteur répondrait, ou se trompe exprès). Acceptation :
`roadmap/V3/M6-carte-sources-profit.md` §3. Rougi par `negatif_carte.sh`.

  [G2]  la société fictive traverse : un métier vendu et sa génération suivante, deux molécules dans trois
        indications, une plateforme (éléments comptés non nommés), un accord non conclu, deux segments publiés
  [G3]  exhaustivité : chaque segment publié et chaque nom des énumérations de la société est couvert, ou nommé
        « non couvert » (un élément oublié, un segment sans ligne)
  [G5]  chaque élément a sa pièce citée par M3 ; phrase absente du passage, nom non écrit, passage inconnu,
        citation refusée → refusé et nommé, les autres gardés (#128) ; un marché non recopié est retiré et signalé
  [G6]  au plus un segment par axe (sinon compté deux fois → refusé) ; un segment non publié est retiré ; le même
        élément × marché relevé deux fois fait une seule ligne
  [G11] la dépense des deux lectures est portée ; un échec du modèle est nommé et sa dépense comptée ; sans
        passage : aucun appel ; le modèle et la date entrent dans l'empreinte
  [G13] vocabulaire standard dans les consignes (aucun mot maison)
  [R]   paramètres incohérents refusés à la lecture

La société fictive et ses documents sont fictifs.
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import contrat as C  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "carte"
EMETTEUR = "FICTIVE-CARTE"
LE = "2026-12-12"
COUT = 0.003

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def ref():
    return json.loads((MODULE / "referentiel.json").read_text(encoding="utf-8"))


def run(coro):
    try:
        return asyncio.run(coro), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        print(f"  (exception : {exc!r})")
        return None, exc


# ── La société fictive : ses comptes (deux segments publiés) et ses documents ──────────────────────

def comptes(membres=("Instruments", "Therapeutics")):
    cellules = tuple(m4.CelluleVentilee(axe="segments", ligne="chiffre_affaires", membre=m, libelle=m,
                                        periode="FY2025", valeur=100.0, origine="publie", parent="",
                                        concept="Revenues", document="doc-xbrl", depot="0000-25")
                     for m in membres)
    v = m4.Ventilation(statut=m4.VENTILEE, axes=("segments",), cellules=cellules,
                       decoupages=(m4.Decoupage(axe="segments", id="d1", membres=tuple(membres), motif="fictif"),))
    return m4.Comptes(emetteur=EMETTEUR, etat="etabli", famille=m4.Famille(
        id="generaliste", libelle="généraliste", a_un_gabarit=True, auteur="systeme", motif="fictif"),
        document="doc-xbrl", ventilation=v)


ANNUEL = [
    "Rapport annuel fictif.",                                                                          # 1
    "We report two operating segments: Instruments and Therapeutics.",                                 # 2
    "Our products include the Zeta Analyzer and the Zeta Analyzer Pro, sold to hospital laboratories.",  # 3
    "Our pipeline includes fictimab and fictinib, our two product candidates.",                        # 4
    "Fictimab is in Phase 3 for moderate asthma and in Phase 2 for chronic urticaria.",                # 5
    "Fictinib entered Phase 2 for psoriasis in March 2026.",                                           # 6
    "Our platform has generated three additional preclinical programs that we have not disclosed.",    # 7
    "Rien d'autre.",                                                                                   # 8
]
COMMUNIQUE = [
    "Communiqué fictif.",
    "We entered into a definitive agreement to acquire Omega Diagnostics, expected to close in the first half of 2027.",
    "The Zeta Analyzer 2 began shipping to hospital laboratories in October 2026.",
]
REF_M3_LECTEUR = json.loads((BACKEND / "app/modules/connaissance/referentiel.json").read_text())["lecteur"]["version"]


def lecture_m3(empreinte, genre, publie_le, lignes):
    return ({"empreinte": empreinte, "emetteur": EMETTEUR, "genre": genre, "lecteur": REF_M3_LECTEUR,
             "statut": "lue", "nb_lignes": len(lignes), "raison": "", "detail": "",
             "adresse": f"https://ex.test/{empreinte}", "publie_le": publie_le, "faits_au": publie_le,
             "lue_le": LE}, lignes)


async def depot_fictif(avec_documents=True):
    d = K.DepotMemoire()
    if avec_documents:
        for lec, lignes in (lecture_m3("doc-annuel", "derniers_comptes_annuels", "2026-02-25", ANNUEL),
                            lecture_m3("doc-communique", "annonces_importantes", "2026-11-04", COMMUNIQUE)):
            await d.ranger_lecture(lec, lignes)
    return d


# ── Le modèle simulé ─────────────────────────────────────────────────────────────────────────────────

def passages_du_message(message: str) -> dict[str, str]:
    morceaux = re.split(r"^\[(P\d+)\] \([^\n]*\)\n", message, flags=re.M)
    return {morceaux[i]: morceaux[i + 1].strip() for i in range(1, len(morceaux) - 1, 2)}


def ou(message, aiguille):
    """L'identifiant du premier passage montré qui contient l'aiguille."""
    return next((pid for pid, t in passages_du_message(message).items()
                 if K.normaliser(aiguille) in K.normaliser(t)), "P?")


L3 = ANNUEL[2]
L5 = ANNUEL[4]
LISTES = [(ANNUEL[1], ["Instruments", "Therapeutics"]), (L3, ["Zeta Analyzer", "Zeta Analyzer Pro"]),
          (ANNUEL[3], ["fictimab", "fictinib"])]


def el(phrase, nom, marche, statut, segments, origine="interne", **k):
    d = dict(phrase=phrase, nom=nom, marche=marche, statut=statut, segments=list(segments), origine=origine,
             stade=k.get("stade", ""), dernier_jalon=k.get("dernier"), prochain_jalon=k.get("prochain"))
    if k.get("passage"):
        d["passage"] = k["passage"]
    return d


ELEMENTS = [
    el(L3, "Zeta Analyzer", "hospital laboratories", "vendu", ["Instruments"]),
    el(L3, "Zeta Analyzer Pro", "hospital laboratories", "vendu", ["Instruments"]),
    el(COMMUNIQUE[2], "Zeta Analyzer 2", "hospital laboratories", "vendu", ["Instruments"],
       dernier={"libelle": "premières livraisons", "date": "October 2026"}),
    el(L5, "Fictimab", "moderate asthma", "en_developpement", ["Therapeutics"], stade="Phase 3"),
    el(L5, "Fictimab", "chronic urticaria", "en_developpement", ["Therapeutics"], stade="Phase 2"),
    el(ANNUEL[5], "Fictinib", "psoriasis", "en_developpement", ["Therapeutics"], stade="Phase 2"),
    el(COMMUNIQUE[1], "Omega Diagnostics", None, "accord_non_conclu", ["Instruments"], origine="acquisition",
       prochain={"libelle": "clôture", "date": "first half of 2027"}),
]
NON_NOMMES = {"nombre": 3, "phrase": ANNUEL[6]}


class Simule:
    """Répond aux deux lectures (reconnues à leur consigne) : les énumérations, puis les éléments. `elements` /
    `listes` / `non_nommes` remplacent la table ; `brut` impose une réponse ; `echec` lève."""

    def __init__(self, elements=None, listes=None, non_nommes=NON_NOMMES, brut=None, echec=None):
        self.elements = ELEMENTS if elements is None else elements
        self.listes = LISTES if listes is None else listes
        self.non_nommes, self.brut, self.echec, self.appels = non_nommes, brut or {}, echec, []

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        quoi = "listes" if "ÉNUMÉRATIONS" in consigne else "elements"
        self.appels.append((quoi, modele, message))
        if self.echec is not None:
            raise self.echec
        if quoi in self.brut:
            return self.brut[quoi], Depense(modeles_usd=COUT)
        if quoi == "listes":
            return {"listes": [{"passage": ou(message, ph), "phrase": ph, "noms": noms} for ph, noms in self.listes]}, \
                Depense(modeles_usd=COUT)
        out = {"elements": [{**e, "passage": e.get("passage") or ou(message, e["phrase"])} for e in self.elements]}
        if self.non_nommes:
            out["non_nommes"] = {**self.non_nommes, "passage": ou(message, self.non_nommes["phrase"])}
        return out, Depense(modeles_usd=COUT)


class EchecAvecDepense(RuntimeError):
    def __init__(self, motif):
        super().__init__(motif)
        self.depense = Depense(modeles_usd=0.002)


async def _relever(modele, *, avec_documents=True, cpt="defaut", referentiel_=None):
    d = await depot_fictif(avec_documents)
    c = comptes() if cpt == "defaut" else cpt
    return await C.relever(d, emetteur=EMETTEUR, comptes=c, modele=modele, le=LE, referentiel_=referentiel_)


def relever(modele=None, **k):
    m = modele or Simule()
    carte, exc = run(_relever(m, **k))
    return carte, m, exc


def elt(carte, nom, marche=""):
    if carte is None:
        return None
    return next((e for e in carte.elements if e.cle() == (_forme(nom), _forme(marche))), None)


def _forme(t):
    from app.modules.carte import coeur
    return coeur.forme(t)


def liste(carte, nom):
    return next((e for e in (carte.listes if carte else ()) if _forme(e.nom) == _forme(nom)), None)


# ── [G2] la société fictive traverse ─────────────────────────────────────────────────────────────────

carte, sim, exc = relever()
check(carte is not None and carte.statut_lecture == C.LUE and not carte.refus,
      "[G2] fictif : la carte est relevée, sans refus", repr(exc) if exc else str(carte and carte.refus))
noms = sorted((e.nom, e.marche) for e in (carte.elements if carte else ()))
check(len(noms) == 7, "[G2] fictif : sept éléments × marchés", str(noms))
check(elt(carte, "Fictimab", "moderate asthma") and elt(carte, "Fictimab", "chronic urticaria"),
      "[G2] fictif : une molécule dans deux indications fait deux lignes sous le même nom", str(noms))
om = elt(carte, "Omega Diagnostics")
check(om is not None and om.statut == C.ACCORD_NON_CONCLU and om.origine == "acquisition"
      and om.prochain_jalon and om.prochain_jalon.date == "first half of 2027",
      "[G2] fictif : l'accord non conclu, son origine et son prochain jalon", str(om))
check(carte is not None and carte.non_nommes is not None and carte.non_nommes.nombre == 3
      and "three additional preclinical programs" in carte.non_nommes.piece.libelle,
      "[G2] fictif : la plateforme compte trois programmes non nommés, avec sa pièce")
z2 = elt(carte, "Zeta Analyzer 2", "hospital laboratories")
check(z2 is not None and z2.segments == ("Instruments",) and z2.pieces
      and z2.pieces[0].origines["document"] == "doc-communique",
      "[G2] fictif : la génération suivante, lue dans le communiqué le plus récent", str(z2))
check(sim.appels and [a[0] for a in sim.appels] == ["listes", "elements"],
      "[G2] deux lectures distinctes : les énumérations, puis les éléments", str([a[0] for a in sim.appels]))

# ── [G3] exhaustivité ────────────────────────────────────────────────────────────────────────────────

check(carte is not None and not carte.non_couverts(),
      "[G3] fictif complet : aucun élément des listes de la société sans couverture",
      str([e.nom for e in carte.non_couverts()]) if carte else "")
segs = [e for e in (carte.listes if carte else ()) if e.source == C.SEGMENT_PUBLIE]
check(sorted(e.membre for e in segs) == ["Instruments", "Therapeutics"],
      "[G3] les segments publiés viennent des comptes (M4), relevés par le code", str(segs))
th = [e for e in (carte.listes if carte else ()) if e.source == C.LISTE_DU_DOCUMENT and e.nom == "Therapeutics"]
check(th and th[0].couvert_par, "[G3] un nom de liste qui désigne un segment publié est couvert par les lignes rattachées",
      str(th))
check(liste(carte, "fictinib") is not None and liste(carte, "fictinib").source == C.LISTE_DU_DOCUMENT
      and liste(carte, "fictinib").piece is not None,
      "[G3] un nom des énumérations de la société, avec sa pièce")

sans_fictinib = [e for e in ELEMENTS if e["nom"] != "Fictinib"]
c2, _, exc = relever(Simule(elements=sans_fictinib))
check(c2 is not None and [e.nom for e in c2.non_couverts()] == ["fictinib"],
      "[G3] un élément oublié par la carte est nommé « non couvert »",
      repr(exc) if exc else str([e.nom for e in c2.non_couverts()]) if c2 else "")

sans_thera = [{**e, "segments": []} if "Therapeutics" in e["segments"] else e for e in ELEMENTS]
c3, _, _ = relever(Simule(elements=sans_thera))
check(c3 is not None and any(e.source == C.SEGMENT_PUBLIE and e.membre == "Therapeutics" for e in c3.non_couverts()),
      "[G3] un segment publié sans aucune ligne rattachée est nommé « non couvert »",
      str([e.nom for e in c3.non_couverts()]) if c3 else "")
check(c3 is not None and any("Fictimab" in s and "aucun segment" in s for s in c3.signaux),
      "[G3] un élément rattaché à aucun segment publié est signalé", str(c3.signaux) if c3 else "")

c4, _, _ = relever(cpt=None)
check(c4 is not None and not any(e.source == C.SEGMENT_PUBLIE for e in c4.listes)
      and not any("aucun segment" in s for s in c4.signaux),
      "[G3] sans comptes : aucun segment à couvrir, rien de signalé à tort")

# ── [G5] pièces et vérifications ─────────────────────────────────────────────────────────────────────

check(carte is not None and all(e.pieces and e.pieces[0].origines.get("piece") and e.pieces[0].origines.get("lignes")
                                for e in carte.elements),
      "[G5] chaque élément a sa pièce citée par M3 (identifiant, lignes)")

c5, _, _ = relever(Simule(elements=[{**ELEMENTS[3], "marche": "severe asthma"}, *ELEMENTS[4:]]))
f = elt(c5, "Fictimab", "")
check(f is not None and any("severe asthma" in s and "retiré" in s for s in c5.signaux),
      "[G5] un marché non recopié du passage est retiré et signalé", str(c5 and c5.signaux))

c6, _, _ = relever(Simule(elements=[*ELEMENTS, el(L3, "Zeta Analyzer Max", None, "vendu", ["Instruments"])]))
check(c6 is not None and any("Zeta Analyzer Max" in r and "pas écrit" in r for r in c6.refus) and len(c6.elements) == 7,
      "[G5] un nom inventé est refusé, les autres gardés", str(c6 and c6.refus))

c7, _, _ = relever(Simule(elements=[*ELEMENTS, el("Fictimab is approved in all indications.", "Fictimab",
                                                    None, "vendu", ["Therapeutics"], passage="P1")]))
check(c7 is not None and any("phrase n'est pas dans le passage" in r for r in c7.refus),
      "[G5] une phrase paraphrasée est refusée", str(c7 and c7.refus))

c8, _, _ = relever(Simule(elements=[*ELEMENTS, {**ELEMENTS[0], "passage": "P99"}]))
check(c8 is not None and any("passage inconnu" in r for r in c8.refus),
      "[G5] un passage inconnu est refusé", str(c8 and c8.refus))

c9, _, _ = relever(Simule(elements=[*ELEMENTS, {**ELEMENTS[5], "statut": "approuve"}]))
check(c9 is not None and any("statut hors de la liste" in r for r in c9.refus),
      "[G5] un statut hors de la liste est refusé", str(c9 and c9.refus))

c10, _, _ = relever(Simule(listes=[*LISTES, (ANNUEL[3], ["fictimab", "fictozumab"])]))
check(c10 is not None and any("fictozumab" in r and "pas écrit" in r for r in c10.refus)
      and liste(c10, "fictozumab") is None,
      "[G5] un nom de liste non écrit dans la phrase est refusé", str(c10 and c10.refus))

c11, _, _ = relever(Simule(brut={"elements": {"rien": []}}))
check(c11 is not None and c11.statut_lecture == C.LUE and any("« elements »" in r for r in c11.refus),
      "[G5] une réponse hors contrat ne fait pas tomber la carte (#128)", str(c11 and c11.refus))

# ── [G6] rien n'est compté deux fois ─────────────────────────────────────────────────────────────────

c12, _, _ = relever(Simule(elements=[*ELEMENTS[:6], {**ELEMENTS[6], "segments": ["Instruments", "Therapeutics"]}]))
check(c12 is not None and any("Omega" in r and "même axe" in r for r in c12.refus) and elt(c12, "Omega Diagnostics") is None,
      "[G6] deux segments du même axe : l'élément serait compté deux fois — refusé", str(c12 and c12.refus))

c13, _, _ = relever(Simule(elements=[{**ELEMENTS[0], "segments": ["Diagnostics"]}, *ELEMENTS[1:]]))
check(c13 is not None and any("Diagnostics" in s and "non publié" in s for s in c13.signaux)
      and getattr(elt(c13, "Zeta Analyzer", "hospital laboratories"), "segments", None) == (),
      "[G6] un segment non publié par la société est retiré et signalé", str(c13 and c13.signaux))

c14, _, _ = relever(Simule(elements=[*ELEMENTS, {**ELEMENTS[3], "nom": "FICTIMAB"}]))
check(c14 is not None and len(c14.elements) == 7,
      "[G6] le même élément × marché relevé deux fois fait une seule ligne", str(c14 and len(c14.elements)))

# ── [G11] dépense, échec, empreinte ─────────────────────────────────────────────────────────────────

check(carte is not None and abs(carte.depense.modeles_usd - 2 * COUT) < 1e-9,
      "[G11] la dépense des deux lectures est portée par la carte", str(carte and carte.depense))
c15, _, _ = relever(Simule(echec=EchecAvecDepense("délai dépassé")))
check(c15 is not None and c15.statut_lecture == C.EN_ECHEC and "délai dépassé" in c15.raison
      and abs(c15.depense.modeles_usd - 0.002) < 1e-9,
      "[G11] un échec du modèle est nommé, sa dépense comptée", str(c15))
m16 = Simule()
c16, _, _ = relever(m16, avec_documents=False)
check(c16 is not None and c16.statut_lecture == C.SANS_PASSAGE and not m16.appels and "aucun document" in c16.raison,
      "[G11] sans document : aucun appel au modèle, la raison est dite", str(c16))
e = C.empreinte(carte) if carte else ()
check(carte is not None and carte.modele in e and LE in e and "doc-xbrl" in e,
      "[G11] le modèle, la date et les comptes lus entrent dans l'empreinte", str(e))

# ── [G13] vocabulaire standard ───────────────────────────────────────────────────────────────────────

INTERDITS = ("classeur", "archétype", "archetype", "horloge", "chemise", "framework", "maillon", "socle", "gabarit")
consignes = " ".join(ref()["lecture"][k] for k in ("consigne_listes", "consigne_elements")).casefold()
check(not [m for m in INTERDITS if m in consignes], "[G13] aucun mot maison dans les consignes",
      str([m for m in INTERDITS if m in consignes]))

# ── [R] paramètres ───────────────────────────────────────────────────────────────────────────────────

def refuse(muter):
    r = ref()
    muter(r)
    _, _, exc = relever(referentiel_=r)
    return isinstance(exc, C.ReferentielInvalide)

check(refuse(lambda r: r["lecture"].__setitem__("expressions", [])), "[R] paramètres refusés : aucune expression")
check(refuse(lambda r: r["lecture"].__setitem__("consigne_elements", r["lecture"]["consigne_elements"].replace(
    "accord_non_conclu", "accord"))), "[R] paramètres refusés : la consigne ne nomme pas un statut")
check(refuse(lambda r: r["lecture"].pop("passages_max")), "[R] paramètres refusés : plafond de passages absent")
check(_forme("Compute &amp; Networking") == _forme("compute & networking"),
      "[R] forme comparable : l'esperluette encodée vaut l'esperluette")

sys.exit(b.summary())
