"""Le rangement EN BASE du classeur (module M7, table de la migration 071) contre une VRAIE base où elle est appliquée.
Tout se joue dans UNE transaction annulée à la fin : zéro résidu. Fixtures : NVDA, RVMD et SpaceX copiés de la base le
2026-12-19 (`checks/fixtures/classeur/`, renommés `FICTIVE-CLASSEUR-…` : aucune écriture ne touche le vrai dossier) ;
aucun réseau, aucun modèle réel, aucune dépense.

  [B0] la migration 071 (et celles de la carte, dont dépend le passage) est appliquée ICI (sinon : échec NOMMÉ, jamais
       un saut) ; aucun résidu
  [B1] H9 — les MÊMES gestes (carte rangée, classeur attendu faute de validation, validation, établi ; même clé : rien
       n'est refait ; une correction : un second classeur et le premier reste lisible ; des comptes changés : un
       troisième ; retour aux comptes d'avant : le classeur d'avant est retrouvé, aucun rangé ; une spécialité : un
       autre ; une carte refaite depuis votre validation : le classeur attend) joués sur `DepotMemoire` et sur le dépôt
       base rendent la MÊME lecture ; relu à l'identique de ce que le code établit (NVDA, RVMD ; SpaceX : « pas de
       base ») ; la clé change avec chacune de ses cinq composantes
  [B2] le registre est en ajout seul : la base refuse UPDATE et DELETE, le trigger qui le garantit aussi contre le
       propriétaire de la table est posé
  [B3] la base refuse ce que le contrat refuse (`coeur.defauts`), chaque refus NOMMÉ par sa contrainte : clé, date,
       contenu qui contredit ses colonnes, empreintes, versions, spécialité ; un classeur qui contredit sa clé ; un état
       inconnu, un « établi » sans colonne publiée, un « pas de base » avec raccord ou sans raison ; une case d'origine
       inconnue, publiée sans pièce ou à trois valeurs inégales, un calcul sans formule ni pièce, une case vide qui porte
       une valeur ; un champ ABSENT (un CHECK NULL accepte : COALESCE) ; un raccord, une colonne, une ligne mal formés ;
       la même clé rangée deux fois
  [B4] même résultat que la connexion ait ou non le codec JSON du service
  [B5] le passage du déclencheur avec le classeur rangé en base (collecte et modèles simulés) : le pas ne s'ouvre
       qu'après votre validation de la carte, dépense nulle ; revalidée avec une correction, le pas se rouvre et un
       second classeur est rangé ; même résultat qu'en mémoire
  [B6] le pas du chef de dossier : fait (avec son bilan), indisponible (carte non lue), en cours (attente), échec
       (panne nommée) ; aucune dépense ; il ne s'exécute qu'après la carte

Lancer : sur une base jetable où 063 → 071 sont appliquées : `CHECK_DB_URL=postgresql://… python3
checks/check_classeur_persist.py` (voir `checks/negatif_classeur_persist.sh`, qui la prépare).
"""
from __future__ import annotations

import asyncio
import copy
import dataclasses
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


def ck(cond, label, detail=""):
    """Un assert avec, quand il rougit, ce qui a été mesuré."""
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice ; l'état persisté "
                   "n'a PAS été mesuré")
    sys.exit(b.summary())

import asyncpg  # noqa: E402

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — le monde du déclencheur avec la carte (détenteur unique)
from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402 — le refus du code, comme celui de la base (B3)
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402

FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
TABLES = ("chiffrage_classeurs",)
TABLES_DU_PASSAGE = ("profits_cartes", "profits_declarations", "profits_validations", "profits_chat",
                     "profits_recherches")
JOUR = "2026-12-19"
TABLE = "chiffrage_classeurs"


def fixture(t: str) -> tuple[dict, m4.Comptes, str]:
    """La ligne de carte rangée et les comptes d'un dossier réel, renommés pour l'univers du test."""
    emetteur = f"FICTIVE-CLASSEUR-{t}"
    cj = json.loads((FIXTURES / f"carte_{t}.json").read_text(encoding="utf-8"))
    kj = json.loads((FIXTURES / f"comptes_{t}.json").read_text(encoding="utf-8"))
    cj["emetteur"] = emetteur
    cj["carte"]["emetteur"] = emetteur
    if cj["relecture"] is not None:
        cj["relecture"]["emetteur"] = emetteur
    kj["comptes"]["emetteur"] = emetteur
    return cj, CS.depuis_dict(kj["comptes"]), emetteur


def _de(v, champ):
    """Un champ du classeur rangé d'une vue, ou None (une vue sans classeur ne fait pas planter la mesure)."""
    return getattr(v.rangee, champ, None)


