# SPEC_COMPETITION.md: Player-vs-Player Competition with ELO Ratings

Version: 0.2 (draft) · Date: 2026-12-04 · Status: for review before any code is written

> **Historical draft.** This was the first plan, written before any code. The product that was actually built is described in [SPEC_GIM.md](SPEC_GIM.md).

Companion to: `SPEC.md` (trainer marketplace). This document only adds to SPEC.md.

**Changes in 0.2:**
- SPEC.md 0.2 now uses the same 6 sports as this document, so conflict C1 is resolved.
- All trainer sessions are face to face, so trainer suggestions no longer fall back to online trainers.
- Section 10 now has an easy V1 build plan.

Labels used in this document:
- **[DEFAULT]**: a recommended default I chose. Confirm it or change it.
- **[DECIDED]**: something you confirmed when I asked.
- **[VERIFY]**: a legal or factual point that a Romanian lawyer or an official source should confirm.
- **[CONFLICT]**: something that disagrees with SPEC.md. Each one is listed in section 0. Only the approved ones (C1) have been applied in SPEC.md.

---

## 0. Relationship to SPEC.md and conflicts

### What competition shares with the marketplace
- **Accounts:** the same User and AthleteProfile records.
- **Sports:** the same Sport table.
- **Locations:** the same County and Locality tables.
- **Minors and parental consent:** the ParentalConsent flow from SPEC.md.
- **Reporting:** the Report entity.
- **Admin tools:** the admin area and AuditLog.
- **Infrastructure:** the same tech stack.
- **Language:** the interface is Romanian only.

The competition section is **completely free**. It has no fees now, and nothing in it is reserved for future fees.

### Conflicts and proposed SPEC.md changes (waiting for your approval)

| # | Topic | SPEC.md says | Competition needs | Proposed change |
|---|---|---|---|---|
| C1 | **Sport list** | 0.1 had 9 marketplace sports and no fotbal | The 6 competition sports | **[DECIDED, applied in SPEC.md 0.2]** Both documents use the same 6 sports: fotbal 1v1, tennis, padel, basketball 1v1, table tennis and billiard. Athletics, chess, badminton and golf were removed from the marketplace. |
| C2 | **Basketball** | "basketball 1v1" | "basketball" | **[DEFAULT]** Treat them as the same sport record (basketball 1v1). No change, unless you meant 3v3 or 5v5. |
| C3 | **One role per account** | A user is an athlete **or** a trainer, not both | A player who reaches the rating threshold applies to become a trainer *from the same account* | Allow one account to have both an AthleteProfile and a TrainerProfile. `User.role` becomes flags: `is_athlete`, `is_trainer`, `is_admin`. |
| C4 | **Minors** | All users aged 14–17 need parental consent. Under-14s are blocked. | The brief said "consent in special cases" | **[DECIDED]** Keep the SPEC.md rule. Two additions here: the consent text must also cover competition, which means a new policy version, and the parent confirms each in-person match (see section 7). |
| C5 | **Contact details** | Shared when a booking is accepted | **[DECIDED]** Never shared between opponents | No change to SPEC.md. This is an intentional difference between bookings and matches. |
| C6 | **Reviews out of scope** | No reviews | Some sites rate sportsmanship | **[DEFAULT]** No sportsmanship or player ratings, to stay consistent with SPEC.md. |
| C7 | **Privacy Policy and Terms** | Cover the marketplace only | Competition adds match history, public profiles and anti-cheat signals such as IP addresses | Update the Privacy Policy, Terms and the record of processing activities when competition launches. |
| C8 | **Trainer sign-up** | Anyone can sign up as a trainer | "After reaching a certain ELO, a user can apply" | **[DEFAULT]** The rating route is an *extra* route for players. The normal SPEC.md trainer sign-up stays open to coaches who never compete. See open question Q1. |

---

## 1. User journeys

### J1: Join competition for a sport
1. A logged-in athlete opens "Competiție" (Competition), picks a sport and clicks "Intră în clasament" (Join the rankings).
2. The athlete chooses:
   - a display name (default: first name and last initial, e.g. "Andrei P."),
   - home county and town (from the profile),
   - general availability,
   - whether they are open to challenges ("Disponibil pentru meciuri").
3. The athlete accepts the Competition Rules, which include the risk notice (see section 7).
4. The system creates a rating of **1200** for that sport. The player is **provisional** (section 2).
5. Minors (14–17): available only after parental consent. They join the **youth pool** automatically.

### J2: Find an opponent and send a challenge
1. On "Găsește adversar" (Find an opponent), the player filters by:
   - sport,
   - county and town,
   - rating range (default: within ±200),
   - availability.
