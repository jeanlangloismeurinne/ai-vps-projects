"""Le cœur de la carte (M6) : les paramètres, les segments publiés, le contrôle d'exhaustivité (lot 1, refait au lot
4b : métiers, sous-marchés et autres noms), la comparaison de deux passages (lot 2, sur les lignes au lot 4b). Pur."""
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
                 "lignes_voisines", "caracteres_voisins", "expressions", "consigne_listes")
_CLES_PARCOURS = ("debats_max", "gammes_max", "genre_pages", "axes_plancher", "ouverture_genre", "ouverture_debut",
                  "ouverture_fin", "ouverture_caracteres", "ouverture_mots_min", "stade_avance", "moments", "accord",
                  "consigne_metiers", "consigne_metier_manquant", "consigne_decoupage", "consigne_inventaire",
                  "consigne_classement", "consigne_debats", "consigne_axes", "consigne_retenus")
# Ce que chaque consigne doit nommer : une valeur fermée qu'elle tairait ferait refuser chaque réponse.
_NOMMES = {"consigne_decoupage": C.DECOUPAGES, "consigne_inventaire": C.STATUTS + ("{gammes_max}",),
           "consigne_classement": ("quoi", "precision", "moment", "ou", "produit"),
           "consigne_debats": ("{debats_max}", "lignes", "arrivee") + C.GESTES_DES_DEBATS,
           "consigne_axes": ("angle", "nom", "parametre", "lignes", "effet", "phrase"),
           "consigne_metiers": ("vendu", "en_construction")}
_CLES_RELECTURE = ("modele", "temperature", "max_jetons", "rappel_min", "consigne")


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
    if not lec["expressions"] or not all(isinstance(e, str) and e.strip() for e in lec["expressions"]):
        raise C.ReferentielInvalide("lecture : aucune expression, ou une expression vide")
    pa = r.get("parcours")
    if not isinstance(pa, Mapping):
        raise C.ReferentielInvalide("section « parcours » absente")
    manque = [k for k in _CLES_PARCOURS if k not in pa]
    if manque:
        raise C.ReferentielInvalide(f"parcours : paramètre(s) absent(s) {manque}")
    for k, mots in _NOMMES.items():
        absents = [m for m in mots if m not in str(pa[k])]
        if absents:
            raise C.ReferentielInvalide(f"parcours : la consigne {k} ne nomme pas {absents}")
    for k in ("debats_max", "gammes_max", "ouverture_caracteres", "ouverture_mots_min"):
        if not isinstance(pa[k], int) or pa[k] < 1:
            raise C.ReferentielInvalide(f"parcours : {k}, un entier d'au moins 1")
    if not isinstance(pa["moments"], Mapping) or not pa["moments"]:
        raise C.ReferentielInvalide("parcours : moments (code de la ligne de traitement → expression)")
    for k, motif in [(k, pa[k]) for k in ("stade_avance", "accord", "ouverture_debut", "ouverture_fin")] + \
            [(f"moments.{k}", v) for k, v in pa["moments"].items()]:
        try:
            re.compile(str(motif))
        except re.error as exc:
            raise C.ReferentielInvalide(f"parcours : {k} n'est pas une expression valable ({exc})") from None
    if int(r.get("couverture", {}).get("nom_min_caracteres", 0)) < 1:
        raise C.ReferentielInvalide("couverture : nom_min_caracteres absent ou nul")
    if int(r.get("couverture", {}).get("alias_mots_max", 0)) < 1:
        raise C.ReferentielInvalide("couverture : alias_mots_max absent ou nul")
    bloc = r.get("relecture")
    if not isinstance(bloc, Mapping):
        raise C.ReferentielInvalide("section « relecture » absente")
    manque = [k for k in _CLES_RELECTURE if k not in bloc]
    if manque:
        raise C.ReferentielInvalide(f"relecture : paramètre(s) absent(s) {manque}")
    for mot in C.NATURES + C.TRAITEMENTS:  # une consigne qui ne nomme pas une valeur fermée la ferait refuser
        if mot not in bloc["consigne"]:
            raise C.ReferentielInvalide(f"la consigne du relecteur ne nomme pas {mot!r}")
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
    if int(d.get("tableau_niveaux", 0)) < 2:
        raise C.ReferentielInvalide("dossier : tableau_niveaux, au moins 2 (le métier et ses lignes)")
    if int(d.get("motif_min", 0)) < 1:
        raise C.ReferentielInvalide("dossier : motif_min d'une validation, au moins 1")
    if not 0 <= int(d.get("debats_min", -1)) <= int(r["parcours"]["debats_max"]):
        raise C.ReferentielInvalide("dossier : debats_min entre 0 et le plafond des débats (parcours.debats_max)")
    ch = r.get("chat")
    if not isinstance(ch, Mapping):
        raise C.ReferentielInvalide("section « chat » absente")
    manque = [k for k in ("modele", "temperature", "max_jetons", "plafond_usd", "extrait_mots_min", "question_max",
                          "recherches_max", "consigne") if k not in ch]
    if manque:
        raise C.ReferentielInvalide(f"chat : paramètre(s) absent(s) {manque}")
    if not float(ch["plafond_usd"]) > 0 or int(ch["extrait_mots_min"]) < 1 or int(ch["question_max"]) < 1:
        raise C.ReferentielInvalide("chat : plafond_usd positif, extrait_mots_min et question_max d'au moins 1")
    if int(ch["recherches_max"]) < 0:
        raise C.ReferentielInvalide("chat : recherches_max, au moins 0 (0 : aucune recherche depuis le chat)")
    if '"manque"' not in str(ch["consigne"]):   # lot 5b-2 : sans le champ, le chat ne proposerait jamais de recherche
        raise C.ReferentielInvalide("la consigne du chat ne nomme pas le champ \"manque\"")
    for mot in C.GESTES_DU_CHAT:   # une consigne qui ne nomme pas un geste ferait écarter toutes ses propositions
        if f'"{mot}"' not in str(ch["consigne"]):
            raise C.ReferentielInvalide(f"la consigne du chat ne nomme pas le geste {mot!r}")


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


