"""Contrôle du module « Carte des sources de profit » (M6) — refondu au lot 4b (contrat 2.0.0, parcours v6) : une
garde par règle de code. Sans base, sans réseau, sans dépense : le modèle est SIMULÉ (il répond ce qu'un lecteur
répondrait, ou se trompe exprès). Acceptation : `roadmap/V3/M6-carte-sources-profit.md` §5 lot 4b. Rougi par
`negatif_carte.sh`.

  [P1]  métiers : d'après les documents de synthèse, vérifiés mot pour mot ; un segment du plancher qu'aucun métier ne
        reprend est ajouté par le code ; un segment inconnu est retiré ; un statut hors liste est refusé ; un tour de
        correction rattrape une phrase mal recopiée (journal)
  [P2]  métier manquant : seulement s'il y a des pages produits ; un candidat est cartographié jusqu'au bout,
        jamais un métier vendu ; un candidat qui est déjà un métier est ignoré
  [P3a] découpage : sous-marchés vérifiés ; moins de deux vérifiés → en bloc ; découpage inconnu → en bloc
  [P3b] inventaire : deux lectures, union, écarts listés ; un métier relevé comme élément est retiré ; phrase, nom,
        marché non écrits ou statut hors liste → refusés et nommés
  [P3c] classement en champs fixes : un produit sous deux noms fait un élément ; une entrée moins précise se fond dans
        le seul groupe compatible ; entrée oubliée nommée ; produit non écrit → nom de l'entrée ; accord vérifié sur
        la phrase (sinon en développement)
  [P3d] stade relevé par le code dans une phrase qui nomme le produit, le stade et le marché
  [P4]  la structure décide : métier par produits → vendu, phase 2+, accord vérifié en ligne, le reste en plateforme ;
        par sous-marchés ou en bloc → aucune ligne de produit ; un élément sans métier n'est jamais deviné ; un produit
        sans marché déjà porté par ses lignes est fondu
  [G7]  débats : lignes désignées par identifiant, phrase recopiée et citée par M3, au plus `debats_max` ; leur échec
        laisse la carte lue
  [A]   point d'arrivée d'un débat (contrat 2.1.0) : gestes typés appliqués par le code à une copie des lignes ;
        un geste qui ne s'applique pas est refusé et nommé ; [X] axes de suivi : sans plafond, lignes du modèle
        seulement, phrase citée, leur échec laisse la carte lue ; [Z] la zone n'est jamais l'identité d'une ligne
  [R]   vos corrections (contrat 2.2.0, lot 5a) : retirer, rattacher, trois niveaux au plus ; rejeu geste par geste
        (appliqué, déjà acquis, conflit nommé qui n'arrête pas les suivants) ; un débat ne retire pas
  [G3]  contrôle contre les énumérations : segments couverts par les métiers, noms par les éléments, leurs autres noms
        et les métiers ; un sigle ne couvre qu'un nom égal ; un produit oublié est nommé « non couvert »
  [G5]  chaque élément, métier et sous-marché a sa pièce citée par M3 ; une citation refusée est nommée
  [G11] dépense de chaque appel portée ; un échec du modèle nomme son étape et compte sa dépense ; sans passage, aucun
        appel ; modèle, date et comptes dans l'empreinte ; toutes les lectures sur un même modèle Flash
  [G13] vocabulaire standard dans les consignes
  [R]   paramètres incohérents refusés à la lecture
  [G8]  relecteur (adapté à la forme 2.0.0) ; [G4] deux passages comparés sur les lignes
  [L4]  ce qui est montré : documents demandés en entier dans la synthèse, pages produits à part (sans leurs lignes
        courtes, seulement aux étapes 2 et 3b), source non admise montrée nulle part, rapport annuel par sa section
  [V]   une carte rangée sous le contrat 1.x se relit dans la forme 2.0.0

La société fictive et ses documents sont fictifs (`_carte_fictive.py`).
"""
from __future__ import annotations

import collections
import copy
import dataclasses
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import coeur as CC  # noqa: E402
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import parcours as CP  # noqa: E402
from app.modules.carte import relecture as CR  # noqa: E402
from app.modules.carte import serialisation as CS  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "carte"

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def ref():
    return json.loads((MODULE / "referentiel.json").read_text(encoding="utf-8"))


from _carte_fictive import *  # noqa: E402,F401,F403 — la société fictive et le modèle simulé (détenteur unique)
from _carte_fictive import _forme  # noqa: E402

F = _forme


def appels(m, q):
    return [a for a in m.appels if a[0] == q]


def traitement(c, nom, marche=""):
    e = elt(c, nom, marche)
    return e.traitement if e else "absent"


# ── La société fictive traverse ──────────────────────────────────────────────────────────────────────

carte, sim, exc = relever()
check(carte is not None and carte.statut_lecture == C.LUE and not carte.refus and carte.version_contrat == C.VERSION_CONTRAT,
      "[P] fictif : la carte (contrat en cours) est relevée, sans refus", repr(exc) if exc else str(carte and carte.refus))
check([a[0] for a in sim.appels] == ["metiers", "decoupage", "inventaire", "inventaire", "classement", "debats", "axes", "listes"],
      "[P] les étapes dans l'ordre ; sans page produits, pas d'étape du métier manquant", str([a[0] for a in sim.appels]))

# ── [P1] métiers ─────────────────────────────────────────────────────────────────────────────────────

ins, the = metier(carte, "Instruments"), metier(carte, "Therapeutics")
check(ins and the and ins.origine == C.DE_LA_SYNTHESE and ins.segments == ("Instruments",) and ins.piece
      and ins.piece.libelle == ANNUEL[1] and ins.statut == C.METIER_VENDU,
      "[P1] un métier des documents de synthèse : nom, phrase citée, segments du plancher", str(ins))
c1, _, _ = relever(Simule(metiers=METIERS[:1]))
t1 = metier(c1, "Therapeutics")
check(t1 is not None and t1.origine == C.DU_PLANCHER and t1.segments == ("Therapeutics",)
      and any("Therapeutics" in s and "ajouté" in s for s in c1.signaux),
      "[P1] un segment du plancher qu'aucun métier ne reprend est ajouté par le code", str(t1))
c2, _, _ = relever(Simule(metiers=[{**METIERS[0], "segments": ["Instruments", "Software"]}, METIERS[1]]))
check(c2 is not None and getattr(metier(c2, "Instruments"), "segments", None) == ("Instruments",)
      and any("Software" in s and "retiré" in s for s in c2.signaux),
      "[P1] un segment que le plancher ne publie pas est retiré et signalé", str(c2 and c2.signaux))
c3, _, _ = relever(Simule(metiers=[{**METIERS[0], "statut": "florissant"}, METIERS[1]]))
check(c3 is not None and getattr(metier(c3, "Instruments"), "origine", None) == C.DU_PLANCHER
      and any("1 métiers" in r and "statut hors de la liste" in r for r in c3.refus),
      "[P1] un statut hors de la liste est refusé (le plancher reprend le segment)", str(c3 and c3.refus))
paraphrase = [{**METIERS[0], "phrase": "We have an Instruments segment."}, METIERS[1]]
m4c = Simule(metiers=paraphrase)
c4, _, _ = relever(m4c)
check(c4 is not None and len(appels(m4c, "metiers")) == 2 and "Ces entrées sont refusées" in appels(m4c, "metiers")[1][2]
      and "We have an Instruments segment" in appels(m4c, "metiers")[1][2] and "1 métiers : 1 refus → 1" in c4.journal
      and any("1 métiers" in r and "mot pour mot" in r for r in c4.refus),
      "[P1] une phrase paraphrasée déclenche UN tour de correction ; toujours fausse, elle est refusée et nommée",
      str(c4 and c4.journal))
m5c = Simule(metiers=paraphrase, corrige={"metiers": lambda msg: {"metiers": [
    {**x, "passage": ou(msg, x["phrase"])} for x in METIERS]}})
c5, _, _ = relever(m5c)
check(c5 is not None and "1 métiers : 1 refus → 0" in c5.journal
      and getattr(metier(c5, "Instruments"), "origine", None) == C.DE_LA_SYNTHESE
      and not c5.refus, "[P1] la correction juste est gardée", str(c5 and c5.journal))

# ── [P1] le découpage choisi par la société (référentiel 2.4.0) ─────────────────────────────────────

c_dp, s_dp, _ = relever(cpt=comptes_deux())
noms_dp = [m.nom for m in (c_dp.metiers if c_dp else ())]
msg_dp = appels(s_dp, "metiers")[0][2] if appels(s_dp, "metiers") else ""
check(c_dp is not None and "North America" not in noms_dp and "Europe" not in noms_dp
      and not [x for x in c_dp.listes if x.nom in ("North America", "Europe")]
      and "Découpage « secteurs opérationnels" in msg_dp and "Découpage « chiffre d'affaires ventilé" in msg_dp,
      "[P1] deux découpages publiés : le modèle voit les deux ; celui que ses métiers reprennent fait le plancher, "
      "l'autre n'ajoute aucun métier", f"{noms_dp} {[x.nom for x in (c_dp.listes if c_dp else ())]}")
ZONES = [{"nom": "North America", "phrase": ANNUEL[8], "statut": "vendu", "anciens_noms": [], "segments": ["North America"]},
         {"nom": "Europe", "phrase": ANNUEL[8], "statut": "vendu", "anciens_noms": [], "segments": ["Europe"]}]
c_zn, _, _ = relever(Simule(metiers=ZONES, decoupage=[]), cpt=comptes_deux())
noms_zn = [m.nom for m in (c_zn.metiers if c_zn else ())]
check(c_zn is not None and noms_zn[:2] == ["North America", "Europe"] and "Instruments" not in noms_zn
      and "Therapeutics" not in noms_zn and c_zn.metiers[0].segments == ("North America",)
      and [x.nom for x in c_zn.listes if x.source == C.SEGMENT_PUBLIE] == ["North America", "Europe"],
      "[P1] une société découpée par zones : ses métiers sont des zones, la ventilation par produits n'ajoute aucun "
      "métier", str(noms_zn))
c_mx, _, _ = relever(Simule(metiers=ZONES + [{**METIERS[0], "segments": ["Instruments"]}], decoupage=[]),
                     cpt=comptes_deux())
check(c_mx is not None and any("d'un autre découpage" in r and "Instruments" in r for r in c_mx.refus)
      and all(s_ in ("North America", "Europe") for m in c_mx.metiers for s_ in m.segments),
      "[P1] des métiers qui mélangent deux découpages : le segment de l'autre est refusé et nommé",
      str(c_mx and c_mx.refus))

# ── [P2] métier manquant (pages produits) ────────────────────────────────────────────────────────────

PAGE_PRODUITS = ["Zeta Cloud gives every hospital a secure archive of its analyzer results, sold by subscription.",
                 "Zeta Analyzer Pro is our most advanced analyzer for hospital laboratories."]


