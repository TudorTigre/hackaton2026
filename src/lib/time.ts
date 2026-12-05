// Time helpers. All times in the app are "wall clock" times in Romania,
// stored as text: "YYYY-MM-DDTHH:MM". Text in this shape sorts correctly,
// so comparing two times is a plain string comparison.

export const TIME_ZONE = "Europe/Bucharest";

const pad = (n: number) => String(n).padStart(2, "0");

/** The current wall-clock time in Romania, e.g. "2026-12-05T14:07". */
export function nowLocal(): string {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date());
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "00";
  return `${get("year")}-${get("month")}-${get("day")}T${get("hour")}:${get("minute")}`;
}

export function todayLocal(): string {
  return nowLocal().slice(0, 10);
}

function toUtcDate(date: string): Date {
  const [y, m, d] = date.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}

function fromUtcDate(d: Date): string {
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
}

/** "2026-12-05" + 3 days -> "2026-12-08". */
export function addDays(date: string, days: number): string {
  const d = toUtcDate(date);
  d.setUTCDate(d.getUTCDate() + days);
  return fromUtcDate(d);
}

/** Adds whole months, keeping the time part. Clamps to the month's last day. */
export function addMonths(dateTime: string, months: number): string {
  const [date, time = "00:00"] = dateTime.split("T");
  const [y, m, d] = date.split("-").map(Number);
  const target = new Date(Date.UTC(y, m - 1 + months, 1));
  const lastDay = new Date(Date.UTC(target.getUTCFullYear(), target.getUTCMonth() + 1, 0)).getUTCDate();
  target.setUTCDate(Math.min(d, lastDay));
  return `${fromUtcDate(target)}T${time}`;
}

export function addDaysDateTime(dateTime: string, days: number): string {
  const [date, time = "00:00"] = dateTime.split("T");
  return `${addDays(date, days)}T${time}`;
}

/** ISO weekday: 1 = Monday ... 7 = Sunday. */
export function isoWeekday(date: string): number {
  const day = toUtcDate(date).getUTCDay();
  return day === 0 ? 7 : day;
}

export function toMinutes(hhmm: string): number {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

export function fromMinutes(total: number): string {
  return `${pad(Math.floor(total / 60))}:${pad(total % 60)}`;
}

/** Adds minutes to a wall-clock date-time. */
export function addMinutes(dateTime: string, minutes: number): string {
  const [date, time] = dateTime.split("T");
  const total = toMinutes(time) + minutes;
  const dayShift = Math.floor(total / 1440);
  return `${addDays(date, dayShift)}T${fromMinutes(((total % 1440) + 1440) % 1440)}`;
}

const WEEKDAYS_SHORT = ["", "Lun", "Mar", "Mie", "Joi", "Vin", "Sâm", "Dum"];
export const WEEKDAYS_LONG = ["", "Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"];
const MONTHS = ["ian", "feb", "mar", "apr", "mai", "iun", "iul", "aug", "sep", "oct", "nov", "dec"];
const MONTHS_LONG = [
  "ianuarie", "februarie", "martie", "aprilie", "mai", "iunie",
  "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie",
];

export function weekdayShort(date: string): string {
  return WEEKDAYS_SHORT[isoWeekday(date)];
}

/** "2026-12-08" -> "8 dec" */
export function formatDayMonth(date: string): string {
  const [, m, d] = date.split("-").map(Number);
  return `${d} ${MONTHS[m - 1]}`;
}

/** "2026-12-08" -> "8 decembrie 2026" */
export function formatDateLong(date: string): string {
  const [y, m, d] = date.split("-").map(Number);
  return `${d} ${MONTHS_LONG[m - 1]} ${y}`;
}

/** "2026-12-08T18:00" -> "Lun 8 dec 2026, 18:00" */
export function formatDateTime(dateTime: string): string {
  const [date, time] = dateTime.split("T");
  return `${weekdayShort(date)} ${formatDayMonth(date)} ${date.slice(0, 4)}, ${time}`;
}

/** Month and year, e.g. "noiembrie 2026". */
export function formatMonthYear(dateTime: string): string {
  const [y, m] = dateTime.slice(0, 7).split("-").map(Number);
  return `${MONTHS_LONG[m - 1]} ${y}`;
}
