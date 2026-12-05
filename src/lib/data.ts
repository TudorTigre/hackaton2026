import "server-only";
import { getDb } from "@/lib/db";
import { BOOKING_DAYS_AHEAD, PLAN_PRICES } from "@/lib/config";
import { buildDays, type Day, type WeeklyHours } from "@/lib/slots";
import {
  LATEST_SUB_SQL,
  VISIBLE_SQL,
  isSubscriptionLive,
  subscriptionState,
  type SubscriptionRow,
  type SubscriptionState,
} from "@/lib/subscription";
import { nowLocal } from "@/lib/time";

// Read queries. Every function checks nothing about permissions:
// the page or action that calls it decides who may see what.

export type CoachCard = {
  id: number;
  full_name: string;
  city: string;
  area: string;
  bio: string;
  price_eur: number;
  sports: string[];
  rating: number | null;
  review_count: number;
};

export type CoachDetail = CoachCard & {
  email: string;
  venue: string;
  level: string;
  travel_km: number;
  session_minutes: number;
  cancellation_terms: string;
  approval_status: "pending" | "approved" | "rejected";
  rejection_reason: string | null;
  trial_used: number;
};

const sportsOf = (csv: string | null) => (csv ? csv.split(",") : []);

const COACH_SELECT = `
  SELECT c.*, u.full_name, u.email,
    (SELECT GROUP_CONCAT(sport_slug) FROM coach_sports cs WHERE cs.coach_id = c.user_id) AS sports_csv,
    (SELECT AVG(rating) FROM reviews r WHERE r.coach_id = c.user_id) AS rating,
    (SELECT COUNT(*) FROM reviews r WHERE r.coach_id = c.user_id) AS review_count
  FROM coaches c
  JOIN users u ON u.id = c.user_id
  LEFT JOIN (${LATEST_SUB_SQL}) s ON s.coach_id = c.user_id
`;

type CoachRow = Omit<CoachDetail, "sports" | "id"> & { user_id: number; sports_csv: string | null };

function toDetail(r: CoachRow): CoachDetail {
  const { sports_csv, user_id, ...rest } = r;
  return { ...rest, id: user_id, sports: sportsOf(sports_csv) };
}

export type SearchFilters = {
  sport?: string;
  city?: string;
  area?: string;
  minPrice?: number;
  maxPrice?: number;
  sort?: "rating" | "price_asc" | "price_desc";
};

export function searchCoaches(f: SearchFilters): CoachCard[] {
  const where = [VISIBLE_SQL];
  const args: (string | number)[] = [nowLocal()];
  if (f.sport) {
    where.push("EXISTS (SELECT 1 FROM coach_sports cs WHERE cs.coach_id = c.user_id AND cs.sport_slug = ?)");
    args.push(f.sport);
  }
  if (f.city) {
    where.push("c.city = ?");
    args.push(f.city);
  }
  if (f.area) {
    where.push("(c.area LIKE ? OR c.venue LIKE ?)");
    args.push(`%${f.area}%`, `%${f.area}%`);
  }
  if (f.minPrice !== undefined) {
    where.push("c.price_eur >= ?");
    args.push(f.minPrice);
  }
  if (f.maxPrice !== undefined) {
    where.push("c.price_eur <= ?");
    args.push(f.maxPrice);
  }
  const order =
    f.sort === "price_asc"
      ? "c.price_eur ASC"
      : f.sort === "price_desc"
        ? "c.price_eur DESC"
        : "rating IS NULL, rating DESC, review_count DESC";
  const rows = getDb()
    .prepare(`${COACH_SELECT} WHERE ${where.join(" AND ")} ORDER BY ${order}, u.full_name`)
    .all(...args) as CoachRow[];
  return rows.map(toDetail);
}

/** A coach's full record, visible or not. */
export function getCoach(id: number): CoachDetail | null {
  const row = getDb().prepare(`${COACH_SELECT} WHERE c.user_id = ?`).get(id) as CoachRow | undefined;
  return row ? toDetail(row) : null;
}

export function isCoachVisible(id: number): boolean {
  const row = getDb()
    .prepare(`SELECT 1 FROM coaches c LEFT JOIN (${LATEST_SUB_SQL}) s ON s.coach_id = c.user_id
              WHERE c.user_id = ? AND ${VISIBLE_SQL}`)
    .get(id, nowLocal());
  return !!row;
}

export type ReviewRow = { id: number; rating: number; comment: string; created_at: string; athlete_name: string };

export function getCoachReviews(coachId: number): ReviewRow[] {
  return getDb()
    .prepare(
      `SELECT r.id, r.rating, r.comment, r.created_at, u.full_name AS athlete_name
       FROM reviews r JOIN users u ON u.id = r.athlete_id
       WHERE r.coach_id = ? ORDER BY r.created_at DESC`,
    )
    .all(coachId) as ReviewRow[];
}

