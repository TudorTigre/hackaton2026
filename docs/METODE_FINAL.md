# GIM — cum funcționează, pe înțelesul tuturor

Acest document explică metodele din spatele site-ului GIM (Get in Motion): **ce face** fiecare, **cum** o face și **de ce** e o alegere bună. E scris pentru oricine, nu doar pentru programatori. Pentru formule și detalii de cod vezi [`gim_app/METODE.md`](../gim_app/METODE.md), iar cifrele live sunt pe pagina `/tehnic` din aplicație.

---

## Pe scurt

| Ce vrea omul | Ce folosim | De ce e eficient |
|---|---|---|
| Să spună într-o propoziție ce caută | Google Gemini + o analiză locală de rezervă | Atletul nu completează nimic; dacă AI-ul cade, site-ul merge mai departe |
| Să primească specialistul potrivit | Filtre obligatorii + sumă ponderată pe 9 criterii | Rapid, corect și explicat: vezi exact de ce ți-a ieșit fiecare |
| Să caute după text, chiar cu greșeli | Index inversat + BM25 + distanța între cuvinte | Ca la Google: răspuns în sub o milisecundă |
| Să găsească pe cineva aproape | Distanța pe glob (haversine), 35 km | „Voluntari” găsește și București |
| Să vadă întâi specialiștii buni | Media bayesiană a notelor | O notă de 5 din 2 recenzii nu bate 4,9 din 150 |
| Să rezerve fără suprapuneri | Index unic în baza de date + tranzacții | Două persoane nu pot lua aceeași oră, nici în aceeași secundă |
| Să-și vadă progresul | Evaluare cu 3 culori pe 4 categorii | Specialistul completează în 10 secunde, atletul înțelege dintr-o privire |
| Să aibă încredere în specialiști | Verificarea documentelor (tipul real + amprentă) | Fișierele false și diplomele copiate sunt prinse automat |
| Ca datele să fie în siguranță | Fără JavaScript, CSRF, limitări, parole criptate, GDPR | Atacurile obișnuite pe site-uri nu au pe unde intra |

---

## 1. Survey-ul dintr-o propoziție (inteligență artificială)

**Ce face.** Atletul scrie, de exemplu: *„Am 35 de ani, mă doare genunchiul după alergat, caut pe cineva răbdător în Cluj, seara, până în 150 de lei.”* Site-ul înțelege: terapie, durere, adult, stil răbdător, Cluj, seara, buget 150 lei. Apoi arată direct cei mai potriviți specialiști.

**Cum funcționează.**
1. Trimitem propoziția la **Google Gemini** cu instrucțiuni clare și un „formular” fix (o schemă): ce câmpuri există și ce valori sunt permise.
2. Gemini răspunde completând formularul.
3. **Verificăm răspunsul** exact ca pe un formular completat de om: orice valoare necunoscută e aruncată. AI-ul nu poate „inventa” un sport sau un oraș care nu există la noi.
4. Ce am înțeles apare ca etichete („Kinetoterapie”, „Durere”, „Cluj-Napoca”…), iar atletul poate corecta în Survey.
5. **Rezerva:** dacă Gemini nu răspunde în 12 secunde, dă eroare sau nu e configurat, propoziția e citită de **analiza noastră locală**: caută cuvinte-cheie („doare”, „genunchi”, „seara”, „lei”), sportul și orașul, chiar scrise greșit.

**De ce e eficient.**
- **AI-ul face doar ce face bine:** înțelege limbajul natural. Alegerea specialistului o face algoritmul nostru, care e previzibil și explicabil.
- **Nu se blochează niciodată:** fără internet sau fără cheie, site-ul tot răspunde.
- **Confidențialitate:** la Gemini ajunge doar propoziția, fără nume, email sau alte date din cont.
- **Nu presupune nimic:** dacă nu spui vârsta, nu bifează „adult” din oficiu, ca să nu ascundă antrenorii de copii sau adolescenți.

