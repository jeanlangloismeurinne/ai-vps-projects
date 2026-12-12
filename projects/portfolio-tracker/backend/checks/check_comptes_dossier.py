"""Contrôle de M4, lot 4 — les demandes au fil du dossier (acceptation C8, `roadmap/archive/V3-M4-comptes-segments.md`
§2 et §3). Société fictive et fixtures réelles, sans base, sans réseau, sans dépense. Rougi par
`negatif_comptes_dossier.sh`.

  [F]  la règle (pure) : ce que M4 demande au vu de ses comptes — les comptes intermédiaires depuis la
       clôture quand des cases en viennent ; les rapports détaillés depuis la clôture quand un manque la
       touche ; les seuls rapports annuels antérieurs quand il ne reste qu'un manque d'avant ; une
       (genre, date) une fois ; une règle ajoutée au référentiel est appliquée sans code ; une règle mal
       formée est refusée ; rien sans comptes
  [N]  la même règle sur les comptes réels NVDA et RVMD (fixtures)
  [P]  le pas des comptes conduit par le chef de dossier : demandes lancées et journalisées, suivies
       sans bruit, une demande de plus en route journalisée, chaque demande une fois, un échec relancé
       une fois, une panne nommée ; un dossier terminé reprend quand le parcours s'allonge
  [B]  bout en bout par le déclencheur (`etude`), collecte simulée : la première vague depuis la
       clôture, puis la remontée aux rapports annuels, chaque demande collectée une fois, le dossier
       terminé ; ce qui a été demandé et quand se lit aux passages notés (option C)
"""
from __future__ import annotations

import asyncio
import copy
import json
import sys
from dataclasses import replace
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _harness import Bilan  # noqa: E402
from check_comptes import (  # noqa: E402
    avec_concept, bilan_fictif, fixture, societe_fictive, un_trimestre, FIXTURES,
)
from check_etude import Evaluateur, Outils, transaction_memoire  # noqa: E402

from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.comptes import coeur as CC  # noqa: E402
from app.modules.comptes import contrat as C  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

EMETTEUR = "FICTIVE-DOSSIER"
SITE = "fictive-dossier.example"
CLOTURE = "2025-12-31"
INTER = "comptes_intermediaires"
DETAIL = "donnees_detaillees_du_rapport"
ANNUELS = "donnees_detaillees_des_rapports_annuels"


class Bilan2(Bilan):
    def check(self, condition: bool, label: str, detail: str = "") -> bool:
        return super().check(bool(condition), label + (f" — {detail}" if detail and not condition else ""))


def run(coro):
    try:
        return asyncio.run(coro)
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        print(f"  (scénario planté : {type(exc).__name__}: {exc})")
        return None


def essai(fn, *a, **k):
    try:
        return fn(*a, **k), None
    except Exception as exc:  # noqa: BLE001
        return None, exc


def gd(demandes):
    return [(d.genre, d.depuis) for d in demandes or ()]


def comptes(faits, rapports=(), emetteur=EMETTEUR):
    return C.etablir_comptes(faits, emetteur=emetteur, document="doc", rapports=list(rapports))


# Les rapports détaillés de la société fictive : un rapport annuel publié le 20/02 de l'année a couvre
# les bilans du 31/12 de a−1 et a−2 ; le rapport du deuxième trimestre 2026 couvre le 30/06/2026.
CONNUS = [f"{a}-12-31" for a in range(2020, 2026)] + ["2026-06-30"]


def rapport_annuel(a):
    r = bilan_fictif(instants=[i for i in (f"{a - 2}-12-31", f"{a - 1}-12-31") if i in CONNUS])
    return {**r, "depot": f"0000000000-{a % 100:02d}-000001", "publie_le": f"{a}-02-20"}


def rapport_trimestre():
    r = bilan_fictif(instants=["2026-06-30"])
    return {**r, "depot": "0000000000-26-000002", "publie_le": "2026-08-05"}


