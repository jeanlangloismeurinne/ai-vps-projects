"""Le relevé du courrier (M4 rouvert, lot C — `roadmap/V3/M4-reouverture-refaits.md`, lignes C1-C7) sur une société
FICTIVE : aucune base, aucun réseau, aucun modèle, aucune dépense. Le monde simulé du registre est celui de
`check_recueil.py` (détenteur unique) ; les comptes et la carte fictifs sont ceux de `_carte_fictive.py`.

*Ce que ferait un vrai fonds* : l'analyste relève son courrier ; un rapport périodique nouveau met à jour ses pièces
et ses chiffres ; il ne redessine pas les métiers de la société, sauf si elle change son découpage publié.

  [C1] le dernier rapport périodique du registre non rangé → les travaux RÉPONDUS des genres du courrier relancés
       (même clé, marqués du dépôt) ; les autres genres jamais ; déjà rangé → rien ; registre injoignable → dit
  [C2] une seule relance par dépôt ; une relance qui ne rend rien ne retire pas les pièces que l'on avait
  [C3] sans numéro au registre, sans travail répondu : rien ; en pause de dépense : pas de relevé (passage)
  [C4] ce que le courrier apporte porte la marque du dépôt ; rien n'est retéléchargé
  [C5] les comptes portent leurs pièces ; des pièces nouvelles les rétablissent ; mêmes pièces : rien
  [C6] un document du courrier ne change pas la clé de relevé de la carte ; un segment publié nouveau la change ;
       au dossier, la carte n'est pas relevée de nouveau
  [C7] l'écran de la carte nomme les documents du courrier arrivés depuis elle
  [C9] M11 lit ce qui est listé : un dépôt s'ouvre avec son communiqué joint, sans rien ranger ; sans registre, la page de relations investisseurs dit ses publications
  [C8] la veille d'une société décidée (M11) liste les dépôts depuis une date, sans rien collecter ; registre en panne ou absent : dit

Lot C bis — « relever la carte avec ces documents » (votre bouton, migration 073) :
  [L1] votre demande nomme les documents du courrier non lus par la carte en vigueur ; refusée, rien rangé, si la
       carte a été refaite, s'il n'y a aucun document du courrier, ou s'ils sont déjà demandés
  [L2] au passage suivant, hors pause, la carte VALIDÉE est relevée une fois avec ces documents dans sa clé, sa
       dépense à déclarer (le pas repasse, votre validation est redemandée)
  [L3] une seule relève par demande : le passage d'après, rien ; ni quand la clé change ensuite pour une autre cause
  [L4] en pause (vos demandes non permises) : rien, la demande attend
  [L5] un courrier arrivé APRÈS la demande reste hors de la clé : pas de relevé
  [L6] l'écran : les documents demandés sortent de la liste des non lus ; la demande dit son sort (en attente,
       puis la carte relevée) ; l'écran porte le bouton et la route existe
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — la collecte réglée et la lecture faite (détenteur unique)
import check_recueil as RC  # noqa: E402 — le registre simulé (détenteur unique)
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import dossier as CDOS  # noqa: E402
from app.modules.comptes import coeur as M4C  # noqa: E402
from app.modules.comptes import contrat as M4  # noqa: E402
from app.modules.comptes import dossier as M4D  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

EM = "FICTIVE-ANCIENNE"
N = RC.ANCIENNE
U_DONNEES = RC.URL["donnees"].format(numero10=f"{N:010d}")
NOUVEAU = ("10-Q", "2026-05-06", "2026-03-31", "0009000002-26-000010", "fanc-q1.htm")
ILLISIBLE = ("10-Q", "2026-08-05", "2026-06-30", "0009000002-26-000011", "fanc-q2.htm")   # page absente
NOUVEAU2 = ("10-Q", "2026-11-04", "2026-09-30", "0009000002-26-000013", "fanc-q3.htm")
AMENDEMENT = ("10-Q/A", "2026-09-01", "2026-06-30", "0009000002-26-000012", "fanc-q2a.htm")
GENRES = ("derniers_comptes_annuels", "comptes_intermediaires", "donnees_comptables_structurees", "annonces_importantes")


def lister(*lignes):
    return RC.depots(N, "FICTIVE ANCIENNE INC", "FANC", [*lignes, *RC.DEPOTS_ANCIENNE], place="NYSE")


async def relever(rd, ed, outils, em=EM):
    return await R.relever_le_courrier(depot=rd, emetteurs_depot=ed, outils=outils, emetteur=em, le="2026-12-20")


async def statuts(rd, em=EM):
    return {t["demande"]["genre"]: t for t in await rd.travaux(em)}


async def veille():
    """Un autre monde, où rien n'est demandé : la veille ne lit que la liste des dépôts."""
    ed, rd = E.DepotMemoire(), R.DepotMemoire()
    await RC.fiches(ed)
    t = RC.Transport(RC.monde())
    ETRANGER = ("4", "2026-11-10", "2026-11-09", "0009000002-26-000014", "initie.xml")
    ANNONCE = ("8-K", "2026-11-12", "2026-11-12", "0009000002-26-000015", "fanc-8k.htm")
    lire = lambda depuis, em=EM: R.depots_depuis(emetteurs_depot=ed, outils=RC.Outils(t), emetteur=em, depuis=depuis)  # noqa: E731
    t.pages[RC.u_depots(N)] = [lister(ANNONCE, ETRANGER, NOUVEAU2, AMENDEMENT, ILLISIBLE)]
    tout = await lire("2026-09-01")
    t.pages[RC.u_depots(N)] = [RC.AD.Lu(503)]
    panne = await lire("2026-09-01")
    return tout, panne, list(await rd.travaux(EM)), [u for u in t.lectures if "/Archives/" in u]


