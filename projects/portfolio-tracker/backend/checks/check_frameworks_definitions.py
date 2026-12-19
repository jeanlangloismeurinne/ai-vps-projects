"""Vérification du RÉFÉRENTIEL de frameworks (chantier v3, lot 2 — `app/frameworks/frameworks.yaml`).

Sans réseau ni modèle ni base. Le référentiel est ce qui remplace la grille fermée de 19 champs :
c'est lui qui décide ce qu'on a le droit de DEMANDER. Un référentiel n'est éprouvé ni par le fait
qu'il charge, ni par le nombre de questions qu'il contient — un fichier de 13 questions vides
charge très bien, et sa couverture sort à 100 %.

  • §1 IL CHARGE, ET IL CHARGE INERTE — `safe_load`, jamais `load` : un fichier de données ne doit
       pas pouvoir instancier un objet Python. C'est la contrepartie du choix « données inertes ».
  • §2 LE CONTRAT REFUSE LES DÉFINITIONS CREUSES — question sans ingrédient essentiel, `sans_objet`
       sans motif ou sans XOR de substitut, plancher desserré sans motif déclaré. Chaque refus est
       exigé PAR SA RÈGLE : un refus prononcé par un `Field required` oublié dans la fixture est un
       FAIL (4ᵉ faux vert).
  • §3 LES INVARIANTS RELATIONNELS G–M (#37) — collision d'id entre frameworks, chemin partagé,
       archétype manquant ou inventé, substitut qui ne résout pas, vocabulaire divergent du
       détenteur, version désaccordée.
  • §4 LES PROFILS PORTENT EXACTEMENT LES CLEFS QUE LE PONT LIT — le pont lit par `profil.get(...)`,
       et un `.get` sur une clef mal orthographiée rend `None`, ce qui SAUTE les contrôles D et E.
       Un contrôle qui ne s'exécute pas est un vert.
  • §5 ⚠️ AUCUNE QUESTION NE NOMME LE CORPUS — la section qui garde l'ORDRE du chantier. Les
       questions se dérivent d'une méthodologie ; si un énoncé, un ingrédient ou un gabarit nommait
       un émetteur, une entry ou un mécanisme de stockage, le référentiel aurait été rétro-conçu
       depuis ce que la base contient, et le test de couverture mesurerait sa propre constante.
  • §6 LES VOCABULAIRES N'ONT PAS DIVERGÉ DE LEUR DÉTENTEUR (#46) — les `Literal` des deux contrats
       de framework contre `common.NATURES` et `common.TIER_ORDER`.
  • §7 LA SPEC ET LE RÉFÉRENTIEL NE DIVERGENT PAS — §4.1.1 et §4.2.1 portent les mêmes tables en
       prose. Le YAML est le détenteur ; la spec est lue et confrontée, jamais recopiée à la main.

POURQUOI §5 ASSERTE SUR LES DONNÉES PARSÉES, JAMAIS SUR LE TEXTE DU FICHIER
---------------------------------------------------------------------------
L'en-tête du YAML ÉNONCE l'interdit, donc il contient les jetons interdits (« MVDD_SPEC »,
« notes annexes NVDA »). Un grep sur le fichier brut virerait au ROUGE en lisant sa propre
énonciation — c'est exactement la convention #56. Le parsing YAML dépouille les commentaires : on
asserte sur `enonce`, `libelle`, `variable` et `motif_gabarit`, jamais sur `p.read_text()`.

Cible : pydantic v2 (container). Tester en container, **pas** le python hôte.
"""
import copy
import functools
import inspect
import re
import sys
from pathlib import Path
from typing import get_args

import yaml
from pydantic import ValidationError

import app.agents.v2.frameworks as fwk
from app.agents.v2.common import NATURES, TIER_ORDER
from app.contracts.framework_answer_schema import NatureEntry
from app.contracts.framework_definition_schema import (
    FRAMEWORK_DEFINITION_SCHEMA_VERSION,
    PLANCHERS_DESSERRES,
    FrameworksFile,
    QuestionDefinition,
    VariableArchetype,
)
from app.agents.v2.frameworks import (
    CLEFS_PROFIL_FACULTATIVES,
    CLEFS_PROFIL_LUES,
    FRAMEWORKS_YAML,
    FrameworkDefinitionRefused,
    load_frameworks,
    question_profiles,
)

ok = fail = 0


def check(label, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  ok   {label}")
    else:
        fail += 1
        print(f"  FAIL {label} {detail}")


def valide(label, fn):
    """Un objet qui DOIT se construire. L'exception est nommée, jamais propagée : un script mort
    avant ses asserts ne prouve rien, il ne fait que ne pas contredire (2ᵉ faux vert)."""
    global ok, fail
    try:
        fn()
        ok += 1
        print(f"  ok   {label}")
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"  FAIL {label} → refusé alors qu'il est licite : {type(e).__name__}: "
              f"{str(e)[:200].replace(chr(10), ' ')}")


def rejete(label, fn, motif):
    """Un objet qui doit être refusé **par la règle nommée**.

    `motif` est un fragment du message de CETTE règle. Un refus prononcé par une autre (un champ
    requis oublié dans la fixture) est un FAIL : la fixture ne serait pas discriminante et la règle
    visée n'aurait jamais été atteinte (1ᵉʳ et 4ᵉ faux verts).
    """
    global ok, fail
    try:
        fn()
        fail += 1
        print(f"  FAIL {label} → ACCEPTÉ alors qu'il devait être refusé")
        return
    except (ValidationError, FrameworkDefinitionRefused) as e:
        msg = str(e)
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"  FAIL {label} → mauvaise exception {type(e).__name__}: {str(e)[:150]}")
        return
    if motif in msg:
        ok += 1
        print(f"  ok   {label}")
    else:
        fail += 1
        print(f"  FAIL {label} → refusé, mais PAS par la règle visée. Attendu « {motif} », "
              f"obtenu : {msg[:220].replace(chr(10), ' ')}")


# ── Fixtures ────────────────────────────────────────────────────────────────────────────────────
# Une question minimale mais LICITE, dont chaque cas négatif ne défait qu'une chose. Une fixture
# plus favorable que le référentiel réel serait un check aveugle au vert
# (`feedback_fixture_copiee_du_reel`) : celle-ci est calquée sur `qf_2`, plancher A, deux
# archétypes déclarés.
ARCHETYPES = ["rentable", "pre_revenus"]


def q_base(**over):
    d = {
        "id": "zz_1",
        "enonce": "Le résultat comptable se transforme-t-il en trésorerie disponible ?",
        "chemin_indexation": "cadre_test.conversion",
        "nature_attendue": "mesure",
        "plancher_tier": "A",
        "rouverte_par": ["resultats", "surprise_concurrence", "integrite_comptes"],
        "sens_admis": ["fort", "faible"],
        "ingredients_requis": [
            {"id": "resultat_net", "libelle": "Résultat net de l'exercice considéré",
             "essentiel": True, "duree_de_vie": "jugement"},
        ],
        "variables_par_archetype": {
            "rentable": {"mode": "variable", "variable": "Part du résultat retrouvée en cash"},
            "pre_revenus": {"mode": "sans_objet",
                            "motif_gabarit": "Un résultat structurellement négatif ne se convertit pas",
                            "aucun_substitut": True},
        },
        # Calqué sur `qf_2` : un chiffre clé déclaré (4 bis).
        "chiffres_cles": [{"id": "part_en_tresorerie", "libelle": "Part du résultat retrouvée en trésorerie",
                           "unite": "%", "periode": "moyenne 3 ans"}],
    }
    d.update(over)
    return d


def fw_base(**over):
    """Un framework minimal LICITE — détenteur unique de sa forme (#46).

    Les cas [G]–[N] recopiaient ce dict en ligne, six fois. Le jour où `FrameworkDefinition` a gagné
    `bloc_memo` (requis, lot 5), les six ont rougi d'un coup — et pas sur la règle visée : chacune
    annonçait « refusé, mais PAS par la règle visée ». Le harnais a fait son travail (il exige le
    NOM de l'assert qui rougit), mais six jumeaux à corriger pour un champ, c'est exactement ce que
    #46 décrit. Un seul endroit le déclare désormais.
    """
    d = {
        "id": "cadre_test",
        "libelle": "Cadre de test",
        "etape_benchmark": 5,
        "methodologie": "Méthodologie de test, assez longue pour passer la longueur minimale.",
        "nature_dominante": "mesure",
        "bloc_memo": "business_model",
        "lit_le_socle": False,
        "questions": [q_base()],
    }
    d.update(over)
    return d