2. The list shows only players who meet all of these conditions:
   - they are in the same age pool (adult or youth),
   - they are open to challenges,
   - they are not blocked in either direction,
   - they are not suspended.
3. The player opens an opponent's profile and clicks "Provoacă" (Challenge).
4. The challenge form contains:
   - sport,
   - 1–3 proposed date/time slots,
   - venue: name and town, free text, with a required tick box "Locul este public" (The place is public),
   - optional short note (max 300 characters, and no links or phone numbers, which are filtered out),
   - rated or friendly ("amical").
5. The player submits. Limits apply:
   - **[DEFAULT]** at most 5 open challenges sent at a time,
   - at most 10 challenges per day.

### J3: Accept and schedule
1. The opponent receives an email and an in-app notice, then chooses one of three options:
   - **Accept** and pick one of the proposed slots.
   - **Suggest other times:** up to 3 new slots. The match goes back to the challenger, with a maximum of 3 rounds.
   - **Decline:** a reason is optional, and the challenger is not told which reason.
2. When both sides agree on a slot, the match is **Scheduled**.
   - Both players see the time and venue.
   - No phone numbers or emails are shared. **[DECIDED]**
3. Youth matches: both parents receive the match details. Each parent must click "Confirm" before the match becomes Scheduled (section 7).
4. Either player can cancel:
   - **24 hours or more before** the match: no penalty.
   - **Less than 24 hours before:** a late-cancellation strike (section 2).
5. Pending challenges expire after **[DEFAULT]** 7 days, or when all proposed slots have passed.

### J4: Play and report the result
1. The match is played off-platform.
2. From the scheduled start time, both players see "Raportează rezultatul" (Report result).
3. Each player reports one of these:
   - **I won / I lost / Draw** (draw only for sports that allow it), with an optional score in the sport's format (section 2),
   - **The opponent did not show up**,
   - **The match did not take place by agreement**, which voids it with no penalty,
   - **The opponent retired or forfeited**.
4. Verification follows section 3.

### J5: See the rating change
1. When the result is confirmed, both players get a notice such as: "Tenis: 1212 → 1228 (+16)".
2. The match page shows:
   - each player's rating before and after,
   - the expected score,
   - the K-factor that was used.

   A one-line explanation is linked: "Cum funcționează ratingul ELO" (How the ELO rating works).
3. The player profile and the leaderboard update.
4. **If the player lost**, a trainer suggestion may be shown (section 5).

---

## 2. ELO rules

### Basics
- Each player has **a separate rating per sport**, and each sport's rating is independent.
- The standard ELO formula is used:
  - Expected score: `E_A = 1 / (1 + 10^((R_B − R_A) / 400))`
  - New rating: `R_A' = R_A + K × (S_A − E_A)`, where S = 1 for a win, 0.5 for a draw, and 0 for a loss.
- Ratings are rounded to whole numbers. **[DEFAULT]** The minimum rating is 100.
- The **score margin does not affect the rating**: a 6–0 6–0 win counts the same as a 7–6 7–6 win. **[DEFAULT]** This keeps the system simple and discourages running up the score.
- Only **confirmed, rated** matches change ratings. Friendly matches are recorded but not rated.

### Parameters

| Rule | Value | Label |
|---|---|---|
| Starting rating | 1200 in every sport | [DEFAULT] |
| Provisional period | First 10 rated matches in that sport | [DEFAULT] |
| K-factor, provisional player | 40 | [DEFAULT] |
| K-factor, established player | 20 | [DEFAULT] |
| K-factor, established player whose opponent is provisional | 10 (halved), which limits the damage from new or fake accounts | [DEFAULT] |
| Leaderboard eligibility | Established (not provisional) and active within 180 days | [DEFAULT] |

Example: two established players at 1200. The winner gets +10 and the loser gets −10. If both are provisional, it is +20 and −20.

### Draws and score formats per sport

| Sport | Draw allowed? | Score recorded (optional) | Label |
|---|---|---|---|
| Fotbal 1v1 | Yes | Goals, e.g. 3–2 | [DEFAULT] |
| Tennis | No | Sets, e.g. 6–4 3–6 10–8 | [DEFAULT] |
| Padel | No | Sets | [DEFAULT] |
| Basketball 1v1 | No | Points, e.g. 21–17 | [DEFAULT] |
| Table tennis | No | Games, e.g. 3–1 | [DEFAULT] |
| Billiard | No | Frames, e.g. 5–3 | [DEFAULT] |

Players agree on the format before the match, such as best of 3 sets, first to 21 or race to 5 frames. In v1 the platform does not enforce match length. See open question Q5.

### No-shows, forfeits, cancellations

