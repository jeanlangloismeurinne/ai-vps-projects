"""Contrôle de M4, lot 5 — le classement des comptes établis et les corrections de famille (décision du
2026-12-05 : versions + corrections ; `roadmap/archive/V3-M4-comptes-segments.md` §5), et la route de l'écran
(C11, forme). Société fictive et fixtures réelles, dépôt EN MÉMOIRE : ni base, ni réseau, ni dépense.
Le même contrat contre une vraie base : `check_comptes_persist.py`. Rougi par `negatif_comptes_classement.sh`.

  [S]  la forme classée : relire des comptes classés rend un objet ÉGAL (NVDA avec ses trois rapports,
       RVMD, MSFT, JPM), mêmes ratios, même texte ; un nombre non fini est refusé à l'écriture
  [V]  les versions : la première est classée ; les mêmes comptes n'ajoutent rien ; des comptes qui
       changent ajoutent une version ; A → B → A : trois versions, la dernière (A) fait foi ; une vue en
       panne ou sans comptes n'est pas classée ; la version relue n'a PAS de ratios (recalculés)
  [F]  vos corrections : famille inconnue, auteur absent ou « systeme », motif trop court — refusées et
       rien n'est classé ; acceptée : classée, comptes rétablis avec elle (famille, auteur, motif), version
       neuve ; la plus récente l'emporte ; une correction vers une famille sans gabarit : aucune case
  [E]  la vue de l'écran : version qui fait foi, ratios recalculés égaux à ceux des comptes, historique
       des versions, corrections, familles ; un émetteur sans comptes se lit (tout vide)
  [B]  bout en bout par le déclencheur (`etude`) : les passages classent les comptes à chaque changement,
       pas un de plus quand rien ne change ; une correction en vigueur est appliquée au passage
  [A]  la route : GET rend la vue ; POST corrige (auteur = l'utilisateur, date du serveur) ; un corps qui
       porte un auteur ou une date : 422 ; une famille inconnue : 409 qui le dit ; la route n'importe des
       modules que leurs `contrat` (vérifié par `ast`)
"""
from __future__ import annotations

import ast
import asyncio
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_comptes as KC  # noqa: E402 — fixtures réelles et société fictive (détenteur unique)
import check_comptes_dossier as KD  # noqa: E402 — le monde fictif du dossier (détenteur unique)
from _harness import Bilan  # noqa: E402

from app.modules.comptes import contrat as C  # noqa: E402
from app.modules.comptes import serialisation as S  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402

EMETTEUR = KD.EMETTEUR


class Bilan2(Bilan):
    def check(self, condition: bool, label: str, detail: str = "") -> bool:
        return super().check(bool(condition), label + (f" — {detail}" if detail and not condition else ""))


def run(coro):
    try:
        return asyncio.run(coro)
    except Exception as exc:  # noqa: BLE001 — une panne est un échec nommé, pas un saut
        print(f"  panne : {type(exc).__name__}: {exc}")
        return None


def vue(c, demandes=None):
    return C.VueComptes(c.emetteur, c, C.demandes_au_fil(c) if demandes is None else demandes)


def _titres_nvda():
    r = json.loads((KC.FIXTURES / "comptes" / "NVDA_rapport_detaille.json").read_text(encoding="utf-8"))
    r["fichiers"] = {k: v.encode() for k, v in r["fichiers"].items()}
    return r


