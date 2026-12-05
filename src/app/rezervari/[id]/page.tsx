import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { BookingStatusBadge } from "@/components/BookingStatus";
import { ChatForm, ReviewForm } from "@/components/forms/BookingForms";
import { Card, Loading, Notice, PageShell, Stars, btn, sportName } from "@/components/ui";
import { cancelBooking, completeBooking, decideBooking, simulateSessionEnd } from "@/lib/actions/booking";
import { requireUser } from "@/lib/auth";
import { getBooking, getMessages, getReviewForBooking } from "@/lib/data";
import { formatDateTime, nowLocal } from "@/lib/time";

export const metadata: Metadata = { title: "Rezervare" };

function ActionButton({ action, id, label, style, extra }: {
  action: (fd: FormData) => Promise<void>;
  id: number;
  label: string;
  style: string;
  extra?: [string, string];
}) {
  return (
    <form action={action}>
      <input type="hidden" name="id" value={id} />
      {extra && <input type="hidden" name={extra[0]} value={extra[1]} />}
      <button type="submit" className={style}>{label}</button>
    </form>
  );
}

async function Content({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const user = await requireUser("athlete", "coach");
  const id = Number((await params).id);
  const justSent = (await searchParams).trimis === "1";
  const b = Number.isInteger(id) ? getBooking(id) : null;
  // Only the athlete and the coach of a booking can see it and its chat.
  if (!b || (b.athlete_id !== user.id && b.coach_id !== user.id)) notFound();

  const isCoach = b.coach_id === user.id;
  const now = nowLocal();
  const ended = b.ends_at <= now;
  const canCancel = (b.status === "requested" || b.status === "confirmed") && b.starts_at > now;
  const messages = getMessages(b.id);
  const review = getReviewForBooking(b.id);
  const terms = b.cancellation_terms.split("\n").map((t) => t.trim()).filter(Boolean);

  return (
    <>
      <Link href="/rezervari" className="inline-flex min-h-11 items-center text-sm text-emerald-800 hover:underline">← Rezervări</Link>
      {justSent && b.status === "requested" && (
        <div className="mb-4">
          <Notice tone="ok"><strong>Cerere trimisă.</strong> Antrenorul o va confirma sau refuza. Între timp îi poți scrie mai jos.</Notice>
        </div>
      )}
      <div className="flex flex-wrap items-start gap-6">
        <div className="flex min-w-0 flex-[999_1_560px] flex-col gap-5">
          <Card className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900">{sportName(b.sport_slug)} · {formatDateTime(b.starts_at)}</h1>
              <BookingStatusBadge status={b.status} />
            </div>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
              <dt className="text-slate-600">Antrenor</dt>
              <dd className="font-semibold">
                {isCoach ? b.coach_name : <Link href={`/antrenori/${b.coach_id}`} className="text-emerald-800 underline">{b.coach_name}</Link>}
              </dd>
              <dt className="text-slate-600">Sportiv</dt><dd className="font-semibold">{b.athlete_name}</dd>
              <dt className="text-slate-600">Durată</dt><dd className="font-semibold">{b.starts_at.slice(11)}–{b.ends_at.slice(11)}</dd>
              <dt className="text-slate-600">Unde</dt><dd className="font-semibold">{b.venue || "Stabilit în chat"}</dd>
              <dt className="text-slate-600">Preț</dt><dd className="font-semibold">€{b.price_eur}, plătit direct antrenorului</dd>
              {b.note && (<><dt className="text-slate-600">Mesaj</dt><dd>{b.note}</dd></>)}
              {b.status === "cancelled" && b.cancelled_by && (
                <><dt className="text-slate-600">Anulată de</dt><dd>{b.cancelled_by === "coach" ? "antrenor" : "sportiv"}</dd></>
              )}
            </dl>
            <div className="flex flex-wrap gap-2">
              {isCoach && b.status === "requested" && (
                <>
                  <ActionButton action={decideBooking} id={b.id} label="Confirmă" style={btn.primary} extra={["decision", "confirmed"]} />
                  <ActionButton action={decideBooking} id={b.id} label="Refuză" style={btn.secondary} extra={["decision", "declined"]} />
                </>
              )}
              {isCoach && b.status === "confirmed" && ended && (
                <ActionButton action={completeBooking} id={b.id} label="Marchează ca finalizată" style={btn.primary} />
              )}
              {canCancel && <ActionButton action={cancelBooking} id={b.id} label="Anulează rezervarea" style={btn.danger} />}
            </div>
            {canCancel && terms.length > 0 && (
              <p className="text-sm text-slate-600"><strong>Termenii antrenorului:</strong> {terms.join(" ")}</p>
            )}
            {isCoach && b.status === "confirmed" && !ended && (
              <div className="rounded-lg border border-dashed border-slate-300 p-3 text-sm text-slate-600">
                <p className="mb-2"><strong>Demo:</strong> mută ședința în trecut ca s-o poți marca finalizată acum.</p>
                <ActionButton action={simulateSessionEnd} id={b.id} label="Simulare: încheie ședința acum" style={btn.secondary} />
              </div>
            )}
          </Card>

          {!isCoach && b.status === "completed" && (
            <section id="recenzie" className="scroll-mt-6">
              <Card>
                <h2 className="mb-3 text-xl font-bold text-slate-900">Recenzie</h2>
                {review ? (
                  <div>
                    <Stars value={review.rating} />
                    {review.comment && <p className="mt-1 text-slate-700">{review.comment}</p>}
                    <p className="mt-2 text-sm text-slate-600">Recenzia ta apare pe profilul antrenorului.</p>
                  </div>
                ) : (
                  <ReviewForm bookingId={b.id} />
                )}
              </Card>
            </section>
          )}
          {!isCoach && b.status !== "completed" && (
            <p className="text-sm text-slate-600">Poți lăsa o recenzie după ce antrenorul marchează ședința ca finalizată.</p>
          )}
          {isCoach && review && (
            <Card>
              <h2 className="mb-2 text-xl font-bold text-slate-900">Recenzia sportivului</h2>
              <Stars value={review.rating} />
              {review.comment && <p className="mt-1 text-slate-700">{review.comment}</p>}
            </Card>
          )}
        </div>

        <section aria-labelledby="chat" className="flex flex-[1_1_340px] flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-6">
          <h2 id="chat" className="text-xl font-bold text-slate-900">Chat</h2>
          <ol className="flex max-h-[420px] flex-col gap-2 overflow-y-auto" aria-live="polite">
            {messages.length === 0 && <li className="text-sm text-slate-600">Niciun mesaj încă.</li>}
            {messages.map((m) => {
              const mine = m.sender_id === user.id;
              return (
                <li key={m.id} className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${mine ? "self-end bg-emerald-700 text-white" : "self-start bg-slate-100 text-slate-900"}`}>
                  <span className="sr-only">{mine ? "Tu" : m.sender_name}: </span>
                  {m.body}
                  <span className={`mt-0.5 block text-[11px] ${mine ? "text-emerald-100" : "text-slate-500"}`}>{formatDateTime(m.created_at)}</span>
                </li>
              );
            })}
          </ol>
          {b.status === "declined" ? (
            <p className="text-sm text-slate-600">Cererea a fost refuzată; chat-ul este închis.</p>
          ) : (
            <ChatForm bookingId={b.id} />
          )}
        </section>
      </div>
    </>
  );
}

export default function Page(props: PageProps<"/rezervari/[id]">) {
  return (
    <PageShell>
      <Suspense fallback={<Loading />}>
        <Content params={props.params} searchParams={props.searchParams} />
      </Suspense>
    </PageShell>
  );
}
