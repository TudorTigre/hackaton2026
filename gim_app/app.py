"""Punctul de intrare GIM (Vercel îl caută ca app.py, variabila `app`).

Aplicația propriu-zisă e în gim_web.py. Dacă nu poate porni (de exemplu lipsește o variabilă de mediu în Vercel
sau baza de date nu răspunde), în loc de „500 FUNCTION_INVOCATION_FAILED” afișăm pe pagină motivul și ce e de făcut.
Mesajul nu conține parole sau chei: doar numele variabilelor și primul rând al erorii.
"""
import os
import traceback

from flask import Flask

# Vercel recunoaște punctul de intrare după rândul exact „app = Flask(__name__)” la nivelul fișierului.
# Obiectul ăsta e înlocuit imediat de aplicația reală; rămâne doar dacă aplicația nu poate porni.
app = Flask(__name__)

try:
    import gim_web
    app = gim_web.app
except Exception as error:                                  # noqa: BLE001 — orice eroare de pornire trebuie arătată
    traceback.print_exc()                                    # detaliile complete rămân în Vercel → Logs
    from markupsafe import escape

    import re
    from urllib.parse import urlsplit

    def _scrub(text: str) -> str:
        """Scoate din mesaj orice valoare secretă (parola din DATABASE_URL, cheile), chiar dacă linkul e greșit."""
        secrets_ = [os.environ.get(k, "") for k in ("DATABASE_URL", "GIM_SECRET_KEY", "GEMINI_API_KEY")]
        try:
            secrets_.append(urlsplit(os.environ.get("DATABASE_URL", "")).password or "")
        except ValueError:
            pass
        for v in sorted(filter(None, secrets_), key=len, reverse=True):
            text = text.replace(v, "***")
        return re.sub(r"(\w+://[^:/\s]*:)[^@\s]*@", r"\1***@", text)     # orice „utilizator:parolă@” rămas

    _first = str(error).strip().splitlines()[0] if str(error).strip() else ""
    _reason = _scrub(f"{type(error).__name__}: {_first}")
    _missing = [k for k in ("DATABASE_URL", "GIM_SECRET_KEY") if not os.environ.get(k)]
    _page = f"""<!doctype html><html lang="ro"><meta charset="utf-8"><title>GIM nu a putut porni</title>
<body style="font-family:system-ui,sans-serif;max-width:680px;margin:60px auto;padding:0 20px;line-height:1.55;color:#1d2a33">
<h1 style="color:#06A2AE">GIM nu a putut porni</h1>
<p><b>Motivul:</b> <code>{escape(_reason)}</code></p>
{"<p><b>Lipsesc din Vercel → Settings → Environment Variables:</b> " + ", ".join(f"<code>{k}</code>" for k in _missing) + "</p>" if _missing else ""}
<ol>
<li>Vercel → proiect → <b>Settings → Environment Variables</b>: trebuie să existe <code>DATABASE_URL</code> (linkul Supabase „Shared pooler”, port 6543, cu parola în loc de [YOUR-PASSWORD]) și <code>GIM_SECRET_KEY</code> (text lung aleatoriu).</li>
<li>Supabase: proiectul nu trebuie să fie pe pauză, iar parola din <code>DATABASE_URL</code> trebuie să fie cea actuală.</li>
<li>După orice schimbare: Vercel → <b>Deployments → … → Redeploy</b>.</li>
</ol></body></html>"""

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def startup_failed(path):
        return _page, 503, {"Cache-Control": "no-store"}


if __name__ == "__main__":
    app.run(debug=os.environ.get("GIM_DEBUG") == "1")
