"""Adaptateur « dépôt européen des comptes » : les rapports financiers annuels balisés des sociétés cotées
de l'Union européenne et du Royaume-Uni.

Ce que ferait un vrai fonds : pour une société européenne, la documentation prend le rapport annuel déposé
chez le régulateur, exercice par exercice (il n'existe pas, comme aux États-Unis, une série unique tenue par
le registre). Chaque dépôt est rangé tel quel ; les réunir est l'affaire des comptes (M4).

Les adresses, les champs et la cadence sont dans `registre_esef.json`, nulle part ailleurs.
"""
from __future__ import annotations

import asyncio
import json
import unicodedata
from typing import Any, Mapping
from urllib.parse import quote

from ..contrat import Provenance
from . import (
    PASSAGERES, REGISTRE, Appel, Dernier, Identification, Lu, Transport, Trouvaille, Trouve, lire_avec_reprise, lisible, referentiel_de,
)


def _ref() -> Mapping[str, Any]:
    return referentiel_de("registre_esef.json")


def _nom(texte: str) -> str:
    """Un nom de société comparable : sans accent ni casse, sans forme sociale finale."""
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode().upper().replace(",", " ")
    mots = t.split()
    formes = {f.upper() for f in _ref()["formes_sociales"]}
    while len(mots) > 1 and mots[-1] in formes:
        mots.pop()
    return " ".join(mots)


def _objet(lu: Lu) -> Mapping[str, Any] | None:
    try:
        brut = json.loads(lu.contenu)
    except (UnicodeDecodeError, ValueError):
        return None
    return brut if isinstance(brut, dict) else None


