"""La société fictive de la carte (M6) et le modèle simulé — DÉTENTEUR UNIQUE, partagé par `check_carte.py`,
`check_carte_dossier.py`, `check_carte_api.py` et `check_carte_persist.py`. Sans base, sans réseau, sans dépense.

Lot 4b (contrat 2.0.0) : le modèle simulé répond aux étapes du parcours v6, reconnues à leur consigne (métiers,
métier manquant, découpage, inventaire, classement, débats, énumérations, relecteur).

La société : deux secteurs publiés (Instruments, Therapeutics). Instruments est publié par deux sous-marchés
(Hospital Laboratories, Research Institutes) ; ses analyseurs sont des générations d'une même gamme ; une acquisition
non conclue (Omega Diagnostics). Therapeutics se prévoit produit par produit : une molécule en phase 3 et en phase 2
dans deux indications, une en phase 2, une acquisition signée qui apporte un produit vendu (sigmacept), une
plateforme de recherche amont.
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
AXE = "secteurs"


def run(coro):
    try:
        return asyncio.run(coro), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        print(f"  (exception : {exc!r})")
        return None, exc


# ── La société fictive : ses comptes (deux secteurs publiés) et ses documents ──────────────────────

def comptes_deux(secteurs=("North America", "Europe"), activites=("Instruments", "Therapeutics")):
    """Deux découpages publiés (référentiel 2.4.0) : secteurs opérationnels par zones, ventilation par produits."""
    cellules = tuple(m4.CelluleVentilee(axe=a, ligne="chiffre_affaires", membre=m, libelle=m, periode="FY2025",
                                        valeur=100.0, origine="publie", parent="", concept="Revenues",
                                        document="doc-xbrl", depot="0000-25")
                     for a, ms in (("secteurs", secteurs), ("activites", activites)) for m in ms)
    v = m4.Ventilation(statut=m4.VENTILEE, axes=("secteurs", "activites"), cellules=cellules,
                       decoupages=(m4.Decoupage(axe="secteurs", id="d1", membres=tuple(secteurs), motif="fictif"),
                                   m4.Decoupage(axe="activites", id="d2", membres=tuple(activites), motif="fictif")))
    return m4.Comptes(emetteur=EMETTEUR, etat="etabli", famille=m4.Famille(
        id="generaliste", libelle="généraliste", a_un_gabarit=True, auteur="systeme", motif="fictif"),
        document="doc-xbrl", ventilation=v)


def comptes(membres=("Instruments", "Therapeutics"), axe=AXE):
    cellules = tuple(m4.CelluleVentilee(axe=axe, ligne="chiffre_affaires", membre=m, libelle=m,
                                        periode="FY2025", valeur=100.0, origine="publie", parent="",
                                        concept="Revenues", document="doc-xbrl", depot="0000-25")
                     for m in membres)
    v = m4.Ventilation(statut=m4.VENTILEE, axes=(axe,), cellules=cellules,
                       decoupages=(m4.Decoupage(axe=axe, id="d1", membres=tuple(membres), motif="fictif"),))
    return m4.Comptes(emetteur=EMETTEUR, etat="etabli", famille=m4.Famille(
        id="generaliste", libelle="généraliste", a_un_gabarit=True, auteur="systeme", motif="fictif"),
        document="doc-xbrl", ventilation=v)


ANNUEL = [
    "Rapport annuel fictif.",                                                                          # 0
    "We report two operating segments: Instruments and Therapeutics.",                                 # 1
    "Our products include the Zeta Analyzer and the Zeta Analyzer Pro, sold to hospital laboratories.",  # 2
    "Our pipeline includes fictimab and fictinib, our two product candidates.",                        # 3
    "Fictimab is in Phase 3 for moderate asthma and in Phase 2 for chronic urticaria.",                # 4
    "Fictinib entered Phase 2 for psoriasis in March 2026.",                                           # 5
    "Our platform has generated three additional preclinical programs that we have not disclosed.",    # 6
    "Rien d'autre.",                                                                                   # 7
    "We also present our sales by region: North America and Europe.",                                 # 8
]
COMMUNIQUE = [
    "Communiqué fictif.",
    "We entered into a definitive agreement to acquire Omega Diagnostics, expected to close in the first half of 2027.",
    "The Zeta Analyzer 2 began shipping to hospital laboratories in October 2026.",
    "Instruments revenue is reported for two end markets: Hospital Laboratories and Research Institutes.",
    "We signed a definitive agreement to acquire Sigma Therapeutics and its marketed product sigmacept for gout, "
    "expected to close in 2027.",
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


# ── Ce que le modèle simulé lit dans les messages ─────────────────────────────────────────────────────

def passages_du_message(message: str) -> dict[str, str]:
    morceaux = re.split(r"^\[([PS]\d+)\] \([^\n]*\)\n", message, flags=re.M)
    return {morceaux[i]: morceaux[i + 1].strip() for i in range(1, len(morceaux) - 1, 2)}


def ou(message, aiguille):
    """L'identifiant du premier passage montré qui contient l'aiguille."""
    return next((pid for pid, t in passages_du_message(message).items()
                 if K.normaliser(aiguille) in K.normaliser(t)), "P?")


def ligne_id(message, texte):
    """L'identifiant (L…) de la première ligne de la carte montrée qui contient `texte`."""
    m = re.search(r"^\[(L\d+)\][^\n]*" + re.escape(texte), message, flags=re.M)
    return m.group(1) if m else "L?"


