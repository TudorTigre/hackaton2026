"""GIM (Get in Motion) — aplicația web, în Python cu Flask.

Pornire:  python app.py   apoi deschide http://127.0.0.1:5000
"""
import os
import secrets
from datetime import timedelta

from flask import Flask, abort, redirect, render_template, request, session, url_for

import assistant
import store
from data import BY_ID, CITIES, DAY_LONG, DAY_SHORT, MONTHS, NEEDS, SEC, SPECIALISTS, all_roles, search

app = Flask(__name__)
app.secret_key = os.environ.get("GIM_SECRET_KEY") or secrets.token_hex(32)
store.init_db()


def owner() -> str:
    """Un id anonim per browser, ținut în cookie, ca să știm ale cui sunt programările."""
    if "uid" not in session:
        session["uid"] = secrets.token_hex(12)
        session.permanent = True
    return session["uid"]


@app.context_processor
def globals_for_templates():
    def badge():
        today = store.today().isoformat()
        return sum(1 for b in store.my_bookings(owner()) if b["day"] >= today)
    return {"NEEDS": NEEDS, "SEC": SEC, "nav_badge": badge, "BY_ID": BY_ID, "next_free": store.next_free}


# ---------- căutare ----------

@app.get("/")
def home():
    a = request.args
    sec = a.get("sec") if a.get("sec") in SEC else "tr"
    dom = a.get("dom") if a.get("dom") in SEC[sec]["dom"] else ""
    roles = all_roles(sec, dom)
    role = a.get("role") if a.get("role") in roles else ""
    city = a.get("city") if a.get("city") in CITIES else ""
    needs = [n for n in a.getlist("need") if n in NEEDS]
    try:
        max_price = max(60, min(350, int(a.get("max", 350))))
    except ValueError:
        max_price = 350
    verified = a.get("ver") == "1"
    q = a.get("q", "")[:80]
    sort = a.get("sort") if a.get("sort") in ("rec", "soon", "price", "rate") else "rec"

    results, _ = search(sec, dom, needs, role, city, max_price, verified, q, sort)
    rows = [(s, store.next_free(s)) for s in results]
    keys = {"rec": lambda r: r[0].rank, "price": lambda r: r[0].price,
            "rate": lambda r: (-r[0].rate, -r[0].revs),
            "soon": lambda r: r[1]["i"] * 24 + r[1]["h"] if r[1] else 999}
    rows.sort(key=keys[sort])
    counts = {k: (sum(1 for s in SPECIALISTS if s.sec == k), len(SEC[k]["dom"])) for k in SEC}
    filters = dict(sec=sec, dom=dom, role=role, city=city, needs=needs, max=max_price, ver=verified, q=q, sort=sort)
    return render_template("search.html", rows=rows, roles=roles, cities=CITIES, f=filters, counts=counts, view="cauta")


# ---------- profil și programare ----------

def get_spec(sid):
    s = BY_ID.get(sid)
    if not s:
        abort(404)
    return s


def services(s):
    return [("Ședință individuală · 60 min", s.price),
            ("Evaluare inițială · 45 min", int(s.price * .7 / 10 + .5) * 10),
            ("Pachet 4 ședințe · 60 min", int(s.price * 3.6 / 10 + .5) * 10)]


@app.get("/specialist/<int:sid>")
def profile(sid):
    s = get_spec(sid)
    return render_template("profile.html", s=s, nf=store.next_free(s), view="cauta")


@app.route("/specialist/<int:sid>/programare", methods=["GET", "POST"])
def book(sid):
    s = get_spec(sid)
    svcs = services(s)
    a = request.args
    raw_svc = request.form.get("svc") or a.get("svc", "0")      # la trimitere contează alegerea din formular
    svc = int(raw_svc) if raw_svc.isdigit() and int(raw_svc) < 3 else 0
    nf = store.next_free(s)
    day = int(a["zi"]) if a.get("zi", "").isdigit() and int(a["zi"]) < 14 else (nf["i"] if nf else 0)
    hour = int(a["ora"]) if a.get("ora", "").isdigit() else None
    error = None

    if request.method == "POST":
        name = request.form.get("nume", "").strip()[:80]
        if not name:
            error = "Scrie-ți numele, ca specialistul să știe cine vine."
        elif hour is None:
            error = "Alege o oră."
        else:
            bid = store.create_booking(owner(), s, day, hour, svcs[svc][0], svcs[svc][1], name)
            if bid:
                return redirect(url_for("confirmed", bid=bid))
            error = "Ora tocmai a fost ocupată. Alege alta."
            hour = None

    booked = store.booked_slots(s.id)
    days = []
    for i in range(14):
        sl = store.slots(s, i, booked)
        d = store.today() + timedelta(days=i)
        free = sum(1 for x in sl if not x["taken"]) if sl else 0
        days.append({"i": i, "short": "Azi" if i == 0 else DAY_SHORT[store.js_day(d)], "num": d.day,
                     "mon": MONTHS[d.month - 1], "free": free, "open": sl is not None})
    d = store.today() + timedelta(days=day)
    return render_template("book.html", s=s, svcs=svcs, svc=svc, day=day, hour=hour, days=days,
                           slots=store.slots(s, day, booked) or [], error=error, view="cauta",
                           day_label=f"{DAY_LONG[store.js_day(d)]}, {d.day} {MONTHS[d.month - 1]}")


