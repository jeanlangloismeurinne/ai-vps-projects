"""L'enquête de bout en bout sur une ligne : lire le dossier, noter, estimer, chercher ce qui manque, noter, estimer.

*Ce que ferait un vrai fonds* : l'analyste lit le dossier une fois et garde ses notes ; il pose son calcul ; il n'envoie la
documentation chercher que ce qui changerait le chiffre, et jamais deux fois la même question ; il s'arrête quand plus rien de
neuf n'arrive. Portage du prototype réglé et mesuré le 2026-12-23 (étiquette git `savepoint/m8-avant-tri`) : consignes dans `consignes_enquete.py`.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any, Callable, Mapping, Protocol, Sequence

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7
from app.modules.connaissance import contrat as M3
from app.modules.emetteurs import contrat as E
from app.modules.recueil import contrat as m2

from . import consignes_enquete as T
from . import change as CH
from . import contrat as C
from . import dehors as DH
from . import developpement as DV
from . import partage as PA
from . import rangement
from . import relecture as RL
from . import dossier as D
from . import enquete as Q
from .coeur import referentiel

Rangeur = Callable[[C.DocumentMontre, str, str, str], Any]


class PlafondAtteint(Exception):
    """La dépense autorisée pour ce passage est atteinte : on s'arrête sur ce qu'on a."""


@dataclass(frozen=True)
class Trouve:
    """Ce qu'une collecte a rapporté : les documents montrés, qui répond de chacun, ce qu'elle a coûté."""
    chemise: C.Chemise
    rangeur: Rangeur
    usd: float


class Moyens(Protocol):
    """Ce que l'enquête emprunte au dehors : le modèle, les documents, la collecte. Réel : `MoyensReels` ; joué dans les contrôles."""

    async def completer(self, *, consigne: str, message: str, temperature: float, max_jetons: int) -> tuple[Any, float]: ...

    async def cours(self, monnaie: str) -> CN.Cours | None: ...            # demandé seulement hors du dollar

    async def dossier(self) -> C.Chemise: ...

    async def au_dehors(self, demandes: Sequence[C.DemandeAuDehors]) -> Trouve: ...

    async def citer(self, x: Mapping[str, Any], *, unite: str, docs: Mapping[str, C.DocumentMontre], rangeur: Rangeur, periode: str) -> Any: ...

    async def lignes(self, doc: C.DocumentMontre) -> Sequence[str]: ...


@dataclass(frozen=True)
class Enquete:
    """Le résultat : l'estimation (module `calcul`), ce qui a été appris, cherché et dépensé ; `arret` dit pourquoi on s'est arrêté."""
    emetteur: str
    ligne: tuple[str, str]
    colonne: str
    question: CA.Question
    estimation: CA.Estimation | None
    trio: tuple[float, float, float] | None      # l'année entière : le publié (`deja`) plus le reste estimé
    deja: tuple[float, str] | None
    signaux: tuple[str, ...]
    faits_nouveaux: int
    recherches: tuple[str, ...]
    evitees: tuple[str, ...]
    refus: tuple[str, ...]
    contradictions: tuple[str, ...]
    arret: str
    modeles_usd: float
    web_usd: float
    vus: tuple[str, ...] = ()                    # les faits sous les yeux de l'analyste : la prochaine révision saura ce qui est neuf


def _contexte(lignes: Sequence[str], phrase: str, autour: int = 2) -> str:
    """Le passage du document autour de la phrase citée (elle peut courir sur plusieurs lignes)."""
    def plat(x: str) -> str:
        return " ".join(x.casefold().split())
    cible = plat(phrase)
    for n in range(1, 7):
        for i in range(len(lignes) - n + 1):
            if cible in plat(" ".join(lignes[i:i + n])):
                return "\n".join(lignes[max(0, i - autour):i + n + autour])[:4000]
    return phrase


_ECHELLE_DU_TABLEAU = re.compile(r"\b(?:in|en)\s+(thousands|millions|billions|milliers|millions|milliards)\b", re.I)
_ECHELLES = {"thousands": "millier", "milliers": "millier", "millions": "million", "billions": "milliard", "milliards": "milliard"}


def echelle_du_tableau(lignes: Sequence[str], phrase: str, portee: int) -> str:
    """L'échelle écrite en tête du tableau d'où vient la ligne citée : la plus proche au-dessus, à `portee` lignes au plus. Vide si aucune."""
    def plat(x: str) -> str:
        return " ".join(x.casefold().split())
    cible = plat(phrase)
    i = next((n for n, x in enumerate(lignes) if cible and cible in plat(x)), None)
    if i is None:
        return ""
    for x in reversed(lignes[max(0, i - portee):i + 1]):
        m = _ECHELLE_DU_TABLEAU.findall(x)
        if m:
            return _ECHELLES[m[-1].lower()]
    return ""


def chiffre_indecidable(lignes: Sequence[str], phrase: str, ecrit: str, autour: int = 6) -> bool:
    """Un chiffre seul sur sa ligne, avec d'autres chiffres seuls autour : un graphique dont le PDF a mêlé les étiquettes. Son libellé ne se
    décide pas (constaté deux fois : NVDA, le chiffre d'ACIE sous « Hyperscale » ; RVMD, 41 000 malades traités dits « nouveaux malades »)."""
    def plat(x: str) -> str:
        return " ".join(x.casefold().split())

    def seul(x: str) -> bool:
        return bool(re.search(r"\d", x)) and len(re.findall(r"[^\W\d_]", re.sub(r"\b(?:bn?|m|k|md|billion|million|thousand)\b|(?<=\d)[bmk]\b", "", x, flags=re.I))) < 3
    cible, e = plat(phrase), ecrit.strip()
    for n in range(1, 7):
        for i in range(len(lignes) - n + 1):
            if cible and cible in plat(" ".join(lignes[i:i + n])):
                j = next((z for z in range(i, i + n) if e and e in lignes[z]), None)
                if j is None or not seul(lignes[j]):
                    return False
                return any(seul(lignes[z]) for z in range(max(0, j - autour), min(len(lignes), j + autour + 1)) if z != j)
    return False


STRUCTURE = ("profil", "etape")            # les filtres d'une population qui ne changent pas d'une année à l'autre