@functools.lru_cache(maxsize=None)
def _parse_yaml(texte: str):
    """Un parse par CONTENU de fichier : le même `frameworks.yaml` était reparsé 267 fois (60 s sur
    une suite de 7 min, parseur YAML en Python pur). La clef est le TEXTE relu à chaque appel, pas le
    chemin : un référentiel muté (test négatif) a un autre texte, donc son propre parse."""
    return yaml.safe_load(texte)


def _referentiel_yaml():
    """Le référentiel réel, relu sur disque, en COPIE PROFONDE à chaque appel : chaque appelant reçoit
    un objet neuf qu'il peut muter sans contaminer le suivant — exactement comme un `safe_load` frais."""
    return copy.deepcopy(_parse_yaml(FRAMEWORKS_YAML.read_text(encoding="utf-8")))


def _catalogue_reel():
    """Le catalogue `types_evenement` COPIÉ du référentiel réel, jamais écrit à la main : une
    fixture plus favorable que le réel serait aveugle au vert (`feedback_fixture_copiee_du_reel`)."""
    brut = _referentiel_yaml()
    return [dict(t) for t in brut["types_evenement"]]


def _table_reelle():
    """La table des causes de révision COPIÉE du référentiel réel (même raison que le catalogue)."""
    brut = _referentiel_yaml()
    return [dict(c) for c in brut["revisions_de_prevision"]]


def _fonds_reel():
    """Les décisions du fonds COPIÉES du référentiel réel (même raison que le catalogue)."""
    brut = _referentiel_yaml()
    return {k: dict(v) for k, v in brut["parametres_du_fonds"].items()}


def fichier_base(**over):
    d = {
        "schema_version": FRAMEWORK_DEFINITION_SCHEMA_VERSION,
        "archetypes": list(ARCHETYPES),
        "types_evenement_version": _referentiel_yaml()["types_evenement_version"],
        "rappels_ecartes": True,
        "fraicheur_par_duree_de_vie": True,
        "fraicheur_par_sujet": True,
        "types_evenement": _catalogue_reel(),
        "revisions_de_prevision": _table_reelle(),
        "parametres_du_fonds": _fonds_reel(),
        "frameworks": [fw_base()],
    }
    d.update(over)
    return d


def charge(brut):
    """Le chemin RÉEL de chargement : contrat puis pont. Valider seulement le contrat sauterait
    les invariants relationnels, et les cas G–M passeraient au vert sans avoir été atteints."""
    fichier = FrameworksFile.model_validate(brut)
    fwk._valider_pont_definitions(fichier)
    return fichier


print("1. le référentiel charge, et il charge INERTE")
_src_pont = inspect.getsource(fwk)
check("le chargeur utilise `yaml.safe_load` (jamais `yaml.load`)",
      "yaml.safe_load" in _src_pont and not re.search(r"yaml\.load\s*\(", _src_pont),
      "→ un fichier de données qui peut instancier un objet Python n'est plus inerte")
check(f"`{FRAMEWORKS_YAML.name}` existe et est le chemin par défaut du chargeur",
      FRAMEWORKS_YAML.exists(),
      f"→ introuvable : {FRAMEWORKS_YAML}")
valide("le référentiel RÉEL charge et passe contrat + invariants", load_frameworks)

_reel = load_frameworks()
_questions = [q for f in _reel.frameworks for q in f.questions]
# Le référentiel CROÎT (roadmap 05) : on n'y garde plus un décompte figé — il serait réécrit à chaque
# framework, donc écrit depuis sa propre constante (4ᵉ faux vert). Les pilotes doivent y rester, et le
# nombre exact de questions est confronté à la SPEC, lue indépendamment (§7).
check("le référentiel porte toujours les 2 pilotes (§4)",
      {"qualite_financiere", "defendabilite"} <= {f.id for f in _reel.frameworks},
      f"→ frameworks : {[f.id for f in _reel.frameworks]}")


print("\n2. le contrat REFUSE les définitions creuses")
rejete("une question sans aucun ingrédient ESSENTIEL",
       lambda: QuestionDefinition.model_validate(q_base(ingredients_requis=[
           {"id": "accessoire", "libelle": "Un ingrédient utile mais pas indispensable",
            "essentiel": False, "duree_de_vie": "jugement"}])),
       "sa couverture serait satisfaite par le corpus vide")
rejete("deux ingrédients qui portent le même id",
       lambda: QuestionDefinition.model_validate(q_base(ingredients_requis=[
           {"id": "resultat_net", "libelle": "Résultat net de l'exercice considéré",
            "essentiel": True, "duree_de_vie": "jugement"},
           {"id": "resultat_net", "libelle": "Résultat net, une seconde fois par mégarde",
            "essentiel": True, "duree_de_vie": "jugement"}])),
       "deux ingrédients portent le même id")
rejete("un ingrédient dont le libellé tient en trois mots",
       lambda: QuestionDefinition.model_validate(q_base(ingredients_requis=[
           {"id": "roic", "libelle": "Le ROIC", "essentiel": True, "duree_de_vie": "jugement"}])),
       "at least 20 characters")
rejete("un énoncé écrit en artefact comptable (« Quel est le ROIC ? »)",
       lambda: QuestionDefinition.model_validate(q_base(enonce="Quel est le ROIC ?")),
       "at least 30 characters")
rejete("un plancher desserré SANS motif déclaré (§4.2.2)",
       lambda: QuestionDefinition.model_validate(q_base(plancher_tier="B")),
       "Un desserrage se DÉCLARE")
rejete("un motif de desserrage sur un plancher qui n'est PAS desserré",
       lambda: QuestionDefinition.model_validate(
           q_base(plancher_tier="A",
                  motif_plancher="Un motif orphelin qui survivra au prochain resserrage")),
       "non desserré")
rejete("un `sans_objet` sans motif",
       lambda: VariableArchetype.model_validate({"mode": "sans_objet", "aucun_substitut": True}),
       "un hors-sujet sans motif est un trou déguisé")
rejete("un `sans_objet` qui ne dit NI son substitut NI son absence de substitut",
       lambda: VariableArchetype.model_validate(
           {"mode": "sans_objet", "motif_gabarit": "Un motif suffisamment long pour passer"}),
       "jamais les deux, jamais aucun des deux")
rejete("un `sans_objet` qui déclare les DEUX à la fois",
       lambda: VariableArchetype.model_validate(
           {"mode": "sans_objet", "motif_gabarit": "Un motif suffisamment long pour passer",
            "substitut_question_id": "qf_7", "aucun_substitut": True}),
       "jamais les deux, jamais aucun des deux")
rejete("un archétype `variable` sans variable",
       lambda: VariableArchetype.model_validate({"mode": "variable"}),
       "sans dire à quoi elle s'applique")
rejete("un archétype `variable` qui porte quand même un substitut",
       lambda: VariableArchetype.model_validate(
           {"mode": "variable", "variable": "Une variable licite", "aucun_substitut": True}),
       "soit couvert, soit sans objet, jamais les deux")
rejete("un champ inconnu dans une définition (extra='forbid')",
       lambda: QuestionDefinition.model_validate(q_base(seuil_de_couverture=0.8)),
       "Extra inputs are not permitted")
valide("la question minimale licite se construit",
       lambda: QuestionDefinition.model_validate(q_base()))


print("\n3. les invariants RELATIONNELS (#37) — ceux qu'un contrat d'objet ne peut pas voir")
rejete("[G] deux frameworks qui déclarent la MÊME question",
       lambda: charge(fichier_base(frameworks=[
           fw_base(id="cadre_a", libelle="Cadre A"),
           fw_base(id="cadre_b", libelle="Cadre B", etape_benchmark=4, bloc_memo="industry",
                   questions=[q_base(chemin_indexation="cadre_test.autre")])])),
       "[G]")