def entrees_du_message(message):
    """E… → (nom, marché) tels que montrés au classement."""
    return {i: (n.strip(), m.strip()) for i, n, m in
            re.findall(r"^- (E\d+) \[[^\]]*\] (.+?)(?: \(autres noms : [^)]*\))? × (.+?) \(", message, flags=re.M)}


def lignes_du_message(message: str) -> dict[tuple[str, str], str]:
    """(nom, marché) → L… des éléments tels que montrés au relecteur."""
    out = {}
    for lid, nom, marche in re.findall(r"^\[(L\d+)\] (.+?) — marché : (.+?) — ", message, flags=re.M):
        out[(_forme(nom), _forme("" if marche == "non nommé" else marche))] = lid
    return out


def _forme(t):
    from app.modules.carte import coeur
    return coeur.forme(t)


# ── Les réponses justes, étape par étape ──────────────────────────────────────────────────────────────

METIERS = [
    {"nom": "Instruments", "phrase": ANNUEL[1], "statut": "vendu", "anciens_noms": [], "segments": ["Instruments"]},
    {"nom": "Therapeutics", "phrase": ANNUEL[1], "statut": "vendu", "anciens_noms": [], "segments": ["Therapeutics"]},
]
DECOUPAGE = [
    {"nom": "Instruments", "decoupage": "sous_marches", "motif": "la société publie deux marchés",
     "sous_marches": [{"nom": "Hospital Laboratories", "phrase": COMMUNIQUE[3]},
                      {"nom": "Research Institutes", "phrase": COMMUNIQUE[3]}]},
    {"nom": "Therapeutics", "decoupage": "produits", "motif": "chaque molécule a sa demande", "sous_marches": []},
]


def el(metier, nom, marche, phrase, statut, stade=None, origine="interne", autres_noms=()):
    return {"metier": metier, "nom": nom, "autres_noms": list(autres_noms), "marche": marche, "phrase": phrase,
            "statut": statut, "stade": stade, "origine": origine}


INVENTAIRE = [
    el("Instruments", "Zeta Analyzer", "hospital laboratories", ANNUEL[2], "vendu"),
    el("Instruments", "Zeta Analyzer 2", "hospital laboratories", COMMUNIQUE[2], "vendu"),
    el("Instruments", "Omega Diagnostics", None, COMMUNIQUE[1], "accord_non_conclu", origine="acquisition"),
    el("Therapeutics", "Fictimab", "moderate asthma", ANNUEL[4], "en_developpement", "Phase 3"),
    el("Therapeutics", "Fictimab", "chronic urticaria", ANNUEL[4], "en_developpement", "Phase 2"),
    el("Therapeutics", "Fictinib", "psoriasis", ANNUEL[5], "en_developpement", "Phase 2"),
    el("Therapeutics", "sigmacept", "gout", COMMUNIQUE[4], "accord_non_conclu", origine="acquisition"),
    el("Therapeutics", "preclinical programs", None, ANNUEL[6], "plateforme"),
]
# Le classement en champs fixes, par (nom, marché) de l'inventaire.
CHAMPS = {
    ("Zeta Analyzer", "hospital laboratories"): {"produit": "Zeta Analyzer", "quoi": "diagnostics", "precision": "hospital"},
    ("Zeta Analyzer 2", "hospital laboratories"): {"produit": "Zeta Analyzer", "quoi": "diagnostics", "precision": "hospital"},
    ("Omega Diagnostics", "None"): {"produit": "Omega Diagnostics"},
    ("Fictimab", "moderate asthma"): {"produit": "Fictimab", "quoi": "asthma", "precision": "moderate"},
    ("Fictimab", "chronic urticaria"): {"produit": "Fictimab", "quoi": "urticaria", "precision": "chronic"},
    ("Fictinib", "psoriasis"): {"produit": "Fictinib", "quoi": "psoriasis"},
    ("sigmacept", "gout"): {"produit": "sigmacept", "quoi": "gout"},
    ("preclinical programs", "None"): {"produit": "preclinical programs"},
}
DEBATS = [{"question": "Le Zeta Analyzer 2 déplace-t-il les ventes entre les deux marchés publiés ?",
           "lignes": ["sous-marché « Hospital Laboratories »", "sous-marché « Research Institutes »"],
           "phrase": COMMUNIQUE[2],
           # contrat 2.1.0 : le point d'arrivée, en gestes (lignes désignées comme ci-dessus, traduites en L…)
           "arrivee": [{"geste": "creer", "ligne": "Zeta Analyzer", "vers": "métier « Instruments »"}]}]
