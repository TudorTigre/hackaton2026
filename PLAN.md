# PLAN.md: Coach booking app

Source: "Coach booking app plan" (Dec 5, 2026, @tudor). This file replaces `SPEC.md` and `SPEC_COMPETITION.md` as the guide for building the app. Those two files are ignored.

Part A is the plan as written. Part B turns it into a build plan for this repository.

Labels:
- **[DEFAULT]**: a choice made to start coding. Change it if it is wrong.
- **[OPEN]**: an open decision from the plan.

---

# Part A: The plan

## The idea
An app where people book personal coaches, and coaches pay a monthly or yearly subscription to be featured on it. Athletes find a coach, pick a time and book in the app.

## Core features

| User | First-version features |
|---|---|
| Athlete | Search by sport, area and price; coach profiles; booking; chat; reviews |
| Coach | Subscription; profile; calendar; prices; booking requests |
| Admin | Coach approval; subscription status; reports |

## Business model
This is a proof of concept that will not be released, so the business model is shown in theory and no money moves. In theory, the coach subscription is the only revenue, with no commission on sessions.

| Plan | Price | What the coach gets |
|---|---|---|
| Monthly | €19 per month | Featured profile and bookings through the app |
| Yearly | €190 per year | The same, with two months free |

- A coach's profile is shown while the subscription is active.
- Athletes pay the coach directly, outside the app.
- New coaches get a free trial, starting at 30 days as a test.
- In the app, subscribing and starting the trial only change the coach's status. No payment provider is connected.

## Basic rules
1. Approve each coach before the profile appears.
2. Accept reviews only after a completed session.
3. Let coaches state their cancellation and refund terms.
4. Use made-up test data, not real people's documents.

## Build steps
1. **Design.** Draw the search, profile, booking and subscription screens.
2. **Build.** Add accounts, profiles, simulated subscriptions, booking, chat, reviews and admin.
3. **Test.** Walk through each role with sample accounts.
4. **Demo.** Show a coach being approved, found, booked and reviewed.

## Open decisions
- [ ] **[OPEN]** Which city and sports come first? **[DEFAULT]** Bucharest and Cluj-Napoca, with the 6 sports already in `src/lib/sports.ts`: fotbal 1v1, tenis, padel, baschet 1v1, tenis de masă and biliard.
- [ ] **[OPEN]** Is 30 days the right free trial length? **[DEFAULT]** 30 days, set in one constant (`TRIAL_DAYS`) so it is easy to change.

---

# Part B: Build plan

**Status (Dec 5, 2026): M0–M9 are built.** The demo walkthrough in section 9 passes in a real browser (`npm run test:demo`, 27 checks). Screen designs: <https://claude.ai/artifact/3LWPw81FfftzQaUd8uEenb>.

**Change made while building [DEFAULT]:** no Supabase project was available, so the proof of concept uses a **local SQLite database** (built into Node.js 22.5+) and its own email and password login:
- The tables are the ones in section 3, and they are created and filled with test data automatically.
- Permissions are checked in every Server Action and page, instead of by Supabase Row Level Security.
- Moving to Supabase later means porting `src/lib/db/schema.ts`, `src/lib/data.ts` and `src/lib/actions/`.

## 1. Stack
The V1-0 skeleton stays, except for the database (see the status note above):

| Part | Tool |
|---|---|
| Framework | Next.js 16.5, App Router, TypeScript, with `cacheComponents` turned on |
| Styling | Tailwind CSS 4 |
| Database, login | **Built:** SQLite (`node:sqlite`) with its own email and password login. **Later:** Supabase (Postgres, Auth, Row Level Security) |
| Hosting (optional for the demo) | Vercel |

**Next.js 16 points to follow** (from `node_modules/next/dist/docs/`):
- Middleware is now called **Proxy**. Use `src/proxy.ts` only for quick redirects, such as sending a logged-out user to `/login`. Check permissions again on the server.
- `params`, `searchParams` and `cookies()` are Promises, so `await` them. The `PageProps<'/route'>` helper gives their types.
- `cacheComponents` is on, so a page that reads per-user data must render that part inside `<Suspense>`.
- Every change to data goes through a Server Action (`'use server'`). Each action checks who the user is and what they are allowed to do, because anyone can call it with a direct POST request.

**UI language [DEFAULT]:** Romanian, as in the skeleton. All text stays in `src/lib/strings.ts`.
**Currency:** EUR, shown as "€19 / lună".

## 2. Roles and accounts
- One Supabase Auth account per person, with email and password. Email confirmation is off for the demo.
- `profiles.role` is `athlete`, `coach` or `admin`. A user picks athlete or coach when signing up. Admin is set only in the seed data.
- Sample accounts are created by the seed script (section 8).

## 3. Data model (Postgres, Supabase)

