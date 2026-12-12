"""Le cœur de la carte (M6) : les paramètres, les segments publiés, le contrôle d'exhaustivité (lot 1), la
comparaison de deux passages (lot 2). Pur."""
from __future__ import annotations

import copy
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import contrat as C

_REF = Path(__file__).with_name("referentiel.json")
_CLES_LECTURE = ("modele", "temperature", "max_jetons", "auteur", "mots_intercales_max", "passages_max",
                 "lignes_voisines", "caracteres_voisins", "expressions", "consigne_listes", "consigne_elements",
                 "fiches_max")
_CLES_CLASSEMENT = ("modele", "temperature", "max_jetons", "debats_max", "consigne")
_CLES_RELECTURE = ("modele", "temperature", "max_jetons", "rappel_min", "consigne")


def consigne_elements(lecture: Mapping[str, Any]) -> str:
    """La consigne du relevé des éléments, et le plafond de fiches (détenteur unique : `lecture.fiches_max`)."""
    return (f"{lecture['consigne_elements']} Au plus {int(lecture['fiches_max'])} fiches : au-delà, regroupez sous une "
            f"seule fiche les produits d'une même gamme ou d'un même métier qui visent le même marché.")


def genres_entiers(r: Mapping[str, Any]) -> dict[str, str]:
    """Les genres de documents montrés d'un bloc, et comment : ceux que la carte demande à la collecte
    (`dossier.demandes`, seule liste), chacun avec sa `lecture` — « entier », ou « lignes_longues » (sans ses lignes
    courtes : menus, listes de pays)."""
    return {str(d["genre"]): str(d.get("lecture") or "entier")
            for d in (r.get("dossier") or {}).get("demandes") or ()}


def valider(r: Mapping[str, Any]) -> None:
    """Lève `ReferentielInvalide` sur des paramètres incomplets : une lecture réglée de travers aurait l'air juste."""
    if not str(r.get("version", "")).strip():
        raise C.ReferentielInvalide("version absente")
    lec = r.get("lecture")
    if not isinstance(lec, Mapping):
        raise C.ReferentielInvalide("section « lecture » absente")
    manque = [k for k in _CLES_LECTURE if k not in lec]
    if manque:
        raise C.ReferentielInvalide(f"lecture : paramètre(s) absent(s) {manque}")
    if not isinstance(lec["fiches_max"], int) or lec["fiches_max"] < 1:
        raise C.ReferentielInvalide("lecture : fiches_max, un entier d'au moins 1")
    if not lec["expressions"] or not all(isinstance(e, str) and e.strip() for e in lec["expressions"]):
        raise C.ReferentielInvalide("lecture : aucune expression, ou une expression vide")
    for statut in C.STATUTS:
        if statut not in lec["consigne_elements"]:
            raise C.ReferentielInvalide(f"la consigne ne nomme pas le statut {statut!r}")
    if int(r.get("couverture", {}).get("nom_min_caracteres", 0)) < 1:
        raise C.ReferentielInvalide("couverture : nom_min_caracteres absent ou nul")
    if int(r.get("couverture", {}).get("alias_mots_max", 0)) < 1:
        raise C.ReferentielInvalide("couverture : alias_mots_max absent ou nul")
    for section, cles, mots in (("classement", _CLES_CLASSEMENT, C.TRAITEMENTS + C.DECOUPES),
                                ("relecture", _CLES_RELECTURE, C.NATURES)):
        bloc = r.get(section)
        if not isinstance(bloc, Mapping):
            raise C.ReferentielInvalide(f"section « {section} » absente")
        manque = [k for k in cles if k not in bloc]
        if manque:
            raise C.ReferentielInvalide(f"{section} : paramètre(s) absent(s) {manque}")
        for mot in mots:  # une consigne qui ne nomme pas une valeur fermée la ferait refuser à chaque réponse
            if mot not in bloc["consigne"]:
                raise C.ReferentielInvalide(f"la consigne du {section} ne nomme pas {mot!r}")
    if int(r["classement"]["debats_max"]) < 1:
        raise C.ReferentielInvalide("classement : debats_max absent ou nul")
    if not 0.0 < float(r["relecture"]["rappel_min"]) <= 1.0:
        raise C.ReferentielInvalide("relecture : rappel_min hors de ]0, 1]")
    de = lec.get("documents_entiers")
    if not isinstance(de, Mapping) or any(int(de.get(k, 0)) < 1 for k in
                                          ("caracteres_par_document", "mots_min_si_long", "caracteres_max")):
        raise C.ReferentielInvalide("lecture : documents_entiers (caracteres_par_document, mots_min_si_long, "
                                    "caracteres_max, chacun au moins 1)")
    if int(de["caracteres_max"]) < int(de["caracteres_par_document"]):
        raise C.ReferentielInvalide("lecture : documents_entiers.caracteres_max sous caracteres_par_document")
    ec = r.get("ecran")
    if not isinstance(ec, Mapping) or int(ec.get("lignes_autour", -1)) < 0 or int(ec.get("lignes_citees_max", 0)) < 1:
        raise C.ReferentielInvalide("ecran : lignes_autour (au moins 0) et lignes_citees_max (au moins 1)")
    d = r.get("dossier")
    if not isinstance(d, Mapping):
        raise C.ReferentielInvalide("section « dossier » absente")
    if int(d.get("motif_min", 0)) < 1:
        raise C.ReferentielInvalide("dossier : motif_min d'une validation, au moins 1")
    if not 0 <= int(d.get("debats_min", -1)) <= int(r["classement"]["debats_max"]):
        raise C.ReferentielInvalide("dossier : debats_min entre 0 et le plafond du classement (debats_max)")


