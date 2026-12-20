"""Lot C ter — une relève part de la carte validée (M4 rouvert : `roadmap/V3/M4-reouverture-refaits.md`, « Lot C
ter », lignes T1-T6 et T8) sur la société FICTIVE de la carte : aucune base, aucun réseau, aucun modèle, aucune
dépense. Rougi par `negatif_carte_reconduction.sh`.

*Ce que ferait un vrai fonds* : l'analyste qui reçoit le trimestriel reprend la note approuvée par son gérant et n'y
touche que ce que le document change ; ce que le gérant a retenu reste retenu tant qu'il ne l'abandonne pas.

  [T1] carte relevée après votre validation : chaque axe et débat validé dont les lignes existent est montré à
       reconduire (reconductible, daté du jour où vous l'avez retenu, sa pièce) ; rien sur la carte validée
  [T2] une ligne disparue : montré non reconductible, motif nommé ; reconduit quand même → refusé ; abandonné → rangé
  [T3] votre validation suivante : chaque axe et débat précédent reconduit ou abandonné, sinon refusée (nommé) ;
       reconduit = origine `reconduit`, pièce, point d'arrivée et date d'origine repris ; rang hors bornes, en double,
       reconduit ET abandonné, champ en plus : refusés ; relue à l'identique
  [T4] la lecture d'une carte relevée après validation reçoit ce que vous avez retenu (consigne et message) ; une
       proposition au nom d'un axe retenu, ou au point d'arrivée d'un débat retenu, est retirée et nommée ; une
       validation antérieure au contrat 2.6.0 retrouve le point d'arrivée de ses débats par leur pièce
  [T5] chaque proposition est marquée « document nouveau » (pièce d'un document que la carte validée n'avait pas
       lu) ou « déjà lu » ; la carte garde ses documents lus ; à défaut (carte antérieure), le courrier arrivé depuis
  [T6] sans validation : ni consigne ni message ajoutés, aucune marque
  [T9] option A : un métier de la carte validée (mêmes segments publiés, sans segment le même nom) garde son
       découpage et ses sous-marchés, pièces comprises, même si le modèle répondrait autrement ; tous reconduits :
       aucun appel au modèle pour le découpage ; un métier renommé (présentation changée) lui est seul demandé
  [T8] l'écran : la section des reconduits, cochés d'avance, leurs abandons envoyés ; la marque des propositions
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — `etablir` au dossier, la collecte réglée (détenteur unique)
import check_comptes_dossier as KD  # noqa: E402 — le bilan
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import rangement as RG  # noqa: E402
from app.modules.carte import serialisation as S  # noqa: E402

b = KD.Bilan2()
EM, JOUR = CF.EMETTEUR, CF.LE
PLUS_TARD = "2026-12-20"
ECRAN = Path("/frontend/components/v2/CarteEmetteur.js")
NOUVELLE = "Our products include the Zeta Analyzer 4."
# Un débat nouveau, cité dans un document déjà lu, d'un autre point d'arrivée que celui retenu.
OMEGA = {"question": "Omega Diagnostics mérite-t-il sa ligne une fois l'accord conclu ?", "lignes": ["Omega Diagnostics"],
         "phrase": CF.DEBATS[0]["phrase"],
         "arrivee": [{"geste": "creer", "ligne": "Omega Diagnostics", "vers": "métier « Instruments »"}]}
# Un axe nouveau, cité dans le document arrivé après la validation.
ZETA4 = {"angle": "produit", "nom": "Zeta Analyzer 4", "parametre": "part des ventes d'instruments",
         "lignes": CF.AXES[0]["lignes"], "effet": "module la croissance du sous-marché", "phrase": NOUVELLE}
# Ce que le modèle répondrait à l'étape du découpage s'il était interrogé : Instruments en bloc.
EN_BLOC = [{**CF.DECOUPAGE[0], "decoupage": "bloc", "sous_marches": []}, CF.DECOUPAGE[1]]
RENOMME = "Our Instruments segment is now reported as Diagnostics."
MIEN = {"angle": "géographie", "nom": "Europe", "parametre": "part des ventes", "effet": "pèse sur la croissance"}


def axe_propose(carte, i=1):
    a = carte.axes[i - 1]
    return {"nom": a.nom, "parametre": a.parametre, "lignes": [list(x) for x in a.lignes], "angle": a.angle,
            "effet": a.effet, "propose": i}


async def nouveau_document(kd):
    lec, lignes = CF.lecture_m3("doc-communique-3", "annonces_importantes", "2026-12-02",
                                ["Communiqué fictif trois.", NOUVELLE])
    await kd.ranger_lecture(lec, lignes)


async def refus(depot, **kw):
    try:
        await C.valider(depot, EM, **kw)
        return None
    except C.ValidationRefusee as exc:
        return str(exc)
    except Exception:  # noqa: BLE001 — un plantage n'est pas un refus nommé : compté « non refusé »
        return None


async def scenario():
    """T1, T3, T4, T5, T6 : validée, puis relevée avec un document nouveau, puis revalidée."""
    import copy
    depot, kd = C.DepotMemoire(), await CF.depot_fictif()
    sim1 = CF.Simule()
    c1 = (await CDK.etablir(depot, kd, modele=sim1)).rangee
    k = {r.nom: list(r.cle) for r in c1.carte.arbre()}
    v1 = await C.valider(depot, EM, carte=c1.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                         le=JOUR, debats=[CDK.bon_debat(c1.carte)],
                         axes=[axe_propose(c1.carte), {**MIEN, "lignes": [k["Instruments"]]}])
    ecran1 = await C.vue_ecran(depot, EM)
    await nouveau_document(kd)
    sim2 = CF.Simule(debats=[CF.DEBATS[0], OMEGA], axes=[CF.AXES[0], ZETA4])
    c2 = (await CDK.etablir(depot, kd, modele=sim2)).rangee
    ecran2 = await C.vue_ecran(depot, EM)
    base = dict(carte=c2.empreinte, auteur="gerant", motif="carte relevée relue contre le T3", le=PLUS_TARD)
    tranche = {
        "rien reconduit": await refus(copy.deepcopy(depot), **base, debats=[CDK.bon_debat(c2.carte)]),
        "axe oublié": await refus(copy.deepcopy(depot), **base, debats=[{"reconduit": 1}], axes=[{"reconduit": 1}]),
        "hors bornes": await refus(copy.deepcopy(depot), **base, debats=[{"reconduit": 2}], abandons_axes=[1, 2]),
        "en double": await refus(copy.deepcopy(depot), **base, debats=[{"reconduit": 1}],
                                 axes=[{"reconduit": 1}, {"reconduit": 1}], abandons_axes=[2]),
        "reconduit et abandonné": await refus(copy.deepcopy(depot), **base, debats=[{"reconduit": 1}],
                                              axes=[{"reconduit": 1}], abandons_axes=[1, 2]),
        "champ en plus": await refus(copy.deepcopy(depot), **base, debats=[{"reconduit": 1, "question": "x"}],
                                     abandons_axes=[1, 2]),
    }
    rien = len(await depot.validations(EM))
    v2 = await C.valider(depot, EM, **base, debats=[{"reconduit": 1}],
                         axes=[{"reconduit": 1}, axe_propose(c2.carte)], abandons_axes=[2])
    ecran3 = await C.vue_ecran(depot, EM)
    # une validation antérieure au contrat 2.6.0 : ses débats sans point d'arrivée
    legacy = S.vers_dict(v1)
    legacy["debats"] = [{k2: v for k2, v in d.items() if k2 not in ("arrivee", "retenu_le")} for d in legacy["debats"]]
    return dict(c1=c1, c2=c2, v1=v1, v2=v2, sim1=sim1, sim2=sim2, ecran1=ecran1, ecran2=ecran2, ecran3=ecran3,
                tranche=tranche, rien=rien, legacy=legacy, depot=depot)


async def scenario_legacy(c1, legacy):
    """T4 (validation antérieure) : rangée sans point d'arrivée, `retenus_de` le retrouve par la pièce."""
    depot = C.DepotMemoire()
    await depot.ranger_carte({"emetteur": EM, "cle": c1.cle, "le": c1.le, "empreinte": c1.empreinte,
                              "carte": S.vers_dict(c1.carte),
                              "relecture": None if c1.relecture is None else S.vers_dict(c1.relecture)})
    await depot.ajouter_validation(legacy)
    return await C.retenus_de(depot, EM)


