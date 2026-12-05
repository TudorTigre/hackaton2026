# GIM — metodele tehnice și de ce le-am ales

Acest document explică fiecare metodă folosită în aplicație: ce face, de ce am ales-o, cât de eficientă este și unde o găsiți în cod. La final sunt o demonstrație de 3 minute pentru juriu și întrebările pe care le poate pune juriul, cu răspunsuri.

**Regula noastră:** am scris algoritmii de la zero, în Python standard. Singura bibliotecă externă e Flask, folosit pentru pagini. Nu folosim scikit-learn, Elasticsearch sau un API de AI. Așa putem explica fiecare linie și aplicația pornește în sub o secundă pe orice laptop.

---

## Pe scurt

| # | Problemă | Metodă | Fișier | Cost |
|---|---|---|---|---|
| 1 | Atletul scrie liber ce vrea | Clasificator **Naive Bayes** + reguli (ansamblu) | `nlu.py`, `assistant.py` | antrenare 0,2 s; predicție O(cuvinte) |
| 2 | Greșeli de scriere („fotbl”, „Timisora”) | Distanța **Damerau–Levenshtein** cu oprire timpurie | `textutil.py` | O(n·m), de obicei mult mai puțin |
| 3 | Căutare după text | **Index inversat + BM25** (formula din Elasticsearch) | `search_engine.py` | sub 1 ms pe căutare |
| 4 | „În zona mea” | Formula **haversine** + rază de 35 km | `geo.py` | O(orașe) |
| 5 | Nota 5,0 din 2 recenzii bate 4,9 din 150 | **Medie bayesiană** + scor ponderat explicabil | `ranking.py` | O(1) pe specialist |
| 6 | Calculul orelor libere e repetat | **Cache LRU** cu invalidare prin versiune | `store.py` | 0 interogări la a doua afișare |
| 7 | Doi atleți iau aceeași oră simultan | **Index UNIC** în SQLite + tranzacție | `store.py` | garantat de baza de date |
| 8 | Abuz, atacuri web | **CSRF**, **token bucket**, **CSP** fără JavaScript | `security.py` | O(1) pe cerere |
| 9 | Diplome false sau furate | **Magic bytes** + amprentă **SHA-256** | `store.py` | O(mărimea fișierului) |

Rezultatele se văd live pe pagina **`/tehnic`** din aplicație.

---

## 1. Asistentul: Naive Bayes + reguli

**Problema.** Atletul scrie „mi-am rupt ligamentele la fotbal” sau „am emoții la concursuri”. Trebuie să ghicim ce vrea (intenția), una din 8: încep un sport, slăbit, durere, recuperare, performanță, copil, partea mentală, masaj.

**Metoda.** Clasificatorul **Naive Bayes multinomial** e un model de machine learning clasic, folosit de zeci de ani la filtrele de spam. Teorema lui Bayes spune:

```
P(intenție | mesaj) ∝ P(intenție) × P(cuvânt₁ | intenție) × P(cuvânt₂ | intenție) × …
```

- **Antrenare:** pentru fiecare intenție numărăm de câte ori apare fiecare trăsătură în frazele de exemplu. Avem 161 de fraze scrise de noi, în `TRAINING`.
- **Trăsăturile** sunt de trei feluri:
  - cuvintele, după stemming (`genunchiului` → `genunchi`);
  - perechile de cuvinte (`ma_doar`, ca să prindă „mă doare”);
  - bucățile de 4 litere (`^dur`, `urer`), care ajută la forme nevăzute, de exemplu „dureroasă”.
