"""
Contrôle d'accès des pages : on demande au hub (`homepage:8000/auth/verify`) si le porteur du
cookie hub_session a le droit d'entrer ici. Le hub tient les comptes et les droits par outil
(projects/hub/app/access.py) ; une signature valide ne suffit plus, puisque d'autres comptes
que l'admin existent. Hub injoignable → refus.
"""
import httpx
from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

COOKIE_NAME = "hub_session"
LOGIN_URL = "https://jlmvpscode.duckdns.org/login"
HUB_VERIFY_URL = "http://homepage:8000/auth/verify"


def redirect_to_login(next_url: str = "") -> RedirectResponse:
    dest = LOGIN_URL
    if next_url:
        dest += f"?next={next_url}"
    return RedirectResponse(dest, status_code=302)


async def hub_gate(request: Request) -> Response | None:
    """None = entrer ; sinon la réponse de refus (login, 403, 503)."""
    value = request.cookies.get(COOKIE_NAME, "")
    if not value:
        return redirect_to_login(str(request.url))
    uri = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(HUB_VERIFY_URL, cookies={COOKIE_NAME: value}, follow_redirects=False, headers={
                "X-Forwarded-Host": request.headers.get("host", ""),
                "X-Forwarded-Uri": uri,
                "X-Forwarded-Method": request.method,
            })
    except httpx.HTTPError:
        return HTMLResponse("Contrôle d'accès indisponible (hub injoignable).", status_code=503)
    if r.status_code == 200:
        return None
    if r.status_code == 403:
        return HTMLResponse("Votre compte n'a pas accès à cet outil.", status_code=403)
    return redirect_to_login(str(request.url))
