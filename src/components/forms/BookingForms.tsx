"use client";

import { useActionState, useEffect, useRef, useState } from "react";
import { sendMessage, submitReview } from "@/lib/actions/booking";
import { FormMessage, btn, input } from "@/components/ui";

export function ChatForm({ bookingId }: { bookingId: number }) {
  const [state, action, pending] = useActionState(sendMessage, undefined);
  const ref = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (state?.ok) ref.current?.reset();
  }, [state]);
  return (
    <form ref={ref} action={action} className="flex flex-col gap-2">
      <input type="hidden" name="id" value={bookingId} />
      <label htmlFor="body" className="sr-only">Mesaj</label>
      <div className="flex gap-2">
        <input id="body" name="body" required maxLength={1000} autoComplete="off" placeholder="Scrie un mesaj…" className={input} />
        <button type="submit" disabled={pending} className={btn.primary}>Trimite</button>
      </div>
      <FormMessage state={state} />
    </form>
  );
}

export function ReviewForm({ bookingId }: { bookingId: number }) {
  const [state, action, pending] = useActionState(submitReview, undefined);
  const [rating, setRating] = useState(0);
  return (
    <form action={action} className="flex flex-col gap-3">
      <input type="hidden" name="id" value={bookingId} />
      <fieldset>
        <legend className="mb-1.5 text-sm font-semibold">Nota ta</legend>
        <div className="flex gap-1">
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n} className="cursor-pointer">
              <input type="radio" name="rating" value={n} className="peer sr-only" onChange={() => setRating(n)} required />
              <span
                aria-hidden="true"
                className={`flex h-11 w-11 items-center justify-center rounded-lg text-3xl peer-focus-visible:ring-2 peer-focus-visible:ring-emerald-600 ${n <= rating ? "text-amber-600" : "text-slate-300"}`}
              >
                ★
              </span>
              <span className="sr-only">{n} {n === 1 ? "stea" : "stele"}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <label className="flex flex-col gap-1.5 text-sm font-semibold">
        Comentariu (opțional)
        <textarea name="comment" rows={3} maxLength={1000} className={`${input} py-2 font-normal`} />
      </label>
      <FormMessage state={state} />
      <button type="submit" disabled={pending || rating === 0} className={`${btn.primary} self-start`}>Trimite recenzia</button>
    </form>
  );
}
