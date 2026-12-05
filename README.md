# GIM — Get in Motion

Platformă românească prin care sportivii găsesc un **antrenor personal** (24 de sporturi) sau un **terapeut pentru sportivi** (kinetoterapie, fizioterapie, masaj sportiv, psihologie, nutriție, osteopatie).

- **Survey** de ~10 întrebări sau **o singură propoziție** (completată de Google Gemini) → cei mai potriviți 5 specialiști, cu procent și motive.
- **Programare** pe ore libere, pachet de 4 ședințe, plată cu cardul simulată sau numerar.
- **Inbox**, notificări, recenzii după ședințele ținute.
- **Evaluare după ședință** (Progres / Stabil / De lucrat pe 4 categorii) și pagina **„Progresul meu”**.
- Specialiștii își încarcă diplomele; adminul le verifică și marchează profilul **Verificat**.

Aplicație Flask (Python), pagini generate pe server, fără JavaScript. Online pe **Vercel** (Frankfurt), cu baza de date în **Supabase** (Postgres, UE).

## Structura repo-ului

```
gim_app/          aplicația (Flask): cod, pagini, CSS, teste
  README.md       pornire, variabile de mediu, conturi demo, deploy
  METODE.md       explicația algoritmilor, pentru juriu
docs/
  SPEC_GIM.md     specificația produsului, așa cum e construit
  METODE_FINAL.md cum funcționează site-ul, pe înțelesul tuturor
  SPEC.md, SPEC_COMPETITION.md   primele schițe (istoric)
```

## Pornire rapidă (pe calculator)

```bash
cd gim_app
pip install -r requirements.txt
python app.py
```

Deschide <http://127.0.0.1:5000>. Pentru conturile și specialiștii demo, pornește cu `GIM_DEMO=1` (detalii în [gim_app/README.md](gim_app/README.md)).

Teste:

```bash
cd gim_app && python -m pytest -q tests
```

## Online

Vercel → proiect cu **Root Directory `gim_app`**, preset **Flask**. Fiecare merge în `main` publică automat. Variabilele de mediu (`DATABASE_URL`, `GIM_SECRET_KEY`, `GEMINI_API_KEY`) se pun doar în Vercel → Settings → Environment Variables, niciodată în cod. Pașii compleți: [gim_app/README.md](gim_app/README.md#online-vercel--supabase).

## Mai mult

- Ce face produsul și de ce: [docs/SPEC_GIM.md](docs/SPEC_GIM.md)
- Cum funcționează site-ul, pe înțelesul tuturor: [docs/METODE_FINAL.md](docs/METODE_FINAL.md)
- Detalii tehnice și formule: [gim_app/METODE.md](gim_app/METODE.md) și pagina `/tehnic` din aplicație
