# GIM (Get in Motion) — aplicația în Python

Aceeași aplicație ca prototipul din `public/gim/`, dar cu toată logica în Python (Flask). Paginile sunt HTML generat pe server, fără JavaScript.

## Pornire

```bash
cd gim_app
pip install -r requirements.txt
python app.py
```

Apoi deschide <http://127.0.0.1:5000>. Fără cont, aplicația te duce la login; folosește unul dintre conturile demo de mai jos.

Teste: `python tests/test_app.py` (sau `python -m pytest tests`).

## Fișiere

| Fișier | Ce face |
| --- | --- |
| `app.py` | Paginile (rutele Flask), API-ul JSON și pagina `/tehnic` pentru juriu |
| `data.py` | Sporturi, tipuri de specialiști, profilul de potrivire și cei 540 de specialiști fictivi (432 traineri, 108 terapeuți) |
| `matching.py` | Survey-ul de potrivire: filtre obligatorii + analiză multi-criteriu (sumă ponderată) + explicații |
| `nlu.py` | Clasificatorul Naive Bayes (161 de fraze de antrenament) și recunoașterea sporturilor cu greșeli de scriere |
| `assistant.py` | Conversația asistentului: întrebări, semne de alarmă, redirecționare doar în zona atletului |
| `search_engine.py` | Index inversat + BM25 pentru căutarea după text |
| `ranking.py` | Media bayesiană a notelor și scorul de recomandare explicabil |
| `geo.py` | Coordonatele a 41 de orașe, distanța haversine, raza de 35 km |
| `textutil.py` | Normalizare, stemming pentru română, distanța Damerau–Levenshtein |
| `store.py` | SQLite (programări, documente, program, conversații), cache LRU, verificarea fișierelor (magic bytes, SHA-256) |
| `security.py` | CSRF, token bucket, antete de securitate (CSP fără JavaScript) |
| `templates/`, `static/style.css` | Paginile HTML și design-ul |
| `accounts.py` | Conturi cu trei roluri (Atlet, Specialist, Admin), parole scrypt, acces pe roluri, conturi demo |
| `inbox.py` | Mesaje Atlet ↔ Specialist și notificări cu livrare amânată în afara programului |
| `tests/test_app.py` | 25 de teste |
| **`METODE.md`** | **Explicația fiecărei metode, demonstrația pentru juriu și întrebările probabile** |

## Ce face

- **Prima vizită**: atletul alege „Antrenor personal” sau „Terapie pentru sportivi”, apoi primește **Survey-ul** adaptat serviciului (10–11 întrebări) → cei mai potriviți 5 specialiști, cu procent, motive și calculul detaliat.
- **Înregistrarea specialiștilor** (în „Sunt specialist”): obiective, niveluri, vârste, stil, locuri, format; profilul apare imediat în căutare și în test.
- **Căutare** cu filtre (sport, obiectiv, tip de specialist, oraș, buget, verificați, ordine).
- **Profil** cu diplome, cursuri, premii (cu statusul verificării) și recenzii.
- **Programare**: serviciu → zi → oră liberă → nume. Aceeași oră nu poate fi rezervată de două ori (index unic în SQLite).
- **Conturi** cu trei roluri și un singur login; **Inbox** cu specialiștii și **notificări** (clopoțelul din meniu).
- **Programările mele**, cu anulare (necesită cont de atlet).
- **Panoul specialistului**: încărcare documente (se salvează doar numele), program săptămânal salvat, numărul de sloturi calculat.
- **Asistentul GIM**: înțelege text liber (Naive Bayes), tolerează greșeli de scriere, caută pe o rază de 35 km; dacă nu găsește nimic în zonă, spune doar că nu există.
- **Pagina `/tehnic`**: cifrele live ale algoritmilor (acuratețe, timp de căutare, cache), pentru prezentare.

## Conturi demo

| Rol | Email | Parolă |
| --- | --- | --- |
| Atlet | atlet@gim.ro | gim12345 |
| Specialist | antrenor@gim.ro | gim12345 |
| Admin | admin@gim.ro | gim12345 |

Apar și pe pagina de login, cu buton de intrare directă. În producție: `GIM_DEMO=0`.

## Note

- Toți specialiștii, diplomele și recenziile sunt fictive.
- Model de business: doar abonamentul specialistului; atletul plătește ședința direct trainerului.
- Pentru producție: setează `GIM_SECRET_KEY` și rulează cu un server WSGI (ex. `gunicorn app:app`).
