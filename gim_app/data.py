"""Date demonstrative pentru GIM: secțiuni, domenii, sporturi și specialiști fictivi.

Specialiștii sunt generați determinist (aceleași date la fiecare pornire),
ca să nu fie nevoie de o bază de date pentru prototip.
"""
import math
import os
import unicodedata
from dataclasses import dataclass, field

NEEDS = {"p": "Performanță", "s": "Slăbit", "r": "Recuperare", "d": "Durere", "c": "Copii", "i": "Începători"}
CITIES = ["București", "Cluj-Napoca", "Iași", "Timișoara", "Brașov", "Constanța"]
FIRST = ["Andrei", "Ioana", "Mihai", "Elena", "Radu", "Alexandra", "Vlad", "Cristina", "Bogdan", "Diana", "Tudor",
         "Maria", "Ștefan", "Ana", "Cosmin", "Irina", "Darius", "Bianca", "Sorin", "Larisa", "Paul", "Oana", "Victor"]
LAST = ["Popescu", "Ionescu", "Stan", "Dumitru", "Marin", "Constantin", "Georgescu", "Tudor", "Munteanu", "Rusu",
        "Matei", "Barbu", "Lungu", "Neagu", "Ene", "Dobre", "Sava", "Preda", "Toma", "Moldovan", "Petrescu"]
DAY_SHORT = ["Dum", "Lun", "Mar", "Mie", "Joi", "Vin", "Sâm"]          # indexat ca în JS: 0 = duminică
DAY_LONG = ["Duminică", "Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă"]
MONTHS = ["ian", "feb", "mar", "apr", "mai", "iun", "iul", "aug", "sep", "oct", "nov", "dec"]

SEC = {
    "tr": {"one": "trainer", "many": "traineri", "label": "Traineri", "price": 90,
           "title": "Antrenorul potrivit, verificat, programat în câteva secunde.",
           "dom": {
               "Fotbal": ["Antrenor juniori|cip", "Antrenor portari|pi", "Preparator fizic|psr"],
               "Volei": ["Antrenor volei juniori|cip", "Antrenor volei seniori|pi", "Antrenor volei pe plajă|pis"],
               "MMA": ["Antrenor MMA competiție|p", "Instructor autoapărare|is", "Antrenor grappling|pic"],
               "Fitness": ["Personal trainer|sip", "Antrenor forță și powerlifting|p", "Instructor fitness grupe|si"],
               "Înot": ["Instructor înot copii|ci", "Antrenor înot performanță|p", "Instructor înot adulți|isr"],
               "Tenis": ["Antrenor tenis copii|ci", "Antrenor tenis competiție|p", "Instructor tenis amatori|is"],
               "Box": ["Antrenor box competiție|p", "Instructor box fitness|si", "Antrenor box juniori|ci"],
               "Baschet": ["Antrenor baschet juniori|ci", "Antrenor skills individual|p", "Preparator fizic baschet|pr"],
               "Atletism": ["Antrenor sprint|p", "Antrenor alergare de fond|pis", "Antrenor atletism copii|ci"],
               "Yoga": ["Instructor hatha yoga|idr", "Yoga pentru sportivi|pr", "Instructor yoga copii|ci"],
               "Ciclism": ["Antrenor ciclism șosea|p", "Antrenor MTB|pi", "Instructor indoor cycling|si"],
               "CrossFit": ["Coach CrossFit|psi", "Antrenor haltere olimpice|p", "Coach mobilitate|rd"],
               "Handbal": ["Antrenor handbal juniori|cip", "Antrenor handbal seniori|p", "Antrenor portari handbal|pi"],
               "Rugby": ["Antrenor rugby juniori|cip", "Antrenor rugby seniori|p", "Preparator fizic rugby|pr"],
               "Karate": ["Antrenor karate copii|ci", "Antrenor karate competiție|p", "Instructor karate adulți|is"],
               "Judo": ["Antrenor judo copii|ci", "Antrenor judo competiție|p", "Instructor judo adulți|i"],
               "Kickboxing": ["Antrenor kickboxing competiție|p", "Instructor kickboxing fitness|si", "Antrenor kickboxing juniori|ci"],
               "Gimnastică": ["Antrenor gimnastică copii|cp", "Antrenor gimnastică ritmică|cp", "Instructor gimnastică adulți|is"],
               "Dans sportiv": ["Instructor dans copii|ci", "Antrenor dans de competiție|p", "Instructor dans fitness|si"],
               "Schi": ["Instructor schi copii|ci", "Instructor schi adulți|i", "Antrenor schi alpin competiție|p"],
               "Escaladă": ["Instructor escaladă începători|is", "Antrenor escaladă performanță|p", "Instructor escaladă copii|ci"],
               "Pilates": ["Instructor pilates mat|isd", "Instructor pilates reformer|rd", "Pilates pentru recuperare|rd"],
               "Padel": ["Antrenor padel începători|is", "Antrenor padel competiție|p", "Antrenor padel copii|ci"],
               "Tenis de masă": ["Antrenor tenis de masă copii|ci", "Antrenor tenis de masă competiție|p", "Instructor tenis de masă amatori|i"],
           }},
    "te": {"one": "terapeut", "many": "terapeuți", "label": "Terapeuți", "price": 130,
           "title": "Terapeutul potrivit pentru recuperare, durere sau performanță.",
           "dom": {
               "Kinetoterapie": ["Kinetoterapeut sportiv|rdp", "Kinetoterapeut pediatric|cr", "Recuperare post-operatorie|rd"],
               "Fizioterapie": ["Fizioterapeut sportiv|rdp", "Fizioterapeut coloană|dr", "Electroterapie și ultrasunete|dr"],
               "Masaj sportiv": ["Masaj de recuperare|rd", "Masaj pre-competiție|p", "Masaj terapeutic|ds"],
               "Psihologie sportivă": ["Psiholog de performanță|p", "Psiholog pentru sportivi juniori|cp", "Coach mental|pi"],
               "Nutriție sportivă": ["Nutriționist sportiv|ps", "Dietetician pentru slăbire|si", "Nutriție pentru copii sportivi|c"],
               "Osteopatie": ["Osteopat sportiv|drp", "Terapeut manual|dr", "Terapie fascială|dr"],
           }},
}