def donnees_structurees(faits) -> bytes:
    """Les faits fictifs au format réel des données structurées (vocabulaire → concept → unités)."""
    us = {}
    for concept, points in faits.items():
        for p in points:
            u = p["unit"]
            us.setdefault(concept, {"units": {}})["units"].setdefault(u, []).append(
                {k: v for k, v in p.items() if k != "unit"})
    return json.dumps({"entityName": "Fictive Dossier", "facts": {"us-gaap": us}}).encode()


# ── La collecte simulée (famille « site ») ─────────────────────────────────────────────────────────

class Collecte:
    nom = "site_simule"
    famille = AD.SITE

    def __init__(self) -> None:
        self.appels: list[tuple[str, str]] = []

    def sait(self, genre):
        return genre in ("derniers_comptes_annuels", "donnees_comptables_structurees", INTER, DETAIL, ANNUELS)

    @staticmethod
    def _trouve(depot, partie, publie, contenu, media):
        return AD.Trouve(R.Provenance(adaptateur="site_simule", adresse=f"https://{SITE}/{depot}/{partie}",
                                      identifiant=depot, partie=partie, publie_le=publie), contenu, media)

    def _rapport(self, r):
        # Les fichiers réels d'un dépôt sont propres à ce dépôt (dates dans les noms et les liens) : la
        # marque du dépôt le reproduit, sinon deux dépôts partageraient une pièce identique.
        return [self._trouve(r["depot"], f"XBRL {nom}", r["publie_le"],
                             contenu + f"<!-- {r['depot']} -->".encode(), "application/xml")
                for nom, contenu in sorted(r["fichiers"].items())]

    async def chercher(self, appel):
        d = appel.demande
        self.appels.append((d.genre, d.depuis))
        t = []
        if d.genre == "derniers_comptes_annuels":
            t = [self._trouve("0000000000-26-000001", "rapport", "2026-02-20",
                              b"<html><body><p>Fictive Dossier annual report.</p></body></html>", "text/html")]
        elif d.genre == "donnees_comptables_structurees":
            t = [self._trouve("donnees", "donnees", "2026-08-06", donnees_structurees(societe_fictive()),
                              "application/json")]
        elif d.genre == INTER and d.depuis <= "2026-08-05":
            t = [self._trouve("0000000000-26-000002", "trimestre", "2026-08-05",
                              b"<html><body><p>Fictive Dossier quarterly report.</p></body></html>", "text/html")]
        elif d.genre == DETAIL:
            for r in [rapport_annuel(2026), rapport_trimestre()]:
                if r["publie_le"] >= d.depuis:
                    t += self._rapport(r)
        elif d.genre == ANNUELS:
            for a in range(2021, 2027):
                if f"{a}-02-20" >= d.depuis:
                    t += self._rapport(rapport_annuel(a))
        if not t:
            return AD.Trouvaille(raison="rien_publie", detail=f"rien depuis le {d.depuis}")
        return AD.Trouvaille(trouves=t, depense=CD.Depense())


async def nouveau_monde():
    ed, rd, kd, td = E.DepotMemoire(), R.DepotMemoire(), K.DepotMemoire(), T.DepotMemoire()
    chef = CD.RangementMemoire()
    await E.etablir_fiche(ed, EMETTEUR, raison_sociale="Fictive Dossier Corp", auteur=E.UTILISATEUR,
                          motif="ouverture", le="2026-12-01", lieux=[("site", SITE)])
    col = Collecte()
    monde = T.Monde(etude=td, chef=chef, emetteurs=ed, recueil=rd, connaissance=kd, outils=Outils([col]),
                    evaluateur=Evaluateur(), transaction=transaction_memoire(chef, ed, rd, kd))
    return monde, col


# ── Le pas, conduit par le chef de dossier (sans déclencheur) ─────────────────────────────────────

def travail(d, statut, **k):
    return {"cle": R.Demande(d[0], EMETTEUR, depuis=d[1]).cle, "statut": statut, "motif": k.get("motif", ""),
            "depense": {"modeles_usd": 0.0, "web_usd": k.get("web", 0.0)}, "declare": {"modeles_usd": 0.0, "web_usd": 0.0},
            **({"indisponible": k["indisponible"]} if "indisponible" in k else {})}


