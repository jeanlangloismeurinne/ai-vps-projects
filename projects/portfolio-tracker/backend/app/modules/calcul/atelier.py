"""L'atelier : l'analyste écrit, le code vérifie, le directeur de la recherche cherche la faute, l'analyste corrige."""
from __future__ import annotations

import asyncio
import json
import statistics
from dataclasses import replace
from typing import Any, Mapping, Sequence

from app.modules.ordres import contrat as O

from . import coeur as K
from . import contrat as C
from . import gabarits as G

ANALYSTE = """Vous êtes analyste dans un fonds. On vous donne une QUESTION du modèle de prévision et un CARNET de faits vérifiés (F1, F2…), chacun avec son périmètre exact et sa valeur DÉJÀ RAMENÉE à des unités communes par le code : durées en années, ventes et prix par an. Écrivez la formule qu'un analyste défendrait en comité : le chemin le plus court et le mieux sourcé ; puis, si le carnet le permet, un second chemin INDÉPENDANT (aucun fait commun, une autre logique). Les logiques : prolonger ce qui se vend déjà ; clients possibles × part servie × durée × prix ; parc de clients × prix ; budget des clients pour la fenêtre, avec la brique suivre ; ce qui peut être produit et livré. Vous ne calculez rien : le code calcule.
Règles :
1. Formule : seulement des F…, des J…, + - * / ( ) et les BRIQUES. Aucun nombre écrit, sauf 1. Les briques :
{briques}
2. Un volume « du marché » (tous les clients possibles, tout un budget) n'est pas ce que la société vend : il se multiplie par une "part_servie", ou passe par la brique suivre. Un fait garde son périmètre. S'il n'est pas celui de la question, ajoutez un jugement de passage ou écartez-le. Lisez le libellé entier : un fait peut déjà contenir une restriction.
3. Un JUGEMENT J est un nombre que le carnet ne donne pas. "quoi" dit exactement ce qu'il mesure et sur quoi il s'applique ; "unite" parmi {unites} ("croissance" : par trimestre, dans prolonger seulement ; "ratio" : une évolution ou un passage, 1 = inchangé ; {propres}) ; bas < central < haut ; "publiable" : true si quelqu'un le publie sans doute. Le moins de jugements possible, chacun dans la formule. L'année demandée est à venir : son évolution est un jugement explicite.
4. Un fait marqué PRÉVISION est la réponse d'un tiers : il n'entre jamais dans une formule.
5. "a_chercher" : au plus deux faits que quelqu'un publie et qui changeraient le plus le résultat.

{fiche}

Répondez par un objet JSON : {"chemins": [{"nom": "…", "raisonnement": "deux phrases", "formule": "prolonger(F1, J1)", "jugements": [{"id": "J1", "quoi": "…", "unite": "croissance", "bas": 0.02, "central": 0.05, "haut": 0.09, "publiable": false, "appui": "les faits ou le raisonnement"}]}], "a_chercher": [{"quoi": "…", "unite": "part"}]}"""

DIRECTEUR = """Vous êtes directeur de la recherche. Un analyste propose une formule pour répondre à une question avec les faits donnés. Dites si la CONSTRUCTION est juste. Ne sont pas en cause : les valeurs des jugements, même discutables ; les unités, que le code a vérifiées ; ce que les BRIQUES ont fait, que le code tient. Une simplification acceptable n'est pas une faute. Une faute se prouve : "preuve" recopie mot pour mot les mots du libellé d'un fait, d'un jugement ou de la question qui la montrent. Si l'analyste a raison, dites-le.

{fiche}

Répondez par un objet JSON : {"juste": true, "faute": "la faute de construction et comment la corriger, ou vide", "preuve": "mots recopiés, ou vide"}"""

JUGE = """Vous êtes analyste dans un fonds. Un calcul est posé, sa construction est acceptée ; il lui manque les JUGEMENTS listés. Pour chacun, donnez bas < central < haut : le central est votre meilleure estimation ; bas et haut, les valeurs que vous seriez surpris de voir dépassées. Partez des faits et des repères ; ne les contredisez qu'avec une raison. Répondez par un objet JSON : {"jugements": {"J1": {"bas": 0, "central": 0, "haut": 0, "appui": "…"}}}"""