async def _valider(cartes, emetteur: str, gestes=(), abandons=()):
    r = await m6.carte_en_vigueur(cartes, emetteur)
    premiere = r.carte.arbre()[0]
    debat = {"question": "Cette ligne se chiffre-t-elle comme la carte la range ?", "lignes": [list(premiere.cle)]}
    await m6.valider(cartes, emetteur, carte=r.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                     le=JOUR, debats=[debat], gestes=list(gestes), abandons=list(abandons))
    return r


async def _jouer(cartes, classeurs, t: str) -> dict:
    """[B1] Les gestes d'un dossier réel ; rend ce qu'on peut COMPARER entre mémoire et base (jamais un rang)."""
    cj, comptes0, E = fixture(t)
    await cartes.ranger_carte(cj)

    async def vue(comptes, **kw):
        return await K.etablir_au_dossier(classeurs, carte_depot=cartes, comptes=comptes, emetteur=E, le=JOUR, **kw)

    obs: dict = {}
    v0 = await vue(comptes0)
    obs["avant_validation"] = (v0.attente, v0.rangee is None, len(await K.classeurs_ranges(classeurs, E)))
    r = await _valider(cartes, E)
    v1 = await vue(comptes0)
    v1b = await vue(comptes0)
    obs["valide"] = (v1.nouveau, v1.a_jour, v1b.nouveau, _de(v1, "cle") == _de(v1b, "cle") is not None,
                     len(await K.classeurs_ranges(classeurs, E)))
    attendu = K.etablir(r.carte, (), comptes0)
    obs["identique"] = (v1.rangee.classeur == attendu, K.cle(r.carte, (), comptes0) == v1.rangee.cle,
                        v1.rangee.classeur.etat)
    obs["vues"] = {"v1": v1}
    if t != "NVDA":
        obs["ranges"] = [(x.cle, x.le, x.carte_empreinte, x.corrections, x.classeur)
                         for x in await K.classeurs_ranges(classeurs, E)]
        return obs
    # une correction rejouée : un second classeur, le premier reste lisible
    ligne = r.carte.arbre()[1]
    corr = {"genre": m6.RENOMMER, "ligne": list(ligne.cle), "noms": ["Hyperscale Cloud"],
            "qualification": m6.PROPRE_AU_DOSSIER}
    await _valider(cartes, E, gestes=[corr])
    v2 = await vue(comptes0)
    v2b = await vue(comptes0)
    obs["corrige"] = (v2.nouveau, _de(v2, "corrections"), _de(v2, "cle") != v1.rangee.cle, v2b.nouveau,
                      len(await K.classeurs_ranges(classeurs, E)),
                      (await K.classeurs_ranges(classeurs, E))[0].classeur == v1.rangee.classeur,
                      any(x.nom == "Hyperscale Cloud" for x in getattr(_de(v2, "classeur"), "lignes", ())))
    # des comptes changés : un troisième
    comptes1 = dataclasses.replace(comptes0, cases=comptes0.cases[:-1])
    v3 = await vue(comptes1)
    obs["comptes_changes"] = (v3.nouveau, _de(v3, "cle") not in (v1.rangee.cle, _de(v2, "cle")),
                              len(await K.classeurs_ranges(classeurs, E)))
    # retour aux comptes d'avant : le classeur d'avant est retrouvé, rien de rangé
    v4 = await vue(comptes0)
    obs["retour"] = (v4.nouveau, _de(v4, "cle") == _de(v2, "cle") is not None, _de(v4, "classeur") == _de(v2, "classeur") is not None,
                     len(await K.classeurs_ranges(classeurs, E)))
    # une spécialité : un autre classeur, rangé à côté
    v5 = await vue(comptes0, specialite="biotechnologie")
    obs["specialite"] = (v5.nouveau, getattr(_de(v5, "classeur"), "specialite", None), _de(v5, "cle") not in
                         (v1.rangee.cle, _de(v2, "cle"), _de(v3, "cle")), len(await K.classeurs_ranges(classeurs, E)))
    # la clé change avec CHAQUE composante (sans rien établir)
    ref = K.referentiel()
    ref["version"] = "9.9.9"
    rcarte = (await m6.carte_en_vigueur(cartes, E)).carte
    base_ = K.cle(rcarte, (), comptes0)
    gestes = (m6.Geste(genre=m6.RENOMMER, ligne=tuple(ligne.cle), noms=("X",)),)
    obs["composantes"] = (K.cle(rcarte, gestes, comptes0) != base_, K.cle(rcarte, (), comptes1) != base_,
                          K.cle(rcarte, (), comptes0, specialite="x") != base_,
                          K.cle(rcarte, (), comptes0, referentiel_=ref) != base_, K.cle(rcarte, (), comptes0) == base_)
    # une carte refaite depuis votre validation : le classeur attend (jamais celui de l'ancienne carte)
    refaite = {**cj, "cle": "d" * 64, "empreinte": "f" * 64}
    await cartes.ranger_carte(refaite)
    v6 = await vue(comptes0)
    obs["carte_refaite"] = (v6.attente, v6.rangee is None, v6.nouveau, len(await K.classeurs_ranges(classeurs, E)))
    # la lecture rendue : toutes les versions, dans l'ordre où elles ont été établies
    obs["ranges"] = [(x.cle, x.le, x.carte_empreinte, x.corrections, x.classeur)
                     for x in await K.classeurs_ranges(classeurs, E)]
    obs["vues"].update(v2=v2, v3=v3)
    return obs


