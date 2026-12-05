# Antrenori (working name)

An app where athletes find and book personal coaches, and coaches pay a (simulated) subscription to be featured. This is a proof of concept: no real payments, and only made-up test data.

- **Plan and build plan: [PLAN.md](PLAN.md).** It replaces `SPEC.md` and `SPEC_COMPETITION.md`, which are no longer followed.
- **Screen designs:** the design canvas linked in PLAN.md.

**Current state: the first version works end to end.**
- Accounts with 3 roles: athlete, coach, admin.
- Coach profile, weekly calendar and simulated subscription (30-day trial, monthly or yearly).
- Admin approval.
- Search by sport, city, area and price.
- Booking from free time slots.
- A chat for each booking.
- Reviews, accepted only after a completed session.
- Admin pages for subscriptions and reports.

## Tech stack

| Part | Tool |
|---|---|
| Framework | Next.js 16 (TypeScript, App Router, Server Actions) |
| Styling | Tailwind CSS 4 |
| Database | SQLite, built into Node.js (`node:sqlite`), in the file `data/app.db` |
| Login | Email and password, hashed with scrypt; the session is kept in an httpOnly cookie |

The database file is created and filled with test data the first time the app runs. No account or keys are needed.

## Run it locally

### 1. Install the tools (once)
- **Node.js 22.5 or newer**, needed for the built-in SQLite: <https://nodejs.org>. On Windows:
  ```powershell
  winget install --id OpenJS.NodeJS.LTS -e
  ```
- **Git**: <https://git-scm.com>, or `winget install --id Git.Git -e`.

Check your Node version with `node --version`.

### 2. Get the code and install packages
```powershell
git clone https://github.com/TudorTigre/hackaton2026.git
cd hackaton2026
npm install
```

### 3. Start the app
```powershell
npm run dev
```
Open <http://localhost:3000>.

Node prints a warning that "SQLite is an experimental feature". You can ignore it.

## Test accounts
All test accounts use the password `Test1234!`. All the people in the data are made up.

| Email | Role | Starting state |
|---|---|---|
| admin@demo.test | admin | |
| mihai.atlet@demo.test | athlete | New, with no bookings |
| ana.atlet@demo.test | athlete | Has a completed session that is not reviewed yet |
| coach.tenis@demo.test | coach | Approved, trial active, one new request and one confirmed session |
| coach.padel@demo.test | coach | Approved, monthly plan |
| coach.fotbal@demo.test | coach | Approved, yearly plan |
| coach.nou@demo.test | coach | Empty profile, not approved (used in the demo) |
| coach.expirat@demo.test | coach | Approved, subscription expired, so not in search |

There are 10 more coaches in București and Cluj-Napoca, so search has results to show.

## Demo script (about 5 minutes)
1. **Coach:** log in as `coach.nou@demo.test`.
   - Fill in the profile: sport, price, description and cancellation terms.
   - On **Calendar**, add hours.
   - On **Abonament**, click **Începe proba gratuită** (Start the free trial).
   - The checklist now says the profile is waiting for approval.
2. **Admin:** log in as `admin@demo.test`, go to **Antrenori** and click **Aprobă** (Approve). Then look at **Abonamente** and **Rapoarte**.
3. **Athlete:** log in as `mihai.atlet@demo.test` and search for the coach's sport and city. Open the profile, read the cancellation terms, pick a day and an hour, and send the request.
4. **Coach:** go to **Rezervări**, click **Confirmă** (Confirm) and reply in the booking's chat.
5. **Coach:** click **Simulare: încheie ședința acum** (Simulation: end the session now), then **Marchează ca finalizată** (Mark as completed). The simulation button is a demo helper, so you don't have to wait for the real session time.
6. **Athlete:** open the booking and leave a 5-star review. The review now appears on the coach's profile.

## Commands
| Command | What it does |
|---|---|
| `npm run dev` | Starts the app for development |
| `npm run db:reset` | Deletes the database. It is created again with fresh test data on the next page load. Stop the app first |
| `npm run lint` | Checks the code with ESLint |
| `npm run build` | Builds the production version and checks TypeScript |
| `npm start` | Runs the production build |
| `npm run test:demo` | Runs the demo above in a real browser, with 27 checks. Needs fresh data and a running app; see the comments at the top of `tests/demo-walkthrough.cjs` |

## Project layout
```
src/
  proxy.ts               sends logged-out users to /login (the server still checks every page and action)
  app/
    page.tsx             home
    login/, signup/      accounts
    antrenori/           search, coach profile ([id]) and booking ([id]/rezerva)
    rezervari/           my bookings, and booking details with chat and review ([id])
    cont/                the coach's profile, calendar and subscription
    admin/               summary, coach approval, subscriptions, reports
  components/            shared UI and forms
  lib/
    db/                  SQLite connection, tables (schema.ts) and test data (seed.ts)
    actions/             Server Actions: every change to data, with permission checks
    data.ts              read queries
    auth.ts              sessions and role checks
    slots.ts             turns weekly hours into free booking slots
    subscription.ts      simulated subscription states
    config.ts            trial length, prices, cities
    strings.ts           site-wide Romanian text
    supabase/            not used yet; kept for a later move to Supabase
tests/demo-walkthrough.cjs
```

## Limits of this proof of concept
- **Hosting:** the SQLite file lives on the machine that runs the app, so the demo is meant to run on one computer. Hosting on Vercel would need a hosted database (for example Supabase), because Vercel does not keep files between requests.
- **Chat:** the chat updates when you send a message or reload the page. It is not live.
- **Times:** all times are in Romania's time zone.