async def depot_pages():
    d = await depot_fictif()
    lec, lignes = lecture_m3("doc-pages", "liste_des_programmes_ou_produits", "2026-12-01", PAGE_PRODUITS)
    await d.ranger_lecture(lec, lignes)
    return d


CANDIDAT = [{"metier_propose": "Software", "motif": "un service par abonnement",
             "produits": [{"nom": "Zeta Cloud", "phrase": PAGE_PRODUITS[0]}]}]
dec_sw = DECOUPAGE + [{"nom": "Software", "decoupage": "bloc", "motif": "un seul service", "sous_marches": []}]
inv_sw = INVENTAIRE + [el("Software", "Zeta Cloud", None, PAGE_PRODUITS[0], "vendu")]
m6 = Simule(candidats=CANDIDAT, decoupage=dec_sw, inventaire=inv_sw)


async def _rel_pages(m, **k):
    return await C.relever(await depot_pages(), emetteur=EMETTEUR, comptes=comptes(), modele=m, le=LE, **k)


c6, exc6 = run(_rel_pages(m6))
sw = metier(c6, "Software")
check(sw is not None and sw.statut == C.CANDIDAT and sw.origine == C.DES_PAGES_PRODUITS and sw.produits == ("Zeta Cloud",)
      and sw.decoupage == C.EN_BLOC and sw.piece and sw.piece.libelle == PAGE_PRODUITS[0],
      "[P2] un produit d'aucun métier fait un métier CANDIDAT, cartographié (découpage, inventaire)", repr(exc6) or str(sw))
check(c6 is not None and traitement(c6, "Zeta Cloud") == C.DANS_SON_METIER and getattr(sw, "cites_ailleurs", None) == ()
      and any("candidat" in s and "Software" in s for s in c6.signaux),
      "[P2] le candidat porte ses éléments et dit s'ils sont cités dans un document financier ; signalé",
      str(c6 and c6.signaux))
check(len(appels(m6, "metier_manquant")) == 1 and "Instruments : " + ANNUEL[1] in appels(m6, "metier_manquant")[0][2]
      and PAGE_PRODUITS[0] in appels(m6, "metier_manquant")[0][2],
      "[P2] l'étape voit chaque métier avec sa phrase, puis les pages produits")
m7 = Simule(candidats=[{**CANDIDAT[0], "metier_propose": "Instruments"}])
c7, _ = run(_rel_pages(m7))
check(c7 is not None and len(c7.metiers) == 2 and any("déjà un métier" in s for s in c7.signaux),
      "[P2] un candidat qui est déjà un métier de la liste est ignoré, signalé", str(c7 and c7.signaux))

# ── [P3a] découpage ──────────────────────────────────────────────────────────────────────────────────

check(ins and ins.decoupage == C.PAR_SOUS_MARCHES and [s.nom for s in ins.sous_marches] == ["Hospital Laboratories",
      "Research Institutes"] and all(s.piece and s.piece.libelle == COMMUNIQUE[3] for s in ins.sous_marches)
      and the.decoupage == C.PAR_PRODUITS,
      "[P3a] un métier publié par sous-marchés : ses sous-marchés vérifiés et cités ; un autre par produits", str(ins))
un_sm = [{**DECOUPAGE[0], "sous_marches": [DECOUPAGE[0]["sous_marches"][0],
                                           {"nom": "Veterinary Clinics", "phrase": COMMUNIQUE[3]}]}, DECOUPAGE[1]]
c8, _, _ = relever(Simule(decoupage=un_sm))
check(c8 is not None and getattr(metier(c8, "Instruments"), "decoupage", None) == C.EN_BLOC
      and not getattr(metier(c8, "Instruments"), "sous_marches", True)
      and any("Veterinary Clinics" in r for r in c8.refus) and any("moins de deux" in s for s in c8.signaux),
      "[P3a] un sous-marché non écrit est refusé ; moins de deux vérifiés : le métier est prévu en bloc", str(c8 and c8.refus))
_art = [{**DECOUPAGE[0], "sous_marches": [{**x, "nom": "the " + x["nom"]} if i == 0 else x
                                          for i, x in enumerate(DECOUPAGE[0]["sous_marches"])]}, DECOUPAGE[1]]
c8b, _, _ = relever(Simule(decoupage=_art))
check(c8b is not None and [s.nom for s in getattr(metier(c8b, "Instruments"), "sous_marches", ())]
      == ["Hospital Laboratories", "Research Institutes"] and not c8b.refus,
      "[P3a] un article recopié en tête d'un sous-marché ne change pas son nom (ni sa ligne)",
      str(c8b and (metier(c8b, "Instruments"), c8b.refus)))
c9, _, _ = relever(Simule(decoupage=[{**DECOUPAGE[0], "decoupage": "par_magie"}, DECOUPAGE[1]]))
check(c9 is not None and getattr(metier(c9, "Instruments"), "decoupage", None) == C.EN_BLOC,
      "[P3a] un découpage hors de la liste : en bloc")

# ── [P3b] inventaire ─────────────────────────────────────────────────────────────────────────────────

ecart = INVENTAIRE + [el("Therapeutics", "Fictinib", "plaque psoriasis", ANNUEL[5], "en_developpement")]
ecart[-1]["marche"] = "psoriasis in March"
c10, m10, _ = relever(Simule(inventaire=[INVENTAIRE, ecart]))
check(c10 is not None and len(appels(m10, "inventaire")) == 2 and any("fictinib" in x and "lecture 2 seulement" in x
                                                                      for x in c10.ecarts)
      and any("psoriasis in March" in p.libelle or ANNUEL[5] in p.libelle for e in c10.elements if F(e.nom) == "fictinib"
              for p in e.pieces) and appels(m10, "classement")
      and "psoriasis in March" in appels(m10, "classement")[0][2],
      "[P3b] deux lectures, leur union ; ce qu'une seule a vu est listé en écart", str(c10 and c10.ecarts))
c11, _, _ = relever(Simule(inventaire=INVENTAIRE + [el("Therapeutics", "Therapeutics", None, ANNUEL[1], "vendu")]))
check(c11 is not None and elt(c11, "Therapeutics") is None and any("retirée" in s for s in c11.signaux),
      "[P3b] un métier relevé comme élément est retiré", str(c11 and c11.signaux))
m11b = Simule(metiers=[{**METIERS[0], "anciens_noms": ["Omega Diagnostics", "Delta Labs"]}, METIERS[1]])
c11b, _, _ = relever(m11b)
check(c11b is not None and getattr(metier(c11b, "Instruments"), "anciens_noms", None) == ("Omega Diagnostics",)
      and any("Delta Labs" in s and "retiré" in s for s in c11b.signaux),
      "[P1] un ancien nom écrit est gardé ; un ancien nom écrit nulle part est retiré et signalé",
      str(c11b and [metier(c11b, "Instruments"), c11b.signaux]))
c11c, _, _ = relever(Simule(metiers=[{**METIERS[0], "societes_absorbees": ["Omega Diagnostics", "Therapeutics",
                                                                        "Delta Labs"]}, METIERS[1]]))
check(c11c is not None and getattr(metier(c11c, "Instruments"), "anciens_noms", None) == ("Omega Diagnostics",)
      and elt(c11c, "Omega Diagnostics") is None
      and any("Omega Diagnostics" in s and "rangée comme ancien nom" in s for s in c11c.signaux)
      and any("Therapeutics" in s and "nommée dans la phrase" in s for s in c11c.signaux)
      and any("Delta Labs" in s and "ignorée" in s for s in c11c.signaux),
      "[P1] la société absorbée dont l'activité est le métier en devient un ancien nom (et sort de l'inventaire) ; "
      "nommée dans la phrase du métier, c'est un produit : refusée ; écrite nulle part : ignorée",
      str(c11c and (metier(c11c, "Instruments"), c11c.signaux)))
check(c11b is not None and elt(c11b, "Omega Diagnostics") is None and any("anciens noms" in s and "retirée" in s
                                                                          for s in c11b.signaux)
      and appels(m11b, "inventaire") and "(anciens noms : Omega Diagnostics)" in appels(m11b, "inventaire")[0][2],
      "[P3b] la société absorbée qui forme un métier (un ancien nom) relevée comme élément est retirée ; "
      "l'inventaire voit les anciens noms", str(c11b and c11b.signaux))
fautes = INVENTAIRE + [el("Therapeutics", "Fictimax", "asthma", ANNUEL[4], "en_developpement"),
                       el("Therapeutics", "Fictinib", "eczema", ANNUEL[5], "en_developpement"),
                       el("Therapeutics", "Fictimab", "asthma", "Fictimab cures asthma.", "en_developpement"),
                       el("Therapeutics", "Fictinib", "psoriasis", ANNUEL[5], "miraculeux")]
c12, _, _ = relever(Simule(inventaire=fautes))
r12 = " | ".join(c12.refus) if c12 else ""
check(c12 is not None and "Fictimax" in r12 and "eczema" in r12 and "pas mot pour mot" in r12 and "statut hors" in r12
      and elt(c12, "Fictimax", "asthma") is None and "3b inventaire 1 : 4 refus → 4" in c12.journal,
      "[P3b] nom, marché, phrase non écrits et statut hors liste : refusés après correction, nommés", r12)

# ── [P3c] classement en champs fixes ─────────────────────────────────────────────────────────────────

za = elt(carte, "Zeta Analyzer", "diagnostics [hospital]")
check(za is not None and za.autres_noms == ("Zeta Analyzer 2",) and len(za.pieces) == 2 and za.quoi == "diagnostics"
      and za.precisions == ("hospital",),
      "[P3c] deux produits classés sous le même nom font un élément, ses autres noms et ses pièces réunis", str(za))
ALIAS_DOC = ["FX-305 (fictinib) entered Phase 2 for psoriasis in March 2026.", "Our product candidates are FX-305 and FX-990."]


async def _rel_alias(m):
    d = await depot_fictif()
    lec, lignes = lecture_m3("doc-alias", "annonces_importantes", "2026-12-01", ALIAS_DOC)
    await d.ranger_lecture(lec, lignes)
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=m, le=LE)


inv_al = INVENTAIRE + [el("Therapeutics", "FX-305", "psoriasis", ALIAS_DOC[0], "en_developpement", "Phase 2")]
ch_al = {**CHAMPS, ("FX-305", "psoriasis"): {"produit": "Fictinib", "autres_noms": ["FX-305"], "quoi": "psoriasis"}}
c13, _ = run(_rel_alias(Simule(inventaire=inv_al, champs=ch_al, listes=LISTES + [(ALIAS_DOC[1], ["FX-305", "FX-990"])])))
fx = [e for e in (c13.elements if c13 else ()) if "fictinib" in F(e.nom) or "fx 305" in F(e.nom)]
check(len(fx) == 1 and "FX-305" in fx[0].autres_noms and len(fx[0].pieces) == 2,
      "[P3c] un code de recherche classé sous le nom générique : un seul élément, le code dans ses autres noms",
      str([(e.nom, e.marche, e.autres_noms) for e in fx]))
