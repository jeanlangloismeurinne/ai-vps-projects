"""Cœur des filtres (M5) — pur : ni base, ni réseau, ni modèle. Il lit les comptes de M4 par leur contrat,
les paramètres du fonds dans `referentiel.json`, et ne nomme aucune ligne, aucun seuil, aucune société.

Les règles (dossier `roadmap/archive/V3-M5-filtres.md`) :
- autonomie : liquidités au dernier bilan / consommation retenue × 12 ; consommation retenue = la plus
  forte du constaté (− flux disponible sur la dernière période de douze mois) et de la prévision de la
  direction (#105) ; une hausse de la consommation sur un an, ou le passage de la génération à la
  consommation, se signale aussi ; un placement non relevé compte pour zéro (autonomie minorée, dit) ;
- dette (#104) : dette brute, part à un an, dette nette = brute − liquidités (non établie si un placement
  n'est pas relevé) ; rapportée au flux disponible ;
- compétence : famille de comptes sans grille, ou spécialité exclue par le fonds ;
- clauses et qui décide : lus dans les documents (lot 2, `lecture.py`) ; le niveau est celui que le
  référentiel attache à la nature de chaque constat cité ; non lus, ou lus sans constat qui tranche, ils sont
  « non examinés », jamais « rien à signaler ». La prévision de la direction lue nourrit l'autonomie (#105).
"""
from __future__ import annotations

import copy
import json
import re
from contextvars import ContextVar
from datetime import date
from pathlib import Path
from typing import Any, Mapping

from app.modules.comptes import contrat as m4

from . import contrat as F

_REFERENTIEL = Path(__file__).resolve().parent / "referentiel.json"
_ETAT_RECONSTITUES = "reconstitues"
_NON_DEPOSE = "non_depose"
_NATURE_DERNIER_BILAN = "dernier_bilan"
_NATURE_DOUZE_MOIS = "douze_mois"
_NATURE_EXERCICE = "exercice"
_CADRAGE_FLUX = "flux"
_CADRAGE_INSTANT = "instant"
_LECTURE_NON_FAITE = "lecture non faite : les documents qui le disent n'ont pas encore été lus (lot 2)"
_GRAVITE = {F.RIEN_A_SIGNALER: 0, F.A_SURVEILLER: 1, F.ALERTE: 2}


# ── Paramètres du fonds ──────────────────────────────────────────────────────────────────────────────

def referentiel() -> dict[str, Any]:
    with _REFERENTIEL.open(encoding="utf-8") as f:
        return json.load(f)


def _valider(ref: Mapping[str, Any]) -> None:
    ids = [f.get("id") for f in ref.get("filtres", ())]
    attendus = ["autonomie", "dette", "clauses", "qui_decide", "competence"]
    if sorted(ids) != sorted(attendus):
        raise F.ReferentielInvalide(f"filtres déclarés {ids} ≠ filtres du contrat {attendus}")
    a = ref["autonomie"]
    if not 0 < float(a["alerte_sous_mois"]) < float(a["a_surveiller_sous_mois"]):
        raise F.ReferentielInvalide("seuils d'autonomie : il faut 0 < alerte < à surveiller")
    if float(a["hausse_de_la_consommation"]) <= 0:
        raise F.ReferentielInvalide("seuil de hausse de la consommation : il doit être positif")
    bas, haut = a["periode_un_an_avant_mois"]
    if not 0 < bas <= 12 <= haut:
        raise F.ReferentielInvalide("fenêtre de la période d'un an avant : il faut 0 < bas ≤ 12 ≤ haut")
    if float(ref["dette"]["a_surveiller_dette_nette_en_annees_de_flux"]) <= 0:
        raise F.ReferentielInvalide("seuil de dette nette en années de flux : il doit être positif")
    lignes = ref["lignes"]
    for cle in ("liquidites", "liquidites_indispensables", "flux_disponible", "dette_a_un_an", "dette_au_dela",
                "obligations_locatives", "actions_emises"):
        if not lignes.get(cle):
            raise F.ReferentielInvalide(f"ligne des comptes non déclarée : {cle}")
    if not set(lignes["liquidites_indispensables"]) <= set(lignes["liquidites"]):
        raise F.ReferentielInvalide("une liquidité indispensable doit être une liquidité")
    lecture = ref.get("lecture")
    if lecture is not None:
        niveaux_permis = (F.RIEN_A_SIGNALER, F.A_SURVEILLER, F.ALERTE, None)
        for sid, sujet in lecture["sujets"].items():
            if sujet.get("filtre") not in attendus:
                raise F.ReferentielInvalide(f"lecture « {sid} » : filtre inconnu {sujet.get('filtre')!r}")
            if not sujet.get("expressions") or not sujet.get("natures"):
                raise F.ReferentielInvalide(f"lecture « {sid} » : ni expression ni nature")
            for nid, n in sujet["natures"].items():
                if n.get("niveau") not in niveaux_permis:
                    raise F.ReferentielInvalide(f"lecture « {sid} », nature « {nid} » : niveau {n.get('niveau')!r}")
                if n.get("montant") and sujet["filtre"] != "autonomie":
                    raise F.ReferentielInvalide(f"lecture « {sid} » : un montant ne nourrit que l'autonomie")
        if int(lecture["passages_max"]) < 1:
            raise F.ReferentielInvalide("lecture : au moins un passage")


