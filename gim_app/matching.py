"""Survey-ul de potrivire: răspunsurile atletului × profilul declarat de specialist → clasament explicat.

Metoda: analiză multi-criteriu (MCDA), modelul „sumă ponderată” (Weighted Sum Model).
  1. Filtre obligatorii (ieftine, elimină majoritatea candidaților): secțiune, sport, zonă (haversine),
     grupa de vârstă (un antrenor de adulți nu primește un copil de 8 ani), preț cu toleranță.
  2. Fiecare criteriu dă o similaritate între 0 și 1 (formule diferite, potrivite tipului de date).
  3. Ponderile pornesc egale cu cele implicite și se dublează pentru ce a spus atletul că
     „contează cel mai mult”; apoi se normalizează ca să însumeze 1.
  4. Scor = Σ pondere × similaritate. Păstrăm doar primii K cu heapq.nlargest: O(n log K), nu O(n log n).
  5. Pentru fiecare rezultat afișăm contribuția fiecărui criteriu, cel mai puternic motiv și punctul slab.
"""
import heapq

import geo
import ranking
import store
from data import (AGES, FORMATS, LEVEL_ORDER, LEVELS, NEEDS, PLACES, SEC, SPECIALISTS, STYLES, TIME_HOURS,
                  TIMES)

CRITERIA = {          # nume afișat, pondere implicită
    "goals": ("Obiective", 3),
    "level": ("Nivel", 2),
    "style": ("Stilul antrenorului", 2),
    "time": ("Program", 2),
    "place": ("Locul ședințelor", 1.5),
    "format": ("Individual / grup", 1),
    "price": ("Preț", 1.5),
    "distance": ("Distanță", 1.5),
    "quality": ("Note și verificare", 2),
}
PRIORITIES = {"price": "Prețul", "distance": "Să fie aproape", "style": "Stilul antrenorului",
              "time": "Programul", "quality": "Note bune și profil verificat", "level": "Experiența cu nivelul meu"}

# Cât de bine se potrivesc două stiluri (simetric). Același stil = 1; stiluri înrudite = 0.6.
STYLE_SIM = {("bland", "distractiv"): .6, ("exigent", "stiintific"): .6, ("bland", "stiintific"): .35,
             ("distractiv", "exigent"): .35, ("bland", "exigent"): .15, ("distractiv", "stiintific"): .25}

AGE_OF = {"copil": "copii", "adolescent": "adolescenti", "adult": "adulti", "senior": "seniori"}
PRICE_TOLERANCE = .30                     # peste buget cu cel mult 30%, cu scor care scade liniar


def style_sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    return STYLE_SIM.get((a, b)) or STYLE_SIM.get((b, a)) or 0.0


def f_beta(wanted: list, offered: list, beta: float = 2.0) -> float:
    """Scorul F-beta dintre ce vrea atletul și ce oferă specialistul.

    recall    = ce parte din dorințele atletului e acoperită;
    precision = cât de concentrat e specialistul pe ele (un specialist pe slăbit bate unul care face de toate).
    beta = 2: acoperirea contează de 4 ori mai mult decât concentrarea."""
    hit = len(set(wanted) & set(offered))
    if not hit:
        return 0.0
    r, p = hit / len(wanted), hit / len(offered)
    return (1 + beta ** 2) * p * r / (beta ** 2 * p + r)


def time_overlap(windows: list, s) -> float:
    """Suprapunerea pe ore între intervalele atletului și programul real al specialistului,
    plus câte zile din săptămână lucrează (mai multe zile = mai multe ocazii de programare)."""
    parts = []
    want = set().union(*(TIME_HOURS[w] for w in windows if w in TIME_HOURS)) if any(w in TIME_HOURS for w in windows) else set()
    if want:
        weekdays = sum(1 for d in range(1, 6) if d in s.days)
        hours = len(want & set(range(s.start, s.end))) / len(want) if weekdays else 0.0
        parts.append(.75 * hours + .25 * weekdays / 5)
    if "weekend" in windows:
        parts.append(.5 * (6 in s.days) + .5 * (0 in s.days))
    return sum(parts) / len(parts) if parts else 0.0


