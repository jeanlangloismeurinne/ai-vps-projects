"""Les filtres dans le dossier (M5, lot 3) : ce qu'ils demandent à la collecte, la lecture des textes faite une
fois et rangée avec sa dépense, les versions classées, et le pas déclaré au chef de dossier.

*Ce que ferait un vrai fonds* : l'analyste qui fait le tri demande la convocation à l'assemblée et les
communiqués de résultats depuis la clôture ; il lit quand ils sont arrivés, pas avant ; il ne relit pas
ce qu'il a déjà lu ; il remet sa fiche de tri au gérant, qui dit « on continue » ou « on arrête ».

Aucun réseau ici : la collecte se fait par les demandes que l'appelant range avec l'état du dossier
(`Envoi` de M2) ; le modèle qui lit est reçu (`Modele`), jamais construit.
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

from . import contrat as F
from . import rangement

DEPUIS_LA_CLOTURE = "cloture"


def _section(ref: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    r = ref if ref is not None else F.referentiel()
    d = r["dossier"]
    genres = R.genres()
    filtres = {f["id"] for f in r["filtres"]}
    for x in d["demandes"]:
        g = genres.get(x.get("genre"))
        if g is None:
            raise F.ReferentielInvalide(f"demande des filtres : genre inconnu de la collecte {x.get('genre')!r}")
        if x.get("depuis") not in ("", DEPUIS_LA_CLOTURE):
            raise F.ReferentielInvalide(f"demande des filtres : « depuis » vaut \"\" ou « {DEPUIS_LA_CLOTURE} » ({x})")
        if (g["etendue"] == "depuis") != (x["depuis"] == DEPUIS_LA_CLOTURE):
            raise F.ReferentielInvalide(f"demande des filtres : le genre {x['genre']!r} s'étend « {g['etendue']} », "
                                        f"« depuis » ne va pas ({x})")
        if not x.get("filtres") or not set(x["filtres"]) <= filtres or not str(x.get("motif", "")).strip():
            raise F.ReferentielInvalide(f"demande des filtres : filtres nourris ou motif mal formés ({x})")
    if int(d["motif_min"]) < 1:
        raise F.ReferentielInvalide("motif_min d'un geste : au moins 1")
    return d


def demandes_du_dossier(comptes: m4.Comptes, ref: Mapping[str, Any] | None = None) -> tuple[F.DemandeDesFiltres, ...]:
    cloture = m4.cloture(comptes)
    rendues = []
    for x in _section(ref)["demandes"]:
        if x["depuis"] == DEPUIS_LA_CLOTURE and not cloture:
            continue          # sans clôture connue, rien à demander « depuis » : le filtre dira ce qui manque
        rendues.append(F.DemandeDesFiltres(genre=x["genre"], depuis=cloture if x["depuis"] else "",
                                           filtres=tuple(x["filtres"]), motif=x["motif"]))
    return tuple(rendues)


def _demandes_collecte(emetteur: str, demandes: Sequence[F.DemandeDesFiltres]) -> list[R.Demande]:
    return [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis) for d in demandes]


async def cle_de_lecture(connaissance: Any, emetteur: str, ref: Mapping[str, Any] | None = None) -> str:
    """Ce qui dit si une lecture est à refaire : les documents lus par M3 pour l'émetteur et la méthode de
    lecture (la section `lecture` du référentiel : expressions, natures, consigne, modèle, plafonds)."""
    r = ref if ref is not None else F.referentiel()
    documents = sorted(f"{e}:{l}" for e, l in await K.lectures_lues(connaissance, emetteur))
    texte = json.dumps({"documents": documents, "lecture": r["lecture"], "unites": r["unites_de_montant"]},
                       ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


class _ModeleAbsent(Exception):
    pass


class _SansModele:
    """Tient la place du modèle quand le passage n'en a pas reçu : si aucun passage ne parle des sujets,
    rien n'est appelé et la lecture vaut ; sinon elle attend un passage qui a un modèle."""
    appele = False

    async def completer(self, **_: Any):
        self.appele = True
        raise _ModeleAbsent("aucun modèle de lecture donné à ce passage")


def _somme(depenses: Sequence[Depense]) -> Depense:
    return Depense(modeles_usd=sum(d.modeles_usd for d in depenses), web_usd=sum(d.web_usd for d in depenses))


