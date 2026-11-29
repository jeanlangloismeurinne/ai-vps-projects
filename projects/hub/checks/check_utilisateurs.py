#!/usr/bin/env python3
"""Comptes multi-utilisateurs : semis de l'admin, matrice des droits de /auth/verify, révocation des
sessions, pages internes réservées à l'admin, administration (CSRF, garde-fous), « mon compte ».

Lancer : docker run --rm -v $PWD:/w -w /w -e PYTHONDONTWRITEBYTECODE=1 -e WEB_USERNAME=u -e WEB_PASSWORD=p -e SESSION_SECRET=s -e USERS_DB=/tmp/check-users.db hub-homepage:latest python checks/check_utilisateurs.py
"""
import asyncio
import os
import re
import sys
from pathlib import Path

DB = Path(os.environ.setdefault("USERS_DB", "/tmp/check-users.db"))
DB.unlink(missing_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx  # noqa: E402
import app.main as hubmain  # noqa: E402
from app import users  # noqa: E402
from app.access import TOOLS  # noqa: E402
from app.auth import COOKIE_NAME, make_cookie_value, _signer  # noqa: E402

S = hubmain.settings.SESSION_SECRET
ADMIN = hubmain.settings.WEB_USERNAME
PF, AS, XS = "portfolio.jlmvpscode.duckdns.org", "assistant.jlmvpscode.duckdns.org", "explorer.jlmvpscode.duckdns.org"


def ck(user):
    return {COOKIE_NAME: make_cookie_value(user, S)}


async def verify(c, cookies, host, uri, method="GET"):
    c.cookies.clear()
    r = await c.get("/auth/verify", cookies=cookies,
                    headers={"x-forwarded-host": host, "x-forwarded-uri": uri, "x-forwarded-method": method})
    return r.status_code, r.headers.get("location", ""), r.headers.get("x-hub-user")


def csrf_of(html):
    m = re.search(r'name="csrf" value="([0-9a-f]+)"', html)
    assert m, "jeton CSRF absent du formulaire"
    return m.group(1)


async def main():
    t = httpx.ASGITransport(app=hubmain.app)
    async with httpx.AsyncClient(transport=t, base_url="http://t", follow_redirects=False) as c:
        # C1 — semis : l'admin existe, avec le mot de passe de l'environnement, et c'est le seul compte.
        all_users = users.list_users()
        assert [u["username"] for u in all_users] == [ADMIN] and all_users[0]["is_admin"], "C1 : semis de l'admin"
        r = await c.post("/login", data={"username": ADMIN, "password": hubmain.settings.WEB_PASSWORD})
        assert r.status_code == 302 and COOKIE_NAME in r.headers.get("set-cookie", ""), "C1 : login admin"
        hubmain._LOGIN_FAILS.clear()

        # Un seul badge admin : le jeton CSRF est lié à la valeur EXACTE du cookie (horodatée à la seconde).
        A = ck(ADMIN)

        # C2 — l'admin crée plm via la page, avec jeton ; sans jeton c'est refusé.
        page = (await c.get("/admin/users", cookies=A)).text
        tok = csrf_of(page)
        r = await c.post("/admin/users", cookies=A, data={"username": "plm", "password": "motdepasse-plm"})
        assert users.get_user("plm") is None, "C2 : création sans jeton CSRF acceptée"
        r = await c.post("/admin/users", cookies=A, data={"username": "plm", "password": "court", "csrf": tok})
        assert users.get_user("plm") is None, "C2 : mot de passe trop court accepté"
        r = await c.post("/admin/users", cookies=A, data={"username": "plm", "password": "motdepasse-plm", "csrf": tok})
        assert r.status_code == 303 and users.get_user("plm") and users.get_user("plm")["grants"] == {}, "C2 : création (sans droit)"
        form = {f"g_{x.id}": "" for x in TOOLS} | {"g_portfolio-nasdaq": "read", "csrf": tok}
        await c.post("/admin/users/plm/grants", cookies=A, data=form)
        assert users.get_user("plm")["grants"] == {"portfolio-nasdaq": "read"}, "C2 : droits enregistrés"

        # C3 — matrice de plm (Nasdaq en lecture seule).
        P = ck("plm")
        cases = [
            (PF, "/nasdaq", "GET", 200), (PF, "/nasdaq/valeur?period=10y", "GET", 200),
            (PF, "/api/nasdaq/snapshot", "GET", 200), (PF, "/_next/static/chunks/main.js", "GET", 200),
            (PF, "/api/nasdaq/run", "POST", 403), (PF, "/_next/static/x", "POST", 403), (PF, "/api/nasdaq/watchlist/AAPL", "PUT", 403),
            (PF, "/api/nasdaq/watchlist/AAPL", "DELETE", 403), (PF, "/api/positions/", "GET", 403),
            (PF, "/api/nasdaqx", "GET", 403), (PF, "/api/admin/agents", "GET", 403),
            (PF, "/portfolio", "GET", 302), (PF, "/", "GET", 302), (PF, "/nasdaqfoo", "GET", 302),
            (AS, "/", "GET", 403), (XS, "/", "GET", 403), ("inconnu.example", "/", "GET", 403),
        ]
        for host, uri, m, want in cases:
            code, loc, who = await verify(c, P, host, uri, m)
            assert code == want, f"C3 : plm {m} {host}{uri} → {code}, attendu {want}"
            if want == 302:
                assert loc == f"https://{PF}/nasdaq", f"C3 : page fermée → renvoi vers /nasdaq, pas {loc}"
            if want == 200:
                assert who == "plm", "C3 : X-Hub-User absent"

        # C4 — admin : tout, y compris l'action ; anonyme : login avec l'URL d'origine.
        for host, uri, m in [(PF, "/api/nasdaq/run", "POST"), (PF, "/portfolio", "GET"), (AS, "/", "GET"), (XS, "/", "GET")]:
            assert (await verify(c, A, host, uri, m))[0] == 200, f"C4 : admin refusé sur {host}{uri}"
        code, loc, _ = await verify(c, {}, PF, "/nasdaq", "GET")
        assert code == 302 and "/login?next=" in loc and "portfolio.jlmvpscode" in loc, "C4 : anonyme pas renvoyé au login"

        # C5 — passer plm en « lecture + action » ouvre l'action au clic suivant ; puis retour en lecture.
        await c.post("/admin/users/plm/grants", cookies=A, data=form | {"g_portfolio-nasdaq": "write"})
        assert (await verify(c, P, PF, "/api/nasdaq/run", "POST"))[0] == 200, "C5 : droit d'action non appliqué"
        await c.post("/admin/users/plm/grants", cookies=A, data=form)
        assert (await verify(c, P, PF, "/api/nasdaq/run", "POST"))[0] == 403, "C5 : retrait du droit non appliqué"

        # C6 — pages internes du hub : admin seul.
        for path in ["/tickets", "/admin/users", "/newsletter"]:
            c.cookies.clear()
            r = await c.get(path, cookies=P)
            assert r.status_code == 403, f"C6 : plm ouvre {path} ({r.status_code})"
        r = await c.post("/admin/users", cookies=P, data={"username": "pirate", "password": "x" * 12, "csrf": tok})
        assert r.status_code == 403 and users.get_user("pirate") is None, "C6 : plm crée un compte"
        c.cookies.clear()
        assert (await c.get("/tickets", cookies=A)).status_code == 200, "C6 : admin privé des tickets"

        # C7 — accueil : plm voit Nasdaq et rien d'autre ; l'admin voit Comptes et Portfolio.
        c.cookies.clear()
        h = (await c.get("/", cookies=P)).text
        assert "Nasdaq" in h and "Portfolio Tracker" not in h and "/tickets" not in h and "/admin/users" not in h, "C7 : accueil de plm"
        c.cookies.clear()
        h = (await c.get("/", cookies=A)).text
        assert "/admin/users" in h and "Portfolio Tracker" in h and ">Nasdaq<" not in h, "C7 : accueil admin"

        # C8 — révocation : changer le mot de passe de plm tue son cookie ; le nouveau mot de passe marche.
        old = dict(P)
        await c.post("/admin/users/plm/password", cookies=A, data={"password": "nouveau-mdp-plm", "csrf": tok})
        assert (await verify(c, old, PF, "/nasdaq"))[0] == 302, "C8 : ancien cookie encore valide après changement"
        r = await c.post("/login", data={"username": "plm", "password": "motdepasse-plm"})
        assert r.status_code == 401, "C8 : ancien mot de passe accepté"
        r = await c.post("/login", data={"username": "plm", "password": "nouveau-mdp-plm"})
        assert r.status_code == 302, "C8 : nouveau mot de passe refusé"
        hubmain._LOGIN_FAILS.clear()

        # C9 — désactivation : cookie mort et login refusé ; l'admin ne peut pas se désactiver.
        P = ck("plm")
        await c.post("/admin/users/plm/active", cookies=A, data={"active": "0", "csrf": tok})
        assert (await verify(c, P, PF, "/nasdaq"))[0] == 302, "C9 : compte désactivé encore admis"
        r = await c.post("/login", data={"username": "plm", "password": "nouveau-mdp-plm"})
        assert r.status_code == 401, "C9 : login d'un compte désactivé"
        assert (await verify(c, ck("plm"), PF, "/nasdaq"))[0] == 302, "C9 : badge à la version courante d'un compte désactivé admis"
        await c.post(f"/admin/users/{ADMIN}/active", cookies=A, data={"active": "0", "csrf": tok})
        assert users.get_user(ADMIN)["active"], "C9 : l'admin s'est désactivé lui-même"
        await c.post("/admin/users/plm/active", cookies=A, data={"active": "1", "csrf": tok})
        hubmain._LOGIN_FAILS.clear()

        # C10 — ancien cookie (identifiant seul, d'avant les comptes) : valable en version 0, mort après révocation.
        legacy = {COOKIE_NAME: _signer(S).dumps(ADMIN)}
        if users.get_user(ADMIN)["session_version"] == 0:
            assert (await verify(c, legacy, PF, "/portfolio"))[0] == 200, "C10 : ancien cookie admin refusé"
        users.revoke_sessions(ADMIN)
        assert (await verify(c, legacy, PF, "/portfolio"))[0] == 302, "C10 : ancien cookie survit à la révocation"
        forged = {COOKIE_NAME: make_cookie_value("plm", "autre-secret")}
        assert (await verify(c, forged, PF, "/nasdaq"))[0] == 302, "C10 : cookie mal signé admis"

        # C11 — « mon compte » : mauvais mot de passe actuel refusé ; changement réussi → nouveau badge valide.
        P = ck("plm")
        c.cookies.clear()
        tokp = csrf_of((await c.get("/account", cookies=P)).text)
        await c.post("/account/password", cookies=P, data={"current": "faux", "new": "encore-autre-1", "confirm": "encore-autre-1", "csrf": tokp})
        assert users.check_password("nouveau-mdp-plm", users.get_user("plm")["pw_hash"]), "C11 : changé sans le bon mot de passe actuel"
        r = await c.post("/account/password", cookies=P, data={"current": "nouveau-mdp-plm", "new": "encore-autre-1", "confirm": "encore-autre-1", "csrf": tokp})
        newck = re.search(COOKIE_NAME + r"=([^;]+)", r.headers.get("set-cookie", ""))
        assert newck and users.check_password("encore-autre-1", users.get_user("plm")["pw_hash"]), "C11 : changement par l'utilisateur"
        assert (await verify(c, {COOKIE_NAME: newck.group(1).strip('"')}, PF, "/nasdaq"))[0] == 200, "C11 : badge réémis invalide"
        assert (await verify(c, P, PF, "/nasdaq"))[0] == 302, "C11 : l'ancien badge survit"

    DB.unlink(missing_ok=True)
    print("OK — comptes : semis admin, 17 cas de droits plm, admin/anonyme, action ouverte puis retirée, pages internes admin seul, "
          "accueil filtré, révocation (mot de passe, désactivation, ancien cookie), mon compte")


asyncio.run(main())
