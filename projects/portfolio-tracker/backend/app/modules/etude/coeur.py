"""Le cœur du déclencheur : mettre à l'étude, passer sur un dossier, lever un arrêt.

Un passage, dans cet ordre (M3 §2 ; arbitrages du 2026-11-21) :

  1. le dossier est-il à l'étude ? sinon rien (K10) ; un autre passage le tient-il ? alors rien ;
     le gérant l'a-t-il arrêté (geste « arrêter » des filtres, M5) ? alors rien, jusqu'à « continuer » ;
  2. RELEVER — sauf si le dossier est en pause de dépense ou terminé : rien de payant ne se lance
     alors (les collectes lancées attendent, les sources rencontrées aussi) ;
       · répondre aux demandes de collecte lancées pour CE dossier (M2) ;
       · faire juger les sources inconnues rencontrées pour CE dossier (M2 → M1) ;
  3. LIRE — mettre en lecture les documents arrivés (M3, code sans modèle, gratuit : même en pause) ;
     puis ÉTABLIR LES COMPTES (M4, gratuit) tant que leur pas n'est pas fait ;
     puis ÉTABLIR LES FILTRES (M5) : gratuits, sauf la lecture des textes, faite une fois quand leur pas
     l'attend et hors pause de dépense ;
     puis RELEVER LA CARTE (M6) : payante, une fois le tri des filtres fait, hors pause de dépense, et
     seulement si les documents, les comptes ou la méthode ont changé ;
  4. AVANCER ET RANGER, dans UNE transaction : l'état du dossier (chef de dossier) et ce que ses pas
     ont décidé (les demandes à lancer, la dépense déclarée) sont rangés ensemble ou pas du tout.

Chaque étape écrit dans sa propre transaction ; seule la 4 doit être atomique (elle seule lie l'état
du dossier à ce qu'il lance). Une panne en 2 ou 3 n'empêche pas la 4 : elle se dit dans le passage.

Les besoins de documents ne sont pas écrits ici : chaque module consommateur les déclare dans son
référentiel (M3 §2, point 1) ; le passage les rassemble (le même genre une fois) et en fait le pas de
collecte. Rien ici ne connaît une société, un pays ni un formulaire.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.modules.carte import contrat as CARTE
from app.modules.chef_de_dossier import contrat as CD
from app.modules.classeur import contrat as CLASSEUR
from app.modules.comptes import contrat as COMPTES
from app.modules.connaissance import contrat as K
from app.modules.emetteurs import contrat as E
from app.modules.filtres import contrat as FILTRES
from app.modules.recherche import contrat as M8
from app.modules.recueil import contrat as R

from .contrat import (
    ARRETE,
    AVANCE,
    DEJA_EN_COURS,
    INTERROMPU,
    NON_ETUDIE,
    RIEN_DE_NEUF,
    VERSION_CONTRAT,
    Etude,
    EtudeLue,
    GesteRefuse,
    Monde,
    Passage,
)

_REFERENTIEL = Path(__file__).resolve().parent / "referentiel.json"


def referentiel() -> Mapping[str, Any]:
    with _REFERENTIEL.open(encoding="utf-8") as f:
        return json.load(f)


# ── Les besoins ──────────────────────────────────────────────────────────────────────────────

def besoins_des_consommateurs() -> dict[str, list[dict[str, Any]]]:
    """Les besoins initiaux déclarés par chaque module consommateur du parcours, lus par son contrat.
    Un module consommateur de plus = une ligne ici (et son pas au parcours, quand il en aura un) ;
    ni la collecte, ni la lecture, ni le chef de dossier, ni le rassemblement ne changent."""
    return {COMPTES.NOM_DU_MODULE: COMPTES.besoins_initiaux()}


def rassembler(besoins: Mapping[str, Sequence[Mapping[str, Any]]], dossier: str) -> list[R.Demande]:
    """Les demandes de collecte d'un dossier : chaque besoin des modules, le même (genre, depuis)
    une seule fois, dans l'ordre où ils sont déclarés. Un besoin mal formé est refusé ici, avant toute
    exécution, avec le module qui l'a déclaré."""
    genres = R.genres()
    demandes: dict[str, R.Demande] = {}
    for module, liste in besoins.items():
        for b in liste:
            inconnus = set(b) - {"genre", "depuis"}
            if inconnus or not str(b.get("genre", "")).strip():
                raise R.DemandeRefusee(f"besoin mal formé déclaré par « {module} » : {dict(b)}")
            genre = genres.get(b["genre"])
            if genre is None:
                raise R.DemandeRefusee(f"« {module} » déclare un genre de document inconnu : {b['genre']!r}")
            if (genre["etendue"] == "depuis") != bool(str(b.get("depuis", "")).strip()):
                raise R.DemandeRefusee(f"« {module} » : le genre {b['genre']!r} s'étend "
                                       f"« {genre['etendue']} », sa date « depuis » ne va pas ({dict(b)})")
            d = R.Demande(genre=b["genre"], emetteur=dossier, depuis=str(b.get("depuis", "")))
            demandes.setdefault(d.cle, d)
    if not demandes:
        raise R.DemandeRefusee("aucun module ne déclare de besoin : rien à collecter")
    return list(demandes.values())


