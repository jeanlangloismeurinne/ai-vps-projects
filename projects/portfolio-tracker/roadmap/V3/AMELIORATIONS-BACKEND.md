# Améliorations potentielles du backend, tirées des parcours et des maquettes

*Demandé par l'utilisateur le 2026-12-26 : noter ce que les parcours supposent et que le code ne sait pas encore faire. RIEN ICI N'EST DÉCIDÉ NI À CONSTRUIRE sans son accord.*
*État relu dans le code le 2026-12-26 (modules `recherche`, `jugements`, `valorisation`, `seance`, `chronique`, `carte`). Relire le code avant d'ouvrir un point : il aura bougé.*
*Maquette : https://claude.ai/artifact/8EvuFZZDTF9bGDvRh3iKb3. Elle calcule certaines de ces fonctions dans la page, par une copie JavaScript de M10 : ce n'est pas du code à reprendre.*

## 1. Déjà là : l'écran n'a qu'à s'en servir
| Ce que montre le parcours | Où |
|---|---|
| Valeur, fourchette, prix maximal, ventes que paie le cours, gain par an au cours actuel | M10 `valoriser`, M11 `examiner` |
| La valeur en quatre morceaux (cinq ans, cinq suivants, après, trésorerie) | M10 `morceaux` |
| Le calcul de chaque ligne, terme par terme, avec le fait qui l'appuie | M8, `calculs` et `termes` des estimations |
| Avant / après d'une correction, plusieurs à la fois, valeur comprise | `POST …/enquete/apercu` |
| La raison d'une correction | M8 `correction.lire` : déjà OBLIGATOIRE à chaque correction |
| Les cas de perte recalculés sur vos corrections | `page_du_dossier(corrections=…)` les refait |
| Décision signée, motif, réserves, copie du mémo du jour, signes à guetter avec seuil et date, date de revue, alerte Slack | M11 |
| Cours, valeur et analystes gardés chaque soir | `chronique` |

