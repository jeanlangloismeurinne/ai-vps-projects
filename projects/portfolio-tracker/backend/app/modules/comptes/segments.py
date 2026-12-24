"""La ventilation publiée et le périmètre (M4, lot 3) — pur : ni base, ni réseau, ni modèle.

Ce que ferait un vrai fonds : l'analyste recopie la note sectorielle du dernier rapport (secteurs,
produits, zones, grands clients), vérifie qu'elle retombe sur le chiffre d'affaires publié, et quand la
société a changé de découpage ou acheté une autre société, il dit d'où la série est comparable et ce
qu'elle laisse de côté. Quand la société publie deux découpages sur le même axe (Produits / Services,
et le détail par produit), il les recopie l'un sous l'autre : il ne les additionne jamais.

Trois temps :
  1. le RELEVÉ, repris de l'ancien système (`app.knowledge.ventilation.relever`, au registre `reprises`),
     appelé avec le gabarit de la famille et le référentiel de CE module, sur les données détaillées des
     rapports rangées par la collecte (instance, libellés et hiérarchie des membres, lus par
     `adaptateurs/balisage.py` : le format de balisage est une affaire d'adaptateur) ;
  2. la VUE SERVIE et le PÉRIMÈTRE, repris (`app.knowledge.perimetre.vue_servie`) : la série dans le
     découpage le plus récent, les découpages antérieurs à part, les transitions typées par les montants,
     les douze mois calculés sur la série, l'invariant du chiffre d'affaires ;
  3. les DÉCOUPAGES de chaque axe (neuf, C6) : un axe dont le premier niveau dépasse le total publié du
     chiffre d'affaires porte des découpages superposés ; ils se reconnaissent par les montants (chaque
     ensemble de membres qui retombe sur le total à toutes ses périodes), sont raccordés à part, et les
     membres d'aucun découpage sont dits « hors découpage ».

Puis la traduction dans le contrat (`Ventilation`). Aucun axe, concept ni société n'est écrit ici : ils
sont dans `referentiel.json` (section `ventilation`, `decoupages_superposes`) et dans le gabarit.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from itertools import combinations
from typing import Any, Mapping, Sequence

from app.contracts.ventilation_schema import VentilationReferentiel
from app.knowledge import perimetre as PM
from app.knowledge import socle_comptes as SC
from app.knowledge import ventilation as VT

from .contrat import (
    Acquisition, CelluleVentilee, Decoupage, NonRattache, Perimetre, Raccord, ReferentielInvalide, Refait,
    Transition, Ventilation,
)
from .adaptateurs import balisage

ANTERIEUR = "anterieur"
REFAIT = "refait"   # cumul refait par la société : cumul − trimestre seul, publiés dans le MÊME rapport
TOTAL, EMBOITEMENT = "total", "emboitement"
BOUCLE, NON_VENTILE, INCOMPLET = "boucle", "non_ventile", "incomplet"
PROPORTION = PM._PROPORTION          # la ligne d'une proportion (axe sans raccord), détenteur : le périmètre
LIGNE_QUI_BOUCLE = PM.LIGNE_RACCORD_OBLIGATOIRE   # la seule ligne qui DOIT retomber sur le total publié


def referentiel_de_ventilation(ref: Mapping[str, Any]) -> VentilationReferentiel:
    """La section `ventilation` du référentiel du module, validée par le contrat repris (aucun axe ni
    membre propre à une société). Sa version est celle du référentiel du module."""
    try:
        return VentilationReferentiel.model_validate({"version": ref["version"], **ref["ventilation"]})
    except Exception as exc:  # noqa: BLE001 — la validation pydantic, sans nommer la dépendance
        raise ReferentielInvalide(f"section « ventilation » du référentiel invalide : {exc}") from exc


# ── 1 bis. Les périodes refaites par la société (réouverture de M4, 2026-12-20) ─────────────────────
#
# Ce que ferait un vrai fonds : quand la société reclasse un client ou change sa présentation, elle refait les
# périodes passées ; l'analyste prend la dernière version publiée d'une période, jamais un mélange de deux
# rapports. Le relevé repris ne garde que les cumuls depuis l'ouverture de l'exercice ; un rapport publie aussi
# le trimestre seul. Cumul − trimestre seul, dans le MÊME rapport, donne le cumul précédent TEL QUE CE RAPPORT LE
# VOIT. S'il diffère de ce qu'un rapport plus ancien publiait pour cette période, la période a été refaite : le
# rapport récent en donne alors toute la vue (chaque membre qu'il permet de déduire, pour que parents et enfants
# viennent du même rapport), et le refait est nommé. Sans écart, rien ne change.

def _arrondi(*valeurs: float, plafond: float) -> float:
    """L'unité d'arrondi des faits publiés : la plus grande puissance de dix (au plus `plafond`) qui les divise
    tous — une société qui publie en millions arrondit chaque fait à 0,5 million près."""
    u = 1.0
    while u * 10 <= plafond and all(abs(v / (u * 10) - round(v / (u * 10))) < 1e-9 for v in valeurs):
        u *= 10
    return u


def _jours(debut: str, fin: str) -> int:
    return (date.fromisoformat(fin) - date.fromisoformat(debut)).days + 1


def periodes_refaites(depots: Sequence[VT.Depot], releve: VT.Ventilation,
                      ref: Mapping[str, Any]) -> tuple[list[VT.CelluleVentilation], list[VT.TotalCumul],
                                                        list[dict[str, Any]]]:
    """Pure. Rend (cellules déduites à ajouter au relevé, totaux déduits, refaits nommés). Une cellule déduite
    porte le rapport récent (`accn`) : la vue servie, où le rapport le plus récent fait foi, la retient."""
    r = ref["periodes_refaites"]
    bas, haut = (int(x) for x in r["jours_d_un_trimestre"])
    plafond = float(r["arrondi_au_plus"])
    filed = {d.accn: d.filed for d in depots}
    publie: dict[tuple[str, str, str, str], list[VT.CelluleVentilation]] = {}
    for c in releve.cellules:
        if c.debut and c.fin and c.periode.startswith("cumul du "):
            publie.setdefault((c.axe, c.ligne, c.membre, c.periode), []).append(c)
    deduites: list[VT.CelluleVentilation] = []
    totaux: list[VT.TotalCumul] = []
    refaits: list[dict[str, Any]] = []
    for depot in depots:
        trimestres = {(f.concept, f.membres, f.fin): f for f in depot.faits
                      if f.debut and f.fin and bas <= _jours(f.debut, f.fin) <= haut}
        candidats: list[VT.CelluleVentilation] = []
        for c in releve.cellules:
            if c.accn != depot.accn or not (c.debut and c.fin) or not c.periode.startswith("cumul du "):
                continue
            # le fait du rapport qui porte ce cumul (mêmes concept, dates et valeur), puis son trimestre seul
            f = next((f for f in depot.faits if f.concept == c.concept and f.debut == c.debut and f.fin == c.fin
                      and f.membres and f.valeur == c.valeur), None)
            q = None if f is None else trimestres.get((f.concept, f.membres, f.fin))
            if q is None or q.debut <= c.debut:
                continue
            fin_av = (date.fromisoformat(q.debut) - timedelta(days=1)).isoformat()
            per = f"cumul du {c.debut} au {fin_av}"
            if any(x.accn == depot.accn for x in publie.get((c.axe, c.ligne, c.membre, per), ())):
                continue   # le rapport publie lui-même ce cumul : rien à déduire
            candidats.append((VT.CelluleVentilation(
                c.axe, c.ligne, c.membre, per, c.valeur - q.valeur, c.concept, depot.accn, c.libelle_membre,
                c.parent, c.base, debut=c.debut, fin=fin_av), c.valeur, q.valeur))
        ecarts, retenues = [], []
        for d, cumul, trimestre in candidats:
            anciens = [x for x in publie.get((d.axe, d.ligne, d.membre, d.periode), ())
                       if filed.get(x.accn, "") < depot.filed]
            if not anciens:
                retenues.append(d)
                continue
            ancien = max(anciens, key=lambda x: (filed.get(x.accn, ""), x.accn))
            # trois faits arrondis chacun à une demi-unité : un écart d'au plus 1,5 unité n'est pas un refait,
            # et la période garde alors le chiffre publié (porté par le rapport récent, avec ses voisins)
            if abs(ancien.valeur - d.valeur) > 1.5 * _arrondi(cumul, trimestre, ancien.valeur, plafond=plafond):
                ecarts.append((d, ancien))
                retenues.append(d)
            else:
                retenues.append(replace(d, valeur=ancien.valeur))
        if not ecarts:
            continue
        periodes = {d.periode for d, _ in ecarts}
        deduites += [d for d in retenues if d.periode in periodes]
        for d, ancien in ecarts:
            refaits.append({"axe": d.axe, "ligne": d.ligne, "membre": d.membre, "libelle": d.libelle_membre,
                            "periode": d.periode, "ancien": ancien.valeur, "nouveau": d.valeur,
                            "accn_ancien": ancien.accn, "accn": d.accn})
        # le total consolidé de la période, déduit de même quand le rapport publie ses deux faits sans dimension
        sans_dim = {(f.concept, f.debut, f.fin): f.valeur for f in depot.faits if not f.membres and f.debut}
        for t in releve.totaux_cumul:
            if t.accn != depot.accn:
                continue
            for per in periodes:
                debut, fin_av = per[len("cumul du "):].split(" au ")
                if not t.periode.startswith(f"cumul du {debut} au "):
                    continue
                fin = t.periode.split(" au ")[1]
                d_q = (date.fromisoformat(fin_av) + timedelta(days=1)).isoformat()
                for (k, deb, fi), v in sans_dim.items():
                    if (k, deb, fi) != (k, debut, fin) or v != t.valeur:
                        continue
                    q = sans_dim.get((k, d_q, fin))
                    if q is None:
                        continue
                    v = t.valeur - q
                    anciens = [a for a in releve.totaux_cumul if (a.ligne, a.periode) == (t.ligne, per)
                               and filed.get(a.accn, "") < depot.filed]
                    if anciens:   # même règle d'arrondi que les cellules : sans vrai écart, le total publié
                        a = max(anciens, key=lambda a: (filed.get(a.accn, ""), a.accn))
                        if abs(a.valeur - v) <= 1.5 * _arrondi(t.valeur, q, a.valeur, plafond=plafond):
                            v = a.valeur
                    totaux.append(VT.TotalCumul(t.ligne, per, v, depot.accn))
    return deduites, totaux, refaits


# ── 3. Les découpages d'un axe ────────────────────────────────────────────────────────────────────

def _premier_niveau(membres: Mapping[str, Mapping[str, Any]]) -> frozenset[str]:
    return PM.premier_niveau_de(membres, {m: c.get("parent") for m, c in membres.items()})


def _partitions(valeurs: Mapping[str, float], total: float, max_membres: int) -> set[frozenset[str]] | None:
    """Chaque ensemble d'au moins deux membres dont la somme retombe sur le total (tolérance de la
    reconstitution, détenteur unique). Un membre nul n'entre dans aucun ensemble (il en doublerait le
    nombre). `None` : trop de membres pour chercher."""
    tol = SC.tolerance_bouclage(total)
    candidats = {m: v for m, v in valeurs.items() if abs(v) > tol}
    if len(candidats) > max_membres:
        return None
    noms = sorted(candidats)
    return {frozenset(c) for k in range(2, len(noms) + 1) for c in combinations(noms, k)
            if abs(sum(candidats[m] for m in c) - total) <= SC.tolerance_bouclage(total, sum(candidats[m] for m in c))}


def _libelles(membres, libelle_de: Mapping[str, str], sep: str = ", ") -> str:
    return sep.join(f"« {libelle_de.get(m, m)} »" for m in sorted(membres, key=lambda m: libelle_de.get(m, m)))


def _decouper(axe: str, cellules: list[dict], totaux: Mapping[tuple[str, str], float], max_membres: int,
              libelle_de: Mapping[str, str]) -> tuple[list[Decoupage], bool, str]:
    """Les découpages d'un axe, lus sur la ligne qui doit boucler. Rend (découpages, superposés ?, motif
    d'un dépassement non résolu)."""
    groupes: dict[tuple[str, str], dict[str, dict]] = {}
    for c in cellules:
        groupes.setdefault((c["ligne"], c["periode"]), {})[c["membre"]] = c
    a_boucler = {p: ms for (l, p), ms in groupes.items() if l == LIGNE_QUI_BOUCLE and (l, p) in totaux}
    premier = {p: _premier_niveau(ms) for p, ms in a_boucler.items()}
    depasse = sorted(
        (p for p, pn in premier.items()
         if sum(float(a_boucler[p][m]["v"]) for m in pn) - totaux[(LIGNE_QUI_BOUCLE, p)]
         > SC.tolerance_bouclage(totaux[(LIGNE_QUI_BOUCLE, p)])),
        key=PM.ordre_des_periodes)
    tous = frozenset().union(*premier.values()) if premier else \
        frozenset().union(*(_premier_niveau(ms) for ms in groupes.values())) if groupes else frozenset()
    simple = [Decoupage(axe, "d1", tuple(sorted(tous)), "premier niveau publié (hiérarchie déclarée par la société)")]
    if not depasse:
        return simple, False, ""
    par_periode: dict[str, set[frozenset[str]]] = {}
    for p in depasse:
        valeurs = {m: float(a_boucler[p][m]["v"]) for m in premier[p]}
        trouvees = _partitions(valeurs, totaux[(LIGNE_QUI_BOUCLE, p)], max_membres)
        if trouvees is None:
            return simple, False, (f"{len(valeurs)} membres au premier niveau au {p} : au-delà de "
                                   f"{max_membres}, les découpages superposés ne sont pas cherchés")
        par_periode[p] = trouvees
    # Retenu : un ensemble qui retombe sur le total à CHAQUE période dépassée où tous ses membres sont publiés.
    candidats = set().union(*par_periode.values())
    retenus = sorted((e for e in candidats
                      if all(e in par_periode[p] for p in depasse if e <= premier[p])),
                     key=lambda e: (len(e), sorted(e)))
    if not retenus:
        return simple, False, (f"le premier niveau dépasse le total publié au {', '.join(depasse)} et aucun "
                               "ensemble de membres n'y retombe à toutes ses périodes")
    hors = tuple(sorted(tous - frozenset().union(*retenus)))
    out = []
    for i, e in enumerate(retenus):
        equivalences = []
        for j, autre in enumerate(retenus):
            seul, reste = e - autre, autre - e
            if j != i and len(seul) == 1 and reste:
                equivalences.append(f"{_libelles(seul, libelle_de)} = {_libelles(reste, libelle_de, ' + ')}")
        motif = (f"découpage superposé reconnu par les montants : retombe sur le chiffre d'affaires publié au "
                 f"{', '.join(p for p in depasse if e <= premier[p])}"
                 + (f" ; {' ; '.join(equivalences)}" if equivalences else "")
                 + " — rendu à part, jamais additionné aux autres découpages de l'axe")
        out.append(Decoupage(axe, f"d{i + 1}", tuple(sorted(e)), motif, hors))
    return out, True, ""


