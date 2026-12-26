# Réunir l'analyse fondamentale (V3) et l'outil Nasdaq

*Réflexion demandée par l'utilisateur le 2026-12-26. PROPOSITION : rien n'est décidé ni construit. Si elle est retenue, elle revient sur l'arbitrage du 2026-11-13 (« Nasdaq, sous-projet indépendant, hors chantier »).*
*Maquette : page « Fusion » de https://claude.ai/artifact/8EvuFZZDTF9bGDvRh3iKb3.*

## 1. Le principe
| | Fondamentaux | Marché |
|---|---|---|
| Question | Que vaut l'entreprise ? | Que fait le cours, et pourquoi ? |
| Matière | comptes, documents, budgets des clients | cours, secteur, économie, analystes |
| Horizon et rythme | 5 à 10 ans ; à chaque publication | un jour à trois ans ; chaque soir |
| Rend | valeur, prix maximal, hypothèses qui comptent | ce qui a fait bouger le cours, ce que le prix suppose |

Quatre règles tiennent la séparation :
1. **Un cours ne change jamais une hypothèse.** Il pose une question ; la réponse passe par un fait et par votre correction.
2. **La valeur ne corrige jamais une mesure de marché.** Elle y sert de repère (fourchette, prix maximal, dates attendues).
3. **Aucune note combinée.** Les mesures de 2026 l'interdisent : 67 règles sur les cours, aucune ne bat « conserver » ; « bon marché » et « plafond » échouent aussi. Une moyenne cacherait le désaccord, qui est l'information utile.
4. **La valeur fixe le prix maximal ; le marché dit quand relire.** Vous signez.

## 2. La séparation ne passe pas entre les deux outils, mais DANS l'outil Nasdaq
| Aujourd'hui (`app/nasdaq/`) | Place | Pourquoi |
|---|---|---|
| `recent_drop`, `cycle_position` | Fondamentaux | parlent des bénéfices ; gratuits, donc un premier tri avant une étude payante |
| `growth_gap`, plancher, repli, décomposition de la hausse | La rencontre | comparent le prix aux bénéfices |
| mois effacés, chutes, `lows_trend`, `proba.py` | Marché | ne lisent que le cours |
| `explorer.js` | Accueil, « À explorer » | la porte d'entrée qui manque à la V3 (évaluation du 2026-11-13, constat 10) |
| liste suivie, alertes Slack | Commun | deux listes, deux alertes pour les mêmes sociétés |

## 3. Ce que l'essai sur NVIDIA montre (cours réels, 15/12/2025 au 16/12/2026)
- 176 → 123 $, soit −30 %. Marché +3 %, secteur des puces +16 %, **part propre à NVIDIA −41 %** (−40 à −42 % selon trois définitions du secteur ; modèle à deux facteurs, R² 0,42).
- Les jours où NVIDIA baisse seule (9 et 10/11, 20/11, 4/12) : **aucun fait daté de ces jours dans le carnet** (238 notes). Le marché montre une date, le dossier n'a rien : c'est la recherche à lancer.
- Sur cinq ans : bénéfice réel × 23,7, inflation × 1,2, multiple × 0,15 (91 → 13), cours × 4,2. Le marché semble douter que les bénéfices durent : même question que la marge et ACIE côté fondamentaux.
- Limites : secteur choisi à la main (13 titres), titres d'aujourd'hui seulement (biais du survivant), « part propre » = tout ce que le modèle n'explique pas, bruit compris.

## 4. Ce qui se partage, ce qui reste séparé
- **Partagé** : l'identité d'une société (NVDA ; SU et SU.PA), le cours du jour, le calendrier, les prévisions d'analystes, la liste suivie, la messagerie. Aujourd'hui trois relevés de cours (V1, M2, Nasdaq) et deux de prévisions (FMP, Yahoo).
- **Séparé** : les tables, les calculs, les contrôles. `nasdaq` devient un module de la charte, avec un `contrat.py`, sans import vers `recherche`, `jugements`, `valorisation` ; réciproquement.
- **Neuf** : un module « rencontre », sans modèle, qui lit les deux contrats et rend une situation, des questions, des dates. La hausse découpée (rattrapage, faits, inexpliqué) y a sa place ; la part du marché et du secteur y éclaire l'inexpliqué.
- **Correction** : `nasdaq_prices` garde l'historique complet des cours (NVIDIA depuis 1999), `nasdaq_forward` les prévisions depuis le 2026-11-22. La chronique n'avait donc à sauver que notre valeur, pas les cours.

## 5. Étapes proposées
| | Étape | Ce que l'utilisateur y gagne |
|---|---|---|
| 0 | **Réparer le relevé Nasdaq** (constat ci-dessous) | des chiffres du jour |
| 1 | Une société, une identité, un cours | plus de prix différents selon l'écran |
| 2 | Un onglet « Marché » dans la société, sur l'existant ; l'explorateur dans l'accueil ; une seule liste et une seule alerte | un seul outil à ouvrir |
| 3 | Marché, secteur, part propre ; les jours où le titre bouge seul, face aux faits datés | savoir ce qui porte le cours |
| 4 | La rencontre : quatre situations, questions envoyées aux fondamentaux | le désaccord devient un travail |
| 5 | Économie : taux, dollar, énergie, crédit. Aujourd'hui, seuls l'inflation et l'indice existent | le lien avec la macro |
| 6 | Graphiques, puis sentiment | voir § 6 |

## 6. Règle d'entrée pour les lectures futures (graphiques, sentiment)
Une lecture entre d'abord comme **éclairage** : elle décrit, ne conseille pas. Elle ne peut déclencher une relecture qu'après une mesure sur le passé seul, contre « conserver » et contre la médiane du même mois, avec son test négatif. Les résultats connus invitent à la modestie pour l'analyse graphique ; le sentiment n'a pas été mesuré, et son historique devra être acheté ou gardé dès maintenant.

## 7. Constat de production : le relevé Nasdaq a échoué du 17 au 25 décembre (réparé le 26)
Sept passages de suite en échec (`nasdaq_runs` 43 à 49, `ReadTimeout` au bout d'une minute) : `universe.fetch_universe` attend le site du Nasdaq (`SCREENER_URL`), qui ne répond plus. Les cours, bénéfices, prévisions et alertes de l'outil sont restés au 16 décembre ; l'écran sert l'ancien instantané, aucun message n'a été envoyé. Cause à traiter : la liste des sociétés, qui change peu, bloque tout le reste. Repli proposé : garder la dernière liste connue, le dire, et prévenir après deux échecs.

**Arbitrage du 2026-12-26** : une baisse propre à la société ne bloque PAS un achat ; elle se dit avant de signer.