# ⚠️ Les deux questions sont dans des frameworks DIFFÉRENTS, et portent des id différents. Dans un
# même framework, c'est le contrat (`_les_questions_sont_distinctes`) qui prononce le refus, et le
# cas passerait au vert sans jamais atteindre [H] : la fixture serait non discriminante (1ᵉʳ faux
# vert). Mesuré, pas prévu — la première version de ce cas rougissait sur l'autre règle.
rejete("[H] deux frameworks dont deux questions partagent un chemin d'indexation",
       lambda: charge(fichier_base(frameworks=[
           fw_base(id="cadre_a", libelle="Cadre A"),
           fw_base(id="cadre_b", libelle="Cadre B", etape_benchmark=4, bloc_memo="industry",
                   questions=[q_base(id="zz_2")])])),
       "l'index ne saurait plus laquelle des deux il fonde")
rejete("[I] une question MUETTE sur un archétype déclaré",
       lambda: charge(fichier_base(archetypes=["rentable", "pre_revenus", "financiere"])),
       "[I]")
rejete("[I] une question qui INVENTE un archétype non déclaré",
       lambda: charge(fichier_base(archetypes=["rentable"])),
       "inventés"),
rejete("[J] un substitut qui pointe une question inexistante",
       lambda: charge(fichier_base(frameworks=[
           fw_base(libelle="Cadre A", questions=[q_base(variables_par_archetype={
               "rentable": {"mode": "variable", "variable": "Part du résultat en cash"},
               "pre_revenus": {"mode": "sans_objet",
                               "motif_gabarit": "Un motif suffisamment long pour passer le seuil",
                               "substitut_question_id": "zz_404"}})])])),
       "qui n'existe pas")
rejete("[J] un substitut qui pointe SA PROPRE question",
       lambda: charge(fichier_base(frameworks=[
           fw_base(libelle="Cadre A", questions=[q_base(variables_par_archetype={
               "rentable": {"mode": "variable", "variable": "Part du résultat en cash"},
               "pre_revenus": {"mode": "sans_objet",
                               "motif_gabarit": "Un motif suffisamment long pour passer le seuil",
                               "substitut_question_id": "zz_1"}})])])),
       "se cite elle-même comme substitut")
rejete("[M] un fichier dont la version ne correspond pas au contrat qui l'a validé",
       lambda: charge(fichier_base(schema_version="v2.9.0")),
       "[M]")
# [N] — le chemin est UNIQUE (garde [H]) et pointe pourtant ailleurs que chez son framework. Sans
# lui, la réconciliation §6 range la question sous un bloc de mémo que ce framework n'instruit pas,
# et le manager relit une réponse dont il n'a pas la méthodologie.
rejete("[N] une question dont le chemin d'indexation appartient à un AUTRE framework",
       lambda: charge(fichier_base(frameworks=[
           fw_base(libelle="Cadre A",
                   questions=[q_base(chemin_indexation="cadre_voisin.conversion")])])),
       "[N]")
valide("[N] un chemin préfixé par SON framework passe",
       lambda: charge(fichier_base(frameworks=[
           fw_base(libelle="Cadre A",
                   questions=[q_base(chemin_indexation="cadre_test.autre_chose")])])))
valide("le fichier de test minimal passe contrat ET invariants",
       lambda: charge(fichier_base()))

# ── [O] et [P], les deux invariants du lien framework → chapitre de note (lot 5, §6) ────────────
# Ils vivent ici et pas dans le contrat d'objet : un framework au `bloc_memo` fautif reste un
# framework bien formé (#37). C'est la RELATION au mémo qui est en cause, donc le pont.
rejete("[O] un framework qui projette sur un chapitre INEXISTANT du mémo",
       lambda: charge(fichier_base(frameworks=[fw_base(bloc_memo="rentabilite")])),
       "[O]")
rejete("[P] deux frameworks qui revendiquent le MÊME chapitre du mémo",
       lambda: charge(fichier_base(frameworks=[
           fw_base(id="cadre_a", libelle="Cadre A",
                   questions=[q_base(chemin_indexation="cadre_a.conversion")]),
           fw_base(id="cadre_b", libelle="Cadre B", etape_benchmark=4,
                   questions=[q_base(id="zz_2", chemin_indexation="cadre_b.autre")])])),
       "[P]")
# Le cas POSITIF de [P] — sans lui, la garde passerait aussi bien si elle refusait TOUT fichier à
# deux frameworks, et l'on ne saurait pas laquelle des deux propriétés on mesure.
valide("[P] deux frameworks sur DEUX chapitres distincts passent",
       lambda: charge(fichier_base(frameworks=[
           fw_base(id="cadre_a", libelle="Cadre A",
                   questions=[q_base(chemin_indexation="cadre_a.conversion")]),
           fw_base(id="cadre_b", libelle="Cadre B", etape_benchmark=4, bloc_memo="industry",
                   questions=[q_base(id="zz_2", chemin_indexation="cadre_b.autre")])])))


# ── [S] ce qui se reprend d'une autre méthodologie (#99) ────────────────────────────────────────
def _avec_reprise(repris_de, libelle, question_id="zz_2"):
    """Deux questions : `zz_1` (la base) et une seconde dont un ingrédient est repris."""
    return fichier_base(frameworks=[fw_base(questions=[q_base(), q_base(
        id=question_id, chemin_indexation="cadre_test.autre", ingredients_requis=[
            {"id": "resultat_net", "libelle": "Résultat net de l'exercice considéré", "essentiel": True, "duree_de_vie": "jugement"},
            {"id": "repris", "libelle": libelle, "essentiel": False, "repris_de": repris_de, "duree_de_vie": "reprise"}])])])


valide("[S] un ingrédient repris d'une question existante, nommée dans son libellé, passe",
       lambda: charge(_avec_reprise(["zz_1"], "Chiffre repris de zz_1, déjà instruit au dossier")))
rejete("[S] un ingrédient repris d'une question INCONNUE du référentiel",
       lambda: charge(_avec_reprise(["qf_2"], "Chiffre repris de qf_2, déjà instruit au dossier")),
       "question inconnue du référentiel")
rejete("[S] un ingrédient repris de SA PROPRE question",
       lambda: charge(_avec_reprise(["zz_2"], "Chiffre repris de zz_2, sa propre question")),
       "sa propre question")
rejete("[S] un ingrédient repris d'une question que son libellé ne NOMME pas",
       lambda: charge(_avec_reprise(["zz_1"], "Chiffre déjà instruit ailleurs au dossier")),
       "que son libellé ne nomme pas")
# L'encadré (4 bis) : la valorisation reprend un CHIFFRE, donc la question reprise doit en déclarer un.
# La base `zz_1` en déclare un ; la mutation que ce cas éprouve est « se_4 » (une position dans le cycle).
rejete("[S] un ingrédient repris d'une question qui ne déclare AUCUN chiffre clé",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=[]), q_base(
           id="zz_2", chemin_indexation="cadre_test.autre", ingredients_requis=[
               {"id": "resultat_net", "libelle": "Résultat net de l'exercice considéré", "essentiel": True, "duree_de_vie": "jugement"},
               {"id": "repris", "libelle": "Chiffre repris de zz_1, déjà instruit au dossier",
                "essentiel": False, "repris_de": ["zz_1"], "duree_de_vie": "reprise"}])])])),
       "qui ne déclare aucun chiffre clé")
rejete("une question sans déclaration d'encadré (le silence ne vaut pas « ne se chiffre pas »)",
       lambda: QuestionDefinition.model_validate({k: v for k, v in q_base().items() if k != "chiffres_cles"}),
       "chiffres_cles")
rejete("deux chiffres clés au même id",
       lambda: QuestionDefinition.model_validate(q_base(chiffres_cles=[
           {"id": "x", "libelle": "Un premier chiffre clé", "unite": "%", "periode": "dernier exercice"},
           {"id": "x", "libelle": "Un second chiffre clé", "unite": "M$", "periode": "dernier exercice"}])),
       "deux chiffres clés portent le même id")
valide("une question qui ne se chiffre pas DÉCLARE un encadré vide, et passe",
       lambda: QuestionDefinition.model_validate(q_base(chiffres_cles=[])))