# Contrat 2.1.0 : un axe de suivi (un type de client suivi à travers les lignes, sans en faire une).
AXES = [{"angle": "type de client", "nom": "hospital laboratories", "parametre": "part des ventes d'instruments",
         "lignes": ["sous-marché « Hospital Laboratories »"], "effet": "module la croissance du sous-marché",
         "phrase": COMMUNIQUE[2]}]
LISTES = [(ANNUEL[1], ["Instruments", "Therapeutics"]), (ANNUEL[2], ["Zeta Analyzer", "Zeta Analyzer Pro"]),
          (ANNUEL[3], ["fictimab", "fictinib"])]

# La carte juste (ce que le relecteur simulé connaît) : les éléments (nom, marché composé par le code) et leur décision.
VRAIE = {
    ("Zeta Analyzer", "diagnostics [hospital]"): C.DANS_SON_METIER,
    ("Omega Diagnostics", ""): C.DANS_SON_METIER,
    ("Fictimab", "asthma [moderate]"): C.LIGNE_PROPRE,
    ("Fictimab", "urticaria [chronic]"): C.LIGNE_PROPRE,
    ("Fictinib", "psoriasis"): C.LIGNE_PROPRE,
    ("sigmacept", "gout"): C.LIGNE_PROPRE,
    ("preclinical programs", ""): C.EN_PLATEFORME,
}


def relecteur_juste(message):
    """Un relecteur simulé qui connaît la vraie carte : il relève ce qui s'en écarte."""
    vrais = {(_forme(n), _forme(m)) for n, m in VRAIE}
    montres = lignes_du_message(message)
    noms_montres = {k[0] for k in montres}
    rem = []
    for n, m in VRAIE:
        if _forme(n) not in noms_montres and K.normaliser(n) in K.normaliser(message):
            rem.append({"nature": "oubli", "ligne": None, "nom": n, "motif": "nommé dans une pièce"})
    for (n, m), lid in montres.items():
        if (n, m) not in vrais and any(v[0] == n for v in vrais):
            nature = "double_compte" if m == "" else "marche_non_soutenu"
            rem.append({"nature": nature, "ligne": lid, "nom": None, "motif": "écart à la pièce"})
    return {"remarques": rem}


ETAPES = (("ÉNUMÉRATIONS", "listes"), ("directeur de la recherche", "relecture"), ("Dressez la liste de ses MÉTIERS", "metiers"),
          ("ne relèvent d'AUCUN", "metier_manquant"), ("choisissez comment le prévoir", "decoupage"),
          ("DÉTAILLÉ ou GAMMES", "inventaire"), ("CLASSEZ", "classement"), ("DÉBATS", "debats"),
          ("AXES DE SUIVI", "axes"))


def etape(consigne):
    return next((q for marque, q in ETAPES if marque in consigne), "inconnue")


