"""Cœur du module des comptes (M4) — pur : ni base, ni réseau, ni modèle.

Trois temps, comme chez l'analyste qui reçoit un dossier :
  1. la FAMILLE de comptes : lue dans les comptes publiés (indices du référentiel), recoupée par le code
     d'activité du registre ; votre correction l'emporte ;
  2. les COMPTES au gabarit de la famille : la reconstitution reprise de l'ancien système
     (`socle_comptes.reconstituer`, au registre `reprises`), avec le gabarit et les exceptions de CE
     module ; une famille sans gabarit ne reçoit aucune case ;
  3. les TITRES DE PARTICIPATION, par la règle générale (`participations`, lot 2) : lus dans les données
     détaillées des rapports, séparés du capital employé quand ils tombaient dans un solde ; les
     comptes sont alors reconstitués une seconde fois avec ces cases ;
  4. la VENTILATION publiée et le PÉRIMÈTRE (`segments`, lot 3), lus dans les mêmes rapports et
     raccordés aux comptes reconstitués ;
  5. ce qui MANQUE, nommé, avec le genre de document de la collecte qui le comblerait.

Les ratios maison se recalculent à la lecture (`ratios`), par la fonction reprise (`ratios_maison`).
Aucun concept comptable, formulaire ni société n'est écrit ici : ils sont dans `referentiel.json` et
`gabarit_*.yaml` (garde : `checks/check_comptes.py` [C1]).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.knowledge import ratios_maison as RM
from app.knowledge import socle_comptes as SC

from . import participations as PT
from . import segments as SG
from .contrat import (
    AUTEUR_SYSTEME, FAMILLE_SANS_GABARIT, RECONSTITUES, SANS_DONNEES, VERSION_CONTRAT, Bouclage, Case,
    Classement, Comptes, DemandeAuFil, Famille, Manque, Participation, Periode, ReferentielInvalide, signe,
)
from .rapport_detaille import Rapport, RapportIllisible, lire_rapport

ICI = Path(__file__).resolve().parent
ORIGINE_EXCEPTION = "exception"
ORIGINE_REGLE = "regle_generale"

# Les lignes du gabarit dont la reconstitution reprise a besoin pour ancrer ses périodes (vocabulaire
# MAISON du gabarit, pas des concepts) : le résultat net ancre les exercices, le total de l'actif le bilan.
LIGNE_ANCRE_EXERCICES = "resultat_net"
LIGNE_ANCRE_BILAN = "total_actif"


@lru_cache(maxsize=1)
def referentiel() -> dict[str, Any]:
    with (ICI / "referentiel.json").open(encoding="utf-8") as f:
        return json.load(f)


def _familles() -> dict[str, dict[str, Any]]:
    ref = referentiel()["familles"]
    familles = {f["id"]: f for f in ref["liste"]}
    if ref["par_defaut"] not in familles or familles[ref["par_defaut"]].get("gabarit") is None:
        raise ReferentielInvalide("la famille par défaut doit exister et avoir un gabarit")
    return familles


@lru_cache(maxsize=4)
def _gabarit(nom: str) -> SC.Gabarit:
    return SC.charger_gabarit(ICI / nom)


# ── 0. La monnaie des comptes ───────────────────────────────────────────────────

_MONNAIE = re.compile(r"^([A-Z]{3})(?:/shares)?$")


def monnaie_des_comptes(faits: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """La monnaie dans laquelle la société tient ses comptes : celle de son total de l'actif le plus récent (à
    défaut, de son résultat net). Les montants déposés dans une autre (une conversion « pour la commodité du
    lecteur ») sont écartés : une grille ne mélange pas deux monnaies. « » : aucune monnaie lisible, rien n'est
    écarté. Rend (code à trois lettres, faits)."""
    gabarit = _gabarit(_familles()[referentiel()["familles"]["par_defaut"]]["gabarit"])
    monnaie = ""
    for ancre in (LIGNE_ANCRE_BILAN, LIGNE_ANCRE_EXERCICES):
        points = [(str(p.get("end") or ""), m.group(1)) for r in gabarit.lignes[ancre].recettes for c in r
                  for p in faits.get(c) or () if (m := _MONNAIE.match(str(p.get("unit") or "")))]
        if points:
            derniere = max(fin for fin, _ in points)
            du_jour = sorted(m for fin, m in points if fin == derniere)
            monnaie = max(sorted(set(du_jour)), key=lambda m: (du_jour.count(m),
                                                              sum(1 for _, x in points if x == m)))
            break
    if not monnaie:
        return "", dict(faits)

    def garde(p: Mapping[str, Any]) -> bool:
        m = _MONNAIE.match(str(p.get("unit") or ""))
        return m is None or m.group(1) == monnaie
    return monnaie, {c: gardes for c, points in faits.items() if (gardes := [p for p in points or () if garde(p)])}


# ── 1. La famille de comptes ──────────────────────────────────────────────────────────────────────

def _dernier_instant(points: list[Mapping[str, Any]]) -> tuple[str, float] | None:
    """Le dernier instant déposé d'un concept de bilan (le plus récent dépôt à date égale)."""
    instants = [p for p in points or () if not p.get("start") and p.get("end") and p.get("val") is not None]
    if not instants:
        return None
    p = max(instants, key=lambda p: (str(p["end"]), str(p.get("filed") or "")))
    return str(p["end"]), float(p["val"])