_reel_q = {q.id: q for f in load_frameworks().frameworks for q in f.questions}
check("le référentiel réel : l'encadré instruit le 2026-09-29 (qf_4 = dette brute, trésorerie, dette nette, "
      "et depuis le 2026-10-12 la couverture des intérêts sur douze mois ; se_4 ne se chiffre pas)",
      [c.id for c in _reel_q["qf_4"].chiffres_cles] == ["dette_brute", "tresorerie_et_placements", "dette_nette",
                                                       "resultat_exploitation_douze_mois",
                                                       "charges_interets_douze_mois", "couverture_des_interets"]
      and _reel_q["se_4"].chiffres_cles == [],
      f"→ qf_4 {[c.id for c in _reel_q['qf_4'].chiffres_cles]}, se_4 {_reel_q['se_4'].chiffres_cles}")
# [T] (#101) : un chiffre CALCULÉ déclare sa formule sur les chiffres RELEVÉS de sa question — c'est le
# code qui le calcule. Mesuré le 2026-09-29 : laissé au modèle, la dette nette de RVMD sortait à −328 M$
# (la valeur de l'exemple du prompt) au lieu de −3 450,5.
_REL = [{"id": "dette_brute", "libelle": "Dette financière brute au bilan", "unite": "M$",
         "periode": "au dernier bilan"},
        {"id": "tresorerie", "libelle": "Trésorerie et placements au bilan", "unite": "M$",
         "periode": "au dernier bilan"}]


def _avec_calcul(calcul, unite="M$", extra=()):
    return fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=_REL + list(extra) + [
        {"id": "dette_nette", "libelle": "Dette nette, calculée par le code", "unite": unite,
         "periode": "au dernier bilan", "calcul": calcul}])])])


valide("[T] un chiffre calculé sur deux chiffres relevés de la même question, même unité, passe",
       lambda: charge(_avec_calcul("dette_brute - tresorerie")))
rejete("[T] un calcul qui lit un chiffre ABSENT de la question (le code ne saurait pas le calculer)",
       lambda: charge(_avec_calcul("dette_brute - tresorerie_inconnue")), "pas des chiffres RELEVÉS")
rejete("[T] un calcul qui lit un AUTRE chiffre calculé (le résultat dépendrait de l'ordre de calcul)",
       lambda: charge(_avec_calcul("dette_brute - tresorerie", extra=[
           {"id": "levier", "libelle": "Levier calculé sur la dette nette", "unite": "x",
            "periode": "au dernier bilan", "calcul": "dette_nette / tresorerie"}])), "pas des chiffres RELEVÉS")
rejete("[T] un calcul à exercice DÉCALÉ (un encadré se lit à une seule date)",
       lambda: charge(_avec_calcul("dette_brute - tresorerie[-1]")), "exercice décalé")
rejete("[T] un calcul qui additionne deux unités différentes (M$ − mois ne veut rien dire)",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=[
           _REL[0], {"id": "duree", "libelle": "Durée de financement restante", "unite": "mois",
                     "periode": "au dernier bilan"},
           {"id": "absurde", "libelle": "Somme sans objet économique", "unite": "M$",
            "periode": "au dernier bilan", "calcul": "dette_brute + duree"}])])])), "[T]")
rejete("un `calcul` hors de la grammaire fermée est refusé par le CONTRAT (avant tout pont)",
       lambda: QuestionDefinition.model_validate(q_base(chiffres_cles=_REL + [
           {"id": "dette_nette", "libelle": "Dette nette, calculée par le code", "unite": "M$",
            "periode": "au dernier bilan", "calcul": "dette_brute moins tresorerie"}])), "grammaire fermée")
check("[T] le référentiel réel : la dette nette et la couverture des intérêts (qf_4), les retraitements sur douze "
      "mois et leur part (qf_6), l'autonomie (qf_7) sont CALCULÉS, rien d'autre",
      {(q.id, c.id): c.calcul for q in _reel_q.values() for c in q.chiffres_cles if c.calcul}
      == {("qf_4", "dette_nette"): "dette_brute - tresorerie_et_placements",
          ("qf_4", "couverture_des_interets"): "resultat_exploitation_douze_mois / charges_interets_douze_mois",
          ("qf_6", "retraitements_discretionnaires"):
              "retraitements_exercice_clos + retraitements_cumul_en_cours - retraitements_cumul_an_passe",
          ("qf_6", "part_des_retraitements"): "(retraitements_exercice_clos + retraitements_cumul_en_cours - "
                                              "retraitements_cumul_an_passe) / resultat_net_douze_mois * 100",
          ("qf_7", "autonomie"): "tresorerie_mobilisable / consommation_retenue * 12"},
      f"→ {[(q.id, c.id, c.calcul) for q in _reel_q.values() for c in q.chiffres_cles if c.calcul]}")
# #105 — la règle de PRUDENCE (arbitrage du 2026-09-30) : l'autonomie se calcule sur la plus forte du
# constaté (obligatoire) et de la prévision de la direction (facultative).
_q7 = {c.id: c for c in _reel_q["qf_7"].chiffres_cles}
check("[T] qf_7 retient la plus forte du constaté et de la prévision ; la prévision seule est facultative",
      _q7["consommation_retenue"].le_plus_eleve_de == ["consommation_constatee", "consommation_prevue"]
      and _q7["consommation_prevue"].facultatif and not _q7["consommation_constatee"].facultatif
      and {c.id for c in _reel_q["qf_7"].chiffres_cles if c.facultatif} == {"consommation_prevue"},
      f"→ {[(c.id, c.le_plus_eleve_de, c.facultatif) for c in _reel_q['qf_7'].chiffres_cles]}")
_PREV = {"id": "prevue", "libelle": "Dépenses annoncées par la direction", "unite": "M$",
         "periode": "exercice en cours", "facultatif": True}
rejete("[T] un chiffre retenu parmi des chiffres qui ne sont pas relevés",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=_REL + [
           {"id": "retenu", "libelle": "Le plus élevé de deux chiffres", "unite": "M$",
            "periode": "au dernier bilan", "le_plus_eleve_de": ["dette_brute", "inconnu"]}])])])), "RELEVÉS")
rejete("[T] un chiffre retenu entre deux unités",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=_REL + [
           {"id": "duree", "libelle": "Durée de financement restante", "unite": "mois",
            "periode": "au dernier bilan"},
           {"id": "retenu", "libelle": "Le plus élevé de deux chiffres", "unite": "M$",
            "periode": "au dernier bilan", "le_plus_eleve_de": ["dette_brute", "duree"]}])])])), "deux unités")
rejete("[T] un chiffre retenu parmi des chiffres TOUS facultatifs (il reposerait sur une prévision seule)",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[q_base(chiffres_cles=_REL + [
           _PREV, dict(_PREV, id="prevue_bis"),
           {"id": "retenu", "libelle": "Le plus élevé de deux chiffres", "unite": "M$",
            "periode": "au dernier bilan", "le_plus_eleve_de": ["prevue", "prevue_bis"]}])])])), "obligatoire")
rejete("un chiffre à la fois calculé et retenu est refusé par le CONTRAT",
       lambda: QuestionDefinition.model_validate(q_base(chiffres_cles=_REL + [
           {"id": "x", "libelle": "Deux façons de s'établir", "unite": "M$", "periode": "au dernier bilan",
            "calcul": "dette_brute - tresorerie", "le_plus_eleve_de": ["dette_brute", "tresorerie"]}])),
       "une seule façon")
rejete("un chiffre calculé marqué facultatif est refusé par le CONTRAT",
       lambda: QuestionDefinition.model_validate(q_base(chiffres_cles=_REL + [
           {"id": "x", "libelle": "Calculé mais facultatif", "unite": "M$", "periode": "au dernier bilan",
            "calcul": "dette_brute - tresorerie", "facultatif": True}])), "RELEVÉ peut être facultatif")