| Situation | Rating effect | Other effect |
|---|---|---|
| **No-show** (confirmed or upheld in a dispute) | The absent player takes a normal loss. **The present player gains nothing.** This stops people farming wins from fake no-shows. | A no-show strike for the absent player |
| **Retirement or forfeit during the match** (injury included) | A normal loss for the player who retired and a normal win for the opponent | None |
| **Cancelled 24 hours or more before** | None | None |
| **Cancelled less than 24 hours before** | None | A late-cancellation strike |
| **Not played, by agreement** (both players report it) | None (the match is voided) | None |
| **Nobody reports within 7 days** | None (the match is voided) | None |

**Strikes:** **[DEFAULT]** 3 strikes within 90 days block the player from sending or accepting challenges for 30 days. Strikes expire after 90 days.

### Inactivity
- **[DEFAULT]** Ratings never lose points over time.
- After **180 days** without a rated match in a sport:
  - the player is hidden from that sport's leaderboard,
  - the player's next 3 matches use K = 40, to recalibrate quickly.
- The rating comes back on the leaderboard after 1 new rated match.

### Moving from youth to adult
On the player's 18th birthday:
- the rating carries over to the adult pool, and the next 5 matches use K = 40 **[DEFAULT]**,
- pending youth challenges are cancelled automatically, with no penalty.

### Teams
Not relevant at launch: every match is 1v1. **[DEFAULT]** The data model stores two players per match. Team formats such as padel 2v2 or basketball 3v3 would need their own spec later.

---

## 3. Result verification and disputes

### Normal flow
1. After the scheduled start, each player has **48 hours** to report the result.
2. **Both players report and the reports agree:** the result is **Confirmed** immediately and ratings update.
3. **Only one player reports:** the other player has **72 hours** to confirm it or dispute it. If they don't respond, the result is **auto-confirmed**. **[DEFAULT]**
4. **Neither player reports within 7 days:** the match is **Voided**, with no rating change.
5. **The reports disagree**, for example both claim a win: the match becomes **Disputed** automatically.
6. A confirmed result can be disputed for 48 hours after confirmation. After that, only an admin can change it.

### Dispute process
1. Opening a dispute asks for a short statement (max 1,000 characters) and optional evidence: photos of a score sheet or screenshots, JPG/PNG, at most 3 files of up to 5 MB each.
2. The other player is notified and has 72 hours to add their own statement and evidence.
3. The match goes into the admin **dispute queue**, and no rating change happens while it is open.
4. The admin decides one of these:
   - **uphold** player A's version,
   - **uphold** player B's version,
   - **void** the match (no rating change),
   - **void it and apply strikes or sanctions** for false reporting.

   The decision is final in v1. **[DEFAULT]** There is no appeal, but the player can contact support.
5. Both players receive the decision with a short reason. The decision goes into the AuditLog.
6. **[DEFAULT]** A player involved in 3 or more disputes within 90 days, and on the losing side of 2 of them, is flagged for review (section 4).
7. **[DEFAULT]** If a disputed result is later changed by an admin, ratings are recalculated **only for that match's two players**, from that match onward.

**Evidence files** are kept in private storage and deleted 90 days after the dispute is resolved. **[DEFAULT]**

---

## 4. Anti-cheating

The guiding idea is to make cheating unprofitable through the rating rules, then flag what is left for a human admin. **[DEFAULT]** There is no automatic banning in v1.

| Threat | Prevention (built into the rules) | Detection (flags for admin review) |
|---|---|---|
| **Fake accounts, used to farm wins** | Email verification and CAPTCHA, as in SPEC.md. A new account can't send rated challenges until it is 7 days old. **[DEFAULT]** Established players' ratings move only half as much against provisional opponents. No-shows give the present player nothing. The trainer route needs many *different*, established opponents (section 6). | Two accounts that share an IP address or device signal and play each other. Many wins over accounts that then stop playing. |
| **Arranged losses (match fixing)** | **Same-pair limit:** at most 3 rated matches between the same two players per sport per 30 days. More matches are allowed, but count as friendly. **[DEFAULT]** | One player repeatedly losing to the same small group. Results that alternate exactly between two players. A large rating transfer between the same few accounts. |
| **Repeated matches against one person** | The same-pair limit above. Trainer eligibility requires at least 10 different opponents. | A player whose rated matches mostly involve 1–2 opponents. |
| **Deliberately lowering a rating (sandbagging)** | Retirements count as losses, so they are no free exit. Leaderboards and trainer eligibility use the **current** rating. **[DEFAULT]** The profile shows the **peak rating** publicly, so a sandbagged rating is visible. | A drop of 200 or more within 30 days followed by a run of wins. Many very short losses reported by the losing player. |
| **False result reports** | Both players confirm, there is a dispute window, and evidence can be uploaded. | The dispute-history rule in section 3. |

