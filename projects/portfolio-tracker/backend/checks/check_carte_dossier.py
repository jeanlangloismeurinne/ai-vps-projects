"""Contrôle de M6, lot 3 — la carte dans le dossier (acceptation G7, G8 en partie, G11 ;
`roadmap/V3/M6-carte-sources-profit.md`). Société fictive, sans base, sans réseau, sans dépense (le modèle est
simulé). Rougi par `negatif_carte_dossier.sh`.

  [S]  relecture à l'identique : la carte rangée (avec sa relecture) est relue telle qu'établie
  [R]  relevée une fois : mêmes documents, mêmes comptes, même méthode → rien n'est relu ; un document de plus,
       ou une méthode de relevé changée → relevée de nouveau ; la section de la validation ne relève rien
  [P]  rien n'est relevé quand ce n'est pas permis, ni sans comptes ; sans modèle la carte attend (rien de rangé) ;
       sans passage, aucun appel et la carte vide est dite
  [E]  le modèle en échec : carte rangée en échec avec sa dépense, l'échec rendu une fois par passage, relevée
       de nouveau tant que le pas n'a pas échoué deux fois
  [D]  le pas : la dépense déclarée une fois (rejeu compris) ; « fait » quand tout est couvert et classé,
       « indisponible » avec ce qui reste sinon
  [C]  vos corrections (lot 5a) : qualifiées, rejouées avant d'être rangées, carte retenue, mesure ; carte relevée
       de nouveau : conflit nommé, à reprendre ou abandonner (jamais perdu en silence)
  [V]  votre validation (G7) : refus nommés (système, sans motif, carte refaite depuis, carte non lue, débats hors
       des bornes, ligne inconnue, débat proposé inconnu) ; un débat proposé garde sa pièce, le vôtre n'en a pas ;
       la plus récente en vigueur ; l'écran dit si elle porte sur la carte en vigueur
  [B]  bout en bout par le déclencheur : la carte se relève après le tri des filtres, une fois ; le relecteur relit
       dans la même étape ; la dépense est déclarée une fois ; le dossier s'arrête pour votre relecture
       (interrupteur `carte`) ; votre validation enregistre l'acte et le dossier finit ; coupé, il finit seul
  [L]  un dossier terminé dont la méthode change, `relire_dossier_termine` allumé : la carte relevée de nouveau,
       le pas rouvert, votre relecture REDEMANDÉE (un pas rouvert redemande sa relecture, chef de dossier)
  [K]  pause de dépense : rien n'est relevé
  [X]  (lot 5b-2) « il manque X » : une carte VALIDÉE (dossier terminé, interrupteur coupé) ; votre recherche
       rangée → le pas de la carte se rouvre et la lance (sujet cherché par la collecte) ; ses documents lus, la
       carte est relevée UNE fois (relevés suivants : aucun appel), votre relecture redemandée ; l'écran dit où la
       carte relevée range le sujet ; en pause de dépense, rien n'est lancé
  [Q]  (lot 3b) ce que la carte demande à la collecte : la présentation aux investisseurs depuis la clôture, la liste
       des programmes ou produits ; une demande mal formée refusée au référentiel ; la carte n'est relevée qu'une
       fois ses demandes réglées (ni en cours, ni en échec) ET chaque document collecté mis en lecture ; le pas lance, suit, relance un échec à
       son exécution, rend votre acte, déclare la dépense web une fois ; introuvable → « indisponible » nommé
"""
from __future__ import annotations

import asyncio
import copy
import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_comptes_dossier as KD  # noqa: E402 — la société fictive du dossier (détenteur unique)
import check_filtres_dossier as FDK  # noqa: E402 — la collecte des filtres et leur lecteur simulés
from check_etude import Evaluateur, Outils, relecture, transaction_memoire  # noqa: E402

from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import dossier as CDOS  # noqa: E402
from app.modules.carte import rangement as RG  # noqa: E402
from app.modules.carte import serialisation as S  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.comptes import contrat as M4  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import coeur as TC  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402
from app.modules.filtres import contrat as F  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

b = KD.Bilan2()
run = CF.run          # rend (valeur, exception)
JOUR = CF.LE
EM = CF.EMETTEUR
DOSSIER = KD.EMETTEUR
COUT = CF.COUT


def comptes_un_axe(membres=("Instruments", "Therapeutics")):
    """Les comptes de la société fictive ventilés sur un axe qui ne fait pas de métiers (`dossier.axes_des_metiers`) :
    la carte demande la liste générique, et le scénario du dossier reste celui d'une seule demande."""
    return CF.comptes(membres, axe="segments")


def bon_debat(carte, i=1):
    d = carte.debats[i - 1]
    return {"question": d.question, "lignes": [list(x) for x in d.lignes], "propose": i}


def vue_recueil(statut=R.REPONDUE, **champs):
    """Les travaux de la collecte pour les demandes de la carte : tous au même statut (réglés par défaut)."""
    return R.VueTravaux({d.cle: {"cle": d.cle, "statut": statut, **champs}
                         for d in CDOS._collecte(EM, C.demandes_du_dossier(comptes_un_axe()))})


REGLEE = vue_recueil()
TOUT_LU = K.VueLecture()


async def etablir(depot, kd, *, modele, permis=True, echecs=0, comptes="defaut", recueil=REGLEE, lecture=TOUT_LU):
    return await C.etablir_au_dossier(depot, comptes=comptes_un_axe() if comptes == "defaut" else comptes,
                                      connaissance=kd, emetteur=EM, modele=modele, le=JOUR, releve_permis=permis,
                                      echecs=echecs, vue_recueil=recueil, vue_lecture=lecture)


def pas_de(v, envoi, recueil=REGLEE, envoi_recueil=None):
    return C.pas_carte("carte", v, envoi, vue_recueil=recueil,
                       envoi_recueil=R.Envoi() if envoi_recueil is None else envoi_recueil)


# ── Le dossier conduit par le déclencheur : le monde (partagé avec `check_carte_persist.py`) ────────

PROGRAMMES_PDF = (BACKEND / "checks" / "fixtures" / "connaissance" / "programmes_rvmd_2026-11.pdf").read_bytes()
INCONNUE_CARTE = "cdn.inconnu-carte.example"


class CollecteCarte(FDK.CollecteFiltres):
    """La collecte du dossier, dont les annonces importantes parlent aussi de ce que la société vend ; elle sait
    aussi ce que la carte demande (lot 3b) : la liste des programmes, un PDF réel sur le site de la société ET sa
    copie sur un hébergeur inconnu (source rencontrée) ; aucune présentation publiée depuis la clôture."""

    avec_lot3b = True   # coupé : ce que la carte demande n'existe pas (indisponible) — aucun document nouveau

    def sait(self, genre):
        return super().sait(genre) or genre in ("liste_des_programmes_ou_produits", "presentation_aux_investisseurs")

    async def chercher(self, appel):
        if appel.demande.sujet:   # une demande ciblée (lot 4) : notée à part ; rien de publié sur ce sujet
            self.sujets.append((appel.demande.genre, appel.demande.sujet))
            page = getattr(self, "trouvables", {}).get(appel.demande.sujet)
            if page is not None:   # lot 5b-2 : une page de la société sur ce sujet
                prov = R.Provenance(adaptateur="site_simule", adresse=f"https://{KD.SITE}/{page[0]}",
                                    identifiant=page[0], partie="page")
                return AD.Trouvaille(trouves=[AD.Trouve(prov, page[1], "text/html")], depense=CD.Depense(web_usd=0.004))
            return AD.Trouvaille(raison="rien_publie", detail=f"rien sur « {appel.demande.sujet} »")
        if appel.demande.genre == "liste_des_programmes_ou_produits" and not self.avec_lot3b:
            self.appels.append((appel.demande.genre, appel.demande.depuis))
            return AD.Trouvaille(raison="rien_publie", detail="aucune liste publiée")
        if appel.demande.genre == "liste_des_programmes_ou_produits":
            self.appels.append((appel.demande.genre, appel.demande.depuis))
            prov = lambda adr: R.Provenance(adaptateur="site_simule", adresse=adr, identifiant=adr, partie="page")  # noqa: E731
            return AD.Trouvaille(trouves=[
                AD.Trouve(prov(f"https://{KD.SITE}/pipeline.pdf"), PROGRAMMES_PDF, "application/pdf"),
                AD.Trouve(prov(f"https://{INCONNUE_CARTE}/pipeline.pdf"), PROGRAMMES_PDF + b"\n%copie", "application/pdf")],
                depense=CD.Depense(web_usd=0.008))
        if appel.demande.genre == "presentation_aux_investisseurs":
            self.appels.append((appel.demande.genre, appel.demande.depuis))
            return AD.Trouvaille(raison="rien_publie", detail="aucune présentation depuis la clôture")
        if appel.demande.genre != FDK.ANNONCES:
            return await super().chercher(appel)
        self.appels.append((appel.demande.genre, appel.demande.depuis))
        corps = "".join(f"<p>{x}</p>" for x in CF.ANNUEL[1:] + CF.COMMUNIQUE[1:] + [FDK.PHRASE_CLAUSES])
        t = self._trouve("0000000000-26-000008", "communique", "2026-02-25",
                         f"<html><body><p>Fourth quarter results.</p>{corps}</body></html>".encode(), "text/html")
        return AD.Trouvaille(trouves=[t], depense=CD.Depense())