check(liste(c13, "FX-305") is not None and liste(c13, "FX-305").couvert_par
      and liste(c13, "FX-990") is not None and not liste(c13, "FX-990").couvert_par,
      "[G3] un nom publié couvert par un AUTRE nom d'un élément (faux « non couvert » du banc) ; un code sans lien ne l'est pas",
      str(c13 and [(l.nom, l.couvert_par) for l in c13.listes]))
CODES = ["Our product candidates are FX-305 and FX-990."]


async def _rel_codes(m):
    d = await depot_fictif()
    lec, lignes = lecture_m3("doc-codes", "annonces_importantes", "2026-12-01", CODES)
    await d.ranger_lecture(lec, lignes)
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=m, le=LE)


c_sig, _, _ = relever(Simule(listes=LISTES + [(COMMUNIQUE[4], ["Sigma Therapeutics"])]))
check(c_sig is not None and not getattr(liste(c_sig, "Sigma Therapeutics"), "couvert_par", 1)
      and any("Sigma Therapeutics" in x for x in c_sig.signaux),
      "[G3] un nom écrit qui CONTIENT le nom d'un métier (une société acquise) n'est pas couvert par ce métier : signalé",
      str(c_sig and liste(c_sig, "Sigma Therapeutics")))
c_part, _, _ = relever(Simule(listes=LISTES + [(COMMUNIQUE[3], ["Research Institutes"])]))
check(c_part is not None and getattr(liste(c_part, "Research Institutes"), "couvert_par", None) == (("instruments", ""),),
      "[G3] un nom écrit qui est un sous-marché (ou une partie du nom d'un métier) est couvert par ce métier",
      str(c_part and liste(c_part, "Research Institutes")))
ch_code = {**CHAMPS, ("Fictinib", "psoriasis"): {"produit": "Fictinib", "autres_noms": ["FX-305"], "quoi": "psoriasis"}}
c13b, _ = run(_rel_codes(Simule(champs=ch_code, listes=LISTES + [(CODES[0], ["FX-305", "FX-990"])])))
check("FX-305" in getattr(elt(c13b, "Fictinib", "psoriasis"), "autres_noms", ())
      and getattr(liste(c13b, "FX-305"), "couvert_par", None) and not getattr(liste(c13b, "FX-990"), "couvert_par", 1),
      "[P3c] un code que seul le classement relie au produit devient un autre nom, qui couvre le code publié "
      "(RMC-6291 / RMC-9805 au banc)", str(c13b and [(l.nom, l.couvert_par) for l in c13b.listes]))
moins = INVENTAIRE + [el("Therapeutics", "Fictimab", "asthma", ANNUEL[4], "en_developpement", "Phase 3")]
ch_m = {**CHAMPS, ("Fictimab", "asthma"): {"produit": "Fictimab", "quoi": "asthma"}}
c14, _, _ = relever(Simule(inventaire=moins, champs=ch_m))
fa = elt(c14, "Fictimab", "asthma [moderate]")
check(fa is not None and elt(c14, "Fictimab", "asthma") is None,
      "[P3c] une entrée de même champs se range dans le groupe existant (pas de ligne en double)",
      str(c14 and [(e.nom, e.marche) for e in c14.elements]))
moins2 = INVENTAIRE + [el("Therapeutics", "Fictimab", "asthma", ANNUEL[4], "en_developpement", "Phase 3")]
ch_m2 = {**CHAMPS, ("Fictimab", "moderate asthma"): {"produit": "Fictimab", "quoi": "asthma", "moment": "2L+"},
         ("Fictimab", "asthma"): {"produit": "Fictimab", "quoi": "asthma"}}
c15, _, _ = relever(Simule(inventaire=moins2, champs=ch_m2))
check(c15 is not None and elt(c15, "Fictimab", "asthma · 2L+") is not None and elt(c15, "Fictimab", "asthma") is None
      and len(getattr(elt(c15, "Fictimab", "asthma · 2L+"), "pieces", ())) == 1,
      "[P3c] une entrée moins précise (sans ligne de traitement) se fond dans le seul groupe compatible du produit",
      str(c15 and [(e.nom, e.marche) for e in c15.elements]))
ch_m3 = {**ch_m2, ("Fictimab", "chronic urticaria"): {"produit": "Fictimab", "quoi": "asthma", "moment": "1L"}}
c16, _, _ = relever(Simule(inventaire=moins2, champs=ch_m3))
check(c16 is not None and elt(c16, "Fictimab", "asthma") is None and traitement(c16, "Fictimab") == C.FONDU,
      "[P3c] deux groupes compatibles : l'entrée moins précise n'ouvre pas de ligne (fondue dans le produit)",
      str(c16 and [(e.nom, e.marche, e.traitement) for e in c16.elements]))
oubli = {k: v for k, v in CHAMPS.items() if k[0] != "Fictinib"}
c17, _, _ = relever(Simule(champs=oubli))
check(c17 is not None and any("entrée oubliée" in s and "Fictinib" in s for s in c17.signaux)
      and elt(c17, "Fictinib") is not None,
      "[P3c] une entrée oubliée au classement est nommée ; elle garde son nom, sans marché", str(c17 and c17.signaux))
ecrit = {**CHAMPS, ("Fictinib", "psoriasis"): {"produit": "Fictinostat", "quoi": "psoriasis"}}
c18, _, _ = relever(Simule(champs=ecrit))
check(c18 is not None and elt(c18, "Fictinib", "psoriasis") is not None and elt(c18, "Fictinostat", "psoriasis") is None
      and any("Fictinostat" in s and "écrit nulle part" in s for s in c18.signaux),
      "[P3c] un produit retenu écrit nulle part : le nom de l'entrée est gardé, l'anomalie nommée", str(c18 and c18.signaux))
faux_accord = [el("Therapeutics", "preclinical programs", None, ANNUEL[6], "accord_non_conclu") if e["nom"] ==
               "preclinical programs" else e for e in INVENTAIRE]
c19, _, _ = relever(Simule(inventaire=faux_accord))
check(c19 is not None and getattr(elt(c19, "preclinical programs"), "statut", None) == C.EN_DEVELOPPEMENT
      and traitement(c19, "preclinical programs") == C.EN_PLATEFORME
      and any("accord signé" in s and "preclinical programs" in s for s in c19.signaux),
      "[P3c] « accord signé » sans acquisition, fusion, cession ni licence dans la phrase : en développement",
      str(c19 and c19.signaux))
check(elt(carte, "sigmacept", "gout") and elt(carte, "sigmacept", "gout").statut == C.ACCORD_NON_CONCLU
      and traitement(carte, "sigmacept", "gout") == C.LIGNE_PROPRE,
      "[P3c] une acquisition écrite dans la phrase reste un accord : ligne propre dans un métier par produits")

# ── [P3d] stade relevé par le code ───────────────────────────────────────────────────────────────────

sans_stade = [{**e, "phrase": ANNUEL[3], "marche": "psoriasis", "stade": None} if e["nom"] == "Fictinib" else e
              for e in INVENTAIRE]
c20, _, _ = relever(Simule(inventaire=sans_stade))
fi = elt(c20, "Fictinib", "psoriasis")
check(fi is not None and fi.traitement == C.LIGNE_PROPRE and fi.stade.lower() == "phase 2"
      and any(p.libelle == ANNUEL[5] for p in fi.pieces) and any("stade relevé par le code" in s for s in c20.signaux),
      "[P3d] un stade avancé écrit dans une phrase qui nomme le produit et son marché : relevé par le code, cité",
      str(fi))
ch_autre = {**CHAMPS, ("Fictinib", "psoriasis"): {"produit": "Fictinib", "quoi": "eczema"}}
c21, _, _ = relever(Simule(inventaire=sans_stade, champs=ch_autre))
check(c21 is not None and traitement(c21, "Fictinib", "eczema") == C.EN_PLATEFORME,
      "[P3d] une phrase qui ne nomme pas le marché de la ligne ne lui donne pas de stade",
      str(c21 and [(e.nom, e.marche, e.traitement) for e in c21.elements]))
check(CP.re.search(ref()["parcours"]["stade_avance"], "the recommended Phase 2 dose", CP.re.I) is None
      and CP.re.search(ref()["parcours"]["stade_avance"], "a registrational study", CP.re.I),
      "[P3d] « Phase 2 dose » n'est pas un stade ; « registrational study » en est un")

# ── [P4] la structure décide ─────────────────────────────────────────────────────────────────────────

check(traitement(carte, "Fictimab", "asthma [moderate]") == C.LIGNE_PROPRE
      and traitement(carte, "Fictimab", "urticaria [chronic]") == C.LIGNE_PROPRE
      and traitement(carte, "Fictinib", "psoriasis") == C.LIGNE_PROPRE
      and traitement(carte, "preclinical programs") == C.EN_PLATEFORME,
      "[P4] métier par produits : phase 2 et au-delà en ligne propre, la recherche amont en plateforme",
      str(carte and [(e.nom, e.marche, e.traitement) for e in carte.elements]))
check(traitement(carte, "Zeta Analyzer", "diagnostics [hospital]") == C.DANS_SON_METIER
      and traitement(carte, "Omega Diagnostics") == C.DANS_SON_METIER,
      "[P4] métier par sous-marchés : aucune ligne de produit, même vendu, même un accord")
lignes = [d for _, d in carte.lignes()] if carte else []
check(len(lignes) == 8 and lignes[0] == "métier « Instruments »" and "sous-marché « Hospital Laboratories » de « Instruments »"
      in lignes and not any("Zeta" in d for d in lignes),
      "[P4] les lignes : chaque métier, ses sous-marchés, ses lignes propres", str(lignes))
bloc = [DECOUPAGE[0], {**DECOUPAGE[1], "decoupage": "bloc"}]
c22, _, _ = relever(Simule(decoupage=bloc))
check(c22 is not None and not c22.lignes_propres() and traitement(c22, "sigmacept", "gout") == C.DANS_SON_METIER,
      "[P4] un métier prévu en bloc n'a aucune ligne de produit", str(c22 and c22.lignes_propres()))
orphelin = INVENTAIRE + [el("Software", "Zeta Cloud", None, ANNUEL[2], "vendu")]
orphelin[-1]["phrase"] = ANNUEL[2]
orphelin[-1]["nom"] = "Zeta Analyzer Pro"
c23, _, _ = relever(Simule(inventaire=orphelin, champs={**CHAMPS, ("Zeta Analyzer Pro", "None"): {"produit": "Zeta Analyzer Pro"}}))
z23 = elt(c23, "Zeta Analyzer Pro")
check(z23 is not None and z23.traitement == C.SANS_METIER and z23 in c23.non_classes(),
      "[P4] un élément d'un métier absent de la carte : sans métier, nommé, jamais deviné", str(z23))
