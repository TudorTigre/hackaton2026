"use client";

import { useActionState } from "react";
import { addHours, saveProfile } from "@/lib/actions/coach";
import { FormMessage, btn, input, label } from "@/components/ui";
import { CITIES, SESSION_LENGTHS } from "@/lib/config";
import { SPORTS } from "@/lib/sports";
import { WEEKDAYS_LONG } from "@/lib/time";

type ProfileValues = {
  sports: string[];
  city: string;
  area: string;
  venue: string;
  level: string;
  travel_km: number;
  price_eur: number;
  session_minutes: number;
  bio: string;
  cancellation_terms: string;
};

export function ProfileForm({ values }: { values: ProfileValues }) {
  const [state, action, pending] = useActionState(saveProfile, undefined);
  return (
    <form action={action} className="flex flex-col gap-5">
      <fieldset>
        <legend className="mb-2 text-sm font-semibold text-slate-800">Sporturi</legend>
        <div className="flex flex-wrap gap-2">
          {SPORTS.map((s) => (
            <label key={s.slug} className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-slate-300 px-3 has-checked:border-emerald-700 has-checked:bg-emerald-50">
              <input type="checkbox" name="sports" value={s.slug} defaultChecked={values.sports.includes(s.slug)} className="accent-emerald-700" />
              {s.nameRo}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className={label}>
          Oraș
          <select name="city" defaultValue={values.city || CITIES[0]} className={input}>
            {CITIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label className={label}>
          Zonă / cartier
          <input name="area" defaultValue={values.area} placeholder="ex. Floreasca" className={input} />
        </label>
        <label className={label}>
          Locul antrenamentelor
          <input name="venue" defaultValue={values.venue} placeholder="ex. Baza Floreasca" className={input} />
        </label>
        <label className={label}>
          Mă deplasez până la (km)
          <input name="travel_km" type="number" min={0} max={100} defaultValue={values.travel_km} className={input} />
        </label>
        <label className={label}>
          Preț pe ședință (€)
          <input name="price_eur" type="number" min={1} max={1000} defaultValue={values.price_eur || ""} required className={input} />
        </label>
        <label className={label}>
          Durata ședinței
          <select name="session_minutes" defaultValue={values.session_minutes} className={input}>
            {SESSION_LENGTHS.map((m) => <option key={m} value={m}>{m} min</option>)}
          </select>
        </label>
        <label className={`${label} sm:col-span-2`}>
          Nivel (pentru cine sunt antrenamentele)
          <input name="level" defaultValue={values.level} placeholder="ex. Începători, amatori" className={input} />
        </label>
      </div>
      <label className={label}>
        Despre mine
        <textarea name="bio" rows={4} defaultValue={values.bio} required minLength={20} className={`${input} py-2`} />
      </label>
      <label className={label}>
        Termeni de anulare și rambursare
        <span className="text-sm font-normal text-slate-600">Sportivii îi văd înainte să rezerve. Câte o regulă pe rând.</span>
        <textarea
          name="cancellation_terms"
          rows={4}
          defaultValue={values.cancellation_terms}
          required
          placeholder={"Anulare gratuită cu cel puțin 24 de ore înainte.\nSub 24 de ore: se plătește 50% din ședință."}
          className={`${input} py-2`}
        />
      </label>
      <FormMessage state={state} />
      <button type="submit" disabled={pending} className={`${btn.primary} self-start`}>
        {pending ? "Se salvează…" : "Salvează profilul"}
      </button>
    </form>
  );
}

export function HoursForm() {
  const [state, action, pending] = useActionState(addHours, undefined);
  return (
    <form action={action} className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
        <label className={label}>
          Ziua
          <select name="weekday" className={input}>
            {WEEKDAYS_LONG.slice(1).map((d, i) => <option key={d} value={i + 1}>{d}</option>)}
          </select>
        </label>
        <label className={label}>
          De la
          <input name="start_time" type="time" step={900} defaultValue="17:00" required className={input} />
        </label>
        <label className={label}>
          Până la
          <input name="end_time" type="time" step={900} defaultValue="20:00" required className={input} />
        </label>
        <button type="submit" disabled={pending} className={btn.primary}>Adaugă</button>
      </div>
      <FormMessage state={state} />
    </form>
  );
}
