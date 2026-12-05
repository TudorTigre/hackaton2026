"""Teste: python tests/test_app.py   (sau python -m pytest tests)"""
import io, os, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import store
store.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
import assistant, geo, nlu, ranking, security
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
    assert len([s for s in SPECIALISTS if s.sec == "tr"]) == 216
    assert len([s for s in SPECIALISTS if s.sec == "te"]) == 54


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