class _Passage:
    def __init__(self, k: m7.Classeur, emetteur: str, ligne: tuple[str, str], colonne: str, raison_sociale: str, moyens: Moyens, carnet: CN.Depot, le: str,
                 plafond: float, suppose_approuve: bool = False) -> None:
        self.k, self.emetteur, self.ligne, self.moyens, self.carnet, self.le, self.plafond = k, emetteur, tuple(ligne), moyens, carnet, le, plafond
        self.colonne, self.raison, self.suppose_approuve = colonne, raison_sociale, suppose_approuve
        self.fin = next((c.fin for c in k.colonnes if c.id == colonne), "") or f"{int(colonne)}-12-31"
        self.question = Q.question(k, self.ligne, self.fin, raison_sociale=raison_sociale, le=le, suppose_approuve=suppose_approuve)
        self.deja = Q.acquis(k, self.ligne, self.fin)
        if self.deja:
            self.question = Q.reste(self.question, self.deja)
        self.r = referentiel()["enquete"]
        self.modeles = self.web = 0.0
        self.refus: list[str] = []
        self.index = {f"L{n}": tuple(x.cle) for n, x in enumerate((x for x in k.lignes if x.genre == "revenu"), 1)}
        self.noms = "; ".join(f"{i} = {D._nom(k, c)}" for i, c in self.index.items())
        self.neufs = 0

    # ── le modèle, sous plafond
    async def appel(self, consigne: str, message: str, temperature: float = 0.0, max_jetons: int = 0) -> Any:
        if self.modeles + self.web >= self.plafond:
            raise PlafondAtteint
        objet, usd = await self.moyens.completer(consigne=consigne, message=message, temperature=temperature, max_jetons=max_jetons or int(self.r["max_jetons"]))
        self.modeles += usd
        return objet

    # ── la monnaie des comptes
    @property
    def monnaie(self) -> str:
        return self.k.monnaie or "USD"

    def consigne_du_carnet(self) -> str:
        """La consigne de relevé. Hors du dollar : les unités s'écrivent dans la monnaie des comptes, et chaque montant dit la sienne."""
        unites = ", ".join(CN.referentiel()["unites"])
        if self.monnaie == "USD":
            return T.C_CARNET.replace("{max}", str(self.r["faits_par_lecture"])).replace("{unites}", unites).replace("{lignes}", self.noms)
        s = CN.signe(self.monnaie)
        return (T.C_CARNET.replace('"unite": "$"', f'"unite": "{s}", "monnaie": "{self.monnaie}"').replace("{max}", str(self.r["faits_par_lecture"]))
                .replace("{unites}", unites.replace("$", s)).replace("{lignes}", self.noms)
                + T.C_MONNAIE.replace("{mot}", CN.mot(self.monnaie)).replace("{signe}", s).replace("{code}", self.monnaie))

    async def cours(self) -> CN.Cours | None:
        """Les cours de change du passage, demandés une fois à la collecte ; aucun pour une société qui compte en dollars."""
        if self.monnaie == "USD":
            return None
        if not hasattr(self, "_cours"):
            self._cours = await self.moyens.cours(self.monnaie)
        return self._cours

    # ── le carnet
    async def lu(self) -> CN.CarnetLu:
        c = await CN.lire(self.carnet, self.emetteur, le=self.le, ligne=self.ligne)
        if not self.suppose_approuve:
            return c
        # Un produit pas encore vendu n'a pas de prix : on part de celui que la société pratique sur ses lignes vendues, avec sa remise.
        durables = [x for x in c.perimes if x.fait.portee == CN.MONDE and x.fait.genre_d_unite == "part"]
        c = replace(c, faits=(*c.faits, *durables))
        siens = {x.fait.cle for x in c.faits}
        voisins = [x for x in (await CN.lire(self.carnet, self.emetteur, le=self.le)).faits if x.fait.cle not in siens and any(Q.vendue(self.k, li) for li in x.fait.lignes) and Q.dit_un_prix(x.fait)]
        return replace(c, faits=(*c.faits, *voisins))

    async def faits(self) -> tuple[CA.Grandeur, ...]:
        return Q.grandeurs(self.k, await self.lu(), await CN.base_de(self.carnet, self.emetteur, self.ligne), self.ligne, le=self.le)

    def _libelle_recopie(self, fait: CN.Fait, connus: Sequence[CN.FaitLu]) -> str:
        """Un libellé du carnet recopié mot pour mot sur un AUTRE chiffre de la même période : le relevé ne dit pas ce que sa phrase
        mesure (constaté le 2026-12-23 : 67 530 cancers du pancréas notés « nouveaux patients métastatiques »)."""
        def dit(x: str) -> str:
            return " ".join(x.casefold().split())
        for x in connus:
            y = x.fait
            if dit(y.quoi) != dit(fait.quoi) or (y.debut, y.fin, y.dimension) != (fait.debut, fait.fin, fait.dimension):
                continue
            # Le même titre, un autre périmètre : deux mesures peuvent différer un peu ; du simple au quart près, c'est un titre emprunté
            # (constaté le 2026-12-24 : 37 à 40 % de mutations G12C notés « couverts par les inhibiteurs G12C, G12D et G12V »).
            ecart = 0.02 if dit(y.perimetre) == dit(fait.perimetre) else 0.25
            if abs(y.central - fait.central) > ecart * max(abs(y.central), abs(fait.central)):
                return (f"libellé recopié d'un fait du carnet qui vaut {y.publie}, pour un autre chiffre ({fait.publie}) : dites ce que CETTE phrase mesure, "
                        "avec son propre périmètre")
        return ""

    @staticmethod
    def _unite(u: str, echelle: str) -> str:
        """L'unité telle que la liste l'écrit : un accent, un pluriel ou « pourcent » mis à sa place ne sont pas des erreurs de lecture."""
        def nu(x: str) -> str:
            return "".join(c for c in unicodedata.normalize("NFD", x.casefold().replace(" ", "")) if not unicodedata.combining(c)).replace("unites", "unite")
        connues = CN.referentiel()["unites"]
        if u in connues:
            return u
        if nu(u) in ("pourcent", "%", "pourcentage") and echelle in ("pourcent", "%"):
            return "part"
        return next((x for x in connues if nu(x) == nu(u)), u)

    async def noter(self, objet: Any, docs: Mapping[str, C.DocumentMontre], rangeur: Rangeur, au_dehors: bool = False) -> tuple[int, list[str]]:
        """Les faits proposés, cités par M3, établis par le carnet, rangés ; rend (nombre de nouveaux, refus)."""
        refus, neufs = [], 0
        candidats: list[tuple[str, CN.Fait]] = []
        connus = (await CN.lire(self.carnet, self.emetteur, le=self.le)).faits
        faits = objet.get("faits") if isinstance(objet, Mapping) else None
        for f in faits if isinstance(faits, list) else ():
            if not isinstance(f, Mapping):
                continue
            quoi = f"{f.get('quoi')} ({f.get('perimetre')})"
            f = {**f, "unite": self._unite(str(f.get("unite") or "").replace(CN.signe(self.monnaie), "$"), str(f.get("echelle") or ""))}
            ech = "unite" if str(f.get("echelle")) in ("unité", "unités") else str(f.get("echelle") or "")
            e0 = str(f.get("ecrit") or f.get("ecrit_bas") or "")
            if str(f.get("unite") or "").startswith("$") and str(f.get("document")) in docs and D.sans_mot_d_echelle(str(f.get("phrase") or "")):
                tete = echelle_du_tableau(list(await self.moyens.lignes(docs[str(f.get("document"))])), str(f.get("phrase") or ""), int(self.r["lignes_jusqu_a_l_echelle"]))
                if tete and tete != ech:
                    refus.append(f"{quoi} : le tableau est écrit en « {tete} » (dit au-dessus de la ligne citée), pas en « {ech} »")
                    continue
            if str(f.get("document")) in docs:
                sources = list(await self.moyens.lignes(docs[str(f.get("document"))]))
                if chiffre_indecidable(sources, str(f.get("phrase") or ""), e0):
                    refus.append(f"{quoi} : « {e0} » est seul sur sa ligne, parmi d'autres chiffres seuls (un graphique) : son étiquette ne se décide pas ici ; citez une phrase qui le dit, "
                                 "ou abandonnez-le")
                    continue
                # « 55,000 patients » est écrit en entier : ce n'est pas « 55 000 milliers ».
                if ech == "millier" and str(f.get("unite") or "").startswith("unités") and len(re.sub(r"\D", "", e0)) > 3 and D.sans_mot_d_echelle(str(f.get("phrase") or "")) \
                        and echelle_du_tableau(sources, str(f.get("phrase") or ""), int(self.r["lignes_jusqu_a_l_echelle"])) != "millier":
                    ech = "unite"
            qui = rangeur
            if au_dehors and str(f.get("document")) in docs:
                # Une transcription nomme celui qui parle au-dessus de sa phrase : son nom se cherche dans le passage, pas dans la seule phrase.
                autour = _contexte(list(await self.moyens.lignes(docs[str(f.get("document"))])), str(f.get("phrase") or ""), int(self.r["lignes_autour_du_nom"]))

                def qui(d: C.DocumentMontre, phrase: str, cab: str, jour: str, autour: str = autour) -> Any:
                    return rangeur(d, f"{autour}\n{phrase}", cab, jour)
            c = await self.moyens.citer({"document": f.get("document"), "phrase": f.get("phrase"), "ecrit": e0.lstrip("-−+"), "echelle": ech,
                                         "cabinet": str(f.get("publieur") or "")}, unite="(0-1)" if ech == "pourcent" else "", docs=docs, rangeur=qui,
                                        periode=str(f.get("periode") or ""))
            if isinstance(c, str):
                refus.append(f"{quoi} : {c}")
                continue
            doc, piece = docs[str(f.get("document"))], c[1]
            try:
                fait = CN.etablir({**f, "echelle": ech, "prevoit_ses_ventes": f.get("prevision_de_ventes_de_la_societe"),
                                   "lignes": [list(self.index[x]) for x in f.get("lignes") or () if x in self.index]},
                                  emetteur=self.emetteur, lignes_connues=tuple(self.index.values()), le=self.le, monnaie=self.monnaie, cours=await self.cours(),
                                  preuve=CN.Preuve(document=doc.empreinte, adresse=doc.adresse, publie_le=doc.publie_le, rang=piece.rang, publieur=piece.cabinet,
                                                   phrase=piece.extrait, passage=_contexte(list(await self.moyens.lignes(doc)), piece.extrait)))
            except CN.FaitRefuse as exc:
                refus.append(f"{quoi} : {exc}")
                continue
            copie = self._libelle_recopie(fait, connus)
            if copie:
                refus.append(f"{quoi} : {copie}")
                continue
            candidats.append((quoi, fait))
        # La seconde lecture : un autre regard, qui ne voit que la phrase, sur l'étiquette de chaque fait neuf.
        deja = {n["cle"] for n in await self.carnet.notes(self.emetteur) if n["genre"] == CN.FAIT} if candidats else set()
        a_relire = list({f.cle: f for _, f in candidats if f.cle not in deja}.values())
        avis = await RL.relire(self.appel, a_relire) if a_relire else {}
        for quoi, fait in candidats:
            verdict, dit = avis.get(fait.cle, (RL.CONFORME, ""))
            if verdict != RL.CONFORME:
                refus.append(f"{quoi} : {RL.VERDICTS[verdict]} ; à la relecture, la phrase dit : « {dit} » ; renommez le fait pour ce que ce nombre mesure, ou abandonnez-le")
                continue
            neufs += await CN.noter(self.carnet, fait) is not None
        self.neufs += neufs
        return neufs, refus

    async def relever(self, message: str, chemise: C.Chemise, rangeur: Rangeur, au_dehors: bool = False) -> int:
        """Lire, vérifier, renvoyer UNE fois les faits refusés avec leur motif."""
        docs = {x.id: x for x in chemise.documents}
        n1, refus = await self.noter(await self.appel(T.ANALYSTE, message), docs, rangeur, au_dehors)
        if not refus:
            return n1
        o = await self.appel(T.ANALYSTE, message + "\n\nCES FAITS ONT ÉTÉ REFUSÉS PAR LA VÉRIFICATION :\n- " + "\n- ".join(refus)
                             + "\n\nRendez SEULEMENT ces faits, corrigés : la phrase (ou la ligne de tableau) recopiée telle quelle, qui contient "
                               "le chiffre exactement comme il y est écrit. Abandonnez ceux que vous ne pouvez pas citer.")
        n2, reste = await self.noter(o, docs, rangeur, au_dehors)
        self.refus += reste
        return n1 + n2

    def message(self, texte: str, faits: Sequence[CA.Grandeur]) -> str:
        return (f"SOCIÉTÉ : {self.raison}\n\n{texte}\n\n" + self.consigne_du_carnet()
                + f"\n\nLE CALCUL AURA BESOIN, selon le chemin que les faits permettront, de :\n{CA.cases_a_remplir()}\nTraduisez ces besoins dans les termes "
                  "du métier de cette société avant de chercher (un « client » peut être un patient, un abonné, un opérateur ; « combien de temps "
                  f"il paie » : une durée de traitement, d'abonnement, d'usage).\n\nQUESTION\n{self.question.texte}"
                + ("\n\nDÉJÀ AU CARNET (ne les relevez pas de nouveau ; cherchez ce qui manque)\n" + "\n".join(f"- {x.quoi[:170]}" for x in faits) if faits else ""))

    # ── 1. le dossier
    async def lire_le_dossier(self) -> C.Chemise | None:
        """Une première lecture, puis une seconde pour ce qui a échappé ; ensuite le même dossier ne se relit plus."""
        ch = await self.moyens.dossier()
        if not ch.documents:
            return None
        signature = hashlib.sha256("|".join(sorted(x.empreinte for x in ch.documents)).encode()).hexdigest()[:12]
        cherchait = f"dossier {signature} {'lignes en développement' if self.suppose_approuve else self.ligne}"      # une lecture sert à toutes les lignes en développement
        faites = [n for n in await self.carnet.notes(self.emetteur) if n["genre"] == CN.RECHERCHE and n["contenu"]["cherchait"] == cherchait]
        if len(faites) < 2:
            neufs = await self.relever(self.message(ch.texte, await self.faits()), ch, D.rangeur_du_dossier())
            await CN.noter_recherche(self.carnet, self.emetteur, mots=f"dossier {signature} {'developpement' if self.suppose_approuve else ' '.join(self.ligne)} lecture {'deux' if faites else 'un'}",
                                     cherchait=cherchait, documents=len(ch.documents), faits=neufs, le=self.le)
        return ch

    # ── 2. la base
    async def etablir_la_base(self, ch: C.Chemise | None) -> None:
        """Le point de départ d'une ligne que les comptes ne publient pas, encadré par des ventes publiées ; une fois."""
        if ch is None or self.suppose_approuve or not Q.sans_ventes_publiees(self.k, self.ligne) or await CN.base_de(self.carnet, self.emetteur, self.ligne) is not None:
            return
        lg = self.k.ligne(self.ligne)
        await self.relever(self.message(ch.texte, ()) + "\n\nNE RELEVEZ QUE les ventes publiées du dernier TRIMESTRE complet (avec ses dates) qui "
                           f"contiennent, composent ou bornent la ligne « {lg.nom} » : le segment, ses sous-catégories, et la ventilation des ventes de "
                           "TOUTE la société par nature telle qu'au compte de résultat (produits, services), qui borne ce que la ligne n'est pas. Dix au plus.",
                           ch, D.rangeur_du_dossier())
        tout = await CN.lire(self.carnet, self.emetteur, le=self.le)

        def jours(f: CN.Fait) -> int:
            return (date.fromisoformat(f.fin) - date.fromisoformat(f.debut)).days + 1
        ventes = [x.fait for x in tout.faits if x.fait.dimension == Q.FLUX and x.fait.statut == CN.REALISE and x.fait.debut and x.fait.fin and x.fait.portee == CN.SOCIETE]
        siens = [f for f in ventes if self.ligne in f.lignes and jours(f) >= 80]      # un trimestre au moins : ni un lancement, ni un rachat
        if not siens:
            return
        fin = max(f.fin for f in siens)
        debut = max(f.debut for f in siens if f.fin == fin)
        vus: dict[str, CN.Fait] = {}
        for f in ventes:
            if (f.debut, f.fin) == (debut, fin) and not any(abs(z.central - f.central) <= 1e-3 * f.central for z in vus.values()):
                vus[f"V{len(vus) + 1}"] = f
        msg = (f"LIGNE\n{lg.nom}\n\nAUTRES LIGNES DE LA SOCIÉTÉ\n{self.noms}\n\nVENTES PUBLIÉES DU {debut} AU {fin}\n"
               + "\n".join(f"{i} = {f.publie} — {f.quoi} — {f.perimetre} — « {f.preuve.phrase[:160]} »" for i, f in vus.items()))
        voix: dict[Any, list[CN.Base]] = {}
        for o in await asyncio.gather(*(self.appel(T.C_BASE, msg, 0.3, 6000) for _ in range(5))):
            try:
                ote = [(vus[x["id"]].cle, bool(x.get("tout"))) for x in o.get("retranche") or ()]
                b = CN.etablir_base(tout, ligne=self.ligne, contient=[vus[i].cle for i in o.get("contient") or ()], retranche=ote, motif=str(o.get("motif") or ""),
                                    auteur="systeme", le=self.le)
                voix.setdefault((frozenset(b.contient), frozenset(b.retranche)), []).append(b)
            except (CN.FaitRefuse, AttributeError, KeyError, TypeError) as exc:
                self.refus.append(f"base de la ligne : {exc}")
        mieux = max(voix.values(), key=len, default=[])
        if len(mieux) >= 3:
            await CN.noter_base(self.carnet, mieux[0])
        else:
            self.refus.append("base de la ligne : aucune majorité, à trancher par vous")

    # ── 3. l'estimation
    async def estimer(self, choix: Sequence[Mapping[str, Any]] = (), precedent: Mapping[str, Any] | None = None, avant: Sequence[tuple[float, float, float]] = (),
                      derniere: CA.Derniere | None = None) -> CA.Estimation:
        lu = await self.lu()

        async def appel(consigne: str, message: str, temperature: float) -> Any:
            return await self.appel(consigne, message, temperature)
        return await CA.estimer(appel, self.question, await self.faits(), CN.referentiel()["unites"], 
                                 bornes=Q.bornes_du_reste(Q.bornes(self.k, lu, self.ligne, self.colonne, self.fin, au_pic=self.suppose_approuve), self.question, self.deja), choix=choix, precedent=precedent, avant=avant, derniere=derniere)

    # ── 4. ce qui manque
    async def chercher(self, manques: Sequence[CA.Manque], faites: list[str], evitees: list[str]) -> int:
        """Les manques traduits en mots du métier, cherchés au dehors, lus et notés. Rend le nombre de faits neufs."""
        a_faire = []
        for m in manques:
            avant = await CN.deja_cherche(self.carnet, self.emetteur, le=self.le, besoin=m.besoin, ligne=self.ligne) if m.besoin else None
            if avant:
                evitees.append(f"{m.quoi[:120]} : déjà cherché le {avant['le']} « {avant['mots']} » ({avant['faits']} faits)")
            else:
                a_faire.append(m)
        a_faire = a_faire[:int(self.r["manques_par_tour"])]
        if not a_faire:
            return 0
        faits = await self.faits()
        o = await self.appel(T.C_MOTS, f"QUESTION DU MODÈLE\n{self.question.texte}\n\nCE QU'ON SAIT\n{CA.texte(faits[:20], self.question.monnaie)}\n\nMANQUES\n"
                             + json.dumps([{"id": f"M{n}", "manque": m.quoi} for n, m in enumerate(a_faire, 1)], ensure_ascii=False))
        rs = {x.get("id"): x for x in (o.get("recherches") or () if isinstance(o, Mapping) else ()) if isinstance(x, Mapping)}
        demandes, quoi, notes = [], [], []
        for n, m in enumerate(a_faire, 1):
            x = rs.get(f"M{n}") or {}
            mots = " ".join(str(x.get("mots") or "").split())
            if DH.motif_sujet(mots, None):
                self.refus.append(f"recherche écartée « {mots} » : {DH.motif_sujet(mots, None)}")
                continue
            avant = await CN.deja_cherche(self.carnet, self.emetteur, mots, le=self.le)
            if avant:
                evitees.append(f"{m.quoi[:120]} : mêmes mots déjà cherchés le {avant['le']}")
                continue
            # La fréquence d'une mutation, la part d'un stade : une mesure de structure, publiée une fois et valable des années (constaté : aucun document en dix-huit mois).
            structure = m.besoin.rpartition(".")[2] in STRUCTURE
            demandes.append(C.DemandeAuDehors(genre="chiffres_de_marche", sujet=mots, depuis=DH.depuis(self.le, 120 if structure else 18)))
            quoi.append(str(x.get("traduction") or m.quoi))
            notes.append((m, mots))
        if not demandes:
            return 0
        if self.modeles + self.web >= self.plafond:
            raise PlafondAtteint
        t = await self.moyens.au_dehors(demandes)
        self.web += t.usd
        faites += [mots for _, mots in notes]
        neufs = 0
        if t.chemise.documents:                # si le plafond coupe ici, la recherche n'est pas notée faite : ses documents n'ont pas été lus
            neufs = await self.relever(self.message(t.chemise.texte, faits) + "\n\nNE RELEVEZ QUE les faits qui répondent à ceci, dix au plus : " + " ; ".join(quoi),
                                       t.chemise, t.rangeur, au_dehors=True)
        for m, mots in notes:
            await CN.noter_recherche(self.carnet, self.emetteur, mots=mots, cherchait=m.quoi, documents=len(t.chemise.documents), faits=neufs, le=self.le,
                                     besoin=m.besoin, ligne=self.ligne if m.besoin else None)
        return neufs


