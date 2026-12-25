#!/usr/bin/env bash
# TEST NÉGATIF de `check_recherche.py` — au moins une mutation par garde.   bash checks/negatif_recherche.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_recherche.py"
CO=app/modules/recherche/coeur.py
DO=app/modules/recherche/dossier.py
DH=app/modules/recherche/dehors.py
OG=app/modules/ordres/contrat.py
mutations=(
"$DO¦x.get(\"publie_le\") or K.date_ecrite(textes[x[\"empreinte\"]], au_plus=str(x.get(\"lue_le\") or \"\"))¦x.get(\"publie_le\")¦[L9] un document que son site"
"$DO¦x.get(\"publie_le\") or K.date_ecrite(textes[x[\"empreinte\"]], au_plus=str(x.get(\"lue_le\") or \"\"))¦K.date_ecrite(textes[x[\"empreinte\"]], au_plus=str(x.get(\"lue_le\") or \"\")) or x.get(\"publie_le\")¦[L9] un document que son site"
"$DO¦au_plus=str(x.get(\"lue_le\") or \"\")¦au_plus=\"2999-01-01\"¦[L9] un document que son site"
"$CO¦    exige(0 < float(p[\"couverture\"]) <= 1,¦    exige(True,¦[L1] refusé : couverture nulle"
"$CO¦    exige(int(r[\"synthese\"][\"moteurs\"]) >= 1 and¦    exige(True or¦[L1] refusé : aucun jugement en tête"
"$CO¦    exige(float(r[\"pente\"][\"cassure\"]) > 1,¦    exige(True,¦[L1] refusé : cassure"
"$CO¦        exige(mid in mc and lt in¦        exige(True or lt in¦[L1] refusé : pente vers"
"$CO¦    exige(len(d[\"genres\"]) > 0 and¦    exige(True or¦[L1] refusé : genre de document"
"$CO¦    exige(set(d[\"mots_d_echelle\"]) ==¦    exige(True or set(d[\"mots_d_echelle\"]) ==¦[L1] refusé : échelle sans mot"
"$CO¦    exige(set(r[\"dehors\"][\"rang_par_critere\"].values()) <=¦    exige(True or set(r[\"dehors\"][\"rang_par_critere\"].values()) <=¦[L1] refusé : rang de source"
"$CO¦    exige(set(r[\"societe\"][\"bornes\"]) <= set(variables),¦    exige(True,¦[L1] refusé : borne d'une variable"
"$CO¦    exige(int(f[\"jours\"]) > 0 and¦    exige(True or¦[L1] refusé : un travail plus cher"
"$CO¦        return lg_.parent if¦        return cle if¦[L2] par poids"
"$CO¦        elif c.debats:¦        elif False:¦[L2] une hypothèse touchée"
"$CO¦        elif lg is not None and lg.statut in statuts_toujours:¦        elif False:¦[L2] coûts, société"
"$CO¦            attente.append(c) ¦            hors.append(c) ¦[L2] une ligne pas encore vendue"
"$CO¦    dans.sort(key=lambda c: -(c.poids or 0.0))¦    dans.reverse()¦[L2] trié"
"$CO¦    if len(passe) >= 2 and max(passe) >= f * min(passe):¦    if False:¦[L3] un historique cassé"
"$CO¦    if debats:¦    if False:¦[L3] une ligne débattue"
"$DO¦    return premiers + [x for x in tries if x not in premiers]¦    return tries¦[L9] le dernier document"
"$DO¦        if total + len(bloc) > plafond:¦        if False:¦[L9] au-delà du plafond"
"$DO¦[f\"L{n}: {l}\" for n, l in enumerate(lignes, 1)]¦list(lignes)¦[L9] entiers"
"$DO¦    return n * float(d[\"echelles\"][echelle]), C.Piece(¦    return n, C.Piece(¦[L9] la valeur est calculée"
"$DO¦    if doc is None:¦    if False:¦[L9] refusé : un document non montré"
"$DO¦    if en_pourcent != (echelle == \"pourcent\"):¦    if False:¦[L9] refusé : un pourcentage"
"$DO¦    if echelle not in d[\"echelles\"]:¦    if False:¦[L9] refusé : une échelle inconnue"
"$DO¦    if echelle_non_ecrite(phrase, echelle, r):¦    if False:¦[L9] refusé : une échelle que la phrase"
"$DO¦not in \" \".join(phrase.casefold().split()):¦not in \"\":¦[L9] un cabinet compte"
"$DH¦        exclues = frozenset(e for e, _, _ in non_admis)¦        exclues, non_admis = frozenset(), []¦[L11] les documents rapportés"
"$DH¦f\"déjà au dossier (lu comme {x['genre']})\"¦\"omis\"¦[L11] ce qui ne se montre pas"
"$DH¦        if total + len(bloc) > plafond:¦        if False:¦[L11] au-delà du plafond"
"$DH¦        if E.page_investisseurs(doc.adresse):¦        if False:¦[L11] le rang, par le code"
"$DH¦        if _plat(cab) not in _plat(phrase):¦        if False:¦[L11] sans cabinet nommé"
"$DH¦        if rang == C.TIERS_PUBLIE:¦        if False:¦[L11] un organisme"
"$DH¦    if not any(ch.isalpha() for ch in sujet):¦    if False:¦[L11] les mots"
"$OG¦            if haut < b.valeur:¦            if False:¦[L19] toute la fourchette sous"
"$OG¦            elif central < b.valeur:¦            elif False:¦[L19] le central seul"
"$OG¦            if bas > b.valeur:¦            if False:¦[L19] au-dessus d'un plafond"
"$OG¦        franchie = refus if b.ferme else signaux¦        franchie = refus¦[L19] une borne souple"
"$OG¦    if not bas <= central <= haut:¦    if False:¦[L19] non finie ou inversée"
"$OG¦        elif not b.valeur / f <= central <= b.valeur * f:¦        elif False:¦[L19] un repère"
"$OG¦not isinstance(f, (int, float)) or not f > 1:¦not isinstance(f, (int, float)):¦[L19] un facteur"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
