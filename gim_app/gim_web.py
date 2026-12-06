"""GIM (Get in Motion) — aplicația web, în Python cu Flask.

Pornire:  python app.py   apoi deschide http://127.0.0.1:5000  (app.py pornește acest modul)
Metodele folosite sunt explicate în METODE.md.
"""
import hashlib
import os
import secrets
import time
from datetime import timedelta
from urllib.parse import quote, urlencode

from flask import Flask, Response, abort, jsonify, redirect, render_template, request, session, url_for
from markupsafe import Markup, escape
from werkzeug.routing import IntegerConverter

from accounts import owner, role_required

import accounts
import assistant
import data
import inbox
import llm
import geo
import matching
import nlu
import ranking
import security
import search_engine
import store
from data import (AGES, BY_ID, CITIES, DAY_LONG, DAY_SHORT, FORMATS, LEVELS, MONTHS, NEEDS, PLACES, SEC,
                  SPECIALISTS, STYLES, TIMES, all_roles)

app = Flask(__name__)


class _SafeInt(IntegerConverter):
    """Numerele din adrese (<int:...>) sunt limitate la cât încape în baza de date: /plata/99999999999999999999 → 404, nu 500."""
    def __init__(self, url_map, *args, **kwargs):
        kwargs.setdefault("max", 2**31 - 1)
        super().__init__(url_map, *args, **kwargs)


app.url_map.converters["int"] = _SafeInt
app.secret_key = os.environ.get("GIM_SECRET_KEY")
if not app.secret_key:
    if os.environ.get("VERCEL"):                       # online, o cheie aleasă la întâmplare la fiecare pornire ar deloga utilizatorii
        raise RuntimeError("Lipsește GIM_SECRET_KEY în setările Vercel (Environment Variables).")
    app.secret_key = secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=180),
    MAX_CONTENT_LENGTH=4 * 1024 * 1024,               # documente de cel mult 4 MB (Vercel refuză cererile peste ~4,5 MB)
)
store.init_db()
accounts.init_accounts()
inbox.init_inbox()


def _register_demo_pro(uid: int) -> None:
    """Profilul public al antrenorului demo (cont antrenor@gim.ro)."""
    profile = {"sec": "tr", "dom": "Fitness", "name": "Andrei Popescu", "city": "București", "role": "Personal trainer",
               "price": 160, "years": 8, "needs": ["s", "i", "p"], "levels": ["incepator", "intermediar", "avansat"],
               "ages": ["adolescenti", "adulti"], "style": "exigent", "places": ["sala", "domiciliu"],
               "formats": ["individual", "grup"], "ver": True,
               "about": "Antrenamente de forță și slăbire cu plan clar și progres măsurat săptămânal.",
               "schedule": store.get_schedule(f"u{uid}")}
    row = store.save_pro(f"u{uid}", profile)
    accounts.set_spec(uid, data.upsert_registered(row).id)


def apply_reviews() -> None:
    """Nota și numărul de recenzii ale specialiștilor înregistrați vin din recenziile reale.
    (Profilurile demo își păstrează notele fictive.)"""
    stats = store.review_stats()
    for s in SPECIALISTS:
        if not s.demo:
            s.rate, s.revs = stats.get(s.id, (0.0, 0))


def reload_pros() -> None:
    """Specialiștii înregistrați, din baza de date în memorie: adaugă și actualizează profilurile,
    scoate profilurile conturilor șterse, recalculează notele și indexul de căutare."""
    rows = store.load_pros()
    for row in rows:
        data.upsert_registered(row)
    alive = {100000 + row["id"] for row in rows}
    for gone in [x.id for x in SPECIALISTS if not x.demo and x.id not in alive]:
        data.remove_registered(gone)
    apply_reviews()
    data.PICS.clear()
    data.PICS.update(accounts.spec_avatars())
    search_engine.rebuild()


accounts.seed_demo(_register_demo_pro)                 # (sau, cu demo oprit, șterge conturile demo rămase)
reload_pros()
_seen_version = [store.shared_version()]


def sync_shared_state() -> None:
    """Pe Vercel rulează mai multe copii ale aplicației. Dacă alta a salvat un specialist sau o programare,
    reîncărcăm specialiștii din baza de date și golim cache-ul orelor libere (o interogare mică pe cerere)."""
    v = store.shared_version()
    if v != _seen_version[0]:
        reload_pros()
        store._version[0] += 1
        _seen_version[0] = v


PUBLIC = {"login", "register", "static", "terms", "privacy", "contact", "welcome", "confirm_email"}  # singurele pagini disponibile fără cont
# Până își confirmă emailul, contul nou nu poate face programări, plăti sau scrie mesaje.
# (Specialistul își poate completa profilul și trimite documentele: altfel cererea lui nu ajunge la admin.)
NEEDS_EMAIL = {"book", "pay", "message_specialist", "inbox_thread", "review"}


@app.before_request
def protect():
    request.started = time.perf_counter()
    if request.endpoint != "static":
        sync_shared_state()
    if request.method == "POST" and not request.path.startswith("/api/") and not app.config.get("CSRF_DISABLED"):
        security.check_csrf()
    if request.endpoint not in PUBLIC and not accounts.current_user():
        if request.path.startswith("/api/"):
            return jsonify({"eroare": "autentificare necesară"}), 401
        if request.path == "/":                          # vizitator nou: ecranul de bun venit
            return redirect(url_for("welcome"))
        nxt = request.full_path.rstrip("?") if request.method == "GET" else None
        return redirect(url_for("login", next=nxt))
    user = accounts.current_user()
    if (request.method == "POST" and request.endpoint in NEEDS_EMAIL and user and not user["email_ok"]
            and not app.config.get("EMAIL_AUTOVERIFY")):
        return redirect(url_for("verify_email", msg="Confirmă-ți mai întâi adresa de email, apoi poți continua."))


@app.after_request
def headers(resp):
    started = getattr(request, "started", None)
    if started:
        resp.headers["Server-Timing"] = f"app;dur={(time.perf_counter() - started) * 1000:.1f}"
    return security.add_headers(resp)


def avatar_url(user) -> str:
    return url_for("avatar", uid=user["id"], v=user["avatar_v"]) if user and user.get("avatar_v") else ""


def av(label: str, url: str = "", cls: str = "av") -> Markup:
    """Poza de profil, sau inițialele când nu există poză."""
    if url:
        return Markup(f'<div class="{cls} pic"><img src="{escape(url)}" alt="" loading="lazy"></div>')
    return Markup(f'<div class="{cls}">{escape(label)}</div>')


def initials(name: str) -> str:
    return "".join(w[0] for w in (name or "?").split())[:3].upper()


# Versiunea foii de stil (amprenta conținutului): după fiecare modificare, adresa ei se schimbă,
# iar browserele și Vercel nu mai pot folosi o copie veche din cache.
with open(os.path.join(app.static_folder, "style.css"), "rb") as _css:
    CSS_VERSION = hashlib.sha256(_css.read()).hexdigest()[:10]