## 2. À compléter, par ordre d'utilité pour le parcours
| N° | Fonction | Ce qui existe | Ce qui manque | Étape |
|---|---|---|---|---|
| 1 | **Garder vos corrections en brouillon** | L'aperçu ne garde rien. L'accord range la correction, mais fait entrer du même geste TOUS les chiffres en vigueur au classeur | « Ma version » par société : valeur, raison, date, gardées sans rien signer, relues d'un écran à l'autre, réappliquées ou signalées si l'estimation est refaite | 3 à 5 |
| 2 | **L'accord tacite** (sa demande : ne pas corriger vaut accepter) | M11 refuse « investir » tant qu'un chiffre n'a pas votre accord (65 sur NVIDIA) | Une règle à arbitrer : signer la décision vaut accord, avec la liste des hypothèses jamais ouvertes écrite en réserve | 5 |
| 3 | **Classer les hypothèses par danger, en $ par action** | M10 `leviers` : huit familles au plus. M8 `effet` : un montant de résultat, pas une valeur par action | Pour chaque hypothèse : valeur au bas et au haut, prix maximal, donc « à regarder en premier » | 2, 5 |
| 4 | **Le seuil où l'achat bascule** | M10 `debats.il_faudrait` : pour trois débats, et là où la valeur égale le COURS | Le même calcul là où le PRIX MAXIMAL égale le cours, pour toute hypothèse, sur votre version | 3, 5 |
| 5 | **Des choix argumentés pour corriger** | Une hypothèse porte bas, central, haut et UN appui | Deux ou trois valeurs crédibles, chacune avec sa raison et son fait. Un passage de modèle par société, rangé ; à éprouver sur les six hypothèses qui pèsent, pas sur toutes | 3 |
| 6 | **Plafonner une ligne au budget de ses clients** | `enquete.py` signale déjà qu'ACIE dépasse 189 Md$ ; on peut reprendre le chiffre année par année | Une correction « plafond » valable pour toutes les années, et ce cas parmi les cas de perte : il ramène NVIDIA de 290 à 192 $ | 3, 4 |
| 7 | **Corriger ce qui vaut après 2036** | Le long terme et les coûts normaux se corrigent. Le gain demandé (9,5 %) et l'usure de la marge sont des règles communes, sans correction | Un écart par société, avec sa raison. Le gain demandé doit rester une règle commune par défaut : sinon les sociétés ne se comparent plus | 3 |
| 8 | **Découper une hausse du cours** | La chronique garde de quoi refaire la valeur de chaque jour. M11 prévient quand le cours dépasse notre fourchette, sans dire pourquoi | Rattrapage, effet de chaque ligne changée, part inexpliquée. Pur calcul entre deux photos ; l'ordre des changements compte, une règle est à fixer | 6 |
| 9 | **Compter un fait nouveau** | M11 relève les phrases neuves des documents et vous les fait lire | Du fait à une correction proposée (quelle hypothèse, de combien), avec avant / après. Rien ne s'applique seul | 6 |
| 10 | **Alléger** | Investir, attendre, écarter, sortir | Une décision « alléger » avec sa part. Sans prix d'achat ni quantité, elle reste une intention : la position est exclue exprès de M11 | 7 |
| 11 | **Attendre un prix choisi par vous** | L'alerte se déclenche au prix maximal (valeur moins la marge exigée) | Un prix libre. Aujourd'hui, on l'obtient en changeant la marge exigée | 5 |
| 12 | **Séparer « à revoir » de « sortir si »** | Des signes à guetter ; `conditions` est un texte libre que rien ne surveille | Deux listes : ce qui rouvre une question, ce qui dément la raison d'investir. Un seuil d'achat n'est jamais un ordre de vente | 5, 7 |
| 13 | **L'agent** | Le chat de la carte : une question à la fois, corrections de découpage, rien de gardé (arbitrage du 2026-12-19) | Un agent sur toute la feuille : lire, simuler, renvoyer à une ligne précise, proposer une correction ; avancement affiché ; une conversation par société, jamais réécrite (sa demande du 2026-12-25, qui remplace l'arbitrage) | toutes |
| 14 | **Recherche externe autorisée par vous** | M2 cherche dans la tâche de fond, sous plafond ; « il manque X » part au passage suivant | Demander, « toujours autoriser », plafond par jour, réponse dans la conversation | toutes |
| 15 | **Distinguer l'outil de la société** | La chronique garde la version du calcul de la valeur (M10), pas celle de l'estimation (M8) | La version de M8 et une ligne « ce que l'outil a changé ». Le passage de 252 à 290 $ du 25 décembre venait de l'outil : rien ne le dit. **Se perd chaque soir tant que ce n'est pas gardé** | 1, 6 |
| 16 | **La crédibilité en trois repères** | Les matières existent : calculs indépendants, rang de la source, faits contraires des débats | La règle qui en tire solide / à voir / fragile. À écrire en code, pas demandée au modèle | 3 |
| 17 | **Citations en français** | La phrase d'origine et son adresse | Sa traduction, faite une fois et rangée à côté, jamais à la place | 3 |
| 18 | **Depuis votre dernière visite** | `/v2/seances` : décisions, revues, à lire | La date de votre dernier passage par société, et ce qui a bougé depuis | 1 |

## 3. Idées nouvelles, au-delà des maquettes
| Idée | À quoi elle sert | Coût |
|---|---|---|
| **Les doutes qui, ensemble, annulent l'achat** | Sur NVIDIA, cinq doutes pris un par un ne suffisent pas ; trois ensemble, si. L'outil chercherait le plus petit groupe | Calcul seul |
| **Le bilan de vos corrections** | Un an après : qui était le plus près du chiffre publié, l'outil ou vous, ligne par ligne ? | Calcul seul, une fois le point 1 fait |
| **L'avocat du diable** | Avant de signer, l'argument le plus fort contre votre raison, fait à l'appui, et votre réponse gardée | Un passage de modèle ; M9 a déjà les faits contraires |
| **Prévenir d'une hausse inexpliquée** | Au lieu de « le cours dépasse notre fourchette » : combien reste sans explication, et depuis quand | Calcul, après le point 8 |

## 4. Là où la maquette contredit une règle en place
- **Raison d'une correction** : facultative dans la maquette, obligatoire dans le code. À trancher ; le code est plus strict que ma proposition.
- **Conviction, date de revue, réponse à chaque objection chiffrée** : exigées pour signer, absentes de la maquette.
- **Date d'un signe** : un an au plus dans le code ; la maquette proposait jusqu'en octobre 2028.

## 5. Ordre conseillé
15 d'abord (petit, et ce qui n'est pas gardé se perd), puis 1 et 2 (sans eux, rien de ce que vous corrigez ne tient), 3 et 4 ensemble (même calcul), 8, puis 13. Les autres suivent l'écran retenu.
