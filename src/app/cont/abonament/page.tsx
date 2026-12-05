import type { Metadata } from "next";
import { Suspense } from "react";
import { CoachChecklist } from "@/components/CoachChecklist";
import { Badge, Card, Loading, Notice, PageShell, btn } from "@/components/ui";
import { cancelSubscription, choosePlan } from "@/lib/actions/coach";
import { requireUser } from "@/lib/auth";
import { PLAN_PRICES, TRIAL_DAYS } from "@/lib/config";
import { getCoach, getCoachChecklist, getSubscription } from "@/lib/data";
import { PLAN_NAMES, STATE_LABELS } from "@/lib/subscription";
import { formatDateLong } from "@/lib/time";

export const metadata: Metadata = { title: "Abonament" };

const euro = (n: number) => n.toLocaleString("ro-RO", { maximumFractionDigits: 2 });

async function Content() {
  const user = await requireUser("coach");
  const coach = getCoach(user.id)!;
  const { row, state } = getSubscription(user.id);
  const checklist = getCoachChecklist(coach);
  const end = row ? formatDateLong(row.current_period_end.slice(0, 10)) : null;

  const tone = state === "active" || state === "trialing" ? "green" : state === "cancelled" ? "amber" : "gray";
  const detail =
    state === "none"
      ? "Profilul nu apare în căutare."
      : state === "expired"
        ? `A expirat pe ${end}. Profilul nu mai apare în căutare.`
        : state === "cancelled"
          ? `${PLAN_NAMES[row!.plan]} · vizibil până la ${end}, apoi expiră.`
          : `${PLAN_NAMES[row!.plan]} · până la ${end}`;

  const plans = [
    {
      id: "trial",
      name: "Probă gratuită",
      price: "€0",
      period: `${TRIAL_DAYS} de zile`,
      desc: `Profil vizibil și rezervări prin aplicație, gratuit ${TRIAL_DAYS} de zile. O singură dată pe cont.`,
      current: row?.plan === "trial" && state === "trialing",
      blocked: !!coach.trial_used,
    },
    {
      id: "monthly",
      name: "Lunar",
      price: `€${PLAN_PRICES.monthly}`,
      period: "/ lună",
      desc: "Profil vizibil în căutare și rezervări prin aplicație. Anulezi oricând.",
      current: row?.plan === "monthly" && state === "active",
      blocked: false,
    },
    {
      id: "yearly",
      name: "Anual",
      price: `€${PLAN_PRICES.yearly}`,
      period: "/ an",
      tag: "2 luni gratuite",
      desc: `La fel ca planul lunar, cu două luni gratuite (€${euro(PLAN_PRICES.yearly / 12)} / lună).`,
      current: row?.plan === "yearly" && state === "active",
      blocked: false,
    },
  ];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap gap-6">
        <Card className="flex flex-[1_1_340px] flex-col gap-3">
          <h2 className="text-lg font-bold text-slate-900">Starea abonamentului</h2>
          <p className="flex flex-wrap items-center gap-3">
            <Badge tone={tone}>{STATE_LABELS[state]}</Badge>
            <span className="text-sm text-slate-600">{detail}</span>
          </p>
          {state === "active" && (
            <form action={cancelSubscription}>
              <button type="submit" className={btn.danger}>Anulează abonamentul</button>
            </form>
          )}
          <p className="text-sm text-slate-600">După anulare, profilul rămâne vizibil până la sfârșitul perioadei plătite.</p>
        </Card>
        <div className="flex-[1_1_340px]">
          <CoachChecklist {...checklist} rejectionReason={coach.approval_status === "rejected" ? coach.rejection_reason : null} />
        </div>
      </div>

      <section aria-labelledby="planuri">
        <h2 id="planuri" className="mb-4 text-2xl font-bold text-slate-900">Alege un plan</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((p) => {
            const disabled = p.current || (p.id === "trial" && p.blocked);
            const cta = p.current
              ? "Planul tău actual"
              : p.id === "trial"
                ? p.blocked ? "Proba a fost folosită" : "Începe proba gratuită"
                : `Alege ${p.name.toLowerCase()} (simulat)`;
            return (
              <article
                key={p.id}
                className={`flex flex-col gap-3 rounded-2xl bg-white p-6 ${p.current ? "border-2 border-emerald-700" : "border border-slate-200"}`}
              >
                {p.tag && <span className="self-start rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">{p.tag}</span>}
                <h3 className="text-xl font-bold text-slate-900">{p.name}</h3>
                <p>
                  <strong className="text-4xl text-slate-900">{p.price}</strong> <span className="text-slate-600">{p.period}</span>
                </p>
                <p className="flex-1 text-sm text-slate-600">{p.desc}</p>
                <form action={choosePlan}>
                  <input type="hidden" name="plan" value={p.id} />
                  <button type="submit" disabled={disabled} className={`${btn.primary} w-full`}>{cta}</button>
                </form>
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}

export default function Page() {
  return (
    <PageShell>
      <Notice tone="info">
        <strong>Simulare – nu se percepe nicio plată.</strong> Butoanele de mai jos schimbă doar starea abonamentului.
      </Notice>
      <h1 className="mt-6 text-3xl font-bold text-slate-900">Abonament</h1>
      <p className="mt-2 text-slate-600">
        Profilul tău apare în căutare cât timp abonamentul sau perioada de probă e activă. Sportivii te plătesc direct;
        aplicația nu ia comision.
      </p>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Content />
        </Suspense>
      </div>
    </PageShell>
  );
}
