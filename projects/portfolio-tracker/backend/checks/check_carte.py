"""Contrôle du module « Carte des sources de profit » (M6), lots 1 et 2 — relevé, classement, débats, relecteur,
deux passages comparés ; sans base, sans réseau, sans dépense :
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
  — lot 2 —
  [G2c] classement : la génération suivante rattachée au produit vendu, chaque ligne classée avec son motif ;
        traitement, découpage ou motif absents, rattachement vers une ligne inconnue, elle-même ou une ligne non
        propre → refusé, la ligne reste non classée et signalée ; échec du modèle nommé, relevé gardé
  [G6c] un segment découpé par produit ET par client : le classement de ses lignes propres est refusé
  [G7]  débats proposés : lignes connues, phrase recopiée d'un passage et citée par M3, au plus `debats_max`
  [G8]  relecteur : il ne voit que la carte et ses pièces ; remarques vérifiées (nature, ligne, nom oublié écrit
        et non porté) ; la mesure injecte oubli, marché inventé, double compte — un relecteur juste les retrouve
        tous (rappel 1, suffit), un relecteur aveugle aucun ; une nature non injectable est nommée
  [G4]  deux passages : lignes propres identiques → même carte, les variations des autres lignes listées ;
        une ligne propre en moins, un segment changé, une ligne non classée → pas la même carte
  [R]   paramètres incohérents refusés à la lecture
  — lot 4 —
  [L4]  ce qui est montré au modèle : les documents demandés par la carte EN ENTIER, avant les passages trouvés par
        expressions ; trop longs, sans leurs lignes courtes (signalé) ; au-delà du plafond, nommés ; un document
        d'une source non admise par la fiche n'est montré nulle part (nommé) ; sans fiche, signalé ; admission et
        genres lus en entier dans la clé de relevé

La société fictive et ses documents sont fictifs.
"""
from __future__ import annotations

import asyncio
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

from app.modules.carte import contrat as C  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "carte"

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def ref():
    return json.loads((MODULE / "referentiel.json").read_text(encoding="utf-8"))


