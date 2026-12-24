"""Le rangement EN BASE de la carte (module M6, tables de la migration 068) contre une VRAIE base où elle est
appliquée. Tout se joue dans UNE transaction annulée à la fin : zéro résidu. Société fictive de la carte : aucun
réseau, aucun modèle réel, aucune dépense.

  [B0] la migration 068 est appliquée ICI (sinon : échec NOMMÉ, jamais un saut) ; aucun résidu
  [B1] les MÊMES gestes (deux cartes relevées dont une en échec puis une refaite, une déclaration, une validation
       avec un débat proposé et le vôtre) joués sur `DepotMemoire` et sur le dépôt base rendent la MÊME vue de
       l'écran, la MÊME carte relue (avec sa relecture), la MÊME validation en vigueur
  [B2] les trois registres sont en ajout seul : la base refuse UPDATE et DELETE, et le trigger qui le garantit
       aussi contre le propriétaire des tables est posé
  [B3] la base refuse ce que le contrat refuse : clé, empreinte, date, contenu qui contredit ses colonnes, statut
       inconnu, dépense négative ; une carte déclarée deux fois, ou pour un autre émetteur ; une validation
       signée du système, sans motif, sans carte vue, sans débat ou avec trop de débats
  [B4] même résultat que la connexion ait ou non le codec JSON du service
  [B5] le passage du déclencheur avec la carte rangée en base (collecte et modèles simulés) : même carte, même
       dépense déclarée une fois qu'en mémoire, le dossier arrêté pour votre relecture ; votre validation rangée
  [B6] (migration 069, lot 5b-1) la dépense du chat : relue comme en mémoire (le budget de l'écran compris) ; la
       base refuse ce que le contrat refuse — un texte de question ou de réponse (la conversation n'est pas
       gardée), une dépense négative, un statut inconnu, une carte mal formée, un nombre de validations absent
  [B7] (migration 070, lot 5b-2) vos recherches ciblées : relues comme en mémoire (l'état de l'écran compris) ; la
       base refuse un texte de conversation, une recherche signée du système, sans sujet, sans genre, sans rang de
       la carte vue, une carte mal formée, un nombre de validations absent, un contenu qui contredit sa colonne
  [B9] (migration 083) les découpages publiés, relevés à votre demande
  [B8] (migration 073, M4 rouvert lot C bis) vos demandes de relever la carte avec le courrier : relues comme en
       mémoire (leur sort à l'écran compris) ; la base refuse une demande signée du système, sans auteur, sans
       document, sans rang de la carte vue, une carte mal formée, un contenu qui contredit sa colonne

Lancer : `bash checks/avec_base.sh check_carte_persist` (VPS, une fois 068 appliquée), ou sur une base jetable où
063 → 068 sont appliquées : `CHECK_DB_URL=postgresql://… python3 checks/check_carte_persist.py`.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan, table_absente  # noqa: E402
import _residu as RS  # noqa: E402 — le résidu compté sur l'univers du test (la production écrit pendant)

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

b = Bilan()
_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice ; l'état persisté "
                   "n'a PAS été mesuré")
    sys.exit(b.summary())

import asyncpg  # noqa: E402

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — le monde du déclencheur avec la carte (détenteur unique)
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import serialisation as S  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402

TABLES = ("profits_cartes", "profits_declarations", "profits_validations", "profits_chat", "profits_recherches",
          "profits_releves", "profits_decoupages")
E_ = CF.EMETTEUR
JOUR = CF.LE
QUESTION = {"emetteur": E_, "carte": "e" * 64, "validations": 0, "le": JOUR, "statut": "lue",
            "depense": {"modeles_usd": 0.002, "web_usd": 0.0}, "renvoyee": False, "citations": 1,
            "citations_non_retrouvees": 0, "propositions": 0, "ecartees": 0}
RECHERCHE = {"emetteur": E_, "carte": "e" * 64, "rang_carte": 1, "sujet": "Delta Kit",
             "genre": "liste_des_programmes_ou_produits", "le": JOUR, "par": "utilisateur", "validations": 0}
RELEVE = {"emetteur": E_, "carte": "e" * 64, "rang_carte": 1, "documents": ["doc-du-courrier"], "le": JOUR,
          "par": "utilisateur"}

LECTURE = {"emetteur": E_, "carte": "e" * 64, "le": JOUR, "usd": 0.002, "documents": 3, "decoupages": [{"axe": "marchés", "perimetre": "societe", "parties": []}]}


async def _refuse(conn, sql: str, *args) -> bool:
    """Vrai si la base refuse l'instruction (jouée sous un point de reprise : la transaction survit)."""
    try:
        async with conn.transaction():
            await conn.execute(sql, *args)
    except asyncpg.PostgresError:
        return True
    return False