def _raccords_superposes(axe: str, decoupages: list[Decoupage], cellules: list[dict],
                         totaux: Mapping[tuple[str, str], float]) -> list[Raccord]:
    """Chaque découpage superposé raccordé à part, à chaque (ligne, période) qui a un total publié."""
    groupes: dict[tuple[str, str], dict[str, float]] = {}
    for c in cellules:
        groupes.setdefault((c["ligne"], c["periode"]), {})[c["membre"]] = float(c["v"])
    out = []
    for (ligne, periode), valeurs in sorted(groupes.items(), key=lambda kv: (kv[0][0], PM.ordre_des_periodes(kv[0][1]))):
        total = totaux.get((ligne, periode))
        for d in decoupages:
            presents = [m for m in d.membres if m in valeurs]
            if not presents:
                continue
            somme = sum(valeurs[m] for m in presents)
            if total is None:
                out.append(Raccord(axe, ligne, periode, TOTAL, d.id, "sans_total", None, somme, None))
                continue
            statut = INCOMPLET if len(presents) < len(d.membres) else \
                BOUCLE if abs(total - somme) <= SC.tolerance_bouclage(total, somme) else NON_VENTILE
            out.append(Raccord(axe, ligne, periode, TOTAL, d.id, statut, total, somme, total - somme))
    return out