from _carte_fictive import *  # noqa: E402,F401,F403 — la société fictive et le modèle simulé (détenteur unique)
from _carte_fictive import _forme, _relever  # noqa: E402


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
check(sim.appels and [a[0] for a in sim.appels][:2] == ["listes", "elements"],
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
check(c5 is not None and any("severe asthma" in s and "retiré" in s for s in c5.signaux)
      and not any(e.marche == "severe asthma" for e in c5.elements),
      "[G5] un marché non recopié du passage est retiré et signalé", str(c5 and c5.signaux))
check(c5 is not None and elt(c5, "Fictimab", "") is None and any("fondu" in s for s in c5.signaux),
      "[L4] la ligne restée sans marché est fondue dans les lignes à marché du même élément", str(c5 and c5.signaux))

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

check(carte is not None and abs(carte.depense.modeles_usd - 3 * COUT) < 1e-9,
      "[G11] la dépense des trois lectures est portée par la carte", str(carte and carte.depense))
c15, _, _ = relever(Simule(echec=EchecAvecDepense("délai dépassé")))
check(c15 is not None and c15.statut_lecture == C.EN_ECHEC and "délai dépassé" in c15.raison
      and abs(c15.depense.modeles_usd - 0.002) < 1e-9,
      "[G11] un échec du modèle est nommé, sa dépense comptée", str(c15))
m16 = Simule()
c16, _, _ = relever(m16, avec_documents=False)
check(c16 is not None and c16.statut_lecture == C.SANS_PASSAGE and not m16.appels and "aucun document" in c16.raison,
      "[G11] sans document : aucun appel au modèle, la raison est dite", str(c16))
e = C.empreinte(carte) if carte else ()
# Un seul modèle pour les trois lectures (référentiel 1.2.0) : « le modèle du classement est dans l'empreinte » se
# prouve en le changeant seul, sinon la chaîne du relevé suffirait à faire passer le contrôle.
e_autre = C.empreinte(dataclasses.replace(carte, modele_classement="modele-de-classement-distinct")) if carte else ()
check(carte is not None and carte.modele in e and LE in e and "doc-xbrl" in e and carte.modele_classement
      and e_autre != e and "modele-de-classement-distinct" in e_autre,
      "[G11] les modèles, la date et les comptes lus entrent dans l'empreinte", str(e))

# ── [G13] vocabulaire standard ───────────────────────────────────────────────────────────────────────

INTERDITS = ("classeur", "archétype", "archetype", "horloge", "chemise", "framework", "maillon", "socle", "gabarit")
consignes = " ".join([ref()["lecture"][k] for k in ("consigne_listes", "consigne_elements")]
                     + [ref()["classement"]["consigne"], ref()["relecture"]["consigne"]]).casefold()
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
check(refuse(lambda r: r["lecture"].update(fiches_max=0)), "[R] paramètres refusés : plafond de fiches nul")
check(refuse(lambda r: r["couverture"].pop("alias_mots_max")), "[R] paramètres refusés : alias sans plafond de mots")
check(refuse(lambda r: r["lecture"].pop("documents_entiers")), "[R] paramètres refusés : documents entiers sans plafonds")
check(refuse(lambda r: r["lecture"]["documents_entiers"].__setitem__("caracteres_max", 10)),
      "[R] paramètres refusés : plafond d'ensemble sous le plafond par document")
check(refuse(lambda r: r["classement"].__setitem__("consigne", r["classement"]["consigne"].replace(
    "rattachee", "rattachée"))), "[R] paramètres refusés : la consigne du classement ne nomme pas un traitement")
check(refuse(lambda r: r["relecture"].__setitem__("rappel_min", 0)), "[R] paramètres refusés : seuil du relecteur nul")
check(refuse(lambda r: r.pop("relecture")), "[R] paramètres refusés : section du relecteur absente")
check(_forme("Compute &amp; Networking") == _forme("compute & networking"),
      "[R] forme comparable : l'esperluette encodée vaut l'esperluette")

# ══ Lot 2 ════════════════════════════════════════════════════════════════════════════════════════════

def tr(c, nom, marche=""):
    e = elt(c, nom, marche)
    return (e.traitement, e.rattachee_a, e.decoupe) if e else ("absente", None, "")


ZA = (_forme("Zeta Analyzer"), _forme("hospital laboratories"))

# ── [G2c] classement ─────────────────────────────────────────────────────────────────────────────────

check(carte is not None and [a[0] for a in sim.appels] == ["listes", "elements", "classement"],
      "[G2c] le classement est une troisième lecture, distincte", str([a[0] for a in sim.appels]))
# Les trois lectures partagent un modèle (référentiel 1.2.0) : le modèle du classement se prouve en le changeant seul.
_r_cl = copy.deepcopy(ref())
_r_cl["classement"]["modele"] = "modele-de-classement-distinct"
_, sim_cl, _ = relever(referentiel_=_r_cl)
check(len(sim_cl.appels) > 2 and sim_cl.appels[2][1] == "modele-de-classement-distinct"
      and sim_cl.appels[1][1] == ref()["lecture"]["modele"],
      "[G2c] le classement est lu par le modèle du classement", str([a[1] for a in sim_cl.appels]))
check(len(sim.appels) > 2 and "{debats_max}" not in sim.appels[2][3]
      and f"au plus {ref()['classement']['debats_max']} débats" in sim.appels[2][3],
      "[G7] la consigne du classement porte le nombre de débats permis")
check(carte is not None and not carte.non_classes() and all(e.motif for e in carte.elements),
      "[G2c] fictif : chaque ligne est classée, avec son motif", str(carte and carte.non_classes()))
check(tr(carte, "Zeta Analyzer 2", "hospital laboratories") == (C.RATTACHEE, ZA, ""),
      "[G2c] la génération suivante est rattachée au produit vendu", str(tr(carte, "Zeta Analyzer 2", "hospital laboratories")))
check(tr(carte, "Fictimab", "chronic urticaria") == (C.LIGNE_PROPRE, None, "produit")
      and len(carte.lignes_propres()) == 5,
      "[G2c] fictif : cinq lignes propres, une par marché à estimer", str(carte and len(carte.lignes_propres())))


def classe_avec(**modif):
    table = dict(CLASSEMENT)
    table.update(modif.get("table", {}))
    for k in modif.get("sans", ()):
        table.pop(k)
    c, m, exc = relever(Simule(classement=table, debats=modif.get("debats", DEBATS)))
    return c, exc


Z2 = ("Zeta Analyzer 2", "hospital laboratories")
c20, exc = classe_avec(table={Z2: ("rattachee", ("Fictinib", "psoriasis"), "")})
check(c20 is not None and tr(c20, *Z2) == (C.RATTACHEE, (_forme("Fictinib"), _forme("psoriasis")), ""),
      "[G2c] un rattachement vers une autre ligne propre est gardé tel quel (le sens se relit)", repr(exc))
c21, _ = classe_avec(table={Z2: ("rattachee", Z2, "")})
check(c21 is not None and tr(c21, *Z2)[0] == "" and any("elle-même" in r for r in c21.refus)
      and any("Zeta Analyzer 2" in s and "non classée" in s for s in c21.signaux),
      "[G2c] une ligne rattachée à elle-même est refusée, non classée et signalée", str(c21 and c21.refus))
c22, _ = classe_avec(table={Z2: ("rattachee", ("Zeta Analyzer Pro", "hospital laboratories"), "")})
check(c22 is not None and tr(c22, *Z2)[0] == "" and any("pas une ligne propre" in r for r in c22.refus),
      "[G2c] une ligne rattachée à une ligne non propre est refusée (pas de chaîne)", str(c22 and c22.refus))
c23, _ = classe_avec(table={Z2: ("rattachee", ("Zeta Analyzer Max", "x"), "")})
check(c23 is not None and tr(c23, *Z2)[0] == "" and any("ligne inconnue" in r for r in c23.refus),
      "[G2c] une ligne rattachée à une ligne inconnue est refusée", str(c23 and c23.refus))
c24, _ = classe_avec(table={Z2: ("abandonnee", None, "")})
check(c24 is not None and tr(c24, *Z2)[0] == "" and any("traitement hors de la liste" in r for r in c24.refus),
      "[G2c] un traitement hors de la liste est refusé", str(c24 and c24.refus))
c25, _ = classe_avec(table={("Fictinib", "psoriasis"): ("ligne_propre", None, "")})
check(c25 is not None and tr(c25, "Fictinib", "psoriasis")[0] == "" and any("sans découpage" in r for r in c25.refus),
      "[G2c] une ligne propre sans découpage est refusée", str(c25 and c25.refus))
c26, _ = classe_avec(sans=[("Fictinib", "psoriasis")])
check(c26 is not None and tr(c26, "Fictinib", "psoriasis")[0] == "" and c26.non_classes()
      and any("Fictinib" in s and "non classée" in s for s in c26.signaux),
      "[G2c] une ligne que le classement omet reste non classée, signalée", str(c26 and c26.signaux))
sans_motif = Simule()
_orig = sans_motif.completer


async def _sans_motif(**k):
    o, d = await _orig(**k)
    if k["consigne"].find("décidez son traitement") >= 0:
        for x in o["classement"]:
            if x["ligne"] == "L1":
                x["motif"] = " "
    return o, d
sans_motif.completer = _sans_motif
c27, _, _ = relever(sans_motif)
check(c27 is not None and any("sans motif" in r for r in c27.refus) and tr(c27, "Zeta Analyzer", "hospital laboratories")[0] == ""
      and tr(c27, *Z2)[0] == "",
      "[G2c] un traitement sans motif est refusé ; ce qui s'y rattache reste non classé", str(c27 and c27.refus))
c28, _, _ = relever(Simule(echec=EchecAvecDepense("délai dépassé"), echec_sur="classement"))
check(c28 is not None and c28.statut_lecture == C.EN_ECHEC and "classement" in c28.raison and len(c28.elements) == 7
      and len(c28.non_classes()) == 7 and abs(c28.depense.modeles_usd - (2 * COUT + 0.002)) < 1e-9,
      "[G2c] un échec du classement est nommé, le relevé gardé non classé, la dépense comptée", str(c28 and (c28.raison, c28.depense)))
m29 = Simule(elements=[{**e, "passage": "P99"} for e in ELEMENTS])
c29, _, _ = relever(m29)
check(c29 is not None and not c29.elements and "classement" not in [a[0] for a in m29.appels],
      "[G2c] sans ligne retenue : le classement n'est pas appelé", str(m29.appels and [a[0] for a in m29.appels]))
c30, _, _ = relever(Simule(brut={"classement": {"rien": []}}))
check(c30 is not None and c30.statut_lecture == C.LUE and any("« classement »" in r for r in c30.refus)
      and len(c30.non_classes()) == 7,
      "[G2c] un classement hors contrat ne fait pas tomber la carte (#128)", str(c30 and c30.refus))

# ── [G6c] un seul découpage par segment ──────────────────────────────────────────────────────────────

c31, _ = classe_avec(table={("Omega Diagnostics", ""): ("ligne_propre", None, "client")})
check(c31 is not None and any("Instruments" in r and "découpé deux fois" in r for r in c31.refus)
      and tr(c31, "Omega Diagnostics")[0] == "" and tr(c31, "Zeta Analyzer", "hospital laboratories")[0] == ""
      and tr(c31, "Fictimab", "moderate asthma")[0] == C.LIGNE_PROPRE,
      "[G6c] un segment découpé par produit ET par client : ses lignes propres ne sont pas classées, les autres si",
      str(c31 and c31.refus))

# ── [G7] débats ──────────────────────────────────────────────────────────────────────────────────────

d = carte.debats[0] if carte is not None and carte.debats else None
check(d is not None and len(carte.debats) == 1 and set(d.lignes) == {ZA, (_forme("Zeta Analyzer 2"), _forme("hospital laboratories"))}
      and d.piece.origines.get("piece") and d.piece.libelle == COMMUNIQUE[2],
      "[G7] un débat proposé nomme ses lignes et sa pièce citée par M3", str(carte and carte.debats))
trop = [DEBATS[0]] * (ref()["classement"]["debats_max"] + 1)
c32, _ = classe_avec(debats=trop)
check(c32 is not None and len(c32.debats) == ref()["classement"]["debats_max"] and any("au-delà" in r for r in c32.refus),
      "[G7] au plus debats_max débats : l'excédent est refusé et nommé", str(c32 and c32.refus))
c33, _ = classe_avec(debats=[{**DEBATS[0], "phrase": "Zeta Analyzer 2 will replace everything.", "passage": "P1"}])
check(c33 is not None and not c33.debats and any("débat 1" in r and "passage" in r for r in c33.refus),
      "[G7] un débat dont la phrase n'est pas recopiée d'un passage est refusé", str(c33 and c33.refus))
c34, _ = classe_avec(debats=[{**DEBATS[0], "lignes": [("Zeta Analyzer Max", "x")]}])
check(c34 is not None and not c34.debats and any("débat 1" in r and "inconnues" in r for r in c34.refus),
      "[G7] un débat qui nomme une ligne inconnue est refusé", str(c34 and c34.refus))

# ── [G8] relecteur ───────────────────────────────────────────────────────────────────────────────────

msg = C.message_relecture(carte) if carte else ""
check(carte is not None and "Rapport annuel fictif" not in msg and "Rien d'autre" not in msg
      and ANNUEL[4] in msg and ANNUEL[3] in msg,
      "[G8] le relecteur ne voit que la carte et ses pièces (pas les passages du relevé)", msg[:200])


def relire(c, relecteur):
    m = Simule(relecteur=relecteur)
    rl, exc = run(C.relire(c, modele=m))
    return rl, m


rl, mr = relire(carte, relecteur_juste)
check(rl is not None and rl.statut == C.LUE and not rl.remarques and not rl.refus
      and mr.appels and mr.appels[0][1] == ref()["relecture"]["modele"],
      "[G8] une carte juste : aucune remarque, lue par le modèle du relecteur", str(rl))
_r_rl = copy.deepcopy(ref())
_r_rl["relecture"]["modele"] = "modele-de-relecture-distinct"
_m_rl = Simule(relecteur=relecteur_juste)
_rl2, _ = run(C.relire(carte, modele=_m_rl, referentiel_=_r_rl)) if carte else (None, None)
check(_m_rl.appels and _m_rl.appels[0][1] == "modele-de-relecture-distinct"
      and _rl2 is not None and _rl2.modele == "modele-de-relecture-distinct",
      "[G8] le relecteur est lu par le modèle de la relecture (changé seul)", str(_m_rl.appels[:1]))
fautes = lambda m: {"remarques": [  # noqa: E731
    {"nature": "oubli", "ligne": None, "nom": "Zeta Analyzer Ultra", "motif": "x"},
    {"nature": "oubli", "ligne": None, "nom": "Fictimab", "motif": "x"},
    {"nature": "marche_non_soutenu", "ligne": "L42", "nom": None, "motif": "x"},
    {"nature": "avis", "ligne": "L1", "nom": None, "motif": "x"},
    {"nature": "classement", "ligne": "L2", "nom": None, "motif": ""},
    {"nature": "classement", "ligne": "L3", "nom": None, "motif": "génération suivante"}]}
rl2, _ = relire(carte, fautes)
check(rl2 is not None and len(rl2.remarques) == 1 and rl2.remarques[0].ligne == (_forme("Zeta Analyzer 2"), ZA[1])
      and len(rl2.refus) == 5 and any("écrit dans aucune" in r for r in rl2.refus)
      and any("déjà porté" in r for r in rl2.refus) and any("ligne inconnue" in r for r in rl2.refus)
      and any("nature hors" in r for r in rl2.refus) and any("sans motif" in r for r in rl2.refus),
      "[G8] remarques vérifiées : oubli non écrit ou déjà porté, ligne inconnue, nature hors liste, sans motif → refusés",
      str(rl2 and rl2.refus))

mes, _ = run(C.mesurer_relecteur(carte, modele=Simule()))
check(mes is not None and sorted(i.nature for i in mes.injections) == sorted(C.NATURES[:3]) and not mes.impossibles,
      "[G8] la mesure injecte un oubli, un marché inventé, un double compte", str(mes and mes.injections))
check(mes is not None and all(i.trouvee for i in mes.injections) and mes.rappel == 1.0 and mes.suffit(),
      "[G8] un relecteur juste retrouve les trois erreurs injectées (rappel 1, suffit)",
      str(mes and [(i.nature, i.trouvee) for i in mes.injections]))
mes2, _ = run(C.mesurer_relecteur(carte, modele=Simule(relecteur=lambda m: {"remarques": []})))
check(mes2 is not None and mes2.rappel == 0.0 and not mes2.suffit() and mes2.seuil == ref()["relecture"]["rappel_min"],
      "[G8] un relecteur aveugle n'en retrouve aucune : la mesure ne suffit pas", str(mes2 and mes2.rappel))


def relecteur_decale(message):
    """Il vise les bonnes lignes sous une autre nature, et les autres lignes sous la nature attendue."""
    juste = relecteur_juste(message)["remarques"]
    montres = lignes_du_message(message)
    visees = {r["ligne"] for r in juste}
    noms_vises = {k[0] for k, lid in montres.items() if lid in visees}  # « l'une des deux lignes » d'un double compte
    rem = [{**r, "nature": "classement"} for r in juste if r["ligne"]]
    rem += [{"nature": n, "ligne": lid, "nom": None, "motif": "leurre"} for k, lid in montres.items()
            if k[0] not in noms_vises for n in ("marche_non_soutenu", "double_compte")]
    return {"remarques": rem}


mes4, _ = run(C.mesurer_relecteur(carte, modele=Simule(relecteur=relecteur_decale)))
check(mes4 is not None and mes4.rappel == 0.0 and mes4.relecture.remarques,
      "[G8] une remarque d'une autre nature, ou sur une autre ligne, ne retrouve pas l'erreur injectée",
      str(mes4 and [(i.nature, i.trouvee) for i in mes4.injections]))
seule = carte and C.Carte(**{**carte.__dict__, "elements": (elt(carte, "Fictinib", "psoriasis"),), "listes": ()})
mes3, _ = run(C.mesurer_relecteur(seule, modele=Simule()))
check(mes3 is not None and set(mes3.impossibles) == {C.OUBLI, C.MARCHE_NON_SOUTENU}
      and [i.nature for i in mes3.injections] == [C.DOUBLE_COMPTE] and not mes3.suffit(),
      "[G8] une nature qu'on ne peut injecter sur cette carte est nommée, la mesure ne suffit pas",
      str(mes3 and mes3.impossibles))

# ── [G4] deux passages comparés ──────────────────────────────────────────────────────────────────────

cmp1 = C.comparer(carte, carte) if carte else None
check(cmp1 is not None and cmp1.identique and not cmp1.variations, "[G4] une carte est la même qu'elle-même")
c40, _ = classe_avec(table={("Zeta Analyzer Pro", "hospital laboratories"): ("hors_modele", None, "")})
cmp2 = C.comparer(carte, c40) if carte and c40 else None
check(cmp2 is not None and cmp2.identique and any("Zeta Analyzer Pro" in v and "hors_modele" in v for v in cmp2.variations),
      "[G4] une ligne rattachée devenue hors modèle : même carte, variation listée", str(cmp2))
c41, _ = classe_avec(table={("Omega Diagnostics", ""): ("hors_modele", None, "")})
cmp3 = C.comparer(carte, c41) if carte and c41 else None
check(cmp3 is not None and not cmp3.identique and cmp3.propres_seulement_a == ((_forme("Omega Diagnostics"), ""),),
      "[G4] une ligne propre en moins : pas la même carte, la ligne nommée", str(cmp3))
c42, _, _ = relever(Simule(elements=[{**e, "segments": ["Instruments"]} if e["nom"] == "Fictinib" else e for e in ELEMENTS]))
cmp4 = C.comparer(carte, c42) if carte and c42 else None
check(cmp4 is not None and not cmp4.identique and any("Fictinib" in v and "rattachée à" in v for v in cmp4.variations),
      "[G4] une ligne propre rattachée à un autre segment : pas la même carte", str(cmp4))
c43, _ = classe_avec(sans=[("Zeta Analyzer Pro", "hospital laboratories")])
cmp5 = C.comparer(carte, c43) if carte and c43 else None
check(cmp5 is not None and not cmp5.identique and not cmp5.propres_seulement_a and not cmp5.propres_seulement_b,
      "[G4] une carte non entièrement classée n'est la même qu'aucune", str(cmp5))

# ── [L4] ce que la carte montre au modèle (lot 4, référentiel 1.6.0) ─────────────────────────────────────────
# Les documents qu'elle demande sont montrés EN ENTIER (une présentation n'emploie pas le vocabulaire des rapports
# annuels : la recherche par expressions ne l'atteignait jamais) ; un document trop long ne garde que ses lignes
# longues ; un document d'une source non admise par la fiche n'est montré nulle part.
from app.modules.carte import dossier as CDOS  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402

PRESENTATION = ["Investor Presentation", "Q3 2026",
                "Zeta Lab Suite now serves research laboratories across Europe and Japan.", "$1.2B"]
MENU = ["Home", "Products", "Support", "Careers", "Contact", "Afghanistan", "Albania", "Algeria"]
PAGE = MENU * 6 + ["The Zeta Cloud service gives hospital laboratories remote access to every analyzer result."]
SUSPENS = ["Our products include the Phantom Device, sold to veterinary clinics."]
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
             "https://suspens.test/deck")):
        await d.ranger_lecture({**lec, "adresse": adresse or lec["adresse"]}, lignes)
    return d


