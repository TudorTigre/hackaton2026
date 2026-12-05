import type { DatabaseSync } from "node:sqlite";
import { hashPassword } from "@/lib/password";
import { TRIAL_DAYS } from "@/lib/config";
import { addDays, addDaysDateTime, addMinutes, addMonths, isoWeekday, nowLocal } from "@/lib/time";

// Made-up test data (PLAN.md sections 7 and 8). No real people.
// Every test account uses the password below.
export const SEED_PASSWORD = "Test1234!";

const DEFAULT_TERMS =
  "Anulare gratuită cu cel puțin 24 de ore înainte.\nSub 24 de ore: se plătește 50% din ședință.\nDacă anulez eu, ședința se reprogramează fără cost.";

type SeedCoach = {
  email: string;
  name: string;
  city: string;
  area: string;
  venue: string;
  level: string;
  sports: string[];
  price: number;
  minutes?: number;
  travelKm?: number;
  bio: string;
  approval: "pending" | "approved" | "rejected";
  sub: "trial" | "monthly" | "yearly" | "expired" | "none";
  /** Weekly hours: [weekday 1-7, start, end]. */
  hours: [number, string, string][];
  /** Ratings of past reviewed sessions. */
  ratings?: number[];
};

const EVENINGS: [number, string, string][] = [
  [1, "17:00", "21:00"], [2, "17:00", "21:00"], [3, "17:00", "21:00"], [4, "17:00", "21:00"], [5, "17:00", "20:00"],
];
const WEEKENDS: [number, string, string][] = [[6, "09:00", "14:00"], [7, "10:00", "13:00"]];