# ── Le parcours ──────────────────────────────────────────────────────────────────────────────

def parcours(dossier: str, *, fiche: Any, demandes: Sequence[R.Demande], vue_recueil: R.VueTravaux,
             vue_lecture: K.VueLecture, envoi: R.Envoi,
             vue_comptes: COMPTES.VueComptes | None = None,
             vue_filtres: FILTRES.VueFiltres | None = None,
             envoi_filtres: FILTRES.EnvoiFiltres | None = None,
             vue_carte: CARTE.VueCarte | None = None,
             envoi_carte: CARTE.EnvoiCarte | None = None,
             vue_classeur: CLASSEUR.VueClasseur | None = None,
             vue_enquete: Any = None, envoi_enquete: Any = None) -> list[CD.Pas]:
    """Le parcours d'un dossier aujourd'hui : la fiche, la collecte des besoins, le suivi de
    l'évaluation des sources qu'elle rencontre, la mise en lecture, les comptes (M4, qui demandent au
    fil du dossier ce qui leur manque). Chaque module accepté y ajoutera son pas."""
    noms = referentiel()["pas"]
    return [
        E.pas_fiche(fiche),
        R.pas_collecte(noms["collecte"], list(demandes), vue_recueil, envoi),
        K.pas_lecture(noms["lecture"], vue_lecture, apres=(noms["collecte"],)),
        COMPTES.pas_comptes(noms["comptes"], dossier, vue_comptes, vue_recueil, envoi, apres=(noms["collecte"],)),
        FILTRES.pas_filtres(noms["filtres"], dossier, vue_filtres, vue_recueil, envoi,
                            envoi_filtres if envoi_filtres is not None else FILTRES.EnvoiFiltres(dossier, []),
                            apres=(noms["comptes"], noms["lecture"])),
        # La carte après le tri : le gérant a vu les filtres avant la dépense (M6, lot 3).
        CARTE.pas_carte(noms["carte"], vue_carte,
                        envoi_carte if envoi_carte is not None else CARTE.EnvoiCarte(dossier, []),
                        apres=(noms["comptes"], noms["lecture"], noms["filtres"]),
                        vue_recueil=vue_recueil, envoi_recueil=envoi),
        # Le classeur (M7, lot 2) : après la carte, dont votre validation est la lecture humaine ; dépense nulle.
        CLASSEUR.pas_classeur(noms["classeur"], vue_classeur, apres=(noms["carte"],)),
        # Le consensus des analystes (M7 lot 7) : demandé à la collecte après la fiche ; personne ne l'attend, le
        # classeur se refait quand il arrive.
        CLASSEUR.pas_consensus(noms["consensus"], dossier, vue_recueil, envoi, apres=(noms["collecte"],)),
        # Le suivi de l'évaluation des sources inconnues après le DERNIER pas qui demande à la collecte (la carte,
        # M6 lot 3b : le web y rencontre des sources que la collecte initiale n'avait pas vues) ; sinon fait trop
        # tôt, il ne déclarerait jamais ce que l'évaluateur coûte ensuite. Personne n'en dépend : il ne retient rien.
        R.pas_evaluation(noms["evaluation"], dossier, vue_recueil, envoi, apres=(noms["collecte"], noms["carte"])),
        # L'enquête (M8) : menée à côté du passage (`enqueter`) ; son pas en lit l'avancement et en déclare la dépense.
        *([M8.pas_enquete(noms["enquete"], vue_enquete, envoi_enquete, apres=(noms["classeur"],))] if envoi_enquete is not None else ()),
    ]


# ── Le passage ───────────────────────────────────────────────────────────────────────────────