async def enqueter(k: m7.Classeur, *, emetteur: str, ligne: tuple[str, str], colonne: str, raison_sociale: str, moyens: Moyens, carnet: CN.Depot, le: str,
                   plafond_usd: float | None = None, au_dehors: bool = True, choix: Sequence[Mapping[str, Any]] = (), precedent: Mapping[str, Any] | None = None,
                   suppose_approuve: bool = False, avant: Sequence[tuple[float, float, float]] = (), derniere: CA.Derniere | None = None) -> Enquete:
    r = referentiel()["enquete"]
    p = _Passage(k, emetteur, ligne, colonne, raison_sociale, moyens, carnet, le, float(r["plafond_usd"]) if plafond_usd is None else plafond_usd, suppose_approuve)
    e: CA.Estimation | None = None
    faites: list[str] = []
    evitees: list[str] = []
    arret = "nombre de tours atteint"
    try:
        ch = await p.lire_le_dossier()
        await p.etablir_la_base(ch)
        e = await p.estimer(choix, precedent, avant, derniere)
        for _ in range(int(r["tours_de_recherche"])):
            if not au_dehors or not e.a_chercher:
                arret = "rien à chercher" if au_dehors else "recherche au dehors coupée"
                break
            if not await p.chercher(e.a_chercher, faites, evitees):
                arret = "rien de neuf"
                break
            e = await p.estimer(precedent=precedent, avant=avant, derniere=derniere)      # des faits neufs : les cases se remplissent de nouveau
    except PlafondAtteint:
        arret = f"plafond de {p.plafond:.2f} $ atteint"
    lu = await p.lu()
    signaux = list(e.signaux) if e else ["aucune estimation : arrêt avant le calcul"]
    if e:
        signaux += [f"« {c.nom} » s'appuie sur un fait contredit : {g.quoi[:160]}" for c in e.retenus for g in c.termes if "[CONTREDIT" in g.quoi]
    return Enquete(emetteur=emetteur, ligne=p.ligne, colonne=colonne, question=p.question, estimation=e,
                   trio=Q.total(e.trio, p.question, p.deja) if e and e.trio else None, deja=p.deja, signaux=tuple(signaux), faits_nouveaux=p.neufs,
                   recherches=tuple(faites), evitees=tuple(evitees), refus=tuple(p.refus), contradictions=tuple(z.motif for z in lu.contradictions), arret=arret,
                   modeles_usd=round(p.modeles, 6), web_usd=round(p.web, 6),
                   vus=tuple(z for g in await p.faits() for z in (g.cles or (g.quoi,))))


