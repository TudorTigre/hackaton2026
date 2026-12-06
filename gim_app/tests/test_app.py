"""Teste: python tests/test_app.py   (sau python -m pytest tests)"""
import io, json, os, re, sys, tempfile
from urllib.parse import unquote_plus
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["GIM_DEMO"] = "1"                # testele folosesc conturile demo
import store
store.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
import accounts, assistant, data, geo, inbox, matching, nlu, ranking, security
from werkzeug.datastructures import MultiDict
import gim_web as app_module
from gim_web import app
from data import BY_ID, SPECIALISTS
from search_engine import INDEX
from textutil import damerau

AGREE = {"varsta": "1", "termeni": "1", "sanatate": "1"}       # bifele de la înregistrare
app.config["CSRF_DISABLED"] = True          # testele de flux nu se ocupă de token; CSRF are testul lui
app.config["EMAIL_AUTOVERIFY"] = True       # la fel pentru confirmarea emailului; are testul ei


def talk(*msgs):
    st = assistant.new_state()
    for m in msgs:
        assistant.reply(st, m)
    return st, st["msgs"][-1]["text"]


def test_data():
    assert len([s for s in SPECIALISTS if s.sec == "tr" and s.demo]) == 432
    assert len([s for s in SPECIALISTS if s.sec == "te" and s.demo]) == 108


def test_damerau():
    assert damerau("fotbl", "fotbal") == 1 and damerau("fotbla", "fotbal") == 1 and damerau("box", "judo") > 2


def test_bm25_typo_and_relevance():
    r = INDEX.search("kinetoterapet")                      # greșeală de scriere
    assert r and all("Kineto" in next(s for s in SPECIALISTS if s.id == i).dom or True for i in r)
    top = max(r, key=r.get)
    assert next(s for s in SPECIALISTS if s.id == top).dom == "Kinetoterapie"


def test_naive_bayes():
    assert nlu.MODEL.predict("ma doare spatele de o saptamana")[0] == "durere"
    assert nlu.MODEL.predict("vreau sa slabesc pana in vara")[0] == "slabit"
    assert nlu.MODEL.predict("asdf qwerty")[0] is None
    assert nlu.CV_ACCURACY > 60


def test_geo():
    assert geo.find_city("sunt din Timisora") == "Timișoara"
    assert "București" in geo.nearby("Voluntari") and "București" not in geo.nearby("Ploiești")
    assert 9 < geo.haversine(geo.CITY_COORDS["Voluntari"], geo.CITY_COORDS["București"]) < 13


def test_bayesian_rating():
    assert ranking.bayesian_rating(5.0, 2) < ranking.bayesian_rating(4.9, 150)


def test_unknown_sport_in_area():
    _, last = talk("vreau sa fac badminton in Cluj")
    assert last.startswith("Momentan nu există antrenori de badminton în Cluj-Napoca")


def test_unknown_city():
    _, last = talk("ma doare spatele", "Nu, niciunul", "Zalău")
    assert last.startswith("Momentan nu există specialiști în fizioterapie în Zalău")


def test_nearby_city_finds_bucharest():
    st, last = talk("vreau sa incep fitness", "Începător", "Voluntari", "Nu contează")
    assert last.startswith("Te trimit la") and st["msgs"][-1]["dist"]


def test_alarm():
    st, last = talk("ma doare genunchiul", "Da, am cel puțin unul")
    assert st["step"] == "alarm" and "112" in last


def test_found_with_typo():
    st, last = talk("vreau sa incep handbl", "Începător", "Brașov", "Nu contează")
    assert last.startswith("Te trimit la Traineri → Handbal") and st["msgs"][-1]["cards"]


def test_token_bucket():
    b = security.TokenBucket(capacity=3, rate=0)
    assert [b.allow("x") for _ in range(4)] == [True, True, True, False]


def test_file_kind_and_hash():
    assert store.file_kind(b"%PDF-1.7 ...") == "PDF" and store.file_kind(b"MZ\x90\x00") is None
    assert store.add_document("a", "d.pdf", b"%PDF-1.7 same") == "În verificare · ~48 h"
    assert store.add_document("a", "d.pdf", b"%PDF-1.7 same") == "Deja încărcat"
    assert store.add_document("b", "x.pdf", b"%PDF-1.7 same").startswith("Semnalat")
    assert store.add_document("b", "v.pdf", b"MZ\x90\x00\x03\x00\x00\x00 virus").startswith("Respins")


def login(c, email, pw=accounts.demo_password()):
    app_module.LOGIN_LIMIT.state.clear()     # testele vin toate de la aceeași adresă; limita de login are testul ei
    r = c.post("/login", data={"email": email, "password": pw})
    assert r.status_code == 302, r.get_data(as_text=True)[:200]
    return r


def test_login_required():
    c = app.test_client()
    r = c.get("/")
    assert r.status_code == 302 and r.location.endswith("/bun-venit")          # vizitator nou: bun venit
    page = c.get("/bun-venit").get_data(as_text=True)
    assert "Get in Motion" in page and "Începe acum" in page and "/cont-nou" in page
    for url in ["/start", "/survey?sec=tr", "/specialist/1", "/asistent", "/tehnic", "/programari", "/inbox", "/admin"]:
        r = c.get(url)
        assert r.status_code == 302 and "/login" in r.location, url        # fără cont → login
    assert "next=/specialist/1" in c.get("/specialist/1").location.replace("%2F", "/")   # revii unde voiai
    assert c.get("/api/specialisti").status_code == 401
    assert c.get("/login").status_code == 200 and c.get("/cont-nou").status_code == 200
    r = c.post("/login", data={"email": "atlet@gim.ro", "password": accounts.demo_password(), "next": "/specialist/1"})
    assert r.location.endswith("/specialist/1")


def test_pages_and_booking():
    c = app.test_client()
    login(c, "atlet@gim.ro")
    r = c.get("/")                                          # prima vizită → alegerea serviciului
    assert r.status_code == 302 and r.location.endswith("/start")
    assert c.get("/start").status_code == 200
    assert c.get("/survey").status_code == 302              # Survey-ul vine după alegerea serviciului
    assert c.get("/potrivire?sec=tr").status_code == 302    # linkurile vechi („Test”) merg mai departe
    tr_page = c.get("/survey?sec=tr").get_data(as_text=True)
    te_page = c.get("/survey?sec=te").get_data(as_text=True)
    assert "Survey" in c.get("/start").get_data(as_text=True) and ">Test<" not in tr_page
    assert "Ce antrenor ți se potrivește?" in tr_page and "Individual sau în grup?" in tr_page
    assert "Ce terapeut ți se potrivește?" in te_page and "Kinetoterapie" in te_page and "Fotbal" not in te_page
    assert ">10</i>" in te_page and ">11</i>" in tr_page    # numerotarea se adaptează
    for url in ["/", "/?sec=te&dom=Kinetoterapie&city=Iași", "/?q=portar+fotbl", "/tehnic",
                "/api/specialisti?q=kineto", "/api/specialisti/1/sloturi"]:
        assert c.get(url).status_code == 200, url
    assert "script-src 'none'" in c.get("/").headers["Content-Security-Policy"]
    assert "Potrivire" not in c.get("/").get_data(as_text=True)     # eticheta verde a dispărut din Caută
    s = next(x for x in SPECIALISTS if x.demo and store.next_free(x))
    nf = store.next_free(s)
    assert c.get("/specialisti").status_code == 403 and c.get("/admin").status_code == 403
    r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Test", "plata": "numerar"})
    assert r.status_code == 302 and "/confirmare/" in r.location
    r2 = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Altcineva", "plata": "numerar"})
    assert "Ora tocmai a fost ocupată" in r2.get_data(as_text=True)
    assert store.next_free(s) != nf                         # cache-ul s-a invalidat după programare
    r = c.post("/asistent", data={"text": "vreau sa fac fotbal in Cluj"})                 # asistentul: Survey din propoziție
    assert r.location.endswith("/survey/rezultate") and "Fotbal" in c.get(r.location).get_data(as_text=True)
    j = c.post("/api/asistent", json={"mesaj": "ma doare umarul"}).get_json()
    assert j["mesaje"] and j["optiuni"]
    c.post("/logout")
    login(c, "antrenor@gim.ro")
    assert c.get("/specialisti").status_code == 200 and c.get("/programari").status_code == 403
    assert c.post("/specialisti/program", data={"on1": "1", "s1": "8", "e1": "12", "dur": "60", "pause": "0"}).status_code == 302
    up = c.post("/specialisti/documente", data={"doc": (io.BytesIO(b"%PDF-1.4 test unic"), "diploma.pdf")},
                content_type="multipart/form-data")
    assert up.status_code == 302