---

## 2. Potrivirea din Survey: cum alegem cei mai buni 5

**Ce face.** Din toți specialiștii, alege 5 și îi arată cu un procent („Potrivire 87%”) și cu motivele.

**Cum funcționează, în doi pași.**

**Pasul 1, filtrele obligatorii.** Ca la un interviu de angajare, întâi eliminăm pe cei care sigur nu se potrivesc:
- alt serviciu sau alt sport;
- mai departe de 35 km de orașul tău;
- nu lucrează cu grupa ta de vârstă (doar dacă ai ales una);
- prețul e cu mai mult de 30% peste bugetul tău.

**Pasul 2, nota pe criterii.** Fiecare candidat rămas primește o notă de la 0 la 1 pe fiecare criteriu, iar notele se adună cu ponderi:

| Criteriu | Pondere |
|---|---|
| Obiective (performanță, slăbit, durere…) | 18% |
| Nivel | 12% |
| Stilul specialistului | 12% |
| Program (dimineața, seara, weekend) | 12% |
| Note și profil verificat | 12% |
| Locul ședințelor | 9% |
| Preț | 9% |
| Distanță | 9% |
| Individual sau în grup | 6% |

La final întrebăm: **„Ce contează cel mai mult pentru tine?”** Cele două lucruri alese primesc **pondere dublă**. Cine alege „prețul” vede mai sus specialiștii ieftini; cine alege „să fie aproape” îi vede pe cei din apropiere.

**De ce e eficient.**
- Metoda se numește **analiză multi-criteriu** și e folosită la decizii reale (achiziții publice, alegerea unui furnizor). E simplă, dar corectă: nimeni nu e eliminat pentru un singur detaliu, cu excepția celor obligatorii.
- **Fără cutie neagră:** sub fiecare rezultat apare „de ce” și un tabel cu calculul complet. Oricine poate verifica.
- **Rapid:** câteva sute de specialiști se compară în câteva milisecunde.
- **Personalizat:** aceleași răspunsuri dau rezultate diferite în funcție de ce contează pentru tine.

---

## 3. Căutarea după text (ca la Google)

**Ce face.** Scrii „kinetoterapet genunchi Iasi” (cu greșeli) și primești kinetoterapeuți din Iași care lucrează cu genunchi.

**Cum funcționează.**
- **Indexul inversat**, ca indexul de la finalul unei cărți: pentru fiecare cuvânt știm în ce profiluri apare. La o căutare citim doar listele cuvintelor tale, nu toate profilurile.
- **Scorul BM25**, formula folosită de motoarele de căutare profesionale:
  - un cuvânt rar („portar”) contează mai mult decât unul comun („antrenor”);
  - un cuvânt repetat de 10 ori nu valorează de 10 ori mai mult;
  - profilurile lungi nu sunt avantajate doar pentru că au mai mult text.
- **Câmpurile importante cântăresc mai mult:** numele, rolul și sportul contează de 3 ori, orașul de 2 ori.
- **Greșelile de scriere:** măsurăm câte litere trebuie schimbate ca să ajungi de la un cuvânt la altul („fotbla” → „fotbal” = 1 schimbare). Cuvintele scurte trebuie scrise corect („box” nu devine „bax”), cele lungi pot avea 1–2 greșeli.

**De ce e eficient.**
- O căutare durează **sub o milisecundă** (se vede live pe `/tehnic`).
- Rezultatele sunt relevante, nu doar „conțin cuvântul”.
- Oamenii scriu pe telefon, fără diacritice și cu greșeli; căutarea îi înțelege oricum.

---

## 4. „În zona ta”: distanța reală

**Ce face.** Cineva din Voluntari găsește și antrenori din București, aflat la 9 km.

**Cum funcționează.** Avem coordonatele (latitudine, longitudine) pentru 41 de orașe. Calculăm distanța în linie dreaptă pe suprafața Pământului cu **formula haversine**, cea folosită în navigație și în GPS. „În zona ta” înseamnă cel mult **35 km**.