TE_DIP = {
    "Kinetoterapie": ["Licență în Kinetoterapie și Motricitate Specială", "Aviz de liberă practică", "Colegiul Fizioterapeuților"],
    "Fizioterapie": ["Licență în Fizioterapie", "Aviz de liberă practică", "Colegiul Fizioterapeuților"],
    "Masaj sportiv": ["Certificat de calificare Maseur", "Specializare Masaj sportiv", "Furnizor autorizat de formare"],
    "Psihologie sportivă": ["Licență în Psihologie", "Atestat de liberă practică — psihologia sportului", "Colegiul Psihologilor"],
    "Nutriție sportivă": ["Licență în Nutriție și Dietetică", "Aviz de liberă practică", "Colegiul Dieteticienilor"],
    "Osteopatie": ["Licență în Kinetoterapie", "Diplomă în Osteopatie (5 ani)", "Școală de osteopatie acreditată"],
}
COURSES = {   # cursuri potrivite meseriei: antrenorii nu au „Dry needling”, terapeuții nu au „Periodizare”
    "tr": ["Prim ajutor în sport", "Prevenirea accidentărilor", "Periodizarea antrenamentului",
           "Antrenament funcțional", "Pregătirea fizică a copiilor", "Nutriție pentru sportivi",
           "Psihologia performanței", "Evaluare posturală"],
    "te": ["Terapie manuală avansată", "Taping kinesiologic", "Evaluare posturală", "Recuperare după LIA",
           "Dry needling", "Prevenirea accidentărilor", "Prim ajutor în sport", "Psihologia performanței"],
}
AWARDS_TR = ["Antrenorul anului — gală regională", "Sportivi pregătiți: 3 medalii la naționalele de juniori",
             "Locul 1 cu echipa — campionat regional", "Finalist — cupa națională de cluburi",
             "Distincție pentru contribuția la sportul de masă"]
AWARDS_TE = ["Membru în staff-ul medical al unui lot național de juniori",
             "Premiu pentru lucrare la congresul național de specialitate", "Terapeut oficial la un maraton internațional"]