valider = _valider


# ── Lecture des comptes ──────────────────────────────────────────────────────────────────────────────

_SIGNE: ContextVar[str] = ContextVar("signe", default="$")      # la monnaie des comptes lus, posée par `etablir`


def _m(v: float | None) -> str:
    if v is None:
        return "n.d."
    return f"{v / 1e6:,.0f} M{_SIGNE.get()}".replace(",", " ")


def _mois_entre(a: str, b: str) -> float:
    """Mois (fractionnaires) de la date `a` à la date `b`."""
    return (date.fromisoformat(b) - date.fromisoformat(a)).days / (365.25 / 12)


def _piece_case(case: Any, libelle: str) -> F.Piece:
    return F.Piece(genre="case", libelle=libelle, valeur=case.valeur, periode=case.periode, etat=case.etat,
                   origines=tuple(dict(o) for o in case.origines))


def _lire(comptes: Any, lignes: list[str] | tuple[str, ...], periode: Any):
    """Somme des lignes à une période : (total, pièces, lignes non relevées). Une case « non déposée »
    compte pour zéro et est nommée ; une case absente aussi."""
    total, pieces, manquantes = 0.0, [], []
    for ligne in lignes:
        c = comptes.case(ligne, periode.id)
        if c is None or c.etat == _NON_DEPOSE or c.valeur is None:
            if c is not None and c.valeur is None and c.etat != _NON_DEPOSE:
                pieces.append(_piece_case(c, f"{ligne} au {periode.fin}"))
                continue           # un zéro déclaré (compte_zero) : mesuré, pas manquant (#47)
            manquantes.append(ligne)
            continue
        total += c.valeur
        pieces.append(_piece_case(c, f"{ligne} au {periode.fin}"))
    return total, pieces, manquantes


def _dernier_bilan(comptes: Any):
    instants = [p for p in comptes.periodes if p.cadrage == _CADRAGE_INSTANT]
    if not instants:
        return None
    derniers = [p for p in instants if p.nature == _NATURE_DERNIER_BILAN]
    return derniers[0] if derniers else max(instants, key=lambda p: p.fin)


def _periodes_de_douze_mois(comptes: Any):
    """Les périodes de flux d'un an (exercices et douze derniers mois), de la plus récente à la plus ancienne."""
    flux = [p for p in comptes.periodes
            if p.cadrage == _CADRAGE_FLUX and p.nature in (_NATURE_EXERCICE, _NATURE_DOUZE_MOIS)]
    return sorted(flux, key=lambda p: (p.fin, p.nature == _NATURE_DOUZE_MOIS), reverse=True)


def _composantes(comptes: Any, case: Any) -> list[F.Piece]:
    """Une case calculée n'a pas d'origine propre : ses pièces sont les cases de son équation (M4)."""
    if case.origines or "=" not in (case.equation or ""):
        return []
    droite = case.equation.split("=", 1)[1]
    out = []
    for ligne in re.findall(r"[a-z][a-z0-9_]*", droite):
        c = comptes.case(ligne, case.periode)
        if c is not None:
            out.append(_piece_case(c, f"{ligne}, composante de « {case.equation} »"))
    return out


def _flux_disponible(comptes: Any, ref: Mapping[str, Any], periode: Any):
    """(valeur, pièces) du flux disponible sur une période ; (None, []) s'il n'est pas établi."""
    c = comptes.case(ref["lignes"]["flux_disponible"], periode.id)
    if c is None or c.valeur is None:
        return None, []
    return c.valeur, [_piece_case(c, f"flux de trésorerie disponible, {periode.libelle.lower()}"),
                      *_composantes(comptes, c)]