async def ouverture():
    """Un dépôt listé, ouvert ; puis une société sans registre, par sa page de relations investisseurs."""
    from app.modules.connaissance import contrat as K
    ed, rd = E.DepotMemoire(), R.DepotMemoire()
    await RC.fiches(ed)
    IR = "https://ir.fictive-privee.example"
    t = RC.Transport({**RC.monde(), RC.u_soum(N, "0009000002-26-000015"): RC.soumission(("8-K", "fanc-8k.htm", b"<html><p>Item 7.01</p></html>"), ("EX-99.1", "press.htm", b"<html><p>Results release</p></html>"),
                                                                                         ("GRAPHIC", "logo.jpg", b"\xff\xd8")),
                      IR: RC.html('<a href="/pdf/release-q3">Read more</a><a href="/pdf/release-q3#p2">bis</a><a href="/pdf/42">Q3 Transcript</a><a href="/careers">Careers</a>'), f"{IR}/pdf/release-q3": RC.html("<p>Q3 release</p>")})
    o = RC.Outils(t)
    ouvrir = lambda em, d: R.ouvrir_un_document(emetteurs_depot=ed, outils=o, emetteur=em, depot=d)  # noqa: E731
    d = {"identifiant": "0009000002-26-000015", "depose_le": "2026-11-12", "formulaire": "8-K", "genre": "annonces_importantes", "adresse": RC.u_doc(N, "0009000002-26-000015", "fanc-8k.htm")}
    t.pages[RC.u_depots(N)] = [lister(NOUVEAU2, AMENDEMENT, ILLISIBLE)]
    avant = lambda x: R.rapport_precedent(emetteurs_depot=ed, outils=o, emetteur=EM, depot=x)  # noqa: E731
    q = {"genre": "comptes_intermediaires", "depose_le": NOUVEAU2[1]}
    precedent = [(await avant(q))[0], await avant(d), await avant({**q, "depose_le": "2001-01-01"})]
    t.pages[RC.u_depots(N)] = [RC.AD.Lu(503)]
    precedent.append(await avant(q))
    depot, absent = await ouvrir(EM, d), await ouvrir(EM, {**d, "identifiant": "0009000002-26-000099"})
    prive = await R.depots_depuis(emetteurs_depot=ed, outils=o, emetteur="FICTIVE-PRIVEE", depuis="2026-09-01")
    page = await ouvrir("FICTIVE-PRIVEE", prive["publications"][0])
    t.pages[IR] = [RC.AD.Lu(503)]
    coupe = await R.depots_depuis(emetteurs_depot=ed, outils=o, emetteur="FICTIVE-PRIVEE", depuis="2026-09-01")
    lisible, illisible = await K.lire_un_texte(page["parties"][0]["contenu"], page["parties"][0]["type_media"]), await K.lire_un_texte(b"%PDF-1.4 casse", "application/pdf")
    return depot, absent, prive, page, coupe, lisible, illisible, list(await rd.travaux(EM)), IR, precedent


