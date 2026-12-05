# SPEC.md: Sports Coaching Marketplace (working name: TBD)

Version: 0.2 (draft) · Date: 2026-12-04 · Status: for review before any code is written

> **Historical draft.** This was the first plan, written before any code. The product that was actually built is described in [SPEC_GIM.md](SPEC_GIM.md).

**Changes in 0.2:**
- The sport list now matches `SPEC_COMPETITION.md`: 6 sports.
- Sessions are face to face only, and online coaching is removed.
- Trainers can add sports awards with proof.
- Section 9 now has an easy V1 build plan.

Labels used in this document:
- **[ASSUMPTION]**: a decision I made where you gave no answer. Confirm it or change it.
- **[DECIDED]**: something you confirmed when I asked.
- **[VERIFY]**: a legal or factual point that a Romanian lawyer or an official source should confirm before launch.

---

## 1. Product summary and goals

### Summary
A website where athletes in Romania find a coach for one of six sports. They fill in a short questionnaire or use search filters, see trainers who match, and send a booking request. Trainers create a profile, and an admin approves it before it becomes public. It works like BetterHelp, but for athletic coaching. The whole interface is in Romanian.

**Launch sports [DECIDED]:**
- The list is the same as in `SPEC_COMPETITION.md`: fotbal 1v1, tennis (tenis), padel, basketball 1v1 (baschet 1v1), table tennis (tenis de masă) and billiard (biliard).
- Athletics, chess, badminton and golf were in 0.1 and are removed.

**Athlete sections:** Beginners (Începători), Amateurs (Amatori), Semi-pros (Semi-profesioniști) and Youth (Juniori, under 18).

**Coaching format [DECIDED]:**
- Every session is **face to face (față în față)**, at a court, table, hall or club.
- There is no online coaching and no video.

**Location:**
- The platform covers all of Romania, in big cities and small towns.
- Locations are stored as county (județ) plus town (localitate).
- Each trainer says where they coach: a venue or area, and how many kilometres they will travel.

**Sports awards:**
- Trainers can list relevant sports awards on their profile, for example medals, titles or rankings.
- Each award needs a proof document, which an admin checks.
- Only checked awards are shown publicly, with a "Verificat" (Verified) badge.

### Goals for v1
1. An athlete can find a suitable, approved trainer in under 5 minutes.
2. A trainer can sign up and submit a complete profile for review in under 15 minutes.
3. Admins can see and approve every trainer before that trainer appears publicly.
4. Minors are protected: parental consent, checked trainers and limited contact (see section 8).
5. The data needed for future fees is collected from day one, even though v1 charges nothing.

### Revenue
**[DECIDED]** v1 is free for both sides. Payments are out of scope, so no commission or listing fee is collected yet.
- The data model already records accepted bookings and each trainer's plan status, so commission and listing fees can be switched on later, when payments are built.

### Out of scope for v1
Payments, online coaching, chat or messaging threads, video calls, reviews or ratings, mobile apps, multiple languages, team or group coaching marketplaces, trainer calendars with live slots, and promoted listings.

---

## 2. User roles

| Role | Can do |
|---|---|
| **Visitor** (not logged in) | Browse sport and section landing pages. See approved trainer profiles, with contact details hidden. Use search filters. Start the questionnaire, but must create an account to see the matches. |
| **Athlete (18+)** | Sign up and log in. Fill in or redo the questionnaire. Search and filter trainers. Send booking requests. See request status. Cancel own pending requests. Edit or delete own account. Download own data. |
| **Athlete (14–17), "Youth"** | Same as an adult athlete, except: the account stays inactive until a parent gives consent. Only trainers approved for minors are visible. The trainer receives the **parent's** contact details, never the teen's. The parent is copied on every request email. See section 8. |
| **Parent/guardian** | No full account in v1. Confirms consent through an email link. Gets copies of request notifications. Can withdraw consent through a link, which deactivates the teen's account. |
| **Trainer** | Sign up. Build a profile with sports, levels, sections, the area where they coach, prices, bio, photo, qualifications and sports awards (each with a proof document). Upload documents. Submit for approval. Once approved: receive booking requests, then accept or decline them. Pause the profile. Edit the profile, though some edits send it back for re-approval. Delete the account. |
| **Admin** | Review the trainer queue and approve, reject (with a reason) or ask for changes. Check documents. Verify or reject each sports award against its proof. Grant or revoke "approved for minors". Suspend users. View booking requests (read-only). Handle reports. See basic stats. Every admin action is logged. |

