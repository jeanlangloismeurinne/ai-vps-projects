"""Montre en texte le classeur (M7) établi depuis une carte et des comptes rangés en fichiers JSON (gratuit, sans base).
Usage : python tools/montrer_classeur.py carte.json comptes.json [specialite]
        python tools/montrer_classeur.py --range contenu.json   (le `contenu` d'une ligne de `chiffrage_classeurs`)"""
import json
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, ".")
from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402


def md(v):
    return "—" if v is None else f"{v / 1e6:,.1f}"


if sys.argv[1] == "--range":
    from app.modules.classeur import serialisation as S  # noqa: E402
    contenu = json.load(open(sys.argv[2]))
    k = S.depuis_dict(K.Classeur, contenu["classeur"])
    print(f"(rangé : carte rang {contenu['carte_vue']['rang']}, {contenu['corrections']} correction(s) rejouée(s), le {contenu['le']})")
else:
    carte_j, comptes_j = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
    carte = KS.depuis_dict(m6.Carte, carte_j.get("carte", carte_j), tolerant=True)
    comptes = CS.depuis_dict(comptes_j.get("comptes", comptes_j))
    k = K.etablir(carte, (), comptes, specialite=sys.argv[3] if len(sys.argv) > 3 else "")
print(f"# {k.emetteur} — état {k.etat} {k.raison}")
pub = k.colonnes_publiees()
print("colonnes publiées :", " | ".join(f"{c.id} [{c.genre}]" for c in pub))
print("projection :", ", ".join(f"{c.id}={c.fin[:4]} ({c.etage})" for c in k.colonnes if c.genre == K.PROJECTION))
var = K.referentiel()["variable_de_base"]
for x in k.lignes:
    if x.genre != K.REVENU:
        continue
    vals = []
    for c in pub:
        cs = k.case(x.cle, var, c.id)
        vals.append(f"{md(cs.central)}({cs.origine[:4]})" if cs else "")
    print(f"{'  ' * x.niveau}- {x.nom} [{x.statut}; méthode {x.methode.id}; membre {x.membre or '—'}] " + " | ".join(vals))
for r in k.raccords:
    print(f"raccord {r.colonne}: total {md(r.total)} connu {md(r.somme_connue)} reste {md(r.reste)} → {r.statut}")
for c in k.contraintes:
    print(f"contrainte {c.colonne}: sous {c.parent or 'total'} Σ {[p[1] or p[0] for p in c.parts]} = {md(c.montant)}")
for p in k.ponts:
    print(f"pont {p.colonne} ({p.axe}): " + ", ".join(f"{lib} {md(v)}" for _, lib, v in p.montants))
_EN_PART = ("part_du_chiffre_affaires", "taux_d_impot", "dilution_nette")


def _val(c):
    if c.variable in _EN_PART:
        return f"{c.central:.1%}"
    if c.variable == "mois_de_survie":
        return f"{c.central:.0f} mois"
    return md(c.central)


for x in k.lignes:
    if x.genre in (K.COUT, K.SOCIETE):
        vals = [f"{c.variable}@{c.colonne or '—'}:" + _val(c) for c in k.cases if c.ligne == x.cle and c.central is not None]
        vides = sorted({c.variable for c in k.cases if c.ligne == x.cle and c.central is None})
        print("coût" if x.genre == K.COUT else "société", x.nom, x.methode.id, vals, ("vides : " + ", ".join(vides)) if vides else "")
print(f"suivis : {len(k.suivis)} ; cases : {len(k.cases)} ; commande : {len(k.commande)} ; écartés : {len(k.ecartes)}")
for c in k.commande[:int(__import__('os').environ.get('COMMANDE', '12'))]:
    print(f"  M8 ← {c.ligne} {c.variable} poids {'—' if c.poids is None else f'{c.poids:.1%}'}{' au plus' if c.au_plus else ''}"
          f" débats {len(c.debats)} colonnes {len(c.colonnes)}{' — à trianguler' if c.trianguler else ''}")
for s in k.signaux:
    print("signal :", s)
