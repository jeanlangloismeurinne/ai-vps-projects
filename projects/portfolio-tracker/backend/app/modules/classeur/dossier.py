"""Le classeur dans le dossier (M7, lot 2) : établi une fois la carte validée par vous, rangé avec ce qu'il a lu,
refait seulement si l'une de ces entrées change ; son pas du chef de dossier (H11).

*Ce que ferait un vrai fonds* : l'analyste ouvre le classeur quand le directeur de la recherche a validé la carte
(avec ses corrections) ; il ne le refait que si la carte retenue ou les comptes changent. Le classeur ne coûte rien
(aucun modèle) : son pas n'a aucune dépense à déclarer. Quand la carte est refaite ou revalidée, ou que les comptes
changent, le pas se rouvre : ce que le classeur a produit est périmé.

Aucun réseau, aucun modèle ici : la carte et les comptes sont reçus par les contrats de M6 et M4.
"""
from __future__ import annotations

from typing import Any

from app.modules.carte import contrat as m6
from app.modules.chef_de_dossier import contrat as CD
from app.modules.comptes import contrat as m4
from app.modules.recueil import contrat as R

from . import coeur
from . import contrat as C
from . import rangement


async def _entrees(carte_depot: Any, comptes: m4.Comptes | None, emetteur: str, specialite: str,
                   validation_requise: bool, consensus: C.ConsensusLu | None = None
                   ) -> tuple[Any, tuple, str] | C.VueClasseur:
    """Ce que le classeur lit à ce passage — la carte en vigueur, les corrections à rejouer, la clé — ou ce qui
    l'attend (une `VueClasseur` qui le dit).

    Lecture humaine de la carte ALLUMÉE : votre validation de LA carte en vigueur est attendue, et ses corrections
    sont rejouées. COUPÉE (arbitrage du 2026-12-19) : la carte relevée suffit, mais vos corrections de la dernière
    validation sont rejouées quand même, même si elle portait sur une carte plus ancienne — celles qui s'appliquent
    sont gardées, celles qui ne s'appliquent plus sont écartées et nommées en réserve du classeur (signaux), jamais
    abandonnées en silence."""
    if comptes is None:
        return C.VueClasseur(emetteur, attente="comptes pas encore établis par M4")
    rangee = await m6.carte_en_vigueur(carte_depot, emetteur)
    if rangee is None or rangee.carte.statut_lecture != m6.LUE:
        return C.VueClasseur(emetteur, attente="carte pas lue par M6", sans_carte=True)
    validation = await m6.validation_en_vigueur(carte_depot, emetteur)
    if validation_requise:
        if validation is None:
            return C.VueClasseur(emetteur, attente="carte pas encore validée par vous")
        if validation.carte != rangee.empreinte:
            return C.VueClasseur(emetteur, attente="carte refaite depuis votre validation : à valider de nouveau")
    # lot C quater de M6 : sur une carte relevée depuis la validation, leurs lignes retrouvées d'abord
    gestes = await m6.gestes_retenus(carte_depot, emetteur, rangee.carte) if validation is not None else ()
    return rangee, gestes, coeur.cle_a_venir(rangee.carte, gestes, comptes, specialite=specialite, consensus=consensus)


