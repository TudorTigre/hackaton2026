import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Badge, Card, Loading, btn, input, sportName } from "@/components/ui";
import { approveCoach, rejectCoach } from "@/lib/actions/admin";
import { requireUser } from "@/lib/auth";
import { getAllCoaches } from "@/lib/data";
import { STATE_LABELS } from "@/lib/subscription";

export const metadata: Metadata = { title: "Aprobare antrenori" };

const FILTERS = [
  ["pending", "De aprobat"],
  ["approved", "Aprobați"],
  ["rejected", "Respinși"],
  ["all", "Toți"],
] as const;

const APPROVAL = {
  pending: ["De aprobat", "amber"],
  approved: ["Aprobat", "green"],
  rejected: ["Respins", "red"],
} as const;

async function Content({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  await requireUser("admin");
  const raw = (await searchParams).status;
  const status = FILTERS.some(([k]) => k === raw) ? (raw as string) : "pending";
  const all = getAllCoaches();
  const coaches = status === "all" ? all : all.filter((c) => c.approval_status === status);

  return (
    <>
      <div className="flex flex-wrap gap-2" role="list" aria-label="Filtru">
        {FILTERS.map(([key, text]) => {
          const n = key === "all" ? all.length : all.filter((c) => c.approval_status === key).length;
          return (
            <Link
              key={key}
              role="listitem"
              href={`/admin/antrenori?status=${key}`}
              aria-current={status === key ? "page" : undefined}
              className={`inline-flex min-h-11 items-center rounded-full border px-4 text-sm font-semibold ${status === key ? "border-emerald-700 bg-emerald-700 text-white" : "border-slate-300 bg-white text-slate-700"}`}
            >
              {text} ({n})
            </Link>
          );
        })}
      </div>
      <div className="mt-6 flex flex-col gap-4">
        {coaches.length === 0 && <Card><p className="text-slate-600">Niciun antrenor în această listă.</p></Card>}
        {coaches.map((c) => {
          const complete = c.bio.length > 0 && c.sports.length > 0 && c.price_eur > 0 && c.cancellation_terms.length > 0;
          const [label, tone] = APPROVAL[c.approval_status];
          return (
            <Card key={c.id} className="flex flex-col gap-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">{c.full_name}</h2>
                  <p className="text-sm text-slate-600">{c.email}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge tone={tone}>{label}</Badge>
                  <Badge tone={c.sub_state === "active" || c.sub_state === "trialing" ? "green" : "gray"}>{STATE_LABELS[c.sub_state]}</Badge>
                  {!complete && <Badge tone="red">Profil incomplet</Badge>}
                  {!c.has_hours && <Badge tone="gray">Fără program</Badge>}
                </div>
              </div>
              <p className="text-sm text-slate-700">
                {c.sports.map(sportName).join(", ") || "Fără sport"} · {c.city || "—"}{c.area && `, ${c.area}`} · {c.price_eur ? `€${c.price_eur}` : "fără preț"}
              </p>
              {c.bio && <p className="text-sm text-slate-600">{c.bio}</p>}
              {c.approval_status === "rejected" && c.rejection_reason && (
                <p className="text-sm text-red-800">Motiv: {c.rejection_reason}</p>
              )}
              <div className="flex flex-wrap items-end gap-3">
                <Link href={`/antrenori/${c.id}`} className={btn.secondary}>Vezi profilul</Link>
                {c.approval_status !== "approved" && (
                  <form action={approveCoach}>
                    <input type="hidden" name="id" value={c.id} />
                    <button type="submit" disabled={!complete} className={btn.primary} title={complete ? undefined : "Profilul nu este complet"}>
                      Aprobă
                    </button>
                  </form>
                )}
                {c.approval_status !== "rejected" && (
                  <form action={rejectCoach} className="flex flex-wrap items-end gap-2">
                    <input type="hidden" name="id" value={c.id} />
                    <label className="flex flex-col gap-1 text-xs font-semibold text-slate-700">
                      Motiv (opțional)
                      <input name="reason" maxLength={500} className={`${input} w-64 text-sm font-normal`} />
                    </label>
                    <button type="submit" className={btn.danger}>Respinge</button>
                  </form>
                )}
              </div>
            </Card>
          );
        })}
      </div>
    </>
  );
}

export default function Page(props: PageProps<"/admin/antrenori">) {
  return (
    <>
      <h1 className="text-3xl font-bold text-slate-900">Aprobare antrenori</h1>
      <p className="mt-2 text-slate-600">Un profil apare public doar după aprobare și cât timp are abonament sau probă activă.</p>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Content searchParams={props.searchParams} />
        </Suspense>
      </div>
    </>
  );
}
