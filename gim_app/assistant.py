"""Asistentul GIM: un chatbot cu reguli care transformă răspunsurile atletului
în filtre și îl trimite la specialiștii potriviți din zona lui.

Starea conversației e un dict simplu (salvat în SQLite de app.py):
    {"f": {...răspunsuri...}, "step": "...", "msgs": [...], "chips": [...], "res": {...filtre...}}
"""
import re
from urllib.parse import urlencode

import geo
import nlu
import ranking
import store
from data import CITIES, SEC, SPECIALISTS, lc, norm

TRAINER_DOMAINS = list(SEC["tr"]["dom"])

INTENTS = [("Vreau să încep un sport", "start"), ("Vreau să slăbesc", "slabit"), ("Mă doare ceva", "durere"),
           ("Recuperare după accidentare", "recup"), ("Pregătire pentru competiții", "perf"),
           ("Sport pentru copilul meu", "copil"), ("Stres sau emoții la concurs", "psy"),
           ("Mușchi încordați, oboseală", "masaj")]
INTENT_CHIPS = [i[0] for i in INTENTS]

# Ordinea contează: „recuperare după operație” trebuie prinsă înaintea „durerii”.
KEYWORDS = [
    ("recup", r"(operat|accident|ruptur|fractur|entors|recuper|ligament|menisc|luxat)"),
    ("durere", r"(doare|durer|dor |dor$|junghi|intepat|ma jeneaza)"),
    ("slabit", r"(slab|kg|kilogram|greutat|burt|grasime|silueta)"),
    ("copil", r"(copil|fiul|fiica|baiat|fetita|fata mea|junior)"),
    ("psy", r"(stres|anxiet|emot|presiun|mental|frica|blocaj|motivat)"),
    ("perf", r"(concurs|competit|meci|campionat|performan|maraton|turneu)"),
    ("masaj", r"(incordat|febra musculara|masaj|obosit|contractur|carcel)"),
    ("start", r"(incep|apuc|sport nou|vreau sa fac|miscare|hobby)"),
]

QUESTIONS = {
    "dom": ("Ce sport te interesează? Alege din listă sau scrie orice alt sport.", TRAINER_DOMAINS + ["Nu știu încă"]),
    "loc": ("Unde simți durerea?", ["Spate", "Gât", "Genunchi", "Umăr", "Gleznă sau picior", "Altundeva"]),
    "op": ("Recuperarea este după…", ["O operație", "O accidentare, fără operație"]),
    "ok": ("Înainte să te trimit mai departe: ai vreunul dintre semnele astea?", ["Nu, niciunul", "Da, am cel puțin unul"]),
    "lvl": ("Ce nivel ai acum?", ["Începător", "Intermediar", "Avansat"]),
    "city": ("În ce oraș vrei ședințele? Poți scrie orice oraș.", CITIES + ["Oricare"]),
    "max": ("Cât vrei să dai pe o ședință? Plătești direct specialistului, GIM nu ia comision.",
            ["Până la 120 lei", "Până la 180 lei", "Până la 250 lei", "Nu contează"]),
}
ALARM_SIGNS = ["durere foarte puternică apărută brusc", "amorțeală sau slăbiciune într-un braț sau picior",
               "umflătură mare după o lovitură sau căzătură", "febră, durere în piept sau lipsă de aer"]

ORDER = {"start": ["dom", "lvl", "city", "max"], "slabit": ["lvl", "city", "max"],
         "durere": ["loc", "ok", "city", "max"], "recup": ["op", "ok", "city", "max"],
         "perf": ["dom", "city", "max"], "copil": ["dom", "city", "max"],
         "psy": ["city", "max"], "masaj": ["city", "max"]}

WHY = {"start": "un antrenor care lucrează cu începători îți face un plan pe nivelul tău",
       "slabit": "un personal trainer combină antrenamentul de forță cu cardio, pe obiectiv de slăbire",
       "durere": "un terapeut evaluează cauza durerii și lucrează cu exerciții și terapie manuală",
       "recup": "kinetoterapeutul te readuce la mișcarea completă, pas cu pas",
       "perf": "un antrenor de performanță periodizează pregătirea până la competiție",
       "copil": "antrenorii pentru copii lucrează pe joc, coordonare și siguranță",
       "psy": "psihologul sportiv lucrează pe concentrare, emoții și încredere în competiție",
       "masaj": "masajul de recuperare reduce tensiunea musculară după efort"}