def _manques_m4(comptes: Any) -> str:
    return " ; ".join(m.libelle for m in comptes.manques) or "aucun manque nommé par les comptes"


# ── Les filtres ──────────────────────────────────────────────────────────────────────────────────────

def _libelles(ref: Mapping[str, Any]) -> dict[str, str]:
    return {f["id"]: f["libelle"] for f in ref["filtres"]}


def _pire(niveaux: list[str]) -> str:
    return max(niveaux, key=lambda n: _GRAVITE[n]) if niveaux else F.RIEN_A_SIGNALER


def _prevision_lue(lu: F.LectureSujet | None) -> F.Prevision | None:
    """La prévision de dépenses citée : celle du document le plus récent ; à date égale, la plus forte (#105)."""
    chiffrees = [c for c in (lu.constats if lu else ()) if c.montant is not None]
    if not chiffrees:
        return None
    c = max(chiffrees, key=lambda c: (c.piece.origines[0].get("publie_le") or "", c.montant))
    return F.Prevision(valeur=c.montant, libelle=c.libelle, piece=c.piece)


def _cite(c: F.Constat) -> str:
    o = c.piece.origines[0] if c.piece.origines else {}
    n = int(referentiel()["lecture"]["motif_caracteres_max"])
    extrait = c.piece.libelle if len(c.piece.libelle) <= n else c.piece.libelle[:n - 1] + "…"
    return f"« {extrait} » ({o.get('genre', '')}, publié le {o.get('publie_le') or 'date inconnue'})"