ventes = INVENTAIRE + [el("Therapeutics", "sigmacept", None, COMMUNIQUE[4], "accord_non_conclu", origine="acquisition")]
c24, _, _ = relever(Simule(inventaire=ventes, champs={**CHAMPS, ("sigmacept", "None"): {"produit": "sigmacept"}}))
check(c24 is not None and traitement(c24, "sigmacept") == C.FONDU and traitement(c24, "sigmacept", "gout") == C.LIGNE_PROPRE,
      "[P4] un produit sans marché déjà porté par sa ligne par marché est fondu (pas compté deux fois)",
      str(c24 and [(e.nom, e.marche, e.traitement) for e in c24.elements]))

# ── [G7] débats ──────────────────────────────────────────────────────────────────────────────────────

d0 = carte.debats[0] if carte is not None and carte.debats else None
check(d0 is not None and set(d0.lignes) == {(F("Instruments"), F("Hospital Laboratories")),
                                            (F("Instruments"), F("Research Institutes"))}
      and d0.piece.origines.get("piece") and d0.piece.libelle == COMMUNIQUE[2],
      "[G7] un débat désigne ses lignes par identifiant ; sa phrase est citée par M3", str(carte and carte.debats))
msg_d = appels(sim, "debats")[0][2] if appels(sim, "debats") else ""
check(re.search(r"^\[L\d+\] ligne : métier « Therapeutics »", msg_d, re.M) and "(inventaire, plateforme)" in msg_d,
      "[G7] les débats voient la carte décidée (lignes et inventaire) avec leurs identifiants", msg_d[:300])
trop = DEBATS * (ref()["parcours"]["debats_max"] + 1)
c25, _, _ = relever(Simule(debats=trop))
check(c25 is not None and len(c25.debats) == ref()["parcours"]["debats_max"] and any("au-delà" in r for r in c25.refus),
      "[G7] au plus debats_max débats : l'excédent est refusé et nommé", str(c25 and c25.refus))
c26, _, _ = relever(Simule(debats=[{**DEBATS[0], "phrase": "Zeta Analyzer 2 will replace everything."}]))
check(c26 is not None and not c26.debats and any("4 débats" in r and "mot pour mot" in r for r in c26.refus),
      "[G7] un débat dont la phrase n'est pas recopiée d'un passage est refusé", str(c26 and c26.refus))
c27, _, _ = relever(Simule(debats=[{**DEBATS[0], "lignes": ["Zeta Analyzer Max"]}]))
check(c27 is not None and not c27.debats and any("inconnues" in r for r in c27.refus),
      "[G7] un débat qui nomme une ligne inconnue est refusé", str(c27 and c27.refus))
c28, _, _ = relever(Simule(echec=EchecAvecDepense("délai"), echec_sur="debats"))
check(c28 is not None and c28.statut_lecture == C.LUE and not c28.debats and any("4 débats" in s and "en échec" in s
                                                                                 for s in c28.signaux),
      "[G7] l'échec des débats laisse la carte lue (vous écrivez les vôtres), nommé", str(c28 and c28.signaux))

# ── [A] point d'arrivée d'un débat (contrat 2.1.0) ──────────────────────────────────────────────────

ap = c_ap = None
if d0 is not None:
    try:
        ap = carte.arrivee(d0.arrivee)
    except C.GesteImpossible as e:
        ap = repr(e)
check(d0 is not None and [(g.genre, g.ligne, g.vers) for g in d0.arrivee]
      == [(C.CREER, (F("Zeta Analyzer"), F("diagnostics")), (F("Instruments"), ""))]
      and isinstance(ap, tuple) and [(r.nom, r.niveau) for r in ap][:4]
      == [("Instruments", 0), ("Hospital Laboratories", 1), ("Research Institutes", 1),
          ("Zeta Analyzer × diagnostics [hospital]", 1)] and len(ap) == len(carte.arbre()) + 1,
      "[A] le débat porte son point d'arrivée en gestes (identifiants → clés), appliqué par le code", str(ap))
arb = carte.arbre() if carte is not None else ()
ABSENT = ("ligne absente de la carte relevée", "")
k = collections.defaultdict(lambda: ABSENT, {r.nom: r.cle for r in arb})   # une carte mutée ne fait pas planter


def apres(*gestes):
    if carte is None:
        return "pas de carte"
    try:
        return [(r.nom, r.niveau) for r in carte.arrivee(tuple(gestes))]
    except C.GesteImpossible as e:
        return "refusé : " + str(e)


g_fondre = apres(C.Geste(C.FONDRE, k["Research Institutes"], vers=k["Hospital Laboratories"]))
check(isinstance(g_fondre, list) and ("Hospital Laboratories (avec Research Institutes)", 1) in g_fondre
      and not any(n == "Research Institutes" for n, _ in g_fondre),
      "[A] fondre : la ligne disparaît dans sa cible, nommée dans l'après", str(g_fondre))
g_sc = apres(C.Geste(C.SCINDER, k["Instruments"], noms=("Analyzers", "Services")))
check(isinstance(g_sc, list) and g_sc[:4] == [("Analyzers", 0), ("Hospital Laboratories", 1),
                                              ("Research Institutes", 1), ("Services", 0)],
      "[A] scinder : la ligne est remplacée à son niveau ; ses sous-lignes suivent la première", str(g_sc))
g_dep = apres(C.Geste(C.DEPLACER, k["Research Institutes"], vers=k["Hospital Laboratories"]))
check(isinstance(g_dep, list) and g_dep[:3] == [("Instruments", 0), ("Hospital Laboratories", 1),
                                                ("Research Institutes", 2)],
      "[A] déplacer : la ligne passe sous sa nouvelle ligne parente, un niveau sous elle", str(g_dep))
g_sv = apres(C.Geste(C.SUIVRE, k["Hospital Laboratories"], noms=("partage de la valeur avec le distributeur",)))
check(isinstance(g_sv, list) and g_sv == [(r.nom, r.niveau) for r in arb],
      "[A] suivre : un débat conclut en un axe de suivi, les lignes ne changent pas (ce n'est pas un geste sans effet)",
      str(g_sv))
g_sv0 = apres(C.Geste(C.SUIVRE, k["Hospital Laboratories"]))
check(isinstance(g_sv0, str) and "ce qu'on suit" in g_sv0, "[A] suivre sans nommer ce qu'on suit : refusé", str(g_sv0))
g_ren = apres(C.Geste(C.RENOMMER, k["Therapeutics"], noms=("Pharma",)))
check(isinstance(g_ren, list) and ("Pharma", 0) in g_ren, "[A] renommer", str(g_ren))
for libelle, gestes in (
        ("une ligne déjà fondue", (C.Geste(C.FONDRE, k["Research Institutes"], vers=k["Hospital Laboratories"]),
                                   C.Geste(C.RENOMMER, k["Research Institutes"], noms=("x",)))),
        ("une ligne fondue dans sa sous-ligne", (C.Geste(C.FONDRE, k["Instruments"], vers=k["Hospital Laboratories"]),)),
        ("scinder en une seule ligne", (C.Geste(C.SCINDER, k["Instruments"], noms=("Seul",)),)),
        ("créer une ligne qui en est déjà une", (C.Geste(C.CREER, next((v for n_, v in k.items() if n_.startswith("Fictimab")), ABSENT),
                                                          vers=k["Instruments"]),)),
        ("un genre inconnu", (C.Geste("supprimer", k["Research Institutes"]),)),
        ("un geste sans effet (déplacée sous sa parente)", (C.Geste(C.DEPLACER, k["Research Institutes"],
                                                                     vers=k["Instruments"]),))):
    r_ = apres(*gestes)
    check(isinstance(r_, str) and r_.startswith("refusé"), f"[A] geste impossible refusé et nommé : {libelle}", str(r_))
# ── [R] vos corrections (contrat 2.2.0, lot 5a) : retirer, rattacher, niveaux, rejeu ────────────────────────────
g_ret = apres(C.Geste(C.RETIRER, k["Research Institutes"]))
check(isinstance(g_ret, str) and "genre inconnu d'un débat" in g_ret,
      "[R] un débat proposé ne peut pas retirer une ligne (vos corrections seulement)", str(g_ret))


def corrige(*gestes, sur=None):
    c_ = carte if sur is None else sur
    if c_ is None:
        return "pas de carte", ()
    t, sorts = c_.rejouer(list(gestes))
    return [(r.nom, r.niveau) for r in t], [(s.sort, s.motif) for s in sorts]


t_ret, s_ret = corrige(C.Geste(C.RETIRER, k["Research Institutes"]))
check(isinstance(t_ret, list) and not any(n == "Research Institutes" for n, _ in t_ret)
      and len(t_ret) == len(arb) - 1 and [x for x, _ in s_ret] == [C.APPLIQUE],
      "[R] retirer : la ligne sort du tableau", f"{t_ret} {s_ret}")
_, s_ret2 = corrige(C.Geste(C.RETIRER, k["Instruments"]))
check([x for x, _ in s_ret2] == [C.CONFLIT] and "sous-lignes" in s_ret2[0][1],
      "[R] retirer une ligne qui a des sous-lignes : refusé, nommé", str(s_ret2))
non_cl = next((e for e in carte.elements if e.traitement not in C.TRAITEMENTS), None) if carte else None
deja = next((e for e in carte.elements if e.traitement in C.TRAITEMENTS), None) if carte else None
t_rat, s_rat = corrige(C.Geste(C.RATTACHER, deja.cle() if deja else ABSENT, vers=k["Instruments"]),
                       C.Geste(C.RATTACHER, deja.cle() if deja else ABSENT, vers=k["Hospital Laboratories"]))
check(t_rat == [(r.nom, r.niveau) for r in arb] and [x for x, _ in s_rat] == [C.DEJA_ACQUIS, C.CONFLIT]
      and "métier" in s_rat[1][1],
      "[R] rattacher : les lignes ne changent pas ; un élément qui a déjà un métier est « déjà acquis » ; on ne "
      "rattache qu'à un métier", f"{t_rat} {s_rat}")
if non_cl is not None:   # la carte fictive n'a pas forcément d'élément non classé
    _, s_rat2 = corrige(C.Geste(C.RATTACHER, non_cl.cle(), vers=k["Instruments"]))
    check([x for x, _ in s_rat2] == [C.APPLIQUE], "[R] rattacher un élément non classé à un métier", str(s_rat2))
niv = C.referentiel()["dossier"]["tableau_niveaux"]
t_niv, s_niv = corrige(C.Geste(C.DEPLACER, k["Research Institutes"], vers=k["Hospital Laboratories"]),
                       C.Geste(C.DEPLACER, k["Therapeutics"], vers=k["Research Institutes"]))