async def relever_l4(modele, *, fiche=FICHE, r=None):
    d = await depot_l4()
    carte = await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE,
                            referentiel_=r or ref_l4(), fiche=fiche)
    return carte, d


ZETA_LAB = el(PRESENTATION[2], "Zeta Lab Suite", "research laboratories", "vendu", ["Instruments"])
m_l4 = Simule(elements=ELEMENTS + [ZETA_LAB])
(c_l4, d_l4), _ = run(relever_l4(m_l4))
msg_l4 = m_l4.appels[0][2] if m_l4.appels else ""
check(PRESENTATION[2] in msg_l4 and msg_l4.count(PRESENTATION[2]) == 1,
      "[L4] la présentation demandée est montrée en entier, une fois, sans qu'aucune expression ne l'atteigne")
check(bool(re.search(r"^\[P1\] \(presentation_aux_investisseurs, publié le 2026-11-20, document entier\)", msg_l4, re.M)),
      "[L4] les documents demandés passent avant les passages trouvés par expressions", msg_l4[:300])
z = elt(c_l4, "Zeta Lab Suite", "research laboratories")
check(z is not None and z.pieces and z.pieces[0].origines.get("document") == "doc-presentation",
      "[L4] une ligne relevée dans la présentation entière est citée par M3", str(z))
