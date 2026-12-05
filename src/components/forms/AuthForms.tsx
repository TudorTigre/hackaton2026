"use client";

import Link from "next/link";
import { useActionState } from "react";
import { login, signup } from "@/lib/actions/auth";
import { FormMessage, btn, input, label } from "@/components/ui";

export function LoginForm() {
  const [state, action, pending] = useActionState(login, undefined);
  return (
    <form action={action} className="flex flex-col gap-4">
      <FormMessage state={state} />
      <label className={label}>
        Email
        <input name="email" type="email" autoComplete="email" required className={input} />
      </label>
      <label className={label}>
        Parolă
        <input name="password" type="password" autoComplete="current-password" required className={input} />
      </label>
      <button type="submit" disabled={pending} className={btn.primary}>
        {pending ? "Se verifică…" : "Intră în cont"}
      </button>
      <p className="text-sm text-slate-600">
        Nu ai cont? <Link href="/signup" className="font-semibold text-emerald-800 underline">Creează unul</Link>
      </p>
    </form>
  );
}

export function SignupForm({ defaultRole }: { defaultRole: "athlete" | "coach" }) {
  const [state, action, pending] = useActionState(signup, undefined);
  return (
    <form action={action} className="flex flex-col gap-4">
      <FormMessage state={state} />
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1.5 text-sm font-semibold text-slate-800">Cont de</legend>
        <div className="grid grid-cols-2 gap-2">
          {[
            { value: "athlete", title: "Sportiv", text: "Caut un antrenor" },
            { value: "coach", title: "Antrenor", text: "Vreau să fiu găsit" },
          ].map((o) => (
            <label
              key={o.value}
              className="flex cursor-pointer gap-2 rounded-lg border border-slate-300 p-3 has-checked:border-emerald-700 has-checked:bg-emerald-50"
            >
              <input type="radio" name="role" value={o.value} defaultChecked={o.value === defaultRole} className="mt-1 accent-emerald-700" />
              <span>
                <span className="block font-semibold">{o.title}</span>
                <span className="block text-sm text-slate-600">{o.text}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <label className={label}>
        Nume complet
        <input name="full_name" autoComplete="name" required className={input} />
      </label>
      <label className={label}>
        Email
        <input name="email" type="email" autoComplete="email" required className={input} />
      </label>
      <label className={label}>
        Parolă (minim 8 caractere)
        <input name="password" type="password" autoComplete="new-password" minLength={8} required className={input} />
      </label>
      <button type="submit" disabled={pending} className={btn.primary}>
        {pending ? "Se creează…" : "Creează contul"}
      </button>
      <p className="text-sm text-slate-600">
        Ai deja cont? <Link href="/login" className="font-semibold text-emerald-800 underline">Intră în cont</Link>
      </p>
    </form>
  );
}
