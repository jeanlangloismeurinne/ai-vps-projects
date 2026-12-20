#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_api.py` — l'écran de la carte des sources de profit (M6 lot 3c : G7, G10). Chaque
# mutation casse une promesse de la route ou de la vue des pièces et exige exit≠0 + FAIL sur l'assert NOMMÉ +
# bilan atteint (harnais `_negatif.sh`). Le check dépend de FastAPI : il tourne dans l'IMAGE.
#   bash checks/negatif_carte_api.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_api.py"
API="app/api/carte_v2.py"
EC="app/modules/carte/ecran.py"
RG="app/modules/carte/rangement.py"
CC="app/modules/carte/coeur.py"

mutations=(
# [A1] sans connaissance, l'écran n'a plus de pièces : la route ne les demande plus.
"$API¦    return await CARTE.vue_ecran(monde.cartes, emetteur, connaissance=c, connaissance_depot=monde.connaissance,¦    return await CARTE.vue_ecran(monde.cartes, emetteur, connaissance=None, connaissance_depot=None,¦[A1] une société sans carte se lit"
# [A1] les bornes de la validation écrites en dur.
"$RG¦        \"regles_validation\": {**{k: int(section[k]) for k in (\"motif_min\",¦        \"regles_validation\": {**{k: 99 for k in (\"motif_min\",¦[A1] l'écran reçoit les bornes de la validation"
# [A2] les clés des éléments servies sous une autre forme que celle de la carte.
"$RG¦\"cles\": [list(e.cle()) for e in c.carte.elements],¦\"cles\": [[e.nom, e.marche] for e in c.carte.elements],¦[A2] la clé de chaque élément est servie"
# [A2] les pièces des débats proposés ne sont plus montrées.
"$EC¦        out.extend(d.piece for d in carte.debats)¦        pass¦[A2] chaque sorte de pièce est montrée"
# [A2] les pièces des listes ne sont plus montrées.
"$EC¦        out.extend(l.piece for l in carte.listes if l.piece is not None)¦        pass¦[A2] chaque sorte de pièce est montrée"
# [A2] le surlignage décalé d'une ligne.
"$EC¦\"citee\": p.ligne_debut <= premiere + i <= fin_montree}¦\"citee\": p.ligne_debut + 1 <= premiere + i <= fin_montree + 1}¦[A2] les lignes surlignées sont exactement celles de la citation"
# [A2] la citation montrée seule, sans lignes autour.
"$EC¦    autour, citees_max = int(reglage[\"lignes_autour\"]), int(reglage[\"lignes_citees_max\"])¦    autour, citees_max = 0, int(reglage[\"lignes_citees_max\"])¦[A2] chaque citation se montre avec des lignes autour"
# [A2] la valeur de la source n'est plus dite.
"$EC¦        out[ident] = {\"manque\": manque, \"valeur\": asdict(pl.valeur),¦        out[ident] = {\"manque\": manque, \"valeur\": None,¦[A2] ce que vaut la source aujourd'hui est dit"
# [A3] la page de fin n'est plus distinguée de celle du début.
"$EC¦pd, pf = page_de(courante.pages, p.ligne_debut), page_de(courante.pages, p.ligne_fin)¦pd = pf = page_de(courante.pages, p.ligne_debut)¦[A3] une citation dans un PDF dit sa page"
# [A3] la page lue dans une lecture d'une autre version.
"$EC¦        if courante is not None and courante.lecteur == p.lecteur:¦        if courante is not None:¦[A3] document relu sous un autre lecteur"
# [A3] les lignes lues dans la lecture courante plutôt que dans celle de la citation.
"$EC¦            lignes = await K.lire_lignes(connaissance_depot, p.empreinte, p.lecteur,¦            lignes = await K.lire_lignes(connaissance_depot, p.empreinte, \"9.9.9\",¦[A3] document relu sous un autre lecteur"
# [A3] une citation longue n'est plus coupée.
"$EC¦        fin_montree = min(p.ligne_fin, p.ligne_debut + citees_max - 1)¦        fin_montree = p.ligne_fin¦[A3] une citation plus longue que le plafond est coupée"
# [A3] la coupure n'est plus dite.
"$EC¦\"lignes_coupees\": p.ligne_fin > fin_montree,¦\"lignes_coupees\": False,¦[A3] une citation plus longue que le plafond est coupée"
# [A2] les pièces des métiers, des sous-marchés et des débats validés ne sont plus montrées.
"$EC¦            out.extend([m.piece] if m.piece is not None else [])¦            pass¦[A2] chaque sorte de pièce est montrée"
"$EC¦            out.extend(s.piece for s in m.sous_marches if s.piece is not None)¦            pass¦[A2] chaque sorte de pièce est montrée"
"$EC¦        out.extend(d.piece for d in v.debats if d.piece is not None)¦        pass¦[A2] chaque sorte de pièce est montrée"
# [A3] une pièce inconnue de M3 est omise.
"$EC¦            out[ident] = {\"manque\": \"pièce inconnue¦            continue\n            out[ident] = {\"manque\": \"pièce inconnue¦[A3] une pièce inconnue de la base de connaissance est nommée"
# [A3] une lecture disparue fait planter l'écran au lieu d'être nommée.
"$EC¦        except KeyError:¦        except ZeroDivisionError:¦[A3] la lecture de la citation a disparu"
# [A3] la connaissance sans son dépôt est acceptée.
"$RG¦    if (connaissance is None) != (connaissance_depot is None):¦    if False:¦[A3] la connaissance sans son dépôt : refusé"
# [A4] le corps de la validation accepte un auteur.
"$API¦    debats: list[dict[str, Any]]¦    debats: list[dict[str, Any]]\n    auteur: str = \"\"\n    le: str = \"\"¦[A4] un corps qui porte un auteur ou une date"
# [A4] un geste refusé devient une erreur muette du serveur.
"$API¦            raise HTTPException(status_code=409, detail=str(e))¦            raise HTTPException(status_code=500, detail=\"erreur\")¦[A4] la carte refaite depuis"
# [A4] lot 5a : l'aperçu ne rejoue pas vos corrections, ou ne refuse pas une carte refaite ; la validation les perd.
"$API¦            return await CARTE.apercu(T.monde_en_base(conn).cartes, emetteur, carte=corps.carte, gestes=corps.gestes)¦            return {\"arbre\": [], \"sorts\": []}¦[A4] l'aperçu de vos corrections"
"$API¦            raise HTTPException(409, detail=str(e)) from None   # aperçu : la carte refaite depuis¦            return {}¦[A4] l'aperçu de vos corrections"
"$API¦                                  axes=corps.axes, gestes=corps.gestes, abandons=corps.abandons,¦                                  axes=corps.axes,¦[A4] la validation est signée"
# [A4] la validation signée d'un autre que l'utilisateur.
"$API¦auteur=T.UTILISATEUR, motif=corps.motif,¦auteur=\"gerant\", motif=corps.motif,¦[A4] la validation est signée de l'utilisateur"
# [A4] la validation datée d'autre chose que du jour du serveur.
"$API¦                                  le=date.today().isoformat(), debats=corps.debats,¦                                  le=\"2001-01-01\", debats=corps.debats,¦[A4] la validation est signée de l'utilisateur"
# [A5] la route importe l'intérieur d'un module.
"$API¦from app.modules.carte import contrat as CARTE¦from app.modules.carte import contrat as CARTE\nfrom app.modules.carte import ecran  # noqa: F401¦[A5] la route n'importe des modules que leurs"
# [A7] lot 5b-1 : le chat sans les pièces de l'écran, sans vos corrections en cours, ou une question refusée muette.
"$API¦        pieces = (await _vue(monde, emetteur))[\"pieces\"] or {}¦        pieces = {}¦[A7] le modèle reçoit les pièces de l'écran"
"$API¦emetteur, carte=corps.carte, gestes=corps.gestes,¦emetteur, carte=corps.carte, gestes=[],¦[A7] le chat répond, sa dépense et le budget sont rendus ; il voit vos corrections"
"$API¦            raise HTTPException(409, str(e)) from None   # refusée avant tout appel au modèle¦            raise HTTPException(500, \"erreur\") from None¦[A7] le chat : un corps qui porte un auteur"
# [A6] le réglage de l'écran n'est plus vérifié.
"$CC¦    if not isinstance(ec, Mapping) or int(ec.get(\"lignes_autour\", -1)) < 0 or int(ec.get(\"lignes_citees_max\", 0)) < 1:¦    if False:¦[A6] le réglage de l'écran absent ou hors bornes"
)

source "$(dirname "$0")/_negatif.sh"
run_mutations