---

## 3. Main user journeys

### J1: Trainer signs up and gets approved
1. The trainer clicks "Devino antrenor" (Become a trainer) and signs up with email and password, then verifies the email.
2. The trainer fills in the profile across a few steps:
   - Basics: name, photo, phone, county and town, short bio.
   - Sports: one or more. For each sport: the levels and sections they coach, years of experience, price per session in RON, and session length.
   - Where they coach (all sessions are face to face): the venue or area, and how far they will travel in km.
   - General availability: the days of the week and times of day they usually work.
   - Qualifications: free text, plus optional uploads such as a coaching licence or federation card.
   - Sports awards (optional), with one entry per award:
     - sport,
     - title or result, for example "Locul 1" or "Medalie de argint",
     - competition name,
     - level: local, national or international,
     - year,
     - a **required** proof file, such as a diploma, a federation certificate, an official results page saved as PDF or a photo of the medal with its certificate.

     A trainer can add up to 10 awards. **[ASSUMPTION]**
   - To coach Youth: upload a criminal record certificate (cazier judiciar) and a behavioural integrity certificate (certificat de integritate comportamentală). See section 8.
3. The trainer accepts the Terms and the Privacy Policy, then clicks "Trimite spre aprobare" (Submit for approval). Status becomes **Pending**.
4. The admin reviews the profile and chooses one of three outcomes:
   - **Approve:** status becomes Approved, the profile goes live, and the trainer gets an email.
   - **Request changes:** the trainer gets an email with notes, edits the profile and resubmits.
   - **Reject:** the trainer gets an email with the reason.
5. Approval for Youth is a separate flag that the admin grants only after checking the certificates.
6. The admin checks each award against its proof and marks it **Verified** or **Rejected**, with a reason.
   - Awards are checked separately from the profile. A trainer can be approved while some awards are still pending.
   - Only verified awards appear on the public profile.
   - Adding or editing an award sends only that award back to Pending. The rest of the profile stays live.
7. If an approved trainer later edits their name, photo, sports, qualifications or documents, the profile goes back to Pending.
   - **[ASSUMPTION]** The old version stays live during re-review. Price and availability edits do not need re-review.

### J2: Adult athlete finds a trainer with the questionnaire
1. On the home page, the athlete clicks "Găsește-ți antrenorul" (Find your trainer).
2. The questionnaire has about 7 short steps: sport, level/section, goal (for example fitness, competition or learning the basics), location (county and town), budget range per session, preferred days and times, and anything else (optional free text).
3. The athlete creates an account, or logs in, to see the results. The answers are saved.
4. The results page shows a ranked list of matching trainers (see the matching rules below).
5. The athlete opens a trainer profile and clicks "Trimite cerere" (Send request).
6. The request form has 1 to 3 proposed day/time options, an optional preferred venue, and a short message. The athlete then submits it.
7. The trainer gets an email, opens the dashboard and chooses one of two outcomes:
   - **Accept:** both sides get an email with each other's contact details (name, phone, email), and they arrange the session off-platform.
   - **Decline:** the athlete gets an email with an optional reason and a link back to their matches.
8. A pending request expires after 7 days without a reply. **[ASSUMPTION]**

### J3: Athlete uses search filters instead
1. On the "Antrenori" (Trainers) page, the athlete filters by sport, section/level, county/town, price range, days of availability, and "doar cu premii verificate" (only with verified awards).
2. Then the same flow as J2 from step 5 onward. An account is needed only when sending a request.

