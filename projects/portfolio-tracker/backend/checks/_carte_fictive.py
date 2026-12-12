"""La société fictive de la carte (M6) et le modèle simulé — DÉTENTEUR UNIQUE, partagé par `check_carte.py` (lots 1
et 2) et `check_carte_dossier.py` (lot 3). Sans base, sans réseau, sans dépense.

Deux segments publiés (Instruments, Therapeutics) ; un rapport annuel et un communiqué ; un métier vendu et sa
génération suivante, deux molécules dans trois indications, une plateforme, un accord non conclu. Le modèle simulé
reconnaît chaque lecture à sa consigne (énumérations, éléments, classement, relecteur).
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import contrat as C  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402

EMETTEUR = "FICTIVE-CARTE"
LE = "2026-12-12"
COUT = 0.003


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


# Le classement attendu de la société fictive (L1… dans l'ordre de la carte) : (nom, marché) → traitement,
# rattachement (nom, marché), découpage.
CLASSEMENT = {
    ("Zeta Analyzer", "hospital laboratories"): ("ligne_propre", None, "produit"),
    ("Zeta Analyzer Pro", "hospital laboratories"): ("rattachee", ("Zeta Analyzer", "hospital laboratories"), ""),
    ("Zeta Analyzer 2", "hospital laboratories"): ("rattachee", ("Zeta Analyzer", "hospital laboratories"), ""),
    ("Fictimab", "moderate asthma"): ("ligne_propre", None, "produit"),
    ("Fictimab", "chronic urticaria"): ("ligne_propre", None, "produit"),
    ("Fictinib", "psoriasis"): ("ligne_propre", None, "produit"),
    ("Omega Diagnostics", ""): ("ligne_propre", None, "produit"),
}
DEBATS = [{"question": "Le Zeta Analyzer 2 remplace-t-il le Zeta Analyzer chez les laboratoires ?",
           "lignes": [("Zeta Analyzer", "hospital laboratories"), ("Zeta Analyzer 2", "hospital laboratories")],
           "phrase": COMMUNIQUE[2]}]


def lignes_du_message(message: str) -> dict[tuple[str, str], str]:
    """(nom, marché) → L… tels que montrés au classement ou au relecteur."""
    out = {}
    for lid, nom, marche in re.findall(r"^\[(L\d+)\] (.+?) — marché : (.+?) — ", message, flags=re.M):
        out[(_forme(nom), _forme("" if marche == "non nommé" else marche))] = lid
    return out


def classement_simule(message, table, debats):
    ids = lignes_du_message(message)
    cl = []
    for (nom, marche), (t, vers, dec) in table.items():
        lid = ids.get((_forme(nom), _forme(marche)))
        if lid is None:
            continue
        cl.append({"ligne": lid, "traitement": t, "decoupe": dec or None, "motif": f"motif de {nom}",
                   "rattachee_a": ids.get((_forme(vers[0]), _forme(vers[1])), "L?") if vers else None})
    return {"classement": cl, "debats": [
        {"question": d["question"], "lignes": [ids.get((_forme(n), _forme(m)), "L?") for n, m in d["lignes"]],
         "passage": d.get("passage") or ou(message, d["phrase"]), "phrase": d["phrase"]} for d in debats]}


def relecteur_juste(message):
    """Un relecteur simulé qui connaît la vraie carte : il relève ce qui s'en écarte."""
    vrais = {(_forme(n), _forme(m)) for n, m in CLASSEMENT}
    montres = lignes_du_message(message)
    noms_montres = {k[0] for k in montres}
    rem = []
    for n, m in CLASSEMENT:
        if _forme(n) not in noms_montres and K.normaliser(n) in K.normaliser(message):
            rem.append({"nature": "oubli", "ligne": None, "nom": n, "motif": "nommé dans une pièce"})
    for (n, m), lid in montres.items():
        if (n, m) not in vrais and any(v[0] == n for v in vrais):
            nature = "double_compte" if m == "" else "marche_non_soutenu"
            rem.append({"nature": nature, "ligne": lid, "nom": None, "motif": "écart à la pièce"})
    return {"remarques": rem}


class Simule:
    """Répond aux deux lectures (reconnues à leur consigne) : les énumérations, puis les éléments. `elements` /
    `listes` / `non_nommes` remplacent la table ; `brut` impose une réponse ; `echec` lève."""

    def __init__(self, elements=None, listes=None, non_nommes=NON_NOMMES, brut=None, echec=None, classement=None,
                 debats=None, relecteur=relecteur_juste, echec_sur=None):
        self.elements = ELEMENTS if elements is None else elements
        self.listes = LISTES if listes is None else listes
        self.classement = CLASSEMENT if classement is None else classement
        self.debats = DEBATS if debats is None else debats
        self.relecteur = relecteur
        self.non_nommes, self.brut, self.echec, self.appels = non_nommes, brut or {}, echec, []
        self.echec_sur = echec_sur

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        quoi = ("listes" if "ÉNUMÉRATIONS" in consigne else "classement" if "décidez son traitement" in consigne
                else "relecture" if "directeur de la recherche" in consigne else "elements")
        self.appels.append((quoi, modele, message, consigne))
        if self.echec is not None and self.echec_sur in (None, quoi):
            raise self.echec
        if quoi in self.brut:
            return self.brut[quoi], Depense(modeles_usd=COUT)
        if quoi == "classement":
            return classement_simule(message, self.classement, self.debats), Depense(modeles_usd=COUT)
        if quoi == "relecture":
            return self.relecteur(message), Depense(modeles_usd=COUT)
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
