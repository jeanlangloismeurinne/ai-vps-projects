# Jugements (M9) — `app/modules/jugements/`

Contrat **1.5.0** (2026-12-24 ; lot 1 : l'argent ; lot 2 : les faits oubliés ; lot 3 : `scenarios.py`, si la thèse est fausse ; lot 4 : `duree.py`, jugée sur `comparables.py`). Spécification et lots : `roadmap/V3/M9-jugements.md`. **Pas encore accepté**, sans pas au chef de dossier ;
montré sous la synthèse de l'enquête (« Les chiffres tiennent-ils ensemble ? »).

*Ce que ferait un vrai fonds* : le directeur de la recherche ne rechiffre pas ; il demande si les chiffres de l'analyste tiennent ENSEMBLE.

`contrat.argent(plan, cours)` : pur. Deux chemins de trésorerie (central ; ventes au bas), le besoin réserve comprise, et des `Jugement` : une
**objection** nomme une case, ce que l'enquête y a mis et ce que le plan implique ; un **constat** la commente. Rien n'est appliqué ici : une objection
s'accepte par la correction de M8, avec son aperçu. Le plan vient de `recherche.contrat.plan_chiffre`, lu par `plan_depuis`.

## Lot 2 : les faits importants jamais montrés à la case qu'ils touchent

`contrat.relier` (`liens.py`) : le modèle relie un fait à une case d'une liste fermée, sans voir ce que l'enquête y a mis ; cinq réponses, quatre d'accord. Le
code écarte ce que la case avait vu (ce fait, ou le même chiffre d'une autre source) et ce que les comptes disent déjà. Aucun chiffre n'en sort : la case se
REJUGE avec ces faits (`recherche.contrat.juger_la_societe(aussi=…)`), ce qui range une estimation de plus. Un lien se solde quand la case a vu le fait.
`passages.py` : le journal (table `jugements_passages`, migration 081), un passage à la fois, 0,30 $ par société et par trente jours.

*Mesuré (2026-12-24)* : 390 Md$ d'engagements de NVDA vus par personne ; des redevances de 4,55 % de RVMD d'abord portées, à tort, au coût des ventes : elles
remboursent un financeur. Depuis (référentiel 1.2.0), chaque lien dit la nature du fait, et `natures_refusees` écarte ce qui n'entre pas dans la ligne, avec sa raison à l'écran. Une recherche coûte 0,004 à 0,008 $, un jugement refait 0,002 $.

| Invariant | Garde |
|---|---|
| Flux de trésorerie, impôt sur bénéfice seulement, année entamée | `check_jugements.py` [J1] |
| Besoin avec réserve ; au bas, un montant ne baisse pas | [J2] |
| L'objection nomme sa case ; petit écart et rachats : rien | [J3] |
| Ce qui manque est nommé, jamais supposé nul | [J4] |
| Le plan se lit de l'enquête | [J5] |
| Le cours est daté, dans la monnaie des comptes, ou absent et pourquoi | [J6] |
| Une objection porte les corrections de M8 qui la soldent | [J7] |

| Quatre réponses sur cinq ; jamais ce que la case a vu ni ce que les comptes disent | [J8] |
| Un passage à la fois, sous plafond ; échec noté ; lien soldé à la lecture | [J9] |
| Si la thèse est fausse : cause appuyée sur un fait, accord, bout de fourchette, effet refait par M8 (`recherche.contrat.pages_corrigees`) | [J10] |
| Après l'année 5 : dit seulement quand même le bas ne contient aucune usure | [J11] |
| Ce qui est arrivé aux autres : une voix par société, même groupe, huit au moins ; l'objection borne et se solde | [J12] |
| Le journal en base : ajout seul, formes refusées | `check_jugements_persist.py` · `negatif_jugements_persist.sh` |

Test négatif : `negatif_jugements.sh`.

**Limites.** Les produits à venir ne sont pas couverts (leur passage ne garde que les faits employés). Une ligne de VENTES touchée se signale, elle ne se rejuge pas d'ici. La
dépense s'affiche à l'écran mais n'est pas déclarée au chef de dossier. Les ventes « au bas » supposent toutes les lignes basses la même année. Les produits à venir ne sont pas dans les totaux : leur vente
allégerait le besoin des dernières années (dit dans l'objection). Le cours (genre `cours_de_bourse` de M2, gratuit) se relève chaque
soir de bourse et à la demande ; M10 le lira ici.

**La table des sociétés cotées** (`societes_cotees.json`, 2 900 sociétés, 2009 à 2025) : ventes, marge d'exploitation et recherche de tout déposant à la SEC au-dessus d'un milliard de
dollars de ventes. Publique et gratuite ; à refaire une fois l'an (`tools/relever_societes_cotees.sh`, avril), la dernière année restant exclue tant qu'elle est incomplète. Elle ne contient
que des sociétés déposant à la SEC, en dollars, et le groupe des très hautes marges est petit (huit sociétés) : elle borne une fourchette, elle ne donne pas un chiffre.
