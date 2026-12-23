"""Mesure de la recherche ciblée (M8, lot 2 : la lecture du dossier) — à la main, HORS de la tâche de fond.

Rien n'est rangé : toute la lecture se fait dans une transaction ANNULÉE (les pièces que M3 range en citant
disparaissent avec elle) ; la dépense n'est imprimée qu'ici.

    bash tools/mesurer_recherche.sh a-blanc TICKER      gratuit : la chemise (documents montrés, omis), le périmètre,
                                                        les lectures prévues et la taille de leurs messages
    bash tools/mesurer_recherche.sh lire TICKER [--plafond=1.0] [--lignes=N]
                                                        le passage réel sur le périmètre (passe légère comprise) :
                                                        chaque lecture et son coût (le cache se voit à la deuxième),
                                                        chaque fiche, les refus, les non lues, puis la synthèse
    bash tools/mesurer_recherche.sh dehors TICKER [--plafond=1.0] [--lignes=N] [--evaluer]
                                                        lot 3 : la lecture du dossier, puis les recherches au dehors
                                                        (collecte réelle par M2, moteur payant), la lecture de M3, la
                                                        lecture du dehors ; --evaluer : les sources inconnues
                                                        rencontrées passent d'abord à l'évaluateur (payant)
    bash tools/mesurer_recherche.sh approcher TICKER [--plafond=1.0] [--lignes=N] [--dehors] [--evaluer] [--deux]
                                                        lot 4b-1 : la lecture du dossier (et du dehors avec --dehors),
                                                        puis les suites des introuvables (étape 0) et une proposition
                                                        par ligne qui se décompose : modélisations vérifiées
                                                        (ingrédients « à chercher »), refus nommés. Sans --dehors, les « pas au
                                                        dossier » tiennent lieu d'introuvables (le lot 3 n'a rien
                                                        trouvé au dehors sur NVDA et RVMD : mesure moins chère) ;
                                                        --deux (lot 4b-3) : la proposition jouée deux fois sur les
                                                        mêmes fiches, puis leur concordance (forme = unités) ;
                                                        --sans-lecture : aucune lecture du dossier, toute hypothèse
                                                        tenue pour introuvable (comme « suites ») ; --a-sec (avec
                                                        --sans-lecture) : modèle factice, la question imprimée, 0 $
    bash tools/mesurer_recherche.sh grandeurs TICKER [--plafond=1.5] [--evaluer] [--a-sec]
                                                        lot 4b-4 : toute hypothèse tenue pour introuvable, une
                                                        proposition (décompositions gardées), puis les courses des
                                                        grandeurs (--a-sec : imprimées, rien collecté) ; la durée lue
                                                        au dossier, la collecte réelle (M2), M3, la lecture des
                                                        grandeurs, le produit et le contrôle des ordres de grandeur ;
                                                        bilan « ce qui se publie » (trouvées / cherchées)
    bash tools/mesurer_recherche.sh suites TICKER     lot 4b-2, gratuit : toute hypothèse du périmètre tenue pour
                                                        introuvable ; par ligne, son stade et sa méthode (fixée par le
                                                        code), puis la suite de chaque hypothèse à la carte de
                                                        publiabilité (ce qui partirait chez le modèle : « décomposer »)

Le plafond porte sur ce lancement : il est celui du module (la lecture suivante n'est pas faite si la dépense faite
plus la dernière le dépasse) et celui de l'outil (au-delà, l'appel est refusé).
"""
from __future__ import annotations

import asyncio
import os
import pickle
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.database import close_pool, get_db_session, init_pool  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.classeur import contrat as CLASSEUR  # noqa: E402
from app.modules.classeur import serialisation as KS  # noqa: E402
from app.modules.connaissance import contrat as M3  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recherche import contrat as M8  # noqa: E402
from app.modules.recherche import dossier as M8D  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402
from app.modules.recueil.adaptateurs.deepinfra import ModeleEnEchec  # noqa: E402


_CACHE = Path("/cache")   # les évaluations de sources déjà payées (mesurer_recherche.sh monte ce dossier de l'hôte)


class _Annule(Exception):
    pass