@app.get("/confirmare/<int:bid>")
def confirmed(bid):
    b = store.get_booking(owner(), bid)
    if not b:
        abort(404)
    return render_template("confirmed.html", b=b, s=BY_ID[b["sid"]], when=when(b), view="programari")


def when(b):
    d = store.date.fromisoformat(b["day"])
    return {"short": DAY_SHORT[store.js_day(d)], "num": d.day, "mon": MONTHS[d.month - 1],
            "long": f"{DAY_LONG[store.js_day(d)]}, {d.day} {MONTHS[d.month - 1]}", "hour": b["hour"]}


@app.get("/programari")
def my_bookings():
    items = [(b, BY_ID[b["sid"]], when(b)) for b in store.my_bookings(owner())]
    return render_template("bookings.html", items=items, view="programari", msg=request.args.get("msg"))


@app.post("/programari/<int:bid>/anuleaza")
def cancel(bid):
    store.cancel_booking(owner(), bid)
    return redirect(url_for("my_bookings", msg="Programarea a fost anulată. Ora a redevenit liberă."))


# ---------- panoul specialistului ----------

@app.get("/specialisti")
def pro():
    sch = store.get_schedule(owner())
    return render_template("pro.html", sch=sch, total=store.weekly_slots(sch), docs=store.documents(owner()),
                           day_names=DAY_LONG, order=[1, 2, 3, 4, 5, 6, 0], view="specialisti",
                           msg=request.args.get("msg"))


@app.post("/specialisti/program")
def save_schedule():
    form, sch = request.form, store.get_schedule(owner())
    for d in range(7):
        day = sch["days"][str(d)]
        day["on"] = form.get(f"on{d}") == "1"
        day["s"] = max(6, min(22, int(form.get(f"s{d}", day["s"]))))
        day["e"] = max(6, min(22, int(form.get(f"e{d}", day["e"]))))
    sch["dur"] = int(form.get("dur", 60)) if form.get("dur") in ("45", "60", "90") else 60
    sch["pause"] = int(form.get("pause", 15)) if form.get("pause") in ("0", "10", "15") else 15
    sch["quiet"] = form.get("quiet") == "1"
    store.save_schedule(owner(), sch)
    bad = [DAY_LONG[d] for d in range(7) if sch["days"][str(d)]["on"] and sch["days"][str(d)]["e"] <= sch["days"][str(d)]["s"]]
    msg = ("Ora de final trebuie să fie după ora de început: " + ", ".join(bad)) if bad else \
        "Program salvat. Programările se fac automat în intervalele tale."
    return redirect(url_for("pro", msg=msg) + "#program")


@app.post("/specialisti/documente")
def upload():
    files = [f for f in request.files.getlist("doc") if f and f.filename]
    for f in files:
        store.add_document(owner(), f.filename[:120])   # prototip: păstrăm doar numele fișierului
    msg = "Document primit. Îl confirmăm cu emitentul." if files else "Alege un fișier."
    return redirect(url_for("pro", msg=msg))


# ---------- asistentul ----------

@app.route("/asistent", methods=["GET", "POST"])
def chat():
    me = owner()
    st = store.load_chat(me) or assistant.new_state()
    if request.method == "POST":
        if request.form.get("reset"):
            st = assistant.new_state()
        else:
            go = assistant.reply(st, request.form.get("q", ""))
            store.save_chat(me, st)
            if go:
                return redirect(go)
        store.save_chat(me, st)
        return redirect(url_for("chat") + "#jos")
    store.save_chat(me, st)
    return render_template("assistant.html", st=st, view="asistent")


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html", view=""), 404


if __name__ == "__main__":
    app.run(debug=os.environ.get("GIM_DEBUG") == "1")