- **Netezirea Laplace** (`alpha = 0.5`): un cuvânt nevăzut la o intenție nu primește probabilitate 0. Altfel un singur cuvânt nou ar anula tot produsul.
- **Logaritmi:** înmulțim zeci de probabilități mici. Ca să nu iasă 0 din cauza preciziei calculatorului, adunăm logaritmii lor.
- **Calibrare cu temperatură:** Naive Bayes presupune că, odată cunoscută intenția, cuvintele apar independent unele de altele. Din cauza asta exagerează încrederea și spune 99,99%. Împărțim scorurile la √(numărul de trăsături): ordinea intențiilor rămâne aceeași, dar procentele devin realiste.
- **Fără ghicit:** dacă mesajul nu conține niciun cuvânt cunoscut („asdf”), modelul răspunde „nu știu”. Nu ghicește la întâmplare.

**Ansamblul** (`assistant.understand`) lucrează așa:
1. Dacă modelul e sigur (≥ 45%), îl ascultăm.
2. Altfel, încercăm reguli pe cuvinte-cheie (expresii regulate).
3. Altfel, dacă am recunoscut un sport, intenția e „încep un sport”.
4. Altfel, asistentul cere clarificări.

Combinăm cele două metode pentru că modelul generalizează, iar regulile sunt previzibile. Asistentul arată sub mesaj cum a înțeles: „Am înțeles: durere · Naive Bayes, încredere 99%”.

**Cât de bun e.** Măsurăm cu **validare leave-one-out**: scoatem o frază, antrenăm pe celelalte 160 și verificăm dacă o ghicește. Repetăm pentru toate cele 161. Rezultatul e **75,8%**. Dacă ar ghici la întâmplare, ar nimeri 12,5% din cazuri, pentru că sunt 8 intenții. Acuratețea crește cu fiecare frază adăugată în `TRAINING`.

**De ce nu un model mare (GPT, BERT):**
- costă bani la fiecare mesaj;
- are nevoie de internet;
- poate inventa sfaturi medicale.

Modelul nostru doar **alege** o intenție. Ce spune asistentul vine din reguli scrise de noi, deci nu poate da sfaturi periculoase.

**Siguranța.** La durere și recuperare, asistentul întreabă mereu de semnele grave: amorțeală, durere în piept, umflătură după lovitură. Dacă atletul are unul, nu recomandă niciun specialist din aplicație. Îl trimite la medic sau la 112.

## 2. Greșeli de scriere: Damerau–Levenshtein

**Metoda.** Distanța dintre două cuvinte e numărul minim de operații care transformă un cuvânt în celălalt. Operațiile sunt inserare, ștergere, înlocuire și **inversarea a două litere vecine**: „fotbla” → „fotbal” costă 1. O calculăm cu **programare dinamică**, rând cu rând, pe un tabel. Păstrăm în memorie doar ultimele două rânduri.

**Optimizări:**
- **Oprire timpurie:** dacă tot rândul curent depășește limita, ne oprim. Cuvintele foarte diferite sunt respinse după 1–2 rânduri.
- **Filtru pe lungime:** dacă lungimile diferă cu mai mult decât limita, nici nu calculăm.
- **Buget adaptat lungimii:**
  - 0 greșeli la cuvinte de cel mult 4 litere, ca „box” să nu devină „bax”;
  - 1 greșeală până la 7 litere;
  - 2 greșeli de la 8 litere în sus.

Folosită pentru sporturi („handbl” → Handbal), orașe („Timisora” → Timișoara) și în căutare.

## 3. Căutare: index inversat + BM25

**Indexul inversat.** Pentru fiecare cuvânt ținem lista profilurilor care îl conțin, cu numărul de apariții. O căutare citește doar listele cuvintelor din interogare, nu toate cele 270 de profiluri. Așa funcționează Google și orice motor de căutare.

**Scorul BM25.** E formula standard din Elasticsearch, Lucene și Solr:

```
scor(profil, interogare) = Σ  IDF(cuvânt) × tf × (k₁ + 1) / (tf + k₁ × (1 − b + b × lungime / lungime_medie))
IDF(cuvânt) = ln( (N − df + 0,5) / (df + 0,5) + 1 )
```