check(niv == 3 and [x for x, _ in s_niv] == [C.APPLIQUE, C.CONFLIT] and "au plus 3 niveaux" in s_niv[1][1],
      "[R] le tableau a au plus trois niveaux (métier, ligne, sous-ligne) : un geste qui en ferait un quatrième est "
      "refusé", f"{t_niv} {s_niv}")
_, s_inc = corrige(C.Geste("supprimer", k["Research Institutes"]))
check([x for x, _ in s_inc] == [C.CONFLIT] and "genre inconnu" in s_inc[0][1],
      "[R] un genre inconnu de vos corrections : conflit nommé", str(s_inc))
t_rj, s_rj = corrige(C.Geste(C.RENOMMER, ("disparue", ""), noms=("x",)),
                     C.Geste(C.RENOMMER, k["Therapeutics"], noms=("Therapeutics",)),
                     C.Geste(C.RENOMMER, k["Therapeutics"], noms=("Pharma",)))
check([x for x, _ in s_rj] == [C.CONFLIT, C.DEJA_ACQUIS, C.APPLIQUE] and "absente" in s_rj[0][1]
      and isinstance(t_rj, list) and ("Pharma", 0) in t_rj,
      "[R] rejeu : chaque correction dit son sort — conflit nommé (ligne disparue), déjà acquis (ne change rien), "
      "appliqué ; un conflit n'arrête pas les suivantes", f"{s_rj}")
sans_sm = (dataclasses.replace(carte, metiers=tuple(dataclasses.replace(m, sous_marches=()) for m in carte.metiers))
           if carte is not None else None)
_, s_dis = corrige(C.Geste(C.FONDRE, k["Research Institutes"], vers=k["Hospital Laboratories"]), sur=sans_sm)
check([x for x, _ in s_dis] == [C.CONFLIT],
      "[R] relevée de nouveau sans ses sous-marchés, la carte ne peut plus recevoir la fusion : conflit", str(s_dis))

c_ap, _, _ = relever(Simule(debats=[{**DEBATS[0], "arrivee": [{"geste": "fondre", "ligne": "métier « Instruments »",
                                                                "vers": "sous-marché « Hospital Laboratories »"}]}]))
check(c_ap is not None and not c_ap.debats and any("point d'arrivée" in r for r in c_ap.refus),
      "[A] un débat dont le point d'arrivée ne s'applique pas est refusé au tour de correction, motif nommé",
      str(c_ap and c_ap.refus))
c_sa, _, _ = relever(Simule(debats=[{k_: v for k_, v in DEBATS[0].items() if k_ != "arrivee"}]))
check(c_sa is not None and not c_sa.debats and any("point d'arrivée absent" in r for r in c_sa.refus),
      "[A] un débat sans point d'arrivée est refusé", str(c_sa and c_sa.refus))

# ── [X] axes de suivi (contrat 2.1.0) ────────────────────────────────────────────────────────────────

a0 = carte.axes[0] if carte is not None and carte.axes else None
check(a0 is not None and a0.lignes == ((F("Instruments"), F("Hospital Laboratories")),) and a0.nom
      == "hospital laboratories" and a0.parametre and a0.effet and a0.angle and a0.piece.libelle == COMMUNIQUE[2]
      and a0.piece.origines.get("piece"),
      "[X] un axe de suivi : ce qu'il suit, le paramètre, les lignes informées, l'effet, la phrase citée par M3",
      str(carte and carte.axes))
check(carte is not None and len(carte.lignes()) == len(carte.arbre()) and all(
      a.lignes[0] in {k_ for k_, _ in carte.lignes()} for a in carte.axes),
      "[X] un axe ne crée aucune ligne", str(carte and carte.lignes()))
beaucoup = AXES * (ref()["parcours"]["debats_max"] + 3)
c_bx, _, _ = relever(Simule(axes=beaucoup))
check(c_bx is not None and len(c_bx.axes) == len(beaucoup) and not c_bx.refus,
      "[X] sans plafond : tous les axes cités sont gardés (vous les arbitrez)", f"{c_bx and len(c_bx.axes)}")
c_xi, _, _ = relever(Simule(axes=[{**AXES[0], "lignes": ["(inventaire, plateforme)"]}]))
check(c_xi is not None and not c_xi.axes and any("hors des lignes du modèle" in r for r in c_xi.refus),
      "[X] un axe qui désigne un élément de l'inventaire (pas une ligne) est refusé", str(c_xi and c_xi.refus))
c_xp, _, _ = relever(Simule(axes=[{**AXES[0], "parametre": ""}]))
check(c_xp is not None and not c_xp.axes and any("axe sans parametre" in r for r in c_xp.refus),
      "[X] un axe sans paramètre mesuré est refusé", str(c_xp and c_xp.refus))
c_xf, _, _ = relever(Simule(axes=[{**AXES[0], "phrase": "Hospitals love us."}]))
check(c_xf is not None and not c_xf.axes and any("5 axes" in r and "mot pour mot" in r for r in c_xf.refus),
      "[X] un axe dont la phrase n'est pas recopiée est refusé", str(c_xf and c_xf.refus))
c_xe, _, _ = relever(Simule(echec=EchecAvecDepense("délai"), echec_sur="axes"))
check(c_xe is not None and c_xe.statut_lecture == C.LUE and not c_xe.axes
      and any("5 axes" in s_ and "en échec" in s_ for s_ in c_xe.signaux),
      "[X] l'échec des axes laisse la carte lue, nommé", str(c_xe and c_xe.signaux))
msg_x = appels(sim, "axes")[0][2] if appels(sim, "axes") else ""
check(re.search(r"^\[L\d+\] ligne : sous-marché « Hospital Laboratories »", msg_x, re.M),
      "[X] les axes voient la carte décidée avec ses identifiants", msg_x[:200])

# ── [Z] la zone n'est jamais l'identité d'une ligne (contrat 2.1.0) ─────────────────────────────────

zch = {**CHAMPS, ("Fictimab", "chronic urticaria"): {"produit": "Fictimab", "quoi": "asthma", "precision": "moderate",
                                                     "ou": "EU"},
       ("Fictimab", "moderate asthma"): {**CHAMPS[("Fictimab", "moderate asthma")], "ou": "US"}}
c_z, _, _ = relever(Simule(champs=zch))
fz = [e for e in (c_z.elements if c_z else ()) if F(e.nom) == F("Fictimab")]
check(len(fz) == 1 and fz[0].ou == "EU / US" and "EU" not in fz[0].marche and fz[0].cle() == (F("Fictimab"), F("asthma"))
      and fz[0].traitement == C.LIGNE_PROPRE,
      "[Z] la même molécule × marché dans deux zones : UNE ligne, les zones en paramètre",
      str([(e.nom, e.marche, e.ou, e.cle()) for e in fz]))
msg_zd = appels(_z := relever(Simule(champs=zch))[1], "debats")[0][2] if True else ""
check("zones : EU" in msg_zd, "[Z] la zone est montrée aux débats et aux axes (paramètre de la ligne)", msg_zd[:300])

# ── [G3] contrôle contre les énumérations ────────────────────────────────────────────────────────────

check(carte is not None and not carte.non_couverts(),
      "[G3] fictif complet : chaque segment et chaque nom publié est couvert",
      str([e.nom for e in carte.non_couverts()]) if carte else "")
seg = [e for e in (carte.listes if carte else ()) if e.source == C.SEGMENT_PUBLIE]
check(sorted(e.membre for e in seg) == ["Instruments", "Therapeutics"] and all(e.couvert_par == ((F(e.nom), ""),) for e in seg),
      "[G3] un segment publié est couvert par le métier qui le recouvre", str(seg))
sans_fictinib = [e for e in INVENTAIRE if e["nom"] != "Fictinib"]
c29, _, _ = relever(Simule(inventaire=sans_fictinib))
check(c29 is not None and [e.nom for e in c29.non_couverts()] == ["fictinib"]
      and any("non couvert" in s and "fictinib" in s for s in c29.signaux),
      "[G3] un produit oublié par l'inventaire est nommé « non couvert »", str(c29 and [e.nom for e in c29.non_couverts()]))
_r = ref()
_p = C.Piece(libelle="x", origines={"piece": "p"})
_mets = (C.Metier(nom="Super Intelligence", statut=C.METIER_VENDU, origine=C.DE_LA_SYNTHESE),
         C.Metier(nom="Space", statut=C.METIER_VENDU, origine=C.DE_LA_SYNTHESE),
         C.Metier(nom="Starlink Connectivity", statut=C.METIER_VENDU, origine=C.DE_LA_SYNTHESE))
_ls = tuple(C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom=n, piece=_p)
            for n in ("SI", "Spacecraft", "Simulation", "S", "ACE", "Connectivity"))
_cv = {x.nom: x.couvert_par for x in CC.couvrir(_mets, (), _ls, _r)}
check(_cv["SI"] == ((F("Super Intelligence"), ""),) and not _cv["Simulation"] and not _cv["S"] and not _cv["Spacecraft"],
      "[G3] un sigle couvre le nom égal (« SI ») et rien d'autre ; le métier « Space » ne couvre pas « Spacecraft » "
      "(un nom plus long est une autre chose : porté par un élément, ou signalé)", str(_cv))
_x = (C.Element(nom="X", marche="social media", statut=C.VENDU, origine=C.ORIGINES[0]),)
_lx = tuple(C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom=n, piece=_p) for n in ("X", "Xbox"))
_cx = {x.nom: x.couvert_par for x in CC.couvrir((), _x, _lx, _r)}
check(_cx["X"] == (("x", "social media"),) and not _cx["Xbox"],
      "[G3] un élément au nom court (« X ») ne couvre que le nom égal, pas « Xbox »", str(_cx))
check(not _cv["ACE"], "[G3] un nom court (« ACE ») n'est couvert que par un nom égal, jamais par un métier qui le contient "
                     "(« Space »)", str(_cv))
check(_cv["Connectivity"] == ((F("Starlink Connectivity"), ""),),
      "[G3] un nom écrit qui est une partie du nom d'un métier (« Connectivity ») est couvert par ce métier", str(_cv))
_el = (C.Element(nom="elironrasib", marche="NSCLC", statut=C.EN_DEVELOPPEMENT, origine="interne",
                 autres_noms=("RMC-6291",)),)
_cv2 = {x.nom: x.couvert_par for x in CC.couvrir((), _el, tuple(C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom=n,
                                                                                piece=_p) for n in ("RMC-6291", "RMC-9805")), _r)}
check(_cv2["RMC-6291"] and not _cv2["RMC-9805"],
      "[G3] un code de développement publié est couvert par l'élément qui le porte en autre nom", str(_cv2))

# ── [G5] pièces citées par M3 ────────────────────────────────────────────────────────────────────────

check(carte is not None and all(e.pieces and all(p.origines.get("piece") for p in e.pieces) for e in carte.elements)
      and all(m.piece for m in carte.metiers),
      "[G5] chaque élément et chaque métier a sa pièce citée par M3")
