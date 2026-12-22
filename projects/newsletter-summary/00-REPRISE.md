---
project: newsletter-summary
updated: 2026-12-22
role: >
  Prompt de reprise du moteur de résumé de mails. État : en production ; la newsletter (8h) et les alias
  à la demande (`summary@…`) passent par un moteur unique. Aucun chantier en cours — un 360° est proposé.
---

# Prompt de reprise — newsletter-summary

> **Roadmap active : aucune.**

**Carte de l'archive** : le récit des lots livrés est dans `00-REPRISE-ARCHIVE.md`. Le seul fait
réutilisable ailleurs est en `DECISIONS.md` **#2**. L'état stable du projet — flux, alias, endpoints,
variables, sécurité, vérification, commande de déploiement — est dans le **`README.md`**, seul détenteur :
ce fichier ne le redit pas.

## État

En production. Newsletters transférées → inbound Resend → PostgreSQL ; digest à 8h (Europe/Paris) résumé par
DeepInfra, un appel par mail, envoyé via **comms-gateway** (le projet ne détient aucune clé de provider).
Depuis le **2026-09-25**, la newsletter est l'**alias par défaut** d'un moteur unique (`app/alias_digest.py`) ;
on peut créer d'autres alias depuis le Hub (`/newsletter/aliases`) : fréquence, expéditeurs autorisés, prompt.
Déploiement : ce projet reste **hors** de `infrastructure/compose-deploy.sh` (comme `kb-viewer`) — commande dans le `README.md`.

**À faire au prochain démarrage de session — le 1er digest 8h du nouveau moteur est le 2026-09-26.** Tout a été
éprouvé (suite 8/8, 29 mutations, test d'or, exécution réelle d'une newsletter comparée octet à octet au digest de
l'ancien code), mais **aucun digest de 5 à 8 mails réels n'est encore passé par le nouveau moteur**. Vérifier :
objet « 📬 Résumé hebdo-news — N newsletter(s) », cartes séparées, aucun `failed` :
`select status, count(*) from emails where alias_id = 1 group by 1;`

## Pilotage des règles de transfert Gmail (chantier 2026-10-31, phases 1-5 livrées, phase 6 à faire)

**MàJ 2026-11-01 — mis en service sur le compte réel** : script déployé, ping OK, 3 règles créées depuis le Hub (`@theinformation.com`→newsletter, `@news.payloadspace.com` et `Payload @spacenews.com`→veille+spatial), toutes `synced`, sync sans écart ni orphelin, 0 échec d'auth. 4 filtres étrangers visibles en lecture seule (dont un déjà vers veille+spatial). Reste : constater qu'un vrai mail arrive via le filtre jusqu'au digest, remplir RECETTE.md §B, faire tourner le secret (il a transité en conversation).

Spec et docs : `docs/gmail-forward/` (`SPEC.md`, `TUTORIEL.md`, `CONSTATS.md`, `RECETTE.md`). Code : `app/gmail_{client,rules,api}.py`,
`apps-script/Code.gs` (+ tests Node), pages Hub `/newsletter/gmail` (`hub/app/gmail.py`). Inerte tant que `GMAIL_SCRIPT_URL` est vide.
- **Newsletter-summary déployé** (conteneur reconstruit, tables `gmail_*` créées, routes 401 sans jeton). **Hub NON déployé** : le
  `docker compose up -d --build` dans `projects/hub` a été refusé par le classifieur, à lancer par l'utilisateur, puis `docker exec homepage grep LOGIN_MAX_FAILS app/main.py`.
- Éprouvé **uniquement contre un faux script** (suite 9/9, 24 mutations backend, 16 Hub, 28 script). Jamais contre Gmail : hypothèses 6-10
  de la spec à constater en recette réelle (`RECETTE.md` §B), sur un compte de test.
- Reste : recette réelle, contenu de `DENY_FROM`, mise en service. Commit non poussé (pas de `git push` fait).
- Hors chantier, rouges préexistants du Hub : `check_frontmatter_preserved.py` (3 docs) et `check_reprise_inscription.py`
  (chemin `portfolio-tracker/roadmap/provenance-cards/00-REPRISE.md` disparu depuis la réorganisation du 2026-09-13).

## Reste à faire / dettes ouvertes

- **2026-12-22 — adresse de transfert Gmail unique (livré, déployé, commits 3f93cbb + Hub 592ee69)** : `GMAIL_SHARED_FORWARD=newsletter@…`
  posé en prod ; les nouvelles règles transfèrent toutes à cette adresse et le moteur range d'après l'expéditeur
  (`README.md` § Alias). Motif : Google n'a pas d'API pour ajouter une adresse de transfert sur un compte personnel.
  Suite 12/12, mutations 95/95. **Jamais exécuté avec un vrai mail transféré** : à vérifier sur la 1re règle vers
  `veille+public` — ligne `emails` avec `alias_id = 7` et `gmail_rule_id` renseigné, puis présente dans le digest de 8h.
  Les 2 règles `veille+spatial` gardent leur transfert direct (fonctionne) ; elles basculeront à leur prochaine modification.
  Limite connue : une règle « mots exclus » n'est pas rejouée par le moteur (Gmail a déjà filtré).

- **2026-12-21 — synthèse fusionnée (livrée, déployée, commit 7b4c43c)** : 2ᵉ e-mail « 🧩 Synthèse <alias>@ » après
  chaque envoi groupé (détail : `README.md` § Synthèse fusionnée). **À vérifier le 2026-12-22 après 8h** : deux
  synthèses (newsletter@, veille+spatial@) reçues après leur digest, en-tête `faits repris/total`, section « Non repris »
  si besoin ; logs `docker logs newsletter-summary | grep Synthèse`. Puis période de comparaison avec l'utilisateur :
  décider s'il garde les deux e-mails, la synthèse seule, ou ajuste la consigne (thèmes d'un seul item encore
  fréquents malgré la consigne ; structure qui varie d'un jour à l'autre). Piste ensuite : consigne éditable par
  alias dans le Hub. Jamais exécuté en réel : le chemin d'envoi par le gateway (validé seulement par doublure).

