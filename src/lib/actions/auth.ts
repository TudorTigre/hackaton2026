"use server";

import { redirect } from "next/navigation";
import { endSession, homeFor, startSession, type Role } from "@/lib/auth";
import { getDb } from "@/lib/db";
import { hashPassword, verifyPassword } from "@/lib/password";
import { nowLocal } from "@/lib/time";
import type { FormState } from "./types";

const str = (fd: FormData, key: string) => String(fd.get(key) ?? "").trim();

export async function signup(_prev: FormState, fd: FormData): Promise<FormState> {
  const fullName = str(fd, "full_name");
  const email = str(fd, "email").toLowerCase();
  const password = String(fd.get("password") ?? "");
  const role = str(fd, "role") as Role;

  if (fullName.length < 3) return { error: "Scrie numele complet." };
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { error: "Adresa de email nu este validă." };
  if (password.length < 8) return { error: "Parola trebuie să aibă cel puțin 8 caractere." };
  if (role !== "athlete" && role !== "coach") return { error: "Alege dacă ești sportiv sau antrenor." };

  const db = getDb();
  if (db.prepare("SELECT 1 FROM users WHERE email = ?").get(email)) {
    return { error: "Există deja un cont cu acest email." };
  }
  const id = Number(
    db
      .prepare("INSERT INTO users (email, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)")
      .run(email, hashPassword(password), role, fullName, nowLocal()).lastInsertRowid,
  );
  if (role === "coach") db.prepare("INSERT INTO coaches (user_id) VALUES (?)").run(id);

  await startSession(id);
  redirect(homeFor(role));
}

export async function login(_prev: FormState, fd: FormData): Promise<FormState> {
  const email = str(fd, "email").toLowerCase();
  const password = String(fd.get("password") ?? "");
  const user = getDb()
    .prepare("SELECT id, role, password_hash FROM users WHERE email = ?")
    .get(email) as { id: number; role: Role; password_hash: string } | undefined;

  if (!user || !verifyPassword(password, user.password_hash)) {
    return { error: "Email sau parolă greșită." };
  }
  await startSession(user.id);
  redirect(homeFor(user.role));
}

export async function logout() {
  await endSession();
  redirect("/");
}
