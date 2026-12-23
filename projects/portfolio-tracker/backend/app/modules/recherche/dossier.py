"""La lecture du dossier (M8, lot 2) : la chemise, la lecture par ligne du classeur, la vérification de chaque chiffre.

*Ce que ferait un vrai fonds* : l'analyste ouvre le dossier une fois — le dernier document de chaque genre d'abord,
puis les plus anciens —, la liste des cases en main ; pour chaque case il note le chiffre et la ligne qui le porte, ou
« pas dans le dossier » et où il a regardé. Le modélisateur ne reprend un chiffre que s'il le retrouve écrit à la ligne
citée ; il fait lui-même la conversion d'échelle.

- **La chemise** (gratuite) : les documents lus par M3, d'une source admise, montrés EN ENTIER (jamais coupés),
  lignes numérotées, sous le plafond du référentiel ; chaque document omis est nommé. C'est le même début de message
  pour toutes les lectures d'un passage (le fournisseur le sert depuis son cache).
- **Une lecture par ligne du classeur** (toutes ses hypothèses ensemble), dans l'ordre de la commande (la plus lourde
  d'abord), sous le plafond de dépense : avant chaque lecture, la dépense faite plus celle de la dernière lecture ne
  doit pas dépasser le plafond ; sinon les hypothèses restantes sont nommées « non lues ».
- **Le code vérifie chaque chiffre** : document montré, phrase citée mot pour mot par M3 (détenteur unique), chiffre
  écrit dans la phrase, échelle de la liste fermée et accordée à l'unité de la variable ; la valeur est calculée par le
  code (chiffre × échelle). Une proposition fautive est refusée et nommée, les autres gardées (#128).
- Une fourchette publiée est reprise ; un « plus ou moins » publié est appliqué par le code ; un chiffre seul reçoit
  l'écart du référentiel selon le rang de sa source, méthode nommée dans la fiche.

Aucun réseau ici : le modèle est reçu (`completer`), jamais construit.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping, Sequence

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
    plafond = int(d["caracteres_max"])
    montres: list[C.DocumentMontre] = []
    blocs: list[str] = []
    total = 0
    for x in ordonner(tous, d["genres"]):
        lignes = await K.lire_lignes(depot, x["empreinte"], x["lecteur"])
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


# ── Les questions ───────────────────────────────────────────────────────────────────────────────────
def _nom(classeur: m7.Classeur, cle: tuple[str, str]) -> str:
    lg = classeur.ligne(cle)
    return lg.nom if lg is not None else " × ".join(x for x in cle if x)


def _colonne(classeur: m7.Classeur, colonne: str) -> m7.Colonne | None:
    return next((c for c in classeur.colonnes if c.id == colonne), None)


def _periode(classeur: m7.Classeur, colonne: str) -> str:
    """La période d'une colonne en mots ET en dates : un exercice se nomme aussi par l'année où il se termine (les
    sociétés disent « fiscal 2027 » d'un exercice clos en janvier 2027)."""
    if not colonne:
        return "sans période demandée : dites la période que la source attribue au chiffre"
    col = _colonne(classeur, colonne)
    if col is None:
        return colonne
    if col.genre in (m7.EXERCICE, m7.PROJECTION) and col.fin:
        return f"{col.libelle} — l'exercice qui se termine en {col.fin[:4]} (fin le {col.fin}, 12 mois)"
    return col.libelle


def periode_accordee(classeur: m7.Classeur, colonne: str, fin: Any, mois: Any, r: Mapping[str, Any]) -> str:
    """Le motif du refus si la période que la source attribue au chiffre (fin, durée en mois) n'est pas celle de la
    colonne ; "" si elle l'est (ou si la colonne est sans période). Règle de structure : aucune société n'est nommée."""
    if not colonne:
        return ""
    col = _colonne(classeur, colonne)
    regle = r["dossier"]["periode"]
    attendus = regle["mois_par_genre"].get(col.genre) if col is not None else None
    if col is None or not col.fin or attendus is None:
        return ""
    try:
        from datetime import date
        ecart = abs((date.fromisoformat(str(fin)[:10]) - date.fromisoformat(col.fin)).days)
        duree = int(mois)
    except (TypeError, ValueError):
        return f"période du chiffre non datée (fin {fin!r}, mois {mois!r})"
    if duree != int(attendus):
        return f"période du chiffre de {duree} mois, la colonne {colonne} en compte {attendus}"
    if ecart > int(regle["jours_d_ecart"]):
        return f"période du chiffre close le {str(fin)[:10]}, la colonne {colonne} le {col.fin}"
    return ""


def deja_publie(classeur: m7.Classeur, ligne: tuple[str, str], n: int = 12) -> list[str]:
    """Ce que les comptes publiés disent déjà d'une ligne (détenteur unique : la lecture du dossier et la proposition
    le reçoivent tous deux), les colonnes les plus récentes d'abord — l'analyste part des derniers chiffres publiés."""
    publiees = {c.id: c for c in classeur.colonnes_publiees()}
    cases = [x for x in classeur.cases if x.ligne == ligne and x.colonne in publiees and x.central is not None]
    cases.sort(key=lambda x: (publiees[x.colonne].fin or "", publiees[x.colonne].debut or ""), reverse=True)
    return [f"{x.variable} · {_periode(classeur, x.colonne)} : {x.central:,.6g}" for x in cases[:n]]


def questions(classeur: m7.Classeur, hyps: Mapping[str, m7.Commande]) -> list[dict[str, Any]]:
    """Ce que la lecture demande pour chaque hypothèse : la ligne (et la ligne qui la contient), la grandeur, sa
    définition et son unité, les périodes, et ce que les comptes publiés disent déjà de la ligne."""
    variables = m7.referentiel()["variables"]
    out = []
    for hid, c in hyps.items():
        v = variables.get(c.variable, {})
        lg = classeur.ligne(c.ligne)
        connu = deja_publie(classeur, c.ligne)
        out.append({
            "id": hid,
            "ligne": _nom(classeur, c.ligne),
            "dans": _nom(classeur, lg.parent) if lg is not None and lg.parent else "",
            "grandeur": v.get("libelle", c.variable),
            "definition": v.get("definition", ""),
            "unite": v.get("unite", ""),
            "periodes": [{"colonne": col, "periode": _periode(classeur, col)} for col in c.colonnes],
            "deja_publie_pour_la_ligne": connu,
        })
    return out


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


def ecart_d_un_chiffre_seul(classeur: m7.Classeur, variable: str, colonne: str, rang: str, r: Mapping[str, Any]
                            ) -> tuple[float, float, str]:
    """L'écart posé autour d'un chiffre seul (arbitrage du 2026-12-22) : pour une grandeur de chiffre d'affaires, celui
    de la fourchette du consensus des analystes de la même colonne au classeur (l'année 1 pour un chiffre sans
    période) ; sinon celui du rang de la source (un cabinet seul décalé vers le bas). Rend (bas, haut, méthode)."""
    d = r["dossier"]
    if variable in (d.get("ecart_par_consensus") or {}).get("variables", ()):
        col = colonne or str(r["repere"]["colonne"])
        cs = classeur.case(tuple(r["repere"]["ligne"]), str(r["repere"]["consensus"]), col)  # type: ignore[arg-type]
        if cs is not None and None not in (cs.bas, cs.central, cs.haut) and cs.central > 0 \
                and cs.bas <= cs.central <= cs.haut:
            e_bas, e_haut = 1 - cs.bas / cs.central, cs.haut / cs.central - 1
            return e_bas, e_haut, (f"chiffre seul : − {100 * e_bas:.3g} % / + {100 * e_haut:.3g} % (fourchette du "
                                   f"consensus des analystes, {col})")
    e = d["ecart_d_un_chiffre_seul"][rang]
    e_bas, e_haut = float(e["bas"]), float(e["haut"])
    return e_bas, e_haut, (f"chiffre seul : − {100 * e_bas:g} % / + {100 * e_haut:g} % (écart du référentiel, "
                           f"source {rang})")


async def _fiche(depot: Any, h: Mapping[str, Any], c: m7.Commande, *, classeur: m7.Classeur,
                 docs: Mapping[str, C.DocumentMontre], r: Mapping[str, Any], emetteur: str, auteur: str, le: str,
                 lieu: str = C.DOSSIER, rangeur: Any = None) -> tuple[C.Fiche | None, list[str]]:
    """Une hypothèse de la réponse → sa fiche (ou None), et les refus nommés. `lieu` : le dossier (lot 2) ou le dehors
    (lot 3, où le rang de chaque source est décidé par le code : `rangeur`)."""
    tete = f"{' × '.join(x for x in c.ligne if x)} · {c.variable}"
    refus: list[str] = []
    ou = "du dossier" if lieu == C.DOSSIER else "des documents trouvés au dehors"
    lu = C.RechercheFaite(lieu=lieu, requete=f"lecture {ou} ({len(docs)} documents montrés en entier)", rendu="")
    sort = str(h.get("sort") or "")
    absent = "pas_au_dossier" if lieu == C.DOSSIER else "pas_au_dehors"
    if sort == absent:
        rf = []
        for x in h.get("recherches") or ():
            if isinstance(x, Mapping) and str(x.get("ou") or "").strip() and str(x.get("cherche") or "").strip():
                rf.append(C.RechercheFaite(lieu=lieu, requete=f"{x['ou']} — {x['cherche']}",
                                           rendu=str(x.get("trouve") or "").strip() or "rien"))
        if not rf:
            return None, [f"{tete} : « {absent.replace('_', ' ')} » sans dire où la lecture a cherché"]
        if lieu == C.DOSSIER:
            return C.Fiche(ligne=c.ligne, variable=c.variable, sort=C.INTROUVABLE, recherches=tuple(rf),
                           motif="pas au dossier (lecture du lot 2) ; le dehors reste à chercher",
                           sujet_au_dehors=" ".join(str(h.get("au_dehors") or "").split())), []
        return C.Fiche(ligne=c.ligne, variable=c.variable, sort=C.INTROUVABLE, recherches=tuple(rf),
                       motif="ni au dossier ni au dehors ; une méthode de rechange reste à proposer (lot 4)"), []
    if sort != "trouvee":
        return None, [f"{tete} : sort inconnu {sort!r}"]
    if rangeur is None:
        rang = str(h.get("rang") or "")
        if rang not in (C.SOCIETE, C.CABINET_CITE):
            return None, [f"{tete} : rang de source {rang!r} — le dossier est celui de la société (societe, cabinet_cite)"]
    else:
        rang = ""      # décidé par le code, document par document
    cabinet = str(h.get("cabinet") or "").strip()
    periode = str(h.get("periode") or "").strip()
    unite = str(m7.referentiel()["variables"].get(c.variable, {}).get("unite", ""))
    kw = dict(unite=unite, docs=docs, r=r, emetteur=emetteur, auteur=auteur, le=le, periode=periode, rang=rang,
              cabinet=cabinet, date_du_cabinet=str(h.get("date_du_cabinet") or "").strip(), rangeur=rangeur)
    valeurs, pieces, methodes, cites = [], [], [], []
    vues: set[str] = set()
    for v in h.get("valeurs") or ():
        if not isinstance(v, Mapping):
            refus.append(f"{tete} : valeur mal formée")
            continue
        col = str(v.get("colonne") or "")
        if col not in c.colonnes:
            refus.append(f"{tete} : colonne {col!r} non commandée ({', '.join(c.colonnes) or 'sans période'})")
            continue
        if col in vues:
            refus.append(f"{tete} : colonne {col!r} rendue deux fois (la première est gardée)")
            continue
        hors = periode_accordee(classeur, col, v.get("fin"), v.get("mois"), r)
        if hors:
            refus.append(f"{tete} · {col} : {hors}")
            continue
        dite = str(v.get("periode") or h.get("periode") or "").strip()
        if v.get("fin"):
            dite = f"{dite} (fin {str(v.get('fin'))[:10]}, {v.get('mois')} mois)".strip()
        kw["periode"] = dite
        bas_haut = [v.get("bas"), v.get("haut")]
        fourchette = all(isinstance(x, Mapping) for x in bas_haut)
        if fourchette and v.get("central") is None:
            centre = None          # une fourchette seule : le code en prend le milieu, méthode nommée
        else:
            centre = await _citation(depot, v.get("central"), **kw)
            if isinstance(centre, str):
                refus.append(f"{tete} · {col or 'sans période'} : central — {centre}")
                continue
        if fourchette:
            lus = [await _citation(depot, x, **kw) for x in bas_haut]
            fautes = [x for x in lus if isinstance(x, str)]
            if fautes:
                refus.append(f"{tete} · {col or 'sans période'} : fourchette — {fautes[0]}")
                continue
            (bas, p_b), (haut, p_h) = lus  # type: ignore[misc]
            if centre is None:
                central, p_c, extra, methode = (bas + haut) / 2, p_b, [p_h], "milieu de la fourchette publiée"
            else:
                (central, p_c), extra, methode = centre, [p_b, p_h], "fourchette publiée"
            if not bas <= central <= haut:
                refus.append(f"{tete} · {col or 'sans période'} : fourchette citée inversée ou hors du central")
                continue
        elif isinstance(v.get("plus_ou_moins"), Mapping):
            central, p_c = centre  # type: ignore[misc]
            e = await _citation(depot, v["plus_ou_moins"], **{**kw, "unite": "%"})
            if isinstance(e, str):
                refus.append(f"{tete} · {col or 'sans période'} : plus ou moins — {e}")
                continue
            ecart_publie, p_e = e
            bas, haut = sorted((central * (1 - ecart_publie), central * (1 + ecart_publie)))
            extra, methode = [p_e], f"plus ou moins publié ({100 * ecart_publie:g} %)"
        else:
            central, p_c = centre  # type: ignore[misc]
            e_bas, e_haut, methode = ecart_d_un_chiffre_seul(classeur, c.variable, col, p_c.rang, r)
            bas, haut = sorted((central * (1 - e_bas), central * (1 + e_haut)))
            extra = []
        vues.add(col)
        valeurs.append(C.Valeur(colonne=col, bas=bas, central=central, haut=haut))
        for p in [p_c] + extra:
            if p not in pieces:
                pieces.append(p)
        methodes.append(f"{col or 'sans période'} : {methode}")
        cites.append(f"{col or 'sans période'} ← {p_c.extrait[:80]}")
    if not valeurs:
        return None, refus + ([f"{tete} : « trouvée » sans aucun chiffre retenu"] if not refus else [])
    rf = C.RechercheFaite(lieu=lu.lieu, requete=lu.requete, rendu="cité : " + " ; ".join(cites))
    return C.Fiche(ligne=c.ligne, variable=c.variable, sort=C.TROUVEE, valeurs=tuple(valeurs), pieces=tuple(pieces),
                   recherches=(rf,), motif=" ; ".join(methodes)), refus


# ── La lecture ──────────────────────────────────────────────────────────────────────────────────────
def groupes(commandes: Sequence[m7.Commande]) -> list[tuple[str, list[m7.Commande]]]:
    """Une lecture par ligne du classeur, dans l'ordre de la première apparition (la commande est triée par poids)."""
    par: dict[tuple[str, str], list[m7.Commande]] = {}
    for c in commandes:
        par.setdefault(c.ligne, []).append(c)
    return [(" × ".join(x for x in k if x), v) for k, v in par.items()]


async def lire_par_ligne(depot: Any, classeur: m7.Classeur, commandes: Sequence[m7.Commande], *, modele: Any,
                         docs: Mapping[str, C.DocumentMontre], debut: str, systeme: str, r: Mapping[str, Any], le: str,
                         auteur: str, plafond: float, lieu: str = C.DOSSIER, rangeur: Any = None
                         ) -> tuple[list[C.Fiche], list[str], list[tuple[m7.Commande, str]], list[C.Appel], float]:
    """Une lecture par ligne du classeur, dans l'ordre de la commande, sous le plafond : avant chaque lecture, la
    dépense faite plus celle de la dernière ne doit pas le dépasser. Le message commence par `debut` (le même pour
    toutes les lectures : le fournisseur le sert depuis son cache), puis les hypothèses de la ligne. Rend (fiches,
    refus, non lues, appels, dépense)."""
    d = r["dossier"]
    fiches: list[C.Fiche] = []
    refus: list[str] = []
    non_lues: list[tuple[m7.Commande, str]] = []
    appels: list[C.Appel] = []
    depense = derniere = 0.0
    for nom, cmds in groupes(commandes):
        if not docs:
            non_lues += [(c, "aucun document lu au dossier" if lieu == C.DOSSIER else "aucun document montré")
                         for c in cmds]
            continue
        if appels and depense + derniere > plafond:
            non_lues += [(c, f"plafond de {plafond:.2f} $ : {depense:.4f} $ dépensés, la dernière lecture a coûté "
                             f"{derniere:.4f} $") for c in cmds]
            continue
        hyps = {f"H{i}": c for i, c in enumerate(cmds, 1)}
        message = (debut + "\n\nHYPOTHÈSES À CHERCHER\n"
                   + json.dumps(questions(classeur, hyps), ensure_ascii=False, indent=1))
        try:
            objet, dep = await modele.completer(modele=str(d["modele"]), consigne=systeme, message=message,
                                                temperature=float(d["temperature"]), max_jetons=int(d["max_jetons"]))
        except Exception as exc:   # un échec de lecture est nommé ; sa dépense, s'il en porte une, est comptée
            cout = float(getattr(getattr(exc, "depense", None), "modeles_usd", 0.0) or 0.0)
            depense += cout
            derniere = cout
            appels.append(C.Appel(groupe=nom, hypotheses=len(cmds), depense_usd=cout, issue=f"échec : {exc}"))
            non_lues += [(c, f"lecture en échec : {exc}") for c in cmds]
            continue
        depense += dep.modeles_usd
        derniere = dep.modeles_usd
        rendues = objet.get("hypotheses") if isinstance(objet, Mapping) else None
        if not isinstance(rendues, list):
            appels.append(C.Appel(groupe=nom, hypotheses=len(cmds), depense_usd=dep.modeles_usd,
                                  issue="réponse sans liste « hypotheses »"))
            non_lues += [(c, "réponse de la lecture sans liste « hypotheses »") for c in cmds]
            continue
        repondues: set[str] = set()
        for h in rendues:
            hid = str(h.get("id", "")) if isinstance(h, Mapping) else ""
            if hid not in hyps:
                refus.append(f"{nom} : hypothèse inconnue {hid!r} dans la réponse")
                continue
            if hid in repondues:
                refus.append(f"{nom} : {hid} rendue deux fois (la première est gardée)")
                continue
            repondues.add(hid)
            f, rf = await _fiche(depot, h, hyps[hid], classeur=classeur, docs=docs, r=r,
                                 emetteur=classeur.emetteur, auteur=auteur, le=le, lieu=lieu, rangeur=rangeur)
            refus += rf
            if f is not None:
                fiches.append(f)
        non_lues += [(c, "sans réponse de la lecture") for hid, c in hyps.items() if hid not in repondues]
        appels.append(C.Appel(groupe=nom, hypotheses=len(cmds), depense_usd=dep.modeles_usd,
                              issue=f"{len(repondues)}/{len(cmds)} répondues"))
    return fiches, refus, non_lues, appels, depense


async def lire(depot: Any, classeur: m7.Classeur, commandes: Sequence[m7.Commande], *, modele: Any, le: str,
               auteur: str, chemise_: C.Chemise | None = None, fiche_emetteur: Any = None,
               plafond_usd: float | None = None, ref: Mapping[str, Any] | None = None) -> C.LectureDuDossier:
    r = coeur._ref(ref)
    d = r["dossier"]
    plafond = float(r["perimetre"]["plafond_dollars_par_passage"]) if plafond_usd is None else float(plafond_usd)
    ch = chemise_ if chemise_ is not None else await chemise(depot, emetteur=classeur.emetteur,
                                                              fiche_emetteur=fiche_emetteur, ref=r)
    docs = {x.id: x for x in ch.documents}
    fiches, refus, non_lues, appels, depense = await lire_par_ligne(
        depot, classeur, commandes, modele=modele, docs=docs, debut=ch.texte, systeme=str(d["consigne"]), r=r, le=le,
        auteur=auteur, plafond=plafond)
    return C.LectureDuDossier(emetteur=classeur.emetteur, chemise=ch, fiches=tuple(fiches), refus=tuple(refus),
                              non_lues=tuple(non_lues), appels=tuple(appels), depense_usd=depense,
                              version_referentiel=str(r["version"]))