@dataclass(frozen=True)
class Trajectoire:
    """Le chiffre d'affaires d'une ligne, année détaillée par année détaillée ; `signaux` : ce qui se lit d'une année sur l'autre."""
    annees: tuple[Enquete, ...]
    signaux: tuple[str, ...]

    @property
    def usd(self) -> float:
        return round(sum(e.modeles_usd + e.web_usd for e in self.annees), 6)


async def trajectoire(k: m7.Classeur, *, emetteur: str, ligne: tuple[str, str], colonnes: Sequence[str], plafond_usd: float, derniere: Mapping[str, Any] | None = None, **kw: Any) -> Trajectoire:
    """Chaque année par la même enquête, sur le même carnet : ce qu'une année a fait chercher sert aux suivantes. Le plafond est commun.
    `derniere` : la dernière estimation rangée de la ligne (son contenu) ; on la révise, on ne repart pas de zéro."""
    par: dict[str, Enquete] = {}
    # Le modèle de la ligne se monte sur la première année entière à venir ; les autres le déroulent, chacune depuis celle d'avant.
    entamees = [c for c in colonnes if Q.acquis(k, tuple(ligne), next((x.fin for x in k.colonnes if x.id == c), "") or f"{int(c) if c.isdigit() else 1}-12-31")]
    ordre = [c for c in colonnes if c not in entamees] + entamees
    modele: Sequence[Mapping[str, Any]] = tuple((derniere or {}).get("modele") or ())
    fins = {c.fin: c.id for c in k.colonnes if c.genre == m7.PROJECTION}         # par sa clôture : l'an prochain, l'année 1 en sera une autre
    anciens = {fins[a["fin"]]: rangement.derniere_de(a["calculs"], (derniere or {}).get("vus", ())) for a in (derniere or {}).get("annees", ()) if a["fin"] in fins}
    avant: Mapping[str, Any] | None = None
    for col in ordre:
        reste = plafond_usd - sum(e.modeles_usd + e.web_usd for e in par.values())
        if reste <= 0:
            break
        faites = [par[c].trio for c in colonnes if c in par and c not in entamees]
        par[col] = e = await enqueter(k, emetteur=emetteur, ligne=ligne, colonne=col, plafond_usd=reste, choix=modele, precedent=None if col in entamees else avant,
                                      avant=() if col in entamees or None in faites else tuple(faites), derniere=anciens.get(col), **kw)
        if e.estimation is not None and e.estimation.juges:
            modele = e.estimation.choix or modele
            avant = {**(avant or {}), **e.estimation.juges}
    annees = [par[c] for c in colonnes if c in par]
    signaux = [f"{c} : non estimée, plafond de {plafond_usd:.2f} $ atteint" for c in colonnes if c not in par]
    signaux += [f"{e.colonne} : aucune estimation" for e in annees if e.trio is None]
    f = float(referentiel()["enquete"]["facteur_d_une_annee_a_l_autre"])
    for a, b in zip(annees, annees[1:]):
        if a.trio and b.trio:
            x = b.trio[1] / a.trio[1]
            if x < 1 or x > f:
                signaux.append(f"{a.colonne} → {b.colonne} : {'baisse' if x < 1 else 'multiplié'} ({'×' if x >= 1 else ''}{x:.2f}) : à regarder")
    return Trajectoire(tuple(annees), tuple(signaux))


