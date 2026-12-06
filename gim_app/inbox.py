"""Inbox (mesaje User ↔ Specialist) și notificări.

Notificările apar imediat. Dacă specialistul bifează în panou „Fără mesaje sau notificări în afara
programului”, se folosește LIVRAREA AMÂNATĂ: mesajul se salvează imediat, dar notificarea către el devine
vizibilă abia la începutul următorului interval din programul lui (deliver_at). Atletul poate scrie oricând.
"""
from datetime import date, datetime, timedelta

import accounts
import store
from data import BY_ID, MONTHS


def init_inbox() -> None:
    with store.db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, spec_id INTEGER NOT NULL,
            created TEXT NOT NULL, updated TEXT NOT NULL, UNIQUE(user_id, spec_id)
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, conv_id INTEGER NOT NULL REFERENCES conversations(id),
            sender TEXT NOT NULL CHECK (sender IN ('user','spec','auto')), body TEXT NOT NULL,
            created TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS msg_conv ON messages(conv_id, id);
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL,
            link TEXT, created TEXT NOT NULL, deliver_at TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS notif_user ON notifications(user_id, deliver_at);
        """)


# ---------- ore de liniște ----------

def next_work_time(s, now: datetime) -> datetime:
    """Momentul în care specialistul `s` e în program: acum, dacă lucrează acum; altfel următorul început de interval.
    Folosește orele fiecărei zile (de ex. sâmbăta 9–14), nu doar intervalul general."""
    for i in range(8):
        day = (now + timedelta(days=i)).date()
        wd = store.js_day(day)
        if wd not in s.days:
            continue
        h_start, h_end = s.hours.get(wd, (s.start, s.end))
        start = now.replace(year=day.year, month=day.month, day=day.day, hour=h_start, minute=0, second=0, microsecond=0)
        end = start.replace(hour=min(h_end, 23))
        if i == 0 and start <= now < end:
            return now
        if start > now:
            return start
    return now


def quiet_hours_on(acc) -> bool:
    """Specialistul a ales în panou „Fără notificări în afara programului”. Implicit: nu (le primește imediat)."""
    return bool(store.get_schedule(f"u{acc['id']}").get("quiet"))


# ---------- notificări ----------

ICONS = {"evaluate": "📝", "message": "✉", "booking": "📅", "cancel": "✕", "verify": "✓", "welcome": "★", "reject": "!"}


def notify(user_id, kind, text, link=None, quiet_for_spec=None) -> None:
    """`quiet_for_spec`: dacă destinatarul e specialist, notificarea apare doar în programul lui."""
    now = store.now()
    deliver = next_work_time(quiet_for_spec, now) if quiet_for_spec else now
    with store.db() as con:
        con.execute("INSERT INTO notifications(user_id,kind,text,link,created,deliver_at) VALUES(?,?,?,?,?,?)",
                    (user_id, kind, text[:240], link, now.isoformat(), deliver.isoformat()))


def notify_spec(spec_id, kind, text, link=None) -> None:
    acc = accounts.user_for_spec(spec_id)
    if acc:
        notify(acc["id"], kind, text, link, quiet_for_spec=BY_ID.get(spec_id) if quiet_hours_on(acc) else None)


def notifications(user_id, limit=50):
    now = store.now().isoformat()
    with store.db() as con:
        shown = [dict(r) for r in con.execute(
            "SELECT * FROM notifications WHERE user_id=? AND deliver_at<=? ORDER BY id DESC LIMIT ?", (user_id, now, limit))]
        waiting = con.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND deliver_at>?",
                              (user_id, now)).fetchone()[0]
    return shown, waiting


def mark_notifications_read(user_id) -> None:
    with store.db() as con:
        con.execute("UPDATE notifications SET read=1 WHERE user_id=? AND deliver_at<=?", (user_id, store.now().isoformat()))


# ---------- conversații ----------

def side_of(user) -> str:
    return "spec" if user["role"] == "specialist" else "user"


def get_or_create(user_id, spec_id) -> int:
    now = store.now().isoformat()
    with store.db() as con:
        con.execute("INSERT INTO conversations(user_id,spec_id,created,updated) VALUES(?,?,?,?) "
                    "ON CONFLICT(user_id, spec_id) DO NOTHING",
                    (user_id, spec_id, now, now))
        return con.execute("SELECT id FROM conversations WHERE user_id=? AND spec_id=?", (user_id, spec_id)).fetchone()[0]


def conversation(conv_id, user):
    """Conversația, doar dacă `user` face parte din ea (altfel None → 404)."""
    with store.db() as con:
        c = con.execute("SELECT * FROM conversations WHERE id=?", (conv_id,)).fetchone()
    if not c:
        return None
    c = dict(c)
    if (user["role"] == "user" and c["user_id"] == user["id"]) or \
            (user["role"] == "specialist" and c["spec_id"] == user["spec_id"]):
        return c
    return None


def conversations(user):
    other = "spec" if user["role"] == "user" else "user"
    where, arg = ("c.user_id=?", user["id"]) if user["role"] == "user" else ("c.spec_id=?", user["spec_id"] or -1)
    with store.db() as con:
        rows = con.execute(f"""
            SELECT c.*, (SELECT body FROM messages WHERE conv_id=c.id ORDER BY id DESC LIMIT 1) AS last,
                   (SELECT COUNT(*) FROM messages WHERE conv_id=c.id AND read=0 AND sender IN (?, 'auto')) AS unread
            FROM conversations c WHERE {where} ORDER BY c.updated DESC""", (other, arg)).fetchall()
    return [dict(r) for r in rows]


def messages(conv_id):
    with store.db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM messages WHERE conv_id=? ORDER BY id", (conv_id,))]


def mark_read(conv_id, reader_side) -> None:
    other = ("spec", "auto") if reader_side == "user" else ("user",)
    with store.db() as con:
        con.execute(f"UPDATE messages SET read=1 WHERE conv_id=? AND sender IN ({','.join('?' * len(other))})",
                    (conv_id, *other))


def send(conv, sender_user, body: str) -> None:
    body = body.strip()[:2000]
    if not body:
        return
    side = side_of(sender_user)
    now = store.now().isoformat()
    with store.db() as con:
        con.execute("INSERT INTO messages(conv_id,sender,body,created) VALUES(?,?,?,?)", (conv["id"], side, body, now))
        con.execute("UPDATE conversations SET updated=? WHERE id=?", (now, conv["id"]))
    s = BY_ID.get(conv["spec_id"])
    link = f"/inbox/{conv['id']}"
    if side == "user":
        if accounts.user_for_spec(conv["spec_id"]):
            notify_spec(conv["spec_id"], "message", f"Mesaj nou de la {sender_user['name']}", link)
        else:
            _auto_reply(conv, s)
    else:
        notify(conv["user_id"], "message", f"{s.name if s else 'Specialistul'} ți-a răspuns", link)


def _auto_reply(conv, s) -> None:
    """Profilurile demo nu au o persoană în spate: răspundem cinstit, o singură dată pe conversație."""
    with store.db() as con:
        if con.execute("SELECT 1 FROM messages WHERE conv_id=? AND sender='auto'", (conv["id"],)).fetchone():
            return
        con.execute("INSERT INTO messages(conv_id,sender,body,created) VALUES(?,?,?,?)", (
            conv["id"], "auto",
            f"Mesaj automat GIM: {s.name if s else 'acest specialist'} are un profil demonstrativ și nu are încă "
            "un cont activ, așa că nu poate răspunde. Poți face direct o programare din profilul lui.",
            store.now().isoformat()))
    notify(conv["user_id"], "message", "Ai un răspuns automat în Inbox", f"/inbox/{conv['id']}")


def remind_evaluations(user) -> None:
    """Fără cron (Vercel nu ține procese pornite): la fiecare vizită a specialistului verificăm ședințele încheiate.
    Pentru fiecare ședință terminată și neevaluată trimitem o singură notificare, care duce la ea în panou."""
    sid = user.get("spec_id")
    if user["role"] != "specialist" or not sid:
        return
    now = store.now()
    due = []
    for b in store.bookings_for_spec(sid):
        end = datetime.combine(date.fromisoformat(b["day"]), datetime.min.time(), store.TZ).replace(hour=b["hour"]) \
            + timedelta(hours=1)
        if end <= now and (b["status"] == "programata" or (b["status"] == "tinuta" and not b["evaluated"])):
            due.append(b)
    if not due:
        return
    with store.db() as con:
        sent = {r["link"] for r in con.execute(
            "SELECT link FROM notifications WHERE user_id=? AND kind='evaluate'", (user["id"],))}
    for b in due:
        link = f"/specialisti#b{b['id']}"
        if link in sent:
            continue
        d = date.fromisoformat(b["day"])
        notify(user["id"], "evaluate", f"Ședința cu {b['name']} din {d.day} {MONTHS[d.month - 1]}, ora {b['hour']}:00 "
               "s-a încheiat. Confirmă că a avut loc și evaluează atletul.", link)


def unread(user) -> dict:
    """Numărul de mesaje necitite și de notificări livrate necitite, pentru insignele din meniu."""
    remind_evaluations(user)
    now = store.now().isoformat()
    with store.db() as con:
        n = con.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND read=0 AND deliver_at<=?",
                        (user["id"], now)).fetchone()[0]
    msgs = sum(c["unread"] for c in conversations(user)) if user["role"] in ("user", "specialist") else 0
    return {"notifications": n, "messages": msgs}
