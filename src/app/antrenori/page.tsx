import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { CoachCard } from "@/components/CoachCard";
import { Card, Loading, PageShell, btn, input, label, sportName } from "@/components/ui";
import { CITIES } from "@/lib/config";
import { searchCoaches, type SearchFilters } from "@/lib/data";
import { SPORTS } from "@/lib/sports";

export const metadata: Metadata = { title: "Găsește un antrenor" };

type Params = Record<string, string | string[] | undefined>;
const one = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v) ?? "";
const num = (v: string) => (v !== "" && Number.isFinite(Number(v)) ? Number(v) : undefined);

function readFilters(sp: Params): SearchFilters {
  const sort = one(sp.sort);
  return {
    sport: SPORTS.some((s) => s.slug === one(sp.sport)) ? one(sp.sport) : undefined,
    city: (CITIES as readonly string[]).includes(one(sp.city)) ? one(sp.city) : undefined,
    area: one(sp.area).trim() || undefined,
    minPrice: num(one(sp.min)),
    maxPrice: num(one(sp.max)),
    sort: sort === "price_asc" || sort === "price_desc" ? sort : "rating",
  };
}

async function Results({ searchParams }: { searchParams: Promise<Params> }) {
  await connection(); // Data changes on every request.
  const f = readFilters(await searchParams);
  const coaches = searchCoaches(f);
  const what = f.sport ? `de ${sportName(f.sport).toLowerCase()}` : "";
  const where = f.city ? `în ${f.city}` : "";

  return (
    <div className="flex flex-wrap items-start gap-6">
      <Card className="flex-[1_1_240px] sm:max-w-xs">
        <form className="flex flex-col gap-4" aria-label="Filtre">
          <h2 className="text-lg font-bold text-slate-900">Filtre</h2>
          <label className={label}>
            Sport
            <select name="sport" defaultValue={f.sport ?? ""} className={input}>
              <option value="">Toate sporturile</option>
              {SPORTS.map((s) => <option key={s.slug} value={s.slug}>{s.nameRo}</option>)}
            </select>
          </label>
          <label className={label}>
            Oraș
            <select name="city" defaultValue={f.city ?? ""} className={input}>
              <option value="">Toate orașele</option>
              {CITIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label className={label}>
            Zonă
            <input name="area" defaultValue={f.area ?? ""} placeholder="ex. Floreasca" className={input} />
          </label>
          <fieldset className="flex flex-col gap-1.5">
            <legend className="mb-1.5 text-sm font-semibold text-slate-800">Preț pe ședință (€)</legend>
            <div className="flex gap-2">
              <label className="flex flex-1 flex-col gap-1 text-xs text-slate-600">
                Minim
                <input name="min" type="number" min={0} defaultValue={f.minPrice ?? ""} className={input} />
              </label>
              <label className="flex flex-1 flex-col gap-1 text-xs text-slate-600">
                Maxim
                <input name="max" type="number" min={0} defaultValue={f.maxPrice ?? ""} className={input} />
              </label>
            </div>
          </fieldset>
          <label className={label}>
            Sortează
            <select name="sort" defaultValue={f.sort} className={input}>
              <option value="rating">Rating cel mai mare</option>
              <option value="price_asc">Preț crescător</option>
              <option value="price_desc">Preț descrescător</option>
            </select>
          </label>
          <button type="submit" className={btn.primary}>Aplică filtrele</button>
          <Link href="/antrenori" className={btn.secondary}>Resetează</Link>
        </form>
      </Card>

      <section aria-label="Rezultate" className="flex min-w-0 flex-[999_1_560px] flex-col gap-4">
        <p className="text-slate-700" aria-live="polite">
          <strong>{coaches.length === 1 ? "1 antrenor" : `${coaches.length} antrenori`}</strong> {what} {where}
        </p>
        {coaches.length === 0 ? (
          <Card>
            <p className="text-slate-700">Niciun antrenor nu se potrivește filtrelor. Încearcă alt sport, alt oraș sau un preț mai mare.</p>
          </Card>
        ) : (
          <div className="grid grid-cols-[repeat(auto-fill,minmax(270px,1fr))] gap-4">
            {coaches.map((c) => <CoachCard key={c.id} coach={c} />)}
          </div>
        )}
      </section>
    </div>
  );
}

export default function Page(props: PageProps<"/antrenori">) {
  return (
    <PageShell>
      <h1 className="text-3xl font-bold text-slate-900">Găsește antrenorul potrivit</h1>
      <p className="mt-2 text-slate-600">Antrenori aprobați, sesiuni față în față. Plătești antrenorul direct, nu prin aplicație.</p>
      <div className="mt-6">
        <Suspense fallback={<Loading />}>
          <Results searchParams={props.searchParams} />
        </Suspense>
      </div>
    </PageShell>
  );
}
