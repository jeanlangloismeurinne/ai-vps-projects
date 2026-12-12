"""La carte dans le dossier (M6, lot 3) : relevée une fois le tri des filtres fait, relue par le relecteur
indépendant dans la même étape, rangée avec sa dépense, déclarée une fois au chef de dossier.

*Ce que ferait un vrai fonds* : l'analyste dresse la carte quand le gérant a vu la fiche de tri ; le directeur de
la recherche la relit ; on ne la refait que si de nouveaux documents ou de nouveaux comptes arrivent, ou si la
méthode change ; elle est remise au gérant, qui la valide avec les débats de la thèse.

Aucun réseau ici : le modèle est reçu (`Modele`), jamais construit.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import (
    ECHEC, ECHECS_AVANT_ARRET, EN_COURS, FAIT, INDISPONIBLE, Depense, Pas, Resultat,
)
from app.modules.connaissance import contrat as K

from . import contrat as C
from . import rangement
from . import serialisation as S

_SECTIONS_SANS_EFFET = ("dossier",)   # ce qui ne change pas une carte relevée (la validation, pas le relevé)


async def cle_de_releve(connaissance: Any, emetteur: str, comptes: Any,
                        ref: Mapping[str, Any] | None = None) -> str:
    """Ce qui dit si une carte est à relever de nouveau : les documents lus par M3 pour l'émetteur, les segments
    publiés lus dans les comptes de M4 (seule chose que la carte en lit), et la méthode (référentiel, hors notes et
    hors la section de la validation)."""
    r = ref if ref is not None else C.referentiel()
    documents = sorted(f"{e}:{l}" for e, l in await K.lectures_lues(connaissance, emetteur))
    methode = {k: v for k, v in r.items() if not k.startswith("_") and k not in _SECTIONS_SANS_EFFET}
    texte = json.dumps({"documents": documents, "segments": S.vers_dict(C.segments_publies(comptes)),
                        "methode": methode}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


class _ModeleAbsent(Exception):
    pass


class _SansModele:
    """Tient la place du modèle quand le passage n'en a pas reçu : sans passage dans les documents, rien n'est
    appelé et la carte (vide, dite) vaut ; sinon elle attend un passage qui a un modèle."""
    appele = False

    async def completer(self, **_: Any):
        self.appele = True
        raise _ModeleAbsent("aucun modèle donné à ce passage pour relever la carte")


async def etablir_au_dossier(depot: Any, *, comptes: Any, connaissance: Any, emetteur: str, modele: Any, le: str,
                             releve_permis: bool, echecs: int) -> C.VueCarte:
    try:
        rangees = await rangement.rangees(depot, emetteur)
        declarees = await depot.declarees(emetteur)

        def vue(**k: Any) -> C.VueCarte:
            return C.VueCarte(emetteur, a_declarer=tuple((x.rang, x.depense()) for x in rangees
                                                         if x.rang not in declarees), **k)

        if comptes is None:
            return vue(attente="comptes pas encore établis par M4")
        cle = await cle_de_releve(connaissance, emetteur, comptes)
        courantes = [x for x in rangees if x.cle == cle]
        courante = courantes[-1] if courantes else None
        attente, sans_modele = "", False
        # Après un échec, la carte se relève tant que le pas n'a pas échoué deux fois (le chef arrête alors le
        # dossier ; votre relance remet le compteur à zéro).
        a_relever = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)
        if a_relever and not releve_permis:
            attente = "" if courante is not None else "relevé de la carte non permis à ce passage"
        elif a_relever:
            lecteur = modele if modele is not None else _SansModele()
            carte = await C.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=lecteur, le=le)
            if isinstance(lecteur, _SansModele) and lecteur.appele:
                attente, sans_modele = "carte : aucun modèle donné à ce passage", True
            else:
                relecture = None
                if carte.statut_lecture == C.LUE:   # le relecteur ne voit que la carte et ses pièces (G8)
                    relecture = await C.relire(carte, modele=lecteur)
                courante = await rangement.ranger(depot, carte, relecture, cle=cle)
                rangees.append(courante)
        en_vigueur = courante or (rangees[-1] if rangees else None)
        return vue(rangee=en_vigueur, a_jour=courante is not None and not courante.en_echec(),
                   attente=attente, sans_modele=sans_modele,
                   echec="" if courante is None else " ; ".join(courante.en_echec()))
    except Exception as exc:  # noqa: BLE001 — une panne se nomme dans le pas, elle ne reste pas muette
        return C.VueCarte(emetteur, erreur=f"{type(exc).__name__}: {exc}")


def _somme(depenses: Sequence[Depense]) -> Depense:
    return Depense(modeles_usd=sum(d.modeles_usd for d in depenses), web_usd=sum(d.web_usd for d in depenses))


def bilan(r: C.CarteRangee) -> tuple[str, list[str]]:
    """Ce que le pas dit de la carte, et ce qui reste (une liste non couverte, une ligne non classée, rien lu)."""
    c = r.carte
    if c.statut_lecture == C.SANS_PASSAGE:
        return "carte : rien à relever", [c.raison]
    par = {t: sum(1 for e in c.elements if e.traitement == t) for t in C.TRAITEMENTS}
    texte = (f"carte : {len(c.elements)} ligne(s) ({par[C.LIGNE_PROPRE]} propre(s), {par[C.RATTACHEE]} rattachée(s), "
             f"{par[C.HORS_MODELE]} hors modèle), {len(c.debats)} débat(s) proposé(s)")
    if r.relecture is not None:
        texte += f" ; relecteur : {len(r.relecture.remarques)} remarque(s)"
    restes = [f"élément de liste non couvert : {e.nom}" for e in c.non_couverts()]
    restes += [f"ligne non classée : {e.nom}" + (f" × {e.marche}" if e.marche else "") for e in c.non_classes()]
    return texte, restes


def pas_carte(nom: str, vue: C.VueCarte | None, envoi: C.EnvoiCarte, *, apres: tuple[str, ...] = ()) -> Pas:

    def avancer(suivi_: bool) -> Resultat:
        if vue is None:
            return Resultat(EN_COURS, motif="carte à établir au passage suivant")
        # La dépense que le chef ne connaît pas encore : déclarée quelle que soit l'issue, une seule fois même si
        # l'automate rejoue le pas dans le passage.
        nouvelles = [(r, d) for r, d in vue.a_declarer if r not in envoi.declarees]
        envoi.declarees.extend(r for r, _ in nouvelles)
        depense = _somme([d for _, d in nouvelles])
        if vue.erreur:
            return Resultat(ECHEC, depense=depense, motif=f"carte non établie : {vue.erreur}")
        if vue.echec:
            if envoi.echec_signale:   # rejoué dans le même passage : la carte ne se relève pas ici
                return Resultat(EN_COURS, depense=depense, motif="carte à relever au passage suivant")
            envoi.echec_signale = True
            return Resultat(ECHEC, depense=depense, motif=f"carte en échec : {vue.echec}")
        if vue.attente or vue.rangee is None or not vue.a_jour:
            return Resultat(EN_COURS, depense=depense, nouveau=suivi_ and depense.total_usd > 0,
                            motif=vue.attente or "carte à relever")
        texte, restes = bilan(vue.rangee)
        if restes:
            return Resultat(INDISPONIBLE, depense=depense, motif=f"{texte} ; reste : " + " ; ".join(restes))
        return Resultat(FAIT, depense=depense, motif=texte)

    return Pas(nom=nom, module=C.NOM_DU_MODULE, apres=tuple(apres),
               executer=lambda ctx: avancer(False), suivre=lambda ctx: avancer(True))