**De ce e eficient.**
- Nu depinde de numele exact al orașului: localitățile de lângă orașele mari sunt incluse natural.
- Calculul e instantaneu, fără servicii externe de hărți (gratuit și fără date trimise altcuiva).
- Cardurile arată distanța („București, 9 km”), deci atletul știe la ce se înhamă.

---

## 5. Ordinea în căutare: cine apare primul

**Problema.** Un specialist cu nota 5,0 din 2 recenzii nu e mai sigur decât unul cu 4,9 din 150.

**Cum funcționează.**
- **Media bayesiană** (aceeași idee ca la topul de filme IMDb): fiecare specialist pornește ca și cum ar avea 25 de recenzii „imaginare” la nota medie a tuturor. Cu puține recenzii reale, nota rămâne aproape de medie; cu multe, ajunge la nota lui reală.
- Scorul final amestecă patru semnale:

| Semnal | Pondere |
|---|---|
| Nota ajustată | 40% |
| Profil verificat de admin | 20% |
| Are loc liber curând | 20% |
| Se potrivește cu ce ai căutat | 20% |

**De ce e eficient.**
- **Corect față de toți:** nimeni nu „sare” în top cu o singură recenzie, dar nici nu e îngropat pentru totdeauna.
- **Util:** cine are loc liber mâine apare mai sus decât cine e ocupat o lună.
- **Cinstit:** abonamentul plătit de specialist **nu** influențează ordinea.

---

## 6. „Primul loc liber”, calculat o singură dată

**Problema.** Pagina de căutare arată pentru fiecare specialist primul loc liber. Calculat de fiecare dată, ar însemna sute de interogări în baza de date la fiecare încărcare.

**Cum funcționează.** Folosim un **cache** (o memorie de scurtă durată): rezultatul se calculează o dată și se refolosește. Se recalculează automat:
- la fiecare oră nouă;
- imediat ce cineva face sau anulează o programare.

**De ce e eficient.** Majoritatea afișărilor vin din memorie, nu din baza de date, deci pagina se încarcă repede. Datele nu sunt niciodată vechi, pentru că orice programare „șterge” memoria. Câte răspunsuri vin din cache se vede live pe `/tehnic`.

---

## 7. Programări fără suprapuneri

**Ce face.** Atletul alege o zi și o oră liberă, locul și plata, și primește confirmarea.

**Cum funcționează.**
- **Orele libere** se calculează din programul specialistului (zilele în care lucrează și intervalul, de exemplu 9–17), câte o ședință pe oră, minus orele deja rezervate și orele trecute.
- **Două persoane, aceeași oră, aceeași secundă:** baza de date are o regulă (**index unic**) că o oră a unui specialist poate fi rezervată o singură dată. A doua cerere e refuzată de baza de date însăși, iar atletul vede „Ora tocmai a fost ocupată”.
- **Pachetul de 4 ședințe** se rezervă într-o **tranzacție**: ori se salvează toate cele 4, ori niciuna. Nu rămâi cu 3 ședințe din 4.
- **Anulare** posibilă până începe ședința.
- **Plata cu cardul e simulată:** nu cerem date de card și nu luăm bani; restul fluxului e cel real.

**De ce e eficient.** Verificarea „e liberă ora?” făcută doar de site nu e suficientă: între verificare și salvare, altcineva poate lua ora. Regula din baza de date e garanția finală, fără cozi sau blocări complicate.

---

## 8. După ședință: statusul, recenzia și progresul

**Ce face.**
1. După ce ședința începe, specialistul o marchează **Ținută** sau **Nu s-a prezentat**.
2. Pentru o ședință ținută, specialistul alege pentru 4 categorii un status:

| Antrenori | Terapeuți |
|---|---|
| Tehnică | Durere |
| Forță | Mobilitate |
| Rezistență | Forță |
| Atitudine | Exerciții acasă |

   Statusurile sunt doar trei, fiecare cu o culoare: **Progres** (turcoaz), **Stabil** (galben), **De lucrat** (gri), plus un rând opțional de notițe.
3. Atletul primește o notificare și vede în **„Progresul meu”** un tabel cu o bulină colorată pe ședință, pentru fiecare categorie.
4. Atletul poate lăsa **o singură recenzie** (1–5 stele) pentru fiecare ședință ținută.

**De ce e eficient.**
- **Rapid pentru specialist:** 4 alegeri, cam 10 secunde. Un sistem cu note de la 1 la 10 sau texte lungi n-ar fi completat de nimeni.
- **Clar pentru atlet:** culorile se citesc dintr-o privire; un rând plin de turcoaz înseamnă că progresezi.
- **Recenzii reale:** doar cine a avut o ședință ținută poate da o notă, o singură dată. Nota din căutare vine din recenzii reale, nu din recenzii false.

---

## 9. Încrederea: verificarea specialiștilor

**Ce face.** Specialistul își încarcă diplomele și certificatele. Adminul le deschide, le aprobă sau le respinge, iar profilul aprobat primește eticheta **Verificat**.

**Cum funcționează.**
- **Tipul real al fișierului:** primele câteva caractere dintr-un fișier spun ce este cu adevărat (un PDF începe mereu cu `%PDF`). Un program redenumit „diploma.pdf” e respins. Acceptăm PDF, poze (JPEG, PNG, HEIC, WebP), Word (DOCX), ODT, RTF și TXT, cel mult 4 MB. Documentele Word cu macro-uri sunt respinse.
- **Amprenta fișierului (SHA-256):** din conținutul fiecărui fișier calculăm un cod unic, ca o amprentă digitală. Dacă **aceeași diplomă** apare pe **două conturi diferite**, a doua e semnalată automat adminului.
- **Acces:** documentele le văd doar adminul și specialistul care le-a încărcat; se deschid într-un mod izolat al browserului, în care nu pot rula nimic.

**De ce e eficient.** Fraudele simple (fișiere false, aceeași diplomă folosită de mai mulți) sunt prinse fără ca un om să compare documente. Adminul se concentrează doar pe ce contează: e diploma reală?

---

## 10. Inbox și notificări care respectă programul

**Ce face.** Atletul și specialistul își scriu direct pe site. Clopoțelul din meniu anunță mesajele noi, programările, documentele aprobate și evaluările.

**Cum funcționează.** Implicit, specialistul vede notificările imediat. Dacă bifează în panou „Fără mesaje sau notificări în afara programului”, mesajul se salvează imediat, dar **notificarea către el** primește o oră de livrare: acum, dacă e în program, sau la începutul următorului interval de lucru. Atletul vede, de exemplu: „Andrei e acum în afara programului. Primește notificarea mâine la 8:00.”

**De ce e eficient.** Specialiștii nu sunt deranjați noaptea, iar atletul știe la ce să se aștepte, fără să creadă că a fost ignorat. O conversație o văd doar cei doi participanți.

---

## 11. Conturi, parole și confirmarea emailului

- **Trei roluri, un singur login:** Atlet, Specialist, Admin. Fiecare vede doar paginile rolului său.
- **Parolele nu sunt salvate niciodată.** Salvăm doar un rezultat criptat (scrypt), din care parola nu poate fi refăcută. Chiar dacă cineva ar fura baza de date, n-ar afla parolele.
- **Același timp de răspuns** pentru conturi existente și inexistente, ca nimeni să nu poată afla cine are cont pe site.
- **Confirmarea emailului:** contul nou primește un link unic. Până la confirmare nu se pot face programări, plăți sau mesaje. În baza de date păstrăm doar amprenta linkului, nu linkul. (În prototip linkul apare pe ecran, nu se trimite email real.)
- **Poze de profil:** fiecare poză e redesenată de la zero (320 px). Așa dispar metadatele ascunse, inclusiv locul unde a fost făcută poza (GPS).