def _sans_vues(o: dict) -> dict:
    return {k: v for k, v in o.items() if k != "vues"}


async def _comparer(conn, etiquette: str):
    resultats = {}
    for t in ("NVDA", "RVMD", "SpaceX"):
        mem_c, mem_k = m6.DepotMemoire(), K.DepotMemoire()
        base_c, base_k = m6.depot_base(conn), K.depot_base(conn)
        mem = await _jouer(mem_c, mem_k, t)
        base = await _jouer(base_c, base_k, t)
        resultats[t] = (mem, base, mem_k)
        b.check(_sans_vues(mem) == _sans_vues(base) and len(mem["ranges"]) >= 1,
                f"[B1]{etiquette} {t} : les mêmes gestes rendent la même lecture en base et en mémoire")
        b.check(mem["avant_validation"][0].startswith("carte pas encore validée") and mem["avant_validation"][2] == 0,
                f"[B1]{etiquette} {t} : sans votre validation de la carte, le classeur attend et rien n'est rangé")
        v = mem["valide"]
        b.check(v[0] and v[1] and not v[2] and v[3] and v[4] == 1,
                f"[B1]{etiquette} {t} : validé, le classeur est établi et rangé ; la même clé, rien n'est refait (H9)")
        b.check(mem["identique"][0] and mem["identique"][1],
                f"[B1]{etiquette} {t} : relu de la base à l'identique de ce que le code établit, sous la clé du contrat")
    nvda = resultats["NVDA"][1]
    b.check(nvda["corrige"][0] and nvda["corrige"][1] == 1 and nvda["corrige"][2] and not nvda["corrige"][3]
            and nvda["corrige"][4] == 2 and nvda["corrige"][5] and nvda["corrige"][6],
            f"[B1]{etiquette} NVDA : votre correction change la carte retenue : un second classeur est rangé "
            "(la correction rejouée), le premier reste lisible tel qu'il était")
    b.check(nvda["comptes_changes"] == (True, True, 3),
            f"[B1]{etiquette} NVDA : des comptes changés : un troisième classeur, sous une autre clé")
    b.check(nvda["retour"] == (False, True, True, 3),
            f"[B1]{etiquette} NVDA : retour aux entrées d'avant : le classeur d'avant est retrouvé, aucun nouveau rangé")
    b.check(nvda["specialite"][0] and nvda["specialite"][1] == "biotechnologie" and nvda["specialite"][2]
            and nvda["specialite"][3] == 4,
            f"[B1]{etiquette} NVDA : une autre spécialité : un autre classeur, à côté")
    b.check(nvda["composantes"] == (True, True, True, True, True),
            f"[B1]{etiquette} NVDA : la clé change avec la carte retenue, les comptes, la spécialité, la version du "
            "référentiel ; inchangée, elle est la même")
    b.check(nvda["carte_refaite"][0].startswith("carte refaite depuis votre validation") and nvda["carte_refaite"][1]
            and not nvda["carte_refaite"][2] and nvda["carte_refaite"][3] == 4,
            f"[B1]{etiquette} NVDA : une carte refaite depuis votre validation : le classeur attend, aucun rangé")
    b.check(resultats["RVMD"][1]["identique"][2] == K.ETABLI and resultats["SpaceX"][1]["identique"][2] == K.PAS_DE_BASE,
            f"[B1]{etiquette} RVMD établi ; SpaceX « pas de base » (le manque de M4), rangé comme tel")
    return nvda, resultats


class _Annule(Exception):
    pass


async def _refus(conn, l: dict, *, emetteur=None, cle=None, le=None) -> str | None:
    """Le NOM de la contrainte qui refuse l'insertion (None : acceptée). Jamais rangée : annulée sous un point de
    reprise — l'unicité de la clé ne peut donc pas passer pour le refus d'une autre règle."""
    try:
        async with conn.transaction():
            await conn.execute(
                f"INSERT INTO {TABLE} (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb)",
                emetteur or l["emetteur"], cle or l["cle"], le or l["le"], json.dumps(l))
            raise _Annule()
    except _Annule:
        return None
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or type(exc).__name__
    return None


