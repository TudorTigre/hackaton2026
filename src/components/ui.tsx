import type { ReactNode } from "react";
import { SPORTS } from "@/lib/sports";

// Small shared building blocks, styled like the screen designs.

export const btn = {
  primary:
    "inline-flex min-h-11 items-center justify-center rounded-lg bg-emerald-700 px-4 font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-700",
  secondary:
    "inline-flex min-h-11 items-center justify-center rounded-lg border border-slate-300 bg-white px-4 font-medium text-slate-700 hover:bg-slate-50",
  soft: "inline-flex min-h-11 items-center justify-center rounded-lg bg-emerald-50 px-4 font-semibold text-emerald-800 hover:bg-emerald-100",
  danger:
    "inline-flex min-h-11 items-center justify-center rounded-lg border border-slate-300 bg-white px-4 font-semibold text-red-700 hover:bg-red-50",
};

export const input =
  "min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-slate-900 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/30";

export const label = "flex flex-col gap-1.5 text-sm font-semibold text-slate-800";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-slate-200 bg-white p-6 ${className}`}>{children}</section>;
}

export function PageShell({ children, narrow }: { children: ReactNode; narrow?: boolean }) {
  return (
    <main className={`mx-auto w-full flex-1 px-4 py-8 sm:px-6 ${narrow ? "max-w-xl" : "max-w-6xl"}`}>{children}</main>
  );
}

export function Loading() {
  return <p className="py-10 text-center text-slate-500">Se încarcă…</p>;
}

const BADGE_TONES = {
  green: "bg-emerald-100 text-emerald-900",
  amber: "bg-amber-100 text-amber-900",
  gray: "bg-slate-100 text-slate-700",
  red: "bg-red-100 text-red-800",
  blue: "bg-blue-100 text-blue-900",
};

export function Badge({ tone = "gray", children }: { tone?: keyof typeof BADGE_TONES; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ${BADGE_TONES[tone]}`}>
      {children}
    </span>
  );
}

export function sportName(slug: string): string {
  return SPORTS.find((s) => s.slug === slug)?.nameRo ?? slug;
}

export function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]!.toUpperCase())
    .join("");
}

export function Avatar({ name, size = "md" }: { name: string; size?: "md" | "lg" }) {
  const cls = size === "lg" ? "h-24 w-24 text-3xl" : "h-13 w-13 text-lg";
  return (
    <span
      aria-hidden="true"
      className={`flex shrink-0 items-center justify-center rounded-full bg-emerald-100 font-bold text-emerald-900 ${cls}`}
    >
      {initials(name)}
    </span>
  );
}

export function StarIcon({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg aria-hidden="true" className={className} viewBox="0 0 24 24" fill="#b45309" stroke="#b45309" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z" />
    </svg>
  );
}

export function Stars({ value }: { value: number }) {
  return (
    <span className="font-semibold text-amber-700" aria-label={`${value} din 5 stele`}>
      {"★".repeat(value)}
      <span className="text-slate-300">{"★".repeat(5 - value)}</span>
    </span>
  );
}

export function formatRating(r: number | null): string {
  return r === null ? "Nou" : r.toFixed(1).replace(".", ",");
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "ok" | "error"; children: ReactNode }) {
  const tones = {
    info: "border-blue-200 bg-blue-50 text-blue-950",
    warn: "border-amber-200 bg-amber-50 text-amber-950",
    ok: "border-emerald-200 bg-emerald-50 text-emerald-950",
    error: "border-red-200 bg-red-50 text-red-900",
  };
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`rounded-xl border px-4 py-3 text-sm ${tones[tone]}`}>
      {children}
    </div>
  );
}

export function FormMessage({ state }: { state: { error?: string; ok?: string } | undefined }) {
  if (state?.error) return <Notice tone="error">{state.error}</Notice>;
  if (state?.ok && state.ok !== "sent") return <Notice tone="ok">{state.ok}</Notice>;
  return null;
}