export function getAvailability(coachId: number): (WeeklyHours & { id: number })[] {
  return getDb()
    .prepare("SELECT id, weekday, start_time, end_time FROM availability WHERE coach_id = ? ORDER BY weekday, start_time")
    .all(coachId) as (WeeklyHours & { id: number })[];
}

/** Bookable days for the next BOOKING_DAYS_AHEAD days. */
export function getCoachDays(coachId: number, sessionMinutes: number): Day[] {
  const now = nowLocal();
  const taken = getDb()
    .prepare("SELECT starts_at FROM bookings WHERE coach_id = ? AND status IN ('requested','confirmed') AND starts_at > ?")
    .all(coachId, now) as { starts_at: string }[];
  return buildDays({
    hours: getAvailability(coachId),
    sessionMinutes,
    takenStarts: new Set(taken.map((t) => t.starts_at)),
    now,
    days: BOOKING_DAYS_AHEAD,
  });
}

export function getSubscription(coachId: number): { row: SubscriptionRow | null; state: SubscriptionState } {
  const row =
    (getDb()
      .prepare("SELECT * FROM subscriptions WHERE coach_id = ? ORDER BY id DESC LIMIT 1")
      .get(coachId) as SubscriptionRow | undefined) ?? null;
  return { row, state: subscriptionState(row, nowLocal()) };
}

/** The checklist a coach sees: what is still missing before the profile appears. */
export function getCoachChecklist(coach: CoachDetail) {
  const hasHours = getAvailability(coach.id).length > 0;
  const profileComplete =
    coach.bio.trim().length > 0 &&
    coach.sports.length > 0 &&
    coach.city.length > 0 &&
    coach.price_eur > 0 &&
    coach.cancellation_terms.trim().length > 0;
  const { state } = getSubscription(coach.id);
  return {
    profileComplete,
    hasHours,
    approved: coach.approval_status === "approved",
    subscriptionLive: isSubscriptionLive(state),
  };
}

// ---------- Bookings ----------

export type BookingStatus = "requested" | "confirmed" | "declined" | "cancelled" | "completed";

export type BookingRow = {
  id: number;
  athlete_id: number;
  coach_id: number;
  sport_slug: string;
  starts_at: string;
  ends_at: string;
  note: string;
  status: BookingStatus;
  price_eur: number;
  created_at: string;
  cancelled_by: string | null;
  athlete_name: string;
  coach_name: string;
  venue: string;
  cancellation_terms: string;
  has_review: number;
};

const BOOKING_SELECT = `
  SELECT b.*, a.full_name AS athlete_name, cu.full_name AS coach_name, c.venue, c.cancellation_terms,
    EXISTS (SELECT 1 FROM reviews r WHERE r.booking_id = b.id) AS has_review
  FROM bookings b
  JOIN users a ON a.id = b.athlete_id
  JOIN users cu ON cu.id = b.coach_id
  JOIN coaches c ON c.user_id = b.coach_id
`;

export function getBookingsFor(userId: number, role: "athlete" | "coach"): BookingRow[] {
  const col = role === "athlete" ? "b.athlete_id" : "b.coach_id";
  return getDb()
    .prepare(`${BOOKING_SELECT} WHERE ${col} = ? ORDER BY b.starts_at`)
    .all(userId) as BookingRow[];
}

export function getBooking(id: number): BookingRow | null {
  return (getDb().prepare(`${BOOKING_SELECT} WHERE b.id = ?`).get(id) as BookingRow | undefined) ?? null;
}

export type MessageRow = { id: number; sender_id: number; sender_name: string; body: string; created_at: string };

export function getMessages(bookingId: number): MessageRow[] {
  return getDb()
    .prepare(
      `SELECT m.id, m.sender_id, u.full_name AS sender_name, m.body, m.created_at
       FROM messages m JOIN users u ON u.id = m.sender_id
       WHERE m.booking_id = ? ORDER BY m.id`,
    )
    .all(bookingId) as MessageRow[];
}

export function getReviewForBooking(bookingId: number): { rating: number; comment: string } | null {
  return (
    (getDb().prepare("SELECT rating, comment FROM reviews WHERE booking_id = ?").get(bookingId) as
      | { rating: number; comment: string }
      | undefined) ?? null
  );
}

export function countPendingRequests(coachId: number): number {
  const { n } = getDb()
    .prepare("SELECT COUNT(*) AS n FROM bookings WHERE coach_id = ? AND status = 'requested' AND starts_at > ?")
    .get(coachId, nowLocal()) as { n: number };
  return n;
}

// ---------- Admin ----------