def _autonomie(comptes: Any, ref: Mapping[str, Any], lib: str, prevision: F.Prevision | None,
               lu: F.LectureSujet | None = None) -> F.Filtre:
    a, L = ref["autonomie"], ref["lignes"]
    if not comptes.famille.a_un_gabarit:
        return F.Filtre("autonomie", lib, F.SANS_OBJET, raison=(
            f"famille de comptes « {comptes.famille.libelle} » : l'accès au marché des capitaux fait partie de son "
            "exploitation, la question se pose en liquidité réglementaire, pas en autonomie"))
    bilan = _dernier_bilan(comptes)
    annuelles = _periodes_de_douze_mois(comptes)
    if comptes.etat != _ETAT_RECONSTITUES or bilan is None or not annuelles:
        return F.Filtre("autonomie", lib, F.NON_EXAMINE, raison=(
            "pas de consommation de trésorerie mesurable sur douze mois : " + _manques_m4(comptes)))
    recente = annuelles[0]
    fcf, piece_fcf = _flux_disponible(comptes, ref, recente)
    if fcf is None:
        return F.Filtre("autonomie", lib, F.NON_EXAMINE, raison=(
            f"flux de trésorerie disponible non établi ({recente.libelle.lower()}) : " + _manques_m4(comptes)))
    liq, pieces, manquantes = _lire(comptes, L["liquidites"], bilan)
    if set(manquantes) & set(L["liquidites_indispensables"]):
        return F.Filtre("autonomie", lib, F.NON_EXAMINE, raison=(
            f"trésorerie non relevée au {bilan.fin} : " + _manques_m4(comptes)))
    pieces.extend(piece_fcf)
    motifs: list[str] = []
    niveaux: list[str] = []
    constatee = -fcf
    retenue, source = constatee, "constatée"
    if prevision is not None:
        pieces.append(prevision.piece)
        if prevision.valeur > constatee:
            retenue, source = prevision.valeur, "prévue par la direction"
    emissions = comptes.case(L["actions_emises"], recente.id)
    mesure: dict[str, Any] = {
        "liquidites": liq, "au": bilan.fin, "consommation_constatee": constatee,
        "periode_constatee": recente.libelle, "consommation_prevue": prevision.valeur if prevision else None,
        "consommation_retenue": retenue, "source_retenue": source, "mois": None,
        "placements_non_releves": list(manquantes),
        "actions_emises": emissions.valeur if emissions is not None else None,
    }
    if emissions is not None and emissions.valeur:
        pieces.append(_piece_case(emissions, f"actions émises, {recente.libelle.lower()}"))
    if lu is not None:
        mesure["lecture"] = lu.statut if lu.statut == F.LUE else f"{lu.statut} : {lu.raison}"
        for c in lu.constats:
            if c.montant is not None:
                continue                      # la prévision est portée par `prevision`
            pieces.append(c.piece)
            if c.niveau is None:
                mesure.setdefault("annonces_de_la_direction", []).append(c.piece.libelle)
            else:
                niveaux.append(c.niveau)
                motifs.append(f"{c.libelle} : {_cite(c)}")
    reserve = (f" (minorée : {', '.join(manquantes)} non relevé(s), compté(s) pour zéro)" if manquantes else "")
    if retenue <= 0:
        niveaux.append(F.RIEN_A_SIGNALER)
        motifs.append(f"la société génère de la trésorerie : {_m(fcf)} de flux disponible, "
                      f"{recente.libelle.lower()} ; {_m(liq)} de liquidités au {bilan.fin}")
    else:
        mois = liq / retenue * 12
        mesure["mois"] = mois
        phrase = (f"{mois:.0f} mois d'autonomie{reserve} : {_m(liq)} de liquidités au {bilan.fin} pour une "
                  f"consommation {source} de {_m(retenue)} par an")
        if prevision is not None and source != "constatée":
            phrase += f" (constatée : {_m(constatee)}, {recente.libelle.lower()})"
        if mois < float(a["alerte_sous_mois"]):
            niveaux.append(F.ALERTE)
            motifs.append(phrase + f" — sous {a['alerte_sous_mois']} mois, une levée de fonds est imminente")
        elif mois < float(a["a_surveiller_sous_mois"]):
            niveaux.append(F.A_SURVEILLER)
            motifs.append(phrase + f" — sous {a['a_surveiller_sous_mois']} mois, une levée de fonds est probable")
        else:
            niveaux.append(F.RIEN_A_SIGNALER)
            motifs.append(phrase)
    # La tendance : la même mesure un an plus tôt.
    bas, haut = a["periode_un_an_avant_mois"]
    avant = [p for p in annuelles[1:] if bas <= _mois_entre(p.fin, recente.fin) <= haut]
    if avant:
        precedente = min(avant, key=lambda p: abs(_mois_entre(p.fin, recente.fin) - 12))
        fcf_avant, piece_avant = _flux_disponible(comptes, ref, precedente)
        if fcf_avant is not None:
            pieces.extend(piece_avant)
            conso_avant = -fcf_avant
            mesure["consommation_un_an_avant"] = conso_avant
            mesure["periode_un_an_avant"] = precedente.libelle
            if constatee > 0 >= conso_avant:
                niveaux.append(F.A_SURVEILLER)
                motifs.append(f"la société est passée de la génération ({_m(fcf_avant)}, "
                              f"{precedente.libelle.lower()}) à la consommation de trésorerie ({_m(constatee)})")
            elif constatee > 0 and conso_avant > 0:
                hausse = constatee / conso_avant - 1
                mesure["hausse_de_la_consommation"] = hausse
                if hausse > float(a["hausse_de_la_consommation"]):
                    niveaux.append(F.A_SURVEILLER)
                    motifs.append(f"la consommation accélère : {_m(constatee)} ({recente.libelle.lower()}) contre "
                                  f"{_m(conso_avant)} ({precedente.libelle.lower()}), +{hausse:.0%}")
    return F.Filtre("autonomie", lib, _pire(niveaux), motifs=tuple(motifs), mesure=mesure, pieces=tuple(pieces))


def _lu(fid: str, lib: str, lu: F.LectureSujet | None) -> F.Filtre:
    """Un filtre qui se lit dans les textes : son niveau est le pire des niveaux attachés aux natures des
    constats cités ; sans constat qui tranche, il reste « non examiné » — jamais « rien » sans pièce."""
    if lu is None:
        return F.Filtre(fid, lib, F.NON_EXAMINE, raison=_LECTURE_NON_FAITE)
    mesure = {"lecture": lu.statut, "passages_montres": lu.passages, "documents_lus": lu.documents,
              "constats_refuses": list(lu.refuses)}
    if lu.statut != F.LUE:
        return F.Filtre(fid, lib, F.NON_EXAMINE, raison=lu.raison, mesure=mesure)
    tranchent = [c for c in lu.constats if c.niveau is not None]
    pieces = tuple(c.piece for c in lu.constats)
    if not tranchent:
        infos = "".join(f" ; lu : {c.libelle}" for c in lu.constats)
        return F.Filtre(fid, lib, F.NON_EXAMINE, mesure=mesure, pieces=pieces, raison=(
            f"{lu.passages} passage(s) lu(s), aucun ne tranche la question{infos}"
            + (f" ({len(lu.refuses)} constat(s) refusé(s))" if lu.refuses else "")))
    ordre = sorted(tranchent, key=lambda c: -_GRAVITE[c.niveau])
    return F.Filtre(fid, lib, _pire([c.niveau for c in tranchent]),
                    motifs=tuple(f"{c.libelle} : {_cite(c)}" for c in ordre), mesure=mesure, pieces=pieces)