check(PAGE[-1] in msg_l4 and not re.search(r"^Afghanistan$", msg_l4, re.M) and "Careers" not in msg_l4,
      "[L4] une page trop longue ne garde que ses lignes longues (menus et pays retirés)")
check(c_l4 is not None and any("sans ses lignes courtes" in s and "doc-page" in s for s in c_l4.signaux),
      "[L4] la page coupée est signalée", str(c_l4.signaux if c_l4 else None))
check("Phantom Device" not in msg_l4 and all("Phantom Device" not in a[2] for a in m_l4.appels),
      "[L4] un document d'une source non admise n'est montré à aucune lecture (même atteint par une expression)")
check(c_l4 is not None and any("source non admise" in s and "suspens.test" in s for s in c_l4.signaux),
      "[L4] le document écarté est nommé avec sa source", str(c_l4.signaux if c_l4 else None))
m_sf = Simule()
(c_sf, _), _ = run(relever_l4(m_sf, fiche=None))
check(c_sf is not None and any("aucune fiche" in s for s in c_sf.signaux),
      "[L4] sans fiche, rien n'est écarté et la carte le dit", str(c_sf.signaux if c_sf else None))
m_pl = Simule()
(c_pl, _), _ = run(relever_l4(m_pl, r=ref_l4(caracteres_par_document=150, caracteres_max=150)))
msg_pl = m_pl.appels[0][2] if m_pl.appels else ""
check(PRESENTATION[2] in msg_pl and PAGE[-1] not in msg_pl
      and c_pl is not None and any("non montré" in s and "doc-page" in s and "plafond" in s for s in c_pl.signaux),
      "[L4] au-delà du plafond d'ensemble, le document le moins prioritaire est nommé, non montré",
      str(c_pl.signaux if c_pl else None))