class _ASec:
    """Lot 4b-3 : le modèle factice de --a-sec — imprime la question de la première ligne, ne répond rien, 0 $."""
    total = 0.0

    def __init__(self) -> None:
        self.vu = False

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> Any:
        if not self.vu:
            self.vu = True
            print("\n## Question de la première ligne (à sec)\n" + message.split("LIGNE À APPROCHER\n", 1)[1])
        return {"hypotheses": []}, Depense(modeles_usd=0.0)


def _le() -> str:
    return datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()


class _Plafonne:
    def __init__(self, modele: Any, plafond: float) -> None:
        self._m, self.plafond, self.total, self.appels = modele, plafond, 0.0, 0

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]:
        if self.total >= self.plafond:
            raise ModeleEnEchec(f"plafond de l'outil atteint ({self.total:.4f} $ ≥ {self.plafond:.2f} $)")
        self.appels += 1
        t0 = datetime.now()
        try:
            objet, d = await self._m.completer(modele=modele, consigne=consigne, message=message,
                                               temperature=temperature, max_jetons=max_jetons)
        except ModeleEnEchec as exc:
            self.total += exc.depense.modeles_usd
            print(f"  [lecture #{self.appels}] ÉCHEC : {exc} — {exc.depense.modeles_usd:.5f} $", flush=True)
            raise
        self.total += d.modeles_usd
        print(f"  [lecture #{self.appels}] {len(message)} car. — {d.modeles_usd:.5f} $ (cumul {self.total:.4f} $) — "
              f"{(datetime.now() - t0).seconds} s", flush=True)
        return objet, d


def _md(x: float | None) -> str:
    if x is None:
        return "—"
    a = abs(x)
    return f"{x / 1e9:,.3f} Md" if a >= 1e9 else f"{x / 1e6:,.2f} M" if a >= 1e6 else f"{x:,.4g}"


def _imprimer_fiche(f: M8.Fiche) -> None:
    tete = f"- {' × '.join(x for x in f.ligne if x)} · {f.variable} · {f.sort}"
    print(tete)
    for v in f.valeurs:
        print(f"    {v.colonne or 'sans période'} : {_md(v.bas)} / {_md(v.central)} / {_md(v.haut)}")
    if f.motif:
        print(f"    méthode : {f.motif}")
    for p in f.pieces:
        print(f"    pièce [{p.rang}{' ' + p.cabinet if p.cabinet else ''} {p.date}{' · ' + p.periode if p.periode else ''}] "
              f"« {p.extrait[:240]} »")
    for rf in f.recherches:
        print(f"    cherché ({rf.lieu}) : {rf.requete[:200]} → {rf.rendu[:200]}")


async def _classeur(conn: Any, emetteur: str) -> tuple[CLASSEUR.Classeur, int] | None:
    lignes = await CLASSEUR.depot_base(conn).classeurs(emetteur)
    if not lignes:
        return None
    dernier = max(lignes, key=lambda l: l["rang"])
    contenu = await CLASSEUR.depot_base(conn).classeur(emetteur, dernier["rang"])
    return KS.depuis_dict(CLASSEUR.Classeur, contenu["classeur"]), dernier["rang"]


async def main(mode: str, emetteur: str, plafond: float, n_lignes: int | None, evaluer: bool = False,
               dehors_aussi: bool = False, deux: bool = False, sans_lecture: bool = False,
               a_sec: bool = False) -> None:
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    await _passage(conn, mode, emetteur, plafond, n_lignes, evaluer, dehors_aussi, deux,
                                   sans_lecture, a_sec)
                    raise _Annule
            except _Annule:
                print("\n(transaction annulée : rien n'est rangé)")
    finally:
        await close_pool()