### J4: Youth athlete (14–17) signs up
1. The teen signs up, enters a date of birth, and the system detects they are under 18.
2. The teen enters the parent's name and email. **[ASSUMPTION]** Users under 14 are blocked from signing up in v1, with a message telling the parent to contact the platform.
3. The parent receives a consent email. It explains what data is collected, what trainers will see and the safety rules, and contains a link.
4. On the consent page, the parent:
   - confirms they are the parent or legal guardian,
   - gives their phone number,
   - ticks consent,
   - submits.

   The system saves the time, IP address and policy version, and the teen's account becomes active.
5. The teen uses the questionnaire or search. Results show only trainers who are **approved for minors** and who coach the Youth section.
6. When the teen sends a request, the parent receives a copy.
7. When the trainer accepts, the trainer receives the **parent's** name, phone and email, never the teen's. The parent and the teen receive the trainer's details.
8. If no consent is given within 7 days, the account and its data are deleted automatically. **[ASSUMPTION]**

### J5: Admin daily work
1. The admin logs in and opens the dashboard, which shows counts of pending trainers, pending sports awards, youth certificates waiting for review, and open reports.
2. The admin opens a pending trainer, views the profile and documents, and approves, requests changes, rejects, or grants Youth approval.
3. The admin opens the award queue, compares each award with its proof, and marks it Verified or Rejected (with a reason).
4. The admin opens Reports: views a report, then suspends the user or dismisses the report, with a note.

### Matching rules (questionnaire), kept deliberately simple
- **Hard filters:**
  - the trainer must be approved and active,
  - the trainer coaches the chosen sport and level/section,
  - the trainer's area covers the athlete's town or county (all sessions are face to face),
  - for Youth, the trainer is approved for minors.
- **Ranking:** a points score.
  - Each condition below adds points:
    - same town,
    - price inside the athlete's budget,
    - overlapping availability,
    - at least one verified award in the chosen sport (small bonus).
  - Ties are broken by which profile was approved most recently.
  - The rules are written in plain code, with no machine learning.
- **No results:** if nothing matches, widen the search to the neighbouring counties and tell the athlete that the search was widened.

---

## 4. Pages

### Public pages
| Page | Contents |
|---|---|
| Home `/` | Short value proposition, a "Find your trainer" button, a "Become a trainer" button, the 6 sport tiles, the 4 section tiles, and how it works in 3 steps. |
| Sport page `/sporturi/[sport]` | Short intro, sections for that sport, and a preview of approved trainers with a link to the filtered search. |
| Section page `/[sectiune]` | Beginners, Amateurs, Semi-pros and Youth landing pages. The Youth page explains the safety rules. |
| Trainer search `/antrenori` | Filters on the left (or at the top on mobile), result cards (photo, name, sports, town, price from, and a trophy icon with the number of verified awards), and pagination. |
| Trainer profile `/antrenori/[slug]` | Photo, name, bio, sports with levels and prices, where they coach, general availability, qualifications as text, a **"Premii sportive"** (Sports awards) section, a "Verified for youth" badge where it applies, and a "Send request" button. The awards section lists only verified awards, each showing title, competition, level, year and a "Verificat" badge. The proof files are **never** public. No phone or email is shown. |
| Questionnaire `/chestionar` | One question per screen with a progress bar. |
| Sign up / Log in / Reset password | Email and password. Signup has a role choice (athlete or trainer). |
| Parent consent `/consimtamant/[token]` | Explanation, parent details, consent tick box, submit. Also a withdrawal page. |
| Legal | Terms (Termeni și condiții), Privacy Policy (Politica de confidențialitate), Cookie Policy, Child Safety Policy, Contact/Report. |

### Athlete area
| Page | Contents |
|---|---|
| My matches `/cont/potriviri` | Ranked results from the latest questionnaire, plus "Redo questionnaire". |
| My requests `/cont/cereri` | A list with status (pending, accepted, declined, expired, cancelled). Accepted requests show the trainer's contact details. |
| Account settings | Edit details, download my data (JSON), delete account. |