def level_sim(level: str, levels: list) -> float:
    """Ordinal + specializare: nivelul exact la un specialist concentrat pe el = 1;
    la unul care lucrează cu toate nivelurile = 0.76; un nivel distanță = 0.4; mai departe = 0."""
    if level in levels:
        return 1 - .08 * (len(levels) - 1)
    if not levels:
        return 0.0
    gap = min(abs(LEVEL_ORDER.index(level) - LEVEL_ORDER.index(x)) for x in levels)
    return max(0.0, .8 * (1 - gap / 2))


def quality(s, nf) -> float:
    """Nota bayesiană (55%), verificarea (25%) și cât de repede are loc liber (20%)."""
    rating = max(0.0, min(1.0, (ranking.bayesian_rating(s.rate, s.revs) - 4.5) / .5)) if s.revs else .5
    avail = 1 / (1 + nf["i"]) if nf else 0.0
    return .55 * rating + .25 * s.ver + .20 * avail


def active_criteria(a: dict) -> list:
    """Doar criteriile la care atletul a răspuns intră în calcul (o întrebare sărită nu e un „100%”)."""
    out = ["quality", "price"]
    if a.get("goals"):
        out.append("goals")
    if a.get("level"):
        out.append("level")
    if a.get("style", "oricare") != "oricare":
        out.append("style")
    if a.get("times"):
        out.append("time")
    if a.get("places"):
        out.append("place")
    if a.get("format", "oricare") != "oricare":
        out.append("format")
    if a.get("city"):
        out.append("distance")
    return out


def weights(priorities: list, active: list | None = None) -> dict:
    active = active or list(CRITERIA)
    w = {k: v * (2 if k in priorities else 1) for k, (_, v) in CRITERIA.items() if k in active}
    total = sum(w.values())
    return {k: v / total for k, v in w.items()}


def candidates(a: dict):
    """Filtrele obligatorii. Întoarce (specialist, distanță în km sau None)."""
    if a.get("city_raw") and not a.get("city"):
        return                             # oraș necunoscut: nu inventăm rezultate din altă parte
    area = geo.nearby(a["city"]) if a.get("city") else None
    age = AGE_OF.get(a.get("who"))                     # None = nu contează
    for s in SPECIALISTS:
        if s.sec != a["sec"] or (a.get("dom") and s.dom != a["dom"]):
            continue
        if area is not None and s.city not in area:
            continue
        if age and age not in s.ages:
            continue
        if a.get("budget") and s.price > a["budget"] * (1 + PRICE_TOLERANCE):
            continue
        yield s, (area[s.city] if area is not None else None)


def score(a: dict, s, dist, w: dict, nf=None, prices=(0, 1)) -> dict:
    budget = a.get("budget")
    if budget:                                          # în buget: mai ieftin = puțin mai bine; peste buget: scade spre 0
        price = .65 + .35 * (1 - s.price / budget) if s.price <= budget \
            else max(0.0, .65 * (1 - (s.price - budget) / (budget * PRICE_TOLERANCE)))
    else:                                               # fără buget: poziția prețului față de ceilalți candidați
        lo, hi = prices
        price = 1 - .5 * (s.price - lo) / (hi - lo) if hi > lo else 1.0
    fmt = a.get("format", "oricare")
    calc = {
        "goals": lambda: f_beta(a["goals"], s.needs),
        "level": lambda: level_sim(a["level"], s.levels),
        "style": lambda: style_sim(a["style"], s.style),
        "time": lambda: time_overlap(a["times"], s),
        "place": lambda: f_beta(a["places"], s.places),
        "format": lambda: (1.0 if s.formats == [fmt] else .9) if fmt in s.formats else .3,
        "price": lambda: price,
        "distance": lambda: max(0.0, 1 - dist / geo.RADIUS_KM) if dist is not None else 1.0,
        "quality": lambda: quality(s, nf),
    }
    sims = {k: round(calc[k](), 4) for k in w}
    raw = sum(w[k] * v for k, v in sims.items())
    # Certitudine: cu puține răspunsuri nu putem afirma o potrivire de 100%.
    answered = len([k for k in w if k not in ("quality", "price")])
    certainty = .7 + .3 * min(1.0, answered / 6)
    total = raw * certainty
    return {"s": s, "dist": dist, "nf": nf, "sims": sims, "raw": raw, "certainty": certainty,
            "pct": round(100 * total), "total": total}


