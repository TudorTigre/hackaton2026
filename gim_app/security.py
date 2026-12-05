"""Securitate: protecție CSRF, limitare de trafic (token bucket) și antete HTTP de securitate."""
import hmac
import secrets
import time
from collections import defaultdict

from flask import abort, request, session
from markupsafe import Markup


# ---------- CSRF ----------
# Un site străin nu poate trimite formulare în numele atletului: fiecare formular are un token secret,
# legat de sesiune, pe care doar paginile noastre îl cunosc.

def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def csrf_field() -> Markup:
    return Markup(f'<input type="hidden" name="csrf" value="{csrf_token()}">')


def check_csrf() -> None:
    sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf", "")
    if not expected or not hmac.compare_digest(sent, expected):     # comparație în timp constant
        abort(400, "Formular expirat. Reîncarcă pagina și încearcă din nou.")


# ---------- limitare de trafic: token bucket ----------
# Fiecare utilizator are o „găleată” cu CAPACITY jetoane; fiecare cerere consumă unul,
# iar găleata se umple la loc cu RATE jetoane pe secundă. Permite rafale scurte, oprește abuzul.

class TokenBucket:
    def __init__(self, capacity: int, rate: float):
        self.capacity, self.rate = capacity, rate
        self.state = defaultdict(lambda: (float(capacity), time.monotonic()))

    def allow(self, key: str) -> bool:
        tokens, last = self.state[key]
        now = time.monotonic()
        tokens = min(self.capacity, tokens + (now - last) * self.rate)
        if tokens < 1:
            self.state[key] = (tokens, now)
            return False
        self.state[key] = (tokens - 1, now)
        return True


CHAT_LIMIT = TokenBucket(capacity=12, rate=0.5)        # 12 mesaje dintr-odată, apoi unul la 2 secunde
BOOKING_LIMIT = TokenBucket(capacity=6, rate=0.05)     # cel mult 6 programări rapide, apoi una la 20 s


# ---------- antete HTTP ----------
# Content-Security-Policy cu script-src 'none': aplicația nu are JavaScript deloc,
# așa că browserul refuză orice script injectat (XSS) chiar dacă ar ajunge în pagină.

CSP = ("default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src https://fonts.gstatic.com; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; "
       "base-uri 'none'")


def add_headers(resp):
    resp.headers.setdefault("Content-Security-Policy", CSP)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return resp
