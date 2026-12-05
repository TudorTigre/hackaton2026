"""Teste rapide: python -m pytest tests  (sau python tests/test_app.py)"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import store
store.DB_PATH = __import__("pathlib").Path(tempfile.mkdtemp()) / "test.db"
import assistant
from app import app
from data import SPECIALISTS


def talk(*msgs):
    st = assistant.new_state()
    for m in msgs:
        assistant.reply(st, m)
    return st, st["msgs"][-1]["text"]


def test_data():
    assert len([s for s in SPECIALISTS if s.sec == "tr"]) == 216
    assert len([s for s in SPECIALISTS if s.sec == "te"]) == 54


def test_unknown_sport_in_area():
    _, last = talk("vreau sa fac badminton in Cluj")
    assert last == "Momentan nu există antrenori de badminton în Cluj-Napoca."


def test_unknown_city():
    _, last = talk("ma doare spatele", "Nu, niciunul", "Oradea")
    assert last == "Momentan nu există specialiști în fizioterapie în Oradea."


def test_alarm():
    st, last = talk("ma doare genunchiul", "Da, am cel puțin unul")
    assert st["step"] == "alarm" and "112" in last


def test_found():
    st, last = talk("vreau sa incep handbal", "Începător", "Brașov", "Nu contează")
    assert last.startswith("Te trimit la Traineri → Handbal") and st["msgs"][-1]["cards"]


def test_pages_and_booking():
    c = app.test_client()
    assert c.get("/").status_code == 200
    assert c.get("/?sec=te&dom=Kinetoterapie&city=Iași").status_code == 200
    s = next(x for x in SPECIALISTS if store.next_free(x))
    nf = store.next_free(s)
    assert c.get(f"/specialist/{s.id}").status_code == 200
    r = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Test"})
    assert r.status_code == 302 and "/confirmare/" in r.location
    assert "Test" in c.get(r.location).get_data(as_text=True) or c.get("/programari").status_code == 200
    # aceeași oră nu mai poate fi luată a doua oară
    r2 = c.post(f"/specialist/{s.id}/programare?zi={nf['i']}&ora={nf['h']}", data={"nume": "Altcineva"})
    assert r2.status_code == 200 and "Ora tocmai a fost ocupată" in r2.get_data(as_text=True)
    assert c.post("/asistent", data={"q": "vreau sa fac badminton in Cluj"}).status_code == 302
    assert "badminton" in c.get("/asistent").get_data(as_text=True)
    assert c.get("/specialisti").status_code == 200
    assert c.post("/specialisti/program", data={"on1": "1", "s1": "8", "e1": "12", "dur": "60", "pause": "0"}).status_code == 302


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
