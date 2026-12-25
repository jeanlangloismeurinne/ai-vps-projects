#!/usr/bin/env bash
# TEST NÉGATIF de `check_chronique.py` — au moins une mutation par garde.   bash checks/negatif_chronique.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_chronique.py"
C="app/modules/chronique/contrat.py"; R="app/modules/recueil/coeur.py"
mutations=(
"$C¦COURS, cours[\"le\"], {¦COURS, le, {¦[H1] le cours est rangé"
"$C¦        return neuf¦        return True¦[H1] rejouer"
"$C¦\"tous\", \"developpement\")¦\"developpement\")¦[H2] la valeur du jour se refait"
"$C¦{k: page.get(k) for k in _DE_LA_PAGE}¦dict(page)¦[H2] la pièce ne garde"
"$C¦(\"bas\", \"central\", \"haut\", \"taux\", ¦(\"bas\", \"central\", \"haut\", ¦[H2] la fourchette et le taux"
"$C¦    e = empreinte(contenu)¦    e = empreinte([contenu, id(contenu), len(depot._pieces)])¦[H3] des chiffres inchangés"
"$C¦    e = empreinte(contenu)¦    e = \"0\" * 64¦[H3] un chiffre qui bouge"
"$C¦or sans_page or¦or¦[H4] sans page"
"$C¦if consensus and consensus.get(\"lignes\"):¦if consensus:¦[H4] une réponse vide"
"$R¦if a.famille != A.AGREGATEUR or not a.sait(genre):¦if not a.sait(genre):¦[H5] l'agrégateur seul"
"$R¦manque = t.detail or t.raison¦manque = t.raison¦[H5] hors de l'offre"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