def _fiche(r: Mapping[str, Any]) -> str:
    return "FICHE DE MÉTHODE (ce que vérifie un directeur de la recherche)\n" + "\n".join(f"- {x}" for x in r["fiche_de_methode"])


def _md(x: float) -> str:
    a = abs(x)
    return f"{x / 1e9:,.2f} Md" if a >= 1e9 else f"{x / 1e6:,.2f} M" if a >= 1e6 else f"{x:,.4g}"


def _ligne(g: C.Grandeur) -> str:
    v = f"{100 * g.central:+.1f} %" if g.unite == "croissance" else _md(g.central)
    if g.genre == C.JUGEMENT:
        v = f"jugement ({g.unite}{definition(g.unite)}) {v}"
    if K.debut_d_activite(g):
        v = f"{_md(g.central * K.jours(g) / 365.25)} en {K.jours(g)} jours (un début, pas un rythme annuel), soit {v}"
    return (f"{g.id} = {v} {K.nom_dim(dict(g.dimension))}" + (f" (de {_md(g.bas)} à {_md(g.haut)})" if g.bas != g.haut else "")
            + (" [PRÉVISION d'un tiers : jamais dans une formule]" if g.genre == C.PREVISION else " [POINT DE DÉPART de la ligne]" if g.depart else "")
            + f" — {g.quoi}" + (f" — {g.origine}" if g.origine else ""))


def definition(unite: str) -> str:
    x = K.referentiel()["unites_propres"].get(unite)
    return f" : {x['definition']}" if x else ""


def _servis(faits: Sequence[C.Grandeur], q: C.Question) -> list[tuple[float, int, C.Grandeur]]:
    """Ce que la société a DÉJÀ servi sur une période datée : (clients, jours, le fait)."""
    return sorted(((g.central * K.jours(g) / 365.25, K.jours(g), g) for g in faits if g.genre == C.FAIT and dict(g.dimension) == {"unite": 1, "an": -1}
                   and K.jours(g) and g.fin <= q.debut), key=lambda z: -z[0])


def _moins_que_deja(c: C.Calcul, faits: Sequence[C.Grandeur], q: C.Question) -> str:
    cl, deja = K.clientele(c), _servis(faits, q)
    if not cl or not deja or cl[1] >= deja[0][0]:
        return ""
    return f"le calcul suppose {cl[1]:,.0f} clients servis dans l'année, moins que les {deja[0][0]:,.0f} déjà servis en {deja[0][1]} jours"


def _question(q: C.Question) -> str:
    return f"QUESTION\n{q.texte}\nFenêtre : du {q.debut} au {q.fin}. Unité attendue : {K.nom_dim(dict(q.dimension))}."


def _plat(x: Any) -> str:
    return " ".join("".join(c if c.isalnum() else " " for c in str(x or "").casefold()).split())


def _dossier(q: C.Question, c: C.Calcul) -> str:
    return (_question(q) + "\n\nFAITS ET JUGEMENTS EMPLOYÉS\n" + "\n".join(_ligne(g) for g in c.termes) + f"\n\nFORMULE\n{c.formule}\n\nCE QUE LE CODE A FAIT ET VÉRIFIÉ\n- "
            + "\n- ".join((*c.lectures, "les unités se composent jusqu'à la grandeur demandée")) + f"\n\nRAISONNEMENT DE L'ANALYSTE\n{c.raisonnement}")