### Admin tools
- View all flags for a user.
- Void individual matches, which recalculates ratings for the affected pair.
- Freeze a player's rating in one sport.
- Reset a rating to 1200 and set the player back to provisional.
- Suspend the player from competition only, or from the whole account.

Every action is written to the AuditLog and the user is told why.

**GDPR note:** IP addresses and device signals are stored only for anti-cheat, under legitimate interest, are visible only to admins, and are deleted after 90 days. **[DEFAULT; VERIFY]** This must be added to the Privacy Policy (conflict C7).

---

## 5. Trainer suggestions after a loss

### When they appear
- They appear only after a **confirmed rated loss**. They do not appear after:
  - wins or draws,
  - no-shows,
  - voided or disputed matches,
  - friendly matches.
- **[DEFAULT]** At most once per sport per 7 days, and not more than once per day across all sports.
- They appear on the result page and in the result email. They never appear before the rating change is shown, and **never to the opponent or publicly**.

### How trainers are chosen
The marketplace matching rules from SPEC.md section 3 are reused, with these inputs:
- **Sport:** the sport of the match.
- **Level**, mapped from the player's rating **[DEFAULT]**:
  - below 1150: Beginner,
  - 1150–1499: Amateur,
  - 1500 or above: Semi-pro.
- **Location:** same town, then same county, then neighbouring counties. All sessions are face to face, so there is no online fallback.
- **Approval:** approved and active trainers only.
- **Youth players:** only trainers approved for minors (`youth_approved`).

These trainers are always left out:
- the opponent, if they are also a trainer,
- trainers the player has blocked.

The page shows **3 trainers** with a link to see more. **[DEFAULT]** Placement is **never paid** in v1. If paid placement is added later, those trainers must carry the label "Promovat" (Promoted).

