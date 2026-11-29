"""
Administration des comptes (/admin/users, admin seul) et « mon compte » (/account, tout connecté).

Chaque écriture porte un jeton anti-CSRF dérivé du cookie de session (même patron que gmail.py).
Garde-fous : l'admin ne peut ni se désactiver, ni se retirer, ni perdre ses droits — sinon plus
personne n'administre (la seule issue serait la CLI `python -m app.users`).
"""
import hashlib
import hmac
from html import escape as _e

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app import users
from app.access import TOOLS
from app.auth import COOKIE_NAME, current_user, redirect_to_login, require_admin, set_session_cookie

router = APIRouter()


def _settings():
    from app.main import settings
    return settings


def _csrf(request: Request) -> str:
    secret = _settings().SESSION_SECRET
    return hmac.new(secret.encode(), ("admin-csrf:" + request.cookies.get(COOKIE_NAME, "")).encode(),
                    hashlib.sha256).hexdigest()[:32]


def _csrf_ok(request: Request, token: str) -> bool:
    return bool(request.cookies.get(COOKIE_NAME)) and hmac.compare_digest(_csrf(request), token or "")


_CSS = """
  *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
  body{font-family:system-ui,-apple-system,sans-serif;background:#0f1117;color:#e8e8ea;min-height:100vh}
  a{color:#8aa0ff;text-decoration:none}
  header{padding:1.5rem;border-bottom:1px solid #1e2130;display:flex;gap:1rem;align-items:center}
  header h1{font-size:1.1rem;font-weight:600;color:#ccc;flex:1}
  main{max-width:980px;margin:0 auto;padding:1.5rem 1rem 4rem}
  h2{font-size:1rem;margin:2rem 0 .8rem;color:#ccc}
  .card{background:#1a1d27;border:1px solid #2a2d3a;border-radius:12px;padding:1.1rem 1.2rem;margin-bottom:1rem}
  .row{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center}
  .user{font-weight:600;font-size:1rem}
  .muted{color:#888;font-size:.8rem}
  .tag{font-size:.7rem;padding:.1rem .45rem;border-radius:6px;background:#2a2d3a;color:#bbb}
  .tag.admin{background:#3b2f6b;color:#d6ccff}.tag.off{background:#5a1f24;color:#ffb3b3}
  table{width:100%;border-collapse:collapse;margin:.8rem 0;font-size:.85rem}
  td{padding:.35rem .3rem;border-top:1px solid #23263a;vertical-align:middle}
  td.note{color:#777;font-size:.75rem}
  input,select{background:#0f1117;border:1px solid #2a2d3a;border-radius:7px;padding:.45rem .6rem;color:#e8e8ea;font-size:.85rem}
  button{background:#4f6ef7;color:#fff;border:none;border-radius:7px;padding:.45rem .8rem;font-size:.85rem;font-weight:600;cursor:pointer}
  button.sec{background:#2a2d3a;color:#ddd}button.danger{background:#7a2530}
  form.inline{display:inline-flex;gap:.4rem;align-items:center;flex-wrap:wrap}
  .msg{padding:.6rem .8rem;border-radius:8px;margin-bottom:1rem;font-size:.85rem}
  .ok{background:#163a26;color:#a6f0c0}.err{background:#4a1b20;color:#ffb3b3}
  .log td{font-size:.78rem}
"""


def _page(title: str, body: str, msg: str = "", err: str = "") -> HTMLResponse:
    flash = (f'<div class="msg ok">{_e(msg)}</div>' if msg else "") + (f'<div class="msg err">{_e(err)}</div>' if err else "")
    return HTMLResponse(f"""<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{_e(title)}</title><style>{_CSS}</style></head>
<body><header><h1>{_e(title)}</h1><a href="/">← Accueil</a></header><main>{flash}{body}</main></body></html>""")


def _back(msg: str = "", err: str = "") -> RedirectResponse:
    from urllib.parse import urlencode
    q = urlencode({k: v for k, v in (("msg", msg), ("err", err)) if v})
    return RedirectResponse("/admin/users" + (f"?{q}" if q else ""), status_code=303)


def _fmt(ts: str | None) -> str:
    return _e(ts.replace("T", " ")[:16] + " UTC") if ts else "—"


# ── Administration ────────────────────────────────────────────────────────────

