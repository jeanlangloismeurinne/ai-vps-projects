"""
Comptes du hub — SQLite sur le volume `hub-data` (/data), hors du repo.

Le hub est le seul gardien des identités : les applis filles ne voient qu'un cookie signé
et demandent au hub (/auth/verify) si le porteur a le droit d'entrer.

- Mots de passe : scrypt (stdlib), jamais stockés en clair.
- `session_version` : inscrite dans le cookie ; l'incrémenter (changement de mot de passe,
  désactivation, « déconnecter partout ») invalide tous les cookies émis avant.
- Le premier démarrage crée l'admin à partir de WEB_USERNAME / WEB_PASSWORD. Ensuite la base fait
  foi : WEB_PASSWORD ne sert plus qu'à ce semis.

Récupération en cas de perte du mot de passe admin (pas de système de récupération en ligne) :
    docker exec -it homepage python -m app.users set-password jeanlm
"""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.environ.get("USERS_DB", "/data/hub-users.db"))
USERNAME_RE = re.compile(r"^[a-z0-9._-]{2,32}$")
MIN_PASSWORD = 10
LEVELS = ("read", "write")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username        TEXT PRIMARY KEY,
    pw_hash         TEXT NOT NULL,
    is_admin        INTEGER NOT NULL DEFAULT 0,
    active          INTEGER NOT NULL DEFAULT 1,
    session_version INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL,
    pw_changed_at   TEXT,
    last_login_at   TEXT
);
CREATE TABLE IF NOT EXISTS grants (
    username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
    tool     TEXT NOT NULL,
    level    TEXT NOT NULL CHECK (level IN ('read', 'write')),
    PRIMARY KEY (username, tool)
);
CREATE TABLE IF NOT EXISTS login_log (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    at       TEXT NOT NULL,
    username TEXT NOT NULL,
    ip       TEXT NOT NULL,
    ok       INTEGER NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def _db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


# ── Mots de passe ─────────────────────────────────────────────────────────────

_N, _R, _P = 2 ** 14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${h.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, h = stored.split("$")
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(got.hex(), h)
    except (ValueError, TypeError):
        return False


# Haché factice : un identifiant inconnu coûte le même temps qu'un mauvais mot de passe.
_DUMMY_HASH = hash_password(secrets.token_hex(8))


def password_problem(password: str) -> str | None:
    if len(password) < MIN_PASSWORD:
        return f"Le mot de passe doit faire au moins {MIN_PASSWORD} caractères."
    return None


# ── Schéma et semis ───────────────────────────────────────────────────────────

def init(admin_username: str, admin_password: str) -> None:
    """Crée le schéma ; à la toute première exécution, crée l'admin depuis l'environnement."""
    with _db() as con:
        con.executescript(_SCHEMA)
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            con.execute(
                "INSERT INTO users (username, pw_hash, is_admin, created_at, pw_changed_at) VALUES (?, ?, 1, ?, ?)",
                (admin_username, hash_password(admin_password), _now(), _now()),
            )


# ── Lecture ───────────────────────────────────────────────────────────────────

def get_user(username: str) -> dict | None:
    with _db() as con:
        row = con.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            return None
        user = dict(row)
        user["grants"] = {g["tool"]: g["level"] for g in
                          con.execute("SELECT tool, level FROM grants WHERE username = ?", (username,))}
        return user


def list_users() -> list[dict]:
    with _db() as con:
        names = [r[0] for r in con.execute("SELECT username FROM users ORDER BY is_admin DESC, username")]
    return [get_user(n) for n in names]


def login_log(limit: int = 50) -> list[dict]:
    with _db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM login_log ORDER BY id DESC LIMIT ?", (limit,))]


# ── Authentification ──────────────────────────────────────────────────────────

def authenticate(username: str, password: str, ip: str) -> dict | None:
    """Renvoie l'utilisateur si identifiant + mot de passe + compte actif ; journalise la tentative."""
    user = get_user(username)
    ok = check_password(password, user["pw_hash"] if user else _DUMMY_HASH) and bool(user and user["active"])
    with _db() as con:
        con.execute("INSERT INTO login_log (at, username, ip, ok) VALUES (?, ?, ?, ?)",
                    (_now(), username[:64], ip[:64], int(ok)))
        con.execute("DELETE FROM login_log WHERE id <= (SELECT MAX(id) FROM login_log) - 2000")
        if ok:
            con.execute("UPDATE users SET last_login_at = ? WHERE username = ?", (_now(), username))
    return user if ok else None


# ── Écritures (admin) ─────────────────────────────────────────────────────────

class UserError(ValueError):
    pass


def create_user(username: str, password: str) -> None:
    if not USERNAME_RE.match(username):
        raise UserError("Identifiant : 2 à 32 caractères parmi a-z, 0-9, « . », « _ », « - ».")
    if p := password_problem(password):
        raise UserError(p)
    with _db() as con:
        if con.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            raise UserError(f"Le compte « {username} » existe déjà.")
        con.execute("INSERT INTO users (username, pw_hash, created_at, pw_changed_at) VALUES (?, ?, ?, ?)",
                    (username, hash_password(password), _now(), _now()))


def set_password(username: str, password: str) -> None:
    """Change le mot de passe ET invalide toutes les sessions ouvertes de ce compte."""
    if p := password_problem(password):
        raise UserError(p)
    with _db() as con:
        cur = con.execute(
            "UPDATE users SET pw_hash = ?, pw_changed_at = ?, session_version = session_version + 1 WHERE username = ?",
            (hash_password(password), _now(), username))
        if cur.rowcount == 0:
            raise UserError(f"Compte « {username} » introuvable.")


def set_active(username: str, active: bool) -> None:
    with _db() as con:
        con.execute("UPDATE users SET active = ?, session_version = session_version + 1 WHERE username = ?",
                    (int(active), username))


def revoke_sessions(username: str) -> None:
    with _db() as con:
        con.execute("UPDATE users SET session_version = session_version + 1 WHERE username = ?", (username,))


def set_grants(username: str, grants: dict[str, str | None]) -> None:
    """`grants` : outil → 'read' | 'write' | None (retiré). Remplace l'ensemble des droits du compte."""
    with _db() as con:
        con.execute("DELETE FROM grants WHERE username = ?", (username,))
        for tool, level in grants.items():
            if level in LEVELS:
                con.execute("INSERT INTO grants (username, tool, level) VALUES (?, ?, ?)", (username, tool, level))


# ── CLI de secours ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import getpass
    import sys
    if len(sys.argv) != 3 or sys.argv[1] != "set-password":
        sys.exit("usage : python -m app.users set-password <identifiant>")
    pw = getpass.getpass("Nouveau mot de passe : ")
    if pw != getpass.getpass("Confirmer : "):
        sys.exit("Les deux saisies diffèrent.")
    set_password(sys.argv[2], pw)
    print(f"Mot de passe de « {sys.argv[2]} » changé ; ses sessions ouvertes sont révoquées.")