@lru_cache(maxsize=1)
def _charge() -> dict[str, Any]:
    r = json.loads(_REF.read_text(encoding="utf-8"))
    valider(r)
    return r


def referentiel() -> dict[str, Any]:
    return copy.deepcopy(_charge())


def forme(texte: str) -> str:
    """Forme comparable d'un nom : sans accents ni casse, ponctuation et espaces réduits à une espace."""
    t = unicodedata.normalize("NFKD", texte or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).casefold()
    t = t.replace("&amp;", "&").replace("’", "'")
    return " ".join(re.findall(r"[\w&]+", t))


# ── Les segments publiés (comptes de M4, relevés par le code) ────────────────────────────────────────

def segments_publies(comptes: Any) -> tuple[C.EntreeDeListe, ...]:
    v = getattr(comptes, "ventilation", None) if comptes is not None else None
    if v is None:
        return ()
    libelles: dict[tuple[str, str], str] = {}
    for c in v.cellules:
        libelles.setdefault((c.axe, c.membre), c.libelle or c.membre)
    vus: set[tuple[str, str]] = set()
    out: list[C.EntreeDeListe] = []
    for d in v.decoupages:
        for m in d.membres:
            if (d.axe, m) in vus:
                continue
            vus.add((d.axe, m))
            out.append(C.EntreeDeListe(source=C.SEGMENT_PUBLIE, nom=libelles.get((d.axe, m), m), axe=d.axe,
                                       membre=m))
    return tuple(out)


def membre_de(texte: str, segments: Sequence[C.EntreeDeListe]) -> C.EntreeDeListe | None:
    """Le segment désigné par son identifiant ou son libellé (forme comparable) ; None s'il n'est pas publié."""
    f = forme(texte)
    for s in segments:
        if f and (f == forme(s.membre) or f == forme(s.nom)):
            return s
    return None


# ── Les noms d'un même élément (lot 4) ───────────────────────────────────────────────────────────────

_NOM_ET_AUTRE = re.compile(r"^(.+?)\s*\(([^()]+)\)\s*$")
_PARENTHESE = re.compile(r"([^()\n]{1,200}?)\s*\(([^()\n]{1,80})\)")


