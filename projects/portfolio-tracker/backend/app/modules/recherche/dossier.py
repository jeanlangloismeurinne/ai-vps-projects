"""Les documents du dossier et la citation d'un chiffre.

- **La chemise** (gratuite) : les documents lus par M3, d'une source admise, montrés EN ENTIER, lignes numérotées, sous plafond ; chaque omis est nommé. Le même
  début de message pour toutes les lectures d'un passage (le fournisseur le sert depuis son cache).
- **La citation** : document montré, phrase retrouvée mot pour mot par M3, chiffre écrit dans la phrase, échelle de la liste et accordée à l'unité ; la valeur est
  calculée par le code. Une citation fautive est refusée, avec son motif.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.connaissance import contrat as K

from . import coeur
from . import contrat as C

_NOMBRE = re.compile(r"\d+(?:[.,]\d+)*")


# ── La chemise ──────────────────────────────────────────────────────────────────────────────────────
def ordonner(docs: Sequence[Mapping[str, Any]], genres: Sequence[str]) -> list[Mapping[str, Any]]:
    """L'ordre de lecture : le document le plus récent de chaque genre, dans l'ordre des genres ; puis les autres,
    genre par genre, du plus récent au plus ancien. Un genre hors liste n'est pas lu."""
    rang = {g: i for i, g in enumerate(genres)}
    tries = sorted((x for x in docs if x["genre"] in rang),
                   key=lambda x: (str(x.get("publie_le") or ""), str(x["empreinte"])), reverse=True)
    tries.sort(key=lambda x: rang[x["genre"]])        # tri stable : la date reste l'ordre dans un genre
    premiers, vus = [], set()
    for x in tries:
        if x["genre"] not in vus:
            vus.add(x["genre"])
            premiers.append(x)
    return premiers + [x for x in tries if x not in premiers]


def _en_tete(i: str, x: Mapping[str, Any]) -> str:
    return f"=== {i} · {x['genre']} · publié le {x.get('publie_le') or 'date inconnue'} · {x.get('adresse') or ''} ==="


async def chemise(depot: Any, *, emetteur: str, fiche_emetteur: Any = None,
                  ref: Mapping[str, Any] | None = None) -> C.Chemise:
    r = coeur._ref(ref)
    d = r["dossier"]
    omis: list[tuple[str, str, str]] = []
    exclues: frozenset[str] = frozenset()
    if fiche_emetteur is not None:
        non_admis = await K.documents_non_admis(depot, emetteur=emetteur, fiche=fiche_emetteur)
        exclues = frozenset(e for e, _, _ in non_admis)
        omis += [(e, a, f"source non admise : {m}") for e, a, m in non_admis]
    # Tous les documents lus des genres de la chemise, entiers : M3 choisit la lecture courante de chacun.
    sans_plafond = {"documents_entiers": {"caracteres_par_document": 10 ** 12, "mots_min_si_long": 0,
                                          "caracteres_max": 10 ** 15}}
    tous, om = await K.documents_en_entier(depot, emetteur=emetteur, genres=tuple(d["genres"]), lecture=sans_plafond,
                                           exclues=exclues)
    omis += list(om)
    # Un site de société ne date pas toujours ses fichiers : la date que le document écrit en tête, jamais après sa lecture.
    textes = {x["empreinte"]: await K.lire_lignes(depot, x["empreinte"], x["lecteur"]) for x in tous}
    tous = [x | {"publie_le": x.get("publie_le") or K.date_ecrite(textes[x["empreinte"]], au_plus=str(x.get("lue_le") or ""))} for x in tous]
    plafond = int(d["caracteres_max"])
    montres: list[C.DocumentMontre] = []
    blocs: list[str] = []
    total = 0
    for x in ordonner(tous, d["genres"]):
        lignes = textes[x["empreinte"]]
        i = f"D{len(montres) + 1}"
        bloc = "\n".join([_en_tete(i, x)] + [f"L{n}: {l}" for n, l in enumerate(lignes, 1)])
        if total + len(bloc) > plafond:
            omis.append((x["empreinte"], x.get("adresse") or "", f"plafond de {plafond} caractères atteint par des "
                                                                  "documents prioritaires"))
            continue
        total += len(bloc)
        montres.append(C.DocumentMontre(id=i, empreinte=x["empreinte"], lecteur=x["lecteur"], genre=x["genre"],
                                        publie_le=str(x.get("publie_le") or ""), adresse=str(x.get("adresse") or ""),
                                        lignes=len(lignes), caracteres=len(bloc)))
        blocs.append(bloc)
    texte = "DOSSIER\n\n" + "\n\n".join(blocs)
    return C.Chemise(documents=tuple(montres), omis=tuple(omis), texte=texte)


# ── La citation ───────────────────────────────────────────────────────────────────────────────────
def _nom(classeur: m7.Classeur, cle: tuple[str, str]) -> str:
    lg = classeur.ligne(cle)
    return lg.nom if lg is not None else " × ".join(x for x in cle if x)


