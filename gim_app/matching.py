"""Testul de potrivire: răspunsurile atletului × profilul declarat de specialist → clasament explicat.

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
    if a == "oricare" or a == b:
        return 1.0
    return STYLE_SIM.get((a, b)) or STYLE_SIM.get((b, a)) or 0.0


def coverage(wanted: list, offered: list) -> float:
    """Ce parte din ce vrea atletul oferă specialistul: |A ∩ S| / |A|. Fără preferințe → 1."""
    return len(set(wanted) & set(offered)) / len(wanted) if wanted else 1.0


def time_overlap(windows: list, s) -> float:
    """Suprapunerea pe ore între intervalele atletului și programul real al specialistului."""
    if not windows:
        return 1.0
    parts = []
    want_hours = set().union(*(TIME_HOURS[w] for w in windows if w in TIME_HOURS)) if any(
        w in TIME_HOURS for w in windows) else set()
    if want_hours:
        works_weekdays = any(d in s.days for d in range(1, 6))
        work_hours = set(range(s.start, s.end)) if works_weekdays else set()
        parts.append(len(want_hours & work_hours) / len(want_hours))
    if "weekend" in windows:
        parts.append(1.0 if (0 in s.days or 6 in s.days) else 0.0)
    return sum(parts) / len(parts)


def level_sim(level: str, levels: list) -> float:
    """Ordinal: nivelul exact = 1; un nivel distanță = 0.5; mai departe = 0."""
    if not level or level in levels:
        return 1.0
    i = LEVEL_ORDER.index(level)
    gap = min(abs(i - LEVEL_ORDER.index(x)) for x in levels) if levels else 3
    return max(0.0, 1 - gap / 2)


def weights(priorities: list) -> dict:
    w = {k: v * (2 if k in priorities else 1) for k, (_, v) in CRITERIA.items()}
    total = sum(w.values())
    return {k: v / total for k, v in w.items()}


def candidates(a: dict):
    """Filtrele obligatorii. Întoarce (specialist, distanță în km sau None)."""
    if a.get("city_raw") and not a.get("city"):
        return                             # oraș necunoscut: nu inventăm rezultate din altă parte
    area = geo.nearby(a["city"]) if a.get("city") else None
    age = AGE_OF.get(a.get("who"), "adulti")
    for s in SPECIALISTS:
        if s.sec != a["sec"] or (a.get("dom") and s.dom != a["dom"]):
            continue
        if area is not None and s.city not in area:
            continue
        if age not in s.ages:
            continue
        if a.get("budget") and s.price > a["budget"] * (1 + PRICE_TOLERANCE):
            continue
        yield s, (area[s.city] if area is not None else None)


def score(a: dict, s, dist, w: dict, nf=None) -> dict:
    sims = {
        "goals": coverage(a.get("goals", []), s.needs),
        "level": level_sim(a.get("level"), s.levels),
        "style": style_sim(a.get("style", "oricare"), s.style),
        "time": time_overlap(a.get("times", []), s),
        "place": coverage(a.get("places", []), s.places),
        "format": 1.0 if a.get("format", "oricare") in ("oricare", *s.formats) else 0.3,
        "price": 1.0 if not a.get("budget") or s.price <= a["budget"]
        else max(0.0, 1 - (s.price - a["budget"]) / (a["budget"] * PRICE_TOLERANCE)),
        "distance": 1.0 if dist is None else max(0.0, 1 - dist / geo.RADIUS_KM),
        "quality": ranking.score(s, nf),               # nota bayesiană, verificare, loc liber
    }
    total = sum(w[k] * v for k, v in sims.items())
    return {"s": s, "dist": dist, "nf": nf, "sims": sims, "pct": round(100 * total), "total": total}


def explain(r: dict, a: dict, w: dict) -> tuple[list, str | None]:
    """Cele mai puternice două motive (contribuție = pondere × similaritate) și punctul slab, dacă există."""
    s, sims = r["s"], r["sims"]
    text = {
        "goals": "lucrează exact pe obiectivele tale" if sims["goals"] == 1 and a.get("goals") else "lucrează pe obiectivele tale",
        "level": f"are experiență cu nivelul {LEVELS.get(a.get('level'), '').lower()}".rstrip(),
        "style": f"stil {STYLES[s.style][0].lower()}",
        "time": "e disponibil când poți tu",
        "place": "ține ședințe unde îți convine",
        "format": f"face ședințe {FORMATS[a['format']].lower()}" if a.get("format") in FORMATS else "format potrivit",
        "price": "se încadrează în buget",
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
    w = weights(a.get("priorities", []))
    pool = list(candidates(a))
    scored = [score(a, s, d, w, store.next_free(s)) for s, d in pool]
    top = heapq.nlargest(k, scored, key=lambda r: r["total"])
    for r in top:
        r["reasons"], r["weak"] = explain(r, a, w)
    return {"results": top, "considered": len(pool), "total": sum(1 for s in SPECIALISTS if s.sec == a["sec"]),
            "weights": w}


def parse(form) -> dict:
    """Transformă formularul în răspunsuri validate (orice valoare necunoscută e ignorată)."""
    sec, _, dom = form.get("area", "").partition(":")         # ex. „tr:Fotbal” sau „te:” (orice domeniu)
    sec = sec if sec in SEC else (form.get("sec") if form.get("sec") in SEC else "tr")
    dom = dom if dom in SEC[sec]["dom"] else ""
    budget = form.get("budget", "")
    return {
        "sec": sec, "dom": dom,
        "goals": [g for g in form.getlist("goals") if g in NEEDS][:3],
        "who": form.get("who") if form.get("who") in AGE_OF else "adult",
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
