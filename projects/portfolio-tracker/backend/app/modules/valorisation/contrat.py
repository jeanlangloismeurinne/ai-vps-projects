"""Contrat du module « Valorisation » (M10) : CE QUE VAUT L'ACTION D'APRÈS NOS CHIFFRES, ET CE QUE LE COURS SUPPOSE.

*Ce que ferait un vrai fonds* : il ne cherche pas un prix exact. Il calcule ce que valent SES prévisions, regarde de combien il peut se tromper, puis retourne la question : que faut-il croire
pour payer le cours d'aujourd'hui, et qu'est-ce que nous pensons autrement ?

Pur, sans modèle de langage, rien d'écrit : les chiffres sont ceux de M8 (vos corrections comprises), le cours est daté. Une société qu'aucune des deux méthodes ne couvre n'est pas valorisée, et
la raison est dite. Spécification : `roadmap/V3/M10-valorisation.md`.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "valorisation"
ETABLIE, PRODUITS = "etablie", "produits"       # une activité qui dure ; des produits qui ont chacun une fin
METHODES = {ETABLIE: "une activité qui dure : dix ans de flux, puis une croissance lente et une marge qui revient vers celle du métier",
            PRODUITS: "des produits qui ont chacun une fin : leurs ventes, chances comprises, jusqu'à la fin de leur protection, et rien après"}


@lru_cache(maxsize=1)
def _texte() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    return json.loads(_texte())


def taux(monnaie: str) -> dict[str, Any] | None:
    """Le taux d'actualisation d'une monnaie, et d'où il vient ; None si elle n'est pas au référentiel."""
    r = referentiel()["taux"]
    m = r["monnaies"].get(monnaie or "USD")
    if m is None:
        return None
    return {**m, "prime": r["prime"], "taux": round(round((m["etat_10_ans"] + r["prime"]) / r["arrondi"]) * r["arrondi"], 6)}


def valoriser(page: Mapping[str, Any], cours: Mapping[str, Any] | None, comparables: Mapping[str, Any] | None = None, *,
              variantes: Sequence[tuple[Mapping[str, Any], Mapping[str, Any] | None]] = ()) -> dict[str, Any]:
    """`page` : la page de synthèse de M8 (avec, s'ils y sont, `ensemble` et `debats` de M9). `cours` : {valeur, le}, dans la monnaie des comptes. `comparables` : la liste du module « Comparables ».
    `variantes` : ({genre: « objection » | « scenario », dit, …}, la page corrigée en conséquence) ; une objection de M9 que vous n'avez pas tranchée élargit la fourchette, un scénario se montre à part.
    Rend {possible, manques, …} ; `possible` faux : pas de valeur, et pourquoi."""
    from . import vue
    return vue.valoriser(page, cours, comparables, variantes)


def valeur_seule(page: Mapping[str, Any], cours: Mapping[str, Any] | None, comparables: Mapping[str, Any] | None = None) -> float | None:
    """La valeur centrale par action, rien d'autre : pour comparer deux pages."""
    from . import vue
    return vue.valeur_seule(page, cours, comparables)


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "ETABLIE", "PRODUITS", "METHODES", "referentiel", "taux", "valoriser", "valeur_seule")