def _valeur_a(points: list[Mapping[str, Any]], fin: str) -> float | None:
    a_date = [p for p in points or () if not p.get("start") and str(p.get("end")) == fin
              and p.get("val") is not None]
    if not a_date:
        return None
    return float(max(a_date, key=lambda p: str(p.get("filed") or ""))["val"])


def _indice(faits: Mapping[str, Any], indice: Mapping[str, Any]) -> tuple[float | None, str]:
    """La valeur d'un indice au dernier bilan : Σ concepts ÷ dénominateur. `None` sans dénominateur."""
    base = _dernier_instant(faits.get(indice["rapporte_a"]) or [])
    if base is None or base[1] <= 0:
        return None, "dénominateur non déposé"
    fin, denominateur = base
    vals = [_valeur_a(faits.get(c) or [], fin) for c in indice["concepts"]]
    return sum(v for v in vals if v is not None) / denominateur, fin


def _recoupement(famille: str, code_activite: int | None, familles: dict[str, dict[str, Any]]) -> str:
    if code_activite is None:
        return "pas de code d'activité du registre : aucun recoupement"
    designee = [f["id"] for f in familles.values()
                if any(a <= code_activite <= b for a, b in f.get("codes_activite") or ())]
    if not designee and familles[famille].get("indice") is None:
        return f"code d'activité {code_activite} : concordant (aucune famille particulière)"
    if famille in designee:
        return f"code d'activité {code_activite} : concordant"
    attendue = designee[0] if designee else referentiel()["familles"]["par_defaut"]
    return (f"code d'activité {code_activite} : DÉSACCORD — il désigne la famille « {attendue} » ; "
            "la famille reste celle des comptes, à vérifier")


def determiner_famille(faits: Mapping[str, Any], *, code_activite: int | None = None,
                       correction: Mapping[str, str] | None = None) -> Famille:
    familles = _familles()
    defaut = referentiel()["familles"]["par_defaut"]
    indices: list[tuple[str, float | None, float]] = []
    choisie, motif = defaut, ""
    for f in referentiel()["familles"]["liste"]:
        ind = f.get("indice")
        if ind is None:
            continue
        valeur, fin = _indice(faits, ind)
        indices.append((f["id"], valeur, float(ind["seuil"])))
        if choisie == defaut and valeur is not None and valeur >= float(ind["seuil"]):
            choisie = f["id"]
            motif = (f"{ind['libelle']} = {valeur:.0%} du total de l'actif au {fin} "
                     f"(seuil {float(ind['seuil']):.0%})")
    if choisie == defaut:
        lus = [i for i in indices if i[1] is not None]
        motif = ("aucun indice de famille particulière atteint au dernier bilan ("
                 + ", ".join(f"{i[0]} {i[1]:.0%} < {i[2]:.0%}" for i in lus) + ")") if lus else \
                "aucun indice de famille particulière lisible : famille par défaut"
    recoupement = _recoupement(choisie, code_activite, familles)
    auteur = AUTEUR_SYSTEME
    if correction:
        if correction.get("famille") not in familles:
            raise ReferentielInvalide(f"correction vers une famille inconnue : {correction.get('famille')!r}")
        if not str(correction.get("auteur") or "").strip() or len(str(correction.get("motif") or "").strip()) < 10:
            raise ReferentielInvalide("une correction de famille porte son auteur et son motif")
        motif = (f"corrigée par {correction['auteur']} : {correction['motif']} "
                 f"(le système proposait « {choisie} » : {motif})")
        choisie, auteur = correction["famille"], correction["auteur"]
    f = familles[choisie]
    return Famille(choisie, f["libelle"], f.get("gabarit") is not None, auteur, motif, tuple(indices),
                   recoupement)