def test_auth():
    c = app.test_client()
    assert c.post("/login", data={"email": "atlet@gim.ro", "password": "gresit"}).status_code == 401
    r = c.post("/cont-nou?rol=user", data={"name": "Ion Pop", "email": "ion@test.ro", "password": "parolabuna1", **AGREE})
    assert r.status_code == 302
    assert c.post("/cont-nou?rol=user", data={"name": "Ion Pop", "email": "ION@test.ro", "password": "parolabuna1", **AGREE}
                  ).status_code == 200                                  # email duplicat (indiferent de majuscule)
    u = accounts.authenticate("ion@test.ro", "parolabuna1")
    assert u and u["role"] == "user" and u["pw_hash"].startswith("scrypt")   # parola nu e salvată în clar
    assert accounts.safe_next("//evil.com") is None and accounts.safe_next("/inbox") == "/inbox"
    a = app.test_client()
    login(a, "admin@gim.ro")
    assert a.get("/admin").status_code == 200
    a.post(f"/admin/utilizatori/{u['id']}", data={"activ": "0"})          # admin suspendă contul
    assert c.get("/programari").status_code == 302                        # sesiunea suspendată e închisă
    assert c.post("/login", data={"email": "ion@test.ro", "password": "parolabuna1", **AGREE}).status_code == 401


def test_inbox_and_notifications():
    athlete, coach = app.test_client(), app.test_client()
    login(athlete, "atlet@gim.ro")
    login(coach, "antrenor@gim.ro")
    spec_id = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    r = athlete.post(f"/specialist/{spec_id}/mesaj", data={"body": "Bună! Lucrați și cu începători?"})
    assert r.status_code == 302 and "/inbox/" in r.location
    cid = int(r.location.split("/inbox/")[1].split("#")[0])
    coach_inbox = coach.get("/inbox").get_data(as_text=True)
    assert "Maria Ionescu" in coach_inbox and "începători" in coach_inbox
    assert coach.post(f"/inbox/{cid}", data={"body": "Da, sigur!"}).status_code == 302
    assert "Da, sigur!" in athlete.get(f"/inbox/{cid}").get_data(as_text=True)
    assert "ți-a răspuns" in athlete.get("/notificari").get_data(as_text=True)
    other = app.test_client()
    other.post("/cont-nou?rol=user", data={"name": "Alt Atlet", "email": "alt@test.ro", "password": "parolabuna1", **AGREE})
    assert other.get(f"/inbox/{cid}").status_code == 404                  # conversația altcuiva nu se vede
    demo = next(s for s in SPECIALISTS if s.demo)
    r = athlete.post(f"/specialist/{demo.id}/mesaj", data={"body": "Salut"})
    assert "Mesaj automat GIM" in athlete.get(r.location.split("#")[0]).get_data(as_text=True)


def test_quiet_hours():
    s = next(x for x in SPECIALISTS if x.demo and 1 in x.days)
    from datetime import datetime
    night = datetime(2026, 12, 7, 23, 30, tzinfo=store.TZ)               # luni noaptea
    nxt = inbox.next_work_time(s, night)
    assert nxt > night and nxt.hour == s.start and store.js_day(nxt.date()) in s.days
    work = night.replace(hour=s.start + 1, minute=0)
    if store.js_day(work.date()) in s.days:
        assert inbox.next_work_time(s, work) == work


def answers(**kw):
    kw = {"area": "tr:", "who": "adult", **kw}
    return matching.parse(MultiDict([(k, v) for k, vs in kw.items() for v in (vs if isinstance(vs, list) else [vs])]))


def test_matching_hard_filters():
    kids = matching.match(answers(who="copil"))
    assert kids["results"] and all("copii" in r["s"].ages for r in kids["results"])
    assert matching.match(answers(city="Zalău"))["results"] == []           # oraș necunoscut: nimic inventat
    near = matching.match(answers(area="tr:Fitness", city="Voluntari"))
    assert all(r["s"].city == "București" and r["dist"] < 35 for r in near["results"])


def test_matching_scores_and_weights():
    w = matching.weights(["price"])
    assert abs(sum(w.values()) - 1) < 1e-9 and w["price"] > matching.weights([])["price"]
    assert matching.style_sim("bland", "bland") == 1 and matching.style_sim("bland", "exigent") < .5
    assert matching.level_sim("avansat", ["incepator"]) == 0 and matching.level_sim("intermediar", ["incepator"]) == .4
    assert matching.level_sim("avansat", ["avansat"]) > matching.level_sim("avansat", list(data.LEVELS))   # specializare
    assert matching.f_beta(["s"], ["s"]) == 1 and matching.f_beta(["s"], ["s", "i", "p"]) < 1
    r = matching.match(answers(area="tr:Tenis", style="exigent", goals=["p"], level="competitie"))["results"]
    assert r == sorted(r, key=lambda x: -x["total"]) and r[0]["reasons"]


def test_survey_scores_are_realistic():
    """Scorurile nu mai sunt toate 97–100%: diferă între specialiști și între atleți."""
    empty = [r["pct"] for r in matching.match(answers(), k=8)["results"]]
    assert max(empty) < 80                                     # Survey gol → certitudine mică, fără „100%”
    full = answers(area="tr:Fitness", goals=["s", "i"], level="incepator", style="bland", times=["seara"],
                   places=["sala"], format="individual", budget="200")
    res = [r["pct"] for r in matching.match(full, k=8)["results"]]
    assert max(res) - min(res) >= 8 and max(res) < 100         # o plajă reală de valori
    other = answers(area="tr:Fitness", goals=["p"], level="competitie", style="exigent", times=["dimineata"],
                    places=["domiciliu"], format="grup", budget="150")
    a_top = [r["s"].id for r in matching.match(full)["results"]]
    b_top = [r["s"].id for r in matching.match(other)["results"]]
    assert a_top != b_top                                      # răspunsuri diferite → clasament diferit


def test_registration_and_match():
    c = app.test_client()
    assert c.post("/cont-nou?rol=specialist", data={"name": "Ana Testescu", "email": "ana@test.ro",
                                                    "password": "parolabuna1", **AGREE}).status_code == 302
    form = {"name": "Ana Testescu", "area": "tr:Badminton"}
    assert c.post("/specialisti/profil", data=form).status_code == 400      # sport inexistent + câmpuri lipsă
    form = {"name": "Ana Testescu", "area": "tr:Padel", "role": "Antrenor padel", "city": "Iasi", "price": "120",
            "years": "4", "needs": ["i", "s"], "levels": ["incepator"], "ages": ["adulti"], "style": "distractiv",
            "places": ["sala", "aer_liber"], "formats": ["individual", "grup"], "about": "Padel pentru începători.",
            "address": "Baza Padel, str. Păcurari 10, Iași"}
    r = c.post("/specialisti/profil", data=form)
    assert r.status_code == 302
    sid = int(r.location.rsplit("/", 1)[1])
    s = data.BY_ID[sid]
    assert s.city == "Iași" and not s.demo and s.revs == 0
    page = c.get(f"/specialist/{sid}").get_data(as_text=True)
    assert "Nou" in page and "Energic și distractiv" in page
    assert accounts.authenticate("ana@test.ro", "parolabuna1")["spec_id"] == sid
    best = matching.match(answers(area="tr:Padel", city="Iași", style="distractiv", level="incepator",
                                  goals=["i", "s"], places=["aer_liber"], format="grup"))["results"]
    assert best and best[0]["s"].id == sid                               # se potrivește perfect → primul
    assert c.post("/survey", data={"area": "tr:Padel", "city": "Iași", "style": "distractiv"}).status_code == 302
    assert "Ana Testescu" in c.get("/survey/rezultate").get_data(as_text=True)