async def scenario():
    out = {}
    ed, rd = E.DepotMemoire(), R.DepotMemoire()
    await RC.fiches(ed)
    t = RC.Transport(RC.monde())
    t.pages[U_DONNEES] = [RC.js({"cik": N, "facts": {"us-gaap": {"Revenues": {"units": {"USD": [{"val": 1, "end": "2025-12-31", "fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-25"}]}}}}, "lot": 1})]
    outils = RC.Outils(t)
    await R.ranger_envoi(rd, R.Envoi(a_lancer=[R.Demande(g, EM, depuis="2025-06-30" if g in (
        "comptes_intermediaires", "annonces_importantes") else "") for g in GENRES]))
    await R.traiter_les_travaux(depot=rd, emetteurs_depot=ed, outils=outils, le="2026-11-16", emetteur=EM)
    out["avant"] = await statuts(rd)
    out["deja"] = await relever(rd, ed, outils)
    out["entrees_avant"] = await M4D.entrees(rd, EM)

    # [C5] des comptes classés sur ces pièces
    md = M4.DepotMemoire()
    comptes = replace(CF.comptes(("Instruments", "Therapeutics"), axe="segments"), emetteur=EM,
                      entrees=out["entrees_avant"], version_contrat=M4.VERSION_CONTRAT,
                      version_referentiel=M4C.referentiel()["version"], version_gabarit="")
    await M4.ranger(md, M4.VueComptes(EM, comptes), le="2026-11-16")
    out["retablir_avant"] = await M4.a_retablir(md, EM, rd)
    v = await M4.vue_comptes(rd, EM)
    out["vue_entrees"] = (None if v.comptes is None else v.comptes.entrees, v.erreur)

    # Un rapport trimestriel nouveau (et ses données structurées mises à jour par le registre).
    lectures_avant = dict(t.lectures)
    t.pages[RC.u_depots(N)] = [lister(NOUVEAU)]
    t.pages[RC.u_doc(N, NOUVEAU[3], NOUVEAU[4])] = [RC.html("10-Q nouveau de la société ancienne")]
    t.pages[U_DONNEES] = [RC.js({"cik": N, "facts": {"us-gaap": {"Revenues": {"units": {"USD": [{"val": 2, "end": "2025-12-31", "fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-25"}]}}}}, "lot": 2})]
    out["relance"] = await relever(rd, ed, outils)
    out["relancees"] = await statuts(rd)
    await R.traiter_les_travaux(depot=rd, emetteurs_depot=ed, outils=outils, le="2026-12-20", emetteur=EM)
    out["apres"] = await statuts(rd)
    out["relu_ancien"] = {u: t.lectures.get(u, 0) - n for u, n in lectures_avant.items()
                          if "/Archives/" in u and "fanc-" in u}
    out["courrier"] = await R.documents_du_courrier(rd, EM)
    out["deja_apres"] = await relever(rd, ed, outils)
    out["retablir_apres"] = await M4.a_retablir(md, EM, rd)
    out["retablir_sans_recueil"] = await M4.a_retablir(md, EM)
    await M4.ranger(md, M4.VueComptes(EM, replace(comptes, entrees=await M4D.entrees(rd, EM))), le="2026-12-20")
    out["retablir_range"] = await M4.a_retablir(md, EM, rd)

    # [C7] l'écran nomme les documents arrivés depuis la carte
    out["non_lus"] = await CDOS.documents_non_lus(rd, EM, "2026-12-01")
    out["non_lus_tard"] = await CDOS.documents_non_lus(rd, EM, "2026-12-21")

    # [C2] un dépôt dont la page ne se lit pas : relancé une fois, jamais en boucle ; les pièces restent
    pieces_avant = {r.demande.genre: {d.empreinte for d in r.documents}
                    for r in (await R.lire_recueil(rd, EM)).reponses}
    t.pages[RC.u_depots(N)] = [lister(ILLISIBLE, NOUVEAU)]
    out["relance_illisible"] = await relever(rd, ed, outils)
    await R.traiter_les_travaux(depot=rd, emetteurs_depot=ed, outils=outils, le="2026-12-21", emetteur=EM)
    out["boucle"] = await relever(rd, ed, outils)
    out["statuts_boucle"] = await statuts(rd)
    out["pieces_gardees"] = (pieces_avant, {r.demande.genre: {d.empreinte for d in r.documents}
                                            for r in (await R.lire_recueil(rd, EM)).reponses})

    # [C1] un amendement n'est pas un rapport nouveau ; registre injoignable : dit, rien relancé
    t.pages[RC.u_depots(N)] = [lister(AMENDEMENT, NOUVEAU)]
    t.pages[RC.u_doc(N, AMENDEMENT[3], AMENDEMENT[4])] = [RC.html("amendement")]
    out["amendement"] = await relever(rd, ed, outils)
    t.pages[RC.u_depots(N)] = [RC.AD.Lu(503)]
    out["injoignable"] = await relever(rd, ed, outils)
    out["statuts_injoignable"] = await statuts(rd)

    # [C3] sans numéro au registre ; sans travail répondu
    travail = {"cle": R.Demande("comptes_intermediaires", "FICTIVE-PRIVEE", depuis="2025-06-30").cle,
               "demande": {"genre": "comptes_intermediaires", "emetteur": "FICTIVE-PRIVEE", "depuis": "2025-06-30",
                           "adresse": "", "sujet": ""}, "statut": R.REPONDUE, "motif": "", "essais": 0}
    await rd.ecrire_travail(travail)
    t.pages[RC.u_depots(N)] = [lister(NOUVEAU)]
    out["sans_numero"] = (await relever(rd, ed, outils, "FICTIVE-PRIVEE"), await statuts(rd, "FICTIVE-PRIVEE"))
    out["sans_travail"] = await relever(rd, ed, outils, "FICTIVE-HOMO")

    # [C3] dossier terminé : seuls les travaux du courrier, par les seuls registres
    autre = R.Demande("presentation_aux_investisseurs", EM, depuis="2025-06-30")
    await R.ranger_envoi(rd, R.Envoi(a_lancer=[autre]))
    t.pages[RC.u_depots(N)] = [lister(NOUVEAU2, NOUVEAU)]
    t.pages[RC.u_doc(N, NOUVEAU2[3], NOUVEAU2[4])] = [RC.html("10-Q du troisième trimestre")]
    await relever(rd, ed, outils)
    vus = []

    class Espion:
        nom, famille = "espion_web", RC.AD.WEB

        def sait(self, genre):
            return True

        async def chercher(self, appel):
            vus.append(appel.demande.genre)
            return RC.AD.Trouvaille(raison="rien_publie", detail="espion")
    t.pages[U_DONNEES] = [RC.AD.Lu(503)]   # le registre ne rend pas ce genre : la collecte irait au-delà
    espion = RC.Outils(t, adaptateurs=[*RC.AD.tous(), Espion()])
    await R.traiter_les_travaux(depot=rd, emetteurs_depot=ed, outils=espion, le="2026-12-22", emetteur=EM,
                                seulement_courrier=True)
    out["termine"] = (await statuts(rd), vus)
    return out


