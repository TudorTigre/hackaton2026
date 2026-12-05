import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { BookingStatusBadge } from "@/components/BookingStatus";
import { Card, Loading, PageShell, btn, sportName } from "@/components/ui";
import { decideBooking } from "@/lib/actions/booking";
import { requireUser } from "@/lib/auth";
import { getBookingsFor, type BookingRow } from "@/lib/data";
import { formatDateTime, nowLocal } from "@/lib/time";

export const metadata: Metadata = { title: "Rezervări" };

function Row({ b, isCoach }: { b: BookingRow; isCoach: boolean }) {
  const other = isCoach ? b.athlete_name : b.coach_name;
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 py-3 first:border-t-0">
      <div className="min-w-0">
        <p className="font-semibold text-slate-900">
          {formatDateTime(b.starts_at)} · {sportName(b.sport_slug)}
        </p>
        <p className="text-sm text-slate-600">
          {isCoach ? "Sportiv" : "Antrenor"}: {other} · €{b.price_eur}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <BookingStatusBadge status={b.status} />
        {isCoach && b.status === "requested" && (
          <>
            <form action={decideBooking}>
              <input type="hidden" name="id" value={b.id} />
              <input type="hidden" name="decision" value="confirmed" />
              <button type="submit" className={btn.primary}>Confirmă</button>
            </form>
            <form action={decideBooking}>
              <input type="hidden" name="id" value={b.id} />
              <input type="hidden" name="decision" value="declined" />
              <button type="submit" className={btn.secondary}>Refuză</button>
            </form>
          </>
        )}
        {!isCoach && b.status === "completed" && !b.has_review && (
          <Link href={`/rezervari/${b.id}#recenzie`} className={btn.soft}>Lasă o recenzie</Link>
        )}
        <Link href={`/rezervari/${b.id}`} className={btn.secondary}>
          Detalii și chat<span className="sr-only"> pentru {formatDateTime(b.starts_at)}</span>
        </Link>
      </div>
    </li>
  );
}

function Section({ title, items, isCoach, empty }: { title: string; items: BookingRow[]; isCoach: boolean; empty: string }) {
  return (
    <Card>
      <h2 className="text-xl font-bold text-slate-900">{title}</h2>
      {items.length === 0 ? <p className="mt-2 text-slate-600">{empty}</p> : <ul className="mt-2">{items.map((b) => <Row key={b.id} b={b} isCoach={isCoach} />)}</ul>}
    </Card>
  );
}

async function Content() {
  const user = await requireUser("athlete", "coach");
  const isCoach = user.role === "coach";
  const all = getBookingsFor(user.id, isCoach ? "coach" : "athlete");
  const now = nowLocal();
  const open = (b: BookingRow) => (b.status === "requested" || b.status === "confirmed") && b.ends_at > now;
  const requests = all.filter((b) => b.status === "requested" && open(b));
  const upcoming = all.filter((b) => open(b) && !(isCoach && b.status === "requested"));
  const past = all.filter((b) => !open(b)).reverse();

  return (
    <div className="flex flex-col gap-6">
      {isCoach && <Section title={`Cereri noi (${requests.length})`} items={requests} isCoach empty="Nicio cerere nouă." />}
      <Section title="Urmează" items={upcoming} isCoach={isCoach} empty={isCoach ? "Nicio ședință programată." : "Nu ai ședințe programate."} />
      <Section title="Trecute și închise" items={past} isCoach={isCoach} empty="Nimic aici încă." />
      {!isCoach && all.length === 0 && (
        <Link href="/antrenori" className={`${btn.primary} self-start`}>Găsește un antrenor</Link>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <PageShell>
      <h1 className="text-3xl font-bold text-slate-900">Rezervări</h1>
      <div className="mt-6 max-w-4xl">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </PageShell>
  );
}
