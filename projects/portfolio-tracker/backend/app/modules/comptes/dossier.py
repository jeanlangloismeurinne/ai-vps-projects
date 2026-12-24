"""Les comptes dans le dossier (M4, lot 4) : établis depuis le recueil de la collecte, et le pas déclaré
au chef de dossier, qui demande au fil du dossier ce qui manque (M3 §2, 1 bis ; acceptation C8).

Ce que ferait un vrai fonds : l'analyste ouvre le dossier sur le dernier rapport annuel ; en remettant
les comptes au gabarit, il voit ce qui lui manque (les trimestres depuis la clôture, le détail d'un
bilan plus ancien) et le demande à la documentation ; il attend ces pièces pour finir, il n'invente
rien en attendant. Ce qu'il a demandé, et quand, se lit au journal du dossier.

Lecture seule du recueil (par son contrat) ; aucun réseau, aucun modèle : la collecte se fait par les
demandes que l'appelant range avec l'état du dossier (`Envoi`).
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import (
    ACTE_HUMAIN, ECHEC, EN_COURS, FAIT, INDISPONIBLE, Contexte, Pas, Resultat,
)
from app.modules.recueil import contrat as R

from . import coeur
from .adaptateurs.donnees_structurees import DonneesIllisibles, annuel_balise, faits as lire_faits, reunir
from .contrat import RECONSTITUES, VueComptes
from .rapport_detaille import RapportIllisible, separer


def _entrees() -> Mapping[str, Any]:
    return coeur.referentiel()["entrees"]


async def _pieces(recueil_depot: Any, emetteur: str) -> tuple[list[Any], list[Any]]:
    """Les pièces du recueil que M4 lit, sans leur contenu : les données structurées, de la plus ancienne à la
    plus récente (la dernière version de CHAQUE dépôt : le registre américain tient une série unique, l'Europe un
    dépôt par exercice), et les pièces des rapports détaillés. Détenteur unique (lecture et `entrees`)."""
    ref = _entrees()
    recueil = await R.lire_recueil(recueil_depot, emetteur)
    documents = list({d.empreinte: d for rep in recueil.reponses for d in rep.documents}.values())
    structurees = sorted((d for d in documents if d.genre == ref["donnees_structurees"]),
                         key=lambda d: (d.provenance.publie_le, d.collecte_le, d.empreinte))
    par_depot = {d.provenance.identifiant or d.provenance.adresse: d for d in structurees}
    gardees = sorted(par_depot.values(), key=lambda d: (d.provenance.publie_le, d.collecte_le, d.empreinte))
    return gardees, [d for d in documents if d.genre in ref["rapports_detailles"]]


def _signature(structurees: Sequence[Any], pieces: Sequence[Any]) -> tuple[str, ...]:
    return tuple(sorted({*(d.empreinte for d in structurees), *(d.empreinte for d in pieces)}))


async def entrees(recueil_depot: Any, emetteur: str) -> tuple[str, ...]:
    """Les empreintes des pièces que M4 lirait aujourd'hui (2.7.0) : comparées à `Comptes.entrees`, elles disent
    qu'un rapport est arrivé depuis (le relevé du courrier) ; aucun contenu n'est lu."""
    return _signature(*await _pieces(recueil_depot, emetteur))


async def lire_entrees(recueil_depot: Any, emetteur: str) -> tuple[dict[str, Any], str, list[dict[str, Any]]]:
    """Ce que M4 lit dans le recueil : les faits des données structurées (et le document le plus récent), et les rapports détaillés, un par dépôt (pièces réunies, chaque pièce une fois)."""
    ref = _entrees()
    structurees, pieces = await _pieces(recueil_depot, emetteur)
    series, europeens = [], []
    document = structurees[-1].empreinte if structurees else ""
    for d in structurees:
        contenu = await R.lire_contenu(recueil_depot, d.empreinte)
        depot = d.provenance.identifiant or d.empreinte
        series.append(lire_faits(contenu, ref["taxonomies"], publie_le=d.provenance.publie_le, depot=depot))
        if annuel_balise(contenu):
            europeens.append({"document": d.empreinte, "depot": depot, "formulaire": "",
                              "publie_le": d.provenance.publie_le, "annuel_balise": contenu})
    faits = reunir(series)
    par_depot: dict[str, list[Any]] = {}
    for d in pieces:
        par_depot.setdefault(d.provenance.identifiant or d.empreinte, []).append(d)
    rapports = list(europeens)
    for depot, pieces in sorted(par_depot.items()):
        fichiers: dict[str, bytes] = {}
        empreinte_de: dict[str, str] = {}
        for p in sorted(pieces, key=lambda x: x.empreinte):
            nom = p.provenance.partie or p.empreinte
            fichiers[nom] = await R.lire_contenu(recueil_depot, p.empreinte)
            empreinte_de[nom] = p.empreinte
        try:
            instance = separer(fichiers)[0]
        except RapportIllisible:
            instance = sorted(empreinte_de)[0]   # le cœur dira le rapport illisible
        rapports.append({"document": empreinte_de[instance], "depot": depot, "formulaire": "",
                         "publie_le": max(p.provenance.publie_le for p in pieces), "fichiers": fichiers})
    return faits, document, rapports


async def vue_comptes(recueil_depot: Any, emetteur: str, *,
                      correction: Mapping[str, str] | None = None) -> VueComptes:
    try:
        faits, document, rapports = await lire_entrees(recueil_depot, emetteur)
        comptes = replace(coeur.etablir(faits, emetteur=emetteur, document=document, rapports=rapports,
                                        correction=correction), entrees=await entrees(recueil_depot, emetteur))
        return VueComptes(emetteur, comptes, coeur.demandes_au_fil(comptes))
    except DonneesIllisibles as exc:
        return VueComptes(emetteur, erreur=f"données structurées illisibles : {exc}")
    except Exception as exc:  # noqa: BLE001 — une panne se nomme dans le pas, elle ne reste pas muette
        return VueComptes(emetteur, erreur=f"{type(exc).__name__}: {exc}")


def _dit(d: Any) -> str:
    return f"« {d.genre} » depuis le {d.depuis}" if d.depuis else f"« {d.genre} »"


def pas_comptes(nom: str, emetteur: str, vue: VueComptes | None, vue_recueil: Any, envoi: Any, *,
                apres: tuple[str, ...] = ()) -> Pas:

    def avancer(relancer: bool, suivi: bool) -> Resultat:
        if vue is None:
            return Resultat(EN_COURS, motif="comptes à établir au passage suivant")
        if vue.erreur:
            return Resultat(ECHEC, motif=f"comptes non établis : {vue.erreur}")
        motifs = {(d.genre, d.depuis): d.motif for d in vue.demandes}
        demandes = [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis) for d in vue.demandes]
        try:
            s = R.suivre_demandes(demandes, vue_recueil, envoi, relancer_echouees=relancer)
        except R.DemandeRefusee as exc:
            return Resultat(ECHEC, motif=f"demande refusée par la collecte : {exc}")
        if s.lancees:
            return Resultat(EN_COURS, depense=s.depense, nouveau=suivi,
                            motif="demandé au fil du dossier : " + " ; ".join(
                                f"{_dit(d)} — {motifs[(d.genre, d.depuis)]}" for d in s.lancees))
        if s.echouees:
            d, pourquoi = s.echouees[0]
            return Resultat(ECHEC, depense=s.depense, motif=f"collecte de {_dit(d)} en échec : {pourquoi}")
        if s.attendues:
            return Resultat(EN_COURS, depense=s.depense,
                            motif=f"comptes : {len(demandes) - len(s.attendues)}/{len(demandes)} demandes répondues")
        if s.actes:
            return Resultat(ACTE_HUMAIN, depense=s.depense, acte=s.actes[0],
                            motif="la collecte demandée par les comptes attend votre acte")
        c = vue.comptes
        bilan = (f"comptes {c.etat} ({sum(1 for p in c.periodes if p.cadrage == 'flux')} périodes de flux, "
                 f"{sum(1 for p in c.periodes if p.cadrage == 'instant')} bilans)")
        restes = [f"{m.libelle}" + (f" ({m.detail})" if m.detail else "") for m in c.manques]
        restes += [f"{_dit(d)} : rien n'a répondu ({pourquoi})" for d, pourquoi in s.indisponibles]
        if restes or c.etat != RECONSTITUES:
            return Resultat(INDISPONIBLE, depense=s.depense, motif=f"{bilan} ; reste : " + " ; ".join(restes or [c.etat]))
        return Resultat(FAIT, depense=s.depense, motif=bilan)

    return Pas(nom=nom, module="comptes", apres=tuple(apres),
               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))
