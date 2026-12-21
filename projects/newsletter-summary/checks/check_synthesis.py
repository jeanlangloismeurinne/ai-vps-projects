#!/usr/bin/env python3
"""Synthèse fusionnée (2ᵉ e-mail des alias en envoi groupé) — `app/synthesis.py`.

Le modèle est simulé ; le découpage en faits, la lecture de sa réponse, le contrôle de couverture, le
rendu et le branchement dans le moteur (base jetable, gateway simulé) sont RÉELS. Les résumés d'entrée
sont trois résumés réels du lot veille+spatial du 19/12/2026 (`golden/synthesis_lot_1219.json`).

  Y1 découpage        — une ligne de résumé = un fait numéroté ; un intertitre n'en est pas un
  Y2 non repris       — un fait qu'aucun item ne revendique est recopié TEL QUEL (HTML ET texte) ;
                        un fait revendiqué n'y est pas ; aucune exemption (un champ « omis » ne vaut rien)
  Y3 sources          — déduites des faits par le code ; les sources que déclarerait le modèle sont ignorées ;
                        un numéro de fait inconnu ne couvre rien
  Y4 échec nommé      — réponse tronquée / JSON invalide → e-mail « indisponible » nommé, pas de synthèse
  Y5 échappement      — le texte du modèle est échappé dans le HTML
  Y6 moteur           — lot `morning` de 2 mails : digest PUIS synthèse, même destinataire ; `minute`,
                        lot d'un seul résumé, interrupteur coupé → pas de synthèse
  Y7 hors du run      — la synthèse tourne après le run (le run rend la main avant elle) ; son échec ne
                        touche ni le digest ni les statuts
"""
import asyncio
import json
import re

from _harness import GOLDEN, Doubles, add_email, alias_digest, fresh_db, get_email, make_alias
from app import deepinfra_client, synthesis
from app.config import settings

LOT = [synthesis.Source(sender=m["from"], subject=m["subject"], summary_html=m["summary"])
       for m in json.loads((GOLDEN / "synthesis_lot_1219.json").read_text())]


def facts_of(user: str) -> dict[int, str]:
    return {int(n): t for n, t in re.findall(r"^\[F(\d+)\] (.*)$", user, re.M)}


class FakeModel:
    """Range tous les faits dans un thème, sauf ceux dont le texte contient un mot de `drop`.
    `extra` : champs ajoutés à la réponse (ex. une exemption « omis ») ; `finish`/`raw` : pannes."""

    def __init__(self, drop=(), extra=None, finish="stop", raw=None, delay=0.0, text=None):
        self.drop, self.extra, self.finish, self.raw, self.delay, self.text = drop, extra or {}, finish, raw, delay, text
        self.calls = 0

    async def __call__(self, messages, model, temperature=0.3, max_tokens=None, timeout=0):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.raw is not None:
            return self.raw, self.finish
        f = facts_of(messages[1]["content"])
        keep = [n for n, t in f.items() if not any(w in t for w in self.drop)]
        dropped = [n for n in f if n not in keep]
        items = [{"titre": "Fusion", "texte": self.text or "Texte fusionné.", "faits": keep[:3] + [999],
                  "sources": [1, 2, 3]}]   # « sources » déclarées : doivent être ignorées
        items += [{"titre": f"Item {n}", "texte": f"Fait {n}.", "faits": [n], "sources": [1, 2]} for n in keep[3:]]
        out = {"themes": [{"titre": "Espace", "items": items}], "omis": dropped, **self.extra}
        return "```json\n" + json.dumps(out, ensure_ascii=False) + "\n```", self.finish