export type AdminCoachRow = CoachDetail & {
  sub_plan: SubscriptionRow["plan"] | null;
  sub_status: SubscriptionRow["status"] | null;
  sub_end: string | null;
  sub_state: SubscriptionState;
  has_hours: number;
};

export function getAllCoaches(): AdminCoachRow[] {
  const now = nowLocal();
  const rows = getDb()
    .prepare(
      `SELECT c.*, u.full_name, u.email,
        (SELECT GROUP_CONCAT(sport_slug) FROM coach_sports cs WHERE cs.coach_id = c.user_id) AS sports_csv,
        (SELECT AVG(rating) FROM reviews r WHERE r.coach_id = c.user_id) AS rating,
        (SELECT COUNT(*) FROM reviews r WHERE r.coach_id = c.user_id) AS review_count,
        EXISTS (SELECT 1 FROM availability av WHERE av.coach_id = c.user_id) AS has_hours,
        s.id AS sub_id, s.coach_id AS sub_coach_id, s.plan AS sub_plan, s.status AS sub_status,
        s.started_at AS sub_started, s.current_period_end AS sub_end, s.cancelled_at AS sub_cancelled
       FROM coaches c JOIN users u ON u.id = c.user_id
       LEFT JOIN (${LATEST_SUB_SQL}) s ON s.coach_id = c.user_id
       ORDER BY CASE c.approval_status WHEN 'pending' THEN 0 WHEN 'rejected' THEN 1 ELSE 2 END, u.full_name`,
    )
    .all() as (CoachRow & {
    has_hours: number;
    sub_id: number | null;
    sub_coach_id: number | null;
    sub_plan: SubscriptionRow["plan"] | null;
    sub_status: SubscriptionRow["status"] | null;
    sub_started: string | null;
    sub_end: string | null;
    sub_cancelled: string | null;
  })[];
  return rows.map((r) => {
    const sub: SubscriptionRow | null = r.sub_id
      ? {
          id: r.sub_id,
          coach_id: r.sub_coach_id!,
          plan: r.sub_plan!,
          status: r.sub_status!,
          started_at: r.sub_started!,
          current_period_end: r.sub_end!,
          cancelled_at: r.sub_cancelled,
        }
      : null;
    return {
      ...toDetail(r),
      has_hours: r.has_hours,
      sub_plan: r.sub_plan,
      sub_status: r.sub_status,
      sub_end: r.sub_end,
      sub_state: subscriptionState(sub, now),
    };
  });
}

export function getReports() {
  const db = getDb();
  const coaches = getAllCoaches();
  const count = <T,>(xs: T[], pred: (x: T) => boolean) => xs.filter(pred).length;
  const approved = coaches.filter((c) => c.approval_status === "approved");
  const live = (c: AdminCoachRow) => isSubscriptionLive(c.sub_state);
  const payingMonthly = count(coaches, (c) => c.sub_plan === "monthly" && c.sub_state === "active");
  const payingYearly = count(coaches, (c) => c.sub_plan === "yearly" && c.sub_state === "active");

  const bookingsByStatus = db
    .prepare("SELECT status, COUNT(*) AS n FROM bookings GROUP BY status")
    .all() as { status: BookingStatus; n: number }[];
  const bookingsBySport = db
    .prepare("SELECT sport_slug, COUNT(*) AS n FROM bookings GROUP BY sport_slug ORDER BY n DESC")
    .all() as { sport_slug: string; n: number }[];
  const bookingsByCity = db
    .prepare(
      `SELECT c.city, COUNT(*) AS n FROM bookings b JOIN coaches c ON c.user_id = b.coach_id
       GROUP BY c.city ORDER BY n DESC`,
    )
    .all() as { city: string; n: number }[];
  const users = db.prepare("SELECT role, COUNT(*) AS n FROM users GROUP BY role").all() as { role: string; n: number }[];
  const reviews = db.prepare("SELECT COUNT(*) AS n, AVG(rating) AS avg FROM reviews").get() as {
    n: number;
    avg: number | null;
  };

  return {
    coaches: {
      total: coaches.length,
      pending: count(coaches, (c) => c.approval_status === "pending"),
      approved: approved.length,
      rejected: count(coaches, (c) => c.approval_status === "rejected"),
      visible: count(approved, live),
    },
    subscriptions: {
      trialing: count(coaches, (c) => c.sub_state === "trialing"),
      monthly: payingMonthly,
      yearly: payingYearly,
      cancelled: count(coaches, (c) => c.sub_state === "cancelled"),
      expired: count(coaches, (c) => c.sub_state === "expired"),
      none: count(coaches, (c) => c.sub_state === "none"),
    },
    mrr: payingMonthly * PLAN_PRICES.monthly + (payingYearly * PLAN_PRICES.yearly) / 12,
    bookingsByStatus,
    bookingsBySport,
    bookingsByCity,
    users,
    reviews,
  };
}
