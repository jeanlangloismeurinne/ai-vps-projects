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
_SECTIONS_SANS_EFFET = ("dossier", "ecran", "chat", "version")   # chat : lot 5b-1
DEPUIS_LA_CLOTURE = "cloture"
LECTURES = ("entier", "lignes_longues")   # comment un document demandé est montré au modèle (lot 4)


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
        if x.get("lecture") not in LECTURES:
            raise C.ReferentielInvalide(f"demande de la carte : « lecture » vaut l'un de {LECTURES} ({x})")
        if x.get("par_metier") and not g.get("sujet"):
            raise C.ReferentielInvalide(f"demande de la carte : le genre {x['genre']!r} ne se cherche pas sur un "
                                        f"sujet, il ne se demande pas par métier ({x})")
    if len({x["genre"] for x in rendues}) != len(rendues):
        raise C.ReferentielInvalide("demande de la carte : un genre demandé deux fois")
    d = r["dossier"]
    if rendues and (not isinstance(d.get("axes_des_metiers"), list) or int(d.get("metiers_max", 0)) < 1
                    or int(d.get("manques_max", -1)) < 0):
        raise C.ReferentielInvalide("dossier : axes_des_metiers (liste), metiers_max (au moins 1), manques_max")
    # Un seul genre demandé par métier : seul un genre « sujet » l'admet, et un genre ne se demande qu'une fois.
    return list(rendues)


def mots_max() -> int | None:
    """Le plafond de mots d'un sujet pour le genre que la carte demande (contrat de M2 1.3.0 : propre au genre ;
    None : sans plafond, ou aucun genre demandé sur un sujet)."""
    g = genre_cible()
    return R.sujet_mots_max(g) if g else None


def _sujet_valable(nom: str) -> bool:
    """Un nom qui peut servir de sujet à la collecte (contrat de M2 1.3.0 : avec une lettre, sous le plafond du genre)."""
    mots, plafond = nom.split(), mots_max()
    return bool(mots) and (plafond is None or len(mots) <= plafond) and any(c.isalpha() for c in nom)