async def relever_seulement(modele, seulement):
    d = await depot_l4()
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE,
                           referentiel_=ref_l4(caracteres_par_document=20000, caracteres_max=40000), fiche=FICHE,
                           documents_demandes=seulement)


m_ss = Simule()
c_ss, _ = run(relever_seulement(m_ss, frozenset({"doc-presentation"})))
msg_ss = m_ss.appels[0][2] if m_ss.appels else ""
check(PRESENTATION[2] in msg_ss and "page sans ses lignes" not in msg_ss
      and not re.search(r"\(liste_des_programmes_ou_produits, [^)]*document", msg_ss),
      "[L4] seuls les documents qui répondent aux demandes en cours sont montrés en entier (une page d'une demande "
      "abandonnée ne l'est plus)", msg_ss[:500])

m_fm = Simule()
r_fm = ref_l4()
r_fm["lecture"]["fiches_max"] = 2
(c_fm, _), _ = run(relever_l4(m_fm, r=r_fm))
consigne_fm = next((a[3] for a in m_fm.appels if a[0] == "elements"), "")
check("Au plus 2 fiches" in consigne_fm and "regroupez" in consigne_fm,
      "[L4] le plafond de fiches est dit au modèle avec la règle de regroupement", consigne_fm[-200:])
check(c_fm is not None and any("fiches rendues pour 2 au plus" in x for x in c_fm.signaux),
      "[L4] un relevé qui dépasse le plafond de fiches est signalé (toutes gardées)", str(c_fm.signaux if c_fm else None))