@app.context_processor
def globals_for_templates():
    def badge():
        today = store.today().isoformat()
        return sum(1 for b in store.my_bookings(owner()) if b["day"] >= today)
    user = accounts.current_user()
    return {"me_user": user, "ROLES": accounts.ROLES, "badges": inbox.unread(user) if user else {},
            "NEEDS": NEEDS, "SEC": SEC, "nav_badge": badge, "BY_ID": BY_ID, "next_free": store.next_free,
            "csrf_field": security.csrf_field, "CSS_VERSION": CSS_VERSION, "av": av, "avatar_url": avatar_url, "initials": initials, "DEMO_PROFILES": any(s.demo for s in SPECIALISTS), "LEVELS": LEVELS, "AGES": AGES, "STYLES": STYLES, "PLACES": PLACES,
            "TIMES": TIMES, "FORMATS": FORMATS, "PRIORITIES": matching.PRIORITIES, "CRITERIA": matching.CRITERIA,
            "ALL_CITIES": sorted(geo.CITY_COORDS), "today_iso": store.today().isoformat()}


# ---------- căutare ----------

def run_search(a):
    """Filtre + căutare BM25 + scor de recomandare. Folosit de pagină și de API."""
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
    q = a.get("q", "").strip()[:80]
    sort = a.get("sort") if a.get("sort") in ("rec", "soon", "price", "rate") else "rec"

    relevance = search_engine.INDEX.search(q) if q else None          # {id: 0..1}; doar profilurile care se potrivesc textului
    rows = []
    for s in SPECIALISTS:
        if s.sec != sec or (dom and s.dom != dom) or (role and s.role != role) or (city and s.city != city) \
                or s.price > max_price or (verified and not s.ver) or not all(n in s.needs for n in needs):
            continue
        if relevance is not None and s.id not in relevance:
            continue
        nf = store.next_free(s)
        sc = ranking.score(s, nf, needs, relevance.get(s.id) if relevance is not None else None)
        rows.append({"s": s, "nf": nf, "score": sc, "why": ranking.explain(s, nf)})
    for r in rows:                                      # cu text în căutare, relevanța BM25 contează cel mai mult
        r["rank"] = .6 * relevance[r["s"].id] + .4 * r["score"] if relevance is not None else r["score"]
    keys = {"rec": lambda r: -r["rank"], "price": lambda r: r["s"].price,
            "rate": lambda r: -ranking.bayesian_rating(r["s"].rate, r["s"].revs),
            "soon": lambda r: r["nf"]["i"] * 24 + r["nf"]["h"] if r["nf"] else 999}
    rows.sort(key=keys[sort])
    f = dict(sec=sec, dom=dom, role=role, city=city, needs=needs, max=max_price, ver=verified, q=q, sort=sort)
    return rows, roles, f


PAGE = 20                                               # carduri pe pagină în căutare


@app.get("/")
def home():
    if request.args.get("skip"):
        session["seen_quiz"] = True
    elif not session.get("seen_quiz") and not request.args:
        return redirect(url_for("start"))               # la prima vizită: alegi serviciul, apoi Survey-ul
    rows, roles, f = run_search(request.args)
    counts = {k: (sum(1 for s in SPECIALISTS if s.sec == k), len(SEC[k]["dom"])) for k in SEC}
    raw_n = request.args.get("n", "")
    shown = min(max(int(raw_n), PAGE), 2000) if raw_n.isdigit() else PAGE     # câte carduri arătăm (paginare)
    more_args = request.args.to_dict(flat=False)
    more_args["n"] = [str(shown + PAGE)]
    more = url_for("home", **more_args) + f"#c{shown + 1}" if len(rows) > shown else None
    return render_template("search.html", rows=rows[:shown], total=len(rows), more=more, roles=roles, cities=CITIES, f=f,
                           counts=counts, view="cauta")


# ---------- Survey (fost „Test de potrivire”) ----------

@app.get("/start")
def start():
    """Primul ecran: atletul alege serviciul (antrenor personal sau terapie), apoi primește Survey-ul potrivit."""
    return render_template("start.html", view="survey", err=request.args.get("err"), ai=llm.enabled(),
                           counts={k: (sum(1 for s in SPECIALISTS if s.sec == k), len(SEC[k]["dom"])) for k in SEC})


@app.get("/potrivire")
@app.get("/potrivire/rezultate")
def old_quiz_urls():
    """Linkurile vechi („Test”) duc la noul Survey."""
    return redirect(url_for("quiz_results" if request.path.endswith("rezultate") else "quiz", **request.args))


@app.route("/survey", methods=["GET", "POST"])
def quiz():
    session["seen_quiz"] = True
    if request.method == "POST":
        session["quiz"] = matching.parse(request.form)
        session.pop("quiz_text", None)
        return redirect(url_for("quiz_results"))
    prev = session.get("quiz") or {}
    sec = request.args.get("sec") or prev.get("sec")
    if sec not in SEC:
        return redirect(url_for("start"))               # Survey-ul vine după alegerea serviciului
    a = prev if prev.get("sec") == sec else {}          # răspunsurile vechi doar dacă sunt pentru același serviciu
    return render_template("quiz.html", a=a, sec=sec, view="survey")


@app.post("/asistent")
@app.post("/survey/propozitie")
def quiz_from_text():
    """Survey dintr-o propoziție: Gemini (sau analiza locală) completează răspunsurile, apoi potrivirea obișnuită."""
    session["seen_quiz"] = True
    text = request.form.get("text", "").strip()
    if len(text) < 5:
        return redirect(url_for("start", err="Scrie o propoziție despre ce cauți.") + "#ai")
    if not security.CHAT_LIMIT.allow(owner()):
        return redirect(url_for("start", err="Prea multe cereri deodată. Așteaptă câteva secunde.") + "#ai")
    a, source = llm.survey_from_text(text)
    session["quiz"] = a
    session["quiz_text"] = {"text": text[:llm.MAX_CHARS], "source": source}
    return redirect(url_for("quiz_results"))


@app.get("/survey/rezultate")
def quiz_results():
    a = session.get("quiz")
    if not a:
        return redirect(url_for("quiz"))
    from_text = session.get("quiz_text")
    res = matching.match(a)
    params = [("sec", a["sec"]), ("dom", a["dom"]), ("city", a["city"] if a["city"] in CITIES else "")]
    params += [("need", g) for g in a["goals"]]
    if a["budget"]:
        params.append(("max", a["budget"]))
    return render_template("match.html", a=a, res=res, view="survey", from_text=from_text,
                           understood=llm.summary(a) if from_text else [],
                           search_url=url_for("home") + "?" + "&".join(f"{k}={v}" for k, v in params if v))


# ---------- profil și programare ----------