check("les trois liens « repris de » corrigés : résultat normalisé ← qf_1/qf_6, dilution ← qf_4/qf_7, "
      "actions diluées relevées avec le cours (jamais reprises)",
      {i.id: i.repris_de for i in _reel_q["va_1"].ingredients_requis}.get("resultat_normalise") == ["qf_1", "qf_6"]
      and {i.id: i.repris_de for i in _reel_q["va_2"].ingredients_requis}.get("dilution_future") == ["qf_4", "qf_7"]
      and {i.id: i.repris_de for i in _reel_q["va_1"].ingredients_requis}.get("nombre_d_actions_dilue") == [],
      f"→ va_1 {[(i.id, i.repris_de) for i in _reel_q['va_1'].ingredients_requis]}")
rejete("un `repris_de` en double",
       lambda: QuestionDefinition.model_validate(q_base(ingredients_requis=[
           {"id": "r", "libelle": "Chiffre repris de qf_2 et de qf_2", "essentiel": True, "duree_de_vie": "reprise",
            "repris_de": ["qf_2", "qf_2"]}])), "doublon")

# ── Durée de vie et cadence d'un ingrédient (règle de fraîcheur, 06-regle-fraicheur.md, 2026-10-16) ──
def _ing(**kw):
    base = {"id": "x", "libelle": "Un ingrédient dont le libellé est assez long", "essentiel": True}
    base.update(kw)
    return lambda: QuestionDefinition.model_validate(q_base(ingredients_requis=[base]))

rejete("un ingrédient SANS durée de vie (requise, sans défaut)", _ing(), "duree_de_vie")
rejete("une durée de vie hors vocabulaire", _ing(duree_de_vie="eternelle"), "duree_de_vie")
rejete("un chiffre courant sans cadence", _ing(duree_de_vie="chiffre_courant"), "porte sa `cadence`")
rejete("un historique sans cadence", _ing(duree_de_vie="historique"), "porte sa `cadence`")
rejete("un jugement AVEC une cadence", _ing(duree_de_vie="jugement", cadence="annuelle"), "sans objet")
rejete("une description annuelle AVEC une cadence",
       _ing(duree_de_vie="description_annuelle", cadence="annuelle"), "sans objet")
rejete("un ingrédient repris sans la durée `reprise`",
       _ing(repris_de=["qf_2"], duree_de_vie="jugement"), "va avec `repris_de`")
rejete("la durée `reprise` sans `repris_de`", _ing(duree_de_vie="reprise"), "va avec `repris_de`")
rejete("un ingrédient du socle classé jugement", _ing(depuis_le_socle=True, duree_de_vie="jugement"),
       "c'est un chiffre")
check("un historique à cadence annuelle passe", QuestionDefinition.model_validate(q_base(ingredients_requis=[
    {"id": "x", "libelle": "Un ingrédient dont le libellé est assez long", "essentiel": True,
     "duree_de_vie": "historique", "cadence": "annuelle"}])) is not None)
_toutes = [i for f in load_frameworks().frameworks for q in f.questions for i in q.ingredients_requis]
# Plancher contre un référentiel vidé, pas un décompte cible : 129 → 128 le 2026-10-19 (qf_1 ne collecte plus
# de coût du capital, #137 point 10).
check(f"le référentiel réel porte ses ingrédients ({len(_toutes)})", len(_toutes) >= 128)
_durees = {i.duree_de_vie for i in _toutes}
check(f"le référentiel réel emploie les six durées de vie (atteignabilité) : {sorted(_durees)}",
      _durees == {"chiffre_courant", "historique", "description_annuelle", "jugement", "reprise",
                  "au_cours_du_jour"})

# ── [Q] et [R], ce qui rouvre quoi (#89) ─────────────────────────────────────────────────────────
# Créer un framework, c'est décider ce qui rouvre chacune de ses questions : l'absence se REFUSE au
# contrat, la faute de frappe et le type non listable au pont, et la table de FORME (code) doit
# rester dans le catalogue (données).
rejete("une question qui ne déclare PAS ce qui la rouvre",
       lambda: QuestionDefinition.model_validate(
           {k: v for k, v in q_base().items() if k != "rouverte_par"}),
       "rouverte_par")
rejete("une question dont `rouverte_par` est vide",
       lambda: QuestionDefinition.model_validate(q_base(rouverte_par=[])),
       "at least 1 item")
rejete("[Q] une question rouverte par un type ABSENT du catalogue (faute de frappe)",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[
           q_base(rouverte_par=["financment"])])])),
       "absent du catalogue")
rejete("[Q] une question qui liste un type qui ne rouvre RIEN (`routine`)",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[
           q_base(rouverte_par=["resultats", "routine"])])])),
       "un type qui ne rouvre rien")
rejete("[Q] une question qui liste un type de portée TOTALE (`perimetre`)",
       lambda: charge(fichier_base(frameworks=[fw_base(questions=[
           q_base(rouverte_par=["resultats", "perimetre"])])])),
       "rouvre déjà TOUTES les questions")
rejete("[R] le catalogue perd un type que la FORME produit (`financement`)",
       lambda: charge(fichier_base(
           types_evenement=[t for t in _catalogue_reel() if t["id"] != "financement"],
           frameworks=[fw_base(questions=[q_base(rouverte_par=["resultats"])])])),
       "absents du catalogue")
rejete("[R] `a_qualifier` rétrogradé à une portée partielle",
       lambda: charge(fichier_base(types_evenement=[
           dict(t, portee="questions_declarees") if t["id"] == "a_qualifier" else t
           for t in _catalogue_reel()])),
       "doit rouvrir tout")
# #93 — l'origine des événements (arbitrage A du 2026-09-28).
rejete("[#93] un type sans `origine` déclarée",
       lambda: charge(fichier_base(types_evenement=[
           {k: v for k, v in t.items() if k != "origine"} if t["id"] == "incident" else t
           for t in _catalogue_reel()])),
       "origine")
rejete("[#93] un événement EXTÉRIEUR de portée totale",
       lambda: charge(fichier_base(types_evenement=[
           dict(t, portee="toutes") if t["id"] == "concurrent_offensive" else t
           for t in _catalogue_reel()])),
       "jamais tout le dossier")
rejete("[#93] un événement EXTÉRIEUR qui ne rouvrirait rien",
       lambda: charge(fichier_base(types_evenement=[
           dict(t, portee="aucune") if t["id"] == "concurrent_revers" else t
           for t in _catalogue_reel()])),
       "jamais rien")
rejete("[R] un type que la FORME produit déclaré d'origine extérieure (`financement`)",
       lambda: charge(fichier_base(types_evenement=[
           dict(t, origine="exterieur") if t["id"] == "financement" else t
           for t in _catalogue_reel()])),
       "origine extérieure")
_ext = {t.id for t in _reel.types_evenement if t.origine == "exterieur"}
_listes = {t for _q in _questions for t in _q.rouverte_par}
check("chaque événement extérieur déclaré rouvre au moins une question (sinon il n'a pas de raison "
      "d'être au catalogue)", bool(_ext) and _ext <= _listes,
      f"→ extérieurs {sorted(_ext)}, jamais listés : {sorted(_ext - _listes)}")
check("un événement extérieur ne rouvre que les questions qui le déclarent", all(
          fwk.types_qui_rouvrent(_reel, _q.id) & _ext == frozenset(_q.rouverte_par) & _ext
          for _q in _questions), "")
_univ = {t.id for t in _reel.types_evenement if t.portee == "toutes"}
check("#94 : un départ ou une nomination de dirigeants rouvre ma_4, ma_5, ma_6 et ma_7 (scission du 2026-10-16), et aucune autre",
      sorted(q.id for q in _questions if "gouvernance" in q.rouverte_par) == ["ma_4", "ma_5", "ma_6", "ma_7"],
      f"→ {sorted(q.id for q in _questions if 'gouvernance' in q.rouverte_par)}")
check("les types de portée totale du référentiel réel sont exactement a_qualifier, perimetre, "
      "existentiel", _univ == {"a_qualifier", "perimetre", "existentiel"}, f"→ {sorted(_univ)}")
check("`types_qui_rouvrent(qf_4)` = ses types déclarés ∪ les types de portée totale",
      fwk.types_qui_rouvrent(_reel, "qf_4")
      == frozenset(next(q for q in _questions if q.id == "qf_4").rouverte_par) | _univ,
      f"→ {sorted(fwk.types_qui_rouvrent(_reel, 'qf_4'))}")