# ---------- mesaje ----------

def bot(st, text, chips=(), **extra):
    st["msgs"].append({"who": "b", "text": text, **extra})
    st["chips"] = list(chips)


def ask(st, key):
    st["step"] = key
    text, chips = QUESTIONS[key]
    bot(st, text, chips, bullets=ALARM_SIGNS if key == "ok" else [])


def new_state():
    st = {"f": {}, "step": "intent", "msgs": [], "chips": [], "res": None}
    bot(st, "Salut! Sunt asistentul GIM. Îți pun câteva întrebări scurte și te trimit la specialistul potrivit. "
            "Ce vrei să rezolvi? Alege o variantă sau scrie cu cuvintele tale.", INTENT_CHIPS)
    return st


# ---------- înțelegerea textului ----------

def detect(st, text):
    f, n = st["f"], norm(text)
    if "dom" not in f:
        sp = nlu.find_sport(text)                 # exact sau cu greșeli de scriere („fotbl”)
        if sp:
            f["sport"], f["dom"] = sp
    if "city" not in f:
        c = geo.find_city(text)                   # orice oraș cunoscut, tolerant la greșeli („Timisora”)
        if c:
            f["city"] = c
    m = re.search(r"(\d{2,3})\s*(lei|ron)", n)
    if m and "max" not in f:
        f["max"] = max(60, min(350, round(int(m.group(1)) / 10) * 10))
    if "loc" not in f:
        for k, r in [("Spate", r"spate|lombar|coloan"), ("Gât", r"\bgat\b|ceafa"), ("Genunchi", r"genunch|menisc"),
                     ("Umăr", r"umar"), ("Gleznă sau picior", r"glezn|picior|talp|tendon")]:
            if re.search(r, n):
                f["loc"] = k
                break
    if "op" not in f and "operat" in n:
        f["op"] = True
    if "lvl" not in f:
        if re.search(r"incepator|niciodata|de la zero", n):
            f["lvl"] = "Începător"
        elif "intermediar" in n:
            f["lvl"] = "Intermediar"
        elif re.search(r"avansat|experimentat", n):
            f["lvl"] = "Avansat"


def understand(text, f):
    """Ansamblu: modelul Naive Bayes decide când e sigur; altfel reguli pe cuvinte-cheie; altfel sportul găsit."""
    n = norm(text)
    label, p = nlu.MODEL.predict(text)
    if label and p >= .45:
        return label, f"Naive Bayes, încredere {round(p * 100)}%"
    rule = next((k for k, r in KEYWORDS if re.search(r, n)), None)
    if rule:
        return rule, "reguli pe cuvinte-cheie"
    if f.get("sport"):
        return "start", "am recunoscut sportul"
    if label and p >= .25:
        return label, f"Naive Bayes, încredere {round(p * 100)}%"
    return None, ""


# ---------- filtre și rezultat ----------

def filters(f):
    o = {"sec": "tr", "dom": f.get("dom") or "", "needs": [], "role": "", "city": f.get("city") or "",
         "max": f.get("max") or 350, "alt": ""}
    it = f["intent"]
    if it == "start":
        o["needs"] = [] if f.get("lvl") == "Avansat" else ["i"]
    elif it == "slabit":
        o.update(dom=f.get("dom") or "Fitness", needs=["s"], alt="Nutriție sportivă")
    elif it == "durere":
        dom = "Fizioterapie" if f.get("loc") in ("Spate", "Gât") else "Kinetoterapie"
        o.update(sec="te", dom=dom, needs=["d"], alt="Osteopatie" if dom == "Fizioterapie" else "Masaj sportiv")
    elif it == "recup":
        o.update(sec="te", dom="Kinetoterapie", needs=["r"])
        if f.get("op"):
            o["role"] = "Recuperare post-operatorie"
        else:
            o["alt"] = "Fizioterapie"
    elif it == "perf":
        o.update(needs=["p"], alt="Psihologie sportivă")
    elif it == "copil":
        o["needs"] = ["c"]
    elif it == "psy":
        o.update(sec="te", dom="Psihologie sportivă")
    elif it == "masaj":
        o.update(sec="te", dom="Masaj sportiv", needs=["r"])
    return o