async def _entrees_du_classeur(monde: Monde, dossier: str) -> dict[str, Any]:
    """Ce que le classeur reçoit du dossier hors la carte et les comptes : la spécialité de la fiche (son kit) et
    l'interrupteur de lecture humaine de la carte. Détenteur unique (passage et écran)."""
    fiche = await _fiche(monde, dossier)
    lecture = referentiel()["lecture_humaine"]
    return {"specialite": "" if fiche is None else fiche.specialite,
            "consensus": await CLASSEUR.consensus_du_recueil(monde.recueil, dossier),
            "validation_requise": bool(lecture.get(CD.cle_lecture(CARTE.NOM_DU_MODULE, referentiel()["pas"]["carte"]),
                                                   lecture.get(CARTE.NOM_DU_MODULE, True)))}


async def classeur_du_dossier(monde: Monde, dossier: str) -> Any:
    """Le classeur en vigueur du dossier, sans rien écrire (l'écran du classeur, M7 lot 3) : les comptes classés
    (à défaut ceux relevés), la carte, la spécialité et l'interrupteur, comme au passage."""
    comptes = None
    if monde.comptes is not None:
        e = await COMPTES.lire_comptes_classes(monde.comptes, dossier)
        comptes = None if e is None else e.comptes
    if comptes is None:
        comptes = (await COMPTES.vue_comptes(monde.recueil, dossier)).comptes
    depot_carte = monde.cartes if monde.cartes is not None else CARTE.DepotMemoire()
    depot = monde.classeurs if monde.classeurs is not None else CLASSEUR.DepotMemoire()
    return await CLASSEUR.vue_au_dossier(depot, carte_depot=depot_carte, comptes=comptes, emetteur=dossier,
                                         **await _entrees_du_classeur(monde, dossier))


async def _fiche(monde: Monde, dossier: str) -> Any:
    """La fiche de l'émetteur, ou None : sans fiche, le pas de la fiche nomme l'acte attendu."""
    try:
        return await E.lire_fiche(monde.emetteurs, dossier)
    except E.FicheAbsente:
        return None


def _payant_suspendu(etat: CD.EtatDossier) -> bool:
    """Rien de payant ne se lance sur un dossier en pause de dépense, ni sur un dossier terminé."""
    return etat.arret is not None and etat.arret.motif in (CD.ARRET_PAUSE_DEPENSE, CD.ARRET_PARCOURS_TERMINE)


async def _peek(monde: Monde, dossier: str) -> CD.EtatDossier:
    return CD.lire_etat(await monde.chef.ouvrir(dossier), dossier)


async def passer(monde: Monde, dossier: str, *, le: str) -> Passage:
    if await monde.etude.etude(dossier) is None:  # non étudié : rien ne se fait
        return Passage(dossier=dossier, le=le, issue=NON_ETUDIE)
    if monde.filtres is not None and await FILTRES.arrete(monde.filtres, dossier) is not None:
        return Passage(dossier=dossier, le=le, issue=ARRETE)   # seul votre geste arrête ; « continuer » reprend
    if not await monde.etude.prendre(dossier):
        return Passage(dossier=dossier, le=le, issue=DEJA_EN_COURS)
    try:
        return await _passer(monde, dossier, le=le)
    finally:
        await monde.etude.rendre(dossier)