class MoyensReels:
    """Le modèle par M2, le dossier et les citations par M3, la collecte par M2, le rang des sources par M1. La connexion est celle de
    l'appelant : c'est lui qui valide ou annule la transaction."""

    def __init__(self, *, emetteur: str, connaissance: Any, recueil: Any, emetteurs: Any, modele: Any, outils: Any, evaluateur: Any, le: str) -> None:
        self.emetteur, self.m3, self.m2, self.m1, self.modele, self.outils, self.evaluateur, self.le = (
            emetteur, connaissance, recueil, emetteurs, modele, outils, evaluateur, le)
        self._r = referentiel()

    async def completer(self, *, consigne: str, message: str, temperature: float, max_jetons: int) -> tuple[Any, float]:
        try:
            o, d = await self.modele.completer(modele=self._r["enquete"]["modele"], consigne=consigne, message=message, temperature=temperature, max_jetons=max_jetons)
        except Exception as exc:  # noqa: BLE001 — un appel en échec est payé et rend « rien » ; toute autre erreur remonte
            if getattr(exc, "depense", None) is None:
                raise
            return None, exc.depense.total_usd
        return o, d.total_usd

    async def cours(self, monnaie: str) -> CN.Cours | None:
        """Les cours de la banque centrale, tels que la collecte les a rangés ; collectés de nouveau quand ils ont vieilli d'un mois."""
        return await CH.cours(self.m2, self.m1, self.outils, emetteur=self.emetteur, monnaie=monnaie, le=self.le)

    async def dossier(self) -> C.Chemise:
        return await C.chemise(self.m3, emetteur=self.emetteur, fiche_emetteur=await E.lire_fiche(self.m1, self.emetteur))

    async def au_dehors(self, demandes: Sequence[C.DemandeAuDehors]) -> Trouve:
        usd = 0.0
        for d in demandes:
            rep = await m2.collecter(d.demande(self.emetteur), depot=self.m2, emetteurs_depot=self.m1, outils=self.outils, le=self.le)
            usd += rep.depense.total_usd

        async def evaluer(source: str, adresses: list[str]) -> Any:
            nonlocal usd
            avis, dep = await self.evaluateur(source, adresses)
            usd += dep.total_usd
            return avis, dep
        await m2.evaluer_les_sources_rencontrees(depot=self.m2, emetteurs_depot=self.m1, evaluateur=evaluer, le=self.le, emetteur=self.emetteur)
        fiche = await E.lire_fiche(self.m1, self.emetteur)
        await M3.lire_documents(self.m3, recueil_depot=self.m2, emetteur=self.emetteur, le=self.le)
        ch, _ = await DH.chemise(self.m3, demandes, await m2.lire_recueil(self.m2, self.emetteur), emetteur=self.emetteur, fiche_emetteur=fiche)
        return Trouve(ch, DH.rangeur(fiche), usd)

    async def citer(self, x: Mapping[str, Any], *, unite: str, docs: Mapping[str, C.DocumentMontre], rangeur: Rangeur, periode: str) -> Any:
        return await D._citation(self.m3, x, unite=unite, docs=docs, r=self._r, emetteur=self.emetteur, auteur="enquete", le=self.le, periode=periode, rang="",
                                 cabinet=str(x.get("cabinet") or ""), date_du_cabinet="", rangeur=rangeur)

    async def lignes(self, doc: C.DocumentMontre) -> Sequence[str]:
        return await M3.lire_lignes(self.m3, doc.empreinte, doc.lecteur)