def _modifier(l: dict, chemin: tuple, valeur=..., *, retirer=False) -> dict:
    """Une copie de la ligne dont la valeur au `chemin` change (ou est retirée : un champ ABSENT)."""
    c = copy.deepcopy(l)
    cible = c
    for p in chemin[:-1]:
        cible = cible[p]
    if retirer:
        del cible[chemin[-1]]
    else:
        cible[chemin[-1]] = valeur
    return c


async def _verifier_ajout_seul(conn, etiquette: str) -> None:
    n = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgrelid = $1::regclass AND tgname = $2",
                            f"public.{TABLE}", f"{TABLE}_immuable")
    b.check(n == 1, f"[B2]{etiquette} {TABLE} : le trigger d'ajout seul est posé")
    for verbe, sql in (("UPDATE", f"UPDATE {TABLE} SET emetteur = emetteur WHERE emetteur LIKE 'FICTIVE-%'"),
                       ("DELETE", f"DELETE FROM {TABLE} WHERE emetteur LIKE 'FICTIVE-%'")):
        try:
            async with conn.transaction():
                await conn.execute(sql)
            refuse = False
        except asyncpg.PostgresError:
            refuse = True
        b.check(refuse, f"[B2]{etiquette} {TABLE} : {verbe} refusé")


async def _verifier_contraintes(conn, etiquette: str, mem_k) -> None:
    E = "FICTIVE-CLASSEUR-NVDA"
    ligne = dict(await mem_k.classeur(E, 1))
    nu = "FICTIVE-CTR"
    ligne["emetteur"] = nu
    ligne["classeur"]["emetteur"] = nu
    spx = "FICTIVE-CLASSEUR-SpaceX"
    pdb = dict(await (await _memoire_spacex()).classeur(spx, 1))
    pdb["emetteur"] = nu
    pdb["classeur"]["emetteur"] = nu
    cases = ligne["classeur"]["cases"]
    i_pub = next(i for i, c in enumerate(cases) if c["origine"] == "publie")
    i_dif = next(i for i, c in enumerate(cases) if c["origine"] == "calcule")
    i_vid = next(i for i, c in enumerate(cases) if c["origine"] == "vide")
    i_par = next(i for i, c in enumerate(cases) if c["origine"] == "part_a_estimer")
    cx = lambda i, *p: ("classeur", "cases", i, *p)   # noqa: E731

    async def attendu(nom: str, l: dict, contrainte: str | None, **kw):
        r = await _refus(conn, l, **kw)
        if contrainte is None:
            ck(r is None, f"[B3]{etiquette} (témoin) {nom}", f"refusée par {r}")
        else:
            ck(r == contrainte, f"[B3]{etiquette} {nom}", f"refusée par {r!r}, attendu {contrainte!r}")

    F, C_, E_, CA, CO, R_, CL = (f"{TABLE}_{x}" for x in ("forme", "coherence", "etat", "cases", "raccords",
                                                           "colonnes", "lignes"))
    LI = CL
    await attendu("un classeur bien formé est accepté", ligne, None)
    await attendu("un « pas de base » bien formé est accepté", pdb, None)
    # la forme et ce qu'il a lu
    await attendu("clé mal formée refusée", _modifier(ligne, ("cle",), "k"), F, cle="k")
    await attendu("date mal formée refusée", _modifier(ligne, ("le",), "hier"), F, le="hier")
    await attendu("contenu qui contredit sa colonne refusé", _modifier(ligne, ("emetteur",), "AUTRE"), F, emetteur=nu)
    # le classeur dit la même chose que le contenu (sinon c'est `coherence` qui refuse) : seule la forme est en cause
    ensemble = lambda c, v: _modifier(_modifier(ligne, (c,), v), ("classeur", c), v)   # noqa: E731
    await attendu("empreinte de la carte mal formée refusée", ensemble("carte", "x"), F)
    await attendu("empreinte des comptes mal formée refusée", ensemble("comptes", ""), F)
    await attendu("version du contrat absente refusée", ensemble("version_contrat", " "), F)
    await attendu("version du référentiel absente refusée", ensemble("version_referentiel", ""), F)
    await attendu("spécialité qui n'est pas un texte refusée", ensemble("specialite", 5), F)
    await attendu("nombre de corrections négatif refusé", _modifier(ligne, ("corrections",), -1), F)
    await attendu("carte vue sans rang refusée", _modifier(ligne, ("carte_vue", "rang"), retirer=True), F)
    await attendu("carte vue à l'empreinte mal formée refusée", _modifier(ligne, ("carte_vue", "empreinte"), "x"), F)
    # le classeur rangé dit la même chose que ses colonnes
    await attendu("classeur d'un autre émetteur refusé", _modifier(ligne, ("classeur", "emetteur"), "AUTRE"), C_)
    await attendu("classeur d'une autre carte refusé", _modifier(ligne, ("classeur", "carte"), "0" * 16), C_)
    await attendu("classeur d'autres comptes refusé", _modifier(ligne, ("classeur", "comptes"), "0" * 16), C_)
    await attendu("classeur d'une autre spécialité refusé", _modifier(ligne, ("classeur", "specialite"), "x"), C_)
    await attendu("classeur d'une autre version du contrat refusé",
                  _modifier(ligne, ("classeur", "version_contrat"), "0.0.1"), C_)
    await attendu("classeur d'une autre version du référentiel refusé",
                  _modifier(ligne, ("classeur", "version_referentiel"), "0.0.1"), C_)
    # l'état
    await attendu("état inconnu refusé", _modifier(ligne, ("classeur", "etat"), "devine"), E_)
    sans_publiee = _modifier(ligne, ("classeur", "colonnes"),
                             [c for c in ligne["classeur"]["colonnes"] if c["genre"] == "projection"])
    await attendu("« établi » sans colonne publiée refusé", sans_publiee, E_)
    await attendu("« pas de base » avec un raccord refusé",
                  _modifier(pdb, ("classeur", "raccords"), ligne["classeur"]["raccords"][:1]), E_)
    await attendu("« pas de base » sans raison refusé", _modifier(pdb, ("classeur", "raison"), "  "), E_)
    await attendu("colonnes qui ne sont pas une liste refusées", _modifier(ligne, ("classeur", "colonnes"), {}), R_)
    # les cases (H6)
    await attendu("case d'origine inconnue refusée", _modifier(ligne, cx(i_pub, "origine"), "devinee"), CA)
    # lot 7 : la prévision d'un tiers — trois valeurs ordonnées et sa pièce
    tiers = ligne
    for champ, v in (("origine", "prevu_par_un_tiers"), ("bas", 70.0), ("central", 76.0), ("haut", 80.0),
                     ("pieces", [{"document": "e" * 64, "analystes": 40}])):
        tiers = _modifier(tiers, cx(i_vid, champ), v)
    await attendu("une prévision d'un tiers bien formée est acceptée", tiers, None)
    await attendu("prévision d'un tiers à la fourchette inversée refusée", _modifier(tiers, cx(i_vid, "bas"), 77.0), CA)
    await attendu("prévision d'un tiers sans pièce refusée", _modifier(tiers, cx(i_vid, "pieces"), []), CA)
    await attendu("prévision d'un tiers sans valeur haute refusée", _modifier(tiers, cx(i_vid, "haut"), None), CA)
    await attendu("case publiée sans pièce refusée", _modifier(ligne, cx(i_pub, "pieces"), []), CA)
    await attendu("case publiée à trois valeurs inégales refusée",
                  _modifier(ligne, cx(i_pub, "haut"), cases[i_pub]["central"] + 1), CA)
    sans_valeur = ligne
    for champ in ("bas", "central", "haut"):     # les trois nulles : seule l'absence de valeur est en cause
        sans_valeur = _modifier(sans_valeur, cx(i_pub, champ), None)
    await attendu("case publiée sans valeur centrale refusée", sans_valeur, CA)
    await attendu("case publiée dont le champ « central » est ABSENT refusée",
                  _modifier(ligne, cx(i_pub, "central"), retirer=True), CA)
    await attendu("case calculée à trois valeurs inégales refusée",
                  _modifier(ligne, cx(i_dif, "bas"), cases[i_dif]["central"] - 1), CA)
    await attendu("case calculée sans formule ni pièce refusée",
                  _modifier(_modifier(ligne, cx(i_dif, "formule"), ""), cx(i_dif, "pieces"), []), CA)
    await attendu("case calculée dont le champ « bas » est ABSENT refusée",
                  _modifier(ligne, cx(i_dif, "bas"), retirer=True), CA)
    await attendu("case vide qui porte une valeur refusée", _modifier(ligne, cx(i_vid, "central"), 1.0), CA)
    await attendu("case vide dont le champ « haut » est ABSENT refusée",
                  _modifier(ligne, cx(i_vid, "haut"), retirer=True), CA)
    await attendu("part à estimer qui porte une valeur refusée", _modifier(ligne, cx(i_par, "bas"), 1.0), CA)
    await attendu("case dont la ligne n'est pas une clé refusée", _modifier(ligne, cx(i_pub, "ligne"), ["a"]), CA)
    await attendu("case sans variable refusée", _modifier(ligne, cx(i_pub, "variable"), None), CA)
    await attendu("cases qui ne sont pas une liste refusées", _modifier(ligne, ("classeur", "cases"), {}), CA)
    # raccords, colonnes, lignes
    await attendu("raccord de statut inconnu refusé",
                  _modifier(ligne, ("classeur", "raccords", 0, "statut"), "devine"), CO)
    await attendu("colonne de genre inconnu refusée", _modifier(ligne, ("classeur", "colonnes", 0, "genre"), "x"), R_)
    await attendu("ligne de genre inconnu refusée", _modifier(ligne, ("classeur", "lignes", 0, "genre"), "x"), CL)
    await attendu("ligne sans méthode refusée", _modifier(ligne, ("classeur", "lignes", 0, "methodes"), []), CL)
    # une clé ne se range qu'une fois par émetteur (H9)
    await conn.execute(f"INSERT INTO {TABLE} (emetteur, cle, le, contenu) VALUES ($1, $2, $3, $4::text::jsonb)",
                       nu, ligne["cle"], ligne["le"], json.dumps(ligne))
    b.check(await _refus(conn, ligne) == f"{TABLE}_une_cle",
            f"[B3]{etiquette} la même clé rangée deux fois pour un émetteur : refusée")
    autre = _modifier(ligne, ("emetteur",), "FICTIVE-CTR2")
    autre["classeur"]["emetteur"] = "FICTIVE-CTR2"
    b.check(await _refus(conn, autre) is None,
            f"[B3]{etiquette} (témoin) la même clé pour un autre émetteur est acceptée")


