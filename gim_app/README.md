# GIM (Get in Motion) — aplicația în Python

Aceeași aplicație ca prototipul din `public/gim/`, dar cu toată logica în Python (Flask). Paginile sunt HTML generat pe server, fără JavaScript.

## Pornire

```bash
cd gim_app
pip install -r requirements.txt
python app.py
```

Apoi deschide <http://127.0.0.1:5000>.

Teste: `python tests/test_app.py` (sau `python -m pytest tests`).

## Fișiere

| Fișier | Ce face |
| --- | --- |
| `app.py` | Paginile (rutele Flask), API-ul JSON și pagina `/tehnic` pentru juriu |
| `data.py` | Sporturi, tipuri de specialiști, profilul de potrivire și cei 540 de specialiști fictivi (432 traineri, 108 terapeuți) |
| `matching.py` | Testul de potrivire: filtre obligatorii + analiză multi-criteriu (sumă ponderată) + explicații |
| `nlu.py` | Clasificatorul Naive Bayes (161 de fraze de antrenament) și recunoașterea sporturilor cu greșeli de scriere |
| `assistant.py` | Conversația asistentului: întrebări, semne de alarmă, redirecționare doar în zona atletului |
| `search_engine.py` | Index inversat + BM25 pentru căutarea după text |
| `ranking.py` | Media bayesiană a notelor și scorul de recomandare explicabil |
| `geo.py` | Coordonatele a 41 de orașe, distanța haversine, raza de 35 km |
| `textutil.py` | Normalizare, stemming pentru română, distanța Damerau–Levenshtein |
| `store.py` | SQLite (programări, documente, program, conversații), cache LRU, verificarea fișierelor (magic bytes, SHA-256) |
| `security.py` | CSRF, token bucket, antete de securitate (CSP fără JavaScript) |
| `templates/`, `static/style.css` | Paginile HTML și design-ul |
| `tests/test_app.py` | 19 teste |
| **`METODE.md`** | **Explicația fiecărei metode, demonstrația pentru juriu și întrebările probabile** |

## Ce face

- **Prima vizită**: atletul alege „Antrenor personal” sau „Terapie pentru sportivi”, apoi primește **testul de potrivire** adaptat serviciului (10–11 întrebări) → cei mai potriviți 5 specialiști, cu procent, motive și calculul detaliat.
- **Înregistrarea specialiștilor** (în „Sunt specialist”): obiective, niveluri, vârste, stil, locuri, format; profilul apare imediat în căutare și în test.
- **Căutare** cu filtre (sport, obiectiv, tip de specialist, oraș, buget, verificați, ordine).
- **Profil** cu diplome, cursuri, premii (cu statusul verificării) și recenzii.
- **Programare**: serviciu → zi → oră liberă → nume. Aceeași oră nu poate fi rezervată de două ori (index unic în SQLite).
- **Programările mele**, cu anulare. Fiecare browser are un id anonim în cookie.
- **Panoul specialistului**: încărcare documente (se salvează doar numele), program săptămânal salvat, numărul de sloturi calculat.
- **Asistentul GIM**: înțelege text liber (Naive Bayes), tolerează greșeli de scriere, caută pe o rază de 35 km; dacă nu găsește nimic în zonă, spune doar că nu există.
- **Pagina `/tehnic`**: cifrele live ale algoritmilor (acuratețe, timp de căutare, cache), pentru prezentare.

## Note

- Toți specialiștii, diplomele și recenziile sunt fictive.
- Model de business: doar abonamentul specialistului; atletul plătește ședința direct trainerului.
- Pentru producție: setează `GIM_SECRET_KEY` și rulează cu un server WSGI (ex. `gunicorn app:app`).
