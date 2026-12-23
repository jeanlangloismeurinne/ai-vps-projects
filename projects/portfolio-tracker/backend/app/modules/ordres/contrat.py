"""Contrat du module « Ordres de grandeur » : UNE ESTIMATION POSÉE CONTRE CE QU'ON SAIT DÉJÀ.

*Ce que ferait un vrai fonds* : avant de croire un chiffre reconstruit, l'analyste vérifie qu'il tient debout — un
marché plus petit que les ventes d'un de ses acteurs est faux ; des ventes au pic plus grandes que leur marché aussi ;
une estimation qui s'écarte de plus de trois fois d'un chiffre publié au même périmètre se regarde avant d'être crue.

Le module est pur (aucune base, aucun réseau, aucun modèle) et ne connaît aucune grandeur : l'appelant nomme ses
bornes (`Borne`) et dit si chacune est ferme ; `controler` rend le `Verdict` — refus (une borne ferme franchie par
toute la fourchette), signaux (une borne franchie par le central, ou souple, ou un repère trop loin) et le rapport de
l'estimation à chaque borne (montré à l'aperçu). Détenteur unique de la règle : M8 l'appelle (lot 4b-4), M7 et les
autres modules le pourront.

Rien ici n'est propre à une société, à un secteur ni à une grandeur.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "ordres"

PLANCHER = "plancher"   # l'estimation ne peut pas être plus petite (un marché ≥ les ventes d'un de ses acteurs)
PLAFOND = "plafond"     # l'estimation ne peut pas être plus grande (des ventes au pic ≤ leur marché)
REPERE = "repere"       # un chiffre publié au même périmètre : l'écart est borné par un facteur, jamais refusé
SENS = (PLANCHER, PLAFOND, REPERE)


@dataclass(frozen=True)
class Borne:
    """Ce que l'appelant sait déjà : son nom (lisible : « chiffre d'affaires publié de la ligne, FY2026 »), sa
    valeur, son sens ; `ferme` : franchie par toute la fourchette, l'estimation est refusée (sinon : un signal)."""
    nom: str
    valeur: float
    sens: str
    ferme: bool = False


@dataclass(frozen=True)
class Verdict:
    """`refus` non vide : l'estimation ne tient pas. `rapports` : (borne, central ÷ valeur de la borne)."""
    refus: tuple[str, ...]
    signaux: tuple[str, ...]
    rapports: tuple[tuple[str, float], ...]
    version_referentiel: str = ""
    version_contrat: str = VERSION_CONTRAT

    @property
    def tient(self) -> bool:
        return not self.refus


@lru_cache(maxsize=1)
def _charge() -> dict[str, Any]:
    return json.loads((Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8"))


def referentiel() -> dict[str, Any]:
    r = json.loads(json.dumps(_charge()))
    valider(r)
    return r


def valider(r: Mapping[str, Any]) -> None:
    f = r.get("facteur_d_ecart_au_repere")
    if not isinstance(r.get("version"), str) or not isinstance(f, (int, float)) or not f > 1:
        raise ValueError("référentiel des ordres de grandeur : version et facteur d'écart (> 1) requis")


def _md(x: float) -> str:
    a = abs(x)
    return f"{x / 1e9:,.3g} Md" if a >= 1e9 else f"{x / 1e6:,.3g} M" if a >= 1e6 else f"{x:,.4g}"


def controler(nom: str, bas: float, central: float, haut: float, bornes: Sequence[Borne], *,
              referentiel_: Mapping[str, Any] | None = None) -> Verdict:
    """L'estimation `nom` (bas ≤ central ≤ haut) posée contre chaque borne. Une valeur non finie ou négative, une
    fourchette inversée : refus. Plancher : toute la fourchette dessous (haut < plancher) → refus si ferme, sinon
    signal ; le central seul dessous → signal. Plafond : symétrique (bas > plafond). Repère : central hors de
    [repère ÷ f, repère × f] → signal. Une borne non finie ou nulle n'est pas une borne : signalée, ignorée."""
    r = referentiel() if referentiel_ is None else referentiel_
    if referentiel_ is not None:
        valider(r)
    f = float(r["facteur_d_ecart_au_repere"])
    refus: list[str] = []
    signaux: list[str] = []
    rapports: list[tuple[str, float]] = []
    trio = (bas, central, haut)
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in trio):
        return Verdict((f"{nom} : valeur non finie",), (), (), str(r["version"]))
    if min(trio) < 0:
        return Verdict((f"{nom} : valeur négative",), (), (), str(r["version"]))
    if not bas <= central <= haut:
        return Verdict((f"{nom} : fourchette inversée",), (), (), str(r["version"]))
    for b in bornes:
        if b.sens not in SENS:
            raise ValueError(f"sens de borne inconnu {b.sens!r}")
        if not (isinstance(b.valeur, (int, float)) and math.isfinite(b.valeur) and b.valeur > 0):
            signaux.append(f"{nom} : la borne « {b.nom} » n'a pas de valeur utilisable, ignorée")
            continue
        rapports.append((b.nom, central / b.valeur))
        franchie = refus if b.ferme else signaux   # une borne ferme franchie par toute la fourchette refuse
        if b.sens == PLANCHER:
            if haut < b.valeur:
                franchie.append(
                    f"{nom} : toute la fourchette ({_md(bas)} – {_md(haut)}) est sous « {b.nom} » ({_md(b.valeur)})")
            elif central < b.valeur:
                signaux.append(f"{nom} : le central ({_md(central)}) est sous « {b.nom} » ({_md(b.valeur)})")
        elif b.sens == PLAFOND:
            if bas > b.valeur:
                franchie.append(
                    f"{nom} : toute la fourchette ({_md(bas)} – {_md(haut)}) est au-dessus de « {b.nom} » "
                    f"({_md(b.valeur)})")
            elif central > b.valeur:
                signaux.append(f"{nom} : le central ({_md(central)}) est au-dessus de « {b.nom} » ({_md(b.valeur)})")
        elif not b.valeur / f <= central <= b.valeur * f:
            signaux.append(f"{nom} : le central ({_md(central)}) s'écarte de plus de {f:g} fois de « {b.nom} » "
                           f"({_md(b.valeur)})")
    return Verdict(tuple(refus), tuple(signaux), tuple(rapports), str(r["version"]))