class RegistreEsef:
    nom = "registre_esef"
    famille = REGISTRE

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def _lire(self, transport: Transport, adresse: str) -> Lu:
        lu = await lire_avec_reprise(transport, adresse)
        for attente in _ref()["attentes_s"]:
            if lu.statut not in PASSAGERES:
                break       # un refus de cadence ou une panne passagère : mieux vaut attendre que descendre à une source plus faible
            await asyncio.sleep(attente)
            lu = await transport.lire(adresse)
        return lu

    async def identifier(self, fiche: Any, transport: Transport) -> Identification:
        """L'entité au registre mondial. Avec un numéro à la fiche : rien à chercher. Une société que le
        registre américain connaît n'est pas cherchée. Sinon : la raison sociale, à la forme sociale près ;
        plusieurs entités actives du même nom → homonyme, jamais tranché ici."""
        ref = _ref()
        numero = fiche.reference(ref["reference"])
        if numero:
            return Identification("trouvee", ref["libelle"], raison_sociale=fiche.raison_sociale, pays=fiche.pays,
                                  references=((ref["reference"], numero),))
        if any(fiche.reference(r) for r in ref["sauf_references"]):
            return Identification("inconnue", ref["libelle"], detail="société identifiée à un autre registre officiel")
        cherche = _nom(fiche.raison_sociale)
        if not cherche:
            return Identification("inconnue", ref["libelle"], detail="aucune raison sociale à la fiche")
        lu = await self._lire(transport, ref["adresses"]["entites"].format(nom=quote(cherche)))
        donnees = _objet(lu) if lu.statut == 200 else None
        if donnees is None:
            return Identification("injoignable", ref["libelle"], detail=f"registre des entités : réponse {lu.statut}")
        trouves: dict[str, tuple[str, str]] = {}
        for ligne in donnees.get("data") or []:
            a = ligne.get("attributes") or {}
            e = a.get("entity") or {}
            nom = str((e.get("legalName") or {}).get("name") or "")
            if e.get("status") == ref["statut_actif"] and _nom(nom) == cherche and a.get("lei"):
                trouves[str(a["lei"])] = (nom, str(e.get("jurisdiction") or "")[:2])
        if not trouves:
            return Identification("inconnue", ref["libelle"], detail=f"aucune entité active ne porte le nom « {cherche} »")
        if len(trouves) > 1 and fiche.pays:      # des filiales portent le nom du groupe : le pays écrit à la fiche départage
            trouves = {l: x for l, x in trouves.items() if x[1] == fiche.pays.upper()} or trouves
        if len(trouves) > 1:
            return Identification("homonyme", ref["libelle"],
                                  candidats=tuple(f"{n} ({l}, {p})" for l, (n, p) in sorted(trouves.items())),
                                  detail=f"{len(trouves)} entités actives portent le nom « {cherche} »")
        (lei, (nom, pays)), = trouves.items()
        return Identification("trouvee", ref["libelle"], raison_sociale=nom, pays=pays,
                              references=((ref["reference"], lei),))

    async def dernier_depot(self, fiche: Any, transport: Transport, genres: Any) -> Dernier:
        """Le relevé du courrier : le rapport annuel le plus récent (une lecture, gratuite)."""
        ref = _ref()
        numero = fiche.reference(ref["reference"])
        if not numero or not any(self.sait(g) for g in genres):
            return Dernier()
        lu = await self._lire(transport, ref["adresses"]["depots"].format(numero=quote(numero)))
        donnees = _objet(lu) if lu.statut == 200 else None
        if donnees is None:
            return Dernier(raison="" if lu.statut == 404 else "injoignable", detail="" if lu.statut == 404 else f"liste des dépôts : réponse {lu.statut}")
        ds = [d.get("attributes") or {} for d in donnees.get("data") or []]
        d = max((a for a in ds if a.get("json_url") and a.get("period_end") and a.get("fxo_id")), key=lambda a: (a["period_end"], str(a.get("date_added") or "")), default=None)
        return Dernier() if d is None else Dernier(str(d["fxo_id"]), str(d.get("date_added") or "")[:10], "rapport annuel européen")

    async def chercher(self, appel: Appel) -> Trouvaille:
        ref = _ref()
        numero = appel.fiche.reference(ref["reference"])
        if not numero:
            return Trouvaille(raison="non_applicable", detail="aucun identifiant d'entité juridique sur la fiche")
        regle = ref["genres"][appel.demande.genre]
        url = ref["adresses"]["depots"].format(numero=quote(numero))
        lu = await self._lire(appel.transport, url)
        if lu.statut == 404:
            return Trouvaille(raison="rien_publie", detail="aucun dépôt au format européen pour cette société")
        donnees = _objet(lu) if lu.statut == 200 else None
        if donnees is None:
            return Trouvaille(raison="injoignable", detail=f"liste des dépôts : réponse {lu.statut} ({url})")
        depots: dict[str, Mapping[str, Any]] = {}
        for d in donnees.get("data") or []:
            a = d.get("attributes") or {}
            if not a.get(regle["champ"]) or not a.get("period_end"):
                continue
            # Un exercice déposé deux fois (langue, correction) : le dernier arrivé.
            avant = depots.get(a["period_end"])
            if avant is None or str(a.get("date_added") or "") >= str(avant.get("date_added") or ""):
                depots[a["period_end"]] = a
        choisis = [depots[p] for p in sorted(depots, reverse=True)[:int(regle["nombre"])]]
        if not choisis:
            return Trouvaille(raison="rien_publie", detail="aucun dépôt au format européen pour cette société")
        t = Trouvaille()
        for a in choisis:
            identifiant, partie = str(a.get("fxo_id") or a[regle["champ"]]), regle["lecture"]
            adresse = ref["adresses"]["fichier"].format(chemin=a[regle["champ"]])
            prov = Provenance(adaptateur=self.nom, adresse=adresse, registre=ref["libelle"], identifiant=identifiant,
                              publie_le=str(a.get("date_added") or "")[:10], faits_au=a["period_end"], partie=partie)
            deja = (await appel.deja(identifiant)).get(partie)
            if deja:
                t.trouves.append(Trouve(prov, None, "", deja))
                continue
            lu = await self._lire(appel.transport, adresse)
            if lu.statut != 200:
                return Trouvaille(raison="injoignable", detail=f"exercice clos le {a['period_end']} : réponse {lu.statut}")
            pourquoi = lisible(lu, ref["formats_lus"])
            if pourquoi or (partie == "donnees" and _objet(lu) is None):
                return Trouvaille(raison="illisible",
                                  detail=f"exercice clos le {a['period_end']} : {pourquoi or 'JSON illisible'}")
            t.trouves.append(Trouve(prov, lu.contenu, lu.type_media))
        return t