# ── 2. Les comptes ────────────────────────────────────────────────────────────────────────────────

def exceptions_de(emetteur: str, gabarit: SC.Gabarit) -> tuple[Classement, ...]:
    """Les exceptions de CET émetteur, validées contre le gabarit : refusées sans motif ni pièce."""
    out: list[Classement] = []
    for e in referentiel().get("exceptions") or ():
        if e.get("emetteur") != emetteur:
            continue
        ligne = gabarit.lignes.get(e.get("ligne"))
        if e.get("ligne") in referentiel()["titres_de_participation"]["vers"].values():
            raise ReferentielInvalide(f"exception de {emetteur} vers « {e.get('ligne')} » : les titres de "
                                      "participation suivent la règle générale, aucune exception par société")
        if ligne is None or not ligne.recettes_par_emetteur:
            raise ReferentielInvalide(f"exception de {emetteur} vers « {e.get('ligne')} » : pas une ligne à "
                                      "reclassement du gabarit")
        motif, piece = str(e.get("motif") or "").strip(), str(e.get("piece") or "").strip()
        if len(motif) < 40 or not piece.startswith("http"):
            raise ReferentielInvalide(f"exception de {emetteur} vers « {ligne.id} » sans motif écrit ni pièce")
        concepts = tuple(e.get("concepts") or ())
        if not concepts:
            raise ReferentielInvalide(f"exception de {emetteur} vers « {ligne.id} » sans concept")
        out.append(Classement(ligne.id, concepts, ORIGINE_EXCEPTION, motif, piece))
    if len({c.ligne for c in out}) != len(out):
        raise ReferentielInvalide(f"{emetteur} : deux exceptions vers la même ligne")
    return tuple(out)


def _periodes(faits: Mapping[str, Any], gabarit: SC.Gabarit) -> tuple[list[SC.Periode], list[str]]:
    """Les périodes de la reconstitution reprise ; sans aucun exercice, le dernier bilan déposé seul
    (une société récemment introduite reçoit ce qui existe, C10)."""
    periodes, refus = SC.periodes_du_socle(dict(faits), gabarit)
    if periodes:
        return periodes, refus
    dernier = None
    for recette in gabarit.lignes[LIGNE_ANCRE_BILAN].recettes:
        for concept in recette:
            d = _dernier_instant(faits.get(concept) or [])
            if d and (dernier is None or d[0] > dernier):
                dernier = d[0]
    if dernier is not None:
        periodes = [SC.Periode(f"B{dernier}", "dernier_bilan", "instant", dernier, f"Dernier bilan au {dernier}")]
    return periodes, refus


def _manques_des_comptes(socle: SC.SocleComptes, refus: list[str]) -> list[Manque]:
    lib = referentiel()["manques"]

    def m(objet: str, detail: str) -> Manque:
        return Manque(objet, lib[objet]["libelle"], detail, lib[objet]["genre"] or "")

    manques: list[Manque] = []
    exercices = [p for p in socle.periodes if p.nature == "exercice" and p.cadrage == "flux"]
    if not exercices:
        manques.append(m("sans_exercice", "; ".join(r for r in refus if "exercice" in r)
                         or "aucun exercice annuel déposé"))
    elif len(exercices) < SC.NB_EXERCICES:
        manques.append(m("exercices_incomplets",
                         f"{len(exercices)} exercice(s) clos dans les données structurées, le gabarit en "
                         f"demande {SC.NB_EXERCICES}"))
    for p in socle.periodes:
        if p.nature == "douze_mois":
            c = socle.cellules.get((LIGNE_ANCRE_EXERCICES, p.id))
            if c is None or c.valeur is None:
                manques.append(replace(m("douze_mois", f"{p.libelle} : l'identité exercice + cumul − cumul "
                                                       "comparable n'a pas tous ses termes"), periodes=(p.fin,)))
    if not any(p.cadrage == "instant" for p in socle.periodes):
        manques.append(m("dernier_bilan", "; ".join(r for r in refus if "actif" in r) or "aucun bilan"))
    return manques