async def etablir_au_dossier(depot: Any, *, carte_depot: Any, comptes: m4.Comptes | None, emetteur: str, le: str,
                             specialite: str = "", validation_requise: bool = True,
                             consensus: C.ConsensusLu | None = None) -> C.VueClasseur:
    """Le classeur d'un émetteur à ce passage. Il attend (dit pourquoi, jamais un classeur « au jugé ») : sans
    comptes de M4 ; sans carte lue ; lecture humaine de la carte allumée, sans votre validation de LA carte en
    vigueur. Sinon : la carte, vos corrections (voir `_entrees`) et les comptes donnent une clé ; déjà rangée, rien
    n'est refait ; sinon il est établi (pur, sans dépense) et rangé. Une panne se nomme (`erreur`)."""
    try:
        e = await _entrees(carte_depot, comptes, emetteur, specialite, validation_requise, consensus)
        if isinstance(e, C.VueClasseur):
            return e
        rangee, gestes, cle = e
        existant = await rangement.de_cle(depot, emetteur, cle)
        if existant is not None:
            return C.VueClasseur(emetteur, rangee=existant, a_jour=True)
        classeur = coeur.etablir(rangee.carte, gestes, comptes, specialite=specialite, consensus=consensus)
        rangee_k = await rangement.ranger(depot, classeur, le=le, carte_rang=rangee.rang,
                                          carte_empreinte=rangee.empreinte, corrections=len(gestes))
        return C.VueClasseur(emetteur, rangee=rangee_k, a_jour=True, nouveau=True)
    except Exception as exc:  # noqa: BLE001 — une panne se nomme dans le pas, elle ne reste pas muette
        return C.VueClasseur(emetteur, erreur=f"{type(exc).__name__}: {exc}")


async def vue_au_dossier(depot: Any, *, carte_depot: Any, comptes: m4.Comptes | None, emetteur: str,
                         specialite: str = "", validation_requise: bool = True,
                         consensus: C.ConsensusLu | None = None) -> C.VueClasseur:
    """Le classeur en vigueur, sans rien écrire (l'écran) : mêmes entrées, même clé ; pas encore rangé, il attend le
    passage suivant."""
    try:
        e = await _entrees(carte_depot, comptes, emetteur, specialite, validation_requise, consensus)
        if isinstance(e, C.VueClasseur):
            return e
        existant = await rangement.de_cle(depot, emetteur, e[2])
        if existant is None:
            return C.VueClasseur(emetteur, attente="classeur à établir au prochain passage de la tâche de fond")
        return C.VueClasseur(emetteur, rangee=existant, a_jour=True)
    except Exception as exc:  # noqa: BLE001
        return C.VueClasseur(emetteur, erreur=f"{type(exc).__name__}: {exc}")


def bilan(r: C.ClasseurRange) -> str:
    k = r.classeur
    revenus = sum(1 for x in k.lignes if x.genre == C.REVENU)
    couts = sum(1 for x in k.lignes if x.genre == C.COUT)
    ecarts = sum(1 for x in k.raccords if x.statut != C.BOUCLE)
    return (f"classeur : {revenus} ligne(s) de revenus et {couts} de coûts, {len(k.colonnes_publiees())} colonne(s) "
            f"publiée(s), {len(k.raccords)} raccord(s) dont {ecarts} avec un reste, {len(k.commande)} hypothèse(s) à "
            f"remplir par M8, {len(k.suivis)} axe(s) de suivi, {r.corrections} correction(s) de la carte rejouée(s)")


def pas_classeur(nom: str, vue: C.VueClasseur | None, *, apres: tuple[str, ...] = ()) -> CD.Pas:
    """Le pas du classeur déclaré au chef de dossier : après la carte (dont la lecture humaine est votre validation),
    dépense nulle. « Fait » quand le classeur est établi ; « indisponible » (le manque nommé) quand les comptes n'ont
    pas de base (SpaceX : aucun compte de résultat) — le dossier continue avec cette réserve."""

    def avancer(ctx: Any) -> CD.Resultat:
        if vue is None:
            return CD.Resultat(CD.EN_COURS, motif="classeur à établir au passage suivant")
        if vue.erreur:
            return CD.Resultat(CD.ECHEC, motif=f"classeur non établi : {vue.erreur}")
        if vue.sans_carte:   # le pas ne s'ouvre qu'une fois celui de la carte fait : elle n'a rien rendu à chiffrer
            return CD.Resultat(CD.INDISPONIBLE, motif=f"classeur : {vue.attente}, rien à chiffrer")
        if vue.attente or vue.rangee is None or not vue.a_jour:
            return CD.Resultat(CD.EN_COURS, motif="classeur : " + (vue.attente or "à établir"))
        if vue.rangee.classeur.etat == C.PAS_DE_BASE:
            return CD.Resultat(CD.INDISPONIBLE, motif=f"classeur sans base : {vue.rangee.classeur.raison}")
        return CD.Resultat(CD.FAIT, motif=bilan(vue.rangee))

    return CD.Pas(nom=nom, module=C.NOM_DU_MODULE, apres=tuple(apres), executer=avancer, suivre=avancer)


