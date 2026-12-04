import { SportTile } from "@/components/SportTile";
import { SPORTS } from "@/lib/sports";
import { strings } from "@/lib/strings";

// The two buttons lead to pages from later milestones, so they are disabled for now.
function ComingSoonButton({ label, primary }: { label: string; primary?: boolean }) {
  return (
    <span
      aria-disabled="true"
      title={strings.comingSoon}
      className={`inline-flex cursor-not-allowed items-center gap-2 rounded-lg px-5 py-3 font-semibold opacity-80 ${
        primary
          ? "bg-emerald-700 text-white"
          : "border border-emerald-700 bg-white text-emerald-800"
      }`}
    >
      {label}
      <span className="rounded bg-black/10 px-1.5 py-0.5 text-xs font-medium">
        {strings.comingSoon}
      </span>
    </span>
  );
}

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4">
      <section className="py-12 sm:py-16">
        <h1 className="max-w-2xl text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          {strings.hero.title}
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-600">{strings.hero.text}</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <ComingSoonButton label={strings.hero.findTrainer} primary />
          <ComingSoonButton label={strings.hero.becomeTrainer} />
        </div>
      </section>

      <section aria-labelledby="sporturi" className="pb-12">
        <h2 id="sporturi" className="text-2xl font-bold text-slate-900">
          {strings.sports.title}
        </h2>
        <p className="mt-1 text-slate-600">{strings.sports.text}</p>
        <ul className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
          {SPORTS.map((sport) => (
            <SportTile key={sport.slug} sport={sport} />
          ))}
        </ul>
      </section>

      <section aria-labelledby="cum-functioneaza" className="pb-16">
        <h2 id="cum-functioneaza" className="text-2xl font-bold text-slate-900">
          {strings.howItWorks.title}
        </h2>
        <ol className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          {strings.howItWorks.steps.map((step, i) => (
            <li key={step.title} className="rounded-xl bg-slate-50 p-5">
              <span className="text-sm font-semibold text-emerald-700">Pasul {i + 1}</span>
              <h3 className="mt-1 text-lg font-semibold text-slate-900">{step.title}</h3>
              <p className="mt-2 text-slate-600">{step.text}</p>
            </li>
          ))}
        </ol>
      </section>
    </main>
  );
}