def _user_card(u: dict, me: str, tok: str) -> str:
    name = _e(u["username"])
    tags = ('<span class="tag admin">admin</span>' if u["is_admin"] else "") + \
           ("" if u["active"] else '<span class="tag off">désactivé</span>')
    head = f"""<div class="row"><span class="user">{name}</span>{tags}
<span class="muted">dernière connexion : {_fmt(u["last_login_at"])} · mot de passe changé : {_fmt(u["pw_changed_at"])}</span></div>"""

    if u["is_admin"]:
        grants = '<p class="muted" style="margin:.7rem 0">Accès complet à tous les outils (admin).</p>'
    else:
        rows = ""
        for t in TOOLS:
            cur = u["grants"].get(t.id)
            opts = "".join(f'<option value="{v}"{" selected" if cur == v or (v == "" and not cur) else ""}>{lbl}</option>'
                           for v, lbl in (("", "aucun"), ("read", "lecture"), ("write", "lecture + action")))
            rows += f'<tr><td>{_e(t.name)}</td><td><select name="g_{_e(t.id)}">{opts}</select></td><td class="note">{_e(t.note)}</td></tr>'
        grants = f"""<form method="POST" action="/admin/users/{name}/grants"><input type="hidden" name="csrf" value="{tok}">
<table>{rows}</table><button type="submit">Enregistrer les droits</button></form>"""

    actions = f"""<div class="row" style="margin-top:.9rem">
<form class="inline" method="POST" action="/admin/users/{name}/password"><input type="hidden" name="csrf" value="{tok}">
<input type="password" name="password" placeholder="nouveau mot de passe" autocomplete="new-password" minlength="{users.MIN_PASSWORD}" required>
<button class="sec" type="submit">Changer le mot de passe</button></form>
<form class="inline" method="POST" action="/admin/users/{name}/revoke"><input type="hidden" name="csrf" value="{tok}">
<button class="sec" type="submit">Déconnecter partout</button></form>"""
    if u["username"] != me:
        label, cls = ("Désactiver", "danger") if u["active"] else ("Réactiver", "sec")
        actions += f"""<form class="inline" method="POST" action="/admin/users/{name}/active"><input type="hidden" name="csrf" value="{tok}">
<input type="hidden" name="active" value="{0 if u["active"] else 1}"><button class="{cls}" type="submit">{label}</button></form>"""
    actions += "</div>"
    return f'<div class="card">{head}{grants}{actions}</div>'


@router.get("/admin/users", response_class=HTMLResponse)
async def admin_users(request: Request, msg: str = "", err: str = ""):
    if r := require_admin(request, _settings()):
        return r
    me = current_user(request, _settings().SESSION_SECRET)["username"]
    tok = _csrf(request)
    cards = "".join(_user_card(u, me, tok) for u in users.list_users())
    log = "".join(f'<tr><td>{_fmt(l["at"])}</td><td>{_e(l["username"])}</td><td>{_e(l["ip"])}</td>'
                  f'<td>{"✅" if l["ok"] else "❌"}</td></tr>' for l in users.login_log(30))
    body = f"""
<p class="muted">Les droits sont relus à chaque requête : un changement s'applique au clic suivant de l'utilisateur.
« Lecture » = consulter ; « lecture + action » = aussi lancer des calculs, modifier des listes. Changer un mot de passe
déconnecte le compte de tous ses appareils.</p>
<h2>Créer un compte</h2>
<div class="card"><form class="inline" method="POST" action="/admin/users"><input type="hidden" name="csrf" value="{tok}">
<input name="username" placeholder="identifiant" pattern="[a-z0-9._\\-]{{2,32}}" required autocomplete="off">
<input type="password" name="password" placeholder="mot de passe ({users.MIN_PASSWORD} car. min.)" minlength="{users.MIN_PASSWORD}" required autocomplete="new-password">
<button type="submit">Créer</button></form>
<p class="muted" style="margin-top:.5rem">Le compte est créé sans aucun droit : les attribuer ensuite ci-dessous.</p></div>
<h2>Comptes</h2>{cards}
<h2>Dernières tentatives de connexion</h2>
<div class="card log"><table>{log or '<tr><td class="muted">Aucune.</td></tr>'}</table></div>"""
    return _page("Comptes", body, msg, err)


async def _guard(request: Request, csrf: str):
    if r := require_admin(request, _settings()):
        return r
    if not _csrf_ok(request, csrf):
        return _back(err="Jeton de formulaire invalide : rechargez la page.")
    return None


