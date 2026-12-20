"""Mesure de la carte des sources de profit (M6, lots 4 et 4b — contrat 2.0.0, le parcours) — à la main, HORS de
la tâche de fond.

La tâche de fond (`app/main.py`) ne reçoit pas encore de `lecteur_carte` : la carte y attend. Cet outil fait
la première mesure payante dossier par dossier, sous un plafond de dépense, pour qu'aucun déploiement ne
lance la carte sur tous les dossiers d'un coup (constat du 2026-12-12 : un déploiement avait lancé collecte et
évaluation des sources tout seul).

    bash tools/mesurer_carte.sh a-blanc TICKER          gratuit : état du pas, passages montrés, taille des
                                                        consignes, coût estimé — transaction ANNULÉE
    bash tools/mesurer_carte.sh credit                  un appel minimal au modèle de la carte (≈ 0,0001 $)
    bash tools/mesurer_carte.sh passage TICKER [--plafond=0.40]
                                                        un passage de l'étude, le vrai : la carte relevée,
                                                        relue, rangée, déclarée au chef de dossier ; puis la
                                                        carte imprimée en texte
    bash tools/mesurer_carte.sh reproduire TICKER [--plafond=0.20]
                                                        un second relevé (sans relecteur), comparé à la carte
                                                        en vigueur — transaction ANNULÉE : rien n'est rangé,
                                                        la dépense n'est imprimée qu'ici
    bash tools/mesurer_carte.sh deux TICKER [--plafond=0.10] [--retenus=oui]
                                                        deux relevés hors dossier (acceptation du lot 4b),
                                                        comparés — transaction ANNULÉE : rien n'est rangé ni
                                                        déclaré, la dépense n'est imprimée qu'ici ;
                                                        `--retenus=oui` (lot C ter, T7) : la lecture reçoit ce
                                                        que vous avez retenu à la validation en vigueur
    bash tools/mesurer_carte.sh montrer TICKER          gratuit : la carte en vigueur en texte
    bash tools/mesurer_carte.sh relire TICKER [--plafond=0.02]
                                                        le relecteur EN VIGUEUR sur la carte en vigueur, et sa
                                                        mesure par erreurs injectées — rien n'est rangé ni
                                                        déclaré, la dépense n'est imprimée qu'ici

Le plafond porte sur les appels au modèle de CE lancement : au-delà, l'appel suivant est refusé (échec nommé).
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.database import close_pool, get_db_session, init_pool  # noqa: E402
from app.modules.carte import contrat as CARTE  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.comptes import contrat as COMPTES  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.etude import coeur as ETUDE_COEUR  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402
from app.modules.recueil.adaptateurs.deepinfra import ModeleEnEchec, _ref as _ref_deepinfra  # noqa: E402


class _Annule(Exception):
    """Lève à la fin d'une transaction qu'on veut annuler."""


def _le() -> str:
    return datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()


def _prix(modele: str) -> dict[str, float]:
    return _ref_deepinfra()["prix_usd_par_million_de_jetons"].get(modele) or _ref_deepinfra()["prix_de_repli"]


# ── Les modèles de l'outil ─────────────────────────────────────────────────────────────────────

class _Plafonne:
    """Le vrai modèle, sous un plafond : chaque appel est compté et imprimé ; au-delà du plafond, l'appel
    suivant est refusé (ModeleEnEchec, nommé) — jamais une dépense silencieuse."""

    def __init__(self, modele: Any, plafond: float, nom: str) -> None:
        self._m, self.plafond, self.nom, self.total, self.appels = modele, plafond, nom, 0.0, 0

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]:
        if self.total >= self.plafond:
            raise ModeleEnEchec(f"plafond de l'outil atteint ({self.total:.4f} $ ≥ {self.plafond:.2f} $)")
        self.appels += 1
        taille = len(consigne) + len(message)
        try:
            objet, d = await self._m.completer(modele=modele, consigne=consigne, message=message,
                                               temperature=temperature, max_jetons=max_jetons)
        except ModeleEnEchec as exc:
            if getattr(exc, "texte", ""):
                chemin = Path("/app/tools/.coupee.txt")
                chemin.write_text(exc.texte, encoding="utf-8")
                print(f"  réponse coupée gardée pour diagnostic : {chemin} ({len(exc.texte)} car.)")
            self.total += exc.depense.modeles_usd
            print(f"  [{self.nom} #{self.appels}] {modele} — {taille} car. — ÉCHEC : {exc} — "
                  f"{exc.depense.modeles_usd:.5f} $ (cumul {self.total:.4f} $)", flush=True)
            raise
        self.total += d.modeles_usd
        print(f"  [{self.nom} #{self.appels}] {modele} — {taille} car. envoyés — {d.modeles_usd:.5f} $ "
              f"(cumul {self.total:.4f} $)", flush=True)
        return objet, d


class _Enregistreur:
    """Modèle simulé du mode à blanc : il note chaque consigne et rend une réponse vide de la forme attendue."""

    def __init__(self) -> None:
        self.appels: list[tuple[str, int, int]] = []

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]:
        self.appels.append((modele, len(consigne) + len(message), max_jetons))
        if os.environ.get("MONTRER_MESSAGE"):
            print(f"  --- message envoyé ---\n{message}\n  --- ({len(message)} car.) ---")
        # L'étape se reconnaît à sa consigne : celle du référentiel qui partage le plus long début avec elle.
        r = CARTE.referentiel()
        pa = r["parcours"]
        vides = {"consigne_metiers": {"metiers": []}, "consigne_metier_manquant": {"candidats": []},
                 "consigne_decoupage": {"metiers": []}, "consigne_inventaire": {"elements": []},
                 "consigne_classement": {"entrees": []}, "consigne_debats": {"debats": []}}
        textes = {**{k: str(pa[k]) for k in vides}, "listes": str(r["lecture"]["consigne_listes"]),
                  "relecture": str(r["relecture"]["consigne"])}

        def commun(a: str, b: str) -> int:
            n = 0
            while n < min(len(a), len(b)) and a[n] == b[n]:
                n += 1
            return n
        etape = max(textes, key=lambda k: commun(textes[k], consigne))
        if etape in vides:
            return vides[etape], Depense()
        if etape == "listes":
            return {"listes": []}, Depense()
        return {"remarques": []}, Depense()


def _reel(plafond: float, nom: str) -> _Plafonne:
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    return _Plafonne(R.modele_reel(outils, clef_modele=os.environ.get("DEEPINFRA_API_KEY", "")), plafond, nom)


# ── Impression d'une carte ────────────────────────────────────────────────────────────────────

def _piece(p: Any, marge: str = "     ") -> str:
    o = p.origines
    return f"{marge}« {p.libelle[:300]} » — {o.get('genre', '')} {o.get('adresse', '')}".rstrip()


def imprimer_carte(rangee: CARTE.CarteRangee) -> None:
    c = rangee.carte
    print(f"\n=== Carte {c.emetteur} — rang {rangee.rang}, le {rangee.le}, statut {c.statut_lecture}"
          + (f" ({c.raison})" if c.raison else "") + f" — {c.passages} passages, {c.documents} documents")
    print(f"    modèle {c.modele} — référentiel {c.version_referentiel} — contrat {c.version_contrat}")
    d = rangee.depense()
    print(f"    dépense : carte {c.depense.modeles_usd:.4f} $ + relecture "
          f"{(rangee.relecture.depense.modeles_usd if rangee.relecture else 0):.4f} $ = {d.modeles_usd:.4f} $")
    print(f"    empreinte {rangee.empreinte}")
    print("\n Métiers :")
    for m in c.metiers:
        print(f"  ■ {m.nom} — {m.statut}, {m.origine}, prévu {m.decoupage}"
              + (f" — segments {', '.join(m.segments)}" if m.segments else "")
              + (f" — anciens noms {', '.join(m.anciens_noms)}" if m.anciens_noms else "")
              + (f" — {m.motif}" if m.motif else ""))
        if m.piece is not None:
            print(_piece(m.piece))
        for sm in m.sous_marches:
            print(f"     sous-marché {sm.nom}" + (f" : « {sm.piece.libelle[:200]} »" if sm.piece else ""))
        if m.produits:
            print(f"     produits (candidat) : {', '.join(m.produits)}")
    lignes = c.lignes()
    print(f"\n Lignes de la carte ({len(lignes)}) :")
    for i, (k, descr) in enumerate(lignes, 1):
        print(f"  {i}. {descr}")
    print("\n Inventaire (chaque élément et sa décision) :")
    for e in c.elements:
        print(f"  • [{e.metier or '—'}] {e.nom} × {e.marche or '(marché non écrit)'} — {e.statut}, {e.origine}"
              + (f", stade « {e.stade} »" if e.stade else "")
              + (f" — autres noms {', '.join(e.autres_noms)}" if e.autres_noms else ""))
        print(f"     décision : {e.traitement or 'AUCUNE'}" + (f" — {e.motif}" if e.motif else ""))
        for p in e.pieces:
            print(_piece(p))
    print("\n Listes de l'émetteur :")
    for x in c.listes:
        print(f"   [{'couvert' if x.couvert_par else 'NON COUVERT'}] {x.source} : {x.nom}"
              + (f" ({x.axe} / {x.membre})" if x.axe else ""))
    def marque(x: Any) -> str:     # lot C ter : posée sur une carte relevée après votre validation
        return "" if x.nouveau is None else (" [document nouveau]" if x.nouveau else " [déjà lu]")
    for b in c.debats:
        print(f" Débat{marque(b)} : {b.question} — lignes {list(b.lignes)} — « {b.piece.libelle[:200]} »")
        print("   gestes : " + " ; ".join(f"{g.genre} {g.ligne}" + (f" → {g.vers}" if g.vers else "")
                                         + (f" {list(g.noms)}" if g.noms else "") for g in b.arrivee))
        try:
            print("   après : " + " | ".join("  " * r.niveau + r.nom for r in c.arrivee(b.arrivee)))
        except CARTE.GesteImpossible as exc:
            print(f"   après : ne s'applique pas — {exc}")
    for a in c.axes:
        print(f" Axe de suivi{marque(a)} : [{a.angle}] {a.nom} — paramètre : {a.parametre} — lignes {list(a.lignes)}\n"
              f"   effet : {a.effet}\n   dernier point : « {a.piece.libelle[:200]} »")
    for x in c.ecarts:
        print(f" Écart entre les deux lectures : {x}")
    for x in c.journal:
        print(f" Journal : {x}")
    for r in c.refus:
        print(f" Refus : {r}")
    for sg in c.signaux:
        print(f" Signal : {sg}")
    if rangee.relecture is not None:
        rl = rangee.relecture
        print(f"\n Relecture ({rl.statut}{', ' + rl.raison if rl.raison else ''}) : {len(rl.remarques)} remarque(s)")
        for m in rl.remarques:
            print(f"   - {m.nature} {m.ligne or ''} {m.nom} : {m.motif}")
        for r in rl.refus:
            print(f"   refus : {r}")


# ── Les modes ─────────────────────────────────────────────────────────────────────────────────

async def _comptes(monde: T.Monde, dossier: str) -> Any:
    e = await COMPTES.lire_comptes_classes(monde.comptes, dossier)
    return e.comptes if e is not None else (await COMPTES.vue_comptes(monde.recueil, dossier)).comptes


async def _documents_demandes(monde: T.Monde, dossier: str, comptes: Any) -> frozenset[str]:
    """Comme le dossier : seules les réponses aux demandes EN COURS de la carte sont montrées en entier."""
    from app.modules.carte import dossier as CARTE_DOSSIER
    demandes = CARTE_DOSSIER.toutes_les_demandes(comptes, await CARTE_DOSSIER.rangement.rangees(monde.cartes, dossier))
    return await CARTE.documents_des_demandes(monde.recueil, dossier, demandes)


async def a_blanc(conn: Any, dossier: str) -> None:
    monde = T.monde_en_base(conn)
    le = _le()
    etat = await ETUDE_COEUR._peek(monde, dossier)
    pas = ETUDE_COEUR.referentiel()["pas"]
    print(f"État du dossier {dossier} : faits {sorted(etat.faits)} ; arrêt {etat.arret} ; "
          f"échecs {dict(etat.echecs)}")
    print(f"  filtres faits : {pas['filtres'] in etat.faits} ; carte faite : {pas['carte'] in etat.faits}")
    try:
        async with conn.transaction():
            comptes = await _comptes(monde, dossier)
            vue = await CARTE.etablir_au_dossier(
                monde.cartes, comptes=comptes, connaissance=monde.connaissance, emetteur=dossier, modele=None,
                le=le, vue_recueil=await R.vue_travaux(monde.recueil, dossier),
                vue_lecture=await K.vue_lecture(monde.connaissance, recueil_depot=monde.recueil, emetteur=dossier),
                releve_permis=True, echecs=0, fiche=await E.lire_fiche(monde.emetteurs, dossier))
            print(f"  vue de la carte sans modèle : attente « {vue.attente} », sans_modele {vue.sans_modele}, "
                  f"erreur « {vue.erreur} », demandes {[(d.genre if hasattr(d, 'genre') else d) for d in vue.demandes]}")
            enr = _Enregistreur()
            carte = await CARTE.relever(monde.connaissance, emetteur=dossier, comptes=comptes, modele=enr, le=le,
                                        fiche=await E.lire_fiche(monde.emetteurs, dossier),
                                        documents_demandes=await _documents_demandes(monde, dossier, comptes))
            print(f"  relevé à blanc : {carte.passages} passages, {carte.documents} documents, "
                  f"{len(carte.listes)} entrées de listes (segments publiés), statut {carte.statut_lecture}")
            for sg in carte.signaux:
                print(f"  signal : {sg}")
            raise _Annule
    except _Annule:
        pass
    total = 0.0
    for modele, taille, max_jetons in enr.appels:
        p = _prix(modele)
        jetons = taille / 3.5   # estimation prudente (texte anglais et consigne française)
        cout = (jetons * p["entree"] + max_jetons * 0.5 * p["sortie"]) / 1e6
        total += cout
        print(f"  appel {modele} : {taille} car. ≈ {jetons:,.0f} jetons d'entrée ; "
              f"sortie au plus {max_jetons} ; ≈ {cout:.4f} $ (sortie à moitié de la limite)")
    print(f"  Estimation des lectures vues à blanc ({len(enr.appels)} appels) : ≈ {total:.4f} $ — à vide, le parcours "
          f"s'arrête tôt (aucun métier, aucun élément) : l'inventaire (deux lectures), le classement et le relecteur "
          f"s'y ajoutent ; compter ≈ 3 × ce montant par relevé.")


async def credit() -> None:
    m = _reel(0.01, "crédit")
    modele = CARTE.referentiel()["lecture"]["modele"]
    objet, d = await m.completer(modele=modele, consigne="Répondez en JSON.",
                                 message='Rendez exactement {"ok": true}.', temperature=0.0, max_jetons=20)
    print(f"Crédit DeepInfra : appel accepté par {modele} — réponse {objet} — {d.modeles_usd:.6f} $")


async def passage(conn: Any, dossier: str, plafond: float) -> None:
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    clef = os.environ.get("DEEPINFRA_API_KEY", "")
    lecteur = _Plafonne(R.modele_reel(outils, clef_modele=clef), plafond, "carte")
    # Comme la tâche de fond (app/main.py), le lecteur de la carte en plus — et lui seul est plafonné ici.
    monde = T.monde_en_base(conn, outils=outils, evaluateur=R.evaluateur_reel(outils, clef_modele=clef),
                            lecteur_filtres=R.modele_reel(outils, clef_modele=clef), lecteur_carte=lecteur)
    le = _le()
    print(f"Passage de l'étude sur {dossier} le {le}, plafond de la carte {plafond:.2f} $")
    p = await T.passer(monde, dossier, le=le)
    print(f"Passage : issue {p.issue} — arrêt {p.arret} — {p.detail}")
    print(f"Appels de la carte : {lecteur.appels}, dépense {lecteur.total:.4f} $")
    rangee = await CARTE.carte_en_vigueur(monde.cartes, dossier)
    if rangee is None:
        print("Aucune carte rangée.")
    else:
        imprimer_carte(rangee)


async def reproduire(conn: Any, dossier: str, plafond: float) -> None:
    monde = T.monde_en_base(conn)
    rangee = await CARTE.carte_en_vigueur(monde.cartes, dossier)
    if rangee is None:
        print("Aucune carte en vigueur : rien à comparer (lancer « passage » d'abord).")
        return
    lecteur = _reel(plafond, "second relevé")
    try:
        async with conn.transaction():
            comptes = await _comptes(monde, dossier)
            carte = await CARTE.relever(monde.connaissance, emetteur=dossier, comptes=comptes,
                                        modele=lecteur, le=_le(), fiche=await E.lire_fiche(monde.emetteurs, dossier),
                                        documents_demandes=await _documents_demandes(monde, dossier, comptes))
            raise _Annule
    except _Annule:
        pass
    print(f"Second relevé : statut {carte.statut_lecture} {carte.raison} — {len(carte.lignes())} lignes — "
          f"dépense {lecteur.total:.4f} $ (NON déclarée au chef de dossier : mesure hors dossier)")
    cmp = CARTE.comparer(rangee.carte, carte)
    print(f"Comparaison avec la carte rang {rangee.rang} : identique {cmp.identique}")
    for k in cmp.propres_seulement_a:
        print(f"  ligne seulement dans la carte rangée : {k}")
    for k in cmp.propres_seulement_b:
        print(f"  ligne seulement dans le second relevé : {k}")
    for v in cmp.variations:
        print(f"  variation : {v}")
    imprimer_carte(CARTE.CarteRangee(rang=0, emetteur=dossier, cle="-", le=_le(), empreinte="(second relevé)",
                                     carte=carte))


async def deux(conn: Any, dossier: str, plafond: float, avec_retenus: bool = False) -> None:
    """L'acceptation du lot 4b : deux relevés, sans relecteur, rien rangé ni déclaré ; les deux cartes imprimées
    et comparées (G4 : lignes identiques, le reste listé). `avec_retenus` (lot C ter, T7) : la lecture reçoit ce que
    vous avez retenu à la validation en vigueur, comme la tâche de fond le fait."""
    monde = T.monde_en_base(conn)
    lecteur = _reel(plafond, "deux relevés")
    cartes = []
    retenus = (await CARTE.retenus_de(monde.cartes, dossier, recueil_depot=monde.recueil)) if avec_retenus else None
    if avec_retenus:
        print("Aucune validation en vigueur : rien de retenu." if retenus is None else
              f"Retenus à la validation du {retenus.le} : {len(retenus.debats)} débat(s), {len(retenus.axes)} axe(s) ; "
              f"documents lus de la carte validée : "
              + ("non gardés (carte antérieure) — repli sur le courrier arrivé depuis : "
                 f"{len(retenus.documents_nouveaux)} document(s)" if retenus.documents_lus is None
                 else f"{len(retenus.documents_lus)}"))
        for d in (retenus.debats if retenus else ()):
            print(f"  débat retenu : {d.question} — point d'arrivée : {len(d.arrivee)} geste(s)")
        for a in (retenus.axes if retenus else ()):
            print(f"  axe retenu : [{a.angle}] {a.nom}")
    try:
        async with conn.transaction():
            comptes = await _comptes(monde, dossier)
            fiche = await E.lire_fiche(monde.emetteurs, dossier)
            demandes = await _documents_demandes(monde, dossier, comptes)
            for _ in range(2):
                cartes.append(await CARTE.relever(monde.connaissance, emetteur=dossier, comptes=comptes,
                                                  modele=lecteur, le=_le(), fiche=fiche, documents_demandes=demandes,
                                                  retenus=retenus))
            raise _Annule
    except _Annule:
        pass
    for i, c in enumerate(cartes, 1):
        imprimer_carte(CARTE.CarteRangee(rang=i, emetteur=dossier, cle="-", le=_le(),
                                         empreinte=f"(relevé {i}, non rangé)", carte=c))
    print(f"\nDépense des deux relevés : {lecteur.total:.4f} $ ({lecteur.appels} appels) — NON déclarée au chef de "
          f"dossier : mesure hors dossier")
    if len(cartes) == 2:
        cmp = CARTE.comparer(cartes[0], cartes[1])
        print(f"Comparaison des deux relevés : identique {cmp.identique}")
        for k in cmp.propres_seulement_a:
            print(f"  ligne seulement au relevé 1 : {k}")
        for k in cmp.propres_seulement_b:
            print(f"  ligne seulement au relevé 2 : {k}")
        for v in cmp.variations:
            print(f"  variation : {v}")


async def montrer(conn: Any, dossier: str) -> None:
    rangee = await CARTE.carte_en_vigueur(T.monde_en_base(conn).cartes, dossier)
    print("Aucune carte en vigueur." if rangee is None else "")
    if rangee is not None:
        imprimer_carte(rangee)


async def relire(conn: Any, dossier: str, plafond: float) -> None:
    rangee = await CARTE.carte_en_vigueur(T.monde_en_base(conn).cartes, dossier)
    if rangee is None:
        print("Aucune carte en vigueur.")
        return
    lecteur = _reel(plafond, "relecteur")
    rl = await CARTE.relire(rangee.carte, modele=lecteur)
    print(f"Relecture de la carte rang {rangee.rang} ({rangee.carte.version_referentiel}) : {rl.statut} {rl.raison} — "
          f"{len(rl.remarques)} remarque(s), {len(rl.refus)} refusée(s)")
    for r in rl.remarques:
        print(f"  - {r.nature} {r.ligne or r.nom} : {r.motif}")
    for r in rl.refus:
        print(f"  refus : {r}")
    mes = await CARTE.mesurer_relecteur(rangee.carte, modele=lecteur)
    print(f"Mesure par erreurs injectées : rappel {mes.rappel:.2f} (seuil {mes.seuil}) — impossibles "
          f"{list(mes.impossibles)}")
    for i in mes.injections:
        print(f"  {'trouvée' if i.trouvee else 'MANQUÉE'} : {i.nature} — {i.detail}")
    print(f"Dépense : {lecteur.total:.4f} $ ({lecteur.appels} appels) — NON déclarée au chef de dossier")


async def main(argv: list[str]) -> int:
    options = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in argv if a.startswith("--") and "=" in a}
    args = [a for a in argv if not a.startswith("--")]
    if not args or args[0] not in {"a-blanc", "credit", "passage", "reproduire", "deux", "montrer", "relire"}:
        print(__doc__)
        return 2
    mode = args[0]
    if mode == "credit":
        await credit()
        return 0
    if len(args) < 2:
        print("TICKER manquant")
        return 2
    dossier = args[1]
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        async with get_db_session() as conn:
            if mode == "a-blanc":
                await a_blanc(conn, dossier)
            elif mode == "passage":
                await passage(conn, dossier, float(options.get("--plafond", "0.40")))
            elif mode == "deux":
                await deux(conn, dossier, float(options.get("--plafond", "0.10")),
                           avec_retenus=options.get("--retenus") == "oui")
            elif mode == "relire":
                await relire(conn, dossier, float(options.get("--plafond", "0.02")))
            elif mode == "reproduire":
                await reproduire(conn, dossier, float(options.get("--plafond", "0.20")))
            else:
                await montrer(conn, dossier)
    finally:
        await close_pool()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
