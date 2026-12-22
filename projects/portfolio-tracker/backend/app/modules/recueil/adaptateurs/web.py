"""Adaptateur « web » : un moteur de recherche, les domaines de la fiche d'abord, le web ouvert
ensuite (#133 : la source d'origine d'abord, à défaut ailleurs).

Repris de l'ancien code (`websearch.web_search`, `fetch_url`) derrière l'interface : le moteur est
INJECTÉ (simulé sur une société fictive, sans dépense). Chaque recherche déclare ce qu'elle coûte.
Un document d'une source inconnue est gardé, marqué non admis par le cœur, et sa source part à
l'évaluateur ; l'adaptateur ne juge rien.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.emetteurs import contrat as E

from ..contrat import Provenance
from . import WEB, Appel, MoteurInjoignable, Resultat, Texte, Trouvaille, Trouve, lire_avec_reprise, lisible, referentiel_de
from . import apercus

PARTIE = "page"


def _ref() -> Mapping[str, Any]:
    return referentiel_de("web.json")


def _url(adresse: str) -> str:
    return adresse if "//" in adresse else "https://" + adresse


class Web:
    nom = "web"
    famille = WEB

    def sait(self, genre: str) -> bool:
        return genre in _ref()["genres"]

    async def chercher(self, appel: Appel) -> Trouvaille:
        if appel.moteur is None:
            return Trouvaille(raison="non_applicable", detail="aucun moteur de recherche n'est branché")
        regle = _ref()["genres"][appel.demande.genre]
        requete = (regle["requete_sujet"].format(raison_sociale=appel.fiche.raison_sociale, sujet=appel.demande.sujet)
                   if appel.demande.sujet else regle["requete"].format(raison_sociale=appel.fiche.raison_sociale))
        domaines = sorted({l.adresse.split("/", 1)[0] for l in appel.fiche.lieux})
        depense = Depense()
        resultats: list[Resultat] = []
        # Un genre au web ouvert seulement (référentiel 1.3.0) : ce que d'autres publient ne se cherche pas chez la société.
        for restreint in ([domaines] if domaines and not regle.get("web_ouvert_seulement") else []) + [[]]:
            try:
                r, d = await appel.moteur.rechercher(requete, domaines=restreint, depuis=appel.demande.depuis,
                                                     nombre=regle["nombre"])
            except MoteurInjoignable as exc:
                if resultats:
                    break   # le web ouvert ne répond pas : on garde ce que les domaines de la fiche ont rendu
                return Trouvaille(raison="injoignable", detail=f"moteur de recherche : {exc}", depense=depense)
            depense = depense.plus(d)
            resultats.extend(x for x in r if x.adresse not in {y.adresse for y in resultats})
        t = Trouvaille(depense=depense, rencontrees=[r.adresse for r in resultats])
        notes: list[str] = []
        suivis = 0
        # Une page d'un lieu de la fiche qui refuse la lecture directe n'est pas un aperçu d'article payant : la
        # société ne vend pas ses pages. Son texte est demandé au moteur, en entier, mais APRÈS les originaux
        # (M6 lot 3b, 2026-12-12 : chez NVDA, les pages du site investisseurs refusent, le PDF de la présentation,
        # hébergé ailleurs, se lit) — l'original d'abord, le texte d'un tiers seulement pour compléter.
        hotes_de_la_fiche = {E.domaine(_url(l.adresse)) for l in appel.fiche.lieux} - {None}
        refusees: list[tuple[Resultat, Provenance]] = []
        for r in resultats:
            if len(t.trouves) >= regle["nombre"]:
                break
            if appel.demande.depuis and r.publie_le and r.publie_le < appel.demande.depuis:
                continue
            prov = Provenance(adaptateur=self.nom, adresse=r.adresse, identifiant=r.adresse, partie=PARTIE,
                              publie_le=r.publie_le)
            deja = (await appel.deja(r.adresse)).get(PARTIE)
            if deja:
                t.trouves.append(Trouve(prov, None, "", deja))
                continue
            lu = await lire_avec_reprise(appel.transport, r.adresse)
            if (lu.statut in apercus.ref()["acces_refuses"] and hasattr(appel.moteur, "contenus")
                    and E.domaine(r.adresse) in hotes_de_la_fiche):
                refusees.append((r, prov))
                notes.append(f"refus {r.adresse} ({lu.statut}) : lieu de la fiche, texte demandé au moteur s'il manque")
                continue
            if lu.statut in apercus.ref()["acces_refuses"] and hasattr(appel.moteur, "contenus"):
                # Accès refusé : au mieux un aperçu, qui n'est jamais rangé (P1) ; il sert de signal (P2, P3).
                if suivis >= int(apercus.ref()["suivis_max_par_demande"]):
                    notes.append(f"apercu {r.adresse} ({lu.statut}) : non suivi, {suivis} suivis déjà faits")
                    continue
                suivis += 1
                trouve, note, d = await self._suivre(appel, r, domaines)
                t.depense = t.depense.plus(d)
                if trouve is None:
                    notes.append(note)
                elif trouve.provenance.identifiant not in {x.provenance.identifiant for x in t.trouves}:
                    t.trouves.append(trouve)
                continue
            if lu.statut != 200:
                notes.append(f"injoignable {r.adresse} ({lu.statut})")
                continue
            pourquoi = lisible(lu, _ref()["formats_lus"])
            if pourquoi:
                notes.append(f"illisible {r.adresse} ({pourquoi})")
                continue
            t.trouves.append(Trouve(prov, lu.contenu, lu.type_media or "text/html"))
        manque = regle["nombre"] - len(t.trouves)
        if refusees and manque > 0:
            await self._texte_du_moteur(appel, refusees[:manque], t, notes)
        if t.trouves:
            return t
        if not resultats:
            t.raison, t.detail = "rien_publie", f"aucun résultat pour « {requete} »"
        else:
            t.raison = next((r for r in ("illisible", "apercu", "injoignable") if any(n.startswith(r) for n in notes)),
                            "rien_publie")
            t.detail = " ; ".join(notes) or "aucun résultat dans la période demandée"
        return t

    async def _texte_du_moteur(self, appel: Appel, refusees: list[tuple[Resultat, Provenance]], t: Trouvaille,
                               notes: list[str]) -> None:
        """Le texte, rendu par le moteur, des pages d'un lieu de la fiche qui refusent la lecture directe : demandé
        en entier (`caracteres_texte_entier`), rangé en texte brut avec sa mention ; l'original n'a pas été obtenu."""
        adresses = [r.adresse for r, _ in refusees]
        try:
            textes, depense = await appel.moteur.contenus(adresses, caracteres=int(_ref()["caracteres_texte_entier"]))
        except MoteurInjoignable as exc:
            notes.append(f"injoignable : texte des pages refusées, moteur de recherche : {exc}")
            return
        t.depense = t.depense.plus(depense)
        par = {x.adresse: x for x in textes}
        for r, prov in refusees:
            x = par.get(r.adresse)
            if x is None or not x.texte.strip():
                notes.append(f"injoignable {r.adresse} : refusée en direct, le moteur n'en rend pas le texte")
                continue
            t.trouves.append(Trouve(replace(prov, publie_le=prov.publie_le or x.publie_le,
                                            mention=_ref()["mention_texte_du_moteur"]),
                                    x.texte.encode("utf-8"), "text/plain; charset=utf-8"))

    async def _suivre(self, appel: Appel, r: Resultat, domaines: list[str]) -> tuple[Trouve | None, str, Depense]:
        """Un aperçu (page à l'accès refusé) : son texte par le moteur, puis UNE recherche par son titre
        (`apercus.suivre`). La pièce d'origine, sur un lieu de la fiche et lisible, passe devant la reprise."""
        source = E.domaine(r.adresse) or ""
        try:
            textes, depense = await appel.moteur.contenus([r.adresse])
        except MoteurInjoignable as exc:
            return None, f"apercu {r.adresse} : moteur de recherche : {exc}", Depense()
        texte = next((x for x in textes if x.adresse == r.adresse), None)
        apercu = Texte(r.adresse, texte.texte if texte else "", r.titre or (texte.titre if texte else ""),
                       r.publie_le or (texte.publie_le if texte else ""))
        suite = await apercus.suivre(appel.moteur, apercu, source=source, lieux=domaines)
        depense = depense.plus(suite.depense)
        for o in suite.origine:
            # Mesuré le 2026-11-19 : le site IR de Broadridge refuse la lecture directe (403) ; le moteur,
            # lui, a rendu son texte avec la recherche (déjà payé) : il est rangé, dit en texte brut.
            lu = await lire_avec_reprise(appel.transport, o.adresse)
            prov = Provenance(adaptateur=self.nom, adresse=o.adresse, identifiant=o.adresse, partie=PARTIE,
                              publie_le=o.publie_le,
                              mention=f"pièce d'origine, signalée par l'aperçu {r.adresse} (« {apercu.titre} »)")
            if lu.statut == 200 and not lisible(lu, _ref()["formats_lus"]):
                return Trouve(prov, lu.contenu, lu.type_media or "text/html"), "", depense
            if o.texte:
                return Trouve(prov, o.texte.encode("utf-8"), "text/plain; charset=utf-8"), "", depense
        if suite.reprise is not None:
            lieu = suite.reprise.lu_chez
            prov = Provenance(adaptateur=self.nom, adresse=r.adresse, identifiant=lieu, partie=PARTIE,
                              publie_le=apercu.publie_le, mention=f"reprise sous licence : {suite.detail}")
            lu = await lire_avec_reprise(appel.transport, lieu)
            if lu.statut == 200 and not lisible(lu, _ref()["formats_lus"]):
                return Trouve(prov, lu.contenu, lu.type_media or "text/html"), "", depense
            return Trouve(prov, suite.reprise.texte.encode("utf-8"), "text/plain; charset=utf-8"), "", depense
        return None, f"apercu {r.adresse} : {suite.detail}", depense
