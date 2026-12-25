"""Adaptateur « site de l'émetteur » : les pages que la société publie elle-même, aux lieux que sa
fiche déclare (M1). Aucun lieu n'est deviné : sans lieu à la fiche, l'adaptateur ne s'applique pas.

Repris de l'ancien code (`websearch.fetch_url`) : la lecture directe d'une adresse ; un PDF n'est pas
lu et devient une raison nommée, jamais un silence. Les mots qui mènent d'une page à un genre de
document sont dans `site.json`. Une page ne dit pas toujours sa date : elle reste vide, jamais devinée.
"""
from __future__ import annotations

import re

from typing import Any, Mapping

from ..contrat import Provenance
from . import SITE, Appel, Trouvaille, Trouve, liens, lire_avec_reprise, lisible, referentiel_de

PARTIE = "page"


def _ref() -> Mapping[str, Any]:
    return referentiel_de("site.json")


def _url(adresse: str) -> str:
    return adresse if "//" in adresse else "https://" + adresse



def _chemin(adresse: str) -> str:
    """Le chemin d'une adresse, sans le domaine ni la requête (« /fr-fr/data-center/ »)."""
    reste = adresse.split("://", 1)[-1]
    return "/" + reste.split("/", 1)[1].split("#", 1)[0].split("?", 1)[0].strip("/") if "/" in reste else "/"


def _plat(texte: str) -> str:
    """Texte et adresse d'un lien, sans casse, les séparateurs d'adresse en espaces (« data-center » → « data center »)."""
    return " ".join(re.findall(r"\w+", texte.casefold().replace("_", " ")))

