# GIM (Get in Motion) — aplicația în Python

Toată logica e în Python (Flask). Paginile sunt HTML generat pe server, fără JavaScript. Specificația produsului: [`docs/SPEC_GIM.md`](../docs/SPEC_GIM.md).

## Pornire

```bash
cd gim_app
pip install -r requirements.txt
python app.py
```

Apoi deschide <http://127.0.0.1:5000>. Fără cont, aplicația te duce la login: fă-ți un cont nou sau pornește conturile demo (mai jos).

Pe calculator datele se salvează în fișierul `gim.db` (SQLite). Online se salvează în Supabase (vezi „Online: Vercel + Supabase”).

Teste: `python -m pytest -q tests`.

## Fișiere

| Fișier | Ce face |
| --- | --- |
| `app.py` | Punctul de intrare (Vercel): pornește `gim_web.py`; dacă aplicația nu poate porni, arată pe pagină motivul (fără parole) în loc de eroarea 500 |
| `gim_web.py` | Paginile (rutele Flask), API-ul JSON și pagina `/tehnic` pentru juriu |
| `data.py` | Sporturi, tipuri de specialiști, profilul de potrivire și cei 540 de specialiști fictivi (432 traineri, 108 terapeuți) |
| `matching.py` | Survey-ul de potrivire: filtre obligatorii + analiză multi-criteriu (sumă ponderată) + explicații |
| `nlu.py` | Recunoașterea sporturilor cu greșeli de scriere (folosită de analiza locală) și clasificatorul Naive Bayes al vechiului asistent |
| `llm.py` | Survey dintr-o propoziție (Google Gemini, cu analiză locală de rezervă) |
| `assistant.py` | Vechiul chat al asistentului, folosit acum doar de API-ul `/api/asistent` |
| `search_engine.py` | Index inversat + BM25 pentru căutarea după text |
| `ranking.py` | Media bayesiană a notelor și scorul de recomandare explicabil |
| `geo.py` | Coordonatele a 41 de orașe, distanța haversine, raza de 35 km |
| `textutil.py` | Normalizare, stemming pentru română, distanța Damerau–Levenshtein |
| `store.py` | Baza de date (Supabase/Postgres online, SQLite pe calculator): programări, documente, program, conversații, evaluări, poze), cache LRU, verificarea fișierelor (magic bytes, SHA-256) |
| `security.py` | CSRF, token bucket, antete de securitate (CSP fără JavaScript) |
| `templates/`, `static/style.css` | Paginile HTML și design-ul |
| `accounts.py` | Conturi cu trei roluri (Atlet, Specialist, Admin), parole scrypt, acces pe roluri, conturi demo |
| `inbox.py` | Mesaje Atlet ↔ Specialist și notificări (opțional amânate în afara programului, dacă specialistul alege asta) |
| `tests/test_app.py` | Testele (pytest), rulate pe SQLite și pe Postgres |
| `vercel.json` | Serverele Vercel rulează în Frankfurt, lângă baza de date |
| **`METODE.md`** | **Explicația fiecărei metode, demonstrația pentru juriu și întrebările probabile** |

## Ce face