async def _passer(monde: Monde, dossier: str, *, le: str) -> Passage:
    pannes: list[str] = []
    collectes: list[Mapping[str, Any]] = []
    sources: list[Mapping[str, Any]] = []
    lectures: list[Mapping[str, Any]] = []

    # 2. Relever (payant).
    etat_0 = await _peek(monde, dossier)
    suspendu = _payant_suspendu(etat_0)
    # Le relevé du courrier (M4 rouvert, lot C) : gratuit, il passe aussi sur un dossier terminé (un vrai fonds relève
    # le courrier des titres qu'il suit), jamais en pause de dépense (votre geste). Sur un dossier terminé, seuls les
    # travaux relancés par le courrier sont collectés, et par les seuls registres (rien de payant).
    courrier_permis = not (etat_0.arret is not None and etat_0.arret.motif == CD.ARRET_PAUSE_DEPENSE)
    if courrier_permis:
        if monde.outils is None:
            if not suspendu and any(t["statut"] == R.LANCEE for t in await monde.recueil.travaux(dossier)):
                pannes.append("collecte : aucun outil de collecte donné à ce passage")
        else:
            try:
                # Un rapport périodique publié depuis la collecte fait relancer les travaux des genres du courrier ;
                # ils sont collectés juste après.
                async with monde.transaction():
                    for c in await R.relever_le_courrier(depot=monde.recueil, emetteurs_depot=monde.emetteurs,
                                                         outils=monde.outils, emetteur=dossier, le=le):
                        if c["issue"] == "relance":
                            collectes.append({"demande": f"courrier {c['courrier']} ({c['formulaire']} déposé le "
                                                         f"{c['depose_le']})", "statut": "relance",
                                              "motif": ", ".join(c["travaux"])})
                        elif c["issue"] != "deja_range":
                            pannes.append(f"courrier : {c['courrier']} — {c['issue']}"
                                          + (f" ({c['detail']})" if c.get("detail") else ""))
            except Exception as exc:  # noqa: BLE001 — une panne se dit dans le passage, la suite continue
                pannes.append(f"courrier : {type(exc).__name__}: {exc}")
            try:
                async with monde.transaction():
                    collectes += await R.traiter_les_travaux(depot=monde.recueil, emetteurs_depot=monde.emetteurs,
                                                             outils=monde.outils, le=le, emetteur=dossier,
                                                             seulement_courrier=suspendu)
            except Exception as exc:  # noqa: BLE001 — une panne se dit dans le passage, la suite continue
                pannes.append(f"collecte : {type(exc).__name__}: {exc}")
    if not suspendu:
        if monde.evaluateur is not None:
            try:
                async with monde.transaction():
                    sources = await R.evaluer_les_sources_rencontrees(
                        depot=monde.recueil, emetteurs_depot=monde.emetteurs, evaluateur=monde.evaluateur,
                        le=le, emetteur=dossier)
            except Exception as exc:  # noqa: BLE001
                pannes.append(f"évaluation des sources : {type(exc).__name__}: {exc}")

    # 3. Lire (gratuit).
    try:
        async with monde.transaction():
            lectures = await K.lire_documents(monde.connaissance, recueil_depot=monde.recueil,
                                              emetteur=dossier, le=le)
    except Exception as exc:  # noqa: BLE001
        pannes.append(f"mise en lecture : {type(exc).__name__}: {exc}")

    # 3 bis. Établir les comptes (gratuit, même en pause) tant que leur pas n'est pas fait : ce qu'ils
    # font demander dépend de ce qui vient d'arriver. Pas fait, ils se refont quand leur méthode a changé
    # (contrat, référentiel, gabarit) : sinon une règle corrigée ne toucherait jamais un dossier terminé ; et
    # quand le recueil porte d'autres pièces que celles qu'ils ont lues (le relevé du courrier, lot C).
    vue_comptes = None
    try:
        if (referentiel()["pas"]["comptes"] not in (await _peek(monde, dossier)).faits
                or (monde.comptes is not None and await COMPTES.a_retablir(monde.comptes, dossier, monde.recueil))):
            correction = None if monde.comptes is None else await COMPTES.correction_en_vigueur(monde.comptes, dossier)
            vue_comptes = await COMPTES.vue_comptes(monde.recueil, dossier, correction=correction)
            if monde.comptes is not None:   # classés s'ils diffèrent de la dernière version (ajout seul)
                async with monde.transaction():
                    await COMPTES.ranger(monde.comptes, vue_comptes, le=le)
    except Exception as exc:  # noqa: BLE001
        pannes.append(f"comptes : {type(exc).__name__}: {exc}")

    # 3 ter. Établir les filtres (M5) : gratuits et refaits à chaque passage (de nouveaux comptes les
    # refont, une version de plus est classée), sauf la lecture des textes, payante : faite quand le pas
    # des filtres l'attend (pas encore fait), hors pause de dépense, et rangée avec sa dépense. Un dossier
    # terminé se relit quand sa clé de lecture change (méthode ou documents) si l'interrupteur
    # `relire_dossier_termine` est allumé (production) ; la relecture rouvre alors le pas (étape 4).
    vue_filtres = None
    comptes_f = None
    depot_filtres = monde.filtres if monde.filtres is not None else FILTRES.DepotMemoire()
    try:
        etat_f = await _peek(monde, dossier)
        nom_f = referentiel()["pas"]["filtres"]
        if monde.comptes is not None:
            e = await COMPTES.lire_comptes_classes(monde.comptes, dossier)
            comptes_f = None if e is None else e.comptes
        if comptes_f is None:
            v = vue_comptes or await COMPTES.vue_comptes(monde.recueil, dossier)
            comptes_f = v.comptes
        fiche_f = await _fiche(monde, dossier)
        pause = etat_f.arret is not None and etat_f.arret.motif == CD.ARRET_PAUSE_DEPENSE
        async with monde.transaction():
            vue_filtres = await FILTRES.etablir_au_dossier(
                depot_filtres, comptes=comptes_f, connaissance=monde.connaissance,
                vue_recueil=await R.vue_travaux(monde.recueil, dossier), emetteur=dossier,
                specialite="" if fiche_f is None else fiche_f.specialite, modele=monde.lecteur_filtres, le=le,
                lecture_permise=not pause and (nom_f not in etat_f.faits
                                               or bool(referentiel()["relire_dossier_termine"])),
                echecs=dict(etat_f.echecs).get(nom_f, 0))
        if vue_filtres.erreur:
            pannes.append(f"filtres : {vue_filtres.erreur}")
        elif vue_filtres.sans_modele:
            pannes.append(f"filtres : {vue_filtres.attente}")
    except Exception as exc:  # noqa: BLE001
        pannes.append(f"filtres : {type(exc).__name__}: {exc}")

    # 3 quater. Relever la carte (M6) : payante (trois lectures et le relecteur), une fois le tri des filtres
    # fait, hors pause de dépense, quand son pas l'attend ; rangée avec sa dépense. Un dossier terminé se relève
    # quand sa clé change (documents, comptes, méthode) si `relire_dossier_termine` est allumé.
    vue_carte = None
    depot_carte = monde.cartes if monde.cartes is not None else CARTE.DepotMemoire()
    try:
        etat_c = await _peek(monde, dossier)
        noms_pas = referentiel()["pas"]
        pause = etat_c.arret is not None and etat_c.arret.motif == CD.ARRET_PAUSE_DEPENSE
        # Une carte relevée que vous n'avez pas encore relue suit la méthode et les documents en vigueur (lot 4) :
        # elle se refait quand sa clé change, même interrupteur coupé ; une carte relue n'est pas touchée.
        non_relue = (etat_c.arret is not None and etat_c.arret.motif == CD.ARRET_ACTE_HUMAIN
                     and etat_c.arret.pas == noms_pas["carte"])
        async with monde.transaction():
            vue_carte = await CARTE.etablir_au_dossier(
                depot_carte, comptes=comptes_f, connaissance=monde.connaissance, emetteur=dossier,
                modele=monde.lecteur_carte, le=le, fiche=await _fiche(monde, dossier),
                vue_recueil=await R.vue_travaux(monde.recueil, dossier),
                vue_lecture=await K.vue_lecture(monde.connaissance, recueil_depot=monde.recueil, emetteur=dossier),
                releve_permis=(not pause and noms_pas["filtres"] in etat_c.faits
                               and (noms_pas["carte"] not in etat_c.faits
                                    or bool(referentiel()["relire_dossier_termine"]))),
                releve_si_perimee=not pause and noms_pas["filtres"] in etat_c.faits and non_relue,
                # lot 5b-2 : vos recherches ciblées (« il manque X ») se lancent et relèvent la carte, même validée
                recherches_permises=not pause and noms_pas["filtres"] in etat_c.faits,
                recueil_depot=monde.recueil,
                echecs=dict(etat_c.echecs).get(noms_pas["carte"], 0))
        if vue_carte.erreur:
            pannes.append(f"carte : {vue_carte.erreur}")
        elif vue_carte.sans_modele:
            pannes.append(vue_carte.attente)
    except Exception as exc:  # noqa: BLE001
        pannes.append(f"carte : {type(exc).__name__}: {exc}")

    # 3 quinquies. Établir le classeur (M7) : gratuit, même en pause ; seulement une fois la carte lue, relevée et
    # validée par vous (sinon il attend, dit pourquoi) ; refait quand sa clé change (carte retenue, comptes,
    # spécialité, versions), rangé à côté de l'ancien.
    vue_classeur = None
    depot_classeur = monde.classeurs if monde.classeurs is not None else CLASSEUR.DepotMemoire()
    try:
        entrees = await _entrees_du_classeur(monde, dossier)
        async with monde.transaction():
            vue_classeur = await CLASSEUR.etablir_au_dossier(
                depot_classeur, carte_depot=depot_carte, comptes=comptes_f, emetteur=dossier, le=le, **entrees)
        if vue_classeur.erreur:
            pannes.append(f"classeur : {vue_classeur.erreur}")
    except Exception as exc:  # noqa: BLE001
        pannes.append(f"classeur : {type(exc).__name__}: {exc}")

    # 3 sexies. Où en est l'enquête (M8) : lue ici, jamais menée ici — un travail dure plus longtemps qu'un passage.
    vue_enquete = envoi_enquete = None
    if _de_fond(monde, dossier):
        envoi_enquete = M8.envoi_enquete()
        try:
            if vue_classeur is not None:
                vue_enquete = await M8.vue_au_dossier(monde.travaux, monde.pages, vue_classeur, le=le)
        except Exception as exc:  # noqa: BLE001
            pannes.append(f"enquête : {type(exc).__name__}: {exc}")

    # 4. Avancer et ranger, ensemble ou pas du tout.
    avant = apres = None
    try:
        async with monde.transaction():  # ensemble ou pas du tout
            depot = await monde.chef.ouvrir(dossier)
            avant = CD.lire_etat(depot, dossier)
            envoi = R.Envoi()
            envoi_filtres = FILTRES.EnvoiFiltres(dossier, [])
            envoi_carte = CARTE.EnvoiCarte(dossier, [])
            fiche = await _fiche(monde, dossier)
            demandes = rassembler(besoins_des_consommateurs(), dossier)
            pas = parcours(dossier, fiche=fiche, demandes=demandes,
                           vue_recueil=await R.vue_travaux(monde.recueil, dossier),
                           vue_lecture=await K.vue_lecture(monde.connaissance, recueil_depot=monde.recueil,
                                                          emetteur=dossier),
                           envoi=envoi, vue_comptes=vue_comptes, vue_filtres=vue_filtres,
                           envoi_filtres=envoi_filtres, vue_carte=vue_carte, envoi_carte=envoi_carte,
                           vue_classeur=vue_classeur, vue_enquete=vue_enquete, envoi_enquete=envoi_enquete)
            debut = avant
            if vue_filtres is not None and vue_filtres.a_declarer and referentiel()["pas"]["filtres"] in avant.faits:
                # Une lecture refaite sur un pas déjà fait : sa dépense est à déclarer, le pas repasse.
                debut = CD.rouvrir(avant, referentiel()["pas"]["filtres"], pas,
                                   motif="lecture des textes refaite : la méthode de lecture ou les documents lus "
                                         "ont changé")
            if (vue_carte is not None and (vue_carte.a_declarer or vue_carte.a_demander)
                    and referentiel()["pas"]["carte"] in debut.faits):
                # Une carte relevée de nouveau sur un pas déjà fait : sa dépense est à déclarer, le pas repasse
                # (et votre relecture, si l'interrupteur la demande, est redemandée).
                debut = CD.rouvrir(debut, referentiel()["pas"]["carte"], pas,
                                   motif=("carte à refaire : de nouveaux documents sont demandés"
                                          if vue_carte.a_demander and not vue_carte.a_declarer else
                                          "carte relevée de nouveau : les documents, les comptes ou la méthode ont "
                                          "changé"))
            if (vue_classeur is not None and vue_classeur.nouveau
                    and referentiel()["pas"]["classeur"] in debut.faits):
                # Un classeur refait sur un pas déjà fait (carte revalidée, comptes changés) : le pas repasse.
                debut = CD.rouvrir(debut, referentiel()["pas"]["classeur"], pas,
                                   motif="classeur refait : la carte retenue, les comptes ou la méthode ont changé")
            if (vue_enquete is not None and (vue_enquete.a_declarer or vue_enquete.plan.restent)
                    and referentiel()["pas"]["enquete"] in debut.faits):
                debut = CD.rouvrir(debut, referentiel()["pas"]["enquete"], pas,
                                   motif="enquête à reprendre : une estimation ne vaut plus, ou un travail s'est ajouté")
            apres = CD.avancer(debut, pas, lecture_humaine=referentiel()["lecture_humaine"])
            depot.ranger(dossier, apres.vers_dict())
            await R.ranger_envoi(monde.recueil, envoi)
            await FILTRES.ranger_envoi(depot_filtres, envoi_filtres)
            await CARTE.ranger_envoi(depot_carte, envoi_carte)
            if envoi_enquete is not None:
                await M8.ranger_envoi(monde.travaux, envoi_enquete)
            await monde.chef.refermer(dossier, depot)
    except Exception as exc:  # noqa: BLE001 — rien n'est rangé ; le passage suivant reprendra
        pannes.append(f"avancement du dossier : {type(exc).__name__}: {exc}")
        apres = None

    nouveaux = () if apres is None or avant is None else tuple(
        f"{l.pas or '—'} : {l.evenement}" + (f" ({l.detail})" if l.detail else "")
        for l in apres.journal[len(avant.journal):])
    a_bouge = bool(collectes or sources or lectures or nouveaux or pannes)
    final = apres if apres is not None else avant
    passage = Passage(
        dossier=dossier, le=le, issue=AVANCE if a_bouge else RIEN_DE_NEUF,
        collectes=tuple(collectes), sources=tuple(sources),
        lectures=tuple({k: l[k] for k in ("empreinte", "statut", "lignes", "raison")} for l in lectures),
        evenements=nouveaux, arret="" if final is None or final.arret is None else final.arret.motif,
        payant_suspendu=suspendu, detail=" ; ".join(pannes))
    if a_bouge:
        await monde.etude.noter_passage(asdict(passage))
    return passage