### Trainer area
| Page | Contents |
|---|---|
| Profile editor `/antrenor/profil` | The multi-step form, status banner (draft, pending, changes requested, approved, rejected), and a submit button. |
| Documents | Upload or replace qualification and youth certificates, with each document's status. |
| Awards `/antrenor/premii` | Add, edit or delete sports awards, upload a proof for each, and see each award's status (pending, verified, rejected with the reason). |
| Requests `/antrenor/cereri` | Incoming requests with the proposed times and message, plus Accept and Decline. Accepted requests show the athlete's contact details (or the parent's, for youth). |
| Settings | Pause the profile, delete the account, download my data. |

### Admin area (`/admin`, admins only)
| Page | Contents |
|---|---|
| Dashboard | Counts: pending trainers, pending awards, youth checks, open reports, requests this week. |
| Trainer queue | A list sorted by submission date, and a detail view with documents and Approve, Request changes, Reject and Grant/Revoke youth. |
| Award queue | Pending awards, each shown next to its proof file, with Verify and Reject (reason required). |
| Users | Search, view, suspend or unsuspend. |
| Requests | Read-only list, for support and for future commission data. |
| Reports | A list, with dismiss or suspend plus a note. |
| Audit log | Who did what, and when. |

---

## 5. Data model

Every table has `id` (UUID), `created_at` and `updated_at`.

| Entity | Main fields | Relationships |
|---|---|---|
| **User** | email, password (handled by the auth provider), role (`athlete`, `trainer`, `admin`), status (`active`, `pending_consent`, `suspended`, `deleted`), email_verified_at, last_login_at | 1–1 AthleteProfile **or** TrainerProfile |
| **AthleteProfile** | user_id, first_name, last_name, date_of_birth, phone (optional for adults, **not collected** for minors), county_id, locality_id, is_minor (derived) | belongs to User. Has many QuestionnaireResponse and BookingRequest. Has 0–1 ParentalConsent |
| **ParentalConsent** | athlete_profile_id, parent_name, parent_email, parent_phone, token_hash, token_expires_at, status (`pending`, `granted`, `withdrawn`, `expired`), granted_at, withdrawn_at, ip_address, policy_version | belongs to AthleteProfile |
| **TrainerProfile** | user_id, slug, display_name, photo_path, bio, phone, county_id, locality_id, travel_radius_km, venue_description, availability (JSON: days and time blocks), qualifications_text, status (`draft`, `pending`, `changes_requested`, `approved`, `rejected`, `paused`), admin_notes, approved_at, youth_approved (bool), youth_approved_at, plan (`free` for now; reserved for future listing fees) | belongs to User. Has many TrainerSport, TrainerDocument, TrainerAward and BookingRequest |
| **Sport** | name_ro, slug, sort_order | seeded with the 6 sports: fotbal 1v1, tenis, padel, baschet 1v1, tenis de masă, biliard (same as `SPEC_COMPETITION.md`) |
| **TrainerSport** | trainer_profile_id, sport_id, levels (array: `beginner`, `amateur`, `semi_pro`), coaches_youth (bool), years_experience, price_ron, session_minutes | joins TrainerProfile and Sport |
| **County** / **Locality** | name, siruta_code; Locality has county_id | seeded from the official SIRUTA list |
| **TrainerDocument** | trainer_profile_id, type (`qualification`, `criminal_record`, `integrity_certificate`, `award_proof`, `other`), file_path (private storage), issue_date, status (`pending`, `accepted`, `rejected`), reviewed_by, reviewed_at, delete_after | belongs to TrainerProfile |
| **TrainerAward** | trainer_profile_id, sport_id, title, competition_name, level (`local`, `national`, `international`), year, proof_document_id, status (`pending`, `verified`, `rejected`), rejection_reason, reviewed_by, reviewed_at | belongs to TrainerProfile. Points to one TrainerDocument of type `award_proof` |
| **QuestionnaireResponse** | athlete_profile_id, sport_id, level, goal, county_id, locality_id, budget_min, budget_max, preferred_availability (JSON), notes | belongs to AthleteProfile |
| **BookingRequest** | athlete_profile_id, trainer_profile_id, sport_id, proposed_times (JSON, 1–3 options), preferred_venue (optional), message, status (`pending`, `accepted`, `declined`, `cancelled`, `expired`), decline_reason, responded_at, expires_at, price_ron_at_request (kept for future commission) | belongs to AthleteProfile and TrainerProfile |
| **Report** | reporter_user_id, reported_user_id, booking_request_id (optional), reason, details, status (`open`, `dismissed`, `actioned`), admin_note | |
| **AuditLog** | actor_user_id, action, target_type, target_id, details (JSON) | |
| **ConsentRecord** | user_id, type (`terms`, `privacy`, `marketing`, `cookies`), version, accepted_at | proof of consent for GDPR |

