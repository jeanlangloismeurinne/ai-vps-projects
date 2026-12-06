# Filtres — `app/modules/filtres/`

Contrat **1.1.0**, paramètres 1.1.0. Module M5 du plan `roadmap/V3/07-avant-comite.md` ; tri, questions
tranchées (2026-12-06 : 1a, 2b, 3a, 4a) et acceptation (F1-F12) : `roadmap/V3/M5-filtres.md`. **État : lots 1
et 2 construits hors ligne le 2026-12-06** (autonomie, dette, hors compétence ; lecture des textes avec un
modèle simulé) ; lots 3-4 à faire (pas du chef de dossier, besoins de collecte et rangement ; écran, modèle
réel et passage réel).

*Ce que ferait un vrai fonds* : avant d'engager l'analyste, le gérant passe une demi-heure de tri ; chaque
réponse inquiétante est notée avec sa pièce et lui remonte. Le tri n'arrête jamais un dossier tout seul.

## Ce qu'il rend

Les **filtres d'un émetteur** (`contrat.Filtres`), par `contrat.etablir_filtres(comptes, specialite=…,
lectures=…)`, pure : `comptes` est l'objet `Comptes` de M4 (lu par son contrat), `specialite` celle de la
fiche (M1), `lectures` ce que `contrat.lire_textes(depot_m3, emetteur=…, modele=…, le=…)` a lu dans les
documents (`Lectures` : un `LectureSujet` par sujet — prévision, clauses, qui décide —, ses `Constat`
cités, ses refus nommés, la dépense, le modèle, la date). `prevision=` reste pour les contrôles (une
prévision à la main ET une lecture : refusé).

- Cinq **filtres** (`Filtre`), dans l'ordre du référentiel : `autonomie`, `dette`, `clauses`, `qui_decide`,
  `competence`. Chacun : un **niveau** (`rien_a_signaler`, `a_surveiller`, `alerte`, `non_examine` avec sa
  raison, `sans_objet` avec son motif), ses **motifs** (une phrase de gérant par raison de signaler), sa
  **mesure** (chiffres nommés, en dollars ou en mois), ses **pièces** (`Piece` : une case de M4 avec son
  origine, la famille de comptes, une citation au lot 2, un paramètre du fonds).
- `Filtres.signales()` : ce qui remonte au gérant (alertes et points à surveiller). **Aucun niveau n'arrête
  ni ne suspend le dossier** (question 2 → b ; à rouvrir au parcours d'investissement).
- `contrat.empreinte(filtres)` : versions du contrat et des paramètres du fonds, version et document des
  comptes lus.

## Les règles (paramètres dans `referentiel.json`, aucun dans le code)

- **Autonomie** : liquidités du dernier bilan (trésorerie + placements) / consommation retenue × 12. Retenue =
  la plus forte du constaté (− flux disponible de la période de douze mois la plus récente) et de la prévision
  de la direction (#105). Alerte sous 12 mois, à surveiller sous 24. À surveiller aussi : hausse de la
  consommation de plus de 30 % contre la période d'un an avant (fin entre 6 et 15 mois plus tôt, la plus proche
  de 12 — les douze derniers mois se comparent au dernier exercice ; le chevauchement sous-estime la hausse),
  ou passage de la génération à la consommation. Un placement non relevé compte pour zéro (autonomie minorée,
  dite) ; une trésorerie non relevée ou pas de douze mois : non examiné, avec les manques de M4 ; une famille
  sans grille : sans objet.
- **Dette** (#104) : brute = part à un an + au-delà + autres financements portant intérêt (convention de M4) ;
  obligations locatives montrées, non comptées ; nette = brute − liquidités, **non établie** si un placement
  n'est pas relevé. Alerte : la part à un an dépasse les liquidités. À surveiller : endettée en net et consomme
  du cash, ou dette nette au-delà de 3 années de flux disponible (choix par défaut du lot 1, à revoir avec le
  gérant), ou capacité de remboursement non mesurable.
- **Hors compétence** : famille de comptes sans grille (M4), ou spécialité exclue par le fonds (liste vide).
- **Lecture des textes** (`lecture.py`, question 1 → a) : la recherche par les mots de M3 sort les lignes qui
  contiennent une **expression** du référentiel d'un seul tenant (M3 cherche tous les mots n'importe où :
  « class b common stock » attrapait tout « b ») ; une phrase identique dans plusieurs dépôts n'est gardée que
  dans le plus récent (#111) ; chaque passage est montré avec ses lignes voisines (un prospectus en PDF est
  coupé en lignes de 80 caractères) ; le **plafond** porte sur les passages montrés, après fusion des fenêtres
  (mesuré sur SpaceX : plafonner avant laissait 6 passages sur 12). Le modèle classe chaque phrase dans une
  **nature fermée** et la recopie ; le code refuse et nomme (#128) passage inconnu, nature hors liste, phrase
  absente du passage montré, citation refusée par M3, montant non écrit dans la phrase ou illisible ; il relève
  lui-même le montant (unités au référentiel) ; chaque constat est une **pièce rangée par M3** au nom
  `filtres`. Sans passage : aucun appel au modèle. Un échec du modèle est nommé et sa dépense comptée.
- **Niveau d'un filtre lu** : le pire des niveaux que le référentiel attache aux natures des constats ; une
  nature au niveau `null` est une **information** (montrée en pièce, ne fixe rien) ; sans constat qui tranche,
  **non examiné** — « rien à signaler » seulement sur une phrase qui le dit (« no financial covenants »).
- **Prévision de la direction** : celle du document le plus récent, à date égale la plus forte ; elle nourrit
  l'autonomie (#105). Un **doute sur la continuité de l'activité** remonte en alerte, même quand les comptes ne
  mesurent pas l'autonomie (la raison reste dite).
- Une **case calculée** (le flux disponible) n'a pas d'origine propre : ses pièces sont les cases de son
  équation, lue dans la case elle-même (`Case.equation`, M4).

## Comment c'est construit

```
contrat.py        les objets, les niveaux, `Modele` (interface), `etablir_filtres`, `lire_textes`, `empreinte`
coeur.py          les règles — pur ; lit M4 par son contrat, les paramètres dans le référentiel
lecture.py        la lecture des textes — passages candidats (M3), appel du modèle reçu, vérification, citation
referentiel.json  les paramètres du fonds : filtres, lignes des comptes lues, seuils, exclusions, lecture
                  (expressions, natures et leur niveau, modèle, plafonds, consigne), version