const COACHES: SeedCoach[] = [
  {
    email: "coach.tenis@demo.test", name: "Andrei Popescu", city: "București", area: "Floreasca",
    venue: "Baza Floreasca", level: "Începători, amatori", sports: ["tenis"], price: 30, travelKm: 5,
    bio: "Antrenez tenis de 8 ani, cu sportivi începători și amatori. Lucrăm pe tehnica loviturilor, serviciu și joc de picioare, cu un plan pe care îl stabilim la prima ședință.",
    approval: "approved", sub: "trial",
    hours: [[1, "07:00", "10:00"], [1, "17:00", "21:00"], [2, "07:00", "10:00"], [3, "17:00", "21:00"], [5, "17:00", "21:00"], [6, "09:00", "13:00"]],
    ratings: [5, 5, 4, 5],
  },
  {
    email: "coach.padel@demo.test", name: "Ioana Marin", city: "București", area: "Herăstrău",
    venue: "Padel Club Herăstrău", level: "Amatori, semi-profesioniști", sports: ["padel", "tenis"], price: 40,
    bio: "Joc padel de competiție și pregătesc amatori pentru turnee. Accent pe joc la fileu, poziționare și comunicarea în pereche.",
    approval: "approved", sub: "monthly", hours: [...EVENINGS, ...WEEKENDS], ratings: [5, 5, 4],
  },
  {
    email: "coach.fotbal@demo.test", name: "Cristian Dobre", city: "București", area: "Titan",
    venue: "Terenul sintetic Titan", level: "Juniori, amatori", sports: ["fotbal-1v1"], price: 25, travelKm: 10,
    bio: "Fost jucător de liga a III-a. Antrenamente 1 la 1 pentru dribling, finalizare și viteză de reacție.",
    approval: "approved", sub: "yearly", hours: [...EVENINGS, [6, "09:00", "12:00"]], ratings: [5, 4, 4, 5, 5],
  },
  {
    email: "coach.nou@demo.test", name: "Maria Georgescu", city: "București", area: "",
    venue: "", level: "", sports: [], price: 0, bio: "", approval: "pending", sub: "none", hours: [],
  },
  {
    email: "coach.expirat@demo.test", name: "Paul Neagu", city: "București", area: "Militari",
    venue: "Arena Militari", level: "Începători", sports: ["tenis"], price: 22,
    bio: "Lecții de tenis pentru începători, în weekend.", approval: "approved", sub: "expired", hours: WEEKENDS, ratings: [4],
  },
  {
    email: "elena.constantin@demo.test", name: "Elena Constantin", city: "București", area: "Tineretului",
    venue: "Club Tineretului", level: "Juniori (8–16 ani)", sports: ["tenis"], price: 28,
    bio: "Lucrez cu copii și juniori. Jocuri, coordonare și primele turnee.", approval: "approved", sub: "monthly",
    hours: [...EVENINGS, ...WEEKENDS], ratings: [5, 5, 5, 4],
  },
  {
    email: "vlad.stan@demo.test", name: "Vlad Stan", city: "București", area: "Pipera",
    venue: "Pipera Tennis & Padel", level: "Amatori", sports: ["tenis", "padel"], price: 45,
    bio: "Fost jucător de club, accent pe forță, mobilitate și strategie de meci.", approval: "approved", sub: "yearly",
    hours: [[1, "07:00", "09:00"], [3, "07:00", "09:00"], [5, "07:00", "09:00"], ...WEEKENDS], ratings: [4, 5],
  },
  {
    email: "radu.ionescu@demo.test", name: "Radu Ionescu", city: "București", area: "Drumul Taberei",
    venue: "Sala Drumul Taberei", level: "Toate nivelurile", sports: ["baschet-1v1"], price: 20,
    bio: "Antrenor de baschet: aruncare, dribling și joc 1 la 1.", approval: "approved", sub: "trial",
    hours: EVENINGS, ratings: [5],
  },
  {
    email: "simona.pavel@demo.test", name: "Simona Pavel", city: "București", area: "Unirii",
    venue: "Clubul de tenis de masă Unirii", level: "Începători, amatori", sports: ["tenis-de-masa"], price: 18,
    bio: "Tenis de masă: priză, efect și servicii. Ritm relaxat, progres rapid.", approval: "approved", sub: "monthly",
    hours: [...EVENINGS, ...WEEKENDS], ratings: [5, 4, 5],
  },
  {
    email: "dan.munteanu@demo.test", name: "Dan Munteanu", city: "București", area: "Victoriei",
    venue: "Club Biliard Victoriei", level: "Amatori", sports: ["biliard"], price: 25,
    bio: "Biliard (pool și snooker): poziție, ochire și control al bilei albe.", approval: "approved", sub: "monthly",
    hours: [[2, "18:00", "22:00"], [4, "18:00", "22:00"], [6, "12:00", "18:00"]], ratings: [4, 4],
  },
  {
    email: "alex.rus@demo.test", name: "Alexandru Rus", city: "Cluj-Napoca", area: "Gheorgheni",
    venue: "Baza Sportivă Gheorgheni", level: "Începători, amatori", sports: ["tenis"], price: 27,
    bio: "Tenis în Cluj, pe zgură vara și în balon iarna.", approval: "approved", sub: "yearly",
    hours: [...EVENINGS, ...WEEKENDS], ratings: [5, 5],
  },
  {
    email: "bianca.moldovan@demo.test", name: "Bianca Moldovan", city: "Cluj-Napoca", area: "Mărăști",
    venue: "Padel Mărăști", level: "Începători", sports: ["padel"], price: 32,
    bio: "Primii pași în padel: reguli, lovituri de bază și jocul cu peretele.", approval: "approved", sub: "trial",
    hours: [...EVENINGS], ratings: [5, 4],
  },
  {
    email: "tudor.pop@demo.test", name: "Tudor Pop", city: "Cluj-Napoca", area: "Mănăștur",
    venue: "Terenul Mănăștur", level: "Juniori, amatori", sports: ["fotbal-1v1", "baschet-1v1"], price: 22,
    bio: "Fotbal și baschet 1 la 1, pentru juniori și adulți.", approval: "approved", sub: "monthly",
    hours: [...EVENINGS, [6, "10:00", "14:00"]], ratings: [4],
  },
  {
    email: "ana.sas@demo.test", name: "Ana Sas", city: "Cluj-Napoca", area: "Centru",
    venue: "Clubul Universitar", level: "Toate nivelurile", sports: ["tenis-de-masa"], price: 20,
    bio: "Fostă jucătoare de divizie. Tenis de masă pentru toate vârstele.", approval: "approved", sub: "yearly",
    hours: [...WEEKENDS, [3, "17:00", "20:00"]],
  },
  {
    email: "george.bucur@demo.test", name: "George Bucur", city: "Cluj-Napoca", area: "Zorilor",
    venue: "Club Biliard Zorilor", level: "Începători", sports: ["biliard"], price: 18,
    bio: "Biliard pentru începători, în club liniștit.", approval: "pending", sub: "none",
    hours: [[5, "18:00", "22:00"]],
  },
];

