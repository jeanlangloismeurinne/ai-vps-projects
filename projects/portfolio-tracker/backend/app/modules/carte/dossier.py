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
    ACTE_HUMAIN, ECHEC, ECHECS_AVANT_ARRET, EN_COURS, FAIT, INDISPONIBLE, Depense, Pas, Resultat,
)
from app.modules.comptes import contrat as m4
from app.modules.connaissance import contrat as K
from app.modules.recueil import contrat as R

from . import contrat as C
from . import rangement
from . import serialisation as S

# Ce qui ne change pas une carte relevée : la validation et les demandes (ce qu'elles rapportent change la carte par
# les documents lus, pas par elles), l'écran (lot 3c : un réglage d'affichage ne fait pas repayer une lecture) et le
# numéro de version (le contenu de la méthode est dans la clé ; un numéro seul ne relit rien).
_SECTIONS_SANS_EFFET = ("dossier", "ecran", "version")
DEPUIS_LA_CLOTURE = "cloture"


def _demandes_du_referentiel(ref: Mapping[str, Any] | None = None) -> list[Mapping[str, Any]]:
    r = ref if ref is not None else C.referentiel()
    genres = R.genres()
    rendues = r["dossier"].get("demandes", [])
    for x in rendues:
        g = genres.get(x.get("genre"))
        if g is None:
            raise C.ReferentielInvalide(f"demande de la carte : genre inconnu de la collecte {x.get('genre')!r}")
        if x.get("depuis") not in ("", DEPUIS_LA_CLOTURE):
            raise C.ReferentielInvalide(f"demande de la carte : « depuis » vaut \"\" ou « {DEPUIS_LA_CLOTURE} » ({x})")
        if (g["etendue"] == "depuis") != (x["depuis"] == DEPUIS_LA_CLOTURE):
            raise C.ReferentielInvalide(f"demande de la carte : le genre {x['genre']!r} s'étend « {g['etendue']} », "
                                        f"« depuis » ne va pas ({x})")
        if not str(x.get("motif", "")).strip():
            raise C.ReferentielInvalide(f"demande de la carte : motif absent ({x})")
    if len({x["genre"] for x in rendues}) != len(rendues):
        raise C.ReferentielInvalide("demande de la carte : un genre demandé deux fois")
    return list(rendues)


def demandes_du_dossier(comptes: Any, ref: Mapping[str, Any] | None = None) -> tuple[C.DemandeDeLaCarte, ...]:
    cloture = m4.cloture(comptes)
    rendues = []
    for x in _demandes_du_referentiel(ref):
        if x["depuis"] == DEPUIS_LA_CLOTURE and not cloture:
            continue          # sans clôture connue, rien à demander « depuis » : la carte se relève sans
        rendues.append(C.DemandeDeLaCarte(genre=x["genre"], depuis=cloture if x["depuis"] else "", motif=x["motif"]))
    return tuple(rendues)


def _collecte(emetteur: str, demandes: Sequence[C.DemandeDeLaCarte]) -> list[R.Demande]:
    return [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis) for d in demandes]


async def cle_de_releve(connaissance: Any, emetteur: str, comptes: Any,
                        ref: Mapping[str, Any] | None = None, *, fiche: Any = None) -> str:
    """Ce qui dit si une carte est à relever de nouveau : les documents lus par M3 pour l'émetteur, ceux dont la
    source n'est pas admise par la fiche (une source admise après coup fait relever la carte), les segments publiés
    lus dans les comptes de M4 (seule chose que la carte en lit), et la méthode (référentiel, hors notes et hors
    les sections sans effet sur la lecture — sauf les genres que la carte lit en entier, tirés de ses demandes)."""
    from . import coeur
    r = ref if ref is not None else C.referentiel()
    documents = sorted(f"{e}:{l}" for e, l in await K.lectures_lues(connaissance, emetteur))
    ecartes = (None if fiche is None else
               sorted(e for e, _, _ in await K.documents_non_admis(connaissance, emetteur=emetteur, fiche=fiche)))
    methode = {k: v for k, v in r.items() if not k.startswith("_") and k not in _SECTIONS_SANS_EFFET}
    methode["genres_entiers"] = list(coeur.genres_entiers(r))
    texte = json.dumps({"documents": documents, "ecartes": ecartes,
                        "segments": S.vers_dict(C.segments_publies(comptes)),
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
                             releve_permis: bool, echecs: int, vue_recueil: Any, vue_lecture: Any,
                             fiche: Any = None) -> C.VueCarte:
    try:
        rangees = await rangement.rangees(depot, emetteur)
        declarees = await depot.declarees(emetteur)

        demandes: tuple[C.DemandeDeLaCarte, ...] = ()

        def vue(**k: Any) -> C.VueCarte:
            return C.VueCarte(emetteur, a_declarer=tuple((x.rang, x.depense()) for x in rangees
                                                         if x.rang not in declarees), demandes=demandes, **k)

        if comptes is None:
            return vue(attente="comptes pas encore établis par M4")
        demandes = demandes_du_dossier(comptes)
        # Les demandes réglées (rendues ou indisponibles) et chaque document collecté mis en lecture : sinon la carte
        # serait relevée sans eux, puis relevée et payée de nouveau à leur arrivée (sa clé change).
        suivi = R.suivre_demandes(_collecte(emetteur, demandes), vue_recueil, R.Envoi(), relancer_echouees=False)
        a_lire = set(vue_lecture.documents) - set(vue_lecture.lus)
        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees and not a_lire
        cle = await cle_de_releve(connaissance, emetteur, comptes, fiche=fiche)
        courantes = [x for x in rangees if x.cle == cle]
        courante = courantes[-1] if courantes else None
        attente, sans_modele = "", False
        # Après un échec, la carte se relève tant que le pas n'a pas échoué deux fois (le chef arrête alors le
        # dossier ; votre relance remet le compteur à zéro).
        a_relever = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)
        if a_relever and not releve_permis:
            attente = "" if courante is not None else "relevé de la carte non permis à ce passage"
        elif a_relever and not pret:
            attente = ("carte relevée après l'arrivée des documents demandés" if suivi.lancees or suivi.attendues
                       else "carte relevée après la relance de la collecte en échec" if suivi.echouees
                       else f"carte relevée après la mise en lecture de {len(a_lire)} document(s)")
        elif a_relever:
            lecteur = modele if modele is not None else _SansModele()
            carte = await C.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=lecteur, le=le,
                                    fiche=fiche)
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