# ── La vérification d'un chiffre ────────────────────────────────────────────────────────────────────
def _nombres(texte: str) -> list[float]:
    out = []
    for m in _NOMBRE.findall(texte):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def nombre_ecrit(ecrit: str, phrase: str) -> float | None:
    """Le chiffre que le modèle a recopié, s'il est bien écrit dans la phrase citée (comparé en nombre : « 65 » et
    « 65.0 » sont le même) ; None sinon."""
    n = _nombres(ecrit)
    if len(n) != 1:
        return None
    return n[0] if n[0] in _nombres(phrase) else None


_FIN_DE_PHRASE = re.compile(r"[.!?][\"”’»)\]\d,\s]*$")     # un point final, un renvoi de note éventuel après lui


def _mots(texte: str) -> set[str]:
    """Les mots d'un texte, un nombre collé à son unité séparé (« $5bn » → « bn »)."""
    return set(re.findall(r"[^\W\d_]+", texte.casefold()))


def sans_mot_d_echelle(phrase: str) -> bool:
    """La phrase citée n'écrit aucune échelle (« million », « bn ») : si c'est une ligne de tableau, l'en-tête la dit."""
    from . import coeur
    tous = {m for ms in coeur.referentiel()["dossier"]["mots_d_echelle"].values() for m in ms}
    return not _mots(phrase) & tous


def echelle_non_ecrite(phrase: str, echelle: str, r: Mapping[str, Any]) -> bool:
    """Une phrase (pas une ligne de tableau) qui n'écrit nulle part l'échelle qu'on lui prête."""
    mots = r["dossier"]["mots_d_echelle"].get(echelle)
    return bool(mots) and bool(_FIN_DE_PHRASE.search(phrase.strip())) and not _mots(phrase) & set(mots)


async def _citation(depot: Any, x: Any, *, unite: str, docs: Mapping[str, C.DocumentMontre], r: Mapping[str, Any],
                    emetteur: str, auteur: str, le: str, periode: str, rang: str, cabinet: str,
                    date_du_cabinet: str, rangeur: Any = None) -> tuple[float, C.Piece] | str:
    """Un chiffre cité → (valeur calculée par le code, pièce), ou le motif du refus. `rangeur` (lot 3, au dehors) : le
    rang de la source décidé par le code, document par document — (document, phrase, cabinet, date) → (rang, cabinet,
    date) ou le motif du refus ; sans rangeur, le rang déclaré pour l'hypothèse (le dossier est celui de la société)."""
    d = r["dossier"]
    if not isinstance(x, Mapping):
        return "citation absente ou mal formée"
    doc = docs.get(str(x.get("document", "")))
    if doc is None:
        return f"document non montré {x.get('document')!r}"
    phrase, ecrit, echelle = str(x.get("phrase") or ""), str(x.get("ecrit") or ""), str(x.get("echelle") or "")
    echelle = {"unité": "unite", "unités": "unite"}.get(echelle, echelle)
    if not phrase.strip() or not ecrit.strip():
        return "phrase ou chiffre absent"
    if echelle not in d["echelles"]:
        return f"échelle hors de la liste {list(d['echelles'])} : {echelle!r}"
    en_pourcent = unite in d["unites_en_pourcent"]
    if en_pourcent != (echelle == "pourcent"):
        return f"échelle {echelle!r} incompatible avec l'unité {unite!r}"
    n = nombre_ecrit(ecrit, phrase)
    if n is None:
        return f"le chiffre {ecrit!r} n'est pas écrit dans la phrase citée"
    if echelle_non_ecrite(phrase, echelle, r):
        return f"la phrase citée n'écrit pas l'échelle « {echelle} » ({ecrit})"
    if rangeur is not None:
        qui = rangeur(doc, phrase, cabinet, date_du_cabinet)
        if isinstance(qui, str):
            return qui
        rang, cabinet, date_du_cabinet = qui
    try:
        piece = await K.citer(depot, emetteur=emetteur, empreinte=doc.empreinte, extrait=phrase, auteur=auteur,
                              le=le, periode=periode)
    except K.PieceRefusee as exc:
        return f"citation refusée par la base de connaissance ({doc.id}) — {exc}"
    if n not in _nombres(piece.extrait):
        return f"le chiffre {ecrit!r} n'est pas dans le texte cité retenu par la base de connaissance"
    return n * float(d["echelles"][echelle]), C.Piece(
        document=piece.empreinte, extrait=piece.extrait, rang=rang,
        date=date_du_cabinet if rang == C.CABINET_CITE else doc.publie_le, cabinet=cabinet,
        periode=periode)


def rangeur_du_dossier() -> Callable[[C.DocumentMontre, str, str, str], tuple[str, str, str] | str]:
    """Au dossier, la source est la société, sauf un cabinet nommé dans la phrase (alors cité, daté)."""
    def ranger(doc: C.DocumentMontre, phrase: str, cabinet: str, date_: str) -> tuple[str, str, str] | str:
        cab = " ".join(str(cabinet or "").split())
        if not any(ch.isalpha() for ch in cab) or " ".join(cab.casefold().split()) not in " ".join(phrase.casefold().split()):
            return C.SOCIETE, "", doc.publie_le     # le document est celui de la société : elle en répond
        return C.CABINET_CITE, cab, str(date_ or "").strip() or doc.publie_le
    return ranger
