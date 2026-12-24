#!/usr/bin/env bash
# TEST NÉGATIF de `check_decoupages.py` — au moins une mutation par garde.   bash checks/negatif_decoupages.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_decoupages.py"
D=app/modules/carte/decoupages.py
T=app/modules/connaissance/dates.py
C=app/modules/carte/contrat.py
mutations=(
"$T¦        if x <= au_plus:¦        if True:¦[D1] une date à venir"
"$T¦lignes[:tete]¦lignes¦[D1] une date à venir"
"$D¦        pres = \" \".join(lignes[max(0, i - 1):i + 3])¦        pres = \"of sales 1%\"¦[D2] une part et sa base"
"$D¦m.get(\"publie_le\") or K.date_ecrite(lignes, au_plus=le)¦m.get(\"publie_le\")¦[D2] du plus récent"
"$D¦        if date < seuil:¦        if False:¦[D2] ni document"
"$D¦ or forme(x) not in vues)¦ or True)¦[D2] ni document"
"$D¦ and ph in _norme(p[\"texte\"])¦¦[D3] un chiffre ou une phrase"
"$D¦            if not nom or nom.lower() not in tout:¦            if not nom:¦[D3] un chiffre ou une phrase"
"$D¦        d[\"parties\"] = _complementaires(d[\"parties\"])¦        pass¦[D3] de même quand"
"$D¦            return (-haut, -bas) if¦            return (bas, haut) if¦[D3] en chiffres"
"$D¦max(0.0, m + secteur - total)¦0.0¦[D4] une part de tout le groupe"
"$D¦    if ecart is None:¦    if False:¦[D4] un poids sans croissance"
"$D¦    if abs(out[\"enjeu\"]) < float(r[\"enjeu_min\"]):¦    if False:¦[D4] un poids sans croissance"
"$D¦    if m / total < float(r[\"poids_min\"]):¦    if False:¦[D4] trop légère"
"$D¦max(eligibles, key=lambda a: a[\"enjeu\"], default=None)¦min(eligibles, key=lambda a: a[\"enjeu\"], default=None)¦[D4] l'axe dont les parties"
"$D¦                if p[\"conseil\"] == A_PART and p[\"fourchette\"][0] <= 0:¦                if False:¦[D4] des sous-lignes sans"
"$D¦ if couvert >= .97 else []¦¦[D4] un métier de trop"
"$D¦len(publiees) >= 2 else []¦False else []¦[D4] des ventes publiées"
"$D¦            if [coeur.forme(r.nom) for r in sous] != [coeur.forme(x) for x in retenues]:¦            if True:¦[D4] une carte qui suit déjà"
"$C¦        if len(noms) == 1 or len({coeur.forme(x) for x in noms}) < len(noms):¦        if False:¦[D5] une seule sous-ligne"
"$C¦        rangs[i + 1:j] = neuves¦        rangs[i:j] = neuves¦[D5] les sous-lignes refaites"
"$D¦    if c is None or c.empreinte != carte:¦    if c is None:¦[D6] rien sans votre demande"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