async def etablir_au_dossier(depot: Any, *, comptes: m4.Comptes | None, connaissance: Any, vue_recueil: Any,
                             emetteur: str, specialite: str, modele: Any, le: str, lecture_permise: bool,
                             echecs: int) -> F.VueFiltres:
    try:
        rangees = await rangement.lectures_rangees(depot, emetteur)
        declarees = await depot.declarees(emetteur)
        def vue(**k: Any) -> F.VueFiltres:
            return F.VueFiltres(emetteur, a_declarer=tuple((l.rang, l.lectures.depense) for l in rangees
                                                           if l.rang not in declarees), **k)

        if comptes is None:
            return vue(attente="comptes pas encore établis par M4")
        demandes = demandes_du_dossier(comptes)
        suivi = R.suivre_demandes(_demandes_collecte(emetteur, demandes), vue_recueil, R.Envoi(),
                                  relancer_echouees=False)
        reglees = not suivi.lancees and not suivi.attendues
        cle = await cle_de_lecture(connaissance, emetteur)
        courantes = [l for l in rangees if l.cle == cle]
        courante = courantes[-1] if courantes else None
        attente, sans_modele = "", False
        # Après un échec, la lecture se refait tant que le pas n'a pas échoué deux fois (le chef arrête
        # alors le dossier ; votre relance remet le compteur à zéro). La lecture n'a lieu qu'une fois les
        # demandes du pas réglées : le pas a donc tourné, son compteur d'échecs est à jour.
        a_lire = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)
        if a_lire and not lecture_permise:
            attente = "" if courante is not None else "lecture des textes non permise à ce passage"
        elif a_lire and not reglees:
            attente = "lecture des textes après l'arrivée des pièces demandées"
        elif a_lire:
            lecteur = modele if modele is not None else _SansModele()
            lu = await F.lire_textes(connaissance, emetteur=emetteur, modele=lecteur, le=le)
            if isinstance(lecteur, _SansModele) and lecteur.appele:
                attente, sans_modele = "lecture des textes : aucun modèle de lecture donné à ce passage", True
            else:
                courante = await rangement.ranger_lecture(depot, lu, cle=cle)
                rangees.append(courante)
        # Les filtres sont établis sur la dernière lecture (celle des documents d'aujourd'hui, ou à défaut la
        # précédente : elle reste ce que l'on sait) ; ils se classent s'ils ont changé.
        base = courante or (rangees[-1] if rangees else None)
        filtres = F.etablir_filtres(comptes, specialite=specialite,
                                    lectures=None if base is None else base.lectures)
        version = await rangement.ranger_version(depot, filtres, le=le)
        return vue(version=version, demandes=demandes,
                   lecture_a_jour=courante is not None and not courante.en_echec(),
                   attente=attente, sans_modele=sans_modele,
                   echec_lecture="" if courante is None or not courante.en_echec() else " ; ".join(courante.en_echec()))
    except Exception as exc:  # noqa: BLE001 — une panne se nomme dans le pas, elle ne reste pas muette
        return F.VueFiltres(emetteur, erreur=f"{type(exc).__name__}: {exc}")


def _dit(d: Any) -> str:
    return f"« {d.genre} » depuis le {d.depuis}" if d.depuis else f"« {d.genre} »"


def _bilan(filtres: F.Filtres) -> tuple[str, list[str]]:
    par = {}
    for f in filtres.filtres:
        par.setdefault(f.niveau, []).append(f.libelle)
    morceaux = [f"{len(par[n])} {n.replace('_', ' ')} ({', '.join(par[n])})" for n in F.NIVEAUX if n in par]
    restes = [f"{f.libelle} non examiné : {f.raison}" for f in filtres.filtres if f.niveau == F.NON_EXAMINE]
    return "filtres : " + " ; ".join(morceaux), restes


def pas_filtres(nom: str, emetteur: str, vue: F.VueFiltres | None, vue_recueil: Any, envoi: Any,
                envoi_filtres: F.EnvoiFiltres, *, apres: tuple[str, ...] = ()) -> Pas:

    def avancer(relancer: bool, suivi_: bool) -> Resultat:
        if vue is None:
            return Resultat(EN_COURS, motif="filtres à établir au passage suivant")
        # La dépense de lecture que le chef ne connaît pas encore : déclarée quelle que soit l'issue, une
        # seule fois même si l'automate rejoue le pas dans le passage.
        nouvelles = [(r, d) for r, d in vue.a_declarer if r not in envoi_filtres.declarees]
        envoi_filtres.declarees.extend(r for r, _ in nouvelles)
        lecture = _somme([d for _, d in nouvelles])
        if vue.erreur:
            return Resultat(ECHEC, depense=lecture, motif=f"filtres non établis : {vue.erreur}")
        motifs = {(d.genre, d.depuis): d.motif for d in vue.demandes}
        try:
            s = R.suivre_demandes(_demandes_collecte(emetteur, vue.demandes), vue_recueil, envoi,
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
                            motif=f"filtres : {len(vue.demandes) - len(s.attendues)}/{len(vue.demandes)} demandes répondues")
        if s.actes:
            return Resultat(ACTE_HUMAIN, depense=depense, acte=s.actes[0],
                            motif="la collecte demandée par les filtres attend votre acte")
        if vue.echec_lecture:
            if envoi_filtres.echec_signale:   # rejoué dans le même passage : la même lecture ne se relit pas ici
                return Resultat(EN_COURS, depense=depense,
                                motif="lecture des textes à refaire au passage suivant")
            envoi_filtres.echec_signale = True
            return Resultat(ECHEC, depense=depense, motif=f"lecture des textes en échec : {vue.echec_lecture}")
        if vue.attente or vue.version is None or not vue.lecture_a_jour:
            return Resultat(EN_COURS, depense=depense, nouveau=suivi_ and depense.total_usd > 0,
                            motif=vue.attente or "filtres : lecture des textes à faire")
        bilan, restes = _bilan(vue.version.filtres)
        restes += [f"{_dit(d)} : rien n'a répondu ({pourquoi})" for d, pourquoi in s.indisponibles]
        if restes:
            return Resultat(INDISPONIBLE, depense=depense, motif=f"{bilan} ; reste : " + " ; ".join(restes))
        return Resultat(FAIT, depense=depense, motif=bilan)

    return Pas(nom=nom, module=F.NOM_DU_MODULE, apres=tuple(apres),
               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))
