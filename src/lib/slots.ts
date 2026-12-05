import { addDays, addMinutes, formatDayMonth, fromMinutes, isoWeekday, toMinutes, weekdayShort } from "@/lib/time";

// Turns a coach's weekly hours into bookable slots (PLAN.md section 3, Booking).
// Pure function, with no database, so it is easy to test.

export type WeeklyHours = { weekday: number; start_time: string; end_time: string };
export type Slot = { startsAt: string; label: string; taken: boolean };
export type Day = { date: string; dow: string; label: string; slots: Slot[]; freeCount: number };

export function buildDays(opts: {
  hours: WeeklyHours[];
  sessionMinutes: number;
  /** Start times of bookings that are requested or confirmed. */
  takenStarts: Set<string>;
  /** The current wall-clock time; slots that start before it are left out. */
  now: string;
  days: number;
}): Day[] {
  const { hours, sessionMinutes, takenStarts, now, days } = opts;
  const today = now.slice(0, 10);
  const result: Day[] = [];

  for (let i = 0; i < days; i++) {
    const date = addDays(today, i);
    const weekday = isoWeekday(date);
    const starts = new Set<string>();
    for (const h of hours.filter((x) => x.weekday === weekday)) {
      const end = toMinutes(h.end_time);
      for (let t = toMinutes(h.start_time); t + sessionMinutes <= end; t += sessionMinutes) {
        starts.add(fromMinutes(t));
      }
    }
    const slots = [...starts]
      .sort()
      .map((time) => `${date}T${time}`)
      .filter((startsAt) => startsAt > now)
      .map((startsAt) => ({ startsAt, label: startsAt.slice(11), taken: takenStarts.has(startsAt) }));

    result.push({
      date,
      dow: weekdayShort(date),
      label: formatDayMonth(date),
      slots,
      freeCount: slots.filter((s) => !s.taken).length,
    });
  }
  return result;
}

/** Is this start time one of the coach's slots, and still free? */
export function isBookable(startsAt: string, opts: Parameters<typeof buildDays>[0]): boolean {
  const days = buildDays(opts);
  return days.some((d) => d.slots.some((s) => s.startsAt === startsAt && !s.taken));
}

export function slotEnd(startsAt: string, sessionMinutes: number): string {
  return addMinutes(startsAt, sessionMinutes);
}
