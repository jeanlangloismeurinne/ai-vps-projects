from urllib.parse import quote, urlsplit
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic_settings import BaseSettings
from app.auth import (
    COOKIE_NAME,
    get_session, current_user, set_session_cookie, redirect_to_login, forbidden_page,
)
from app import users
from app.access import decide, visible_tools
from app.tickets import router as tickets_router
from app.roadmap import router as roadmap_router
from app.nuit import router as nuit_router
from app.newsletter import router as newsletter_router
from app.gmail import router as gmail_router
from app.admin import router as admin_router


class Settings(BaseSettings):
    WEB_USERNAME: str
    WEB_PASSWORD: str
    SESSION_SECRET: str

    # Newsletter — le Hub appelle le service newsletter-summary /api/* sur le réseau Docker.
    NEWSLETTER_URL: str = "http://newsletter-summary:8000"
    NEWSLETTER_API_TOKEN: str = ""   # = HUB_API_TOKEN du service newsletter-summary

    class Config:
        env_file = ".env"


settings = Settings()
# WEB_USERNAME / WEB_PASSWORD ne servent qu'à créer l'admin au tout premier démarrage (app/users.py).
users.init(settings.WEB_USERNAME, settings.WEB_PASSWORD)
app = FastAPI(docs_url=None, redoc_url=None)
app.include_router(tickets_router)
app.include_router(roadmap_router)
app.include_router(nuit_router)
app.include_router(newsletter_router)
app.include_router(gmail_router)
app.include_router(admin_router)

# ── Services ──────────────────────────────────────────────────────────────────
SERVICES = [
    {
        "id": "assistant",
        "tool": "assistant",
        "emoji": "🤖",
        "name": "Assistant IA",
        "desc": "Journal quotidien · Kanban · Commandes Slack",
        "url": "https://assistant.jlmvpscode.duckdns.org/",
        "color": "#4f6ef7",
    },
    {
        "id": "bank",
        "tool": "bank",
        "emoji": "🏦",
        "name": "Bank Review",
        "desc": "Analyse de relevés bancaires · Suivi budget",
        "url": "https://bank.jlmvpscode.duckdns.org/",
        "color": "#2da862",
    },
    {
        "id": "ev-prices",
        "tool": "ev-prices",
        "emoji": "⚡",
        "name": "EV Prices",
        "desc": "Suivi des prix véhicules électriques · 14 constructeurs",
        "url": "https://ev.jlmvpscode.duckdns.org/",
        "color": "#f59e0b",
    },
    {
        "id": "portfolio",
        "tool": "portfolio",
        "emoji": "📈",
        "name": "Portfolio Tracker",
        "desc": "Suivi investissement long terme · Agents IA · 3 régimes d'analyse",
        "url": "https://portfolio.jlmvpscode.duckdns.org/",
        "color": "#7c3aed",
    },
    {
        "id": "exploration-science",
        "tool": "explorer",
        "emoji": "🔭",
        "name": "Explorateur de systèmes",
        "desc": "Outil pédagogique 3D · Starlink, ciel bleu · Prototype Phase 0",
        "url": "https://explorer.jlmvpscode.duckdns.org/",
        "color": "#14b8a6",
    },
    {
        # Carte des comptes qui n'ont que Nasdaq ; l'admin passe par la carte Portfolio.
        "id": "portfolio-nasdaq",
        "tool": "portfolio-nasdaq",
        "emoji": "📊",
        "name": "Nasdaq",
        "desc": "Grandes valeurs du Nasdaq · Probabilités · Valorisation",
        "url": "https://portfolio.jlmvpscode.duckdns.org/nasdaq",
        "color": "#7c3aed",
    },
    {
        "id": "newsletter",
        "emoji": "📬",
        "name": "Newsletter Summary",
        "desc": "Résumés des newsletters (KB) · Alias de mails (résumé à la demande) · Éditeur de prompt",
        "url": "/newsletter",
        "color": "#0ea5e9",
    },
    {
        "id": "tickets",
        "emoji": "🎫",
        "name": "Tickets",
        "desc": "Gestion des bugs, features & suggestions · Upload de specs",
        "url": "/tickets",
        "color": "#e11d48",
    },
]

# ── Templates ─────────────────────────────────────────────────────────────────

