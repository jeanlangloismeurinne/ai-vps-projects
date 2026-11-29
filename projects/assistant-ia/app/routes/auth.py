"""
Contrôle d'accès des pages : on demande au hub (`homepage:8000/auth/verify`) si le porteur du
cookie hub_session a le droit d'entrer ici. Le hub tient les comptes et les droits par outil
(projects/hub/app/access.py) ; cette appli ne juge plus elle-même — une signature valide ne
suffit plus, puisque d'autres comptes que l'admin existent.

Hub injoignable → refus (on ne laisse pas passer faute de pouvoir vérifier).
Les routes publiques (webhooks Slack, deploy-complete) n'appellent pas `require_auth` : inchangées.
"""
import httpx
from fastapi import HTTPException, Request

COOKIE_NAME = "hub_session"
LOGIN_URL = "https://jlmvpscode.duckdns.org/login"
HUB_VERIFY_URL = "http://homepage:8000/auth/verify"


class HubAuthRequired(Exception):
    def __init__(self, next_url: str = ""):
        self.next_url = next_url


async def require_auth(request: Request) -> None:
    value = request.cookies.get(COOKIE_NAME, "")
    if not value:
        raise HubAuthRequired(str(request.url))
    uri = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(HUB_VERIFY_URL, cookies={COOKIE_NAME: value}, follow_redirects=False, headers={
                "X-Forwarded-Host": request.headers.get("host", ""),
                "X-Forwarded-Uri": uri,
                "X-Forwarded-Method": request.method,
            })
    except httpx.HTTPError:
        raise HTTPException(503, "Contrôle d'accès indisponible (hub injoignable).")
    if r.status_code == 200:
        return
    if r.status_code == 403:
        raise HTTPException(403, "Votre compte n'a pas accès à cet outil.")
    raise HubAuthRequired(str(request.url))