def client_ip() -> str:
    """Adresa vizitatorului. Pe Vercel cererile trec printr-un proxy, deci remote_addr poate fi același pentru toți;
    Vercel pune adresa reală în X-Real-IP / X-Forwarded-For (și le suprascrie, deci nu pot fi falsificate de vizitator)."""
    if os.environ.get("VERCEL"):
        ip = request.headers.get("X-Real-IP") or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if ip:
            return ip
    return request.remote_addr or "?"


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
    return render_template("profile.html", s=s, nf=store.next_free(s), reviews=store.reviews_for(s.id), place_label=data.place_label,
                           bayes=round(ranking.bayesian_rating(s.rate, s.revs), 2), view="cauta")


PACKAGE = 2                                           # indexul serviciului „Pachet 4 ședințe” în services()
PACKAGE_SIZE = 4
PAYMENTS = {"card": "Card online (plată simulată)", "numerar": "Numerar, direct specialistului la ședință"}


def parse_sel(raw: str) -> list:
    """Orele alese pentru pachet, din URL: „0-10,2-18” → [(0, 10), (2, 18)] (ziua, ora), fără duplicate."""
    out = []
    for part in (raw or "").split(","):
        d, _, h = part.partition("-")
        if d.isdigit() and h.isdigit() and int(d) < 14 and (int(d), int(h)) not in out:
            out.append((int(d), int(h)))
    return out[:PACKAGE_SIZE]


def fmt_sel(sel) -> str:
    return ",".join(f"{d}-{h}" for d, h in sel)


@app.route("/specialist/<int:sid>/programare", methods=["GET", "POST"])
def book(sid):
    s = get_spec(sid)
    svcs = services(s)
    a = request.values
    raw_svc = a.get("svc", "0")
    svc = int(raw_svc) if raw_svc.isdigit() and int(raw_svc) < len(svcs) else 0
    package = svc == PACKAGE
    nf = store.next_free(s)
    day = int(a["zi"]) if a.get("zi", "").isdigit() and int(a["zi"]) < 14 else (nf["i"] if nf else 0)
    hour = int(a["ora"]) if a.get("ora", "").isdigit() and not package else None
    sel = parse_sel(a.get("sel", "")) if package else []
    places = s.places or ["sala"]
    error = None

    user = accounts.current_user()
    if request.method == "POST":
        if not user:
            return redirect(url_for("login", next=url_for("book", sid=sid, svc=svc, zi=day)))
        if user["role"] != "user":
            abort(403)
        name = request.form.get("nume", "").strip()[:80] or user["name"]
        place = request.form.get("loc") if request.form.get("loc") in places else places[0]
        payment = request.form.get("plata") if request.form.get("plata") in PAYMENTS else None
        picks = sel if package else ([(day, hour)] if hour is not None else [])
        if not security.BOOKING_LIMIT.allow(owner()):
            error = "Prea multe programări într-un timp scurt. Încearcă din nou peste un minut."
        elif not name:
            error = "Scrie-ți numele, ca specialistul să știe cine vine."
        elif package and len(picks) != PACKAGE_SIZE:
            error = f"Pentru pachet alege {PACKAGE_SIZE} ore diferite (ai ales {len(picks)})."
        elif not picks:
            error = "Alege o oră."
        elif not payment:
            error = "Alege cum plătești."
        else:
            price = round(svcs[svc][1] / PACKAGE_SIZE) if package else svcs[svc][1]
            ids = store.create_bookings(owner(), s, picks, svcs[svc][0], price, name, place, payment)
            if ids:
                group = store.booking_group(owner(), ids[0])
                first = when(group[0])
                more = f" (+{len(group) - 1} ședințe)" if len(group) > 1 else ""
                inbox.notify(user["id"], "booking", f"Programare confirmată: {s.name}, {first['long']}, ora {first['hour']}:00{more}",
                             url_for("my_bookings"))
                inbox.notify_spec(s.id, "booking", f"Programare nouă: {name}, {first['long']}, ora {first['hour']}:00{more}, "
                                                   f"{svcs[svc][0]}", url_for("pro") + "#programari")
                return redirect(url_for("pay", bid=ids[0]) if payment == "card" else url_for("confirmed", bid=ids[0]))
            error = "Una dintre ore tocmai a fost ocupată. Alege alta." if package else "Ora tocmai a fost ocupată. Alege alta."
            hour, sel = None, []

    booked = store.booked_slots(s.id)
    days = []
    for i in range(14):
        sl = store.slots(s, i, booked)
        d = store.today() + timedelta(days=i)
        free = sum(1 for x in sl if not x["taken"]) if sl else 0
        days.append({"i": i, "short": "Azi" if i == 0 else DAY_SHORT[store.js_day(d)], "num": d.day,
                     "mon": MONTHS[d.month - 1], "free": free, "open": sl is not None,
                     "picked": sum(1 for x, _ in sel if x == i)})
    d = store.today() + timedelta(days=day)

    def toggle(h):                                   # linkul care adaugă / scoate ora h din pachet
        pick = (day, h)
        new = [x for x in sel if x != pick] if pick in sel else sel + [pick]
        return url_for("book", sid=s.id, svc=svc, zi=day, sel=fmt_sel(new))

    def label(pick):
        dd = store.today() + timedelta(days=pick[0])
        return f"{DAY_SHORT[store.js_day(dd)]} {dd.day} {MONTHS[dd.month - 1]}, {pick[1]:02d}:00"

    ready = len(sel) == PACKAGE_SIZE if package else hour is not None
    return render_template("book.html", s=s, svcs=svcs, svc=svc, day=day, hour=hour, days=days, package=package,
                           sel=sorted(sel), sel_raw=fmt_sel(sel), size=PACKAGE_SIZE, toggle=toggle, label=label,
                           ready=ready, places=places, place_label=data.place_label, PAYMENTS=PAYMENTS,
                           slots=store.slots(s, day, booked) or [], error=error, view="cauta", user=user,
                           day_label=f"{DAY_LONG[store.js_day(d)]}, {d.day} {MONTHS[d.month - 1]}")


def when(b):
    d = store.date.fromisoformat(b["day"])
    return {"short": DAY_SHORT[store.js_day(d)], "num": d.day, "mon": MONTHS[d.month - 1],
            "long": f"{DAY_LONG[store.js_day(d)]}, {d.day} {MONTHS[d.month - 1]}", "hour": b["hour"]}


@app.get("/confirmare/<int:bid>")
@role_required("user")
def confirmed(bid):
    group = store.booking_group(owner(), bid)
    if not group:
        abort(404)
    b = group[0]
    return render_template("confirmed.html", b=b, group=[(x, when(x)) for x in group], s=data.spec_or_missing(b["sid"]), when=when(b),
                           total=sum(x["price"] for x in group), place=data.place_label(data.spec_or_missing(b["sid"]), b["place"] or "sala"),
                           PAYMENTS=PAYMENTS, view="programari")


@app.route("/plata/<int:bid>", methods=["GET", "POST"])
@role_required("user")
def pay(bid):
    """Plată SIMULATĂ, pentru prezentare: nu cere date de card și nu procesează bani."""
    group = store.booking_group(owner(), bid)
    if not group or group[0]["payment"] != "card":
        abort(404)
    if request.method == "POST":
        store.pay(owner(), bid)
        return redirect(url_for("confirmed", bid=bid))
    if all(x["paid"] for x in group):
        return redirect(url_for("confirmed", bid=bid))
    b = group[0]
    return render_template("pay.html", b=b, s=data.spec_or_missing(b["sid"]), group=[(x, when(x)) for x in group],
                           total=sum(x["price"] for x in group), view="programari")