# ── La traduction dans le contrat ─────────────────────────────────────────────────────────────────

def _cellule(c: Mapping[str, Any], origine: str, document_de: Mapping[str, str]) -> CelluleVentilee:
    return CelluleVentilee(c["axe"], c["ligne"], c["membre"], c.get("libelle") or c["membre"], c["periode"],
                           float(c["v"]), origine, c.get("parent") or "", c.get("concept") or "",
                           document_de.get(c.get("accn") or "", ""), c.get("accn") or "", c.get("base") or "")


def _perimetre(ch: Mapping[str, Any], anterieures: list[dict], libelle_de: Mapping[str, str],
               acquisitions: tuple[Acquisition, ...]) -> Perimetre:
    lib = lambda ms: _libelles(ms, libelle_de)
    exclut = []
    if ch.get("comparable_depuis"):
        exclut.append(f"périodes d'avant {ch['comparable_depuis']} : rupture de découpage, hors de la série comparable")
    anciens = sorted({c["membre"] for c in anterieures})
    if anciens:
        exclut.append(f"le découpage antérieur, tel que publié, est rendu à part, hors de la série : {lib(anciens)}")
    for p in ch.get("periodes_incompletes") or ():
        exclut.append(f"{p['periode']} : période incomplète, sans {lib(p['manquants'])}")
    if ch.get("point_de_depart_manquant"):
        exclut.append(f"dernier exercice ({ch.get('dernier_exercice')}) sans {lib(ch['point_de_depart_manquant'])} : "
                      "point de départ manquant")
    for d in ch.get("douze_mois_non_etablis") or ():
        exclut.append(f"douze derniers mois de {lib([d['membre']])} non établis : {d['motif']}")
    transitions = tuple(Transition(t["type"], tuple(t["anciens"]), tuple(t["nouveaux"]),
                                   t.get("periode_recouvrement") or "", t.get("motif") or "")
                        for t in ch.get("transitions") or ())
    return Perimetre(ch["axe"], ch["ligne"], tuple(ch["regime_reference"]["premier_niveau"]),
                     len(ch.get("regimes") or ()), transitions, ch.get("comparable_depuis") or "", tuple(exclut),
                     acquisitions if ch["ligne"] == LIGNE_QUI_BOUCLE else ())


