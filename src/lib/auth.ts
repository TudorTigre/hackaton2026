import "server-only";
import { randomBytes } from "node:crypto";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { connection } from "next/server";
import { cache } from "react";
import { getDb } from "@/lib/db";
import { addDaysDateTime, nowLocal } from "@/lib/time";

export type Role = "athlete" | "coach" | "admin";
export type User = { id: number; email: string; role: Role; full_name: string };

export const SESSION_COOKIE = "sid";
const SESSION_DAYS = 30;

/** The logged-in user, or null. Reads the session cookie, so call it inside <Suspense>. */
export const getCurrentUser = cache(async (): Promise<User | null> => {
  // Everything after this reads the database and the clock, so it must run at request time.
  await connection();
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;
  const row = getDb()
    .prepare(
      `SELECT u.id, u.email, u.role, u.full_name FROM sessions s
       JOIN users u ON u.id = s.user_id
       WHERE s.token = ? AND s.expires_at > ?`,
    )
    .get(token, nowLocal()) as User | undefined;
  return row ?? null;
});

/** The logged-in user with one of the given roles. Otherwise sends them to login or home. */
export async function requireUser(...roles: Role[]): Promise<User> {
  const user = await getCurrentUser();
  if (!user) redirect("/login");
  if (roles.length > 0 && !roles.includes(user.role)) redirect("/");
  return user;
}

/** Starts a session for the user. Only call from a Server Action. */
export async function startSession(userId: number) {
  const token = randomBytes(32).toString("hex");
  getDb()
    .prepare("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)")
    .run(token, userId, addDaysDateTime(nowLocal(), SESSION_DAYS));
  (await cookies()).set(SESSION_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: SESSION_DAYS * 24 * 60 * 60,
  });
}

/** Ends the current session. Only call from a Server Action. */
export async function endSession() {
  const store = await cookies();
  const token = store.get(SESSION_COOKIE)?.value;
  if (token) getDb().prepare("DELETE FROM sessions WHERE token = ?").run(token);
  store.delete(SESSION_COOKIE);
}

export function homeFor(role: Role): string {
  if (role === "admin") return "/admin";
  if (role === "coach") return "/cont/profil";
  return "/antrenori";
}