def _lire_rapports(rapports: Sequence[Mapping[str, Any]]) -> tuple[list[Rapport], list[str]]:
    lus, illisibles = [], []
    for x in rapports:
        if x.get("annuel_balise") is not None:
            continue                # rapport européen : ses titres sont une ligne de son bilan (`_titres`)
        try:
            lus.append(lire_rapport(x["fichiers"], document=x["document"], depot=x.get("depot") or "",
                                    publie_le=x.get("publie_le") or ""))
        except RapportIllisible as exc:
            illisibles.append(f"{x.get('depot') or x['document']} : {exc}")
    return sorted(lus, key=lambda r: (r.publie_le, r.depot), reverse=True), illisibles


def _soldes(gabarit: SC.Gabarit, socle: SC.SocleComptes, periode: str, lignes: set[str]) -> dict[str, float | None]:
    """Pour chaque ligne de participations : le solde « autres … » de l'équation où elle figure, tel que
    le premier passage l'a calculé (ce qui l'absorbait quand elle comptait zéro)."""
    out: dict[str, float | None] = {}
    for eq in gabarit.equations:
        for t in eq.composantes:
            if t.ligne in lignes and eq.reste is not None:
                out[t.ligne] = socle.valeur(eq.reste.ligne, periode)
    return out


_SITUES = (PT.SEPARE, PT.DEJA_HORS, PT.RANGE_AILLEURS)   # l'emplacement est lu, quoi qu'on en fasse


def _bilan_clos(r: Rapport, concepts_actif: tuple[str, ...]) -> str:
    """Le bilan que le rapport clôt : le dernier instant où il publie l'actif (sans axe). Lu dans le
    rapport, sans libellé ni formulaire : les autres faits datés plus tard (la page de garde) n'en sont pas."""
    return max((i for i in r.instants() if any(r.valeur(c, i) is not None for c in concepts_actif)), default="")