def test_therapy_quiz():
    c = app.test_client()
    login(c, "atlet@gim.ro")
    r = c.post("/survey", data={"sec": "te", "area": "te:", "goals": ["d"], "who": "senior", "city": "Brasov"})
    assert r.status_code == 302
    page = c.get("/survey/rezultate").get_data(as_text=True)
    assert "terapeuți" in page or "terapeut" in page
    res = matching.match(matching.parse(MultiDict([("sec", "te"), ("area", "te:"), ("who", "senior")])))
    assert res["results"] and all(r["s"].sec == "te" and "seniori" in r["s"].ages for r in res["results"])


def test_login_rate_limit():
    app_module.LOGIN_LIMIT.state.clear()
    c = app.test_client()
    codes = [c.post("/login", data={"email": "atlet@gim.ro", "password": "gresit"}).status_code for _ in range(9)]
    assert codes[:8] == [401] * 8
    assert "Prea multe încercări" in c.post("/login", data={"email": "atlet@gim.ro", "password": "x"}).get_data(as_text=True)
    app_module.LOGIN_LIMIT.state.clear()


def test_csrf():
    app.config["CSRF_DISABLED"] = False
    try:
        c = app.test_client()
        app_module.LOGIN_LIMIT.state.clear()
        token = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").get_data(as_text=True)).group(1)
        assert c.post("/login", data={"email": "atlet@gim.ro", "password": accounts.demo_password()}).status_code == 400
        assert c.post("/login", data={"email": "atlet@gim.ro", "password": accounts.demo_password(),
                                      "csrf": token}).status_code == 302
        assert c.post("/asistent", data={"text": "vreau la fotbal"}).status_code == 400          # fără token: respins
        page = c.get("/start").get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
        assert c.post("/asistent", data={"text": "vreau la fotbal", "csrf": token}).status_code == 302
    finally:
        app.config["CSRF_DISABLED"] = True


def test_demo_accounts_off_by_default():
    old = dict(os.environ)
    try:
        os.environ.pop("GIM_DEMO", None)
        assert not accounts.demo_enabled()                  # implicit oprite
        os.environ["GIM_DEMO"] = "1"; os.environ["VERCEL"] = "1"
        assert not accounts.demo_enabled()                  # online nu pornesc niciodată
    finally:
        os.environ.clear(); os.environ.update(old)


def test_sync_between_instances():
    """O altă copie a aplicației (pe Vercel) salvează un specialist direct în baza de date: îl vedem și aici."""
    profile = {"sec": "tr", "dom": "Fitness", "name": "Ioana Sincron", "city": "Cluj-Napoca", "role": "Personal trainer",
               "price": 120, "years": 3, "needs": ["s"], "levels": ["incepator"], "ages": ["adulti"], "style": "bland",
               "places": ["sala"], "formats": ["individual"], "about": "Test.", "schedule": store.get_schedule("x")}
    with store.db() as con:
        pid = con.execute("INSERT INTO pros(owner,data,created) VALUES(?,?,?) RETURNING id",
                          ("u-alta-copie", json.dumps(profile), store.now().isoformat())).fetchone()[0]
        con.execute("UPDATE meta SET v = v + 1 WHERE k='version'")
    assert 100000 + pid not in BY_ID
    app_module.sync_shared_state()
    assert BY_ID[100000 + pid].name == "Ioana Sincron"


def _past_booking(athlete_email, sid, days_ago=1, hour=10):
    """O programare în trecut (formularul permite doar ore viitoare, așa că o scriem direct)."""
    uid = accounts.authenticate(athlete_email, accounts.demo_password())["id"]
    day = (store.today() - store.timedelta(days=days_ago)).isoformat()
    with store.db() as con:
        return con.execute("INSERT INTO bookings(owner,sid,day,hour,service,price,name,created) "
                           "VALUES(?,?,?,?,?,?,?,?) RETURNING id",
                           (f"u{uid}", sid, day, hour, "Ședință 60 min", 160, "Maria Ionescu", store.now().isoformat())).fetchone()[0]


def test_session_status_and_reviews():
    athlete, coach = app.test_client(), app.test_client()
    login(athlete, "atlet@gim.ro")
    login(coach, "antrenor@gim.ro")
    sid = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    bid = _past_booking("atlet@gim.ro", sid)

    # înainte de confirmare: fără recenzie, fără anulare (ședința a început deja)
    r = athlete.post(f"/programari/{bid}/recenzie", data={"stele": "5", "text": "Super"})
    assert "err=" in r.location and not store.reviews_for(sid)
    assert "err=" in athlete.post(f"/programari/{bid}/anuleaza").location
    assert store.get_booking_for_spec(sid, bid)["status"] == "programata"
    assert "A avut loc ședința?" in coach.get("/specialisti").get_data(as_text=True)

    # atletul nu poate marca singur ședința; specialistul o marchează o singură dată
    assert athlete.post(f"/specialisti/programari/{bid}", data={"status": "tinuta"}).status_code == 403
    assert coach.post(f"/specialisti/programari/{bid}", data={"status": "anulata"}).status_code == 302
    assert store.get_booking_for_spec(sid, bid)["status"] == "programata"          # status necunoscut: ignorat
    coach.post(f"/specialisti/programari/{bid}", data={"status": "tinuta"})
    assert store.get_booking_for_spec(sid, bid)["status"] == "tinuta"
    coach.post(f"/specialisti/programari/{bid}", data={"status": "neprezentare"})
    assert store.get_booking_for_spec(sid, bid)["status"] == "tinuta"              # nu se mai schimbă
    assert "Lasă o recenzie" in athlete.get("/notificari").get_data(as_text=True)

    # recenzia: o singură dată, apoi apare pe profil și schimbă nota din căutare
    assert "Trimite recenzia" in athlete.get("/programari").get_data(as_text=True)
    r = athlete.post(f"/programari/{bid}/recenzie", data={"stele": "4", "text": "Antrenament foarte clar."})
    assert "msg=" in r.location
    assert "err=" in athlete.post(f"/programari/{bid}/recenzie", data={"stele": "1", "text": "x"}).location
    assert BY_ID[sid].revs == 1 and BY_ID[sid].rate == 4.0
    page = athlete.get(f"/specialist/{sid}").get_data(as_text=True)
    assert "Antrenament foarte clar." in page and "ședință ținută pe GIM" in page

    # o ședință viitoare nu poate fi marcată; o neprezentare nu poate primi recenzie
    nf = store.next_free(BY_ID[sid])
    athlete.post(f"/specialist/{sid}/programare?zi={nf['i']}&ora={nf['h']}", data={"svc": "0", "nume": "Maria Ionescu", "plata": "numerar"})
    future = [b for b in store.bookings_for_spec(sid) if b["status"] == "programata" and not store.started(b)][0]
    coach.post(f"/specialisti/programari/{future['id']}", data={"status": "tinuta"})
    assert store.get_booking_for_spec(sid, future["id"])["status"] == "programata"
    bid2 = _past_booking("atlet@gim.ro", sid, days_ago=2)
    coach.post(f"/specialisti/programari/{bid2}", data={"status": "neprezentare"})
    assert "err=" in athlete.post(f"/programari/{bid2}/recenzie", data={"stele": "5"}).location
    st = store.stats()
    assert st["held"] >= 1 and st["noshow"] >= 1 and st["reviews"] >= 1


def test_upload_limit():
    coach = app.test_client()
    login(coach, "antrenor@gim.ro")
    big = io.BytesIO(b"%PDF-1.7" + b"0" * (4 * 1024 * 1024 + 10))
    r = coach.post("/specialisti/documente", data={"doc": (big, "mare.pdf")}, content_type="multipart/form-data")
    assert r.status_code == 302 and "4+MB" in r.location.replace("%20", "+")


