"""Mesure de la recherche ciblée (M8, lot 2 : la lecture du dossier) — à la main, HORS de la tâche de fond.

Rien n'est rangé : toute la lecture se fait dans une transaction ANNULÉE (les pièces que M3 range en citant
disparaissent avec elle) ; la dépense n'est imprimée qu'ici.

    bash tools/mesurer_recherche.sh a-blanc TICKER      gratuit : la chemise (documents montrés, omis), le périmètre,
                                                        les lectures prévues et la taille de leurs messages
    bash tools/mesurer_recherche.sh lire TICKER [--plafond=1.0] [--lignes=N]
                                                        le passage réel sur le périmètre (passe légère comprise) :
                                                        chaque lecture et son coût (le cache se voit à la deuxième),
                                                        chaque fiche, les refus, les non lues, puis la synthèse

Le plafond porte sur ce lancement : il est celui du module (la lecture suivante n'est pas faite si la dépense faite
plus la dernière le dépasse) et celui de l'outil (au-delà, l'appel est refusé).
"""
from __future__ import annotations

import asyncio
import os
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


class _Annule(Exception):
    pass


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


async def main(mode: str, emetteur: str, plafond: float, n_lignes: int | None) -> None:
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        async with get_db_session() as conn:
            try:
                async with conn.transaction():
                    await _passage(conn, mode, emetteur, plafond, n_lignes)
                    raise _Annule
            except _Annule:
                print("\n(transaction annulée : rien n'est rangé)")
    finally:
        await close_pool()


async def _passage(conn: Any, mode: str, emetteur: str, plafond: float, n_lignes: int | None) -> None:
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
    pics = {tuple(f.ligne): f.valeurs[0].central for f in res.fiches
            if f.variable == "ventes_au_pic" and f.sort == M8.TROUVEE and f.valeurs}
    sy = M8.synthese(k, [f for f in res.fiches if (tuple(f.ligne), f.variable) in
                         {(tuple(c.ligne), c.variable) for c in M8.perimetre(k, pics=pics).dans}],
                     graine=f"{emetteur}-{_le()}", pics=pics)
    r = sy.repere
    print(f"\n## Synthèse — repère : {r.statut} ({r.detail})")
    print(f"  moteurs : {[(' × '.join(x for x in t.fiche.ligne if x), t.fiche.variable) for t in sy.moteurs]}")
    print(f"  exceptions : {len(sy.exceptions)} ; entrées seules : {len(sy.entrees_seules)} ; sondage : "
          f"{[(' × '.join(x for x in t.fiche.ligne if x), t.fiche.variable) for t in sy.sondage]}")
    for t in sy.exceptions:
        print(f"    exception · {' × '.join(x for x in t.fiche.ligne if x)} · {t.fiche.variable} : {' | '.join(t.signaux)}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if len(args) != 2 or args[0] not in ("a-blanc", "lire"):
        print(__doc__)
        sys.exit(2)
    asyncio.run(main(args[0], args[1], float(opts.get("plafond", "1.0")),
                     int(opts["lignes"]) if "lignes" in opts else None))