def metiers(comptes: Any, ref: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    """Les métiers que la société publie : les membres des axes de `dossier.axes_des_metiers` (pas la géographie),
    noms distincts (forme comparable), au plus `metiers_max`. Moins de deux : la société n'a qu'un métier."""
    from . import coeur
    r = ref if ref is not None else C.referentiel()
    axes = set(r["dossier"].get("axes_des_metiers") or ())
    vus, rendus = set(), []
    for s in C.segments_publies(comptes):
        f = coeur.forme(s.nom)
        if s.axe in axes and f and f not in vus and _sujet_valable(s.nom):
            vus.add(f)
            rendus.append(s.nom)
    return tuple(rendus[: int(r["dossier"]["metiers_max"])]) if len(rendus) >= 2 else ()


def demandes_du_dossier(comptes: Any, ref: Mapping[str, Any] | None = None) -> tuple[C.DemandeDeLaCarte, ...]:
    """Ce que la carte demande avant son relevé : chaque demande du référentiel ; celle « par métier » devient une
    demande CIBLÉE par métier publié (« les produits du métier X »), ou reste générique si la société n'a qu'un
    métier."""
    cloture = m4.cloture(comptes)
    rendues = []
    for x in _demandes_du_referentiel(ref):
        if x["depuis"] == DEPUIS_LA_CLOTURE and not cloture:
            continue          # sans clôture connue, rien à demander « depuis » : la carte se relève sans
        depuis = cloture if x["depuis"] else ""
        sujets = metiers(comptes, ref) if x.get("par_metier") else ()
        if sujets:
            rendues += [C.DemandeDeLaCarte(genre=x["genre"], depuis=depuis, sujet=m,
                                           motif=f"les produits ou programmes du métier publié « {m} »") for m in sujets]
        else:
            rendues.append(C.DemandeDeLaCarte(genre=x["genre"], depuis=depuis, motif=x["motif"]))
    return tuple(rendues)


def demandes_des_manques(rangees: Sequence[C.CarteRangee], ref: Mapping[str, Any] | None = None
                         ) -> tuple[C.DemandeDeLaCarte, ...]:
    """Après un relevé, ce que la carte n'a pas su couvrir devient une demande ciblée — une fois : les manques se
    lisent sur la PREMIÈRE carte lue sous la méthode en vigueur (pas sur la dernière, sinon chaque relevé en
    rajouterait), au plus `manques_max`, pour le genre demandé par métier."""
    r = ref if ref is not None else C.referentiel()
    cible = next((x for x in _demandes_du_referentiel(r) if x.get("par_metier")), None)
    premiere = next((x for x in rangees if x.carte.statut_lecture == C.LUE
                     and x.carte.version_referentiel == str(r["version"])), None)
    if cible is None or premiere is None:
        return ()
    from . import coeur
    vus, rendus = set(), []
    for e in premiere.carte.non_couverts():
        f = coeur.forme(e.nom)
        if f in vus or not _sujet_valable(e.nom):
            continue
        vus.add(f)
        rendus.append(C.DemandeDeLaCarte(genre=cible["genre"], depuis="", sujet=e.nom,
                                         motif=f"« {e.nom} » : publié par la société, non couvert par la carte"))
    return tuple(rendus[: int(r["dossier"]["manques_max"])])


def genre_cible(ref: Mapping[str, Any] | None = None) -> str:
    """Le genre que la carte demande sur un sujet (la demande « par métier » du référentiel), ou "" s'il n'y en a pas."""
    r = ref if ref is not None else C.referentiel()
    return next((str(x["genre"]) for x in _demandes_du_referentiel(r) if x.get("par_metier")), "")


def demandes_des_recherches(recherches: Sequence[Mapping[str, Any]], ref: Mapping[str, Any] | None = None
                            ) -> tuple[C.DemandeDeLaCarte, ...]:
    """Lot 5b-2 : chaque recherche ciblée que vous avez demandée (« il manque X ») devient une demande de la carte à
    la collecte — toujours la même (même clé), donc collectée une seule fois par M2."""
    return tuple(C.DemandeDeLaCarte(genre=str(x["genre"]), depuis="", sujet=str(x["sujet"]),
                                    motif=f"« {x['sujet']} » : demandé par vous depuis le chat de la relecture")
                 for x in recherches)


def toutes_les_demandes(comptes: Any, rangees: Sequence[C.CarteRangee], ref: Mapping[str, Any] | None = None,
                        recherches: Sequence[Mapping[str, Any]] = ()) -> tuple[C.DemandeDeLaCarte, ...]:
    """Ce que la carte demande à la collecte : avant son relevé (`demandes_du_dossier`), puis ses manques, puis les
    recherches ciblées que vous avez demandées (lot 5b-2)."""
    demandes = demandes_du_dossier(comptes, ref)
    deja = {(x.genre, x.depuis, x.sujet) for x in demandes}
    for d in demandes_des_manques(rangees, ref) + demandes_des_recherches(recherches, ref):
        if (d.genre, d.depuis, d.sujet) not in deja:
            deja.add((d.genre, d.depuis, d.sujet))
            demandes += (d,)
    return demandes


async def documents_des_demandes(recueil_depot: Any, emetteur: str, demandes: Sequence[C.DemandeDeLaCarte]
                                 ) -> frozenset[str]:
    cles = {d.cle for d in _collecte(emetteur, demandes)}
    recueil = await R.lire_recueil(recueil_depot, emetteur)
    return frozenset(doc.empreinte for rep in recueil.reponses if rep.demande.cle in cles for doc in rep.documents)


def _collecte(emetteur: str, demandes: Sequence[C.DemandeDeLaCarte]) -> list[R.Demande]:
    return [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis, sujet=d.sujet) for d in demandes]


