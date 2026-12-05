import type { Metadata } from "next";
import { Suspense } from "react";
import { Badge, Loading, Notice } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { getAllCoaches } from "@/lib/data";
import { PLAN_NAMES, STATE_LABELS } from "@/lib/subscription";
import { formatDateLong } from "@/lib/time";

export const metadata: Metadata = { title: "Abonamente" };

async function Content() {
  await requireUser("admin");
  const coaches = getAllCoaches();
  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
      <table className="w-full min-w-[720px] text-left text-sm">
        <thead className="border-b border-slate-200 bg-slate-50 text-slate-700">
          <tr>
            <th scope="col" className="px-4 py-3 font-semibold">Antrenor</th>
            <th scope="col" className="px-4 py-3 font-semibold">Aprobare</th>
            <th scope="col" className="px-4 py-3 font-semibold">Plan</th>
            <th scope="col" className="px-4 py-3 font-semibold">Stare</th>
            <th scope="col" className="px-4 py-3 font-semibold">Până la</th>
          </tr>
        </thead>
        <tbody>
          {coaches.map((c) => (
            <tr key={c.id} className="border-b border-slate-100 last:border-0">
              <td className="px-4 py-3">
                <span className="font-semibold text-slate-900">{c.full_name}</span>
                <span className="block text-slate-600">{c.email}</span>
              </td>
              <td className="px-4 py-3">{{ pending: "De aprobat", approved: "Aprobat", rejected: "Respins" }[c.approval_status]}</td>
              <td className="px-4 py-3">{c.sub_plan ? PLAN_NAMES[c.sub_plan] : "—"}</td>
              <td className="px-4 py-3">
                <Badge tone={c.sub_state === "active" || c.sub_state === "trialing" ? "green" : c.sub_state === "cancelled" ? "amber" : c.sub_state === "expired" ? "red" : "gray"}>
                  {STATE_LABELS[c.sub_state]}
                </Badge>
              </td>
              <td className="px-4 py-3 tabular-nums">{c.sub_end ? formatDateLong(c.sub_end.slice(0, 10)) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Page() {
  return (
    <>
      <h1 className="text-3xl font-bold text-slate-900">Abonamente</h1>
      <div className="my-4">
        <Notice>Abonamentele sunt simulate: nu este conectat niciun procesator de plăți.</Notice>
      </div>
      <Suspense fallback={<Loading />}>
        <Content />
      </Suspense>
    </>
  );
}