async def main():
    # ── Y1 découpage déterministe ──
    user, facts = synthesis.split_facts(LOT)
    assert len(facts) >= 30, f"Y1 : {len(facts)} faits seulement sur trois résumés réels"
    assert user.count("[M") == 3 and "[M1] payloadspace" in user, f"Y1 : en-têtes de sources {re.findall(r'^\[M\d\].*$', user, re.M)}"
    assert not any(f.text.startswith("#") for f in facts.values()), "Y1 : un intertitre compté comme fait"
    assert any("Moog" in f.text and f.source == 1 for f in facts.values()), "Y1 : le communiqué Moog (SpaceNews, M2) doit être un fait"
    assert synthesis.split_facts(LOT)[1].keys() == facts.keys(), "Y1 : découpage non déterministe"
    assert synthesis.sender_label("lamatinaleeuropeenne@substack.com") == "lamatinaleeuropeenne"
    assert synthesis.sender_label("payload@news.payloadspace.com") == "payloadspace"

    # ── Y2 non repris recopié tel quel, aucune exemption ──
    fake = FakeModel(drop=("Moog", "Spirit"))
    deepinfra_client.chat_meta = fake
    themes, cov = await synthesis.build(LOT)
    lost_txt = [f.text for f in cov.lost]
    assert len(cov.lost) == 2 and all(("Moog" in t) or ("Spirit" in t) for t in lost_txt), \
        f"Y2 : faits non repris attendus = Moog et Spirit (malgré l'exemption « omis ») ; obtenu {lost_txt}"
    html = synthesis.render_html(themes, cov, LOT, "Synthèse t@", "lundi")
    text = synthesis.render_text(themes, cov, LOT, "Synthèse t@", "lundi")
    sec = html.split("Non repris par la synthèse (2)")
    assert len(sec) == 2, "Y2 : section « Non repris par la synthèse (2) » absente du HTML"
    for t in lost_txt:
        assert synthesis._esc(t) in sec[1], f"Y2 : fait non repris absent de la section HTML : {t[:60]}"
        assert t in text.split("NON REPRIS PAR LA SYNTHÈSE (2)")[1], f"Y2 : fait non repris absent du texte : {t[:60]}"
    kept_one = next(f.text for n, f in facts.items() if n not in {x.num for x in cov.lost})
    assert synthesis._esc(kept_one) not in sec[1], "Y2 : un fait repris recopié dans « Non repris »"
    assert f"{cov.kept}/{cov.total} faits repris" in html, "Y2 : bilan de couverture absent de l'en-tête"

    # ── Y3 sources déduites des faits ; numéro inconnu ignoré ──
    first = themes[0].items[0]
    assert 999 not in first.facts, "Y3 : un numéro de fait inconnu (999) compte comme repris"
    assert first.sources == sorted({facts[n].source for n in first.facts}), f"Y3 : sources {first.sources} ≠ celles des faits"
    single = themes[0].items[-1]
    assert len(single.sources) == 1, f"Y3 : un item d'un seul fait a {single.sources} sources (déclarées par le modèle ?)"
    fake999 = FakeModel()
    async def only_unknown(messages, model, **kw):
        return json.dumps({"themes": [{"titre": "X", "items": [{"titre": "x", "texte": "x", "faits": [999]}]}]}), "stop"
    deepinfra_client.chat_meta = only_unknown
    _, cov2 = await synthesis.build(LOT)
    assert cov2.kept == 0 and len(cov2.lost) == len(facts), "Y3 : des numéros inconnus couvrent des faits"

    # ── Y4 échecs nommés ──
    d = Doubles().install()
    for model, motif in ((FakeModel(finish="length"), "tronquée"), (FakeModel(raw="pas du json"), "JSON invalide"),
                         (FakeModel(raw='{"themes": []}'), "sans liste de thèmes")):
        d.gateway.sent.clear()
        deepinfra_client.chat_meta = model
        r = await synthesis.send("t", "x@y.fr", LOT, "lundi")
        assert r == "error-sent" and len(d.gateway.sent) == 1, f"Y4 ({motif}) : {r}, {len(d.gateway.sent)} envoi(s)"
        m = d.gateway.sent[0]
        assert "indisponible" in m["subject"] and motif in m["body"] and motif in m["html"], \
            f"Y4 : le motif « {motif} » doit être nommé (objet {m['subject']!r}, corps {m['body'][:120]!r})"

    # ── Y5 échappement ──
    deepinfra_client.chat_meta = FakeModel(text="<script>alert(1)</script> & co")
    themes, cov = await synthesis.build(LOT)
    h = synthesis.render_html(themes, cov, LOT, "Synthèse t@", "lundi")
    assert "<script>" not in h and "&lt;script&gt;" in h, "Y5 : texte du modèle non échappé"

    # ── Y6 moteur : digest puis synthèse ; pas de synthèse en minute / lot d'un / interrupteur coupé ──
    await fresh_db()
    settings.SYNTHESIS_ENABLED = True
    deepinfra_client.chat_meta = FakeModel()
    d.gateway.sent.clear()
    matin = await make_alias("matin", frequency="morning", open_senders=True, recipients="lot@ex.fr")
    ids = [await add_email(matin.id, frm="a@ex.fr", subject="M1"), await add_email(matin.id, frm="b@ex.fr", subject="M2")]
    await alias_digest.run_alias_digests("morning")
    await synthesis.drain()
    subj = [m["subject"] for m in d.gateway.sent]
    assert len(subj) == 2 and subj[0].startswith("📬") and subj[1].startswith("🧩 Synthèse matin@"), f"Y6 : envois {subj}"
    assert d.gateway.sent[1]["to"] == "lot@ex.fr", f"Y6 : synthèse envoyée à {d.gateway.sent[1]['to']}"

    d.gateway.sent.clear()
    solo = await make_alias("solo", frequency="morning", open_senders=True, recipients="solo@ex.fr")
    await add_email(solo.id, frm="a@ex.fr", subject="seul")
    flash = await make_alias("flash", frequency="minute", open_senders=True, recipients="f@ex.fr")
    await add_email(flash.id, frm="a@ex.fr", subject="F1")
    await alias_digest.run_alias_digests("morning")
    await alias_digest.run_alias_digests("minute")
    await synthesis.drain()
    assert not [m for m in d.gateway.sent if m["subject"].startswith("🧩")], \
        f"Y6 : synthèse envoyée pour un lot d'un résumé ou une cadence minute : {[m['subject'] for m in d.gateway.sent]}"

    d.gateway.sent.clear()
    settings.SYNTHESIS_ENABLED = False
    for i in range(2):
        await add_email(matin.id, frm="a@ex.fr", subject=f"off{i}")
    await alias_digest.run_alias_digests("morning")
    await synthesis.drain()
    assert [m["subject"][:1] for m in d.gateway.sent] == ["📬"], f"Y6 : interrupteur coupé, envois {[m['subject'] for m in d.gateway.sent]}"
    settings.SYNTHESIS_ENABLED = True

    # ── Y7 hors du run ; un échec ne touche ni le digest ni les statuts ──
    d.gateway.sent.clear()
    slow = FakeModel(raw="cassé", delay=0.5)
    deepinfra_client.chat_meta = slow
    ids = [await add_email(matin.id, frm="a@ex.fr", subject=f"Y7-{i}") for i in range(2)]
    await alias_digest.run_alias_digests("morning")
    assert len(d.gateway.sent) == 1 and slow.calls <= 1 and synthesis._TASKS, \
        f"Y7 : le run doit rendre la main AVANT la synthèse ({len(d.gateway.sent)} envoi(s), tâches {len(synthesis._TASKS)})"
    await synthesis.drain()
    assert [m["subject"][:1] for m in d.gateway.sent] == ["📬", "🧩"] and "indisponible" in d.gateway.sent[1]["subject"], \
        f"Y7 : {[m['subject'] for m in d.gateway.sent]}"
    assert [(await get_email(i)).status for i in ids] == ["summarized"] * 2, "Y7 : un échec de synthèse a touché les statuts"
    print("OK — Y1-Y7 : faits, non repris recopiés, sources déduites, échecs nommés, échappement, moteur, hors du run")


asyncio.run(main())
