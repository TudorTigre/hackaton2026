# Antrenori (working name)

An app where athletes find and book personal coaches, and coaches pay a (simulated) subscription to be featured. Proof of concept: no real payments, made-up test data.

- **Plan and build plan: [PLAN.md](PLAN.md)** (this replaces `SPEC.md` and `SPEC_COMPETITION.md`, which are no longer followed)

**Current state: milestone V1-0 (project skeleton).** There is a Romanian home page with a header, footer and the 6 sport tiles. There are no accounts, database tables or search yet; those come in V1-1 and later.

## Tech stack

| Part | Tool |
|---|---|
| Framework | Next.js 16 (TypeScript, App Router) |
| Styling | Tailwind CSS 4 |
| Database, login, files | Supabase, EU region (connection helpers only so far, in `src/lib/supabase/`) |
| Hosting | Vercel |

## Run it locally

### 1. Install the tools (once)
- **Node.js 20 or newer** (LTS): <https://nodejs.org>, or on Windows:
  ```powershell
  winget install --id OpenJS.NodeJS.LTS -e
  ```
- **Git**: <https://git-scm.com>, or `winget install --id Git.Git -e`

Open a new terminal afterwards so `node` and `npm` are found. Check with `node --version`.

### 2. Get the code and install packages
```powershell
git clone https://github.com/TudorTigre/hackaton2026.git
cd hackaton2026
npm install
```

### 3. Environment variables (optional for now)
The home page works without them. You need them from V1-1 onward, when the app starts using Supabase.
```powershell
Copy-Item .env.example .env.local
```
Then fill in `.env.local` with the values from your Supabase project (see below). `.env.local` is git-ignored: **never commit real keys**, and never put them in the code.

| Variable | Where to find it |
|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase dashboard → Project Settings → Data API → Project URL |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Supabase dashboard → Project Settings → API Keys → Publishable key |

Only the *publishable* key belongs here. The secret (service role) key must never be in a `NEXT_PUBLIC_` variable.

### 4. Start the app
```powershell
npm run dev
```
Open <http://localhost:3000>. Edits to files in `src/` show up in the browser straight away.

### Other commands
| Command | What it does |
|---|---|
| `npm run lint` | Checks the code with ESLint |
| `npm run build` | Builds the production version (also checks TypeScript) |
| `npm start` | Runs the production build locally, after `npm run build` |

## Create the Supabase project (once)
1. Sign up at <https://supabase.com> and click **New project**.
2. Choose the region **Central EU (Frankfurt)**, so data stays in the EU (GDPR, SPEC.md section 7).
3. Save the database password in a password manager. It is not needed in this app.
4. Copy the Project URL and publishable key into `.env.local` (step 3 above).

## Deploy on Vercel
1. Sign in at <https://vercel.com> with GitHub and click **Add New → Project**.
2. Import this GitHub repository. Vercel detects Next.js; keep the default settings.
3. Under **Environment Variables**, add the same two variables as in `.env.local`.
4. Click **Deploy**. Every push to `main` deploys again automatically.

Note: Vercel's free Hobby plan is for non-commercial use. Expect the Pro plan at launch (SPEC.md section 6).

## Project layout
```
src/
  app/
    layout.tsx        Romanian page frame: header, footer, metadata
    page.tsx          Home page
    globals.css       Tailwind and base styles
  components/         Header, Footer, SportTile
  lib/
    strings.ts        All Romanian text (change the brand name here)
    sports.ts         The 6 sports and their slugs
    supabase/         Supabase clients for browser and server (not used yet)
.env.example          Names of the environment variables, without values
```