def sigle(texte: str) -> str:
    """Les initiales des mots d'un libellé (« AI Clouds, Industrial, & Enterprise » → « acie ») : forme comparable."""
    return "".join(m[0] for m in re.findall(r"[^\W_]+", forme(texte)))


def membre_du_nom(nom: str, candidats: Sequence[tuple[str, str]]) -> str | None:
    """Le membre publié qu'un nom de la carte désigne parmi `candidats` (membre, libellé) : même forme que
    l'identifiant ou le libellé, ou — pour un nom d'un seul mot d'au moins deux lettres — le sigle du libellé
    (« ACIE »). Un nom qui en désigne plusieurs n'en désigne aucun : jamais tranché."""
    f = forme(nom)
    if not f:
        return None
    egaux = [m for m, lib in candidats if f in (forme(m), forme(lib))]
    if not egaux and " " not in f and len(f) >= 2:
        egaux = [m for m, lib in candidats if len(lib.split()) >= 2 and sigle(lib) == f]
    egaux = list(dict.fromkeys(egaux))
    return egaux[0] if len(egaux) == 1 else None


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

def noms_de(texte: str) -> set[str]:
    """Les formes d'un nom écrit : entier, sans ce qui est entre parenthèses, et chaque parenthèse
    (« Super Intelligence ("SI") » → {super intelligence si, super intelligence, si})."""
    t = str(texte or "")
    out = {forme(t), forme(re.sub(r"\(.*?\)", "", t))} | {forme(x) for x in re.findall(r"\((.*?)\)", t)}
    return {x for x in out if x}


def sigle(texte: str) -> str:
    """Les initiales d'un nom de plusieurs mots (« Super Intelligence » → « si ») ; vide pour un seul mot."""
    mots = [w for w in re.findall(r"[A-Za-z][\w-]*", str(texte or "")) if w.lower() not in ("and", "et", "of", "the")]
    return forme("".join(w[0] for w in mots)) if len(mots) >= 2 else ""


def _couvre(nom_element: str, nom_liste: str, minimum: int) -> bool:
    """Un nom court (sous `minimum` caractères : un sigle, un code) n'est couvert que par un nom ÉGAL ; un nom long,
    par un nom qui le contient ou qu'il contient."""
    a, b = forme(nom_element), forme(nom_liste)
    if len(b) < minimum or len(a) < minimum:
        return a == b and bool(a)
    return b in a or a in b


def _designe(nom_metier: str, nom_ecrit: str) -> bool:
    """Un nom écrit désigne un métier s'il est son nom ou une partie de son nom (« Connectivity » pour « Starlink
    Connectivity »), en mots entiers (« ACE » n'est pas dans « Space ») — jamais un nom plus long qui le contient :
    « Sigma Therapeutics » (une société acquise) n'est pas le métier « Therapeutics »."""
    a, b = forme(nom_metier), forme(nom_ecrit)
    return bool(b) and f" {b} " in f" {a} "   # le nom écrit, en mots entiers, dans celui du métier ; jamais l'inverse


