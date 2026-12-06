# SPEC_GIM.md: GIM (Get in Motion), athletes ↔ trainers and therapists

Version: 1.0 · Date: 2026-12-05 · Status: describes the prototype as built and deployed for the hackathon

Replaces: `SPEC.md` and `SPEC_COMPETITION.md` (the first drafts, kept for history). Code: `gim_app/`. Setup and env vars: `gim_app/README.md`. How each algorithm works: `gim_app/METODE.md`.

**What changed from the first drafts:**
- Two services instead of one: **trainers** (24 sports) and **therapists** for athletes (6 domains).
- A **Survey** with weighted matching and a **one-sentence Survey** filled in by Google Gemini, instead of plain filters.
- Real booking with time slots, a 4-session package and a simulated card payment, instead of booking requests.
- Inbox, notifications, reviews after a held session, and post-session evaluation with a progress page.
- Built with Flask (Python), server-rendered pages and no JavaScript, instead of Next.js.
- The ELO competition module from `SPEC_COMPETITION.md` was not built.

Labels used in this document:
- **[BUILT]**: works in the deployed prototype.
- **[DEMO]**: works, but simplified for the presentation (it would change before a real launch).
- **[LATER]**: not built; planned after the hackathon.

---

## 1. Product summary and goals

### Summary
GIM is a Romanian website where athletes find a **trainer** (antrenor personal) or a **therapist for athletes** (terapeut: kinetoterapie, fizioterapie, masaj sportiv, psihologie sportivă, nutriție sportivă, osteopatie). The athlete answers a short Survey, or writes one sentence that Gemini turns into Survey answers, and gets the 5 best matches with a percentage and the reasons. Then they book a free slot, pay (simulated card or cash), talk to the specialist in the Inbox, and after the session leave a review. The specialist rates each held session in 4 categories, so the athlete can follow their progress. The whole interface is in Romanian.

**Trainers, 24 sports [BUILT]:** Fotbal, Volei, MMA, Fitness, Înot, Tenis, Box, Baschet, Atletism, Yoga, Ciclism, CrossFit, Handbal, Rugby, Karate, Judo, Kickboxing, Gimnastică, Dans sportiv, Schi, Escaladă, Pilates, Padel, Tenis de masă.

**Therapists, 6 domains [BUILT]:** Kinetoterapie, Fizioterapie, Masaj sportiv, Psihologie sportivă, Nutriție sportivă, Osteopatie.

**Where sessions happen [BUILT]:** gym, sports base or clinic; outdoors; at the athlete's home; online. Each specialist says which places they offer.

**Location [BUILT]:** 41 known cities with coordinates. "Near you" means at most 35 km in a straight line (haversine).

### Goals
1. An athlete finds a suitable specialist in under a minute: one sentence or a ~10-question Survey.
2. Every recommendation is explained: a percentage, the reasons, and the full calculation.
3. A specialist creates an account and a complete profile, with schedule and documents, in one sitting.
4. An admin checks each specialist's documents and marks the profile **Verificat**.
5. After each session the athlete gets a simple, visual progress record.

### Revenue
- Specialists pay a subscription (**Abonament Pro: 199 lei/month**, no commission) [DEMO: no billing is built].
- The athlete pays the session directly to the specialist. GIM takes no money from athletes.

### Out of scope for the prototype
Real card payments, real emails, mobile apps, multiple languages, the ELO competition, video calls, password reset, group classes with several athletes per slot.

---

## 2. User roles

| Role | Can do |
|---|---|
| **Athlete** (`user`) | Survey and search, book and cancel sessions, pay, Inbox, notifications, reviews, "Progresul meu", profile picture, delete account. |
| **Specialist** (`specialist`) | Everything on their own profile: services and prices, weekly schedule, documents for verification, profile picture. Sees bookings, marks sessions Held / No-show, evaluates held sessions, answers in the Inbox. |
| **Admin** (`admin`) | Verification queue (opens the uploaded documents, approves or rejects), list of specialists and their status, creates a test session (optionally with 4 evaluated past sessions) for the demo, sees `/tehnic`. |

- One login for all roles. One account has one role.
- Admins are set by hand in Supabase (`update users set role='admin' …`).
- **Email confirmation [DEMO]:** new accounts get a confirmation link shown on screen and in the Vercel logs. Until it is opened they can't book, pay, write messages or upload documents.

---

## 3. Main user journeys

### J1: Athlete finds a specialist with one sentence [BUILT]
1. On `/start` (Survey) the athlete writes, for example: "Am 35 de ani, mă doare genunchiul după alergat, caut pe cineva răbdător în Cluj, seara, până în 150 de lei".
2. Gemini returns JSON with a fixed schema. It is validated exactly like the Survey form: unknown values are dropped.
3. The athlete sees "Ce am înțeles" as chips and the 5 best matches. They can open the Survey pre-filled and correct it.
4. With no API key, an error or a 12 s timeout, a local parser (keywords, sport and city tolerant to typos) is used instead.