- **2026-12-05 — version texte tronquée + plancher de matière (livré, déployé, commit 95844a9)** : general@payloadspace
  envoie un text/plain réduit à « * ARTICLES * Unsubscribe » ; la concordance texte→HTML du 21/11 le laissait passer
  (2 mots, tous dans le HTML) et le modèle **inventait** une revue de presse (mails 551 et 587, seuls touchés sur 551).
  Garde inverse (texte ≥ 0,2 du vocabulaire HTML), URLs exclues du vocabulaire, et **pas d'appel modèle sous
  10 mots distincts** (la consigne « n'invente rien » ajoutée au prompt n'a pas suffi contre DeepInfra). Suite 10/10,
  mutations 67/67. 551 et 587 remis en `new` → **à vérifier le 2026-12-06** : digest veille+spatial de 8h avec
  « A million dreams » et « Frequent flyer » résumés sur Payload (Varda, Space Force…), statut `summarized`.

- **2026-11-21 — version texte figée (livré, déployé, rattrapé)** : Payload (routeur Omeda) envoie un text/plain figé sur
  un vieux numéro ; `_to_plain` résume désormais le HTML quand le texte en reprend < 50 % du vocabulaire (sains ≥ 0,69,
  Payload ≤ 0,40 sur 449 mails). `check_text_html` + 4 mutations. Digest de rattrapage des 20 numéros envoyé le 21/11.
  Mineur : l'avertissement est journalisé 2× par mail (`_prepare` puis `summarize_html` appellent chacun `_to_plain`).
  Si un nouvel expéditeur s'approche du seuil, relancer la mesure de concordance avant de toucher au 0,5.