async def evaluer(appel: C.Appel, q: C.Question, c: C.Calcul) -> C.Avis:
    r = K.referentiel()
    consigne, dossier = DIRECTEUR.replace("{fiche}", _fiche(r)), _dossier(q, c)
    cite = _plat(_question(q)) + " | " + " | ".join(_plat(f"{g.quoi} {g.origine}") for g in c.termes)
    avis = await asyncio.gather(*(appel(consigne, dossier, 0.3) for _ in range(int(r["avis"]))))
    fautes, sans, rendus = [], [], 0
    for a in avis:
        if not isinstance(a, Mapping) or not isinstance(a.get("juste"), bool):
            continue
        rendus += 1
        if a["juste"]:
            continue
        p, f = _plat(a.get("preuve")), " ".join(str(a.get("faute") or "").split())[:400]
        if f and len(p) >= int(r["preuve_min"]) and p in cite:
            fautes.append(f"{f} (preuve : « {str(a.get('preuve')).strip()[:160]} »)")
        else:
            sans.append(f"{f} (preuve introuvable : « {str(a.get('preuve'))[:120]} »)")
    majorite = int(r["avis"]) // 2 + 1
    if rendus < majorite:                  # le silence n'est pas un accord
        return C.Avis(False, ("évaluation non rendue",), tuple(sans))
    return C.Avis(len(fautes) < majorite, tuple(fautes) if len(fautes) >= majorite else (), tuple(sans))


def _jugement(j: Mapping[str, Any], unites: Mapping[str, Mapping[str, Any]]) -> C.Grandeur:
    i, u = str(j.get("id") or ""), str(j.get("unite") or "")
    if not i.startswith("J") or not i.isalnum():
        raise C.FormuleRefusee(f"jugement « {i} » : un identifiant J1, J2…")
    if u not in unites:
        raise C.FormuleRefusee(f"{i} : unité « {u} » hors de la liste")
    try:
        b, m, h = (float(j[k]) for k in ("bas", "central", "haut"))
    except (KeyError, TypeError, ValueError):
        raise C.FormuleRefusee(f"{i} : bas, central et haut chiffrés exigés") from None
    motif = _bornes(u, b, m, h)
    if motif:
        raise C.FormuleRefusee(f"{i} : {motif}")
    if len(_plat(j.get("quoi"))) < 8 or len(_plat(j.get("appui"))) < 8:
        raise C.FormuleRefusee(f"{i} : ce qu'il mesure et son appui sont exigés")
    k = float(unites[u]["facteur"])
    return C.Grandeur(i, str(j["quoi"]), b * k, m * k, h * k, tuple(sorted(dict(unites[u]["dimension"]).items())), unite=u, genre=C.JUGEMENT)


def _bornes(u: str, b: float, m: float, h: float) -> str:
    if not b < m < h:                      # refuse aussi NaN
        return "bas < central < haut exigés"
    if u in ("part", "part_servie", "remise") and not (0 <= b and h <= 1):
        return "une part ou une remise est entre 0 et 1"
    if u == "croissance" and not (-0.9 < b and h < 3):
        return "une croissance par trimestre, en fraction (0.05 = 5 %)"
    if u not in ("part", "part_servie", "remise", "croissance") and b <= 0:
        return "une valeur strictement positive"
    return ""


def lire_proposition(objet: Any, faits: Mapping[str, C.Grandeur], unites: Mapping[str, Mapping[str, Any]], q: C.Question
                     ) -> tuple[list[C.Calcul], list[str]]:
    bons: list[C.Calcul] = []
    refus: list[str] = []
    chemins = objet.get("chemins") if isinstance(objet, Mapping) else None
    for c in (chemins if isinstance(chemins, list) else [])[:2]:
        if not isinstance(c, Mapping):
            continue
        nom = str(c.get("nom") or "sans nom")[:120]
        try:
            js = [_jugement(j, unites) for j in c.get("jugements") or () if isinstance(j, Mapping)]
            formule = str(c.get("formule") or "")
            x = K.calculer(nom, formule, {**faits, **{j.id: j for j in js}}, q, raisonnement=str(c.get("raisonnement") or "")[:800])
            util = {g.id for g in x.termes}
            absents = [j.id for j in js if j.id not in util]
            if absents:
                raise C.FormuleRefusee(f"jugements déclarés mais absents de la formule : {', '.join(absents)}")
            communs = {g.id for y in bons for g in y.termes if g.genre == C.FAIT} & util
            if communs:
                raise C.FormuleRefusee(f"pas indépendant du premier chemin (faits communs : {', '.join(sorted(communs))}) — un seul chemin suffit")
            bons.append(x)
        except C.FormuleRefusee as exc:
            refus.append(f"« {nom} », {str(c.get('formule'))[:120]} : {exc}")
    if not bons and not refus:
        refus.append("aucun chemin rendu")
    return bons, refus