def explain(r: dict, a: dict, w: dict) -> tuple[list, str | None]:
    """Cele mai puternice două motive (contribuție = pondere × similaritate) și punctul slab, dacă există."""
    s, sims = r["s"], r["sims"]
    text = {
        "goals": "lucrează exact pe obiectivele tale" if sims.get("goals") == 1 else "lucrează pe obiectivele tale",
        "level": f"are experiență cu nivelul {LEVELS.get(a.get('level'), '').lower()}".rstrip(),
        "price": "preț bun" if not a.get("budget") else "se încadrează în buget",
        "style": f"stil {STYLES[s.style][0].lower()}",
        "time": "e disponibil când poți tu",
        "place": "ține ședințe unde îți convine",
        "format": f"face ședințe {FORMATS[a['format']].lower()}" if a.get("format") in FORMATS else "format potrivit",
        "distance": f"e la {round(r['dist'])} km de tine" if r["dist"] is not None else "aproape de tine",
        "quality": "note foarte bune și profil verificat" if s.ver else "note foarte bune",
    }
    contrib = sorted(((w[k] * v, k) for k, v in sims.items() if v >= .8), reverse=True)
    reasons = [text[k] for _, k in contrib[:2]]
    weak_k = min(sims, key=lambda k: (sims[k], -w[k]))   # cel mai slab criteriu; la egalitate, cel mai important
    weak = None
    if sims[weak_k] < .5:
        weak = {
            "time": "programul se suprapune doar parțial cu orele tale",
            "price": f"e peste buget: {s.price} lei",
            "style": f"stilul lui e mai degrabă {STYLES[s.style][0].lower()}",
            "place": "nu ține ședințe în toate locurile alese de tine",
            "level": "lucrează mai ales cu alt nivel",
            "goals": "nu lucrează pe toate obiectivele tale",
            "format": "nu face ședințele în formatul ales",
            "distance": "e mai departe de tine",
            "quality": "are încă puține recenzii",
        }[weak_k]
    return reasons, weak


def match(a: dict, k: int = 5) -> dict:
    active = active_criteria(a)
    w = weights(a.get("priorities", []), active)
    pool = list(candidates(a))
    prices = (min((s.price for s, _ in pool), default=0), max((s.price for s, _ in pool), default=1))
    scored = [score(a, s, d, w, store.next_free(s), prices) for s, d in pool]
    top = heapq.nlargest(k, scored, key=lambda r: r["total"])
    for r in top:
        r["reasons"], r["weak"] = explain(r, a, w)
    return {"results": top, "considered": len(pool), "total": sum(1 for s in SPECIALISTS if s.sec == a["sec"]),
            "weights": w, "skipped": [CRITERIA[c][0] for c in CRITERIA if c not in active]}


def parse(form) -> dict:
    """Transformă formularul în răspunsuri validate (orice valoare necunoscută e ignorată)."""
    sec, _, dom = form.get("area", "").partition(":")         # ex. „tr:Fotbal” sau „te:” (orice domeniu)
    sec = sec if sec in SEC else (form.get("sec") if form.get("sec") in SEC else "tr")
    dom = dom if dom in SEC[sec]["dom"] else ""
    budget = form.get("budget", "")
    return {
        "sec": sec, "dom": dom,
        "goals": [g for g in form.getlist("goals") if g in NEEDS][:3],
        "who": form.get("who") if form.get("who") in AGE_OF else "",         # gol = nu contează (fără filtru de vârstă)
        "level": form.get("level") if form.get("level") in LEVELS else "",
        "style": form.get("style") if form.get("style") in STYLES else "oricare",
        "times": [t for t in form.getlist("times") if t in TIMES],
        "places": [p for p in form.getlist("places") if p in PLACES],
        "format": form.get("format") if form.get("format") in FORMATS else "oricare",
        "city": geo.find_city(form.get("city", "")) or "",
        "city_raw": form.get("city", "").strip()[:60],
        "budget": int(budget) if budget.isdigit() else 0,
        "priorities": [p for p in form.getlist("priorities") if p in PRIORITIES][:2],
    }


AGES_LABEL = AGES