def zone_of(city):
    """{oraș cu specialiști: distanța în km} pentru zona atletului (rază de geo.RADIUS_KM)."""
    return geo.nearby(city) if city else None


def in_zone(o, city):
    zone = zone_of(city)
    return [s for s in SPECIALISTS if s.sec == o["sec"] and (not o["dom"] or s.dom == o["dom"])
            and (zone is None or s.city in zone)]


def nothing_to_find(st):
    """Adevărat când știm deja sigur că nu există nimic: sport fără antrenori sau zonă goală."""
    f = st["f"]
    o = filters(f)
    if o["sec"] == "tr" and f.get("dom", "") is None:
        return True
    known = ("dom" in f) if o["sec"] == "tr" else (f["intent"] != "durere" or "loc" in f)
    return known and bool(f.get("city")) and not in_zone(o, f["city"])


def none_found(st, msg, extra=()):
    st["step"], st["res"] = "done", None
    bot(st, msg, (["Alt oraș"] if st["f"].get("city") else []) + list(extra) + ["Ia-o de la capăt"])


def search_url(o, alt=""):
    o = dict(o, city=o["city"] if o["city"] in CITIES else "")
    if alt:
        params = {"sec": "te", "dom": alt, "city": o["city"], "max": o["max"]}
    else:
        params = {"sec": o["sec"], "dom": o["dom"], "role": o["role"], "city": o["city"], "max": o["max"]}
        params = list(params.items()) + [("need", n) for n in o["needs"]]
    return "/?" + urlencode(params)


def result(st):
    f, o = st["f"], filters(st["f"])
    zone = f" în {o['city']} sau la cel mult {geo.RADIUS_KM} km" if o["city"] else " pe GIM"
    name = f.get("sport") if (f.get("sport") and o["sec"] == "tr" and f["intent"] != "slabit") else o["dom"]
    what = ("antrenori" + (f" de {lc(name)}" if name else "")) if o["sec"] == "tr" else f"specialiști în {lc(o['dom'])}"

    if o["sec"] == "tr" and f.get("dom", "") is None:
        return none_found(st, f"Momentan nu există {what}{zone}.")
    area = zone_of(o["city"])
    zone_list = in_zone(o, o["city"])
    if not zone_list:
        return none_found(st, f"Momentan nu există {what}{zone}.")

    def fit(role, needs):
        return [s for s in zone_list if s.price <= o["max"] and (not role or s.role == role)
                and all(x in s.needs for x in needs)]

    found = fit(o["role"], o["needs"])
    if not found:                       # relaxăm doar preferințele, niciodată zona
        o["role"] = ""
        found = fit("", o["needs"])
    if not found:
        o["needs"] = []
        found = fit("", [])
    if not found:
        return none_found(st, f"Există {what}{zone}, dar niciunul în bugetul de până la {o['max']} lei pe ședință.",
                          ["Arată-i fără limită de buget"])

    nf = {s.id: store.next_free(s) for s in found}
    found.sort(key=lambda s: -ranking.score(s, nf[s.id], o["needs"]))
    st["res"], st["step"] = o, "done"
    where = ("Traineri" if o["sec"] == "tr" else "Terapeuți") + (f" → {o['dom']}" if o["dom"] else "") \
        + (f" → {o['role']}" if o["role"] else "")
    text = f"Te trimit la {where}: {WHY[f['intent']]}."
    button = "Deschide în căutare" if len(found) == 1 else f"Vezi toate cele {len(found)} rezultate"
    bot(st, text, ["Ia-o de la capăt"] + ([f"Arată-mi {o['alt']}"] if o["alt"] else []),
        alt=o["alt"], cards=[s.id for s in found[:3]], apply=search_url(o), apply_label=button,
        dist={str(s.id): round(area[s.city]) for s in found[:3]} if area else {},
        match={str(s.id): round(100 * ranking.score(s, nf[s.id], o["needs"])) for s in found[:3]})