def _dette(comptes: Any, ref: Mapping[str, Any], lib: str) -> F.Filtre:
    L = ref["lignes"]
    if not comptes.famille.a_un_gabarit:
        return F.Filtre("dette", lib, F.SANS_OBJET, raison=(
            f"famille de comptes « {comptes.famille.libelle} » : sa dette est sa matière première, elle se lit "
            "dans sa grille propre (aucune grille aujourd'hui)"))
    bilan = _dernier_bilan(comptes)
    if comptes.etat != _ETAT_RECONSTITUES or bilan is None:
        return F.Filtre("dette", lib, F.NON_EXAMINE, raison="pas de bilan reconstitué : " + _manques_m4(comptes))
    a_un_an, p1, m1 = _lire(comptes, L["dette_a_un_an"], bilan)
    au_dela, p2, m2 = _lire(comptes, L["dette_au_dela"], bilan)
    liq, p3, m3 = _lire(comptes, L["liquidites"], bilan)
    locatif, p4, _ = _lire(comptes, L["obligations_locatives"], bilan)
    pieces = p1 + p2 + p3 + p4
    brute = a_un_an + au_dela
    nette = None if m3 else brute - liq
    mesure: dict[str, Any] = {"au": bilan.fin, "dette_brute": brute, "dont_a_un_an": a_un_an, "liquidites": liq,
                              "dette_nette": nette, "obligations_locatives_non_comptees": locatif,
                              "lignes_non_relevees": m1 + m2 + m3, "annees_de_flux": None}
    annuelles = _periodes_de_douze_mois(comptes)
    fcf, pf = (_flux_disponible(comptes, ref, annuelles[0]) if annuelles else (None, []))
    pieces.extend(pf)
    motifs: list[str] = []
    niveaux: list[str] = []
    if brute == 0 and not (m1 or m2):
        return F.Filtre("dette", lib, F.RIEN_A_SIGNALER, motifs=(
            f"aucune dette financière au {bilan.fin} (obligations locatives : {_m(locatif)}, non comptées)",),
            mesure=mesure, pieces=tuple(pieces))
    if a_un_an > liq:
        niveaux.append(F.ALERTE)
        motifs.append(f"{_m(a_un_an)} de dette tombe dans l'année, plus que les {_m(liq)} de liquidités "
                      f"au {bilan.fin}")
    if nette is None:
        niveaux.append(F.A_SURVEILLER)
        motifs.append(f"dette nette non établie : {', '.join(m3)} non relevé(s) au {bilan.fin} (#104) ; "
                      f"dette brute {_m(brute)}")
    elif nette > 0:
        if fcf is None:
            niveaux.append(F.A_SURVEILLER)
            motifs.append(f"endettée en net de {_m(nette)} au {bilan.fin} ; capacité de remboursement non "
                          "mesurable (pas de flux disponible sur douze mois)")
        elif fcf <= 0:
            niveaux.append(F.A_SURVEILLER)
            motifs.append(f"endettée en net de {_m(nette)} au {bilan.fin} et consomme de la trésorerie "
                          f"({_m(fcf)} de flux disponible, {annuelles[0].libelle.lower()})")
        else:
            annees = nette / fcf
            mesure["annees_de_flux"] = annees
            seuil = float(ref["dette"]["a_surveiller_dette_nette_en_annees_de_flux"])
            if annees > seuil:
                niveaux.append(F.A_SURVEILLER)
                motifs.append(f"dette nette de {_m(nette)}, soit {annees:.1f} années de flux disponible "
                              f"(au-delà de {seuil:g})")
            else:
                niveaux.append(F.RIEN_A_SIGNALER)
                motifs.append(f"dette nette de {_m(nette)}, soit {annees:.1f} années de flux disponible")
    else:
        niveaux.append(F.RIEN_A_SIGNALER)
        motifs.append(f"trésorerie nette de {_m(-nette)} au {bilan.fin} : dette brute {_m(brute)} "
                      f"(dont {_m(a_un_an)} à un an) contre {_m(liq)} de liquidités")
    return F.Filtre("dette", lib, _pire(niveaux), motifs=tuple(motifs), mesure=mesure, pieces=tuple(pieces))