def ventiler(socle: Mapping[str, Any], gabarit: SC.Gabarit, rapports: Sequence[Mapping[str, Any]],
             ref: Mapping[str, Any]) -> tuple[Ventilation | None, list[str]]:
    """La ventilation d'un émetteur depuis ses comptes reconstitués (`socle` : périodes et cellules
    « ligne|période ») et les données détaillées de ses rapports. Rend `(None, illisibles)` sans aucun
    rapport lisible."""
    vref = referentiel_de_ventilation(ref)
    max_membres = int(ref["decoupages_superposes"]["max_membres"])
    depots, document_de, illisibles = balisage.depots(rapports, ref.get("notes_en_tableaux"))
    if not depots:
        return None, illisibles
    releve = VT.relever(depots, gabarit, vref, dict(socle))
    deduites, totaux_deduits, refaits = periodes_refaites(depots, releve, ref)
    if deduites:
        releve = replace(releve, cellules=list(releve.cellules) + deduites,
                         totaux_cumul=list(releve.totaux_cumul) + totaux_deduits)
    marques = {(x["axe"], x["ligne"], x["membre"], x["periode"], x["accn"]) for x in refaits}
    structure = VT.structure_de_ventilation(releve, version_referentiel=vref.version,
                                            version_gabarit=gabarit.version, depots=tuple(depots))
    vue = PM.vue_servie(structure, dict(socle))

    libelle_de = {c["membre"]: c.get("libelle") or c["membre"]
                  for c in vue["cellules"] + vue["cellules_anterieures"]}
    totaux = {(r["ligne"], r["periode"]): float(r["total"]) for r in vue["raccords"]
              if r["niveau"] == TOTAL and r["total"] is not None}
    axes_a_raccord = [a.id for a in vref.axes if a.raccord == TOTAL]
    decoupages: list[Decoupage] = []
    raccords: list[Raccord] = []
    refus = list(illisibles)
    expliques: set[str] = set()
    for axe in axes_a_raccord:
        cs = [c for c in vue["cellules"] if c["axe"] == axe and c["ligne"] != PROPORTION]
        if not cs:
            continue
        decs, superposes, non_resolu = _decouper(axe, cs, totaux, max_membres, libelle_de)
        decoupages += decs
        if non_resolu:
            refus.append(f"[{axe}] {non_resolu}")
        if superposes:
            expliques.add(f"[{axe}]")
            raccords += _raccords_superposes(axe, decs, cs, totaux)
        else:
            raccords += [Raccord(axe, r["ligne"], r["periode"], TOTAL, "d1", r["statut"], r["total"], r["somme"],
                                 r["reste"]) for r in vue["raccords"] if r["axe"] == axe and r["niveau"] == TOTAL]
        raccords += [Raccord(axe, r["ligne"], r["periode"], EMBOITEMENT, "", r["statut"], r["total"], r["somme"],
                             r["reste"], r.get("parent") or "")
                     for r in vue["raccords"] if r["axe"] == axe and r["niveau"] == EMBOITEMENT]
    # L'invariant du chiffre d'affaires rompu sur un axe à découpages superposés est EXPLIQUÉ par eux.
    refus += [r for r in vue["refus"] if not any(r.startswith(e) for e in expliques)]

    acquisitions = tuple(Acquisition(s.date, s.montant, s.base, s.part_estimee) for s in releve.signaux_acquisition)
    perimetres = tuple(
        _perimetre(ch, [c for c in vue["cellules_anterieures"] if (c["axe"], c["ligne"]) == (ch["axe"], ch["ligne"])],
                   libelle_de, acquisitions)
        for ch in vue["chroniques"])
    cellules = tuple([_cellule(c, REFAIT if (c["axe"], c["ligne"], c["membre"], c["periode"], c.get("accn"))
                               in marques else c.get("origine") or "publie", document_de) for c in vue["cellules"]]
                     + [_cellule(c, ANTERIEUR, document_de) for c in vue["cellules_anterieures"]])
    return Ventilation(
        releve.statut, tuple(releve.axes), cellules, tuple(decoupages), tuple(raccords), perimetres,
        tuple(NonRattache(n.axe, n.membre, n.periode, n.concept, n.valeur, n.accn) for n in releve.non_rattaches),
        acquisitions, len(releve.sous_details), tuple(releve.conflits), tuple(refus),
        tuple((d.accn, d.form, d.filed) for d in depots),
        tuple(Refait(x["axe"], x["ligne"], x["membre"], x["libelle"], x["periode"], x["ancien"], x["nouveau"],
                     x["accn_ancien"], x["accn"]) for x in refaits)), illisibles