fi0 = elt(carte, "Fictinib", "psoriasis")
check(fi0 is not None and fi0.pieces and fi0.pieces[0].origines.get("document") == "doc-annuel"
      and fi0.pieces[0].libelle == ANNUEL[5],
      "[G5] la pièce dit son document", str(fi0 and fi0.pieces))


async def _rel_refus():
    d = await depot_fictif()
    vrai = K.citer

    async def citer(depot, *, emetteur, empreinte, extrait, auteur, le, periode=""):
        if "sigmacept" in extrait:
            raise K.PieceRefusee("document relu entre-temps")
        return await vrai(depot, emetteur=emetteur, empreinte=empreinte, extrait=extrait, auteur=auteur, le=le)
    K.citer = citer
    try:
        return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=Simule(), le=LE)
    finally:
        K.citer = vrai


c30, _ = run(_rel_refus())
check(c30 is not None and elt(c30, "sigmacept", "gout") is not None and not getattr(elt(c30, "sigmacept", "gout"), "pieces", 1)
      and any("citation refusée" in r for r in c30.refus) and any("aucune phrase citée" in s for s in c30.signaux),
      "[G5] une citation refusée par M3 est nommée ; l'élément reste, signalé sans pièce", str(c30 and c30.refus))

# ── [G11] dépense, échec, empreinte ─────────────────────────────────────────────────────────────────

check(carte is not None and abs(carte.depense.modeles_usd - 8 * COUT) < 1e-9,
      "[G11] la dépense de chaque appel est portée par la carte", str(carte and carte.depense))
check(abs(c4.depense.modeles_usd - 9 * COUT) < 1e-9 if c4 else False,
      "[G11] le tour de correction est compté", str(c4 and c4.depense))
for etape_, nom_etape in (("metiers", "1 métiers"), ("inventaire", "3b inventaire 1"), ("classement", "3c classement"),
                          ("listes", "listes")):
    cx, _, _ = relever(Simule(echec=EchecAvecDepense("délai dépassé"), echec_sur=etape_))
    check(cx is not None and cx.statut_lecture == C.EN_ECHEC and f"« {nom_etape} »" in cx.raison and "délai dépassé" in cx.raison
          and cx.depense.modeles_usd > 0.002 - 1e-9 and abs((cx.depense.modeles_usd - 0.002) / COUT - round((cx.depense.modeles_usd - 0.002) / COUT)) < 1e-6,
          f"[G11] un échec à l'étape {nom_etape} : carte en échec, étape nommée, dépense comptée", str(cx and (cx.raison, cx.depense)))
m31 = Simule()
c31, _, _ = relever(m31, avec_documents=False)
check(c31 is not None and c31.statut_lecture == C.SANS_PASSAGE and not m31.appels and "aucun document" in c31.raison,
      "[G11] sans document : aucun appel au modèle, la raison est dite", str(c31))
e = C.empreinte(carte) if carte else ()
check(carte is not None and carte.modele in e and LE in e and "doc-xbrl" in e and C.VERSION_CONTRAT in e,
      "[G11] le contrat, le modèle, la date et les comptes lus entrent dans l'empreinte", str(e))
check(sim.appels and all(a[1] == ref()["lecture"]["modele"] for a in sim.appels),
      "[G11] chaque étape est lue par le modèle de la lecture", str({a[1] for a in sim.appels}))
_modeles = {k: ref()[k]["modele"] for k in ("lecture", "relecture")}
check(len(set(_modeles.values())) == 1 and all("-Flash" in m for m in _modeles.values()),
      "[G11] le parcours et le relecteur sur le même modèle Flash", str(_modeles))

# ── [G13] vocabulaire standard ───────────────────────────────────────────────────────────────────────

INTERDITS = ("classeur", "archétype", "archetype", "horloge", "chemise", "framework", "maillon", "socle", "gabarit")
pa = ref()["parcours"]
consignes = " ".join([ref()["lecture"]["consigne_listes"], ref()["relecture"]["consigne"]]
                     + [v for k, v in pa.items() if k.startswith("consigne_")]).casefold()
check(not [m for m in INTERDITS if m in consignes] and sum(1 for k in pa if k.startswith("consigne_")) == 7,
      "[G13] aucun mot maison dans les sept consignes du parcours, les énumérations et le relecteur",
      str([m for m in INTERDITS if m in consignes]))

# ── [R] paramètres ───────────────────────────────────────────────────────────────────────────────────


def refuse(muter):
    r = ref()
    muter(r)
    _, _, exc = relever(referentiel_=r)
    return isinstance(exc, C.ReferentielInvalide)


check(refuse(lambda r: r["lecture"].__setitem__("expressions", [])), "[R] paramètres refusés : aucune expression")
check(refuse(lambda r: r["parcours"].__setitem__("consigne_inventaire", r["parcours"]["consigne_inventaire"].replace(
    "accord_non_conclu", "accord"))), "[R] paramètres refusés : la consigne de l'inventaire ne nomme pas un statut")
check(refuse(lambda r: r["parcours"].__setitem__("consigne_decoupage", r["parcours"]["consigne_decoupage"].replace(
    "sous_marches", "sous-marchés"))), "[R] paramètres refusés : la consigne du découpage ne nomme pas un découpage")
check(refuse(lambda r: r["parcours"].__setitem__("consigne_debats", r["parcours"]["consigne_debats"].replace(
    "{debats_max}", "3"))), "[R] paramètres refusés : la consigne des débats ne porte pas leur plafond")
check(refuse(lambda r: r["parcours"].__setitem__("stade_avance", "phase(")),
      "[R] paramètres refusés : une règle du code qui n'est pas une expression valable")
check(refuse(lambda r: (r["parcours"].__setitem__("debats_max", 0), r["dossier"].__setitem__("debats_min", 0))),
      "[R] paramètres refusés : plafond de débats nul")
check(refuse(lambda r: r["parcours"].pop("axes_plancher")), "[R] paramètres refusés : axes du plancher absents")
check(refuse(lambda r: r.pop("parcours")), "[R] paramètres refusés : section du parcours absente")
check(refuse(lambda r: r["lecture"].pop("passages_max")), "[R] paramètres refusés : plafond de passages absent")
check(refuse(lambda r: r["lecture"].pop("documents_entiers")), "[R] paramètres refusés : documents entiers sans plafonds")
check(refuse(lambda r: r["relecture"].__setitem__("consigne", r["relecture"]["consigne"].replace(
    "dans_son_metier", "dans son métier"))), "[R] paramètres refusés : la consigne du relecteur ne nomme pas une décision")
check(refuse(lambda r: r["relecture"].__setitem__("rappel_min", 0)), "[R] paramètres refusés : seuil du relecteur nul")
check(refuse(lambda r: r["dossier"].__setitem__("debats_min", 9)),
      "[R] paramètres refusés : plus de débats exigés à la validation que proposés")
check(F("Compute &amp; Networking") == F("compute & networking"),
      "[R] forme comparable : l'esperluette encodée vaut l'esperluette")

# ── [G8] relecteur ───────────────────────────────────────────────────────────────────────────────────

msg = C.message_relecture(carte) if carte else ""
check(carte is not None and "Rapport annuel fictif" not in msg and "Rien d'autre" not in msg
      and ANNUEL[4] in msg and "MÉTIER Instruments" in msg and "SOUS-MARCHÉ Hospital Laboratories" in msg
      and "décision : ligne_propre" in msg,
      "[G8] le relecteur ne voit que la carte (métiers, découpages, décisions) et ses pièces", msg[:300])


def relire(c, relecteur):
    m = Simule(relecteur=relecteur)
    rl, exc = run(C.relire(c, modele=m))
    return rl, m


rl, mr = relire(carte, relecteur_juste)
check(rl is not None and rl.statut == C.LUE and not rl.remarques and not rl.refus
      and mr.appels and mr.appels[0][1] == ref()["relecture"]["modele"],
      "[G8] une carte juste : aucune remarque, lue par le modèle du relecteur", str(rl))
ids = CC.identifiants(carte) if carte else {}
lid_fi = next((l for l, k in ids.items() if k == (F("Fictinib"), F("psoriasis"))), "L?")
fautes_rl = lambda m: {"remarques": [  # noqa: E731
    {"nature": "oubli", "ligne": None, "nom": "Zeta Analyzer Ultra", "motif": "x"},
    {"nature": "oubli", "ligne": None, "nom": "Zeta Analyzer 2", "motif": "x"},
    {"nature": "marche_non_soutenu", "ligne": "L42", "nom": None, "motif": "x"},
    {"nature": "avis", "ligne": "L1", "nom": None, "motif": "x"},
    {"nature": "classement", "ligne": "L2", "nom": None, "motif": ""},
    {"nature": "classement", "ligne": lid_fi, "nom": None, "motif": "ligne propre douteuse"}]}
rl2, _ = relire(carte, fautes_rl)
check(rl2 is not None and len(rl2.remarques) == 1 and rl2.remarques[0].ligne == (F("Fictinib"), F("psoriasis"))
      and len(rl2.refus) == 5 and any("écrit dans aucune" in r for r in rl2.refus)
      and any("déjà porté" in r for r in rl2.refus) and any("ligne inconnue" in r for r in rl2.refus)
      and any("nature hors" in r for r in rl2.refus) and any("sans motif" in r for r in rl2.refus),
      "[G8] remarques vérifiées : oubli non écrit ou déjà porté (autre nom compris), ligne inconnue, nature hors liste, "
      "sans motif → refusés", str(rl2 and rl2.refus))
lid_za = next((l for l, k in ids.items() if k[0] == F("Zeta Analyzer")), "L?")
lid_pp = next((l for l, k in ids.items() if k[0] == F("preclinical programs")), "L?")
rl3, _ = relire(carte, lambda m: {"remarques": [
    {"nature": "marche_non_soutenu", "ligne": lid_za, "nom": None, "motif": "x"},
    {"nature": "double_compte", "ligne": lid_pp, "nom": None, "motif": "x"},
    {"nature": "marche_non_soutenu", "ligne": lid_fi, "nom": None, "motif": "x"},
    {"nature": "double_compte", "ligne": lid_fi, "nom": None, "motif": "x"}]})
check(rl3 is not None and [r.nature for r in rl3.remarques] == ["marche_non_soutenu", "double_compte"]
      and any("pas une ligne propre" in r for r in rl3.refus) and any("pas une ligne de la carte" in r for r in rl3.refus),
      "[G8] un marché non soutenu hors d'une ligne propre, un double compte hors des lignes : refusés (sans effet sur "
      "le modèle) ; sur une ligne propre : gardés", str(rl3 and (rl3.remarques, rl3.refus)))
