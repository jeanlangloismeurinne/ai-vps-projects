# Module « Carnet de faits » (`carnet`, contrat 1.3.0, référentiel 1.1.0 ; 2026-12-23)

*Ce que ferait un vrai fonds* : l'analyste ne jette pas ses notes. Un chiffre relevé pour une ligne reste au carnet et sert
aux autres ; une note fausse se raye avec un motif ; une recherche payée ne se refait pas la semaine suivante.

Arbitrage de l'utilisateur (2026-12-23) : **conservé par société, lu par ligne**.

- **`etablir`** : un relevé et sa preuve → un `Fait`, ou un refus nommé. Le code ramène à l'année ; la valeur publiée reste.
  Le module est le détenteur des unités, des échelles et de leurs mots pour les faits.
- **`noter`, `rayer`, `lire`** : ajout seul ; `lire(ligne)` rend les faits de la ligne, ceux de toute la société et du monde, les
  plus récents d'abord, avec leurs confirmations (même chiffre, même période, autre document) ; périmés et rayés à part.
- **`noter_recherche`, `deja_cherche`** : ce qui a été payé, et ce que cela a rendu ; reconnu à son BESOIN pour une ligne (1.3.0), ou à ses mots.
- **`etablir_base`, `noter_base`, `base_de`** : ce que la ligne a vendu sur la dernière période publiée, encadré par des faits du carnet, établi
  une fois ; annulé si l'un de ses faits est rayé.
- **Les contradictions** (rendues par `lire`, sans modèle ; un signalement, jamais un verdict : les deux faits restent lus, rayer le faux
  l'éteint) : `chiffre`, même grandeur (mots du libellé et du périmètre, sans liaison ni période) et même période, deux valeurs au-delà
  de l'arrondi publié ; `echelle`, mêmes chiffres à mille près ; `duree`, même montant rapporté à deux durées. Les deux dernières
  ignorent le libellé dès trois chiffres écrits. Deux prévisionnistes différents ne se contredisent pas.
- **Table** : `carnet_notes` (migrations 076 et 077), ajout seul.
- **Pourquoi pas la base documentaire (M3)** : la clé d'une carte validée dépend de toutes les lectures rangées de la société ; y
  ranger des pages trouvées pour un calcul rouvrirait les cartes. Le carnet garde donc lui-même la phrase et son passage.

## Invariant → assert garant

| Invariant | Assert |
|---|---|
| Un chiffre a sa phrase, son échelle et son unité écrites ; flux ramenés à l'année | `check_carnet.py` [N1], `negatif_carnet.sh` |
| Un fait une seule fois ; ligne inconnue refusée | [N2] |
| Lu par ligne, récents d'abord | [N3] |
| Confirmé, périmé, rayé : jamais effacé | [N4] |
| Une recherche payée ne se refait pas avant son délai | [N5] |
| Deux faits incompatibles se signalent seuls ; ni arrondi, ni autre grandeur, ni autre prévisionniste | [N7] |
| Base d'une ligne : une seule période, somme et retranchements par le code, la plus récente vaut | [N6] |
| La base refuse ce que le contrat refuse ; ajout seul | `check_carnet_persist.py` [P0]-[P3], `negatif_carnet_persist.sh` |

## Limites

- **Un fait faux peut entrer** si la lecture se trompe de périmètre ; il ne se signale que si un autre fait le contredit, et sous un libellé
  équivalent pour `chiffre` : un synonyme (« revenu » / « chiffre d'affaires ») échappe.
- **Une ligne de tableau qui finit par un nombre décimal** (« 35.1 ») est prise pour une phrase finie et refusée faute d'échelle écrite.
- **Dollars seulement** : une autre devise est refusée (pas encore gérée).
- **Pas de remplacement automatique** : un chiffre plus récent passe devant, l'ancien reste lisible jusqu'à deux ans.
- **Les faits du monde sont rangés chez la société qui les a cherchés** ; leur partage entre sociétés reste à faire.
- Le document entier n'est pas gardé : si la page change, seuls la phrase et son passage prouvent.
- Le périmètre est ce que la lecture en dit ; le code ne vérifie pas son sens.

## La monnaie (contrat 1.4.0, 2026-12-24)

*Ce que ferait un vrai fonds* : une étude de marché en dollars sert aussi pour une société en euros ; l'analyste garde le chiffre
publié et note à côté sa conversion et le cours. Dans les unités et les dimensions, « $ » veut dire « la monnaie des comptes ». Pour
une société hors dollar, chaque montant dit sa monnaie (le signe collé au nombre l'emporte) ; le code convertit au cours moyen de la
période, ou du mois de publication pour une année à venir ; sans cours, il refuse. Une société en dollars : rien n'a changé.
Garde : `check_europe.py` [U4].