def verifier_forme(b):
    reels = {
        "NVDA": C.etablir_comptes(KC.fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document="d",
                                  rapports=[KC._rapport_reel("NVDA", a) for a in KC.NVDA_RAPPORTS]),
        "NVDA (titres)": C.etablir_comptes(KC.fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document="d",
                                           rapports=[_titres_nvda()]),
        "RVMD": C.etablir_comptes(KC.fixture("socle_comptes/RVMD.json"), emetteur="RVMD", document="d"),
        "MSFT": C.etablir_comptes(KC.fixture("socle_comptes/MSFT.json"), emetteur="MSFT", document="d"),
        "JPM": C.etablir_comptes(KC.fixture("comptes/JPM_famille.json"), emetteur="JPM", document="d"),
    }
    for nom, c in reels.items():
        texte = S.en_texte(c)
        relu = S.depuis_dict(json.loads(texte))
        b.check(relu == c and S.en_texte(relu) == texte,
                f"[S] {nom} réel : les comptes relus sont ÉGAUX à ceux classés ({len(texte) // 1024} Ko)")
        if c.etat == C.RECONSTITUES:
            b.check(C.ratios(relu) == C.ratios(c), f"[S] {nom} réel : mêmes ratios recalculés sur la version relue")
    try:
        v = S.depuis_dict(json.loads(S.en_texte(reels["NVDA"]))).ventilation
        ok = (isinstance(v, C.Ventilation) and v.cellules and v.decoupages and v.perimetres
              and v == reels["NVDA"].ventilation)
    except Exception:  # noqa: BLE001 — une forme perdue est un échec nommé, pas une panne
        ok = False
    b.check(ok, "[S] NVDA : cellules, découpages et périmètre de la ventilation traversent le classement")
    t = S.depuis_dict(json.loads(S.en_texte(reels["NVDA (titres)"]))).participations
    b.check(t and any(p.decision == "separe" for p in t) and t == reels["NVDA (titres)"].participations,
            "[S] NVDA : les titres de participation séparés et leurs faits traversent le classement")
    nan = replace(reels["RVMD"], cases=reels["RVMD"].cases[:1] + (replace(reels["RVMD"].cases[1], valeur=math.nan),))
    try:
        S.en_texte(nan)
        refuse = False
    except ValueError:
        refuse = True
    b.check(refuse, "[S] un nombre non fini est refusé à l'écriture")
    return reels


def verifier_versions(b, reels):
    async def s():
        d = C.DepotMemoire()
        a = KD.comptes(KC.societe_fictive())
        bb = KD.comptes(KC.societe_fictive(annees=range(2022, 2027)))   # un exercice de moins
        e1 = await C.ranger(d, vue(a), le="2026-12-01")
        e1bis = await C.ranger(d, vue(a), le="2026-12-02")
        n1 = len(await d.etablissements(EMETTEUR))
        e2 = await C.ranger(d, vue(bb), le="2026-12-03")
        relu_b = await C.lire_comptes_classes(d, EMETTEUR)
        e3 = await C.ranger(d, vue(a), le="2026-12-04")
        n3 = len(await d.etablissements(EMETTEUR))
        relu = await C.lire_comptes_classes(d, EMETTEUR)
        rien = [await C.ranger(d, None, le="x"), await C.ranger(d, C.VueComptes(EMETTEUR, erreur="panne"), le="x"),
                await C.ranger(d, C.VueComptes(EMETTEUR), le="x"),
                await C.ranger(d, C.VueComptes(EMETTEUR, bb, (), erreur="panne en route"), le="x")]
        n4 = len(await d.etablissements(EMETTEUR))
        brut = await d.etablissement(EMETTEUR, (await d.etablissements(EMETTEUR))[-1]["rang"])
        return a, bb, e1, e1bis, n1, e2, relu_b, e3, n3, relu, rien, n4, brut
    r = run(s())
    if r is None:
        b.check(False, "[V] le classement des versions a planté")
        return
    a, bb, e1, e1bis, n1, e2, relu_b, e3, n3, relu, rien, n4, brut = r
    b.check(a != bb, "[V] (fixture) les deux comptes fictifs diffèrent")
    b.check(e1 is not None and e1.comptes == a and e1.etabli_le == "2026-12-01" and len(e1.empreinte) == 64,
            "[V] la première version est classée, datée, avec son empreinte")
    b.check(n1 == 1 and e1bis == e1, "[V] les mêmes comptes n'ajoutent rien : la version classée fait foi",
            f"{n1} versions")
    b.check(e2 is not None and e2.empreinte != e1.empreinte and relu_b is not None and relu_b.comptes == bb,
            "[V] des comptes qui changent ajoutent une version, et c'est elle qu'on relit")
    b.check(n3 == 3 and e3.empreinte == e1.empreinte and e3.etabli_le == "2026-12-04",
            "[V] A → B → A : trois versions, la dernière (A) fait foi", f"{n3} versions")
    b.check(relu is not None and relu.comptes == a and relu.demandes == C.demandes_au_fil(a),
            "[V] la version relue est égale aux comptes et demandes classés")
    b.check(rien == [None, None, None, None] and n4 == 3, "[V] une vue absente, en panne ou sans comptes n'est pas classée")
    b.check(brut is not None and "ratios" not in json.dumps(brut) and "version_ratios" not in json.dumps(brut),
            "[V] la version classée ne porte aucun ratio (recalculés à la lecture)")