# ── Les coûts et la société ─────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Societe:
    """Les hypothèses de société jugées ensemble, ce qu'on avait sous les yeux, et ce que cela a coûté."""
    jugees: tuple[Any, ...]
    manques: tuple[str, ...]
    refus: tuple[str, ...]
    ventes: str
    faits: str
    usd: float
    cles: tuple[str, ...] = ()                   # les faits du carnet montrés
    estimations: tuple[int, ...] = ()            # les estimations de ventes montrées
    ventes_prevues: Mapping[str, float] = field(default_factory=dict)


class _PassageSociete(_Passage):
    """La même lecture et le même carnet, pour les lignes de coût et de société."""

    def __init__(self, k: m7.Classeur, emetteur: str, raison_sociale: str, moyens: Moyens, carnet: CN.Depot, le: str, plafond: float) -> None:
        self.k, self.emetteur, self.ligne, self.moyens, self.carnet, self.le, self.plafond = k, emetteur, ("#couts", ""), moyens, carnet, le, plafond
        self.raison, self.r, self.modeles, self.web, self.refus, self.neufs = raison_sociale, referentiel()["enquete"], 0.0, 0.0, [], 0
        self.index = {f"L{n}": tuple(x.cle) for n, x in enumerate((x for x in k.lignes if x.cle[0] in ("#couts", "#societe") and x.cle[1] != "reperes"), 1)}
        self.noms = "; ".join(f"{i} = {D._nom(k, c)}" for i, c in self.index.items())

    aussi: frozenset[str] = frozenset()          # des faits rangés sous une autre ligne, que M9 rattache à ces cases

    async def connus(self) -> list[CN.Fait]:
        siennes = set(self.index.values())
        return [x.fait for x in (await CN.lire(self.carnet, self.emetteur, le=self.le)).faits if siennes & set(x.fait.lignes) or x.fait.cle in self.aussi]

    async def lire_les_couts(self) -> None:
        ch = await self.moyens.dossier()
        if not ch.documents:
            return
        signature = hashlib.sha256("|".join(sorted(x.empreinte for x in ch.documents)).encode()).hexdigest()[:12]
        cherchait = f"dossier {signature} coûts et société"
        if any(n["genre"] == CN.RECHERCHE and n["contenu"]["cherchait"] == cherchait for n in await self.carnet.notes(self.emetteur)):
            return
        connus = await self.connus()
        consigne = self.consigne_du_carnet()
        neufs = await self.relever(
            f"SOCIÉTÉ : {self.raison}\n\n{ch.texte}\n\n{consigne}\n\nQUESTION\nQue coûteront l'activité et la société cet exercice, l'an prochain et à long terme ?"
            "\n\nNE RELEVEZ QUE ce qui éclaire les coûts et la société : (a) ce que la direction PRÉVOIT (marge brute, dépenses d'exploitation, taux d'impôt, investissements, "
            "rémunération en actions, rachats ou émissions d'actions) ; (b) le RÉALISÉ de l'exercice en cours, ligne par ligne, avec ses dates : les ventes et chaque coût du dernier "
            "trimestre et du cumul de l'exercice. Chaque fait nomme sa ligne ; un montant qui réunit plusieurs coûts nomme chacune."
            + ("\n\nDÉJÀ AU CARNET (ne les relevez pas de nouveau)\n" + "\n".join(f"- {f.quoi[:170]}" for f in connus) if connus else ""), ch, D.rangeur_du_dossier())
        await CN.noter_recherche(self.carnet, self.emetteur, mots=f"dossier {signature} coûts société", cherchait=cherchait, documents=len(ch.documents), faits=neufs, le=self.le)