def alias(noms: Sequence[str], textes: Sequence[str], mots_max: int) -> dict[str, str]:
    """Les noms qui désignent le même élément, par une règle de FORME : « A (B) » écrit comme nom, ou écrit dans
    un passage montré quand A (ses derniers mots) est déjà un nom de la carte et B un nom court (au plus `mots_max`
    mots, avec une lettre). Ainsi une marque, sa dénomination commune et son code de développement se rejoignent.
    Rend forme → forme canonique du groupe (la plus petite dans l'ordre alphabétique) ; un nom seul est son propre
    canon."""
    parent: dict[str, str] = {}

    def trouver(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def unir(a: str, b: str) -> None:
        ra, rb = trouver(a), trouver(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    def court(t: str) -> bool:
        return bool(t) and len(t.split()) <= mots_max and bool(re.search(r"[a-z]", t))

    connus = set()
    for n in noms:
        f = forme(n)
        if not f:
            continue
        connus.add(f)
        trouver(f)
        m = _NOM_ET_AUTRE.match(n or "")
        if m:
            a, b = forme(m.group(1)), forme(m.group(2))
            for x in (a, b):
                if court(x):
                    connus.add(x)
                    unir(f, x)
    for t in textes:
        for m in _PARENTHESE.finditer(t or ""):
            b = forme(m.group(2))
            if not court(b):
                continue
            mots = forme(m.group(1)).split()
            for k in range(min(mots_max, len(mots)), 0, -1):
                a = " ".join(mots[-k:])
                if a in connus:
                    unir(a, b)
                    break
    return {x: trouver(x) for x in list(parent)}


def canon(nom: str, groupes: Mapping[str, str] | None) -> str:
    f = forme(nom)
    return (groupes or {}).get(f, f)


# ── Le contrôle d'exhaustivité (G3) ──────────────────────────────────────────────────────────────────

def _couvre(nom_element: str, nom_liste: str, minimum: int) -> bool:
    a, b = forme(nom_element), forme(nom_liste)
    if len(b) < minimum or len(a) < minimum:
        return a == b and bool(a)
    return b in a or a in b


def couvrir(elements: Sequence[C.Element], listes: Sequence[C.EntreeDeListe],
            ref: Mapping[str, Any], groupes: Mapping[str, str] | None = None) -> tuple[C.EntreeDeListe, ...]:
    """Chaque entrée de liste avec les clés des éléments qui la couvrent : un segment publié par un élément
    rattaché à lui (un nom écrit qui désigne un segment publié aussi) ; un autre nom écrit par un élément dont le
    nom le contient ou qu'il contient."""
    minimum = int(ref["couverture"]["nom_min_caracteres"])
    segments = [e for e in listes if e.source == C.SEGMENT_PUBLIE]
    out = []
    for e in listes:
        seg = e if e.source == C.SEGMENT_PUBLIE else membre_de(e.nom, segments)
        if seg is not None:
            # un segment publié, ou un nom écrit qui en désigne un : couvert par les lignes qui s'y rattachent
            par = tuple(el.cle() for el in elements if seg.membre in el.segments)
        else:
            par = tuple(el.cle() for el in elements if _couvre(el.nom, e.nom, minimum)
                        or (groupes and canon(el.nom, groupes) == canon(e.nom, groupes)))
        out.append(C.EntreeDeListe(source=e.source, nom=e.nom, axe=e.axe, membre=e.membre, piece=e.piece,
                                   couvert_par=tuple(dict.fromkeys(par))))
    return tuple(out)


# ── Deux passages comparés (G4, question 2 → a) ─────────────────────────────────────────────────────

def _decrire(e: C.Element) -> str:
    return f"« {e.nom} »" + (f" × « {e.marche} »" if e.marche else "")


def comparer(a: C.Carte, b: C.Carte) -> C.Comparaison:
    """Les lignes propres doivent être identiques (clé et segments publiés) ; une carte non entièrement classée
    n'est identique à aucune. Le reste (lignes rattachées, hors modèle, rattachements, découpages) peut varier :
    chaque variation est listée, pour être lue."""
    pa = {e.cle(): e for e in a.lignes_propres()}
    pb = {e.cle(): e for e in b.lignes_propres()}
    seul_a = tuple(k for k in pa if k not in pb)
    seul_b = tuple(k for k in pb if k not in pa)
    variations: list[str] = []
    for k in pa.keys() & pb.keys():
        if set(pa[k].segments) != set(pb[k].segments):
            variations.append(f"{_decrire(pa[k])} : ligne propre rattachée à {list(pa[k].segments)} puis "
                              f"{list(pb[k].segments)}")
        if pa[k].decoupe != pb[k].decoupe:
            variations.append(f"{_decrire(pa[k])} : découpage {pa[k].decoupe!r} puis {pb[k].decoupe!r}")
    segments_differents = any(set(pa[k].segments) != set(pb[k].segments) for k in pa.keys() & pb.keys())
    ea = {e.cle(): e for e in a.elements}
    eb = {e.cle(): e for e in b.elements}
    for k in sorted(ea.keys() | eb.keys()):
        x, y = ea.get(k), eb.get(k)
        if x is None or y is None:
            e = x or y
            variations.append(f"{_decrire(e)} ({e.traitement or 'non classé'}) : seulement dans le "
                              f"{'premier' if y is None else 'second'} passage")
            continue
        if x.traitement != y.traitement:
            variations.append(f"{_decrire(x)} : {x.traitement or 'non classé'} puis {y.traitement or 'non classé'}")
        elif x.traitement == C.RATTACHEE and x.rattachee_a != y.rattachee_a:
            variations.append(f"{_decrire(x)} : rattachée à {x.rattachee_a} puis {y.rattachee_a}")
    for c, nom in ((a, "premier"), (b, "second")):
        for e in c.non_classes():
            variations.append(f"{_decrire(e)} : non classé au {nom} passage")
    identique = (not seul_a and not seul_b and not segments_differents and not a.non_classes()
                 and not b.non_classes() and bool(pa))
    return C.Comparaison(identique=identique, propres_seulement_a=seul_a, propres_seulement_b=seul_b,
                         variations=tuple(dict.fromkeys(variations)))
