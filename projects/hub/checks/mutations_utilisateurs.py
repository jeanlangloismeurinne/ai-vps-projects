#!/usr/bin/env python3
"""Mutations de check_utilisateurs.py : chaque garde cassée doit faire rougir l'assert nommé.
Lancer depuis le VPS : python3 projects/hub/checks/mutations_comptes.py (image hub-homepage:latest requise).
"""
import os, shutil, subprocess, sys, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W=os.path.join(tempfile.gettempdir(), "hub-mutations-utilisateurs")
M=[
 ("version de session ignorée","app/auth.py",'or user["session_version"] != parsed[1]',"","C8"),
 ("lecture couvre l'action","app/access.py",'return level == "write" or (level == "read" and needed == "read")','return level in ("read","write")',"C3"),
 ("préfixe non segmenté","app/access.py",'return path == prefix or path.startswith(prefix + "/")','return path.startswith(prefix)',"C3"),
 ("pages internes ouvertes","app/auth.py",'    if not user["is_admin"]:\n        return forbidden_page()\n',"","C6"),
 ("CSRF admin non vérifié","app/admin.py",'return bool(request.cookies.get(COOKIE_NAME)) and hmac.compare_digest(_csrf(request), token or "")',"return True","C2"),
 ("mot de passe sans révocation","app/users.py","pw_changed_at = ?, session_version = session_version + 1 WHERE","pw_changed_at = ? WHERE","C8"),
 ("fichiers techniques en écriture","app/access.py",'if readable and needed == "read" and any(_under(path, p) for p in HOST_ASSETS','if readable and any(_under(path, p) for p in HOST_ASSETS',"C3"),
 ("auto-désactivation","app/admin.py",'    if username == current_user(request, _settings().SESSION_SECRET)["username"]:\n        return _back(err="Vous ne pouvez pas désactiver votre propre compte.")\n',"","C9"),
 ("compte désactivé admis","app/auth.py",'if not user or not user["active"] or','if not user or',"C9"),
 ("accueil non filtré","app/main.py","        if t is not None and t not in tools:\n            continue\n","","C7"),
 ("api renvoyée vers la page","app/access.py",' and not _under(path, "/api"):',':',"C3"),
]
fails = 0
for name,f,old,new,exp in M:
    if os.path.exists(W): shutil.rmtree(W)
    shutil.copytree(ROOT,W,ignore=shutil.ignore_patterns("__pycache__"))
    p=os.path.join(W,f); s=open(p).read()
    assert s.count(old)==1,(name,s.count(old)); open(p,"w").write(s.replace(old,new))
    r=subprocess.run(["docker","run","--rm","-v",f"{W}:/w","-w","/w","-e","PYTHONDONTWRITEBYTECODE=1","-e","WEB_USERNAME=u","-e","WEB_PASSWORD=p","-e","SESSION_SECRET=s","-e","USERS_DB=/tmp/c.db","hub-homepage:latest","python","checks/check_utilisateurs.py"],capture_output=True,text=True)
    out=(r.stdout+r.stderr).strip().splitlines()
    last=[l for l in out if "AssertionError" in l or l.startswith("OK")]
    red = r.returncode != 0 and any(f"{exp} :" in l for l in last)
    fails += not red
    print(f"{'ROUGE' if red else 'ÉCHEC'} [{name}] attendu {exp} → {last[-1] if last else out[-1]}")
print(f"négatif {len(M) - fails}/{len(M)}")
sys.exit(1 if fails else 0)