async def traiter_les_dossiers(monde: Monde, *, le: str, delai_par_dossier_s: float | None = None) -> list[Passage]:
    delai = referentiel()["passage"]["delai_par_dossier_s"] if delai_par_dossier_s is None else delai_par_dossier_s
    rendus = []
    for e in await monde.etude.etudes():
        try:
            rendus.append(await asyncio.wait_for(passer(monde, e["dossier"], le=le), timeout=delai))
        except asyncio.TimeoutError:
            # Arrêté en route : ce qui était en transaction est annulé, le verrou rendu (`passer`) ;
            # le passage suivant reprend. Noté, pour qu'un dossier qui bloque à chaque fois se voie.
            p = Passage(dossier=e["dossier"], le=le, issue=INTERROMPU,
                        detail=f"passage arrêté après {delai:g} s : le dossier reprendra au passage suivant")
            await monde.etude.noter_passage(asdict(p))
            rendus.append(p)
    return rendus


def _de_fond(monde: Monde, dossier: str) -> bool:
    """L'enquête de cette société se mène-t-elle seule ? Pour toutes par le référentiel, ou pour celle-ci par le réglage du service."""
    return monde.travaux is not None and (bool(referentiel()["travail_de_fond"]) or dossier in monde.de_fond)


async def enqueter(monde: Monde, *, le: str, faire: Any) -> list[Mapping[str, Any]]:
    """Voir `contrat.enqueter`."""
    rendus: list[Mapping[str, Any]] = []
    for e in await monde.etude.etudes():
        dossier = e["dossier"]
        if not _de_fond(monde, dossier):
            continue
        etat = await _peek(monde, dossier)
        if etat.arret is not None and etat.arret.motif == CD.ARRET_PAUSE_DEPENSE:
            continue                                    # votre pause : rien de payant
        if monde.filtres is not None and await FILTRES.arrete(monde.filtres, dossier) is not None:
            continue
        vue = await classeur_du_dossier(monde, dossier)
        if vue.rangee is None or not vue.a_jour or vue.rangee.classeur.etat == CLASSEUR.PAS_DE_BASE:
            continue
        t = await M8.travailler(monde.travaux, monde.pages, vue, await faire(dossier), le=le)
        if t is not None:
            rendus.append(t)
    return rendus


