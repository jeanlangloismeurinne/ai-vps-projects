"""Le classement des filtres, des lectures et des gestes du gérant (lot 3, migration 067).

*Ce que ferait un vrai fonds* : la fiche de tri est classée, datée ; quand de nouveaux comptes arrivent,
la fiche refaite se classe À CÔTÉ — on ne réécrit jamais une fiche classée. Le « on continue » ou « on
arrête » du gérant est une pièce : qui, quand, pourquoi, et sur quelle fiche ; le plus récent l'emporte.

- Une version n'est classée que si elle DIFFÈRE de la dernière (empreinte = JSON canonique des filtres) :
  un passage qui refait les mêmes filtres n'ajoute rien ; A → B → A ajoute une ligne (le dernier fait foi).
- Une lecture des textes est rangée avec sa dépense, qu'elle ait réussi ou non (une dépense ne se perd
  pas) ; elle est déclarée au chef de dossier une seule fois (`declarer`, même transaction que l'état).
"""
from __future__ import annotations

from typing import Any, Mapping

from . import contrat as F
from . import serialisation as S


def _version(ligne: Mapping[str, Any]) -> F.Version:
    return F.Version(emetteur=ligne["emetteur"], empreinte=ligne["empreinte"], etabli_le=ligne["etabli_le"],
                     filtres=S.depuis_dict(F.Filtres, ligne["filtres"]))


async def derniere_version(depot: Any, emetteur: str) -> F.Version | None:
    entetes = await depot.versions(emetteur)
    if not entetes:
        return None
    ligne = await depot.version(emetteur, entetes[-1]["rang"])
    return None if ligne is None else _version(ligne)


async def ranger_version(depot: Any, filtres: F.Filtres, *, le: str) -> F.Version:
    """Classe les filtres s'ils diffèrent de la dernière version ; rend la version qui fait foi."""
    empreinte = S.empreinte(filtres)
    entetes = await depot.versions(filtres.emetteur)
    if entetes and entetes[-1]["empreinte"] == empreinte:
        derniere = await derniere_version(depot, filtres.emetteur)
        if derniere is not None:
            return derniere
    v = F.Version(emetteur=filtres.emetteur, empreinte=empreinte, etabli_le=le, filtres=filtres)
    await depot.ranger_version({"emetteur": v.emetteur, "empreinte": v.empreinte, "etabli_le": v.etabli_le,
                                "filtres": S.vers_dict(filtres)})
    return v


async def ranger_lecture(depot: Any, lectures: F.Lectures, *, cle: str) -> F.LectureRangee:
    rang = await depot.ranger_lecture({"emetteur": lectures.emetteur, "cle": cle, "le": lectures.le,
                                       "lectures": S.vers_dict(lectures)})
    return F.LectureRangee(rang=rang, emetteur=lectures.emetteur, cle=cle, le=lectures.le, lectures=lectures)


async def lectures_rangees(depot: Any, emetteur: str) -> list[F.LectureRangee]:
    rendues = []
    for e in await depot.lectures_rangees(emetteur):
        l = await depot.lecture_rangee(emetteur, e["rang"])
        if l is not None:
            rendues.append(F.LectureRangee(rang=e["rang"], emetteur=emetteur, cle=l["cle"], le=l["le"],
                                           lectures=S.depuis_dict(F.Lectures, l["lectures"])))
    return rendues


def _valider_geste(geste: str, auteur: str, motif: str) -> None:
    motif_min = int(F.referentiel()["dossier"]["motif_min"])
    if geste not in F.GESTES:
        raise F.GesteRefuse(f"geste inconnu : « {geste} » (gestes : {', '.join(F.GESTES)})")
    if not auteur.strip() or auteur.strip() == F.AUTEUR_SYSTEME:
        raise F.GesteRefuse("un geste porte le nom du gérant qui le fait (jamais celui du système)")
    if len(motif.strip()) < motif_min:
        raise F.GesteRefuse(f"un geste dit pourquoi (au moins {motif_min} caractères)")


async def enregistrer_geste(depot: Any, emetteur: str, *, geste: str, auteur: str, motif: str,
                            le: str) -> F.Geste:
    _valider_geste(geste, auteur, motif)
    v = await derniere_version(depot, emetteur)
    if v is None:
        raise F.GesteRefuse(f"aucun filtre n'est établi pour « {emetteur} » : un geste porte sur des filtres vus")
    g = F.Geste(emetteur=emetteur, geste=geste, auteur=auteur.strip(), motif=motif.strip(), le=le,
                version=v.empreinte)
    await depot.ajouter_geste(S.vers_dict(g))
    return g


async def geste_en_vigueur(depot: Any, emetteur: str) -> F.Geste | None:
    lignes = await depot.gestes(emetteur)
    return None if not lignes else S.depuis_dict(F.Geste, dict(lignes[-1]))


async def vue_ecran(depot: Any, emetteur: str) -> dict[str, Any]:
    v = await derniere_version(depot, emetteur)
    g = await geste_en_vigueur(depot, emetteur)
    return {
        "emetteur": emetteur,
        "version": None if v is None else {"empreinte": v.empreinte, "etabli_le": v.etabli_le,
                                           "filtres": S.vers_dict(v.filtres),
                                           "signales": [f.id for f in v.filtres.signales()]},
        "versions": [{"empreinte": h["empreinte"], "etabli_le": h["etabli_le"]} for h in await depot.versions(emetteur)],
        "gestes": [dict(x) for x in await depot.gestes(emetteur)],
        "geste_en_vigueur": None if g is None else {**S.vers_dict(g),
                                                    "sur_la_version_en_vigueur": v is not None and g.version == v.empreinte},
    }