async def relever_page_recente(modele, r):
    d = await depot_fictif()
    for lec, lignes in (lecture_m3("doc-presentation", "presentation_aux_investisseurs", "2026-11-20", PRESENTATION),
                        lecture_m3("doc-page", "liste_des_programmes_ou_produits", "2026-12-10", PAGE)):
        await d.ranger_lecture(lec, lignes)
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE, referentiel_=r,
                           fiche=FICHE)


m_pr = Simule()
c_pr, _ = run(relever_page_recente(m_pr, ref_l4(caracteres_par_document=150, caracteres_max=150)))
msg_pr = m_pr.appels[0][2] if m_pr.appels else ""
check(PRESENTATION[2] in msg_pr and PAGE[-1] not in msg_pr,
      "[L4] l'ordre des demandes prime la date : une page de produits plus récente ne prive pas la présentation du "
      "plafond", str(c_pr.signaux if c_pr else None))
r_sans = ref_l4()
r_sans["dossier"]["demandes"] = []
m_sd = Simule()
(c_sd, _), _ = run(relever_l4(m_sd, r=r_sans))
check(bool(m_sd.appels) and PRESENTATION[2] not in m_sd.appels[0][2],
      "[L4] sans demande de la carte, aucun document n'est lu en entier (la règle simple)")
