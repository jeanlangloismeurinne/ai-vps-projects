# M11 — Mémo, décision, surveillance

*Construit le 2026-12-25. Conception arbitrée le même jour par un sous-agent « directeur de la recherche et secrétaire du comité » sur NVIDIA et Revolution Medicines ; son déroulé à la main, écrit avant
le code, est rejoué par [S12]. Module : `backend/app/modules/seance/`. Le mémo, la décision et la surveillance des chiffres sont sans modèle ni coût ; la lecture des documents (§ 4 bis) coûte un à deux centimes par société et par trimestre.*

## 1. Pourquoi ainsi
- **Le mémo n'est pas écrit par un modèle.** M9 a déjà écrit la thèse et les débats, fait à l'appui ; un second texte ferait une deuxième version, sans source. Le seul texte neuf est votre motif.
- **Accepter des chiffres et décider sont deux signatures.** Les confondre ferait investir sur un brouillon.
- **La surveillance compare à la photo du jour de la décision.** Un nouveau trimestre périme nos estimations, donc notre valeur : comparer aux chiffres du jour rendrait l'outil muet quand il sert.
- **Un signe écrit en toutes lettres n'est pas un seuil.** « Une baisse sur le trimestre » de l'Hyperscale peut rester dans notre fourchette annuelle. Le seuil proposé est ce que le bas de notre fourchette
  laisse encore à faire (56,2 Md$ au prochain trimestre), et un franchissement ne demande une revue que hors de la fourchette.

## 2. Le mémo
Prix et valeur ; thèse et chiffres ; ce qui décide (trois débats, pour, contre, seuil du cours, signe) ; ce qui ferait perdre ; l'année en cours ; ce qui sort de l'ordinaire, groupé par ligne ; ce que
l'outil n'examine jamais (dirigeants, emploi passé du capital), dit comme tel.

## 3. La décision
Investir, attendre, écarter, sortir (seulement après investir). Vous saisissez : décision, conviction, motif, marge exigée (30 % proposés), date de revue (90 jours proposés, un an au plus), conditions,
réponse à chaque objection chiffrée, signes à guetter (cinq au plus). Le code ajoute le **prix maximal** (valeur × (1 − marge) ; une objection retenue abaisse la valeur), les réserves et la photo.

| Situation | Investir | Autres |
|---|---|---|
| Mémo changé depuis l'ouverture ; motif, conviction ou revue manquants | refus | refus |
| Chiffres sans votre accord ; pas de valeur ; cours absent ou de plus de 7 jours ; objection chiffrée sans réponse | refus | réserve |
| Cours au-dessus du prix maximal | refus : c'est « attendre » | — |
| Fait jamais montré, alerte de la valeur, passage de M9 périmé, dossier arrêté, année hors norme, signe déjà donné | réserve | réserve |

Une décision en remplace une autre, une seule fois. Rien ne s'efface.

## 4. La surveillance (chaque soir de bourse, gratuite ; « investir » et « attendre » seulement)
| Ce qui arrive | Ce que l'outil en fait |
|---|---|
| Le cours passe le prix maximal (attendre), le haut de notre fourchette ou le pire scénario (investir) | revue, une fois par franchissement |
| Une année close hors de notre fourchette, sur une ligne débattue | revue ; ailleurs, à lire |
| Un trimestre sous ce qui reste à faire, alors que l'année peut se rattraper | à lire |
| Un signe chiffré franchi | à lire dans la fourchette, revue en dehors |
| Notre valeur bouge de 10 % ; un fait qui appuyait la décision est rayé ; la date de revue passe | revue |
| Estimation refaite ou périmée ; dépôt nouveau (rapport, annonce importante, convocation), avec son lien | à lire |
| Échéance passée sans lecture ; registre ou cours muet ; société qu'aucun registre ne suit | dit, jamais « rien à signaler » |

Seule une nouvelle décision solde une revue. L'outil ne vend, n'achète et ne dépense jamais rien.

## 4 bis. La lecture des documents neufs, et l'alerte (demandées par l'utilisateur le 2026-12-25)
- **Quoi** : chaque soir, ce que la société a publié depuis votre décision : dépôts au registre avec leur communiqué joint ; pour une société européenne, les nouveaux liens de sa page de relations investisseurs.
- **Pour quoi** : vos signes que le code ne lit pas dans les comptes, et les débats du mémo signé. Rien d'autre : un résumé général ferait relire tout le document.
- **Comment** : le modèle relève des phrases, le code les retrouve mot pour mot et écarte celles que le rapport précédent portait déjà ; cinq avis disent ce que chacune change, trois au moins pour la garder.
- **Ce que cela déclenche** : « à lire », avec la phrase et le lien. Un signe donné d'après le modèle attend VOTRE confirmation ; elle seule demande une revue. Ce qui rassure s'inscrit sans vous déranger.
- **Slack** : un message par société et par soir, seulement s'il y a du neuf ; revue d'abord. Une surveillance en panne se dit aussi.

**Essai réel (2026-12-25, décisions fictives datées du 10/11 et du 1/11, rien de rangé)** : NVIDIA, cinq dépôts, 0,01 $, deux minutes. Relevé dans le rapport du 9/12 : « Our neocloud partners have experienced […] delays or
changes in planned capital raising », cinq avis sur cinq, absent du rapport précédent : c'est le signe proposé pour ACIE. Revolution Medicines, trois dépôts, 0,02 $ : aucune alerte ; la désignation « percée » de la FDA en 1ʳᵉ
ligne inscrite comme un fait pour. Premier essai corrigé à la cause : « extended lead times of more than 12 months », recopiée de trimestre en trimestre, passait pour une nouvelle.

## 5. Déroulé réel (2026-12-25, aucune décision signée : c'est votre geste)
| | NVIDIA | Revolution Medicines |
|---|---|---|
| Prix maximal à 30 % | 176 $ ; 142,6 $ si l'objection sur la marge est retenue (cours 141,83) | 48 $ (cours 184,72) |
| « Investir » | refusé : 65 chiffres sans accord, une objection sans réponse | refusé : 89 chiffres, cours au-dessus du prix maximal |
| « Attendre » | possible, réserves écrites | possible, réserves écrites |
| Signes proposés | trois chiffrés, deux chez des tiers | un chiffré (216 M$ au dernier trimestre), quatre à lire |

## 6. Limites
- La lecture ne porte que sur ce que la SOCIÉTÉ publie : un signe lu chez un tiers (résultats d'un fournisseur, presse, congrès) reste lu par **vous**, sauf si la société en parle.
- À trois avis sur cinq, un constat peut changer d'une lecture à l'autre ; le nombre d'avis est affiché.
- Une publication européenne est neuve si son lien l'est : un document remplacé à la même adresse ne se voit pas.
- La marge de 30 % et le refus d'investir sans votre accord sur les chiffres sont des choix proposés, à confirmer.

Non construits, exprès : texte écrit par un modèle, taille de position, portefeuille, vote à plusieurs, probabilités de scénarios, lecture de la presse, calendrier deviné, réestimation automatique.