# ── Le consensus des analystes (lot 7, arbitrage du 2026-12-21) ─────────────────────────────────────────────────────

GENRE_DU_CONSENSUS = "consensus_des_analystes"


async def consensus_du_recueil(recueil_depot: Any, emetteur: str) -> C.ConsensusLu:
    """Le consensus que M2 a rangé pour l'émetteur (la dernière réponse à la demande), pour le classeur. Sans réponse :
    « pas encore collecté » ; une indisponibilité : sa raison nommée par M2 ; un document d'une source non admise
    (révoquée par vous, ou en attente d'évaluation) : pas lu, dit — un fonds ne bâtit pas sur une source qu'il récuse."""
    recueil = await R.lire_recueil(recueil_depot, emetteur)
    rep = next((r for r in recueil.reponses if r.demande.genre == GENRE_DU_CONSENSUS), None)
    if rep is None:
        return C.ConsensusLu(manque="pas encore collecté")
    if not rep.documents:
        i = rep.indisponibilite
        return C.ConsensusLu(manque=f"{i.raison} — {i.detail}" if i is not None else "rien rendu")
    d = rep.documents[0]
    if not d.qualification.admise:
        return C.ConsensusLu(manque=f"source non admise ({d.qualification.motif}) : {d.provenance.adresse}")
    return C.ConsensusLu(adaptateur=d.provenance.adaptateur, adresse=d.provenance.adresse, empreinte=d.empreinte,
                         collecte_le=d.collecte_le, mention=d.provenance.mention,
                         contenu=await R.lire_contenu(recueil_depot, d.empreinte))


def pas_consensus(nom: str, emetteur: str, vue_recueil: Any, envoi: Any, *, apres: tuple[str, ...] = ()) -> CD.Pas:
    """Le pas du consensus : demande à M2 le consensus des analystes (gratuit par l'agrégateur ; le web en 7b) et suit
    la demande. Personne ne l'attend (#146) : le classeur s'établit sans lui et se refait quand il arrive (le document
    entre dans sa clé). Rien trouvé : « indisponible », nommé — une réserve du dossier, jamais un arrêt."""
    demande = R.Demande(genre=GENRE_DU_CONSENSUS, emetteur=emetteur)

    def avancer(relancer: bool, suivi: bool) -> CD.Resultat:
        try:
            s = R.suivre_demandes([demande], vue_recueil, envoi, relancer_echouees=relancer)
        except R.DemandeRefusee as exc:
            return CD.Resultat(CD.ECHEC, motif=f"demande refusée par la collecte : {exc}")
        if s.lancees:
            return CD.Resultat(CD.EN_COURS, depense=s.depense, nouveau=suivi, motif="consensus des analystes demandé")
        if s.echouees:
            return CD.Resultat(CD.ECHEC, depense=s.depense, motif=f"collecte du consensus en échec : {s.echouees[0][1]}")
        if s.attendues:
            return CD.Resultat(CD.EN_COURS, depense=s.depense, motif="consensus des analystes en cours de collecte")
        if s.indisponibles:
            return CD.Resultat(CD.INDISPONIBLE, depense=s.depense,
                               motif=f"aucun consensus des analystes : {s.indisponibles[0][1]}")
        return CD.Resultat(CD.FAIT, depense=s.depense, motif="consensus des analystes rangé")

    return CD.Pas(nom=nom, module=C.NOM_DU_MODULE, apres=tuple(apres),
                  executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))