m_ll = Simule()
(c_ll, _), _ = run(relever_l4(m_ll, r=ref_l4(caracteres_par_document=20000, caracteres_max=40000)))
msg_ll = m_ll.appels[0][2] if m_ll.appels else ""
check(PAGE[-1] in msg_ll and "Careers" not in msg_ll and PRESENTATION[0] in msg_ll,
      "[L4] une page de produits (lecture « lignes_longues ») perd ses lignes courtes même courte ; la présentation "
      "(« entier ») garde les siennes", msg_ll[:400])
r_ent = ref_l4(caracteres_par_document=20000, caracteres_max=40000)
for x in r_ent["dossier"]["demandes"]:
    x["lecture"] = "entier"
m_ent = Simule()
run(relever_l4(m_ent, r=r_ent))
check(bool(m_ent.appels) and "Careers" in m_ent.appels[0][2],
      "[L4] la même page en lecture « entier » est montrée avec ses menus (le mode vient du référentiel)")


async def _cles():
    d = await depot_l4()
    admise = dataclasses.replace(FICHE, sources=(E.SourceAdmise(
        source="suspens.test", portee="generale", natures=("mesure", "evenement", "interpretation"), niveau="B",
        auteur="vous", critere="", motif="admise après lecture", le=LE, rang=1),))
    r = ref_l4()
    sans_entier = copy.deepcopy(r)
    sans_entier["dossier"]["demandes"] = sans_entier["dossier"]["demandes"][:1]
    return (await CDOS.cle_de_releve(d, EMETTEUR, comptes(), r, fiche=FICHE),
            await CDOS.cle_de_releve(d, EMETTEUR, comptes(), r, fiche=admise),
            await CDOS.cle_de_releve(d, EMETTEUR, comptes(), sans_entier, fiche=FICHE))