_l0 = next((i for i, x in enumerate(carte.listes) if x.source == C.LISTE_DU_DOCUMENT and x.piece), None) if carte else None
_listes = carte and tuple(dataclasses.replace(x, piece=dataclasses.replace(x.piece, origines={**x.piece.origines,
                          "publie_le": "2025-01-01", "piece": "ancienne"})) if i == _l0 else x
                          for i, x in enumerate(carte.listes))   # la première énumération, la plus ancienne
_anc = carte and dataclasses.replace(carte, listes=_listes, metiers=tuple(
    dataclasses.replace(m, anciens_noms=("Omega Diagnostics",)) if m.nom == "Instruments" else m for m in carte.metiers))
msg_a = C.message_relecture(_anc) if _anc else ""
_enum = msg_a.split("énumère ce qu'elle vend ou prépare :")[-1]
_dates = re.findall(r"^\((\d{4}-\d\d-\d\d)\)", _enum, re.M)
check("anciens noms : Omega Diagnostics" in msg_a and re.search(r"\(\d{4}-\d\d-\d\d\) « " + re.escape(ANNUEL[4]), msg_a)
      and len(set(_dates)) >= 2 and _dates == sorted(_dates, reverse=True),
      "[G8] le relecteur voit les anciens noms et la date de chaque phrase ; les énumérations, de la plus récente à "
      "la plus ancienne", msg_a[-600:])
mes, _ = run(C.mesurer_relecteur(carte, modele=Simule()))
check(mes is not None and sorted(i.nature for i in mes.injections) == sorted(C.NATURES[:3]) and not mes.impossibles,
      "[G8] la mesure injecte un oubli, un marché inventé, un double compte", str(mes and mes.injections))
check(mes is not None and all(i.trouvee for i in mes.injections) and mes.rappel == 1.0 and mes.suffit(),
      "[G8] un relecteur juste retrouve les trois erreurs injectées (rappel 1, suffit)",
      str(mes and [(i.nature, i.trouvee) for i in mes.injections]))
_oubli = next((i for i in (mes.injections if mes else ()) if i.nature == C.OUBLI), None)
check(_oubli is not None and F(_oubli.nom) in {F(e.nom) for e in carte.lignes_propres()},
      "[G8] l'oubli injecté retire une ligne propre (un produit d'un métier en bloc n'est pas un oubli)", str(_oubli))
sans_propre = carte and dataclasses.replace(carte, elements=tuple(dataclasses.replace(e, traitement=C.DANS_SON_METIER)
                                                                  for e in carte.elements))
_cp, _inj, _ = CR.injecter(sans_propre) if sans_propre else (None, (), ())
_o = next((i for i in _inj if i.nature == C.OUBLI), None)
check(_o is not None and "métier" in _o.detail and _cp is not None and len(_cp.metiers) == len(carte.metiers) - 1
      and not any(F(e.metier) == F(_o.nom) for e in _cp.elements),
      "[G8] sans ligne propre, l'oubli injecté retire un métier nommé ailleurs, avec ses éléments", str(_o))
mes2, _ = run(C.mesurer_relecteur(carte, modele=Simule(relecteur=lambda m: {"remarques": []})))
check(mes2 is not None and mes2.rappel == 0.0 and not mes2.suffit() and mes2.seuil == ref()["relecture"]["rappel_min"],
      "[G8] un relecteur aveugle n'en retrouve aucune : la mesure ne suffit pas", str(mes2 and mes2.rappel))
seule = carte and dataclasses.replace(carte, elements=(elt(carte, "Fictinib", "psoriasis"),), listes=(), metiers=())
mes3, _ = run(C.mesurer_relecteur(seule, modele=Simule()))
check(mes3 is not None and set(mes3.impossibles) == {C.OUBLI, C.MARCHE_NON_SOUTENU}
      and [i.nature for i in mes3.injections] == [C.DOUBLE_COMPTE] and not mes3.suffit(),
      "[G8] une nature qu'on ne peut injecter sur cette carte est nommée, la mesure ne suffit pas",
      str(mes3 and mes3.impossibles))

# ── [G4] deux passages comparés ──────────────────────────────────────────────────────────────────────

cmp1 = C.comparer(carte, carte) if carte else None
check(cmp1 is not None and cmp1.identique and not cmp1.variations, "[G4] une carte est la même qu'elle-même")
dans_bloc = [{**e, "statut": "plateforme"} if e["nom"] == "Omega Diagnostics" else e for e in INVENTAIRE]
c40, _, _ = relever(Simule(inventaire=dans_bloc))
cmp2 = C.comparer(carte, c40) if carte and c40 else None
check(cmp2 is not None and cmp2.identique and not cmp2.variations,
      "[G4] un statut changé dans un métier par sous-marchés ne change aucune ligne : même carte", str(cmp2))
plat = [{**e, "stade": None, "phrase": ANNUEL[3], "marche": "psoriasis"} if e["nom"] == "Fictinib" else e for e in INVENTAIRE]
c41, _, _ = relever(Simule(inventaire=plat, champs={**CHAMPS, ("Fictinib", "psoriasis"): {"produit": "Fictinib", "quoi": "psoriasis",
                                                                                          "moment": "1L"}}))
cmp3 = C.comparer(carte, c41) if carte and c41 else None
check(cmp3 is not None and not cmp3.identique and (F("Fictinib"), F("psoriasis")) in cmp3.propres_seulement_a,
      "[G4] une ligne propre en moins : pas la même carte, la ligne nommée", str(cmp3))
c42, _, _ = relever(Simule(decoupage=bloc))
cmp4 = C.comparer(carte, c42) if carte and c42 else None
check(cmp4 is not None and not cmp4.identique and any("Therapeutics" in v and "prévu" in v for v in cmp4.variations),
      "[G4] un métier prévu autrement : pas la même carte, la variation nommée", str(cmp4))
cmp5 = C.comparer(carte, c23) if carte and c23 else None
check(cmp5 is not None and not cmp5.identique and any("sans métier" in v for v in cmp5.variations),
      "[G4] une carte qui a un élément sans métier n'est la même qu'aucune", str(cmp5))
prec = {**CHAMPS, ("Fictimab", "moderate asthma"): {**CHAMPS[("Fictimab", "moderate asthma")],
                                                     "precision": "moderate to severe"}}
c43, _, _ = relever(Simule(champs=prec))
cmp6 = C.comparer(carte, c43) if carte and c43 else None
check(cmp6 is not None and cmp6.identique and elt(c43, "Fictimab", "asthma [moderate to severe]") is not None,
      "[G4] la même ligne recopiée avec une autre précision (« KRAS G12D » / « RAS G12D ») : même ligne, même carte",
      str(cmp6))

# ── [L4] ce que le parcours montre ───────────────────────────────────────────────────────────────────

from app.modules.carte import dossier as CDOS  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402

PRESENTATION = ["Investor Presentation", "Q3 2026",
                "Zeta Lab Suite now serves research laboratories across Europe and Japan.", "$1.2B"]
MENU = ["Home", "Products", "Support", "Careers", "Contact", "Afghanistan", "Albania", "Algeria"]
PAGE = MENU * 6 + ["The Zeta Cloud service gives hospital laboratories remote access to every analyzer result."]
SUSPENS = ["Our products include the Phantom Device, sold to veterinary clinics."]
SUSPENS_PAGE = ["The Phantom Kit is sold to every veterinary clinic that runs our analyzers."]
FICHE = E.Fiche(emetteur=EMETTEUR, raison_sociale="Fictive", lieux=(E.Lieu("site", "ex.test"),))


def ref_l4(**de):
    r = ref()
    r["lecture"]["documents_entiers"] = {"caracteres_par_document": 300, "mots_min_si_long": 6,
                                         "caracteres_max": 5000, **de}
    return r


async def depot_l4():
    d = await depot_fictif()
    for lec, lignes, adresse in (
            (*lecture_m3("doc-presentation", "presentation_aux_investisseurs", "2026-11-20", PRESENTATION), ""),
            (*lecture_m3("doc-page", "liste_des_programmes_ou_produits", "2026-11-01", PAGE), ""),
            (*lecture_m3("doc-suspens", "presentation_aux_investisseurs", "2026-11-25", SUSPENS),
             "https://suspens.test/deck"),
            (*lecture_m3("doc-page-suspens", "liste_des_programmes_ou_produits", "2026-11-26", SUSPENS_PAGE),
             "https://suspens.test/kits")):
        await d.ranger_lecture({**lec, "adresse": adresse or lec["adresse"]}, lignes)
    return d


async def relever_l4(modele, *, fiche=FICHE, r=None, seulement=None):
    d = await depot_l4()
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE,
                           referentiel_=r or ref_l4(), fiche=fiche, documents_demandes=seulement)


m_l4 = Simule()
c_l4, _ = run(relever_l4(m_l4))
msg1 = appels(m_l4, "metiers")[0][2] if appels(m_l4, "metiers") else ""
msg_inv = appels(m_l4, "inventaire")[0][2] if appels(m_l4, "inventaire") else ""
check(PRESENTATION[2] in msg1 and msg1.count(PRESENTATION[2]) == 1
      and re.search(r"^\[P1\] \(presentation_aux_investisseurs, publié le 2026-11-20\)", msg1, re.M),
      "[L4] la présentation demandée est montrée en entier dans la synthèse, la plus récente d'abord", msg1[:400])
check(msg1 and msg1.find(COMMUNIQUE[2]) < msg1.find(ANNUEL[1]) and msg1.find(COMMUNIQUE[2]) > msg1.find(PRESENTATION[2]),
      "[L4] la synthèse va du plus récent au plus ancien (présentation, communiqué, rapport annuel)")
check(PAGE[-1] not in msg1 and PAGE[-1] in msg_inv and re.search(r"^\[S1\] \(page produits ", msg_inv, re.M)
      and len(appels(m_l4, "metier_manquant")) == 1 and PAGE[-1] in appels(m_l4, "metier_manquant")[0][2],
      "[L4] une page produits n'est pas dans la synthèse : elle est montrée à part (S1), aux étapes 2 et 3b")
check(not re.search(r"^Afghanistan$", msg_inv, re.M) and "Careers" not in msg_inv,
      "[L4] une page produits perd ses lignes courtes (menus, pays)")
check(all("Phantom" not in a[2] for a in m_l4.appels)
      and c_l4 is not None and any("source non admise" in s and "suspens.test" in s for s in c_l4.signaux),
      "[L4] un document d'une source non admise n'est montré à aucune étape, et il est nommé",
      str(c_l4.signaux if c_l4 else None))
m_sf = Simule()
c_sf, _ = run(relever_l4(m_sf, fiche=None))
check(c_sf is not None and any("aucune fiche" in s for s in c_sf.signaux),
      "[L4] sans fiche, rien n'est écarté et la carte le dit", str(c_sf.signaux if c_sf else None))
