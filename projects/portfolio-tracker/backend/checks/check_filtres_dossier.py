"""Contrôle de M5, lot 3 — les filtres dans le dossier (acceptation F7, F9 et F11 en partie,
`roadmap/archive/V3-M5-filtres.md`). Société fictive et fixtures réelles, sans base, sans réseau, sans dépense (le
modèle est simulé). Rougi par `negatif_filtres_dossier.sh`.

  [D]  les demandes des filtres : les annonces importantes depuis la clôture de M4, la dernière convocation ;
       sans clôture, la seule convocation ; une demande mal formée au référentiel est refusée
  [S]  relecture à l'identique : filtres réels NVDA, RVMD, SpaceX, et filtres lus avec leurs citations
  [V]  F9 : de nouveaux comptes refont les filtres — une version de plus, l'ancienne gardée ; les mêmes
       filtres n'ajoutent rien ; A → B → A ajoute ; le geste reste lisible avec la version qu'il a vue
  [G]  le geste du gérant : refus nommés (geste inconnu, système, sans motif, sans filtres) ; « arrêter »
       arrête le dossier (le passage ne fait rien), « continuer » le reprend
  [B]  bout en bout par le déclencheur : les filtres demandent leurs pièces au fil du dossier, lisent une
       fois QUAND elles sont arrivées, déclarent la dépense de lecture une fois au chef de dossier ; un
       niveau « à surveiller » n'arrête rien (F7) ; des passages de plus ne relisent rien
  [M]  sans modèle : la lecture attend, la panne est dite, rien n'est rangé ; le modèle venu, le dossier finit
  [E]  le modèle en échec : relu une fois, puis l'arrêt « échec répété » ; chaque essai compté ; votre
       relance relit
  [P]  la lecture n'est pas faite quand elle n'est pas permise (pause de dépense, pas déjà fait)
  [L]  un dossier terminé et la méthode de lecture qui change (M5 lot 4) : interrupteur `relire_dossier_termine`
       allumé (production) → relu une fois, le pas rouvert au journal, la dépense déclarée une fois, le dossier
       retermine ; coupé (développement) → rien n'est relu
  [R]  le modèle RÉEL de M2 (`recueil.modele_reel`, transport simulé à la forme de DeepInfra) lit pour les
       filtres : mêmes constats que le modèle simulé, dépense du fournisseur comptée ; sans clef, échec nommé
"""
from __future__ import annotations

import asyncio
import copy
import json
import re
import sys
from dataclasses import replace
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_comptes_dossier as KD  # noqa: E402 — la société fictive du dossier (détenteur unique)
from _filtres_fictive import fictive  # noqa: E402
from check_etude import Evaluateur, Outils, transaction_memoire  # noqa: E402

from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.comptes import contrat as C  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402
from app.modules.filtres import contrat as F  # noqa: E402
from app.modules.etude import coeur as TC  # noqa: E402
from app.modules.filtres import coeur as FC  # noqa: E402
from app.modules.filtres import dossier as FD  # noqa: E402
from app.modules.filtres import serialisation as S  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

EMETTEUR = KD.EMETTEUR
JOUR = "2026-12-11"
CONVOC = "document_de_convocation"
ANNONCES = "annonces_importantes"
FIXTURES = BACKEND / "checks" / "fixtures"
COUT = 0.01
QUESTIONS = {sid: s["question"] for sid, s in F.referentiel()["lecture"]["sujets"].items()}
PHRASE_CLAUSES = "The Loan Agreement does not include any financial covenants."
PHRASE_CONTROLE = "We are a controlled company under the listing rules of the exchange."
TABLE = {"clauses": [(PHRASE_CLAUSES, "aucun_engagement_financier")],
         "qui_decide": [(PHRASE_CONTROLE, "actionnaire_de_controle")]}

b = KD.Bilan2()
run = KD.run
essai = KD.essai


def reel(nom):
    d = json.loads((FIXTURES / "filtres" / f"{nom}_comptes.json").read_text(encoding="utf-8"))
    return CS.depuis_dict(d["comptes"])