Ce înseamnă fiecare termen:
- **tf** = de câte ori apare cuvântul în profil;
- **df** = în câte profiluri apare;
- **N** = numărul de profiluri, 270.

Ce face formula:
- un cuvânt rar, cum e „portar”, contează mai mult decât unul comun, cum e „antrenor” (IDF);
- a zecea apariție a unui cuvânt adaugă puțin (saturația, k₁ = 1,2);
- profilurile lungi nu sunt avantajate doar pentru că au mai multe cuvinte (normalizarea, b = 0,75).

**Câmpuri ponderate.** Numele, rolul și sportul contează de 3 ori, orașul de 2 ori, diplomele o dată.

**Greșeli de scriere.** Un cuvânt care nu e în index e înlocuit cu cele mai apropiate cuvinte din vocabular, cu pondere 0,8. Le căutăm doar printre cuvintele de lungime apropiată, pe care le ținem grupate după lungime. Cuvintele scurte se potrivesc după început: „kine” găsește „kinetoterapeut”.

**Performanță.** Construirea indexului durează aproximativ 10 ms, la pornire. O căutare durează sub 1 ms. E măsurat live pe `/tehnic`.

## 4. Zona atletului: haversine

„În zona ta” nu înseamnă „exact același nume de oraș”. Cineva din Voluntari trebuie să găsească antrenori din București, aflat la 9 km.

**Formula haversine** dă distanța pe suprafața Pământului, care e o sferă cu raza de 6.371 km, între două puncte date prin latitudine și longitudine:

```
h = sin²(Δlat/2) + cos(lat₁)·cos(lat₂)·sin²(Δlon/2)
distanță = 2 · 6371 · arcsin(√h)
```

**Raza de căutare:** 35 km. Avem 41 de orașe cu coordonate. Ploiești e la 58 km de București, deci în afara razei, iar asistentul spune corect că nu există antrenori în zonă. Cardurile arată distanța, de exemplu „București (9 km)”.

## 5. Recomandare: medie bayesiană + scor explicabil

**Problema.** Un antrenor cu nota 5,0 din 2 recenzii nu e mai sigur decât unul cu 4,9 din 150.

**Media bayesiană** (folosită de IMDb pentru Top 250):

```
nota ajustată = (C × m + n × r) / (C + n)
```

- `m` = media tuturor, 4,75;
- `C` = 25 de „recenzii imaginare” la nota medie;
- `n` = numărul de recenzii, `r` = nota.

Cu puține recenzii, nota trage spre medie. Cu multe recenzii, rămâne nota reală.

**Scorul final** e între 0 și 1:

| Semnal | Pondere |
|---|---|
| nota ajustată bayesian | 40% |
| profil verificat | 20% |
| cât de curând are loc liber: 1/(1 + zile) | 20% |
| potrivirea cu obiectivele cerute, plus relevanța BM25 la căutarea cu text | 20% |

Cardul arată „Potrivire 87%” și **de ce**, de exemplu „profil verificat, liber azi”. Recomandarea nu e o cutie neagră. Abonamentul plătit **nu** influențează scorul.

## 6. Cache LRU pentru „primul loc liber”

Pagina de căutare afișează pentru fiecare specialist primul loc liber. Fără cache, asta ar însemna 216 interogări în baza de date la fiecare încărcare.

**Metoda:** `functools.lru_cache`. Cache-ul ține rezultatele cele mai recente și îl aruncă pe cel nefolosit de cel mai mult timp când se umple. Cheia cache-ului conține trei lucruri:
- id-ul specialistului;
- **ziua și ora curentă**: rezultatul expiră singur la ora următoare;
- un **număr de versiune**, care crește la fiecare programare sau anulare și invalidează tot cache-ul imediat.

Așa evităm cea mai grea problemă a cache-urilor, datele vechi, fără cod complicat de ștergere. Numărul de răspunsuri luate din cache se vede live pe `/tehnic`.

