#!/usr/bin/env bash
# TEST NÉGATIF de `check_seance_lecture.py` — au moins une mutation par garde.   bash checks/negatif_seance_lecture.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_seance_lecture.py"
L="app/modules/seance/lecture.py"; A="app/modules/seance/alerte.py"; V="app/modules/seance/suivi.py"
mutations=(
"$L¦for p in decision[\"points\"] if p[\"sorte\"] != C.CHIFFRE}¦for p in decision[\"points\"]}¦[V1] les signes non chiffrés"
"$L¦(f\". Ce que nous savions déjà : {savait}\" if savait else \"\")¦\"\"¦[V1] un débat dit"
"$L¦            if K.extrait_introuvable([phrase], [m]) is not None:¦            if False:¦[V2] une phrase que le document"
"$L¦            elif deja_ecrit and K.normaliser(phrase) in deja_ecrit:¦            elif False:¦[V2] une phrase recopiée"
"$L¦            anciennes = await avant(c[\"depot\"])¦            anciennes = ()¦[V2] sans le rapport"
"$L¦            if v != SANS_EFFET and voix > n // 2:¦            if v != SANS_EFFET and voix > 1:¦[V3] trois avis"
"$L¦                if meme is None:¦                if True:¦[V3] deux phrases"
"$L¦C.DIT if a[\"verdict\"] in RASSURE else C.A_LIRE¦C.A_LIRE¦[V3] ce qui rassure"
"$L¦x.get(\"verdict\") in VERDICTS[q[\"genre\"]]¦x.get(\"verdict\")¦[V3] un verdict hors"
"$L¦        if not bonnes:¦        if False:¦[V4] releve sans réponse"
"$L¦        if len(avis) <= n // 2:¦        if False:¦[V4] avis sans réponse"
"$L¦ and rates[c[\"cle\"]] < int(C.referentiel()[\"lecture\"][\"essais_max\"])¦¦[V4] trois essais"
"$V¦ and not (c[\"genre\"] == \"depot\" and c[\"cle\"] in vus)¦¦[V5] le document lu quitte"
"$L¦ and c[\"cle\"] not in lus¦¦[V5] lu une fois"
"$L¦        if usd >= float(r[\"plafond_usd\"]):¦        if False:¦[V5] le plafond"
"$L¦            if n + len(x) > taille and morceau:¦            if n + len(x) > taille and morceau and out:\n                break\n            if n + len(x) > taille and morceau:¦[V5] un long document"
"$V¦if x[\"identifiant\"] not in connus]¦]¦[V6] seule la publication"
"$V¦ and depots.get(\"publications\") is None:¦:¦[V6] une société suivie"
"$V¦        return [] if depots[\"panne\"] else [¦        return [¦[V6] une page en panne"
"$A¦raison_sociale=raison_sociale, decision=ds[-1], pannes=neuves, adresse=adresse)):¦raison_sociale=raison_sociale, decision=ds[-1], pannes=neuves, adresse=adresse)) and False:¦[V7] un envoi raté"
"$A¦c[\"rang\"] not in dits | lus¦c[\"rang\"] not in lus¦[V7] rien ne se dit"
"$A¦ and not (c[\"genre\"] == \"depot\" and c[\"cle\"] in vus)¦¦[V7] le message porte"
"$A¦.replace(\"<\", \"&lt;\")¦¦[V7] un texte venu"
"$A¦    revue = any(c[\"niveau\"] == C.REVUE for c in xs)¦    revue = False¦[V7] la date de revue"
"$A¦neuves = [p for p in pannes if p not in (passages[-2][\"pannes\"] if len(passages) > 1 else [])]¦neuves = list(pannes)¦[V7] une panne qui commence"
"$A¦key=lambda c: (c[\"niveau\"] != C.REVUE, ¦key=lambda c: (¦[V7] la revue d'abord"
"$L¦C.DIT if a[\"verdict\"] in RASSURE else C.A_LIRE¦C.REVUE¦[V8] un signe relevé"
"$L¦    if not r[\"actif\"] or not ds¦    if not ds¦[V8] débrayée"
"$L¦ or ds[-1][\"decision\"] not in C.SUIVIES:¦:¦[V8] une société écartée"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
