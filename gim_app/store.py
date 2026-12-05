"""Salvare în SQLite (programări, documente, program de lucru, conversații)
și calculul orelor libere ale fiecărui specialist."""
import hashlib
import json
import sqlite3
from functools import lru_cache
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from data import BY_ID, DAY_SHORT, MONTHS, Specialist, rnd

TZ = ZoneInfo("Europe/Bucharest")
DB_PATH = Path(__file__).with_name("gim.db")


def db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL, sid INTEGER NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
            service TEXT NOT NULL, price INTEGER NOT NULL, name TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_per_slot ON bookings(sid, day, hour);
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL, title TEXT NOT NULL,
            status TEXT NOT NULL, created TEXT NOT NULL, sha256 TEXT, kind TEXT
        );

        CREATE TABLE IF NOT EXISTS schedules (owner TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS chats (owner TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS pros (id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT UNIQUE NOT NULL,
                                         data TEXT NOT NULL, created TEXT NOT NULL);
        """)
        cols = {r["name"] for r in con.execute("PRAGMA table_info(documents)")}
        for col in ("sha256", "kind"):                      # migrare pentru baze create de versiunea veche
            if col not in cols:
                con.execute(f"ALTER TABLE documents ADD COLUMN {col} TEXT")
        con.execute("CREATE INDEX IF NOT EXISTS doc_hash ON documents(sha256)")


def now() -> datetime:
    return datetime.now(TZ)


def today() -> date:
    return now().date()


def js_day(d: date) -> int:
    """Ziua săptămânii cu 0 = duminică (ca în lista DAY_SHORT)."""
    return (d.weekday() + 1) % 7


def day_name(i: int) -> str:
    d = today() + timedelta(days=i)
    return "Azi" if i == 0 else "Mâine" if i == 1 else f"{DAY_SHORT[js_day(d)]} {d.day} {MONTHS[d.month - 1]}"


# ---------- programări ----------

def booked_slots(sid: int) -> set:
    with db() as con:
        return {(r["day"], r["hour"]) for r in con.execute("SELECT day, hour FROM bookings WHERE sid=?", (sid,))}


def slots(s: Specialist, i: int, booked: set | None = None):
    """Orele zilei i (0 = azi). None dacă specialistul nu lucrează în ziua aceea."""
    d = today() + timedelta(days=i)
    if js_day(d) not in s.days:
        return None
    booked = booked_slots(s.id) if booked is None else booked
    cur_hour = now().hour
    out = []
    for h in range(s.start, s.end):
        busy = s.demo and rnd(s.id * 97 + i * 13 + h * 3.1) < .42       # ocupare simulată doar la profilurile demo
        taken = (i == 0 and h <= cur_hour) or busy or (d.isoformat(), h) in booked
        out.append({"h": h, "taken": taken})
    return out


_version = [0]          # crește la fiecare programare sau anulare → invalidează cache-ul


def next_free(s: Specialist):
    """Primul loc liber din următoarele 14 zile. Rezultatul e ținut în cache până se schimbă ceva:
    o programare nouă, o anulare sau trecerea la ora următoare (cheia conține ora curentă)."""
    t = now()
    return _next_free_cached(s.id, t.date().isoformat(), t.hour, _version[0])


@lru_cache(maxsize=8192)
def _next_free_cached(sid, _day, _hour, _ver):
    s = BY_ID[sid]
    booked = booked_slots(s.id)
    for i in range(14):
        sl = slots(s, i, booked)
        if sl:
            for x in sl:
                if not x["taken"]:
                    return {"i": i, "h": x["h"], "label": f"{day_name(i)}, {x['h']}:00"}
    return None


def create_booking(owner, s: Specialist, i, h, service, price, name) -> int | None:
    sl = slots(s, i) or []
    if not any(x["h"] == h and not x["taken"] for x in sl):
        return None
    d = (today() + timedelta(days=i)).isoformat()
    try:
        with db() as con:
            cur = con.execute(
                "INSERT INTO bookings(owner,sid,day,hour,service,price,name,created) VALUES(?,?,?,?,?,?,?,?)",
                (owner, s.id, d, h, service, price, name, now().isoformat()))
            _version[0] += 1
            return cur.lastrowid
    except sqlite3.IntegrityError:
        return None                  # altcineva a luat ora între timp


def my_bookings(owner):
    with db() as con:
        rows = con.execute("SELECT * FROM bookings WHERE owner=? ORDER BY day, hour", (owner,)).fetchall()
    return [dict(r) for r in rows]


def get_booking(owner, bid):
    with db() as con:
        r = con.execute("SELECT * FROM bookings WHERE owner=? AND id=?", (owner, bid)).fetchone()
    return dict(r) if r else None


def cancel_booking(owner, bid) -> None:
    with db() as con:
        con.execute("DELETE FROM bookings WHERE owner=? AND id=?", (owner, bid))
    _version[0] += 1


# ---------- panoul specialistului ----------

DEFAULT_SCHEDULE = {
    "days": {str(d): {"on": d != 0, "s": 9 if d == 6 else 8, "e": 14 if d == 6 else 20} for d in range(7)},
    "dur": 60, "pause": 15, "quiet": True,
}


def get_schedule(owner) -> dict:
    with db() as con:
        r = con.execute("SELECT data FROM schedules WHERE owner=?", (owner,)).fetchone()
    return json.loads(r["data"]) if r else json.loads(json.dumps(DEFAULT_SCHEDULE))


def save_schedule(owner, data) -> None:
    with db() as con:
        con.execute("INSERT OR REPLACE INTO schedules(owner,data) VALUES(?,?)", (owner, json.dumps(data)))


def weekly_slots(sch: dict) -> int:
    step = sch["dur"] + sch["pause"]
    return sum((d["e"] - d["s"]) * 60 // step for d in sch["days"].values() if d["on"] and d["e"] > d["s"])


DEMO_DOCS = [("Licență în Educație Fizică și Sport", "Verificat"), ("Licență antrenor fitness, nivel A", "Verificat"),
             ("Locul 2 — concurs regional de culturism", "În verificare")]


def documents(owner):
    with db() as con:
        rows = con.execute("SELECT title, status FROM documents WHERE owner=? ORDER BY id", (owner,)).fetchall()
    return DEMO_DOCS + [(r["title"], r["status"]) for r in rows]


# Primii octeți ai fișierului („magic bytes”) spun tipul real, indiferent de extensie.
SIGNATURES = {b"%PDF-": "PDF", b"\x89PNG\r\n\x1a\n": "PNG", b"\xff\xd8\xff": "JPEG"}


def file_kind(head: bytes):
    return next((k for sig, k in SIGNATURES.items() if head.startswith(sig)), None)


def add_document(owner, title, content: bytes) -> str:
    """Verifică și salvează un document. Întoarce statusul afișat specialistului.

    - tipul e citit din conținut, nu din extensie (un .exe redenumit .pdf e respins);
    - amprenta SHA-256 detectează aceeași diplomă încărcată de două conturi diferite (posibilă fraudă).
    """
    kind = file_kind(content[:16])
    if not kind:
        return "Respins: fișierul nu e PDF, PNG sau JPEG"
    digest = hashlib.sha256(content).hexdigest()
    with db() as con:
        other = con.execute("SELECT owner FROM documents WHERE sha256=?", (digest,)).fetchall()
        if any(r["owner"] == owner for r in other):
            return "Deja încărcat"
        status = "Semnalat: același fișier există pe alt cont" if other else "În verificare · ~48 h"
        con.execute("INSERT INTO documents(owner,title,status,created,sha256,kind) VALUES(?,?,?,?,?,?)",
                    (owner, title, status, now().isoformat(), digest, kind))
    return status


# ---------- conversațiile asistentului ----------

def load_chat(owner):
    with db() as con:
        r = con.execute("SELECT data FROM chats WHERE owner=?", (owner,)).fetchone()
    return json.loads(r["data"]) if r else None


def save_chat(owner, state) -> None:
    with db() as con:
        con.execute("INSERT OR REPLACE INTO chats(owner,data) VALUES(?,?)", (owner, json.dumps(state, ensure_ascii=False)))


# ---------- specialiști înregistrați prin formular ----------

def save_pro(owner, profile: dict) -> dict:
    with db() as con:
        row = con.execute("SELECT id FROM pros WHERE owner=?", (owner,)).fetchone()
        if row:
            con.execute("UPDATE pros SET data=? WHERE owner=?", (json.dumps(profile, ensure_ascii=False), owner))
            pid = row["id"]
        else:
            pid = con.execute("INSERT INTO pros(owner,data,created) VALUES(?,?,?)",
                              (owner, json.dumps(profile, ensure_ascii=False), now().isoformat())).lastrowid
    _version[0] += 1
    return dict(profile, id=pid, owner=owner)


def load_pros() -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT id, owner, data FROM pros ORDER BY id").fetchall()
    return [dict(json.loads(r["data"]), id=r["id"], owner=r["owner"]) for r in rows]


def get_pro(owner):
    return next((p for p in load_pros() if p["owner"] == owner), None)


# ---------- pentru panoul de admin și pentru specialiști ----------

def all_documents():
    with db() as con:
        return [dict(r) for r in con.execute("SELECT id, owner, title, status, created, kind, sha256 FROM documents ORDER BY id DESC")]


def set_document_status(doc_id, status):
    with db() as con:
        con.execute("UPDATE documents SET status=? WHERE id=?", (status, doc_id))
        r = con.execute("SELECT owner, title FROM documents WHERE id=?", (doc_id,)).fetchone()
    return dict(r) if r else None


def bookings_for_spec(sid, from_day=None):
    from_day = from_day or today().isoformat()
    with db() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM bookings WHERE sid=? AND day>=? ORDER BY day, hour", (sid, from_day))]


def stats():
    with db() as con:
        q = lambda sql: con.execute(sql).fetchone()[0]
        return {"bookings": q("SELECT COUNT(*) FROM bookings"),
                "pending_docs": q("SELECT COUNT(*) FROM documents WHERE status LIKE 'În verificare%' OR status LIKE 'Semnalat%'"),
                "pros": q("SELECT COUNT(*) FROM pros")}