def verifier_corrections(b):
    async def s():
        monde, _ = await KD.nouveau_monde()
        d = C.DepotMemoire()
        refus = []
        for famille, auteur, motif in (("inconnue", "gerant", "une raison suffisante"),
                                       ("bancaire", "", "une raison suffisante"),
                                       ("bancaire", "systeme", "une raison suffisante"),
                                       ("bancaire", "gerant", "court")):
            try:
                await C.corriger_famille(d, monde.recueil, EMETTEUR, famille=famille, auteur=auteur, motif=motif,
                                         le="2026-12-05")
                refus.append(None)
            except C.CorrectionRefusee as exc:
                refus.append(str(exc))
        n_refus = (len(await d.corrections(EMETTEUR)), len(await d.etablissements(EMETTEUR)))
        return monde, d, refus, n_refus
    r = run(s())
    if r is None:
        b.check(False, "[F] les corrections ont planté")
        return
    monde, d, refus, n_refus = r
    b.check(all(refus) and "inconnue" in refus[0] and "auteur" in refus[1] and "auteur" in refus[2]
            and "pourquoi" in refus[3], "[F] famille inconnue, auteur absent ou « systeme », motif court : refusés, motif dit",
            f"{refus}")
    b.check(n_refus == (0, 0), "[F] une correction refusée ne classe rien", f"{n_refus}")

    # Une correction acceptée sur un recueil qui a des données structurées : celui du bout en bout.
    async def s2():
        monde, _ = await KD.nouveau_monde()
        monde = replace(monde, comptes=C.DepotMemoire())
        await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        for j in range(1, 4):
            await T.passer(monde, EMETTEUR, le=f"2026-12-0{j}")
        avant = await C.lire_comptes_classes(monde.comptes, EMETTEUR)
        n_avant = len(await monde.comptes.etablissements(EMETTEUR))
        e = await C.corriger_famille(monde.comptes, monde.recueil, EMETTEUR, famille="bancaire", auteur=E.UTILISATEUR,
                                     motif="activité de dépôt constatée au rapport", le="2026-12-05")
        e2 = await C.corriger_famille(monde.comptes, monde.recueil, EMETTEUR, famille="generaliste",
                                      auteur=E.UTILISATEUR, motif="retour au généraliste après revue", le="2026-12-06")
        vigueur = await C.correction_en_vigueur(monde.comptes, EMETTEUR)
        return avant, n_avant, e, e2, vigueur, len(await monde.comptes.etablissements(EMETTEUR))
    r = run(s2())
    if r is None:
        b.check(False, "[F] la correction acceptée a planté")
        return
    avant, n_avant, e, e2, vigueur, n = r
    b.check(avant is not None and avant.comptes.famille.auteur == C.AUTEUR_SYSTEME and n_avant >= 1,
            "[F] (fixture) avant correction : comptes classés, famille du système", f"{avant and avant.comptes.famille}")
    b.check(e is not None and e.comptes.famille.id == "bancaire" and e.comptes.famille.auteur == E.UTILISATEUR
            and "activité de dépôt" in e.comptes.famille.motif and e.etabli_le == "2026-12-05",
            "[F] correction acceptée : comptes rétablis avec elle (famille, auteur, motif), version datée du jour",
            f"{e and e.comptes.famille}")
    b.check(e is not None and e.comptes.etat == C.FAMILLE_SANS_GABARIT and not e.comptes.cases,
            "[F] corrigée vers une famille sans gabarit : aucune case, jamais des comptes industriels")
    b.check(e2 is not None and e2.comptes.famille.id == "generaliste" and e2.comptes.famille.auteur == E.UTILISATEUR
            and vigueur == {"famille": "generaliste", "auteur": E.UTILISATEUR, "motif": "retour au généraliste après revue"}
            and n == n_avant + 2, "[F] la plus récente l'emporte, chaque correction ajoute une version", f"{vigueur} {n}")


