"use server";

import { refresh } from "next/cache";
import { requireUser } from "@/lib/auth";
import { getDb } from "@/lib/db";
import { nowLocal } from "@/lib/time";

export async function approveCoach(fd: FormData) {
  await requireUser("admin");
  getDb()
    .prepare("UPDATE coaches SET approval_status = 'approved', approved_at = ?, rejection_reason = NULL WHERE user_id = ?")
    .run(nowLocal(), Number(fd.get("id")));
  refresh();
}

export async function rejectCoach(fd: FormData) {
  await requireUser("admin");
  const reason = String(fd.get("reason") ?? "").trim() || "Profilul nu îndeplinește condițiile.";
  getDb()
    .prepare("UPDATE coaches SET approval_status = 'rejected', approved_at = NULL, rejection_reason = ? WHERE user_id = ?")
    .run(reason.slice(0, 500), Number(fd.get("id")));
  refresh();
}
