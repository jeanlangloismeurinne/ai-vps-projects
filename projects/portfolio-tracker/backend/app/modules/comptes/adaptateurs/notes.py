"""Les tableaux des notes d'un rapport annuel européen → la ventilation du chiffre d'affaires (M4). Pur.

Ce que ferait un vrai fonds : le format européen ne balise que les états financiers ; l'information par secteur
n'y est qu'un tableau dans une note. L'analyste recopie le tableau, puis pose l'addition : si les secteurs
retombent sur le chiffre d'affaires déposé, il est juste ; sinon il ne le recopie pas.

La règle est la même ici, et elle ne lit aucun mot du tableau (donc aucune langue) :
  · une rangée (ou une colonne) est celle du chiffre d'affaires quand une de ses cases VAUT le chiffre d'affaires
    déposé pour une période, et que d'autres cases s'y additionnent, à l'arrondi près ;
  · les cases qui ne servent pas à l'addition (« dont France ») sont des sous-détails : laissées ;
  · deux additions possibles, ou un total qui vaut deux périodes : rien n'est retenu, et c'est dit ;
  · un tableau appartient à la note la plus étroite qui le contient (la note sectorielle contient la note
    géographique) ; la nature de la note, elle, est balisée : c'est elle qui dit l'axe.
"""
from __future__ import annotations

import json
import re
import unicodedata
from html.parser import HTMLParser
from itertools import combinations
from typing import Any, Mapping, Sequence

from app.knowledge import ventilation as VT
from app.knowledge.ventilation_xbrl import FaitDimensionne

from .donnees_structurees import bornes, est_un_rapport_balise, unite

_ENTIER = re.compile(r"^\d{1,3}(?:[\s.,'’]\d{3})+$|^\d+$")
_DECIMAL = re.compile(r"^(\d{1,3}(?:[\s.,'’]\d{3})*|\d+)[.,](\d{1,2})$")
_TIRETS = {"-", "–", "—", "−"}


class _Tables(HTMLParser):
    """Les tableaux d'une note, case par case (une case vide garde sa colonne)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._case: list[str] | None = None
        self._etendue = 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("td", "th") and self.tables and self.tables[-1]:
            self._case = []
            brute = dict(attrs).get("colspan") or "1"
            self._etendue = int(brute) if brute.isdigit() else 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._case is not None:
            self.tables[-1][-1] += [" ".join("".join(self._case).split())] + [""] * (min(self._etendue, 50) - 1)
            self._case = None

    def handle_data(self, data: str) -> None:
        if self._case is not None:
            self._case.append(data)


def _nombre(case: str) -> float | None:
    """Le nombre d'une case ; `None` pour un texte ou un pourcentage. Un tiret vaut zéro."""
    t = case.replace(" ", " ").replace(" ", " ").strip()
    if t in _TIRETS:
        return 0.0
    negatif = (t.startswith("(") and t.endswith(")")) or t[:1] in _TIRETS
    t = t.strip("()-–—− ")
    if _ENTIER.match(t):
        v = float(re.sub(r"\D", "", t))
    elif (m := _DECIMAL.match(t)):
        v = float(re.sub(r"\D", "", m.group(1)) + "." + m.group(2))
    else:
        return None
    return -v if negatif else v


def _tables(html: str) -> list[list[list[str]]]:
    p = _Tables()
    p.feed(html)
    p.close()
    out = []
    for t in p.tables:
        large = max((len(r) for r in t), default=0)
        if large > 1:
            out.append([r + [""] * (large - len(r)) for r in t])
    return out


def _entete(grille: Sequence[Sequence[str]], rang: int, colonne: int) -> str:
    """Le titre d'une colonne : les textes qui la surmontent, depuis la dernière rangée chiffrée ou le haut."""
    morceaux: list[str] = []
    for r in range(rang - 1, -1, -1):
        case = grille[r][colonne]
        if _nombre(case) is not None or "%" in case:
            if morceaux:
                break
            continue
        if case:
            morceaux.insert(0, case)
    return re.sub(r"(['’])\s+", r"\1", " ".join(morceaux))


def _addition(cases: Mapping[int, float], total: int, max_cases: int) -> tuple[int, ...] | None:
    """Les colonnes qui s'additionnent au total, la seule façon de le faire ; `None` sinon. Une somme d'arrondis
    s'écarte au plus d'une demi-unité par terme."""
    autres = [c for c, v in cases.items() if c != total and v]
    if len(autres) > max_cases:
        return None
    exactes = [e for k in range(2, len(autres) + 1) for e in combinations(autres, k)
               if abs(sum(cases[c] for c in e) - cases[total]) < 1e-6]
    if not exactes:
        exactes = [e for k in range(2, len(autres) + 1) for e in combinations(autres, k)
                   if abs(sum(cases[c] for c in e) - cases[total]) <= 0.5 * k]
    return exactes[0] if len(exactes) == 1 else None


