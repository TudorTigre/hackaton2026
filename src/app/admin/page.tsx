import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Stat } from "@/components/Stat";
import { Loading, btn } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { getReports } from "@/lib/data";

export const metadata: Metadata = { title: "Administrare" };

async function Content() {
  await requireUser("admin");
  const r = getReports();
  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Antrenori de aprobat" value={r.coaches.pending} />
        <Stat label="Antrenori vizibili în căutare" value={r.coaches.visible} hint={`din ${r.coaches.approved} aprobați`} />
        <Stat label="Abonamente plătite (simulat)" value={r.subscriptions.monthly + r.subscriptions.yearly} hint={`${r.subscriptions.trialing} în probă`} />
        <Stat label="Venit lunar teoretic" value={`€${r.mrr.toFixed(2).replace(".", ",")}`} hint="Simulare, nu s-au încasat bani" />
      </div>
      {r.coaches.pending > 0 && (
        <Link href="/admin/antrenori?status=pending" className={`${btn.primary} self-start`}>
          Verifică {r.coaches.pending === 1 ? "1 antrenor" : `${r.coaches.pending} antrenori`}
        </Link>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <>
      <h1 className="text-3xl font-bold text-slate-900">Rezumat</h1>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </>
  );
}