```
profiles          id (= auth.users.id), role, full_name, city, phone?, created_at
coaches           id (= profiles.id), bio, sports[] (sport slugs), city, area,
                  price_per_session_eur, session_minutes (default 60),
                  cancellation_terms (text, required), photo_url?,
                  approval_status: pending | approved | rejected,
                  approved_at?, rejection_reason?
subscriptions     id, coach_id, plan: trial | monthly | yearly,
                  status: trialing | active | cancelled | expired,
                  started_at, current_period_end, cancelled_at?
availability      id, coach_id, weekday (0-6), start_time, end_time
                  -- weekly recurring hours; bookable slots are made from these
time_off          id, coach_id, date            -- optional V2
bookings          id, athlete_id, coach_id, starts_at, ends_at, sport, note?,
                  status: requested | confirmed | declined | cancelled | completed,
                  price_eur (copied from the coach at booking time),
                  created_at, decided_at?, completed_at?
messages          id, booking_id, sender_id, body, created_at
reviews           id, booking_id (unique), athlete_id, coach_id,
                  rating (1-5), comment, created_at
```

**Derived rules:**
- **Coach is visible** in search and on the public profile when `approval_status = 'approved'` **and** the coach's latest subscription has `current_period_end > now()`. This covers `trialing` and `active`, and also `cancelled` until its period ends. In the SQLite build this is the `VISIBLE_SQL` condition in `src/lib/subscription.ts`. In Supabase it would be a `public_coaches` view.
- **Subscription (simulated):**
  - Start trial: `plan = trial`, `status = trialing`, `current_period_end = now + TRIAL_DAYS`. Each coach gets one trial.
  - Subscribe monthly or yearly: `status = active`, `current_period_end = now + 1 month` or `now + 1 year`.
  - Cancel: `status = cancelled`, and the coach stays visible until `current_period_end`.
  - Expired means `current_period_end < now()`. This is worked out when the data is read, so no scheduled job is needed.
  - A "Simulare – nu se percepe nicio plată" (Simulation – no payment is taken) notice is shown on every subscription screen.
- **Booking:** slots come from `availability` minus bookings that are already `requested` or `confirmed`. Slots in the past and slots that overlap are refused, and a database exclusion constraint also blocks overlaps. The coach confirms or declines. Either side can cancel; the coach's cancellation terms are shown before booking and before cancelling. The coach marks a booking `completed` once `ends_at` has passed.
- **Chat:** one thread per booking, open to the athlete and the coach of that booking. In V1 the page refreshes after sending, and Supabase Realtime can come later.
- **Review:** only the booking's athlete can write one, only when the booking is `completed`, and only once per booking. The `UNIQUE(booking_id)` constraint, the action and RLS all check this.

**Access rules** (planned as Supabase Row Level Security; in the SQLite build each page and Server Action checks them):
- Users read and edit their own profile.
- Anyone can read `public_coaches`, and coaches read and edit their own `coaches` row. A coach cannot change `approval_status`.
- `bookings` and `messages` can be read only by the two people in the booking.
- `reviews` can be read by anyone, and only the athlete writes one, with the conditions above.
- Admins can read everything and can update `coaches.approval_status`.

## 4. Pages (routes)

| Route | Who | What |
|---|---|---|
| `/` | everyone | Home: hero, sports, "Găsește un antrenor" (Find a coach), "Devino antrenor" (Become a coach) |
| `/login`, `/signup` | everyone | Email and password. Signup asks for role (athlete or coach) |
| `/antrenori` | everyone | **Search:** filters for sport, city or area, and price range. Coach cards show photo, sports, price and rating |
| `/antrenori/[id]` | everyone | **Coach profile:** bio, sports, area, price, cancellation terms, reviews. "Rezervă" (Book) leads to booking |
| `/antrenori/[id]/rezerva` | athlete | **Booking:** pick a date, then a free slot, then add a note and confirm. The request is sent |
| `/rezervari` | athlete, coach | My bookings, split into upcoming and past. Coaches confirm, decline or complete. Either side can cancel |
| `/rezervari/[id]` | the athlete and coach of the booking | Booking details, **chat** thread and the review form (athlete only, once completed) |
| `/cont/profil` | coach | Edit profile: bio, sports, area, price, session length, cancellation terms |
| `/cont/calendar` | coach | Weekly availability editor |
| `/cont/abonament` | coach | **Subscription:** current status and end date. Start trial, pick monthly or yearly, or cancel (simulated) |
| `/admin` | admin | Dashboard: summary counts |
| `/admin/antrenori` | admin | Coach list filtered by approval status. Approve, or reject with a reason |
| `/admin/abonamente` | admin | All subscriptions with status and end date |
| `/admin/rapoarte` | admin | **Reports:** coaches by status, active, trial and expired subscriptions, theoretical monthly revenue (MRR = monthly × 19 + yearly × 190/12), and bookings per status, sport and city |

