import type { Metadata } from "next";
import { Card, PageShell } from "@/components/ui";
import { LoginForm } from "@/components/forms/AuthForms";
import { SEED_PASSWORD } from "@/lib/db/seed";

export const metadata: Metadata = { title: "Intră în cont" };

const DEMO_ACCOUNTS = [
  ["admin@demo.test", "Admin"],
  ["mihai.atlet@demo.test", "Sportiv nou"],
  ["ana.atlet@demo.test", "Sportiv cu o ședință de evaluat"],
  ["coach.tenis@demo.test", "Antrenor aprobat, în probă"],
  ["coach.nou@demo.test", "Antrenor nou, neaprobat"],
];

export default function LoginPage() {
  return (
    <PageShell narrow>
      <h1 className="text-3xl font-bold text-slate-900">Intră în cont</h1>
      <Card className="mt-6">
        <LoginForm />
      </Card>
      <Card className="mt-6 bg-slate-50">
        <h2 className="font-semibold text-slate-900">Conturi de test (date inventate)</h2>
        <p className="mt-1 text-sm text-slate-600">
          Parola pentru toate: <code className="rounded bg-white px-1.5 py-0.5">{SEED_PASSWORD}</code>
        </p>
        <ul className="mt-3 space-y-1 text-sm">
          {DEMO_ACCOUNTS.map(([email, what]) => (
            <li key={email}>
              <code className="text-slate-900">{email}</code> <span className="text-slate-600">· {what}</span>
            </li>
          ))}
        </ul>
      </Card>
    </PageShell>
  );
}
