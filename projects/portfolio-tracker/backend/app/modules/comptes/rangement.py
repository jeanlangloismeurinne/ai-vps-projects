"""Le classement des comptes établis et les corrections de famille (lot 5, migration 066).

*Ce que ferait un vrai fonds* : le dossier de comptes établi est classé, daté ; quand on le refait (un
trimestre arrive, une règle change, la famille est corrigée), la nouvelle version se classe À CÔTÉ —
on ne réécrit jamais une version classée. La correction de la famille par le gérant est elle-même une
pièce du dossier : qui, quand, pourquoi ; la plus récente l'emporte.

- Un établissement n'est classé que s'il DIFFÈRE du dernier classé (empreinte = le JSON canonique des
  comptes et de leurs demandes) : un passage qui refait les mêmes comptes n'ajoute rien ; des comptes
  qui reviennent à un état antérieur (A → B → A) ajoutent une ligne, car c'est le dernier qui fait foi.
- Les ratios ne sont jamais classés : l'écran les recalcule sur la version relue (#53, #77).
- Rien ici ne lève pour une société : une panne d'établissement n'est pas classée (le pas la nomme).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from . import coeur
from . import serialisation as S
from .contrat import (AUTEUR_SYSTEME, RECONSTITUES, CorrectionFamille, CorrectionRefusee, Etablissement,
                      VueComptes)

MOTIF_MIN = 10   # même exigence que la correction lue par le cœur (`determiner_famille`)


def _empreinte(comptes: Any, demandes: Any) -> str:
    texte = S.en_texte({"comptes": comptes, "demandes": list(demandes)})
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def _ligne(e: Etablissement) -> dict[str, Any]:
    return {"emetteur": e.emetteur, "empreinte": e.empreinte, "etabli_le": e.etabli_le,
            "comptes": S.vers_dict(e.comptes), "demandes": S.vers_dict(e.demandes)}


def _relire(ligne: Mapping[str, Any]) -> Etablissement:
    return Etablissement(emetteur=ligne["emetteur"], empreinte=ligne["empreinte"], etabli_le=ligne["etabli_le"],
                         comptes=S.depuis_dict(ligne["comptes"]), demandes=S.demandes_depuis(ligne["demandes"]))


async def dernier(depot: Any, emetteur: str) -> Etablissement | None:
    entetes = await depot.etablissements(emetteur)
    if not entetes:
        return None
    ligne = await depot.etablissement(emetteur, entetes[-1]["rang"])
    return None if ligne is None else _relire(ligne)


async def ranger(depot: Any, vue: VueComptes | None, *, le: str) -> Etablissement | None:
    """Classe les comptes d'une vue s'ils diffèrent du dernier classement ; rend la version qui fait foi
    (la nouvelle, ou celle déjà classée). Une vue en panne ou sans comptes : rien n'est classé."""
    if vue is None or vue.erreur or vue.comptes is None:
        return None
    empreinte = _empreinte(vue.comptes, vue.demandes)
    entetes = await depot.etablissements(vue.emetteur)
    if entetes and entetes[-1]["empreinte"] == empreinte:
        return await dernier(depot, vue.emetteur)
    e = Etablissement(emetteur=vue.emetteur, empreinte=empreinte, etabli_le=le, comptes=vue.comptes,
                      demandes=tuple(vue.demandes))
    await depot.ranger_etablissement(_ligne(e))
    return e


async def correction_en_vigueur(depot: Any, emetteur: str) -> dict[str, str] | None:
    """La correction de famille la plus récente ({famille, auteur, motif}), ou rien."""
    lignes = await depot.corrections(emetteur)
    if not lignes:
        return None
    c = lignes[-1]
    return {"famille": c["famille"], "auteur": c["auteur"], "motif": c["motif"]}


def valider_correction(famille: str, auteur: str, motif: str) -> None:
    familles = {f["id"] for f in coeur.referentiel()["familles"]["liste"]}
    if famille not in familles:
        raise CorrectionRefusee(f"famille inconnue : « {famille} » (familles : {', '.join(sorted(familles))})")
    if not auteur.strip() or auteur.strip() == AUTEUR_SYSTEME:
        raise CorrectionRefusee("une correction porte le nom de son auteur (pas celui du système)")
    if len(motif.strip()) < MOTIF_MIN:
        raise CorrectionRefusee(f"une correction dit pourquoi (au moins {MOTIF_MIN} caractères)")


async def corriger_famille(depot: Any, recueil_depot: Any, emetteur: str, *, famille: str, auteur: str,
                           motif: str, le: str) -> Etablissement | None:
    """Votre correction de la famille : classée (ajout seul), puis les comptes sont rétablis avec elle et
    classés. Rend la version qui fait foi après la correction (None si les comptes ne s'établissent pas :
    la correction reste classée, elle s'appliquera au prochain établissement)."""
    from . import dossier
    valider_correction(famille, auteur, motif)
    c = CorrectionFamille(emetteur=emetteur, famille=famille, auteur=auteur.strip(), motif=motif.strip(), le=le)
    await depot.ajouter_correction(json.loads(S.en_texte(c)))
    vue = await dossier.vue_comptes(recueil_depot, emetteur, correction=await correction_en_vigueur(depot, emetteur))
    return await ranger(depot, vue, le=le)


def familles() -> list[dict[str, Any]]:
    return [{"id": f["id"], "libelle": f["libelle"], "a_un_gabarit": bool(f.get("gabarit"))}
            for f in coeur.referentiel()["familles"]["liste"]]


def gabarit_lisible(famille: str) -> list[dict[str, Any]] | None:
    """Les états du gabarit d'une famille, dans l'ordre, chacun avec ses lignes (id, libellé) : l'écran
    lit les libellés ici, jamais en dur. Une famille sans gabarit : None."""
    nom = coeur._familles().get(famille, {}).get("gabarit")
    if not nom:
        return None
    g = coeur._gabarit(nom)
    return [{"id": eid, "libelle": lib, "cadrage": cad,
             "lignes": [{"id": l.id, "libelle": l.libelle} for l in g.lignes_de(eid)]}
            for eid, lib, cad in g.etats]


async def vue_ecran(depot: Any, emetteur: str) -> dict[str, Any]:
    """Ce que l'écran montre : la version qui fait foi (comptes, demandes), les ratios RECALCULÉS dessus,
    l'historique des versions classées, les corrections de famille et les familles disponibles."""
    e = await dernier(depot, emetteur)
    entetes = await depot.etablissements(emetteur)
    return {
        "emetteur": emetteur,
        "etablissement": None if e is None else {
            "empreinte": e.empreinte, "etabli_le": e.etabli_le,
            "comptes": S.vers_dict(e.comptes), "demandes": S.vers_dict(e.demandes)},
        "ratios": None if e is None or e.comptes.etat != RECONSTITUES else coeur.ratios(e.comptes),
        "gabarit": None if e is None else gabarit_lisible(e.comptes.famille.id),
        "versions": [{"empreinte": h["empreinte"], "etabli_le": h["etabli_le"]} for h in entetes],
        "corrections": [dict(c) for c in await depot.corrections(emetteur)],
        "familles": familles(),
    }
