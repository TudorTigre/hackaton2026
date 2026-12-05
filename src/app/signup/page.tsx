import type { Metadata } from "next";
import { Suspense } from "react";
import { Card, Loading, PageShell } from "@/components/ui";
import { SignupForm } from "@/components/forms/AuthForms";
import { TRIAL_DAYS } from "@/lib/config";

export const metadata: Metadata = { title: "Creează cont" };

async function Form({ searchParams }: { searchParams: PageProps<"/signup">["searchParams"] }) {
  const { rol } = await searchParams;
  return <SignupForm defaultRole={rol === "antrenor" ? "coach" : "athlete"} />;
}

export default function SignupPage(props: PageProps<"/signup">) {
  return (
    <PageShell narrow>
      <h1 className="text-3xl font-bold text-slate-900">Creează cont</h1>
      <p className="mt-2 text-slate-600">Antrenorii au {TRIAL_DAYS} de zile de probă gratuită. Profilul apare după ce este aprobat de echipă.</p>
      <Card className="mt-6">
        <Suspense fallback={<Loading />}>
          <Form searchParams={props.searchParams} />
        </Suspense>
      </Card>
    </PageShell>
  );
}