REVIEWS = [   # (autor, stele, text, obiectiv) — obiectivul gol înseamnă că se potrivește oricui
    ("Ana M.", 5, "Punctual, explică fiecare exercițiu și se vede progresul de la o săptămână la alta.", ""),
    ("Cătălin R.", 5, "M-am programat din aplicație seara, a doua zi aveam ședința. Exact ce căutam.", ""),
    ("Gabriel P.", 4, "Profesionist, programul e intens dar ajustat la nivelul meu.", ""),
    ("Denisa C.", 4, "Foarte bun, singurul minus e că orele de seară se ocupă repede.", ""),
    ("Roxana D.", 5, "Foarte răbdător cu fiica mea, acum abia așteaptă ședințele.", "c"),
    ("Simona T.", 5, "După trei ședințe durerea de spate s-a redus vizibil.", "d"),
    ("Marius L.", 5, "Plan clar, obiective măsurabile. Am slăbit 6 kg în două luni.", "s"),
    ("Florin N.", 5, "Cunoștințe solide și se vede experiența de competiție.", "p"),
    ("Iulia B.", 5, "Am început de la zero și nu m-am simțit niciodată pierdută.", "i"),
    ("Doru V.", 5, "După operație credeam că nu mai alerg. Acum alerg din nou, fără teamă.", "r"),
]

# Sporturi recunoscute de asistent: (nume afișat, sinonime fără diacritice, domeniu din platformă sau "")
SPORTS = [
    ("Fotbal", "fotbal,futsal,minifotbal", "Fotbal"), ("Fotbal american", "fotbal american", ""),
    ("Volei", "volei,volley", "Volei"), ("MMA", "mma,arte martiale mixte", "MMA"),
    ("Fitness", "fitness,sala,forta,culturism,bodybuilding,aerobic,tonifiere,powerlifting", "Fitness"),
    ("Înot", "inot,natatie", "Înot"), ("Tenis", "tenis,tennis", "Tenis"),
    ("Tenis de masă", "tenis de masa,ping pong,ping-pong", "Tenis de masă"), ("Box", "box,boxing,boxe", "Box"),
    ("Baschet", "baschet,basket", "Baschet"),
    ("Atletism", "atletism,alergare,alerg,sprint,jogging,semimaraton,maraton", "Atletism"),
    ("Yoga", "yoga", "Yoga"), ("Ciclism", "ciclism,bicicleta,mtb,spinning,cycling", "Ciclism"),
    ("CrossFit", "crossfit,haltere,weightlifting", "CrossFit"), ("Handbal", "handbal", "Handbal"),
    ("Rugby", "rugby", "Rugby"), ("Karate", "karate", "Karate"), ("Judo", "judo", "Judo"),
    ("Kickboxing", "kickbox,k1,muay thai,thai box", "Kickboxing"), ("Gimnastică", "gimnastica", "Gimnastică"),
    ("Dans sportiv", "dans,zumba,balet", "Dans sportiv"), ("Schi", "schi,ski", "Schi"),
    ("Escaladă", "escalad,catarare,bouldering", "Escaladă"), ("Pilates", "pilates", "Pilates"),
    ("Padel", "padel", "Padel"),
    ("Hochei", "hochei,hockey", ""), ("Patinaj", "patinaj,patine", ""), ("Snowboard", "snowboard", ""),
    ("Scrimă", "scrima", ""), ("Lupte", "lupte,wrestling", ""), ("Jiu-jitsu", "jiu jitsu,jiu-jitsu,bjj", ""),
    ("Taekwondo", "taekwondo", ""), ("Canotaj", "canotaj,caiac,canoe", ""), ("Surf", "surf,kitesurf,windsurf", ""),
    ("Golf", "golf", ""), ("Badminton", "badminton", ""), ("Squash", "squash", ""), ("Polo pe apă", "polo", ""),
    ("Triatlon", "triatlon,triathlon", ""), ("Echitație", "echitatie,calarie", ""),
    ("Tir cu arcul", "tir cu arcul", ""), ("Șah", "sah,chess", ""),
    ("Calistenie", "calistenie,calisthenics,street workout", ""), ("Baseball", "baseball", ""),
    ("Orientare", "orientare sportiva", ""), ("Parkour", "parkour", ""),
    ("Motociclism", "motociclism,motocros", ""), ("Karting", "karting", ""),
]


# ---------- profilul de potrivire (ce declară specialistul la înregistrare) ----------
LEVELS = {"incepator": "Începător", "intermediar": "Intermediar", "avansat": "Avansat", "competitie": "Competiție"}
LEVEL_ORDER = list(LEVELS)
LEVEL_PLURAL = {"incepator": "începători", "intermediar": "intermediari", "avansat": "avansați",
                "competitie": "sportivi de competiție"}
AGES = {"copii": "Copii (sub 12 ani)", "adolescenti": "Adolescenți (12–17 ani)", "adulti": "Adulți",
        "seniori": "Seniori (60+)"}