@app.get("/programari")
@role_required("user")
def my_bookings():
    items = [(b, data.spec_or_missing(b["sid"]), when(b), store.started(b)) for b in store.my_bookings(owner())]
    items.sort(key=lambda x: (x[3], (x[0]["day"], x[0]["hour"])))       # întâi cele viitoare, apoi istoricul
    return render_template("bookings.html", items=items, view="programari", msg=request.args.get("msg"),
                           err=request.args.get("err"), reviewed=store.my_reviews(owner()), STATUS=store.STATUS,
                           place_label=data.place_label)


@app.post("/programari/<int:bid>/anuleaza")
@role_required("user")
def cancel(bid):
    b = store.get_booking(owner(), bid)
    if not b:                                           # deja anulată (de exemplu, butonul apăsat de două ori)
        return redirect(url_for("my_bookings", err="Programarea nu mai există: a fost deja anulată."))
    if b["status"] != "programata" or store.started(b):
        return redirect(url_for("my_bookings", err="Ședința a început deja, nu mai poate fi anulată."))
    store.cancel_booking(owner(), bid)
    w = when(b)
    inbox.notify_spec(b["sid"], "cancel", f"{b['name']} a anulat programarea din {w['long']}, ora {b['hour']}:00",
                      url_for("pro") + "#programari")
    refund = " Suma plătită cu cardul se returnează (simulat)." if b["paid"] else ""
    return redirect(url_for("my_bookings", msg="Programarea a fost anulată. Ora a redevenit liberă." + refund))


@app.post("/programari/<int:bid>/recenzie")
@role_required("user")
def review(bid):
    stars = request.form.get("stele", "")
    error = store.add_review(owner(), bid, int(stars) if stars.isdigit() else 0, request.form.get("text", ""))
    if error:
        return redirect(url_for("my_bookings", err=error) + f"#p{bid}")
    b = store.get_booking(owner(), bid)
    apply_reviews()
    inbox.notify_spec(b["sid"], "verify", f"{b['name'].split()[0]} ți-a lăsat o recenzie de {stars} stele.",
                      url_for("profile", sid=b["sid"]))
    return redirect(url_for("my_bookings", msg="Mulțumim! Recenzia ta apare acum pe profilul specialistului.") + f"#p{bid}")


# ---------- panoul specialistului ----------

def pro_context(me, errors=(), msg=None):
    sch = store.get_schedule(owner())
    my_id = 100000 + me["id"] if me and me.get("id") else None
    upcoming = [(b, when(b), store.started(b)) for b in store.bookings_for_spec(my_id)] if my_id else []
    docs = store.documents(owner())
    statuses = [st for _, st in docs]
    verify = {                                            # pașii verificării, după starea reală a contului
        "profile": bool(me and me.get("id")),
        "uploaded": bool(docs),
        "pending": any(st.startswith(("În verificare", "Semnalat")) for st in statuses),
        "approved": "Verificat" in statuses,
        "verified": bool(me and me.get("ver")),
    }
    return dict(sch=sch, total=store.weekly_slots(sch), docs=docs, verify=verify, day_names=DAY_LONG,
                order=[1, 2, 3, 4, 5, 6, 0], view="specialisti", msg=msg, me=me, my_id=my_id, errors=list(errors),
                upcoming=upcoming, STATUS=store.STATUS)


@app.get("/specialisti")
@role_required("specialist")
def pro():
    return render_template("pro.html", **pro_context(store.get_pro(owner()), msg=request.args.get("msg")))


def parse_pro(form) -> tuple[dict, list]:
    """Validează formularul de înregistrare al specialistului."""
    sec, _, dom = form.get("area", "").partition(":")
    errors = []
    if sec not in SEC or dom not in SEC.get(sec, {}).get("dom", {}):
        errors.append("Alege sportul sau domeniul.")
    name = " ".join(form.get("name", "").split())[:60]
    if len(name.split()) < 2:
        errors.append("Scrie numele complet (prenume și nume).")
    city = geo.find_city(form.get("city", ""))
    if not city:
        errors.append("Alege un oraș din listă.")
    price = form.get("price", "")
    years = form.get("years", "")
    p = {
        "sec": sec if sec in SEC else "tr", "dom": dom, "name": name, "city": city or "",
        "role": " ".join(form.get("role", "").split())[:60] or (f"Antrenor {dom.lower()}" if sec == "tr" else dom),
        "price": int(price) if price.isdigit() and 30 <= int(price) <= 1000 else 0,
        "years": int(years) if years.isdigit() and int(years) <= 60 else 0,
        "needs": [n for n in form.getlist("needs") if n in NEEDS],
        "levels": [x for x in form.getlist("levels") if x in LEVELS],
        "ages": [x for x in form.getlist("ages") if x in AGES],
        "style": form.get("style") if form.get("style") in STYLES else "",
        "places": [x for x in form.getlist("places") if x in PLACES],
        "formats": [x for x in form.getlist("formats") if x in FORMATS] or ["individual"],
        "about": form.get("about", "").strip()[:600],
        "address": " ".join(form.get("address", "").split())[:160],
    }
    if not p["price"]:
        errors.append("Prețul unei ședințe trebuie să fie între 30 și 1000 lei.")
    for key, label in (("needs", "obiectiv"), ("levels", "nivel"), ("ages", "grupă de vârstă"), ("places", "loc")):
        if not p[key]:
            errors.append(f"Bifează cel puțin un {label}.")
    if not p["style"]:
        errors.append("Alege stilul tău de lucru.")
    if any(x in data.PHYSICAL for x in p["places"]) and len(p["address"]) < 6:
        errors.append("Scrie adresa locației (sala, cabinetul sau parcul), ca atleții să știe unde vin.")
    return p, errors


@app.post("/specialisti/profil")
@role_required("specialist")
def save_pro_profile():
    p, errors = parse_pro(request.form)
    me = store.get_pro(owner())
    if errors:
        return render_template("pro.html", **pro_context(dict(me or {}, **p), errors)), 400
    s = _store_profile(p, me)
    return redirect(url_for("profile", sid=s.id))


def _store_profile(p, me):
    p["schedule"] = store.get_schedule(owner())
    p["ver"] = bool(me and me.get("ver"))                 # verificarea o face doar adminul
    row = store.save_pro(owner(), p)
    s = data.upsert_registered(row)
    accounts.set_spec(accounts.current_user()["id"], s.id)
    search_engine.rebuild()
    return s


# ---------- profil și programare ----------