class sans_demandes:
    """Le référentiel de la carte sans demande à la collecte, le temps d'un scénario."""

    def __enter__(self):
        from app.modules.carte import coeur as CC
        ref = copy.deepcopy(C.referentiel())
        ref["dossier"]["demandes"] = []
        self.ancien, CC.referentiel = CC.referentiel, (lambda: copy.deepcopy(ref))
        return self

    def __exit__(self, *_):
        from app.modules.carte import coeur as CC
        CC.referentiel = self.ancien


def _collecte_carte(journal, avec_lot3b):
    c = CollecteCarte(journal)
    c.avec_lot3b = avec_lot3b
    c.sujets = []
    return c


async def monde_carte(lecteur_carte, cartes=None, avec_lot3b=True):
    """`avec_lot3b` coupé : les documents que la carte demande n'existent pas. Sert aux scénarios d'un dossier
    TERMINÉ que l'on relit ([L]) : sinon les documents arrivés pour la carte changent aussi la clé de lecture des
    filtres, qui se relisent et rouvrent la carte par dépendance (règle des filtres : point ouvert, 00-REPRISE),
    et le scénario ne prouverait plus que la carte se rouvre d'elle-même."""
    journal = []
    ed, rd, kd, td = E.DepotMemoire(), R.DepotMemoire(), K.DepotMemoire(), T.DepotMemoire()
    chef = CD.RangementMemoire()
    await E.etablir_fiche(ed, DOSSIER, raison_sociale="Fictive Dossier Corp", auteur=E.UTILISATEUR,
                          motif="ouverture", le="2026-12-01", lieux=[("site", KD.SITE)])
    monde = T.Monde(etude=td, chef=chef, emetteurs=ed, recueil=rd, connaissance=kd,
                    outils=Outils([_collecte_carte(journal, avec_lot3b)]), evaluateur=Evaluateur(),
                    transaction=transaction_memoire(chef, ed, rd, kd), comptes=M4.DepotMemoire(),
                    filtres=F.DepotMemoire(), lecteur_filtres=FDK.Lecteur(journal),
                    cartes=C.DepotMemoire() if cartes is None else cartes,
                    lecteur_carte=lecteur_carte)
    await T.mettre_a_l_etude(monde, DOSSIER, par="gerant", motif="initiation", le=JOUR)
    return monde


async def etat(monde):
    return CD.lire_etat(await monde.chef.ouvrir(DOSSIER), DOSSIER)


async def jusqu_a(monde, motif, n=14):
    for _ in range(n):
        await T.passer(monde, DOSSIER, le=JOUR)
        e = await etat(monde)
        if e.arret is not None and e.arret.motif == motif:
            return e
    return await etat(monde)


def depense_carte(e):
    d = dict(e.depense_par_pas).get("carte")
    return round(d.total_usd if isinstance(d, CD.Depense) else float(d or 0.0), 6)


