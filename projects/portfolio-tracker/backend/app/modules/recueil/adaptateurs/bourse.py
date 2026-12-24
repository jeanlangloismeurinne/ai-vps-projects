"""Adaptateur « bourse » : le dernier cours coté d'une société, avec sa monnaie et son heure, rangé brut.

*Ce que ferait un vrai fonds* : il valorise au dernier cours coté et note sa date (#81). Une société non cotée n'en a pas, et c'est dit.
"""
from __future__ import annotations

import json
from typing import Any, Mapping
from urllib.parse import quote

from ..contrat import Provenance
from . import AGREGATEUR, Appel, Trouvaille, Trouve, lire_avec_reprise, referentiel_de
from .agregateur import symbole


def _ref() -> Mapping[str, Any]:
    return referentiel_de("bourse.json")


class Bourse:
    nom = "bourse"
    famille = AGREGATEUR

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def chercher(self, appel: Appel) -> Trouvaille:
        ref = _ref()
        sym, manque = symbole(appel.fiche, appel.demande.emetteur, ref["places"])
        if not sym:
            return Trouvaille(raison="non_applicable", detail=f"{ref['fournisseur']} : {manque}")
        adresse = ref["adresses"]["cours"].format(symbole=quote(sym))
        lu = await lire_avec_reprise(appel.transport, adresse)
        if lu.statut == 404:
            return Trouvaille(raison="rien_publie", detail=f"{ref['fournisseur']} : aucun cours pour {sym}")
        if lu.statut != 200:
            return Trouvaille(raison="injoignable", detail=f"{ref['fournisseur']} : statut {lu.statut} pour {sym}")
        try:
            json.loads(lu.contenu)["chart"]["result"][0]["meta"]["regularMarketPrice"]
        except (ValueError, KeyError, IndexError, TypeError):
            return Trouvaille(raison="illisible", detail=f"{ref['fournisseur']} : réponse sans cours pour {sym}")
        # Toujours relu, jamais « déjà rangé » : le cours change sous la même adresse.
        return Trouvaille(trouves=[Trouve(Provenance(adaptateur=self.nom, adresse=adresse, registre=ref["fournisseur"], identifiant=adresse, partie="cours", faits_au=appel.le),
                                          lu.contenu, "application/json")])