async def _passage(conn: Any, mode: str, emetteur: str, plafond: float, n_lignes: int | None,
                   evaluer: bool = False, dehors_aussi: bool = False, deux: bool = False,
                   sans_lecture: bool = False, a_sec: bool = False) -> None:
    lu = await _classeur(conn, emetteur)
    if lu is None:
        print(f"{emetteur} : aucun classeur rangé")
        return
    k, rang = lu
    per = M8.perimetre(k)
    commandes = list(per.dans) + list(per.passe_legere)
    if n_lignes:
        garder = [g for g, _ in M8D.groupes(commandes)][:n_lignes]
        commandes = [c for g, cs in M8D.groupes(commandes) if g in garder for c in cs]
    depot = M3.depot_base(conn)
    try:
        fiche = await E.lire_fiche(E.depot_base(conn), emetteur)
    except E.FicheAbsente:
        fiche = None
        print("⚠️  aucune fiche de l'émetteur : la source des documents n'est pas vérifiée")
    ch = await M8.chemise(depot, emetteur=emetteur, fiche_emetteur=fiche)
    print(f"# {emetteur} — classeur rang {rang} ; périmètre {len(per.dans)} hypothèses + {len(per.passe_legere)} en "
          f"passe légère (couverture {100 * per.couverture:.1f} %) ; lu ici : {len(commandes)}")
    print(f"\n## Chemise : {len(ch.documents)} documents, {len(ch.texte):,} caractères (≈ {len(ch.texte) // 4:,} jetons)")
    for x in ch.documents:
        print(f"  {x.id} {x.genre} {x.publie_le} — {x.lignes} lignes, {x.caracteres:,} car. — {x.adresse}")
    for e, a, m in ch.omis:
        print(f"  OMIS {a or e} — {m}")
    groupes = M8D.groupes(commandes)
    print(f"\n## Lectures prévues : {len(groupes)}")
    for g, cs in groupes:
        print(f"  {g} : {', '.join(c.variable for c in cs)}")
    if mode == "a-blanc":
        return
    if mode == "suites":
        _suites(k, commandes)
        return
    if mode == "grandeurs":
        fiches = [M8.Fiche(ligne=c.ligne, variable=c.variable, sort=M8.INTROUVABLE) for c in commandes]
        modele = _Plafonne(R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]),
                           plafond)
        ap = await _approcher(k, fiches, ch, modele, plafond)
        await _grandeurs(conn, k, ap, ch, fiche, emetteur, modele, plafond, evaluer, a_sec)
        return
    if mode == "approcher" and sans_lecture:
        # Lot 4b-3 : toute hypothèse du périmètre tenue pour introuvable (comme « suites »), aucune lecture du
        # dossier ; --a-sec : un modèle factice qui imprime la question de la première ligne et ne coûte rien.
        fiches = [M8.Fiche(ligne=c.ligne, variable=c.variable, sort=M8.INTROUVABLE) for c in commandes]
        modele = _ASec() if a_sec else _Plafonne(R.modele_reel(R.outils_reels(clef_moteur=""),
                                                               clef_modele=os.environ["DEEPINFRA_API_KEY"]), plafond)
        a1 = await _approcher(k, fiches, ch, modele, plafond)
        if deux and not a_sec:
            print("\n# Second passage de la proposition (mêmes fiches)")
            a2 = await _approcher(k, fiches, ch, modele, plafond - modele.total)
            _concordance(a1, a2, sum(len(x.modelisables) for x in M8.a_approcher(k, fiches)))
        return
    modele = _Plafonne(R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]),
                       plafond)
    print("\n## Lecture")
    res = await M8.lire_le_dossier(depot, k, commandes, modele=modele, le=_le(), auteur="m8-lot2-mesure",
                                   chemise_=ch, plafond_usd=plafond)
    print(f"\n## Fiches ({len(res.fiches)})")
    for f in res.fiches:
        _imprimer_fiche(f)
        sig = M8.verifier(f, k)
        if sig:
            print(f"    SIGNAUX DU CODE : {' | '.join(sig)}")
    print(f"\n## Refus ({len(res.refus)})")
    for x in res.refus:
        print(f"  - {x}")
    print(f"\n## Non lues ({len(res.non_lues)})")
    for c, m in res.non_lues:
        print(f"  - {' × '.join(x for x in c.ligne if x)} · {c.variable} : {m}")
    trouvees = sum(f.sort == M8.TROUVEE for f in res.fiches)
    print(f"\n## Bilan : {trouvees} trouvées au dossier, {sum(f.sort == M8.INTROUVABLE for f in res.fiches)} pas au "
          f"dossier, {len(res.refus)} refus, {len(res.non_lues)} non lues, sur {len(commandes)} hypothèses ; "
          f"{len(res.appels)} lectures, {res.depense_usd:.4f} $")
    fiches = res.fiches
    if mode == "dehors" or (mode == "approcher" and dehors_aussi):
        fiches = await _dehors(conn, k, res, fiche, emetteur, modele, plafond - res.depense_usd, evaluer)
    if mode == "approcher":
        a1 = await _approcher(k, fiches, ch, modele, plafond - modele.total)
        if deux:
            print("\n# Second passage de la proposition (mêmes fiches)")
            a2 = await _approcher(k, fiches, ch, modele, plafond - modele.total)
            _concordance(a1, a2, sum(len(x.modelisables) for x in M8.a_approcher(k, fiches)))
        return
    pics = {tuple(f.ligne): f.valeurs[0].central for f in fiches
            if f.variable == "ventes_au_pic" and f.sort == M8.TROUVEE and f.valeurs}
    sy = M8.synthese(k, [f for f in fiches if (tuple(f.ligne), f.variable) in
                         {(tuple(c.ligne), c.variable) for c in M8.perimetre(k, pics=pics).dans}],
                     graine=f"{emetteur}-{_le()}", pics=pics)
    r = sy.repere
    print(f"\n## Synthèse — repère : {r.statut} ({r.detail})")
    print(f"  moteurs : {[(' × '.join(x for x in t.fiche.ligne if x), t.fiche.variable) for t in sy.moteurs]}")
    print(f"  exceptions : {len(sy.exceptions)} ; entrées seules : {len(sy.entrees_seules)} ; sondage : "
          f"{[(' × '.join(x for x in t.fiche.ligne if x), t.fiche.variable) for t in sy.sondage]}")
    for t in sy.exceptions:
        print(f"    exception · {' × '.join(x for x in t.fiche.ligne if x)} · {t.fiche.variable} : {' | '.join(t.signaux)}")