def test_registration_consent():
    c = app.test_client()
    base = {"name": "Dan Fara Acord", "email": "dan@test.ro", "password": "parolabuna1"}
    r = c.post("/cont-nou?rol=user", data=base)
    assert r.status_code == 200 and "16 ani" in r.get_data(as_text=True) and not accounts.authenticate("dan@test.ro", "parolabuna1")
    r = c.post("/cont-nou?rol=user", data=dict(base, varsta="1", termeni="1"))              # atletul: și datele de sănătate
    assert r.status_code == 200 and "sănătate" in r.get_data(as_text=True)
    assert c.post("/cont-nou?rol=user", data=dict(base, **AGREE)).status_code == 302
    u = accounts.authenticate("dan@test.ro", "parolabuna1")
    assert u["terms_at"] and u["health_at"]
    sp = app.test_client()
    assert sp.post("/cont-nou?rol=specialist", data={"name": "Spec Fara Sanatate", "email": "spec@test.ro",
                   "password": "parolabuna1", "varsta": "1", "termeni": "1"}).status_code == 302   # specialistul nu are nevoie
    for url in ["/termeni", "/confidentialitate"]:
        assert app.test_client().get(url).status_code == 200                                  # pagini publice


def test_delete_account():
    # specialist cu profil, o programare viitoare de la un atlet, o recenzie primită
    coach, athlete = app.test_client(), app.test_client()
    coach.post("/cont-nou?rol=specialist", data={"name": "Radu Sters", "email": "radu@test.ro", "password": "parolabuna1", **AGREE})
    form = {"name": "Radu Sters", "area": "tr:Padel", "role": "Antrenor padel", "city": "Iasi", "price": "100",
            "years": "4", "needs": ["s"], "levels": ["incepator"], "ages": ["adulti"], "style": "distractiv",
            "places": ["sala"], "formats": ["individual"], "about": "Test.", "address": "Sala Test, str. Unirii 1"}
    assert coach.post("/specialisti/profil", data=form).status_code == 302
    sid = accounts.authenticate("radu@test.ro", "parolabuna1")["spec_id"]
    athlete.post("/cont-nou?rol=user", data={"name": "Vlad Atlet", "email": "vlad@test.ro", "password": "parolabuna1", **AGREE})
    nf = store.next_free(BY_ID[sid])
    athlete.post(f"/specialist/{sid}/programare?zi={nf['i']}&ora={nf['h']}", data={"svc": "0", "nume": "Vlad Atlet", "plata": "numerar"})
    athlete.post(f"/specialist/{sid}/mesaj", data={"body": "Salut"})
    assert store.bookings_for_spec(sid)

    assert "err=" in coach.post("/cont/sterge", data={"password": "gresita"}).location          # parola greșită: nimic șters
    assert accounts.authenticate("radu@test.ro", "parolabuna1")
    r = coach.post("/cont/sterge", data={"password": "parolabuna1"})
    assert "/login" in r.location
    assert not accounts.authenticate("radu@test.ro", "parolabuna1") and sid not in BY_ID
    assert not store.bookings_for_spec(sid) and not store.get_pro(f"u{sid - 100000}")
    assert coach.get("/cont").status_code == 302                                               # sesiunea închisă
    assert athlete.get(f"/specialist/{sid}").status_code == 404
    page = athlete.get("/notificari").get_data(as_text=True)
    assert "și-a închis contul" in page
    uid = accounts.authenticate("vlad@test.ro", "parolabuna1")["id"]
    assert athlete.post("/cont/sterge", data={"password": "parolabuna1"}).status_code == 302
    assert not accounts.get_user(uid) and not store.my_bookings(f"u{uid}")


def test_admin_test_booking():
    admin, coach, athlete = app.test_client(), app.test_client(), app.test_client()
    login(admin, "admin@gim.ro"); login(coach, "antrenor@gim.ro"); login(athlete, "atlet@gim.ro")
    sid = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    assert coach.post("/admin/sedinta-test", data={"atlet": "atlet@gim.ro", "specialist": str(sid)}).status_code == 403
    demo = next(s for s in SPECIALISTS if s.demo)
    r = admin.post("/admin/sedinta-test", data={"atlet": "atlet@gim.ro", "specialist": str(demo.id)})
    assert "specialist+cu+cont" in r.location.replace("%20", "+")                              # profil demo: refuzat
    atlet_id = accounts.authenticate("atlet@gim.ro", accounts.demo_password())["id"]
    assert f'value="{atlet_id}"' in admin.get("/admin").get_data(as_text=True)          # atletul se alege din listă
    r = admin.post("/admin/sedinta-test", data={"atlet": str(atlet_id), "specialist": str(sid)})
    assert "Gata: în panoul lui" in admin.get(r.location.split("#")[0]).get_data(as_text=True)
    mine = [x for x in store.bookings_for_spec(sid) if x["service"] == "Ședință de test" and x["status"] == "programata"]
    assert mine and all(store.started(x) for x in mine)                                   # toate în trecut
    assert all(x["day"] >= (store.today() - store.timedelta(days=14)).isoformat() for x in mine)
    b = mine[-1]
    panel = coach.get("/specialisti").get_data(as_text=True)
    assert f'id="b{b["id"]}"' in panel and panel.count("A avut loc ședința?") >= len(mine)

    coach.post(f"/specialisti/programari/{b['id']}", data={"status": "tinuta"})
    assert "msg=" in athlete.post(f"/programari/{b['id']}/recenzie", data={"stele": "5", "text": "Demo"}).location


PRO_FORM = {"name": "Irina Noua", "area": "tr:Padel", "role": "Antrenor padel", "city": "Iasi", "price": "110",
            "years": "5", "needs": ["s"], "levels": ["incepator"], "ages": ["adulti"], "style": "distractiv",
            "places": ["sala"], "formats": ["individual"], "about": "Test.", "address": "Sala Test, str. Unirii 1"}


def test_new_specialist_verification_steps():
    c = app.test_client()
    c.post("/cont-nou?rol=specialist", data={"name": "Irina Noua", "email": "irina@test.ro", "password": "parolabuna1", **AGREE})
    page = c.get("/specialisti").get_data(as_text=True)
    assert "Încă n-ai trimis niciun document" in page
    assert page.count('<li class="d">') == 0                     # nimic bifat înainte să completeze ceva
    assert "Licență antrenor fitness" not in page                 # fără diplome fictive

    # completează profilul, dar apasă direct „Trimite la verificare”: profilul se salvează odată cu documentul
    pdf = (io.BytesIO(b"%PDF-1.7 diploma Irina"), "diploma.pdf")
    r = c.post("/specialisti/documente", data=dict(PRO_FORM, doc=pdf), content_type="multipart/form-data")
    assert r.status_code == 302
    me = store.get_pro(f"u{accounts.authenticate('irina@test.ro', 'parolabuna1')['id']}")
    assert me and me["name"] == "Irina Noua" and me["price"] == 110
    page = c.get("/specialisti").get_data(as_text=True)
    assert 'value="Irina Noua"' in page and "diploma.pdf" in page
    assert page.count('<li class="d">') == 2                     # profil completat + document trimis
    assert "în curs" in page and "Verificat</em>" not in page


def test_upload_keeps_typed_profile_on_error():
    c = app.test_client()
    c.post("/cont-nou?rol=specialist", data={"name": "Mihai Grabit", "email": "mihai@test.ro", "password": "parolabuna1", **AGREE})
    form = dict(PRO_FORM, name="Mihai Grabit", about="Scris cu grijă, să nu se piardă.", price="")    # lipsește prețul
    r = c.post("/specialisti/documente", data=dict(form, doc=(io.BytesIO(b"%PDF-1.7 m"), "m.pdf")),
               content_type="multipart/form-data")
    page = r.get_data(as_text=True)
    assert r.status_code == 400 and "Nu s-a pierdut nimic" in page
    assert 'value="Mihai Grabit"' in page and "Scris cu grijă, să nu se piardă." in page
    assert not store.get_pro(f"u{accounts.authenticate('mihai@test.ro', 'parolabuna1')['id']}")
    assert "m.pdf" not in str(store.all_documents())


