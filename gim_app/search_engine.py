"""Motor de căutare full-text: index inversat + scor BM25 + toleranță la greșeli de scriere.

BM25 e formula folosită de Elasticsearch, Lucene și majoritatea motoarelor de căutare.
Aici e scrisă de la zero, în ~60 de linii, peste profilurile specialiștilor.

Indexul se construiește o singură dată la pornire: O(numărul total de cuvinte).
O căutare costă O(cuvinte în interogare × profiluri care conțin cuvântul), nu O(toate profilurile).
"""
import math
from collections import Counter, defaultdict

from data import NEEDS, SPECIALISTS, STYLES
from textutil import damerau, tokens, typo_budget

K1, B = 1.2, 0.75                   # parametrii standard BM25: saturația frecvenței și normalizarea lungimii

# Câmpurile importante contează de mai multe ori (o formă simplă de „field boosting”).
FIELD_WEIGHT = {"name": 3, "role": 3, "dom": 3, "city": 2, "needs": 2, "creds": 1, "about": 1}


def _document(s) -> list[str]:
    parts = {"name": s.name, "role": s.role, "dom": s.dom, "city": s.city,
             "needs": " ".join(NEEDS[n] for n in s.needs),
             "creds": " ".join(c[0] for c in s.dip + s.cur + s.awd),
             "about": f"{s.about} {STYLES[s.style][0]}"}
    out = []
    for field, text in parts.items():
        out += tokens(text) * FIELD_WEIGHT[field]
    return out


class BM25Index:
    def __init__(self, items):
        self.postings = defaultdict(dict)        # cuvânt → {id: de câte ori apare}
        self.length = {}
        for s in items:
            toks = _document(s)
            self.length[s.id] = len(toks)
            for term, tf in Counter(toks).items():
                self.postings[term][s.id] = tf
        self.n = len(self.length)
        self.avgdl = sum(self.length.values()) / self.n if self.n else 1.0
        self.idf = {t: math.log((self.n - len(p) + .5) / (len(p) + .5) + 1) for t, p in self.postings.items()}
        # Grupăm vocabularul după lungime: la corectarea unei greșeli comparăm doar cuvinte de lungime apropiată.
        self.by_len = defaultdict(list)
        for t in self.postings:
            self.by_len[len(t)].append(t)

    def expand(self, term: str) -> list[tuple[str, float]]:
        """Cuvântul exact (pondere 1) sau, dacă nu există, cele mai apropiate cuvinte din vocabular (pondere 0.8)."""
        if term in self.postings:
            return [(term, 1.0)]
        k = typo_budget(term)
        if k == 0:
            # Prefix: „kine” găsește „kinetoterapeut”.
            return [(t, .7) for t in self.postings if t.startswith(term)][:5] if len(term) >= 3 else []
        cands = [t for L in range(len(term) - k, len(term) + k + 1) for t in self.by_len.get(L, [])]
        return [(t, .8) for t in cands if damerau(term, t, k) <= k][:5]

    def search(self, query: str) -> dict[int, float]:
        """Întoarce {id specialist: scor normalizat 0–1}; doar profilurile care conțin ceva din interogare."""
        scores = defaultdict(float)
        for qt in tokens(query):
            for term, weight in self.expand(qt):
                idf = self.idf[term]
                for doc, tf in self.postings[term].items():
                    dl = self.length[doc]
                    scores[doc] += weight * idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / self.avgdl))
        if not scores:
            return {}
        top = max(scores.values())
        return {d: v / top for d, v in scores.items()}


INDEX = BM25Index(SPECIALISTS)


def rebuild() -> None:
    """Reconstruiește indexul după ce se înregistrează un specialist nou (~10 ms)."""
    global INDEX
    INDEX = BM25Index(SPECIALISTS)
