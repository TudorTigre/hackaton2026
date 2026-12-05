import type { Metadata } from "next";
import { Suspense } from "react";
import { Stat } from "@/components/Stat";
import { Card, Loading, sportName } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { PLAN_PRICES } from "@/lib/config";
import { getReports } from "@/lib/data";

export const metadata: Metadata = { title: "Rapoarte" };

const BOOKING_LABELS: Record<string, string> = {
  requested: "Așteaptă confirmarea",
  confirmed: "Confirmate",
  completed: "Finalizate",
  cancelled: "Anulate",
  declined: "Refuzate",
};

function Bars({ title, rows }: { title: string; rows: { label: string; n: number }[] }) {
  const max = Math.max(1, ...rows.map((r) => r.n));
  return (
    <Card>
      <h2 className="mb-4 text-lg font-bold text-slate-900">{title}</h2>
      {rows.length === 0 ? (
        <p className="text-slate-600">Fără date.</p>
      ) : (
        <ul className="flex flex-col gap-2.5">
          {rows.map((r) => (
            <li key={r.label} className="grid grid-cols-[minmax(0,10rem)_1fr_2.5rem] items-center gap-3 text-sm">
              <span className="truncate text-slate-700">{r.label}</span>
              <span className="h-3 rounded-full bg-slate-100" aria-hidden="true">
                <span className="block h-3 rounded-full bg-emerald-700" style={{ width: `${(r.n / max) * 100}%` }} />
              </span>
              <span className="text-right font-semibold tabular-nums">{r.n}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

async function Content() {
  await requireUser("admin");
  const r = getReports();
  const s = r.subscriptions;
  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Venit lunar teoretic (MRR)" value={`€${r.mrr.toFixed(2).replace(".", ",")}`}
          hint={`${s.monthly} × €${PLAN_PRICES.monthly} + ${s.yearly} × €${PLAN_PRICES.yearly}/12`} />
        <Stat label="Antrenori vizibili" value={r.coaches.visible} hint={`${r.coaches.total} antrenori în total`} />
        <Stat label="Recenzii" value={r.reviews.n} hint={r.reviews.avg ? `medie ${r.reviews.avg.toFixed(1).replace(".", ",")} stele` : undefined} />
        <Stat label="Utilizatori" value={r.users.reduce((a, u) => a + u.n, 0)}
          hint={r.users.map((u) => `${u.n} ${{ athlete: "sportivi", coach: "antrenori", admin: "admin" }[u.role] ?? u.role}`).join(" · ")} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Bars title="Antrenori după aprobare" rows={[
          { label: "De aprobat", n: r.coaches.pending },
          { label: "Aprobați", n: r.coaches.approved },
          { label: "Respinși", n: r.coaches.rejected },
        ]} />
        <Bars title="Abonamente după stare" rows={[
          { label: "Lunar activ", n: s.monthly },
          { label: "Anual activ", n: s.yearly },
          { label: "În probă", n: s.trialing },
          { label: "Anulate (încă active)", n: s.cancelled },
          { label: "Expirate", n: s.expired },
          { label: "Fără abonament", n: s.none },
        ]} />
        <Bars title="Rezervări după stare" rows={r.bookingsByStatus.map((b) => ({ label: BOOKING_LABELS[b.status] ?? b.status, n: b.n }))} />
        <Bars title="Rezervări după sport" rows={r.bookingsBySport.map((b) => ({ label: sportName(b.sport_slug), n: b.n }))} />
        <Bars title="Rezervări după oraș" rows={r.bookingsByCity.map((b) => ({ label: b.city, n: b.n }))} />
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <>
      <h1 className="text-3xl font-bold text-slate-900">Rapoarte</h1>
      <p className="mt-2 text-slate-600">Cifre din aplicație. Venitul este teoretic: abonamentele sunt simulate.</p>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </>
  );
}