def couvrir(metiers: Sequence[C.Metier], elements: Sequence[C.Element], listes: Sequence[C.EntreeDeListe],
            ref: Mapping[str, Any], groupes: Mapping[str, str] | None = None) -> tuple[C.EntreeDeListe, ...]:
    """Chaque entrée de liste avec les clés qui la couvrent. Un segment publié (ou un nom écrit qui en désigne un) :
    par le métier qui le recouvre. Un autre nom écrit : par l'élément dont un nom (retenu, autre nom, forme entre
    parenthèses) ou le marché le couvre ; sinon par le métier dont le nom, un ancien nom, un sous-marché ou le sigle
    est ce nom (`_designe` : égal, ou le nom écrit en est une partie ; un sigle ne couvre qu'un nom égal). `groupes` (`alias`) : un nom écrit « A (B) » dans un passage
    montré relie B à l'élément A."""
    minimum = int(ref["couverture"]["nom_min_caracteres"])
    segments = [e for e in listes if e.source == C.SEGMENT_PUBLIE]
    out = []
    for e in listes:
        seg = e if e.source == C.SEGMENT_PUBLIE else membre_de(e.nom, segments)
        if seg is not None:
            par = tuple(m.cle() for m in metiers if seg.membre in m.segments)
        else:
            cible = noms_de(e.nom)
            par = tuple(el.cle() for el in elements
                        if any(_couvre(n, c, minimum) for x in (el.nom, *el.autres_noms, el.marche) if x
                               for n in noms_de(x) for c in cible)
                        or (groupes and any(canon(x, groupes) == canon(e.nom, groupes)
                                            for x in (el.nom, *el.autres_noms))))
            if not par:
                par = tuple(m.cle() for m in metiers
                            if any(_designe(n, c) for x in (m.nom, *m.anciens_noms, *(s.nom for s in m.sous_marches))
                                   for n in noms_de(x) for c in cible)
                            or (sigle(m.nom) and sigle(m.nom) in cible))
        out.append(C.EntreeDeListe(source=e.source, nom=e.nom, axe=e.axe, membre=e.membre, piece=e.piece,
                                   couvert_par=tuple(dict.fromkeys(par))))
    return tuple(out)


def identifiants(carte: C.Carte) -> dict[str, tuple[str, str]]:
    """L1, L2… : les lignes de la carte dans son ordre, puis les autres éléments de l'inventaire — ce que voient et
    désignent les débats et le relecteur."""
    cles = list(dict.fromkeys([k for k, _ in carte.lignes()] + [e.cle() for e in carte.elements]))
    return {f"L{i}": k for i, k in enumerate(cles, start=1)}


# ── Deux passages comparés (G4, question 2 → a) ─────────────────────────────────────────────────────

def _decrire(e: C.Element) -> str:
    return f"« {e.nom} »" + (f" × « {e.marche} »" if e.marche else "")


def comparer(a: C.Carte, b: C.Carte) -> C.Comparaison:
    """Les LIGNES doivent être identiques (métiers et leur découpage, sous-marchés, lignes propres) ainsi que les
    segments de chaque métier ; une carte qui a un élément sans métier n'est identique à aucune. Le reste (les
    autres décisions de l'inventaire) peut varier : chaque variation est listée, pour être lue."""
    la = {k: d for k, d in a.lignes()}
    lb = {k: d for k, d in b.lignes()}
    seul_a = tuple(k for k in la if k not in lb)
    seul_b = tuple(k for k in lb if k not in la)
    variations: list[str] = []
    ma = {m.cle(): m for m in a.metiers}
    mb = {m.cle(): m for m in b.metiers}
    differents = False
    for k in ma.keys() & mb.keys():
        x, y = ma[k], mb[k]
        if set(x.segments) != set(y.segments):
            differents = True
            variations.append(f"métier « {x.nom} » : segments {list(x.segments)} puis {list(y.segments)}")
        if x.decoupage != y.decoupage:
            differents = True
            variations.append(f"métier « {x.nom} » : prévu {x.decoupage} puis {y.decoupage}")
        if x.statut != y.statut:
            variations.append(f"métier « {x.nom} » : {x.statut} puis {y.statut}")
    ea = {e.cle(): e for e in a.elements}
    eb = {e.cle(): e for e in b.elements}
    for k in sorted(ea.keys() | eb.keys()):
        x, y = ea.get(k), eb.get(k)
        if x is None or y is None:
            e = x or y
            variations.append(f"{_decrire(e)} ({e.traitement or 'sans décision'}) : seulement dans le "
                              f"{'premier' if y is None else 'second'} passage")
        elif x.traitement != y.traitement:
            variations.append(f"{_decrire(x)} : {x.traitement or 'sans décision'} puis {y.traitement or 'sans décision'}")
    for c, nom in ((a, "premier"), (b, "second")):
        for e in c.non_classes():
            variations.append(f"{_decrire(e)} : sans métier au {nom} passage")
    identique = (not seul_a and not seul_b and not differents and not a.non_classes() and not b.non_classes()
                 and bool(la))
    return C.Comparaison(identique=identique, propres_seulement_a=seul_a, propres_seulement_b=seul_b,
                         variations=tuple(dict.fromkeys(variations)))
