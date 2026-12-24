"""Adaptateur « banque centrale » : les cours de change de référence, en moyenne mensuelle, tels que publiés.

Une seule pièce par consultation, la même pour toute société ; rien n'est converti ici. L'adresse et la profondeur sont dans
`banque_centrale.json`.
"""
from __future__ import annotations

from typing import Any, Mapping

from ..contrat import Provenance
from . import REGISTRE, Appel, Trouvaille, Trouve, lire_avec_reprise, lisible, referentiel_de


def _ref() -> Mapping[str, Any]:
    return referentiel_de("banque_centrale.json")


class BanqueCentrale:
    nom = "banque_centrale"
    famille = REGISTRE

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def chercher(self, appel: Appel) -> Trouvaille:
        ref = _ref()
        url = ref["adresses"]["cours"].format(debut=f"{int(appel.le[:4]) - int(ref['annees'])}-01")
        lu = await lire_avec_reprise(appel.transport, url)
        if lu.statut != 200:
            return Trouvaille(raison="injoignable", detail=f"cours de change : réponse {lu.statut}")
        pourquoi = lisible(lu, ref["formats_lus"])
        if pourquoi or ref["colonne_attendue"].encode() not in lu.contenu[:400]:
            return Trouvaille(raison="illisible", detail=f"cours de change : {pourquoi or 'colonnes inattendues'}")
        return Trouvaille(trouves=[Trouve(Provenance(adaptateur=self.nom, adresse=url, registre=ref["libelle"], identifiant=ref["registre"],
                                                     publie_le=appel.le, partie="cours"), lu.contenu, lu.type_media)])