def _dire(f: CN.Fait) -> str:
    return f"- {f.quoi} — {f.perimetre} — {f.periode or (f.debut + ' au ' + f.fin if f.fin else 'sans période')}{' (PRÉVU)' if f.statut == CN.PREVU else ''} : {f.publie} — « {' '.join(f.preuve.phrase.split())[:200]} »"


async def juger_la_societe(k: m7.Classeur, *, emetteur: str, raison_sociale: str, moyens: Moyens, carnet: CN.Depot, le: str, estimations: Sequence[Any] = (),
                           plafond_usd: float | None = None, lire_le_dossier: bool = True, derniere: Mapping[str, Any] | None = None, aussi: Mapping[str, Sequence[tuple[str, str]]] | None = None) -> Societe:
    """`aussi` : fait du carnet → les lignes de coût ou de société qui ne l'avaient jamais vu (M9) ; elles se rejugent avec lui."""
    from . import societe as SO
    p = _PassageSociete(k, emetteur, raison_sociale, moyens, carnet, le, float(referentiel()["enquete"]["plafond_usd"]) if plafond_usd is None else plafond_usd)
    p.aussi = frozenset(aussi or ()) | frozenset((derniere or {}).get("faits") or ())      # ce qui a été montré une fois le reste
    if lire_le_dossier:
        await p.lire_les_couts()
    ventes = [f"{D._nom(k, e.ligne)} : " + " ; ".join(f"{a['colonne']} {a['central'] / 1e9:,.2f} Md{CN.signe(p.monnaie)}" for a in e.contenu["annees"]) for e in PA.feuilles(k, estimations) if e.etat == "en_vigueur"]
    r = referentiel()["repere"]
    cons = [(c.colonne, c.central) for c in k.cases if c.ligne == tuple(r["ligne"]) and c.variable == r["consensus"] and c.central]
    if cons:
        ventes.append("toute la société, consensus des analystes : " + " ; ".join(f"{c} {v / 1e9:,.2f} Md{CN.signe(p.monnaie)}" for c, v in cons))
    connus = await p.connus()
    par_annee = {f"{'×'.join(e.ligne)} {a['colonne']}": a["central"] for e in PA.feuilles(k, estimations) if e.etat == "en_vigueur" for a in e.contenu["annees"]}
    anciennes = (derniere or {}).get("ventes_prevues") or par_annee
    total = {c: (sum(v for i, v in x.items() if i.endswith(f" {c}")) for x in (par_annee, anciennes)) for c in {i.rpartition(" ")[2] for i in par_annee}}
    changees = any(b <= 0 or abs(a / b - 1) > 0.1 for a, b in total.values())       # des coûts se jugent sur des ventes : au dixième près, ils tiennent
    jugees, manques = await SO.juger(p.appel, k, raison=raison_sociale, le=le, ventes="\n".join(ventes) or "aucune", faits={f.cle: _dire(f) for f in connus}, derniere=derniere, ventes_changees=changees, rouvrir=[tuple(x) for ls in (aussi or {}).values() for x in ls])
    return Societe(jugees, manques, tuple(p.refus), "\n".join(ventes), "\n".join(_dire(f) for f in connus), round(p.modeles, 6), tuple(f.cle for f in connus),
                   tuple(e.rang for e in estimations if e.etat == "en_vigueur"), par_annee)


# ── Les lignes pas encore vendues ───────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Developpement:
    """Les lignes en développement : calendrier et probabilité (`calendriers`), ventes au pic supposées approuvées (`pics`, par ligne)."""
    calendriers: tuple[Any, ...]
    pics: Mapping[tuple[str, str], Enquete]
    manques: tuple[str, ...]
    taux_de_base: str
    usd: float
    signaux: tuple[str, ...] = ()
    documents: str = ""                          # l'empreinte du dossier lu pour le calendrier


BESOIN_TAUX = "taux de succès, phase 3 à approbation"


async def _taux_de_base(p: _Passage, ch: C.Chemise) -> str:
    """Le taux de succès d'essais comparables, cherché une fois par société (un fait du monde), rendu depuis le carnet."""
    ou = ("#taux", "essais")

    async def lus() -> list[CN.Fait]:
        c = await CN.lire(p.carnet, p.emetteur, le=p.le)       # une statistique sur des années d'essais ne se périme pas avec sa source : elle se montre avec sa date
        return [x.fait for x in (*c.faits, *c.perimes) if x.fait.portee == CN.MONDE and x.fait.genre_d_unite == "part" and x.fait.quoi.startswith("Taux de succès")]
    if not await lus() and not await CN.deja_cherche(p.carnet, p.emetteur, le=p.le, besoin=BESOIN_TAUX, ligne=ou):
        o = await p.appel(T.C_MOTS, f"QUESTION DU MODÈLE\nQuelle chance ont d'être approuvés les produits de {p.raison} encore en développement ?\n\nCE QU'ON SAIT\nLeurs lignes : "
                          + "; ".join(x.nom for x in DV.lignes(p.k)) + "\n\nMANQUES\n" + json.dumps([{"id": "M1", "manque": "la part des essais de phase finale, dans ce domaine, qui aboutissent à une "
                                                                                                     "approbation : statistique publiée sur un grand nombre de programmes"}], ensure_ascii=False))
        mots = next((" ".join(str(x.get("mots") or "").split()) for x in (o.get("recherches") or () if isinstance(o, Mapping) else ()) if isinstance(x, Mapping)), "")
        if mots and not DH.motif_sujet(mots, None):
            t = await p.moyens.au_dehors([C.DemandeAuDehors(genre="chiffres_de_marche", sujet=mots, depuis=DH.depuis(p.le, 120))])
            p.web += t.usd
            n = 0
            if t.chemise.documents:
                n = await p.relever(p.message(t.chemise.texte, ()) + "\n\nNE RELEVEZ QUE des statistiques, sur un GRAND NOMBRE de programmes, de la part des essais de phase 3 (ou de la phase 3 à "
                                    "l'approbation) qui réussissent, dans ce domaine ou tous domaines, huit au plus. \"quoi\" commence par « Taux de succès » et dit de quelle étape à quelle étape ; "
                                    "\"portee\" : monde ; \"lignes\" : vide ; \"unite\" : part. Jamais le résultat d'UN essai.", t.chemise, t.rangeur, au_dehors=True)
            await CN.noter_recherche(p.carnet, p.emetteur, mots=mots, cherchait=BESOIN_TAUX, documents=len(t.chemise.documents), faits=n, le=p.le, besoin=BESOIN_TAUX, ligne=ou)
    return "\n".join(_dire(f) for f in await lus())


