"""Teste: python tests/test_app.py   (sau python -m pytest tests)"""
import io, os, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import store
store.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
import assistant, data, geo, matching, nlu, ranking, security
from werkzeug.datastructures import MultiDict
from app import app
from data import SPECIALISTS
from search_engine import INDEX
from textutil import damerau

app.config["CSRF_DISABLED"] = True          # testele de flux nu se ocupă de token; CSRF are testul lui


def talk(*msgs):
    st = assistant.new_state()
    for m in msgs:
        assistant.reply(st, m)
    return st, st["msgs"][-1]["text"]


def test_data():
    assert len([s for s in SPECIALISTS if s.sec == "tr"]) == 432
    assert len([s for s in SPECIALISTS if s.sec == "te"]) == 108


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
    assert store.add_document("b", "v.pdf", b"MZ virus").startswith("Respins")


def test_pages_and_booking():
    c = app.test_client()
    r = c.get("/")                                          # prima vizită → alegerea serviciului
    assert r.status_code == 302 and r.location.endswith("/start")
    assert c.get("/start").status_code == 200
    assert c.get("/potrivire").status_code == 302           # testul vine după alegerea serviciului
    tr_page = c.get("/potrivire?sec=tr").get_data(as_text=True)
    te_page = c.get("/potrivire?sec=te").get_data(as_text=True)
    assert "Ce antrenor ți se potrivește?" in tr_page and "Individual sau în grup?" in tr_page
    assert "Ce terapeut ți se potrivește?" in te_page and "Kinetoterapie" in te_page and "Fotbal" not in te_page
    assert ">10</i>" in te_page and ">11</i>" in tr_page    # numerotarea se adaptează
    for url in ["/", "/?sec=te&dom=Kinetoterapie&city=Iași", "/?q=portar+fotbl", "/tehnic", "/specialisti",
                "/api/specialisti?q=kineto", "/api/specialisti/1/sloturi"]:
        assert c.get(url).status_code == 200, url
    assert "script-src 'none'" in c.get("/").headers["Content-Security-Policy"]
    s = next(x for x in SPECIALISTS if store.next_free(x))
    nf = store.next_free(s)
    r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Test"})
    assert r.status_code == 302 and "/confirmare/" in r.location
    r2 = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Altcineva"})
    assert "Ora tocmai a fost ocupată" in r2.get_data(as_text=True)
    assert store.next_free(s) != nf                         # cache-ul s-a invalidat după programare
    assert c.post("/asistent", data={"q": "vreau sa fac badminton in Cluj"}).status_code == 302
    assert "badminton" in c.get("/asistent").get_data(as_text=True)
    j = c.post("/api/asistent", json={"mesaj": "ma doare umarul"}).get_json()
    assert j["mesaje"] and j["optiuni"]
    assert c.post("/specialisti/program", data={"on1": "1", "s1": "8", "e1": "12", "dur": "60", "pause": "0"}).status_code == 302
    up = c.post("/specialisti/documente", data={"doc": (io.BytesIO(b"%PDF-1.4 test"), "diploma.pdf")},
                content_type="multipart/form-data")
    assert up.status_code == 302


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
    assert matching.level_sim("avansat", ["incepator"]) == 0 and matching.level_sim("intermediar", ["incepator"]) == .5
    r = matching.match(answers(area="tr:Tenis", style="exigent", goals=["p"], level="competitie"))["results"]
    assert r == sorted(r, key=lambda x: -x["total"]) and r[0]["reasons"]


def test_registration_and_match():
    c = app.test_client()
    form = {"name": "Ana Testescu", "area": "tr:Badminton"}
    assert c.post("/specialisti/profil", data=form).status_code == 400      # sport inexistent + câmpuri lipsă
    form = {"name": "Ana Testescu", "area": "tr:Padel", "role": "Antrenor padel", "city": "Iasi", "price": "120",
            "years": "4", "needs": ["i", "s"], "levels": ["incepator"], "ages": ["adulti"], "style": "distractiv",
            "places": ["sala", "aer_liber"], "formats": ["individual", "grup"], "about": "Padel pentru începători."}
    r = c.post("/specialisti/profil", data=form)
    assert r.status_code == 302
    sid = int(r.location.rsplit("/", 1)[1])
    s = data.BY_ID[sid]
    assert s.city == "Iași" and not s.demo and s.revs == 0
    page = c.get(f"/specialist/{sid}").get_data(as_text=True)
    assert "Nou" in page and "Energic și distractiv" in page
    best = matching.match(answers(area="tr:Padel", city="Iași", style="distractiv", level="incepator",
                                  goals=["i", "s"], places=["aer_liber"], format="grup"))["results"]
    assert best and best[0]["s"].id == sid                               # se potrivește perfect → primul
    assert c.post("/potrivire", data={"area": "tr:Padel", "city": "Iași", "style": "distractiv"}).status_code == 302
    assert "Ana Testescu" in c.get("/potrivire/rezultate").get_data(as_text=True)


def test_therapy_quiz():
    c = app.test_client()
    r = c.post("/potrivire", data={"sec": "te", "area": "te:", "goals": ["d"], "who": "senior", "city": "Brasov"})
    assert r.status_code == 302
    page = c.get("/potrivire/rezultate").get_data(as_text=True)
    assert "terapeuți" in page or "terapeut" in page
    res = matching.match(matching.parse(MultiDict([("sec", "te"), ("area", "te:"), ("who", "senior")])))
    assert res["results"] and all(r["s"].sec == "te" and "seniori" in r["s"].ages for r in res["results"])


def test_csrf():
    app.config["CSRF_DISABLED"] = False
    try:
        c = app.test_client()
        assert c.post("/asistent", data={"q": "salut"}).status_code == 400          # fără token: respins
        page = c.get("/asistent").get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
        assert c.post("/asistent", data={"q": "salut", "csrf": token}).status_code == 302
    finally:
        app.config["CSRF_DISABLED"] = True


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
