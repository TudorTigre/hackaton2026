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
| `app.py` | Paginile (rutele Flask): căutare, profil, programare, programările mele, panoul specialistului, asistent |
| `data.py` | Secțiuni, sporturi, tipuri de specialiști și cei 270 de specialiști fictivi (216 traineri, 54 terapeuți) |
| `store.py` | Baza de date SQLite (`gim.db`, creată automat): programări, documente, program de lucru, conversații; calculul orelor libere |
| `assistant.py` | Asistentul GIM: întrebări, recunoașterea a ~50 de sporturi, semne de alarmă, redirecționare doar în zona atletului |
| `templates/` | Paginile HTML (Jinja) |
| `static/style.css` | Design-ul |
| `tests/test_app.py` | Teste pentru asistent, pagini și programare |

## Ce face

- **Căutare** cu filtre (sport, obiectiv, tip de specialist, oraș, buget, verificați, ordine).
- **Profil** cu diplome, cursuri, premii (cu statusul verificării) și recenzii.
- **Programare**: serviciu → zi → oră liberă → nume. Aceeași oră nu poate fi rezervată de două ori (index unic în SQLite).
- **Programările mele**, cu anulare. Fiecare browser are un id anonim în cookie.
- **Panoul specialistului**: încărcare documente (se salvează doar numele), program săptămânal salvat, numărul de sloturi calculat.
- **Asistentul GIM**: dacă nu găsește specialiști în zona atletului, spune doar că nu există în zonă.

## Note

- Toți specialiștii, diplomele și recenziile sunt fictive.
- Model de business: doar abonamentul specialistului; atletul plătește ședința direct trainerului.
- Pentru producție: setează `GIM_SECRET_KEY` și rulează cu un server WSGI (ex. `gunicorn app:app`).