async def _verifier_refus_du_code(etiquette: str, mem_k) -> None:
    """[B3] le rangement refuse AVANT la base ce que le contrat refuse (`coeur.defauts`) et une clé déjà rangée."""
    k = (await K.classeurs_ranges(mem_k, "FICTIVE-CLASSEUR-NVDA"))[0].classeur

    def avec_case(pred, **changes):
        i = next(i for i, c in enumerate(k.cases) if pred(c))
        return dataclasses.replace(k, cases=k.cases[:i] + (dataclasses.replace(k.cases[i], **changes),)
                                   + k.cases[i + 1:])

    async def refuse(x):
        try:
            await KR.ranger(K.DepotMemoire(), x, le=JOUR, carte_rang=1, carte_empreinte="a" * 64, corrections=0)
        except K.ClasseurRefuse:
            return True
        return False
    d = K.DepotMemoire()
    await KR.ranger(d, k, le=JOUR, carte_rang=1, carte_empreinte="a" * 64, corrections=0)
    pub = lambda c: c.origine == K.PUBLIE   # noqa: E731
    b.check(await refuse(avec_case(pub, pieces=())), f"[B3]{etiquette} code : un publié sans pièce est refusé avant la base")
    b.check(await refuse(avec_case(pub, origine="devinee")), f"[B3]{etiquette} code : une origine inconnue est refusée")
    b.check(await refuse(avec_case(lambda c: c.origine == K.VIDE, central=1.0)),
            f"[B3]{etiquette} code : une case vide qui porte une valeur est refusée")
    b.check(await refuse(avec_case(lambda c: c.origine == K.CALCULE, bas=-1.0)),
            f"[B3]{etiquette} code : un calcul à trois valeurs inégales est refusé")
    vid = lambda c: c.origine == K.VIDE   # noqa: E731
    b.check(await refuse(avec_case(vid, origine=K.PREVU_PAR_UN_TIERS, bas=77.0, central=76.0, haut=80.0,
                                   pieces=({"document": "e" * 64},))),
            f"[B3]{etiquette} code : une prévision d'un tiers à la fourchette inversée est refusée")
    b.check(await refuse(avec_case(vid, origine=K.PREVU_PAR_UN_TIERS, bas=70.0, central=76.0, haut=80.0, pieces=())),
            f"[B3]{etiquette} code : une prévision d'un tiers sans pièce est refusée")
    b.check(await refuse(dataclasses.replace(k, raccords=(dataclasses.replace(k.raccords[0], statut="devine"),))),
            f"[B3]{etiquette} code : un raccord de statut inconnu est refusé")
    b.check(await refuse(dataclasses.replace(k, etat=K.PAS_DE_BASE, raison="")),
            f"[B3]{etiquette} code : « pas de base » avec raccord et sans raison est refusé")
    try:
        await KR.ranger(d, k, le=JOUR, carte_rang=1, carte_empreinte="a" * 64, corrections=0)
        doublon = False
    except K.ClasseurRefuse:
        doublon = True
    except ValueError:      # le dépôt l'a refusé à la place du rangement : la garde du code manque
        doublon = False
    b.check(doublon and len(await K.classeurs_ranges(d, k.emetteur)) == 1,
            f"[B3]{etiquette} code : la même clé ne se range pas deux fois")