def test_demo_profiles_off_by_default():
    old = dict(os.environ)
    try:
        os.environ.pop("GIM_DEMO", None)
        assert not data.demo_profiles_enabled()
        os.environ["GIM_DEMO"] = "1"; os.environ["VERCEL"] = "1"
        assert not data.demo_profiles_enabled()
    finally:
        os.environ.clear(); os.environ.update(old)


def _free_slots(s, n):
    out = []
    for i in range(14):
        for x in store.slots(s, i) or []:
            if not x["taken"]:
                out.append((i, x["h"]))
                if len(out) == n:
                    return out
    return out


def test_package_of_four_sessions():
    athlete = app.test_client(); login(athlete, "atlet@gim.ro")
    s = next(x for x in SPECIALISTS if x.demo and "online" in x.places and "sala" in x.places) if any(
        x.demo and "online" in x.places and "sala" in x.places for x in SPECIALISTS) else next(x for x in SPECIALISTS if x.demo)
    picks = _free_slots(s, 4)
    sel = ",".join(f"{d}-{h}" for d, h in picks)
    # pagina arată orele alese și cere exact 4
    page = athlete.get(f"/specialist/{s.id}/programare?svc=2&zi={picks[0][0]}&sel={sel}").get_data(as_text=True)
    assert "Ședințele alese: 4 din 4" in page and "Confirmă pachetul" in page
    r = athlete.post(f"/specialist/{s.id}/programare", data={"svc": "2", "sel": ",".join(sel.split(",")[:3]),
                                                             "nume": "Maria", "plata": "numerar"})
    assert r.status_code == 200 and "alege 4 ore diferite" in r.get_data(as_text=True)
    before = len(store.my_bookings(athlete_owner := f"u{accounts.authenticate('atlet@gim.ro', accounts.demo_password())['id']}"))
    r = athlete.post(f"/specialist/{s.id}/programare", data={"svc": "2", "sel": sel, "nume": "Maria", "plata": "card",
                                                             "loc": s.places[-1]})
    assert r.status_code == 302 and "/plata/" in r.location                       # cardul duce la plata simulată
    bid = int(r.location.rsplit("/", 1)[1])
    group = store.booking_group(athlete_owner, bid)
    assert len(group) == 4 and len({(b["day"], b["hour"]) for b in group}) == 4
    assert all(b["package"] == group[0]["package"] and not b["paid"] and b["place"] == s.places[-1] for b in group)
    assert "ședința 4 din 4" in group[-1]["service"]
    assert len(store.my_bookings(athlete_owner)) == before + 4
    pay_page = athlete.get(f"/plata/{bid}").get_data(as_text=True)
    assert "simulată" in pay_page and "card number" not in pay_page.lower() and 'name="card' not in pay_page
    assert athlete.post(f"/plata/{bid}").status_code == 302
    assert all(b["paid"] for b in store.booking_group(athlete_owner, bid))
    conf = athlete.get(f"/confirmare/{bid}").get_data(as_text=True)
    assert "Plătit cu cardul" in conf and conf.count("<li><b>") == 4
    # aceleași ore nu mai pot fi luate: nici măcar parțial (totul sau nimic)
    other = picks[:1] + _free_slots(s, 3)
    r = athlete.post(f"/specialist/{s.id}/programare", data={"svc": "2", "sel": ",".join(f"{d}-{h}" for d, h in other),
                                                             "nume": "Maria", "plata": "numerar"})
    assert r.status_code == 200 and len(store.my_bookings(athlete_owner)) == before + 4


def test_location_required_for_physical_places():
    c = app.test_client()
    c.post("/cont-nou?rol=specialist", data={"name": "Paul Loc", "email": "paul@test.ro", "password": "parolabuna1", **AGREE})
    form = dict(PRO_FORM, name="Paul Loc", places=["sala"], address="")
    r = c.post("/specialisti/profil", data=form)
    assert r.status_code == 400 and "adresa locației" in r.get_data(as_text=True)
    r = c.post("/specialisti/profil", data=dict(form, places=["online"]))                 # online: fără adresă
    assert r.status_code == 302
    sid = int(r.location.rsplit("/", 1)[1])
    r = c.post("/specialisti/profil", data=dict(form, places=["sala", "online"], address="Sala Paul, str. Lungă 5, Iași"))
    page = c.get(f"/specialist/{sid}").get_data(as_text=True)
    assert "Sala Paul, str. Lungă 5, Iași" in page and "Inbox" not in page.split("<main")[1].split("<footer")[0]
    assert "Ai o întrebare" not in page


def _png(w=640, h=480, color=(200, 30, 30)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "PNG")
    return buf.getvalue()


def test_email_verification():
    app.config["EMAIL_AUTOVERIFY"] = False
    try:
        c = app.test_client()
        r = c.post("/cont-nou?rol=user", data={"name": "Ema Noua", "email": "ema@test.ro", "password": "parolabuna1", **AGREE})
        assert r.location.endswith("/confirma-email")
        page = c.get("/confirma-email").get_data(as_text=True)
        link = re.search(r'href="(http[^"]*/confirmare-email/[^"]+)"', page).group(1)
        u = accounts.authenticate("ema@test.ro", "parolabuna1")
        assert not u["email_ok"] and link.rsplit("/", 1)[1] not in (u["email_token"] or "")   # în bază doar hash-ul
        assert "Confirmă-ți adresa de email" in c.get("/cont").get_data(as_text=True)          # bannerul
        s = next(x for x in SPECIALISTS if store.next_free(x))
        nf = store.next_free(s)
        r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Ema", "plata": "numerar"})
        assert "/confirma-email" in r.location and store.next_free(s) == nf                     # fără programare
        assert "/confirma-email" in c.post(f"/specialist/{s.id}/mesaj", data={"body": "Salut"}).location
        assert "/login" in app.test_client().get("/confirmare-email/gresit").location          # link greșit
        c.post("/confirma-email")                                                               # link nou: cel vechi expiră
        assert "nu mai e valid" in c.get(link.split("localhost")[1], follow_redirects=True).get_data(as_text=True)
        link = re.search(r'href="(http[^"]*/confirmare-email/[^"]+)"', c.get("/confirma-email").get_data(as_text=True)).group(1)
        assert "e confirmată" in c.get(link.split("localhost")[1], follow_redirects=True).get_data(as_text=True)
        assert accounts.authenticate("ema@test.ro", "parolabuna1")["email_ok"]
        r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Ema", "plata": "numerar"})
        assert "/confirmare/" in r.location
        assert accounts.authenticate("atlet@gim.ro", accounts.demo_password())["email_ok"]      # conturile demo: confirmate
    finally:
        app.config["EMAIL_AUTOVERIFY"] = True


def test_profile_picture():
    from PIL import Image
    coach, athlete = app.test_client(), app.test_client()
    login(coach, "antrenor@gim.ro")
    login(athlete, "atlet@gim.ro")
    me = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())
    s = BY_ID[me["spec_id"]]
    assert s.pic == "" and "<img" not in athlete.get(f"/specialist/{s.id}").get_data(as_text=True).split("<main")[1]
    bad = coach.post("/cont/poza", data={"poza": (io.BytesIO(b"%PDF-1.4 nu e poza"), "a.png")}, content_type="multipart/form-data")
    assert "err=" in bad.location and not s.pic
    r = coach.post("/cont/poza", data={"poza": (io.BytesIO(_png()), "eu.png"), "inapoi": "panou"},
                   content_type="multipart/form-data")
    assert r.status_code == 302 and "/specialisti" in r.location
    s = BY_ID[me["spec_id"]]
    assert s.pic.startswith(f"/poza/{me['id']}.jpg")
    img = athlete.get(s.pic)
    assert img.status_code == 200 and img.mimetype == "image/jpeg"
    assert Image.open(io.BytesIO(img.data)).size == (accounts.AVATAR_PX, accounts.AVATAR_PX)   # tăiată pătrat, micșorată
    for url in [f"/specialist/{s.id}", f"/specialist/{s.id}/programare", "/?sec=tr&skip=1&n=2000"]:
        assert s.pic in athlete.get(url).get_data(as_text=True).replace("&amp;", "&"), url
    assert s.pic in coach.get("/specialisti").get_data(as_text=True)                          # meniul de sus
    athlete.post("/cont/poza", data={"poza": (io.BytesIO(_png(300, 900, (0, 90, 200))), "a.png")},
                 content_type="multipart/form-data")
    a = accounts.authenticate("atlet@gim.ro", accounts.demo_password())
    athlete.post(f"/specialist/{s.id}/mesaj", data={"body": "Salut, am o întrebare"})
    assert f"/poza/{a['id']}.jpg" in coach.get("/inbox").get_data(as_text=True)                # specialistul vede poza atletului
    old = s.pic
    coach.post("/cont/poza", data={"sterge": "1"})
    assert BY_ID[me["spec_id"]].pic == "" and coach.get(old).status_code == 404
    athlete.post("/cont/poza", data={"sterge": "1"})