# ── Les gestes ────────────────────────────────────────────────────────────────────────────────

async def mettre_a_l_etude(monde: Monde, dossier: str, *, par: str, motif: str, le: str) -> Etude:
    if not par.strip() or not motif.strip():
        raise GesteRefuse("une mise à l'étude dit qui la décide et pourquoi")
    if await _fiche(monde, dossier) is None:
        raise GesteRefuse(f"aucune fiche n'existe pour « {dossier} » : établissez-la avant de mettre la "
                          "société à l'étude")
    etude = Etude(dossier=dossier, mise_le=le, par=par.strip(), motif=motif.strip())
    if not await monde.etude.ajouter_etude(asdict(etude)):   # déjà à l'étude : l'étude d'origine
        return Etude(**(await monde.etude.etude(dossier)))
    return etude


async def geste(monde: Monde, dossier: str, quoi: str, *, le: str, cle: str = "",
                pas: str | None = None) -> str:
    """Un geste qui lève un arrêt du dossier : appliqué à l'état rangé et rangé à son tour (refusé si
    un passage a rangé entre-temps — rien n'est écrasé ; il suffit de refaire le geste)."""
    if await monde.etude.etude(dossier) is None:
        raise GesteRefuse(f"« {dossier} » n'est pas à l'étude")
    async with monde.transaction():
        depot = await monde.chef.ouvrir(dossier)
        etat = CD.lire_etat(depot, dossier)
        try:
            if quoi == "acte":
                etat = CD.enregistrer_acte(etat, cle)
            elif quoi == "pause":
                etat = CD.lever_pause(etat)
            elif quoi == "relance":
                etat = CD.relancer(etat, pas)
            else:
                raise GesteRefuse(f"geste inconnu : {quoi!r}")
        except CD.GesteRefuse as exc:
            raise GesteRefuse(str(exc)) from exc
        depot.ranger(dossier, etat.vers_dict())
        await monde.chef.refermer(dossier, depot)
    return CD.afficher(etat)


