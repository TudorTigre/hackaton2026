"""Salvare în SQLite (programări, documente, program de lucru, conversații)
și calculul orelor libere ale fiecărui specialist."""
import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from data import DAY_SHORT, MONTHS, Specialist, rnd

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
            status TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS schedules (owner TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS chats (owner TEXT PRIMARY KEY, data TEXT NOT NULL);
        """)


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
        taken = (i == 0 and h <= cur_hour) or rnd(s.id * 97 + i * 13 + h * 3.1) < .42 or (d.isoformat(), h) in booked
        out.append({"h": h, "taken": taken})
    return out


def next_free(s: Specialist):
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


def add_document(owner, title) -> None:
    with db() as con:
        con.execute("INSERT INTO documents(owner,title,status,created) VALUES(?,?,?,?)",
                    (owner, title, "În verificare · ~48 h", now().isoformat()))


# ---------- conversațiile asistentului ----------

def load_chat(owner):
    with db() as con:
        r = con.execute("SELECT data FROM chats WHERE owner=?", (owner,)).fetchone()
    return json.loads(r["data"]) if r else None


def save_chat(owner, state) -> None:
    with db() as con:
        con.execute("INSERT OR REPLACE INTO chats(owner,data) VALUES(?,?)", (owner, json.dumps(state, ensure_ascii=False)))
