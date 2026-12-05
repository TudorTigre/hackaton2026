import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { CoachChecklist } from "@/components/CoachChecklist";
import { ProfileForm } from "@/components/forms/CoachForms";
import { Card, Loading, PageShell, btn } from "@/components/ui";
import { requireUser } from "@/lib/auth";
import { getCoach, getCoachChecklist } from "@/lib/data";

export const metadata: Metadata = { title: "Profilul meu" };

async function Content() {
  const user = await requireUser("coach");
  const coach = getCoach(user.id)!;
  const checklist = getCoachChecklist(coach);
  return (
    <div className="flex flex-wrap items-start gap-6">
      <div className="min-w-0 flex-[999_1_560px]">
        <Card>
          <ProfileForm values={coach} />
        </Card>
      </div>
      <div className="flex flex-[1_1_300px] flex-col gap-4">
        <CoachChecklist {...checklist} rejectionReason={coach.approval_status === "rejected" ? coach.rejection_reason : null} />
        <Link href={`/antrenori/${coach.id}`} className={btn.secondary}>Vezi profilul public</Link>
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <PageShell>
      <h1 className="text-3xl font-bold text-slate-900">Profilul meu</h1>
      <p className="mt-2 text-slate-600">Ce văd sportivii când te găsesc. Plata se face direct între tine și sportiv.</p>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </PageShell>
  );
}