m_ss = Simule()
run(relever_l4(m_ss, seulement=frozenset({"doc-presentation"})))
check(appels(m_ss, "metiers") and PRESENTATION[2] in appels(m_ss, "metiers")[0][2]
      and not appels(m_ss, "metier_manquant") and all(PAGE[-1] not in a[2] for a in m_ss.appels if a[0] == "inventaire"),
      "[L4] seules les pages qui répondent aux demandes en cours sont montrées (aucune ici : pas d'étape 2)")
m_ss2 = Simule()
run(relever_l4(m_ss2, seulement=frozenset({"doc-page"})))
check(appels(m_ss2, "metier_manquant") and PRESENTATION[2] not in appels(m_ss2, "metiers")[0][2],
      "[L4] une page demandée est montrée ; une présentation hors des demandes en cours ne l'est pas en entier")
r_sans = ref_l4()
r_sans["dossier"]["demandes"] = []
m_sd = Simule()
run(relever_l4(m_sd, r=r_sans))
check(appels(m_sd, "metiers") and PRESENTATION[2] not in appels(m_sd, "metiers")[0][2],
      "[L4] sans demande de la carte, aucun document n'est lu en entier (la règle simple)")

# Les règles de M3 que la carte emploie (gardées ici depuis le lot 4).
m_pl = Simule()
c_pl, _ = run(relever_l4(m_pl, r=ref_l4(caracteres_par_document=150, caracteres_max=150)))
check(appels(m_pl, "metiers") and PRESENTATION[2] in appels(m_pl, "metiers")[0][2]
      and c_pl is not None and any("non montré" in s and "suspens" not in s and "plafond" in s for s in c_pl.signaux),
      "[L4] au-delà du plafond d'ensemble, un document est nommé, non montré", str(c_pl.signaux if c_pl else None))


async def relever_page_recente(modele, r):
    d = await depot_fictif()
    for lec, lignes in (lecture_m3("doc-presentation", "presentation_aux_investisseurs", "2026-11-20", PRESENTATION),
                        lecture_m3("doc-page", "liste_des_programmes_ou_produits", "2026-12-10", PAGE)):
        await d.ranger_lecture(lec, lignes)
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE, referentiel_=r, fiche=FICHE)


m_pr = Simule()
run(relever_page_recente(m_pr, ref_l4(caracteres_par_document=150, caracteres_max=150)))
check(appels(m_pr, "metiers") and PRESENTATION[2] in appels(m_pr, "metiers")[0][2],
      "[L4] l'ordre des demandes prime la date : une page de produits plus récente ne prive pas la présentation du plafond")
m_ll = Simule()
run(relever_l4(m_ll, r=ref_l4(caracteres_par_document=20000, caracteres_max=40000)))
inv_ll = appels(m_ll, "inventaire")[0][2] if appels(m_ll, "inventaire") else ""
check(PAGE[-1] in inv_ll and "Careers" not in inv_ll and PRESENTATION[0] in appels(m_ll, "metiers")[0][2],
      "[L4] une page de produits (lecture « lignes_longues ») perd ses lignes courtes même courte ; la présentation "
      "(« entier ») garde les siennes", inv_ll[:300])
r_ent = ref_l4(caracteres_par_document=20000, caracteres_max=40000)
for x in r_ent["dossier"]["demandes"]:
    x["lecture"] = "entier"
m_ent = Simule()
run(relever_l4(m_ent, r=r_ent))
check(appels(m_ent, "inventaire") and "Careers" in appels(m_ent, "inventaire")[0][2],
      "[L4] la même page en lecture « entier » est montrée avec ses menus (le mode vient du référentiel)")
TOUR_DOC = ["Alpha widgets sold well.", "x", "x", "Alpha widgets again.", "x", "x", "Alpha widgets third.", "x", "x",
            "Our market platforms are Instruments and Therapeutics.", "x"]


async def _tour(tour):
    d = K.DepotMemoire()
    lec, lignes = lecture_m3("doc-tour", "derniers_comptes_annuels", "2026-02-25", TOUR_DOC)
    await d.ranger_lecture(lec, lignes)
    lecture = {**ref()["lecture"], "passages_max": 2, "lignes_voisines": 0, "tour_par_expression": tour}
    ps, _ = await K.passages_en_contexte(d, emetteur=EMETTEUR, expressions=["alpha widgets", "market platforms"],
                                         lecture=lecture)
    return [p["texte"] for p in ps]


avec_tour, _ = run(_tour(True))
sans_tour, _ = run(_tour(False))
check(avec_tour is not None and any("market platforms" in t for t in avec_tour),
      "[L4] au tour par expression, une expression fréquente n'épuise pas le plafond", str(avec_tour))
check(sans_tour is not None and not any("market platforms" in t for t in sans_tour),
      "[L4] sans tour (M5), l'ordre des expressions fait foi", str(sans_tour))
check(bool(ref()["lecture"].get("tour_par_expression")), "[L4] la carte lit au tour par expression")
g = CC.alias(["Rasonque", "daraxonrasib"], ["RASONQUE (daraxonrasib) is approved.",
                                             "Rasonque (51%) of sales.", "the inhibitor (RMC-1) is new"], 4)
check(g.get("rasonque") == g.get("daraxonrasib") and "51" not in g and "rmc 1" not in g,
      "[L4] « A (B) » dans un texte relie B à A seulement si A est un nom de la carte et B un nom (pas un nombre)", str(g))


RAPPORT = ["Annual Report", "Item 1. Business", "Overview", "Fictive Corp designs analyzers for hospital laboratories worldwide.",
           "Our Therapeutics segment develops fictimab for moderate asthma.", "Item 1A. Risk Factors",
           "Fictive Corp could fail in many different ways that we describe here."]
check(CP.ouverture(RAPPORT, ref()["parcours"]) == "\n".join(RAPPORT[1:2] + RAPPORT[3:5]),
      "[L4] le rapport annuel se lit par sa section sur l'activité, sans ses lignes courtes",
      CP.ouverture(RAPPORT, ref()["parcours"]))
check(CP.ouverture(["Annual Report", "Nothing here."], ref()["parcours"]) == "",
      "[L4] sans section reconnue, rien (le rapport est lu par ses passages)")


async def _rel_rapport():
    d = K.DepotMemoire()
    for lec, lignes in (lecture_m3("doc-annuel", "derniers_comptes_annuels", "2026-02-25", RAPPORT),):
        await d.ranger_lecture(lec, lignes)
    m = Simule(metiers=[{"nom": "Therapeutics", "phrase": RAPPORT[4], "statut": "vendu", "segments": ["Therapeutics"]}])
    c = await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=m, le=LE)
    return c, m


(c_rp, m_rp), _ = run(_rel_rapport())
check(appels(m_rp, "metiers") and RAPPORT[3] in appels(m_rp, "metiers")[0][2] and RAPPORT[6] not in appels(m_rp, "metiers")[0][2]
      and metier(c_rp, "Therapeutics") is not None and metier(c_rp, "Therapeutics").piece is not None
      and metier(c_rp, "Therapeutics").piece.origines.get("document") == "doc-annuel",
      "[L4] la section du rapport annuel est montrée ; une phrase qui y est lue est citée dans le document",
      str(c_rp and c_rp.refus))


async def _cles():
    d = await depot_l4()
    admise = dataclasses.replace(FICHE, sources=(E.SourceAdmise(
        source="suspens.test", portee="generale", natures=("mesure", "evenement", "interpretation"), niveau="B",
        auteur="vous", critere="", motif="admise après lecture", le=LE, rang=1),))
    r = ref_l4()
    autre = copy.deepcopy(r)
    autre["parcours"]["stade_avance"] += "|pivotal"
    sans_entier = copy.deepcopy(r)
    sans_entier["dossier"]["demandes"] = sans_entier["dossier"]["demandes"][:1]
    return (await CDOS.cle_de_releve(d, EMETTEUR, comptes(), r, fiche=FICHE),
            await CDOS.cle_de_releve(d, EMETTEUR, comptes(), r, fiche=admise),
            await CDOS.cle_de_releve(d, EMETTEUR, comptes(), autre, fiche=FICHE),
            await CDOS.cle_de_releve(d, EMETTEUR, comptes(), sans_entier, fiche=FICHE))


cles, _ = run(_cles())
check(cles is not None and cles[0] != cles[1],
      "[L4] une source admise après coup change la clé de relevé (la carte sera relevée avec son document)")
check(cles is not None and cles[0] != cles[2], "[L4] une règle du parcours changée change la clé de relevé")
check(cles is not None and cles[0] != cles[3], "[L4] les genres lus en entier entrent dans la clé de relevé")

# ── [V] une carte 1.x rangée se relit en 2.0.0 ───────────────────────────────────────────────────────

ANCIENNE = {"emetteur": "X", "elements": [{"nom": "Zeta", "marche": "labs", "statut": "vendu", "origine": "interne",
                                           "segments": ["Instruments"], "stade": "", "dernier_jalon": None,
                                           "prochain_jalon": None, "pieces": [], "traitement": "rattachee",
                                           "rattachee_a": ["zeta", ""], "decoupe": "", "motif": "m"}],
            "listes": [], "non_nommes": None, "refus": [], "signaux": [], "statut_lecture": "lue", "raison": "",
            "passages": 1, "documents": 1, "comptes_document": "d", "version_referentiel": "1.12.0", "modele": "m",
            "le": LE, "depense": {"modeles_usd": 0.0, "web_usd": 0.0}, "debats": [], "modele_classement": "m",
            "version_contrat": "1.6.0"}
try:
    CS.depuis_dict(C.Carte, ANCIENNE)
    strict = False
except ValueError:
    strict = True
try:
    vieille = CS.depuis_dict(C.Carte, ANCIENNE, tolerant=True)
except ValueError as exc_v:
    vieille = None
    print(f"  (exception : {exc_v!r})")
check(strict and vieille is not None and vieille.version_contrat == "1.6.0" and vieille.elements[0].nom == "Zeta"
      and vieille.non_classes() and vieille.metiers == (),
      "[V] une carte 1.x : refusée en lecture stricte, relue en tolérante (ancien traitement « sans décision »)")


async def _ancienne_rangee():
    d = C.DepotMemoire()
    await d.ranger_carte({"emetteur": "X", "cle": "c" * 64, "le": LE, "empreinte": "e" * 64, "carte": {**ANCIENNE},
                          "relecture": None})
    return await C.carte_en_vigueur(d, "X")


rg, exc_rg = run(_ancienne_rangee())
check(rg is not None and rg.carte.elements[0].nom == "Zeta" and rg.carte.version_contrat == "1.6.0",
      "[V] le rangement relit une carte 1.x rangée (l'historique d'un dossier ne fait pas tomber l'écran)", repr(exc_rg))
check(carte is not None and CS.depuis_dict(C.Carte, CS.vers_dict(carte)) == carte,
      "[V] une carte 2.0.0 se relit à l'identique")

sys.exit(b.summary())