**Key rules**
- A user is either an athlete or a trainer, not both. **[ASSUMPTION]**
- Only trainers with `status = approved` appear in search.
- Only trainers with `youth_approved = true` can receive requests from minors.
- Contact fields are shown to the other side only after a request is accepted.
- Only awards with `status = verified` are public. Award proof files are never public.

---

## 6. Recommended tech stack

Chosen for someone with some coding experience and a small budget: as few moving parts as possible, managed services, EU hosting.

| Layer | Choice | Why |
|---|---|---|
| Framework | **Next.js** (TypeScript, App Router) | One project for pages, forms and server logic. Good SEO for the sport and town pages. Huge amount of tutorials. |
| Styling | **Tailwind CSS** | Fast to build simple, consistent, mobile-friendly pages without writing much CSS. |
| Database, auth, file storage | **Supabase**, EU region (Frankfurt) | Postgres, email/password login, email verification and private file storage in one service. Row-level security protects data at the database level. The free tier is enough to start, and data stays in the EU for GDPR. |
| Hosting | **Vercel** | Deploys straight from GitHub with zero server management. The Hobby plan is non-commercial, so expect the Pro plan (~$20/month) at launch. **[VERIFY]** current terms and price. |
| Transactional email | **Brevo** or **Resend** | Sends verification, consent and request emails. Both have free tiers. Brevo is EU-based. |
| Forms and validation | **React Hook Form + Zod** | One set of validation rules shared by the browser and the server. |
| Bot protection | **Cloudflare Turnstile** | Free and privacy-friendly CAPTCHA on signup and request forms. |
| Code and backups | **GitHub** + Supabase daily backups | Version history. Backups are included on paid Supabase plans. **[VERIFY]** whether the free tier is enough. |

**Estimated running cost at launch:** about €0–50/month. **[ASSUMPTION]**

**Translations:** all user-facing text is Romanian, kept in one file of strings. No translation library is needed in v1.

---

## 7. Security and privacy (including GDPR)

### Security
1. **Authentication:** email verification is required. Passwords must be at least 10 characters. Login and reset forms are rate-limited. Sessions are secure, httpOnly cookies, handled by Supabase.
2. **Authorisation:** every database table has row-level security policies.
   - Users read and edit only their own data.
   - Trainers see a request only when it is addressed to them.
   - Admin routes are checked on the server, not only hidden in the interface.
3. **Contact details:** phone and email are never in public pages or API responses until a request is accepted.
4. **Files:** documents are stored in a **private** bucket and opened only through short-lived signed links, for admins and the owner. Uploads are limited to PDF, JPG and PNG, 5 MB maximum, checked on upload. Profile photos go in a separate public bucket. Award proofs go in the private bucket too. The public profile shows only the award's text and the "Verificat" badge.
5. **Input:** all input is validated on the server with Zod. Text is escaped on output. Forms are protected against CSRF, which Next.js server actions do by default.
6. **Secrets:** stored in environment variables, never in Git. The service key is used only on the server.
7. **Transport:** HTTPS everywhere, with standard security headers.
8. **Audit:** every admin action and every consent event is logged.
9. **Spam:** a CAPTCHA protects signup and requests. **[ASSUMPTION]** An athlete can have at most 5 open requests at a time.

