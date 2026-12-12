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
  [V]  votre validation (G7) : refus nommés (système, sans motif, carte refaite depuis, carte non lue, débats hors
       des bornes, ligne inconnue, débat proposé inconnu) ; un débat proposé garde sa pièce, le vôtre n'en a pas ;
       la plus récente en vigueur ; l'écran dit si elle porte sur la carte en vigueur
  [B]  bout en bout par le déclencheur : la carte se relève après le tri des filtres, une fois ; le relecteur relit
       dans la même étape ; la dépense est déclarée une fois ; le dossier s'arrête pour votre relecture
       (interrupteur `carte`) ; votre validation enregistre l'acte et le dossier finit ; coupé, il finit seul
  [L]  un dossier terminé dont la méthode change, `relire_dossier_termine` allumé : la carte relevée de nouveau,
       le pas rouvert, votre relecture REDEMANDÉE (un pas rouvert redemande sa relecture, chef de dossier)
  [K]  pause de dépense : rien n'est relevé
"""
from __future__ import annotations

import asyncio
import copy
import json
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


def bon_debat(carte, i=1):
    d = carte.debats[i - 1]
    return {"question": d.question, "lignes": [list(x) for x in d.lignes], "propose": i}


async def etablir(depot, kd, *, modele, permis=True, echecs=0, comptes="defaut"):
    return await C.etablir_au_dossier(depot, comptes=CF.comptes() if comptes == "defaut" else comptes,
                                      connaissance=kd, emetteur=EM, modele=modele, le=JOUR, releve_permis=permis,
                                      echecs=echecs)


# ── Le dossier conduit par le déclencheur : le monde (partagé avec `check_carte_persist.py`) ────────

class CollecteCarte(FDK.CollecteFiltres):
    """La collecte du dossier, dont les annonces importantes parlent aussi de ce que la société vend."""

    async def chercher(self, appel):
        if appel.demande.genre != FDK.ANNONCES:
            return await super().chercher(appel)
        self.appels.append((appel.demande.genre, appel.demande.depuis))
        corps = "".join(f"<p>{x}</p>" for x in CF.ANNUEL[1:] + CF.COMMUNIQUE[1:] + [FDK.PHRASE_CLAUSES])
        t = self._trouve("0000000000-26-000008", "communique", "2026-02-25",
                         f"<html><body><p>Fourth quarter results.</p>{corps}</body></html>".encode(), "text/html")
        return AD.Trouvaille(trouves=[t], depense=CD.Depense())


async def monde_carte(lecteur_carte, cartes=None):
    journal = []
    ed, rd, kd, td = E.DepotMemoire(), R.DepotMemoire(), K.DepotMemoire(), T.DepotMemoire()
    chef = CD.RangementMemoire()
    await E.etablir_fiche(ed, DOSSIER, raison_sociale="Fictive Dossier Corp", auteur=E.UTILISATEUR,
                          motif="ouverture", le="2026-12-01", lieux=[("site", KD.SITE)])
    monde = T.Monde(etude=td, chef=chef, emetteurs=ed, recueil=rd, connaissance=kd,
                    outils=Outils([CollecteCarte(journal)]), evaluateur=Evaluateur(),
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
        cle_a = await CDOS.cle_de_releve(kd, EM, CF.comptes())
        cle_dossier = await CDOS.cle_de_releve(kd, EM, CF.comptes(), r_dossier)
        r_lecture = copy.deepcopy(C.referentiel())
        r_lecture["lecture"]["passages_max"] = int(r_lecture["lecture"]["passages_max"]) + 1
        cle_lecture = await CDOS.cle_de_releve(kd, EM, CF.comptes(), r_lecture)
        cle_comptes = await CDOS.cle_de_releve(kd, EM, CF.comptes(("Instruments",)))
        lec, lignes = CF.lecture_m3("doc-communique-2", "annonces_importantes", "2026-12-01",
                                    ["Communiqué fictif deux.", "Our products include the Zeta Analyzer 3."])
        await kd.ranger_lecture(lec, lignes)
        v3 = await etablir(depot, kd, modele=m)
        return n1, n2, v2, cle_a, cle_dossier, cle_lecture, cle_comptes, v3, len(m.appels), await depot.cartes(EM)
    r, _ = run(s_une_fois())
    if r:
        n1, n2, v2, cle_a, cle_dossier, cle_lecture, cle_comptes, v3, n3, cartes = r
        b.check(n1 == 4,
                "[R] un relevé : trois lectures et le relecteur, dans la même étape", f"{n1}")
        b.check(n2 == n1 and v2.a_jour and len(cartes) == 2,
                "[R] mêmes documents, mêmes comptes, même méthode : rien n'est relu", f"{n1} {n2}")
        b.check(cle_dossier == cle_a, "[R] la section de la validation ne change pas la clé de relevé")
        b.check(cle_lecture != cle_a and cle_comptes != cle_a,
                "[R] une méthode de relevé ou des segments publiés changés : la clé change")
        b.check(n3 == n1 + 4 and v3.a_jour and v3.rangee.rang == cartes[-1]["rang"],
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
        pas = C.pas_carte("carte", v1, envoi)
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
        v = await etablir(depot, kd, modele=CF.Simule())
        envoi = C.EnvoiCarte(EM)
        pas = C.pas_carte("carte", v, envoi)
        r1, r2 = pas.executer(CD.Contexte(EM)), pas.executer(CD.Contexte(EM))
        await C.ranger_envoi(depot, envoi)
        v_apres = await etablir(depot, kd, modele=CF.Simule())
        incomplet = CF.Simule(classement={k: x for k, x in CF.CLASSEMENT.items() if k[0] != "Fictinib"})
        d2 = C.DepotMemoire()
        vi = await etablir(d2, kd, modele=incomplet)
        ri = C.pas_carte("carte", vi, C.EnvoiCarte(EM)).executer(CD.Contexte(EM))
        return v, r1, r2, v_apres, ri
    r, _ = run(s_pas())
    if r:
        v, r1, r2, v_apres, ri = r
        total = v.rangee.depense().modeles_usd if v.rangee else -1
        b.check(abs(total - 4 * COUT) < 1e-9 and abs(r1.depense.modeles_usd - total) < 1e-9
                and r2.depense.total_usd == 0 and not v_apres.a_declarer,
                "[D] la dépense de la carte et du relecteur déclarée une fois (rejeu et passage suivant compris)",
                f"{total} {r1.depense} {r2.depense}")
        b.check(r1.issue in (CD.FAIT, CD.INDISPONIBLE) and "ligne(s)" in (r1.motif or "") and "relecteur" in r1.motif,
                "[D] le pas dit la carte : lignes, traitements, débats, remarques du relecteur", f"{r1}")
        b.check(ri.issue == CD.INDISPONIBLE and "non classée" in ri.motif and "Fictinib" in ri.motif,
                "[D] une ligne non classée : « indisponible », la ligne nommée", f"{ri}")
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
        }
        for quoi, k in cas.items():
            try:
                await C.valider(depot, EM, **k)
                refus[quoi] = None
            except C.ValidationRefusee as exc:
                refus[quoi] = str(exc)
        avant = len(await depot.validations(EM))
        mien = {"question": "Omega Diagnostics se conclura-t-il au premier semestre ?",
                "lignes": [["Omega Diagnostics", ""]]}
        val = await C.valider(depot, EM, **bon, debats=[bon_debat(c.carte), mien])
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
                "question vide : refusés et nommés, rien de rangé", f"{refus}")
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

    # ── [B] [L] [K] le dossier, conduit par le déclencheur (monde : `monde_carte`, plus haut) ───────────
    async def s_bout():
        m = CF.Simule()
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
        return (arret, ordre_filtres, cartes, c, appels_arret, appels_apres, perimee, e_refus, val, e_val, fin,
                declarees, len(m.appels), [a[0] for a in m.appels])
    r, _ = run(s_bout())
    if r:
        (arret, ordre_filtres, cartes, c, appels_arret, appels_apres, perimee, e_refus, val, e_val, fin, declarees,
         appels_fin, quoi) = r
        b.check(arret.arret and arret.arret.motif == CD.ARRET_ACTE_HUMAIN and arret.arret.cle == "lecture:carte"
                and ordre_filtres and "carte" in arret.faits,
                "[B] après le tri des filtres, la carte relevée ; le dossier s'arrête pour votre relecture",
                f"{arret.arret} {arret.faits}")
        b.check(len(cartes) == 1 and c and c.carte.statut_lecture == C.LUE and c.carte.elements
                and c.relecture is not None and quoi[:4] == ["listes", "elements", "classement", "relecture"],
                "[B] une carte relevée et relue par le relecteur dans la même étape", f"{cartes} {quoi}")
        b.check(appels_apres == appels_arret == 4,
                "[B] des passages de plus pendant l'attente ne relèvent rien", f"{appels_arret} {appels_apres}")
        b.check(abs(depense_carte(arret) - 4 * COUT) < 1e-9 and len(declarees) == 1,
                "[B] la dépense de la carte déclarée au chef de dossier une fois (G11)", f"{depense_carte(arret)}")
        b.check(perimee and "refaite" in perimee and "lecture:carte" not in e_refus.actes_accomplis,
                "[B] une validation sur une autre carte : refusée, l'acte n'est pas enregistré", f"{perimee}")
        b.check(val.auteur == "gerant" and "lecture:carte" in e_val.actes_accomplis,
                "[B] votre validation enregistre l'acte de relecture", f"{e_val.actes_accomplis}")
        b.check(fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and appels_fin == 4,
                "[B] le dossier finit ; rien n'est relu", f"{fin.arret} {appels_fin}")
    else:
        b.check(False, "[B] le scénario bout en bout a planté")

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
        monde = await monde_carte(m)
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
        b.check(n_apres == n_avant + 4 and rouvert and len(declarees) == 2,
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
            monde = await monde_carte(m)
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
    b.check(r is not None and r[0] == r[1] == 4 and r[2].arret and r[2].arret.motif == CD.ARRET_PARCOURS_TERMINE,
            "[L] interrupteur `relire_dossier_termine` coupé (développement) : un dossier terminé n'est pas relevé",
            f"{r and (r[0], r[1], r[2].arret)}")

    async def s_pause():
        m = CF.Simule()
        monde = await monde_carte(m)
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
    r, _ = run(s_pause())
    b.check(r is not None and r[0] == 0 and not r[1],
            "[K] en pause de dépense : la carte n'est pas relevée", f"{r}")


def main() -> int:
    try:
        _corps()
    except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
        b.check(False, f"contrôle interrompu — {type(exc).__name__}: {exc}")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