cles, _ = run(_cles())
check(cles is not None and cles[0] != cles[1],
      "[L4] une source admise après coup change la clé de relevé (la carte sera relevée avec son document)")
check(cles is not None and cles[0] != cles[2],
      "[L4] les genres lus en entier entrent dans la clé de relevé")

# ── [L4] un même élément sous plusieurs noms (référentiel 1.7.0) ──────────────────────────────────────────
ALIAS_DOC = ["Fictinib (FX-305) enrolled its first psoriasis patient.",
             "Our product candidates are FX-305 and FX-990."]


async def relever_alias(modele):
    d = await depot_fictif()
    lec, lignes = lecture_m3("doc-alias", "annonces_importantes", "2026-12-01", ALIAS_DOC)
    await d.ranger_lecture(lec, lignes)
    return await C.relever(d, emetteur=EMETTEUR, comptes=comptes(), modele=modele, le=LE)


m_al = Simule(elements=ELEMENTS + [el(ALIAS_DOC[0], "Fictinib (FX-305)", "psoriasis", "en_developpement",
                                     ["Therapeutics"])],
              listes=LISTES + [(ALIAS_DOC[1], ["FX-305", "FX-990"])])
c_al, _ = run(relever_alias(m_al))
fx = [e for e in (c_al.elements if c_al else ()) if "fictinib" in _forme(e.nom)]
check(len(fx) == 1 and len(fx[0].pieces) == 2,
      "[L4] « Fictinib » et « Fictinib (FX-305) » dans le même marché font une seule ligne, pièces réunies",
      str([(e.nom, e.marche, len(e.pieces)) for e in fx]))
check(liste(c_al, "FX-305") is not None and liste(c_al, "FX-305").couvert_par,
      "[L4] un code écrit « nom (code) » dans un passage est couvert par la ligne du nom", str(liste(c_al, "FX-305")))
check(liste(c_al, "FX-990") is not None and not liste(c_al, "FX-990").couvert_par,
      "[L4] un code sans lien écrit reste non couvert")
check(elt(c_al, "Zeta Analyzer", "hospital laboratories") is not None
      and elt(c_al, "Zeta Analyzer Pro", "hospital laboratories") is not None,
      "[L4] deux produits distincts dont l'un contient le nom de l'autre ne fusionnent pas")
from app.modules.carte import coeur as CCOEUR  # noqa: E402
g = CCOEUR.alias(["Rasonque", "daraxonrasib"], ["RASONQUE (daraxonrasib) is approved.",
                                                  "Rasonque (51%) of sales.", "the inhibitor (RMC-1) is new"], 4)
check(g.get("rasonque") == g.get("daraxonrasib") and "51" not in g and "rmc 1" not in g,
      "[L4] « A (B) » dans un texte relie B à A seulement si A est un nom de la carte et B un nom (pas un nombre)",
      str(g))

# ── [L4] chaque expression prend un passage à son tour (référentiel 1.8.0) ───────────────────────────────────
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

# [G11] budget : les trois lectures sur un seul modèle Flash (arbitrage de l'utilisateur du 2026-12-12, référentiel 1.2.0).
_modeles = {k: ref()[k]["modele"] for k in ("lecture", "classement", "relecture")}
check(len(set(_modeles.values())) == 1 and all("-Flash" in m for m in _modeles.values()),
      "[G11] relevé, classement et relecteur sur le même modèle Flash", str(_modeles))

sys.exit(b.summary())
