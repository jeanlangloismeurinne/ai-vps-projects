#!/usr/bin/env bash
# TEST NÉGATIF de `check_developpement.py` — au moins une mutation par garde.   bash checks/negatif_developpement.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_developpement.py"
mutations=(
"app/modules/recherche/developpement.py¦tuple(statistics.median(t[c][z] for _, t in rs) for z in range(3))¦rs[0][1][c]¦[D1] la médiane"
"app/modules/recherche/developpement.py¦ and _plat(p.get(\"phrase\")) in _plat(textes.get(str(p.get(\"document\")), \"\")):¦:¦[D1] une preuve"
"app/modules/recherche/developpement.py¦ or not t[\"lancement\"][1] <= t[\"pic\"][1] <= t[\"exclusivite\"][1]:¦:¦[D1] un lancement après"
"app/modules/recherche/developpement.py¦if 0 <= b and h <= 0.95 else None¦¦[D1] ni certitude"
"app/modules/recherche/developpement.py¦        if len(rs) <= n // 2:¦        if not rs:¦[D1] deux réponses"
"app/modules/recherche/enquete.py¦    if suppose_approuve:¦    if False:¦[D2] la probabilité"
"app/modules/recherche/releve.py¦                return any(seul(lignes[z])¦                return False and any(seul(lignes[z])¦[D3] un chiffre seul parmi"
"app/modules/recherche/releve.py¦                if j is None or not seul(lignes[j]):¦                if j is None:¦[D3] un chiffre seul sans voisin"
"app/modules/recherche/releve.py¦        return next((x for x in connues if nu(x) == nu(u)), u)¦        return u¦[D3] une unité mal"
"app/modules/recherche/releve.py¦                if chiffre_indecidable(sources,¦                if False and chiffre_indecidable(sources,¦[D3] le fait d'un graphique"
"app/modules/recherche/rangement.py¦if n[\"contenu\"].get(\"genre\", SOCIETE) == genre]      #¦]      #¦[D4] rangé à part"
"app/modules/recherche/rangement.py¦\"manques\": list(d.manques), \"faits\": sorted(faits)¦\"manques\": list(d.manques), \"faits\": []¦[D4] un fait rayé"
"app/modules/recherche/releve.py¦                        and echelle_du_tableau(sources,¦                        and False and echelle_du_tableau(sources,¦[D3] « 55,000 patients »"
"app/modules/recherche/developpement.py¦abs(sum(x[1] for x in t.values()) - 1) > 0.02¦False¦[D5] des parts"
"app/modules/recherche/developpement.py¦or any(t[i][1] > m + 1e-9 for i, m in ids.items())¦¦[D5] un produit ne sert"
"app/modules/recherche/releve.py¦    for marche, ls in DV.marches(pics).items():¦    for marche, ls in ():¦[D5] ensemble"
"app/modules/recherche/developpement.py¦if len(ps) > n // 2)¦if False)¦[D5] un client servi"
"app/modules/recherche/releve.py¦        parts = dernieres if memes else await¦        parts = await¦[D6] le partage"
"app/modules/recherche/developpement.py¦    if not ls or any((x.cle, v) not in par for x in ls for v in VARIABLES.values()):¦    if True:¦[D6] le calendrier"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
