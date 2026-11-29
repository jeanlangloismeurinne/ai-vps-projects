"""
Auth partagée hub — cookie hub_session signé (itsdangerous).

Le cookie porte [identifiant, version de session]. Il n'est qu'un badge : la validité se juge en
base à chaque requête (compte actif, version courante). Les applis filles ne lisent plus le cookie
elles-mêmes, elles demandent au hub (`/auth/verify`, cf. app/access.py).
Un ancien cookie (identifiant seul, d'avant les comptes) vaut version 0.
"""
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app import users

COOKIE_NAME = "hub_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 jours


def _signer(secret: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(secret, salt="hub-auth")


def make_cookie_value(username: str, secret: str, version: int | None = None) -> str:
    if version is None:
        u = users.get_user(username)
        version = u["session_version"] if u else 0
    return _signer(secret).dumps([username, version])


def verify_cookie(value: str, secret: str) -> tuple[str, int] | None:
    """Retourne (identifiant, version) si la signature est valide, None sinon."""
    try:
        data = _signer(secret).loads(value, max_age=COOKIE_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    if isinstance(data, str):
        return data, 0
    if isinstance(data, list) and len(data) == 2 and isinstance(data[0], str) and isinstance(data[1], int):
        return data[0], data[1]
    return None


def current_user(request: Request, secret: str) -> dict | None:
    value = request.cookies.get(COOKIE_NAME)
    if not value or not (parsed := verify_cookie(value, secret)):
        return None
    user = users.get_user(parsed[0])
    if not user or not user["active"] or user["session_version"] != parsed[1]:
        return None
    return user


def get_session(request: Request, secret: str) -> str | None:
    user = current_user(request, secret)
    return user["username"] if user else None


def set_session_cookie(response, user: dict, secret: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        make_cookie_value(user["username"], secret, user["session_version"]),
        max_age=COOKIE_MAX_AGE,
        domain=".jlmvpscode.duckdns.org",
        httponly=True,
        secure=True,
        samesite="lax",
    )


def redirect_to_login(next_url: str = "") -> RedirectResponse:
    dest = "/login"
    if next_url:
        dest += f"?next={next_url}"
    return RedirectResponse(dest, status_code=302)


def forbidden_page() -> HTMLResponse:
    return HTMLResponse(
        '<!DOCTYPE html><html lang="fr"><meta charset="UTF-8"><title>Accès refusé</title>'
        '<body style="font-family:system-ui;background:#0f1117;color:#e8e8ea;display:flex;align-items:center;'
        'justify-content:center;min-height:100vh;margin:0"><div style="text-align:center">'
        '<h1 style="font-size:1.3rem">🚫 Accès refusé</h1>'
        '<p style="color:#888;margin:1rem 0">Votre compte n\'a pas accès à cette page.</p>'
        '<a href="https://jlmvpscode.duckdns.org/" style="color:#4f6ef7">← Retour à l\'accueil</a>'
        '</div></body></html>', status_code=403)


def require_admin(request: Request, settings):
    """Pages internes du hub (tickets, pilotage, newsletter, Gmail, administration) : admin seul.
    Renvoie une réponse de refus, ou None."""
    user = current_user(request, settings.SESSION_SECRET)
    if not user:
        return redirect_to_login(str(request.url.path))
    if not user["is_admin"]:
        return forbidden_page()
    return None