async def _dehors(conn: Any, k: CLASSEUR.Classeur, res: M8.LectureDuDossier, fiche: Any, emetteur: str,
                  modele: Any, plafond: float, evaluer: bool) -> tuple[M8.Fiche, ...]:
    le = _le()
    demandes = M8.demandes_au_dehors(k, res, le=le)
    print(f"\n## Recherches au dehors ({len(demandes)})")
    for d in demandes:
        print(f"  {d.genre} « {d.sujet} » depuis {d.depuis} — {d.origine}"
              f"{' — ' + d.ecartee if d.ecartee else ''} — pour {[(' × '.join(x for x in l if x), v) for l, v in d.hypotheses]}")
    rdepot, edepot, kdepot = R.depot_base(conn), E.depot_base(conn), M3.depot_base(conn)
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    collecte = 0.0
    print("\n## Collecte (M2, moteur réel)")
    for d in demandes:
        rep = await R.collecter(d.demande(emetteur), depot=rdepot, emetteurs_depot=edepot, outils=outils, le=le)
        collecte += rep.depense.web_usd + rep.depense.modeles_usd
        if rep.documents:
            print(f"  « {d.sujet} » : {len(rep.documents)} documents ({rep.depense.web_usd:.4f} $)")
            for x in rep.documents:
                print(f"     - {x.provenance.adresse} · publié {x.provenance.publie_le or '?'} · "
                      f"{'admise' if x.qualification.admise else 'NON ADMISE : ' + x.qualification.motif[:80]}")
        else:
            i = rep.indisponibilite
            print(f"  « {d.sujet} » : rien — {i.raison if i else '?'} {(i.detail[:200] if i else '')}")
    if evaluer:
        reel = R.evaluateur_reel(outils, clef_modele=os.environ["DEEPINFRA_API_KEY"])
        paye = [0.0]

        async def ev(source: str, adresses: list[str]) -> Any:
            try:
                evaluation, dep = await reel(source, adresses)
            except Exception as exc:
                d = getattr(exc, "depense", None)
                paye[0] += (d.modeles_usd + d.web_usd) if d is not None else 0.0
                raise
            paye[0] += dep.modeles_usd + dep.web_usd
            return evaluation, dep
        jugees = await R.evaluer_les_sources_rencontrees(depot=rdepot, emetteurs_depot=edepot, evaluateur=ev, le=le,
                                                         emetteur=emetteur)
        collecte += paye[0]
        print(f"\n## Évaluation des sources rencontrées ({len(jugees)}) — {paye[0]:.4f} $")
        for j in jugees:
            print(f"  {j}"[:300])
        fiche = await E.lire_fiche(edepot, emetteur)
    lus = await M3.lire_documents(kdepot, recueil_depot=rdepot, emetteur=emetteur, le=le)
    print(f"\n## Lecture par M3 : {len(lus)} documents lus")
    recueil = await R.lire_recueil(rdepot, emetteur)
    print(f"\n## Lecture du dehors (plafond restant {plafond:.4f} $)")
    lu = await M8.lire_le_dehors(kdepot, k, res, demandes, recueil, modele=modele, le=le, auteur="m8-lot3-mesure",
                                 raison_sociale=getattr(fiche, "raison_sociale", emetteur), fiche_emetteur=fiche,
                                 plafond_usd=max(plafond, 0.0))
    print(f"  chemise : {len(lu.chemise.documents)} documents, {len(lu.chemise.texte):,} car.")
    for x in lu.chemise.documents:
        print(f"    {x.id} {x.genre} {x.publie_le} — {x.caracteres:,} car. — {x.adresse}")
    for e, a, m in lu.chemise.omis:
        print(f"    OMIS {a or e} — {m}")
    print(f"\n## Fiches du dehors ({len(lu.fiches)})")
    for f in lu.fiches:
        _imprimer_fiche(f)
        sig = M8.verifier(f, k)
        if sig:
            print(f"    SIGNAUX DU CODE : {' | '.join(sig)}")
    print(f"\n## Refus du dehors ({len(lu.refus)})")
    for x in lu.refus:
        print(f"  - {x}")
    for c, m in lu.non_lues:
        print(f"  - non lue : {' × '.join(x for x in c.ligne if x)} · {c.variable} : {m}")
    t = sum(f.sort == M8.TROUVEE for f in lu.fiches)
    print(f"\n## Bilan du dehors : {t} trouvées / {len(lu.fiches)} fiches ; {len(lu.refus)} refus ; collecte "
          f"{collecte:.4f} $ ; lectures {lu.depense_usd:.4f} $ ({len(lu.appels)})")
    return M8.fiches_du_passage(res, lu)


