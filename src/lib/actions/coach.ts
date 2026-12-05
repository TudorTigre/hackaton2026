"use server";

import { refresh } from "next/cache";
import { requireUser } from "@/lib/auth";
import { CITIES, SESSION_LENGTHS, TRIAL_DAYS } from "@/lib/config";
import { getDb, transaction } from "@/lib/db";
import { getSubscription } from "@/lib/data";
import { SPORTS } from "@/lib/sports";
import { addDaysDateTime, addMonths, nowLocal } from "@/lib/time";
import type { FormState } from "./types";

const str = (fd: FormData, key: string) => String(fd.get(key) ?? "").trim();
const TIME_RE = /^([01]\d|2[0-3]):[0-5]\d$/;

export async function saveProfile(_prev: FormState, fd: FormData): Promise<FormState> {
  const user = await requireUser("coach");

  const sports = fd.getAll("sports").map(String).filter((s) => SPORTS.some((x) => x.slug === s));
  const city = str(fd, "city");
  const price = Number(str(fd, "price_eur"));
  const minutes = Number(str(fd, "session_minutes"));
  const travel = Number(str(fd, "travel_km") || "0");
  const bio = str(fd, "bio");
  const terms = str(fd, "cancellation_terms");

  if (sports.length === 0) return { error: "Alege cel puțin un sport." };
  if (!(CITIES as readonly string[]).includes(city)) return { error: "Alege orașul." };
  if (!Number.isInteger(price) || price < 1 || price > 1000) return { error: "Prețul trebuie să fie între 1 și 1000 €." };
  if (!(SESSION_LENGTHS as readonly number[]).includes(minutes)) return { error: "Alege durata ședinței." };
  if (!Number.isInteger(travel) || travel < 0 || travel > 100) return { error: "Distanța trebuie să fie între 0 și 100 km." };
  if (bio.length < 20) return { error: "Scrie o descriere de cel puțin 20 de caractere." };
  if (terms.length < 10) return { error: "Scrie termenii de anulare și rambursare." };

  const db = getDb();
  transaction(db, () => {
    db.prepare(
      `UPDATE coaches SET bio = ?, city = ?, area = ?, venue = ?, level = ?, travel_km = ?, price_eur = ?,
        session_minutes = ?, cancellation_terms = ?,
        approval_status = CASE approval_status WHEN 'rejected' THEN 'pending' ELSE approval_status END
       WHERE user_id = ?`,
    ).run(bio, city, str(fd, "area"), str(fd, "venue"), str(fd, "level"), travel, price, minutes, terms, user.id);
    db.prepare("DELETE FROM coach_sports WHERE coach_id = ?").run(user.id);
    const ins = db.prepare("INSERT INTO coach_sports (coach_id, sport_slug) VALUES (?, ?)");
    sports.forEach((s) => ins.run(user.id, s));
  });
  refresh();
  return { ok: "Profilul a fost salvat." };
}

export async function addHours(_prev: FormState, fd: FormData): Promise<FormState> {
  const user = await requireUser("coach");
  const weekday = Number(str(fd, "weekday"));
  const start = str(fd, "start_time");
  const end = str(fd, "end_time");
  if (!Number.isInteger(weekday) || weekday < 1 || weekday > 7) return { error: "Alege ziua." };
  if (!TIME_RE.test(start) || !TIME_RE.test(end)) return { error: "Orele trebuie să fie de forma 18:00." };
  if (start >= end) return { error: "Ora de început trebuie să fie înainte de ora de sfârșit." };

  const db = getDb();
  const overlap = db
    .prepare("SELECT 1 FROM availability WHERE coach_id = ? AND weekday = ? AND start_time < ? AND end_time > ?")
    .get(user.id, weekday, end, start);
  if (overlap) return { error: "Intervalul se suprapune cu unul existent în aceeași zi." };

  db.prepare("INSERT INTO availability (coach_id, weekday, start_time, end_time) VALUES (?, ?, ?, ?)").run(
    user.id, weekday, start, end,
  );
  refresh();
  return { ok: "Interval adăugat." };
}

export async function removeHours(fd: FormData) {
  const user = await requireUser("coach");
  getDb().prepare("DELETE FROM availability WHERE id = ? AND coach_id = ?").run(Number(fd.get("id")), user.id);
  refresh();
}

/** Simulated: only changes the coach's subscription status. No payment is taken. */
export async function choosePlan(fd: FormData) {
  const user = await requireUser("coach");
  const plan = String(fd.get("plan"));
  const db = getDb();
  const now = nowLocal();
  const { state } = getSubscription(user.id);
  const coach = db.prepare("SELECT trial_used FROM coaches WHERE user_id = ?").get(user.id) as { trial_used: number };

  if (plan === "trial") {
    if (coach.trial_used) return;
    transaction(db, () => {
      db.prepare(
        "INSERT INTO subscriptions (coach_id, plan, status, started_at, current_period_end) VALUES (?, 'trial', 'trialing', ?, ?)",
      ).run(user.id, now, addDaysDateTime(now, TRIAL_DAYS));
      db.prepare("UPDATE coaches SET trial_used = 1 WHERE user_id = ?").run(user.id);
    });
  } else if (plan === "monthly" || plan === "yearly") {
    // Already on this plan: nothing to do.
    if (state === "active" && getSubscription(user.id).row?.plan === plan) return;
    db.prepare(
      "INSERT INTO subscriptions (coach_id, plan, status, started_at, current_period_end) VALUES (?, ?, 'active', ?, ?)",
    ).run(user.id, plan, now, addMonths(now, plan === "monthly" ? 1 : 12));
  }
  refresh();
}

export async function cancelSubscription() {
  const user = await requireUser("coach");
  const { row, state } = getSubscription(user.id);
  if (row && state === "active") {
    getDb()
      .prepare("UPDATE subscriptions SET status = 'cancelled', cancelled_at = ? WHERE id = ?")
      .run(nowLocal(), row.id);
  }
  refresh();
}