### GDPR (Romania/EU)
1. **Lawful basis:**
   - Running the service is a contract: profiles, requests and contact sharing.
   - Safety checks on trainers for youth are a legal obligation or legitimate interest. **[VERIFY]**
   - Parental consent covers minors.
   - Consent covers marketing emails, which are off by default.
2. **Data minimisation:** collect only the fields in section 5. Minors' phone numbers are not collected.
3. **Special care for criminal-record data (GDPR Art. 10):**
   - Only admins can access it.
   - Record only whether the check passed and the issue date.
   - Delete the uploaded file 30 days after review. **[ASSUMPTION; VERIFY]**
   - Trainers must renew the certificates every 12 months. **[ASSUMPTION]**
4. **User rights:**
   - Download my data (JSON) and delete my account are self-service.
   - Other requests (correction, objection) go by email to a named contact and are answered within 30 days.
5. **Retention:**
   - Deleted accounts are anonymised within 30 days.
   - Booking requests are kept for 3 years for dispute and fee history, with personal fields anonymised after account deletion. **[ASSUMPTION; VERIFY]**
   - Unconfirmed minor accounts are deleted after 7 days.
   - Award proofs are kept while the award is on the profile. They are deleted 30 days after the award or the account is deleted, or 30 days after an award is rejected. **[ASSUMPTION]**
6. **Processors:** sign data processing agreements with Supabase, Vercel and the email provider, and list them in the Privacy Policy. Prefer EU regions.
7. **Cookies:** essential cookies only in v1, meaning the login session, so no consent banner is needed for analytics. If analytics are added, use a cookieless tool such as Plausible, or add a banner.
8. **Documents:**
   - Privacy Policy, Terms and a Child Safety Policy, all in Romanian and versioned.
   - A record of processing activities, kept internally.
   - A short data protection impact assessment (DPIA), because the platform processes minors' data and criminal-record data. **[VERIFY]** whether a DPIA is required.
9. **Breaches:** a written plan to notify ANSPDCP, the Romanian data protection authority, within 72 hours.

---

## 8. Rules for minors

**[DECIDED]** Teens aged 14–17 can have their own account, with parental consent.

| Rule | Detail |
|---|---|
| Minimum age | 14. Under 14: signup is blocked in v1. **[ASSUMPTION]** |
| Age check | Date of birth at signup. The platform relies on self-declaration plus parental confirmation, with no ID upload. **[ASSUMPTION]** |
| Parental consent | Required for **all** under-18s before the account becomes active, by email link. The consent record keeps time, IP and policy version. Under GDPR Art. 8, Romania's age for a child's own consent online is 16. **[VERIFY]** The platform asks for parental consent up to 18 anyway, because minors are meeting adults in person. |
| Withdrawing consent | A link in every parent email. Withdrawal deactivates the account straight away and stops pending requests. |
| Trainer background checks | To coach Youth, the trainer must upload a **cazier judiciar** (criminal record certificate) and a **certificat de integritate comportamentală** (integrity certificate under Law 118/2019, for people working with children). **[VERIFY]** that this certificate applies to independent coaches and how to check it is genuine. Each certificate must be issued within the last 3 months. An admin checks them manually and sets `youth_approved`. Renewal is every 12 months. If a certificate expires, `youth_approved` turns off automatically. |
| Visibility | Minors see only youth-approved trainers. Minors' profiles are never public. Trainers see only the teen's first name, age, sport, level and message. |
| Safe contact | There is no chat on the platform. On acceptance, the trainer gets the **parent's** contact details only. The parent is copied on every request and acceptance email. The teen's email and phone are never shared. |
| Safety guidance | Shown to parents and teens on the Youth page and in emails: first session in a public or club venue, a parent present or informed, no private messaging with the trainer outside what the parent knows about. Trainers must accept the Child Safety Policy. |
| Reporting | A "Raportează" (Report) link on every profile and in every email. Reports about minors are flagged high priority and the admin reviews them within 24 hours. **[ASSUMPTION]** |