async def _grandeurs(conn: Any, k: CLASSEUR.Classeur, ap: Any, ch: M8.Chemise, fiche: Any, emetteur: str,
                     modele: Any, plafond: float, evaluer: bool, a_sec: bool) -> None:
    """Lot 4b-4 : les courses des grandeurs, la collecte réelle, la lecture des grandeurs, le contrôle."""
    le = _le()
    raison = getattr(fiche, "raison_sociale", emetteur)
    if not a_sec:
        dos = await M8.lire_les_grandeurs_au_dossier(M3.depot_base(conn), k, ap, ch, modele=modele, le=le,
                                                     auteur="m8-4b4-mesure", raison_sociale=raison,
                                                     plafond_usd=max(plafond - modele.total, 0.0))
        ap = dos.approche
        n = sum(i.sort == M8.TROUVEE for f in ap.fiches if f.modelisation for i in f.modelisation.ingredients)
        print(f"\n## Au dossier : {n} grandeurs trouvées ; {len(dos.refus)} refus ; {dos.depense_usd:.4f} $")
        for x in dos.refus:
            print(f"  - {x[:400]}")
        for kk, m in dos.non_lues:
            print(f"  - non lue : {kk} : {m}")
    courses = M8.courses_des_grandeurs(k, ap.fiches, le=le)
    print(f"\n## Courses des grandeurs ({len(courses)})")
    for c in courses:
        print(f"  « {c.sujet} » ({len(c.sujet.split())} mots) — {c.origine}{' — ÉCARTÉE : ' + c.ecartee if c.ecartee else ''}"
              f" — {len(c.grandeurs)} grandeur(s)")
    if a_sec:
        return
    rdepot, edepot, kdepot = R.depot_base(conn), E.depot_base(conn), M3.depot_base(conn)
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    collecte = 0.0
    print("\n## Collecte (M2, moteur réel)")
    for c in courses:
        if c.ecartee:
            continue
        rep = await R.collecter(c.demande(emetteur), depot=rdepot, emetteurs_depot=edepot, outils=outils, le=le)
        collecte += rep.depense.web_usd + rep.depense.modeles_usd
        if rep.documents:
            print(f"  « {c.sujet} » : {len(rep.documents)} documents ({rep.depense.web_usd:.4f} $)")
            for x in rep.documents:
                print(f"     - {x.provenance.adresse} · publié {x.provenance.publie_le or '?'} · "
                      f"{'admise' if x.qualification.admise else 'NON ADMISE : ' + x.qualification.motif[:80]}")
        else:
            i = rep.indisponibilite
            print(f"  « {c.sujet} » : rien — {i.raison if i else '?'} {(i.detail[:200] if i else '')}")
    if evaluer:
        reel = R.evaluateur_reel(outils, clef_modele=os.environ["DEEPINFRA_API_KEY"])
        paye = [0.0]

        async def ev(source: str, adresses: list[str]) -> Any:
            garde = _CACHE / f"{E.grille_d_evaluation()['version']}_{source}.pickle"
            if garde.exists():      # déjà payée par une mesure précédente (la transaction annulée l'oublie)
                return pickle.loads(garde.read_bytes()), Depense()
            try:
                evaluation, dep = await reel(source, adresses)
            except Exception as exc:
                d = getattr(exc, "depense", None)
                paye[0] += (d.modeles_usd + d.web_usd) if d is not None else 0.0
                raise
            paye[0] += dep.modeles_usd + dep.web_usd
            if _CACHE.is_dir():
                garde.write_bytes(pickle.dumps(evaluation))
            return evaluation, dep
        jugees = await R.evaluer_les_sources_rencontrees(depot=rdepot, emetteurs_depot=edepot, evaluateur=ev, le=le,
                                                         emetteur=emetteur)
        collecte += paye[0]
        print(f"\n## Évaluation des sources rencontrées ({len(jugees)}) — {paye[0]:.4f} $")
        for j in jugees:
            print(f"  {j['source']} : {j.get('issue', '?')} — {str(j.get('motif', ''))[:170]}")
    fiche = await E.lire_fiche(edepot, emetteur)
    lus = await M3.lire_documents(kdepot, recueil_depot=rdepot, emetteur=emetteur, le=le)
    print(f"\n## Lecture par M3 : {len(lus)} documents lus")
    recueil = await R.lire_recueil(rdepot, emetteur)
    reste = max(plafond - modele.total, 0.0)
    print(f"\n## Lecture des grandeurs (plafond restant {reste:.4f} $)")
    lu = await M8.lire_les_grandeurs(kdepot, k, ap, recueil, courses, modele=modele, le=le, auteur="m8-4b4-mesure",
                                     raison_sociale=raison,
                                     fiche_emetteur=fiche, plafond_usd=reste)
    for l, v, c in lu.chemises:
        print(f"  {' × '.join(y for y in l if y)} · {v} : {len(c.documents)} documents, {len(c.texte):,} car.")
        for x in c.documents:
            print(f"    {x.id} {x.publie_le} — {x.caracteres:,} car. — {x.adresse}")
        for e, a, m in c.omis:
            print(f"    OMIS {a or e} — {m}")
    print(f"\n## Grandeurs ({len(lu.grandeurs)})")
    compte: dict[str, int] = {}
    for g in lu.grandeurs:
        compte[g.sort] = compte.get(g.sort, 0) + 1
        print(f"- {' × '.join(y for y in g.ligne if y)} · {g.variable} › {'(CODE) ' if g.complete_par_le_code else ''}"
              f"{g.nom} [{g.unite}] : {g.sort} — {g.documents} doc. montrés — « {g.sujet} »")
        for v in g.valeurs:
            print(f"    {v.colonne or 'sans période'} : {_md(v.bas)} / {_md(v.central)} / {_md(v.haut)}")
        if g.methode:
            print(f"    méthode : {g.methode}")
        for p in g.pieces:
            print(f"    pièce [{p.rang}{' ' + p.cabinet if p.cabinet else ''} {p.date}] « {p.extrait[:220]} »")
        for rf in g.recherches:
            print(f"    cherché ({rf.lieu}) : {rf.requete[:160]} → {rf.rendu[:300]}")
    print(f"\n## Hypothèses recalculées ({len(lu.fiches)})")
    for f in lu.fiches:
        if f.modelisation is not None:
            _imprimer_fiche(f)
    print(f"\n## Contrôles des ordres de grandeur ({len(lu.controles)})")
    for c in lu.controles:
        print(f"  - {' × '.join(y for y in c.ligne if y)} · {c.variable} · {c.colonne or 'sans période'} : "
              f"{'REFUS ' + ' | '.join(c.refus) if c.refus else 'tient'}"
              f"{' ; signaux : ' + ' | '.join(c.signaux) if c.signaux else ''} ; rapports "
              + ", ".join(f"{n} × {x:.3g}" for n, x in c.rapports))
    print(f"\n## Refus ({len(lu.refus)})")
    for x in lu.refus:
        print(f"  - {x[:400]}")
    for kk, m in lu.non_lues:
        print(f"  - non lue : {kk} : {m}")
    cherchees = len(lu.grandeurs)
    trouvees = compte.get(M8.TROUVEE, 0)
    estimees = sum(f.sort == M8.ESTIMEE for f in lu.fiches if f.modelisation is not None)
    print(f"\n## Bilan des grandeurs : {trouvees}/{cherchees} trouvées ({100 * trouvees / max(cherchees, 1):.0f} %) "
          f"{compte} ; hypothèses estimées {estimees}/{sum(f.modelisation is not None for f in lu.fiches)} ; "
          f"collecte {collecte:.4f} $ ; lectures {lu.depense_usd:.4f} $ ({len(lu.appels)}) ; modèle cumulé "
          f"{modele.total:.4f} $")