async def scenario_decoupage():
    """T9 : validée, puis relevée alors que le modèle relirait Instruments en bloc."""
    depot, kd = C.DepotMemoire(), await CF.depot_fictif()
    sim1 = CF.Simule()
    c1 = (await CDK.etablir(depot, kd, modele=sim1)).rangee
    v1 = await C.valider(depot, EM, carte=c1.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                         le=JOUR, debats=[CDK.bon_debat(c1.carte)], axes=[axe_propose(c1.carte)])
    await nouveau_document(kd)
    sim2 = CF.Simule(decoupage=EN_BLOC)
    c2 = (await CDK.etablir(depot, kd, modele=sim2)).rangee
    return c1, c2, v1, sim1, sim2


async def scenario_disparue():
    """T2 : la société change sa présentation — Instruments devient Diagnostics, un métier que la carte validée n'a
    pas : son découpage n'est pas reconduit (option A), relu en bloc ; les sous-marchés visés disparaissent."""
    depot, kd = C.DepotMemoire(), await CF.depot_fictif()
    c1 = (await CDK.etablir(depot, kd, modele=CF.Simule())).rangee
    await C.valider(depot, EM, carte=c1.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR,
                    debats=[CDK.bon_debat(c1.carte)], axes=[axe_propose(c1.carte)])
    await nouveau_document(kd)
    lec, lignes = CF.lecture_m3("doc-annuel-2", "annonces_importantes", "2026-12-03",
                                ["Communiqué fictif quatre.", RENOMME])
    await kd.ranger_lecture(lec, lignes)
    metiers = [{**CF.METIERS[0], "nom": "Diagnostics", "phrase": RENOMME}, CF.METIERS[1]]
    bloc = [{**CF.DECOUPAGE[0], "nom": "Diagnostics", "decoupage": "bloc", "sous_marches": []}, CF.DECOUPAGE[1]]
    sim = CF.Simule(metiers=metiers, decoupage=bloc)
    c2 = (await CDK.etablir(depot, kd, modele=sim)).rangee
    ecran = await C.vue_ecran(depot, EM)
    base = dict(carte=c2.empreinte, auteur="gerant", motif="carte relevée relue contre le T3", le=PLUS_TARD,
                debats=[{"question": "Instruments en bloc tient-il ?", "lignes": [list(c2.carte.lignes()[0][0])]}])
    force = await refus(depot, **base, axes=[{"reconduit": 1}], abandons_debats=[1])
    v = await C.valider(depot, EM, **base, abandons_axes=[1], abandons_debats=[1])
    return ecran, force, v, sim, c2