---

## 12. Securitate: atacurile obișnuite nu au pe unde intra

| Atac | Ce înseamnă | Cum ne apărăm |
|---|---|---|
| **Cod injectat (XSS)** | Cineva strecoară un script într-un mesaj, care rulează la alții în browser | Site-ul **nu folosește deloc JavaScript**, așa că i-am spus browserului să refuze orice script. Plus, tot textul scris de oameni e „neutralizat” automat |
| **Formular trimis din alt site (CSRF)** | Un site străin trimite un formular în numele tău | Fiecare formular are un cod secret, legat de sesiunea ta |
| **Ghicirea parolei / spam** | Un robot încearcă mii de parole sau trimite mii de cereri | Limitări de tip „găleată cu jetoane”: login 8 încercări, apoi una la 10 s; Survey din propoziție 12, apoi una la 2 s; programări 6, apoi una la 20 s |
| **SQL injection** | Text care „păcălește” baza de date să execute comenzi | Textul utilizatorului nu e lipit niciodată în comenzi; e trimis separat |
| **Citirea bazei de date din afară** | Accesarea tabelelor prin API-ul public Supabase | Row-Level Security activat pe toate tabelele |
| **Site-ul pus într-o ramă (clickjacking)** | Pagina noastră ascunsă în alt site | Antete care interzic afișarea în alte site-uri |

**De ce e eficient.** Majoritatea apărărilor sunt „pasive”: nu trebuie să recunoaștem atacul, ci pur și simplu nu există ușa pe unde ar intra.

---

## 13. Date personale (GDPR)

- Pagini de **Termeni** și **Confidențialitate**.
- La înregistrare: confirmare de vârstă (16+), acceptarea termenilor și, la atleți, **acord explicit pentru datele de sănătate** (durerea sau accidentarea despre care vorbesc), cu data salvată.
- **„Șterge-mi contul”** șterge contul și toate datele lui (programări, mesaje, documente, poze, evaluări) într-o singură operație.
- Toate datele stau **în Uniunea Europeană** (Frankfurt).

---

## 14. Arhitectura: cum stă totul în picioare

- **Serverul:** Python cu Flask. Paginile sunt construite pe server și trimise gata făcute browserului. Merg pe orice telefon, oricât de vechi.
- **Găzduirea:** Vercel, în Frankfurt. La fiecare actualizare a codului, site-ul se publică automat.
- **Baza de date:** Postgres pe Supabase, tot în Frankfurt, lângă server, deci răspunsuri rapide. Pe calculator, pentru dezvoltare, un fișier SQLite.
- **Mai multe copii ale site-ului:** la trafic mare, Vercel pornește mai multe copii. Un **contor comun** în baza de date le anunță când s-a schimbat ceva (un specialist nou, o programare), ca toate să arate aceleași date.
- **Design:** un singur fișier CSS, versionat automat, ca schimbările de culori să apară imediat la toată lumea.

**De ce e eficient.** Puține piese, toate gestionate de alții (fără servere de întreținut), cost aproape zero la început și date în UE.

---

## 15. Testele: cum știm că merge

Avem **49 de teste automate** care simulează oameni reali pe site: își fac cont, caută, rezervă, plătesc, scriu mesaje, încarcă documente, evaluează ședințe, își șterg contul. Rulează atât pe SQLite, cât și pe Postgres, ca în producție.

Testele au prins bug-uri reale înainte să ajungă pe site. De exemplu, o sesiune fără cod de securitate era acceptată, iar un oraș urmat de virgulă („Cluj, seara”) nu era recunoscut.

**De ce e eficient.** Orice schimbare se verifică în ~10 secunde, deci putem modifica site-ul repede fără să stricăm ce mergea deja.