def verifier_ecran(b, reels):
    async def s():
        d = C.DepotMemoire()
        vide = await C.vue_ecran(d, "NVDA")
        await C.ranger(d, vue(reels["NVDA"]), le="2026-12-01")
        await d.ajouter_correction({"emetteur": "NVDA", "famille": "generaliste", "auteur": "gerant",
                                    "motif": "confirmation de la grille", "le": "2026-12-02"})
        return vide, await C.vue_ecran(d, "NVDA"), await C.vue_ecran(d, "JPM"), await d.etablissement("JPM", 1)
    r = run(s())
    if r is None:
        b.check(False, "[E] la vue de l'écran a planté")
        return
    vide, v, autre, croise = r
    b.check(vide["etablissement"] is None and vide["ratios"] is None and vide["versions"] == []
            and vide["corrections"] == [] and {f["id"] for f in vide["familles"]} >= {"generaliste", "bancaire"},
            "[E] un émetteur sans comptes se lit : rien d'établi, les familles proposées", f"{vide}")
    b.check(v["etablissement"] and v["etablissement"]["comptes"]["emetteur"] == "NVDA"
            and v["ratios"] == json.loads(json.dumps(C.ratios(reels["NVDA"]), allow_nan=False))
            and len(v["versions"]) == 1 and v["corrections"][0]["auteur"] == "gerant",
            "[E] la version qui fait foi, les ratios recalculés, l'historique et les corrections")
    lignes = {l["id"]: l["libelle"] for e in (v["gabarit"] or []) for l in e["lignes"]}
    cases = {c["ligne"] for c in v["etablissement"]["comptes"]["cases"]} if v["etablissement"] else set()
    b.check(v["gabarit"] and len(v["gabarit"]) >= 3 and cases and cases <= set(lignes) and all(lignes.values()),
            "[E] le gabarit lisible : chaque ligne des cases a son libellé, états dans l'ordre", f"{cases - set(lignes)}")
    b.check(json.dumps(v, allow_nan=False) and autre["etablissement"] is None and autre["versions"] == []
            and croise is None,
            "[E] la vue est du JSON strict ; un autre émetteur ne voit rien de celui-ci")


def verifier_bout(b):
    async def s():
        monde, _ = await KD.nouveau_monde()
        monde = replace(monde, comptes=C.DepotMemoire())
        await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        traces = []
        for j in range(1, 13):
            await T.passer(monde, EMETTEUR, le=f"2026-12-{j:02d}")
            traces.append(len(await monde.comptes.etablissements(EMETTEUR)))
        return monde, traces
    r = run(s())
    if r is None:
        b.check(False, "[B] le bout en bout a planté")
        return
    monde, traces = r
    b.check(traces and traces[0] >= 1, "[B] le premier passage qui établit les comptes les classe", f"{traces}")
    b.check(traces == sorted(traces) and traces[-1] == traces[-2] and 2 <= traces[-1] <= 4,
            "[B] une version par changement (vagues de demandes), aucune quand rien ne change", f"{traces}")

    async def s2():
        monde, _ = await KD.nouveau_monde()
        monde = replace(monde, comptes=C.DepotMemoire())
        await monde.comptes.ajouter_correction({"emetteur": EMETTEUR, "famille": "bancaire", "auteur": "gerant",
                                                "motif": "décidé avant l'ouverture", "le": "2026-12-01"})
        await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        for j in range(1, 4):
            await T.passer(monde, EMETTEUR, le=f"2026-12-0{j}")
        return await C.lire_comptes_classes(monde.comptes, EMETTEUR)
    e = run(s2())
    b.check(e is not None and e.comptes.famille.id == "bancaire" and e.comptes.famille.auteur == "gerant",
            "[B] la correction en vigueur est appliquée au passage", f"{e and e.comptes.famille}")

    # Pas fait, méthode changée (passage réel du 2026-12-05 : une règle corrigée ne touchait plus NVDA).
    async def s3():
        from app.modules.comptes import coeur as CC
        monde, _ = await KD.nouveau_monde()
        monde = replace(monde, comptes=C.DepotMemoire())
        await T.mettre_a_l_etude(monde, EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        for j in range(1, 13):
            await T.passer(monde, EMETTEUR, le=f"2026-12-{j:02d}")
        avant = len(await monde.comptes.etablissements(EMETTEUR))
        d_origine = CC.referentiel
        CC.referentiel = lambda: {**d_origine(), "version": d_origine()["version"] + "-methode-neuve"}
        try:
            await T.passer(monde, EMETTEUR, le="2026-12-13")
            apres = len(await monde.comptes.etablissements(EMETTEUR))
            await T.passer(monde, EMETTEUR, le="2026-12-14")
            encore = len(await monde.comptes.etablissements(EMETTEUR))
            e = await C.lire_comptes_classes(monde.comptes, EMETTEUR)
        finally:
            CC.referentiel = d_origine
        return avant, apres, encore, e.comptes.version_referentiel if e else None
    r = run(s3())
    b.check(r is not None and r[1] == r[0] + 1 and r[2] == r[1] and str(r[3]).endswith("-methode-neuve"),
            "[B] pas fait, méthode changée : les comptes sont refaits une fois sous la méthode courante, "
            "puis plus rien", f"{r}")


class _FauxContexte:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *exc):
        return False