- **2026-10-14 — destinataires fixes par alias (livré, déployé)** : `aliases.recipients` (liste, 50 max) ; vide = réponse à
  l'expéditeur. Un lot part en **un seul e-mail** (gateway : `to` en tableau, commit 777226a) ; en mode dev, une seule copie au
  compte Resend. Vérifié en prod par refus (API 400 sur l'alias par défaut / adresse invalide ; gateway 400 liste hors email).
  **Non éprouvé** : un vrai envoi multi-destinataires chez Resend (masqué tant que `RESEND_DEV_MODE=1`) — à observer le jour où
  le domaine est vérifié.

- **Hypothèse non vérifiable depuis le VPS** : que Resend accepte *n'importe quelle* partie locale — dont `summary` et
  `aaa+bbb` — sur `*.resend.app` (seul `newsletter@` a été observé en prod ; le webhook synthétique ne teste pas Resend).
  → **Acceptation utilisateur** : créer l'alias dans le Hub avec **son** adresse d'expéditeur, écrire un vrai mail à
  `summary@oozeenaru.resend.app`, puis à un `aaa+bbb@`. Penser au dossier spam (`onboarding@resend.dev`, dette ci-dessous).
- **Quota gateway : 60 e-mails/jour pour tout le client** `newsletter-summary` (`client_policies.rate_limit_per_day`).
  `ALIAS_MAX_PER_DAY=40` garde de la marge au digest newsletter ; relever la policy (UPDATE en base gateway) si l'usage grandit.
- **`system` du LLM encore « newsletter »** (`summarizer.summarize_html` : 600 mots, sans pub) : suffisant tant que le prompt des
  alias est le même ; à rendre par alias le jour où un prompt « de gestion » diverge vraiment.
- **Repli « `+tag` → alias de base » non inclus** (décision : correspondance exacte, sinon la liste blanche d'un alias couvrirait un
  espace d'adresses illimité). À rouvrir seulement si l'utilisateur le demande.
- **Dates en anglais** dans l'objet et l'en-tête (« Friday 25 September ») : héritage du digest d'origine, gelé par le test d'or.
- **Risque SSRF résiduel** : ré-résolution DNS entre la validation et la connexion (fenêtre étroite ; atténuée par la liste blanche).
- **Le corps d'un mail arrivé trop tôt** : traité pour la cadence `minute` (re-essais sur 3 tours) ; en cadence matin/soir, un corps
  absent produit la carte « Corps non reçu » + `failed` (pas de re-essai différé) — à traiter si le cas se répète sur un vrai mail.
- **Domaine d'envoi Resend non vérifié** → gateway en `RESEND_DEV_MODE=1` : tous les envois (digest **et** réponses d'alias) vont à
  `RESEND_DEV_TO`, expédiés par `onboarding@resend.dev`, que Gmail filtre en spam (confirmé le 17/09). Blocage hors-code, l'utilisateur
  gère la vérification de domaine lui-même — ne pas relancer ce chantier de soi-même.
- **Code mort** : `SUMMARIZATION_PROMPT` et `summarize()` (`config.py`, `summarizer.py`) ne sont jamais appelés — à retirer.
- **Repli « Option A »** (coquille HTML 100 % côté code) : décidé comme repli, pas comme cible — ne l'ouvrir que si le rendu d'un vrai lot déçoit.
- **Fédération KB** : `kb_documents` est à l'enveloppe `KNOWLEDGE_ARCHITECTURE.md` §3 (tag `alias:<nom>` sur les résumés récents).
  Brancher le connecteur `mailbox` → `db_knowledge_federation` le jour où une recherche multi-source est demandée, jamais par anticipation.

## Rollback

Sauvegarde pré-migration : `/root/secrets/newsletter-summary-pre-alias-2026-09-25.sql`. Le schéma est additif (colonnes nullables) :
revert du commit + `docker compose up -d --build` suffit. Réserve : après un revert, les mails d'alias `new` seraient pris par l'ancien digest.

## Où démarrer

Vérifier le digest du 26/09 (ci-dessus), puis proposer le diagnostic 360° (`CONTROL_SYSTEM.md` §4) et attendre le choix de l'utilisateur.