STYLES = {
    "bland": ("Răbdător și încurajator", "Explică pe îndelete, laudă progresul, fără presiune."),
    "exigent": ("Exigent și disciplinat", "Program strict, obiective clare, te împinge la limită."),
    "distractiv": ("Energic și distractiv", "Jocuri, variație și atmosferă bună la fiecare ședință."),
    "stiintific": ("Analitic, pe date", "Teste, măsurători și un plan ajustat după cifre."),
}
PLACES = {"sala": "Sală, bază sportivă sau cabinet", "aer_liber": "În aer liber", "domiciliu": "La domiciliul clientului",
          "online": "Online"}
TIMES = {"dimineata": ("Dimineața", "07–12"), "pranz": ("La prânz", "12–16"), "seara": ("Seara", "16–21"),
         "weekend": ("În weekend", "sâm–dum")}
TIME_HOURS = {"dimineata": set(range(7, 12)), "pranz": set(range(12, 16)), "seara": set(range(16, 22))}
FORMATS = {"individual": "Individual", "grup": "În grup mic"}
# Evaluarea după ședință: 4 categorii fixe pe tip de specialist, fiecare cu un status simplu.
EVAL_CATS = {"tr": {"tehnica": "Tehnică", "forta": "Forță", "rezistenta": "Rezistență", "atitudine": "Atitudine"},
             "te": {"durere": "Durere", "mobilitate": "Mobilitate", "forta": "Forță", "acasa": "Exerciții acasă"}}
EVAL_STATUS = {"up": ("turcoaz", "Progres"), "same": ("galben", "Stabil"), "down": ("gri", "De lucrat")}   # (culoare, nume)
OUTDOOR = {"Fotbal", "Atletism", "Ciclism", "Schi", "Escaladă", "Tenis", "Padel", "Rugby", "Volei", "CrossFit"}
HOME_OK = {"Fitness", "Yoga", "Pilates", "Box", "Kickboxing", "Kinetoterapie", "Masaj sportiv", "Fizioterapie"}
ONLINE_OK = {"Psihologie sportivă", "Nutriție sportivă", "Yoga", "Fitness", "Pilates"}