def passages_du_message(message: str) -> dict[str, str]:
    morceaux = re.split(r"^\[(P\d+)\] \([^\n]*\)\n", message, flags=re.M)
    return {morceaux[i]: morceaux[i + 1].strip() for i in range(1, len(morceaux) - 1, 2)}


class EchecAvecDepense(RuntimeError):
    def __init__(self, motif):
        super().__init__(motif)
        self.depense = CD.Depense(modeles_usd=0.002)


class Lecteur:
    """Le modèle simulé : pour chaque sujet (reconnu à sa question), rend les phrases de TABLE trouvées dans
    les passages montrés. `echecs` : autant d'appels qui lèvent (avec leur dépense)."""

    def __init__(self, journal, echecs=0):
        self.journal, self.echecs, self.appels = journal, echecs, []

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        sujet = next((s for s, q in QUESTIONS.items() if q in message), None)
        self.appels.append(sujet)
        self.journal.append(("modele", sujet))
        if self.echecs > 0:
            self.echecs -= 1
            raise EchecAvecDepense("le fournisseur ne répond plus (simulé)")
        constats = []
        for aiguille, nature in TABLE.get(sujet, ()):
            for pid, texte in passages_du_message(message).items():
                if K.normaliser(aiguille) in K.normaliser(texte):
                    constats.append({"passage": pid, "nature": nature, "phrase": aiguille, "montant": "", "periode": ""})
                    break
        return {"constats": constats}, CD.Depense(modeles_usd=COUT)


class CollecteFiltres(KD.Collecte):
    """La collecte simulée du dossier, qui sait aussi la convocation et les annonces importantes."""

    def __init__(self, journal):
        super().__init__()
        self.journal = journal

    def sait(self, genre):
        return super().sait(genre) or genre in (CONVOC, ANNONCES)

    async def chercher(self, appel):
        d = appel.demande
        if d.genre not in (CONVOC, ANNONCES):
            return await super().chercher(appel)
        self.appels.append((d.genre, d.depuis))
        self.journal.append(("collecte", d.genre))
        if d.genre == CONVOC:
            t = self._trouve("0000000000-26-000009", "convocation", "2026-04-20",
                             f"<html><body><p>Proxy statement.</p><p>{PHRASE_CONTROLE}</p></body></html>".encode(),
                             "text/html")
        else:
            t = self._trouve("0000000000-26-000008", "communique", "2026-02-25",
                             f"<html><body><p>Fourth quarter results.</p><p>{PHRASE_CLAUSES}</p></body></html>".encode(),
                             "text/html")
        return AD.Trouvaille(trouves=[t], depense=CD.Depense())


async def nouveau_monde(lecteur="defaut", journal=None):
    journal = [] if journal is None else journal
    ed, rd, kd, td = E.DepotMemoire(), R.DepotMemoire(), K.DepotMemoire(), T.DepotMemoire()
    chef = CD.RangementMemoire()
    await E.etablir_fiche(ed, EMETTEUR, raison_sociale="Fictive Dossier Corp", auteur=E.UTILISATEUR,
                          motif="ouverture", le="2026-12-01", lieux=[("site", KD.SITE)])
    col = CollecteFiltres(journal)
    modele = Lecteur(journal) if lecteur == "defaut" else lecteur
    monde = T.Monde(etude=td, chef=chef, emetteurs=ed, recueil=rd, connaissance=kd, outils=Outils([col]),
                    evaluateur=Evaluateur(), transaction=transaction_memoire(chef, ed, rd, kd),
                    comptes=C.DepotMemoire(), filtres=F.DepotMemoire(), lecteur_filtres=modele)
    await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le=JOUR)
    return monde, col, journal


async def etat(monde) -> CD.EtatDossier:
    return CD.lire_etat(await monde.chef.ouvrir(EMETTEUR), EMETTEUR)


async def jusqu_a(monde, fin, n=14):
    passages = []
    for _ in range(n):
        passages.append(await T.passer(monde, EMETTEUR, le=JOUR))
        e = await etat(monde)
        if e.arret is not None and e.arret.motif == fin:
            break
    return passages


def depense_filtres(e: CD.EtatDossier) -> float:
    return round(dict(e.depense_par_pas).get("filtres", CD.Depense()).total_usd, 6) \
        if isinstance(dict(e.depense_par_pas).get("filtres"), CD.Depense) else \
        round(float(dict(e.depense_par_pas).get("filtres", 0.0)), 6)


