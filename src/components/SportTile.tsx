import Link from "next/link";
import type { Sport } from "@/lib/sports";

export function SportTile({ sport }: { sport: Sport }) {
  return (
    <li>
      <Link
        href={`/antrenori?sport=${sport.slug}`}
        className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm hover:border-emerald-600"
      >
        <span
          aria-hidden="true"
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-sm font-bold text-emerald-800"
        >
          {sport.badge}
        </span>
        <span className="font-medium text-slate-900">{sport.nameRo}</span>
      </Link>
    </li>
  );
}