async def scenario_carte():
    """[C6] la clé de relevé et le dossier : un document du courrier lu par M3 ne fait pas relever la carte."""
    kd = await CF.depot_fictif()
    em = CF.EMETTEUR
    cpt = CF.comptes(("Instruments", "Therapeutics"), axe="segments")
    cle_a = await CDOS.cle_de_releve(kd, em, cpt)
    lec, lignes = CF.lecture_m3("doc-du-courrier", "comptes_intermediaires", "2026-12-09",
                                ["Rapport trimestriel fictif.", "Net revenue rose in the quarter."])
    await kd.ranger_lecture(lec, lignes)
    cle_hors = await CDOS.cle_de_releve(kd, em, cpt, courrier=frozenset({"doc-du-courrier"}))
    cle_dedans = await CDOS.cle_de_releve(kd, em, cpt)
    cle_segment = await CDOS.cle_de_releve(kd, em, CF.comptes(("Instruments", "Therapeutics", "Services"),
                                                               axe="segments"), courrier=frozenset({"doc-du-courrier"}))
    # Au dossier : la carte relevée, puis un document du courrier arrive et se lit — pas de second relevé.
    kd2 = await CF.depot_fictif()
    depot, rd, m = C.DepotMemoire(), R.DepotMemoire(), CF.Simule()

    async def etablir():
        return await C.etablir_au_dossier(depot, comptes=cpt, connaissance=kd2, emetteur=em, modele=m, le=CF.LE,
                                          releve_permis=True, echecs=0, vue_recueil=CDK.REGLEE,
                                          vue_lecture=CDK.TOUT_LU, recueil_depot=rd)
    v1 = await etablir()
    n1 = len(m.appels)
    await kd2.ranger_lecture(lec, lignes)
    await rd.ajouter_reponse({"version_contrat": R.VERSION_CONTRAT, "courrier": "registre_sec:0009000002-26-000010",
                              "demande": {"genre": "comptes_intermediaires", "emetteur": em, "depuis": "2025-06-30",
                                          "adresse": "", "sujet": ""},
                              "documents": ["doc-du-courrier"], "indisponibilite": None,
                              "depense": {"modeles_usd": 0.0, "web_usd": 0.0}, "collecte_le": "2026-12-20",
                              "acte_attendu": "", "identite": {}, "essais": []})
    v2 = await etablir()
    return {"cles": (cle_a, cle_hors, cle_dedans, cle_segment), "v1": v1, "v2": v2, "appels": (n1, len(m.appels)),
            "cartes": await depot.cartes(em)}


def _courrier(rd, empreinte, collecte_le, depot_sec):
    """Un document arrivé par le courrier : sa réponse marquée du dépôt et sa fiche (pour les dates de l'écran)."""
    rd._documents[empreinte] = {"empreinte": empreinte, "emetteur": CF.EMETTEUR, "genre": "comptes_intermediaires",
                                "collecte_le": collecte_le, "type_media": "text/html", "taille": 10,
                                "provenance": {"adaptateur": "registre_sec", "adresse": f"https://ex.test/{empreinte}",
                                               "identifiant": depot_sec, "publie_le": collecte_le},
                                "qualification": {"admise": True, "niveau": "A", "motif": "registre officiel"}}
    return rd.ajouter_reponse({"version_contrat": R.VERSION_CONTRAT, "courrier": f"registre_sec:{depot_sec}",
                               "demande": {"genre": "comptes_intermediaires", "emetteur": CF.EMETTEUR,
                                           "depuis": "2025-06-30", "adresse": "", "sujet": ""},
                               "documents": [empreinte], "indisponibilite": None,
                               "depense": {"modeles_usd": 0.0, "web_usd": 0.0}, "collecte_le": collecte_le,
                               "acte_attendu": "", "identite": {}, "essais": []})


