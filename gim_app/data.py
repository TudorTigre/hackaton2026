"""Date demonstrative pentru GIM: secțiuni, domenii, sporturi și specialiști fictivi.

Specialiștii sunt generați determinist (aceleași date la fiecare pornire),
ca să nu fie nevoie de o bază de date pentru prototip.
"""
import math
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
COURSES = ["Prim ajutor în sport", "Prevenirea accidentărilor", "Periodizarea antrenamentului", "Antrenament funcțional",
           "Pregătirea fizică a copiilor", "Nutriție pentru sportivi", "Terapie manuală avansată", "Taping kinesiologic",
           "Psihologia performanței", "Evaluare posturală", "Recuperare după LIA", "Dry needling"]
AWARDS_TR = ["Antrenorul anului — gală regională", "Sportivi pregătiți: 3 medalii la naționalele de juniori",
             "Locul 1 cu echipa — campionat regional", "Finalist — cupa națională de cluburi",
             "Distincție pentru contribuția la sportul de masă"]
AWARDS_TE = ["Membru în staff-ul medical al unui lot național de juniori",
             "Premiu pentru lucrare la congresul național de specialitate", "Terapeut oficial la un maraton internațional"]
REVIEWS = [
    ("Ana M.", 5, "Punctual, explică fiecare exercițiu și se vede progresul de la o săptămână la alta."),
    ("Cătălin R.", 5, "M-am programat din aplicație seara, a doua zi aveam ședința. Exact ce căutam."),
    ("Roxana D.", 5, "Foarte răbdător cu fiica mea, acum abia așteaptă antrenamentele."),
    ("Gabriel P.", 4, "Profesionist, programul e intens dar ajustat la nivelul meu."),
    ("Simona T.", 5, "După trei ședințe durerea de spate s-a redus vizibil."),
    ("Marius L.", 5, "Plan clar, obiective măsurabile. Am slăbit 6 kg în două luni."),
    ("Denisa C.", 4, "Foarte bun, singurul minus e că orele de seară se ocupă repede."),
    ("Florin N.", 5, "Cunoștințe solide și se vede experiența de competiție."),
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

    @property
    def initials(self) -> str:
        return "".join(w[0] for w in self.name.split())

    @property
    def rank(self) -> float:
        return -(self.ver * 2 + self.rate * math.log10(self.revs))


def _build() -> list:
    out, n = [], 0
    for sk in ("tr", "te"):
        for di, (dom, roles) in enumerate(SEC[sk]["dom"].items()):
            for r in roles * 3:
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
                s.cur = [(COURSES[(n + k * 5) % len(COURSES)], f"Curs acreditat, {8 + ((n + k) % 5) * 8} ore",
                          2026 - ((n + k) % years)) for k in range(2 + n % 2)]
                s.rv = [REVIEWS[(n + k * 3) % len(REVIEWS)] for k in range(3)]
                out.append(s)
    return out


SPECIALISTS = _build()
BY_ID = {s.id: s for s in SPECIALISTS}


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