@router.post("/admin/users")
async def admin_create(request: Request, username: str = Form(...), password: str = Form(...), csrf: str = Form("")):
    if r := await _guard(request, csrf):
        return r
    try:
        users.create_user(username.strip(), password)
    except users.UserError as e:
        return _back(err=str(e))
    return _back(msg=f"Compte « {username.strip()} » créé. Attribuez-lui ses droits.")


@router.post("/admin/users/{username}/grants")
async def admin_grants(request: Request, username: str):
    form = await request.form()
    if r := await _guard(request, form.get("csrf", "")):
        return r
    u = users.get_user(username)
    if not u:
        return _back(err="Compte introuvable.")
    if u["is_admin"]:
        return _back(err="L'admin a tous les droits ; rien à régler.")
    users.set_grants(username, {t.id: form.get(f"g_{t.id}") or None for t in TOOLS})
    return _back(msg=f"Droits de « {username} » enregistrés.")


@router.post("/admin/users/{username}/password")
async def admin_password(request: Request, username: str, password: str = Form(...), csrf: str = Form("")):
    if r := await _guard(request, csrf):
        return r
    me = current_user(request, _settings().SESSION_SECRET)["username"]
    try:
        users.set_password(username, password)
    except users.UserError as e:
        return _back(err=str(e))
    if username != me:
        return _back(msg=f"Mot de passe de « {username} » changé ; ses sessions ouvertes sont fermées.")
    # L'admin a changé SON mot de passe : sa version a bougé, on lui réémet un badge valide.
    resp = _back(msg="Votre mot de passe est changé ; vos autres appareils sont déconnectés.")
    set_session_cookie(resp, users.get_user(username), _settings().SESSION_SECRET)
    return resp


@router.post("/admin/users/{username}/revoke")
async def admin_revoke(request: Request, username: str, csrf: str = Form("")):
    if r := await _guard(request, csrf):
        return r
    users.revoke_sessions(username)
    return _back(msg=f"« {username} » est déconnecté de tous ses appareils.")


@router.post("/admin/users/{username}/active")
async def admin_active(request: Request, username: str, active: str = Form(...), csrf: str = Form("")):
    if r := await _guard(request, csrf):
        return r
    if username == current_user(request, _settings().SESSION_SECRET)["username"]:
        return _back(err="Vous ne pouvez pas désactiver votre propre compte.")
    users.set_active(username, active == "1")
    return _back(msg=f"« {username} » {'réactivé' if active == '1' else 'désactivé'}.")


# ── Mon compte ────────────────────────────────────────────────────────────────

@router.get("/account", response_class=HTMLResponse)
async def account(request: Request, msg: str = "", err: str = ""):
    user = current_user(request, _settings().SESSION_SECRET)
    if not user:
        return redirect_to_login("/account")
    body = f"""<div class="card"><p><span class="user">{_e(user["username"])}</span></p>
<p class="muted" style="margin:.4rem 0 1rem">Changer le mot de passe déconnecte vos autres appareils.</p>
<form method="POST" action="/account/password" style="display:grid;gap:.6rem;max-width:340px">
<input type="hidden" name="csrf" value="{_csrf(request)}">
<input type="password" name="current" placeholder="mot de passe actuel" autocomplete="current-password" required>
<input type="password" name="new" placeholder="nouveau ({users.MIN_PASSWORD} car. min.)" minlength="{users.MIN_PASSWORD}" autocomplete="new-password" required>
<input type="password" name="confirm" placeholder="confirmer" autocomplete="new-password" required>
<button type="submit">Changer mon mot de passe</button></form></div>"""
    return _page("Mon compte", body, msg, err)


@router.post("/account/password")
async def account_password(request: Request, current: str = Form(...), new: str = Form(...),
                           confirm: str = Form(...), csrf: str = Form("")):
    user = current_user(request, _settings().SESSION_SECRET)
    if not user:
        return redirect_to_login("/account")

    def back(**kw):
        from urllib.parse import urlencode
        return RedirectResponse("/account?" + urlencode(kw), status_code=303)

    if not _csrf_ok(request, csrf):
        return back(err="Jeton de formulaire invalide : rechargez la page.")
    if not users.check_password(current, user["pw_hash"]):
        return back(err="Mot de passe actuel incorrect.")
    if new != confirm:
        return back(err="Les deux saisies du nouveau mot de passe diffèrent.")
    try:
        users.set_password(user["username"], new)
    except users.UserError as e:
        return back(err=str(e))
    resp = back(msg="Mot de passe changé ; vos autres appareils sont déconnectés.")
    set_session_cookie(resp, users.get_user(user["username"]), _settings().SESSION_SECRET)
    return resp