async def scenario_releve():
    """[L1-L6] votre demande de relever la carte avec le courrier, jouée au dossier (carte déjà validée : le
    relevé ordinaire n'est plus permis, seule votre demande le permet)."""
    kd = await CF.depot_fictif()
    em = CF.EMETTEUR
    cpt = CF.comptes(("Instruments", "Therapeutics"), axe="segments")
    depot, rd, m = C.DepotMemoire(), R.DepotMemoire(), CF.Simule()
    out = {}

    async def etablir(permis, demandes):
        return await C.etablir_au_dossier(depot, comptes=cpt, connaissance=kd, emetteur=em, modele=m, le=CF.LE,
                                          releve_permis=permis, echecs=0, vue_recueil=CDK.REGLEE,
                                          vue_lecture=CDK.TOUT_LU, recueil_depot=rd, recherches_permises=demandes)

    async def refus(**k):
        try:
            await C.demander_releve_courrier(depot, em, recueil_depot=rd, le="2026-12-20", **k)
        except C.ReleveRefuse as exc:
            return str(exc)
        return None

    v1 = await etablir(True, True)
    out["v1"] = v1
    out["n_v1"] = len(m.appels)
    out["refus_rien"] = await refus(carte=v1.rangee.empreinte)
    lec, lignes = CF.lecture_m3("doc-du-courrier", "comptes_intermediaires", "2026-12-19",
                                ["Rapport trimestriel fictif.", "Net revenue rose in the quarter."])
    await kd.ranger_lecture(lec, lignes)
    await _courrier(rd, "doc-du-courrier", "2026-12-20", "0009000002-26-000010")
    out["sans_demande"] = (await etablir(False, True), len(m.appels))
    out["refus_refaite"] = await refus(carte="0" * 64)
    out["ranges_apres_refus"] = len(await depot.releves(em))
    out["ecran_avant"] = await C.vue_ecran(depot, em, recueil_depot=rd)
    out["demande"] = await C.demander_releve_courrier(depot, em, carte=v1.rangee.empreinte, recueil_depot=rd,
                                                      le="2026-12-20")
    out["refus_double"] = await refus(carte=v1.rangee.empreinte)
    out["ecran_attente"] = await C.vue_ecran(depot, em, recueil_depot=rd)
    n0 = len(m.appels)
    out["pause"] = (await etablir(False, False), len(m.appels) - n0)
    out["releve"] = (await etablir(False, True), len(m.appels) - n0)
    n1 = len(m.appels)
    out["encore"] = (await etablir(False, True), len(m.appels) - n1)
    lec2, lignes2 = CF.lecture_m3("doc-apres", "comptes_intermediaires", "2026-12-21",
                                  ["Un autre rapport fictif.", "Revenue was flat."])
    await kd.ranger_lecture(lec2, lignes2)
    await _courrier(rd, "doc-apres", "2026-12-21", "0009000002-26-000013")
    out["apres"] = (await etablir(False, True), len(m.appels) - n1)
    out["ecran_apres"] = await C.vue_ecran(depot, em, recueil_depot=rd)
    out["cartes"] = await depot.cartes(em)
    # La clé change pour une autre cause (un document hors courrier) : la demande servie ne relève plus rien.
    lec3, lignes3 = CF.lecture_m3("doc-autre", "presentation_aux_investisseurs", "2026-12-21",
                                  ["Une présentation fictive.", "Nothing new."])
    await kd.ranger_lecture(lec3, lignes3)
    n2 = len(m.appels)
    out["autre_cause"] = (await etablir(False, True), len(m.appels) - n2)
    return out


