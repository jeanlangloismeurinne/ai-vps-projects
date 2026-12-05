#!/usr/bin/env python3
"""Version texte figée : le résumé doit porter sur ce que le lecteur voit (le HTML).

Payload (routeur Omeda) envoie depuis le 2026-11-02 une partie text/plain figée sur un vieux numéro
(« Neuraspace, Arcsec Team Up On Debris Tracking ») à côté d'un HTML correct : 20 digests ont résumé
le vieux numéro. Fixtures copiées du réel (URLs neutralisées) :
  293 — Payload, le cas figé le PLUS ressemblant à son HTML (0,40) ;
  324 — Payload Pro, autre liste du même routeur ;
  120 — La Matinale, le mail sain le MOINS ressemblant à son HTML (0,69) : il doit garder son texte.

Version texte tronquée (2026-12-05) : general@payloadspace envoie un text/plain réduit à
« * ARTICLES * Unsubscribe » ; ses 2 mots sont dans le HTML, donc le test direct (0,5) le laissait passer
et le modèle a inventé une revue de presse française (digests des 2 et 5 décembre).
  587 — general@payloadspace « Frequent flyer », texte de 2 mots, couverture du HTML 0,00 ;
  360 — noahpinion, le mail sain qui couvre le MOINS son HTML (0,53, URLs exclues de la mesure) : il doit garder son texte.
"""
import asyncio
import json

import _harness  # noqa: F401  (chemin, logs)
from app.models import Email
from app import deepinfra_client
from app.summarizer import _html2text, summarize_html, _to_plain, html_coverage, text_html_overlap

FX = _harness.GOLDEN / "text_html"


def load(i: int) -> Email:
    d = json.loads((FX / f"email_{i}.json").read_text())
    return Email(message_id=f"fx-{i}", text_body=d["text_body"], html_body=d["html_body"])


for i in (293, 324):
    plain = _to_plain(load(i))
    assert "Neuraspace" not in plain, f"T1 ({i}) : le résumé porterait sur la version texte figée (vieux numéro)"
    assert plain == _html2text.handle(load(i).html_body).strip(), f"T1 ({i}) : attendu le HTML converti"

sain = load(120)
assert _to_plain(sain) == sain.text_body.strip(), "T2 (120) : un mail sain doit garder sa version texte"

tronque = load(587)
h587 = _html2text.handle(tronque.html_body).strip()
assert text_html_overlap(tronque.text_body, h587) >= 0.5, "T4 (587) : la fixture doit passer le test direct (cas réel)"
assert _to_plain(tronque) == h587, "T4 (587) : texte tronqué (« ARTICLES / Unsubscribe ») — attendu le HTML converti"

sain2 = load(360)
assert 0.45 < html_coverage(sain2.text_body, _html2text.handle(sain2.html_body)) < 0.6, "T5 (360) : fixture hors du cas mesuré (0,53)"
assert _to_plain(sain2) == sain2.text_body.strip(), "T5 (360) : un texte court mais complet doit être conservé"

# T6 — liens de suivi : dans le réel, chaque lien du HTML de 360 porte un jeton unique (redirection substack)
# qui gonflait le vocabulaire du HTML (couverture 0,20 au lieu de 0,53). Les fixtures ayant leurs URLs
# neutralisées, on réinjecte des jetons uniques : la mesure doit les ignorer.
import hashlib
import re
_n = iter(range(10**6))
traque = re.sub(r"https://lien\.invalid/", lambda m: "https://lien.invalid/r/" + "/".join(
    hashlib.sha1(str(next(_n)).encode()).hexdigest() for _ in range(3)), sain2.html_body)
assert traque.count("lien.invalid/r/") >= 20, "T6 : fixture sans assez de liens pour reproduire le cas réel"
avec_liens = Email(message_id="fx-360-traque", text_body=sain2.text_body, html_body=traque)
assert _to_plain(avec_liens) == sain2.text_body.strip(), "T6 (360) : les jetons des liens de suivi ne sont pas du vocabulaire"

assert _to_plain(Email(message_id="t", text_body=" seul texte ", html_body="")) == "seul texte", "T3 : texte seul"
assert _to_plain(Email(message_id="h", text_body="", html_body="<p>seul HTML</p>")) == "seul HTML", "T3 : HTML seul"
assert _to_plain(Email(message_id="v", text_body="", html_body="")) == "", "T3 : mail vide"
# T7 — matière insuffisante : le modèle n'est PAS appelé (il invente, prompt ou pas — constaté en réel).
appels = []
async def _faux_chat(messages, **kw):
    appels.append(messages)
    return "<p>résumé</p>"
deepinfra_client.chat = _faux_chat
assert asyncio.run(summarize_html(tronque, plain=tronque.text_body)) == "", "T7 (587) : texte tronqué résumé quand même"
assert not appels, "T7 (587) : le modèle a été appelé sans matière"
assert asyncio.run(summarize_html(sain2)) == "<p>résumé</p>" and len(appels) == 1, "T7 (360) : un mail court mais réel doit être résumé"
court = "Le Grand Continent publie une analyse de la stratégie chinoise : industrie, commerce, diplomatie, technologie et finance."
assert asyncio.run(summarize_html(Email(message_id="c", text_body=court, html_body=""))) and len(appels) == 2, "T7 : un mail de 11 mots distincts doit être résumé"

print("OK — matière insuffisante non envoyée au modèle ; texte figé écarté (Payload, Payload Pro) ; texte tronqué écarté (general@payloadspace) ; "
      "textes sains conservés (pires cas réels 0,69 / couverture 0,53) ; corps mono-partie inchangés")