async def _gestes(depot) -> tuple:
    kd = await CF.depot_fictif()
    await CDK.etablir(depot, kd, modele=CF.Simule(echec=CF.EchecAvecDepense("panne simulée")))
    v = await CDK.etablir(depot, kd, modele=CF.Simule(), echecs=1)
    await depot.declarer(E_, [v.rangee.rang])
    mien = {"question": "Omega Diagnostics se conclura-t-il au premier semestre ?", "lignes": [["Omega Diagnostics", ""]]}
    try:     # un refus est un RÉSULTAT (comparé), pas un plantage : la base qui servirait une autre carte se voit
        k = {r.nom: list(r.cle) for r in v.rangee.carte.arbre()}
        corr = {"genre": C.RENOMMER, "ligne": k["Therapeutics"], "noms": ["Pharma"],
                "qualification": C.CAUSE_DE_METHODE}   # lot 5a : une correction, rangée avec la validation
        await C.valider(depot, E_, carte=v.rangee.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                        le=JOUR, debats=[CDK.bon_debat(v.rangee.carte), mien], gestes=[corr])
        # une seconde validation : la plus récente est en vigueur (l'ordre de la base est celui du rang)
        await C.valider(depot, E_, carte=v.rangee.empreinte, auteur="gerant", motif="débat d'acquisition seul retenu",
                        le=JOUR, debats=[mien], abandons=[1])   # la correction précédente, abandonnée
        refus = ""
    except C.ValidationRefusee as exc:
        refus = str(exc)
    await depot.ajouter_question(QUESTION)       # [B6] une question au chat avant la 1re validation : hors budget
    await depot.ajouter_question({**QUESTION, "validations": 2})
    await depot.ajouter_recherche({**RECHERCHE, "carte": v.rangee.empreinte, "rang_carte": v.rangee.rang})  # [B7]
    await depot.ajouter_releve({**RELEVE, "carte": v.rangee.empreinte, "rang_carte": v.rangee.rang})  # [B8]
    await depot.ajouter_decoupages(LECTURE)       # [B9]
    ecran = await C.vue_ecran(depot, E_)
    ecran["decoupages"] = [dict(x) for x in await depot.decoupages(E_)]
    ecran["releves_ranges"] = [{k: x for k, x in dict(r).items() if k != "rang_carte"}
                               for r in await depot.releves(E_)]
    ecran["questions"] = [dict(x) for x in await depot.questions(E_)]
    ecran["recherches_rangees"] = [{k: x for k, x in dict(r).items() if k != "rang_carte"}
                                   for r in await depot.recherches(E_)]   # le rang diffère entre base et mémoire
    ecran["refus"] = refus
    for x in ecran["validations"]:      # le rang est celui de la base ou de la mémoire : il n'est pas comparé
        x.pop("rang", None)
    for x in ecran["cartes"]:
        x.pop("rang", None)
    if ecran["carte"]:
        ecran["carte"].pop("rang", None)
    return (ecran, await C.carte_en_vigueur(depot, E_), await C.validation_en_vigueur(depot, E_),
            len(await depot.cartes(E_)), len(await depot.declarees(E_)))