async def valider_carte(monde: Monde, dossier: str, *, carte: str, auteur: str, motif: str, le: str,
                        debats: Any, axes: Any = (), gestes: Any = (), abandons: Any = (),
                        abandons_axes: Any = (), abandons_debats: Any = ()) -> CARTE.Validation:
    """Votre validation de la carte et des débats (rangée chez la carte) et, si le dossier attend votre relecture
    de la carte, l'acte enregistré : dans UNE transaction, ensemble ou pas du tout."""
    if await monde.etude.etude(dossier) is None:
        raise GesteRefuse(f"« {dossier} » n'est pas à l'étude")
    if monde.cartes is None:
        raise GesteRefuse("aucun rangement de la carte n'est donné : rien à valider")
    cle = f"lecture:{referentiel()['pas']['carte']}"
    async with monde.transaction():
        depot = await monde.chef.ouvrir(dossier)
        etat = CD.lire_etat(depot, dossier)
        try:
            v = await CARTE.valider(monde.cartes, dossier, carte=carte, auteur=auteur, motif=motif, le=le,
                                    debats=debats, axes=axes, gestes=gestes, abandons=abandons,
                                    abandons_axes=abandons_axes, abandons_debats=abandons_debats)
        except CARTE.ValidationRefusee as exc:
            raise GesteRefuse(str(exc)) from exc
        attendu = etat.arret is not None and any(a.cle == cle for a in etat.arret.attentes)
        if attendu:
            etat = CD.enregistrer_acte(etat, cle)   # votre relecture de la carte : l'acte attendu
            depot.ranger(dossier, etat.vers_dict())
            await monde.chef.refermer(dossier, depot)
    return v


