"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { requireUser } from "@/lib/auth";
import { getDb, transaction } from "@/lib/db";
import { getBooking, getCoach, getCoachDays, isCoachVisible } from "@/lib/data";
import { slotEnd } from "@/lib/slots";
import { addMinutes, nowLocal } from "@/lib/time";
import type { FormState } from "./types";

const str = (fd: FormData, key: string) => String(fd.get(key) ?? "").trim();

export async function createBooking(_prev: FormState, fd: FormData): Promise<FormState> {
  const user = await requireUser("athlete");
  const coachId = Number(fd.get("coach_id"));
  const startsAt = str(fd, "starts_at");
  const sport = str(fd, "sport");
  const note = str(fd, "note").slice(0, 500);

  if (!startsAt) return { error: "Alege ziua și ora." };
  if (fd.get("agree") !== "on") return { error: "Confirmă că ai citit termenii de anulare." };

  const coach = getCoach(coachId);
  if (!coach || !isCoachVisible(coachId)) return { error: "Acest antrenor nu primește rezervări acum." };
  if (!coach.sports.includes(sport)) return { error: "Alege un sport pe care îl antrenează." };

  const db = getDb();
  let bookingId: number;
  try {
    bookingId = transaction(db, () => {
      // Checked inside the transaction so two athletes cannot take the same slot.
      const free = getCoachDays(coachId, coach.session_minutes).some((d) =>
        d.slots.some((s) => s.startsAt === startsAt && !s.taken),
      );
      if (!free) throw new Error("slot");
      return Number(
        db
          .prepare(
            `INSERT INTO bookings (athlete_id, coach_id, sport_slug, starts_at, ends_at, note, status, price_eur, created_at)
             VALUES (?, ?, ?, ?, ?, ?, 'requested', ?, ?)`,
          )
          .run(user.id, coachId, sport, startsAt, slotEnd(startsAt, coach.session_minutes), note, coach.price_eur, nowLocal())
          .lastInsertRowid,
      );
    });
  } catch {
    return { error: "Ora aleasă nu mai este liberă. Alege alta." };
  }
  redirect(`/rezervari/${bookingId}?trimis=1`);
}

/** Loads a booking the current user takes part in. */
async function ownBooking(id: number) {
  const user = await requireUser("athlete", "coach");
  const booking = getBooking(id);
  if (!booking || (booking.athlete_id !== user.id && booking.coach_id !== user.id)) {
    throw new Error("Nu ai acces la această rezervare.");
  }
  return { user, booking, isCoach: booking.coach_id === user.id };
}

export async function decideBooking(fd: FormData) {
  const { booking, isCoach } = await ownBooking(Number(fd.get("id")));
  const decision = String(fd.get("decision"));
  if (!isCoach || booking.status !== "requested") return;
  if (decision !== "confirmed" && decision !== "declined") return;
  getDb().prepare("UPDATE bookings SET status = ?, decided_at = ? WHERE id = ?").run(decision, nowLocal(), booking.id);
  refresh();
}

export async function cancelBooking(fd: FormData) {
  const { booking, isCoach } = await ownBooking(Number(fd.get("id")));
  if (booking.status !== "requested" && booking.status !== "confirmed") return;
  if (booking.starts_at <= nowLocal()) return;
  getDb()
    .prepare("UPDATE bookings SET status = 'cancelled', cancelled_by = ?, decided_at = ? WHERE id = ?")
    .run(isCoach ? "coach" : "athlete", nowLocal(), booking.id);
  refresh();
}

export async function completeBooking(fd: FormData) {
  const { booking, isCoach } = await ownBooking(Number(fd.get("id")));
  if (!isCoach || booking.status !== "confirmed" || booking.ends_at > nowLocal()) return;
  getDb().prepare("UPDATE bookings SET status = 'completed', completed_at = ? WHERE id = ?").run(nowLocal(), booking.id);
  refresh();
}

/**
 * Demo helper (PLAN.md section 9, step 5): moves a confirmed session into the past,
 * so it can be marked completed without waiting.
 */
export async function simulateSessionEnd(fd: FormData) {
  const { booking, isCoach } = await ownBooking(Number(fd.get("id")));
  if (!isCoach || booking.status !== "confirmed") return;
  const length = Number(booking.ends_at.slice(11, 13)) * 60 + Number(booking.ends_at.slice(14)) -
    (Number(booking.starts_at.slice(11, 13)) * 60 + Number(booking.starts_at.slice(14)));
  const end = addMinutes(nowLocal(), -1);
  getDb().prepare("UPDATE bookings SET starts_at = ?, ends_at = ? WHERE id = ?").run(
    addMinutes(end, -Math.max(length, 15)), end, booking.id,
  );
  refresh();
}

export async function sendMessage(_prev: FormState, fd: FormData): Promise<FormState> {
  const { user, booking } = await ownBooking(Number(fd.get("id")));
  const body = str(fd, "body");
  if (!body) return { error: "Scrie un mesaj." };
  if (body.length > 1000) return { error: "Mesajul este prea lung (maxim 1000 de caractere)." };
  if (booking.status === "declined") return { error: "Cererea a fost refuzată; chat-ul este închis." };
  getDb()
    .prepare("INSERT INTO messages (booking_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)")
    .run(booking.id, user.id, body, nowLocal());
  refresh();
  return { ok: "sent" };
}

export async function submitReview(_prev: FormState, fd: FormData): Promise<FormState> {
  const { user, booking } = await ownBooking(Number(fd.get("id")));
  const rating = Number(fd.get("rating"));
  const comment = str(fd, "comment").slice(0, 1000);

  // Rule: reviews only after a completed session, by the athlete, once per booking.
  if (booking.athlete_id !== user.id) return { error: "Doar sportivul poate lăsa o recenzie." };
  if (booking.status !== "completed") return { error: "Poți lăsa o recenzie doar după o ședință finalizată." };
  if (booking.has_review) return { error: "Ai lăsat deja o recenzie pentru această ședință." };
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) return { error: "Alege o notă de la 1 la 5 stele." };

  try {
    getDb()
      .prepare("INSERT INTO reviews (booking_id, athlete_id, coach_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)")
      .run(booking.id, user.id, booking.coach_id, rating, comment, nowLocal());
  } catch {
    return { error: "Ai lăsat deja o recenzie pentru această ședință." };
  }
  refresh();
  return { ok: "Mulțumim! Recenzia ta apare pe profilul antrenorului." };
}