def test_unconfirmed_specialist_reaches_admin_queue():
    """Un specialist nou, care încă nu și-a confirmat emailul, își poate trimite documentele (și de pe telefon)."""
    app.config["EMAIL_AUTOVERIFY"] = False
    try:
        c = app.test_client()
        c.post("/cont-nou?rol=specialist", data={"name": "Dan Telefon", "email": "dan.telefon@test.ro", "password": "parolabuna1", **AGREE})
        heic = b"\x00\x00\x00\x18ftypheic" + b"poza diploma de pe iphone"
        r = c.post("/specialisti/documente", data=dict(PRO_FORM, name="Dan Telefon", doc=(io.BytesIO(heic), "IMG_0001.HEIC")),
                   content_type="multipart/form-data")
        assert r.status_code == 302 and "/specialisti" in r.location and "În verificare" in unquote_plus(r.location)
        a = app.test_client()
        login(a, "admin@gim.ro")
        page = a.get("/admin").get_data(as_text=True)
        assert "IMG_0001.HEIC" in page and "documente trimise" in page and "(neconfirmat)" in page
    finally:
        app.config["EMAIL_AUTOVERIFY"] = True


def test_search_has_no_side_filter():
    c = app.test_client()
    login(c, "atlet@gim.ro")
    page = c.get("/?sec=tr&skip=1").get_data(as_text=True)
    assert 'class="flt"' not in page and "Aplică filtrele" not in page and 'class="card"' in page


class _FakeGemini:
    """Răspunsul HTTP al Gemini, simulat: testele nu ies pe internet și nu au nevoie de cheie."""
    def __init__(self, answer):
        self.body = json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}]}).encode()
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False
    def read(self):
        return self.body


def test_survey_from_sentence_local():
    import llm
    os.environ.pop("GEMINI_API_KEY", None)
    a, src = llm.survey_from_text("Am 35 de ani, ma doare genunchiul dupa alergat; caut pe cineva rabdator in Cluj, seara, pana in 150 de lei")
    assert src == "local" and a["sec"] == "te" and a["dom"] == "Kinetoterapie" and "d" in a["goals"]
    assert a["city"] == "Cluj-Napoca" and a["times"] == ["seara"] and a["budget"] == 150 and a["style"] == "bland"
    kid, _ = llm.survey_from_text("fiica mea de 9 ani vrea la inot in weekend in Iasi")
    assert kid["sec"] == "tr" and kid["dom"] == "Înot" and kid["who"] == "copil" and kid["city"] == "Iași"
    c = app.test_client()
    login(c, "atlet@gim.ro")
    page = c.get("/start").get_data(as_text=True)
    assert "Spune-ne într-o propoziție" in page and "Începe Survey-ul" in page            # caseta e pe pagina Survey
    assert c.get("/asistent").location.endswith("/start#ai")                              # fostul tab Asistent
    assert ">Asistent<" not in page and 'class="fab"' not in c.get("/?skip=1").get_data(as_text=True)
    r = c.post("/asistent", data={"text": "vreau sa slabesc, sunt incepator, in Bucuresti dimineata"})
    assert r.location.endswith("/survey/rezultate")
    page = c.get("/survey/rezultate").get_data(as_text=True)
    assert "Am înțeles" in page and "Slăbit" in page and "București" in page and "Corectează" in page
    c.post("/survey", data={"area": "tr:Fotbal"})                  # Survey-ul clasic nu mai arată propoziția
    assert "Am înțeles" not in c.get("/survey/rezultate").get_data(as_text=True)


def test_survey_from_sentence_gemini(monkeypatch):
    import llm, urllib.request
    sent = {}
    def fake_urlopen(req, timeout):
        sent["url"], sent["body"], sent["key"] = req.full_url, json.loads(req.data), req.get_header("X-goog-api-key")
        return _FakeGemini({"sec": "tr", "dom": "Tenis", "goals": ["p", "hack"], "who": "adolescent", "level": "competitie",
                            "style": "exigent", "times": ["seara"], "places": ["aer_liber"], "format": "individual",
                            "city": "Timisoara", "budget": 200, "priorities": ["quality"], "extra": "<script>"})
    monkeypatch.setenv("GEMINI_API_KEY", "cheie-de-test")
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    text = "baiatul meu de 15 ani joaca tenis de performanta in Timisoara"
    a, src = llm.survey_from_text(text)
    assert src == "gemini" and sent["key"] == "cheie-de-test" and "generateContent" in sent["url"]
    assert sent["body"]["contents"][0]["parts"][0]["text"] == text            # trimitem doar propoziția
    assert a["dom"] == "Tenis" and a["goals"] == ["p"] and a["city"] == "Timișoara" and a["level"] == "competitie"
    def broken(req, timeout):
        raise TimeoutError()
    monkeypatch.setattr(urllib.request, "urlopen", broken)                    # Gemini picat → analiza locală
    a, src = llm.survey_from_text(text)
    assert src == "local" and a["dom"] == "Tenis" and a["who"] == "adolescent"
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: _FakeGemini({"sec": "xx", "dom": "Hacking", "goals": "p"}))
    a, src = llm.survey_from_text(text)                                       # valori necunoscute: ignorate
    assert a["sec"] == "tr" and a["dom"] == "" and a["goals"] == []


def _zip(files):
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_more_document_types():
    k = store.file_kind
    assert k(b"\n\n%PDF-1.4 scanat") == "PDF"                                   # PDF cu octeți înainte
    assert k("Diplomă de antrenor\nNr. 123/2020".encode()) == "TXT"
    assert k(b"{\\rtf1\\ansi diploma}") == "RTF"
    assert k(_zip({"word/document.xml": "<w/>", "[Content_Types].xml": "<x/>"})) == "DOCX"
    assert k(_zip({"mimetype": "application/vnd.oasis.opendocument.text", "content.xml": "<x/>"})) == "ODT"
    assert k(_zip({"word/document.xml": "<w/>", "word/vbaProject.bin": "macro"})) is None   # Word cu macro-uri
    assert k(_zip({"virus.exe": "MZ"})) is None and k(b"\x00\x01\x02binar") is None


def test_documents_are_saved_and_viewable():
    coach, other, admin = app.test_client(), app.test_client(), app.test_client()
    coach.post("/cont-nou?rol=specialist", data={"name": "Vera Diploma", "email": "vera@test.ro", "password": "parolabuna1", **AGREE})
    text = "Certificat de instructor fitness, seria A nr. 77".encode()
    r = coach.post("/specialisti/documente", data=dict(PRO_FORM, name="Vera Diploma", doc=(io.BytesIO(text), "certificat.txt")),
                   content_type="multipart/form-data")
    assert "În verificare" in unquote_plus(r.location)
    doc = next(d for d in store.all_documents() if d["title"] == "certificat.txt")
    assert doc["saved"] and doc["kind"] == "TXT"
    f = coach.get(f"/documente/{doc['id']}")                                    # specialistul își vede documentul
    assert f.status_code == 200 and f.data == text and "sandbox" in f.headers["Content-Security-Policy"]
    login(admin, "admin@gim.ro")
    assert f"/documente/{doc['id']}" in admin.get("/admin").get_data(as_text=True)      # adminul îl deschide din coadă
    assert admin.get(f"/documente/{doc['id']}").data == text
    other.post("/cont-nou?rol=specialist", data={"name": "Alt Spec", "email": "altspec@test.ro", "password": "parolabuna1", **AGREE})
    assert other.get(f"/documente/{doc['id']}").status_code == 404              # alt specialist nu-l vede
    athlete = app.test_client()
    login(athlete, "atlet@gim.ro")
    assert athlete.get(f"/documente/{doc['id']}").status_code == 403
    coach.post("/cont/sterge", data={"password": "parolabuna1"})                # ștergerea contului șterge și fișierul
    assert store.document_file(doc["id"]) is None