**[DEFAULT]** "Reports" means admin statistics, not user reports about abuse.

A coach whose profile is not visible yet sees a checklist on `/cont/profil`:
1. Profile complete.
2. Approved by an admin.
3. Subscription or trial active.

## 5. Code layout

```
src/
  proxy.ts                     redirect logged-out users away from /cont, /rezervari, /admin
  app/
    (public)/ ...              home, search, coach profile
    (auth)/login, signup
    rezervari/ ...
    cont/ ...                  coach area
    admin/ ...
  lib/
    strings.ts                 all Romanian text
    sports.ts                  the 6 sports
    config.ts                  TRIAL_DAYS, PLAN_PRICES, CITIES
    supabase/                  clients (they already exist)
    auth.ts                    getUser(), requireRole()
    data/                      read queries (coaches, bookings, reviews, reports)
    actions/                   Server Actions (auth, coach, subscription, booking, chat, review, admin)
    slots.ts                   pure function: availability + bookings → free slots (unit-tested)
  components/                  shared UI
supabase/
  migrations/0001_init.sql     tables, view, constraints, RLS policies
  seed.sql                     made-up test data and accounts
```

## 6. Milestones

| # | Milestone | Done when |
|---|---|---|
| M0 | **Design** | Wireframes for search, profile, booking and subscription screens are agreed |
| M1 | **Accounts** | Migration 0001 is applied. Signup, login and logout work, and roles route to the right area. `proxy.ts` is in place |
| M2 | **Coach profile + approval** | A coach can edit their profile and availability. An admin approves or rejects. The checklist shows |
| M3 | **Simulated subscriptions** | Trial, monthly, yearly and cancel all work. The visibility rule is applied in the `public_coaches` view. The admin subscriptions page works |
| M4 | **Search + public profile** | Filters for sport, city and price, plus sorting by rating or price. Only visible coaches appear |
| M5 | **Booking** | Free slots are calculated. Request, confirm, decline, cancel and complete all work. My bookings shows them |
| M6 | **Chat** | A message thread works on each booking |
| M7 | **Reviews** | Only after completion, and once per booking. They appear on the profile with the average |
| M8 | **Admin reports** | Counts and theoretical MRR are shown |
| M9 | **Test + demo** | The walkthrough of each role (section 9) passes with seed accounts. The demo script runs |

## 7. Test data
- All people, photos, phone numbers and reviews are made up. No real documents are used.
- Use placeholder avatars or initials.

## 8. Seed accounts (`src/lib/db/seed.ts`)
The password for every test account is `Test1234!`.

| Email | Role | State |
|---|---|---|
| admin@demo.test | admin | |
| ana.atlet@demo.test | athlete | Has one completed booking that is not reviewed yet |
| mihai.atlet@demo.test | athlete | New |
| coach.tenis@demo.test | coach | Approved, trial active, has availability and reviews |
| coach.padel@demo.test | coach | Approved, monthly subscription active |
| coach.fotbal@demo.test | coach | Approved, yearly subscription active |
| coach.nou@demo.test | coach | Pending approval, no subscription (used in the demo) |
| coach.expirat@demo.test | coach | Approved, subscription expired, so not visible |

About 10 more made-up coaches cover the other sports and cities, so search has results to show.

## 9. Test walkthrough and demo script
1. **Coach:** log in as `coach.nou`, complete the profile, set availability and start the trial. The checklist shows "waiting for approval".
2. **Admin:** approve `coach.nou`. Check `/admin/abonamente` and `/admin/rapoarte`.
3. **Athlete:** log in as `mihai.atlet`, search for the coach's sport and city, find `coach.nou`, open the profile, read the cancellation terms and book a slot.
4. **Coach:** confirm the request and reply in the chat.
5. To get past the session time quickly, the coach uses the "Simulare: încheie ședința acum" (Simulation: end the session now) button on the booking page, which moves the session into the past. The seed also contains a session that is already over (for `ana.atlet`).
6. **Coach:** mark the booking completed.
7. **Athlete:** leave a 5-star review. It appears on the profile.
8. **Negative checks:**
   - A review on a booking that is not completed is refused.
   - `coach.expirat` and unapproved coaches do not appear in search.
   - A user who is not part of a booking cannot open its chat.

## 10. Still open
- Confirm or change the **[DEFAULT]** choices above: cities, UI language, what "reports" means, and the SQLite database.
- **Hosting:** to host the app online (for example on Vercel), move the data to a hosted database such as Supabase. A Supabase project would need `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, plus `SUPABASE_SERVICE_ROLE_KEY` for the seed script, which is used only on the server.
