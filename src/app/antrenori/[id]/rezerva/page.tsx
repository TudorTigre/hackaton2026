import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { BookingForm } from "@/components/forms/BookingForm";
import { Loading, PageShell, sportName } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { getCoach, getCoachDays, isCoachVisible } from "@/lib/data";

export const metadata: Metadata = { title: "Rezervă o ședință" };

async function Content({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  await requireUser("athlete");
  const coach = Number.isInteger(id) ? getCoach(id) : null;
  if (!coach || !isCoachVisible(id)) notFound();

  return (
    <>
      <Link href={`/antrenori/${id}`} className="inline-flex min-h-11 items-center text-sm text-emerald-800 hover:underline">
        ← Înapoi la profil
      </Link>
      <h1 className="text-3xl font-bold text-slate-900">Rezervă o ședință cu {coach.full_name}</h1>
      <p className="mt-2 text-slate-600">Alege ziua și ora. Antrenorul primește cererea și o confirmă.</p>
      <div className="mt-6">
        <BookingForm
          coach={{
            id: coach.id,
            name: coach.full_name,
            venue: coach.venue || coach.area,
            price: coach.price_eur,
            minutes: coach.session_minutes,
            terms: coach.cancellation_terms,
            sports: coach.sports.map((s) => ({ slug: s, name: sportName(s) })),
          }}
          days={getCoachDays(id, coach.session_minutes)}
        />
      </div>
    </>
  );
}

export default function Page(props: PageProps<"/antrenori/[id]/rezerva">) {
  return (
    <PageShell>
      <Suspense fallback={<Loading />}>
        <Content params={props.params} />
      </Suspense>
    </PageShell>
  );
}
