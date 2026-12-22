#!/usr/bin/env python3
"""Adresse de transfert unique : tous les filtres Gmail transfèrent à UNE adresse (validée une fois dans
Gmail), le moteur range chaque mail dans l'alias de sa règle d'après l'expéditeur (et le sujet).

Réel : la base (jetable), le webhook (`POST /webhook/resend`, payload copié de la prod comme dans
check_alias_routing), la validation des règles, le client signé, le rapatriement (gateway simulé), la
porte d'admission du moteur. Simulé : le script Apps Script (contrat minimal ci-dessous).

Scénarios P1… : chaque assert porte son numéro, que checks/mutations.py exige dans la sortie.
"""
import asyncio
import copy
import json
import os

import httpx

from _harness import Doubles, fresh_db, make_alias  # noqa: F401  (chemin + doublures)
from app import alias_digest, backfill, comms_client, gmail_client, gmail_rules as gr
from app.config import settings
from app.database import AsyncSessionLocal
from app.main import app
from app.models import Alias, Email, GmailRule
from sqlalchemy import select

SECRET = "b" * 64
SHARED = "newsletter@oozeenaru.resend.app"
VEILLE, SECTEUR = "veille@oozeenaru.resend.app", "secteur@oozeenaru.resend.app"
TOKEN = os.environ.get("WEBHOOK_TOKEN", "")

# Copié des logs de production (2026-09-05) — voir check_webhook_event_filter.py.
REAL = {
    "created_at": "2026-09-05T06:00:03.000Z",
    "type": "email.received",
    "data": {
        "attachments": [], "bcc": [], "cc": [],
        "created_at": "2026-09-05T06:01:00.076Z",
        "email_id": "77257e8f-7fe2-4dd2-a0d9-0f2fb0a64662",
        "from": "no-reply@newsletter.euractiv.com",
        "message_id": "<20260905060003.6b8c170fa12e871b@newsletter.euractiv.com>",
        "received_for": ["newsletter@oozeenaru.resend.app", "jean.langlois.meurinne@gmail.com"],
        "subject": "It’s (not) the economy, dummkopf!",
        "to": ["newsletter@oozeenaru.resend.app"],
    },
}


class FakeScript:
    """Contrat minimal du script : signature de réponse, adresses de transfert, create/replace de filtres."""

    def __init__(self):
        self.forwarding = [{"email": SHARED, "status": "accepted"}]
        self.filters: dict[str, dict] = {}
        self.calls: list[str] = []
        self.seq = 0

    def handle(self, request: httpx.Request) -> httpx.Response:
        req = json.loads(request.content)
        action, p, nonce = req["action"], json.loads(req["payload"] or "{}"), req["nonce"]
        self.calls.append(action)
        if action in ("create_rule", "replace_rule"):
            if not any(a["email"] == p["destination"] and a["status"] == "accepted" for a in self.forwarding):
                body = "destination_not_verified"
                return httpx.Response(200, json={"ok": False, "error": {"code": body, "message": body}, "nonce": nonce,
                                                 "sig": gmail_client._response_sig(SECRET, nonce, False, body)})
            self.filters.pop(p.get("gmail_filter_id"), None)
            self.seq += 1
            fid = f"F{self.seq}"
            self.filters[fid] = {"from": p["from"], "subject": p["subject_contains"], "forward": p["destination"]}
            result = {"gmail_filter_id": fid}
        elif action == "delete_rule":
            self.filters.pop(p["gmail_filter_id"], None)
            result = {"deleted": True}
        elif action == "list_forwarding_addresses":
            result = self.forwarding
        else:
            raise AssertionError(f"action inattendue {action}")
        s = json.dumps(result, separators=(",", ":"))
        return httpx.Response(200, json={"ok": True, "result": s, "nonce": nonce,
                                         "sig": gmail_client._response_sig(SECRET, nonce, True, s)})


def refused(code, tag):
    class Ctx:
        def __enter__(self):
            return self

        def __exit__(self, et, ev, tb):
            assert et is gr.RuleError, f"{tag} : refus {code} attendu, obtenu {et}"
            assert ev.code == code, f"{tag} : code {code} attendu, obtenu {ev.code} ({ev.message})"
            return True
    return Ctx()


async def create(frm, dest, subject=""):
    async with AsyncSessionLocal() as db:
        r, _ = await gr.create_rule(db, {"name": "", "from": frm, "subject_contains": subject, "destination": dest})
        return r


def payload(n, *, to, frm, subject="Lettre"):
    p = copy.deepcopy(REAL)
    d = p["data"]
    d["message_id"], d["email_id"], d["to"], d["subject"], d["text"] = f"<shared-{n}@test>", "", [to], subject, "corps"
    if frm is None:
        del d["from"]
    else:
        d["from"] = frm
    return p