def _membre(libelle: str) -> str:
    t = unicodedata.normalize("NFKD", re.sub(r"['’]", " ", libelle)).encode("ascii", "ignore").decode().lower()
    return "note:" + (re.sub(r"[^a-z0-9]+", "_", t).strip("_") or "sans_nom")


def lire(contenu: bytes, regles: Mapping[str, Any], *, depot: str, publie_le: str) -> tuple[VT.Depot | None, list[str]]:
    """Un rapport annuel balisé → un dépôt du relevé de la ventilation, et ce qui n'a pas pu être retenu. `None`
    si le document n'est pas un tel rapport ou ne porte aucune note en tableaux."""
    brut = json.loads(contenu)
    if not est_un_rapport_balise(brut):
        return None, []
    faits = [f for f in brut["facts"].values() if f.get("dimensions")]
    totaux: dict[tuple[str, str], tuple[float, str, str]] = {}
    for concept in regles["concepts_du_total"]:
        for f in faits:
            d = f["dimensions"]
            if d["concept"] == concept and set(d) <= {"concept", "entity", "period", "unit"}:
                debut, fin = bornes(d["period"])
                if debut:
                    totaux.setdefault((debut, fin), (float(f["value"]), concept, unite(d["unit"])))
    axe_de = {n["concept"]: n["axe"] for n in regles["notes"]}
    # la note la plus étroite d'abord : un tableau déjà lu n'est pas relu dans la note qui la contient
    notes = sorted(((axe_de[f["dimensions"]["concept"]], str(f["value"])) for f in faits
                    if f["dimensions"]["concept"] in axe_de), key=lambda n: len(n[1]))
    vues: set[str] = set()
    sortis: dict[tuple[str, str, str], FaitDimensionne] = {}
    etiquettes: dict[str, str] = {}
    refus: list[str] = []
    for axe, html in notes:
        for table in _tables(html):
            cle = json.dumps(table)
            if cle in vues:
                continue
            vues.add(cle)
            for grille in (table, [list(c) for c in zip(*table)]):
                trouve = _dans(grille, totaux, int(regles["max_cases"]))
                if isinstance(trouve, str):
                    refus.append(f"note {axe} ({depot}) : {trouve}")
                    break
                if not trouve:
                    continue
                for (debut, fin), echelle, cases in trouve:
                    _, concept, monnaie = totaux[(debut, fin)]
                    for libelle, v in cases:
                        m = _membre(libelle)
                        etiquettes[m] = libelle
                        sortis.setdefault((axe, m, fin), FaitDimensionne(
                            concept, debut, fin, None, ((axe, m),), monnaie, v * echelle, None))
                break
    if not sortis:
        return None, refus
    sans_axe = [FaitDimensionne(c, d, f, None, (), m, v, None) for (d, f), (v, c, m) in totaux.items()]
    return VT.Depot(depot, "", publie_le, tuple(sans_axe) + tuple(sortis.values()), etiquettes, {}, ()), refus


def _dans(grille: Sequence[Sequence[str]], totaux: Mapping[tuple[str, str], tuple[float, str, str]],
          max_cases: int) -> list[tuple[tuple[str, str], float, list[tuple[str, float]]]] | str:
    out = []
    for r, rangee in enumerate(grille):
        cases = {c: v for c, x in enumerate(rangee) if c and (v := _nombre(x)) is not None}
        for echelle in (1e6, 1e3, 1.0):
            vises = [(p, c) for p, (t, _, _) in totaux.items() for c, v in cases.items()
                     if v and abs(v * echelle - t) < 0.5 * echelle]
            if not vises:
                continue
            if len({p for p, _ in vises}) > 1:
                break          # les périodes en colonnes : ce n'est pas une rangée de secteurs
            periode, colonne = vises[-1]
            retenues = _addition(cases, colonne, max_cases)
            if retenues is None:
                break
            noms = [(_entete(grille, r, c), cases[c]) for c in retenues]
            if any(not n for n, _ in noms) or len({n for n, _ in noms}) < len(noms):
                return f"tableau au {periode[1]} : une colonne sans titre, ou deux du même nom"
            out.append((periode, echelle, noms))
            break
    return out