def _corps() -> None:
    # ── [S] relecture à l'identique ─────────────────────────────────────────────────────────────────
    async def s_identique():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        v = await etablir(depot, kd, modele=CF.Simule())
        relue = await C.carte_en_vigueur(depot, EM)
        return v, relue
    r, _ = run(s_identique())
    v, relue = r if r else (None, None)
    ok = v is not None and v.rangee is not None and relue is not None
    b.check(ok and relue.carte == v.rangee.carte and relue.relecture == v.rangee.relecture
            and relue.carte.statut_lecture == C.LUE and relue.carte.elements and relue.relecture is not None,
            "[S] la carte rangée, avec sa relecture, est relue telle qu'établie", f"{v and v.erreur}")
    b.check(ok and relue.empreinte == RG.empreinte(relue.carte, relue.relecture) == v.rangee.empreinte,
            "[S] l'empreinte relue est celle de la carte et de sa relecture")

    # ── [R] relevée une fois ────────────────────────────────────────────────────────────────────────
    async def s_une_fois():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        m = CF.Simule()
        await etablir(depot, kd, modele=m)
        n1 = len(m.appels)
        v2 = await etablir(depot, kd, modele=m)
        n2 = len(m.appels)
        r_dossier = copy.deepcopy(C.referentiel())
        r_dossier["dossier"]["motif_min"] = 25
        cle_a = await CDOS.cle_de_releve(kd, EM, comptes_un_axe())
        cle_dossier = await CDOS.cle_de_releve(kd, EM, comptes_un_axe(), r_dossier)
        r_ecran = copy.deepcopy(C.referentiel())
        r_ecran["ecran"]["lignes_autour"] = int(r_ecran["ecran"]["lignes_autour"]) + 3
        r_ecran["version"] = r_ecran["version"] + "-essai"
        cle_ecran = await CDOS.cle_de_releve(kd, EM, comptes_un_axe(), r_ecran)
        r_lecture = copy.deepcopy(C.referentiel())
        r_lecture["lecture"]["passages_max"] = int(r_lecture["lecture"]["passages_max"]) + 1
        cle_lecture = await CDOS.cle_de_releve(kd, EM, comptes_un_axe(), r_lecture)
        cle_comptes = await CDOS.cle_de_releve(kd, EM, comptes_un_axe(("Instruments",)))
        lec, lignes = CF.lecture_m3("doc-communique-2", "annonces_importantes", "2026-12-01",
                                    ["Communiqué fictif deux.", "Our products include the Zeta Analyzer 3."])
        await kd.ranger_lecture(lec, lignes)
        v3 = await etablir(depot, kd, modele=m)
        return (n1, n2, v2, cle_a, cle_dossier, cle_ecran, cle_lecture, cle_comptes, v3, len(m.appels),
                await depot.cartes(EM), [a[0] for a in m.appels[:n1]])
    r, _ = run(s_une_fois())
    if r:
        n1, n2, v2, cle_a, cle_dossier, cle_ecran, cle_lecture, cle_comptes, v3, n3, cartes, quoi_r = r
        b.check(n1 > 0 and quoi_r[-1] == "relecture" and quoi_r.count("relecture") == 1
                and {"metiers", "inventaire", "classement", "listes"} <= set(quoi_r),
                "[R] un relevé : les lectures du parcours et le relecteur, dans la même étape", f"{quoi_r}")
        b.check(n2 == n1 and v2.a_jour and len(cartes) == 2,
                "[R] mêmes documents, mêmes comptes, même méthode : rien n'est relu", f"{n1} {n2}")
        b.check(cle_dossier == cle_a, "[R] la section de la validation ne change pas la clé de relevé")
        b.check(cle_ecran == cle_a, "[R] l'écran et le numéro de version ne changent pas la clé de relevé (lot 3c)")
        b.check(cle_lecture != cle_a and cle_comptes != cle_a,
                "[R] une méthode de relevé ou des segments publiés changés : la clé change")
        b.check(n3 > n1 and v3.a_jour and v3.rangee.rang == cartes[-1]["rang"],
                "[R] un document lu de plus : relevée de nouveau, la nouvelle carte en vigueur", f"{n3} {cartes}")
    else:
        b.check(False, "[R] le scénario du relevé unique a planté")

    # ── [P] permis, comptes, modèle, passages ───────────────────────────────────────────────────────
    async def s_permis():
        kd = await CF.depot_fictif()
        m = CF.Simule()
        d1 = C.DepotMemoire()
        non_permis = await etablir(d1, kd, modele=m, permis=False)
        sans_comptes = await etablir(d1, kd, modele=m, comptes=None)
        d2 = C.DepotMemoire()
        sans_modele = await etablir(d2, kd, modele=None)
        d3, vide = C.DepotMemoire(), await CF.depot_fictif(avec_documents=False)
        sans_passage = await etablir(d3, vide, modele=None)
        return (non_permis, sans_comptes, len(m.appels), await d1.cartes(EM), sans_modele, await d2.cartes(EM),
                sans_passage, await d3.cartes(EM))
    r, _ = run(s_permis())
    if r:
        non_permis, sans_comptes, appels, c1, sans_modele, c2, sans_passage, c3 = r
        b.check(appels == 0 and not c1 and non_permis.attente and "non permis" in non_permis.attente
                and not non_permis.a_jour,
                "[P] relevé non permis : aucun appel, rien de rangé, l'attente dite", f"{non_permis}")
        b.check(sans_comptes.attente and "comptes" in sans_comptes.attente,
                "[P] sans comptes de M4 : la carte attend", f"{sans_comptes}")
        b.check(sans_modele.sans_modele and not c2 and not sans_modele.a_jour,
                "[P] sans modèle : la carte attend, la panne dite, rien de rangé", f"{sans_modele}")
        b.check(not sans_passage.sans_modele and sans_passage.a_jour and len(c3) == 1
                and sans_passage.rangee.carte.statut_lecture == C.SANS_PASSAGE
                and sans_passage.rangee.relecture is None,
                "[P] sans passage : aucun appel, la carte vide rangée et dite", f"{sans_passage}")
    else:
        b.check(False, "[P] le scénario des permissions a planté")

    # ── [E] échecs ──────────────────────────────────────────────────────────────────────────────────
    async def s_echec():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        m = CF.Simule(echec=CF.EchecAvecDepense("le fournisseur ne répond plus"))
        v1 = await etablir(depot, kd, modele=m)
        envoi = C.EnvoiCarte(EM)
        pas = pas_de(v1, envoi)
        r1 = pas.executer(CD.Contexte(EM))
        r2 = pas.executer(CD.Contexte(EM))       # l'automate rejoue le pas dans le même passage
        v2 = await etablir(depot, kd, modele=m, echecs=1)
        v3 = await etablir(depot, kd, modele=m, echecs=2)
        relecteur_en_panne = CF.Simule(echec=CF.EchecAvecDepense("relecteur muet"), echec_sur="relecture")
        d2 = C.DepotMemoire()
        v4 = await etablir(d2, kd, modele=relecteur_en_panne)
        return v1, r1, r2, envoi, v2, v3, len(await depot.cartes(EM)), v4
    r, _ = run(s_echec())
    if r:
        v1, r1, r2, envoi, v2, v3, n, v4 = r
        b.check(v1.rangee and v1.rangee.carte.statut_lecture == C.EN_ECHEC and v1.echec
                and abs(v1.rangee.depense().modeles_usd - 0.002) < 1e-9,
                "[E] modèle en échec : la carte rangée en échec, sa dépense comptée", f"{v1}")
        b.check(r1.issue == CD.ECHEC and "carte en échec" in r1.motif and abs(r1.depense.modeles_usd - 0.002) < 1e-9
                and r2.issue == CD.EN_COURS and r2.depense.total_usd == 0 and envoi.declarees == [v1.rangee.rang],
                "[E] l'échec rendu une fois, sa dépense déclarée une fois, même si le pas est rejoué", f"{r1} {r2}")
        b.check(v2.rangee.rang != v1.rangee.rang and n == 2 and v3.rangee.rang == v2.rangee.rang,
                "[E] relevée de nouveau après un échec, plus après deux", f"{n}")
        b.check(v4.rangee and v4.rangee.carte.statut_lecture == C.LUE and v4.echec and "relecteur" in v4.echec
                and not v4.a_jour,
                "[E] un relecteur en échec met l'étape en échec (la carte payée est gardée)", f"{v4}")
    else:
        b.check(False, "[E] le scénario des échecs a planté")

    # ── [D] le pas ──────────────────────────────────────────────────────────────────────────────────
    async def s_pas():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        m_pas = CF.Simule()
        v = await etablir(depot, kd, modele=m_pas)
        envoi = C.EnvoiCarte(EM)
        pas = pas_de(v, envoi)
        r1, r2 = pas.executer(CD.Contexte(EM)), pas.executer(CD.Contexte(EM))
        await C.ranger_envoi(depot, envoi)
        v_apres = await etablir(depot, kd, modele=CF.Simule())
        # Fictinib relevé sous un métier que la carte n'a pas : il reste sans métier (règle de l'étape 4).
        incomplet = CF.Simule(inventaire=[x if x["nom"] != "Fictinib" else {**x, "metier": "Devices"}
                                          for x in CF.INVENTAIRE])
        d2 = C.DepotMemoire()
        vi = await etablir(d2, kd, modele=incomplet)
        ri = pas_de(vi, C.EnvoiCarte(EM)).executer(CD.Contexte(EM))
        return v, r1, r2, v_apres, ri, len(m_pas.appels)
    r, _ = run(s_pas())
    if r:
        v, r1, r2, v_apres, ri, n_pas = r
        total = v.rangee.depense().modeles_usd if v.rangee else -1
        b.check(abs(total - n_pas * COUT) < 1e-9 and abs(r1.depense.modeles_usd - total) < 1e-9
                and r2.depense.total_usd == 0 and not v_apres.a_declarer,
                "[D] la dépense de la carte et du relecteur déclarée une fois (rejeu et passage suivant compris)",
                f"{total} {r1.depense} {r2.depense}")
        b.check(r1.issue in (CD.FAIT, CD.INDISPONIBLE) and "ligne(s)" in (r1.motif or "") and "relecteur" in r1.motif,
                "[D] le pas dit la carte : lignes, traitements, débats, remarques du relecteur", f"{r1}")
        b.check(ri.issue == CD.INDISPONIBLE and "sans métier" in ri.motif and "Fictinib" in ri.motif,
                "[D] un élément sans métier : « indisponible », l'élément nommé", f"{ri}")
        complet = v.rangee and not v.rangee.carte.non_classes() and not v.rangee.carte.non_couverts()
        b.check(complet and r1.issue == CD.FAIT, "[D] tout couvert et classé : « fait »", f"{r1}")
    else:
        b.check(False, "[D] le scénario du pas a planté")

    # ── [V] votre validation ────────────────────────────────────────────────────────────────────────
    async def s_validation():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        v = await etablir(depot, kd, modele=CF.Simule())
        c = v.rangee
        ligne_ok = [list(c.carte.elements[0].cle())]
        ligne_mod = [list(c.carte.lignes()[0][0])]
        inv_ok = [list(next(e.cle() for e in c.carte.elements if e.traitement != C.LIGNE_PROPRE))]
        bon = dict(carte=c.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR)
        refus = {}
        cas = {
            "signée du système": {**bon, "auteur": "systeme", "debats": [bon_debat(c.carte)]},
            "sans motif": {**bon, "motif": "ok", "debats": [bon_debat(c.carte)]},
            "carte refaite depuis": {**bon, "carte": "0" * 64, "debats": [bon_debat(c.carte)]},
            "aucun débat": {**bon, "debats": []},
            "trop de débats": {**bon, "debats": [{"question": f"q{i}", "lignes": ligne_ok} for i in range(4)]},
            "ligne inconnue": {**bon, "debats": [{"question": "q", "lignes": [["Inconnu", ""]]}]},
            "débat proposé inconnu": {**bon, "debats": [{"question": "q", "lignes": ligne_ok, "propose": 9}]},
            "question vide": {**bon, "debats": [{"question": " ", "lignes": ligne_ok}]},
            # contrat 2.1.0 : les axes de suivi retenus
            "axe hors des lignes": {**bon, "debats": [bon_debat(c.carte)],
                                    "axes": [{"nom": "x", "parametre": "p", "lignes": [["Inconnu", ""]]}]},
            "axe sur un élément de l'inventaire": {**bon, "debats": [bon_debat(c.carte)],
                                                   "axes": [{"nom": "x", "parametre": "p", "lignes": inv_ok}]},
            "axe sans paramètre": {**bon, "debats": [bon_debat(c.carte)],
                                   "axes": [{"nom": "x", "parametre": " ", "lignes": ligne_mod}]},
            "axe proposé inconnu": {**bon, "debats": [bon_debat(c.carte)],
                                    "axes": [{"nom": "x", "parametre": "p", "lignes": ligne_mod, "propose": 9}]},
        }
        ranges_par_refus = 0
        for quoi, k in cas.items():
            # sur une copie : un refus manqué ne fausse pas la suite du scénario (lot C ter : une validation rangée
            # à tort y ferait exiger la reconduction de ses débats) ; ce qu'elle aurait rangé est compté
            d = copy.deepcopy(depot)
            try:
                await C.valider(d, EM, **k)
                refus[quoi] = None
            except C.ValidationRefusee as exc:
                refus[quoi] = str(exc)
            ranges_par_refus += len(await d.validations(EM))
        avant = ranges_par_refus + len(await depot.validations(EM))
        mien = {"question": "Omega Diagnostics se conclura-t-il au premier semestre ?",
                "lignes": [["Omega Diagnostics", ""]]}
        a0 = c.carte.axes[0]
        axes = [{"nom": a0.nom, "parametre": a0.parametre, "angle": a0.angle, "effet": a0.effet,
                 "lignes": [list(k) for k in a0.lignes], "propose": 1}] + \
               [{"nom": f"axe {i}", "parametre": "p", "lignes": ligne_mod} for i in range(5)]
        val = await C.valider(depot, EM, **bon, debats=[bon_debat(c.carte), mien], axes=axes)
        en_vigueur = await C.validation_en_vigueur(depot, EM)
        ecran1 = await C.vue_ecran(depot, EM)
        # une carte non lue ne se valide pas
        d2 = C.DepotMemoire()
        ve = await etablir(d2, kd, modele=CF.Simule(echec=RuntimeError("panne")))
        try:
            await C.valider(d2, EM, carte=ve.rangee.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                            le=JOUR, debats=[{"question": "q", "lignes": ligne_ok}])
            non_lue = None
        except C.ValidationRefusee as exc:
            non_lue = str(exc)
        # la carte refaite : l'écran dit que la validation porte sur une autre carte
        lec, lignes = CF.lecture_m3("doc-communique-3", "annonces_importantes", "2026-12-02",
                                    ["Communiqué fictif trois.", "Our products include the Zeta Analyzer 4."])
        await kd.ranger_lecture(lec, lignes)
        await etablir(depot, kd, modele=CF.Simule())
        ecran2 = await C.vue_ecran(depot, EM)
        return refus, avant, val, en_vigueur, ecran1, non_lue, ecran2
    r, _ = run(s_validation())
    if r:
        refus, avant, val, en_vigueur, ecran1, non_lue, ecran2 = r
        b.check(refus and all(refus.values()) and avant == 0,
                "[V] système, sans motif, carte refaite, débats hors bornes, ligne inconnue, débat proposé inconnu, "
                "question vide ; axe hors des lignes, sur l'inventaire, sans paramètre, proposé inconnu : refusés et "
                "nommés, rien de rangé", f"{refus}")
        b.check(len(val.axes) == 6 and val.axes[0].origine == C.DEBAT_PROPOSE and val.axes[0].piece is not None
                and val.axes[1].origine == C.DEBAT_DU_GERANT and val.axes[1].piece is None,
                "[V] les axes retenus : sans plafond, un proposé garde sa pièce, le vôtre n'en a pas", f"{val.axes}")
        arr = ecran1["carte"]["arrivees"]
        b.check(ecran1["carte"]["arbre"] and arr and len(arr) == len(ecran1["carte"]["carte"]["debats"])
                and all(a["lignes"] for a in arr),
                "[V] l'écran reçoit le tableau des lignes et, par débat, son point d'arrivée appliqué", 
                f"{ecran1['carte'].get('arrivees')}")
        b.check(non_lue and "pas lue" in non_lue, "[V] une carte non lue ne se valide pas", f"{non_lue}")
        b.check(val.debats[0].origine == C.DEBAT_PROPOSE and val.debats[0].piece is not None
                and val.debats[1].origine == C.DEBAT_DU_GERANT and val.debats[1].piece is None,
                "[V] un débat proposé garde sa pièce ; le vôtre n'en a pas", f"{val.debats}")
        b.check(en_vigueur == val and ecran1["validation_en_vigueur"]["sur_la_carte_en_vigueur"] is True,
                "[V] la validation est en vigueur, sur la carte en vigueur", f"{ecran1['validation_en_vigueur']}")
        b.check(ecran2["validation_en_vigueur"]["sur_la_carte_en_vigueur"] is False and len(ecran2["cartes"]) == 2,
                "[V] la carte refaite : l'écran dit que la validation porte sur la précédente", f"{ecran2['cartes']}")
    else:
        b.check(False, "[V] le scénario de la validation a planté")

    # ── [C] vos corrections (contrat 2.2.0, lot 5a) ─────────────────────────────────────────────────────
    async def s_corrections():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        c = (await etablir(depot, kd, modele=CF.Simule())).rangee
        k = {r.nom: list(r.cle) for r in c.carte.arbre()}
        bon = dict(carte=c.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR,
                   debats=[bon_debat(c.carte)])
        g1 = {"genre": C.RENOMMER, "ligne": k["Hospital Laboratories"], "noms": ["Hôpitaux"],
              "qualification": C.CAUSE_DE_METHODE}
        g2 = {"genre": C.RENOMMER, "ligne": k["Therapeutics"], "noms": ["Pharma"], "qualification": C.PROPRE_AU_DOSSIER}
        refus = {}
        for quoi, gs in {
                "sans qualification": [{**g1, "qualification": ""}],
                "qualification inconnue": [{**g1, "qualification": "autre"}],
                "ligne absente": [{**g1, "ligne": ["disparue", ""]}],
                "correction sans effet": [{**g1, "noms": ["Hospital Laboratories"]}],
                "clé mal formée": [{**g1, "ligne": "Hospital Laboratories"}],
                "champ inconnu": [{**g1, "pourquoi": "x"}]}.items():
            try:      # sur une copie : un refus manqué ne fausse pas la suite du scénario
                await C.valider(copy.deepcopy(depot), EM, **bon, gestes=gs)
                refus[quoi] = None
            except C.ValidationRefusee as exc:
                refus[quoi] = str(exc)
        rien = len(await depot.validations(EM))
        ap = await C.apercu(depot, EM, carte=c.empreinte, gestes=[{**g1, "qualification": ""}, g2,
                                                                  {**g1, "ligne": ["disparue", ""]}])
        try:
            await C.apercu(depot, EM, carte="0" * 64, gestes=[g1])
            ap_refaite = None
        except C.ValidationRefusee as exc:
            ap_refaite = str(exc)
        rien_ap = len(await depot.validations(EM))
        v1 = await C.valider(depot, EM, **bon, gestes=[g1, g2])
        ecran1 = await C.vue_ecran(depot, EM)
        # relevée de nouveau sur un nouveau document : la société présente désormais Instruments comme Diagnostics,
        # en bloc (lot C ter : un découpage validé n'est reconduit que si la présentation n'a pas changé) —
        # « Hospital Laboratories » n'est plus une ligne, la correction n° 1 est en conflit, la n° 2 s'applique encore
        renomme = "Our Instruments segment is now reported as Diagnostics."
        lec, lignes = CF.lecture_m3("doc-communique-3", "annonces_importantes", "2026-12-02",
                                    ["Communiqué fictif trois.", "Our products include the Zeta Analyzer 4.", renomme])
        await kd.ranger_lecture(lec, lignes)
        metiers = [{**CF.METIERS[0], "nom": "Diagnostics", "phrase": renomme}, CF.METIERS[1]]
        bloc = [{**CF.DECOUPAGE[0], "nom": "Diagnostics", "decoupage": "bloc", "sous_marches": []}, CF.DECOUPAGE[1]]
        c2 = (await etablir(depot, kd, modele=CF.Simule(metiers=metiers, decoupage=bloc))).rangee
        ecran2 = await C.vue_ecran(depot, EM)
        bon2 = {**bon, "carte": c2.empreinte,   # ses débats proposés visaient des lignes disparues : le vôtre
                "debats": [{"question": "Diagnostics en bloc tient-il ?", "lignes": [list(c2.carte.lignes()[0][0])]}]}
        tranche = {}
        for quoi, kw in {"rien repris": dict(gestes=[]),
                         "le conflit ni repris ni abandonné": dict(gestes=[g2]),
                         "abandon hors des corrections précédentes": dict(gestes=[g2], abandons=[1, 3])}.items():
            try:
                await C.valider(copy.deepcopy(depot), EM, **bon2, **kw)
                tranche[quoi] = None
            except C.ValidationRefusee as exc:
                tranche[quoi] = str(exc)
        try:
            # lot C ter : le débat de la validation précédente visait des lignes disparues — abandonné par vous
            v2 = await C.valider(depot, EM, **bon2, gestes=[g2], abandons=[1], abandons_debats=[1])
        except C.ValidationRefusee as exc:   # un résultat, comparé ci-dessous — pas un plantage
            v2 = str(exc)
        ecran3 = await C.vue_ecran(depot, EM)
        return refus, rien, v1, ecran1, ecran2, tranche, v2, ecran3, c.carte, ap, ap_refaite, rien_ap
    r, _ = run(s_corrections())
    if r:
        refus, rien, v1, ecran1, ecran2, tranche, v2, ecran3, carte1, ap, ap_refaite, rien_ap = r
        b.check([x["sort"] for x in ap["sorts"]] == [C.APPLIQUE, C.APPLIQUE, C.CONFLIT]
                and "Hôpitaux" in [x["nom"] for x in ap["arbre"]] and ap_refaite and rien_ap == 0,
                "[C] l'aperçu : vos corrections en cours rejouées par le serveur (qualification pas encore exigée), "
                "chacune avec son sort ; sur une carte refaite, refusé ; rien d'écrit", f"{ap} {ap_refaite}")
        b.check(refus and all(refus.values()) and rien == 0,
                "[C] correction sans qualification, qualification inconnue, ligne absente, sans effet, clé mal formée, "
                "champ inconnu : refusées et nommées, rien de rangé", f"{refus}")
        b.check([(g.geste.genre, g.qualification) for g in v1.gestes]
                == [(C.RENOMMER, C.CAUSE_DE_METHODE), (C.RENOMMER, C.PROPRE_AU_DOSSIER)]
                and S.depuis_dict(C.Validation, S.vers_dict(v1)) == v1,
                "[C] vos corrections sont rangées dans la validation, dans l'ordre, qualifiées, relues à l'identique",
                f"{v1.gestes}")
        ret1 = ecran1["carte"]["retenue"]
        noms1 = [x["nom"] for x in ret1["arbre"]]
        b.check("Hôpitaux" in noms1 and "Pharma" in noms1 and ret1["conflits"] == 0,
                "[C] la carte retenue = la carte relevée + vos corrections", f"{ret1}")
        m = ecran1["carte"]["mesure"]
        b.check(m == {"corrections": 2, "propres_au_dossier": 1, "causes_de_methode": 1,
                      "lignes": len(carte1.arbre()), "lignes_touchees_par_la_methode": 1,
                      "part_methode": round(1 / len(carte1.arbre()), 4)},
                "[C] la mesure : corrections par qualification, part des lignes touchées par une cause de méthode",
                f"{m}")
        ret2 = ecran2["carte"]["retenue"]
        b.check([x["sort"] for x in ret2["sorts"]] == [C.CONFLIT, C.APPLIQUE] and ret2["conflits"] == 1
                and "absente" in ret2["sorts"][0]["motif"] and ecran2["carte"]["mesure"] is None
                and "Pharma" in [x["nom"] for x in ret2["arbre"]],
                "[C] carte relevée de nouveau : vos corrections rejouées, le conflit nommé, la suivante appliquée ; "
                "pas de mesure tant que la nouvelle carte n'est pas validée", f"{ret2} {ecran2['carte']['mesure']}")
        b.check(all(tranche.values()) and "n° 1" in tranche["le conflit ni repris ni abandonné"]
                and "n° 2" in tranche["rien repris"],
                "[C] une correction précédente ni reprise ni abandonnée fait refuser la validation, nommée (jamais "
                "perdue en silence)", f"{tranche}")
        b.check(not isinstance(v2, str) and v2.abandons == (1,) and [g.geste.noms for g in v2.gestes] == [("Pharma",)]
                and ecran3["carte"]["retenue"]["conflits"] == 0 and (ecran3["carte"]["mesure"] or {}).get("corrections") == 1,
                "[C] le conflit tranché (abandonné), la correction reprise : validation rangée, plus de conflit",
                f"{v2} {ecran3['carte']['retenue']}")
    else:
        b.check(False, "[C] le scénario des corrections a planté")

    # ── [Q] ce que la carte demande à la collecte (lot 3b) ─────────────────────────────────────────────
    ref = C.referentiel()
    refus = []
    for mauvaise in ({"genre": "inconnu", "depuis": "", "motif": "m", "lecture": "entier"},
                     {"genre": "presentation_aux_investisseurs", "depuis": "", "motif": "m", "lecture": "entier"},
                     {"genre": "liste_des_programmes_ou_produits", "depuis": "cloture", "motif": "m", "lecture": "entier"},
                     {"genre": "liste_des_programmes_ou_produits", "depuis": "", "motif": " ", "lecture": "entier"}):
        r2 = copy.deepcopy(ref)
        r2["dossier"]["demandes"] = [mauvaise]
        try:
            CDOS._demandes_du_referentiel(r2)
            refus.append(None)
        except C.ReferentielInvalide as exc:
            refus.append(str(exc))
    r2 = copy.deepcopy(ref)
    r2["dossier"]["demandes"] = [ref["dossier"]["demandes"][1]] * 2
    try:
        CDOS._demandes_du_referentiel(r2)
        refus.append(None)
    except C.ReferentielInvalide as exc:
        refus.append(str(exc))
    b.check(all(refus), "[Q] une demande mal formée est refusée au référentiel (genre inconnu de la collecte, « depuis » "
                        "contraire à l'étendue du genre, motif vide, genre demandé deux fois)", f"{refus}")
    genres = {x["genre"]: x["depuis"] for x in ref["dossier"]["demandes"]}
    b.check(genres == {"presentation_aux_investisseurs": "cloture", "liste_des_programmes_ou_produits": ""},
            "[Q] la carte demande la présentation aux investisseurs depuis la clôture et la liste des programmes ou "
            "produits (question 4 → a)", f"{genres}")
    b.check([d.genre for d in C.demandes_du_dossier(comptes_un_axe())] == ["liste_des_programmes_ou_produits"],
            "[Q] sans clôture connue, rien n'est demandé « depuis » : la présentation n'est pas demandée",
            f"{C.demandes_du_dossier(comptes_un_axe())}")

    # ── [M] la recherche ciblée (lot 4, référentiel 1.9.0) : une demande par métier publié, puis les manques ────────
    from types import SimpleNamespace as NS

    def comptes_seg(*axes_membres):
        dec = [NS(axe=a, membres=tuple(ms)) for a, ms in axes_membres]
        return NS(ventilation=NS(cellules=[], decoupages=dec))
    deux = comptes_seg(("secteurs", ["Laboratoires", "Hôpitaux"]), ("geographie", ["France", "Japon"]))
    b.check(CDOS.metiers(deux) == ("Laboratoires", "Hôpitaux"),
            "[M] les métiers : les membres des axes de métier, jamais la géographie", f"{CDOS.metiers(deux)}")
    b.check(CDOS.metiers(comptes_seg(("secteurs", ["Seul"]), ("geographie", ["France", "Japon"]))) == ()
            and CDOS.metiers(comptes_seg(("secteurs", ["Alpha"]), ("activites", ["alpha"]))) == (),
            "[M] un seul métier (ou deux fois le même nom) : la société n'a qu'un métier, rien de ciblé")
    six = comptes_seg(("secteurs", [f"Métier {x}" for x in "ABCDEF"]))
    b.check(len(CDOS.metiers(six)) == int(ref["dossier"]["metiers_max"]) and
            CDOS.metiers(comptes_seg(("secteurs", ["A1", "2024", "Bêta"]))) == ("A1", "Bêta"),
            "[M] au plus metiers_max métiers ; un nom sans lettre n'est pas un sujet", f"{CDOS.metiers(six)}")
    anc_cl = CDOS.m4.cloture
    CDOS.m4.cloture = lambda c: "2025-12-31"
    try:
        dd = CDOS.demandes_du_dossier(deux)
        d1 = CDOS.demandes_du_dossier(comptes_seg(("secteurs", ["Seul"])))
    finally:
        CDOS.m4.cloture = anc_cl
    b.check([(d.genre, d.depuis, d.sujet) for d in dd] ==
            [("presentation_aux_investisseurs", "2025-12-31", ""), ("liste_des_programmes_ou_produits", "", "Laboratoires"),
             ("liste_des_programmes_ou_produits", "", "Hôpitaux")] and all(d.motif for d in dd),
            "[M] plusieurs métiers : la présentation telle quelle, la liste demandée par métier", f"{dd}")
    b.check([(d.genre, d.sujet) for d in d1] == [("presentation_aux_investisseurs", ""),
                                                ("liste_des_programmes_ou_produits", "")],
            "[M] un seul métier : la demande générique", f"{d1}")
    b.check([x.sujet for x in CDOS._collecte("X", dd)] == ["", "Laboratoires", "Hôpitaux"],
            "[M] le sujet passe à la collecte")

    def rangee(version, noms):
        return NS(carte=NS(statut_lecture=C.LUE, version_referentiel=version,
                           non_couverts=lambda: [NS(nom=n) for n in noms]))
    v = str(ref["version"])
    manques = CDOS.demandes_des_manques([rangee("0.0.1", ["Ancien"]), rangee(v, ["Gamma", "gamma", "2025", "Delta"]),
                                        rangee(v, ["Epsilon"])])
    b.check([d.sujet for d in manques] == ["Gamma", "Delta"]
            and all(d.genre == "liste_des_programmes_ou_produits" and d.motif for d in manques),
            "[M] les manques : lus sur la PREMIÈRE carte lue sous la méthode en vigueur (pas une ancienne, pas la "
            "suivante), une fois chacun, un nom sans lettre écarté", f"{manques}")
    beaucoup = CDOS.demandes_des_manques([rangee(v, [f"Nom {x}" for x in "ABCDEFGHIJ"])])
    b.check(len(beaucoup) == int(ref["dossier"]["manques_max"]),
            "[M] au plus manques_max demandes de manques", f"{len(beaucoup)}")
    b.check(CDOS.demandes_des_manques([NS(carte=NS(statut_lecture=C.SANS_PASSAGE, version_referentiel=v,
                                                     non_couverts=lambda: [NS(nom="Zeta")]))]) == (),
            "[M] une carte sans lecture ne fait rien demander")
    refus_m = []
    for patch in (lambda r: r["dossier"]["demandes"][0].update(lecture="tout"),
                  lambda r: r["dossier"]["demandes"][0].update(par_metier=True),
                  lambda r: r["dossier"]["demandes"].append(dict(r["dossier"]["demandes"][1],
                                                                 genre="presentation_aux_investisseurs")),
                  lambda r: r["dossier"].update(metiers_max=0),
                  lambda r: r["dossier"].update(axes_des_metiers="secteurs")):
        r2 = copy.deepcopy(ref)
        patch(r2)
        try:
            CDOS._demandes_du_referentiel(r2)
            refus_m.append(None)
        except C.ReferentielInvalide as exc:
            refus_m.append(str(exc))
    b.check(all(refus_m), "[M] refusés au référentiel : une lecture inconnue, « par métier » sur un genre qui ne se "
                          "cherche pas sur un sujet, un second genre par métier, metiers_max nul, axes hors liste",
            f"{refus_m}")

    async def s_attend():
        kd = await CF.depot_fictif()
        rendus = {}
        for nom, recueil, lecture in (("jamais_lancee", R.VueTravaux({}), TOUT_LU),
                                      ("en_cours", vue_recueil(R.LANCEE), TOUT_LU),
                                      ("non_lu", REGLEE, K.VueLecture(documents=("e1", "e2"), lus=frozenset({"e1"}))),
                                      ("indisponible", vue_recueil(indisponible="rien_publie : rien"), TOUT_LU),
                                      ("echouee", vue_recueil(R.ECHOUEE, motif="panne"), TOUT_LU)):
            m, depot = CF.Simule(), C.DepotMemoire()
            v = await etablir(depot, kd, modele=m, recueil=recueil, lecture=lecture)
            rendus[nom] = (v, len(m.appels), len(await depot.cartes(EM)))
        return rendus
    r, _ = run(s_attend())
    r = r or {}
    att = {k: r[k] for k in ("jamais_lancee", "en_cours") if k in r}
    b.check(len(att) == 2 and all(v.attente.startswith("carte relevée après l'arrivée") and n == 0 and c == 0
                                  for v, n, c in att.values()),
            "[Q] la carte n'est pas relevée tant qu'une de ses demandes n'a pas répondu (aucun appel, rien de rangé)",
            f"{[(v.attente, n, c) for v, n, c in att.values()]}")
    v, n, c = r.get("non_lu", (None, -1, -1))
    b.check(v is not None and "mise en lecture de 1 document" in v.attente and n == 0 and c == 0,
            "[Q] ni tant qu'un document collecté n'est pas mis en lecture (sinon relevée deux fois, payée deux fois)",
            f"{v and v.attente} {n} {c}")
    b.check("indisponible" in r and r["indisponible"][1] > 0 and r["indisponible"][2] == 1,
            "[Q] une demande réglée (rendue, ou indisponible : nommée) laisse relever la carte", f"{r.get('indisponible')}")
    v, n, c = r.get("echouee", (None, -1, -1))
    b.check(v is not None and "relance de la collecte en échec" in v.attente and n == 0 and c == 0,
            "[Q] une demande en échec : la carte attend sa relance (sinon relevée sans le document, puis de nouveau)",
            f"{v and v.attente} {n} {c}")

    def issue(recueil, *, executer, envoi_recueil=None, v=None):
        vue = v if v is not None else C.VueCarte(EM, demandes=C.demandes_du_dossier(comptes_un_axe()))
        er = R.Envoi() if envoi_recueil is None else envoi_recueil
        pas = pas_de(vue, C.EnvoiCarte(EM), recueil, er)
        return (pas.executer if executer else pas.suivre)(CD.Contexte(EM)), er
    lance, er = issue(R.VueTravaux({}), executer=True)
    b.check(lance.issue == CD.EN_COURS and "liste_des_programmes_ou_produits" in lance.motif
            and "seule liste à jour" in lance.motif
            and [d.genre for d in er.a_lancer] == ["liste_des_programmes_ou_produits"],
            "[Q] le pas lance ses demandes (dans l'envoi de la collecte, rangé par l'appelant) et dit pourquoi",
            f"{lance} {er.a_lancer}")
    paye = vue_recueil(R.REPONDUE, depense={"modeles_usd": 0.0, "web_usd": 0.011})
    p1, er1 = issue(paye, executer=False)
    p2, _ = issue(R.VueTravaux({k: {**t, "declare": t["depense"]} for k, t in paye.travaux.items()}), executer=False)
    b.check(abs(p1.depense.web_usd - 0.011) < 1e-9 and p2.depense.total_usd == 0 and er1.declare,
            "[Q] la dépense web de ses demandes est déclarée une fois, par le détenteur de la collecte (G11)",
            f"{p1.depense} {p2.depense}")
    ech, _ = issue(vue_recueil(R.ECHOUEE, motif="registre muet"), executer=False)
    rel, er2 = issue(vue_recueil(R.ECHOUEE, motif="registre muet"), executer=True)
    b.check(ech.issue == CD.ECHEC and "registre muet" in ech.motif and rel.issue == CD.EN_COURS and er2.a_lancer,
            "[Q] une demande en échec : l'échec remonte au suivi ; à l'exécution du pas, relancée", f"{ech} {rel}")
    acte, _ = issue(vue_recueil(R.REPONDUE, acte_attendu="acte:homonyme"), executer=False)
    b.check(acte.issue == CD.ACTE_HUMAIN and acte.acte == "acte:homonyme",
            "[Q] une demande qui attend votre acte : le pas vous le rend", f"{acte}")

    async def s_indispo():
        depot, kd = C.DepotMemoire(), await CF.depot_fictif()
        recueil = vue_recueil(indisponible="rien_publie : la société ne publie pas de liste")
        v = await etablir(depot, kd, modele=CF.Simule(), recueil=recueil)
        return issue(recueil, executer=False, v=v)[0]
    ind, _ = run(s_indispo())
    b.check(ind is not None and ind.issue in (CD.INDISPONIBLE,) and "rien n'a répondu" in ind.motif
            and "ne publie pas de liste" in ind.motif and ind.motif.startswith("carte :"),
            "[Q] la carte relevée, un document demandé introuvable : « indisponible », la réserve le nomme ; le dossier "
            "continue", f"{ind}")

    # ── [B] [L] [K] le dossier, conduit par le déclencheur (monde : `monde_carte`, plus haut) ───────────
    async def s_bout():
        # Un nom écrit dans une énumération que la carte ne porte pas (la société acquise) : un manque à chercher.
        m = CF.Simule(listes=CF.LISTES + [(CF.COMMUNIQUE[4], ["Sigma Therapeutics"])])
        monde = await monde_carte(m)
        ordre_filtres = None     # au passage qui relève la carte, le tri des filtres était-il déjà fait ?
        for _ in range(14):
            faits_avant = (await etat(monde)).faits
            await T.passer(monde, DOSSIER, le=JOUR)
            if ordre_filtres is None and await monde.cartes.cartes(DOSSIER):
                ordre_filtres = "filtres" in faits_avant
            if (await etat(monde)).arret is not None and (await etat(monde)).arret.motif == CD.ARRET_ACTE_HUMAIN:
                break
        arret = await etat(monde)
        cartes = await monde.cartes.cartes(DOSSIER)
        c = await C.carte_en_vigueur(monde.cartes, DOSSIER)
        appels_arret = len(m.appels)
        for _ in range(2):
            await T.passer(monde, DOSSIER, le=JOUR)
        appels_apres = len(m.appels)
        try:
            await T.valider_carte(monde, DOSSIER, carte="f" * 64, auteur="gerant",
                                  motif="carte relue contre le rapport", le=JOUR, debats=[bon_debat(c.carte)])
            perimee = None
        except T.GesteRefuse as exc:
            perimee = str(exc)
        e_refus = await etat(monde)
        val = await T.valider_carte(monde, DOSSIER, carte=c.empreinte, auteur="gerant",
                                    motif="carte relue contre le rapport", le=JOUR, debats=[bon_debat(c.carte)])
        e_val = await etat(monde)
        fin = await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        declarees = await monde.cartes.declarees(DOSSIER)
        lot3b = {"collecte": [a for a in monde.outils.adaptateurs[0].appels if a[0] in (
                     "liste_des_programmes_ou_produits", "presentation_aux_investisseurs")],
                 "sujets": list(monde.outils.adaptateurs[0].sujets),
                 "manques": [e.nom for e in c.carte.non_couverts()] if c else None,
                 "lectures": [l for l in (await K.lire_connaissance(monde.connaissance, recueil_depot=monde.recueil,
                                                                    emetteurs_depot=monde.emetteurs,
                                                                    emetteur=DOSSIER)).lectures
                              if l.genre == "liste_des_programmes_ou_produits"],
                 "cle_carte": c.cle if c else "",
                 "cle_fin": await CDOS.cle_de_releve(monde.connaissance, DOSSIER,
                                                    (await M4.lire_comptes_classes(monde.comptes, DOSSIER)).comptes,
                                                    fiche=await E.lire_fiche(monde.emetteurs, DOSSIER)),
                 "motif_arret": dict(arret.motifs).get("carte", "") if hasattr(arret, "motifs") else "",
                 "evaluees": list(monde.evaluateur.appels),
                 "dep_evaluation": dict(fin.depense_par_pas).get(TC.referentiel()["pas"]["evaluation"]),
                 "ordre": [n for n in fin.faits]}
        return (arret, ordre_filtres, cartes, c, appels_arret, appels_apres, perimee, e_refus, val, e_val, fin,
                declarees, len(m.appels), [a[0] for a in m.appels], lot3b)
    r, _ = run(s_bout())
    if r:
        (arret, ordre_filtres, cartes, c, appels_arret, appels_apres, perimee, e_refus, val, e_val, fin, declarees,
         appels_fin, quoi, lot3b) = r
        b.check(arret.arret and arret.arret.motif == CD.ARRET_ACTE_HUMAIN and arret.arret.cle == "lecture:carte"
                and ordre_filtres and "carte" in arret.faits,
                "[B] après le tri des filtres, la carte relevée ; le dossier s'arrête pour votre relecture",
                f"{arret.arret} {arret.faits}")
        b.check(len(cartes) == 1 and c and c.carte.statut_lecture == C.LUE and c.carte.elements
                and c.relecture is not None and quoi[-1] == "relecture" and quoi.count("relecture") == 1
                and {"metiers", "inventaire", "classement", "listes"} <= set(quoi),
                "[B] une carte relevée et relue par le relecteur dans la même étape", f"{cartes} {quoi}")
        b.check(appels_apres == appels_arret == len(quoi) > 0,
                "[B] des passages de plus pendant l'attente ne relèvent rien", f"{appels_arret} {appels_apres}")
        b.check(abs(depense_carte(arret) - (appels_arret * COUT + 0.008)) < 1e-9 and len(declarees) == 1,
                "[B] la dépense de la carte déclarée au chef de dossier une fois — ses lectures et le web de ses "
                "demandes (G11)", f"{depense_carte(arret)}")
        b.check(perimee and "refaite" in perimee and "lecture:carte" not in e_refus.actes_accomplis,
                "[B] une validation sur une autre carte : refusée, l'acte n'est pas enregistré", f"{perimee}")
        b.check(val.auteur == "gerant" and "lecture:carte" in e_val.actes_accomplis,
                "[B] votre validation enregistre l'acte de relecture", f"{e_val.actes_accomplis}")
        b.check(fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and appels_fin == appels_arret,
                "[B] le dossier finit ; rien n'est relu", f"{fin.arret} {appels_fin}")
        col = dict(lot3b["collecte"])
        b.check(set(col) == {"liste_des_programmes_ou_produits", "presentation_aux_investisseurs"}
                and col["liste_des_programmes_ou_produits"] == "" and col["presentation_aux_investisseurs"]
                and len(lot3b["collecte"]) == 2,
                "[Q] bout en bout : la carte demande ses documents une fois chacun, la présentation depuis la clôture",
                f"{lot3b['collecte']}")
        man = lot3b["manques"]
        b.check(man and sorted(x for _, x in lot3b["sujets"]) == sorted(set(man))
                and all(g == "liste_des_programmes_ou_produits" for g, _ in lot3b["sujets"]),
                "[M] bout en bout : chaque nom publié que la première carte ne couvre pas est demandé une fois, en "
                "recherche ciblée, dans le pas même où la carte a été relevée", f"{lot3b['sujets']} {man}")
        lus = lot3b["lectures"]
        b.check(len(lus) == 2 and all(l.statut == K.LUE and l.pages == ((1, 1),) for l in lus),
                "[Q] bout en bout : le PDF des programmes est collecté brut et mis en lecture (M3, page gardée)",
                f"{[(l.adresse, l.statut, l.detail, l.pages) for l in lus]}")
        b.check(len(cartes) == 1 and lot3b["cle_carte"] == lot3b["cle_fin"],
                "[Q] bout en bout : la carte est relevée UNE fois, sur les documents demandés déjà lus (sa clé est celle "
                "de la fin du dossier)", f"{len(cartes)}")
        b.check(INCONNUE_CARTE in lot3b["evaluees"] and lot3b["evaluees"].count(INCONNUE_CARTE) == 1,
                "[Q] bout en bout (B6) : la source inconnue rencontrée par la demande de la carte est jugée, une fois",
                f"{lot3b['evaluees']}")
        dep = lot3b["dep_evaluation"]
        total = dep.total_usd if isinstance(dep, CD.Depense) else float(dep or 0.0)
        b.check(abs(total - 0.01 * len(lot3b["evaluees"])) < 1e-9 and lot3b["ordre"].index("carte") < lot3b["ordre"].index(TC.referentiel()["pas"]["evaluation"]),
                "[Q] bout en bout (G11) : son jugement est déclaré au dossier — le suivi de l'évaluation passe après "
                "la carte", f"{dep} {lot3b['ordre']} {lot3b['evaluees']}")
    else:
        b.check(False, "[B] le scénario bout en bout a planté")

    async def s_ordre():
        m = CF.Simule()
        monde = await monde_carte(m)
        for _ in range(14):
            faits_avant = (await etat(monde)).faits
            await T.passer(monde, DOSSIER, le=JOUR)
            if await monde.cartes.cartes(DOSSIER):
                return "filtres" in faits_avant
        return None
    with sans_demandes():
        r, _ = run(s_ordre())
    b.check(r is True, "[B] sans demande à la collecte aussi, la carte n'est relevée qu'après le tri des filtres "
                       "(avec ses demandes, elle attend de toute façon leurs documents, lancés par son pas)", f"{r}")

    async def s_coupe():
        with relecture(carte=False):
            monde = await monde_carte(CF.Simule())
            fin = await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        return fin
    r, _ = run(s_coupe())
    b.check(r and r.arret and r.arret.motif == CD.ARRET_PARCOURS_TERMINE and "lecture:carte" not in r.actes_accomplis,
            "[B] l'interrupteur `carte` coupé : le dossier finit seul (cible : l'autonomie)", f"{r and r.arret}")

    async def s_relire():
        m = CF.Simule()
        monde = await monde_carte(m, avec_lot3b=False)
        e = await jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        c = await C.carte_en_vigueur(monde.cartes, DOSSIER)
        await T.valider_carte(monde, DOSSIER, carte=c.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                              le=JOUR, debats=[bon_debat(c.carte)])
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        n_avant = len(m.appels)
        ref_etude = copy.deepcopy(dict(TC.referentiel()))
        ref_etude["relire_dossier_termine"] = True
        ref_carte = copy.deepcopy(C.referentiel())
        ref_carte["lecture"]["passages_max"] = int(ref_carte["lecture"]["passages_max"]) + 1
        from app.modules.carte import coeur as CC
        anc_t, anc_c = TC.referentiel, CC.referentiel
        TC.referentiel, CC.referentiel = (lambda: ref_etude), (lambda: copy.deepcopy(ref_carte))
        try:
            await T.passer(monde, DOSSIER, le=JOUR)
            e2 = await etat(monde)
        finally:
            TC.referentiel, CC.referentiel = anc_t, anc_c
        return n_avant, len(m.appels), e2, await monde.cartes.declarees(DOSSIER)
    r, _ = run(s_relire())
    if r:
        n_avant, n_apres, e2, declarees = r
        rouvert = [l for l in e2.journal if l.pas == "carte" and l.evenement == "pas_rouvert"]
        b.check(n_apres > n_avant and rouvert and len(declarees) == 2,
                "[L] méthode changée, interrupteur allumé : la carte relevée de nouveau, le pas rouvert, la dépense "
                "déclarée", f"{n_avant} {n_apres} {rouvert}")
        b.check(e2.arret and e2.arret.motif == CD.ARRET_ACTE_HUMAIN and e2.arret.cle == "lecture:carte"
                and "lecture:carte" not in e2.actes_accomplis,
                "[L] la carte refaite : votre relecture est redemandée", f"{e2.arret} {e2.actes_accomplis}")
    else:
        b.check(False, "[L] le scénario de la relecture a planté")

    async def s_relire_coupe():
        m = CF.Simule()
        with relecture(carte=False):
            monde = await monde_carte(m, avec_lot3b=False)
            await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
            n_avant = len(m.appels)
            ref_carte = copy.deepcopy(C.referentiel())
            ref_carte["lecture"]["passages_max"] = int(ref_carte["lecture"]["passages_max"]) + 1
            from app.modules.carte import coeur as CC
            anc = CC.referentiel
            CC.referentiel = lambda: copy.deepcopy(ref_carte)
            try:
                await T.passer(monde, DOSSIER, le=JOUR)
            finally:
                CC.referentiel = anc
            return n_avant, len(m.appels), await etat(monde)
    r, _ = run(s_relire_coupe())
    b.check(r is not None and r[0] == r[1] > 0 and r[2].arret and r[2].arret.motif == CD.ARRET_PARCOURS_TERMINE,
            "[L] interrupteur `relire_dossier_termine` coupé (développement) : un dossier terminé n'est pas relevé",
            f"{r and (r[0], r[1], r[2].arret)}")

    # [N] (lot 4) une carte que vous n'avez pas encore relue suit la méthode en vigueur : sa méthode change et elle
    # demande de nouveaux documents → son pas se rouvre, les demandes partent, la carte se relève, votre relecture
    # est redemandée — interrupteur `relire_dossier_termine` coupé. Une carte relue n'est pas touchée.
    async def s_non_relue(relue):
        m = CF.Simule()
        monde = await monde_carte(m, avec_lot3b=not relue)
        await jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        if relue:
            c = await C.carte_en_vigueur(monde.cartes, DOSSIER)
            await T.valider_carte(monde, DOSSIER, carte=c.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR,
                                  debats=[bon_debat(c.carte)])
            await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        n_avant = len(m.appels)
        ref_carte = copy.deepcopy(C.referentiel())
        ref_carte["lecture"]["passages_max"] = int(ref_carte["lecture"]["passages_max"]) + 1
        from app.modules.carte import coeur as CC
        anc_r, anc_m = CC.referentiel, CDOS.metiers
        CC.referentiel = lambda: copy.deepcopy(ref_carte)
        CDOS.metiers = lambda comptes, ref=None: ("Alpha", "Beta")
        try:
            for _ in range(4):
                await T.passer(monde, DOSSIER, le=JOUR)
            e2 = await etat(monde)
        finally:
            CC.referentiel, CDOS.metiers = anc_r, anc_m
        sujets = [x for _, x in monde.outils.adaptateurs[0].sujets]
        if not relue:
            dernier = [a[2] for a in m.appels if a[0] == "inventaire"][-1]
            avant = [a[2] for a in m.appels[:n_avant] if a[0] == "inventaire"][-1]
            return n_avant, len(m.appels), e2, sujets, (avant, dernier)
        return n_avant, len(m.appels), e2, sujets
    r, _ = run(s_non_relue(False))
    if r:
        n_avant, n_apres, e2, sujets, (avant, dernier) = r
        entier = re.compile(r"\[S\d+\] \(page produits ")
        b.check(bool(entier.search(avant)) and not entier.search(dernier),
                "[N] la carte refaite ne montre plus en entier les documents d'une demande abandonnée (la liste "
                "générique, remplacée par les demandes par métier)", f"{bool(entier.search(avant))} "
                                                                      f"{bool(entier.search(dernier))}")
        b.check({"Alpha", "Beta"} <= set(sujets) and n_apres > n_avant,
                "[N] une carte non relue, méthode changée, de nouveaux documents à demander : les demandes partent et "
                "la carte se relève (interrupteur coupé)", f"{sujets} {n_avant} {n_apres}")
        b.check(e2.arret and e2.arret.motif == CD.ARRET_ACTE_HUMAIN and e2.arret.cle == "lecture:carte"
                and any(l.pas == "carte" and l.evenement == "pas_rouvert" for l in e2.journal),
                "[N] le pas de la carte rouvert ; votre relecture est demandée sur la carte refaite", f"{e2.arret}")
    else:
        b.check(False, "[N] le scénario de la carte non relue a planté")
    r, _ = run(s_non_relue(True))
    b.check(r is not None and r[0] == r[1] and not ({"Alpha", "Beta"} & set(r[3]))
            and r[2].arret and r[2].arret.motif == CD.ARRET_PARCOURS_TERMINE,
            "[N] une carte relue (dossier terminé, interrupteur coupé) : rien n'est demandé ni relevé",
            f"{r and (r[0], r[1], r[3], r[2].arret)}")

    async def s_perimee():
        kd = await CF.depot_fictif()
        vide, m_v = C.DepotMemoire(), CF.Simule()
        await C.etablir_au_dossier(vide, comptes=comptes_un_axe(), connaissance=kd, emetteur=EM, modele=m_v, le=JOUR,
                                   releve_permis=False, echecs=0, vue_recueil=REGLEE, vue_lecture=TOUT_LU,
                                   releve_si_perimee=True)
        d, m1 = C.DepotMemoire(), CF.Simule(echec=RuntimeError("panne simulée"), echec_sur="inventaire")
        await etablir(d, kd, modele=m1)
        m2 = CF.Simule()
        await C.etablir_au_dossier(d, comptes=comptes_un_axe(), connaissance=kd, emetteur=EM, modele=m2, le=JOUR,
                                   releve_permis=False, echecs=0, vue_recueil=REGLEE, vue_lecture=TOUT_LU,
                                   releve_si_perimee=True)
        return len(m_v.appels), bool(m1.appels), len(m2.appels)
    r, _ = run(s_perimee())
    b.check(r is not None and r[0] == 0 and r[1] and r[2] == 0,
            "[N] une carte non relue se refait seulement si sa clé a changé : jamais sans carte rangée, jamais un échec "
            "réessayé", f"{r}")

    # [X] (lot 5b-2) « il manque X » sur une carte validée.
    SUJET = "Delta Kit"
    PAGE = ("delta-kit.html", (b"<html><body><p>The Delta Kit is our new reagent kit for research institutes, "
                               b"launched in November 2026 and sold with the Zeta Analyzer.</p></body></html>"))

    async def s_recherche(pause=False):
        m = CF.Simule()
        monde = await monde_carte(m, avec_lot3b=False)
        monde.outils.adaptateurs[0].trouvables = {SUJET: PAGE}
        await jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        c = await C.carte_en_vigueur(monde.cartes, DOSSIER)
        await T.valider_carte(monde, DOSSIER, carte=c.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                              le=JOUR, debats=[bon_debat(c.carte)])
        await jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        n_avant, cartes_avant = len(m.appels), len(await monde.cartes.cartes(DOSSIER))
        await C.demander_une_recherche(monde.cartes, DOSSIER, carte=c.empreinte, sujet=SUJET,
                                       connaissance=monde.connaissance,
                                       vue_recueil=await R.vue_travaux(monde.recueil, DOSSIER), le=JOUR)
        if pause:
            depot = await monde.chef.ouvrir(DOSSIER)
            e = CD.lire_etat(depot, DOSSIER)
            from dataclasses import replace
            arret = CD.Arret(motif=CD.ARRET_PAUSE_DEPENSE, detail="pause simulée", depense_totale_usd=e.depense.total_usd)
            depot.ranger(DOSSIER, replace(e, arret=arret).vers_dict())
            await monde.chef.refermer(DOSSIER, depot)
        e1 = None
        for i in range(6):
            await T.passer(monde, DOSSIER, le=JOUR)
            if i == 0:
                e1 = await etat(monde)
        e2 = await etat(monde)
        n_releve, cartes_releve = len(m.appels), len(await monde.cartes.cartes(DOSSIER))
        for _ in range(3):   # relevée une fois : les passages suivants ne relèvent plus rien
            await T.passer(monde, DOSSIER, le=JOUR)
        sujets = [x for _, x in monde.outils.adaptateurs[0].sujets]
        v = await C.vue_ecran(monde.cartes, DOSSIER, vue_recueil=await R.vue_travaux(monde.recueil, DOSSIER))
        return dict(pause_tenue=(e2.arret is not None and e2.arret.motif == CD.ARRET_PAUSE_DEPENSE),
                    n_avant=n_avant, n_releve=n_releve, n_fin=len(m.appels), cartes_avant=cartes_avant,
                    cartes_releve=cartes_releve, cartes_fin=len(await monde.cartes.cartes(DOSSIER)), sujets=sujets,
                    e1=e1, e2=e2, recherches=v["recherches"],
                    dernier=[a[2] for a in m.appels if a[0] == "inventaire"][-1] if m.appels else "")
    r, exc = run(s_recherche())
    if r:
        b.check(SUJET in r["sujets"] and any(l.pas == "carte" and l.evenement == "pas_rouvert" for l in r["e1"].journal),
                "[X] votre recherche sur une carte validée : le pas de la carte se rouvre et la lance (sujet cherché "
                "par la collecte)", f"{r['sujets']} {r['e1'].arret}")
        b.check(r["n_releve"] > r["n_avant"] and r["cartes_releve"] == r["cartes_avant"] + 1 and "Delta Kit" in r["dernier"],
                "[X] ses documents lus, la carte est relevée de nouveau (le document montré au relevé), même validée",
                f"{r['n_avant']} {r['n_releve']} {r['cartes_avant']} {r['cartes_releve']}")
        b.check(r["n_fin"] == r["n_releve"] and r["cartes_fin"] == r["cartes_releve"],
                "[X] relevée UNE fois : les passages suivants ne relèvent plus rien",
                f"{r['n_releve']} {r['n_fin']} {r['cartes_releve']} {r['cartes_fin']}")
        b.check(r["e2"].arret and r["e2"].arret.motif == CD.ARRET_ACTE_HUMAIN and r["e2"].arret.cle == "lecture:carte",
                "[X] votre relecture est redemandée sur la carte relevée", f"{r['e2'].arret}")
        rc = r["recherches"][0] if r["recherches"] else {}
        b.check(len(r["recherches"]) == 1 and rc.get("collecte") == R.REPONDUE and rc.get("carte_relevee")
                and rc["carte_relevee"].get("ou") in ("ligne", "inventaire", "nulle_part"),
                "[X] l'écran dit la collecte rapportée et où la carte relevée range le sujet", f"{r['recherches']}")
    else:
        b.check(False, f"[X] le scénario de la recherche a planté : {exc!r}")
    async def s_rien():
        m = CF.Simule()
        monde = await monde_carte(m, avec_lot3b=False)   # aucune page sur le sujet : la collecte ne trouve rien
        await jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        c = await C.carte_en_vigueur(monde.cartes, DOSSIER)
        await C.demander_une_recherche(monde.cartes, DOSSIER, carte=c.empreinte, sujet=SUJET,
                                       connaissance=monde.connaissance,
                                       vue_recueil=await R.vue_travaux(monde.recueil, DOSSIER), le=JOUR)
        for _ in range(4):
            await T.passer(monde, DOSSIER, le=JOUR)
        v = await C.vue_ecran(monde.cartes, DOSSIER, vue_recueil=await R.vue_travaux(monde.recueil, DOSSIER))
        return v["recherches"]
    r, exc = run(s_rien())
    b.check(bool(r) and r[0]["collecte"] == "indisponible" and SUJET in r[0]["detail"],
            "[X] une recherche qui ne trouve rien : l'écran la dit « indisponible », avec ce que la collecte a dit",
            f"{r} {exc!r}")
    r, exc = run(s_recherche(pause=True))
    b.check(r is not None and SUJET not in r["sujets"] and r["n_fin"] == r["n_avant"] and r["pause_tenue"],
            "[X] en pause de dépense : votre recherche ne rouvre pas le dossier (il reste en pause), rien n'est lancé "
            "ni relevé",
            f"{r and (r['sujets'], r['n_avant'], r['n_fin'])} {exc!r}")

    async def s_pause():
        m = CF.Simule()
        monde = await monde_carte(m)
        # Sans demande à la collecte (référentiel coupé) : avec ses demandes, la carte attend de toute façon leurs
        # documents, que la pause empêche de collecter — la garde de la pause ne serait plus éprouvée.
        # le dossier en pause de dépense dès la carte : on la pose sur l'état rangé avant le passage du relevé
        for _ in range(14):
            e = await etat(monde)
            if "filtres" in e.faits:
                break
            await T.passer(monde, DOSSIER, le=JOUR)
        depot = await monde.chef.ouvrir(DOSSIER)
        e = CD.lire_etat(depot, DOSSIER)
        from dataclasses import replace
        pause = CD.Arret(motif=CD.ARRET_PAUSE_DEPENSE, detail="pause simulée", depense_totale_usd=e.depense.total_usd)
        depot.ranger(DOSSIER, replace(e, arret=pause).vers_dict())
        await monde.chef.refermer(DOSSIER, depot)
        await T.passer(monde, DOSSIER, le=JOUR)
        return len(m.appels), await monde.cartes.cartes(DOSSIER)
    with sans_demandes():
        r, _ = run(s_pause())
    b.check(r is not None and r[0] == 0 and not r[1],
            "[K] en pause de dépense : la carte n'est pas relevée", f"{r}")

    # [W] (lot 4b) la tâche de fond donne à l'étude un lecteur de la carte — sans lui, chaque dossier attendrait
    # « carte : aucun modèle » ; c'est le même modèle réel que celui des filtres, sous la même condition de clef.
    import ast
    arbre = ast.parse((BACKEND / "app" / "main.py").read_text())
    tache = next((f for f in ast.walk(arbre) if isinstance(f, ast.AsyncFunctionDef) and f.name == "_passage_des_etudes"),
                 None)
    appels = [n for n in ast.walk(tache) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "monde_en_base"] \
        if tache else []
    donne = [k.value.id for c in appels for k in c.keywords if k.arg == "lecteur_carte" and isinstance(k.value, ast.Name)]
    affecte = {t.id: n.value for n in ast.walk(tache) if isinstance(n, ast.Assign) for t in n.targets
               if isinstance(t, ast.Name)} if tache else {}
    source = ast.unparse(affecte[donne[0]]) if donne and donne[0] in affecte else ""
    b.check(len(appels) == 1 and donne and "modele_reel" in source and source == ast.unparse(affecte.get("lecteur_filtres", ast.Constant(None))),
            "[W] la tâche de fond donne un lecteur à la carte : le modèle réel, comme aux filtres", f"{donne} {source}")


def main() -> int:
    try:
        _corps()
    except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
        b.check(False, f"contrôle interrompu — {type(exc).__name__}: {exc}")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
