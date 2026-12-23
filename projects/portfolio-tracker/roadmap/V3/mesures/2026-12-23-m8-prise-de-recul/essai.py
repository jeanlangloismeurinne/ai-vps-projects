import asyncio, json, os, sys
sys.path.insert(0, "/app")
from app.modules.recueil import contrat as R
CONSIGNE = """Vous êtes analyste dans un fonds. On vous donne une QUESTION du modèle de prévision et un CARNET de faits déjà vérifiés (F1, F2…), chacun avec son périmètre exact. Construisez l'estimation comme un analyste : choisissez le chemin de calcul le plus court et le mieux sourcé que permet le carnet ; ne forcez pas un fait dans un périmètre qui n'est pas le sien. Vous ne calculez pas : vous écrivez la formule, le code calculera.
Rendez un objet JSON : {"chemins": [{"nom": "...", "formule": "F1 * H1 * ...", "resultat": "ce que la formule mesure, avec son unité", "hypotheses": [{"id": "H1", "quoi": "...", "bas": 0, "central": 0, "haut": 0, "appui": "les faits ou le raisonnement"}], "ecarts_de_perimetre": ["..."]}], "recoupement": {"formule": "une vérification indépendante par d'autres faits du carnet", "attendu": "..."}, "manque_le_plus_utile": [{"quoi": "...", "ou_chercher": "..."}], "faits_ecartes": [{"id": "F..", "pourquoi": "..."}]}
Une hypothèse H est un jugement : elle est permise si aucun fait ne la donne, et elle est dite. Deux chemins au plus. Les pourcentages s'écrivent en décimal dans la formule (F porte déjà sa valeur décimale)."""
CAS = {
"RVMD": ("Taille du marché annuel aux États-Unis, en dollars nets encaissés, du traitement de 2e ligne et au-delà du cancer du pancréas (PDAC) porteur d'une mutation RAS, visé par RASONQUE (daraxonrasib), approuvé le 26 août 2026.", [
 ("67530", "nouveaux cas de cancer du pancréas par an aux États-Unis, tous types, toutes mutations, 2026 (SEER)"),
 ("56000", "nouveaux cas de PDAC porteurs d'une mutation RAS par an aux États-Unis (10-Q de la société, d'après l'ACS et Foundation Medicine)"),
 ("0.51", "part des cancers du pancréas découverts au stade métastatique, au diagnostic (SEER)"),
 ("0.80", "part des patients PDAC diagnostiqués à un stade avancé OU métastatique (société)"),
 ("0.74", "part des patients métastatiques recevant une 1re ligne de traitement"),
 ("0.46", "taux de traitement en 2e ligne en métastatique ; la source ne dit pas dans l'extrait si la base est l'ensemble des métastatiques ou les traités en 1re ligne"),
 ("39800", "prix de LISTE de RASONQUE pour 30 jours, en dollars, avant remises (société)"),
 ("30000", "milieu de la fourchette de prix NET mensuel, 28 000 à 32 000 dollars (analyste de Jefferies)"),
 ("6", "durée médiane de traitement, en mois, dans l'essai pivot en cancer du pancréas"),
 ("197600000", "ventes nettes de RASONQUE au T3 2026, environ cinq semaines de commercialisation, stocks initiaux compris (société)"),
 ("5000", "patients ayant reçu RASONQUE aux États-Unis entre le 26 août et le 30 septembre 2026, au moins (société)"),
 ("229410", "nouveaux cas de cancer du poumon par an, tous types (SEER)")]),
"NVDA": ("Chiffre d'affaires de NVIDIA auprès des grands opérateurs de cloud (ligne « Hyperscale ») pour l'année civile 2027, en dollars.", [
 ("180529000000", "chiffre d'affaires Hyperscale de NVIDIA sur les quatre derniers trimestres publiés, clos fin octobre 2026 (société)"),
 ("60136000000", "chiffre d'affaires Hyperscale du dernier trimestre publié, clos fin octobre 2026 (société)"),
 ("0.71", "croissance sur un an du chiffre d'affaires Hyperscale au dernier trimestre (société)"),
 ("750000000000", "dépenses d'investissement des grands opérateurs de cloud, année civile 2026, prévision (S&P Global, cité par la presse)"),
 ("1400000000000", "dépenses d'investissement attendues en 2027 (JPMorgan, cité par la presse ; périmètre exact des sociétés non dit)"),
 ("1600000000000", "dépenses d'investissement attendues en 2027 (Morgan Stanley, cité par la presse ; périmètre exact des sociétés non dit)"),
 ("782300000000", "dépense mondiale de serveurs, tous clients, 2026, prévision (IDC)"),
 ("0.565", "part des serveurs à GPU dans la dépense mondiale de serveurs (IDC)")])}
async def main():
    m = R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"])
    tot = 0
    for t, (q, faits) in CAS.items():
        F = {f"F{i}": float(v) for i, (v, _) in enumerate(faits, 1)}
        msg = "QUESTION\n" + q + "\n\nCARNET\n" + "\n".join(f"F{i} = {v} : {d}" for i, (v, d) in enumerate(faits, 1))
        for essai in (1, 2):
            o, dep = await m.completer(modele="deepseek-ai/DeepSeek-V4.1-Flash-1017", consigne=CONSIGNE, message=msg, temperature=0, max_jetons=8000)
            tot += dep.modeles_usd
            print(f"\n######## {t} essai {essai}")
            for c in o["chemins"]:
                print("*", c["nom"], "|", c["formule"], "|", c["resultat"])
                H = c.get("hypotheses") or []
                for k in ("bas", "central", "haut"):
                    try: print("   ", k, f"{eval(c['formule'], {'__builtins__': {}}, {**F, **{h['id']: float(h[k]) for h in H}}):,.0f}")
                    except Exception as e: print("   ", k, "NON CALCULABLE", e)
                for h in H: print("    H", h["id"], h["quoi"], h["bas"], h["central"], h["haut"], "—", h["appui"][:220])
                for e in c.get("ecarts_de_perimetre") or []: print("    écart :", e[:260])
            print("recoupement :", json.dumps(o.get("recoupement"), ensure_ascii=False)[:700])
            print("manque :", json.dumps(o.get("manque_le_plus_utile"), ensure_ascii=False)[:700])
            print("écartés :", json.dumps(o.get("faits_ecartes"), ensure_ascii=False)[:500])
    print(f"\nDÉPENSE {tot:.4f} $")
asyncio.run(main())
