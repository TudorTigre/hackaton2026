"""Conturi și autentificare: trei roluri (user, specialist, admin), parole cu hash, acces pe roluri.

- Parolele nu se salvează niciodată în clar: folosim scrypt (generate_password_hash din Werkzeug),
  un algoritm lent intenționat, ca ghicirea parolelor prin forță brută să fie foarte scumpă.
- După login, sesiunea e golită și recreată (previne „session fixation”).
- Încercările de login sunt limitate cu același token bucket ca asistentul.
"""
import base64
import hashlib
import io
import os
import secrets
from functools import wraps

from flask import abort, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import store

ROLES = {"user": "Atlet", "specialist": "Specialist", "admin": "Admin"}
HOME = {"user": "home", "specialist": "pro", "admin": "admin"}


def init_accounts() -> None:
    with store.db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('user','specialist','admin')), name TEXT NOT NULL,
            spec_id INTEGER, active INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS users_spec ON users(spec_id);
        """)
        # consimțământul dat la înregistrare (GDPR): când a acceptat termenii și prelucrarea datelor de sănătate
        store.ensure_columns(con, [("users", "terms_at", "TEXT"), ("users", "health_at", "TEXT"),
                                   ("users", "email_ok", "TEXT"), ("users", "email_token", "TEXT"),
                                   ("users", "avatar_v", "INTEGER")])
        con.executescript("CREATE TABLE IF NOT EXISTS avatars (user_id INTEGER PRIMARY KEY, data TEXT NOT NULL);")
        # conturile făcute înainte de verificarea emailului rămân valide (n-au primit niciodată un link)
        con.execute("UPDATE users SET email_ok=created WHERE email_ok IS NULL AND email_token IS NULL")


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()[:120]


def create_user(email, password, role, name, verified=False) -> int | None:
    """Contul nou are emailul neconfirmat („-” până primește un link), în afară de conturile demo."""
    if role not in ROLES:
        raise ValueError("rol necunoscut")
    t = store.now().isoformat()
    try:
        with store.db() as con:
            return con.execute(
                "INSERT INTO users(email,pw_hash,role,name,created,email_ok,email_token) VALUES(?,?,?,?,?,?,?) RETURNING id",
                (normalize_email(email), generate_password_hash(password), role, name.strip()[:60],
                 t, t if verified else None, None if verified else "-")).fetchone()[0]
    except store.IntegrityError:
        return None                                    # email deja folosit


# ---------- confirmarea emailului ----------
# Linkul conține un token aleator; în baza de date păstrăm doar hash-ul lui (SHA-256), ca o scurgere
# a bazei să nu permită confirmarea conturilor altora. Prototipul nu trimite emailuri reale:
# linkul apare pe ecran și în log-urile serverului (Vercel → Logs).

def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_email_token(uid) -> str:
    token = secrets.token_urlsafe(24)
    with store.db() as con:
        con.execute("UPDATE users SET email_token=? WHERE id=? AND email_ok IS NULL", (_hash(token), uid))
    return token


def confirm_email(token: str):
    """Confirmă contul căruia îi aparține tokenul. Întoarce utilizatorul sau None (link greșit sau folosit)."""
    if not token or len(token) > 64:
        return None
    with store.db() as con:
        row = con.execute("SELECT id FROM users WHERE email_token=? AND email_ok IS NULL", (_hash(token),)).fetchone()
        if not row:
            return None
        con.execute("UPDATE users SET email_ok=?, email_token=NULL WHERE id=?", (store.now().isoformat(), row["id"]))
    return get_user(row["id"])


# ---------- poza de profil ----------
# Orice imagine (JPEG, PNG, WebP) e redesenată de Pillow: tăiată pătrat, micșorată la 320 px și salvată ca JPEG
# nou. Așa dispar metadatele (EXIF, inclusiv locația GPS a pozei) și orice conținut ascuns în fișier.

AVATAR_PX = 320


def make_avatar(raw: bytes) -> bytes | None:
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 40_000_000                 # „bombe” de decompresie: imagini uriașe, refuzate
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in ("JPEG", "PNG", "WEBP"):
            return None
        img.load()
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        img = ImageOps.fit(img.convert("RGB"), (AVATAR_PX, AVATAR_PX), Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, "JPEG", quality=85, optimize=True)
        return out.getvalue()
    except Exception:                                    # fișier stricat sau care nu e imagine
        return None


def set_avatar(uid, jpeg: bytes | None) -> int:
    """Salvează (sau, cu None, șterge) poza. Întoarce versiunea nouă, folosită în adresa pozei."""
    v = int(store.now().timestamp()) if jpeg else 0
    with store.db() as con:
        con.execute("DELETE FROM avatars WHERE user_id=?", (uid,))
        if jpeg:
            con.execute("INSERT INTO avatars(user_id,data) VALUES(?,?)", (uid, base64.b64encode(jpeg).decode()))
        con.execute("UPDATE users SET avatar_v=? WHERE id=?", (v or None, uid))
        store._changed(con)                              # celelalte copii ale aplicației reîncarcă pozele
    return v


def get_avatar(uid) -> bytes | None:
    with store.db() as con:
        row = con.execute("SELECT data FROM avatars WHERE user_id=?", (uid,)).fetchone()
    return base64.b64decode(row["data"]) if row else None


def spec_avatars() -> dict:
    """spec_id → (user_id, versiune), pentru specialiștii cu poză."""
    with store.db() as con:
        rows = con.execute("SELECT id, spec_id, avatar_v FROM users WHERE spec_id IS NOT NULL AND avatar_v IS NOT NULL")
        return {r["spec_id"]: (r["id"], r["avatar_v"]) for r in rows}


def record_consent(uid, health: bool) -> None:
    t = store.now().isoformat()
    with store.db() as con:
        con.execute("UPDATE users SET terms_at=?, health_at=? WHERE id=?", (t, t if health else None, uid))


def delete_account(user) -> list:
    """Șterge contul și toate datele lui, într-o singură tranzacție (dreptul de ștergere, art. 17 GDPR).
    Pentru un specialist: și profilul public, programările la el, conversațiile și recenziile primite.
    Întoarce atleții ale căror programări viitoare au fost anulate, ca să fie anunțați."""
    uid, me, spec = user["id"], f"u{user['id']}", user.get("spec_id") or -1
    today = store.today().isoformat()
    with store.db() as con:
        affected = [dict(r) for r in con.execute(
            "SELECT owner, day, hour FROM bookings WHERE sid=? AND day>=? AND status='programata'", (spec, today))]
        con.execute("DELETE FROM messages WHERE conv_id IN (SELECT id FROM conversations WHERE user_id=? OR spec_id=?)",
                    (uid, spec))
        con.execute("DELETE FROM conversations WHERE user_id=? OR spec_id=?", (uid, spec))
        con.execute("DELETE FROM reviews WHERE owner=? OR sid=?", (me, spec))
        con.execute("DELETE FROM evaluations WHERE owner=? OR sid=?", (me, spec))
        con.execute("DELETE FROM bookings WHERE owner=? OR sid=?", (me, spec))
        con.execute("DELETE FROM notifications WHERE user_id=?", (uid,))
        con.execute("DELETE FROM avatars WHERE user_id=?", (uid,))
        con.execute("DELETE FROM doc_files WHERE doc_id IN (SELECT id FROM documents WHERE owner=?)", (me,))
        for table in ("documents", "schedules", "chats", "pros"):
            con.execute(f"DELETE FROM {table} WHERE owner=?", (me,))
        con.execute("DELETE FROM users WHERE id=?", (uid,))
        store._changed(con)
    return affected


def authenticate(email, password):
    with store.db() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (normalize_email(email),)).fetchone()
    if not row:
        check_password_hash(generate_password_hash("x"), password)   # același timp de răspuns ca la un cont existent
        return None
    if not check_password_hash(row["pw_hash"], password):
        return None
    return dict(row)


def get_user(uid):
    with store.db() as con:
        row = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return dict(row) if row else None


def user_for_spec(spec_id):
    with store.db() as con:
        row = con.execute("SELECT * FROM users WHERE spec_id=? AND role='specialist'", (spec_id,)).fetchone()
    return dict(row) if row else None


def set_spec(uid, spec_id) -> None:
    with store.db() as con:
        con.execute("UPDATE users SET spec_id=? WHERE id=?", (spec_id, uid))


def set_active(uid, active: bool) -> None:
    with store.db() as con:
        con.execute("UPDATE users SET active=? WHERE id=? AND role!='admin'", (int(active), uid))


def all_users():
    with store.db() as con:
        return [dict(r) for r in con.execute(
            "SELECT id,email,role,name,spec_id,active,created,email_ok,avatar_v FROM users ORDER BY id")]


# ---------- sesiunea ----------

def current_user():
    if "user" not in g:
        uid = session.get("user_id")
        user = get_user(uid) if uid else None
        if user and not user["active"]:                # cont suspendat de admin: ieșire forțată
            session.pop("user_id", None)
            user = None
        g.user = user
    return g.user


def owner() -> str:
    """Cheia sub care salvăm datele: contul („u12”) sau, pentru vizitatori, un id anonim din cookie."""
    user = current_user()
    if user:
        return f"u{user['id']}"
    if "uid" not in session:
        session["uid"] = secrets.token_hex(12)
        session.permanent = True
    return session["uid"]


def login(user) -> None:
    keep = {k: session[k] for k in ("seen_quiz", "quiz") if k in session}
    session.clear()                                    # sesiune nouă după autentificare
    session.update(keep)
    session["user_id"] = user["id"]
    session.permanent = True
    g.user = user


def logout() -> None:
    keep = {k: session[k] for k in ("seen_quiz",) if k in session}
    session.clear()
    session.update(keep)
    g.pop("user", None)


def safe_next(url: str | None) -> str | None:
    """Acceptăm doar redirecționări în interiorul site-ului (previne „open redirect”)."""
    return url if url and url.startswith("/") and not url.startswith("//") else None


def role_required(*roles):
    def deco(view):
        @wraps(view)
        def wrapper(*a, **kw):
            user = current_user()
            if not user:
                return redirect(url_for("login", next=request.full_path.rstrip("?")))
            if user["role"] not in roles:
                abort(403)
            return view(*a, **kw)
        return wrapper
    return deco


# ---------- conturi demo pentru prezentare ----------
# Oprite implicit: pe un site public, conturi cu parolă cunoscută (mai ales cel de admin) ar fi o breșă.
# Pornire doar pe calculator, pentru prezentare: GIM_DEMO=1 (parola din GIM_DEMO_PASSWORD).

DEMO_ACCOUNTS = [("atlet@gim.ro", "user", "Maria Ionescu"), ("antrenor@gim.ro", "specialist", "Andrei Popescu"),
                 ("admin@gim.ro", "admin", "Echipa GIM")]


def demo_enabled() -> bool:
    return os.environ.get("GIM_DEMO") == "1" and not os.environ.get("VERCEL")


def demo_password() -> str:
    return os.environ.get("GIM_DEMO_PASSWORD", "gim12345")


def seed_demo(register_pro) -> None:
    """Creează conturile demo o singură dată. `register_pro` creează profilul public al antrenorului demo."""
    if not demo_enabled():
        for email, _, _ in DEMO_ACCOUNTS:                 # conturile demo nu trebuie să existe pe site
            with store.db() as con:
                row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if row:
                delete_account(dict(row))
        return
    for email, role, name in DEMO_ACCOUNTS:
        uid = create_user(email, demo_password(), role, name, verified=True)
        if uid and role == "specialist":
            register_pro(uid)