class SiteEmetteur:
    nom = "site_emetteur"
    famille = SITE

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def _page(self, appel: Appel, url: str, t: Trouvaille, notes: list[str]) -> bytes | None:
        """Lit une page et la range dans `t` si elle est lisible ; sinon note pourquoi."""
        deja = (await appel.deja(url)).get(PARTIE)
        if deja:
            t.trouves.append(Trouve(Provenance(adaptateur=self.nom, adresse=url, identifiant=url, partie=PARTIE),
                                    None, "", deja))
            return None
        lu = await lire_avec_reprise(appel.transport, url)
        if lu.statut != 200:
            notes.append(f"injoignable {url} ({lu.statut})")
            return None
        pourquoi = lisible(lu, _ref()["formats_lus"])
        if pourquoi:
            notes.append(f"illisible {url} ({pourquoi})")
            return None
        t.trouves.append(Trouve(Provenance(adaptateur=self.nom, adresse=url, identifiant=url, partie=PARTIE),
                                lu.contenu, lu.type_media or "text/html"))
        return lu.contenu

    async def chercher(self, appel: Appel) -> Trouvaille:
        regle = _ref()["genres"][appel.demande.genre]
        t, notes = Trouvaille(), []
        if regle.get("adresse_de_la_demande"):
            if not appel.demande.adresse.strip():
                return Trouvaille(raison="non_applicable", detail="la demande ne donne pas d'adresse")
            await self._page(appel, _url(appel.demande.adresse.strip()), t, notes)
            return t if t.trouves else self._raison(notes)

        lieux = [l for g in _ref()["lieux_parcourus"] for l in appel.fiche.lieux if l.genre == g]
        if not lieux:
            return Trouvaille(raison="non_applicable", detail="aucun lieu de publication sur la fiche")
        mots = [m.casefold() for m in regle["mots"]]
        # Une demande CIBLÉE (sujet) : un lien retenu porte tous les mots du sujet (texte ou adresse), sans casse ;
        # « Data Center » retient /data-center/, pas une autre page produit du site.
        sujet = [m for m in re.findall(r"\w+", appel.demande.sujet.casefold()) if len(m) >= _ref()["sujet_mot_min"]]
        for lieu in lieux:
            url = _url(lieu.adresse)
            lu = await lire_avec_reprise(appel.transport, url)
            if lu.statut != 200:
                notes.append(f"injoignable {url} ({lu.statut})")
                continue
            vus = liens(lu.contenu, url)
            t.rencontrees.extend(a for a, _ in vus)
            retenus = [a for a, texte in vus
                       if (all(m in _plat(texte + " " + a) for m in sujet) if sujet
                           else any(m in (texte + " " + a).casefold() for m in mots))]
            retenus = list(dict.fromkeys(a.split("#", 1)[0] for a in retenus))   # une adresse, une fois
            if sujet:
                # La page CONSACRÉE au sujet d'abord : son adresse le nomme, et la plus courte (la présentation d'un
                # métier avant les pages de ses produits) ; à égalité, l'ordre de la page.
                retenus.sort(key=lambda a: (not all(m in _plat(_chemin(a)) for m in sujet), _chemin(a).count("/")))
            for a in retenus:
                if sum(1 for x in t.trouves) >= regle["nombre"]:
                    break
                contenu = await self._page(appel, a, t, notes)
                if contenu is not None and regle.get("descendre") and not contenu.startswith(b"%PDF-"):
                    await self._descendre(appel, a, contenu, mots, int(regle["descendre"]), t)
            if t.trouves:
                break
        if t.trouves:
            return t
        if not notes:
            notes.append(f"aucun lien vers ce genre de document sur {', '.join(l.adresse for l in lieux)}")
        r = self._raison(notes)
        r.rencontrees = t.rencontrees
        return r

    async def publications(self, fiche: Any, transport: Any, mots: tuple[str, ...]) -> tuple[list[dict[str, str]], str] | None:
        """Ce que les pages de relations investisseurs de la société proposent AUJOURD'HUI à la lecture (communiqués, présentations, transcriptions), listé sans rien ouvrir. Une page ne dit pas la date de ses
        liens : à l'appelant de reconnaître les nouveaux. None : la fiche ne déclare aucune page de ce genre."""
        lieux = [_url(l.adresse) for l in fiche.lieux if l.genre == "relations_investisseurs"]
        if not lieux:
            return None
        vus: dict[str, dict[str, str]] = {}
        notes = []
        for url in lieux:
            lu = await lire_avec_reprise(transport, url)
            if lu.statut != 200:
                notes.append(f"injoignable {url} ({lu.statut})")
                continue
            for a, texte in liens(lu.contenu, url):
                a = a.split("#", 1)[0]
                if any(m in (texte + " " + a).casefold() for m in mots):
                    vus.setdefault(a, {"identifiant": a, "adresse": a, "titre": " ".join(texte.split())[:160]})
        return list(vus.values()), " ; ".join(notes)

    async def ouvrir_une_publication(self, transport: Any, adresse: str) -> Trouvaille:
        """Une publication listée, telle quelle ; rien n'est rangé."""
        lu = await lire_avec_reprise(transport, adresse)
        if lu.statut != 200:
            return Trouvaille(raison="injoignable", detail=f"{adresse} : réponse {lu.statut}")
        if pourquoi := lisible(lu, _ref()["formats_lus"]):
            return Trouvaille(raison="illisible", detail=f"{adresse} : {pourquoi}")
        return Trouvaille(trouves=[Trouve(Provenance(adaptateur=self.nom, adresse=adresse, identifiant=adresse, partie=PARTIE), lu.contenu, lu.type_media or "text/html")])

    async def _descendre(self, appel: Appel, page: str, contenu: bytes, mots: list[str], essais: int, t: Trouvaille) -> None:
        """La page retenue liste-t-elle le document ? Le premier PDF au bout d'un de ses liens du genre la remplace dans `t`."""
        suite = [a.split("#", 1)[0] for a, texte in liens(contenu, page) if any(m in (texte + " " + a).casefold() for m in mots)]
        for a in [x for x in dict.fromkeys(suite) if x.rstrip("/") != page.rstrip("/")][:essais]:
            dessous = Trouvaille()
            lu = await self._page(appel, a, dessous, [])
            if dessous.trouves and (lu is None or lu.startswith(b"%PDF-")):
                t.trouves[-1:] = dessous.trouves
                return

    @staticmethod
    def _raison(notes: list[str]) -> Trouvaille:
        if any(n.startswith("illisible") for n in notes):
            raison = "illisible"
        elif any(n.startswith("injoignable") for n in notes):
            raison = "injoignable"
        else:
            raison = "rien_publie"
        return Trouvaille(raison=raison, detail=" ; ".join(notes))