async def _juger(appel: C.Appel, q: C.Question, c: C.Calcul, faits: Sequence[C.Grandeur], unites: Mapping[str, Mapping[str, Any]],
                 renvoi: str = "") -> C.Calcul:
    """Chaque jugement à la médiane de plusieurs réponses ; un jugement trop peu rendu garde celui de l'analyste, et le dit."""
    js = [g for g in c.termes if g.genre == C.JUGEMENT]
    if not js:
        return c
    n = int(K.referentiel()["jugements"])
    reperes = [renvoi] if renvoi else []
    reperes += c.lectures
    for g in c.termes:
        if g.depart or (g.genre == C.FAIT and g.debut and dict(g.dimension) == dict(q.dimension)):
            nq = K.distance(g, q)
            if nq > 0:
                reperes.append(f"sur {nq:.1f} trimestres : +5 % par trimestre donne × {1.05 ** nq:.2f}, +10 % × {1.1 ** nq:.2f}, +20 % × {1.2 ** nq:.2f}")
    cl, deja = K.clientele(c), _servis(faits, q)
    if cl:
        reperes.append(f"avant la part servie : {cl[0]:,.0f} clients possibles par an")
        if deja:
            s, j, g = deja[0]
            reperes.append(f"DÉJÀ servis ({g.id}) : {s:,.0f} en {j} jours, soit {100 * s / cl[0]:.0f} % d'une année de ces clients possibles ; une partie attendait le "
                           "produit, mais une année entière en sert rarement moins")
    carnet = "\n".join(_ligne(g) for g in faits)
    msg = (_dossier(q, c).split("\n\nRAISONNEMENT")[0] + "\n\nREPÈRES\n- " + "\n- ".join(reperes or ["aucun"]) + "\n\nJUGEMENTS À DONNER\n"
           + "\n".join(f"- {g.id} ({g.unite}{definition(g.unite)}) : {g.quoi}" for g in js) + "\n\nTOUT LE CARNET\n" + carnet)
    # Les valeurs de l'analyste ne sont pas montrées : une réponse ancrée sur la première n'en serait pas une de plus.
    for g in js:
        msg = msg.replace(_ligne(g), f"{g.id} = à juger — {g.quoi}")
    rendus = await asyncio.gather(*(appel(JUGE, msg, 0.3) for _ in range(n)))
    neufs, lectures = {}, list(c.lectures)
    for g in js:
        vs = []
        for x in rendus:
            z = ((x.get("jugements") or {}).get(g.id) if isinstance(x, Mapping) and isinstance(x.get("jugements"), Mapping) else None)
            try:
                v = tuple(float(z[k]) for k in ("bas", "central", "haut"))
            except (KeyError, TypeError, ValueError):
                continue
            if not _bornes(g.unite, *v):
                vs.append(v)
        if len(vs) > n // 2:
            k = float(unites[g.unite]["facteur"])
            b, m, h = (statistics.median(v[i] for v in vs) * k for i in range(3))
            neufs[g.id] = replace(g, bas=b, central=m, haut=h, origine=f"médiane de {len(vs)} jugements")
        else:
            lectures.append(f"{g.id} : {len(vs)} jugement(s) valide(s) sur {n}, valeur de l'analyste gardée")
            neufs[g.id] = g
    x = K.calculer(c.nom, c.formule, {**{g.id: g for g in c.termes}, **neufs}, q, raisonnement=c.raisonnement)
    return replace(x, lectures=tuple(dict.fromkeys((*x.lectures, *lectures))))