### Dismissing and turning off
- **"Nu acum"** (Not now) hides suggestions for that sport for 30 days.
- **"Nu mai arăta pentru [sport]"** (Don't show for [sport] again) turns them off for that sport.
- Settings have an on/off switch for all sports and one switch per sport. The default is **on**. **[DEFAULT]**
- **[DEFAULT]** For minors, the parent's copy of the result email does *not* include suggestions.

### Tone guidelines
- Never call the player a "loser", never mention who beat them, and use no emoji or jokes about losing.
- Frame it as improving, not failing.
- Example copy in Romanian **[DEFAULT]**:
  - Heading: **"Vrei să duci jocul la nivelul următor?"** (Want to take your game to the next level?)
  - Text: "Fiecare meci te învață ceva. Iată câțiva antrenori de [sport] din zona ta care lucrează cu jucători de nivelul tău." (Every match teaches you something. Here are a few [sport] trainers in your area who work with players at your level.)
  - Buttons: "Vezi antrenorii" (See the trainers) · "Nu acum" (Not now)

---

## 6. Becoming a trainer through competition

### Eligibility per sport (all must be true) **[DEFAULT]**

| Requirement | Value |
|---|---|
| Current rating in that sport | **1500 or above** |
| Verified rated matches in that sport | **20 or more** confirmed, excluding voided and friendly matches |
| Different opponents | **10 or more**, of whom 5 or more were established (not provisional) when the match was played |
| Account age | **90 days or more** |
| Age | **18 or older** (minors cannot become trainers) |
| Standing | No active competition suspension, no open cheating flags, no strikes in the last 30 days |

### Flow
1. When a player becomes eligible, the player profile shows **"Poți aplica drept antrenor de [sport]"** (You can apply to become a [sport] trainer). It is shown once as a notice, then stays in Settings.
2. The button opens the **normal SPEC.md trainer profile flow (J1)**, pre-filled with that sport. The account gains a TrainerProfile (conflict C3).
3. The application carries a snapshot of the player's eligibility: rating, peak rating, number of matches, distinct opponents and dispute history. This is shown to the admin.
4. **Same approval and checks as any trainer:**
   - admin approval,
   - the full profile,
   - the coaching experience and qualifications questions,
   - youth certificates if the player wants to coach minors,
   - re-approval rules.
5. The admin decides whether the person can **coach**. A high rating only makes them eligible to apply. A rejection does not affect the player's competition account.
6. **[DEFAULT]** An approved trainer's public profile can show "Rating competiție: [sport] 1620" as information. It does not count as a qualification, and it is shown apart from the "Premii sportive" (Sports awards) section, which holds only awards verified against a proof (SPEC.md J1).
7. If the player's rating later drops below the threshold, the approved trainer profile is **not** affected.

---

## 7. Safety

### Reporting
- A "Raportează" (Report) button sits on every player profile, match page and challenge.
- Reasons:
  - harassment,
  - unsafe behaviour at a match,
  - cheating,
  - fake account,
  - inappropriate content,
  - concern about a minor.
- Reports reuse the SPEC.md Report entity, with the match added.
- Reports involving minors or physical safety are reviewed **within 24 hours**. **[DEFAULT]**

### Blocking
- Any player can block another player.
- The two players then:
  - cannot challenge each other,
  - don't appear to each other in Find an opponent,
  - are left out of each other's trainer suggestions, if one of them is a trainer.
- Pending challenges between them are cancelled without penalty.
- **[DEFAULT]** They still see each other on public leaderboards, because hiding there would be easy to work around. A player who doesn't want to be seen can choose the privacy settings in section 8.
- The blocked player is not told.

### Location privacy
- Profiles show **town and county only**. Addresses and GPS coordinates are never collected.
- The venue is visible only to the two players (and parents, for youth matches) and only once the match is scheduled.
- The free-text note filters out phone numbers, emails and links, so contact details can't be exchanged before a meeting.

### Meeting strangers
- Every challenge requires ticking "Locul este public" (The place is public). Clubs, public courts and halls are fine. Homes are not allowed.
- Safety tips appear before the first match and in every match confirmation email:
  - meet at a public venue,
  - tell someone where you are going,
  - prefer daytime for a first match,
  - leave if you feel unsafe and report it.
- **[DEFAULT]** No in-app location sharing and no emergency button in v1.

### Injury and liability
- The Competition Rules state that:
  - the platform does not organise, supervise or referee matches,
  - players take part voluntarily and at their own risk,
  - players are responsible for being fit to play and for their equipment,
  - **[DEFAULT]** players are encouraged to have personal accident insurance.
- **[VERIFY]** Romanian law limits how far liability for bodily injury can be excluded by contract (Civil Code). A lawyer must draft this clause. Do not rely on a waiver alone.
- The contact sports (fotbal 1v1 and basketball 1v1) carry an extra notice about physical contact and injury risk.

### Combat sports
- **None at launch.** **[DEFAULT]** Combat sports (boxing, MMA, wrestling, judo and similar) **may not be added** without a separate spec. That spec must at least cover:
  - supervised venues only,
  - a referee and first aid present,
  - weight and experience classes,
  - medical fitness declarations,
  - no minors,
  - a specific legal review.

### Protection of minors
These rules come on top of SPEC.md section 8.
1. **[DECIDED]** Minors (14–17) play **only against other minors**. Adults play only against adults. The two pools never mix, in search, in challenges or on leaderboards.
2. **[DECIDED]** The parental consent from SPEC.md is needed before any competition use. The consent text is updated to cover competition (conflict C4).
3. **Per-match parent confirmation [DEFAULT]:**
   - Both players' parents receive the time and venue of every youth match.
   - Each parent confirms it with one click.
   - Without both confirmations 24 hours before the start, the match is cancelled automatically, with no penalty to either player.
4. Parents are copied on challenges, results and disputes. They can turn off their child's competition access through a link.
5. Minors are never public: see section 8.
6. Only trainers approved for minors are suggested (section 5).
7. Adult accounts cannot see youth profiles, youth leaderboards or youth matches. Admins can.
8. Any report involving a minor is high priority. The admin can suspend accounts straight away while reviewing.

---

## 8. Leaderboards, player profiles and privacy

### Leaderboards
- **Per sport.** Views:
  - **Național** (national),
  - **Județ** (county),
  - **[DEFAULT]** Oraș (town), for towns with 10 or more ranked players.
- Columns:
  - rank,
  - display name,
  - town and county,
  - rating,
  - rated matches,
  - wins, losses and draws.
- Only established players who were active within 180 days are listed.
- **Youth leaderboards** are separate and visible **only to logged-in minors** (and admins).

### Player profile (`/jucatori/[slug]`)
- Display name, town and county.
- For each sport:
  - current rating,
  - peak rating,
  - a provisional badge where it applies,
  - wins, losses and draws,
  - the last 10 matches (date, opponent's display name, result and rating change).
- An approved trainer also has a "Profil de antrenor" (Trainer profile) link.
- No photo is shown in v1. **[DEFAULT]** This reduces the privacy risk.

### Privacy settings **[DECIDED for the default; DEFAULT for the options]**

| Setting | Who sees the profile and leaderboard entry | Default |
|---|---|---|
| **Public** | Everyone, including visitors who are not logged in | Adults |
| **Members only** | Logged-in users only | – |
| **Hidden** | No one except the players they have played against, who see the display name in their own match history. The player is not on leaderboards but can still play. | – |

- Minors are **always** limited to logged-in minors in the youth pool. They cannot choose Public.
- Opponents in match lists are shown as "Jucător privat" (Private player) when that player's setting hides them from the viewer.
- Display names are checked by a simple profanity filter, and admins can reset them.

---

## 9. Pages, data model and connections to SPEC.md

### New pages

| Page | Contents |
|---|---|
| Competition hub `/competitie` | What it is, the 6 sport tiles, how ELO works, "Intră în clasament" (Join the rankings) |
| Sport leaderboard `/competitie/[sport]` | Leaderboard with National, County and Town tabs, and Join / Find an opponent buttons |
| Find an opponent `/competitie/adversari` | Filters (sport, location, rating range, availability) and player cards with a Challenge button |
| Player profile `/jucatori/[slug]` | See section 8 |
| Challenge form `/competitie/provocare/[userId]` | See J2 |
| My matches `/cont/meciuri` | Tabs: Invitations, Scheduled, Report result, History |
| Match page `/meciuri/[id]` | Details, status, result reporting, dispute button, rating change, trainer suggestions after a loss |
| Parent match confirmation `/parinte/meci/[token]` | Match time, venue and opponent's first name and age, with Confirm / Cancel |
| Competition settings `/cont/competitie` | Display name, privacy, availability, suggestion switches, blocked players |
| How ELO works `/competitie/regulament` | Rules, K-factors, no-shows, Competition Rules and risk notice |
| **Admin:** Disputes, Flags, Matches, Sanctions | Queues and tools described in sections 3 and 4 |

**Changed SPEC.md pages:**
- the Header gets a "Competiție" link,
- the trainer application flow (J1) can be pre-filled from section 6,
- the admin dashboard adds counts for disputes and flags,
- Legal pages add the Competition Rules.

### Data model changes

**Changed SPEC.md entities**

| Entity | Change |
|---|---|
| **User** | The single `role` field is replaced by `is_athlete`, `is_trainer` and `is_admin` (conflict C3). |
| **AthleteProfile** | Add `display_name`, `competition_slug`, `competition_visibility` (`public`, `members`, `hidden`), `suggestions_enabled` (bool), `competition_joined_at`. |
| **Sport** | Add `competition_enabled`, `allows_draws`, `score_format` (`goals`, `sets`, `points`, `games`, `frames`), `is_contact_sport`. The 6 sports are already the same in both documents (conflict C1). |
| **ParentalConsent** | Add `scope` (`marketplace`, `competition`) and `policy_version` for each scope. |
| **Report** | Add `match_id` (optional) and `priority`. |
| **TrainerProfile** | Add `source` (`direct`, `competition`) and `eligibility_snapshot` (JSON). |

**New entities**

| Entity | Main fields | Relationships |
|---|---|---|
| **PlayerRating** | athlete_profile_id, sport_id, pool (`adult`, `youth`), rating, peak_rating, rated_matches, is_provisional, wins, losses, draws, available_for_matches, availability (JSON), last_rated_match_at, frozen (bool) | One per player per sport. Unique on (athlete, sport). |
| **Match** | sport_id, pool, challenger_id, opponent_id, is_rated, status (`proposed`, `countered`, `awaiting_parents`, `scheduled`, `awaiting_results`, `confirmed`, `disputed`, `voided`, `cancelled`, `expired`), proposed_slots (JSON), scheduled_at, venue_name, venue_locality_id, venue_public_confirmed, note, cancelled_by, cancelled_at, late_cancel (bool), confirmed_at, confirmation_source (`both`, `auto`, `admin`) | Both player IDs point to AthleteProfile. |
| **MatchReport** | match_id, reporter_id, outcome (`won`, `lost`, `draw`, `opponent_no_show`, `opponent_retired`, `not_played`), score (JSON), submitted_at | 2 per match at most |
| **RatingChange** | player_rating_id, match_id (optional), rating_before, rating_after, k_factor, expected_score, reason (`match`, `admin_void`, `admin_reset`, `recalculation`) | A full history, which makes recalculation possible |
| **ParentMatchApproval** | match_id, parental_consent_id, token_hash, status (`pending`, `confirmed`, `cancelled`), responded_at | Youth matches only |
| **Dispute** | match_id, opened_by, statements (JSON per player), evidence_paths, status (`open`, `resolved`), resolution (`uphold_a`, `uphold_b`, `void`, `void_sanction`), resolution_note, resolved_by, resolved_at, evidence_delete_after | |
| **Strike** | athlete_profile_id, type (`no_show`, `late_cancel`, `false_report`), match_id, expires_at | |
| **CompetitionSanction** | athlete_profile_id, sport_id (null means all sports), type (`challenge_block`, `rating_freeze`, `suspension`), reason, starts_at, ends_at, created_by | |
| **RiskFlag** | type (`shared_ip`, `pair_concentration`, `sandbagging`, `dispute_pattern`), user_ids, details (JSON), status (`open`, `dismissed`, `actioned`), reviewed_by | |
| **Block** | blocker_id, blocked_id | Unique pair |
| **SuggestionEvent** | athlete_profile_id, sport_id, match_id, trainer_ids_shown, shown_at, action (`viewed`, `clicked`, `dismissed`, `disabled_sport`) | Used for frequency limits |
| **SuggestionPreference** | athlete_profile_id, sport_id, disabled_until (null means off permanently) | |
| **SecuritySignal** | user_id, ip_hash, device_hash, seen_at, delete_after (90 days) | Admin-only, for anti-cheat |

### How competition connects to SPEC.md
- **Trainer suggestions** call the same matching function as the SPEC.md questionnaire (section 3 of SPEC.md), with inputs built from the match.
- **Trainer applications** reuse SPEC.md J1, the admin queue and the youth checks without change. They only add the pre-fill and the eligibility snapshot.
- **Minors** reuse SPEC.md consent, age detection and under-14 blocking, plus the additions in section 7.
- **Account deletion** (SPEC.md section 7):
  - the player's profile and ratings are deleted,
  - matches stay for the opponents' history, shown as "Jucător șters" (Deleted player),
  - the opponents' ratings are not changed.
- **Tech stack:** no new services.
  - Matching and ELO are plain server functions.
  - Auto-confirmation and expiry need a **scheduled job**: Vercel Cron or Supabase scheduled functions, running hourly.
  - Rating updates run inside a database transaction, so both players are always updated together.

---

## 10. Build order and open questions

### V1: easy first version (build this first)

V1 shows the core loop: join, challenge, play face to face, report, see the new rating on a leaderboard, and get trainer suggestions after a loss. Each milestone is about a day of work or less for one person.

**Prerequisites:** SPEC.md V1-0, V1-1 and V1-5 are done (setup, tables and login, public trainer search).

**Deliberately simple in V1 [DEFAULT]:**
- **Adults only (18+)**, like SPEC.md V1. The youth pool comes in CP8.
- **No scheduled jobs.** There is no auto-confirm or expiry. Unanswered challenges and unreported matches simply stay open, and the admin can void them.
- **One proposed slot per challenge**, with accept or decline only. Counter-offers come later.
- **All matches are rated.** Friendly matches come later.
- **No strikes, no anti-cheat flags and no trainer route through competition yet.** One simple rule stays from the start: at most 3 rated matches between the same two players per sport per 30 days.
- **Provisional players are shown on the leaderboard** with a "provizoriu" (provisional) badge, because there will be few players at first.
- **One account has one role**, as in SPEC.md (conflict C3 waits until the trainer route is built).

| # | Milestone | Done when you can… |
|---|---|---|
| CV1-0 | **Tables:** PlayerRating, Match, MatchReport and RatingChange, plus `competition_enabled`, `allows_draws` and `score_format` on Sport | …see the new tables in Supabase, with all 6 sports marked for competition. |
| CV1-1 | **ELO engine:** pure functions for the expected score, K = 40 provisional / 20 established / 10 against a provisional opponent, rounding, the floor of 100 and the same-pair limit, with unit tests and no UI | …run tests that match the examples in section 2. |
| CV1-2 | **Join and player profile:** "Intră în clasament" per sport creates a rating of 1200. `/jucatori/[slug]` shows the rating, provisional badge, wins, losses and draws, and the last 10 matches. | …join tennis and see 1200 (provisional) on your profile. |
| CV1-3 | **Find an opponent and challenge:** a list filtered by sport, county and rating range. The challenge form has one slot, a venue with the "Locul este public" tick box and a short note. The opponent accepts or declines. No contact details are ever shown. | …schedule a match between two test adults. |
| CV1-4 | **Results and ratings:** both players report won, lost or draw. If the reports agree, the match is confirmed and both ratings update in one transaction, with a RatingChange row and a "1200 → 1220 (+20)" notice. If they disagree, the match goes to a simple admin list with "A won", "B won" or "Void". | …play a match on paper, report it from both sides and see the correct new ratings. |
| CV1-5 | **Leaderboard:** `/competitie/[sport]` with National and County tabs. | …see two test players ranked correctly after a match. |
| CV1-6 | **Trainer suggestions after a loss:** on the match page, after a confirmed loss, show 3 approved trainers for the same sport, using the rating-to-level mapping and the same town, then county. Add a "Nu acum" (Not now) button. Suggestions reuse the SPEC.md V1-5 search query. | …lose a match and see 3 suitable trainers. |
| CV1-7 | **Demo polish:** a seed script with about 20 demo players and matches across the 6 sports, the "Cum funcționează ratingul ELO" page, a "Raportează" (Report) link that saves a Report row, and a mobile check | …demo the whole loop on a phone in under 3 minutes. |

### After V1 (full version)

#### Prerequisites from SPEC.md
These SPEC.md milestones must be done first:
- M0–M2: setup, database and auth,
- M4: admin approval,
- M5: public trainer pages,
- M6: matching, for suggestions,
- M8: minors.

The SPEC.md changes C3, C4 and C7 must also be approved and applied first. C1 is already applied.

#### Milestones

| # | Milestone | Done when you can… |
|---|---|---|
| CP0 | **Apply the approved SPEC.md changes:** role flags, consent scope, sport fields | …create one account with both athlete and trainer flags. |
| CP1 | **ELO engine:** pure functions for the expected score, K-factor selection, rating floor and same-pair limit, with unit tests and no UI | …run tests for all the examples in section 2, including provisional, halved K, draws and no-show. |
| CP2 | **Joining competition and player profiles:** PlayerRating, competition settings and the profile page | …join tennis, see the 1200 provisional rating and switch privacy between Public, Members and Hidden. |
| CP3 | **Find an opponent and challenges:** filters, challenge form, accept, counter-offer, decline, cancel, expiry, limits, emails | …schedule a match between two test adults without any contact details being shown. |
| CP4 | **Results and ratings:** reporting, both confirm, 72-hour auto-confirm, voiding, RatingChange history, rating notice | …report a match from both sides and see the correct rating change. Auto-confirm works when the scheduled job runs. |
| CP5 | **No-shows, retirements, strikes, inactivity** | …record a no-show and see the loss for the absent player only. 3 strikes block challenges. |
| CP6 | **Disputes and the admin queue:** statements, evidence, admin decisions, recalculation | …run a dispute through to "uphold B" and see the ratings corrected. |
| CP7 | **Leaderboards, blocking, reporting** | …see a national and a county leaderboard that leave out provisional players. Blocking hides players from search and challenges. |
| CP8 | **Minors in competition:** youth pool, consent scope, parent match confirmation, youth leaderboards | …confirm that a teen can only find and challenge teens, that the match stays unscheduled until both parents confirm, and that adults can't see youth pages. |
| CP9 | **Anti-cheat:** account-age gate, SecuritySignal, RiskFlag rules, sanctions tools, deleting signals after 90 days | …create the scenarios in section 4 with test accounts and see a flag for each. Freeze, void and reset work. |
| CP10 | **Trainer suggestions:** triggers, rating-to-level mapping, youth filter, frequency limits, dismissing and turning off | …lose a match and see 3 suitable trainers, never more than once a week, and turn them off for a sport. |
| CP11 | **Trainer application through competition:** eligibility check, notice, pre-filled SPEC.md J1, snapshot in the admin view | …make a test player eligible, apply and see the snapshot in the admin queue. An ineligible player can't apply. |
| CP12 | **Safety and legal hardening:** Competition Rules, risk notice, contact-sport notice, safety tips, updated Privacy Policy and Terms, lawyer review | …pass a launch checklist that includes the **[VERIFY]** points. |

### Open questions
1. **Q1, trainer routes:** should the normal SPEC.md trainer sign-up stay open to everyone (my default), or should the rating route become *required* for the six competition sports?
2. **Q2, thresholds:** are 1500 and 20 matches against 10 or more opponents right? A higher threshold proves more but delays the first trainers who come from competition.
3. **Q3, phone verification:** an SMS check on joining competition would strongly reduce fake accounts. It costs about €0.03–0.08 per check **[VERIFY]**. Should it be in v1, or added only if abuse appears?
4. **Q4, venues:** free-text venues (my default), or a list of public venues per town curated by admins? A list is safer but costs admin time.
5. **Q5, match formats:** should the platform fix a standard format per sport, such as fotbal 1v1 first to 5 goals or basketball 1v1 first to 21? Without one, ratings from short and long matches are mixed together.
6. **Q6, starting ratings:** should players with official rankings, such as federation-ranked tennis players, start higher than 1200? Default: no, everyone starts at 1200.
7. **Q7, open challenges:** v1 only has direct challenges. Do you want posts like "Caut adversar sâmbătă la Iași" (Looking for an opponent on Saturday in Iași) later?
8. **Q8, parent confirmation for every match:** this is my default for youth safety. Is it too heavy? An alternative is confirmation only for each *new* opponent.
9. **Q9, more sports later:** both documents now share the same 6 sports. Any sport added later must be added to both documents at the same time.
10. **Q10, insurance and legal review:** who will draft the Competition Rules and risk clause, and is any partner insurance planned?
11. **Q11, approving SPEC.md changes:** C1 is applied in SPEC.md 0.2. C3, C4 and C7 in section 0 are still waiting for your approval.