# Arbitrages du 2026-09-26 (qf_4, qf_7), puis du 2026-09-28 : une levée de fonds est un acte
# d'allocation (#94 — ma_1, ma_3) et change la valeur PAR ACTION (#95 — va_1, va_2, va_4, va_6 ; pas
# va_3, la classe de référence, ni va_5, un multiple de prix). Scission du 2026-10-04 (#114) : la revue
# des clauses (qf_8) hérite de l'ancien qf_4 — un nouvel emprunt apporte de nouvelles clauses.
check("les arbitrages : un FINANCEMENT rouvre qf_4, qf_7, qf_8, ma_1, ma_3, va_1, va_2, va_4 et va_6, et "
      "aucune autre question",
      sorted(q.id for q in _questions if "financement" in q.rouverte_par)
      == ["ma_1", "ma_3", "qf_4", "qf_7", "qf_8", "va_1", "va_2", "va_4", "va_6"],
      f"→ {sorted(q.id for q in _questions if 'financement' in q.rouverte_par)}")

# [V] — la table des causes de révision (§14 de `06-regle-fraicheur.md`, validée le 2026-10-16).
check("l'arbitrage du 16/10 : un écart dû à un choix d'ALLOCATION rouvre ma_1, ma_5, qf_3, qf_7, me_3, va_1, "
      "va_2 et va_6, et aucune autre question",
      sorted(q.id for q in _questions if "surprise_allocation" in q.rouverte_par)
      == ["ma_1", "ma_5", "me_3", "qf_3", "qf_7", "va_1", "va_2", "va_6"],
      f"→ {sorted(q.id for q in _questions if 'surprise_allocation' in q.rouverte_par)}")
_dep = next((c for c in _reel.revisions_de_prevision if c.id == "depenses_exploitation"), None)
check("l'arbitrage du 16/10 : un relèvement (ou une baisse) de DÉPENSES ne rouvre jamais la concurrence",
      _dep is not None and "concurrence" not in _dep.hausse.causes + _dep.baisse.causes
      and set(_dep.hausse.causes) == {"allocation", "execution"},
      f"→ {_dep}")
_ca = next((c for c in _reel.revisions_de_prevision if c.id == "chiffre_affaires"), None)
check("une BAISSE du chiffre d'affaires peut venir d'une décision réglementaire (type ajouté), pas une hausse",
      _ca is not None and _ca.baisse.types == ["reglementaire_defavorable"] and _ca.hausse.types == [],
      f"→ {_ca}")


def _table(**chg):
    """La table réelle, la ligne `depenses_exploitation` modifiée par `chg` (sens → dict)."""
    return [dict(c, **chg) if c["id"] == "depenses_exploitation" else c for c in _table_reelle()]


rejete("[V] une table des causes de révision ABSENTE",
       lambda: charge({k: v for k, v in fichier_base().items() if k != "revisions_de_prevision"}),
       "revisions_de_prevision")
rejete("[V] une cause que le lecteur ne peut pas dire",
       lambda: charge(fichier_base(revisions_de_prevision=_table(
           hausse={"causes": ["allocation", "hasard"], "types": []}))),
       "que le lecteur ne peut pas dire")
rejete("[V] un type ajouté hors du catalogue",
       lambda: charge(fichier_base(revisions_de_prevision=_table(
           hausse={"causes": ["allocation"], "types": ["lancement"]}))),
       "ajoute `lancement`")
rejete("[V] un type ajouté d'origine extérieure (une révision de l'émetteur n'est pas un fait de concurrent)",
       lambda: charge(fichier_base(revisions_de_prevision=_table(
           hausse={"causes": ["allocation"], "types": ["concurrent_offensive"]}))),
       "ajoute `concurrent_offensive`")
rejete("[V] un `surprise_*` ajouté directement (il vient des causes)",
       lambda: charge(fichier_base(revisions_de_prevision=_table(
           hausse={"causes": ["allocation"], "types": ["surprise_concurrence"]}))),
       "ajoute `surprise_concurrence`")
rejete("[V] le catalogue perd `surprise_allocation` (une cause sans type ne rouvrirait rien)",
       lambda: charge(fichier_base(types_evenement=[t for t in _catalogue_reel()
                                                    if t["id"] != "surprise_allocation"])),
       "manquent ['surprise_allocation']")
rejete("[V] deux lignes pour le même chiffre",
       lambda: charge(fichier_base(revisions_de_prevision=_table_reelle() + _table_reelle()[:1])),
       "doublon")
rejete("[V] un terme en majuscules (jamais trouvé dans une phrase lue en minuscules)",
       lambda: charge(fichier_base(revisions_de_prevision=_table(termes=["R&D"]))),
       "minuscules")


print("\n4. les profils portent EXACTEMENT les clefs que le pont lit")
# Le pont lit par `profil.get("plancher_tier")` / `.get("nature_attendue")`. Un `.get` sur une clef
# absente rend `None`, et les contrôles D et E se contentent alors de ne rien faire : le mode de
# panne n'est pas une erreur, c'est un SAUT. On l'asserte donc au point de lecture réel — la clef
# telle que le pont l'épelle — et pas sur une liste réécrite ici.
_profils = question_profiles(_reel)
check("un profil est produit pour chacune des 13 questions",
      len(_profils) == len(_questions),
      f"→ {len(_profils)} profils pour {len(_questions)} questions")
_src_valid = inspect.getsource(fwk.valider_pont_framework_answer)
_lues_reellement = set(re.findall(r'profil\.get\(\s*"([a-z_]+)"', _src_valid))
check("les clefs réellement lues par le pont sont celles déclarées (`CLEFS_PROFIL_LUES` + facultatives)",
      _lues_reellement == set(CLEFS_PROFIL_LUES) | set(CLEFS_PROFIL_FACULTATIVES),
      f"→ le pont lit {sorted(_lues_reellement)}, la table déclare "
      f"{sorted(set(CLEFS_PROFIL_LUES) | set(CLEFS_PROFIL_FACULTATIVES))}")
check("chaque profil porte les clefs obligatoires, non nulles",
      all(p.get(c) is not None for p in _profils.values() for c in CLEFS_PROFIL_LUES),
      "→ une clef nulle fait SAUTER les contrôles D/E sans rien signaler")
check("chaque profil porte les clefs facultatives (présentes, nulles admises)",
      all(c in p for p in _profils.values() for c in CLEFS_PROFIL_FACULTATIVES),
      "→ une clef facultative absente se lit `None` : une faute d'orthographe sauterait [S bis]")
check("chaque profil porte au moins un ingrédient essentiel",
      all(p["ingredients_essentiels"] for p in _profils.values()),
      "→ une question qui n'exige rien est couverte par le corpus vide")


print("\n5. ⚠️ aucune question ne nomme le CORPUS — la garde de l'ordre questions → données")
# Les données de la base sont l'HISTORIQUE DE TEST d'un système inachevé : elles peuvent servir à
# éprouver le référentiel, jamais à le concevoir. Si un énoncé ou un ingrédient nommait un émetteur,
# une entry ou un mécanisme de stockage, le référentiel aurait été rétro-conçu depuis ce que la base
# contient — et la couverture qu'on en mesurerait serait sa propre constante.
#
# ⚠️ On asserte sur les données PARSÉES. L'en-tête du YAML énonce l'interdit, donc il contient les
# jetons interdits : un grep sur le texte brut lirait sa propre énonciation (#56).
JETONS_INTERDITS = [
    # des émetteurs — un référentiel universel ne nomme aucun acteur (#31)
    "nvda", "nvidia", "msft", "microsoft", "rvmd", "revolution medicines", "aapl", "apple",
    # des références au corpus stocké
    # ⚠️ `covers` reste interdit bien que la colonne soit archivée (036) : ce qui est proscrit est
    # qu'un énoncé nomme un mécanisme de stockage, et un nom retiré du schéma reste un nom de
    # stockage sous la plume d'un rédacteur. `question_coverage` le rejoint pour la même raison —
    # re-vocabulariser une rigidité ne la retire pas (#57), et l'interdit doit suivre le nouveau
    # vocabulaire le jour même, sinon il ne garde plus que l'ancien.
    "entry", "entrée #", "covers", "question_coverage", "mvdd", "agent_synthesis", "llm_memory",
    "context pack", "orphelin", "knowledge_entries", "synthesis_targets",
    # des artefacts de dépôt : nommer le document, c'est présumer qu'il existe déjà en base
    "10-k", "10-q", "8-k", "edgar", "xbrl", "sec.gov",
]
_champs_libres: list[tuple[str, str, str]] = []
for f in _reel.frameworks:
    for q in f.questions:
        _champs_libres.append((q.id, "enonce", q.enonce))
        for i in q.ingredients_requis:
            _champs_libres.append((q.id, f"ingredient.{i.id}", i.libelle))
        for a, va in q.variables_par_archetype.items():
            for nom, val in (("variable", va.variable), ("motif_gabarit", va.motif_gabarit)):
                if val:
                    _champs_libres.append((q.id, f"{a}.{nom}", val))

