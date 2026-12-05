// Simulated subscription state (PLAN.md section 3). No payment provider.

export type SubscriptionRow = {
  id: number;
  coach_id: number;
  plan: "trial" | "monthly" | "yearly";
  status: "trialing" | "active" | "cancelled";
  started_at: string;
  current_period_end: string;
  cancelled_at: string | null;
};

export type SubscriptionState = "none" | "trialing" | "active" | "cancelled" | "expired";

/** What the subscription means right now. "cancelled" still counts as visible until the period ends. */
export function subscriptionState(sub: SubscriptionRow | null | undefined, now: string): SubscriptionState {
  if (!sub) return "none";
  if (sub.current_period_end <= now) return "expired";
  return sub.status;
}

export function isSubscriptionLive(state: SubscriptionState): boolean {
  return state === "trialing" || state === "active" || state === "cancelled";
}

export const PLAN_NAMES: Record<SubscriptionRow["plan"], string> = {
  trial: "Perioadă de probă",
  monthly: "Lunar",
  yearly: "Anual",
};

export const STATE_LABELS: Record<SubscriptionState, string> = {
  none: "Fără abonament",
  trialing: "Probă activă",
  active: "Activ",
  cancelled: "Anulat (activ până la final)",
  expired: "Expirat",
};

/**
 * SQL that picks each coach's latest subscription. Use as a join:
 *   LEFT JOIN (${LATEST_SUB_SQL}) s ON s.coach_id = c.user_id
 */
export const LATEST_SUB_SQL = `
  SELECT * FROM subscriptions s1
  WHERE s1.id = (SELECT MAX(s2.id) FROM subscriptions s2 WHERE s2.coach_id = s1.coach_id)
`;

/** SQL condition: the coach is shown publicly (approved and subscription live). Needs alias c and s, and ? = now. */
export const VISIBLE_SQL = `c.approval_status = 'approved' AND s.id IS NOT NULL AND s.current_period_end > ?`;