def _titres(socle: SC.SocleComptes, gabarit: SC.Gabarit, rapports: list[Rapport], illisibles: list[str],
            europeens: set[str] = frozenset()) -> tuple[list[Participation], dict[tuple[str, str], SC.Cellule], list[Classement], list[Manque]]:
    """La règle générale des titres de participation, instant par instant. Parmi les rapports qui
    couvrent le bilan, fait foi celui qui SITUE LE PLUS de titres (séparés, déjà hors du capital ou rangés
    dans une autre ligne : l'emplacement est lu) ; à égalité, celui qui en MENTIONNE le plus (un rapport
    muet sur les titres ne fait pas disparaître un montant qu'un autre nomme sans le situer) ; puis celui
    que le bilan clôt, puis le plus récent (un rapport refait). Ni « le plus récent » ni « celui qu'il
    clôt » ne suffisent seuls (NVDA réel, 2026-12-05) : le trimestriel d'août reprend le bilan du
    25/01/2026 sans l'emplacement de 22 251 M de titres que le rapport annuel donne ; le rapport annuel
    de 2025 laisse 3 387 M sans emplacement que le rapport annuel suivant situe, en comparatif ; et le
    rapport annuel de 2023 ne dit rien de 288 M que le suivant nomme. Le critère est l'emplacement lu,
    pas la séparation : des titres déjà hors du capital comptent autant que des titres séparés. Un instant
    sans rapport n'est pas touché (le côté prudent). Un bilan lu dans un rapport EUROPÉEN (`europeens` : leurs
    dépôts) n'est pas un manque : le référentiel international présente les titres mis en équivalence et les
    actifs financiers à long terme sur leurs propres lignes, que la grille sort déjà du capital."""
    ref = referentiel()["titres_de_participation"]
    lib = referentiel()["manques"]
    racine = lambda cle: tuple(c for r in gabarit.lignes[ref["racines"][cle]].recettes for c in r)
    concepts_actif, concepts_ac = racine("actif"), racine("actif_courant")
    vers_lignes = set(ref["vers"].values())
    rels_tous: list[Participation] = []
    imposees: dict[tuple[str, str], SC.Cellule] = {}
    non_lus: list[str] = []
    for p in (p for p in socle.periodes if p.cadrage == "instant"):
        couvrants = [r for r in rapports if any(r.valeur(c, p.fin) is not None for c in concepts_actif)]
        if not couvrants:
            actif = socle.cellules.get((LIGNE_ANCRE_BILAN, p.id))
            if actif is not None and any(l.get("accn") in europeens for l in actif.lectures):
                continue
            non_lus.append(p.fin)
            continue
        lu_par = {l["concept"]: c.ligne for c in socle.cellules.values() if c.periode == p.id
                  for l in c.lectures if l.get("concept") and str(l.get("end")) == p.fin}
        soldes = _soldes(gabarit, socle, p.id, vers_lignes)
        lectures_du_bilan = [
            (r, PT.garder(PT.releves(r, p.fin, ref, concepts_actif=concepts_actif,
                                     concepts_actif_courant=concepts_ac, lu_par=lu_par), soldes))
            for r in couvrants]   # `couvrants` garde l'ordre des rapports : le plus récent d'abord
        r, rels = min(enumerate(lectures_du_bilan), key=lambda ir: (
            -sum(x.montant for x in ir[1][1] if x.decision in _SITUES),
            -sum(x.montant for x in ir[1][1]),
            _bilan_clos(ir[1][0], concepts_actif) != p.fin, ir[0]))[1]
        rels_tous += rels
        for vers in sorted({x.vers for x in rels if x.decision == PT.SEPARE}):
            pris = [x for x in rels if x.decision == PT.SEPARE and x.vers == vers]
            lectures = [{**f, "document": x.document, "accn": x.depot, "filed": r.publie_le,
                         "ligne_du_bilan": x.ligne_du_bilan} for x in pris for f in x.faits]
            imposees[(vers, p.id)] = SC.Cellule(vers, p.id, "depose" if len(lectures) == 1 else "par_somme",
                                                sum(x.montant for x in pris), lectures)
    classements = []
    for vers in sorted({v for v, _ in imposees}):
        separes = [x for x in rels_tous if x.decision == PT.SEPARE and x.vers == vers]
        classements.append(Classement(
            vers, tuple(sorted({x.ligne_du_bilan for x in separes})), ORIGINE_REGLE,
            "règle générale : titres de participation lus dans les données détaillées du rapport, à "
            "l'emplacement où la société les range, sortis du capital employé",
            ", ".join(sorted({x.depot or x.document for x in separes}))))
    manques = []
    if non_lus or illisibles:
        detail = (f"bilans au {', '.join(non_lus)} : rien n'est séparé (capital employé plus grand, rendement "
                  "plus bas) ; un ratio qui mêle ces bilans et des bilans lus n'est pas homogène") if non_lus else ""
        manques.append(Manque("titres_non_lus", lib["titres_non_lus"]["libelle"],
                              "; ".join(x for x in [detail] + [f"illisible : {i}" for i in illisibles] if x),
                              lib["titres_non_lus"]["genre"] or "", periodes=tuple(non_lus)))
    douteux = [x for x in rels_tous if x.decision in (PT.NON_LOCALISE, PT.NON_RAPPROCHE, PT.REFUSE,
                                                       PT.RANGE_AILLEURS)]
    if douteux:
        manques.append(Manque("titres_non_localises", lib["titres_non_localises"]["libelle"],
                              "; ".join(f"{x.instant} : {PT._m(x.montant)} — {x.motif}" for x in douteux),
                              lib["titres_non_localises"]["genre"] or ""))
    return rels_tous, imposees, classements, manques


