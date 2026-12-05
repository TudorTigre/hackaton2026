import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { Avatar, Badge, Card, Loading, Notice, PageShell, StarIcon, Stars, btn, formatRating, sportName } from "@/components/ui";
import { getCurrentUser } from "@/lib/auth";
import { getCoach, getCoachDays, getCoachReviews, isCoachVisible } from "@/lib/data";
import { formatDateTime, formatMonthYear } from "@/lib/time";

export const metadata: Metadata = { title: "Profil antrenor" };

async function Content({ params }: { params: Promise<{ id: string }> }) {
  await connection(); // Data changes on every request.
  const id = Number((await params).id);
  const user = await getCurrentUser();
  const coach = Number.isInteger(id) ? getCoach(id) : null;
  if (!coach) notFound();

  const visible = isCoachVisible(id);
  const isOwner = user?.id === id;
  // Hidden profiles are shown only to their coach and to admins (as a preview).
  if (!visible && !isOwner && user?.role !== "admin") notFound();

  const reviews = getCoachReviews(id);
  const nextFree = getCoachDays(id, coach.session_minutes)
    .flatMap((d) => d.slots.filter((s) => !s.taken))
    .slice(0, 3);
  const terms = coach.cancellation_terms.split("\n").map((t) => t.trim()).filter(Boolean);

  return (
    <>
      {!visible && (
        <div className="mb-4">
          <Notice tone="warn">
            Previzualizare: acest profil <strong>nu apare</strong> public. Trebuie să fie aprobat și să aibă abonament sau probă activă.
          </Notice>
        </div>
      )}
      <Link href="/antrenori" className="inline-flex min-h-11 items-center text-sm text-emerald-800 hover:underline">
        ← Înapoi la rezultate
      </Link>
      <div className="mt-2 flex flex-wrap items-start gap-6">
        <div className="flex min-w-0 flex-[999_1_560px] flex-col gap-5">
          <Card className="flex flex-wrap items-center gap-5">
            <Avatar name={coach.full_name} size="lg" />
            <div className="flex flex-[1_1_280px] flex-col gap-2">
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="text-3xl font-bold text-slate-900">{coach.full_name}</h1>
                {coach.approval_status === "approved" && <Badge tone="green">✓ Aprobat de echipă</Badge>}
              </div>
              <p className="text-slate-600">
                {coach.sports.map(sportName).join(", ")} · {coach.city}
                {coach.area && `, ${coach.area}`}
                {coach.travel_km > 0 && ` · se deplasează până la ${coach.travel_km} km`}
              </p>
              <p className="flex items-center gap-1.5">
                <StarIcon className="h-5 w-5" />
                <strong>{formatRating(coach.rating)}</strong>
                <span className="text-slate-500">· {coach.review_count === 1 ? "1 recenzie" : `${coach.review_count} recenzii`}</span>
              </p>
            </div>
          </Card>

          <Card>
            <h2 className="mb-2 text-xl font-bold text-slate-900">Despre mine</h2>
            <p className="whitespace-pre-line leading-relaxed text-slate-700">{coach.bio || "—"}</p>
            <dl className="mt-4 grid gap-3 sm:grid-cols-3">
              {[
                ["Durata ședinței", `${coach.session_minutes} min`],
                ["Nivel", coach.level || "—"],
                ["Locație", coach.venue || coach.area || "—"],
              ].map(([k, v]) => (
                <div key={k} className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-xs text-slate-600">{k}</dt>
                  <dd className="mt-1 font-semibold text-slate-900">{v}</dd>
                </div>
              ))}
            </dl>
          </Card>

          <section className="rounded-2xl border border-amber-200 bg-amber-50 p-6">
            <h2 className="mb-2 text-xl font-bold text-slate-900">Anulare și rambursare</h2>
            <ul className="list-disc space-y-1 pl-5 text-slate-800">
              {terms.map((t) => <li key={t}>{t}</li>)}
            </ul>
            <p className="mt-3 text-sm text-amber-950">Termenii sunt stabiliți de antrenor. Plata se face direct antrenorului, nu prin aplicație.</p>
          </section>

          <Card className="flex flex-col gap-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="text-xl font-bold text-slate-900">Recenzii ({reviews.length})</h2>
              <p className="text-sm text-slate-600">Doar sportivii cu o ședință finalizată pot lăsa o recenzie.</p>
            </div>
            {reviews.length === 0 && <p className="text-slate-600">Încă nu are recenzii.</p>}
            {reviews.map((r) => (
              <article key={r.id} className="border-t border-slate-100 pt-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <p className="font-semibold">
                    {r.athlete_name.split(" ")[0]} {r.athlete_name.split(" ")[1]?.[0] ?? ""}.{" "}
                    <span className="text-sm font-normal text-slate-500">· {formatMonthYear(r.created_at)}</span>
                  </p>
                  <Stars value={r.rating} />
                </div>
                {r.comment && <p className="mt-1 text-slate-700">{r.comment}</p>}
              </article>
            ))}
          </Card>
        </div>

        <aside aria-label="Rezervare" className="flex flex-[1_1_300px] flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 sm:max-w-sm">
          <p className="text-slate-600">
            <strong className="text-3xl text-slate-900">€{coach.price_eur}</strong> / ședință de {coach.session_minutes} min
          </p>
          <div>
            <p className="mb-2 text-sm font-semibold">Următoarele ore libere</p>
            {nextFree.length === 0 ? (
              <p className="text-sm text-slate-600">Nicio oră liberă în următoarele două săptămâni.</p>
            ) : (
              <ul className="flex flex-wrap gap-2">
                {nextFree.map((s) => (
                  <li key={s.startsAt} className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm">{formatDateTime(s.startsAt)}</li>
                ))}
              </ul>
            )}
          </div>
          {visible && (!user || user.role === "athlete") && (
            <Link href={`/antrenori/${id}/rezerva`} className={btn.primary}>Rezervă o ședință</Link>
          )}
          {isOwner && <Link href="/cont/profil" className={btn.secondary}>Editează profilul</Link>}
          <p className="text-sm text-slate-600">
            După ce trimiți cererea, poți vorbi cu antrenorul în chat-ul rezervării. Antrenorul confirmă sau refuză cererea.
          </p>
        </aside>
      </div>
    </>
  );
}

export default function Page(props: PageProps<"/antrenori/[id]">) {
  return (
    <PageShell>
      <Suspense fallback={<Loading />}>
        <Content params={props.params} />
      </Suspense>
    </PageShell>
  );
}