async def post(c, n, **kw):
    r = await c.post(f"/webhook/resend?token={TOKEN}", json=payload(n, **kw))
    assert r.status_code == 200, r.text
    async with AsyncSessionLocal() as db:
        return (await db.execute(select(Email).where(Email.message_id == f"<shared-{n}@test>"))).scalar_one()


async def main():
    Doubles().install()
    default = await fresh_db()
    veille = await make_alias("veille", frequency="morning", allowed_senders="ami@exemple.fr")   # liste blanche FERMÉE
    secteur = await make_alias("secteur", frequency="morning", allowed_senders="ami@exemple.fr")
    fake = FakeScript()
    gr._transport = httpx.MockTransport(fake.handle)
    settings.GMAIL_SCRIPT_URL, settings.GMAIL_SCRIPT_SECRET = "https://script.example/exec", SECRET
    settings.DENY_FROM, settings.DEST_ALLOWED_DOMAINS = "", "oozeenaru.resend.app"
    settings.GMAIL_SHARED_FORWARD = SHARED

    # ── P1 : le filtre transfère à l'adresse unique, la règle garde l'alias ──
    r1 = await create("@spacenews.com", VEILLE)
    assert r1.sync_status == "synced" and fake.filters[r1.gmail_filter_id]["forward"] == SHARED, \
        f"P1 : le filtre doit viser l'adresse unique : {fake.filters.get(r1.gmail_filter_id)}"
    assert r1.destination == VEILLE and r1.forward_to == SHARED, "P1 : destination = alias, forward_to = adresse unique"

    # ── P2 : destination qui n'est pas un alias → refus avant tout appel ──
    n = len(fake.calls)
    with refused("destination_not_alias", "P2"):
        await create("a@exemple.com", "inconnu@oozeenaru.resend.app")
    assert len(fake.calls) == n, "P2 : aucun appel au script pour une destination refusée"

    # ── P3 : même expéditeur + sujet vers un autre alias → indécidable, refusé ──
    with refused("duplicate", "P3"):
        await create("@spacenews.com", SECTEUR)

    # ── P4 : changer d'alias ne réécrit RIEN dans Gmail ──
    r_tmp = await create("@tmp.example", VEILLE)
    n = len(fake.calls)
    async with AsyncSessionLocal() as db:
        u, _ = await gr.update_rule(db, r_tmp.id, {"name": "", "from": "@tmp.example", "destination": SECTEUR})
    assert len(fake.calls) == n and u.sync_status == "synced" and u.destination == SECTEUR, \
        f"P4 : changement d'alias seul → aucun appel au script ({fake.calls[n:]}, {u.sync_status})"

    # ── P5 : le formulaire propose les ALIAS, sélectionnables si l'adresse unique est validée ──
    gr._addr_cache.update(at=0.0, data=None)
    async with AsyncSessionLocal() as db:
        out = await gr.forwarding_addresses(db, refresh=True)
    emails = {a["email"]: a for a in out["addresses"]}
    assert set(emails) == {SHARED, VEILLE, SECTEUR} and all(a["selectable"] for a in emails.values()), f"P5 : {emails}"
    assert out["shared"] == {"email": SHARED, "status": "accepted"}, f"P5 : état de l'adresse unique : {out.get('shared')}"
    fake.forwarding = []
    async with AsyncSessionLocal() as db:
        out = await gr.forwarding_addresses(db, refresh=True)
    assert not any(a["selectable"] for a in out["addresses"]) and out["shared"]["status"] == "absent", \
        "P5 : adresse unique absente de Gmail → aucune destination sélectionnable"
    fake.forwarding = [{"email": SHARED, "status": "accepted"}]

    # Règles du rangement : adresse exacte, sous-domaine, sujet, règle désactivée, règle d'origine (directe).
    await create("payload@spacenews.com", SECTEUR)
    await create("@spacenews.com", SECTEUR, subject="Hebdo")
    off = await create("@eteinte.example", SECTEUR)
    async with AsyncSessionLocal() as db:
        await gr.set_enabled(db, off.id, False)
        db.add(GmailRule(id="directe", from_addr="@directe.example", subject_contains="", destination=VEILLE,
                         forward_to=VEILLE, sync_status="synced"))
        await db.commit()

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        # ── P6 : rangé par la règle ; la règle vaut autorisation malgré la liste blanche fermée ──
        e = await post(c, 6, to=SHARED, frm='"SpaceNews" <info@SpaceNews.com>')
        assert e.alias_id == veille.id and e.gmail_rule_id == r1.id and e.status == "new", \
            f"P6 : rangé dans veille par la règle ({e.alias_id}, {e.gmail_rule_id}, {e.status}, {e.last_error})"
        # ── P7 : la plus précise gagne ──
        e = await post(c, 71, to=SHARED, frm="payload@spacenews.com")
        assert e.alias_id == secteur.id, "P7 : adresse exacte > domaine"
        e = await post(c, 72, to=SHARED, frm="x@news.spacenews.com")
        assert e.alias_id == veille.id, "P7 : sous-domaine couvert par la règle de domaine"
        e = await post(c, 73, to=SHARED, frm="x@spacenews.com", subject="L'hebdo de la semaine")
        assert e.alias_id == secteur.id, "P7 : à expéditeur égal, la règle qui porte un sujet"
        e = await post(c, 74, to=SHARED, frm="x@notspacenews.com")
        assert e.alias_id == default.id, "P7 : un domaine qui se termine pareil n'est PAS un sous-domaine"
        # ── P8 : aucune règle → alias de l'adresse (défaut), sans règle ──
        e = await post(c, 8, to=SHARED, frm="inconnu@ailleurs.example")
        assert e.alias_id == default.id and e.gmail_rule_id is None, "P8 : sans règle → alias de l'adresse unique"
        # ── P9 : adressé directement à un alias → rangement d'origine, liste blanche appliquée ──
        e = await post(c, 9, to=VEILLE, frm="info@spacenews.com")
        assert e.alias_id == veille.id and e.gmail_rule_id is None and e.status == "rejected", \
            f"P9 : adresse directe = rangement d'origine, la règle n'autorise pas ({e.status})"
        # ── P10 : règle désactivée et règle directe ignorées par le rangement ──
        e = await post(c, 101, to=SHARED, frm="a@eteinte.example")
        assert e.alias_id == default.id, "P10 : règle désactivée ignorée"
        e = await post(c, 102, to=SHARED, frm="a@directe.example")
        assert e.alias_id == default.id and e.gmail_rule_id is None, "P10 : règle à transfert direct ignorée"

        # ── P12 : expéditeur absent du webhook → rangé au rapatriement ──
        e = await post(c, 12, to=SHARED, frm=None)
        assert e.alias_id == default.id and e.gmail_rule_id is None, "P12 : sans expéditeur, défaut provisoire"

        class Fetch:
            async def fetch_inbound_email(self, email_id):
                return {"from": "info@spacenews.com", "text": "corps", "subject": "Lettre"}
        saved = comms_client.get_client
        comms_client.get_client = lambda: Fetch()
        try:
            await backfill.backfill_body(e.id, "eid-12")
        finally:
            comms_client.get_client = saved
        async with AsyncSessionLocal() as db:
            e = await db.get(Email, e.id)
        assert e.alias_id == veille.id and e.gmail_rule_id == r1.id, f"P12 : rangé au rapatriement ({e.alias_id}, {e.gmail_rule_id})"

        # ── P13 : interrupteur coupé → rangement d'origine, règles non consultées ──
        settings.GMAIL_SHARED_FORWARD = ""
        e = await post(c, 13, to=SHARED, frm="info@spacenews.com")
        assert e.alias_id == default.id and e.gmail_rule_id is None, "P13 : mode d'origine → alias de l'adresse"
        settings.GMAIL_SHARED_FORWARD = SHARED

    # ── P11 : la porte du moteur (qui fait foi) admet ce qu'une règle a rangé, refuse le reste ──
    async with AsyncSessionLocal() as db:
        v = await db.get(Alias, veille.id)
        a = Email(message_id="p11-a", from_addr="info@spacenews.com", to_addr=SHARED, subject="s", text_body="c",
                  alias_id=v.id, gmail_rule_id=r1.id, status="processing")
        b = Email(message_id="p11-b", from_addr="info@spacenews.com", to_addr=VEILLE, subject="s", text_body="c",
                  alias_id=v.id, status="processing")
        db.add_all([a, b])
        await db.commit()
        kept = await alias_digest._admit(db, v, [a, b])
    assert [k.message_id for k in kept] == ["p11-a"], f"P11 : seul le mail rangé par une règle passe : {[k.message_id for k in kept]}"

    # ── P14 : la réconciliation compare le filtre à l'adresse qu'il VISE (pas à l'alias) ──
    async with AsyncSessionLocal() as db:
        rr = await db.get(GmailRule, r1.id)
    f = fake.filters[rr.gmail_filter_id]
    seen = {"id": rr.gmail_filter_id, "managed": True, "client_request_id": rr.client_request_id,
            "criteria": {"from": f["from"]}, "action": {"forward": f["forward"]}}
    st = gr.classify([rr], [seen])["rules"][rr.id]
    assert st["ok"] and st["kind"] is None, f"P14 : filtre conforme pris pour une dérive : {st}"

    print("OK — adresse de transfert unique : 14 scénarios (P1–P14)")


asyncio.run(main())
