# GIM (Get in Motion) — prototip

Prototip interactiv, un singur fișier HTML, fără dependențe. Deschide `index.html` în browser sau, cu aplicația Next.js pornită (`npm run dev`), mergi la <http://localhost:3000/gim/index.html>.

## Ce conține

- **Căutare** în două secțiuni, Traineri (24 de sporturi) și Terapeuți (6 domenii), cu filtre după obiectiv, tip de specialist, oraș, buget și profiluri verificate.
- **Profil specialist** cu diplome, cursuri și premii, fiecare cu statusul verificării, plus recenzii.
- **Programare** fără apeluri sau mesaje: serviciu, zi, oră liberă, confirmare. Programările se salvează în browser (`localStorage`).
- **Asistentul GIM** (chatbot cu reguli): pune 3–5 întrebări, recunoaște ~50 de sporturi și sinonime, verifică semnele de alarmă la durere și trimite atletul la specialiștii potriviți din zona lui. Dacă nu găsește nimic, spune doar că nu există specialiști în zonă.
- **Panoul specialistului**: pașii verificării, încărcare documente, program de lucru setat o singură dată.

## Model de business

Singura sursă de venit este abonamentul specialistului. GIM nu ia comision; atletul plătește ședința direct trainerului.

## Note

- Toți specialiștii, diplomele și recenziile sunt fictive (date demonstrative).
- Nu există backend: fără conturi, plăți sau verificare reală.
- Specificația funcțională completă este documentul „GIM (Get in Motion) — Specificație funcțională” din Claude.
