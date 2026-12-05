"use client";

import { useActionState, useState } from "react";
import { createBooking } from "@/lib/actions/booking";
import { FormMessage, btn, input } from "@/components/ui";
import type { Day } from "@/lib/slots";
import { addMinutes, formatDateTime } from "@/lib/time";

type Coach = {
  id: number;
  name: string;
  venue: string;
  price: number;
  minutes: number;
  terms: string;
  sports: { slug: string; name: string }[];
};

const card = "rounded-2xl border border-slate-200 bg-white p-6";

export function BookingForm({ coach, days }: { coach: Coach; days: Day[] }) {
  const [state, action, pending] = useActionState(createBooking, undefined);
  const firstOpen = Math.max(0, days.findIndex((d) => d.freeCount > 0));
  const [dayIndex, setDayIndex] = useState(firstOpen);
  const [slot, setSlot] = useState<string | null>(null);
  const [sport, setSport] = useState(coach.sports[0]?.slug ?? "");
  const [agreed, setAgreed] = useState(false);

  const day = days[dayIndex];
  const ready = !!slot && agreed && !!sport;
  const terms = coach.terms.split("\n").map((t) => t.trim()).filter(Boolean);

  return (
    <form action={action} className="flex flex-wrap items-start gap-6">
      <input type="hidden" name="coach_id" value={coach.id} />
      <input type="hidden" name="starts_at" value={slot ?? ""} />

      <div className="flex min-w-0 flex-[999_1_560px] flex-col gap-5">
        {coach.sports.length > 1 && (
          <section className={card}>
            <h2 className="mb-3 text-lg font-bold">Sport</h2>
            <div className="flex flex-wrap gap-2">
              {coach.sports.map((s) => (
                <label key={s.slug} className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-slate-300 px-3 has-checked:border-emerald-700 has-checked:bg-emerald-50">
                  <input type="radio" name="sport" value={s.slug} checked={sport === s.slug} onChange={() => setSport(s.slug)} className="accent-emerald-700" />
                  {s.name}
                </label>
              ))}
            </div>
          </section>
        )}
        {coach.sports.length === 1 && <input type="hidden" name="sport" value={sport} />}

        <section className={card}>
          <h2 className="mb-3 text-lg font-bold">1. Ziua</h2>
          <div className="grid grid-cols-[repeat(auto-fill,minmax(76px,1fr))] gap-2">
            {days.map((d, i) => {
              const selected = i === dayIndex;
              const full = d.freeCount === 0;
              return (
                <button
                  key={d.date}
                  type="button"
                  disabled={full}
                  aria-pressed={selected}
                  onClick={() => {
                    setDayIndex(i);
                    setSlot(null);
                  }}
                  className={`min-h-18 rounded-lg border px-1 py-1.5 text-center ${
                    selected
                      ? "border-emerald-700 bg-emerald-700 text-white"
                      : full
                        ? "cursor-not-allowed border-slate-200 bg-slate-100 text-slate-500"
                        : "border-slate-300 bg-white hover:border-emerald-600"
                  }`}
                >
                  <span className="block text-xs">{d.dow}</span>
                  <span className="block font-bold">{d.label}</span>
                  <span className="block text-[11px]">{full ? "indisponibil" : `${d.freeCount} libere`}</span>
                </button>
              );
            })}
          </div>
        </section>

        <section className={card}>
          <h2 className="text-lg font-bold">2. Ora</h2>
          <p className="mb-3 mt-1 text-sm text-slate-600">
            Ședințe de {coach.minutes} de minute, din programul antrenorului. Orele deja rezervate nu se pot alege.
          </p>
          {!day || day.slots.length === 0 ? (
            <p className="text-slate-600">Nicio oră în această zi.</p>
          ) : (
            <div className="grid grid-cols-[repeat(auto-fill,minmax(100px,1fr))] gap-2">
              {day.slots.map((s) => {
                const selected = slot === s.startsAt;
                return (
                  <button
                    key={s.startsAt}
                    type="button"
                    disabled={s.taken}
                    aria-pressed={selected}
                    onClick={() => setSlot(s.startsAt)}
                    className={`min-h-11 rounded-lg border text-sm ${
                      selected
                        ? "border-emerald-700 bg-emerald-700 font-semibold text-white"
                        : s.taken
                          ? "cursor-not-allowed border-dashed border-slate-300 bg-slate-100 text-slate-500 line-through"
                          : "border-slate-300 bg-white hover:border-emerald-600"
                    }`}
                  >
                    {s.label}
                    {s.taken && <span className="sr-only"> (ocupat)</span>}
                  </button>
                );
              })}
            </div>
          )}
        </section>

        <section className={card}>
          <h2 className="mb-3 text-lg font-bold">3. Mesaj pentru antrenor (opțional)</h2>
          <label htmlFor="note" className="mb-1.5 block text-sm font-semibold">Ce vrei să lucrezi?</label>
          <textarea id="note" name="note" rows={3} maxLength={500} placeholder="ex. Sunt începător, vreau să lucrez la rever." className={`${input} py-2`} />
        </section>
      </div>

      <aside aria-label="Rezumat" className={`${card} flex flex-[1_1_300px] flex-col gap-4 sm:max-w-sm`}>
        <h2 className="text-lg font-bold">Rezumat</h2>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
          <dt className="text-slate-600">Antrenor</dt>
          <dd className="font-semibold">{coach.name}</dd>
          <dt className="text-slate-600">Sport</dt>
          <dd className="font-semibold">{coach.sports.find((s) => s.slug === sport)?.name}</dd>
          <dt className="text-slate-600">Când</dt>
          <dd className="font-semibold">{slot ? `${formatDateTime(slot)}–${addMinutes(slot, coach.minutes).slice(11)}` : "Alege o oră"}</dd>
          <dt className="text-slate-600">Unde</dt>
          <dd className="font-semibold">{coach.venue || "Stabilit cu antrenorul"}</dd>
          <dt className="text-slate-600">Preț</dt>
          <dd className="font-semibold">€{coach.price}, plătit direct antrenorului</dd>
        </dl>
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-slate-800">
          <strong>Anulare și rambursare:</strong>
          <ul className="mt-1 list-disc pl-5">
            {terms.map((t) => <li key={t}>{t}</li>)}
          </ul>
        </div>
        <label className="flex min-h-11 items-start gap-2.5 text-sm">
          <input type="checkbox" name="agree" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} className="mt-0.5 h-5 w-5 shrink-0 accent-emerald-700" />
          Am citit termenii de anulare ai antrenorului.
        </label>
        <FormMessage state={state} />
        <button type="submit" disabled={!ready || pending} className={btn.primary}>
          {pending ? "Se trimite…" : "Trimite cererea"}
        </button>
      </aside>
    </form>
  );
}
