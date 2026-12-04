import Link from "next/link";
import { strings } from "@/lib/strings";

export function Header() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-4">
        <Link href="/" className="text-xl font-bold tracking-tight text-emerald-700">
          {strings.siteName}
        </Link>
        <p className="hidden text-sm text-slate-500 sm:block">{strings.siteTagline}</p>
      </div>
    </header>
  );
}