def main() -> int:
    b = RC.Bilan2()
    o, exc = CF.run(scenario())         # un scénario qui lève rougit ses asserts, le bilan est atteint
    o = RC.Plante(exc) if exc is not None else o
    oc, exc = CF.run(scenario_carte())
    oc = RC.Plante(exc) if exc is not None else oc
    ol, exc = CF.run(scenario_releve())
    ol = RC.Plante(exc) if exc is not None else ol

    def issue(lignes):
        try:
            return [x["issue"] for x in lignes]
        except Exception:  # noqa: BLE001
            return ["?"]

    marque = f"registre_sec:{NOUVEAU[3]}"
    # ── [C1] ──
    b.check(all(t["statut"] == R.REPONDUE for t in o["avant"].values()) and set(o["avant"]) == set(GENRES),
            "[C1] fictif : la collecte initiale est répondue (le monde du contrôle tient)", str(o["avant"]))
    b.check(issue(o["deja"]) == ["deja_range"], "[C1] le dernier rapport périodique déjà rangé : rien relancé",
            str(o["deja"]))
    rel = o["relancees"]
    b.check(issue(o["relance"]) == ["relance"] and o["relance"][0]["courrier"] == marque
            and o["relance"][0]["formulaire"] == "10-Q" and o["relance"][0]["depose_le"] == NOUVEAU[1],
            "[C1] un 10-Q nouveau, non rangé : relevé du courrier, dépôt nommé", str(o["relance"]))
    courrier = [g for g in GENRES if g != "annonces_importantes"]
    b.check(all(rel[g]["statut"] == R.LANCEE and rel[g].get("courrier") == marque for g in courrier),
            "[C1] les travaux des genres du courrier relancés, marqués du dépôt", str({g: rel[g].get("statut") for g in rel}))
    b.check(rel["annonces_importantes"]["statut"] == R.REPONDUE and not rel["annonces_importantes"].get("courrier"),
            "[C1] un genre hors du courrier (annonces) n'est jamais relancé")
    b.check(all(rel[g]["cle"] == o["avant"][g]["cle"] for g in GENRES),
            "[C1] relancés sous la même clé (aucune demande neuve)")
    b.check(issue(o["deja_apres"]) == ["deja_range"], "[C1] rangé après la relance : le courrier suivant ne relance rien",
            str(o["deja_apres"]))
    b.check(issue(o["amendement"]) == ["deja_range"] and o["amendement"][0]["courrier"] == marque,
            "[C1] un amendement n'est pas un rapport nouveau", str(o["amendement"]))
    b.check(issue(o["injoignable"]) == ["injoignable"]
            and all(t["statut"] != R.LANCEE for t in o["statuts_injoignable"].values()),
            "[C1] registre injoignable : dit, rien relancé", str(o["injoignable"]))
    # ── [C2] ──
    b.check(issue(o["relance_illisible"]) == ["relance"], "[C2] fictif : un second dépôt, illisible, relancé une fois",
            str(o["relance_illisible"]))
    b.check(issue(o["boucle"]) == ["non_range_apres_relance"]
            and all(t["statut"] != R.LANCEE for t in o["statuts_boucle"].values()),
            "[C2] relancé une fois sans se ranger : dit, jamais relancé en boucle", str(o["boucle"]))
    avant, apres = o["pieces_gardees"]
    b.check(bool(avant.get("comptes_intermediaires")) and apres.get("comptes_intermediaires") == avant["comptes_intermediaires"],
            "[C2] une relance qui ne rend rien ne retire pas les pièces que l'on avait",
            f"{len(avant.get('comptes_intermediaires') or ())} → {len(apres.get('comptes_intermediaires') or ())}")
    # ── [C3] ──
    sn, st = o["sans_numero"]
    b.check(sn == [] and all(t["statut"] == R.REPONDUE for t in st.values()),
            "[C3] sans numéro au registre : rien relancé", str(sn))
    b.check(o["sans_travail"] == [], "[C3] sans travail répondu : le registre n'est même pas lu")
    st_t, vus = o["termine"]
    b.check(st_t["presentation_aux_investisseurs"]["statut"] == R.LANCEE,
            "[C3] dossier terminé : un travail hors courrier n'est pas collecté", str(st_t.get("presentation_aux_investisseurs")))
    b.check(st_t["comptes_intermediaires"]["statut"] == R.REPONDUE and vus == [],
            "[C3] dossier terminé : le courrier est collecté, par les seuls registres (rien de payant)", str(vus))
    src = (BACKEND / "app" / "modules" / "etude" / "coeur.py").read_text(encoding="utf-8")
    i = [src.find(x) for x in ("suspendu = _payant_suspendu(etat_0)",
                               "courrier_permis = not (etat_0.arret is not None and etat_0.arret.motif == "
                               "CD.ARRET_PAUSE_DEPENSE)", "    if courrier_permis:", "R.relever_le_courrier(",
                               "seulement_courrier=suspendu)", "    # 3. Lire")]
    b.check(all(x >= 0 for x in i) and i == sorted(i),
            "[C3] le passage relève le courrier hors pause de dépense (dossier terminé compris), avant de collecter "
            "et de lire ; terminé, il ne collecte que le courrier", str(i))
    # ── [C4] ──
    ap = o["apres"]
    b.check(all(ap[g]["statut"] == R.REPONDUE for g in GENRES), "[C4] les relances collectées au passage",
            str({g: ap[g]["statut"] for g in ap}))
    genres_courrier = sorted({m["genre"] for m in o["courrier"].values()})
    b.check(genres_courrier == ["comptes_intermediaires", "donnees_comptables_structurees"]
            and all(m["courrier"] == marque for m in o["courrier"].values())
            and any(m["identifiant"] == NOUVEAU[3] for m in o["courrier"].values()),
            "[C4] le courrier n'apporte que le nouveau rapport et les données mises à jour, marqués du dépôt",
            str(o["courrier"]))
    b.check(o["relu_ancien"] and all(n == 0 for n in o["relu_ancien"].values()),
            "[C4] rien n'est retéléchargé", str(o["relu_ancien"]))
    # ── [C5] ──
    b.check(len(o["entrees_avant"]) >= 1, "[C5] fictif : les comptes portent leurs pièces")
    ve, verr = o["vue_entrees"]
    b.check(ve == o["entrees_avant"], "[C5] les comptes établis depuis le recueil portent les pièces lues", f"{ve} {verr}")
    b.check(o["retablir_avant"] is False, "[C5] mêmes pièces : les comptes ne se refont pas")
    b.check(o["retablir_apres"] is True, "[C5] des pièces nouvelles (le courrier) : les comptes se rétablissent")
    b.check(o["retablir_sans_recueil"] is False, "[C5] sans le recueil, seule la méthode compte (comportement d'avant)")
    b.check(o["retablir_range"] is False, "[C5] rétablis et classés sur les nouvelles pièces : plus rien à refaire")
    # ── [C6] ──
    cle_a, cle_hors, cle_dedans, cle_segment = oc["cles"]
    b.check(cle_hors == cle_a, "[C6] un document du courrier ne change pas la clé de relevé de la carte")
    b.check(cle_dedans != cle_a, "[C6] le même document, hors courrier, la change (règle d'avant intacte)")
    b.check(cle_segment != cle_hors, "[C6] un segment publié nouveau change la clé (la structure)")
    n1, n2 = oc["appels"]
    b.check(n1 > 0 and n2 == n1 and len(oc["cartes"]) == 1 and oc["v2"].a_jour,
            "[C6] au dossier : un document du courrier lu, la carte n'est pas relevée de nouveau",
            f"appels {n1} → {n2}, cartes {len(oc['cartes'])}")
    # ── [C7] ──
    b.check(sorted(d["genre"] for d in o["non_lus"]) == ["comptes_intermediaires", "donnees_comptables_structurees"]
            and all({"empreinte", "identifiant", "publie_le", "collecte_le"} <= set(d) for d in o["non_lus"]),
            "[C7] la carte nomme les documents du courrier arrivés depuis elle", str(o["non_lus"]))
    b.check(o["non_lus_tard"] == [], "[C7] arrivés avant la carte : rien à nommer")
    rg = (BACKEND / "app" / "modules" / "carte" / "rangement.py").read_text(encoding="utf-8")
    b.check('"non_lus":' in rg and "_non_lus(depot, recueil_depot" in rg, "[C7] l'écran de la carte rend `non_lus`")
    front = Path(next((d for d in (Path("/frontend"), BACKEND.parent / "frontend") if d.exists()), Path("/frontend"))) / "components" / "v2" / "CarteEmetteur.js"
    if front.exists():
        b.check("<NonLus nonLus={vue.non_lus} " in front.read_text(encoding="utf-8"),
                "[C7] l'écran de la carte les montre")
    # ── [L1] ──
    def deux(x):    # un scénario qui a levé (Plante) : l'assert rougit, le contrôle atteint son bilan
        return x if isinstance(x, tuple) else (RC.Plante(None), -1)
    v1 = ol["v1"]
    b.check(v1.rangee is not None and v1.a_jour, "[L1] fictif : une carte relevée (le monde du contrôle tient)")
    b.check(ol["refus_rien"] is not None and "rien de neuf" in ol["refus_rien"],
            "[L1] aucun document du courrier : demande refusée", str(ol["refus_rien"]))
    b.check(ol["refus_refaite"] is not None and "refaite" in ol["refus_refaite"] and ol["ranges_apres_refus"] == 0,
            "[L1] carte refaite depuis celle vue : refusée, rien rangé", str(ol["refus_refaite"]))
    rel = ol["ecran_attente"].get("releves")
    b.check(ol["demande"]["releves"] == rel and len(rel) == 1 and rel[0]["documents"] == 1
            and rel[0]["carte_relevee"] is None,
            "[L1] la demande rangée nomme le document du courrier ; l'écran la dit en attente", str(rel))
    b.check(ol["refus_double"] is not None and "déjà" in ol["refus_double"],
            "[L1] les mêmes documents déjà demandés : refusée", str(ol["refus_double"]))
    # ── [L2] ──
    vs, ns = deux(ol["sans_demande"])
    b.check(vs.a_jour and ns == ol["n_v1"] and vs.rangee.rang == v1.rangee.rang,
            "[L2] témoin : sans demande, le courrier lu ne fait pas relever la carte (règle C6 intacte)",
            f"appels {ol['n_v1']} → {ns}")
    vr, nr = deux(ol["releve"])
    b.check(nr > 0 and vr.rangee is not None and vr.rangee.rang > v1.rangee.rang and vr.a_jour,
            "[L2] votre demande : la carte relevée une fois avec le courrier, même relevé ordinaire non permis",
            f"appels {nr}")
    b.check(any(r == vr.rangee.rang for r, _ in vr.a_declarer),
            "[L2] sa dépense à déclarer (le pas repasse et votre validation est redemandée)", str(vr.a_declarer))
    # ── [L3] ──
    ve, ne = deux(ol["encore"])
    b.check(ne == 0 and ve.a_jour and ve.rangee.rang == vr.rangee.rang,
            "[L3] la demande servie : le passage d'après ne relève rien", f"appels {ne}")
    vo, no = deux(ol["autre_cause"])
    b.check(no == 0 and vo.rangee.rang == vr.rangee.rang,
            "[L3] la demande servie ne relève plus la carte validée quand sa clé change pour une autre cause",
            f"appels {no}")
    # ── [L4] ──
    vp, np_ = deux(ol["pause"])
    b.check(np_ == 0 and not vp.a_jour, "[L4] en pause : rien relevé, la demande attend", f"appels {np_}")
    # ── [L5] ──
    va, na = deux(ol["apres"])
    b.check(na == 0 and va.a_jour and len(ol["cartes"]) == 2,
            "[L5] un courrier arrivé après la demande reste hors de la clé : pas de relevé",
            f"appels {na}, cartes {len(ol['cartes'])}")
    # ── [L6] ──
    b.check([d["empreinte"] for d in ol["ecran_avant"].get("non_lus", [])] == ["doc-du-courrier"]
            and ol["ecran_attente"].get("non_lus") == [],
            "[L6] le document demandé sort de la liste des non lus",
            f"{ol['ecran_avant'].get('non_lus')} → {ol['ecran_attente'].get('non_lus')}")
    ra = ol["ecran_apres"].get("releves") or []
    b.check(len(ra) == 1 and ra[0]["carte_relevee"] is not None and ra[0]["carte_relevee"]["rang"] == vr.rangee.rang,
            "[L6] l'écran dit la carte relevée après votre demande", str(ra))
    b.check([d["empreinte"] for d in ol["ecran_apres"].get("non_lus", [])] == ["doc-apres"],
            "[L6] le courrier arrivé après est nommé, à demander de nouveau", str(ol["ecran_apres"].get("non_lus", [])))
    tout, panne, travaux, lus = RC.run(veille(), n=4)
    b.check([(d["identifiant"], d["genre"]) for d in tout["depots"]] == [("0009000002-26-000015", "annonces_importantes"), (NOUVEAU2[3], "comptes_intermediaires"), (AMENDEMENT[3], "comptes_intermediaires")]
            and tout["panne"] == "", "[C8] les dépôts depuis la date, amendements compris ; ni les plus anciens, ni les opérations des initiés", str(tout))
    b.check(tout["depots"][0]["adresse"] == RC.u_doc(N, "0009000002-26-000015", "fanc-8k.htm") and travaux == [] and lus == [], "[C8] chacun avec son adresse ; rien n'est demandé ni téléchargé", str(lus))
    b.check(panne["depots"] == [] and "503" in panne["panne"] and panne["registre"] != "", "[C8] un registre injoignable est une panne dite, pas une absence de nouvelle", str(panne))
    depot, absent, prive, page, coupe, lu, non_lu, rangs, ir, prec = RC.run(ouverture(), n=10)
    b.check([p["partie"] for p in depot["parties"]] == ["8-K", "EX-99.1 press.htm"] and b"Results release" in depot["parties"][1]["contenu"] and depot["panne"] == "" and rangs == [],
            "[C9] un dépôt s'ouvre avec son communiqué joint, sans l'image, et rien n'est rangé", str(depot))
    b.check(prec[0]["depose_le"] < NOUVEAU2[1] and prec[0]["genre"] in ("comptes_intermediaires", "derniers_comptes_annuels") and prec[1] == (None, "") and prec[2] == (None, "") and prec[3][0] is None and "503" in prec[3][1],
            "[C9] le rapport d'avant se retrouve ; une annonce n'en a pas ; un registre muet se dit", str(prec))
    b.check(absent["parties"] == [] and "injoignable" in absent["panne"], "[C9] un dépôt qui ne s'ouvre pas est une panne dite", str(absent))
    b.check(prive["registre"] == "" and prive["depots"] == [] and [x["adresse"] for x in prive["publications"]] == [f"{ir}/pdf/release-q3", f"{ir}/pdf/42"],
            "[C9] sans registre, les publications de sa page, une fois chacune ; ni les autres liens", str(prive))
    b.check(coupe["publications"] == [] and "503" in coupe["panne"], "[C9] une page en panne se dit, ce n'est pas « rien de publié »", str(coupe))
    b.check(lu == (("Q3 release",), "") and page["panne"] == "" and non_lu[0] == () and non_lu[1] != "", "[C9] une publication se lit en lignes ; illisible, elle dit pourquoi", str((lu, non_lu)))
    api = (BACKEND / "app" / "api" / "carte_v2.py").read_text(encoding="utf-8")
    b.check('"/v2/emetteurs/{emetteur}/carte/releve"' in api and "CARTE.demander_releve_courrier(" in api
            and "CARTE.ReleveRefuse" in api, "[L6] la route du bouton existe et dit ses refus")
    if front.exists():
        f = front.read_text(encoding="utf-8")
        b.check("/carte/releve`" in f and "releves={vue.releves}" in f,
                "[L6] l'écran de la carte porte le bouton et le sort de vos demandes")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