def _base(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f1117; color: #e8e8ea; min-height: 100vh; }}
  a {{ color: inherit; text-decoration: none; }}
</style>
</head>
<body>{body}</body>
</html>"""


def _login_page(error: str = "") -> str:
    err = f'<p class="error">{error}</p>' if error else ""
    return _base("Connexion", f"""
<style>
  .wrap {{ display:flex; align-items:center; justify-content:center; min-height:100vh; padding:1rem; }}
  .card {{ background:#1a1d27; border:1px solid #2a2d3a; border-radius:16px; padding:2.5rem 2rem; width:100%; max-width:360px; }}
  h1 {{ font-size:1.5rem; text-align:center; margin-bottom:2rem; }}
  .field {{ margin-bottom:1rem; }}
  label {{ display:block; font-size:.8rem; color:#888; margin-bottom:.4rem; letter-spacing:.05em; text-transform:uppercase; }}
  input {{ width:100%; background:#0f1117; border:1px solid #2a2d3a; border-radius:8px; padding:.7rem 1rem;
           color:#e8e8ea; font-size:.95rem; outline:none; }}
  input:focus {{ border-color:#4f6ef7; }}
  button {{ width:100%; background:#4f6ef7; color:#fff; border:none; border-radius:8px;
             padding:.8rem; font-size:1rem; font-weight:600; cursor:pointer; margin-top:.5rem; }}
  button:hover {{ background:#3a57d4; }}
  .error {{ color:#ff6b6b; font-size:.85rem; text-align:center; margin-bottom:1rem; }}
</style>
<div class="wrap">
  <div class="card">
    <h1>🔐 Connexion</h1>
    {err}
    <form method="POST" action="/login">
      <input type="hidden" name="next" id="next-field">
      <div class="field">
        <label>Identifiant</label>
        <input type="text" name="username" autofocus autocomplete="username">
      </div>
      <div class="field">
        <label>Mot de passe</label>
        <input type="password" name="password" autocomplete="current-password">
      </div>
      <button type="submit">Se connecter</button>
    </form>
  </div>
</div>
<script>
  const p = new URLSearchParams(location.search);
  if (p.get('next')) document.getElementById('next-field').value = p.get('next');
</script>""")


def _cards_for(user: dict) -> list[dict]:
    """Pages internes du hub (sans `tool`) : admin seul. Nasdaq seul : masqué si Portfolio entier."""
    tools = visible_tools(user)
    out = []
    for s in SERVICES:
        t = s.get("tool")
        if t is None and not user["is_admin"]:
            continue
        if t is not None and t not in tools:
            continue
        if t == "portfolio-nasdaq" and "portfolio" in tools:
            continue
        out.append(s)
    if user["is_admin"]:
        out.append({"emoji": "👥", "name": "Comptes", "desc": "Utilisateurs · Droits par outil · Journal des connexions",
                    "url": "/admin/users", "color": "#64748b"})
    return out


def _homepage(user: dict) -> str:
    import html as _h
    cards = ""
    for s in _cards_for(user):
        cards += f"""
        <a href="{s['url']}" class="card" style="--accent:{s['color']}">
          <div class="icon">{s['emoji']}</div>
          <div class="info">
            <div class="name">{s['name']}</div>
            <div class="desc">{s['desc']}</div>
          </div>
          <div class="arrow">→</div>
        </a>"""

    return _base("Hub — JLM VPS", f"""
<style>
  header {{ padding:2rem 1.5rem 1rem; border-bottom:1px solid #1e2130; }}
  header h1 {{ font-size:1.1rem; font-weight:600; color:#aaa; }}
  header .logout {{ float:right; color:#555; font-size:.85rem; }}
  header .logout:hover {{ color:#e8e8ea; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr));
           gap:1rem; padding:2rem 1.5rem; max-width:900px; margin:0 auto; }}
  .card {{ display:flex; align-items:center; gap:1rem; background:#1a1d27;
           border:1px solid #2a2d3a; border-radius:14px; padding:1.25rem 1.5rem;
           transition:border-color .2s, transform .15s; cursor:pointer;
           border-top:3px solid var(--accent); }}
  .card:hover {{ border-color:var(--accent); transform:translateY(-2px); }}
  .icon {{ font-size:2.2rem; flex-shrink:0; }}
  .info {{ flex:1; }}
  .name {{ font-size:1rem; font-weight:600; margin-bottom:.2rem; }}
  .desc {{ font-size:.8rem; color:#888; }}
  .arrow {{ color:#444; font-size:1.2rem; transition:color .2s; }}
  .card:hover .arrow {{ color:var(--accent); }}
</style>
<header>
  <h1>JLM VPS</h1>
  <a href="/logout" class="logout">Déconnexion</a>
  <a href="/account" class="logout" style="margin-right:1.2rem">{_h.escape(user["username"])} · mon compte</a>
</header>
<div class="grid">{cards}</div>""")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    user = current_user(request, settings.SESSION_SECRET)
    if not user:
        return redirect_to_login()
    return HTMLResponse(_homepage(user))


HUB_DOMAIN = "jlmvpscode.duckdns.org"
HUB_LOGIN_URL = f"https://{HUB_DOMAIN}/login"


def _safe_next(next_url: str) -> str:
    """Destination après login : chemin local du hub, ou URL d'un sous-domaine du hub
    (http accepté : ev-prices envoie son `request.url` vu derrière le proxy).
    Tout le reste (autre domaine, `//evil`, autre schéma) retombe sur « / » — pas de redirection ouverte."""
    if next_url.startswith("/") and not next_url.startswith("//") and "\\" not in next_url:
        return next_url
    u = urlsplit(next_url)
    if u.scheme in ("http", "https") and (u.hostname == HUB_DOMAIN or (u.hostname or "").endswith("." + HUB_DOMAIN)):
        return next_url
    return "/"


@app.get("/auth/verify")
async def auth_verify(request: Request):
    """Point de contrôle unique des applis filles.

    - forwardAuth Traefik (portfolio, explorer) : Traefik pose X-Forwarded-Host/Uri/Method.
    - appel serveur à serveur (assistant-ia, ev-prices) : l'appli pose les mêmes en-têtes et
      relaie le cookie du navigateur.
    200 = entrer (avec X-Hub-User) ; 302 = vers le login, ou vers la page ouverte du même domaine ;
    403 = connecté mais sans droit. Décision : app/access.py, relue en base à chaque requête."""
    h = request.headers
    host, uri, method = h.get("x-forwarded-host", ""), h.get("x-forwarded-uri", "/"), h.get("x-forwarded-method", "GET")
    user = current_user(request, settings.SESSION_SECRET)
    if not user:
        origin = f"{h.get('x-forwarded-proto', 'https')}://{host}{uri}"
        return RedirectResponse(f"{HUB_LOGIN_URL}?next={quote(origin, safe='')}", status_code=302)
    d = decide(user, host, uri, method)
    if d.allow:
        return Response(status_code=200, headers={"X-Hub-User": user["username"]})
    if d.redirect:
        return RedirectResponse(f"https://{host.split(':', 1)[0]}{d.redirect}", status_code=302)
    return forbidden_page()


@app.get("/login", response_class=HTMLResponse)
async def login_get(request: Request):
    if get_session(request, settings.SESSION_SECRET):
        return RedirectResponse(_safe_next(request.query_params.get("next", "")), 302)
    return HTMLResponse(_login_page())


_LOGIN_FAILS: dict[str, list[float]] = {}
LOGIN_MAX_FAILS, LOGIN_WINDOW_S = 5, 600


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return (fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")) or "?"


def _login_blocked(ip: str, now: float | None = None) -> bool:
    import time as _t
    now = now or _t.time()
    fails = [t for t in _LOGIN_FAILS.get(ip, []) if now - t < LOGIN_WINDOW_S]
    _LOGIN_FAILS[ip] = fails
    return len(fails) >= LOGIN_MAX_FAILS


@app.post("/login")
async def login_post(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    next: str = Form(default=""),
):
    ip = _client_ip(request)
    if _login_blocked(ip):
        return HTMLResponse(_login_page("Trop de tentatives : réessayez dans quelques minutes."), status_code=429)
    user = users.authenticate(username.strip(), password, ip)
    if not user:
        import time as _t
        _LOGIN_FAILS.setdefault(ip, []).append(_t.time())
        return HTMLResponse(_login_page("Identifiant ou mot de passe incorrect."), status_code=401)
    _LOGIN_FAILS.pop(ip, None)

    response = RedirectResponse(_safe_next(next), status_code=302)
    set_session_cookie(response, user, settings.SESSION_SECRET)
    return response


@app.get("/logout")
async def logout():
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie(COOKIE_NAME, domain=".jlmvpscode.duckdns.org")
    return response