def alarm(st):
    st["step"] = "alarm"
    bot(st, "Semnele astea trebuie văzute întâi de un medic. Dacă durerea e foarte puternică, ai durere în piept, "
            "lipsă de aer sau amorțeală apărută brusc, sună la 112. Altfel, mergi la medicul de familie, la un ortoped "
            "sau la un medic de recuperare medicală. După consult, revino și te trimit la un terapeut pentru recuperare.",
        ["Am fost deja la medic, continuă", "Ia-o de la capăt"], warn=True)


def next_step(st):
    if nothing_to_find(st):
        return result(st)
    for key in ORDER[st["f"]["intent"]]:
        if key not in st["f"]:
            return ask(st, key)
    return result(st)


# ---------- punctul de intrare ----------

def reply(st, text):
    """Primește mesajul atletului și adaugă răspunsul asistentului în stare.
    Întoarce un URL când răspunsul e o redirecționare directă către căutare."""
    text = (text or "").strip()[:300]
    if not text:
        return None
    st["msgs"].append({"who": "u", "text": text})
    f, n = st["f"], norm(text)

    if re.search(r"de la capat|inceput|reset", n):
        fresh = new_state()
        st.clear()
        st.update(fresh)
        return None
    if st["step"] == "done":
        m = re.match(r"^Arată-mi (.+)$", text)
        if m and st.get("res"):
            return search_url(st["res"], alt=m.group(1))
        if text == "Alt oraș":
            f.pop("city", None)
            return ask(st, "city")
        if text == "Arată-i fără limită de buget":
            f["max"] = 350
            return result(st)
    if st["step"] == "alarm":
        if re.search(r"medic|continu", n):
            f["ok"] = True
            return next_step(st)
        return alarm(st)

    if st["step"] in ("intent", "done"):
        if st["step"] == "done":
            st["f"] = f = {}
        detect(st, text)
        intent, how = dict(INTENTS).get(text), "buton"
        if not intent:
            intent, how = understand(text, f)
        if not intent:
            st["step"] = "intent"
            return bot(st, "Nu sunt sigur că am înțeles. Alege o variantă sau descrie în câteva cuvinte, "
                           "de exemplu „mă doare genunchiul la alergare”.", INTENT_CHIPS)
        f["intent"] = intent
        if how != "buton":
            st["msgs"][-1]["nlu"] = f"Am înțeles: {nlu.INTENT_NAMES[intent]} · {how}"
        if intent in ("durere", "recup") and re.search(r"brusc|amort|febr|piept|nu pot respira|lipsa de aer", n):
            return alarm(st)
        return next_step(st)

    detect(st, text)
    k = st["step"]
    if k == "dom" and "dom" not in f:
        if re.search(r"nu stiu|oricare", n):
            f["dom"] = ""
        elif len(n) > 1:                       # orice sport scris de atlet e acceptat
            f["dom"], f["sport"] = None, text[:1].upper() + text[1:]
    elif k == "loc" and "loc" not in f:
        f["loc"] = text
    elif k == "op" and "op" not in f:
        if "operat" in n:
            f["op"] = True
        elif re.search(r"accident|fara", n):
            f["op"] = False
    elif k == "ok":
        if re.search(r"^nu|niciunul", n):
            f["ok"] = True
        elif re.search(r"^da|am cel putin", n):
            return alarm(st)
    elif k == "city" and "city" not in f:
        if re.search(r"oricare|online|nu conteaza", n):
            f["city"] = ""
        elif len(n) > 1:                       # orice oraș; dacă nu-l știm, nu avem specialiști acolo
            c = re.sub(r"^(in|în|din|la)\s+", "", text, flags=re.I)
            f["city"] = geo.find_city(c) or c[:1].upper() + c[1:]
    elif k == "max" and "max" not in f:
        m = re.search(r"(\d{2,3})", n)
        if m:
            f["max"] = round(int(m.group(1)) / 10) * 10
        elif re.search(r"nu conteaza|oricat", n):
            f["max"] = 350
    elif k == "lvl" and "lvl" not in f and len(n) > 1:
        f["lvl"] = text

    if k in f:
        return next_step(st)
    q, chips = QUESTIONS[k]
    bot(st, "Nu am prins răspunsul. " + q, chips, bullets=ALARM_SIGNS if k == "ok" else [])
    return None
