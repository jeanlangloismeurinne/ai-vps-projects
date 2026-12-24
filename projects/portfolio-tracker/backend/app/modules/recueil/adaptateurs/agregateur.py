"""Adaptateur « agrégateur de données de marché » : le consensus des analystes (M7 lot 7, arbitrage du 2026-12-21).

*Ce que ferait un vrai fonds* : il prend le consensus chez un fournisseur (Bloomberg, FactSet), daté, avec le nombre
d'analystes et la fourchette. Ici, un agrégateur dont la clef gratuite couvre quelques très grandes sociétés ; hors de
cette offre, la raison est nommée (`hors_offre`) et la collecte continue vers le web — rien n'est jamais payé.

Le document est rangé BRUT (la réponse JSON du fournisseur) : sa lecture est celle du classeur (M7), pas la collecte.
La clef est donnée par l'appelant ; elle sert à lire, elle ne s'écrit jamais dans l'adresse rangée ni dans un motif.
Le symbole vient de la fiche (M1, cotations) et de la table des places du référentiel ; une place inconnue n'est pas
devinée. Le fournisseur ne date pas son consensus : la date des faits est le jour de la collecte (`faits_au`), dite.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

from ..contrat import Provenance
from . import AGREGATEUR, Appel, Trouvaille, Trouve, lire_avec_reprise, referentiel_de


def _ref() -> Mapping[str, Any]:
    return referentiel_de("agregateur.json")


def symbole(fiche: Any, emetteur: str = "", places: Mapping[str, str] | None = None) -> tuple[str, str]:
    """Le symbole chez le fournisseur, parmi les cotations de la fiche à une place connue du référentiel : celle dont le
    symbole est le nom du dossier (RVMD, pas le bon de souscription RVMDW), à défaut la première de la fiche. Rend
    (symbole, "") ou ("", ce qui manque)."""
    places = _ref()["places"] if places is None else places
    cotations = list(getattr(fiche, "cotations", ()) or ())
    if not cotations:
        return "", "la fiche ne porte aucune cotation (société non cotée)"
    nom = emetteur.strip().casefold()
    for c in sorted(cotations, key=lambda c: c.symbole.strip().casefold() != nom):
        if c.place in places and c.symbole.strip():
            return c.symbole.strip() + places[c.place], ""
    return "", "aucune place de cotation connue de l'agrégateur : " + ", ".join(c.place for c in cotations)


class Agregateur:
    nom = "agregateur"
    famille = AGREGATEUR

    def __init__(self, clef: str = "") -> None:
        self._clef = clef

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def chercher(self, appel: Appel) -> Trouvaille:
        ref = _ref()
        regle = ref["genres"][appel.demande.genre]
        fournisseur = ref["fournisseur"]
        if not self._clef:
            return Trouvaille(raison="non_applicable", detail=f"{fournisseur} : aucune clef configurée")
        sym, manque = symbole(appel.fiche, appel.demande.emetteur)
        if not sym:
            return Trouvaille(raison="non_applicable", detail=f"{fournisseur} : {manque}")
        adresse = regle["adresse"].format(symbole=sym, nombre=int(regle["nombre"]))
        lu = await lire_avec_reprise(appel.transport, f"{adresse}&{ref['parametre_de_la_clef']}={self._clef}")
        if lu.statut in ref["statuts_hors_offre"]:
            return Trouvaille(raison="hors_offre",
                              detail=f"{fournisseur} : {sym} hors de l'offre gratuite (statut {lu.statut})")
        if lu.statut != 200:
            return Trouvaille(raison="injoignable", detail=f"{fournisseur} : statut {lu.statut} pour {sym}")
        try:
            donnees = json.loads(lu.contenu)
        except ValueError as exc:
            return Trouvaille(raison="illisible", detail=f"{fournisseur} : réponse illisible pour {sym} ({exc})")
        if not isinstance(donnees, list):
            # Une erreur du fournisseur arrive parfois en 200, dans un objet : jamais rangée comme bonne.
            return Trouvaille(raison="illisible", detail=f"{fournisseur} : réponse qui n'est pas une liste pour {sym}")
        if not donnees:
            return Trouvaille(raison="rien_publie", detail=f"{fournisseur} : aucune estimation pour {sym}")
        prov = Provenance(adaptateur=self.nom, adresse=adresse, identifiant=adresse, partie=regle["partie"],
                          faits_au=appel.le,
                          mention=f"consensus compilé par {fournisseur}, non daté par lui : relevé le {appel.le}")
        # Toujours relu, jamais « déjà rangé » : le consensus change d'un jour à l'autre sous la même adresse ; un
        # contenu identique a la même empreinte, et le cœur cite alors le document déjà rangé.
        return Trouvaille(trouves=[Trouve(prov, lu.contenu, lu.type_media or "application/json")])