def passage(etat, vue, travaux=(), parcours_avant=()):
    envoi = R.Envoi()
    vt = R.VueTravaux({t["cle"]: t for t in travaux})
    pas = list(parcours_avant) + [C.pas_comptes("comptes", EMETTEUR, vue, vt, envoi)]
    return CD.avancer(etat, pas, lecture_humaine={"comptes": False, "autre": False}), envoi


def main() -> int:
    b = Bilan2()
    fictive = societe_fictive()

    # ── [F] la règle ────────────────────────────────────────────────────────────────────────
    c0 = comptes(fictive)
    d0 = C.demandes_au_fil(c0)
    b.check(gd(d0) == [(INTER, CLOTURE), (DETAIL, CLOTURE)],
            "[F] sans rapport détaillé : les comptes intermédiaires et les rapports détaillés depuis la clôture, rien d'avant",
            f"{gd(d0)}")
    b.check(len(d0) == 2 and "2026-06-30" in d0[0].motif and "titres" in d0[1].motif and "ventilation" in d0[1].motif
            and d0[1].regles == ("rapports_depuis_la_cloture",),
            "[F] une (genre, date) demandée une fois, ses motifs réunis et datés", f"{d0}")
    c1 = comptes(fictive, [rapport_annuel(2026), rapport_trimestre()])
    d1 = C.demandes_au_fil(c1)
    b.check(gd(d1) == [(INTER, CLOTURE), (ANNUELS, "2020-12-31")],
            "[F] les bilans depuis la clôture lus : seuls les rapports annuels, depuis le plus ancien bilan manquant",
            f"{gd(d1)}")
    c1b = comptes(fictive, [rapport_annuel(2026)])
    b.check(gd(C.demandes_au_fil(c1b)) == [(INTER, CLOTURE), (DETAIL, CLOTURE)],
            "[F] tant qu'un bilan d'après la clôture manque, on ne remonte pas aux rapports antérieurs",
            f"{gd(C.demandes_au_fil(c1b))}")
    tous = [rapport_annuel(a) for a in range(2021, 2027)] + [rapport_trimestre()]
    c2 = comptes(fictive, tous)
    b.check(gd(C.demandes_au_fil(c2)) == [(INTER, CLOTURE)] and not any(m.objet == "titres_non_lus" for m in c2.manques),
            "[F] tous les bilans lus : plus que les comptes intermédiaires (pièces des cases d'après la clôture)",
            f"{gd(C.demandes_au_fil(c2))} {[m.objet for m in c2.manques]}")
    ct = comptes(un_trimestre())
    b.check(gd(C.demandes_au_fil(ct)) == [(INTER, "2026-06-30"), (DETAIL, "2026-06-30")],
            "[F] une société sans exercice : on compte depuis son dernier bilan", f"{gd(C.demandes_au_fil(ct))}")
    b.check(C.demandes_au_fil(comptes({})) == () and
            C.demandes_au_fil(comptes(avec_concept(fictive, "Deposits", 0.5))) == (),
            "[F] sans comptes (aucune donnée, famille sans gabarit) : rien à demander")
    b.check(all(m.periodes for m in c0.manques if m.objet == "titres_non_lus")
            and next(m for m in c0.manques if m.objet == "titres_non_lus").periodes[-1] == "2026-06-30",
            "[F] le manque des titres porte ses dates")

    ref = copy.deepcopy(CC.referentiel())
    anc = CC.referentiel
    try:
        ref2 = copy.deepcopy(ref)
        ref2["demandes_au_fil_du_dossier"]["regles"].append(
            {"id": "annonces", "genre": "annonces_importantes", "quand": "manque_depuis_la_cloture",
             "manques": ["ventilation_non_lue"]})
        CC.referentiel = lambda: ref2
        b.check(gd(C.demandes_au_fil(c0)) == [(INTER, CLOTURE), (DETAIL, CLOTURE), ("annonces_importantes", CLOTURE)],
                "[F] une règle ajoutée au référentiel est appliquée sans code", f"{gd(C.demandes_au_fil(c0))}")
        for casse, quoi in ((lambda r: r.update(quand="quand_inconnu"), "condition inconnue"),
                            (lambda r: r.update(manques=["manque_inconnu"]), "manque inconnu"),
                            (lambda r: r.update(genre=""), "sans genre")):
            ref3 = copy.deepcopy(ref)
            casse(ref3["demandes_au_fil_du_dossier"]["regles"][1])
            CC.referentiel = lambda: ref3
            _, exc = essai(C.demandes_au_fil, c0)
            b.check(isinstance(exc, C.ReferentielInvalide), f"[F] une règle mal formée est refusée ({quoi})", f"{exc!r}")
    finally:
        CC.referentiel = anc

    # ── [N] les comptes réels ───────────────────────────────────────────────────────────────
    nvda = fixture("socle_comptes/NVDA.json")
    dn = C.demandes_au_fil(comptes(nvda, emetteur="NVDA"))
    b.check(gd(dn) == [(INTER, "2026-01-25"), (DETAIL, "2026-01-25")],
            "[N] NVDA réel : comptes intermédiaires et rapports détaillés depuis la clôture du 25/01/2026", f"{gd(dn)}")
    r10k = json.loads((FIXTURES / "comptes" / "NVDA_rapport_detaille.json").read_text(encoding="utf-8"))
    r10k["fichiers"] = {k: v.encode() for k, v in r10k["fichiers"].items()}
    cn = comptes(nvda, [r10k], emetteur="NVDA")
    nl = next((m for m in cn.manques if m.objet == "titres_non_lus"), None)
    b.check(gd(C.demandes_au_fil(cn)) == [(INTER, "2026-01-25"), (DETAIL, "2026-01-25")]
            and nl and "2026-07-26" in nl.periodes and "2026-01-25" not in nl.periodes,
            "[N] NVDA réel avec son rapport annuel : le bilan du 26/07/2026 manque encore, on ne remonte pas",
            f"{gd(C.demandes_au_fil(cn))} {nl and nl.periodes}")
    rv = comptes(fixture("socle_comptes/RVMD.json"), emetteur="RVMD")
    drv = C.demandes_au_fil(rv)
    clo = max(p.fin for p in rv.periodes if p.nature == "exercice")
    b.check([g for g, _ in gd(drv)] == [INTER, DETAIL] and all(dt == clo for _, dt in gd(drv)),
            "[N] RVMD réel : les mêmes demandes, depuis sa propre clôture", f"{gd(drv)} {clo}")

    # ── [P] le pas et le chef de dossier ────────────────────────────────────────────────────
    vue0 = C.VueComptes(EMETTEUR, c0, d0)
    e1, env1 = passage(CD.EtatDossier(EMETTEUR), vue0)
    b.check(gd(env1.a_lancer) == gd(d0) and dict(e1.en_cours).get("comptes"),
            "[P] le pas lance ses demandes (rangées avec l'état) et reste en cours", f"{gd(env1.a_lancer)} {e1.en_cours}")
    l1 = [l for l in e1.journal if l.pas == "comptes" and l.evenement == CD.EN_COURS]
    b.check(l1 and "demandé au fil du dossier" in l1[-1].detail and f"{INTER}" in l1[-1].detail
            and f"depuis le {CLOTURE}" in l1[-1].detail,
            "[P] ce qui est demandé, depuis quand et pourquoi est au journal du dossier", f"{l1}")
    lancees = [travail(d, R.LANCEE) for d in gd(d0)]
    e2, env2 = passage(e1, vue0, lancees)
    b.check(e2 is e1 and not env2.a_lancer,
            "[P] une demande en route : suivie sans relance ni ligne de journal")
    repondues = [travail(d, R.REPONDUE) for d in gd(d0)]
    vue1 = C.VueComptes(EMETTEUR, c1, d1)
    e3, env3 = passage(e2, vue1, repondues)
    l3 = [l for l in e3.journal if l.pas == "comptes" and l.evenement == CD.EN_COURS]
    b.check(gd(env3.a_lancer) == [(ANNUELS, "2020-12-31")] and len(l3) == len(l1) + 1
            and ANNUELS in l3[-1].detail and "comptes" not in e3.faits,
            "[P] une demande de plus en route : lancée et journalisée, le pas reste en cours",
            f"{gd(env3.a_lancer)} {l3[-1:]}")
    tout = repondues + [travail((ANNUELS, "2020-12-31"), R.REPONDUE)]
    vue2 = C.VueComptes(EMETTEUR, c2, C.demandes_au_fil(c2))
    e4, env4 = passage(e3, vue2, tout)
    b.check("comptes" in e4.faits and e4.arret.motif == CD.ARRET_PARCOURS_TERMINE and not env4.a_lancer,
            "[P] tout est répondu : le pas aboutit sans rien relancer", f"{e4.arret} {gd(env4.a_lancer)}")
    sans = C.VueComptes(EMETTEUR, replace(c2, manques=()), (C.DemandeAuFil(INTER, CLOTURE, ("x",), "m"),))
    e5, _ = passage(CD.EtatDossier(EMETTEUR), sans, [travail((INTER, CLOTURE), R.REPONDUE)])
    b.check("comptes" in e5.faits and not e5.reserves,
            "[P] rien ne manque : « fait », sans réserve", f"{e5.reserves}")
    e6, env6 = passage(CD.EtatDossier(EMETTEUR), vue1,
                       repondues + [travail((ANNUELS, "2020-12-31"), R.REPONDUE, indisponible="rien_publie — rien")])
    res = dict(e6.reserves).get("comptes", "")
    b.check(not env6.a_lancer and "comptes" in e6.faits and "titres" in res and "rien n'a répondu" in res,
            "[P] une demande à laquelle rien n'a répondu n'est pas relancée ; la réserve nomme ce qui manque",
            f"{gd(env6.a_lancer)} {res}")
    ech = [travail(d, R.ECHOUEE, motif="le registre ne répond plus") for d in gd(d0)]
    f1, envf1 = passage(e1, vue0, ech)
    b.check(dict(f1.echecs).get("comptes") == 1 and gd(envf1.a_lancer) == gd(d0)
            and any(l.evenement == CD.ECHEC and "ne répond plus" in l.detail for l in f1.journal),
            "[P] une collecte en échec en route : le pas échoue (motif nommé), le chef le relance une fois et il relance ses demandes",
            f"{f1.echecs} {gd(envf1.a_lancer)}")
    f2, envf2 = passage(f1, vue0, ech)
    b.check(f2.arret.motif == CD.ARRET_ECHEC_REPETE and f2.arret.pas == "comptes" and "ne répond plus" in f2.arret.detail
            and not envf2.a_lancer,
            "[P] deuxième échec : arrêt qui nomme les comptes et la cause, pas de troisième essai", f"{f2.arret}")
    g1, _ = passage(CD.EtatDossier(EMETTEUR), C.VueComptes(EMETTEUR, erreur="données structurées illisibles : x"))
    b.check(g1.arret.motif == CD.ARRET_ECHEC_REPETE and "illisibles" in g1.arret.detail,
            "[P] des comptes qui n'ont pas pu être établis : un arrêt nommé, jamais un silence", f"{g1.arret}")
    g2, envg2 = passage(CD.EtatDossier(EMETTEUR), None)
    b.check(dict(g2.en_cours).get("comptes", "").startswith("comptes à établir") and not envg2.a_lancer,
            "[P] comptes non établis à ce passage : le pas attend le suivant", f"{g2.en_cours}")

    autre = CD.Pas(nom="autre", module="autre", executer=lambda ctx: CD.Resultat(CD.FAIT))
    appels = []
    autre_compte = CD.Pas(nom="autre", module="autre",
                          executer=lambda ctx: (appels.append(1), CD.Resultat(CD.FAIT))[1])
    fini = CD.avancer(CD.EtatDossier(EMETTEUR), [autre], lecture_humaine={"autre": False})
    b.check(fini.arret.motif == CD.ARRET_PARCOURS_TERMINE, "[P] (préalable) un dossier terminé sur l'ancien parcours")
    repris, envr = passage(fini, vue0, parcours_avant=[autre_compte])
    b.check(any(l.evenement == "parcours_allonge" and "comptes" in l.detail for l in repris.journal)
            and not appels and gd(envr.a_lancer) == gd(d0) and dict(repris.en_cours).get("comptes"),
            "[P] le parcours s'allonge : le dossier terminé reprend pour le seul pas nouveau, ce qui est fait reste fait",
            f"{[l.evenement for l in repris.journal]} {appels}")
    pause = replace(fini, arret=replace(fini.arret, motif=CD.ARRET_PAUSE_DEPENSE))
    en_pause, envp = passage(pause, vue0, parcours_avant=[autre])
    b.check(en_pause is pause and not envp.a_lancer,
            "[P] un dossier en pause de dépense ne reprend pas parce que le parcours s'allonge")

    # ── [B] bout en bout par le déclencheur ─────────────────────────────────────────────────
    async def s_bout():
        monde, col = await nouveau_monde()
        await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        jours = [f"2026-12-{j:02d}" for j in range(1, 13)]
        rendus = []
        for le in jours:
            rendus.append(await T.passer(monde, EMETTEUR, le=le))
            et = CD.lire_etat(await monde.chef.ouvrir(EMETTEUR), EMETTEUR)
            if et.arret and et.arret.motif == CD.ARRET_PARCOURS_TERMINE:
                break
        return col, rendus, CD.lire_etat(await monde.chef.ouvrir(EMETTEUR), EMETTEUR), await monde.etude.passages(EMETTEUR)
    r = run(s_bout())
    col, rendus, fin, notes = r if r else (None, [], None, [])
    appels = col.appels if col else []
    b.check(appels == [("derniers_comptes_annuels", ""), ("donnees_comptables_structurees", ""),
                       (INTER, CLOTURE), (DETAIL, CLOTURE), (ANNUELS, "2020-12-31")],
            "[B] le besoin initial, puis la première vague depuis la clôture, puis la remontée aux rapports annuels — chaque demande collectée une fois",
            f"{appels}")
    b.check(fin and fin.arret and fin.arret.motif == CD.ARRET_PARCOURS_TERMINE and "comptes" in fin.faits,
            "[B] le dossier va au bout seul, comptes compris", f"{fin and (fin.faits, fin.arret)}")
    evts = [(n["le"], e) for n in notes for e in n.get("evenements") or ()
            if e.startswith(f"comptes : {CD.EN_COURS}") and "demandé au fil du dossier" in e]
    b.check(len(evts) == 2 and evts[0][0] < evts[1][0] and DETAIL in evts[0][1] and ANNUELS in evts[1][1]
            and f"depuis le {CLOTURE}" in evts[0][1] and "depuis le 2020-12-31" in evts[1][1],
            "[B] option C : ce que les comptes ont demandé, depuis quand et à quelle date se lit aux passages notés",
            f"{evts}")
    reserve = dict(fin.reserves).get("comptes", "") if fin else "?"
    b.check(fin and "titres de participation non séparés" not in reserve,
            "[B] après la remontée, aucun bilan ne reste sans données détaillées", f"{reserve}")

    return b.summary()


if __name__ == "__main__":
    # Ce contrôle mène le dossier au bout pour les comptes : la relecture de la carte (M6, question 3 → a) coupée le
    # temps du contrôle ; son arrêt est prouvé par `check_etude` [L1] et `check_carte_dossier`.
    from check_etude import relecture
    with relecture(carte=False):
        code = main()
    sys.exit(code)