def methode_perimee(comptes: Comptes) -> bool:
    """Les comptes ont été établis sous une autre méthode que la courante : un autre contrat (une règle du
    code a changé), un autre référentiel, ou un autre gabarit pour leur famille. Ils sont alors à refaire,
    comme un fonds retraite ses chiffres quand sa méthode change."""
    if comptes.version_contrat != VERSION_CONTRAT or comptes.version_referentiel != referentiel()["version"]:
        return True
    famille = _familles().get(comptes.famille.id) or {}
    return bool(famille.get("gabarit") and comptes.version_gabarit
                and _gabarit(famille["gabarit"]).version != comptes.version_gabarit)


def etablir(faits: Mapping[str, Any], *, emetteur: str, document: str, code_activite: int | None = None,
            correction: Mapping[str, str] | None = None,
            rapports: Sequence[Mapping[str, Any]] = ()) -> Comptes:
    lib = referentiel()["manques"]
    version_ref = referentiel()["version"]
    if not faits:
        famille = determiner_famille({}, code_activite=code_activite, correction=correction)
        return Comptes(emetteur, SANS_DONNEES, famille, document,
                       manques=(Manque("sans_donnees_structurees", lib["sans_donnees_structurees"]["libelle"],
                                       "aucun concept lu", lib["sans_donnees_structurees"]["genre"] or ""),),
                       version_referentiel=version_ref)
    monnaie, faits = monnaie_des_comptes(faits)
    famille = determiner_famille(faits, code_activite=code_activite, correction=correction)
    if not famille.a_un_gabarit:
        return Comptes(emetteur, FAMILLE_SANS_GABARIT, famille, document,
                       manques=(Manque("famille_sans_gabarit", lib["famille_sans_gabarit"]["libelle"],
                                       f"famille « {famille.libelle} » : {famille.motif}"),),
                       version_referentiel=version_ref)
    gabarit = _gabarit(_familles()[famille.id]["gabarit"])
    classements = exceptions_de(emetteur, gabarit)
    reclassements = tuple(SC.Reclassement(c.ligne, c.concepts, c.motif, c.piece) for c in classements)
    periodes, refus = _periodes(faits, gabarit)
    socle = SC.reconstituer(dict(faits), gabarit, reclassements=reclassements, periodes=(periodes, refus))
    lus, illisibles = _lire_rapports(rapports)
    europeens = {x.get("depot") for x in rapports if x.get("annuel_balise") is not None}
    titres, imposees, par_regle, manques_titres = _titres(socle, gabarit, lus, illisibles, europeens)
    if imposees:
        socle = SC.reconstituer(dict(faits), gabarit, reclassements=reclassements, periodes=(periodes, refus),
                                imposees=imposees)
    classements = classements + tuple(par_regle)
    cases = tuple(
        Case(c.ligne, c.periode, c.etat, c.valeur,
             tuple({"document": document, **l} for l in c.lectures), c.equation or "")
        for c in socle.cellules.values())
    bouclages = tuple(Bouclage(c.equation, c.periode, c.statut, c.ecart) for c in socle.controles)
    manques = _manques_des_comptes(socle, list(socle.refus)) + manques_titres
    if europeens and not any(p.nature in _natures_intermediaires() for p in socle.periodes):
        # Un semestre ou un trimestre européen n'existe qu'en texte : la grille s'arrête à l'exercice, le dossier non.
        clos = max((p.fin for p in socle.periodes if p.nature == "exercice"), default="")
        m = lib["intermediaires_en_texte"]
        manques.append(Manque("intermediaires_en_texte", m["libelle"], f"depuis le {clos}", m["genre"], periodes=(clos,) if clos else ()))
    etat = RECONSTITUES if socle.periodes else SANS_DONNEES
    comptes = Comptes(
        emetteur, etat, famille, document,
        periodes=tuple(Periode(p.id, p.nature, p.cadrage, p.fin, p.libelle) for p in socle.periodes),
        cases=cases, bouclages=bouclages, classements=classements, manques=tuple(manques),
        participations=tuple(titres),
        version_gabarit=socle.version_gabarit, version_referentiel=version_ref, monnaie=monnaie)
    if etat != RECONSTITUES:
        return comptes
    ventilation, illisibles_v = SG.ventiler(_structure(comptes), gabarit, rapports, referentiel())
    return replace(comptes, ventilation=ventilation,
                   manques=comptes.manques + tuple(_manques_de_ventilation(ventilation, illisibles_v)))


