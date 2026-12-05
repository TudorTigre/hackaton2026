"""Survey dintr-o propoziție: atletul scrie ce vrea, iar noi completăm Survey-ul în locul lui.

1. Dacă există cheia GEMINI_API_KEY (Vercel → Environment Variables), propoziția e trimisă la Google Gemini,
   care întoarce răspunsurile Survey-ului ca JSON, doar cu valorile permise (schemă fixă).
   Trimitem DOAR propoziția: niciodată numele, emailul sau alte date ale contului.
2. Dacă nu există cheia, Gemini nu răspunde în câteva secunde sau răspunde greșit, folosim analiza locală
   (cuvinte-cheie, numele sportului și al orașului, tolerante la greșeli de scriere). Site-ul nu se blochează.
3. Oricare ar fi sursa, răspunsurile trec prin aceeași validare ca formularul Survey (matching.parse),
   iar clasamentul îl face algoritmul nostru de potrivire, cu motivul pentru fiecare specialist.
"""
import json
import os
import re
import urllib.error
import urllib.request

from werkzeug.datastructures import MultiDict

import geo
import matching
import nlu
from data import FORMATS, LEVELS, NEEDS, PLACES, SEC, STYLES, TIMES
from textutil import norm

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TIMEOUT = 12                                       # secunde; după atât folosim analiza locală
MAX_CHARS = 500

PROMPT = f"""Ești asistentul platformei GIM, care leagă sportivi din România cu antrenori și terapeuți.
Primești o propoziție scrisă de un sportiv (în română, poate fără diacritice sau cu greșeli) și completezi
răspunsurile unui chestionar. Răspunzi DOAR cu JSON, după schema dată. Nu inventa: un câmp despre care
propoziția nu spune nimic rămâne gol ("" sau listă goală).

- sec: "tr" dacă vrea un antrenor (sport, slăbit, formă, performanță); "te" dacă are o durere, o accidentare,
  se recuperează după o operație sau cere masaj, kinetoterapie, fizioterapie, psiholog ori nutriționist.
- dom: sportul sau domeniul, exact unul din listă, sau "". Antrenori: {", ".join(SEC["tr"]["dom"])}.
  Terapeuți: {", ".join(SEC["te"]["dom"])}.
- goals (cel mult 3): p = performanță, s = slăbit sau greutate, r = recuperare după accidentare/operație,
  d = durere, c = pentru un copil, i = începător.
- who: adult, copil (sub 12 ani), adolescent (12–17 ani), senior (60+). DOAR dacă propoziția spune vârsta sau pentru
  cine sunt ședințele; altfel omite câmpul (nu pune "adult" din oficiu).
- level: incepator, intermediar, avansat, competitie sau "".
- style: bland (răbdător), exigent (strict), distractiv (energic), stiintific (bazat pe date) sau "oricare".
- times: dimineata (7–12), pranz (12–16), seara (16–21), weekend.
- places: sala, aer_liber, domiciliu (acasă la sportiv), online.
- format: individual, grup sau "oricare".
- city: orașul, așa cum l-a scris, sau "".
- budget: suma maximă în lei pe ședință, ca număr; 0 dacă nu spune.
- priorities (cel mult 2): price (prețul contează), distance (să fie aproape), style, time (programul),
  quality (note bune, profil verificat), level (experiență cu nivelul lui).
"""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "sec": {"type": "STRING", "enum": ["tr", "te"]},
        "dom": {"type": "STRING"},
        "goals": {"type": "ARRAY", "items": {"type": "STRING", "enum": list(NEEDS)}},
        "who": {"type": "STRING", "enum": list(matching.AGE_OF)},
        "level": {"type": "STRING"},
        "style": {"type": "STRING"},
        "times": {"type": "ARRAY", "items": {"type": "STRING", "enum": list(TIMES)}},
        "places": {"type": "ARRAY", "items": {"type": "STRING", "enum": list(PLACES)}},
        "format": {"type": "STRING"},
        "city": {"type": "STRING"},
        "budget": {"type": "INTEGER"},
        "priorities": {"type": "ARRAY", "items": {"type": "STRING", "enum": list(matching.PRIORITIES)}},
    },
    "required": ["sec", "goals"],
}