```

Préfixe des tables : `filtres_` (déclaré ; aucune table avant le lot 3, migration 067).

## Invariant → assert garant

Contrôle : `checks/check_filtres.py` (71 vérifications le 2026-12-06 ; fixtures réelles
`checks/fixtures/filtres/{NVDA,RVMD,SpaceX}_comptes.json` — versions classées en production le 2026-12-06 —
et `checks/fixtures/comptes/JPM_famille.json`). Test négatif : `checks/negatif_filtres.sh` (31 mutations,
toutes détectées le 2026-12-06).

| Ligne | Invariant | Assert |
|---|---|---|
| T0 | Ni réseau, ni base, ni modèle ; M4 lu par son contrat seul | [T0] |
| F1 | Aucune ligne des comptes ni aucun seuil dans le code ; les paramètres décident ; leur version entre dans l'empreinte ; paramètres incohérents refusés | [F1] |
| F2 | Autonomie : sept formes fictives, prévision prudente, placements ou trésorerie non relevés, pas de douze mois, banque ; NVDA génère, RVMD à surveiller (30 mois, +58 %), SpaceX non examiné | [F2] |
| F3 | RVMD : signalée avec ses pièces (cases du dernier rapport, composantes du flux calculé) | [F3] |
| F4 | Dette : cinq formes fictives + autres financements et baux ; NVDA et RVMD en trésorerie nette | [F4] |
| F5 | Clauses et qui décide non lus : non examinés | [F5] |
| F6 | Hors compétence : famille sans grille (fictive, JPM réel), exclusion ; NVDA, RVMD, SpaceX rien | [F6] |

Lecture des textes : `checks/check_filtres_lecture.py` (61 vérifications le 2026-12-06 ; modèle simulé ;
lectures RÉELLES de M3 copiées de la production : `checks/fixtures/filtres/lectures_reelles.json.gz` —
dernier rapport annuel et derniers comptes intermédiaires de NVDA, RVMD, SpaceX, plus un 10-Q RVMD antérieur).
Test négatif : `checks/negatif_filtres_lecture.sh` (25 mutations, toutes détectées le 2026-12-06). Société
fictive partagée : `checks/_filtres_fictive.py`.

| Ligne | Invariant | Assert |
|---|---|---|
| L1 | Expression d'un seul tenant ; la phrase répétée gardée dans le plus récent ; lignes voisines ; plafond sur ce qui est montré ; sans passage, aucun appel | [L1] |
| L2 | Constats fautifs refusés et nommés, les bons gardés ; montant relevé par le code ; échec du modèle nommé, dépense comptée ; chaque constat rangé par M3 | [L2] |
| F1 | Le niveau vient de la nature au référentiel ; paramètres de lecture incohérents refusés | [F1] |
| F2/F3 | Doute sur la continuité → alerte (même sans comptes) ; prévision citée, la plus récente, plus prudente → retenue | [F2], [F3] |
| F5 | Examinés avec leur pièce ; sans constat qui tranche → non examiné ; « rien » sur une phrase qui le dit | [F5] |
| F11 | Dépense portée par les filtres ; modèle et date dans l'empreinte | [F11] |
| R | Réel : phrases décisives montrées et citées sur le vrai texte ; RVMD sans prévision chiffrée lue ; taille des questions bornée | [R] |

## Ce qui n'existe pas encore (dit, pas caché)

- Le **modèle réel** : celui de M2 (`recueil/adaptateurs/deepinfra.py`) a la forme `Modele` ; son
  branchement passe par un contrat (lot 4). Coût estimé sur les vrais documents : 0,003 à 0,004 $ par dossier.
- Les **besoins de collecte** des filtres (lot 3) : document de convocation (qui décide) et annonces
  importantes (la prévision de dépenses de RVMD est dans un communiqué, pas dans ses 10-K/10-Q).
- La **période** d'une prévision est rangée telle que l'auteur la dit, jamais jugée (une prévision d'un
  exercice déjà écoulé compterait).
- Les expressions sont en **anglais** (les rapports lus) : une société déposant dans une autre langue n'aura
  « aucun passage », dit comme tel — jamais « rien à signaler ».
