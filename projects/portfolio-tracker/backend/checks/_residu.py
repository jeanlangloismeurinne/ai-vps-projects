"""Le résidu d'un contrôle en base, compté sur l'UNIVERS DU TEST — détenteur unique (constat du 2026-12-12).

Les contrôles `*_persist` jouent dans des transactions annulées et vérifient « aucun résidu » en comptant les lignes
avant et après. Tant que la production n'écrivait pas, compter la table entière suffisait. Depuis que la tâche de
fond fait avancer de vrais dossiers (NVDA, RVMD, SpaceX), elle range des documents, des lectures et des passages
PENDANT le contrôle : la table entière grossit, et le contrôle rougit pour une écriture qui n'est pas la sienne.

Une ligne appartient au test si elle se rattache à une société fictive (`FICTIVE-…` : tous les contrôles nomment
ainsi leurs sociétés) ou, pour une table de sources, à un domaine RÉSERVÉ aux essais (RFC 2606 : `.example`,
`.test`, `.invalid` — jamais une vraie source). Une table de lignes ou de contenus se rattache par son document.
Une table que ce fichier ne connaît pas est REFUSÉE (jamais comptée entière en silence).
"""
from __future__ import annotations

from typing import Any

FICTIF = "FICTIVE-%"
_SOURCE_D_ESSAI = ("(source LIKE '%.example' OR source LIKE '%.test' OR source LIKE '%.invalid' "
                   "OR source LIKE '%.example/%' OR source LIKE '%.test/%')")

# Par table : la condition qui dit qu'une ligne est du test ($1 = le motif des sociétés fictives).
_DU_TEST = {
    "chef_etats": "dossier LIKE $1",
    "etude_etudes": "dossier LIKE $1",
    "etude_passages": "dossier LIKE $1",
    "recueil_contenus": "empreinte NOT IN (SELECT empreinte FROM recueil_documents WHERE emetteur NOT LIKE $1)",
    "connaissance_lignes": "empreinte NOT IN (SELECT empreinte FROM connaissance_lectures WHERE emetteur NOT LIKE $1)",
    "emetteurs_sources_actes": f"{_SOURCE_D_ESSAI} AND $1 = $1",
}
_PAR_EMETTEUR = (
    "profits_cartes", "profits_declarations", "profits_validations", "profits_chat", "profits_recherches", "profits_releves", "profits_decoupages", "comparables_listes", "chiffrage_classeurs", "chiffrage_gestes", "comptes_etablissements",
    "comptes_corrections",
    "emetteurs_fiches", "filtres_lectures", "filtres_declarations", "filtres_versions", "filtres_gestes",
    "recueil_documents", "recueil_reponses", "recueil_travaux", "recueil_sources_rencontrees",
    "connaissance_lectures", "connaissance_pieces", "carnet_notes", "enquete_estimations", "enquete_hypotheses",
)


def condition(table: str) -> str:
    if table in _DU_TEST:
        return _DU_TEST[table]
    if table in _PAR_EMETTEUR:
        return "emetteur LIKE $1"
    raise KeyError(f"table « {table} » inconnue de checks/_residu.py : dites comment une de ses lignes se "
                   "rattache au test avant de la compter")


async def compte(conn: Any, table: str) -> int:
    """Les lignes de `table` qui appartiennent à l'univers du test."""
    return await conn.fetchval(f"SELECT count(*) FROM {table} WHERE {condition(table)}", FICTIF)