async def _libre(appel: C.Appel, q: C.Question, faits: Sequence[C.Grandeur], unites: Mapping[str, Mapping[str, Any]],
                  *, bornes: Sequence[O.Borne] = ()) -> C.Estimation:
    r = K.referentiel()
    unites = {**unites, **r["unites_propres"]}
    par = {g.id: g for g in faits}
    if len(par) != len(faits) or any(i.startswith("J") for i in par) or sum(g.depart for g in faits) > 1:
        raise ValueError("calcul : identifiants uniques, J réservé aux jugements, un seul point de départ")
    carnet = "\n".join(_ligne(g) for g in faits)
    consigne = (ANALYSTE.replace("{briques}", "\n".join(f"   - {x}" for x in K.BRIQUES.values())).replace("{unites}", ", ".join(unites))
                .replace("{propres}", " ; ".join(f'"{u}" = {x["definition"]}' for u, x in r["unites_propres"].items()))
                .replace("{fiche}", _fiche(r)))
    base = f"CARNET\n{carnet}\n\n{_question(q)}"
    message, motifs, retenus, cherche, tour = base, [], [], {}, 0
    for tour in range(1, int(r["tours_max"]) + 1):
        objet = await appel(consigne, message, 0.2)
        if isinstance(objet, Mapping):
            for x in objet.get("a_chercher") or ():
                if isinstance(x, Mapping) and x.get("quoi"):
                    cherche.setdefault(_plat(x["quoi"]), C.Manque("", str(x["quoi"])[:200], str(x.get("unite") or "")))
        bons, refus = lire_proposition(objet, par, unites, q)
        avis = await asyncio.gather(*(evaluer(appel, q, c) for c in bons))
        acceptes = [c for c, a in zip(bons, avis) if a.accepte]
        if len(acceptes) >= len(retenus):  # un tour de correction ne perd pas ce qui était accepté
            retenus = acceptes
        fautes = [f"« {c.nom} » : {f}" for c, a in zip(bons, avis) for f in a.fautes]
        motifs += [f"tour {tour}, code : {x}" for x in refus] + [f"tour {tour}, directeur : {x}" for x in fautes]
        if len(retenus) > 1 or retenus and (not refus and not fautes or tour > 1):
            break                          # un second chemin refusé a droit à UNE correction
        message = (base + "\n\nVOTRE RÉPONSE PRÉCÉDENTE\n" + json.dumps(objet, ensure_ascii=False)[:6000]
                   + ("\n\nREFUSÉ PAR LE CODE\n- " + "\n- ".join(refus) if refus else "")
                   + ("\n\nFAUTES DE CONSTRUCTION RELEVÉES PAR LE DIRECTEUR DE LA RECHERCHE\n- " + "\n- ".join(fautes) if fautes else "")
                   + "\n\nRendez l'objet entier, corrigé.")
    signaux: list[str] = []
    juges: list[C.Calcul] = []
    for c in retenus:
        try:
            x = await _juger(appel, q, c, faits, unites)
            ecart = _moins_que_deja(x, faits, q)
            if ecart:                      # renvoyé une fois à ceux qui jugent, comme un directeur rend une copie
                x = await _juger(appel, q, c, faits, unites, f"VOS PREMIERS JUGEMENTS NE TIENNENT PAS FACE AU RÉALISÉ : {ecart}. Relevez la part servie, ou dites dans "
                                                             "« appui » pourquoi une année entière servirait moins de clients que ces quelques jours")
                ecart = _moins_que_deja(x, faits, q)
            if ecart:
                signaux.append(f"« {c.nom} » : {ecart} : à trancher")
        except C.FormuleRefusee as exc:
            motifs.append(f"« {c.nom} », après jugements : {exc}")
            continue
        v = O.controler(c.nom, x.bas, x.central, x.haut, bornes)
        signaux += v.signaux
        if v.tient:
            juges.append(x)
        else:
            motifs += [f"ordre de grandeur : {z}" for z in v.refus]
    trio = K.concilier([(x.bas, x.central, x.haut) for x in juges]) if juges else None
    if len(juges) > 1:
        e = max(x.central for x in juges) / min(x.central for x in juges)
        if e > float(r["ecart_a_trancher"]):
            signaux.append(f"les chemins s'écartent d'un facteur {e:.1f} : à trancher")
    return C.Estimation(tuple(juges), trio, tuple(signaux), tuple(motifs), tuple(cherche.values()), tour, str(r["version"]))