---

## 9. Build order (milestones)

Each milestone ends with something you can click through and test.

### V1: easy first version (build this first)

V1 is the smallest product that shows the full idea working: a trainer with verified awards is found and booked face to face. Each milestone is about a day of work or less for one person.

**Deliberately simple in V1 [ASSUMPTION]:**
- **Adults only (18+).** Signup asks for date of birth and blocks under-18s with a "în curând" (coming soon) message. The Youth section, parental consent and certificates come in M8.
- **No emails beyond Supabase's built-in verification and password reset.** Request status changes are shown in the dashboards.
- **Search filters only.** The questionnaire comes in M6.
- **Town is free text** next to a county dropdown with the 41 counties plus Bucharest. The full SIRUTA list comes later.
- **One-page trainer form** instead of the multi-step one.
- **Admins are set by hand** in the database.

| # | Milestone | Done when you can… |
|---|---|---|
| V1-0 | **Setup:** Next.js + Tailwind + Supabase (EU) + Vercel + GitHub, Romanian header and footer, home page with the 6 sport tiles | …open the live URL and see the Romanian home page. |
| V1-1 | **Tables and login:** User, AthleteProfile, TrainerProfile, Sport (6 rows), TrainerSport, TrainerDocument, TrainerAward, BookingRequest, the county list. Basic row-level security. Sign up with a role choice, log in, log out. | …create an athlete and a trainer account and log in with each. |
| V1-2 | **Trainer profile:** one form with photo, name, bio, county and town, travel km, sports with levels and prices, availability, and Submit. Status shows Draft or Pending. | …fill in a profile and see "În așteptare" (Pending). |
| V1-3 | **Sports awards with proof:** add, edit or delete an award and upload its proof (PDF/JPG/PNG, 5 MB, private bucket). Each award shows Pending. | …add 2 awards with proofs and see both as Pending. |
| V1-4 | **Admin:** `/admin` with the list of pending trainers and Approve/Reject, plus the award queue with the proof open beside each award and Verify/Reject with a reason. Admin pages check the role on the server. | …approve the trainer, verify one award, reject the other, and see the result on the trainer's side. |
| V1-5 | **Public search and profile:** `/antrenori` with filters for sport, level, county, max price and "only with verified awards", and `/antrenori/[slug]` with the "Premii sportive" section. Pending trainers, rejected awards, proofs and contact details never appear. | …find the trainer by filters and see only the verified award. |
| V1-6 | **Booking request:** the athlete proposes 1–3 times, a preferred venue and a message. The trainer accepts or declines in `/antrenor/cereri`. On accept, both dashboards show the other side's phone and email. | …complete a full request between two test accounts. |
| V1-7 | **Demo polish:** a seed script with about 10 demo trainers across the 6 sports, a few with verified awards. Mobile check, Romanian text review, empty and error states. | …demo the whole flow on a phone in under 3 minutes. |

### After V1 (full version)

Most of M0–M5 and M7 is already covered by V1. These milestones finish what V1 left simple.