async def cle_de_releve(connaissance: Any, emetteur: str, comptes: Any,
                        ref: Mapping[str, Any] | None = None, *, fiche: Any = None,
                        courrier: frozenset[str] = frozenset()) -> str:
    """Ce qui dit si une carte est à relever de nouveau : les documents lus par M3 pour l'émetteur, ceux dont la
    source n'est pas admise par la fiche (une source admise après coup fait relever la carte), les segments publiés
    lus dans les comptes de M4 (seule chose que la carte en lit), et la méthode (référentiel, hors notes et hors
    les sections sans effet sur la lecture — sauf les genres que la carte lit en entier, tirés de ses demandes).
    `courrier` (M4 rouvert, lot C) : les documents arrivés par le relevé du courrier, HORS de la clé — un rapport
    périodique met les chiffres à jour, il ne redessine pas les métiers ; la structure ne change que si les segments
    publiés changent, ce que la clé lit déjà. L'écran les nomme (`documents_non_lus`)."""
    from . import coeur
    r = ref if ref is not None else C.referentiel()
    documents = sorted(f"{e}:{l}" for e, l in await K.lectures_lues(connaissance, emetteur) if e not in courrier)
    ecartes = (None if fiche is None else
               sorted(e for e, _, _ in await K.documents_non_admis(connaissance, emetteur=emetteur, fiche=fiche)
                      if e not in courrier))
    methode = {k: v for k, v in r.items() if not k.startswith("_") and k not in _SECTIONS_SANS_EFFET}
    methode["genres_entiers"] = coeur.genres_entiers(r)
    texte = json.dumps({"documents": documents, "ecartes": ecartes,
                        "segments": S.vers_dict(C.segments_publies(comptes)),
                        "methode": methode}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def documents_demandes_a_lire(releves: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    """Lot C bis : les documents du courrier que vos demandes de relevé nomment (ils entrent dans la clé)."""
    return frozenset(str(e) for x in releves for e in x.get("documents") or ())


async def documents_non_lus(recueil_depot: Any, emetteur: str, depuis: str,
                            demandes: frozenset[str] = frozenset()) -> list[dict[str, str]]:
    """Les documents arrivés par le relevé du courrier APRÈS la carte `depuis` (sa date de relevé) : ce que la carte
    retenue n'a pas lu, nommé à l'écran (genre, dépôt, dates). Sans dépôt de la collecte : rien. `demandes` (lot C
    bis) : les documents que vous avez déjà demandé de lire, hors de la liste (l'écran dit le sort de la demande)."""
    if recueil_depot is None:
        return []
    return sorted(({"empreinte": e, **m} for e, m in (await R.documents_du_courrier(recueil_depot, emetteur)).items()
                   if m["collecte_le"] >= depuis[:10]   # le même jour : nommé (dire de trop plutôt que taire)
                   and e not in demandes),
                  key=lambda m: (m["publie_le"], m["identifiant"], m["genre"], m["empreinte"]))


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
                             fiche: Any = None, releve_si_perimee: bool = False,
                             recueil_depot: Any = None, recherches_permises: bool = False) -> C.VueCarte:
    try:
        rangees = await rangement.rangees(depot, emetteur)
        declarees = await depot.declarees(emetteur)
        recherches = list(await depot.recherches(emetteur))   # lot 5b-2 : « il manque X », demandées par vous

        demandes: tuple[C.DemandeDeLaCarte, ...] = ()

        def vue(**k: Any) -> C.VueCarte:
            return C.VueCarte(emetteur, a_declarer=tuple((x.rang, x.depense()) for x in rangees
                                                         if x.rang not in declarees), demandes=demandes, **k)

        if comptes is None:
            return vue(attente="comptes pas encore établis par M4")
        demandes = toutes_les_demandes(comptes, rangees, recherches=recherches)
        # Les demandes réglées (rendues ou indisponibles) et chaque document collecté mis en lecture : sinon la carte
        # serait relevée sans eux, puis relevée et payée de nouveau à leur arrivée (sa clé change).
        suivi = R.suivre_demandes(_collecte(emetteur, demandes), vue_recueil, R.Envoi(), relancer_echouees=False)
        a_lire = set(vue_lecture.documents) - set(vue_lecture.lus)
        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees and not a_lire
        # Lot C bis : les documents du courrier que vous avez demandé de lire entrent dans la clé ; les autres (dont
        # ceux arrivés APRÈS votre demande) en restent dehors.
        releves = list(await depot.releves(emetteur))
        courrier = (frozenset() if recueil_depot is None
                    else frozenset(await R.documents_du_courrier(recueil_depot, emetteur))
                    - documents_demandes_a_lire(releves))
        cle = await cle_de_releve(connaissance, emetteur, comptes, fiche=fiche, courrier=courrier)
        courantes = [x for x in rangees if x.cle == cle]
        courante = courantes[-1] if courantes else None
        attente, sans_modele, a_demander = "", False, False
        # Après un échec, la carte se relève tant que le pas n'a pas échoué deux fois (le chef arrête alors le
        # dossier ; votre relance remet le compteur à zéro).
        a_relever = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)
        # Une carte périmée (sa clé a changé) que vous n'avez pas encore relue se refait — jamais un échec réessayé.
        releve_permis = releve_permis or (releve_si_perimee and courante is None and bool(rangees))
        # Lot 5b-2 : une recherche que vous avez demandée, pas encore lancée, rouvre le pas de la carte même validée
        # (hors pause) : seul ce pas lance ses demandes. Le pas rouvert, la carte se relève à l'arrivée des documents
        # par la règle ordinaire (sa clé a changé) — une fois : la carte relevée porte la nouvelle clé.
        a_chercher = ({(d.genre, d.depuis, d.sujet) for d in demandes_des_recherches(recherches)}
                      if recherches_permises else set())
        lancer_recherches = any((d.genre, d.depuis, d.sujet) in a_chercher for d in suivi.lancees)
        # Lot C bis : votre demande de relever la carte avec le courrier, faite sur la carte en vigueur (son rang),
        # la relève une fois, même validée, sous la même permission que vos recherches ; la carte relevée porte un
        # rang plus grand : la demande est servie.
        if (recherches_permises and courante is None and rangees
                and any(int(x["rang_carte"]) == rangees[-1].rang for x in releves)):
            releve_permis = True
        if a_relever and not releve_permis:
            attente = "" if courante is not None else "relevé de la carte non permis à ce passage"
        elif a_relever and not pret:
            a_demander = bool(suivi.lancees)
            attente = ("carte relevée après l'arrivée des documents demandés" if suivi.lancees or suivi.attendues
                       else "carte relevée après la relance de la collecte en échec" if suivi.echouees
                       else f"carte relevée après la mise en lecture de {len(a_lire)} document(s)")
        elif a_relever:
            lecteur = modele if modele is not None else _SansModele()
            # Seules les réponses aux demandes EN COURS sont montrées en entier (sans dépôt de la collecte : toutes).
            montrer = (None if recueil_depot is None
                       else await documents_des_demandes(recueil_depot, emetteur, demandes))
            # Lot C ter : une relève part de la carte validée — ce que vous avez retenu est montré à la lecture.
            carte = await C.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=lecteur, le=le,
                                    fiche=fiche, documents_demandes=montrer,
                                    retenus=await C.retenus_de(depot, emetteur, recueil_depot=recueil_depot))
            if isinstance(lecteur, _SansModele) and lecteur.appele:
                attente, sans_modele = "carte : aucun modèle donné à ce passage", True
            else:
                relecture = None
                if carte.statut_lecture == C.LUE:   # le relecteur ne voit que la carte et ses pièces (G8)
                    relecture = await C.relire(carte, modele=lecteur)
                courante = await rangement.ranger(depot, carte, relecture, cle=cle)
                rangees.append(courante)
                # Les manques de la carte qu'on vient de relever : demandés dans ce même pas (sinon le pas se
                # fermerait sans les avoir lancés).
                demandes = toutes_les_demandes(comptes, rangees, recherches=recherches)   # avec ses manques
        en_vigueur = courante or (rangees[-1] if rangees else None)
        return vue(rangee=en_vigueur, a_jour=courante is not None and not courante.en_echec(),
                   attente=attente, sans_modele=sans_modele, a_demander=a_demander or lancer_recherches,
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
    candidats = [m.nom for m in c.metiers if m.statut == C.CANDIDAT]
    texte = (f"carte : {len(c.metiers)} métier(s)" + (f" dont {len(candidats)} candidat(s) à relire ({', '.join(candidats)})"
                                                     if candidats else "")
             + f", {len(c.lignes())} ligne(s) ; inventaire de {len(c.elements)} élément(s) ({par[C.LIGNE_PROPRE]} en "
             f"ligne propre, {par[C.EN_PLATEFORME]} en plateforme, {par[C.DANS_SON_METIER]} dans leur métier, "
             f"{par[C.FONDU]} fondu(s)), {len(c.debats)} débat(s) proposé(s)")
    if r.relecture is not None:
        texte += f" ; relecteur : {len(r.relecture.remarques)} remarque(s)"
    restes = [f"élément de liste non couvert : {e.nom}" for e in c.non_couverts()]
    restes += [f"élément sans métier : {e.nom}" + (f" × {e.marche}" if e.marche else "") for e in c.non_classes()]
    return texte, restes


def _dit(d: Any) -> str:
    sujet = f" sur « {d.sujet} »" if getattr(d, "sujet", "") else ""
    return (f"« {d.genre} »{sujet} depuis le {d.depuis}" if d.depuis else f"« {d.genre} »{sujet}")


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
            motifs = {(d.genre, d.depuis, d.sujet): d.motif for d in vue.demandes}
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
                                    f"{_dit(d)} — {motifs.get((d.genre, d.depuis, d.sujet), '')}" for d in s.lancees))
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