async def developper(k: m7.Classeur, *, emetteur: str, raison_sociale: str, moyens: Moyens, carnet: CN.Depot, le: str, plafond_usd: float, seulement: Sequence[tuple[str, str]] = (),
                     au_dehors: bool = True, derniere: Mapping[str, Any] | None = None) -> Developpement:
    """Calendrier et probabilité de toutes les lignes en développement (une lecture), puis les ventes au pic de chacune, à l'année de son pic."""
    ls = DV.lignes(k)
    if not ls:
        return Developpement((), {}, (), "", 0.0)
    p = _Passage(k, emetteur, ls[0].cle, str(int(le[:4]) + 1), raison_sociale, moyens, carnet, le, plafond_usd)
    ch = await moyens.dossier()
    taux = await _taux_de_base(p, ch)
    textes = {d.id: "\n".join(await moyens.lignes(d)) for d in ch.documents}
    lus = hashlib.sha256("|".join(sorted(x.empreinte for x in ch.documents)).encode()).hexdigest()
    gardes = DV.calendriers_gardes(k, derniere) if derniere and derniere.get("documents") == lus else ()        # le même dossier : le même calendrier
    cals, manques = (gardes, ()) if gardes else await DV.calendrier(p.appel, k, documents=ch.texte, textes=textes, raison=raison_sociale, le=le, taux_de_base=taux)
    pics: dict[tuple[str, str], Enquete] = {}
    anciens = {tuple(h["ligne"]): h for h in (derniere or {}).get("hypotheses", ()) if h["variable"] == DV.PIC and h.get("calculs")}
    usd = p.modeles + p.web
    for c in cals:
        if seulement and c.ligne not in seulement:
            continue
        if usd >= plafond_usd:
            manques = (*manques, f"{c.nom} : ventes au pic non chiffrées, plafond de {plafond_usd:.2f} $ atteint")
            continue
        e = await enqueter(k, emetteur=emetteur, ligne=c.ligne, colonne=str(int(c.valeurs["annee_du_pic"][1])), raison_sociale=raison_sociale, moyens=moyens, carnet=carnet, le=le,
                           plafond_usd=plafond_usd - usd, au_dehors=au_dehors, suppose_approuve=True,
                           choix=tuple(anciens.get(c.ligne, {}).get("modele") or ()), derniere=rangement.derniere_de(anciens[c.ligne]["calculs"], anciens[c.ligne].get("vus", ()), anciens[c.ligne].get("seuls")) if c.ligne in anciens else None)
        usd += e.modeles_usd + e.web_usd
        pics[c.ligne] = e
    p.modeles, p.web, p.plafond = usd, 0.0, plafond_usd + 0.1      # la dépense des lignes est commune ; juger leur partage est peu, et indispensable
    pics, signaux = await _face_a_face(p, cals, pics, anciens)
    return Developpement(cals, pics, manques, taux, round(p.modeles, 6), signaux, lus)


async def _face_a_face(p: _Passage, cals: Sequence[Any], pics: dict[tuple[str, str], Enquete], anciens: Mapping[tuple[str, str], Mapping[str, Any]] | None = None) -> tuple[dict[tuple[str, str], Enquete], tuple[str, ...]]:
    """Deux produits de la société pour les mêmes clients se les partagent ; un client servi plus tôt manquera à la ligne suivante (dit, chiffré, jamais retiré en silence)."""
    pics, signaux = dict(pics), []
    noms = {x.cle: x.nom for x in p.k.lignes if x.genre == m7.REVENU and (x.cle in pics or p.k.ligne(x.cle) is not None and Q.vendue(p.k, x.cle))}
    for marche, ls in DV.marches(pics).items():
        vus: dict[str, Any] = {}
        for li in ls:
            lu = await CN.lire(p.carnet, p.emetteur, le=p.le, ligne=li)
            vus |= {g.quoi: g for g in Q.grandeurs(p.k, lu, None, li, le=p.le)}
        dernieres = {li: (t["bas"], t["central"], t["haut"]) for li in ls for c in (anciens or {}).get(li, {}).get("calculs", ()) for t in c["termes"] if t["id"] == "part_servie" and str(t["appui"]).startswith("jugée avec")}
        # Rien n'a bougé pour aucun d'eux, jugé seul : leur partage tient.
        memes = len(dernieres) == len(ls) and all({x: list(v) for x, v in pics[li].estimation.juges.items()} == anciens[li].get("seuls") for li in ls)  # type: ignore[index]
        parts = dernieres if memes else await DV.partager(p.appel, ls, pics, noms, raison=p.raison, le=p.le, faits="\n".join(f"- {g.quoi[:260]} : {g.central:g} {g.unite}" for g in vus.values()))
        if parts is None:
            signaux.append(f"{' et '.join(noms[x] for x in ls)} visent les mêmes clients et leur partage n'a pas de majorité : leurs ventes ne s'additionnent pas")
            continue
        for li, t in parts.items():
            e = pics[li]
            c = e.estimation.retenus[0]
            seul = next(g.central for g in c.termes if g.id == "part_servie")
            x = CA.recalculer(rangement._calculs([c])[0], {"part_servie": t})
            par = {y["id"]: y for y in x["termes"]}
            neuf = replace(c, bas=x["bas"], central=x["central"], haut=x["haut"], poids=tuple((i, y["poids"]) for i, y in par.items()), termes=tuple(
                replace(g, bas=par[g.id]["bas"], central=par[g.id]["central"], haut=par[g.id]["haut"],
                        origine=f"jugée avec {', '.join(noms[z] for z in ls if z != li)}, pour les mêmes clients ; seule, elle en servait {seul:.0%}" if g.id == "part_servie" else g.origine) for g in c.termes))
            trio = (neuf.bas, neuf.central, neuf.haut)
            pics[li] = replace(e, trio=trio, estimation=replace(e.estimation, retenus=(neuf,), trio=trio))
    calendrier = {c.ligne: c.valeurs for c in cals}
    for avant, apres, pourquoi in await DV.suites(p.appel, noms, raison=p.raison):
        if avant not in pics or pics[avant].trio is None:
            continue
        c = pics[avant].estimation.retenus[0]
        t = {g.id: g.central for g in c.termes}
        v = calendrier[avant]
        signaux.append(f"« {noms[apres]} » : si « {noms[avant]} » est approuvé (probabilité {v['probabilite_de_succes'][1]:.0%}, vers {v['annee_de_lancement'][1]:.0f}), "
                       f"jusqu'à {t.get('part_servie', 0):.0%} des clients auront déjà été servis plus tôt ; à retirer de cette ligne au-delà. {pourquoi}")
    return pics, tuple(signaux)