async def _memoire_spacex() -> K.DepotMemoire:
    cartes, classeurs = m6.DepotMemoire(), K.DepotMemoire()
    await _jouer(cartes, classeurs, "SpaceX")
    return classeurs


def _ctx() -> CD.Contexte:
    return CD.Contexte(dossier="FICTIVE-CLASSEUR-NVDA")


async def _verifier_pas(etiquette: str, resultats) -> None:
    """[B6] le pas du chef de dossier, sur des vues réelles."""
    v1 = resultats["NVDA"][0]["vues"]["v1"]
    fait = K.pas_classeur("classeur", v1, apres=("carte",)).executer(_ctx())
    b.check(fait.issue == CD.FAIT and fait.depense.total_usd == 0.0 and "hypothèse(s) à remplir par M8" in fait.motif
            and "1 correction" not in fait.motif,
            f"[B6]{etiquette} classeur établi : le pas est fait, avec son bilan, sans aucune dépense")
    pas = K.pas_classeur("classeur", v1, apres=("carte",))
    b.check(pas.apres == ("carte",) and pas.module == "classeur" and pas.cout_estime_usd == 0.0
            and pas.nature == CD.AUTOMATIQUE and pas.suivre is not None,
            f"[B6]{etiquette} le pas s'ouvre après la carte, est du module « classeur », n'estime aucun coût")
    sb = resultats["SpaceX"][0]["vues"]["v1"]
    r = K.pas_classeur("classeur", sb).executer(_ctx())
    b.check(r.issue == CD.INDISPONIBLE and "sans base" in r.motif and r.depense.total_usd == 0.0,
            f"[B6]{etiquette} sans compte de résultat : indisponible, le manque de M4 nommé")
    r = K.pas_classeur("classeur", K.VueClasseur("e", attente="carte pas encore validée par vous")).executer(_ctx())
    b.check(r.issue == CD.EN_COURS and "validée" in r.motif,
            f"[B6]{etiquette} en attente de votre validation : en cours, motif dit")
    r = K.pas_classeur("classeur", K.VueClasseur("e", attente="carte pas lue par M6", sans_carte=True)).executer(_ctx())
    b.check(r.issue == CD.INDISPONIBLE and "rien à chiffrer" in r.motif,
            f"[B6]{etiquette} carte jamais lue : indisponible, jamais attendue sans fin")
    r = K.pas_classeur("classeur", K.VueClasseur("e", erreur="ValueError: panne")).executer(_ctx())
    b.check(r.issue == CD.ECHEC and "panne" in r.motif, f"[B6]{etiquette} panne : échec nommé")
    r = K.pas_classeur("classeur", None).executer(_ctx())
    b.check(r.issue == CD.EN_COURS, f"[B6]{etiquette} aucune vue encore : en cours")