def _corps() -> None:
    # ── [D] les demandes ────────────────────────────────────────────────────────────────────────────
    c = fictive()
    d = F.demandes_du_dossier(c)
    clo = C.cloture(c)
    b.check(clo and [(x.genre, x.depuis) for x in d] == [(ANNONCES, clo), (CONVOC, "")]
            and all(x.motif and x.filtres for x in d),
            "[D] les annonces importantes depuis la clôture de M4, la dernière convocation, chacune motivée",
            f"{clo} {d}")
    vide = replace(c, periodes=())
    b.check([(x.genre, x.depuis) for x in F.demandes_du_dossier(vide)] == [(CONVOC, "")],
            "[D] sans clôture connue : rien « depuis », la seule convocation", f"{F.demandes_du_dossier(vide)}")
    for casse, quoi in ((lambda x: x.update(genre="genre_inconnu"), "genre inconnu de la collecte"),
                        (lambda x: x.update(depuis=""), "un genre « depuis » sans date"),
                        (lambda x: x.update(filtres=["filtre_inconnu"]), "filtre nourri inconnu"),
                        (lambda x: x.update(motif=" "), "sans motif")):
        r = copy.deepcopy(F.referentiel())
        casse(r["dossier"]["demandes"][0])
        _, exc = essai(FD.demandes_du_dossier, c, r)
        b.check(isinstance(exc, F.ReferentielInvalide), f"[D] demande mal formée refusée ({quoi})", f"{exc!r}")
    r = copy.deepcopy(F.referentiel())
    r["dossier"]["demandes"][1]["depuis"] = "cloture"
    _, exc = essai(FD.demandes_du_dossier, c, r)
    b.check(isinstance(exc, F.ReferentielInvalide), "[D] un genre « dernier » demandé depuis une date : refusé", f"{exc!r}")

    # ── [S] relecture à l'identique ─────────────────────────────────────────────────────────────────
    for nom in ("NVDA", "RVMD", "SpaceX"):
        f = F.etablir_filtres(reel(nom))
        relu = S.depuis_dict(F.Filtres, json.loads(S.en_texte(f)))
        b.check(relu == f and S.empreinte(relu) == S.empreinte(f),
                f"[S] {nom} réel : les filtres relus sont ceux qui ont été rangés")

    # ── [V] les versions ────────────────────────────────────────────────────────────────────────────
    async def s_versions():
        depot, kd, rd = F.DepotMemoire(), K.DepotMemoire(), R.DepotMemoire()
        em = "FICTIVE-FILTRES"
        vr = await R.vue_travaux(rd, em)

        async def etablir(comptes):
            return await F.etablir_au_dossier(depot, comptes=comptes, connaissance=kd, vue_recueil=vr, emetteur=em,
                                              specialite="", modele=None, le=JOUR, lecture_permise=True, echecs=0)
        a, bb = fictive(), fictive(tresorerie=50, placements=50)
        va = await etablir(a)
        await etablir(a)
        n1 = len(await depot.versions(em))
        geste = await F.enregistrer_geste(depot, em, geste=F.GESTE_ARRETER, auteur="gerant",
                                          motif="autonomie trop courte pour nous", le=JOUR)
        vb = await etablir(bb)
        vu = await F.vue_ecran(depot, em)
        await etablir(a)
        n3 = len(await depot.versions(em))
        return va, vb, n1, n3, geste, vu, await F.geste_en_vigueur(depot, em)
    r = run(s_versions())
    if r:
        va, vb, n1, n3, geste, vu, g = r
        b.check(n1 == 1 and va.version is not None, "[V] les mêmes filtres refaits n'ajoutent pas de version", f"{n1}")
        b.check(vb.version and vb.version.empreinte != va.version.empreinte
                and vb.version.filtres.filtre("autonomie").niveau != va.version.filtres.filtre("autonomie").niveau,
                "[V] de nouveaux comptes refont les filtres : une version de plus", f"{vb}")
        b.check(n3 == 3, "[V] A → B → A : une version de plus (la dernière fait foi), les anciennes gardées", f"{n3}")
        b.check(g == geste and g.version == va.version.empreinte and vu["geste_en_vigueur"]
                and vu["geste_en_vigueur"]["sur_la_version_en_vigueur"] is False and len(vu["versions"]) == 2,
                "[V] le geste reste lisible avec la version qu'il a vue, et l'écran dit qu'elle a changé", f"{vu}")
        b.check(not va.lecture_a_jour and va.attente and "pièces" in va.attente,
                "[V] la lecture attend les pièces demandées (rien n'est lu avant)", f"{va.attente}")
    else:
        b.check(False, "[V] le scénario des versions a planté")

    # ── [G] les gestes ──────────────────────────────────────────────────────────────────────────────
    async def s_refus():
        depot = F.DepotMemoire()
        await depot.ranger_version({"emetteur": "X", "empreinte": "e" * 64, "etabli_le": JOUR,
                                    "filtres": S.vers_dict(F.etablir_filtres(fictive()))})
        refus = {}
        for quoi, k in (("geste inconnu", dict(geste="suspendre", auteur="gerant", motif="pour voir plus tard")),
                        ("système", dict(geste=F.GESTE_ARRETER, auteur="systeme", motif="alerte d'autonomie")),
                        ("sans motif", dict(geste=F.GESTE_ARRETER, auteur="gerant", motif="non")),
                        ("sans filtres", dict(geste=F.GESTE_ARRETER, auteur="gerant", motif="pas pour nous", em="Y"))):
            em = k.pop("em", "X")
            try:
                await F.enregistrer_geste(depot, em, le=JOUR, **k)
                refus[quoi] = None
            except F.GesteRefuse as exc:
                refus[quoi] = str(exc)
        return refus, await depot.gestes("X")
    refus, gestes = run(s_refus()) or ({}, [1])
    b.check(refus and all(refus.values()) and not gestes,
            "[G] geste inconnu, signé du système, sans motif, sans filtres : refusés et nommés, rien de rangé", f"{refus}")

    async def s_arret():
        monde, col, _ = await nouveau_monde()
        await T.passer(monde, EMETTEUR, le=JOUR)
        await F.enregistrer_geste(monde.filtres, EMETTEUR, geste=F.GESTE_ARRETER, auteur="gerant",
                                  motif="le métier ne nous convient pas", le=JOUR)
        avant = ((await etat(monde)).vers_dict(), list(col.appels), len(await monde.etude.passages(EMETTEUR)))
        arrete = await T.passer(monde, EMETTEUR, le=JOUR)
        apres = ((await etat(monde)).vers_dict(), list(col.appels), len(await monde.etude.passages(EMETTEUR)))
        ecran = await T.vue_ecran(monde, EMETTEUR)
        await F.enregistrer_geste(monde.filtres, EMETTEUR, geste=F.GESTE_CONTINUER, auteur="gerant",
                                  motif="nouvelle lecture du dossier", le=JOUR)
        repris = await T.passer(monde, EMETTEUR, le=JOUR)
        return arrete, avant, apres, ecran, repris, list(col.appels)
    r = run(s_arret())
    if r:
        arrete, avant, apres, ecran, repris, appels = r
        b.check(arrete.issue == T.ARRETE and avant == apres,
                "[G] « arrêter » : le passage ne fait rien (ni collecte, ni pas, ni journal)", f"{arrete}")
        b.check("arrêté par gerant" in ecran["en_clair"] and ecran["arrete_par_le_gerant"]["motif"],
                "[G] l'écran dit qui a arrêté, quand et pourquoi", f"{ecran['en_clair'][:200]}")
        b.check(repris.issue == T.AVANCE and len(appels) > len(apres[1]),
                "[G] « continuer » : le dossier reprend", f"{repris}")
    else:
        b.check(False, "[G] le scénario de l'arrêt a planté")

    # ── [B] bout en bout ────────────────────────────────────────────────────────────────────────────
    async def s_bout():
        monde, col, journal = await nouveau_monde()
        passages = await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        fin = await etat(monde)
        appels_fin = len(monde.lecteur_filtres.appels)
        for _ in range(3):
            await T.passer(monde, EMETTEUR, le=JOUR)
        v = await F.lire_filtres_classes(monde.filtres, EMETTEUR)
        lectures = await monde.filtres.lectures_rangees(EMETTEUR)
        cle = await FD.cle_de_lecture(monde.connaissance, EMETTEUR)
        declarees = len(await monde.filtres.declarees(EMETTEUR))
        return monde, col, journal, passages, fin, appels_fin, v, lectures, await etat(monde), cle, declarees
    r = run(s_bout())
    if r:
        monde, col, journal, passages, fin, appels_fin, v, lectures, encore, cle, declarees = r
        b.check(fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and "filtres" in fin.faits,
                "[B] le dossier va au bout, le pas des filtres fait", f"{fin.arret} {fin.faits}")
        b.check((ANNONCES, KD.CLOTURE) in col.appels and (CONVOC, "") in col.appels
                and col.appels.count((ANNONCES, KD.CLOTURE)) == 1 and col.appels.count((CONVOC, "")) == 1,
                "[B] les filtres demandent la convocation et les annonces depuis la clôture, chacune une fois",
                f"{col.appels}")
        lj = [l for l in fin.journal if l.pas == "filtres" and l.evenement == CD.EN_COURS]
        b.check(lj and "demandé au fil du dossier" in lj[0].detail and ANNONCES in lj[0].detail
                and f"depuis le {KD.CLOTURE}" in lj[0].detail,
                "[B] ce qui est demandé, depuis quand et pourquoi est au journal du dossier", f"{lj[:1]}")
        premier = next((i for i, x in enumerate(journal) if x[0] == "modele"), None)
        collectes = [i for i, x in enumerate(journal) if x[0] == "collecte"]
        b.check(premier is not None and collectes and max(collectes) < premier
                and [l["cle"] for l in lectures] == [cle],
                "[B] la lecture se fait une fois les pièces demandées arrivées, pas avant : la seule lecture "
                "rangée porte sur les documents lus à la fin", f"{journal} {lectures}")
        b.check(sorted(monde.lecteur_filtres.appels) == ["clauses", "qui_decide"] and appels_fin == 2
                and len(lectures) == 1,
                "[B] une seule lecture : un appel par sujet qui a des passages, rien sans passage, rien aux "
                "passages suivants", f"{monde.lecteur_filtres.appels} {len(lectures)}")
        b.check(abs(depense_filtres(encore) - 2 * COUT) < 1e-9 and encore.depense.modeles_usd >= 2 * COUT - 1e-9
                and declarees == 1,
                "[B] la dépense de lecture est déclarée au chef de dossier une fois (F11)",
                f"{depense_filtres(encore)} {encore.depense}")
        ok_v = isinstance(v, F.Version) and isinstance(v.filtres, F.Filtres)
        cl, qd = (v.filtres.filtre("clauses"), v.filtres.filtre("qui_decide")) if ok_v else (None, None)
        b.check(cl and cl.niveau == F.RIEN_A_SIGNALER and any(p.genre == "citation" and PHRASE_CLAUSES in p.libelle
                                                               for p in cl.pieces),
                "[B] clauses : rien à signaler, sur la phrase du communiqué citée", f"{cl}")
        b.check(qd and qd.niveau == F.A_SURVEILLER and any(p.genre == "citation" and PHRASE_CONTROLE in p.libelle
                                                            for p in qd.pieces),
                "[B] qui décide : à surveiller, sur la phrase de la convocation citée", f"{qd}")
        b.check(qd and ok_v and qd in v.filtres.signales() and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE,
                "[B] F7 : un filtre signalé n'arrête pas le dossier", "")
        b.check(ok_v and v.filtres.lecture_modele and v.filtres.depense.modeles_usd > 0
                and S.depuis_dict(F.Filtres, json.loads(S.en_texte(v.filtres))) == v.filtres,
                "[S] les filtres lus, avec leurs citations, se relisent à l'identique", "")
    else:
        b.check(False, "[B] le scénario de bout en bout a planté")

    # ── [M] sans modèle ─────────────────────────────────────────────────────────────────────────────
    async def s_sans():
        monde, col, journal = await nouveau_monde(lecteur=None)
        passages = await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE, n=8)
        e = await etat(monde)
        rangees = await monde.filtres.lectures_rangees(EMETTEUR)
        monde.lecteur_filtres = Lecteur(journal)
        apres = await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE, n=4)
        return passages, e, rangees, await etat(monde), monde.lecteur_filtres.appels
    r = run(s_sans())
    if r:
        passages, e, rangees, fin, appels = r
        b.check("filtres" not in e.faits and dict(e.en_cours).get("filtres") and not rangees,
                "[M] sans modèle : la lecture attend, le pas reste en cours, rien n'est rangé", f"{e.en_cours} {rangees}")
        b.check(any("aucun modèle" in p.detail for p in passages),
                "[M] la panne est dite dans le passage", f"{[p.detail for p in passages]}")
        b.check(fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and sorted(appels) == ["clauses", "qui_decide"],
                "[M] le modèle venu, la lecture se fait et le dossier finit", f"{fin.arret} {appels}")
    else:
        b.check(False, "[M] le scénario sans modèle a planté")

    # ── [E] le modèle en échec ──────────────────────────────────────────────────────────────────────
    async def s_echec():
        journal = []
        monde, col, _ = await nouveau_monde(lecteur=Lecteur(journal, echecs=99), journal=journal)
        await jusqu_a(monde, CD.ARRET_ECHEC_REPETE)
        e = await etat(monde)
        appels_arret = len(monde.lecteur_filtres.appels)
        for _ in range(2):
            await T.passer(monde, EMETTEUR, le=JOUR)
        appels_attente = len(monde.lecteur_filtres.appels)
        e_attente = await etat(monde)
        monde.lecteur_filtres.echecs = 0
        await T.relancer(monde, EMETTEUR, pas="filtres", le=JOUR)
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE, n=4)
        return e, appels_arret, appels_attente, e_attente, await etat(monde), len(monde.lecteur_filtres.appels)
    r = run(s_echec())
    if r:
        e, appels_arret, appels_attente, e_attente, fin, appels_fin = r
        b.check(e.arret and e.arret.motif == CD.ARRET_ECHEC_REPETE and e.arret.pas == "filtres"
                and appels_arret == 4,
                "[E] le modèle en échec : relu une fois, puis l'arrêt « échec répété » (deux essais de deux sujets)",
                f"{e.arret} {appels_arret}")
        b.check(abs(depense_filtres(e) - 4 * 0.002) < 1e-9,
                "[E] chaque essai échoué est compté et déclaré", f"{depense_filtres(e)}")
        b.check(appels_attente == appels_arret and abs(depense_filtres(e_attente) - depense_filtres(e)) < 1e-9,
                "[E] à l'arrêt, les passages ne relisent rien et ne dépensent rien", f"{appels_attente}")
        b.check(fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and appels_fin == appels_arret + 2
                and abs(depense_filtres(fin) - (4 * 0.002 + 2 * COUT)) < 1e-9,
                "[E] votre relance relit ; le dossier finit, toute la dépense déclarée",
                f"{fin.arret} {appels_fin} {depense_filtres(fin)}")
    else:
        b.check(False, "[E] le scénario de l'échec a planté")

    # ── [P] la lecture non permise ─────────────────────────────────────────────────────────────────
    async def s_permis():
        monde, col, journal = await nouveau_monde()
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        kd, rd = monde.connaissance, monde.recueil
        depot = F.DepotMemoire()
        lecteur = Lecteur([])
        cpt = (await C.lire_comptes_classes(monde.comptes, EMETTEUR)).comptes
        vr = await R.vue_travaux(rd, EMETTEUR)
        non = await F.etablir_au_dossier(depot, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                         specialite="", modele=lecteur, le=JOUR, lecture_permise=False, echecs=0)
        oui = await F.etablir_au_dossier(depot, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                         specialite="", modele=lecteur, le=JOUR, lecture_permise=True, echecs=0)
        n_oui = len(lecteur.appels)
        encore = await F.etablir_au_dossier(depot, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                            specialite="", modele=lecteur, le=JOUR, lecture_permise=True, echecs=0)
        return non, oui, lecteur.appels[:n_oui], (encore, len(lecteur.appels) - n_oui,
                                                  len(await depot.lectures_rangees(EMETTEUR)))
    r = run(s_permis())
    if r:
        non, oui, appels, (encore, appels_encore, n_lectures) = r
        b.check(not non.lecture_a_jour and non.attente and non.version is not None and oui.lecture_a_jour
                and sorted(appels) == ["clauses", "qui_decide"],
                "[P] lecture non permise : aucun appel, les filtres établis sans elle ; permise : elle se fait",
                f"{non.attente} {appels}")
        b.check(encore.lecture_a_jour and appels_encore == 0 and n_lectures == 1,
                "[P] les mêmes documents lus : la lecture ne se refait pas", f"{appels_encore} {n_lectures}")
    else:
        b.check(False, "[P] le scénario de la lecture non permise a planté")


    # ── [L] un dossier terminé, la méthode de lecture qui change ────────────────────────────────────
    async def s_relire(allume: bool):
        monde, col, journal = await nouveau_monde()
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        appels0 = len(monde.lecteur_filtres.appels)
        ref_f, ref_t = copy.deepcopy(FC.referentiel()), copy.deepcopy(dict(TC.referentiel()))
        ref_f["lecture"]["consigne"] += " (méthode révisée)"
        ref_t["relire_dossier_termine"] = allume
        anc_f, anc_t = FC.referentiel, TC.referentiel
        FC.referentiel, TC.referentiel = (lambda: copy.deepcopy(ref_f)), (lambda: ref_t)
        try:
            for _ in range(4):
                await T.passer(monde, EMETTEUR, le=JOUR)
        finally:
            FC.referentiel, TC.referentiel = anc_f, anc_t
        e = await etat(monde)
        return (e, len(monde.lecteur_filtres.appels) - appels0, len(await monde.filtres.lectures_rangees(EMETTEUR)),
                len(await monde.filtres.declarees(EMETTEUR)))
    r = run(s_relire(True))
    if r:
        e, appels, n_lectures, n_declarees = r
        b.check(appels == 2 and n_lectures == 2,
                "[L] interrupteur allumé : la méthode changée, le dossier terminé est relu une fois (pas à chaque passage)",
                f"{appels} {n_lectures}")
        b.check(any(l.evenement == "pas_rouvert" and l.pas == "filtres" for l in e.journal),
                "[L] le pas des filtres est rouvert au journal du dossier", f"{[l.evenement for l in e.journal][-6:]}")
        b.check(n_declarees == 2 and abs(depense_filtres(e) - 4 * COUT) < 1e-9,
                "[L] la dépense de la relecture est déclarée une fois au chef de dossier (F11)",
                f"{n_declarees} {depense_filtres(e)}")
        b.check(e.arret is not None and e.arret.motif == CD.ARRET_PARCOURS_TERMINE and "filtres" in e.faits,
                "[L] relu, le dossier retermine", f"{e.arret} {e.faits}")
    else:
        b.check(False, "[L] le scénario de la relecture a planté")
    r = run(s_relire(False))
    if r:
        e, appels, n_lectures, n_declarees = r
        b.check(appels == 0 and n_lectures == 1 and not any(l.evenement == "pas_rouvert" for l in e.journal),
                "[L] interrupteur coupé : rien n'est relu, rien n'est rouvert", f"{appels} {n_lectures}")
    else:
        b.check(False, "[L] le scénario sans relecture a planté")

    # ── [R] le modèle réel de M2 branché aux filtres ─────────────────────────────────────────────
    class PosteDeepInfra:
        """Le transport, à la forme d'une réponse DeepInfra : l'objet que rendrait le modèle simulé, et un
        coût déclaré par le fournisseur."""

        def __init__(self):
            self.simule, self.corps = Lecteur([]), []

        async def envoyer(self, adresse, corps, *, en_tetes, delai_s=0.0):
            self.corps.append((adresse, dict(corps), dict(en_tetes)))
            msgs = {m["role"]: m["content"] for m in corps["messages"]}
            objet, _ = await self.simule.completer(modele=corps["model"], consigne=msgs["system"],
                                                   message=msgs["user"], temperature=corps["temperature"],
                                                   max_jetons=corps["max_tokens"])
            rep = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(objet)}}],
                   "usage": {"estimated_cost": 0.0015, "prompt_tokens": 900, "completion_tokens": 40}}
            return AD.Lu(200, json.dumps(rep).encode())

    async def s_reel():
        monde, col, journal = await nouveau_monde()
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        kd, rd = monde.connaissance, monde.recueil
        cpt = (await C.lire_comptes_classes(monde.comptes, EMETTEUR)).comptes
        vr = await R.vue_travaux(rd, EMETTEUR)
        poste = PosteDeepInfra()
        reel = R.modele_reel(R.OutilsReels(transport=poste, moteur=None), clef_modele="clef-de-controle")
        simule = Lecteur([])
        d_reel, d_simule = F.DepotMemoire(), F.DepotMemoire()
        a = await F.etablir_au_dossier(d_reel, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                       specialite="", modele=reel, le=JOUR, lecture_permise=True, echecs=0)
        bb = await F.etablir_au_dossier(d_simule, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                        specialite="", modele=simule, le=JOUR, lecture_permise=True, echecs=0)
        sans = R.modele_reel(R.OutilsReels(transport=PosteDeepInfra(), moteur=None), clef_modele="")
        d_sans = F.DepotMemoire()
        c = await F.etablir_au_dossier(d_sans, comptes=cpt, connaissance=kd, vue_recueil=vr, emetteur=EMETTEUR,
                                       specialite="", modele=sans, le=JOUR, lecture_permise=True, echecs=0)
        from app.modules.filtres import rangement as FR
        lr = await FR.lectures_rangees(d_reel, EMETTEUR)
        ls = await FR.lectures_rangees(d_simule, EMETTEUR)
        lc = await FR.lectures_rangees(d_sans, EMETTEUR)
        return a, bb, c, poste, lr, ls, lc
    r = run(s_reel())
    if r:
        a, bb, c, poste, lr, ls, lc = r

        def constats(lectures):
            return sorted((x.sujet, x.nature, x.piece.libelle) for l in lectures for su in l.lectures.sujets
                          for x in su.constats)

        def depense(lectures):
            return sum(l.lectures.depense.modeles_usd for l in lectures)

        b.check(a.lecture_a_jour and len(poste.corps) == 2 and constats(lr) and constats(lr) == constats(ls),
                "[R] le modèle réel lit pour les filtres : deux sujets envoyés, mêmes constats que le modèle simulé",
                f"{len(poste.corps)} {constats(lr)} / {constats(ls)}")
        adresse, corps, en_tetes = poste.corps[0] if poste.corps else ("", {}, {})
        b.check(corps.get("response_format") == {"type": "json_object"} and corps.get("temperature") == 0
                and en_tetes.get("Authorization") == "Bearer clef-de-controle"
                and corps.get("model") == json.loads((BACKEND / "app/modules/filtres/referentiel.json")
                                                     .read_text())["lecture"]["modele"],
                "[R] l'appel porte le modèle, la température et la clef donnés : objet JSON exigé",
                f"{corps.get('model')} {corps.get('temperature')}")
        b.check(abs(depense(lr) - 2 * 0.0015) < 1e-9,
                "[R] la dépense est celle que le fournisseur déclare (deux lectures)", f"{depense(lr)}")
        raisons = [su.raison for l in lc for su in l.lectures.sujets if su.statut == F.EN_ECHEC]
        b.check(not c.lecture_a_jour and len(raisons) == 2 and all("aucune clef" in x for x in raisons),
                "[R] sans clef : chaque lecture en échec, nommée « aucune clef », rien n'est réputé lu",
                f"{c.lecture_a_jour} {raisons}")
    else:
        b.check(False, "[R] le scénario du modèle réel a planté")


def main() -> int:
    # Ce contrôle mène le dossier au bout pour les filtres : la relecture de la carte (M6, question 3 → a) coupée le
    # temps du contrôle ; son arrêt est prouvé par `check_etude` [L1] et `check_carte_dossier`.
    from check_etude import relecture
    try:
        with relecture(carte=False):
            _corps()
    except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
        b.check(False, f"contrôle interrompu — {type(exc).__name__}: {exc}")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