- **Prima vizită**: atletul alege „Antrenor personal” sau „Terapie pentru sportivi”, apoi primește **Survey-ul** adaptat serviciului (10–11 întrebări) → cei mai potriviți 5 specialiști, cu procent, motive și calculul detaliat.
- **Înregistrarea specialiștilor** (în „Sunt specialist”): obiective, niveluri, vârste, stil, locuri, format; profilul apare imediat în căutare și în test.
- **Căutare** după text (BM25, tolerantă la greșeli), cu sortare.
- **Profil** cu diplome, cursuri, premii (cu statusul verificării) și recenzii.
- **Programare**: serviciu → zi → oră liberă → unde (sală cu adresă, aer liber, domiciliu, online) → plata (card simulat sau numerar) → nume. **Pachetul de 4 ședințe** se rezervă în 4 zile sau ore diferite, toate deodată (totul sau nimic). Aceeași oră nu poate fi rezervată de două ori (index unic în baza de date).
- **Plata cu cardul e simulată**: nu se cer date de card și nu se iau bani.
- **Ecran de bun venit** pentru vizitatorii fără cont. Culori: turcoaz #06A2AE (antrenori), verde pastel #A9CF7C (terapeuți), galben #F5B704, fundal #F7F7F7; logo kettlebell.
- **Conturi** cu trei roluri și un singur login; **Inbox** cu specialiștii și **notificări** (clopoțelul din meniu).
- **Programările mele**, cu anulare (necesită cont de atlet).
- **Statusul ședinței**: după ora ședinței, specialistul o marchează „Ținută” sau „Nu s-a prezentat”; doar după o ședință ținută atletul poate lăsa o recenzie (1–5 stele), care schimbă nota din căutare.
- **Ședință de test** (panoul de admin): creează o ședință de ieri între un atlet și un specialist, ca fluxul ținută → recenzie să poată fi arătat pe loc la prezentare.
- **GDPR minim**: pagini de Termeni și Confidențialitate, bife la înregistrare (16+, termeni, acord pentru datele de sănătate la atleți, cu data salvată), butonul „Șterge-mi contul și datele” (cu parola).
- **Evaluarea după ședință și progresul**: după ce marchează ședința „Ținută”, specialistul alege pentru 4 categorii (antrenori: Tehnică, Forță, Rezistență, Atitudine; terapeuți: Durere, Mobilitate, Forță, Exerciții acasă) un status: Progres (turcoaz), Stabil (galben) sau De lucrat (gri), plus un rând opțional. Atletul primește notificare și vede în „Progresul meu” un tabel cu o bulină colorată pe ședință. Adminul poate crea, la „Ședință de test”, și 4 ședințe trecute deja evaluate, pentru prezentare.
- **Documente pentru verificare**: PDF, poze (JPEG, PNG, HEIC, WebP), Word (DOCX), ODT, RTF și TXT, cel mult 4 MB în total. Tipul e citit din conținut, nu din extensie; Word cu macro-uri și arhivele oarecare sunt respinse. Fișierele sunt salvate în baza de date (tabelul `doc_files`) și se deschid din Admin → Coada de verificare; le văd doar adminul și specialistul care le-a încărcat. Se șterg odată cu contul.
- **Poză de profil** pentru toți (Contul meu; specialiștii și din Panou): JPEG/PNG/WebP de cel mult 4 MB, tăiată pătrat la 320 px și resalvată ca JPEG, fără metadate (EXIF, GPS). Apare în căutare, pe profil, la programare, în meniu și în Inbox.
- **Confirmarea emailului (demo)**: conturile noi primesc un link de confirmare; până îl deschid nu pot face programări, plăti, scrie mesaje sau trimite documente. Prototipul nu trimite emailuri reale: linkul apare pe ecran („emailul” afișat) și în Vercel → Logs (`[GIM email demo]`). Conturile mai vechi sunt considerate confirmate.
- **Survey dintr-o propoziție (AI)**: pe pagina de start, atletul scrie ce caută („mă doare genunchiul, Cluj, seara, până în 150 lei”). Google Gemini completează Survey-ul (JSON cu schemă fixă, validat ca formularul), apoi potrivirea o face algoritmul nostru, cu motive. Fără cheie sau dacă Gemini nu răspunde în 12 s, folosim analiza locală (cuvinte-cheie, sport și oraș tolerante la greșeli). Atletul vede ce am înțeles și poate corecta în Survey. La Gemini trimitem doar propoziția (`llm.py`).
- **Panoul specialistului**: profil, poză, documente pentru verificare, program săptămânal, programările (Ținută / Nu s-a prezentat, evaluare).
- **Survey-ul** (meniul „Survey”): caseta „Spune-ne într-o propoziție” (Gemini), cu Survey-ul clasic dedesubt. Vezi mai jos „Survey dintr-o propoziție (AI)”.
- **Pagina `/tehnic`**: arhitectura, Gemini, potrivirea, căutarea, progresul și securitatea, cu cifre live, pentru prezentare.

## Conturi demo (doar pe calculator)

Pe site (Vercel) apar, pe lângă specialiștii reali, **180 de profiluri demonstrative** („boți”): câte 2 pentru fiecare tip de specialist, în orașe diferite, marcate peste tot cu „Profil demonstrativ” (persoană, diplome și recenzii fictive; nu răspund la mesaje). Se opresc cu `GIM_BOTS=0` în Environment Variables.

Conturile demo (mai jos) și toți cei 540 de specialiști fictivi pornesc doar pe calculator și nu pornesc niciodată pe Vercel. Dacă în baza de date au rămas conturi demo, aplicația le șterge la pornire.
Pentru o prezentare pe calculator, în PowerShell:

```powershell
$env:GIM_DEMO = "1"; python app.py
```

| Rol | Email | Parolă |
| --- | --- | --- |
| Atlet | atlet@gim.ro | gim12345 (sau `GIM_DEMO_PASSWORD`) |
| Specialist | antrenor@gim.ro | gim12345 |
| Admin | admin@gim.ro | gim12345 |

## Online: Vercel + Supabase

1. **Supabase** (regiunea Frankfurt): Connect → *Shared pooler*, port 6543. Linkul, cu parola bazei de date în loc de `[YOUR-PASSWORD]`, e valoarea pentru `DATABASE_URL`.
2. **Vercel** → New Project → repo-ul `hackaton2026` → **Root Directory: `gim_app`**, preset **Flask**.
3. **Environment Variables** în Vercel (nu în cod, nu în chat):

   | Variabilă | Valoare |
   | --- | --- |
   | `DATABASE_URL` | linkul de la pasul 1 |
   | `GIM_SECRET_KEY` | text lung aleatoriu: `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `GEMINI_API_KEY` | opțional: cheia de pe aistudio.google.com → „Get API key”. Pornește „Spune-ne într-o propoziție” cu Gemini; fără ea, propoziția e înțeleasă de analiza locală |
   | `GEMINI_MODEL` | opțional: modelul Gemini (implicit `gemini-flash-latest`) |
   | `GIM_BOTS` | opțional: `0` ascunde cele 180 de profiluri demonstrative de pe site |

4. La prima pornire aplicația creează singură tabelele în Supabase, cu Row-Level Security activat (API-ul public Supabase nu le poate citi).
5. **Contul de admin:** fă-ți un cont normal pe site, apoi în Supabase → SQL Editor rulează:

   ```sql
   update users set role = 'admin' where email = 'emailul-tau@exemplu.ro';
   ```

Fără `DATABASE_URL` sau `GIM_SECRET_KEY`, aplicația refuză să pornească pe Vercel (ca să nu piardă date sau să delogheze utilizatorii).

## Note

- Toți specialiștii, diplomele și recenziile sunt fictive.
- Model de business: doar abonamentul specialistului; atletul plătește ședința direct trainerului.
- Pentru producție: vezi „Online: Vercel + Supabase”.