class _FausseConnexion:
    def transaction(self):
        return _FauxContexte(None)


def verifier_route(b, reels):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import comptes_v2 as A

    monde_r = run(KD.nouveau_monde())
    if monde_r is None:
        b.check(False, "[A] (fixture) le monde fictif n'a pas pu être construit")
        return
    monde, _ = monde_r
    d = C.DepotMemoire()
    run(C.ranger(d, vue(reels["NVDA"]), le="2026-12-01"))
    A.get_db_session = lambda: _FauxContexte(_FausseConnexion())
    A.COMPTES.depot_base = lambda _c: d
    A.R.depot_base = lambda _c: monde.recueil
    app = FastAPI()
    app.include_router(A.router)
    cl = TestClient(app, raise_server_exceptions=False)
    g = cl.get("/v2/emetteurs/NVDA/comptes")
    b.check(g.status_code == 200 and g.json()["etablissement"]["comptes"]["emetteur"] == "NVDA" and g.json()["ratios"],
            "[A] GET rend la version qui fait foi et ses ratios", f"{g.status_code}")
    for corps in ({"famille": "bancaire", "motif": "une raison suffisante", "auteur": "x"},
                  {"famille": "bancaire", "motif": "une raison suffisante", "le": "2020-01-01"}):
        p = cl.post("/v2/emetteurs/NVDA/comptes/famille", json=corps)
        b.check(p.status_code == 422, f"[A] un corps qui porte {set(corps) - {'famille', 'motif'}} : 422", f"{p.status_code}")
    p = cl.post("/v2/emetteurs/NVDA/comptes/famille", json={"famille": "inconnue", "motif": "une raison suffisante"})
    b.check(p.status_code == 409 and "inconnue" in p.json()["detail"], "[A] famille inconnue : 409 qui le dit",
            f"{p.status_code} {p.text[:200]}")
    p = cl.post(f"/v2/emetteurs/{EMETTEUR}/comptes/famille", json={"famille": "bancaire", "motif": "une raison suffisante"})
    corr = run(d.corrections(EMETTEUR)) or []
    b.check(p.status_code == 200 and corr and corr[-1]["auteur"] == E.UTILISATEUR and len(corr[-1]["le"]) == 10,
            "[A] POST corrige : auteur = l'utilisateur, date du serveur", f"{p.status_code} {corr}")

    arbre = ast.parse(Path(A.__file__).read_text(encoding="utf-8"))
    hors = [n.module for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom) and n.module
            and n.module.startswith("app.modules.") and not any(a.name == "contrat" for a in n.names)]
    hors += [n.module + "." + a.name for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom) and n.module
             and n.module.startswith("app.modules.") for a in n.names if a.name != "contrat"]
    b.check(not hors, "[A] la route n'importe des modules que leurs `contrat`", f"{hors}")


def main() -> int:
    b = Bilan2()
    reels = verifier_forme(b)
    verifier_versions(b, reels)
    verifier_corrections(b)
    verifier_ecran(b, reels)
    verifier_bout(b)
    verifier_route(b, reels)
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
