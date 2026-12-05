"""Prelucrarea textului în română: normalizare, tokenizare, stemming și distanța de editare.

Folosit de motorul de căutare (BM25) și de asistent (Naive Bayes + recunoaștere de entități).
"""
import re
import unicodedata
from functools import lru_cache

_WORD = re.compile(r"[a-z0-9]+")

# Terminații frecvente în română, de la cea mai lungă la cea mai scurtă.
# „genunchiului” → „genunchi”, „antrenorilor” → „antrenor”, „copiii” → „cop”.
_SUFFIXES = sorted(["ului", "ilor", "elor", "urilor", "ul", "ii", "ele", "le", "lor", "uri", "ile", "ea", "ua",
                    "ă", "a", "e", "i", "u"], key=len, reverse=True)

# Cuvinte de legătură care nu ajută nici la căutare, nici la înțelegerea intenției.
STOPWORDS = {"si", "sau", "de", "la", "in", "din", "pe", "cu", "un", "o", "ca", "sa", "se", "ma", "mi", "imi",
             "am", "ai", "are", "e", "este", "sunt", "pentru", "care", "ce", "cum", "mai", "foarte", "eu", "tu",
             "meu", "mea", "al", "a", "ale", "lui", "ei", "nu", "da", "vreau", "as", "vrea", "cand", "dupa"}


def norm(s: str) -> str:
    """Litere mici și fără diacritice: „Mă DOARE” → „ma doare”."""
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=20000)
def stem(word: str) -> str:
    """Stemmer ușor pentru română: taie o singură terminație, păstrând minim 4 litere."""
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 4:
            return word[: -len(suf)]
    return word


def tokens(text: str, keep_stopwords: bool = False) -> list[str]:
    words = _WORD.findall(norm(text))
    return [stem(w) for w in words if keep_stopwords or w not in STOPWORDS]


def bigrams(toks: list[str]) -> list[str]:
    return [f"{a}_{b}" for a, b in zip(toks, toks[1:])]


def damerau(a: str, b: str, limit: int = 2) -> int:
    """Distanța Damerau–Levenshtein (varianta „optimal string alignment”).

    Numără câte inserări, ștergeri, înlocuiri sau inversări de litere vecine
    transformă `a` în `b`. Se oprește devreme când depășește `limit`,
    deci costul real e mult sub O(len(a)·len(b)) pentru cuvinte diferite.
    """
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        best = cur[0]
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if prev2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
            best = min(best, cur[j])
        if best > limit:                 # tăiere timpurie: nu mai putem coborî sub limită
            return limit + 1
        prev2, prev = prev, cur
    return prev[-1]


def typo_budget(word: str) -> int:
    """Câte greșeli tolerăm: 0 la cuvinte scurte (altfel „box” ar prinde „bax”), 1 sau 2 la cele lungi."""
    return 0 if len(word) <= 4 else 1 if len(word) <= 7 else 2