class Simule:
    """Répond à chaque étape (reconnue à sa consigne) par la réponse juste de la société fictive. Les tables se
    remplacent : `metiers`, `decoupage`, `inventaire` (une liste, ou deux pour deux lectures différentes), `champs`,
    `candidats`, `debats`, `axes`, `listes`, `relecteur`. `brut` : {étape: réponse} imposée ; `corrige` : {étape: réponse,
    ou fonction du message} rendue au tour de correction ; `echec` (lève, sur `echec_sur` ou toute étape)."""

    def __init__(self, metiers=None, decoupage=None, inventaire=None, champs=None, candidats=None, debats=None,
                 listes=None, axes=None, relecteur=relecteur_juste, brut=None, corrige=None, echec=None, echec_sur=None):
        self.metiers = METIERS if metiers is None else metiers
        self.decoupage = DECOUPAGE if decoupage is None else decoupage
        inv = INVENTAIRE if inventaire is None else inventaire
        self.inventaires = inv if inv and isinstance(inv[0], list) else [inv, inv]
        self.champs = CHAMPS if champs is None else champs
        self.candidats = candidats or []
        self.debats = DEBATS if debats is None else debats
        self.axes = AXES if axes is None else axes
        self.listes = LISTES if listes is None else listes
        self.relecteur = relecteur
        self.brut, self.corrige, self.echec, self.echec_sur = brut or {}, corrige or {}, echec, echec_sur
        self.appels = []
        self._inventaire = 0

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        q = etape(consigne)
        correction = "Ces entrées sont refusées" in message
        self.appels.append((q, modele, message, consigne))
        if self.echec is not None and self.echec_sur in (None, q):
            raise self.echec
        if correction and q in self.corrige:
            r = self.corrige[q]
            return (r(message) if callable(r) else r), Depense(modeles_usd=COUT)
        if q in self.brut:
            return self.brut[q], Depense(modeles_usd=COUT)
        return self.repondre(q, message, correction), Depense(modeles_usd=COUT)

    def repondre(self, q, message, correction):
        if q == "relecture":
            return self.relecteur(message)
        if q == "listes":
            return {"listes": [{"passage": ou(message, ph), "phrase": ph, "noms": noms} for ph, noms in self.listes]}
        if q == "metiers":
            return {"metiers": [{**m, "passage": m.get("passage") or ou(message, m["phrase"])} for m in self.metiers]}
        if q == "metier_manquant":
            return {"candidats": [{**c, "produits": [{**p, "passage": p.get("passage") or ou(message, p["phrase"])}
                                                     for p in c["produits"]]} for c in self.candidats]}
        if q == "decoupage":
            return {"metiers": [{**m, "sous_marches": [{**s, "passage": s.get("passage") or ou(message, s["phrase"])}
                                                       for s in m.get("sous_marches") or []]} for m in self.decoupage]}
        if q == "inventaire":
            k = 0 if correction else self._inventaire
            if not correction:
                self._inventaire += 1
            inv = self.inventaires[min(k, len(self.inventaires) - 1)]
            return {"elements": [{**e, "passage": e.get("passage") or ou(message, e["phrase"])} for e in inv]}
        if q == "classement":
            out = []
            for i, (nom, marche) in entrees_du_message(message).items():
                c = self.champs.get((nom, marche))
                if c is not None:
                    out.append({"id": i, "autres_noms": [], "quoi": "", "precision": "", "moment": "", "ou": "", **c})
            return {"entrees": out}
        if q == "debats":
            return {"debats": [{"question": d["question"], "lignes": [ligne_id(message, x) for x in d["lignes"]],
                                "passage": d.get("passage") or ou(message, d["phrase"]), "phrase": d["phrase"],
                                **({"arrivee": [{**g, "ligne": ligne_id(message, g["ligne"]),
                                                 **({"vers": ligne_id(message, g["vers"])} if g.get("vers") else {})}
                                                for g in d["arrivee"]]} if "arrivee" in d else {})}
                               for d in self.debats]}
        if q == "axes":
            return {"axes": [{**a, "lignes": [ligne_id(message, x) for x in a["lignes"]],
                              "passage": a.get("passage") or ou(message, a["phrase"])} for a in self.axes]}
        return {}


class EchecAvecDepense(RuntimeError):
    def __init__(self, motif):
        super().__init__(motif)
        self.depense = Depense(modeles_usd=0.002)


async def _relever(modele, *, avec_documents=True, cpt="defaut", referentiel_=None, depot=None, fiche=None,
                   documents_demandes=None):
    d = depot if depot is not None else await depot_fictif(avec_documents)
    c = comptes() if cpt == "defaut" else cpt
    return await C.relever(d, emetteur=EMETTEUR, comptes=c, modele=modele, le=LE, referentiel_=referentiel_,
                           fiche=fiche, documents_demandes=documents_demandes)


def relever(modele=None, **k):
    m = modele or Simule()
    carte, exc = run(_relever(m, **k))
    return carte, m, exc


def elt(carte, nom, marche=""):
    if carte is None:
        return None
    # par le marché AFFICHÉ (précision comprise) : la clé, elle, ne porte pas la précision
    return next((e for e in carte.elements if (_forme(e.nom), _forme(e.marche)) == (_forme(nom), _forme(marche))), None)


def metier(carte, nom):
    return next((m for m in (carte.metiers if carte else ()) if _forme(m.nom) == _forme(nom)), None)


def liste(carte, nom):
    return next((e for e in (carte.listes if carte else ()) if _forme(e.nom) == _forme(nom)), None)
