import type { Sport } from "@/lib/sports";

// Not a link yet: sport pages (/sporturi/[sport]) come in a later milestone.
export function SportTile({ sport }: { sport: Sport }) {
  return (
    <li className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <span
        aria-hidden="true"
        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-sm font-bold text-emerald-800"
      >
        {sport.badge}
      </span>
      <span className="font-medium text-slate-900">{sport.nameRo}</span>
    </li>
  );
}