def enabled() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-flash-latest").removeprefix("models/")


def ask_gemini(text: str) -> dict | None:
    """Răspunsurile de la Gemini, sau None la orice problemă (fără cheie, timp depășit, răspuns invalid)."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    body = {
        "systemInstruction": {"parts": [{"text": PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "responseSchema": SCHEMA},
    }
    req = urllib.request.Request(API.format(model=model_name()), data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            out = json.loads(resp.read())
        parts = out["candidates"][0]["content"]["parts"]
        answer = json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
        return answer if isinstance(answer, dict) else None
    except urllib.error.HTTPError as e:                # cheie greșită, model necunoscut, limită depășită
        print(f"[GIM AI] Gemini a răspuns {e.code}: {e.read()[:300]!r}", flush=True)
    except Exception as e:                             # rețea, timp depășit, JSON invalid
        print(f"[GIM AI] Gemini indisponibil ({type(e).__name__}); folosim analiza locală.", flush=True)
    return None


# ---------- analiza locală (fără AI extern) ----------

THERAPY = r"doare|durer|accident|operat|recuper|kineto|fizio|masaj|psiholog|mental|anxiet|nutriti|dieta|entors|ruptur|tendin|menisc|hernie"
TE_DOMAINS = [(r"kineto|genunch|menisc|ligament|operat|entors", "Kinetoterapie"), (r"fizio|hernie|coloan|lombar", "Fizioterapie"),
              (r"masaj|febra musculara|contractur", "Masaj sportiv"), (r"psiholog|mental|anxiet|emoti|presiun|motivat", "Psihologie sportivă"),
              (r"nutriti|dieta|aliment|mancare", "Nutriție sportivă")]
GOALS = {"tr": [(r"slab|kg|kile|greutat|burt|tonifi", "s"), (r"perform|competiti|concurs|campionat|maraton", "p"),
                (r"incepator|de la zero|niciodata|incep", "i"), (r"copil|fiul|fiica|baiat|fetit", "c"),
                (r"doare|durer", "d"), (r"recuper|accident", "r")],
         "te": [(r"doare|durer", "d"), (r"accident|operat|recuper|entors|ruptur", "r"), (r"perform|competiti|concurs", "p"),
                (r"greutat|slab|nutriti|dieta", "s"), (r"copil|fiul|fiica", "c"), (r"sfat|incep", "i")]}
STYLE_WORDS = [(r"rabdat|bland|calm|incuraj|blajin", "bland"), (r"exigent|strict|disciplin|dur\b|sever", "exigent"),
               (r"distract|energic|vesel|joac|fun\b", "distractiv"), (r"stiint|masurat|date\b|analiz", "stiintific")]
TIME_WORDS = [(r"dimine", "dimineata"), (r"pranz|amiaz", "pranz"), (r"seara|dupa program|dupa munca|dupa servici", "seara"),
              (r"weekend|sambat|duminic", "weekend")]
PLACE_WORDS = [(r"acasa|domicili", "domiciliu"), (r"online|video|zoom", "online"), (r"aer liber|parc|afara", "aer_liber"),
               (r"\bsala\b|cabinet|clinica", "sala")]


def local(text: str) -> dict:
    n = norm(text)
    sp = nlu.find_sport(text)
    sec = "te" if re.search(THERAPY, n) else "tr"
    dom = sp[1] if sp and sp[1] in SEC[sec]["dom"] else ""
    if sec == "te":
        dom = next((d for r, d in TE_DOMAINS if re.search(r, n)), dom)
    a = {"sec": sec, "dom": dom, "goals": [g for r, g in GOALS[sec] if re.search(r, n)][:3],
         "times": [t for r, t in TIME_WORDS if re.search(r, n)], "places": [p for r, p in PLACE_WORDS if re.search(r, n)],
         "style": next((s for r, s in STYLE_WORDS if re.search(r, n)), "oricare"), "city": geo.find_city(text) or ""}
    age = re.search(r"\b(\d{1,2})\s*(de\s*)?ani\b", n)
    years = int(age.group(1)) if age else None
    if re.search(r"copil|fiul|fiica|baiat|fetit", n) and (years is None or years < 12):
        a["who"] = "copil"
    elif years is not None:
        a["who"] = "copil" if years < 12 else "adolescent" if years < 18 else "senior" if years >= 60 else "adult"
    elif re.search(r"adolescent", n):
        a["who"] = "adolescent"
    elif re.search(r"pensionar|bunic|senior", n):
        a["who"] = "senior"
    if re.search(r"incepator|niciodata|de la zero", n):
        a["level"] = "incepator"
    elif re.search(r"competiti|concurez|campionat|profesionist", n):
        a["level"] = "competitie"
    elif re.search(r"avansat|experimentat", n):
        a["level"] = "avansat"
    elif re.search(r"intermediar|regulat", n):
        a["level"] = "intermediar"
    if re.search(r"\bgrup|cu prieteni", n):
        a["format"] = "grup"
    elif re.search(r"individual|singur|unu la unu|1 la 1", n):
        a["format"] = "individual"
    money = re.search(r"(\d{2,4})\s*(de\s*)?(lei|ron)", n)
    a["budget"] = int(money.group(1)) if money else 0
    a["priorities"] = [p for r, p in [(r"ieftin|buget|pret mic|nu scump", "price"), (r"aproape|langa|zona mea", "distance")]
                       if re.search(r, n)]
    return a


# ---------- din propoziție în Survey ----------

def to_answers(raw: dict) -> dict:
    """Validează răspunsurile (de la Gemini sau locale) exact ca pe formularul Survey: orice valoare necunoscută dispare."""
    sec = raw.get("sec") if raw.get("sec") in SEC else "tr"
    dom = raw.get("dom") if raw.get("dom") in SEC[sec]["dom"] else ""
    form = MultiDict([("sec", sec), ("area", f"{sec}:{dom}")])
    for key in ("who", "level", "style", "format", "city"):
        if isinstance(raw.get(key), str):
            form.add(key, raw[key])
    for key in ("goals", "times", "places", "priorities"):
        values = raw.get(key)
        for v in values if isinstance(values, list) else []:
            if isinstance(v, str):
                form.add(key, v)
    budget = raw.get("budget")
    if isinstance(budget, (int, float)) and 0 < budget <= 2000:
        form.add("budget", str(int(budget)))
    return matching.parse(form)


def survey_from_text(text: str) -> tuple[dict, str]:
    """(răspunsurile Survey-ului, sursa: "gemini" sau "local")."""
    text = " ".join(text.split())[:MAX_CHARS]
    raw = ask_gemini(text)
    if raw is not None:
        a = to_answers(raw)
        city = geo.find_city(text)
        if not a["city"] and city:                     # orașul îl verificăm și local (lista noastră de orașe)
            a.update(city=city, city_raw=city)
        return a, "gemini"
    return to_answers(local(text)), "local"


def summary(a: dict) -> list[str]:
    """Ce am înțeles, în cuvinte, ca atletul să poată verifica."""
    out = [a["dom"] or ("Antrenor personal" if a["sec"] == "tr" else "Terapie")]
    out += [NEEDS[g] for g in a["goals"]]
    if a["who"]:
        out.append(matching.AGES_LABEL[matching.AGE_OF[a["who"]]])
    if a["level"]:
        out.append(LEVELS[a["level"]])
    if a["style"] in STYLES:
        out.append(STYLES[a["style"]][0])
    out += [TIMES[t][0] for t in a["times"]]
    out += [PLACES[p] for p in a["places"]]
    if a["format"] in FORMATS:
        out.append(FORMATS[a["format"]])
    if a["city"]:
        out.append(a["city"])
    if a["budget"]:
        out.append(f"până la {a['budget']} lei")
    return out
