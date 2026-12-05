"""Scorul de recomandare: cât de potrivit e un specialist pentru un atlet, între 0 și 1.

Combină patru semnale, fiecare adus pe aceeași scară 0–1:
  - nota, corectată bayesian (o notă de 5.0 din 3 recenzii nu bate 4.9 din 150);
  - verificarea profilului;
  - cât de repede are loc liber;
  - potrivirea cu obiectivele cerute și, la căutarea cu text, relevanța BM25.
"""
from data import SPECIALISTS

PRIOR_REVIEWS = 25                                          # „încrederea” dată mediei generale
DEFAULT_MEAN = 4.7                                         # când nu există încă nicio recenzie
_revs = sum(s.revs for s in SPECIALISTS)
GLOBAL_MEAN = sum(s.rate * s.revs for s in SPECIALISTS) / _revs if _revs else DEFAULT_MEAN

WEIGHTS = {"rating": .40, "verified": .20, "availability": .20, "match": .20}


def bayesian_rating(rate: float, revs: int) -> float:
    """Media bayesiană: (C·m + n·r) / (C + n). Puține recenzii → nota trage spre media tuturor."""
    return (PRIOR_REVIEWS * GLOBAL_MEAN + revs * rate) / (PRIOR_REVIEWS + revs)


def score(s, next_free=None, needs=(), relevance: float | None = None) -> float:
    rating = (bayesian_rating(s.rate, s.revs) - 4.5) / 0.5          # notele demo sunt între 4.5 și 5 → 0…1
    avail = 1 / (1 + next_free["i"]) if next_free else 0.0           # azi = 1, mâine = 0.5, peste 3 zile = 0.25
    match = (sum(n in s.needs for n in needs) / len(needs)) if needs else 1.0
    if relevance is not None:
        match = (match + relevance) / 2
    total = (WEIGHTS["rating"] * max(0.0, min(1.0, rating)) + WEIGHTS["verified"] * s.ver
             + WEIGHTS["availability"] * avail + WEIGHTS["match"] * match)
    return round(total, 4)


def explain(s, next_free=None) -> list[str]:
    """Motivele afișate pe card, ca atletul (și juriul) să vadă de ce e recomandat."""
    out = []
    if s.ver:
        out.append("profil verificat")
    if next_free and next_free["i"] <= 1:
        out.append("liber " + ("azi" if next_free["i"] == 0 else "mâine"))
    if bayesian_rating(s.rate, s.revs) >= 4.85:
        out.append("note foarte bune, constant")
    return out
