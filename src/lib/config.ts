// Settings that are easy to change in one place (PLAN.md).

/** Free trial length for new coaches, in days. Open decision: is 30 right? */
export const TRIAL_DAYS = 30;

/** Simulated subscription prices, in EUR. No money moves in the app. */
export const PLAN_PRICES = {
  monthly: 19,
  yearly: 190,
} as const;

/** Cities available at launch. Open decision: which city comes first? */
export const CITIES = ["București", "Cluj-Napoca"] as const;

/** How many days ahead an athlete can book. */
export const BOOKING_DAYS_AHEAD = 14;

/** Session lengths a coach can choose, in minutes. */
export const SESSION_LENGTHS = [45, 60, 90] as const;