_fautes = [(qid, ou, j) for qid, ou, txt in _champs_libres
           for j in JETONS_INTERDITS if j in txt.lower()]
check("aucun énoncé, ingrédient ou gabarit ne nomme un émetteur, une entry ou un dépôt",
      not _fautes,
      f"→ {_fautes[:5]}")
_refs = [(qid, ou) for qid, ou, txt in _champs_libres if re.search(r"#\s*\d+", txt)]
check("aucun champ ne référence une entry par son numéro",
      not _refs, f"→ {_refs[:5]}")
# L'assert POSITIF qui va avec : dépouiller la prose ne suffit pas, encore faut-il que la prose
# restante dise quelque chose. Un référentiel de 13 libellés vides passerait les deux asserts
# ci-dessus sans effort.
check("les libellés d'ingrédients sont écrits pour être CHERCHÉS (≥ 5 mots en moyenne)",
      (sum(len(t.split()) for _, ou, t in _champs_libres if ou.startswith("ingredient."))
       / max(1, sum(1 for _, ou, _ in _champs_libres if ou.startswith("ingredient.")))) >= 5,
      "→ un libellé télégraphique ne descend pas au search-worker comme un mandat")


print("\n6. les vocabulaires n'ont pas divergé de leur DÉTENTEUR (#46)")
check("`NatureEntry` (contrat de réponse) == `common.NATURES`",
      set(get_args(NatureEntry)) == set(NATURES),
      f"→ {sorted(get_args(NatureEntry))} vs {sorted(NATURES)}")
_nat_def = set(get_args(QuestionDefinition.model_fields["nature_attendue"].annotation))
check("`nature_attendue` (contrat de définition) == `common.NATURES`",
      _nat_def == set(NATURES), f"→ {sorted(_nat_def)} vs {sorted(NATURES)}")
check("`PLANCHERS_DESSERRES` est un sous-ensemble STRICT de `TIER_ORDER`",
      set(PLANCHERS_DESSERRES) < set(TIER_ORDER),
      "→ un tier desserré hors du référentiel de tiers ne serait jamais atteint")
check("les planchers réellement employés appartiennent tous à `TIER_ORDER`",
      all(q.plancher_tier in TIER_ORDER for q in _questions))


print("\n6 bis. [U] le SOCLE DES COMPTES (2026-10-04) : un chiffre ou un ingrédient s'y adosse dans les règles")
_SOCLE_DB = {"id": "dette_brute", "libelle": "Dette brute lue dans les comptes reconstitués", "unite": "M$",
             "periode": "au dernier bilan",
             "socle": {"formule": "dette_financiere_courante + dette_financiere_non_courante", "periode": "dernier_bilan"}}


def _avec_socle(chiffre=None, lit=True, ingredient_socle=False):
    q = q_base(chiffres_cles=[chiffre or _SOCLE_DB],
               ingredients_requis=[{"id": "resultat_net", "libelle": "Résultat net de l'exercice considéré",
                                    "essentiel": True, "depuis_le_socle": ingredient_socle,
                                    "duree_de_vie": "chiffre_courant", "cadence": "trimestrielle"}])
    return fichier_base(frameworks=[fw_base(lit_le_socle=lit, questions=[q])])


valide("[U] un chiffre lu dans le socle, sur des lignes du gabarit, dans un framework qui le lit, passe",
       lambda: charge(_avec_socle()))
rejete("[U] un chiffre du socle qui nomme une ligne ABSENTE du gabarit maison",
       lambda: charge(_avec_socle({**_SOCLE_DB, "socle": {"formule": "dette_cachee", "periode": "dernier_bilan"}})),
       "ce ne sont pas des lignes du gabarit")
rejete("[U] un chiffre du socle dans un framework qui ne LIT PAS le socle (la pièce ne serait jamais au dossier)",
       lambda: charge(_avec_socle(lit=False)), "ne le lit pas")
rejete("[U] un ingrédient « lu dans le socle » dans un framework qui ne le lit pas",
       lambda: charge(_avec_socle(chiffre={k: v for k, v in _SOCLE_DB.items() if k != "socle"}, lit=False,
                                  ingredient_socle=True)), "ne le lit pas")
rejete("[U] un chiffre du socle à exercice DÉCALÉ (sa période est sa `periode`)",
       lambda: charge(_avec_socle({**_SOCLE_DB, "socle": {"formule": "dette_financiere_non_courante[-1]",
                                                          "periode": "dernier_bilan"}})), "la période d'un chiffre du socle")
rejete("un MONTANT du socle hors M$ est refusé par le CONTRAT (un ratio est un ratio maison)",
       lambda: charge(_avec_socle({**_SOCLE_DB, "unite": "%"})), "un montant lu dans le socle est en M$")
_RATIO_DB = {"id": "rendement_du_capital_employe", "libelle": "Rendement du capital employé sur cinq ans",
             "unite": "%", "periode": "moyenne 5 ans", "socle": {"ratio": "rendement_du_capital_employe_moyen"}}
valide("[U] un RATIO MAISON défini, dans son unité, dans un framework qui lit le socle, passe",
       lambda: charge(_avec_socle(_RATIO_DB)))
rejete("[U] un ratio maison INCONNU (le chiffre ne s'établirait jamais)",
       lambda: charge(_avec_socle({**_RATIO_DB, "socle": {"ratio": "rendement_invente"}})), "qui n'est pas défini")
rejete("[U] un ratio maison déclaré dans une AUTRE unité que la sienne (conversion silencieuse)",
       lambda: charge(_avec_socle({**_RATIO_DB, "unite": "points/an"})), "une unité convertie en silence")
rejete("un ratio maison qui porte AUSSI une formule est refusé par le CONTRAT",
       lambda: charge(_avec_socle({**_RATIO_DB, "socle": {"ratio": "pente_du_rendement", "formule": "tresorerie",
                                                         "periode": "dernier_bilan"}})), "exactement l'un des deux")
rejete("un ratio maison qui porte une période est refusé par le CONTRAT (il porte sa propre fenêtre)",
       lambda: charge(_avec_socle({**_RATIO_DB, "socle": {"ratio": "pente_du_rendement",
                                                         "periode": "dernier_exercice"}})), "sa propre fenêtre")
rejete("un montant du socle SANS période est refusé par le CONTRAT",
       lambda: charge(_avec_socle({**_SOCLE_DB, "socle": {"formule": "tresorerie"}})), "se lit à une date")
rejete("un chiffre du socle ET calculé est refusé par le CONTRAT (une seule façon d'être établi)",
       lambda: charge(_avec_socle({**_SOCLE_DB, "calcul": "a - b"})), "deux façons d'être établi")
rejete("une période de socle hors vocabulaire est refusée par le CONTRAT",
       lambda: charge(_avec_socle({**_SOCLE_DB, "socle": {"formule": "tresorerie", "periode": "moyenne_5_ans"}})),
       "periode")
_lus_socle = {(q.id, c.id): (c.socle.formule, c.socle.periode) for q in _reel_q.values() for c in q.chiffres_cles
              if c.socle and c.socle.formule}
_ratios_lus = {(q.id, c.id): c.socle.ratio for q in _reel_q.values() for c in q.chiffres_cles
               if c.socle and c.socle.ratio}