def rnd(n: float) -> float:
    """Număr pseudo-aleator stabil în [0, 1), același pentru același n."""
    x = math.sin(n * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def norm(s: str) -> str:
    """Litere mici, fără diacritice (ă → a, ș → s), pentru comparații."""
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def lc(x: str) -> str:
    return x if x == x.upper() else x.lower()


@dataclass
class Specialist:
    id: int
    sec: str
    dom: str
    role: str
    needs: list
    name: str
    city: str
    price: int
    rate: float
    revs: int
    years: int
    ver: bool
    start: int
    end: int
    days: list                      # zile de lucru, 0 = duminică … 6 = sâmbătă
    dip: list = field(default_factory=list)
    cur: list = field(default_factory=list)
    awd: list = field(default_factory=list)
    rv: list = field(default_factory=list)
    levels: list = field(default_factory=list)
    ages: list = field(default_factory=list)
    style: str = "bland"
    places: list = field(default_factory=list)
    formats: list = field(default_factory=list)
    about: str = ""
    address: str = ""                # adresa sălii, cabinetului sau a locului în aer liber
    demo: bool = True                # False = specialist înregistrat prin formular
    owner: str | None = None
    hours: dict = field(default_factory=dict)   # programul pe zile: ziua → (ora de început, ora de final)

    @property
    def times(self) -> list:
        """Intervalele în care lucrează, deduse din programul real (nu declarate separat)."""
        hours = set().union(*(range(a, b) for a, b in self.hours.values())) if self.hours else set(range(self.start, self.end))
        out = [k for k, hs in TIME_HOURS.items() if hours & hs and any(d in self.days for d in range(1, 6))]
        if 0 in self.days or 6 in self.days:
            out.append("weekend")
        return out

    @property
    def initials(self) -> str:
        return "".join(w[0] for w in self.name.split())

    @property
    def pic(self) -> str:
        """Adresa pozei de profil, sau "" (atunci afișăm inițialele)."""
        uid, v = PICS.get(self.id, (None, None))
        return f"/poza/{uid}.jpg?v={v}" if uid else ""

    @property
    def rank(self) -> float:
        return -(self.ver * 2 + self.rate * math.log10(max(1, self.revs)))


def _build() -> list:
    out, n = [], 0
    for sk in ("tr", "te"):
        for di, (dom, roles) in enumerate(SEC[sk]["dom"].items()):
            for r in roles * 6:                     # 6 specialiști pe fiecare tip, ca oferta să fie mare
                role, nd = r.split("|")
                n += 1
                a, b, c = rnd(n), rnd(n + .5), rnd(n + .7)
                years = 3 + math.floor(a * 14)
                start = 7 + math.floor(b * 4)
                s = Specialist(
                    id=n, sec=sk, dom=dom, role=role, needs=list(nd),
                    name=f"{FIRST[(n * 7) % len(FIRST)]} {LAST[(n * 5 + di) % len(LAST)]}",
                    city=CITIES[math.floor(rnd(n + .33) * 6)],
                    price=math.floor((SEC[sk]["price"] + b * 110 + (30 if "p" in nd else 0)) / 10 + .5) * 10,
                    rate=round(4.5 + c * .5, 1), revs=12 + math.floor(a * 160), years=years,
                    ver=rnd(n + .9) > .14, start=start, end=min(21, start + 8 + math.floor(c * 5)),
                    days=[d for d in range(1, 7) if rnd(n * d) > .18],
                )
                y = 2026 - years
                if sk == "tr":
                    level = ", nivel A" if years > 8 else ", nivel B"
                    s.dip = [("Licență în Educație Fizică și Sport", "Facultatea de Educație Fizică și Sport", y),
                             (f"Licență de antrenor {dom}{level}", f"Federația de {dom.lower()}", y + 1)]
                    s.awd = [(AWARDS_TR[n % len(AWARDS_TR)], "Rezultate oficiale", 2020 + n % 6)] if years > 6 else []
                else:
                    t = TE_DIP[dom]
                    s.dip = [(t[0], "Universitate acreditată", y), (t[1], t[2], y + 1)]
                    s.awd = [(AWARDS_TE[n % 3], "Confirmat de organizator", 2019 + n % 7)] if years > 7 else []
                courses = COURSES[sk]
                s.cur = [(courses[(n + k * 3) % len(courses)], f"Curs acreditat, {8 + ((n + k) % 5) * 8} ore",
                          2026 - ((n + k) % years)) for k in range(2 + n % 2)]
                fit = [r[:3] for r in REVIEWS if r[3] and r[3] in nd] + [r[:3] for r in REVIEWS if not r[3]]
                s.rv = fit[n % 2: n % 2 + 3]
                _match_profile(s, n)
                out.append(s)
    return out


def _match_profile(s, n) -> None:
    """Profil de potrivire pentru specialiștii demo, dedus determinist din rol și obiective."""
    nd, role = s.needs, norm(s.role)
    kids_only = any(w in role for w in ("copii", "juniori", "pediatric"))
    lv = set()
    if "i" in nd or "c" in nd or rnd(n + .12) > .6:
        lv.add("incepator")
    if "p" in nd:
        lv |= {"avansat", "competitie"}
    if rnd(n + .11) > .3 or not lv:
        lv.add("intermediar")
    s.levels = [x for x in LEVEL_ORDER if x in lv]
    if kids_only:
        s.ages = ["copii", "adolescenti"]
    else:
        ages = {"adulti"}
        if "c" in nd or rnd(n + .13) > .5:
            ages.add("adolescenti")
        if (s.sec == "te" or s.dom in ("Yoga", "Pilates", "Înot")) and rnd(n + .14) > .3:
            ages.add("seniori")
        s.ages = [a for a in AGES if a in ages]
    s.style = list(STYLES)[math.floor(rnd(n + .21) * 4)]
    pl = {"sala"}
    if s.dom in OUTDOOR and rnd(n + .22) > .3:
        pl.add("aer_liber")
    if s.dom in HOME_OK and rnd(n + .23) > .5:
        pl.add("domiciliu")
    if s.dom in ONLINE_OK and (s.dom in ("Psihologie sportivă", "Nutriție sportivă") or rnd(n + .24) > .6):
        pl.add("online")
    s.places = [p for p in PLACES if p in pl]
    s.formats = ["individual"] + (["grup"] if s.sec == "tr" and ("grup" in role or rnd(n + .25) > .55) else [])
    s.about = f"{STYLES[s.style][1]} Lucrez cu {', '.join(LEVEL_PLURAL[x] for x in s.levels)}."
    s.address = f"Sport Center, str. Libertății {1 + n % 90}, {s.city}"


def demo_profiles_enabled() -> bool:
    """Toți cei 540 de specialiști fictivi: doar pe calculator, pentru prezentări (GIM_DEMO=1)."""
    return os.environ.get("GIM_DEMO") == "1" and not os.environ.get("VERCEL")


def bots_enabled() -> bool:
    """Pe site (Vercel) apare o selecție mică de profiluri demonstrative („boți”), marcate ca atare.
    Se opresc cu GIM_BOTS=0 în Environment Variables."""
    return os.environ.get("GIM_BOTS", "1") != "0"


def _bots(per_role: int = 2) -> list:
    """Câte `per_role` profiluri demo pentru fiecare tip de specialist, în orașe diferite (deterministic)."""
    out, seen = [], {}
    for s in _build():
        cities = seen.setdefault((s.dom, s.role), set())
        if len(cities) < per_role and s.city not in cities:
            cities.add(s.city)
            out.append(s)
    return out


SPECIALISTS = _build() if demo_profiles_enabled() else _bots() if bots_enabled() else []
BY_ID = {s.id: s for s in SPECIALISTS}
PICS: dict = {}                     # spec_id → (user_id, versiunea pozei); completat din baza de date


def all_roles(sec: str, dom: str = "") -> list:
    doms = [dom] if dom else list(SEC[sec]["dom"])
    return [r.split("|")[0] for d in doms for r in SEC[sec]["dom"][d]]


def search(sec="tr", dom="", needs=(), role="", city="", max_price=350, verified=False, q="", sort="rec"):
    q = norm(q.strip())
    res = [s for s in SPECIALISTS
           if s.sec == sec and (not dom or s.dom == dom) and (not role or s.role == role)
           and (not city or s.city == city) and s.price <= max_price and (not verified or s.ver)
           and all(n in s.needs for n in needs)
           and (not q or q in norm(f"{s.name} {s.role} {s.dom}"))]
    return res, sort


PHYSICAL = ("sala", "aer_liber")                       # locuri care au nevoie de o adresă


def place_label(s: "Specialist", key: str) -> str:
    """Unde are loc ședința, în cuvinte, pentru atlet."""
    if key == "online":
        return "Online"
    if key == "domiciliu":
        return "La domiciliul tău"
    label = "Sală / cabinet" if key == "sala" else "În aer liber"
    return f"{label} · {s.address}" if s.address else label


def spec_or_missing(sid: int) -> "Specialist":
    """Specialistul, sau un înlocuitor dacă profilul nu mai există (bot oprit, cont șters):
    programările și mesajele vechi rămân vizibile, fără erori."""
    return BY_ID.get(sid) or Specialist(
        id=sid, sec="tr", dom="", role="Profil indisponibil", needs=[], name="Specialist indisponibil", city="", price=0,
        rate=0.0, revs=0, years=0, ver=False, start=9, end=17, days=[], demo=False)


def remove_registered(sid: int) -> None:
    """Scoate din memorie un specialist al cărui cont a fost șters."""
    s = BY_ID.pop(sid, None)
    if s in SPECIALISTS:
        SPECIALISTS.remove(s)


def upsert_registered(row: dict) -> "Specialist":
    """Adaugă sau actualizează un specialist înregistrat prin formular (date din SQLite)."""
    sid = 100000 + row["id"]
    sch = row["schedule"]
    on = [int(d) for d, v in sch["days"].items() if v["on"] and v["e"] > v["s"]]
    s = Specialist(
        id=sid, sec=row["sec"], dom=row["dom"], role=row["role"], needs=row["needs"], name=row["name"],
        city=row["city"], price=row["price"], rate=0.0, revs=0, years=row["years"], ver=bool(row.get("ver")),
        start=min((sch["days"][str(d)]["s"] for d in on), default=9),
        end=max((sch["days"][str(d)]["e"] for d in on), default=17), days=on or [1, 2, 3, 4, 5],
        levels=row["levels"], ages=row["ages"], style=row["style"], places=row["places"],
        formats=row["formats"], about=row["about"], address=row.get("address", ""), demo=False, owner=row["owner"],
        hours={d: (sch["days"][str(d)]["s"], sch["days"][str(d)]["e"]) for d in on})
    if sid in BY_ID:
        SPECIALISTS[SPECIALISTS.index(BY_ID[sid])] = s
    else:
        SPECIALISTS.append(s)
    BY_ID[sid] = s
    return s