def _dit(d: C.DemandeDeLaCarte) -> str:
    return f"« {d.genre} » depuis le {d.depuis}" if d.depuis else f"« {d.genre} »"


def pas_carte(nom: str, vue: C.VueCarte | None, envoi: C.EnvoiCarte, *, apres: tuple[str, ...] = (),
              vue_recueil: Any = None, envoi_recueil: Any = None) -> Pas:

    def avancer(relancer: bool, suivi_: bool) -> Resultat:
        if vue is None:
            return Resultat(EN_COURS, motif="carte à établir au passage suivant")
        # La dépense que le chef ne connaît pas encore : déclarée quelle que soit l'issue, une seule fois même si
        # l'automate rejoue le pas dans le passage.
        nouvelles = [(r, d) for r, d in vue.a_declarer if r not in envoi.declarees]
        envoi.declarees.extend(r for r, _ in nouvelles)
        lecture = _somme([d for _, d in nouvelles])
        if vue.erreur:
            return Resultat(ECHEC, depense=lecture, motif=f"carte non établie : {vue.erreur}")
        # Les documents que la carte demande à la collecte (lot 3b) : lancés par ce pas, suivis à chaque passage ;
        # leur dépense (le web) est déclarée par le même détenteur que celle de la collecte (`suivre_demandes`).
        indisponibles: tuple = ()
        if vue.demandes:
            if vue_recueil is None or envoi_recueil is None:
                return Resultat(ECHEC, depense=lecture, motif="carte : demandes à la collecte sans suivi de la collecte")
            motifs = {(d.genre, d.depuis): d.motif for d in vue.demandes}
            try:
                s = R.suivre_demandes(_collecte(vue.emetteur, vue.demandes), vue_recueil, envoi_recueil,
                                      relancer_echouees=relancer)
            except R.DemandeRefusee as exc:
                return Resultat(ECHEC, depense=lecture, motif=f"demande refusée par la collecte : {exc}")
            depense = Depense(modeles_usd=lecture.modeles_usd + s.depense.modeles_usd,
                              web_usd=lecture.web_usd + s.depense.web_usd)
            if s.lancees:
                return Resultat(EN_COURS, depense=depense, nouveau=suivi_,
                                motif="demandé au fil du dossier : " + " ; ".join(
                                    f"{_dit(d)} — {motifs[(d.genre, d.depuis)]}" for d in s.lancees))
            if s.echouees:
                d, pourquoi = s.echouees[0]
                return Resultat(ECHEC, depense=depense, motif=f"collecte de {_dit(d)} en échec : {pourquoi}")
            if s.attendues:
                return Resultat(EN_COURS, depense=depense,
                                motif=f"carte : {len(vue.demandes) - len(s.attendues)}/{len(vue.demandes)} demandes répondues")
            if s.actes:
                return Resultat(ACTE_HUMAIN, depense=depense, acte=s.actes[0],
                                motif="la collecte demandée par la carte attend votre acte")
            indisponibles = s.indisponibles
        else:
            depense = lecture
        if vue.echec:
            if envoi.echec_signale:   # rejoué dans le même passage : la carte ne se relève pas ici
                return Resultat(EN_COURS, depense=depense, motif="carte à relever au passage suivant")
            envoi.echec_signale = True
            return Resultat(ECHEC, depense=depense, motif=f"carte en échec : {vue.echec}")
        if vue.attente or vue.rangee is None or not vue.a_jour:
            return Resultat(EN_COURS, depense=depense, nouveau=suivi_ and depense.total_usd > 0,
                            motif=vue.attente or "carte à relever")
        texte, restes = bilan(vue.rangee)
        restes += [f"{_dit(d)} : rien n'a répondu ({pourquoi})" for d, pourquoi in indisponibles]
        if restes:
            return Resultat(INDISPONIBLE, depense=depense, motif=f"{texte} ; reste : " + " ; ".join(restes))
        return Resultat(FAIT, depense=depense, motif=texte)

    return Pas(nom=nom, module=C.NOM_DU_MODULE, apres=tuple(apres),
               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))