check("[U] le référentiel réel lit QUATRE ratios maison : rendement moyen (qf_1), conversion (qf_2), capital par "
      "point de croissance (qf_3), pente (qf_5)",
      _ratios_lus == {("qf_1", "rendement_du_capital_employe"): "rendement_du_capital_employe_moyen",
                      ("qf_2", "part_du_resultat_en_tresorerie"): "part_du_resultat_en_tresorerie",
                      ("qf_3", "capital_par_point_de_croissance"): "capital_par_point_de_croissance",
                      ("qf_5", "pente_du_rendement"): "pente_du_rendement"}, f"→ {_ratios_lus}")
check("[U] le référentiel réel lit dans le socle la dette brute, la trésorerie, le résultat d'exploitation et les "
      "intérêts sur douze mois, la consommation — et la dette brute compte le financement adossé aux redevances",
      set(_lus_socle) == {("qf_4", "dette_brute"), ("qf_4", "tresorerie_et_placements"),
                          ("qf_4", "resultat_exploitation_douze_mois"), ("qf_4", "charges_interets_douze_mois"),
                          ("qf_6", "resultat_net_douze_mois"),
                          ("qf_7", "tresorerie_mobilisable"), ("qf_7", "consommation_constatee")}
      and "financement_adosse_aux_redevances" in _lus_socle[("qf_4", "dette_brute")][0]
      and _lus_socle[("qf_7", "consommation_constatee")] == ("-flux_de_tresorerie_disponible", "douze_mois"),
      f"→ {_lus_socle}")
_fw_reels = {f.id: f.lit_le_socle for f in load_frameworks().frameworks}
# Jalon A (2026-10-13) : le modèle économique lit aussi le socle — l'historique de marge brute se tire du
# modèle des comptes (une pièce datée du dernier dépôt), pas d'un rapport annuel qui naîtrait périmé.
check("[U] la qualité financière, le modèle économique et la valorisation lisent le socle ; les autres "
      "frameworks, non (#108)",
      {f for f, lit in _fw_reels.items() if lit} == {"qualite_financiere", "modele_economique", "valorisation"},
      f"→ {_fw_reels}")



print("\n6 ter. [W] les DÉCISIONS DU FONDS (#137 point 10) : un chiffre qui en reprend une la nomme, dans son unité")
_FONDS_CC = {"id": "cout_du_capital", "libelle": "Taux exigé par le fonds, décision du comité", "unite": "%",
             "periode": "à la date de la décision", "parametre_du_fonds": "taux_exige"}


def _avec_fonds(chiffre=None, fonds=None):
    q = q_base(chiffres_cles=[chiffre or _FONDS_CC])
    return fichier_base(frameworks=[fw_base(questions=[q])],
                        **({"parametres_du_fonds": fonds} if fonds is not None else {}))


valide("[W] un chiffre qui reprend une décision du fonds EXISTANTE, dans son unité, passe",
       lambda: charge(_avec_fonds()))
rejete("[W] un chiffre qui reprend une décision du fonds INCONNUE (il ne s'établirait jamais)",
       lambda: charge(_avec_fonds({**_FONDS_CC, "parametre_du_fonds": "taux_invente"})), "qui n'existe pas")
rejete("[W] un chiffre déclaré dans une AUTRE unité que la décision du fonds (conversion silencieuse)",
       lambda: charge(_avec_fonds({**_FONDS_CC, "unite": "points/an"})), "une unité convertie en silence")
rejete("une décision du fonds ET un calcul sont refusés par le CONTRAT (une seule façon d'être établi)",
       lambda: charge(_avec_fonds({**_FONDS_CC, "calcul": "a - b"})), "deux façons d'être établi")
rejete("une décision du fonds dont la revue PRÉCÈDE la décision est refusée par le CONTRAT",
       lambda: charge(_avec_fonds(fonds={"taux_exige": {**_fonds_reel()["taux_exige"],
                                                        "revoir_avant": "2026-01-01"}})), "avant ou le jour")
rejete("un référentiel SANS décisions du fonds est refusé par le CONTRAT (chaque analyse chercherait son taux)",
       lambda: charge({k: v for k, v in fichier_base().items() if k != "parametres_du_fonds"}),
       "parametres_du_fonds")
_par_fonds = {(q.id, c.id): c.parametre_du_fonds for q in _reel_q.values() for c in q.chiffres_cles
              if c.parametre_du_fonds}
_tx = _reel.parametres_du_fonds.get("taux_exige")
check("[W] le référentiel réel : qf_1 compare au taux exigé par le fonds, 10 %, décidé le 2026-10-17, revu sous un an",
      _par_fonds == {("qf_1", "cout_du_capital"): "taux_exige"} and _tx is not None and _tx.valeur == 10
      and _tx.unite == "%" and _tx.decide_le.isoformat() == "2026-10-17"
      and (_tx.revoir_avant - _tx.decide_le).days <= 366, f"→ {_par_fonds}, {_tx}")
check("[W] qf_1 ne COLLECTE plus de coût du capital : aucun ingrédient ne le demande (une estimation de tiers "
      "n'est qu'un point de comparaison)",
      "qf_1" in _reel_q and {i.id for i in _reel_q["qf_1"].ingredients_requis} == {
          "resultat_operationnel_apres_impot", "capital_employe", "taux_imposition_effectif",
          "historique_cinq_exercices"},
      f"→ {[i.id for i in _reel_q['qf_1'].ingredients_requis] if 'qf_1' in _reel_q else 'qf_1 absente'}")

print("\n7. la spec et le référentiel ne divergent PAS (§4.1.1 / §4.2.1 / §4.3 …)")
# La spec porte les mêmes tables en prose. Le YAML est le DÉTENTEUR ; la spec est PARSÉE et
# confrontée, jamais recopiée à la main. Sans cette confrontation, les deux nomenclatures
# divergeraient au premier correctif — c'est exactement ce qui est arrivé aux cartes de provenance
# du lot 1 (#46).
_spec = Path("/roadmap/V3/03-spec-frameworks.md")
if not _spec.exists():
    fail += 1
    print(f"  FAIL spec absente ({_spec}) → section non mesurée ; un prérequis manquant ne doit "
          "jamais passer pour un 0")
else:
    _txt = _spec.read_text(encoding="utf-8")
    # Les lignes de tableau de la forme : | `qf_1` | … | `mesure` | A | oui |
    _lignes = re.findall(
        r"^\|\s*`([a-z]{2}_\d+)`\s*\|[^|]*\|\s*`(\w+)`\s*\|\s*\**([AB][+-]?)\**\s*\|([^|\n]*)\|",
        _txt, flags=re.M)
    # La dernière colonne liste les types qui ROUVRENT la question (#89), en `code`, dans l'ordre.
    _spec_tab = {qid: (nat, tier, tuple(re.findall(r"`(\w+)`", rouv)))
                 for qid, nat, tier, rouv in _lignes}
    # Une ligne par question, dans les tableaux de §4 : le décompte se lit dans la SPEC et se confronte
    # au référentiel, jamais à une constante écrite ici. Le plancher « ≥ 13 » garde que les pilotes
    # n'ont pas disparu de la prose pendant qu'ils restaient dans le YAML.
    check("les tableaux de §4 sont lisibles, pilotes compris, et portent autant de questions que le "
          "référentiel",
          len(_spec_tab) >= 13 and len(_spec_tab) == len(_questions),
          f"→ spec {len(_spec_tab)} ligne(s), référentiel {len(_questions)} question(s)")
    _yaml_tab = {q.id: (q.nature_attendue, q.plancher_tier, tuple(q.rouverte_par))
                 for q in _questions}
    check("les identifiants de la spec et du référentiel sont les mêmes",
          set(_spec_tab) == set(_yaml_tab),
          f"→ spec seule : {sorted(set(_spec_tab) - set(_yaml_tab))}, "
          f"référentiel seul : {sorted(set(_yaml_tab) - set(_spec_tab))}")
    _ecarts = {k: (_spec_tab[k], _yaml_tab[k]) for k in set(_spec_tab) & set(_yaml_tab)
               if _spec_tab[k] != _yaml_tab[k]}
    check("nature, plancher et types qui rouvrent coïncident question par question",
          not _ecarts, f"→ (spec, référentiel) : {_ecarts}")

print(f"\n{'=' * 60}\n{ok} vérifications OK, {fail} échec(s)")
sys.exit(1 if fail else 0)
