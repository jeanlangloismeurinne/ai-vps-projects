"""La société fictive des filtres (M5) : ses comptes, partagés par `check_filtres.py` (lot 1) et
`check_filtres_lecture.py` (lot 2). Fictive : aucun chiffre n'est celui d'une société réelle."""
from __future__ import annotations

from app.modules.comptes import contrat as CC

M = 1e6

GENERALISTE = CC.Famille(id="generaliste", libelle="Généraliste", a_un_gabarit=True, auteur="systeme",
                         motif="aucun indice de famille particulière")
BANQUE = CC.Famille(id="bancaire", libelle="Banque", a_un_gabarit=False, auteur="systeme",
                    motif="dépôts de la clientèle = 60 % du total de l'actif")


def _case(ligne, periode, valeur, etat="depose", equation=""):
    origines = () if etat in ("calcule", "compte_zero", "non_depose") else (
        {"document": "doc-fictif", "concept": "Fictif", "form": "rapport", "end": periode[-10:],
         "accn": "0000000000-26-000001"},)
    return CC.Case(ligne=ligne, periode=periode, etat=etat, valeur=valeur, origines=origines, equation=equation)


def fictive(*, tresorerie=500, placements=1500, placements_lt=None, fcf=-600, fcf_avant=-550,
            fin_recente="2026-06-30", nature_recente="douze_mois", fin_avant="2025-06-30",
            dette_un_an=0, dette_lt=0, autres_fin=0, famille=GENERALISTE, sans_flux=False,
            etat_placements="depose", etat_tresorerie="depose"):
    """Un émetteur fictif : un dernier bilan, une période de douze mois récente et une un an avant. Les
    montants sont en millions."""
    B = f"B{fin_recente}"
    R = ("TTM" if nature_recente == "douze_mois" else "FY") + fin_recente
    A = f"FY{fin_avant}"
    periodes = [CC.Periode(B, "dernier_bilan", "instant", fin_recente, f"Dernier bilan au {fin_recente}")]
    if not sans_flux:
        periodes += [CC.Periode(R, nature_recente, "flux", fin_recente,
                                ("Douze mois au " if nature_recente == "douze_mois" else "Exercice clos le ") + fin_recente),
                     CC.Periode(A, "exercice", "flux", fin_avant, f"Exercice clos le {fin_avant}")]
    cases = [
        _case("tresorerie", B, None if etat_tresorerie == "non_depose" else tresorerie * M, etat_tresorerie),
        _case("placements_court_terme", B, None if etat_placements == "non_depose" else placements * M, etat_placements),
        _case("placements_long_terme", B, None if placements_lt is None else placements_lt * M,
              "compte_zero" if placements_lt is None else "depose"),
        _case("dette_financiere_courante", B, dette_un_an * M if dette_un_an else None,
              "depose" if dette_un_an else "compte_zero"),
        _case("dette_financiere_non_courante", B, dette_lt * M if dette_lt else None,
              "depose" if dette_lt else "compte_zero"),
        _case("autres_financements_portant_interet", B, autres_fin * M if autres_fin else None,
              "depose" if autres_fin else "compte_zero"),
        _case("obligations_locatives_courantes", B, 10 * M),
        _case("obligations_locatives_non_courantes", B, 90 * M),
    ]
    if not sans_flux:
        for per, v in ((R, fcf), (A, fcf_avant)):
            cases += [_case("flux_exploitation", per, (v + 100) * M), _case("investissements_corporels", per, 100 * M),
                      _case("flux_de_tresorerie_disponible", per, v * M, "calcule",
                            "flux_de_tresorerie_disponible = flux_exploitation − investissements_corporels"),
                      _case("emissions_d_actions", per, 0.0)]
    return CC.Comptes(emetteur="FICTIVE-FILTRES", etat="reconstitues", famille=famille, document="doc-fictif",
                      periodes=tuple(periodes), cases=tuple(cases),
                      manques=(CC.Manque("fictif", "manque fictif", ""),) if sans_flux else ())