async def _comparer(conn, etiquette: str) -> tuple:
    mem = await _gestes(C.DepotMemoire())
    base = await _gestes(C.depot_base(conn))
    b.check(mem[0] == base[0], f"[B1]{etiquette} même vue de l'écran en base et en mémoire")
    b.check(base[1] is not None and mem[1].carte == base[1].carte and mem[1].relecture == base[1].relecture
            and mem[1].empreinte == base[1].empreinte,
            f"[B1]{etiquette} même carte relue (avec sa relecture) en base et en mémoire")
    b.check(mem[2] == base[2] and base[2] is not None and base[2].motif == "débat d'acquisition seul retenu"
            and len(base[0]["validations"]) == 2 and base[0]["validations"][0]["debats"][0]["piece"] is not None
            and base[2].abandons == (1,) and base[0]["validations"][0]["gestes"][0]["qualification"] == C.CAUSE_DE_METHODE,
            f"[B1]{etiquette} même validation en vigueur (la plus récente) ; le débat proposé garde sa pièce ; vos "
            "corrections et leurs abandons relus de la base (lot 5a)")
    b.check(base[3] == 2 and base[4] == 1 and base[0]["validation_en_vigueur"]["sur_la_carte_en_vigueur"] is True,
            f"[B1]{etiquette} deux cartes rangées (l'échec garde sa dépense), une déclarée, la validation sur la "
            "carte en vigueur")
    b.check(base[0]["chat"] == {"depense_usd": 0.002, "plafond_usd": base[0]["chat"]["plafond_usd"], "validations": 2}
            and base[0]["questions"] == mem[0]["questions"] and len(base[0]["questions"]) == 2,
            f"[B6]{etiquette} la dépense du chat relue de la base comme en mémoire ; le budget ne compte que depuis "
            "la dernière validation")
    b.check(len(base[0]["recherches_rangees"]) == 1 and base[0]["recherches_rangees"] == mem[0]["recherches_rangees"]
            and base[0]["recherches"] == mem[0]["recherches"] and base[0]["recherches"][0]["sujet"] == "Delta Kit"
            and base[0]["recherches"][0]["carte_relevee"] is None,
            f"[B7]{etiquette} vos recherches relues de la base comme en mémoire ; l'écran les dit sans carte relevée "
            "depuis")
    b.check(base[0]["releves_ranges"] == mem[0]["releves_ranges"] and len(base[0]["releves_ranges"]) == 1
            and base[0]["releves"] == mem[0]["releves"] == [{"le": JOUR, "documents": 1, "carte_relevee": None}],
            f"[B8]{etiquette} vos demandes de relevé relues de la base comme en mémoire ; l'écran les dit en attente")
    b.check(base[0]["decoupages"] == mem[0]["decoupages"] == [LECTURE], f"[B9]{etiquette} les découpages relevés relus de la base comme en mémoire")
    return base[0], base[2]