def _suites(k: CLASSEUR.Classeur, commandes: Any) -> None:
    """Gratuit : toute hypothèse du périmètre tenue pour introuvable ; la trajectoire de chaque ligne (stade, méthode
    fixée par le code) et la suite de chaque hypothèse (étape 0)."""
    fiches = [M8.Fiche(ligne=c.ligne, variable=c.variable, sort=M8.INTROUVABLE) for c in commandes]
    su = {(tuple(x.ligne), x.variable): x for x in M8.suites(k, fiches)}
    dec = {(tuple(a.ligne), c.variable) for a in M8.a_approcher(k, fiches) for c in a.modelisables}
    print("\n## Trajectoires et suites (toute hypothèse tenue pour introuvable)")
    compte: dict[str, int] = {}
    vues: list[tuple[str, str]] = []
    for c in commandes:
        if tuple(c.ligne) not in vues:
            vues.append(tuple(c.ligne))
            lg = k.ligne(tuple(c.ligne))
            m = lg.methode if lg is not None else None
            print(f"- {' × '.join(x for x in c.ligne if x)} — {lg.genre if lg else '?'} · {lg.statut if lg else '?'} · "
                  f"{m.id if m else '?'} ({m.origine if m else ''}) : {m.formule if m else ''}")
            for x in M8D.deja_publie(k, tuple(c.ligne), 3):
                print(f"    historique transmis : {x}")
        cle = (tuple(c.ligne), c.variable)
        sort = su[cle].sort if cle in su else ("decomposer" if cle in dec else "?")
        compte[sort] = compte.get(sort, 0) + 1
        print(f"    {c.variable} : {sort}" + (f" — {su[cle].motif}" if cle in su else ""))
    print(f"\n## Bilan des suites : {compte} sur {len(commandes)} hypothèses")


