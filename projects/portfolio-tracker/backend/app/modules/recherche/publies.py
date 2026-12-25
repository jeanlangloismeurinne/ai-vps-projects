"""Les ventes de l'exercice en cours que la société publie en TEXTE, et que ses comptes déposés ne portent pas (pur).

*Ce que ferait un vrai fonds* : une société européenne ne dépose de comptes chiffrés qu'une fois l'an ; ses trimestres sont dans des communiqués. L'analyste les reporte dans son tableau, après avoir vérifié
que les activités s'additionnent au total du groupe. Constaté sur Schneider le 2026-12-25 : trois trimestres au carnet, et l'année 2026 estimée depuis l'exercice 2025.

La preuve est l'addition, jamais le libellé : une période n'entre que si, dans un MÊME document, une vente de chaque activité de premier niveau et un total de la société tombent juste ensemble. Une région
aussi tombe juste (Amérique du Nord = ses deux activités) : seule la plus grande somme de la période compte, et elle doit peser ce que pèse le dernier exercice publié. Sans preuve, rien n'est ajouté.
"""
from __future__ import annotations

import itertools
from dataclasses import replace
from datetime import date
from typing import Any

from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from .coeur import referentiel
from .enquete import FLUX, VENTES, _annuel, _jours, bout_a_bout


def completer(k: m7.Classeur, carnet: CN.CarnetLu) -> m7.Classeur:
    """Le classeur, avec les périodes prouvées en colonnes publiées ; le même objet si rien ne s'ajoute. Rien n'est rangé : cela se recalcule à chaque lecture."""
    r = referentiel()["publies_en_texte"]
    exercices = sorted((c for c in k.colonnes_publiees() if c.genre == m7.EXERCICE), key=lambda c: c.fin)
    base = next((x.total for x in k.raccords if exercices and x.colonne == exercices[-1].id), None)
    premieres = tuple(x.cle for x in k.lignes if x.genre == m7.REVENU and x.parent is None and any(y.ligne == x.cle and y.variable == VENTES and y.central and exercices and y.colonne == exercices[-1].id for y in k.cases))
    if not base or not premieres:
        return k
    jusqu_au = max(c.fin for c in k.colonnes_publiees() if c.fin)
    au_an = _annuel(base, exercices[-1].debut, exercices[-1].fin)
    par: dict[tuple[str, str], dict[str, dict[tuple[tuple[str, str], ...], dict[float, Any]]]] = {}
    for x in carnet.faits:
        f = x.fait
        if f.statut != CN.REALISE or f.portee != CN.SOCIETE or f.preuve.rang != "societe" or tuple(f.dimension) != FLUX or not f.debut or f.debut <= exercices[-1].fin or f.fin <= jusqu_au or len(f.lignes) > 1 or f.bas != f.haut:
            continue
        v = round(f.central * _jours(f.debut, f.fin) / 365.25, 2)
        par.setdefault((f.debut, f.fin), {}).setdefault(f.preuve.document, {}).setdefault(tuple(f.lignes), {}).setdefault(v, f)
    prouvees: dict[tuple[str, str], tuple[float, dict[tuple[str, str], tuple[float, Any]]]] = {}
    for (debut, fin), docs in par.items():
        for ls in docs.values():
            if any((c,) not in ls for c in premieres):
                continue
            for vs in itertools.product(*(ls[(c,)].items() for c in premieres)):
                somme = sum(v for v, _ in vs)
                t = next((t for t in ls.get((), {}) if abs(somme / t - 1) <= float(r["tolerance"])), None) if somme > 0 else None
                if t is not None and t > prouvees.get((debut, fin), (0.0, {}))[0] and float(r["poids_min"]) <= _annuel(t, debut, fin) / au_an <= float(r["poids_max"]):
                    prouvees[(debut, fin)] = (t, dict(zip(premieres, vs)))
    if not prouvees:
        return k
    a, b = (int(x) for x in r["trimestre_jours"])
    gardees = {p: x for p, x in prouvees.items() if a <= _jours(*p) <= b}
    trimestres = [(m7.Colonne("", m7.TRIMESTRE, *p, ""), x[0]) for p, x in gardees.items()]
    for p, x in prouvees.items():                         # un cumul que ses trimestres composent ne se compte pas une seconde fois
        fait = bout_a_bout(trimestres, _un_an_apres(p[0]))
        if p not in gardees and not (fait and fait[1] >= p[1]):
            gardees[p] = x
    colonnes, cases, raccords = [], [], []
    for (debut, fin), (t, vs) in sorted(gardees.items(), key=lambda z: z[0][1]):
        i, genre = f"{debut}→{fin}", m7.TRIMESTRE if a <= _jours(debut, fin) <= b else m7.PERIODE
        colonnes.append(m7.Colonne(i, genre, debut, fin, f"{'trimestre' if genre == m7.TRIMESTRE else 'période'} du {debut} au {fin}, lu dans un communiqué de la société"))
        raccords.append(m7.Raccord(i, t, sum(v for v, _ in vs.values()), 0.0, "boucle", "ventes lues dans un communiqué : les activités s'additionnent au total de la société"))
        cases += [m7.Case(c, VENTES, i, m7.PUBLIE, v, v, v, ({"document": f.preuve.document, "adresse": f.preuve.adresse, "phrase": f.preuve.phrase[:300], "fait": f.cle},)) for c, (v, f) in vs.items()]
    n = max((i for i, c in enumerate(k.colonnes) if c.genre != m7.PROJECTION), default=-1) + 1
    return replace(k, colonnes=(*k.colonnes[:n], *colonnes, *k.colonnes[n:]), cases=(*k.cases, *cases), raccords=(*k.raccords, *raccords))


def _un_an_apres(debut: str) -> str:
    return date.fromordinal(date.fromisoformat(debut).toordinal() + 364).isoformat()