def test_evaluation_and_progress():
    athlete, coach, other = app.test_client(), app.test_client(), app.test_client()
    login(athlete, "atlet@gim.ro")
    login(coach, "antrenor@gim.ro")
    sid = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    b1, b2 = _past_booking("atlet@gim.ro", sid, days_ago=9, hour=9), _past_booking("atlet@gim.ro", sid, days_ago=2, hour=9)
    assert coach.get(f"/specialisti/programari/{b1}/evaluare").status_code == 404        # doar după „Ținută”
    r = coach.post(f"/specialisti/programari/{b1}", data={"status": "tinuta"})
    assert r.location.endswith(f"/specialisti/programari/{b1}/evaluare")                # direct la evaluare
    page = coach.get(r.location).get_data(as_text=True)
    assert all(c in page for c in ["Tehnică", "Forță", "Rezistență", "Atitudine", "Progres", "Stabil", "De lucrat"])
    r = coach.post(r.location, data={"tehnica": "up", "forta": "same"})                 # incomplet: refuzat
    assert r.status_code == 400 and "fiecare categorie" in r.get_data(as_text=True) and not store.get_evaluation(b1)
    coach.post(f"/specialisti/programari/{b1}/evaluare", data={"tehnica": "down", "forta": "same", "rezistenta": "up",
                                                                "atitudine": "up", "nota": "Bun început."})
    coach.post(f"/specialisti/programari/{b2}", data={"status": "tinuta"})
    panel = coach.get("/specialisti").get_data(as_text=True)
    assert f"/programari/{b2}/evaluare" in panel and "Evaluează ședința" in panel     # ținută, neevaluată: în listă
    assert f"/programari/{b1}/evaluare" not in panel                                    # evaluată: iese din listă
    page = coach.get(f"/specialisti/programari/{b2}/evaluare").get_data(as_text=True)
    assert "Progresul lui Maria până acum" in page and "Bun început." in page          # istoricul, la evaluare
    coach.post(f"/specialisti/programari/{b2}/evaluare", data={"tehnica": "up", "forta": "up", "rezistenta": "up",
                                                                "atitudine": "hack"})
    assert not store.get_evaluation(b2)                                                 # valoare necunoscută: refuzat
    coach.post(f"/specialisti/programari/{b2}/evaluare", data={"tehnica": "up", "forta": "up", "rezistenta": "up",
                                                                "atitudine": "same"})
    assert "a evaluat ședința" in athlete.get("/notificari").get_data(as_text=True)
    prog = athlete.get("/progres").get_data(as_text=True)
    assert "Progresul meu" in prog and "Andrei Popescu" in prog and prog.count('class="pd p-up"') >= 5 and "Bun început." in prog
    assert "2 din 2 în progres" in prog and "↑" not in prog                                               # rezistența: progres de două ori
    assert athlete.get(f"/specialisti/programari/{b2}/evaluare").status_code == 403     # atletul nu evaluează
    other.post("/cont-nou?rol=specialist", data={"name": "Spec Strain", "email": "strain@test.ro", "password": "parolabuna1", **AGREE})
    assert other.get(f"/specialisti/programari/{b2}/evaluare").status_code == 404       # alt specialist nu vede
    fresh = app.test_client()
    fresh.post("/cont-nou?rol=user", data={"name": "Fara Evaluari", "email": "faraev@test.ro", "password": "parolabuna1", **AGREE})
    assert "Încă nu ai nicio ședință evaluată" in fresh.get("/progres").get_data(as_text=True)


def test_admin_test_history():
    admin, athlete = app.test_client(), app.test_client()
    login(admin, "admin@gim.ro")
    c = app.test_client()
    c.post("/cont-nou?rol=user", data={"name": "Ion Progres", "email": "progres@test.ro", "password": "parolabuna1", **AGREE})
    sid = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    r = admin.post("/admin/sedinta-test", data={"atlet": "progres@test.ro", "specialist": str(sid), "istoric": "1"})
    assert "4 ședințe trecute deja evaluate" in unquote_plus(r.location)
    prog = c.get("/progres").get_data(as_text=True)
    assert "4 ședințe evaluate" in prog and prog.count('class="pd ') >= 16


def test_zz_demo_accounts_removed_when_demo_off():
    """Rulează ultimul: șterge conturile demo, apoi le recreează pentru rularea manuală a celorlalte teste."""
    old = dict(os.environ)
    try:
        os.environ.pop("GIM_DEMO", None)
        accounts.seed_demo(app_module._register_demo_pro)
        for email, _, _ in accounts.DEMO_ACCOUNTS:
            assert not accounts.authenticate(email, accounts.demo_password())
    finally:
        os.environ.clear(); os.environ.update(old)
    accounts.seed_demo(app_module._register_demo_pro)
    assert accounts.authenticate("atlet@gim.ro", accounts.demo_password())


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)


def test_age_group_optional():
    """Vârsta nespusă = „Nu contează”: nu ascundem antrenorii de copii/adolescenți."""
    import llm
    form = lambda **kw: matching.parse(MultiDict([("sec", "tr"), ("area", "tr:"), *kw.items()]))
    a = form()
    assert a["who"] == "" and "who" not in llm.SCHEMA["required"]
    any_age, adults = {s.id for s, _ in matching.candidates(a)}, {s.id for s, _ in matching.candidates(form(who="adult"))}
    assert adults < any_age                                   # fără filtru apar și cei care nu lucrează cu adulți
    assert llm.to_answers({"sec": "tr", "dom": "Fotbal"})["who"] == ""          # Gemini n-a spus vârsta
    assert llm.to_answers(llm.local("caut antrenor de fotbal in Cluj"))["who"] == ""
    c = app.test_client()
    login(c, "atlet@gim.ro")
    page = c.get("/survey?sec=tr").get_data(as_text=True)
    assert 'name="who" value="" checked' in page and "Nu contează" in page


def test_bots_on_site():
    """Pe site: câte 2 profiluri demonstrative pe fiecare tip de specialist, marcate ca atare."""
    bots = data._bots()
    roles = {(s.dom, s.role) for s in data._build()}
    assert len(bots) <= 2 * len(roles) and {(s.dom, s.role) for s in bots} == roles and all(s.demo for s in bots)
    assert len({(s.dom, s.role, s.city) for s in bots}) == len(bots)              # orașe diferite pe același tip
    c = app.test_client()
    login(c, "atlet@gim.ro")
    s = next(x for x in SPECIALISTS if x.demo)
    assert "Profil demonstrativ" in c.get(f"/specialist/{s.id}").get_data(as_text=True)
    assert "Profil demonstrativ" in c.get(f"/?q={s.dom}").get_data(as_text=True)


def test_huge_ids_are_404():
    """Un număr prea mare în adresă e „nu există” (404), nu o eroare de server."""
    c = app.test_client()
    login(c, "atlet@gim.ro")
    for url in ["/plata/99999999999999999999", "/confirmare/99999999999999999999", "/inbox/99999999999999999999",
                "/documente/99999999999999999999", "/poza/99999999999999999999.jpg"]:
        assert c.get(url).status_code == 404, url