@app.post("/specialisti/program")
@role_required("specialist")
def save_schedule():
    form, sch = request.form, store.get_schedule(owner())
    for d in range(7):
        day = sch["days"][str(d)]
        day["on"] = form.get(f"on{d}") == "1"
        for k in ("s", "e"):
            v = form.get(f"{k}{d}", "")
            day[k] = max(6, min(22, int(v))) if v.isdigit() else day[k]
    sch["quiet"] = form.get("quiet") == "1"
    store.save_schedule(owner(), sch)
    me = store.get_pro(owner())
    if me:                                              # profilul public folosește noul program
        data.upsert_registered(store.save_pro(owner(), dict({k: v for k, v in me.items() if k not in ("id", "owner")},
                                                             schedule=sch)))
    bad = [DAY_LONG[d] for d in range(7) if sch["days"][str(d)]["on"] and sch["days"][str(d)]["e"] <= sch["days"][str(d)]["s"]]
    msg = ("Ora de final trebuie să fie după ora de început: " + ", ".join(bad)) if bad else \
        "Program salvat. Programările se fac automat în intervalele tale."
    return redirect(url_for("pro", msg=msg) + "#program")


@app.post("/specialisti/programari/<int:bid>")
@role_required("specialist")
def mark_booking(bid):
    me = store.get_pro(owner())
    status = request.form.get("status", "")
    b = store.set_booking_status(100000 + me["id"], bid, status) if me else None
    if not b:
        return redirect(url_for("pro", msg="Poți marca doar o ședință a ta, o singură dată, după ce a început.") + "#programari")
    user_id = int(b["owner"][1:]) if b["owner"].startswith("u") else None
    if user_id:
        text = (f"Ședința cu {me['name']} a fost confirmată. Lasă o recenzie, ajuți alți sportivi să aleagă."
                if status == "tinuta" else f"{me['name']} a marcat ședința din {when(b)['long']} ca neprezentare.")
        inbox.notify(user_id, "booking", text, url_for("my_bookings") + f"#p{bid}")
    if status == "tinuta":                               # pasul următor: evaluarea rapidă a ședinței
        return redirect(url_for("evaluate", bid=bid))
    return redirect(url_for("pro", msg=f"Ședința lui {b['name']} a fost marcată: {store.STATUS[status]}.") + "#programari")


def progress_rows(evals: list, cats: dict, last: int = 8) -> dict:
    """Tabelul de progres: o coloană pe ședință (ultimele `last`), un rând pe categorie, plus un rezumat."""
    evals = evals[-last:]
    rows = []
    for key, label in cats.items():
        marks = [e["data"].get(key) for e in evals]
        ups = sum(1 for m in marks if m == "up")
        latest = next((m for m in reversed(marks) if m), None)
        if ups and ups * 2 >= len([m for m in marks if m]):
            trend = f"{ups} din {len([m for m in marks if m])} în progres"
        else:
            trend = {"up": "în progres", "same": "stabil", "down": "de lucrat"}.get(latest, "")
        rows.append({"label": label, "marks": marks, "trend": trend})
    return {"cols": [when(e) for e in evals], "rows": rows,
            "notes": [(when(e), e["note"]) for e in reversed(evals) if e["note"]]}


@app.route("/specialisti/programari/<int:bid>/evaluare", methods=["GET", "POST"])
@role_required("specialist")
def evaluate(bid):
    """Evaluarea rapidă după ședință: un status (progres / stabil / de lucrat) pe fiecare din cele 4 categorii."""
    me = store.get_pro(owner())
    sid = 100000 + me["id"] if me else None
    b = store.get_booking_for_spec(sid, bid) if sid else None
    if not b or b["status"] != "tinuta":
        abort(404)
    s = get_spec(sid)
    cats = data.EVAL_CATS[s.sec]
    prev = store.get_evaluation(bid)
    error = None
    if request.method == "POST":
        statuses = {k: request.form.get(k) for k in cats}
        if not all(v in data.EVAL_STATUS for v in statuses.values()):
            error = "Alege un status pentru fiecare categorie."
            prev = {"data": {k: v for k, v in statuses.items() if v in data.EVAL_STATUS}, "note": request.form.get("nota", "")}
        else:
            store.save_evaluation(sid, bid, statuses, " ".join(request.form.get("nota", "").split()))
            if b["owner"].startswith("u"):
                inbox.notify(int(b["owner"][1:]), "verify", f"{me['name']} a evaluat ședința din {when(b)['long']}. Vezi-ți progresul.",
                             url_for("progress") + f"#s{sid}")
            return redirect(url_for("pro", msg=f"Evaluarea ședinței lui {b['name']} a fost salvată.") + "#programari")
    history = [e for e in store.evaluations(b["owner"], sid) if e["booking_id"] != bid]
    return render_template("evaluate.html", b=b, w=when(b), s=s, cats=cats, prev=prev, error=error,
                           EVAL_STATUS=data.EVAL_STATUS, prog=progress_rows(history, cats) if history else None,
                           view="specialisti"), (400 if error else 200)


@app.get("/progres")
@role_required("user")
def progress():
    """Progresul atletului: câte un tabel pentru fiecare specialist care l-a evaluat."""
    evals = store.evaluations(owner())
    groups = []
    for sid in dict.fromkeys(e["sid"] for e in evals):       # în ordinea primei ședințe
        s = BY_ID.get(sid)
        if s:
            groups.append((s, progress_rows([e for e in evals if e["sid"] == sid], data.EVAL_CATS[s.sec])))
    return render_template("progress.html", groups=groups, EVAL_STATUS=data.EVAL_STATUS, view="programari")


@app.post("/specialisti/documente")
@role_required("specialist")
def upload():
    """Butonul „Trimite la verificare” trimite și formularul de profil: ce ai completat se salvează odată
    cu documentele, nu se mai pierde. Documentele se acceptă doar după ce profilul e complet."""
    me = store.get_pro(owner())
    if "name" in request.form:
        p, errors = parse_pro(request.form)
        if errors:
            errors.insert(0, "Completează profilul de mai sus, apoi trimite documentele. Nu s-a pierdut nimic din ce ai scris.")
            return render_template("pro.html", **pro_context(dict(me or {}, **p), errors)), 400
        _store_profile(p, me)
    elif not me:
        return redirect(url_for("pro", msg="Completează și salvează mai întâi profilul."))
    files = [f for f in request.files.getlist("doc") if f and f.filename]
    results = [f"{f.filename[:60]}: {store.add_document(owner(), f.filename[:120], f.read())}" for f in files]
    msg = " · ".join(results) if results else "Profil salvat. Alege un fișier ca să-l trimiți la verificare."
    return redirect(url_for("pro", msg=msg) + "#verificare")


@app.errorhandler(413)
def too_big(_):
    if request.path == url_for("upload_avatar"):
        return redirect(url_for("account", err="Poza e prea mare: maximum 4 MB.") + "#poza")
    return redirect(url_for("pro", msg="Fișierul e prea mare: maximum 4 MB în total. "
                                       "Micșorează scanarea sau trimite documentele pe rând."))


@app.get("/asistent")
def chat():
    """Fostul tab „Asistent”: caseta cu propoziția e acum pe pagina Survey."""
    return redirect(url_for("start") + "#ai")