async def _approcher(k: CLASSEUR.Classeur, fiches: Any, ch: M8.Chemise, modele: Any, plafond: float) -> None:
    lignes = M8.a_approcher(k, fiches)
    su = M8.suites(k, fiches)
    print(f"\n## Suites sans le modèle ({len(su)})")
    for x in su:
        print(f"  - {' × '.join(y for y in x.ligne if y)} · {x.variable} : {x.sort} — {x.motif}")
    print(f"\n## Lignes à décomposer ({len(lignes)}, plafond restant {plafond:.4f} $)")
    for a in lignes:
        print(f"  {' × '.join(x for x in a.ligne if x)} : {[c.variable for c in a.modelisables]}")
    ap = await M8.approcher(k, fiches, modele=modele, chemise_=ch, plafond_usd=max(plafond, 0.0))
    print(f"\n## Modélisations gardées ({len(ap.fiches)})")
    for f in ap.fiches:
        m = f.modelisation
        print(f"- {' × '.join(y for y in f.ligne if y)} · {f.variable} = "
              + " × ".join(f"{i.nom} [{i.unite}]" for i in m.ingredients))
        print(f"    motif : {m.motif}")
        for i in m.ingredients:
            print(f"    · {'(AJOUTÉE PAR LE CODE) ' if i.complete_par_le_code else ''}{i.nom} [= {i.correspond_a}] — {i.perimetre[:140]} — {i.publieur} ({i.genre_du_publieur}) — cherché par "
                  f"« {i.au_dehors} » ({len(i.au_dehors.split())} mots)")
        sig = M8.verifier(f, k)
        if sig:
            print(f"    SIGNAUX DU CODE : {' | '.join(sig)}")
    print(f"\n## Sans voie ({len(ap.sans_voie)})")
    for l, v, m in ap.sans_voie:
        print(f"  - {' × '.join(y for y in l if y)} · {v} : {m[:240]}")
    print(f"\n## Refus ({len(ap.refus)})")
    for x in ap.refus:
        print(f"  - {x[:400]}")
    for l, m in ap.non_lues:
        print(f"  - non proposée : {' × '.join(y for y in l if y)} : {m}")
    print(f"\n## Bilan de la proposition : {len(ap.fiches)} modélisations gardées, {len(ap.suites)} suites sans le "
          f"modèle, {len(ap.refus)} refus, {len(ap.sans_voie)} sans voie ; {len(ap.appels)} appels, "
          f"{ap.depense_usd:.4f} $")
    return ap