### J2: Athlete uses the Survey [BUILT]
- Questions: sport or domain, goals (up to 3), for whom (Nu contează / adult / child / teen / senior), level, preferred style, times, places, individual or group, city, budget, and the 2 things that matter most.
- Result: the top 5 with a percentage, reasons, and a "how we calculated" table.

### J3: Athlete books and pays [BUILT]
1. On a profile: choose the service, then the day and a free hour (computed from the specialist's working days and hours, one session per hour).
2. Choose where (with the address for gym sessions) and how to pay: **simulated card** (no card data asked, no money taken) [DEMO] or cash.
3. **4-session package:** choose 4 different slots; they are booked together or not at all.
4. "Programările mele" lists bookings; a booking can be cancelled until it starts.

### J4: Specialist signs up and gets verified [BUILT]
1. "Sunt specialist": account, then profile (sport/domain, goals, levels, ages, style, places, format, price, city, bio).
2. The profile appears in search and in the Survey immediately, without the Verificat badge.
3. In the panel they set the weekly schedule and upload documents (diplomas, courses, awards).
4. The admin opens each document, approves or rejects it; on approval the profile gets **Verificat** and the specialist gets a notification.

### J5: After the session [BUILT]
1. After the session starts, the specialist marks it **Ținută** (held) or **Nu s-a prezentat** (no-show).
2. Held → the specialist evaluates 4 categories with one status each: **Progres** (teal), **Stabil** (yellow), **De lucrat** (grey), plus an optional note.
   - Trainers: Tehnică, Forță, Rezistență, Atitudine.
   - Therapists: Durere, Mobilitate, Forță, Exerciții acasă.
3. The athlete gets a notification and sees "Progresul meu": one coloured dot per session and category.
4. The athlete can leave one review (1–5 stars) per held session. The rating in search comes only from real reviews.

### J6: Admin demo day [BUILT]
- "Ședință de test" creates yesterday's session between an athlete and a specialist, so held → evaluation → review can be shown live. With "istoric" it also creates 4 past evaluated sessions for the progress page.

---

## 4. Matching and ranking rules

### Survey matching (`matching.py`)
1. **Hard filters:** service and sport/domain, within 35 km of the city, age group (only if chosen; "Nu contează" means no filter), price at most 30% over budget.
2. **Weighted sum (MCDA)** of 9 criteria, each scored 0–1:

| Criterion | Default weight |
|---|---|
| Goals | 18% |
| Level | 12% |
| Style | 12% |
| Schedule | 12% |
| Quality (ratings, Verificat) | 12% |
| Place | 9% |
| Price | 9% |
| Distance | 9% |
| Individual / group | 6% |

3. The 2 things the athlete says matter most get **double weight**.
4. Every result shows its reasons and the full calculation.

### Search ranking (`search_engine.py`, `ranking.py`)
- **BM25** full-text search over profiles, tolerant to typos (Damerau–Levenshtein, Romanian stemming).
- Order: Bayesian average rating (40%), Verificat (20%), free slot soon (20%), match with goals or text (20%). The Bayesian prior stops a single 5-star review beating 80 reviews of 4.9.

---

## 5. Pages

| Area | Pages |
|---|---|
| Public | `/bun-venit` (welcome), `/login`, `/cont-nou`, `/termeni`, `/confidentialitate` |
| Athlete | `/start` (Survey + one sentence), `/survey`, `/` (Caută), `/specialist/<id>` (profile), booking and payment, `/programari`, `/progres`, `/inbox`, notifications, `/cont` |
| Specialist | `/specialisti` (panel: profile, schedule, documents, bookings), session evaluation |
| Admin | `/admin` (verification queue, specialists, test session), `/tehnic` (live technical page) |
| API | `/api/specialisti`, `/api/specialisti/<id>/sloturi` (JSON) |

---

## 6. Data model

Postgres on Supabase (Frankfurt) online; SQLite file locally. Tables are created by the app at start-up, with Row-Level Security on every table.

| Table | Main fields | Notes |
|---|---|---|
| **users** | email, pw_hash (scrypt), role (`user`, `specialist`, `admin`), name, spec_id, active, email_ok, email_token (SHA-256), avatar_v | one account, one role |
| **pros** | owner, data (JSON profile), created | registered specialists; public id = 100000 + pros.id |
| **schedules** | owner, data (JSON weekly hours) | used to compute free slots |
| **bookings** | owner, sid, day, hour, service, price, name, place, payment, status (`programata`, `tinuta`, `neprezentare`) | unique index on specialist + day + hour |
| **reviews** | booking_id (unique), sid, stars 1–5, text, author | only after a held session |
| **evaluations** | booking_id (PK), owner, sid, day, hour, data (JSON category → `up`/`same`/`down`), note | one per held session |
| **documents** | owner, title, kind, status, sha256 | same file on two accounts is flagged |
| **doc_files** | doc_id, data | the uploaded file; only admin and owner can open it |
| **avatars** | user_id, data | 320 px JPEG, re-encoded without metadata |
| **conversations**, **messages** | user ↔ specialist threads | Inbox |
| **notifications** | user_id, kind, text, link, deliver_at, read | delivery delayed outside working hours only if the specialist opts in |
| **chats** | owner, data | state of the old assistant, used only by the API |
| **meta** | version counter | tells other Vercel instances to reload specialists |

---

## 7. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Server | **Python + Flask**, Jinja templates | One language for pages and algorithms; easy to explain to the jury. |
| Front end | Server-rendered HTML + one CSS file, **no JavaScript** | Works on any phone; with CSP `script-src 'none'`, XSS can't run. |
| Database | **Supabase Postgres**, EU (Frankfurt), via pooler (port 6543); SQLite locally | Managed, free tier, data stays in the EU. |
| Hosting | **Vercel**, region `fra1`, root `gim_app`, Flask preset | Deploys on every push to `main`. |
| AI | **Google Gemini** (`GEMINI_API_KEY`, model `gemini-flash-latest`) | Only for the one-sentence Survey; everything else is our own code. |
| Images | **Pillow** | Re-encodes profile pictures, removing EXIF/GPS. |
| Tests | **pytest** (`gim_app/tests/test_app.py`) | Run on SQLite and Postgres. |

---

## 8. Security and privacy

1. **Passwords:** scrypt hashes only; same response time for existing and unknown accounts.
2. **No JavaScript + CSP** `script-src 'none'`: injected scripts can't run.
3. **CSRF** token in every form, compared in constant time.
4. **Rate limiting** (token bucket): login 8 then 1 per 10 s; one-sentence Survey 12 then 1 per 2 s; bookings 6 then 1 per 20 s.
5. **SQL** is always parametrized; Supabase tables have Row-Level Security, so the public API can't read them.
6. **Documents:** real type read from the content (PDF, JPEG, PNG, HEIC, WebP, DOCX, ODT, RTF, TXT), 4 MB limit, Word with macros rejected, opened with a sandbox CSP, visible only to admin and owner.
7. **Profile pictures** re-encoded, so metadata (including GPS) disappears.
8. **Gemini** receives only the sentence: no name, email or account data.
9. **GDPR:** Terms and Privacy pages; at sign-up 16+, terms, and explicit consent for health data (athletes), with the date saved; "Șterge-mi contul" deletes the account and all its data in one transaction.
10. **Secrets** (`DATABASE_URL`, `GIM_SECRET_KEY`, `GEMINI_API_KEY`) live only in Vercel Environment Variables, never in code or chat. Without the first two, the app refuses to start on Vercel.

---

## 9. Build history

| # | Milestone | Status |
|---|---|---|
| 1 | Flask app, 540 fictitious specialists (local demo only), Survey + matching, BM25 search, profiles | [BUILT] |
| 2 | Supabase + Vercel; demo accounts never run online | [BUILT] |
| 3 | Booking with slots, cancel, session status, reviews, 4-session package, simulated payment, places | [BUILT] |
| 4 | GDPR pages and consent, account deletion, admin test session | [BUILT] |
| 5 | Welcome screen, colours (teal #06A2AE, pastel green #A9CF7C, yellow #F5B704), kettlebell logo | [BUILT] |
| 6 | Profile pictures, email confirmation (demo), more document types, saved documents viewable by admin | [BUILT] |
| 7 | One-sentence Survey with Gemini (assistant tab removed) | [BUILT] |
| 8 | Post-session evaluation and "Progresul meu" | [BUILT] |
| 9 | Live technical page `/tehnic`; "Pentru cine" optional | [BUILT] |
| 10 | 180 labelled demo profiles ("Profil demonstrativ") on the live site, so search and the Survey have results; off with `GIM_BOTS=0` | [DEMO] |

---

## 10. Open questions and next steps

### Next steps [LATER]
1. **Real emails** (Brevo or Resend) for confirmation, password reset and notifications.
2. **Real payments** (Stripe or Netopia) and subscription billing for specialists.
3. **Files in Supabase Storage** instead of the database, plus a "please re-upload" button for documents uploaded before files were saved.
4. **Minors:** parental consent before a child's sessions (today: 16+ for own account, the Survey can be filled in for a child).
5. **Group sessions:** several athletes per slot.
6. **Progress over time:** charts per category, goals set together with the specialist.

### Open questions
1. Subscription price and what a free tier would include.
2. Which documents are required per sport or domain (for example a licence for therapists).
3. Whether a lawyer reviews Terms, Privacy and the health-data consent before launch.
4. Whether the ELO competition from `SPEC_COMPETITION.md` is still wanted.