def _manques_de_ventilation(v, illisibles: list[str]) -> list[Manque]:
    """Une ventilation non relevée (aucun rapport lisible), ou dont le chiffre d'affaires ne retombe pas
    sur le total publié (un découpage, à une période complète) : nommées."""
    lib = referentiel()["manques"]

    def m(objet: str, detail: str) -> Manque:
        return Manque(objet, lib[objet]["libelle"], detail, lib[objet]["genre"] or "")

    if v is None:
        return [m("ventilation_non_lue", "; ".join(illisibles) or "aucun rapport détaillé collecté")]
    ecarts = [f"{r.axe} ({r.decoupage}) au {r.periode} : reste {PT._m(r.reste)}" for r in v.raccords
              if r.niveau == SG.TOTAL and r.ligne == SG.LIGNE_QUI_BOUCLE and r.statut == SG.NON_VENTILE]
    invariants = [r for r in v.refus if r not in illisibles]
    return [m("ventilation_non_raccordee", "; ".join(ecarts + invariants))] if ecarts or invariants else []


# ── Les demandes au fil du dossier (lot 4, C8 ; M3 §2, 1 bis) ───────────────────────────────────

# Les conditions d'une règle de demande (vocabulaire du référentiel, section `demandes_au_fil_du_dossier`).
QUAND_PERIODES_INTERMEDIAIRES = "periodes_intermediaires"     # des cases viennent de comptes intermédiaires
QUAND_MANQUE_DEPUIS_LA_CLOTURE = "manque_depuis_la_cloture"   # un manque touche la clôture ou après
QUAND_MANQUE_AVANT_LA_CLOTURE = "manque_avant_la_cloture"     # ne reste qu'un manque d'avant la clôture
_QUANDS = (QUAND_PERIODES_INTERMEDIAIRES, QUAND_MANQUE_DEPUIS_LA_CLOTURE, QUAND_MANQUE_AVANT_LA_CLOTURE)


def _cloture(comptes: Comptes) -> str:
    """La date d'où M4 compte « depuis la clôture » : la fin du dernier exercice reconstitué ; sans
    exercice, la plus ancienne des périodes intermédiaires (le dernier bilan d'une société récemment
    introduite) ; sans rien, ""."""
    exercices = [p.fin for p in comptes.periodes if p.nature == "exercice"]
    if exercices:
        return max(exercices)
    inter = [p.fin for p in comptes.periodes if p.nature in _natures_intermediaires()]
    return min(inter) if inter else ""


def _natures_intermediaires() -> tuple[str, ...]:
    return tuple(referentiel()["demandes_au_fil_du_dossier"]["natures_intermediaires"])


def demandes_au_fil(comptes: Comptes) -> tuple[DemandeAuFil, ...]:
    """Ce que M4 demande à la collecte, au vu de ce qu'il a pu établir : on remonte jusqu'à ce qui est
    nécessaire, pas plus (M3 §2, 1 bis). Pur, sans modèle : chaque règle du référentiel lit les
    périodes reconstituées et les manques datés. Le plus récent d'abord : les rapports d'avant la
    clôture ne sont demandés qu'une fois ceux d'après lus (le manque qui reste dit ce qui manque
    vraiment). Une même (genre, date) n'est demandée qu'une fois, ses motifs réunis."""
    section = referentiel()["demandes_au_fil_du_dossier"]
    connus = set(referentiel()["manques"])
    for regle in section["regles"]:
        if (regle.get("quand") not in _QUANDS or not str(regle.get("genre", "")).strip()
                or not str(regle.get("id", "")).strip() or not set(regle.get("manques", ())) <= connus
                or (regle["quand"] != QUAND_PERIODES_INTERMEDIAIRES and not regle.get("manques"))):
            raise ReferentielInvalide(f"règle de demande au fil du dossier mal formée : {regle}")
    cloture = _cloture(comptes)
    if not cloture:
        return ()
    rendues: dict[tuple[str, str], DemandeAuFil] = {}

    def ajouter(regle: Mapping[str, Any], depuis: str, motif: str) -> None:
        cle = (regle["genre"], depuis)
        if cle in rendues:
            avant = rendues[cle]
            rendues[cle] = replace(avant, regles=tuple(dict.fromkeys(avant.regles + (regle["id"],))),
                                   motif=f"{avant.motif} ; {motif}")
        else:
            rendues[cle] = DemandeAuFil(regle["genre"], depuis, (regle["id"],), motif)

    for regle in tuple(section["regles"]):
        if regle["quand"] == QUAND_PERIODES_INTERMEDIAIRES:
            inter = sorted(p.fin for p in comptes.periodes if p.nature in _natures_intermediaires())
            if inter:
                ajouter(regle, cloture, f"{regle['motif']} ({', '.join(dict.fromkeys(inter))})")
            continue
        vises = [m for m in comptes.manques if m.objet in regle["manques"]]
        for m in vises:
            apres = [d for d in m.periodes if d >= cloture]
            avant = [d for d in m.periodes if d < cloture]
            if regle["quand"] == QUAND_MANQUE_DEPUIS_LA_CLOTURE and (apres or not m.periodes):
                ajouter(regle, cloture, m.libelle + (f" ({', '.join(apres)})" if apres else ""))
            elif regle["quand"] == QUAND_MANQUE_AVANT_LA_CLOTURE and avant and not apres:
                ajouter(regle, min(avant), f"{m.libelle} ({', '.join(avant)})")
    return tuple(rendues.values())