def _concordance(a1: Any, a2: Any, demandees: int) -> None:
    cs = M8.concordance(a1, a2)
    print(f"\n## Concordance des deux passages ({len(cs)} hypothèses)")
    for x in cs:
        print(f"  - {' × '.join(y for y in x.ligne if y)} · {x.variable} : {x.issue}")
        if x.forme_1 or x.forme_2:
            print(f"      1 : {' × '.join(x.noms_1) or '—'}  [{', '.join(x.forme_1)}]")
            print(f"      2 : {' × '.join(x.noms_2) or '—'}  [{', '.join(x.forme_2)}]")
    compte: dict[str, int] = {}
    for x in cs:
        compte[x.issue] = compte.get(x.issue, 0) + 1
    gardees = sum(v for k, v in compte.items() if k != M8.SANS_VOIE_DEUX_FOIS)
    aux_deux = sum(compte.get(k, 0) for k in M8.GARDEE_AUX_DEUX)
    print(f"\n## Bilan de la concordance : {compte} ; même forme {compte.get(M8.MEME_FORME, 0)}/{gardees} "
          f"hypothèses gardées au moins une fois")
    # Lot 4b-3bis (Q1) : l'acceptation — gardée aux deux passages, quelle que soit la forme, sur les hypothèses demandées.
    print(f"## Stabilité : gardée aux deux passages {aux_deux}/{demandees} hypothèses à décomposer")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if len(args) != 2 or args[0] not in ("a-blanc", "lire", "dehors", "approcher", "suites", "grandeurs"):
        print(__doc__)
        sys.exit(2)
    asyncio.run(main(args[0], args[1], float(opts.get("plafond", "1.0")),
                     int(opts["lignes"]) if "lignes" in opts else None, "--evaluer" in sys.argv[1:],
                     "--dehors" in sys.argv[1:], "--deux" in sys.argv[1:], "--sans-lecture" in sys.argv[1:],
                     "--a-sec" in sys.argv[1:]))