async def _verifier_passage(conn, etiquette: str) -> None:
    """[B5] le déclencheur, le classeur rangé en base, collecte et modèles simulés."""
    async def jouer(cartes, classeurs):
        monde = await CDK.monde_carte(CF.Simule(), cartes=cartes)
        monde.classeurs = classeurs
        e = await CDK.jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
        avant = (e.arret.cle if e.arret else "", "classeur" in e.faits, len(await K.classeurs_ranges(classeurs, CDK.DOSSIER)))
        c = await m6.carte_en_vigueur(cartes, CDK.DOSSIER)
        await T.valider_carte(monde, CDK.DOSSIER, carte=c.empreinte, auteur="gerant",
                              motif="carte relue contre le rapport", le=JOUR, debats=[CDK.bon_debat(c.carte)])
        fin = await CDK.jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        n1 = len(await K.classeurs_ranges(classeurs, CDK.DOSSIER))
        rouverts1 = [l for l in fin.journal if l.pas == "classeur" and l.evenement == "pas_rouvert"]
        k = {r.nom: list(r.cle) for r in c.carte.arbre()}
        corr = {"genre": m6.RENOMMER, "ligne": k["Therapeutics"], "noms": ["Pharma"],
                "qualification": m6.CAUSE_DE_METHODE}
        await T.valider_carte(monde, CDK.DOSSIER, carte=c.empreinte, auteur="gerant",
                              motif="une correction de plus au tableau", le=JOUR,
                              debats=[CDK.bon_debat(c.carte)], gestes=[corr])
        fin2 = await CDK.jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        n2 = len(await K.classeurs_ranges(classeurs, CDK.DOSSIER))
        rouverts2 = [l for l in fin2.journal if l.pas == "classeur" and l.evenement == "pas_rouvert"]
        cartes_ap = [l for l in fin2.journal if l.pas == "carte" and l.evenement == "pas_rouvert"]
        return (avant, fin.arret.motif, "classeur" in fin.faits, dict(fin.reserves).get("classeur", ""), n1,
                len(rouverts1), fin2.arret.motif, n2, len(rouverts2), len(cartes_ap),
                dict(fin2.depense_par_pas).get("classeur", 0.0), fin2.depense.total_usd)
    mem = await jouer(m6.DepotMemoire(), K.DepotMemoire())
    base = await jouer(m6.depot_base(conn), K.depot_base(conn))
    ck(mem == base, f"[B5]{etiquette} le passage range en base le même classeur qu'en mémoire", f"{mem} / {base}")
    b.check(mem[0] == ("lecture:carte", False, 0),
            f"[B5]{etiquette} avant votre validation de la carte : le pas du classeur n'est pas fait, aucun classeur rangé")
    b.check(mem[1] == CD.ARRET_PARCOURS_TERMINE and mem[2] and mem[4] == 1 and mem[5] == 0,
            f"[B5]{etiquette} validée, la carte laisse le pas du classeur s'exécuter : un classeur rangé, le dossier "
            "va au bout (premier établissement : le pas ne se rouvre pas)")
    b.check(mem[6] == CD.ARRET_PARCOURS_TERMINE and mem[7] == 2 and mem[8] == 1 and mem[9] == 0,
            f"[B5]{etiquette} revalidée avec une correction : un second classeur est rangé et le pas du classeur se "
            "rouvre (la carte, elle, n'est pas refaite)")
    b.check(mem[10] == 0.0, f"[B5]{etiquette} le pas du classeur ne déclare aucune dépense")