async def estimer(appel: C.Appel, q: C.Question, faits: Sequence[C.Grandeur], unites: Mapping[str, Mapping[str, Any]],
                  *, bornes: Sequence[O.Borne] = (), choix: Sequence[Mapping[str, Any]] = (),
                  precedent: Mapping[str, tuple[float, float, float]] | None = None, avant: Sequence[tuple[float, float, float]] = (),
                  derniere: C.Derniere | None = None) -> C.Estimation:
    r = K.referentiel()
    tenus: Mapping[str, Any] | None = None
    rouverts: Mapping[str, Any] = {}
    if derniere is not None:
        tenus, choix, rouverts = await G.reviser(appel, q, faits, choix, derniere)
    appuis = derniere.appuis if derniere is not None else None
    calculs, motifs, manques, choix, juges = await G.par_calculs_types(appel, q, faits, choix, precedent, tenus, appuis)
    motifs += [f"rouvert, {k.removeprefix('case:')} : {' ; '.join(z[:120] for z in v)}" for k, v in rouverts.items()]
    tenus, signaux = [], []
    for c in calculs:
        v = O.controler(c.nom, c.bas, c.central, c.haut, bornes)
        if v.tient:
            tenus.append((c, v.signaux))
        else:
            motifs += [f"ordre de grandeur : {z}" for z in v.refus]
    # Un chemin contesté par un repère sort s'il en reste un qui ne l'est pas ; seul, il reste, signalé.
    sains = [(c, s) for c, s in tenus if not s] or tenus
    motifs += [f"écarté, contesté par un repère : {z}" for c, s in tenus if (c, s) not in sains for z in s]
    if not sains and q.jeu == C.AU_PIC:      # rien de publié ne rattraperait une formule fausse : on dit ce qui manque
        return C.Estimation((), None, (), (*motifs, "aucun calcul ne tient pour ce produit pas encore vendu"), tuple(manques), 1, str(r["version"]), choix=choix, juges=juges)
    if not sains and avant:                      # une année lointaine que rien de publié ne porte : l'année d'avant, et une croissance qui s'use
        try:
            c, j = await G.suite(appel, q, faits, avant, int(r["jugements"]), bornes, tenus, appuis)
        except G.Non as exc:
            motifs.append(str(exc))
        else:
            v = O.controler(c.nom, c.bas, c.central, c.haut, bornes)
            if v.tient:
                return C.Estimation((c,), (c.bas, c.central, c.haut), (*v.signaux, "aucun budget ni clientèle publié ne porte sur cette année : prolongée depuis l'année d'avant"), tuple(motifs), (), 1,
                                    str(r["version"]), choix=choix, juges={**juges, **j})
            motifs += [f"ordre de grandeur : {z}" for z in v.refus]
    if not sains:
        e = await _libre(appel, q, faits, unites, bornes=bornes)
        return replace(e, motifs=(*motifs, "aucun calcul type ne tient : formule libre", *e.motifs), a_chercher=tuple(dict.fromkeys((*manques, *e.a_chercher))))
    signaux = [z for _, s in sains for z in s]
    xs = [c for c, _ in sains]
    e = max(c.central for c in xs) / min(c.central for c in xs)
    if e > float(r["ecart_a_trancher"]):
        signaux.append(f"les chemins s'écartent d'un facteur {e:.1f} : à trancher")
    elif len(xs) > 1:                  # deux chemins concordent : on affine ceux-là, on ne paie pas pour en ouvrir un troisième
        manques = [z for z in manques if z.besoin.partition(".")[0] in {c.nom for c in xs}]
    return C.Estimation(tuple(xs), K.concilier([(c.bas, c.central, c.haut) for c in xs]), tuple(signaux), tuple(motifs), tuple(manques), 1, str(r["version"]), choix=choix, juges=juges)