# ── La lecture ───────────────────────────────────────────────────────────────────────────────

def _passage(p: Mapping[str, Any]) -> Passage:
    return Passage(**{**p, **{k: tuple(p[k]) for k in ("collectes", "sources", "lectures", "evenements")}})


async def lire_etudes(monde: Monde) -> list[EtudeLue]:
    rendus = []
    for e in await monde.etude.etudes():
        passages = await monde.etude.passages(e["dossier"])
        etat = await _peek(monde, e["dossier"])
        rendus.append(EtudeLue(etude=Etude(**e), dernier_passage=_passage(passages[-1]) if passages else None,
                               dossier_en_clair=CD.afficher(etat)))
    return rendus


# ── L'écran ──────────────────────────────────────────────────────────────────────────────────

def libelle_acte(cle: str, acte: str) -> str:
    """L'acte en mots de gérant (référentiel) ; une clé absente garde le libellé du chef de dossier."""
    return referentiel()["libelles_actes"].get(cle) or acte


async def vue_ecran(monde: Monde, dossier: str) -> dict[str, Any]:
    etude = await monde.etude.etude(dossier)
    etat = await _peek(monde, dossier)
    d = etat.vers_dict()
    if d["arret"] is not None:
        a = d["arret"]
        a["libelle"] = libelle_acte(a["cle"], a["acte"]) if a["acte"] else ""
        for x in a["attentes"]:
            x["libelle"] = libelle_acte(x["cle"], x["acte"]) if x["acte"] else ""
    passages = list(await monde.etude.passages(dossier)) if etude is not None else []
    arret_gerant = None if monde.filtres is None else await FILTRES.arrete(monde.filtres, dossier)
    en_clair = CD.afficher(etat) if etude is not None else f"Dossier {dossier} — pas à l'étude"
    if etude is not None and arret_gerant is not None:
        en_clair = (f"Dossier {dossier} — arrêté par {arret_gerant.auteur} le {arret_gerant.le} : "
                    f"{arret_gerant.motif}\n{en_clair}")
    return {
        "version_contrat": VERSION_CONTRAT,
        "dossier": dossier,
        "etude": etude,
        "passages": list(reversed(passages))[:int(referentiel()["passages_a_l_ecran"])],
        "etat": d,
        # Sans étude, le dossier n'avance jamais : « en cours » serait faux. Arrêté par vous, il ne passe plus.
        "en_clair": en_clair,
        "arrete_par_le_gerant": None if arret_gerant is None else asdict(arret_gerant),
        "intervalle_min": int(referentiel()["passage"]["intervalle_min"]),
        "lecture_humaine": dict(referentiel()["lecture_humaine"]),
    }
