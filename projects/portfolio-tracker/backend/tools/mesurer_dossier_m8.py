"""Mesure gratuite de M8 lot 1 : pour les hypothèses les plus lourdes du périmètre d'un passage, ce que le dossier (M3)
contient DÉJÀ, cherché par mots (recherche de M3, sans modèle, reproductible). Lecture seule : rien n'est écrit.

Le but : savoir, avant toute lecture payante (lot 2), combien de cases ont une piste dans le dossier — c'est la base de
la ligne d'acceptation I7 (« pièce déjà au dossier ? »). Une piste n'est pas une valeur : c'est une ligne de document
qui contient les mots ; la lecture dira si elle répond.

  bash tools/mesurer_dossier_m8.sh NVDA [N]      (N : nombre d'hypothèses, défaut 10)
"""
from __future__ import annotations

import asyncio
import sys

sys.path.insert(0, "/app")
from app.db.database import close_pool, get_db_session, init_pool  # noqa: E402
from app.modules.classeur import contrat as CLASSEUR  # noqa: E402
from app.modules.classeur import serialisation as KS  # noqa: E402
from app.modules.connaissance import contrat as M3  # noqa: E402
from app.modules.recherche import contrat as M8  # noqa: E402

# Les mots qui disent une grandeur dans un document (anglais : les dépôts et présentations du dossier). Outil de
# mesure, pas une règle du module : la lecture du lot 2 ne dépendra pas de cette liste.
MOTS_VARIABLE = {
    "taille_du_marche": ["market opportunity", "addressable market", "TAM"],
    "croissance_du_marche": ["market grow", "CAGR"],
    "part_de_marche": ["market share"],
    "croissance_de_long_terme": ["long-term growth", "long term"],
    "chiffre_affaires_de_la_ligne": ["revenue"],
    "ventes_au_pic": ["peak sales", "peak"],
    "prevision_de_la_direction": ["outlook", "expected to be"],
    "consensus_des_analystes": ["consensus", "analysts"],
    "dilution_nette": ["dilution", "repurchase"],
    "depense_de_developpement": ["research and development"],
    "taux_d_impot": ["effective tax rate"],
}
MOTS_COUT = {
    "cout_des_ventes": ["gross margin"],
    "recherche_developpement": ["research and development"],
    "frais_commerciaux_administratifs": ["general and administrative"],
    "investissements_corporels": ["capital expenditures", "purchases of property"],
    "amortissements": ["depreciation"],
    "remuneration_en_actions": ["stock-based compensation"],
    "impot": ["effective tax rate"],
    "besoin_en_fonds_de_roulement": ["working capital"],
    "actions": ["dilution", "repurchase"],
    "reperes": ["outlook"],
}


def requetes(cle: tuple[str, str], variable: str) -> list[str]:
    if cle[0].startswith("#"):
        base = MOTS_COUT.get(cle[1], []) if variable in ("part_du_chiffre_affaires", "montant_annuel",
                                                         "croissance_de_long_terme", "taux_d_impot") else []
        return base + MOTS_VARIABLE.get(variable, [])
    nom = cle[1] if cle[1] and not cle[1].startswith("#") else cle[0]
    tete = nom.split()[0]
    return [f"{tete} {m}" for m in MOTS_VARIABLE.get(variable, [])] + [nom]


async def main(emetteur: str, n: int) -> None:
    await init_pool(__import__("os").environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    try:
        async with get_db_session() as conn:
            lignes = await CLASSEUR.depot_base(conn).classeurs(emetteur)
            if not lignes:
                print(f"{emetteur} : aucun classeur rangé")
                return
            dernier = max(lignes, key=lambda l: l["rang"])
            contenu = await CLASSEUR.depot_base(conn).classeur(emetteur, dernier["rang"])
            k = KS.depuis_dict(CLASSEUR.Classeur, contenu["classeur"])
            per = M8.perimetre(k)
            print(f"# {emetteur} — classeur rang {dernier['rang']} ; périmètre {len(per.dans)} hypothèses, "
                  f"couverture {100 * per.couverture:.1f} % ; les {n} premières")
            depot = M3.depot_base(conn)
            sur_grandeur = sur_nom = 0
            for c in per.dans[:n]:
                cle = (c.ligne[0], c.ligne[1])
                qs = requetes(cle, c.variable)
                nom_seul = qs[-1] if not cle[0].startswith("#") else None
                meilleur: tuple[str, list] = ("", [])
                for q in [q for q in qs if q != nom_seul]:
                    trouves = await M3.chercher(depot, emetteur=emetteur, mots=q)
                    if len(trouves) > len(meilleur[1]):
                        meilleur = (q, trouves)
                q, trouves = meilleur
                poids = "—" if c.poids is None else f"{100 * c.poids:.1f} %"
                tete = f"\n- {' × '.join(x for x in cle if x)} · {c.variable} · poids {poids}"
                if trouves:
                    sur_grandeur += 1
                    print(f"{tete} · GRANDEUR : {len(trouves)} ligne(s) pour « {q} »")
                    for p in trouves[:2]:
                        print(f"    [{p.genre} {p.publie_le} l.{p.ligne}] {p.texte[:220]}")
                else:
                    seul = await M3.chercher(depot, emetteur=emetteur, mots=nom_seul) if nom_seul else []
                    sur_nom += bool(seul)
                    print(f"{tete} · rien sur la grandeur ({', '.join(x for x in qs if x != nom_seul)})"
                          + (f" ; le nom seul « {nom_seul} » : {len(seul)} ligne(s)" if nom_seul else ""))
            m = min(n, len(per.dans))
            print(f"\n{emetteur} : {sur_grandeur}/{m} hypothèses ont une ligne qui nomme la grandeur (piste à lire, pas une "
                  f"valeur) ; {sur_nom}/{m} seulement le nom de la ligne ; {m - sur_grandeur - sur_nom}/{m} rien")
    finally:
        await close_pool()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10))