const ATHLETES = [
  { email: "ana.atlet@demo.test", name: "Ana Ionescu" },
  { email: "mihai.atlet@demo.test", name: "Mihai Petrescu" },
  { email: "cristina.v@demo.test", name: "Cristina Vasile" },
  { email: "bogdan.l@demo.test", name: "Bogdan Lazăr" },
  { email: "sorin.t@demo.test", name: "Sorin Toma" },
  { email: "irina.m@demo.test", name: "Irina Matei" },
];

const REVIEW_TEXTS: Record<number, string[]> = {
  5: [
    "Explică foarte clar și are răbdare. Am progresat mult în câteva ședințe.",
    "Punctual, bine pregătit, fiecare ședință are un plan. Recomand.",
    "Cel mai bun antrenament de până acum. Revin sigur.",
  ],
  4: [
    "Antrenament bun. Terenul a fost uneori greu de găsit liber seara.",
    "Foarte bun tehnic, aș fi vrut puțin mai mult timp pentru joc liber.",
  ],
};

export function seed(db: DatabaseSync) {
  const now = nowLocal();
  const today = now.slice(0, 10);
  const pw = hashPassword(SEED_PASSWORD);

  const insertUser = db.prepare(
    "INSERT INTO users (email, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
  );
  const newUser = (email: string, role: string, name: string) =>
    Number(insertUser.run(email, pw, role, name, addDaysDateTime(now, -60)).lastInsertRowid);

  newUser("admin@demo.test", "admin", "Admin Demo");
  const athleteIds = ATHLETES.map((a) => newUser(a.email, "athlete", a.name));
  const [anaId, , ...reviewers] = athleteIds;

  const insertCoach = db.prepare(`INSERT INTO coaches
    (user_id, bio, city, area, venue, level, travel_km, price_eur, session_minutes, cancellation_terms,
     approval_status, approved_at, trial_used)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`);
  const insertSport = db.prepare("INSERT INTO coach_sports (coach_id, sport_slug) VALUES (?, ?)");
  const insertHours = db.prepare(
    "INSERT INTO availability (coach_id, weekday, start_time, end_time) VALUES (?, ?, ?, ?)",
  );
  const insertSub = db.prepare(`INSERT INTO subscriptions
    (coach_id, plan, status, started_at, current_period_end) VALUES (?, ?, ?, ?, ?)`);
  const insertBooking = db.prepare(`INSERT INTO bookings
    (athlete_id, coach_id, sport_slug, starts_at, ends_at, note, status, price_eur, created_at, decided_at, completed_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`);
  const insertReview = db.prepare(`INSERT INTO reviews
    (booking_id, athlete_id, coach_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)`);
  const insertMessage = db.prepare(
    "INSERT INTO messages (booking_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
  );

  /** The most recent past date (before today) that falls on this weekday. */
  const pastDate = (weeksAgo: number, weekday: number) => {
    let d = addDays(today, -7 * weeksAgo);
    while (isoWeekday(d) !== weekday) d = addDays(d, -1);
    return d;
  };
  /** The next date after today that falls on this weekday. */
  const futureDate = (weekday: number) => {
    let d = addDays(today, 1);
    while (isoWeekday(d) !== weekday) d = addDays(d, 1);
    return d;
  };

  const ids: Record<string, number> = {};
  for (const c of COACHES) {
    const id = newUser(c.email, "coach", c.name);
    ids[c.email] = id;
    const minutes = c.minutes ?? 60;
    const complete = c.sports.length > 0;
    insertCoach.run(
      id, c.bio, c.city, c.area, c.venue, c.level, c.travelKm ?? 3, c.price, minutes,
      complete ? DEFAULT_TERMS : "", c.approval, c.approval === "approved" ? addDaysDateTime(now, -40) : null,
      c.sub === "none" ? 0 : 1,
    );
    c.sports.forEach((s) => insertSport.run(id, s));
    c.hours.forEach(([w, s, e]) => insertHours.run(id, w, s, e));

    if (c.sub === "trial") insertSub.run(id, "trial", "trialing", addDaysDateTime(now, -10), addDaysDateTime(now, TRIAL_DAYS - 10));
    if (c.sub === "monthly") insertSub.run(id, "monthly", "active", addDaysDateTime(now, -12), addMonths(addDaysDateTime(now, -12), 1));
    if (c.sub === "yearly") insertSub.run(id, "yearly", "active", addDaysDateTime(now, -90), addMonths(addDaysDateTime(now, -90), 12));
    if (c.sub === "expired") {
      insertSub.run(id, "trial", "trialing", addDaysDateTime(now, -50), addDaysDateTime(now, -50 + TRIAL_DAYS));
    }

    // Past, completed and reviewed sessions.
    (c.ratings ?? []).forEach((rating, i) => {
      const weekday = c.hours[i % c.hours.length][0];
      const start = `${pastDate(i + 2, weekday)}T${c.hours[i % c.hours.length][1]}`;
      const end = addMinutes(start, minutes);
      const athlete = reviewers[i % reviewers.length];
      const bookingId = Number(
        insertBooking.run(athlete, id, c.sports[0], start, end, "", "completed", c.price,
          addDaysDateTime(start, -3), addDaysDateTime(start, -2), end).lastInsertRowid,
      );
      const texts = REVIEW_TEXTS[rating] ?? REVIEW_TEXTS[4];
      insertReview.run(bookingId, athlete, id, rating, texts[i % texts.length], addDaysDateTime(end, 1));
    });
  }

  // Ana has a completed tennis session with Andrei that she has not reviewed yet.
  const andrei = ids["coach.tenis@demo.test"];
  const anaStart = `${pastDate(1, 3)}T18:00`;
  const anaBooking = Number(
    insertBooking.run(anaId, andrei, "tenis", anaStart, addMinutes(anaStart, 60), "Vreau să lucrez la serviciu.",
      "completed", 30, addDaysDateTime(anaStart, -4), addDaysDateTime(anaStart, -3), addMinutes(anaStart, 60)).lastInsertRowid,
  );
  insertMessage.run(anaBooking, anaId, "Bună! Vin cu racheta mea, e ok?", addDaysDateTime(anaStart, -3));
  insertMessage.run(anaBooking, andrei, "Sigur. Ne vedem la terenul 2, Baza Floreasca.", addDaysDateTime(anaStart, -3));

  // Andrei also has one confirmed upcoming session and one new request to answer.
  const confirmedStart = `${futureDate(5)}T18:00`;
  insertBooking.run(reviewers[0], andrei, "tenis", confirmedStart, addMinutes(confirmedStart, 60), "",
    "confirmed", 30, addDaysDateTime(now, -2), addDaysDateTime(now, -1), null);
  const requestStart = `${futureDate(3)}T19:00`;
  insertBooking.run(reviewers[1], andrei, "tenis", requestStart, addMinutes(requestStart, 60),
    "Sunt începător, aș vrea să încep cu bazele.", "requested", 30, now, null, null);
}