# ---------- conturi ----------

LOGIN_LIMIT = security.TokenBucket(capacity=8, rate=0.1)   # 8 încercări, apoi una la 10 secunde


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    nxt = accounts.safe_next(request.values.get("next"))
    if request.method == "POST":
        if not LOGIN_LIMIT.allow(client_ip()):
            error = "Prea multe încercări. Așteaptă un minut."
        else:
            user = accounts.authenticate(request.form.get("email", ""), request.form.get("password", ""))
            if not user:
                error = "Email sau parolă greșită."
            elif not user["active"]:
                error = "Contul e suspendat. Scrie-ne la suport."
            else:
                accounts.login(user)
                return redirect(nxt or url_for(accounts.HOME[user["role"]]))
    return render_template("login.html", error=error, nxt=nxt, msg=request.args.get("msg"), email=request.form.get("email", ""), view="cont",
                           demo=accounts.DEMO_ACCOUNTS if accounts.demo_enabled() else [],
                           demo_pw=accounts.demo_password()), (401 if error else 200)


@app.route("/cont-nou", methods=["GET", "POST"])
def register():
    errors, f = [], request.form
    role = request.values.get("rol") if request.values.get("rol") in ("user", "specialist") else "user"
    if request.method == "POST":
        name, email, pw = " ".join(f.get("name", "").split()), f.get("email", ""), f.get("password", "")
        if len(name) < 3:
            errors.append("Scrie-ți numele.")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Adresa de email nu pare corectă.")
        if len(pw) < 8:
            errors.append("Parola trebuie să aibă cel puțin 8 caractere.")
        if not f.get("varsta"):
            errors.append("Deocamdată GIM e doar pentru persoane de cel puțin 16 ani.")
        if not f.get("termeni"):
            errors.append("Ca să-ți faci cont, trebuie să accepți Termenii și Politica de confidențialitate.")
        if role == "user" and not f.get("sanatate"):
            errors.append("Avem nevoie de acordul tău pentru datele despre sănătate (dureri, accidentări), "
                          "ca să-ți recomandăm specialistul potrivit.")
        if not errors:
            uid = accounts.create_user(email, pw, role, name)
            if not uid:
                errors.append("Există deja un cont cu acest email.")
            else:
                accounts.record_consent(uid, health=bool(f.get("sanatate")))
                user = accounts.get_user(uid)
                accounts.login(user)
                send_verification(user)
                inbox.notify(uid, "welcome", "Bine ai venit pe GIM!" + (
                    " Completează-ți profilul ca să apari în căutări." if role == "specialist" else
                    " Fă Survey-ul ca să găsești specialistul potrivit."),
                    url_for("pro") if role == "specialist" else url_for("start"))
                return redirect(url_for("verify_email"))
    return render_template("register.html", errors=errors, role=role, f=f, view="cont")


@app.post("/logout")
def logout():
    accounts.logout()
    return redirect(url_for("home", skip=1))


@app.get("/cont")
@role_required("user", "specialist", "admin")
def account():
    return render_template("account.html", view="cont", err=request.args.get("err"), msg=request.args.get("msg"))


@app.post("/cont/sterge")
def delete_account():
    user = accounts.current_user()
    if not accounts.authenticate(user["email"], request.form.get("password", "")):
        return redirect(url_for("account", err="Parola nu e corectă. Contul nu a fost șters.") + "#sterge")
    affected = accounts.delete_account(user)
    if user.get("spec_id"):                              # profilul dispare imediat din căutare
        data.remove_registered(user["spec_id"])
        apply_reviews()
        search_engine.rebuild()
    for b in affected:                                   # atleții cu programări la specialistul care a plecat
        if b["owner"].startswith("u"):
            inbox.notify(int(b["owner"][1:]), "cancel",
                         f"Programarea din {b['day']}, ora {b['hour']}:00 a fost anulată: specialistul și-a închis contul.",
                         url_for("home"))
    accounts.logout()
    return redirect(url_for("login", msg="Contul tău și toate datele lui au fost șterse."))


def send_verification(user) -> None:
    """„Trimite” emailul de confirmare. Prototipul nu are un serviciu de email: linkul apare în log-urile
    serverului (Vercel → Logs) și pe pagina de confirmare, doar pentru cel care și-a făcut contul."""
    link = url_for("confirm_email", token=accounts.new_email_token(user["id"]), _external=True)
    session["verify_link"] = link
    print(f"[GIM email demo] Către {user['email']}: confirmă-ți contul GIM la {link}", flush=True)


@app.route("/confirma-email", methods=["GET", "POST"])
@role_required("user", "specialist", "admin")
def verify_email():
    user = accounts.current_user()
    if request.method == "POST" and not user["email_ok"]:
        send_verification(user)
        return redirect(url_for("verify_email", msg="Am trimis un link nou. Cel vechi nu mai funcționează."))
    return render_template("verify.html", view="cont", link=None if user["email_ok"] else session.get("verify_link"),
                           msg=request.args.get("msg"))


@app.get("/confirmare-email/<token>")
def confirm_email(token):
    user = accounts.confirm_email(token)
    me = accounts.current_user()
    if not user:
        if me and me["email_ok"]:
            return redirect(url_for("verify_email"))
        return redirect(url_for("verify_email" if me else "login",
                                msg="Linkul de confirmare nu mai e valid. Cere unul nou din contul tău."))
    session.pop("verify_link", None)
    if me and me["id"] == user["id"]:
        return redirect(url_for("verify_email", msg="Gata, adresa ta de email e confirmată."))
    return redirect(url_for("login", msg="Adresa de email e confirmată. Intră în cont."))