## 7. Programări corecte când doi atleți apasă în aceeași secundă

Verificarea „ora e liberă?” urmată de „salvez programarea” are o problemă: între cele două pași, altcineva poate lua ora. E o **cursă de date** (race condition).

**Soluția:** un **index UNIC** în SQLite pe (specialist, zi, oră). Baza de date refuză a doua programare chiar dacă două cereri ajung simultan. Prindem eroarea și îi spunem atletului „Ora tocmai a fost ocupată”. Testul `test_pages_and_booking` verifică exact acest caz.

## 8. Securitate

- **CSRF** (Cross-Site Request Forgery). Fiecare formular are un token secret, legat de sesiune. Un site străin nu poate trimite formulare în numele atletului. Comparăm tokenul cu `hmac.compare_digest`, care durează la fel de mult indiferent unde diferă textul, ca să nu scurgă informații prin timp.
  - *Bug găsit de teste:* o sesiune fără token compara șirul gol cu șirul gol și accepta cererea. Testul `test_csrf` l-a prins, iar acum un token lipsă e respins.
- **Fără JavaScript + Content-Security-Policy `script-src 'none'`.** Aplicația nu are niciun script, așa că i-am spus browserului să nu ruleze niciunul. Chiar dacă cineva ar reuși să strecoare un `<script>` într-o pagină, browserul îl blochează. În plus, Jinja „escapează” automat tot textul scris de utilizatori.
- **Token bucket (limitare de trafic).** Fiecare utilizator are o „găleată” cu jetoane:
  - asistent: 12 mesaje în rafală, apoi unul la 2 secunde;
  - programări: 6, apoi una la 20 de secunde.

  Rafalele normale trec, dar un robot care trimite mesaje la nesfârșit e oprit.
- **SQL parametrizat** (`?` în loc de lipirea textului în comandă). Previne SQL injection.
- **Cookie-uri** `HttpOnly` și `SameSite=Lax`, semnate cu cheie secretă.
- **Antete de securitate:** `X-Frame-Options: DENY` (pagina nu poate fi pusă în alt site), `nosniff`, `Referrer-Policy`, `Permissions-Policy`.

## 9. Verificarea documentelor: magic bytes + SHA-256

- **Magic bytes.** Primii octeți ai unui fișier spun ce tip este cu adevărat: `%PDF-` pentru PDF, `\x89PNG` pentru PNG, `\xFF\xD8\xFF` pentru JPEG. Un program redenumit `diploma.pdf` e respins, oricare ar fi extensia.
- **Amprenta SHA-256.** E un „număr de identitate” de 64 de caractere, calculat din conținutul fișierului. Același fișier dă mereu aceeași amprentă, iar o singură literă schimbată dă una complet diferită. Dacă aceeași diplomă e încărcată de **două conturi diferite**, a doua e marcată automat „Semnalat: același fișier există pe alt cont”. E un semn clar de fraudă, prins fără ca un om să compare documentele.
- **Limită de 10 MB** pe fișier, impusă de server.

## 10. Arhitectura

```mermaid
flowchart LR
  B[Browser<br/>HTML + CSS, fără JS] -->|formulare + CSRF| F[Flask app.py]
  M[Aplicație mobilă viitoare] -->|JSON| API[/api/...]
  API --> F
  F --> A[assistant.py<br/>stări + reguli]
  A --> N[nlu.py<br/>Naive Bayes + fuzzy]
  A --> G[geo.py<br/>haversine]
  F --> S[search_engine.py<br/>BM25]
  F --> R[ranking.py<br/>scor bayesian]
  F --> ST[store.py<br/>SQLite + cache LRU]
  F --> SEC[security.py<br/>CSRF, token bucket, CSP]
```