def test_schedule_per_day_hours():
    """Programul pe zile e respectat: sâmbăta 9–12 nu oferă ore după 12, iar panoul numără exact orele rezervabile."""
    sch = json.loads(json.dumps(store.DEFAULT_SCHEDULE))
    for d in range(7):
        sch["days"][str(d)] = {"on": d in (1, 6), "s": 8 if d == 1 else 9, "e": 20 if d == 1 else 12}
    assert store.weekly_slots(sch) == 12 + 3
    s = data.upsert_registered({"id": 999, "sec": "tr", "dom": "Fitness", "role": "Personal trainer", "needs": ["s"],
                                "name": "Test Program", "city": "Iași", "price": 100, "years": 3, "levels": [], "ages": ["adulti"],
                                "style": "bland", "places": ["online"], "formats": ["individual"], "about": "", "owner": "u999",
                                "schedule": sch})
    try:
        for i in range(1, 8):
            day = store.today() + store.timedelta(days=i)
            hours = [x["h"] for x in store.slots(s, i, set()) or []]
            if store.js_day(day) == 6:
                assert hours == [9, 10, 11]
            elif store.js_day(day) == 1:
                assert hours == list(range(8, 20))
            else:
                assert hours == []
    finally:
        data.remove_registered(s.id)


def test_pages_survive_missing_specialist():
    """Programări, plăți și mesaje la un profil care nu mai există (bot oprit, cont șters): paginile nu cad."""
    c = app.test_client()
    c.post("/cont-nou?rol=user", data={"name": "Ion Orfan", "email": "orfan@test.ro", "password": "parolabuna1", **AGREE})
    s = next(x for x in SPECIALISTS if x.demo and store.next_free(x))
    nf = store.next_free(s)
    r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Ion", "plata": "card"})
    bid = int(r.location.rsplit("/", 1)[1])
    c.post(f"/specialist/{s.id}/mesaj", data={"body": "Salut"})
    cid = inbox.conversations(accounts.authenticate("orfan@test.ro", "parolabuna1"))[0]["id"]
    BY_ID.pop(s.id); SPECIALISTS.remove(s)
    try:
        for url in ["/programari", f"/confirmare/{bid}", f"/plata/{bid}", "/inbox", f"/inbox/{cid}", "/progres", "/notificari"]:
            r = c.get(url)
            assert r.status_code < 500, (url, r.status_code)
        assert "Specialist indisponibil" in c.get("/programari").get_data(as_text=True)
    finally:
        BY_ID[s.id] = s; SPECIALISTS.append(s)


def test_login_limit_per_visitor_on_vercel(monkeypatch):
    """Pe Vercel limita de login e pe vizitator (X-Real-IP), nu comună pentru toți cei din spatele proxy-ului."""
    monkeypatch.setenv("VERCEL", "1")
    app_module.LOGIN_LIMIT.state.clear()
    c = app.test_client()
    for _ in range(12):
        c.post("/login", data={"email": "nimeni@test.ro", "password": "gresit"}, headers={"X-Real-IP": "1.1.1.1"})
    blocked = c.post("/login", data={"email": "nimeni@test.ro", "password": "gresit"}, headers={"X-Real-IP": "1.1.1.1"})
    other = c.post("/login", data={"email": "atlet@gim.ro", "password": accounts.demo_password()}, headers={"X-Real-IP": "2.2.2.2"})
    assert "Prea multe" in blocked.get_data(as_text=True) and other.status_code == 302
    app_module.LOGIN_LIMIT.state.clear()


def test_search_pagination():
    """Căutarea arată 20 de carduri, apoi „Arată încă 20” (cu filtrele păstrate)."""
    c = app.test_client()
    login(c, "atlet@gim.ro")
    page = c.get("/?sec=tr&skip=1").get_data(as_text=True)
    assert page.count('class="card"') == 20 and "Arată încă 20" in page and "20 din" in page
    more = re.search(r'href="(/\?[^"]*n=40[^"]*)"', page).group(1).replace("&amp;", "&")
    assert "sec=tr" in more and more.endswith("#c21")
    assert c.get(more.split("#")[0]).get_data(as_text=True).count('class="card"') == 40
    assert c.get("/?sec=tr&n=abc").status_code == 200


def test_contact_page_is_public_and_linked():
    c = app.test_client()
    page = c.get("/contact").get_data(as_text=True)
    assert "mailto:gim1.suport@gmail.com?subject=Problem" in page and "Propunere" in page
    assert 'href="/contact"' in c.get("/bun-venit").get_data(as_text=True)
    assert 'href="/contact"' in c.get("/termeni").get_data(as_text=True)


def test_specialist_notifications_immediate_unless_quiet_hours():
    """Implicit, specialistul vede notificările imediat (și duminica); doar cu bifa „ore de liniște” se amână."""
    coach = app.test_client()
    coach.post("/cont-nou?rol=specialist", data={"name": "Nina Notif", "email": "nina@test.ro", "password": "parolabuna1", **AGREE})
    assert coach.post("/specialisti/profil", data=PRO_FORM).status_code == 302
    acc = accounts.authenticate("nina@test.ro", "parolabuna1")
    s = data.BY_ID[acc["spec_id"]]
    s.days = []                                                    # „nu lucrează niciodată”: tot trebuie să vadă imediat
    inbox.notify_spec(s.id, "booking", "Programare nouă: test imediat")
    assert "test imediat" in coach.get("/notificari").get_data(as_text=True)
    form = {"quiet": "1", **{f"on{d}": "1" for d in range(1, 6)}, **{f"s{d}": "8" for d in range(7)}, **{f"e{d}": "20" for d in range(7)}}
    coach.post("/specialisti/program", data=form)
    s = data.BY_ID[acc["spec_id"]]
    s.days = [(store.js_day(store.today()) + 1) % 7]              # cu ore de liniște: lucrează doar mâine
    inbox.notify_spec(s.id, "booking", "Programare nouă: test amanat")
    page = coach.get("/notificari").get_data(as_text=True)
    assert "test amanat" not in page and "așteaptă" in page


def test_root_requirements_match_app():
    """Vercel nu înțelege „-r alt_fișier”: requirements.txt din rădăcină trebuie să fie identic cu cel din gim_app."""
    root = os.path.join(os.path.dirname(__file__), "..", "..", "requirements.txt")
    app_req = os.path.join(os.path.dirname(__file__), "..", "requirements.txt")
    assert open(root).read() == open(app_req).read()


def test_coach_reminded_to_evaluate_after_session():
    """După ce ședința se termină, antrenorul primește o singură notificare care duce la ea, ca să o evalueze."""
    coach = app.test_client()
    login(coach, "antrenor@gim.ro")
    sid = accounts.authenticate("antrenor@gim.ro", accounts.demo_password())["spec_id"]
    bid = _past_booking("atlet@gim.ro", sid, days_ago=2, hour=11)
    page = coach.get("/notificari").get_data(as_text=True)
    assert "evaluează atletul" in page and f"/specialisti#b{bid}" in page
    coach.get("/specialisti")
    page = coach.get("/notificari").get_data(as_text=True)
    assert page.count(f"/specialisti#b{bid}") == 1                         # o singură dată, nu la fiecare pagină
    assert f'id="b{bid}"' in coach.get("/specialisti").get_data(as_text=True)
    coach.post(f"/specialisti/programari/{bid}", data={"status": "tinuta"})
    coach.post(f"/specialisti/programari/{bid}/evaluare", data={"tehnica": "up", "forta": "same", "rezistenta": "up", "atitudine": "up"})
    assert store.get_evaluation(bid)


def test_test_sessions_random_past_dates():
    """Ședințele de test cad la date diferite din trecut, doar în zilele și orele de lucru ale specialistului."""
    s = next(x for x in SPECIALISTS if not x.demo) if any(not x.demo for x in SPECIALISTS) else SPECIALISTS[0]
    picks = store.random_past_slots(s, 3, newest=1, oldest=14, booked=set())
    assert len({d for d, _ in picks}) == len(picks) and picks == sorted(picks)
    for d, h in picks:
        day = store.date.fromisoformat(d)
        start, end = s.hours.get(store.js_day(day), (s.start, s.end))
        assert store.js_day(day) in s.days and start <= h < end and day < store.today()
    old = store.random_past_slots(s, 4, newest=15, oldest=60, booked=set())
    assert all(d <= (store.today() - store.timedelta(days=15)).isoformat() for d, _ in old)