def _competence(comptes: Any, ref: Mapping[str, Any], lib: str, specialite: str) -> F.Filtre:
    fam = comptes.famille
    piece_famille = F.Piece(genre="famille", libelle=f"famille de comptes « {fam.libelle} » ({fam.auteur}) : {fam.motif}")
    exclues = tuple(ref["competence"]["specialites_exclues"])
    motifs, niveaux, pieces = [], [], [piece_famille]
    if not fam.a_un_gabarit:
        niveaux.append(F.ALERTE)
        motifs.append(f"famille de comptes « {fam.libelle} » : le fonds n'a pas de grille pour la juger")
    if specialite and specialite in exclues:
        niveaux.append(F.ALERTE)
        motifs.append(f"spécialité « {specialite} » exclue par le fonds")
        pieces.append(F.Piece(genre="parametre", libelle=f"spécialités exclues par le fonds : {', '.join(exclues)}"))
    if not niveaux:
        niveaux.append(F.RIEN_A_SIGNALER)
        motifs.append(f"famille « {fam.libelle} », dotée d'une grille ; "
                      + (f"spécialité « {specialite} » non exclue" if specialite else "sans spécialité déclarée"))
    return F.Filtre("competence", lib, _pire(niveaux), motifs=tuple(motifs),
                    mesure={"famille": fam.id, "specialite": specialite}, pieces=tuple(pieces))


def _textes_sans_comptes(f: F.Filtre, lu: F.LectureSujet | None) -> F.Filtre:
    """Une autonomie que les comptes ne mesurent pas (ou sans objet) garde ce que les textes disent : un doute
    sur la continuité de l'activité remonte même sans douze mois de comptes. La raison reste dite."""
    if f.niveau not in (F.NON_EXAMINE, F.SANS_OBJET) or lu is None:
        return f
    tranchent = [c for c in lu.constats if c.niveau is not None]
    if not tranchent:
        return f
    return F.Filtre(f.id, f.libelle, _pire([c.niveau for c in tranchent]),
                    motifs=tuple(f"{c.libelle} : {_cite(c)}" for c in tranchent),
                    mesure={"lecture": lu.statut}, pieces=tuple(c.piece for c in lu.constats),
                    raison=f"mesure par les comptes impossible — {f.raison}")


def _lecture_du_filtre(lectures: F.Lectures | None, fid: str) -> F.LectureSujet | None:
    if lectures is None:
        return None
    trouves = [s for s in lectures.sujets if s.filtre == fid]
    if len(trouves) > 1:
        raise F.ReferentielInvalide(f"plusieurs sujets de lecture pour le filtre {fid}")
    return trouves[0] if trouves else None


def etablir(comptes: Any, *, specialite: str = "", prevision: F.Prevision | None = None,
            lectures: F.Lectures | None = None, ref: Mapping[str, Any] | None = None) -> F.Filtres:
    ref = copy.deepcopy(dict(ref)) if ref is not None else referentiel()
    _valider(ref)
    if lectures is not None and lectures.emetteur != comptes.emetteur:
        raise ValueError(f"lecture de {lectures.emetteur} pour les comptes de {comptes.emetteur}")
    lu_autonomie = _lecture_du_filtre(lectures, "autonomie")
    if lu_autonomie is not None and prevision is not None:
        raise ValueError("une prévision donnée à la main ET une lecture : la lecture porte la sienne")
    if lu_autonomie is not None:
        prevision = _prevision_lue(lu_autonomie)
    lib = _libelles(ref)
    _SIGNE.set(m4.signe(getattr(comptes, "monnaie", "")))
    par_id = {
        "autonomie": _textes_sans_comptes(_autonomie(comptes, ref, lib["autonomie"], prevision, lu_autonomie),
                                          lu_autonomie),
        "dette": _dette(comptes, ref, lib["dette"]),
        "clauses": _lu("clauses", lib["clauses"], _lecture_du_filtre(lectures, "clauses")),
        "qui_decide": _lu("qui_decide", lib["qui_decide"], _lecture_du_filtre(lectures, "qui_decide")),
        "competence": _competence(comptes, ref, lib["competence"], specialite),
    }
    return F.Filtres(emetteur=comptes.emetteur, filtres=tuple(par_id[f["id"]] for f in ref["filtres"]),
                     signe=_SIGNE.get(), comptes_document=comptes.document, comptes_version_contrat=comptes.version_contrat,
                     version_referentiel=str(ref["version"]),
                     lecture_modele=lectures.modele if lectures else "", lecture_le=lectures.le if lectures else "",
                     depense=lectures.depense if lectures else F.Depense())