Fiecare fișier are o singură responsabilitate și poate fi testat separat. Avem și un **API JSON**, cu aceleași funcții ca site-ul, gata pentru o aplicație de telefon:
- `GET /api/specialisti?q=...&city=...`;
- `GET /api/specialisti/<id>/sloturi?zi=...`;
- `POST /api/asistent`.

## 11. Teste

Rulați testele cu `python tests/test_app.py`. Sunt 15 teste, care verifică:
- distanța de editare, BM25 cu greșeli de scriere, Naive Bayes și acuratețea lui, haversine, media bayesiană;
- conversații complete cu asistentul: sport inexistent în zonă, oraș necunoscut, Voluntari → București, semne grave;
- token bucket, magic bytes și SHA-256 (duplicat pe alt cont);
- toate paginile, o programare, blocarea dublei rezervări, invalidarea cache-ului, API-ul și CSRF.

---

## Demonstrația de 3 minute pentru juriu

1. **Căutare cu greșeală:** scrieți „portar fotbl” în căutare. Apar antrenorii de portari cu „Potrivire 97%” și motivul. *„Aici rulează BM25, formula din Elasticsearch, scrisă de noi, plus Damerau–Levenshtein pentru greșeli.”*
2. **Asistent cu text liber:** scrieți „vreau să mă apuc de fitness, sunt din Voluntari”. Asistentul afișează „Am înțeles: … · Naive Bayes”. După două întrebări arată antrenori din București, la 9 km. *„Clasificator antrenat de noi, plus haversine pentru zonă.”*
3. **Siguranță:** scrieți „mă doare genunchiul”, apoi alegeți „Da, am cel puțin unul”. Asistentul trimite la medic și 112, nu la un specialist.
4. **Zonă fără ofertă:** scrieți „badminton în Cluj”. Răspunsul e „Momentan nu există antrenori de badminton în Cluj-Napoca…”. Nu inventează rezultate.
5. **Programare dublă:** rezervați o oră, apoi încercați aceeași oră din alt browser. Apare „Ora tocmai a fost ocupată”. *„Index unic în baza de date: corect chiar și la cereri simultane.”*
6. **Pagina `/tehnic`:** acuratețea modelului, timpul unei căutări (sub 1 ms), cache-ul, distanțele.

## Întrebări probabile de la juriu

**De ce n-ați folosit ChatGPT?**
Ar costa bani la fiecare mesaj și ar avea nevoie de internet. În plus, poate inventa sfaturi medicale. Modelul nostru doar alege dintre 8 intenții, iar răspunsurile sunt scrise de noi. E mai sigur, gratuit și instantaneu. Un model mare poate fi adăugat doar pentru înțelegerea textului, cu aceleași reguli de siguranță.

**75,8% nu e puțin?**
E măsurat cinstit, pe fraze pe care modelul nu le-a văzut, cu 161 de exemple. Ghicitul la întâmplare ar da 12,5%. Când modelul nu e sigur, intră regulile, iar dacă nici ele nu se potrivesc, asistentul întreabă. Cu mesajele reale ale utilizatorilor, acuratețea crește.

**Cum scalează la 100.000 de specialiști?**
O căutare BM25 citește doar listele cuvintelor din interogare, nu toți specialiștii. Rămâne rapidă și la volume mari. Baza de date se schimbă din SQLite în PostgreSQL, iar codul rămâne aproape la fel. Pentru zonă se folosește un index geografic (PostGIS) în locul parcurgerii orașelor.

**Cum verificați diplomele de fapt?**
În aplicație facem verificarea automată: tipul real al fișierului și amprenta SHA-256 pentru duplicate. Verificarea finală o face un om, la instituția emitentă și în registrele publice ale colegiilor profesionale. Procesul complet e descris în specificația funcțională.

**Cum câștigați bani?**
Doar din abonamentul specialistului. Nu luăm comision, iar atletul plătește ședința direct trainerului. Abonamentul nu influențează ordinea în recomandări, ceea ce păstrează încrederea atleților.