# ── Les ratios maison, recalculés à la lecture ────────────────────────────────────────────────────

def _structure(comptes: Comptes) -> dict[str, Any]:
    """La forme que lisent les ratios repris : périodes et cellules {« ligne|période » : {v, e}}."""
    return {
        "periodes": [asdict(p) for p in comptes.periodes],
        "cellules": {f"{c.ligne}|{c.periode}": {"v": c.valeur, "e": c.etat} for c in comptes.cases},
    }


def _valeur(v: RM.Valeur) -> dict[str, Any]:
    return {"valeur": v.valeur, "motif": v.motif}


def ratios(comptes: Comptes) -> dict[str, Any]:
    structure = _structure(comptes)
    exercices = [{"fin": l.fin, **{k: _valeur(getattr(l, k)) for k in l.__dataclass_fields__ if k != "fin"}}
                 for l in RM.table_des_ratios(structure)]
    synthese = []
    for r in RM.RATIOS.values():
        valeur, periode_ou_motif = RM.ratio_du_socle(structure, r.id)
        synthese.append({"id": r.id, "libelle": r.libelle, "unite": r.unite, "definition": r.definition,
                         "valeur": valeur,
                         "periode" if valeur is not None else "motif": periode_ou_motif})
    s = f"M{signe(comptes.monnaie)}"          # les définitions reprises écrivent « M$ » : la monnaie est celle des comptes
    dans = lambda x: x.replace("M$", s) if isinstance(x, str) else {k: dans(v) for k, v in x.items()} if isinstance(x, dict) else [dans(v) for v in x] if isinstance(x, list) else x  # noqa: E731
    return {"version_ratios": RM.VERSION_RATIOS, "exercices": dans(exercices), "synthese": dans(synthese)}


def empreinte(comptes: Comptes) -> tuple:
    return (VERSION_CONTRAT, comptes.version_gabarit, comptes.version_referentiel, RM.VERSION_RATIOS,
            comptes.famille.id, comptes.famille.auteur, comptes.document, comptes.etat,
            tuple(sorted((c.ligne, c.periode, c.etat, c.valeur) for c in comptes.cases)),
            tuple(sorted((c.ligne, ",".join(c.concepts), c.origine) for c in comptes.classements)),
            tuple(sorted((p.instant, p.ligne_du_bilan, p.decision, p.montant, p.document)
                         for p in comptes.participations)),
            _empreinte_ventilation(comptes.ventilation))


def _empreinte_ventilation(v) -> tuple:
    if v is None:
        return ()
    return (v.statut, tuple(sorted(d for d, _, _ in v.rapports)),
            tuple(sorted((c.axe, c.ligne, c.membre, c.periode, c.origine, c.valeur, c.depot) for c in v.cellules)),
            tuple(sorted((d.axe, d.id, d.membres) for d in v.decoupages)))
