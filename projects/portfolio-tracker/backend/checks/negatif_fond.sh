#!/usr/bin/env bash
# TEST NÉGATIF de `check_fond.py` — au moins une mutation par garde.   bash checks/negatif_fond.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_fond.py"
F=app/modules/recherche/fond.py
mutations=(
"$F¦            out.append(Tache(VENTES, li, x.nom, R.ventes_vues(d.k, li)))¦            pass¦[F1] chaque ligne"
"$F¦    await depot.ajouter({**note, \"issue\": COMMENCE,¦    0 and await depot.ajouter({**note, \"issue\": COMMENCE,¦[F1] le début"
"$F¦    if en_developpement(d.k) and¦    if False and¦[F1] une société qui"
"$F¦        if vains:¦        if False:¦[F2] un travail vain"
"$F¦(t[\"nature\"], t[\"cible\"], t[\"vu\"]) == (x.nature, x.cible, x.vu)¦(t[\"nature\"], t[\"cible\"]) == (x.nature, x.cible)¦[F2] sauf si"
"$F¦        elif coupes >= int(r[\"interruptions_max\"]):¦        elif False:¦[F2] deux fois"
"$F¦        elif depense >= plafond:¦        elif False:¦[F2] le plafond"
"$F¦faire(x, d, min(reste, float(r[\"fond\"][\"plafond_d_un_travail\"])))¦faire(x, d, float(r[\"fond\"][\"plafond_d_un_travail\"]))¦[F2] un travail ne reçoit"
"$F¦ECHEC, f\"panne : {type(exc).__name__}: {exc}\"[:500]¦ECHEC, \"panne\"¦[F3] une panne"
"$F¦if r not in envoi.declarees]¦]¦[F3] la dépense"
"$F¦            return CD.Resultat(CD.INDISPONIBLE, depense=depense,¦            return CD.Resultat(CD.EN_COURS, depense=depense,¦[F3] en cours"
"app/modules/etude/coeur.py¦(bool(referentiel()[\"travail_de_fond\"]) or dossier in monde.de_fond)¦True¦[F4] coupé"
"app/modules/etude/coeur.py¦ or dossier in monde.de_fond)¦)¦[F4] allumé pour une seule"
"app/modules/etude/coeur.py¦            continue                                    # votre pause¦            pass                                    # votre pause¦[F4] votre pause"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