| # | Milestone | Done when you can… |
|---|---|---|
| M0 | **Project setup:** Next.js, Tailwind, Supabase (EU), Vercel, GitHub, empty Romanian layout with header and footer | …open the live URL and see a Romanian home page. |
| M1 | **Database and seed data:** tables from section 5, row-level security policies, seeds for the 6 sports and SIRUTA counties and towns | …see the tables and seed data in Supabase, and tests prove that one user can't read another user's rows. |
| M2 | **Auth:** sign up with role choice, email verification, log in, log out, password reset, admin role set by hand | …create athlete and trainer accounts and log in. Admin pages refuse non-admins. |
| M3 | **Trainer profile editor:** multi-step form, photo upload, sports, prices and availability, submit for approval | …fill in a full profile and see the status "Pending". |
| M4 | **Admin approval:** trainer queue, detail view, approve, request changes and reject, plus emails and the audit log | …approve a trainer as admin, and the trainer gets the email. |
| M5 | **Public trainer pages and search:** trainer search with filters, profile page, sport and section pages | …find the approved trainer by filters, and don't see pending ones or any contact details. |
| M6 | **Questionnaire and matching:** questionnaire flow, saved answers, ranked results, widen-if-empty | …answer the questionnaire and get a sensible ranked list. Unit tests cover the matching rules. |
| M7 | **Booking requests:** request form, trainer accept and decline, contact reveal, emails, 7-day expiry, request limit | …complete a full request flow between two test accounts. |
| M8 | **Minors:** age detection, parent consent flow, withdrawal, youth certificates, youth approval and its effect on visibility, contact routed to the parent | …run J4 from start to finish. A teen can't see unapproved trainers, and the trainer sees only parent contact details. |
| M9 | **Privacy and account tools:** data export, account deletion and anonymisation, document auto-deletion, legal pages, consent records, reports | …export and delete an account and see the data anonymised, and file and handle a report. |
| M10 | **Launch hardening:** CAPTCHA, rate limits, security headers, error pages, backups, basic monitoring, Romanian text review, mobile check | …pass a launch checklist and invite the first 5–10 real trainers. |

---

## 10. Open questions and assumptions

### Open questions (need your answer)
1. **Brand name and domain:** is there a name yet? Is a `.ro` domain wanted?
2. **Who is admin at launch:** only you? Is one admin enough for the expected number of trainers?
3. **Trainer qualifications:** should a coaching licence be **required** for some sports, or is it optional, with the admin's judgement deciding?
4. **Under 14:** blocked in v1 (current assumption), or should a parent be able to create an account for a younger child?
5. **Semi-pro vs amateur:** how should an athlete decide which section they belong to? One-line definitions, or examples per sport, for example a tennis ranking or the competition ELO rating from `SPEC_COMPETITION.md`?
6. **Venue:** for face-to-face sessions, does the trainer always provide the court, table or club, or is that agreed between the two sides?
7. **Future fees:** the expected commission percentage and the listing-fee amount affect how prices are shown later. Do you have rough numbers?
8. **Legal review:** will a Romanian lawyer review the Terms, Privacy Policy, Child Safety Policy and the **[VERIFY]** points before launch?
9. **Which awards count:** any level (local, national, international), or national and above only? Should the profile show only awards from the last N years?
10. **Checking proofs:** is the admin's visual check enough, or should national titles be cross-checked with the sport's federation website when possible?

### Assumptions made (summary)
- One account has one role: athlete or trainer.
- At most 10 awards per trainer. Editing an award re-checks only that award, and award proofs are deleted 30 days after the award is removed or rejected.
- V1 is adults only, uses search filters without the questionnaire, and stores the town as free text.
- Users under 14 can't sign up in v1.
- Requests expire after 7 days. An athlete can have at most 5 open requests.
- Profile changes to identity, sports or credentials go back to Pending. Price and availability changes do not.
- Uploaded criminal-record files are deleted 30 days after review. Youth checks renew every 12 months.
- Booking request history is kept for 3 years, anonymised after account deletion.
- Running cost is about €0–50/month at launch.
- Only essential cookies, so no analytics in v1.
- Admin accounts are created by hand in the database.

### Your confirmed decisions
- Some coding experience, small budget.
- Teens 14–17 can have their own account, with parental consent.
- A booking means a request with proposed times; the trainer accepts or declines, and contact details are shared on acceptance.
- Free in v1; fees come later, together with payments.
- The 6 sports are the same as in `SPEC_COMPETITION.md`: fotbal 1v1, tenis, padel, baschet 1v1, tenis de masă, biliard.
- All sessions are face to face. There is no online coaching.
- Trainers can add sports awards with a proof, and an admin verifies them.