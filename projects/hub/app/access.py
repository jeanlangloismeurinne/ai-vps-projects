"""
Catalogue des outils et décision d'accès — le SEUL endroit où l'on dit qui entre où.

Un outil = un domaine + des préfixes de chemin. Deux niveaux par outil :
  - read  : méthodes sans effet (GET, HEAD, OPTIONS) ;
  - write : tout le reste (lancer un calcul, modifier une liste…).
L'admin a tout, implicitement. Un compte non admin n'a que ce que la grille lui donne.

La décision est prise à CHAQUE requête à partir de la base : un droit retiré s'applique au clic
suivant, rien n'est figé dans le cookie.
"""
from dataclasses import dataclass, field

DOMAIN = "jlmvpscode.duckdns.org"
READ_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True)
class Tool:
    id: str
    name: str
    host: str
    prefixes: tuple[str, ...] = ("/",)
    landing: str = "/"
    # False : l'appli a son propre login (Bank Review) — le droit n'affiche que la carte d'accueil.
    enforced: bool = True
    note: str = ""


TOOLS: tuple[Tool, ...] = (
    Tool("assistant", "Assistant IA", f"assistant.{DOMAIN}"),
    Tool("portfolio", "Portfolio Tracker — tout", f"portfolio.{DOMAIN}"),
    Tool("portfolio-nasdaq", "Portfolio Tracker — Nasdaq seul", f"portfolio.{DOMAIN}",
         prefixes=("/nasdaq", "/api/nasdaq"), landing="/nasdaq",
         note="les pages Nasdaq et leurs données ; le reste du portefeuille reste fermé"),
    Tool("explorer", "Explorateur de systèmes", f"explorer.{DOMAIN}"),
    Tool("ev-prices", "EV Prices", f"ev.{DOMAIN}"),
    Tool("bank", "Bank Review", f"bank.{DOMAIN}", enforced=False,
         note="login propre à l'appli : ce droit n'affiche que la carte d'accueil"),
)
TOOLS_BY_ID = {t.id: t for t in TOOLS}

# Fichiers techniques d'un domaine (code de l'interface, icônes) : servis à quiconque a au moins
# un droit de lecture sur ce domaine. Ils ne contiennent aucune donnée — les données passent par /api.
HOST_ASSETS: dict[str, tuple[str, ...]] = {
    f"portfolio.{DOMAIN}": ("/_next", "/favicon.ico", "/feedback-widget.js", "/ux"),
}


def _under(path: str, prefix: str) -> bool:
    """Préfixe par segment : `/nasdaq` couvre `/nasdaq` et `/nasdaq/x`, pas `/nasdaqfoo`."""
    if prefix == "/":
        return True
    return path == prefix or path.startswith(prefix + "/")


def _covers(level: str | None, needed: str) -> bool:
    return level == "write" or (level == "read" and needed == "read")


@dataclass
class Decision:
    allow: bool
    redirect: str | None = None   # page refusée mais un autre outil du domaine est ouvert → y aller
    reason: str = ""
    tools: list[str] = field(default_factory=list)


def decide(user: dict, host: str, uri: str, method: str) -> Decision:
    """`user` : ligne de `users.get_user` (active, avec `grants`). `uri` peut porter une query string."""
    if user.get("is_admin"):
        return Decision(True, reason="admin")
    path = uri.split("?", 1)[0] or "/"
    host = host.split(":", 1)[0].lower()
    needed = "read" if method.upper() in READ_METHODS else "write"
    grants = user.get("grants") or {}
    host_tools = [t for t in TOOLS if t.host == host and t.enforced]

    for t in host_tools:
        if any(_under(path, p) for p in t.prefixes) and _covers(grants.get(t.id), needed):
            return Decision(True, reason=f"{t.id}:{grants[t.id]}", tools=[t.id])

    readable = [t for t in host_tools if _covers(grants.get(t.id), "read")]
    if readable and needed == "read" and any(_under(path, p) for p in HOST_ASSETS.get(host, ())):
        return Decision(True, reason="asset")

    # Navigation vers une page fermée d'un domaine où l'on a un outil ouvert : on y renvoie,
    # plutôt qu'un 403 sec. Jamais pour /api (une requête de données reçoit un vrai refus).
    if readable and needed == "read" and not _under(path, "/api"):
        return Decision(False, redirect=readable[0].landing, reason="page fermée")
    return Decision(False, reason="aucun droit" if not readable else f"niveau insuffisant ({needed})")


def visible_tools(user: dict) -> set[str]:
    """Outils dont l'utilisateur voit la carte d'accueil."""
    if user.get("is_admin"):
        return {t.id for t in TOOLS}
    return {tid for tid, lvl in (user.get("grants") or {}).items() if tid in TOOLS_BY_ID and lvl}