async def main() -> None:
    url = _db_url.replace("+asyncpg", "")
    precedent = None
    for avec_codec in (False, True):
        conn = await asyncpg.connect(url)
        etiquette = " (codec JSON)" if avec_codec else ""
        if avec_codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        absentes = [t for t in TABLES + TABLES_DU_PASSAGE if await table_absente(conn, t)]
        if not b.check(not absentes, f"[B0]{etiquette} migration 071 (et 068-070 de la carte) appliquées sur cette base"
                                     + (f" — tables absentes : {', '.join(absentes)}" if absentes else "")):
            await conn.close()
            return
        # Lot 5 : la migration 074 élargit le genre d'une ligne (« societe ») ; sans elle, le classeur est refusé.
        defn = await conn.fetchval("SELECT obj_description(oid, 'pg_constraint') FROM pg_constraint "
                                   "WHERE conname = 'chiffrage_classeurs_lignes'")
        if not b.check(defn is not None and "migration 074" in defn,
                       f"[B0]{etiquette} migration 074 appliquée sur cette base (genre de ligne « societe »)"):
            await conn.close()
            return
        # Lot 7 : la migration 075 admet la prévision d'un tiers (le consensus) ; sans elle, le classeur est refusé.
        defn = await conn.fetchval("SELECT obj_description(oid, 'pg_constraint') FROM pg_constraint "
                                   "WHERE conname = 'chiffrage_classeurs_cases'")
        if not b.check(defn is not None and "migration 075" in defn,
                       f"[B0]{etiquette} migration 075 appliquée sur cette base (prévision d'un tiers)"):
            await conn.close()
            return
        avant = [await RS.compte(conn, t) for t in TABLES + TABLES_DU_PASSAGE]
        tr = conn.transaction()
        await tr.start()
        try:
            nvda, resultats = await _comparer(conn, etiquette)
            mem_k = K.DepotMemoire()
            await _jouer(m6.DepotMemoire(), mem_k, "NVDA")
            await _verifier_refus_du_code(etiquette, mem_k)
            await _verifier_ajout_seul(conn, etiquette)
            await _verifier_contraintes(conn, etiquette, mem_k)
            await _verifier_pas(etiquette, resultats)
            await _verifier_passage(conn, etiquette)
            base = (nvda["ranges"], _sans_vues(nvda))
            if precedent is not None:
                b.check(precedent == base, "[B4] même résultat avec et sans codec JSON sur la connexion")
            precedent = base
        except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
            import traceback
            traceback.print_exc()
            b.check(False, f"section interrompue{etiquette} — {type(exc).__name__}: {exc}")
        finally:
            await tr.rollback()
            apres = [await RS.compte(conn, t) for t in TABLES + TABLES_DU_PASSAGE]
            b.check(apres == avant, f"[B0]{etiquette} aucun résidu : la transaction est annulée")
            await conn.close()


asyncio.run(main())
sys.exit(b.summary())