@app.get("/poza/<int:uid>.jpg")
def avatar(uid):
    jpeg = accounts.get_avatar(uid)
    if not jpeg:
        abort(404)
    resp = Response(jpeg, mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "private, max-age=31536000, immutable"   # adresa se schimbă la fiecare poză nouă
    return resp


@app.post("/cont/poza")
@role_required("user", "specialist", "admin")
def upload_avatar():
    user = accounts.current_user()
    back = url_for("pro") + "#poza" if request.form.get("inapoi") == "panou" and user["role"] == "specialist" \
        else url_for("account") + "#poza"
    if request.form.get("sterge"):
        accounts.set_avatar(user["id"], None)
        msg = "Poza a fost ștearsă."
    else:
        f = request.files.get("poza")
        jpeg = accounts.make_avatar(f.read()) if f and f.filename else None
        if not jpeg:
            msg = "Alege o poză JPEG, PNG sau WebP (cel mult 4 MB)."
            return redirect(_with(back, **{"err" if back.startswith(url_for("account")) else "msg": msg}))
        accounts.set_avatar(user["id"], jpeg)
        msg = "Poza de profil a fost salvată."
    reload_pros()                                        # poza apare imediat în căutare și pe profil
    _seen_version[0] = store.shared_version()
    return redirect(_with(back, msg=msg))


def _with(url: str, **params) -> str:
    """Adaugă parametri unei adrese care se termină cu o ancoră (#poza)."""
    path, _, anchor = url.partition("#")
    return path + ("&" if "?" in path else "?") + urlencode(params) + (f"#{anchor}" if anchor else "")


@app.get("/bun-venit")
def welcome():
    if accounts.current_user():
        return redirect(url_for("home"))
    return render_template("welcome.html")


@app.get("/termeni")
def terms():
    return render_template("terms.html", view="")


SUPPORT_EMAIL = "gim1.suport@gmail.com"


@app.get("/contact")
def contact():
    return render_template("contact.html", view="", mail=SUPPORT_EMAIL)


@app.get("/confidentialitate")
def privacy():
    return render_template("privacy.html", view="")


# ---------- inbox și notificări ----------

@app.get("/inbox")
@role_required("user", "specialist")
def inbox_list():
    user = accounts.current_user()
    convs = inbox.conversations(user)
    for c in convs:
        c["spec"] = BY_ID.get(c["spec_id"])
        c["user"] = accounts.get_user(c["user_id"])
    return render_template("inbox.html", convs=convs, view="inbox")


@app.route("/inbox/<int:cid>", methods=["GET", "POST"])
@role_required("user", "specialist")
def inbox_thread(cid):
    user = accounts.current_user()
    conv = inbox.conversation(cid, user)
    if not conv:
        abort(404)
    if request.method == "POST":
        if not security.CHAT_LIMIT.allow(owner()):
            return redirect(url_for("inbox_thread", cid=cid, msg="Prea multe mesaje. Așteaptă câteva secunde."))
        inbox.send(conv, user, request.form.get("body", ""))
        return redirect(url_for("inbox_thread", cid=cid) + "#jos")
    inbox.mark_read(cid, inbox.side_of(user))
    s = BY_ID.get(conv["spec_id"])
    if user["role"] == "user":
        other, other_pic = (s.name, s.pic) if s else ("Specialist", "")
    else:
        athlete = accounts.get_user(conv["user_id"]) or {"name": "Atlet", "id": 0}
        other, other_pic = athlete["name"], avatar_url(athlete)
    quiet = None
    spec_acc = accounts.user_for_spec(s.id) if user["role"] == "user" and s else None
    if spec_acc and inbox.quiet_hours_on(spec_acc):
        nxt = inbox.next_work_time(s, store.now())
        if nxt > store.now():
            quiet = f"{s.name} e acum în afara programului. Primește notificarea {store.day_name((nxt.date() - store.today()).days).lower()} la {nxt.hour}:00."
    return render_template("thread.html", conv=conv, msgs=inbox.messages(cid), s=s, other=other, other_pic=other_pic, quiet=quiet,
                           side=inbox.side_of(user), view="inbox", msg=request.args.get("msg"))


@app.post("/specialist/<int:sid>/mesaj")
def message_specialist(sid):
    s = get_spec(sid)
    user = accounts.current_user()
    if not user:
        return redirect(url_for("login", next=url_for("profile", sid=sid)))
    if user["role"] != "user":
        abort(403)
    cid = inbox.get_or_create(user["id"], s.id)
    body = request.form.get("body", "").strip()
    if body:
        inbox.send(inbox.conversation(cid, user), user, body)
    return redirect(url_for("inbox_thread", cid=cid) + "#jos")


@app.get("/notificari")
@role_required("user", "specialist", "admin")
def notifications():
    user = accounts.current_user()
    inbox.remind_evaluations(user)                       # ședințele încheiate apar în listă chiar de la prima vizită
    items, waiting = inbox.notifications(user["id"])
    inbox.mark_notifications_read(user["id"])
    return render_template("notifications.html", items=items, waiting=waiting, icons=inbox.ICONS, view="notificari")


# ---------- panoul de admin ----------

@app.get("/admin")
@role_required("admin")
def admin():
    users = accounts.all_users()
    owners = {f"u{u['id']}": u for u in users}
    docs = store.all_documents()
    for d in docs:
        d["user"] = owners.get(d["owner"])
    counts = {r: sum(1 for u in users if u["role"] == r) for r in accounts.ROLES}
    test_specs = [BY_ID[u["spec_id"]] for u in users if u["role"] == "specialist" and u["spec_id"] in BY_ID]
    test_athletes = [u for u in users if u["role"] == "user"]
    return render_template("admin.html", users=users, docs=docs, counts=counts, st=store.stats(), view="admin",
                           test_specs=test_specs, test_athletes=test_athletes, doc_owners={d["owner"] for d in docs},
                           demo_specs=sum(1 for s in SPECIALISTS if s.demo), msg=request.args.get("msg"))


@app.post("/admin/documente/<int:doc_id>")
@role_required("admin")
def admin_document(doc_id):
    ok = request.form.get("decizie") == "aproba"
    doc = store.set_document_status(doc_id, "Verificat" if ok else "Respins de admin")
    if doc and doc["owner"].startswith("u"):
        uid = int(doc["owner"][1:])
        pro = store.get_pro(doc["owner"])
        if ok and pro:                                    # primul document aprobat → insigna „Verificat”
            row = store.save_pro(doc["owner"], dict({k: v for k, v in pro.items() if k not in ("id", "owner")}, ver=True))
            data.upsert_registered(row)
        inbox.notify(uid, "verify" if ok else "reject",
                     f"Documentul „{doc['title']}” a fost {'aprobat. Profilul tău e verificat' if ok else 'respins. Încarcă o variantă clară'}.",
                     url_for("pro"))
    return redirect(url_for("admin", msg="Decizie salvată.") + "#documente")


@app.get("/documente/<int:doc_id>")
@role_required("admin", "specialist")
def document_file(doc_id):
    """Fișierul unui document: doar pentru admin și pentru specialistul care l-a încărcat."""
    found = store.document_file(doc_id)
    user = accounts.current_user()
    if not found or (user["role"] != "admin" and found[0]["owner"] != owner()):
        abort(404)
    doc, content = found
    kind = doc["kind"] or ""
    resp = Response(content, mimetype=store.MIME.get(kind, "application/octet-stream"))
    name = doc["title"].replace('"', "")
    disposition = "inline" if kind in store.INLINE else "attachment"
    resp.headers["Content-Disposition"] = f"{disposition}; filename*=UTF-8''{quote(name)}"
    # Fișierul nu poate rula cod în pagina noastră. PDF-ul e excepția: vizualizatorul PDF din browser nu
    # merge în modul „sandbox”, deci pentru el doar interzicem încadrarea în alt site.
    resp.headers["Content-Security-Policy"] = ("frame-ancestors 'none'" if kind == "PDF" else
                                               "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'")
    resp.headers["Cache-Control"] = "private, no-store"
    return resp


@app.post("/admin/sedinta-test")
@role_required("admin")
def admin_test_booking():
    """Pentru prezentări: ședințe la date aleatorii din trecut între un atlet și un specialist, gata de marcat „Ținută”."""
    pick = request.form.get("atlet", "")
    athlete = next((u for u in accounts.all_users() if u["role"] == "user" and
                    (str(u["id"]) == pick or u["email"] == accounts.normalize_email(pick))), None)
    spec = BY_ID.get(int(request.form["specialist"])) if request.form.get("specialist", "").isdigit() else None
    if not athlete or not spec or spec.demo:
        return redirect(url_for("admin", msg="Alege un atlet cu cont (după email) și un specialist cu cont.") + "#test")
    made = 0
    if request.form.get("istoric"):                      # 4 ședințe trecute, deja evaluate: progresul are ce arăta
        a, b_, c, d = data.EVAL_CATS[spec.sec]
        plan = [{a: "down", b_: "same", c: "down", d: "same"}, {a: "same", b_: "same", c: "up", d: "up"},
                {a: "up", b_: "same", c: "up", d: "up"}, {a: "up", b_: "up", c: "same", d: "up"}]
        made = store.add_test_history(f"u{athlete['id']}", spec, athlete["name"], plan)
    sessions = store.create_test_booking(f"u{athlete['id']}", spec, athlete["name"])
    dates = ", ".join(f"{d[8:10]}.{d[5:7]} ora {h}:00" for d, h in sessions)
    count = "o ședință trecută" if len(sessions) == 1 else f"{len(sessions)} ședințe trecute"
    msg = (f"Gata: în panoul lui {spec.name} apar acum {count} cu {athlete['name']} ({dates}), "
           "de marcat „Ținută” și de evaluat. Intră cu contul specialistului → Panou → Programările tale.") \
        if sessions else "Nu am găsit niciun loc liber în ultimele 2 săptămâni."
    if made:
        msg += f" Plus {made} ședințe trecute deja evaluate (vezi „Progresul meu” la atlet)."
    return redirect(url_for("admin", msg=msg) + "#test")


@app.post("/admin/utilizatori/<int:uid>")
@role_required("admin")
def admin_user(uid):
    accounts.set_active(uid, request.form.get("activ") == "1")
    return redirect(url_for("admin", msg="Cont actualizat.") + "#utilizatori")


@app.errorhandler(403)
def forbidden(_):
    return render_template("403.html", view=""), 403


# ---------- API JSON (pentru o viitoare aplicație mobilă) ----------

def spec_json(s, nf=None, score=None):
    return {"id": s.id, "nume": s.name, "sectiune": s.sec, "domeniu": s.dom, "tip": s.role, "oras": s.city,
            "pret": s.price, "nota": s.rate, "recenzii": s.revs,
            "nota_bayesiana": round(ranking.bayesian_rating(s.rate, s.revs), 3),
            "verificat": s.ver, "obiective": [NEEDS[n] for n in s.needs],
            "primul_loc_liber": nf["label"] if nf else None, "scor": score}


@app.get("/api/specialisti")
def api_search():
    rows, _, f = run_search(request.args)
    return jsonify({"filtre": f, "total": len(rows),
                    "rezultate": [spec_json(r["s"], r["nf"], r["score"]) for r in rows[:50]]})


@app.get("/api/specialisti/<int:sid>/sloturi")
def api_slots(sid):
    s = get_spec(sid)
    zi = request.args.get("zi", "0")
    i = int(zi) if zi.isdigit() and int(zi) < 14 else 0
    return jsonify({"specialist": spec_json(s, store.next_free(s)), "zi": i, "sloturi": store.slots(s, i)})


@app.post("/api/asistent")
def api_chat():
    # Fără token CSRF aici: un site străin nu poate trimite JSON fără o cerere CORS „preflight”, pe care nu o permitem.
    if not request.is_json:
        abort(415)
    me = owner()
    if not security.CHAT_LIMIT.allow(me):
        return jsonify({"eroare": "prea multe mesaje"}), 429
    st = store.load_chat(me) or assistant.new_state()
    before = len(st["msgs"])
    go = assistant.reply(st, str(request.json.get("mesaj", "")))
    store.save_chat(me, st)
    return jsonify({"mesaje": st["msgs"][before:], "optiuni": st["chips"], "redirectionare": go})


# ---------- pagina tehnică pentru juriu ----------

@app.get("/tehnic")
def tech():
    """Pagina tehnică: cum funcționează GIM, cu cifre calculate live la fiecare încărcare."""
    t0 = time.perf_counter()
    sample = search_engine.INDEX.search("kinetoterapet genunchi Iasi")         # cu o greșeală de scriere intenționată
    search_ms = (time.perf_counter() - t0) * 1000
    sentence = "Am 35 de ani, mă doare genunchiul după alergat, caut pe cineva răbdător în Cluj, seara, până în 150 de lei"
    t0 = time.perf_counter()
    local = llm.to_answers(llm.local(sentence))                                # analiza locală (fără apel la Gemini)
    local_ms = (time.perf_counter() - t0) * 1000
    with store.db() as con:
        q = lambda sql: con.execute(sql).fetchone()[0]
        counts = {"Conturi": q("SELECT COUNT(*) FROM users"), "Specialiști cu profil": q("SELECT COUNT(*) FROM pros"),
                  "Programări": q("SELECT COUNT(*) FROM bookings"), "Ședințe evaluate": q("SELECT COUNT(*) FROM evaluations"),
                  "Recenzii": q("SELECT COUNT(*) FROM reviews"), "Documente salvate": q("SELECT COUNT(*) FROM doc_files"),
                  "Poze de profil": q("SELECT COUNT(*) FROM avatars"),
                  "Profiluri demonstrative": sum(1 for s in SPECIALISTS if s.demo)}
    total_w = sum(w for _, w in matching.CRITERIA.values())
    return render_template(
        "tech.html", view="", search_ms=round(search_ms, 2), sample_hits=len(sample),
        terms=len(search_engine.INDEX.postings), avgdl=round(search_engine.INDEX.avgdl, 1), docs=search_engine.INDEX.n,
        cache=store._next_free_cached.cache_info(), cities=len(geo.CITY_COORDS), radius=geo.RADIUS_KM,
        voluntari=sorted(geo.nearby("Voluntari").items(), key=lambda x: x[1]), mean=round(ranking.GLOBAL_MEAN, 3),
        weights=ranking.WEIGHTS, prior=ranking.PRIOR_REVIEWS, counts=counts,
        db="Postgres (Supabase, Frankfurt)" if store.DATABASE_URL else "SQLite (fișier local)",
        region=os.environ.get("VERCEL_REGION") or ("fra1" if os.environ.get("VERCEL") else "local"),
        version=store.shared_version(), gemini=llm.enabled(), model=llm.model_name(), timeout=llm.TIMEOUT,
        sentence=sentence, understood=llm.summary(local), local_ms=round(local_ms, 2),
        criteria=[(label, round(w / total_w * 100)) for label, w in matching.CRITERIA.values()],
        eval_cats=data.EVAL_CATS, EVAL_STATUS=data.EVAL_STATUS)


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html", view=""), 404


if __name__ == "__main__":
    app.run(debug=os.environ.get("GIM_DEBUG") == "1")