def main() -> int:
    o, exc = CF.run(scenario())
    if exc is not None:
        b.check(False, f"[T] le scénario principal a planté : {exc!r}")
        return b.summary()
    c1, c2, v1, v2 = o["c1"], o["c2"], o["v1"], o["v2"]
    retenus_txt = str(C.referentiel()["parcours"]["consigne_retenus"])

    # ── [T6] sans validation ──
    appels1 = [a for a in o["sim1"].appels if a[0] in ("debats", "axes")]
    b.check(len(appels1) == 2 and all(retenus_txt not in a[3] and "Déjà retenus" not in a[2] for a in appels1),
            "[T6] sans validation : ni la consigne des retenus ni « Déjà retenus » dans les étapes débats et axes",
            str([a[0] for a in appels1]))
    b.check(c1.carte.debats and c1.carte.axes and all(x.nouveau is None for x in c1.carte.debats + c1.carte.axes),
            "[T6] sans validation : aucune marque « document nouveau » / « déjà lu »",
            str([x.nouveau for x in c1.carte.debats + c1.carte.axes]))
    b.check(o["ecran1"]["carte"]["reconduction"] is None,
            "[T1] sur la carte validée elle-même : rien à reconduire", str(o["ecran1"]["carte"]["reconduction"]))

    # ── [T5] les documents lus gardés ──
    b.check("doc-communique-3" not in c1.carte.documents_lus and "doc-communique-3" in c2.carte.documents_lus
            and len(c1.carte.documents_lus) >= 2,
            "[T5] la carte garde les documents que sa lecture avait sous les yeux", str(c2.carte.documents_lus))

    # ── [T4] la lecture reçoit ce que vous avez retenu ──
    appels2 = {a[0]: a for a in o["sim2"].appels if a[0] in ("debats", "axes") and "Ces entrées sont refusées" not in a[2]}
    b.check(set(appels2) == {"debats", "axes"}
            and all(retenus_txt in a[3] and "Déjà retenus par le gérant" in a[2] for a in appels2.values()),
            "[T4] relevée après validation : la consigne des retenus et « Déjà retenus par le gérant » aux étapes "
            "débats et axes", str(sorted(appels2)))
    msg = appels2.get("axes", ("", "", "", ""))[2]
    b.check(v1.debats[0].question in msg and v1.axes[0].nom in msg and MIEN["nom"] in msg,
            "[T4] le message nomme vos débats et axes retenus (proposés et les vôtres)", msg[-600:])
    b.check([d.question for d in c2.carte.debats] == [OMEGA["question"]]
            and any("même point d'arrivée" in s for s in c2.carte.signaux),
            "[T4] un débat au point d'arrivée d'un débat retenu est retiré et nommé ; le nouveau reste",
            str([d.question for d in c2.carte.debats]))
    b.check([a.nom for a in c2.carte.axes] == [ZETA4["nom"]]
            and any("un axe que vous avez retenu porte ce nom" in s for s in c2.carte.signaux),
            "[T4] un axe au nom d'un axe retenu est retiré et nommé ; le nouveau reste",
            str([a.nom for a in c2.carte.axes]))
    rl, exc = CF.run(scenario_legacy(c1, o["legacy"]))
    b.check(exc is None and rl is not None and rl.debats and rl.debats[0].arrivee == c1.carte.debats[0].arrivee
            and rl.debats[0].arrivee and rl.documents_lus == frozenset(c1.carte.documents_lus),
            "[T4] validation antérieure au contrat 2.6.0 : le point d'arrivée de ses débats retrouvé par leur pièce",
            f"{exc!r} {None if rl is None else rl.debats}")

    # ── [T5] la marque ──
    b.check(c2.carte.axes and c2.carte.axes[0].nouveau is True and c2.carte.debats and c2.carte.debats[0].nouveau is False,
            "[T5] proposition tirée du document arrivé après la validation : « document nouveau » ; d'un document "
            "déjà lu : « déjà lu »", str([(x.nouveau) for x in c2.carte.axes + c2.carte.debats]))
    p_new = C.Piece(libelle="x", origines={"document": "d-nouveau"})
    p_old = C.Piece(libelle="x", origines={"document": "d-lu"})
    exact = C.Retenus(le=JOUR, axes=(), debats=(), documents_lus=frozenset({"d-lu"}))
    repli = C.Retenus(le=JOUR, axes=(), debats=(), documents_lus=None, documents_nouveaux=frozenset({"d-nouveau"}))
    b.check((exact.nouveau(p_new), exact.nouveau(p_old), exact.nouveau(None),
             repli.nouveau(p_new), repli.nouveau(p_old)) == (True, False, False, True, False),
            "[T5] la marque : hors des documents lus de la carte validée ; à défaut (carte antérieure), arrivé par "
            "le courrier depuis elle")

    # ── [T1] l'écran de la carte relevée ──
    rec = o["ecran2"]["carte"]["reconduction"] or {}
    b.require(rec.get("axes") or [], 2, "[T1] les deux axes retenus montrés à reconduire")
    b.check(rec.get("le") == JOUR and [x["reconductible"] for x in rec.get("axes", [])] == [True, True]
            and [x["reconductible"] for x in rec.get("debats", [])] == [True]
            and all(x["retenu_le"] == JOUR for x in rec.get("axes", []) + rec.get("debats", []))
            and rec["axes"][0]["piece"] is not None and rec["axes"][0]["nom"] == v1.axes[0].nom,
            "[T1] relevée après validation : chaque axe et débat retenu montré reconductible, daté, avec sa pièce",
            str(rec)[:600])

    # ── [T3] la validation suivante ──
    t = o["tranche"]
    b.check(t["rien reconduit"] and "ni reconduits ni abandonnés" in t["rien reconduit"] and "n° 1" in t["rien reconduit"],
            "[T3] rien reconduit ni abandonné : refusée, nommée (jamais perdu en silence)", str(t["rien reconduit"]))
    b.check(t["axe oublié"] and "axes" in t["axe oublié"] and "n° 2" in t["axe oublié"],
            "[T3] un axe ni reconduit ni abandonné : refusée, son rang nommé", str(t["axe oublié"]))
    b.check(all(t[x] for x in ("hors bornes", "en double", "reconduit et abandonné", "champ en plus")) and o["rien"] == 1,
            "[T3] rang hors bornes, reconduit en double, reconduit ET abandonné, champ en plus : refusés, rien rangé",
            str(t))
    d0, a0 = v2.debats[0], v2.axes[0]
    b.check(d0.origine == C.DEBAT_RECONDUIT and d0.piece == v1.debats[0].piece and d0.arrivee == v1.debats[0].arrivee
            and d0.arrivee and d0.retenu_le == JOUR and d0.question == v1.debats[0].question
            and a0.origine == C.DEBAT_RECONDUIT and a0.piece == v1.axes[0].piece and a0.retenu_le == JOUR
            and v2.axes[1].origine == C.DEBAT_PROPOSE and v2.axes[1].retenu_le == PLUS_TARD
            and v2.abandons_axes == (2,) and v2.abandons_debats == (),
            "[T3] reconduit : origine « reconduit », pièce, point d'arrivée et date d'origine repris ; l'abandon rangé",
            f"{v2}")
    b.check(S.depuis_dict(C.Validation, S.vers_dict(v2)) == v2,
            "[T3] la validation relue à l'identique")
    b.check(o["ecran3"]["carte"]["reconduction"] is None,
            "[T3] la carte revalidée : plus rien à reconduire", str(o["ecran3"]["carte"]["reconduction"]))

    # ── [T2] ligne disparue ──
    r2, exc = CF.run(scenario_disparue())
    if exc is not None:
        b.check(False, f"[T2] le scénario a planté : {exc!r}")
    else:
        ecran, force, v, sim_r, c2_r = r2
        rec = ecran["carte"]["reconduction"] or {}
        b.require(rec.get("axes") or [], 1, "[T2] l'axe retenu montré")
        b.check([x["reconductible"] for x in rec.get("axes", [])] == [False]
                and "absente" in rec["axes"][0]["motif"]
                and [x["reconductible"] for x in rec.get("debats", [])] == [False],
                "[T2] une ligne disparue : non reconductible, motif nommé", str(rec)[:500])
        b.check(force is not None and "absente" in force,
                "[T2] reconduit malgré la ligne disparue : refusé, nommé", str(force))
        b.check(v.abandons_axes == (1,) and v.abandons_debats == (1,) and not v.axes,
                "[T2] abandonné : la validation est rangée", str(v))
        dec = [m for q, _mod, m, _c in sim_r.appels if q == "decoupage"]
        par = {m.nom: m for m in c2_r.carte.metiers}
        b.check(len(dec) == 1 and "- Diagnostics" in dec[0] and "- Therapeutics" not in dec[0]
                and par.get("Diagnostics") is not None and par["Diagnostics"].decoupage == "bloc"
                and par.get("Therapeutics") is not None and "reconduit" in par["Therapeutics"].motif,
                "[T9] présentation changée : seul le métier renommé est demandé au modèle (relu en bloc) ; l'autre "
                "reconduit", f"{[d[:80] for d in dec]} {[(m.nom, m.decoupage, m.motif[:50]) for m in par.values()]}")

    # ── [T9] le découpage validé reconduit ──
    r9, exc = CF.run(scenario_decoupage())
    if exc is not None:
        b.check(False, f"[T9] le scénario a planté : {exc!r}")
    else:
        d1, d2, w1, s1, s2 = r9
        m1 = {m.nom: m for m in d1.carte.metiers}
        m2 = {m.nom: m for m in d2.carte.metiers}
        b.check(d2.empreinte != d1.empreinte and m1["Instruments"].decoupage == "sous_marches"
                and m2.get("Instruments") is not None
                and m2["Instruments"].decoupage == m1["Instruments"].decoupage
                and m2["Instruments"].sous_marches == m1["Instruments"].sous_marches
                and all(sm.piece is not None for sm in m2["Instruments"].sous_marches)
                and getattr(m2.get("Therapeutics"), "decoupage", None) == m1["Therapeutics"].decoupage,
                "[T9] relevée après validation : chaque métier garde son découpage et ses sous-marchés (pièces "
                "comprises), alors que le modèle l'aurait relu en bloc",
                str([(m.nom, m.decoupage, [x.nom for x in m.sous_marches]) for m in m2.values()]))
        b.check(all("reconduit" in m.motif and w1.le in m.motif for m in m2.values())
                and any("découpage de la carte validée reconduit" in x for x in d2.carte.signaux),
                "[T9] le motif et un signal disent « reconduit de la carte validée le … »",
                str([m.motif for m in m2.values()]))
        b.check(not any(q == "decoupage" for q, *_ in s2.appels) and any(q == "decoupage" for q, *_ in s1.appels),
                "[T9] tous reconduits : aucun appel au modèle pour le découpage (sans validation : l'appel a lieu)",
                str([q for q, *_ in s2.appels]))
        lignes2 = {tuple(k) for k, *_ in d2.carte.lignes()}
        b.check(all(tuple(k) in lignes2 for a in w1.axes for k in a.lignes),
                "[T9] les lignes visées par vos axes retenus existent sur la carte relevée", str(sorted(lignes2))[:300])
    # la règle de rapprochement elle-même : mêmes segments, sinon le même nom exact
    from app.modules.carte import parcours as PA
    va = C.Metier(nom="Data Center", statut="vendu", origine="x", segments=("dc",))
    vb = C.Metier(nom="Hugging Face", statut="en_construction", origine="x", anciens_noms=("HF Labs",))
    vs = (va, vb)
    cas = {
        "mêmes segments, autre nom": (PA.metier_valide({"nom": "Data Centre", "segments": ["dc"], "anciens_noms": []}, vs), va),
        "segments changés": (PA.metier_valide({"nom": "Data Center", "segments": ["dc", "net"], "anciens_noms": []}, vs), None),
        "segment apparu": (PA.metier_valide({"nom": "Hugging Face", "segments": ["hf"], "anciens_noms": []}, vs), None),
        "même nom sans segment": (PA.metier_valide({"nom": "Hugging Face", "segments": [], "anciens_noms": []}, vs), vb),
        "ancien nom": (PA.metier_valide({"nom": "Hugging Face Hub", "segments": [], "anciens_noms": ["HF Labs"]}, vs), vb),
        "nom voisin": (PA.metier_valide({"nom": "Hugging Face Hub", "segments": [], "anciens_noms": []}, vs), None),
    }
    b.check(all(obt is att for obt, att in cas.values()),
            "[T9] rapprochement : mêmes segments publiés (quel que soit le nom) ; segments changés ou apparus : rien ; "
            "sans segment, le même nom ou un ancien nom, jamais un nom voisin",
            str({k: (o2 and o2.nom, a and a.nom) for k, (o2, a) in cas.items()}))

    # ── [T8] l'écran ──
    js = ECRAN.read_text(encoding="utf-8") if ECRAN.exists() else ""
    b.check("reconduction" in js and "abandons_axes" in js and "abandons_debats" in js and "reconduit:" in js,
            "[T8] l'écran montre les reconduits et envoie reconduits et abandons", str(ECRAN.exists()))
    b.check("document nouveau" in js and "déjà lu" in js,
            "[T8] l'écran montre la marque des propositions")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