async def _verifier_ajout_seul(conn, etiquette: str) -> None:
    for t in TABLES:
        n = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgrelid = $1::regclass AND tgname = $2",
                                f"public.{t}", f"{t}_immuable")
        b.check(n == 1, f"[B2]{etiquette} {t} : le trigger d'ajout seul est posé")
        b.check(await _refuse(conn, f"UPDATE {t} SET emetteur = emetteur WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : UPDATE refusé")
        b.check(await _refuse(conn, f"DELETE FROM {t} WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : DELETE refusé")


async def _verifier_contraintes(conn, etiquette: str) -> None:
    depot = C.DepotMemoire()
    v = await CDK.etablir(depot, await CF.depot_fictif(), modele=CF.Simule())
    ligne = (await depot.carte(E_, v.rangee.rang))
    bon = dict(ligne)
    carte = bon["carte"]

    async def car(l, emetteur=E_, cle="c" * 64, le=JOUR, empreinte="e" * 64):
        l = {**l, "emetteur": l.get("emetteur", emetteur)}
        return await _refuse(conn, "INSERT INTO profits_cartes (emetteur, cle, le, empreinte, contenu) "
                                   "VALUES ($1, $2, $3, $4, $5::text::jsonb)", emetteur, cle, le, empreinte,
                             json.dumps(l))
    bon = {**bon, "cle": "c" * 64, "empreinte": "e" * 64}
    b.check(not await car(bon), f"[B3]{etiquette} (témoin) une carte bien formée est acceptée")
    b.check(await car({**bon, "cle": "k"}, cle="k"), f"[B3]{etiquette} carte : clé mal formée refusée")
    b.check(await car({**bon, "empreinte": "x"}, empreinte="x"), f"[B3]{etiquette} carte : empreinte mal formée refusée")
    b.check(await car({**bon, "le": "hier", "carte": {**carte, "le": "hier"}}, le="hier"),
            f"[B3]{etiquette} carte : date mal formée refusée")
    b.check(await car({**bon, "emetteur": "AUTRE"}), f"[B3]{etiquette} carte : contenu qui contredit ses colonnes refusé")
    b.check(await car({**bon, "carte": {**carte, "emetteur": "AUTRE"}}),
            f"[B3]{etiquette} carte : carte d'un autre émetteur refusée")
    b.check(await car({**bon, "carte": {**carte, "statut_lecture": "devinee"}}),
            f"[B3]{etiquette} carte : statut inconnu refusé")
    b.check(await car({**bon, "carte": {**carte, "depense": {"modeles_usd": -1, "web_usd": 0}}}),
            f"[B3]{etiquette} carte : dépense négative refusée")
    b.check(await car({**bon, "relecture": {**bon["relecture"], "depense": {"modeles_usd": -1, "web_usd": 0}}}),
            f"[B3]{etiquette} carte : dépense négative du relecteur refusée")
    b.check(not await car({**bon, "relecture": None}), f"[B3]{etiquette} (témoin) une carte sans relecture est acceptée")

    sql = ("INSERT INTO profits_cartes (emetteur, cle, le, empreinte, contenu) VALUES ($1, $2, $3, $4, $5::text::jsonb) "
           "RETURNING rang")
    rang = await conn.fetchval(sql, E_, "c" * 64, JOUR, "e" * 64, json.dumps(bon))
    decl = "INSERT INTO profits_declarations (emetteur, carte) VALUES ($1, $2)"
    b.check(not await _refuse(conn, decl, E_, rang), f"[B3]{etiquette} (témoin) une carte déclarée une fois est acceptée")
    b.check(await _refuse(conn, decl, E_, rang),
            f"[B3]{etiquette} une carte déclarée deux fois : refusée (sa dépense compterait double)")
    autre = await conn.fetchval(sql, E_, "c" * 64, JOUR, "e" * 64, json.dumps(bon))
    b.check(await _refuse(conn, decl, "AUTRE", autre), f"[B3]{etiquette} une carte déclarée pour un autre émetteur : refusée")

    val = {"emetteur": E_, "auteur": "gerant", "motif": "une raison suffisante", "le": JOUR, "carte": "e" * 64,
           "debats": [{"question": "q", "lignes": [["a", ""]], "origine": "gerant", "piece": None}]}

    async def va(l, emetteur=E_):
        return await _refuse(conn, "INSERT INTO profits_validations (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(l))
    b.check(not await va(val), f"[B3]{etiquette} (témoin) une validation bien formée est acceptée")
    b.check(await va({**val, "auteur": "systeme"}), f"[B3]{etiquette} validation signée du système : refusée")
    b.check(await va({**val, "motif": "court"}), f"[B3]{etiquette} validation sans motif suffisant : refusée")
    b.check(await va({**val, "carte": ""}), f"[B3]{etiquette} validation sans carte vue : refusée")
    b.check(await va({**val, "debats": []}), f"[B3]{etiquette} validation sans débat : refusée")
    b.check(await va({**val, "debats": val["debats"] * 4}), f"[B3]{etiquette} validation avec trop de débats : refusée")
    b.check(await va(val, emetteur="AUTRE"), f"[B3]{etiquette} validation qui contredit sa colonne : refusée")

    async def qu(l, emetteur=E_):
        return await _refuse(conn, "INSERT INTO profits_chat (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(l))
    b.check(not await qu(QUESTION), f"[B6]{etiquette} (témoin) une question bien formée est acceptée")
    b.check(await qu({**QUESTION, "question": "Pourquoi ?"}),
            f"[B6]{etiquette} chat : le texte d'une question refusé (la conversation n'est pas gardée)")
    b.check(await qu({**QUESTION, "reponse": "Parce que."}),
            f"[B6]{etiquette} chat : le texte d'une réponse refusé")
    b.check(await qu({**QUESTION, "depense": {"modeles_usd": -0.1, "web_usd": 0.0}}),
            f"[B6]{etiquette} chat : dépense négative refusée")
    b.check(await qu({**QUESTION, "depense": {"modeles_usd": 0.0, "web_usd": -0.1}}),
            f"[B6]{etiquette} chat : dépense web négative refusée")
    b.check(await qu({k: v for k, v in QUESTION.items() if k != "depense"}),
            f"[B6]{etiquette} chat : sans dépense, refusée")
    b.check(await qu({**QUESTION, "statut": "devinee"}), f"[B6]{etiquette} chat : statut inconnu refusé")
    b.check(await qu({**QUESTION, "carte": "x"}), f"[B6]{etiquette} chat : carte mal formée refusée")
    b.check(await qu({k: v for k, v in QUESTION.items() if k != "validations"}),
            f"[B6]{etiquette} chat : sans le nombre de validations vues, refusée")
    b.check(await qu({**QUESTION, "validations": "1"}),
            f"[B6]{etiquette} chat : le nombre de validations écrit en texte, refusé")
    b.check(await qu(QUESTION, emetteur="AUTRE"), f"[B6]{etiquette} chat : contenu qui contredit sa colonne refusé")

    async def re(l, emetteur=E_):
        return await _refuse(conn, "INSERT INTO profits_recherches (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(l))
    sans = lambda k: {x: v for x, v in RECHERCHE.items() if x != k}  # noqa: E731
    b.check(not await re(RECHERCHE), f"[B7]{etiquette} (témoin) une recherche bien formée est acceptée")
    b.check(await re({**RECHERCHE, "question": "Il manque Delta Kit ?"}),
            f"[B7]{etiquette} recherche : le texte d'une question refusé (la conversation n'est pas gardée)")
    b.check(await re({**RECHERCHE, "par": "systeme"}), f"[B7]{etiquette} recherche : signée du système, refusée")
    b.check(await re({**RECHERCHE, "par": "  "}), f"[B7]{etiquette} recherche : sans auteur, refusée")
    b.check(await re({**RECHERCHE, "sujet": "  "}), f"[B7]{etiquette} recherche : sans sujet, refusée")
    b.check(await re(sans("genre")), f"[B7]{etiquette} recherche : sans genre, refusée")
    b.check(await re(sans("rang_carte")), f"[B7]{etiquette} recherche : sans le rang de la carte vue, refusée")
    b.check(await re({**RECHERCHE, "carte": "x"}), f"[B7]{etiquette} recherche : carte mal formée refusée")
    b.check(await re(sans("validations")), f"[B7]{etiquette} recherche : sans le nombre de validations vues, refusée")
    b.check(await re(RECHERCHE, emetteur="AUTRE"), f"[B7]{etiquette} recherche : contenu qui contredit sa colonne refusé")

    async def rl(l, emetteur=E_):
        return await _refuse(conn, "INSERT INTO profits_releves (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(l))
    sans_r = lambda k: {x: v for x, v in RELEVE.items() if x != k}  # noqa: E731
    b.check(not await rl(RELEVE), f"[B8]{etiquette} (témoin) une demande de relevé bien formée est acceptée")
    b.check(await rl({**RELEVE, "par": "systeme"}), f"[B8]{etiquette} relevé : signé du système, refusé")
    b.check(await rl(sans_r("par")) and await rl({**RELEVE, "par": "  "}), f"[B8]{etiquette} relevé : sans auteur, refusé")
    b.check(await rl({**RELEVE, "documents": []}), f"[B8]{etiquette} relevé : sans document, refusé")
    b.check(await rl({**RELEVE, "documents": "doc"}), f"[B8]{etiquette} relevé : documents hors liste, refusé")
    b.check(await rl(sans_r("rang_carte")), f"[B8]{etiquette} relevé : sans le rang de la carte vue, refusé")
    b.check(await rl({**RELEVE, "carte": "x"}), f"[B8]{etiquette} relevé : carte mal formée refusée")
    b.check(await rl({**RELEVE, "le": "hier"}), f"[B8]{etiquette} relevé : date mal formée refusée")
    b.check(await rl(RELEVE, emetteur="AUTRE"), f"[B8]{etiquette} relevé : contenu qui contredit sa colonne refusé")

    async def dc(l, emetteur=E_):
        return await _refuse(conn, "INSERT INTO profits_decoupages (emetteur, contenu) VALUES ($1, $2::text::jsonb)", emetteur, json.dumps(l))
    b.check(not await dc(LECTURE), f"[B9]{etiquette} (témoin) une lecture bien formée est acceptée")
    b.check(await dc({**LECTURE, "decoupages": {}}), f"[B9]{etiquette} découpages : hors liste, refusé")
    b.check(await dc({**LECTURE, "usd": -1}), f"[B9]{etiquette} découpages : dépense négative refusée")
    b.check(await dc({x: v for x, v in LECTURE.items() if x != "documents"}), f"[B9]{etiquette} découpages : sans le nombre de documents, refusé")
    b.check(await dc(LECTURE, emetteur="AUTRE"), f"[B9]{etiquette} découpages : contenu qui contredit sa colonne refusé")


async def _verifier_passage(conn, etiquette: str) -> None:
    """[B5] le déclencheur, la carte rangée en base, collecte et modèles simulés."""
    async def jouer(depot):
        m = CF.Simule()
        monde = await CDK.monde_carte(m, cartes=depot)
        e = await CDK.jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        c = await C.carte_en_vigueur(depot, CDK.DOSSIER)
        await T.valider_carte(monde, CDK.DOSSIER, carte=c.empreinte, auteur="gerant",
                              motif="carte relue contre le rapport", le=JOUR, debats=[CDK.bon_debat(c.carte)])
        fin = await CDK.jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        return (c.carte, c.empreinte, len(await depot.declarees(CDK.DOSSIER)), CDK.depense_carte(e),
                e.arret.cle if e.arret else "", fin.arret.motif if fin.arret else "", len(m.appels),
                (await C.validation_en_vigueur(depot, CDK.DOSSIER)).carte)
    mem = await jouer(C.DepotMemoire())
    base = await jouer(C.depot_base(conn))
    b.check(mem == base and mem[2] == 1 and mem[4] == "lecture:carte" and mem[5] == CD.ARRET_PARCOURS_TERMINE
            and mem[7] == mem[1],
            f"[B5]{etiquette} le passage range en base la même carte, la même dépense déclarée une fois, s'arrête pour "
            "votre relecture et range votre validation, comme en mémoire")


async def main() -> None:
    url = _db_url.replace("+asyncpg", "")
    precedent = None
    for avec_codec in (False, True):
        conn = await asyncpg.connect(url)
        etiquette = " (codec JSON)" if avec_codec else ""
        if avec_codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        absentes = [t for t in TABLES if await table_absente(conn, t)]
        if not b.check(not absentes, f"[B0]{etiquette} migrations 068, 069, 070, 073 et 083 appliquées sur cette base"
                                     + (f" — tables absentes : {', '.join(absentes)}" if absentes else "")):
            await conn.close()
            return
        avant = [await RS.compte(conn, t) for t in TABLES]
        tr = conn.transaction()
        await tr.start()
        try:
            base = await _comparer(conn, etiquette)
            await _verifier_ajout_seul(conn, etiquette)
            await _verifier_contraintes(conn, etiquette)
            await _verifier_passage(conn, etiquette)
            if precedent is not None:
                b.check(precedent == base, "[B4] même résultat avec et sans codec JSON sur la connexion")
            precedent = base
        except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
            b.check(False, f"section interrompue{etiquette} — {type(exc).__name__}: {exc}")
        finally:
            await tr.rollback()
            apres = [await RS.compte(conn, t) for t in TABLES]
            b.check(apres == avant, f"[B0]{etiquette} aucun résidu : la transaction est annulée")
            await conn.close()


asyncio.run(main())
sys.exit(b.summary())
