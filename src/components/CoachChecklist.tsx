import Link from "next/link";

type Item = { done: boolean; text: string; href?: string; hint?: string };

export function CoachChecklist(props: {
  profileComplete: boolean;
  hasHours: boolean;
  approved: boolean;
  subscriptionLive: boolean;
  rejectionReason?: string | null;
}) {
  const items: Item[] = [
    { done: props.profileComplete, text: "Profil complet: sporturi, preț, descriere, termeni de anulare", href: "/cont/profil" },
    { done: props.hasHours, text: "Program săptămânal adăugat", href: "/cont/calendar" },
    {
      done: props.approved,
      text: "Aprobat de echipa Antrenori",
      hint: props.rejectionReason
        ? `Respins: ${props.rejectionReason} Modifică profilul și salvează-l ca să fie verificat din nou.`
        : props.approved ? undefined : "Echipa verifică profilul după ce îl completezi.",
    },
    { done: props.subscriptionLive, text: "Abonament sau perioadă de probă activă", href: "/cont/abonament" },
  ];
  const visible = props.approved && props.subscriptionLive && props.profileComplete;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6">
      <h2 className="text-lg font-bold text-slate-900">Când apare profilul tău în căutare</h2>
      <ul className="mt-3 flex flex-col gap-3">
        {items.map((it) => (
          <li key={it.text} className="flex gap-3">
            <span
              aria-hidden="true"
              className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-sm ${it.done ? "bg-emerald-700 text-white" : "border-2 border-slate-300 text-slate-500"}`}
            >
              {it.done ? "✓" : ""}
            </span>
            <span>
              <span className="sr-only">{it.done ? "Gata: " : "De făcut: "}</span>
              {it.href && !it.done ? <Link href={it.href} className="text-emerald-800 underline">{it.text}</Link> : it.text}
              {it.hint && <span className="block text-sm text-slate-600">{it.hint}</span>}
            </span>
          </li>
        ))}
      </ul>
      <p className={`mt-4 font-semibold ${visible ? "text-emerald-800" : "text-amber-800"}`}>
        {visible ? "Profilul tău apare acum în căutare." : "Profilul tău nu apare încă în căutare."}
      </p>
    </section>
  );
}
