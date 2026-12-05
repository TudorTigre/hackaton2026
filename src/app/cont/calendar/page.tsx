import type { Metadata } from "next";
import { Suspense } from "react";
import { HoursForm } from "@/components/forms/CoachForms";
import { Card, Loading, PageShell } from "@/components/ui";
import { removeHours } from "@/lib/actions/coach";
import { requireUser } from "@/lib/auth";
import { getAvailability, getCoach } from "@/lib/data";
import { WEEKDAYS_LONG } from "@/lib/time";
import { BOOKING_DAYS_AHEAD } from "@/lib/config";

export const metadata: Metadata = { title: "Calendar" };

async function Content() {
  const user = await requireUser("coach");
  const coach = getCoach(user.id)!;
  const hours = getAvailability(user.id);
  return (
    <div className="flex flex-col gap-6">
      <Card>
        <h2 className="text-lg font-bold text-slate-900">Adaugă un interval</h2>
        <p className="mb-4 mt-1 text-sm text-slate-600">
          Sportivii văd ore libere de {coach.session_minutes} de minute în aceste intervale, pentru următoarele {BOOKING_DAYS_AHEAD} zile.
        </p>
        <HoursForm />
      </Card>
      <Card>
        <h2 className="text-lg font-bold text-slate-900">Programul tău săptămânal</h2>
        {hours.length === 0 ? (
          <p className="mt-3 text-slate-600">Nu ai adăugat încă niciun interval.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100">
            {hours.map((h) => (
              <li key={h.id} className="flex items-center justify-between gap-3 py-2">
                <span>
                  <span className="inline-block w-24 font-semibold">{WEEKDAYS_LONG[h.weekday]}</span>
                  {h.start_time}–{h.end_time}
                </span>
                <form action={removeHours}>
                  <input type="hidden" name="id" value={h.id} />
                  <button type="submit" className="min-h-11 rounded-lg px-3 text-sm font-semibold text-red-700 hover:bg-red-50">
                    Șterge
                  </button>
                </form>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

export default function Page() {
  return (
    <PageShell>
      <h1 className="text-3xl font-bold text-slate-900">Calendar</h1>
      <p className="mt-2 text-slate-600">Orele în care primești rezervări, în fiecare săptămână.</p>
      <div className="mt-6 max-w-3xl">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </PageShell>
  );
}
