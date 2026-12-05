import Link from "next/link";
import { Avatar, StarIcon, btn, formatRating, sportName } from "@/components/ui";
import type { CoachCard as CoachCardData } from "@/lib/data";

export function CoachCard({ coach }: { coach: CoachCardData }) {
  return (
    <article className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-center gap-3">
        <Avatar name={coach.full_name} />
        <div className="min-w-0">
          <h3 className="text-lg font-bold text-slate-900">{coach.full_name}</h3>
          <p className="text-sm text-slate-600">
            {coach.city}
            {coach.area && ` · ${coach.area}`}
          </p>
        </div>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {coach.sports.map((s) => (
          <span key={s} className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">{sportName(s)}</span>
        ))}
      </div>
      <p className="line-clamp-2 text-sm text-slate-600">{coach.bio}</p>
      <div className="mt-auto flex items-center justify-between border-t border-slate-100 pt-3">
        <span className="flex items-center gap-1 text-sm font-semibold">
          <StarIcon />
          {formatRating(coach.rating)} <span className="font-normal text-slate-500">({coach.review_count})</span>
        </span>
        <span>
          <strong>€{coach.price_eur}</strong> <span className="text-sm text-slate-500">/ ședință</span>
        </span>
      </div>
      <Link href={`/antrenori/${coach.id}`} className={btn.soft}>
        Vezi profilul<span className="sr-only">: {coach.full_name}</span>
      </Link>
    </article>
  );
}
